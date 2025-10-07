"""
CoinGecko Data Source

Professional implementation of CoinGecko API for historical and current price data.
Provides reliable, unrestricted access to cryptocurrency market data.
"""

import requests
import pandas as pd
import time
from datetime import datetime, timedelta
from typing import Dict, List, Optional
import logging

from .price_data_source import PriceDataSource

logger = logging.getLogger(__name__)


class CoinGeckoDataSource(PriceDataSource):
    """
    CoinGecko API implementation for cryptocurrency price data.
    
    Advantages:
    - No geo-restrictions
    - Reliable uptime
    - Good free tier limits
    - Historical data available
    """
    
    def __init__(self, api_key: Optional[str] = None):
        """
        Initialize CoinGecko data source.
        
        Args:
            api_key: Optional API key for higher rate limits
        """
        super().__init__(name="CoinGecko", priority=10)  # High priority
        self.base_url = "https://api.coingecko.com/api/v3"
        self.api_key = api_key
        self.rate_limit_delay = 1.0  # 1 second between requests for free tier
        
        # Symbol mapping from standard names to CoinGecko IDs
        self.symbol_mapping = {
            'Bitcoin': 'bitcoin',
            'Ethereum': 'ethereum',
            'BNB': 'binancecoin',
            'Cardano': 'cardano',
            'Solana': 'solana',
            'Polkadot': 'polkadot',
            'Chainlink': 'chainlink',
            'Litecoin': 'litecoin',
            'Dogecoin': 'dogecoin',
            'Avalanche': 'avalanche-2',
            'Polygon': 'matic-network',
            'Uniswap': 'uniswap',
            'Cosmos': 'cosmos',
            'Filecoin': 'filecoin',
            'VeChain': 'vechain',
            'Stellar': 'stellar',
            'Tron': 'tron',
            'Algorand': 'algorand',
            'Monero': 'monero',
            'XRP': 'ripple'
        }
    
    def normalize_symbol(self, symbol: str) -> str:
        """Convert standard symbol to CoinGecko ID."""
        coingecko_id = self.symbol_mapping.get(symbol)
        if not coingecko_id:
            raise ValueError(f"Unsupported symbol for CoinGecko: {symbol}")
        return coingecko_id
    
    def get_current_price(self, symbol: str) -> float:
        """Get current price from CoinGecko."""
        try:
            coingecko_id = self.normalize_symbol(symbol)
            
            url = f"{self.base_url}/simple/price"
            params = {
                'ids': coingecko_id,
                'vs_currencies': 'usd'
            }
            
            if self.api_key:
                params['x_cg_demo_api_key'] = self.api_key
            
            response = requests.get(url, params=params, timeout=10)
            response.raise_for_status()
            
            data = response.json()
            price = data[coingecko_id]['usd']
            
            self.record_success()
            logger.debug(f"CoinGecko: Retrieved current price for {symbol}: ${price}")
            
            # Rate limiting
            time.sleep(self.rate_limit_delay)
            
            return float(price)
            
        except Exception as e:
            self.record_error(e)
            logger.error(f"CoinGecko: Error getting current price for {symbol}: {e}")
            raise
    
    def get_historical_data(self, symbol: str, days: int = 7, interval: str = '4h') -> pd.DataFrame:
        """
        Get historical OHLCV data from CoinGecko.
        
        Note: CoinGecko's free tier provides daily data for longer periods,
        and hourly data for shorter periods (up to 90 days).
        """
        try:
            coingecko_id = self.normalize_symbol(symbol)
            
            # CoinGecko interval mapping
            if days <= 1:
                # Hourly data for 1 day
                url = f"{self.base_url}/coins/{coingecko_id}/market_chart"
                params = {
                    'vs_currency': 'usd',
                    'days': '1',
                    'interval': 'hourly'
                }
            elif days <= 90:
                # Hourly data for up to 90 days
                url = f"{self.base_url}/coins/{coingecko_id}/market_chart"
                params = {
                    'vs_currency': 'usd',
                    'days': str(days),
                    'interval': 'hourly'
                }
            else:
                # Daily data for longer periods
                url = f"{self.base_url}/coins/{coingecko_id}/market_chart"
                params = {
                    'vs_currency': 'usd',
                    'days': str(days)
                }
            
            if self.api_key:
                params['x_cg_demo_api_key'] = self.api_key
            
            response = requests.get(url, params=params, timeout=15)
            response.raise_for_status()
            
            data = response.json()
            
            # Extract price and volume data
            prices = data.get('prices', [])
            volumes = data.get('total_volumes', [])
            
            if not prices:
                raise ValueError("No price data returned from CoinGecko")
            
            # Convert to DataFrame
            df_data = []
            for i, (timestamp_ms, price) in enumerate(prices):
                timestamp = datetime.fromtimestamp(timestamp_ms / 1000)
                volume = volumes[i][1] if i < len(volumes) else 0
                
                # For CoinGecko, we only get price points, not true OHLC
                # We cannot fabricate OHLC data - this would be fake
                # Use the actual price for all OHLC values (accurate but limited)
                df_data.append({
                    'timestamp': timestamp,
                    'open': price,
                    'high': price,  # Real price, no fabrication
                    'low': price,   # Real price, no fabrication
                    'close': price,
                    'volume': volume
                })
            
            df = pd.DataFrame(df_data)
            
            # Validate data quality
            if not self.validate_ohlcv_data(df):
                raise ValueError("Data failed validation checks")
            
            self.record_success()
            logger.info(f"CoinGecko: Retrieved {len(df)} historical data points for {symbol}")
            
            # Rate limiting
            time.sleep(self.rate_limit_delay)
            
            return df
            
        except Exception as e:
            self.record_error(e)
            logger.error(f"CoinGecko: Error getting historical data for {symbol}: {e}")
            raise
    
    def get_ohlc_data(self, symbol: str, days: int = 7) -> pd.DataFrame:
        """
        Get proper OHLC data from CoinGecko (requires paid API).
        
        This method is for future use when upgrading to paid CoinGecko API
        which provides proper OHLC candlestick data.
        """
        try:
            coingecko_id = self.normalize_symbol(symbol)
            
            # This endpoint requires paid API
            url = f"{self.base_url}/coins/{coingecko_id}/ohlc"
            params = {
                'vs_currency': 'usd',
                'days': str(days)
            }
            
            if self.api_key:
                params['x_cg_demo_api_key'] = self.api_key
            
            response = requests.get(url, params=params, timeout=15)
            response.raise_for_status()
            
            data = response.json()
            
            # Convert OHLC data to DataFrame
            df_data = []
            for timestamp_ms, open_price, high_price, low_price, close_price in data:
                timestamp = datetime.fromtimestamp(timestamp_ms / 1000)
                df_data.append({
                    'timestamp': timestamp,
                    'open': open_price,
                    'high': high_price,
                    'low': low_price,
                    'close': close_price,
                    'volume': 0  # Volume not provided in OHLC endpoint
                })
            
            df = pd.DataFrame(df_data)
            
            if not self.validate_ohlcv_data(df):
                raise ValueError("OHLC data failed validation checks")
            
            self.record_success()
            logger.info(f"CoinGecko: Retrieved {len(df)} OHLC data points for {symbol}")
            
            time.sleep(self.rate_limit_delay)
            
            return df
            
        except Exception as e:
            # Fall back to regular historical data method
            logger.warning(f"CoinGecko OHLC failed, falling back to price data: {e}")
            return self.get_historical_data(symbol, days)
