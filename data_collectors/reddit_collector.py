"""
Reddit Data Collector

This module handles the collection of cryptocurrency-related posts and comments
from Reddit using the PRAW (Python Reddit API Wrapper) library.

Main Functions:
- Connects to Reddit API using OAuth credentials
- Fetches posts from cryptocurrency-related subreddits
- Extracts relevant metadata (timestamps, scores, comments)
- Filters content based on cryptocurrency keywords
"""

import os
import praw
import pandas as pd
from typing import List, Dict, Optional
from datetime import datetime
import logging

logger = logging.getLogger(__name__)


class RedditCollector:
    """
    Collects cryptocurrency discussions from Reddit.

    This class manages the Reddit API connection and provides methods
    to fetch posts from specified subreddits with cryptocurrency focus.
    """

    def __init__(self):
        """
        Initialize the Reddit collector with API credentials from environment variables.
        """
        client_id = os.getenv("REDDIT_CLIENT_ID")
        client_secret = os.getenv("REDDIT_CLIENT_SECRET")
        user_agent = os.getenv("REDDIT_USER_AGENT")

        if not all([client_id, client_secret, user_agent]):
            logger.error("Reddit API credentials not found in environment variables.")
            raise ValueError("Missing Reddit API credentials in environment variables.")

        self.reddit = praw.Reddit(
            client_id=client_id,
            client_secret=client_secret,
            user_agent=user_agent
        )
        self.subreddits = [
            "CryptoCurrency", "bitcoin", "ethereum", "altcoin", "CryptoMarkets"
        ]
        logger.info("Reddit collector initialized")

    def fetch_hot_discussions(self, crypto_asset: str, limit: int = 50) -> pd.DataFrame:
        """
        Searches the top relevant crypto subreddits for hot discussions.

        Args:
            crypto_asset: The crypto asset to search for (e.g., 'Bitcoin').
            limit: The maximum number of posts to fetch from each subreddit.

        Returns:
            A Pandas DataFrame with columns for raw_text, post_id, subreddit,
            and upvote_score.
        """
        all_posts = []
        try:
            for sub_name in self.subreddits:
                subreddit = self.reddit.subreddit(sub_name)
                # PRAW's search limit is per API call, not total.
                # We can iterate to get more, but for now we honor the limit per sub.
                hot_posts = subreddit.search(query=crypto_asset, sort="hot", limit=limit)

                for post in hot_posts:
                    all_posts.append({
                        "raw_text": f"{post.title} {post.selftext}",
                        "post_id": post.id,
                        "subreddit": post.subreddit.display_name,
                        "upvote_score": post.score,
                    })

            if not all_posts:
                logger.warning(f"No discussions found for '{crypto_asset}' in specified subreddits.")

            return pd.DataFrame(all_posts)

        except Exception as e:
            logger.error(f"An error occurred while fetching from Reddit: {e}")
            return pd.DataFrame()
