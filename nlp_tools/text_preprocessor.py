"""
Text Preprocessor

This module handles text preprocessing for cryptocurrency-related content,
preparing it for sentiment analysis and other NLP tasks.

Main Functions:
- Cleans social media text (removes URLs, handles emojis)
- Normalizes cryptocurrency symbols and slang
- Tokenizes text appropriately for analysis
- Handles multilingual content
"""

import re
import string
from typing import List, Optional, Set
import logging

logger = logging.getLogger(__name__)

# Using a set for faster lookups
COMMON_ENGLISH_STOP_WORDS = {
    'a', 'an', 'the', 'in', 'on', 'at', 'for', 'to', 'of', 'by', 'with', 'is', 'am', 'are', 'was', 'were', 'be', 'being', 'been'
}
CRYPTO_SPECIFIC_STOP_WORDS = {
    'coin', 'crypto', 'token', 'blockchain', 'btc', 'eth', 'altcoin', 'hodl', 'moon', 'pump', 'dump', 'fud', 'fomo', 'whale'
}

class TextPreprocessor:
    """
    Preprocesses text data for NLP analysis.

    Specialized for handling cryptocurrency-related text from social media,
    including specific slang, symbols, and formatting.
    """

    def __init__(self):
        """Initialize the text preprocessor with crypto-specific patterns."""
        self.url_pattern = re.compile(r'https?://\S+|www\.\S+')
        self.emoji_pattern = re.compile(
            "["
            "\U0001F600-\U0001F64F"  # emoticons
            "\U0001F300-\U0001F5FF"  # symbols & pictographs
            "\U0001F680-\U0001F6FF"  # transport & map symbols
            "\U0001F1E0-\U0001F1FF"  # flags (iOS)
            "\U00002702-\U000027B0"
            "\U000024C2-\U0001F251"
            "]+",
            flags=re.UNICODE,
        )
        self.stop_words = COMMON_ENGLISH_STOP_WORDS.union(CRYPTO_SPECIFIC_STOP_WORDS)
        logger.info("Text preprocessor initialized")

    def clean_and_tokenize(self, raw_text: str) -> str:
        """
        Performs URL removal, emoji stripping, lowercasing, and removal of
        common English and crypto-specific stop words.

        Args:
            raw_text: The input string to clean.

        Returns:
            A single cleaned string ready for sentiment analysis.
        """
        # 1. Remove URLs
        text = self.url_pattern.sub('', raw_text)

        # 2. Remove Emojis
        text = self.emoji_pattern.sub('', text)

        # 3. Lowercasing
        text = text.lower()

        # 4. Remove punctuation
        text = text.translate(str.maketrans('', '', string.punctuation))
        
        # 5. Tokenize and remove stop words
        words = text.split()
        cleaned_words = [word for word in words if word not in self.stop_words and len(word) > 1]

        return " ".join(cleaned_words)
    
    def extract_crypto_symbols(self, text: str) -> List[str]:
        """
        Extract cryptocurrency symbols from text.
        
        Args:
            text: Text to search for crypto symbols
            
        Returns:
            List of detected cryptocurrency symbols
        """
        # Implementation will be added
        pass
    
    def _compile_crypto_patterns(self) -> Dict[str, re.Pattern]:
        """Compile regex patterns for cryptocurrency-specific terms."""
        # Implementation will be added
        pass
