"""
Sentiment Pipeline Orchestrator

This module orchestrates the entire crypto sentiment analysis pipeline,
from data collection to storage in ClickHouse analytical database.
"""

import pandas as pd
from datetime import datetime
import logging
from typing import List, Dict
import os

from data_collectors.reddit_collector import RedditCollector
from data_collectors.x_collector import XCollector
from nlp_tools.text_preprocessor import TextPreprocessor
from nlp_tools.sentiment_analyzer import FinBertsAnalyzer
from analysis.hype_scorer import HypeScorer
from main_pipeline.clickhouse_store import ClickHouseDataStore

logger = logging.getLogger(__name__)


class SentimentPipeline:
    """
    Orchestrates the entire sentiment analysis flow for cryptocurrencies.
    
    This class manages the end-to-end process from data collection
    through analysis to ClickHouse storage.
    """
    
    def __init__(self, clickhouse_host: str = None, clickhouse_port: int = None):
        """
        Initialize the sentiment pipeline with ClickHouse storage.
        
        Args:
            clickhouse_host: ClickHouse server host (optional, uses env var or default)
            clickhouse_port: ClickHouse server port (optional, uses env var or default)
        """
        self.reddit_collector = RedditCollector()
        self.x_collector = XCollector()
        self.preprocessor = TextPreprocessor()
        self.sentiment_analyzer = FinBertsAnalyzer()
        self.hype_scorer = HypeScorer()
        
        # Initialize ClickHouse data store
        self.datastore = ClickHouseDataStore(
            host=clickhouse_host,
            port=clickhouse_port
        )
        
        logger.info("Sentiment pipeline initialized with ClickHouse backend")
    
    def run(self, crypto_symbols: List[str]):
        """
        Run the complete sentiment analysis pipeline for given crypto symbols.
        
        Args:
            crypto_symbols: List of cryptocurrency symbols to analyze
        """
        for symbol in crypto_symbols:
            logger.info(f"Processing sentiment for {symbol}")
            
            try:
                # 1. Collect data from Reddit and X
                reddit_df = self.reddit_collector.fetch_hot_discussions(symbol)
                x_df = self.x_collector.fetch_recent_posts(symbol, count=100)
                
                # Add source column
                reddit_df['source'] = 'reddit'
                x_df['source'] = 'x'
                
                # Ensure consistent column names
                reddit_df['author_follower_count'] = 0  # Reddit doesn't have followers
                x_df['upvote_score'] = 0  # X doesn't have upvotes
                
                # Combine data
                combined_df = pd.concat([reddit_df, x_df], ignore_index=True)
                
                if combined_df.empty:
                    logger.warning(f"No data found for {symbol}")
                    continue
                
                # 2. Preprocess and analyze sentiment
                results = []
                for idx, row in combined_df.iterrows():
                    # Clean text with automatic truncation for FinBERT
                    cleaned_text = self.preprocessor.clean_and_tokenize_with_truncation(row['raw_text'])
                    
                    # Analyze sentiment
                    sentiment_result = self.sentiment_analyzer.analyze(cleaned_text)
                    
                    # Convert sentiment to polarity score
                    polarity_score = self._sentiment_to_polarity(sentiment_result)
                    
                    result = {
                        'asset': symbol,
                        'timestamp': datetime.now(),
                        'source': row['source'],
                        'raw_text': row['raw_text'],
                        'cleaned_text': cleaned_text,
                        'sentiment_label': sentiment_result.get('label', 'neutral'),
                        'sentiment_score': sentiment_result.get('score', 0.0),
                        'polarity_score': polarity_score,
                        'author_follower_count': row.get('author_follower_count', 0),
                        'upvote_score': row.get('upvote_score', 0),
                        'post_id': row.get('post_id', ''),
                        'subreddit': row.get('subreddit', '')
                    }
                    results.append(result)
                
                # Convert to DataFrame for scoring
                results_df = pd.DataFrame(results)
                
                # 3. Calculate hype scores
                hype_scores = self.hype_scorer.calculate_weighted_score(results_df)
                
                # Add scores to results
                for result in results:
                    result['weighted_score'] = hype_scores['weighted_avg_polarity_score']
                    result['social_volume'] = hype_scores['total_social_volume']
                
                # 4. Store in ClickHouse
                self.datastore.insert_sentiment_data(results)
                
                logger.info(f"Completed processing for {symbol}: {len(results)} posts analyzed")
                
            except Exception as e:
                logger.error(f"Error processing {symbol}: {e}")
                continue
    
    def _sentiment_to_polarity(self, sentiment_result: Dict) -> float:
        """
        Convert sentiment classification to polarity score.
        
        Args:
            sentiment_result: Sentiment analysis result
            
        Returns:
            Polarity score between -1 and 1
        """
        label = sentiment_result.get('label', 'neutral').lower()
        score = sentiment_result.get('score', 0.5)
        
        if label == 'positive':
            return score
        elif label == 'negative':
            return -score
        else:  # neutral
            return 0.0
    
    def get_sentiment_summary(self, asset: str, hours: int = 24) -> Dict:
        """
        Get sentiment summary for an asset from ClickHouse.
        
        Args:
            asset: Asset symbol
            hours: Time window in hours
            
        Returns:
            Dictionary with sentiment metrics
        """
        return self.datastore.get_aggregated_sentiment(asset, hours)
    
    def close(self):
        """Close the ClickHouse connection."""
        self.datastore.close()
