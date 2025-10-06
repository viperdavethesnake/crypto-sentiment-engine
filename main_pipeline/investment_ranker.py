"""
Investment Ranker

This module ranks cryptocurrency assets based on LSTM predictions and
sentiment analysis to identify top investment opportunities.

Results are cached in Redis for low-latency API access.
"""

import pandas as pd
import numpy as np
from typing import Dict, List, Optional
import logging
import redis
import json
import os

logger = logging.getLogger(__name__)

# Redis connection configuration
REDIS_HOST = os.getenv('REDIS_HOST', 'localhost')
REDIS_PORT = int(os.getenv('REDIS_PORT', 6379))
REDIS_DB = int(os.getenv('REDIS_DB', 0))
REDIS_TTL = 300  # 5 minutes


def rank_assets(prediction_results: Dict[str, Dict]) -> List[Dict]:
    """
    Rank cryptocurrency assets based on predictions and sentiment data.
    
    The ranking algorithm:
    1. Filter for assets predicted 'Up' by the LSTM
    2. Rank the top candidates based on a blended score:
       - 70% Current Weighted Sentiment Score
       - 30% 24-Hour Social Volume Change
    3. Return the top 5-10 assets with highest scores
    
    Args:
        prediction_results: Dictionary with asset symbols as keys and their
                          prediction/sentiment data as values. Expected format:
                          {
                              'BTC': {
                                  'prediction': 'Up',
                                  'confidence': 0.85,
                                  'weighted_sentiment_score': 0.65,
                                  'social_volume': 1500,
                                  'volume_change_24h': 0.25
                              },
                              ...
                          }
    
    Returns:
        List of dictionaries with ranked assets and their scores
    """
    if not prediction_results:
        logger.warning("No prediction results to rank")
        return []
    
    logger.info(f"Ranking {len(prediction_results)} assets...")
    
    # Filter for 'Up' predictions
    up_predictions = {
        asset: data for asset, data in prediction_results.items()
        if data.get('prediction', '').lower() == 'up'
    }
    
    if not up_predictions:
        logger.warning("No assets predicted 'Up', including all assets in ranking")
        up_predictions = prediction_results
    
    logger.info(f"Found {len(up_predictions)} assets predicted 'Up'")
    
    # Calculate blended scores
    ranked_assets = []
    
    for asset, data in up_predictions.items():
        # Get metrics with defaults
        weighted_sentiment = data.get('weighted_sentiment_score', 0.0)
        volume_change = data.get('volume_change_24h', 0.0)
        confidence = data.get('confidence', 0.5)
        social_volume = data.get('social_volume', 0)
        
        # Normalize sentiment score to 0-1 range (assuming it's between -1 and 1)
        normalized_sentiment = (weighted_sentiment + 1) / 2
        
        # Normalize volume change (cap at 100% change for extreme values)
        normalized_volume_change = min(max(volume_change, -1), 1)
        normalized_volume_change = (normalized_volume_change + 1) / 2
        
        # Calculate blended score: 70% sentiment + 30% volume change
        blended_score = (0.7 * normalized_sentiment) + (0.3 * normalized_volume_change)
        
        # Apply confidence multiplier
        final_score = blended_score * confidence
        
        ranked_assets.append({
            'asset': asset,
            'final_score': final_score,
            'blended_score': blended_score,
            'prediction': data.get('prediction', 'Unknown'),
            'confidence': confidence,
            'weighted_sentiment_score': weighted_sentiment,
            'social_volume': social_volume,
            'volume_change_24h': volume_change,
            'normalized_sentiment': normalized_sentiment,
            'normalized_volume_change': normalized_volume_change
        })
    
    # Sort by final score (descending)
    ranked_assets.sort(key=lambda x: x['final_score'], reverse=True)
    
    # Return top 10 assets
    top_assets = ranked_assets[:10]
    
    logger.info(f"Top {len(top_assets)} assets ranked successfully")
    
    # Cache results in Redis
    try:
        _cache_results_in_redis(top_assets)
    except Exception as e:
        logger.warning(f"Failed to cache results in Redis: {e}")
    
    return top_assets


def _cache_results_in_redis(top_assets: List[Dict]) -> bool:
    """
    Cache the top investment signals in Redis with TTL.
    
    Args:
        top_assets: List of top ranked assets
        
    Returns:
        True if successful, False otherwise
    """
    try:
        # Connect to Redis
        redis_client = redis.Redis(
            host=REDIS_HOST,
            port=REDIS_PORT,
            db=REDIS_DB,
            decode_responses=True
        )
        
        # Prepare data for JSON serialization
        cache_data = {
            'timestamp': pd.Timestamp.now().isoformat(),
            'signals': top_assets,
            'count': len(top_assets)
        }
        
        # Serialize to JSON
        json_data = json.dumps(cache_data, default=str)
        
        # Store in Redis with TTL
        redis_client.setex(
            'top_investment_signals',
            REDIS_TTL,
            json_data
        )
        
        logger.info(f"Cached {len(top_assets)} signals in Redis (TTL: {REDIS_TTL}s)")
        
        # Also store individual asset signals for quick lookup
        for asset_data in top_assets:
            asset_key = f"signal:{asset_data['asset']}"
            redis_client.setex(
                asset_key,
                REDIS_TTL,
                json.dumps(asset_data, default=str)
            )
        
        redis_client.close()
        return True
        
    except redis.ConnectionError as e:
        logger.error(f"Redis connection error: {e}")
        return False
    except Exception as e:
        logger.error(f"Error caching results in Redis: {e}")
        return False


def format_ranking_output(ranked_assets: List[Dict]) -> str:
    """
    Format the ranked assets into a clean, readable output.
    
    Args:
        ranked_assets: List of ranked asset dictionaries
        
    Returns:
        Formatted string for display
    """
    if not ranked_assets:
        return "No assets to display."
    
    output = "\n" + "=" * 80 + "\n"
    output += "TOP CRYPTO INVESTMENT SIGNALS\n"
    output += "=" * 80 + "\n\n"
    
    for idx, asset in enumerate(ranked_assets, 1):
        output += f"#{idx} - {asset['asset']}\n"
        output += f"   Final Score:          {asset['final_score']:.4f}\n"
        output += f"   Prediction:           {asset['prediction']} (Confidence: {asset['confidence']:.2%})\n"
        output += f"   Sentiment Score:      {asset['weighted_sentiment_score']:.4f}\n"
        output += f"   Social Volume:        {asset['social_volume']:,}\n"
        output += f"   24h Volume Change:    {asset['volume_change_24h']:+.2%}\n"
        output += "-" * 80 + "\n"
    
    return output


def export_ranking_to_csv(ranked_assets: List[Dict], filename: str = "investment_signals.csv"):
    """
    Export ranked assets to a CSV file.
    
    Args:
        ranked_assets: List of ranked asset dictionaries
        filename: Output CSV filename
    """
    if not ranked_assets:
        logger.warning("No assets to export")
        return
    
    df = pd.DataFrame(ranked_assets)
    df.to_csv(filename, index=False)
    logger.info(f"Ranking exported to {filename}")

