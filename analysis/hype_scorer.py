"""
Hype Scorer

This module calculates hype scores for cryptocurrencies based on sentiment analysis,
engagement metrics, and discussion volume.

Main Functions:
- Combines sentiment scores with engagement metrics
- Normalizes scores across different platforms
- Tracks hype momentum and velocity
- Identifies potential pump-and-dump patterns
"""

import pandas as pd
import numpy as np
from typing import Dict, Tuple
import logging

logger = logging.getLogger(__name__)


class HypeScorer:
    """
    Calculates cryptocurrency hype scores from sentiment and engagement data.

    Combines multiple signals to create a unified hype score that indicates
    market excitement and potential price movements.
    """

    def calculate_weighted_score(self, df: pd.DataFrame) -> Dict[str, float]:
        """
        Calculates Total Social Volume and Weighted Average Polarity Score.

        A weight of 2.5x is applied to posts from X authors with >50k
        followers and Reddit posts with >500 upvotes.

        Args:
            df: A combined DataFrame of Reddit and X data. Expected columns:
                'source' ('reddit' or 'x'), 'polarity_score',
                'author_follower_count' (for x), 'upvote_score' (for reddit).

        Returns:
            A dictionary containing 'total_social_volume' and
            'weighted_avg_polarity_score'.
        """
        if df.empty:
            return {
                "total_social_volume": 0,
                "weighted_avg_polarity_score": 0.0,
            }

        # 1. Calculate Total Social Volume
        total_social_volume = len(df)

        # 2. Calculate Weighted Average Polarity Score
        weights = pd.Series(1.0, index=df.index)

        # Condition for X posts
        x_condition = (df['source'].str.lower() == 'x') & (df['author_follower_count'] > 50000)

        # Condition for Reddit posts
        reddit_condition = (df['source'].str.lower() == 'reddit') & (df['upvote_score'] > 500)

        # Apply weights where conditions are met
        weights[x_condition | reddit_condition] = 2.5

        # Calculate weighted polarity score
        weighted_sum = (df['polarity_score'] * weights).sum()
        total_weight = weights.sum()

        weighted_avg_polarity_score = weighted_sum / total_weight if total_weight > 0 else 0.0

        return {
            "total_social_volume": total_social_volume,
            "weighted_avg_polarity_score": weighted_avg_polarity_score,
        }
