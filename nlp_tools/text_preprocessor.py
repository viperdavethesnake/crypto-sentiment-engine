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
from typing import Dict, List, Optional, Set
import logging
from transformers import AutoTokenizer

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

    def __init__(self, model_name: str = "ProsusAI/finbert", max_tokens: int = 512):
        """
        Initialize the text preprocessor with crypto-specific patterns and tokenizer.
        
        Args:
            model_name: Hugging Face model name for tokenization
            max_tokens: Maximum number of tokens to allow (default 512 for FinBERT)
        """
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
        self.max_tokens = max_tokens
        
        # Initialize tokenizer for accurate token counting
        try:
            self.tokenizer = AutoTokenizer.from_pretrained(model_name)
            logger.info(f"Text preprocessor initialized with {model_name} tokenizer (max_tokens={max_tokens})")
        except Exception as e:
            logger.warning(f"Could not load tokenizer {model_name}: {e}. Using word-based truncation.")
            self.tokenizer = None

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
    
    def truncate_to_max_tokens(self, text: str) -> str:
        """
        Truncate text to fit within the maximum token limit for the model.
        
        Args:
            text: Input text to truncate
            
        Returns:
            Truncated text that fits within max_tokens limit
        """
        if not text or not text.strip():
            return text
            
        # If no tokenizer available, use simple word-based truncation
        if self.tokenizer is None:
            words = text.split()
            # Rough estimate: 1.3 words per token for English
            max_words = int(self.max_tokens * 0.75)
            if len(words) <= max_words:
                return text
            truncated_words = words[:max_words]
            logger.info(f"Truncated text from {len(words)} to {len(truncated_words)} words (tokenizer unavailable)")
            return " ".join(truncated_words)
        
        # Use tokenizer for accurate token counting
        try:
            # Tokenize the text
            tokens = self.tokenizer.encode(text, add_special_tokens=False)
            
            # Account for special tokens that will be added by the model (typically 2: [CLS] and [SEP])
            max_tokens_for_text = self.max_tokens - 2
            
            if len(tokens) <= max_tokens_for_text:
                return text
                
            # Truncate tokens and decode back to text
            truncated_tokens = tokens[:max_tokens_for_text]
            truncated_text = self.tokenizer.decode(truncated_tokens, skip_special_tokens=True)
            
            logger.info(f"Truncated text from {len(tokens)} to {len(truncated_tokens)} tokens (accounting for special tokens)")
            return truncated_text
            
        except Exception as e:
            logger.warning(f"Error during tokenization, falling back to word-based truncation: {e}")
            # Fallback to word-based truncation
            words = text.split()
            max_words = int(self.max_tokens * 0.75)
            if len(words) <= max_words:
                return text
            truncated_words = words[:max_words]
            return " ".join(truncated_words)
    
    def clean_and_tokenize_with_truncation(self, raw_text: str) -> str:
        """
        Clean and tokenize text with automatic truncation to fit model limits.
        
        Args:
            raw_text: The input string to clean and truncate.
            
        Returns:
            A cleaned and truncated string ready for sentiment analysis.
        """
        # First clean the text
        cleaned_text = self.clean_and_tokenize(raw_text)
        
        # Then truncate if necessary
        truncated_text = self.truncate_to_max_tokens(cleaned_text)
        
        return truncated_text
    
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
