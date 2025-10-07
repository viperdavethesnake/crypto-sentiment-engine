"""
Abstract Base Class for Price Data Sources

This module defines the interface that all price data sources must implement
to ensure consistent behavior across different market data providers.
"""

from abc import ABC, abstractmethod
import pandas as pd
from typing import Dict, List, Optional
from datetime import datetime, timedelta
import logging

logger = logging.getLogger(__name__)


class PriceDataSource(ABC):
    """
    Abstract base class for all price data sources.
    
    All price data providers (Binance, CoinGecko, Kraken, etc.) must implement
    this interface to ensure consistent behavior and enable seamless fallback
    between different data sources.
    """
    
    def __init__(self, name: str, priority: int = 100):
        """
        Initialize the price data source.
        
        Args:
            name: Human-readable name of the data source
            priority: Priority level (lower = higher priority, 1 = highest)
        """
        self.name = name
        self.priority = priority
        self.is_healthy = True
        self.last_error = None
        self.success_count = 0
        self.error_count = 0
    
    @abstractmethod
    def get_historical_data(self, symbol: str, days: int = 7, interval: str = '4h') -> pd.DataFrame:
        """
        Get historical OHLCV data for a cryptocurrency.
        
        Args:
            symbol: Cryptocurrency symbol (e.g., 'BTC', 'ETH')
            days: Number of days of historical data to retrieve
            interval: Data interval ('1h', '4h', '1d', etc.)
            
        Returns:
            DataFrame with columns: timestamp, open, high, low, close, volume
            
        Raises:
            Exception: If data cannot be retrieved
        """
        pass
    
    @abstractmethod
    def get_current_price(self, symbol: str) -> float:
        """
        Get current price for a cryptocurrency.
        
        Args:
            symbol: Cryptocurrency symbol (e.g., 'BTC', 'ETH')
            
        Returns:
            Current price in USD
            
        Raises:
            Exception: If price cannot be retrieved
        """
        pass
    
    @abstractmethod
    def normalize_symbol(self, symbol: str) -> str:
        """
        Convert a standard symbol to the format used by this data source.
        
        Args:
            symbol: Standard cryptocurrency symbol (e.g., 'Bitcoin', 'Ethereum')
            
        Returns:
            Symbol in the format expected by this data source
        """
        pass
    
    def validate_ohlcv_data(self, data: pd.DataFrame) -> bool:
        """
        Validate OHLCV data quality.
        
        Args:
            data: DataFrame with OHLCV data
            
        Returns:
            True if data passes validation checks
        """
        if data.empty:
            return False
            
        required_columns = ['timestamp', 'open', 'high', 'low', 'close', 'volume']
        if not all(col in data.columns for col in required_columns):
            logger.warning(f"{self.name}: Missing required OHLCV columns")
            return False
        
        # Check for reasonable price ranges (no 1000% spikes)
        if len(data) > 1:
            price_changes = data['close'].pct_change().abs()
            if price_changes.max() > 10.0:  # 1000% change
                logger.warning(f"{self.name}: Detected unreasonable price spike")
                return False
        
        # Check for non-negative prices and volumes
        if (data['close'] <= 0).any() or (data['volume'] < 0).any():
            logger.warning(f"{self.name}: Invalid price or volume data")
            return False
        
        # Check OHLC consistency (high >= low, etc.)
        if not ((data['high'] >= data['low']) & 
                (data['high'] >= data['open']) & 
                (data['high'] >= data['close']) &
                (data['low'] <= data['open']) & 
                (data['low'] <= data['close'])).all():
            logger.warning(f"{self.name}: OHLC data inconsistency detected")
            return False
        
        return True
    
    def record_success(self):
        """Record a successful API call."""
        self.success_count += 1
        self.is_healthy = True
        self.last_error = None
    
    def record_error(self, error: Exception):
        """Record a failed API call."""
        self.error_count += 1
        self.last_error = str(error)
        
        # Mark as unhealthy if error rate is too high
        total_calls = self.success_count + self.error_count
        if total_calls > 10 and (self.error_count / total_calls) > 0.5:
            self.is_healthy = False
            logger.warning(f"{self.name}: Marked as unhealthy due to high error rate")
    
    def get_health_status(self) -> Dict:
        """Get health status information for this data source."""
        total_calls = self.success_count + self.error_count
        success_rate = (self.success_count / total_calls) if total_calls > 0 else 0
        
        return {
            'name': self.name,
            'priority': self.priority,
            'is_healthy': self.is_healthy,
            'success_count': self.success_count,
            'error_count': self.error_count,
            'success_rate': success_rate,
            'last_error': self.last_error
        }

