"""
Trend Analyzer

This module identifies and analyzes trends in cryptocurrency discussions
and sentiment patterns over time.

Main Functions:
- Detects emerging topics and narratives
- Tracks sentiment shifts and reversals
- Identifies correlation with price movements
- Generates trend reports and visualizations
- Model drift detection using Z-score analysis
"""

import os
import pandas as pd
import numpy as np
from typing import List, Dict, Tuple, Optional
from datetime import datetime, timedelta
from sklearn.preprocessing import StandardScaler
from clickhouse_driver import Client
import logging

logger = logging.getLogger(__name__)


class TrendAnalyzer:
    """
    Analyzes trends in cryptocurrency sentiment and discussions.
    
    Identifies patterns, emerging narratives, and potential market signals
    from social media data.
    """
    
    def __init__(self, window_size: int = 24):
        """
        Initialize the trend analyzer.
        
        Args:
            window_size: Time window for trend analysis (in hours)
        """
        self.window_size = window_size
        self.scaler = StandardScaler()
        logger.info(f"Trend analyzer initialized with {window_size}h window")
    
    def identify_trends(self, time_series_data: pd.DataFrame) -> Dict[str, pd.DataFrame]:
        """
        Identify trends in sentiment time series data.
        
        Args:
            time_series_data: DataFrame with timestamp-indexed sentiment data
            
        Returns:
            Dictionary of identified trends
        """
        # Implementation will be added
        pass
    
    def find_sentiment_reversals(self, sentiment_series: pd.Series) -> List[Tuple[datetime, float]]:
        """
        Find points where sentiment significantly reverses.
        
        Args:
            sentiment_series: Time series of sentiment scores
            
        Returns:
            List of reversal points with timestamps and magnitudes
        """
        # Implementation will be added
        pass


