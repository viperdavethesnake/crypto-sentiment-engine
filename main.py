"""
Main Entry Point for Crypto Sentiment Engine

This module provides the main entry point for running the crypto sentiment
analysis pipeline from the command line.
"""

import logging
from typing import List, Dict
import pandas as pd

from main_pipeline.pipeline import SentimentPipeline
from main_pipeline.clickhouse_store import ClickHouseDataStore
from prediction.feature_engineer import prepare_lstm_features, load_features_from_parquet
from prediction.lstm_model import LSTMSignalGenerator
from prediction.backtester import Backtester
from main_pipeline.investment_ranker import rank_assets, format_ranking_output, export_ranking_to_csv
from analysis.trend_analyzer import detect_sentiment_drift
from utils.monitoring import check_pipeline_health

# Configure logging
logging.basicConfig(
    level=logging.INFO,
    format='%(asctime)s - %(name)s - %(levelname)s - %(message)s'
)
logger = logging.getLogger(__name__)


def get_sentiment_summary(asset: str, clickhouse_host: str = None) -> Dict[str, float]:
    """
    Get the latest sentiment summary for an asset from ClickHouse.
    
    Args:
        asset: Cryptocurrency symbol
        clickhouse_host: Optional ClickHouse host
        
    Returns:
        Dictionary with sentiment metrics
    """
    try:
        datastore = ClickHouseDataStore(host=clickhouse_host)
        
        # Get 24-hour aggregated data
        metrics = datastore.get_aggregated_sentiment(asset, hours=24)
        
        # Get 48-hour data for volume change calculation
        metrics_48h = datastore.get_aggregated_sentiment(asset, hours=48)
        
        datastore.close()
        
        # Calculate volume change
        volume_24h = metrics.get('total_volume', 0)
        volume_48h = metrics_48h.get('total_volume', 0)
        volume_change = ((volume_24h - volume_48h / 2) / (volume_48h / 2)) if volume_48h > 0 else 0.0
        
        return {
            'weighted_sentiment_score': metrics.get('avg_weighted_score', 0.0),
            'social_volume': metrics.get('total_volume', 0),
            'volume_change_24h': volume_change
        }
        
    except Exception as e:
        logger.error(f"Error getting sentiment summary for {asset}: {e}")
        return {
            'weighted_sentiment_score': 0.0,
            'social_volume': 0,
            'volume_change_24h': 0.0
        }


