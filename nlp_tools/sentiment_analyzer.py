"""
Sentiment Analyzer

This module performs sentiment analysis on cryptocurrency-related text using
transformer models from Hugging Face.

Main Functions:
- Loads pre-trained sentiment models (FinBERT or similar)
- Analyzes sentiment of individual posts/tweets
- Aggregates sentiment scores over time periods
- Detects specific crypto-related emotions (FOMO, FUD, etc.)
"""

from transformers import pipeline
import torch
from typing import Dict
import logging

logger = logging.getLogger(__name__)


class FinBertsAnalyzer:
    """
    Analyzes sentiment in cryptocurrency-related text using FinBERT.

    Uses the pre-trained FinBERT model from Hugging Face to classify
    text sentiment as positive, negative, or neutral.
    """

    def __init__(self, model_name: str = "ProsusAI/finbert"):
        """
        Initialize the sentiment analyzer with the FinBERT model.

        Args:
            model_name: Hugging Face model identifier for FinBERT.
        """
        try:
            self.sentiment_pipeline = pipeline(
                "sentiment-analysis",
                model=model_name,
                tokenizer=model_name
            )
            logger.info(f"FinBERT sentiment analyzer initialized with {model_name}")
        except Exception as e:
            logger.error(f"Failed to load FinBERT model: {e}")
            raise

    def analyze(self, cleaned_text: str) -> Dict[str, any]:
        """
        Analyzes the sentiment of a given text.

        Args:
            cleaned_text: The preprocessed text to analyze.

        Returns:
            A dictionary with the sentiment classification,
            e.g., {'label': 'positive', 'score': 0.95}.
            Returns an error message for invalid input.
        """
        if not isinstance(cleaned_text, str) or len(cleaned_text.split()) < 2:
            logger.warning(f"Invalid input for sentiment analysis: '{cleaned_text}'")
            return {'label': 'error', 'score': 0.0, 'message': 'Input must be a string with at least 2 words.'}

        try:
            # The pipeline returns a list with a single dictionary
            result = self.sentiment_pipeline(cleaned_text)
            return result[0]
        except Exception as e:
            logger.error(f"Error during sentiment analysis for text '{cleaned_text[:50]}...': {e}")
            return {'label': 'error', 'score': 0.0, 'message': str(e)}