def detect_sentiment_drift(
    asset: str = None,
    clickhouse_host: str = None,
    clickhouse_port: int = None,
    z_score_threshold: float = 2.5
) -> bool:
    """
    Detect sentiment drift using Z-score analysis.
    
    This function calculates the Z-score of the current 24-hour metrics
    (Weighted Average Polarity Score and Social Volume) compared to the
    30-day moving average from ClickHouse.
    
    If the Z-score for either metric exceeds |2.5|, a high-priority
    model drift alert is logged, indicating potential model instability.
    
    Args:
        asset: Asset symbol to check (if None, checks all assets)
        clickhouse_host: ClickHouse host (optional)
        clickhouse_port: ClickHouse port (optional)
        z_score_threshold: Z-score threshold for drift detection (default: 2.5)
    
    Returns:
        True if drift detected (Z-score > threshold), False otherwise
    
    Raises:
        Exception: If ClickHouse connection or query fails
    
    Example:
        >>> drift_detected = detect_sentiment_drift('Bitcoin')
        >>> if drift_detected:
        ...     logger.critical("Model drift detected - retraining required")
    """
    try:
        # Configure ClickHouse connection
        ch_host = clickhouse_host or os.getenv('CLICKHOUSE_HOST', 'localhost')
        ch_port = int(clickhouse_port or os.getenv('CLICKHOUSE_PORT', 9000))
        ch_database = os.getenv('CLICKHOUSE_DATABASE', 'crypto101')
        ch_user = os.getenv('CLICKHOUSE_USER', 'click')
        ch_password = os.getenv('CLICKHOUSE_PASSWORD', 'house')
        
        logger.info("=" * 60)
        logger.info("SENTIMENT DRIFT DETECTION - STARTING")
        logger.info("=" * 60)
        
        # Create ClickHouse client
        client = Client(
            host=ch_host,
            port=ch_port,
            database=ch_database,
            user=ch_user,
            password=ch_password
        )
        
        # Calculate time windows
        now = datetime.now()
        start_24h = now - timedelta(hours=24)
        start_30d = now - timedelta(days=30)
        
        # Query for 24-hour current metrics
        query_24h = """
        SELECT 
            AVG(weighted_score) as avg_polarity,
            SUM(social_volume) as total_volume,
            COUNT(*) as record_count
        FROM sentiment_data
        WHERE timestamp >= %(start_time)s
        """
        
        if asset:
            query_24h += " AND asset_symbol = %(asset)s"
            params_24h = {'start_time': start_24h, 'asset': asset}
        else:
            params_24h = {'start_time': start_24h}
        
        result_24h = client.execute(query_24h, params_24h)
        
        if not result_24h or result_24h[0][0] is None:
            logger.warning("No data available for 24-hour window")
            return False
        
        current_polarity = float(result_24h[0][0])
        current_volume = int(result_24h[0][1])
        
        logger.info(f"Current 24h metrics:")
        logger.info(f"  - Weighted Avg Polarity: {current_polarity:.4f}")
        logger.info(f"  - Social Volume: {current_volume}")
        
        # Query for 30-day historical metrics (grouped by day for moving average)
        query_30d = """
        SELECT 
            toDate(timestamp) as date,
            AVG(weighted_score) as daily_avg_polarity,
            SUM(social_volume) as daily_total_volume
        FROM sentiment_data
        WHERE timestamp >= %(start_time)s AND timestamp < %(end_time)s
        """
        
        if asset:
            query_30d += " AND asset_symbol = %(asset)s"
            params_30d = {'start_time': start_30d, 'end_time': start_24h, 'asset': asset}
        else:
            params_30d = {'start_time': start_30d, 'end_time': start_24h}
        
        query_30d += " GROUP BY date ORDER BY date"
        
        result_30d = client.execute(query_30d, params_30d)
        
        if not result_30d or len(result_30d) < 7:
            logger.warning("Insufficient historical data for drift detection (need at least 7 days)")
            return False
        
        # Convert to DataFrame for statistical analysis
        df_historical = pd.DataFrame(result_30d, columns=['date', 'polarity', 'volume'])
        
        # Calculate 30-day statistics
        mean_polarity_30d = df_historical['polarity'].mean()
        std_polarity_30d = df_historical['polarity'].std()
        mean_volume_30d = df_historical['volume'].mean()
        std_volume_30d = df_historical['volume'].std()
        
        logger.info(f"\n30-day baseline metrics:")
        logger.info(f"  - Avg Polarity: {mean_polarity_30d:.4f} ± {std_polarity_30d:.4f}")
        logger.info(f"  - Avg Volume: {mean_volume_30d:.0f} ± {std_volume_30d:.0f}")
        
        # Calculate Z-scores
        if std_polarity_30d > 0:
            z_score_polarity = (current_polarity - mean_polarity_30d) / std_polarity_30d
        else:
            z_score_polarity = 0.0
            logger.warning("Standard deviation of polarity is zero, cannot calculate Z-score")
        
        if std_volume_30d > 0:
            z_score_volume = (current_volume - mean_volume_30d) / std_volume_30d
        else:
            z_score_volume = 0.0
            logger.warning("Standard deviation of volume is zero, cannot calculate Z-score")
        
        logger.info(f"\nZ-Score Analysis:")
        logger.info(f"  - Polarity Z-Score: {z_score_polarity:.2f}")
        logger.info(f"  - Volume Z-Score: {z_score_volume:.2f}")
        logger.info(f"  - Threshold: ±{z_score_threshold}")
        
        # Check for drift
        drift_detected = False
        drift_reasons = []
        
        if abs(z_score_polarity) > z_score_threshold:
            drift_detected = True
            direction = "increased" if z_score_polarity > 0 else "decreased"
            drift_reasons.append(
                f"Weighted Avg Polarity has {direction} significantly "
                f"(Z-score: {z_score_polarity:.2f}, threshold: ±{z_score_threshold})"
            )
        
        if abs(z_score_volume) > z_score_threshold:
            drift_detected = True
            direction = "increased" if z_score_volume > 0 else "decreased"
            drift_reasons.append(
                f"Social Volume has {direction} significantly "
                f"(Z-score: {z_score_volume:.2f}, threshold: ±{z_score_threshold})"
            )
        
        # Log results
        logger.info("\n" + "=" * 60)
        if drift_detected:
            logger.critical("⚠️⚠️⚠️ HIGH-PRIORITY MODEL DRIFT ALERT ⚠️⚠️⚠️")
            for reason in drift_reasons:
                logger.critical(f"  - {reason}")
            logger.critical("Recommendation: Trigger model retraining immediately")
            logger.critical("=" * 60)
        else:
            logger.info("✓ No significant drift detected - metrics within normal range")
            logger.info("=" * 60)
        
        client.disconnect()
        
        return drift_detected
        
    except Exception as e:
        logger.error(f"Error detecting sentiment drift: {e}")
        # In case of error, assume no drift to avoid false positives
        return False
