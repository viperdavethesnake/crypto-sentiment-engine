"""
X (Twitter) Data Collector

This module handles the collection of cryptocurrency-related posts from X (Twitter)
using the Tweepy library and X API v2.

Main Functions:
- Authenticates with X API using Bearer Token
- Streams real-time cryptocurrency tweets
- Searches historical tweets with crypto keywords
- Extracts engagement metrics and metadata
"""

import os
import tweepy
import pandas as pd
from typing import List, Dict, Optional
from datetime import datetime
import logging

logger = logging.getLogger(__name__)


class XCollector:
    """
    Collects cryptocurrency discussions from X (Twitter).

    This class manages the X API connection and provides methods
    to fetch tweets related to cryptocurrencies.
    """

    def __init__(self):
        """
        Initialize the X collector by loading API keys from environment variables.
        """
        bearer_token = os.getenv("X_BEARER_TOKEN")
        if not bearer_token:
            logger.error("X_BEARER_TOKEN environment variable not set.")
            raise ValueError("X API Bearer Token not found in environment variables.")

        self.client = tweepy.Client(bearer_token=bearer_token)
        logger.info("X collector initialized")

    def fetch_recent_posts(self, crypto_asset_symbol: str, count: int) -> pd.DataFrame:
        """
        Search for recent tweets related to the asset.

        Args:
            crypto_asset_symbol: The symbol of the crypto asset (e.g., 'BTC').
            count: The number of tweets to fetch (max 100).

        Returns:
            A Pandas DataFrame with columns for raw_text, post_id, author_id,
            and author_follower_count.
        
        API Rate Limits:
            X API v2 (Free/Basic Tier): 450 requests per 15 minutes (~30 requests/minute)
            X API v2 (Pro Tier): 900 requests per 15 minutes (~60 requests/minute)
            
            Rate limit headers:
                - X-RateLimit-Limit: Maximum requests in window
                - X-RateLimit-Remaining: Remaining requests in current window
                - X-RateLimit-Reset: Unix timestamp when window resets
            
            HTTP Error Codes:
                - 429 Too Many Requests: Rate limit exceeded
                - 403 Forbidden: Authentication error or suspended account
        
        Rate Limit Strategy:
            This method will be wrapped with exponential_backoff_retry() to automatically
            handle HTTP 429 errors. The retry logic monitors X-RateLimit-Reset header
            to determine optimal retry timing and implements exponential backoff
            (5s, 10s, 20s, 40s, 80s) with a maximum of 5 retry attempts.
            
            Current implementation: Basic error handling with TweepyException catch.
            TODO: Integrate with utils.rate_limiter.exponential_backoff_retry()
        
        Notes:
            - Excludes retweets for cleaner sentiment data
            - Filters for English language tweets only
            - Requires valid X_BEARER_TOKEN in environment variables
        """
        if not 10 <= count <= 100:
            count = 100
            logger.warning("Count must be between 10 and 100. Defaulting to 100.")

        query = f'"{crypto_asset_symbol}" OR "${crypto_asset_symbol}" lang:en -is:retweet'
        
        try:
            response = self.client.search_recent_tweets(
                query,
                max_results=count,
                tweet_fields=["author_id", "public_metrics"],
                user_fields=["public_metrics"],
                expansions=["author_id"]
            )

            tweets = response.data or []
            users = {user["id"]: user for user in response.includes.get("users", [])}
            
            data = []
            for tweet in tweets:
                author = users.get(tweet.author_id)
                follower_count = author.public_metrics.get("followers_count", 0) if author and hasattr(author, 'public_metrics') else 0

                data.append({
                    "raw_text": tweet.text,
                    "post_id": tweet.id,
                    "author_id": tweet.author_id,
                    "author_follower_count": follower_count,
                })
            
            return pd.DataFrame(data)

        except tweepy.errors.TweepyException as e:
            logger.error(f"Error fetching tweets from X API: {e}")
            return pd.DataFrame()
    
    def stream_crypto_tweets(self, crypto_symbols: List[str]) -> None:
        """
        Stream real-time tweets mentioning specific cryptocurrencies.
        
        Args:
            crypto_symbols: List of cryptocurrency symbols to track
        """
        # Implementation will be added
        pass
