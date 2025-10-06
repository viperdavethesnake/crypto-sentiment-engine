"""
Binance Data Collector

This module handles the collection of historical cryptocurrency price data
from Binance using the official python-binance library.

Main Functions:
- Fetches OHLCV (Open, High, Low, Close, Volume) data
- Supports multiple timeframes (1h, 4h, 1d, etc.)
- Provides resilient error handling with exponential backoff
- Returns clean Pandas DataFrames for technical analysis
"""

import os
import time
import logging
from typing import Optional, List
from datetime import datetime, timedelta
import pandas as pd
from binance.client import Client
from binance.exceptions import BinanceAPIException, BinanceRequestException

logger = logging.getLogger(__name__)


class BinanceCollector:
    """
    Collects historical OHLCV data from Binance for cryptocurrency price analysis.
    
    This class provides methods to fetch candlestick (kline) data from Binance
    with robust error handling and exponential backoff for rate limiting.
    """
    
    def __init__(self, api_key: Optional[str] = None, api_secret: Optional[str] = None):
        """
        Initialize the Binance collector.
        
        Args:
            api_key: Binance API key (optional, not required for public endpoints)
            api_secret: Binance API secret (optional, not required for public endpoints)
        
        Note:
            API keys are not required for public market data endpoints.
            They are only needed for account-specific operations.
        """
        # Load API credentials from environment variables if not provided
        self.api_key = api_key or os.getenv('BINANCE_API_KEY', '')
        self.api_secret = api_secret or os.getenv('BINANCE_API_SECRET', '')
        
        # Initialize Binance client
        # Even without API keys, public endpoints (like klines) work fine
        try:
            self.client = Client(
                api_key=self.api_key if self.api_key else None,
                api_secret=self.api_secret if self.api_secret else None
            )
            logger.info("Binance collector initialized successfully")
        except Exception as e:
            logger.error(f"Failed to initialize Binance client: {e}")
            raise
    
    def fetch_klines(
        self, 
        symbol: str, 
        interval: str = '1h', 
        lookback: str = '7 days',
        max_retries: int = 5,
        initial_delay: int = 2
    ) -> pd.DataFrame:
        """
        Fetch historical OHLCV (kline/candlestick) data from Binance.
        
        This method implements exponential backoff for resilient API calls.
        
        Args:
            symbol: Trading pair symbol (e.g., 'BTCUSDT', 'ETHUSDT')
            interval: Kline interval (e.g., '1m', '5m', '15m', '1h', '4h', '1d')
                     Valid intervals: 1m, 3m, 5m, 15m, 30m, 1h, 2h, 4h, 6h, 8h, 12h, 1d, 3d, 1w, 1M
            lookback: How far back to fetch data (e.g., '7 days', '30 days', '1 year')
            max_retries: Maximum number of retry attempts on failure
            initial_delay: Initial delay in seconds before first retry
        
        Returns:
            A clean Pandas DataFrame with columns:
                - timestamp: Unix timestamp in milliseconds
                - open: Opening price
                - high: Highest price in interval
                - low: Lowest price in interval
                - close: Closing price
                - volume: Trading volume
                - close_time: Close timestamp
                - quote_asset_volume: Quote asset volume
                - number_of_trades: Number of trades
                - taker_buy_base_asset_volume: Taker buy base asset volume
                - taker_buy_quote_asset_volume: Taker buy quote asset volume
        
        Raises:
            BinanceAPIException: If API returns an error after all retries
            ValueError: If symbol or interval is invalid
        
        API Rate Limits:
            Binance API: 1200 requests per minute (weight-based)
            Klines endpoint: Weight of 1 per request
            
        Rate Limit Strategy:
            Implements exponential backoff on HTTP 429 errors and connection issues.
            Delay sequence: 2s, 4s, 8s, 16s, 32s (configurable)
        
        Example:
            >>> collector = BinanceCollector()
            >>> df = collector.fetch_klines('BTCUSDT', interval='1h', lookback='7 days')
            >>> print(df.head())
        """
        # Validate symbol format (must be uppercase, no special characters)
        symbol = symbol.upper().replace('/', '')
        if not symbol:
            raise ValueError("Symbol cannot be empty")
        
        # Calculate start time based on lookback period
        start_time = self._parse_lookback(lookback)
        
        # Exponential backoff retry logic
        for attempt in range(max_retries):
            try:
                logger.info(
                    f"Fetching {interval} klines for {symbol} "
                    f"(lookback: {lookback}, attempt {attempt + 1}/{max_retries})"
                )
                
                # Fetch klines from Binance
                klines = self.client.get_historical_klines(
                    symbol=symbol,
                    interval=interval,
                    start_str=start_time,
                    limit=1000  # Binance max limit per request
                )
                
                if not klines:
                    logger.warning(f"No klines data returned for {symbol}")
                    return pd.DataFrame()
                
                # Convert to DataFrame with proper column names
                df = pd.DataFrame(klines, columns=[
                    'timestamp', 'open', 'high', 'low', 'close', 'volume',
                    'close_time', 'quote_asset_volume', 'number_of_trades',
                    'taker_buy_base_asset_volume', 'taker_buy_quote_asset_volume',
                    'ignore'
                ])
                
                # Convert timestamp to datetime
                df['timestamp'] = pd.to_datetime(df['timestamp'], unit='ms')
                df['close_time'] = pd.to_datetime(df['close_time'], unit='ms')
                
                # Convert price and volume columns to float
                numeric_columns = [
                    'open', 'high', 'low', 'close', 'volume',
                    'quote_asset_volume', 'taker_buy_base_asset_volume',
                    'taker_buy_quote_asset_volume'
                ]
                for col in numeric_columns:
                    df[col] = df[col].astype(float)
                
                # Convert number_of_trades to int
                df['number_of_trades'] = df['number_of_trades'].astype(int)
                
                # Drop the 'ignore' column
                df = df.drop(columns=['ignore'])
                
                # Set timestamp as index for time-series operations
                df = df.set_index('timestamp')
                
                logger.info(
                    f"Successfully fetched {len(df)} klines for {symbol} "
                    f"from {df.index[0]} to {df.index[-1]}"
                )
                
                return df
            
            except BinanceAPIException as e:
                # Handle rate limiting (HTTP 429)
                if e.status_code == 429:
                    delay = initial_delay * (2 ** attempt)
                    logger.warning(
                        f"Rate limit hit for {symbol}. "
                        f"Retrying in {delay}s (attempt {attempt + 1}/{max_retries})"
                    )
                    time.sleep(delay)
                    continue
                
                # Handle other API errors
                logger.error(f"Binance API error for {symbol}: {e}")
                if attempt < max_retries - 1:
                    delay = initial_delay * (2 ** attempt)
                    logger.info(f"Retrying in {delay}s...")
                    time.sleep(delay)
                    continue
                else:
                    logger.error(f"Max retries reached for {symbol}")
                    raise
            
            except BinanceRequestException as e:
                # Handle connection errors
                delay = initial_delay * (2 ** attempt)
                logger.warning(
                    f"Connection error for {symbol}: {e}. "
                    f"Retrying in {delay}s (attempt {attempt + 1}/{max_retries})"
                )
                time.sleep(delay)
                continue
            
            except Exception as e:
                logger.error(f"Unexpected error fetching klines for {symbol}: {e}")
                if attempt < max_retries - 1:
                    delay = initial_delay * (2 ** attempt)
                    logger.info(f"Retrying in {delay}s...")
                    time.sleep(delay)
                    continue
                else:
                    raise
        
        # If all retries failed
        logger.error(f"Failed to fetch klines for {symbol} after {max_retries} attempts")
        return pd.DataFrame()
    
    def _parse_lookback(self, lookback: str) -> str:
        """
        Parse lookback period string and convert to timestamp string for Binance API.
        
        Args:
            lookback: Human-readable time period (e.g., '7 days', '30 days', '1 year')
        
        Returns:
            Start timestamp string in format required by Binance API
        """
        try:
            # Parse common formats
            lookback_lower = lookback.lower().strip()
            
            # Extract number and unit
            parts = lookback_lower.split()
            if len(parts) != 2:
                raise ValueError(f"Invalid lookback format: {lookback}")
            
            amount = int(parts[0])
            unit = parts[1]
            
            # Calculate start time
            now = datetime.now()
            
            if unit.startswith('day'):
                start_time = now - timedelta(days=amount)
            elif unit.startswith('week'):
                start_time = now - timedelta(weeks=amount)
            elif unit.startswith('month'):
                start_time = now - timedelta(days=amount * 30)
            elif unit.startswith('year'):
                start_time = now - timedelta(days=amount * 365)
            elif unit.startswith('hour'):
                start_time = now - timedelta(hours=amount)
            elif unit.startswith('minute'):
                start_time = now - timedelta(minutes=amount)
            else:
                raise ValueError(f"Unknown time unit: {unit}")
            
            # Return as string timestamp (milliseconds)
            return str(int(start_time.timestamp() * 1000))
        
        except Exception as e:
            logger.error(f"Error parsing lookback '{lookback}': {e}")
            # Default to 7 days
            default_start = datetime.now() - timedelta(days=7)
            return str(int(default_start.timestamp() * 1000))
    
    def get_supported_symbols(self, quote_asset: str = 'USDT') -> List[str]:
        """
        Get list of supported trading symbols on Binance.
        
        Args:
            quote_asset: Quote asset to filter by (e.g., 'USDT', 'BTC', 'ETH')
        
        Returns:
            List of trading pair symbols
        """
        try:
            exchange_info = self.client.get_exchange_info()
            symbols = [
                s['symbol'] for s in exchange_info['symbols']
                if s['quoteAsset'] == quote_asset and s['status'] == 'TRADING'
            ]
            logger.info(f"Found {len(symbols)} active {quote_asset} pairs")
            return symbols
        except Exception as e:
            logger.error(f"Error fetching supported symbols: {e}")
            return []
    
    def get_current_price(self, symbol: str) -> Optional[float]:
        """
        Get current price for a symbol.
        
        Args:
            symbol: Trading pair symbol (e.g., 'BTCUSDT')
        
        Returns:
            Current price as float, or None if error
        """
        try:
            symbol = symbol.upper().replace('/', '')
            ticker = self.client.get_symbol_ticker(symbol=symbol)
            price = float(ticker['price'])
            logger.info(f"Current price for {symbol}: {price}")
            return price
        except Exception as e:
            logger.error(f"Error fetching current price for {symbol}: {e}")
            return None

