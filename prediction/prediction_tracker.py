#!/usr/bin/env python3
"""
Prediction Tracking System

This module tracks the performance of AI predictions over time,
recording entry signals and monitoring actual outcomes to measure accuracy.
"""

import os
import uuid
import requests
import pandas as pd
import time
from datetime import datetime, timedelta
from clickhouse_driver import Client
import logging
from typing import Dict, List, Optional
import json

logger = logging.getLogger(__name__)

class PredictionTracker:
    """
    Tracks prediction performance and accuracy over time.
    """
    
    def __init__(self):
        """Initialize the prediction tracker with ClickHouse connection."""
        self.client = Client(
            host=os.getenv('CLICKHOUSE_HOST', 'localhost'),
            port=int(os.getenv('CLICKHOUSE_PORT', 9000)),
            database=os.getenv('CLICKHOUSE_DATABASE', 'crypto101'),
            user=os.getenv('CH_USER', 'click'),
            password=os.getenv('CH_PASSWORD', 'house')
        )
    
    def record_prediction(self, asset: str, prediction_data: Dict) -> str:
        """
        Record a new prediction for tracking.
        
        Args:
            asset: Cryptocurrency symbol
            prediction_data: Dictionary containing prediction details
            
        Returns:
            prediction_id: Unique identifier for this prediction
        """
        try:
            # Generate unique prediction ID
            prediction_id = f"{asset}_{datetime.now().strftime('%Y%m%d_%H%M%S')}_{str(uuid.uuid4())[:8]}"
            
            # Get current price from real CoinGecko API
            current_price = self.get_current_price(asset)
            
            # Calculate target and stop loss prices
            confidence = prediction_data.get('confidence', 0)
            if confidence >= 70:
                target_percent = 0.15  # 15% target for high confidence
                stop_percent = 0.08    # 8% stop loss
            elif confidence >= 60:
                target_percent = 0.10  # 10% target for medium confidence  
                stop_percent = 0.05    # 5% stop loss
            else:
                target_percent = 0.08  # 8% target for low confidence
                stop_percent = 0.03    # 3% stop loss
            
            target_price = current_price * (1 + target_percent)
            stop_loss_price = current_price * (1 - stop_percent)
            
            # Determine signal strength
            if confidence >= 70:
                signal_strength = "STRONG_BUY"
            elif confidence >= 60:
                signal_strength = "MODERATE_BUY"
            elif confidence >= 50:
                signal_strength = "WEAK_BUY"
            else:
                signal_strength = "WAIT"
            
            # Insert prediction record
            record = {
                'prediction_id': prediction_id,
                'timestamp': datetime.now(),
                'asset_symbol': asset,
                'prediction': prediction_data.get('prediction', 'Up'),
                'confidence': confidence,
                'entry_price': current_price,
                'target_price': target_price,
                'stop_loss_price': stop_loss_price,
                'signal_strength': signal_strength,
                'social_volume': prediction_data.get('social_volume', 0),
                'sentiment_score': prediction_data.get('weighted_sentiment_score', 0),
                'recommendation_source': 'AI_SENTIMENT_ENGINE',
                'status': 'ACTIVE'
            }
            
            # Insert using ClickHouse format
            self.client.execute(
                'INSERT INTO prediction_tracking (prediction_id, timestamp, asset_symbol, prediction, confidence, entry_price, target_price, stop_loss_price, signal_strength, social_volume, sentiment_score, recommendation_source, status) VALUES',
                [(
                    record['prediction_id'],
                    record['timestamp'],
                    record['asset_symbol'],
                    record['prediction'],
                    record['confidence'],
                    record['entry_price'],
                    record['target_price'],
                    record['stop_loss_price'],
                    record['signal_strength'],
                    record['social_volume'],
                    record['sentiment_score'],
                    record['recommendation_source'],
                    record['status']
                )]
            )
            
            logger.info(f"Recorded prediction {prediction_id} for {asset} at ${current_price:.4f}")
            return prediction_id
            
        except Exception as e:
            logger.error(f"Error recording prediction: {e}")
            return None
    
    def get_current_price(self, asset: str) -> float:
        """
        Get current price for an asset using multi-source price manager.
        """
        try:
            from data_collectors.multi_source_price_manager import MultiSourcePriceManager
            
            # Initialize multi-source price manager
            config_path = os.path.join(os.path.dirname(__file__), 'price_sources_config.json')
            price_manager = MultiSourcePriceManager(config_file=config_path)
            
            # Get current price with validation
            price, metadata = price_manager.get_current_price(asset, validate=True)
            
            logger.info(f"Retrieved validated real price for {asset}: ${price} from {metadata['sources_used']}")
            if metadata.get('validation_result'):
                logger.debug(f"Price validation: {metadata['validation_result']['confidence']} confidence")
            
            return price
            
        except Exception as e:
            logger.error(f"Error fetching price for {asset} from multi-source manager: {e}")
            raise ValueError(f"Unable to fetch real price data for {asset}: {e}. Cannot proceed without real price data.")
    
    
    def get_multiple_prices(self, assets: List[str]) -> Dict[str, float]:
        """
        Get current prices for multiple assets using multi-source price manager.
        
        Args:
            assets: List of asset names
            
        Returns:
            Dictionary mapping asset names to prices
        """
        try:
            from data_collectors.multi_source_price_manager import MultiSourcePriceManager
            
            # Initialize multi-source price manager
            config_path = os.path.join(os.path.dirname(__file__), 'price_sources_config.json')
            price_manager = MultiSourcePriceManager(config_file=config_path)
            
            prices = {}
            
            # Get prices for each asset with validation
            for asset in assets:
                try:
                    price, metadata = price_manager.get_current_price(asset, validate=True)
                    prices[asset] = price
                    logger.info(f"Retrieved validated price for {asset}: ${price} from {metadata['sources_used']}")
                except Exception as e:
                    logger.error(f"Failed to get price for {asset}: {e}")
                    # Continue with other assets, don't fail the entire batch
                    continue
            
            # Verify we got at least some prices
            if not prices:
                raise ValueError(f"Unable to get real price data for any of the requested assets: {assets}")
            
            missing_assets = [asset for asset in assets if asset not in prices]
            if missing_assets:
                logger.warning(f"Failed to get prices for some assets: {missing_assets}")
            
            return prices
            
        except Exception as e:
            logger.error(f"Error fetching batch prices from multi-source manager: {e}")
            raise ValueError(f"Unable to fetch real price data for assets {assets}: {e}")
    
    def update_prediction_status(self, prediction_id: str, current_price: float, 
                               status: str = None, notes: str = "") -> bool:
        """
        Update the status of an active prediction.
        
        Args:
            prediction_id: Unique prediction identifier
            current_price: Current market price
            status: New status (TARGET_HIT, STOP_LOSS_HIT, EXPIRED, etc.)
            notes: Additional notes
            
        Returns:
            bool: Success status
        """
        try:
            # Get prediction details
            prediction = self.client.execute(
                "SELECT * FROM prediction_tracking WHERE prediction_id = %s",
                [prediction_id]
            )
            
            if not prediction:
                logger.error(f"Prediction {prediction_id} not found")
                return False
            
            pred_data = prediction[0]
            entry_price = pred_data[5]  # entry_price column
            target_price = pred_data[6]  # target_price column
            stop_loss_price = pred_data[7]  # stop_loss_price column
            
            # Calculate performance metrics
            profit_loss_percent = ((current_price - entry_price) / entry_price) * 100
            
            # Determine status if not provided
            if status is None:
                if current_price >= target_price:
                    status = "TARGET_HIT"
                elif current_price <= stop_loss_price:
                    status = "STOP_LOSS_HIT"
                else:
                    status = "ACTIVE"
            
            # Calculate accuracy score
            if status == "TARGET_HIT":
                accuracy_score = 1.0
            elif status == "STOP_LOSS_HIT":
                accuracy_score = 0.0
            else:
                # Partial accuracy based on progress toward target
                if profit_loss_percent > 0:
                    target_percent = ((target_price - entry_price) / entry_price) * 100
                    accuracy_score = min(profit_loss_percent / target_percent, 1.0)
                else:
                    accuracy_score = 0.0
            
            # Calculate duration
            prediction_time = pred_data[1]  # timestamp column
            duration_hours = (datetime.now() - prediction_time).total_seconds() / 3600
            
            # Update prediction record using ClickHouse syntax
            update_query = f"""
            ALTER TABLE prediction_tracking 
            UPDATE 
                status = '{status}',
                exit_price = {current_price},
                actual_profit_loss = {profit_loss_percent},
                exit_timestamp = now(),
                actual_outcome = '{status}'
            WHERE prediction_id = '{prediction_id}'
            """
            
            self.client.execute(update_query)
            
            logger.info(f"Updated prediction {prediction_id}: {status}, P&L: {profit_loss_percent:.2f}%")
            return True
            
        except Exception as e:
            logger.error(f"Error updating prediction status: {e}")
            return False
    
    def check_and_update_all_predictions(self) -> Dict:
        """
        Check all active predictions and update their status based on current prices.
        
        Returns:
            Dictionary with update statistics
        """
        try:
            active_predictions = self.get_active_predictions()
            
            stats = {
                'checked': 0,
                'updated': 0,
                'targets_hit': 0,
                'stop_losses_hit': 0,
                'still_active': 0,
                'errors': 0
            }
            
            logger.info(f"Checking {len(active_predictions)} active predictions with REAL prices...")
            
            # Get all unique assets for batch price fetching
            unique_assets = list(set(pred['asset_symbol'] for pred in active_predictions))
            current_prices = self.get_multiple_prices(unique_assets)
            
            for pred in active_predictions:
                stats['checked'] += 1
                
                try:
                    # Get current price from batch results
                    current_price = current_prices.get(pred['asset_symbol'])
                    if current_price is None:
                        logger.error(f"No price data available for {pred['asset_symbol']}")
                        stats['errors'] += 1
                        continue
                    
                    entry_price = pred['entry_price']
                    profit_loss = ((current_price - entry_price) / entry_price) * 100
                    
                    # Check if status should change
                    new_status = None
                    if profit_loss >= 10:  # Target hit (+10%)
                        new_status = "TARGET_HIT"
                        stats['targets_hit'] += 1
                    elif profit_loss <= -5:  # Stop loss (-5%)
                        new_status = "STOP_LOSS_HIT"
                        stats['stop_losses_hit'] += 1
                    else:
                        stats['still_active'] += 1
                    
                    # Update if status changed
                    if new_status and pred['status'] == 'ACTIVE':
                        success = self.update_prediction_status(
                            pred['prediction_id'], 
                            current_price, 
                            new_status
                        )
                        if success:
                            stats['updated'] += 1
                    
                    logger.info(f"{pred['asset_symbol']}: ${entry_price:.4f} -> ${current_price:.4f} = {profit_loss:+.1f}% P&L")
                    
                except Exception as e:
                    logger.error(f"Error checking prediction {pred['prediction_id']}: {e}")
                    stats['errors'] += 1
            
            logger.info(f"Prediction check complete: {stats}")
            return stats
            
        except Exception as e:
            logger.error(f"Error in check_and_update_all_predictions: {e}")
            return {'error': str(e)}
    
    def get_active_predictions(self) -> List[Dict]:
        """Get all active predictions for monitoring."""
        try:
            query = """
            SELECT * FROM prediction_tracking 
            WHERE status = 'ACTIVE' 
            ORDER BY timestamp DESC
            """
            
            results = self.client.execute(query)
            
            predictions = []
            for row in results:
                predictions.append({
                    'prediction_id': row[0],
                    'timestamp': row[1],
                    'asset_symbol': row[2],
                    'prediction': row[3],
                    'confidence': row[4],
                    'entry_price': row[5],
                    'target_price': row[6],
                    'stop_loss_price': row[7],
                    'signal_strength': row[8],
                    'status': row[12]
                })
            
            return predictions
            
        except Exception as e:
            logger.error(f"Error getting active predictions: {e}")
            return []
    
    def get_prediction_performance(self, days: int = 7) -> Dict:
        """
        Get prediction performance statistics.
        
        Args:
            days: Number of days to analyze
            
        Returns:
            Dictionary with performance metrics
        """
        try:
            # Get predictions from last N days
            query = f"""
            SELECT 
                COUNT(*) as total_predictions,
                AVG(accuracy_score) as avg_accuracy,
                SUM(CASE WHEN status = 'TARGET_HIT' THEN 1 ELSE 0 END) as targets_hit,
                SUM(CASE WHEN status = 'STOP_LOSS_HIT' THEN 1 ELSE 0 END) as stop_losses_hit,
                SUM(CASE WHEN status = 'ACTIVE' THEN 1 ELSE 0 END) as still_active,
                AVG(profit_loss_percent) as avg_profit_loss,
                AVG(duration_hours) as avg_duration_hours,
                signal_strength,
                COUNT(*) as count_by_strength
            FROM prediction_tracking 
            WHERE timestamp >= now() - INTERVAL {days} DAY
            GROUP BY signal_strength
            """
            
            results = self.client.execute(query)
            
            # Overall statistics
            overall_query = f"""
            SELECT 
                COUNT(*) as total_predictions,
                AVG(accuracy_score) as avg_accuracy,
                SUM(CASE WHEN status = 'TARGET_HIT' THEN 1 ELSE 0 END) as targets_hit,
                SUM(CASE WHEN status = 'STOP_LOSS_HIT' THEN 1 ELSE 0 END) as stop_losses_hit,
                SUM(CASE WHEN status = 'ACTIVE' THEN 1 ELSE 0 END) as still_active,
                AVG(profit_loss_percent) as avg_profit_loss,
                AVG(duration_hours) as avg_duration_hours
            FROM prediction_tracking 
            WHERE timestamp >= now() - INTERVAL {days} DAY
            """
            
            overall_results = self.client.execute(overall_query)
            
            if overall_results:
                overall = overall_results[0]
                performance = {
                    'total_predictions': overall[0],
                    'avg_accuracy': overall[1] or 0,
                    'targets_hit': overall[2],
                    'stop_losses_hit': overall[3],
                    'still_active': overall[4],
                    'avg_profit_loss': overall[5] or 0,
                    'avg_duration_hours': overall[6] or 0,
                    'win_rate': (overall[2] / max(overall[0], 1)) * 100,
                    'by_strength': {}
                }
                
                # Add breakdown by signal strength
                for row in results:
                    strength = row[7]
                    performance['by_strength'][strength] = {
                        'count': row[8],
                        'avg_accuracy': row[1] or 0,
                        'targets_hit': row[2],
                        'stop_losses_hit': row[3]
                    }
                
                return performance
            
            return {}
            
        except Exception as e:
            logger.error(f"Error getting prediction performance: {e}")
            return {}
    
    def record_current_signals(self, signals_df: pd.DataFrame) -> List[str]:
        """
        Record current top signals for tracking.
        
        Args:
            signals_df: DataFrame with current investment signals
            
        Returns:
            List of prediction IDs created
        """
        prediction_ids = []
        
        try:
            # Record top 3 signals
            top_signals = signals_df.head(3)
            
            for idx, row in top_signals.iterrows():
                prediction_data = {
                    'confidence': row['confidence'] * 100 if row['confidence'] <= 1 else row['confidence'],
                    'prediction': row['prediction'],
                    'social_volume': row.get('social_volume', 0),
                    'weighted_sentiment_score': row.get('weighted_sentiment_score', 0)
                }
                
                prediction_id = self.record_prediction(row['asset'], prediction_data)
                if prediction_id:
                    prediction_ids.append(prediction_id)
            
            logger.info(f"Recorded {len(prediction_ids)} new predictions for tracking")
            return prediction_ids
            
        except Exception as e:
            logger.error(f"Error recording current signals: {e}")
            return []

def main():
    """Test the prediction tracking system."""
    tracker = PredictionTracker()
    
    # Test recording a prediction
    test_prediction = {
        'confidence': 76.4,
        'prediction': 'Up',
        'social_volume': 73008,
        'weighted_sentiment_score': -0.022
    }
    
    prediction_id = tracker.record_prediction('Filecoin', test_prediction)
    print(f"Recorded test prediction: {prediction_id}")
    
    # Get active predictions
    active = tracker.get_active_predictions()
    print(f"Active predictions: {len(active)}")
    
    # Get performance stats
    performance = tracker.get_prediction_performance(7)
    print(f"Performance stats: {performance}")

if __name__ == "__main__":
    main()
