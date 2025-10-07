"""
Binance Data Source

Professional implementation of Binance API for historical and current price data.
Integrates with the multi-source price data architecture.
"""

import os
import time
import pandas as pd
from datetime import datetime, timedelta
from typing import Dict, List, Optional
import logging
from binance.client import Client
from binance.exceptions import BinanceAPIException, BinanceRequestException

from .price_data_source import PriceDataSource

logger = logging.getLogger(__name__)


class BinanceDataSource(PriceDataSource):
    """
    Binance API implementation for cryptocurrency price data.
    
    Advantages:
    - High-quality OHLCV data
    - Excellent API performance
    - Comprehensive symbol coverage
    
    Limitations:
    - Geo-restrictions in some regions
    - Rate limiting on free tier
    """
    
    def __init__(self, api_key: Optional[str] = None, api_secret: Optional[str] = None):
        """
        Initialize Binance data source.
        
        Args:
            api_key: Optional Binance API key
            api_secret: Optional Binance API secret
        """
        super().__init__(name="Binance", priority=5)  # Very high priority when available
        
        # Load API credentials
        self.api_key = api_key or os.getenv('BINANCE_API_KEY', '')
        self.api_secret = api_secret or os.getenv('BINANCE_API_SECRET', '')
        
        # Initialize client
        try:
            self.client = Client(
                api_key=self.api_key if self.api_key else None,
                api_secret=self.api_secret if self.api_secret else None
            )
            logger.info("Binance data source initialized successfully")
        except Exception as e:
            logger.error(f"Failed to initialize Binance client: {e}")
            self.is_healthy = False
            raise
        
        # Symbol mapping from standard names to Binance pairs
        self.symbol_mapping = {
            'Bitcoin': 'BTCUSDT',
            'Ethereum': 'ETHUSDT',
            'BNB': 'BNBUSDT',
            'Cardano': 'ADAUSDT',
            'Solana': 'SOLUSDT',
            'Polkadot': 'DOTUSDT',
            'Chainlink': 'LINKUSDT',
            'Litecoin': 'LTCUSDT',
            'Dogecoin': 'DOGEUSDT',
            'Avalanche': 'AVAXUSDT',
            'Polygon': 'MATICUSDT',
            'Uniswap': 'UNIUSDT',
            'Cosmos': 'ATOMUSDT',
            'Filecoin': 'FILUSDT',
            'VeChain': 'VETUSDT',
            'Stellar': 'XLMUSDT',
            'Tron': 'TRXUSDT',
            'Algorand': 'ALGOUSDT',
            'Monero': 'XMRUSDT',
            'XRP': 'XRPUSDT'
        }
        
        # Rate limiting
        self.rate_limit_delay = 0.1  # 100ms between requests
        self.max_retries = 3
    
    def normalize_symbol(self, symbol: str) -> str:
        """Convert standard symbol to Binance pair."""
        binance_pair = self.symbol_mapping.get(symbol)
        if not binance_pair:
            raise ValueError(f"Unsupported symbol for Binance: {symbol}")
        return binance_pair
    
    def get_current_price(self, symbol: str) -> float:
        """Get current price from Binance."""
        try:
            binance_pair = self.normalize_symbol(symbol)
            
            ticker = self.client.get_symbol_ticker(symbol=binance_pair)
            price = float(ticker['price'])
            
            self.record_success()
            logger.debug(f"Binance: Retrieved current price for {symbol}: ${price}")
            
            # Rate limiting
            time.sleep(self.rate_limit_delay)
            
            return price
            
        except BinanceAPIException as e:
            self.record_error(e)
            if "Service unavailable from a restricted location" in str(e):
                logger.error(f"Binance: Geo-restriction detected for {symbol}")
                self.is_healthy = False  # Mark as unhealthy due to geo-restriction
            else:
                logger.error(f"Binance API error getting current price for {symbol}: {e}")
            raise
            
        except Exception as e:
            self.record_error(e)
            logger.error(f"Binance: Error getting current price for {symbol}: {e}")
            raise
    
    def get_historical_data(self, symbol: str, days: int = 7, interval: str = '4h') -> pd.DataFrame:
        """Get historical OHLCV data from Binance."""
        try:
            binance_pair = self.normalize_symbol(symbol)
            
            # Binance interval mapping
            interval_mapping = {
                '1m': Client.KLINE_INTERVAL_1MINUTE,
                '5m': Client.KLINE_INTERVAL_5MINUTE,
                '15m': Client.KLINE_INTERVAL_15MINUTE,
                '30m': Client.KLINE_INTERVAL_30MINUTE,
                '1h': Client.KLINE_INTERVAL_1HOUR,
                '4h': Client.KLINE_INTERVAL_4HOUR,
                '1d': Client.KLINE_INTERVAL_1DAY,
                '1w': Client.KLINE_INTERVAL_1WEEK
            }
            
            binance_interval = interval_mapping.get(interval, Client.KLINE_INTERVAL_4HOUR)
            
            # Calculate start time
            start_time = datetime.now() - timedelta(days=days)
            start_str = str(int(start_time.timestamp() * 1000))
            
            # Fetch klines with retry logic
            for attempt in range(self.max_retries):
                try:
                    klines = self.client.get_historical_klines(
                        symbol=binance_pair,
                        interval=binance_interval,
                        start_str=start_str,
                        limit=1000
                    )
                    break
                    
                except BinanceAPIException as e:
                    if e.status_code == 429 and attempt < self.max_retries - 1:
                        # Rate limiting, exponential backoff
                        delay = (2 ** attempt) * self.rate_limit_delay * 10
                        logger.warning(f"Binance rate limit, retrying in {delay}s")
                        time.sleep(delay)
                        continue
                    else:
                        raise
            
            if not klines:
                raise ValueError("No klines data returned from Binance")
            
            # Convert to DataFrame
            df_data = []
            for kline in klines:
                timestamp = datetime.fromtimestamp(int(kline[0]) / 1000)
                df_data.append({
                    'timestamp': timestamp,
                    'open': float(kline[1]),
                    'high': float(kline[2]),
                    'low': float(kline[3]),
                    'close': float(kline[4]),
                    'volume': float(kline[5])
                })
            
            df = pd.DataFrame(df_data)
            
            # Validate data quality
            if not self.validate_ohlcv_data(df):
                raise ValueError("Data failed validation checks")
            
            self.record_success()
            logger.info(f"Binance: Retrieved {len(df)} historical data points for {symbol}")
            
            # Rate limiting
            time.sleep(self.rate_limit_delay)
            
            return df
            
        except BinanceAPIException as e:
            self.record_error(e)
            if "Service unavailable from a restricted location" in str(e):
                logger.error(f"Binance: Geo-restriction detected for {symbol}")
                self.is_healthy = False  # Mark as unhealthy due to geo-restriction
            else:
                logger.error(f"Binance API error getting historical data for {symbol}: {e}")
            raise
            
        except Exception as e:
            self.record_error(e)
            logger.error(f"Binance: Error getting historical data for {symbol}: {e}")
            raise
    
    def get_24h_ticker(self, symbol: str) -> Dict:
        """Get 24-hour ticker statistics."""
        try:
            binance_pair = self.normalize_symbol(symbol)
            
            ticker = self.client.get_ticker(symbol=binance_pair)
            
            return {
                'symbol': symbol,
                'price_change': float(ticker['priceChange']),
                'price_change_percent': float(ticker['priceChangePercent']),
                'weighted_avg_price': float(ticker['weightedAvgPrice']),
                'prev_close_price': float(ticker['prevClosePrice']),
                'last_price': float(ticker['lastPrice']),
                'bid_price': float(ticker['bidPrice']),
                'ask_price': float(ticker['askPrice']),
                'open_price': float(ticker['openPrice']),
                'high_price': float(ticker['highPrice']),
                'low_price': float(ticker['lowPrice']),
                'volume': float(ticker['volume']),
                'quote_volume': float(ticker['quoteVolume']),
                'open_time': datetime.fromtimestamp(int(ticker['openTime']) / 1000),
                'close_time': datetime.fromtimestamp(int(ticker['closeTime']) / 1000),
                'count': int(ticker['count'])
            }
            
        except Exception as e:
            logger.error(f"Binance: Error getting 24h ticker for {symbol}: {e}")
            raise
    
    def test_connection(self) -> bool:
        """Test if Binance API is accessible."""
        try:
            # Test with a simple server time request
            self.client.get_server_time()
            logger.info("Binance connection test successful")
            return True
            
        except BinanceAPIException as e:
            if "Service unavailable from a restricted location" in str(e):
                logger.error("Binance: Geo-restriction detected")
                self.is_healthy = False
            else:
                logger.error(f"Binance connection test failed: {e}")
            return False
            
        except Exception as e:
            logger.error(f"Binance connection test failed: {e}")
            return False

