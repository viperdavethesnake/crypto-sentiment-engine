#!/usr/bin/env python3
"""
Generate Temporary Investment Signals

Creates investment signals based on current sentiment data and real multi-source prices
while we wait for enough historical data to run LSTM predictions.
"""

import pandas as pd
import os
import logging
from datetime import datetime
from clickhouse_driver import Client
from data_collectors.multi_source_price_manager import MultiSourcePriceManager

logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)


def generate_temp_investment_signals():
    """Generate temporary investment signals from current sentiment data."""
    
    try:
        # Connect to ClickHouse
        client = Client(
            host=os.getenv('CLICKHOUSE_HOST', 'localhost'),
            port=int(os.getenv('CLICKHOUSE_PORT', 9000)),
            database=os.getenv('CLICKHOUSE_DATABASE', 'crypto101'),
            user=os.getenv('CH_USER', 'click'),
            password=os.getenv('CH_PASSWORD', 'house')
        )
        
        # Get recent sentiment data (last 24 hours)
        query = """
        SELECT 
            asset_symbol,
            COUNT(*) as social_volume,
            AVG(sentiment_score) as avg_sentiment,
            AVG(polarity_score) as avg_polarity,
            AVG(weighted_score) as weighted_sentiment_score,
            MAX(timestamp) as latest_update
        FROM sentiment_data 
        WHERE timestamp >= now() - INTERVAL 24 HOUR
        GROUP BY asset_symbol 
        HAVING COUNT(*) >= 10  -- At least 10 posts
        ORDER BY weighted_sentiment_score DESC, social_volume DESC
        """
        
        result = client.execute(query)
        client.disconnect()
        
        if not result:
            logger.warning("No recent sentiment data found")
            return
        
        # Initialize multi-source price manager
        config_path = 'price_sources_config.json'
        price_manager = MultiSourcePriceManager(config_file=config_path)
        
        # Process results
        signals = []
        
        for row in result:
            asset_symbol = row[0]
            social_volume = row[1]
            avg_sentiment = row[2]
            avg_polarity = row[3]
            weighted_sentiment_score = row[4]
            latest_update = row[5]
            
            try:
                # Get real validated price
                current_price, metadata = price_manager.get_current_price(asset_symbol, validate=True)
                
                # Calculate confidence based on sentiment and volume
                # Higher sentiment + higher volume = higher confidence
                volume_factor = min(social_volume / 100, 1.0)  # Cap at 1.0
                sentiment_factor = (weighted_sentiment_score + 1) / 2  # Normalize -1,1 to 0,1
                confidence = (sentiment_factor * 0.7 + volume_factor * 0.3) * 100  # 0-100%
                
                # Determine prediction based on weighted sentiment
                prediction = "Up" if weighted_sentiment_score > 0 else "Down"
                
                # Calculate target and stop loss (simple strategy)
                if confidence >= 70:
                    target_percent = 15  # 15% target for high confidence
                    stop_percent = 8     # 8% stop loss
                elif confidence >= 60:
                    target_percent = 10  # 10% target for medium confidence
                    stop_percent = 5     # 5% stop loss
                else:
                    target_percent = 5   # 5% target for low confidence
                    stop_percent = 3     # 3% stop loss
                
                target_price = current_price * (1 + target_percent/100)
                stop_loss = current_price * (1 - stop_percent/100)
                
                signals.append({
                    'asset': asset_symbol,
                    'prediction': prediction,
                    'confidence': confidence / 100,  # 0-1 scale for compatibility
                    'weighted_sentiment_score': weighted_sentiment_score,
                    'social_volume': social_volume,
                    'current_price': current_price,
                    'target_price': target_price,
                    'stop_loss': stop_loss,
                    'price_sources': metadata['sources_used'],
                    'price_confidence': metadata['validation_result']['confidence'],
                    'latest_update': latest_update,
                    'signal_strength': 'STRONG' if confidence >= 70 else 'MODERATE' if confidence >= 60 else 'WEAK',
                    'recommendation': f"{'BUY' if prediction == 'Up' else 'SELL'} {asset_symbol}",
                    'reasoning': f"Sentiment: {weighted_sentiment_score:.2f}, Volume: {social_volume} posts, Price: ${current_price:.4f} (validated)"
                })
                
                logger.info(f"✅ {asset_symbol}: {prediction} at {confidence:.1f}% confidence (${current_price:.4f})")
                
            except Exception as e:
                logger.warning(f"❌ Failed to get price for {asset_symbol}: {e}")
                continue
        
        if not signals:
            logger.error("No signals generated")
            return
        
        # Sort by confidence descending
        signals.sort(key=lambda x: x['confidence'], reverse=True)
        
        # Create DataFrame and save to CSV
        df = pd.DataFrame(signals)
        df.to_csv('investment_signals.csv', index=False)
        
        logger.info(f"✅ Generated {len(signals)} investment signals")
        logger.info(f"📊 Top signal: {signals[0]['asset']} ({signals[0]['confidence']*100:.1f}% confidence)")
        logger.info(f"💾 Saved to investment_signals.csv")
        
        # Print summary
        print("\n🎯 TEMPORARY INVESTMENT SIGNALS GENERATED")
        print("=" * 50)
        print("Based on real sentiment data + validated multi-source prices")
        print(f"Generated: {datetime.now().strftime('%Y-%m-%d %H:%M:%S')}")
        print(f"Signals: {len(signals)}")
        print(f"Top 3:")
        for i, signal in enumerate(signals[:3], 1):
            print(f"  {i}. {signal['asset']}: {signal['prediction']} ({signal['confidence']*100:.1f}% confidence)")
        print("=" * 50)
        
    except Exception as e:
        logger.error(f"Error generating signals: {e}")
        raise


if __name__ == "__main__":
    generate_temp_investment_signals()
