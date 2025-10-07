"""
Feature Engineer

This module creates and transforms features for the prediction models,
converting raw sentiment data into meaningful predictive signals.

Main Functions:
- Engineers technical indicators from sentiment data
- Creates lag features and rolling statistics
- Generates interaction features
- Handles feature scaling and normalization
"""

import pandas as pd
import numpy as np
from datetime import datetime, timedelta
from typing import List, Dict, Tuple, Optional
from sklearn.preprocessing import StandardScaler, MinMaxScaler
import logging
import os
import hashlib
from pathlib import Path
from main_pipeline.clickhouse_store import ClickHouseDataStore

logger = logging.getLogger(__name__)


def prepare_lstm_features(
    asset_symbol: str, 
    days: int = 7, 
    clickhouse_host: str = None,
    save_to_parquet: bool = True,
    features_dir: str = "data/features"
) -> pd.DataFrame:
    """
    Prepares features for LSTM model by querying ClickHouse and calculating momentum.
    
    After feature engineering, saves the final DataFrame to a compressed Parquet file
    for maximum I/O efficiency during model training.
    
    Args:
        asset_symbol: The cryptocurrency symbol to prepare features for
        days: Number of days of historical data to use (default: 7)
        clickhouse_host: Optional ClickHouse host (uses env var or default if not provided)
        save_to_parquet: Whether to save features to Parquet format (default: True)
        features_dir: Directory to save Parquet files (default: 'data/features')
        
    Returns:
        A structured Pandas DataFrame ready for time-series modeling
    """
    try:
        # Initialize ClickHouse data store
        datastore = ClickHouseDataStore(host=clickhouse_host)
        
        # Fetch historical data from ClickHouse
        df = datastore.fetch_historical_data(asset_symbol, days=days)
        
        # Close connection
        datastore.close()
        
        if df.empty:
            logger.warning(f"No sentiment data found for {asset_symbol}")
            return pd.DataFrame()
        
        # Calculate 48-hour Sentiment Momentum (Δ weighted score)
        df['sentiment_momentum_48h'] = df['weighted_score'].diff(12)  # 12 * 4-hour periods = 48 hours
        
        # Create additional sentiment features
        df['sentiment_volatility'] = df['weighted_score'].rolling(window=12).std()
        df['volume_momentum'] = df['social_volume'].pct_change(12)
        df['sentiment_ma_12h'] = df['weighted_score'].rolling(window=3).mean()
        df['sentiment_ma_48h'] = df['weighted_score'].rolling(window=12).mean()
        
        # Get real price/volume data from multi-source price manager
        from data_collectors.multi_source_price_manager import MultiSourcePriceManager
        
        try:
            # Initialize multi-source price manager with config
            config_path = os.path.join(os.path.dirname(__file__), '..', 'price_sources_config.json')
            price_manager = MultiSourcePriceManager(config_file=config_path)
            
            # Get the first asset from the dataframe to determine which symbol to use
            if not df.empty:
                first_asset = df['asset_symbol'].iloc[0] if 'asset_symbol' in df.columns else 'Bitcoin'
                
                # Fetch real OHLCV data (last 7 days, 4-hour intervals) with cross-validation
                price_data, metadata = price_manager.get_historical_data(
                    symbol=first_asset,
                    days=7,
                    interval='4h',
                    validate=True
                )
                
                logger.info(f"Retrieved price data from {metadata['primary_source']} with {metadata['data_points']} points")
                if metadata.get('validation_result'):
                    logger.info(f"Data quality: {metadata['validation_result'].get('overall_quality', 'unknown')}")
                
                if not price_data.empty and len(price_data) >= len(df):
                    # Use real price data
                    price_data = price_data.tail(len(df)).reset_index(drop=True)
                    df['price'] = price_data['close'].values
                    df['volume'] = price_data['volume'].values
                    df['price_change_24h'] = df['price'].pct_change(6)  # 6 * 4-hour periods = 24 hours
                    df['price_momentum_48h'] = df['price'].pct_change(12)
                    df['volume_ma_24h'] = df['volume'].rolling(window=6).mean()
                    
                    # Calculate real technical indicators
                    df['rsi'] = _calculate_rsi(df['price'])
                    df['price_ma_7d'] = df['price'].rolling(window=42).mean()  # 42 * 4-hour periods = 7 days
                    
                    logger.info(f"Using validated real price data for {first_asset} from {metadata['primary_source']}")
                else:
                    raise Exception("Insufficient price data from multi-source manager")
                    
            else:
                raise Exception("Empty dataframe provided")
                
        except Exception as e:
            logger.error(f"Failed to get real price data from multi-source manager: {e}")
            logger.critical("CANNOT PROCEED WITHOUT REAL PRICE DATA - SYSTEM WILL NOT USE FAKE DATA")
            raise ValueError(f"Unable to obtain real market data for feature engineering: {e}. System cannot proceed with fake data.")
        
        # Create interaction features
        df['sentiment_volume_interaction'] = df['weighted_score'] * df['social_volume']
        df['price_sentiment_correlation'] = df['price_change_24h'] * df['sentiment_momentum_48h']
        
        # Forward fill and drop rows with NaN values
        df = df.fillna(method='ffill').dropna()
        
        # Select final features for LSTM
        feature_columns = [
            'timestamp',
            'weighted_score',
            'social_volume',
            'sentiment_momentum_48h',
            'sentiment_volatility',
            'volume_momentum',
            'sentiment_ma_12h',
            'sentiment_ma_48h',
            'price',
            'price_change_24h',
            'price_momentum_48h',
            'volume_ma_24h',
            'rsi',
            'sentiment_volume_interaction',
            'price_sentiment_correlation'
        ]
        
        features_df = df[feature_columns].copy()
        features_df['asset'] = asset_symbol
        
        logger.info(f"Prepared {len(features_df)} feature rows for {asset_symbol}")
        
        # Save to Parquet if requested
        if save_to_parquet and not features_df.empty:
            parquet_path = _save_features_to_parquet(
                features_df, 
                asset_symbol, 
                features_dir
            )
            if parquet_path:
                logger.info(f"Features saved to Parquet: {parquet_path}")
        
        return features_df
        
    except Exception as e:
        logger.error(f"Error preparing features for {asset_symbol}: {e}")
        return pd.DataFrame()