def main():
    """
    Main execution function for the crypto sentiment engine.
    
    This function:
    0. Performs MLOps health checks
    1. Initializes the system
    2. Executes the SentimentPipeline for major crypto assets
    3. Generates LSTM predictions with backtesting validation
    4. Detects model drift and triggers retraining if needed
    5. Ranks assets using the investment ranker
    6. Prints the final top 10 ranked investment signals
    """
    logger.info("=" * 80)
    logger.info("CRYPTO SENTIMENT ENGINE - STARTING")
    logger.info("=" * 80)
    
    # Step 0: MLOps Health Checks
    logger.info("\n[STEP 0/6] MLOps Health Checks...")
    health_status = check_pipeline_health(max_data_age_hours=6)
    if not health_status.is_healthy:
        logger.critical("Pipeline health checks failed! Review errors and fix before continuing.")
        logger.critical(f"Errors: {health_status.errors}")
        # Continue execution but log warning
        logger.warning("Proceeding despite health check failures (development mode)")
    
    # List of major crypto assets to analyze
    crypto_assets = [
        'Bitcoin', 'Ethereum', 'BNB', 'Cardano', 'Solana',
        'XRP', 'Polkadot', 'Dogecoin', 'Avalanche', 'Polygon',
        'Chainlink', 'Litecoin', 'Uniswap', 'Cosmos', 'Algorand',
        'Stellar', 'VeChain', 'Filecoin', 'Tron', 'Monero'
    ]
    
    logger.info(f"\nAnalyzing {len(crypto_assets)} cryptocurrency assets...")
    
    # Step 1: Run the sentiment pipeline
    logger.info("\n[STEP 1/6] Running Sentiment Analysis Pipeline...")
    try:
        pipeline = SentimentPipeline()
        pipeline.run(crypto_assets)
        logger.info("✓ Sentiment analysis completed")
    except Exception as e:
        logger.error(f"✗ Sentiment analysis failed: {e}")
        logger.info("Continuing with existing data...")
    
    # Step 2: Generate LSTM predictions with backtesting validation
    logger.info("\n[STEP 2/6] Generating LSTM Predictions with Backtesting...")
    prediction_results = {}
    backtester = Backtester(validation_days=30)
    
    lstm_generator = LSTMSignalGenerator(sequence_length=12, hidden_dim=64, num_layers=2)
    
    # MLOps: Track drift detection and retraining triggers
    drift_detected_assets = []
    low_sharpe_assets = []
    retraining_triggered = False
    
    for asset in crypto_assets:
        try:
            # Prepare features
            features_df = prepare_lstm_features(asset, save_to_parquet=True)
            
            if features_df.empty:
                logger.warning(f"No features available for {asset}, skipping...")
                continue
            
            # Train model (in production, you'd load a pre-trained model)
            logger.info(f"Training model for {asset}...")
            metrics = lstm_generator.train_model(features_df, epochs=20, batch_size=16)
            
            if 'error' not in metrics:
                # Make prediction
                prediction = lstm_generator.predict_signal(features_df)
                
                # Get sentiment summary
                sentiment_summary = get_sentiment_summary(asset)
                
                # Combine results
                prediction_results[asset] = {
                    'prediction': prediction.get('prediction', 'Unknown'),
                    'confidence': prediction.get('confidence', 0.5),
                    'weighted_sentiment_score': sentiment_summary['weighted_sentiment_score'],
                    'social_volume': sentiment_summary['social_volume'],
                    'volume_change_24h': sentiment_summary['volume_change_24h']
                }
                
                logger.info(f"✓ {asset}: {prediction.get('prediction')} "
                          f"(confidence: {prediction.get('confidence', 0):.2%})")
                
                # Backtesting validation (30-day validation period)
                logger.info(f"Running backtest for {asset} (confidence threshold: 0.75)...")
                try:
                    # Load latest parquet features for backtesting
                    backtest_features = load_features_from_parquet(asset)
                    
                    if not backtest_features.empty:
                        # Create predictions DataFrame with both prediction and confidence
                        predictions_df = pd.DataFrame({
                            'prediction': [prediction.get('prediction', 'Unknown')] * len(backtest_features),
                            'confidence': [prediction.get('confidence', 0.5)] * len(backtest_features)
                        })
                        
                        # Run backtest with Strong Up strategy (confidence > 0.75, hold 48h)
                        backtest_result = backtester.run(
                            f"data/features/{asset}_latest.parquet",
                            predictions=predictions_df
                        )
                        
                        if backtest_result:
                            logger.info(f"Backtest Results for {asset}:")
                            logger.info(f"  - Total Return: {backtest_result.total_return:.2%}")
                            logger.info(f"  - Annualized Sharpe: {backtest_result.annualized_sharpe:.2f}")
                            logger.info(f"  - Max Drawdown: {backtest_result.max_drawdown:.2%}")
                            logger.info(f"  - Win Rate: {backtest_result.win_rate:.2%}")
                            
                            # Store backtest metrics
                            prediction_results[asset]['sharpe_ratio'] = backtest_result.annualized_sharpe
                            prediction_results[asset]['max_drawdown'] = backtest_result.max_drawdown
                            
                            # Check if Sharpe Ratio is below threshold
                            if backtest_result.annualized_sharpe < 0.4:
                                logger.warning(
                                    f"⚠️ {asset}: Sharpe Ratio ({backtest_result.annualized_sharpe:.2f}) "
                                    f"below threshold (0.4) - Model may need retraining"
                                )
                                low_sharpe_assets.append(asset)
                        else:
                            logger.warning(f"Backtesting failed for {asset}")
                except Exception as backtest_error:
                    logger.error(f"Backtest error for {asset}: {backtest_error}")
            else:
                logger.warning(f"✗ {asset}: Training failed")
                
        except Exception as e:
            logger.error(f"✗ Error processing {asset}: {e}")
            continue
    
    logger.info(f"\nCompleted predictions for {len(prediction_results)} assets")
    
    # Step 3: Model Drift Detection
    logger.info("\n[STEP 3/6] Model Drift Detection...")
    try:
        # Check for drift across all assets or specific ones
        drift_detected = detect_sentiment_drift(asset=None)  # Check all assets
        
        if drift_detected:
            drift_detected_assets.append("ALL_ASSETS")
            logger.critical("⚠️ Sentiment drift detected across portfolio!")
    except Exception as e:
        logger.error(f"Error during drift detection: {e}")
    
    # Step 4: Automated Retraining Trigger (MLOps Loop)
    logger.info("\n[STEP 4/6] MLOps Automated Retraining Decision...")
    
    # Decision logic: Retrain if Sharpe < 0.4 OR drift detected
    should_retrain = len(low_sharpe_assets) > 0 or len(drift_detected_assets) > 0
    
    if should_retrain:
        logger.critical("=" * 60)
        logger.critical("🔄 AUTOMATED RETRAINING TRIGGERED 🔄")
        logger.critical("=" * 60)
        
        if low_sharpe_assets:
            logger.critical(f"Reason 1: Low Sharpe Ratio detected for {len(low_sharpe_assets)} assets:")
            for asset in low_sharpe_assets[:5]:  # Show first 5
                logger.critical(f"  - {asset}")
        
        if drift_detected_assets:
            logger.critical(f"Reason 2: Sentiment drift detected for: {drift_detected_assets}")
        
        logger.critical("\nRetraining Strategy:")
        logger.critical("  1. Loading all available Parquet features from data/features/")
        logger.critical("  2. Retraining LSTM model with extended epochs (50)")
        logger.critical("  3. Saving updated model to data/models/")
        
        # Trigger retraining for affected assets
        for asset in set(low_sharpe_assets + [a for a in drift_detected_assets if a != "ALL_ASSETS"]):
            try:
                logger.info(f"Retraining model for {asset}...")
                
                # Load features
                features_df = load_features_from_parquet(asset)
                
                if not features_df.empty:
                    # Retrain with more epochs
                    lstm_generator_retrain = LSTMSignalGenerator(
                        sequence_length=12,
                        hidden_dim=64,
                        num_layers=2
                    )
                    
                    retrain_metrics = lstm_generator_retrain.train_model(
                        features_df,
                        epochs=50,  # Extended training
                        batch_size=16
                    )
                    
                    if 'error' not in retrain_metrics:
                        # Save retrained model
                        lstm_generator_retrain.save_model(f"data/models/lstm_{asset}_retrained.pth")
                        logger.info(f"✓ Retrained model saved for {asset}")
                        retraining_triggered = True
                    else:
                        logger.error(f"✗ Retraining failed for {asset}")
                else:
                    logger.warning(f"No features available for retraining {asset}")
                    
            except Exception as retrain_error:
                logger.error(f"Error retraining {asset}: {retrain_error}")
        
        logger.critical("=" * 60)
        logger.critical(f"Retraining Status: {'✓ COMPLETED' if retraining_triggered else '✗ FAILED'}")
        logger.critical("=" * 60)
    else:
        logger.info("✓ No retraining required - all models performing within acceptable parameters")
    
    # Step 5: Rank assets
    logger.info("\n[STEP 5/6] Ranking Investment Opportunities...")
    try:
        ranked_assets = rank_assets(prediction_results)
        logger.info(f"✓ Ranked {len(ranked_assets)} assets")
    except Exception as e:
        logger.error(f"✗ Ranking failed: {e}")
        return
    
    # Step 6: Display results
    logger.info("\n[STEP 6/6] Final Investment Signals...")
    
    if ranked_assets:
        # Print formatted output
        output = format_ranking_output(ranked_assets)
        print(output)
        
        # Export to CSV
        try:
            export_ranking_to_csv(ranked_assets)
            logger.info("✓ Results exported to investment_signals.csv")
        except Exception as e:
            logger.warning(f"Could not export CSV: {e}")
    else:
        logger.warning("No ranked assets to display")
    
    logger.info("\n" + "=" * 80)
    logger.info("CRYPTO SENTIMENT ENGINE - COMPLETED")
    logger.info("=" * 80)
    
    # Final MLOps Summary
    if retraining_triggered or len(low_sharpe_assets) > 0 or len(drift_detected_assets) > 0:
        logger.info("\nMLOps Summary:")
        logger.info(f"  - Assets with low Sharpe: {len(low_sharpe_assets)}")
        logger.info(f"  - Assets with drift detected: {len(drift_detected_assets)}")
        logger.info(f"  - Retraining triggered: {retraining_triggered}")
        logger.info(f"  - Recommendation: {'Monitor retrained models' if retraining_triggered else 'Continue monitoring'}")


if __name__ == "__main__":
    main()