def _save_features_to_parquet(
    features_df: pd.DataFrame,
    asset_symbol: str,
    features_dir: str = "data/features"
) -> Optional[str]:
    """
    Save features DataFrame to compressed Parquet format.
    
    Creates a versioned filename using a hash for traceability.
    
    Args:
        features_df: DataFrame with engineered features
        asset_symbol: Asset symbol for filename
        features_dir: Directory to save Parquet files
        
    Returns:
        Path to saved Parquet file, or None if failed
    """
    try:
        # Create features directory if it doesn't exist
        Path(features_dir).mkdir(parents=True, exist_ok=True)
        
        # Generate version hash based on data shape and timestamp
        data_signature = f"{asset_symbol}_{len(features_df)}_{datetime.now().strftime('%Y%m%d')}"
        version_hash = hashlib.md5(data_signature.encode()).hexdigest()[:8]
        
        # Create filename with asset symbol and version hash
        timestamp = datetime.now().strftime('%Y%m%d_%H%M%S')
        filename = f"{asset_symbol}_{timestamp}_v{version_hash}.parquet"
        filepath = os.path.join(features_dir, filename)
        
        # Save to Parquet with compression
        features_df.to_parquet(
            filepath,
            engine='fastparquet',
            compression='snappy',  # Fast compression with good ratio
            index=False
        )
        
        logger.info(f"Saved {len(features_df)} rows to {filepath} (compressed with snappy)")
        
        # Also save a 'latest' symlink/copy for easy access
        latest_path = os.path.join(features_dir, f"{asset_symbol}_latest.parquet")
        features_df.to_parquet(
            latest_path,
            engine='fastparquet',
            compression='snappy',
            index=False
        )
        
        return filepath
        
    except Exception as e:
        logger.error(f"Error saving features to Parquet: {e}")
        return None


def load_features_from_parquet(
    asset_symbol: str,
    features_dir: str = "data/features",
    version_hash: Optional[str] = None
) -> pd.DataFrame:
    """
    Load features from Parquet file.
    
    Args:
        asset_symbol: Asset symbol to load features for
        features_dir: Directory containing Parquet files
        version_hash: Optional specific version hash to load
        
    Returns:
        DataFrame with features, or empty DataFrame if not found
    """
    try:
        if version_hash:
            # Load specific version
            pattern = f"{asset_symbol}_*_v{version_hash}.parquet"
            matching_files = list(Path(features_dir).glob(pattern))
            
            if not matching_files:
                logger.warning(f"No Parquet file found for {asset_symbol} with version {version_hash}")
                return pd.DataFrame()
            
            filepath = matching_files[0]
        else:
            # Load latest version
            filepath = os.path.join(features_dir, f"{asset_symbol}_latest.parquet")
            
            if not os.path.exists(filepath):
                logger.warning(f"No latest Parquet file found for {asset_symbol}")
                return pd.DataFrame()
        
        # Load from Parquet
        features_df = pd.read_parquet(filepath, engine='fastparquet')
        logger.info(f"Loaded {len(features_df)} rows from {filepath}")
        
        return features_df
        
    except Exception as e:
        logger.error(f"Error loading features from Parquet: {e}")
        return pd.DataFrame()


class FeatureEngineer:
    """
    Creates features for cryptocurrency prediction models.
    
    Transforms raw sentiment and market data into engineered features
    suitable for machine learning models.
    """
    
    def __init__(self, feature_config: Optional[Dict] = None):
        """
        Initialize the feature engineer.
        
        Args:
            feature_config: Configuration for feature generation
        """
        self.config = feature_config or self._default_config()
        self.scaler = StandardScaler()
        logger.info("Feature engineer initialized")
    
    def create_features(self, raw_data: pd.DataFrame) -> pd.DataFrame:
        """
        Create all features from raw data.
        
        Args:
            raw_data: DataFrame with raw sentiment and market data
            
        Returns:
            DataFrame with engineered features
        """
        # Implementation will be added
        pass
    
    def create_lag_features(self, data: pd.DataFrame, lag_periods: List[int]) -> pd.DataFrame:
        """
        Create lagged features for time series prediction.
        
        Args:
            data: Input DataFrame
            lag_periods: List of lag periods to create
            
        Returns:
            DataFrame with lag features added
        """
        # Implementation will be added
        pass
    
    def _default_config(self) -> Dict:
        """Return default feature engineering configuration."""
        return {
            "lag_periods": [1, 3, 6, 12, 24],
            "rolling_windows": [6, 12, 24, 48],
            "include_technical": True
        }

def _calculate_rsi(prices, window=14):
    """
    Calculate Relative Strength Index (RSI) for price data.
    
    Args:
        prices: Series of price values
        window: RSI calculation window (default 14)
        
    Returns:
        Series of RSI values
    """
    delta = prices.diff()
    gain = (delta.where(delta > 0, 0)).rolling(window=window).mean()
    loss = (-delta.where(delta < 0, 0)).rolling(window=window).mean()
    rs = gain / loss
    rsi = 100 - (100 / (1 + rs))
    return rsi.fillna(50)  # Fill NaN with neutral RSI value
