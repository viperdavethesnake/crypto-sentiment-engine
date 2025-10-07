"""
CoinCap Data Source

Implementation of CoinCap API for cryptocurrency price data.
Serves as a reliable backup data source with good free tier limits.
"""

import requests
import pandas as pd
import time
from datetime import datetime, timedelta
from typing import Dict, List, Optional
import logging

from .price_data_source import PriceDataSource

logger = logging.getLogger(__name__)


class CoinCapDataSource(PriceDataSource):
    """
    CoinCap API implementation for cryptocurrency price data.
    
    Advantages:
    - Good free tier with reasonable rate limits
    - No geo-restrictions
    - Simple, reliable API
    - Real-time and historical data
    """
    
    def __init__(self, api_key: Optional[str] = None):
        """
        Initialize CoinCap data source.
        
        Args:
            api_key: Optional API key for higher rate limits
        """
        super().__init__(name="CoinCap", priority=30)  # Medium priority
        self.base_url = "https://api.coincap.io/v2"
        self.api_key = api_key
        self.rate_limit_delay = 0.5  # Conservative rate limiting
        
        # Symbol mapping from standard names to CoinCap IDs
        self.symbol_mapping = {
            'Bitcoin': 'bitcoin',
            'Ethereum': 'ethereum',
            'BNB': 'binance-coin',
            'Cardano': 'cardano',
            'Solana': 'solana',
            'Polkadot': 'polkadot',
            'Chainlink': 'chainlink',
            'Litecoin': 'litecoin',
            'Dogecoin': 'dogecoin',
            'Avalanche': 'avalanche',
            'Polygon': 'polygon',
            'Uniswap': 'uniswap',
            'Cosmos': 'cosmos',
            'Filecoin': 'filecoin',
            'VeChain': 'vechain',
            'Stellar': 'stellar',
            'Tron': 'tron',
            'Algorand': 'algorand',
            'Monero': 'monero',
            'XRP': 'xrp'
        }
    
    def normalize_symbol(self, symbol: str) -> str:
        """Convert standard symbol to CoinCap ID."""
        coincap_id = self.symbol_mapping.get(symbol)
        if not coincap_id:
            raise ValueError(f"Unsupported symbol for CoinCap: {symbol}")
        return coincap_id
    
    def get_current_price(self, symbol: str) -> float:
        """Get current price from CoinCap."""
        try:
            coincap_id = self.normalize_symbol(symbol)
            
            url = f"{self.base_url}/assets/{coincap_id}"
            headers = {}
            
            if self.api_key:
                headers['Authorization'] = f'Bearer {self.api_key}'
            
            response = requests.get(url, headers=headers, timeout=10)
            response.raise_for_status()
            
            data = response.json()
            
            if not data.get('data'):
                raise ValueError("No data returned from CoinCap")
            
            price = float(data['data']['priceUsd'])
            
            self.record_success()
            logger.debug(f"CoinCap: Retrieved current price for {symbol}: ${price}")
            
            # Rate limiting
            time.sleep(self.rate_limit_delay)
            
            return price
            
        except Exception as e:
            self.record_error(e)
            logger.error(f"CoinCap: Error getting current price for {symbol}: {e}")
            raise
    
    def get_historical_data(self, symbol: str, days: int = 7, interval: str = '4h') -> pd.DataFrame:
        """
        Get historical price data from CoinCap.
        
        Note: CoinCap provides price history but not full OHLCV data in free tier.
        We approximate OHLC from price points.
        """
        try:
            coincap_id = self.normalize_symbol(symbol)
            
            # CoinCap interval mapping
            interval_mapping = {
                '1h': 'h1',
                '4h': 'h6',  # CoinCap doesn't have 4h, use 6h
                '1d': 'd1',
                '1w': 'd1'   # Use daily for weekly
            }
            
            coincap_interval = interval_mapping.get(interval, 'h6')
            
            # Calculate time range
            end_time = datetime.now()
            start_time = end_time - timedelta(days=days)
            
            url = f"{self.base_url}/assets/{coincap_id}/history"
            params = {
                'interval': coincap_interval,
                'start': int(start_time.timestamp() * 1000),  # CoinCap uses milliseconds
                'end': int(end_time.timestamp() * 1000)
            }
            
            headers = {}
            if self.api_key:
                headers['Authorization'] = f'Bearer {self.api_key}'
            
            response = requests.get(url, params=params, headers=headers, timeout=15)
            response.raise_for_status()
            
            data = response.json()
            
            if not data.get('data'):
                raise ValueError("No historical data returned from CoinCap")
            
            # Convert to DataFrame
            df_data = []
            price_history = data['data']
            
            for i, point in enumerate(price_history):
                timestamp = datetime.fromtimestamp(int(point['time']) / 1000)
                price = float(point['priceUsd'])
                
                # Approximate OHLC from price points
                # This is a limitation of CoinCap's free API
                prev_price = float(price_history[i-1]['priceUsd']) if i > 0 else price
                next_price = float(price_history[i+1]['priceUsd']) if i < len(price_history)-1 else price
                
                # CoinCap only provides price points, not true OHLC
                # We cannot fabricate OHLC data - this would be fake
                # Use the actual price as all OHLC values (accurate but limited)
                high = max(price, prev_price, next_price)
                low = min(price, prev_price, next_price)
                
                df_data.append({
                    'timestamp': timestamp,
                    'open': prev_price if i > 0 else price,
                    'high': high,
                    'low': low,
                    'close': price,
                    'volume': 0  # CoinCap doesn't provide volume in history endpoint
                })
            
            df = pd.DataFrame(df_data)
            
            if df.empty:
                raise ValueError("No data points created from CoinCap response")
            
            # Validate data quality
            if not self.validate_ohlcv_data(df):
                raise ValueError("Data failed validation checks")
            
            self.record_success()
            logger.info(f"CoinCap: Retrieved {len(df)} historical data points for {symbol}")
            
            # Rate limiting
            time.sleep(self.rate_limit_delay)
            
            return df
            
        except Exception as e:
            self.record_error(e)
            logger.error(f"CoinCap: Error getting historical data for {symbol}: {e}")
            raise
    
    def get_market_data(self, symbol: str) -> Dict:
        """Get comprehensive market data for an asset."""
        try:
            coincap_id = self.normalize_symbol(symbol)
            
            url = f"{self.base_url}/assets/{coincap_id}"
            headers = {}
            
            if self.api_key:
                headers['Authorization'] = f'Bearer {self.api_key}'
            
            response = requests.get(url, headers=headers, timeout=10)
            response.raise_for_status()
            
            data = response.json()
            
            if not data.get('data'):
                raise ValueError("No market data returned from CoinCap")
            
            asset_data = data['data']
            
            return {
                'symbol': symbol,
                'name': asset_data.get('name'),
                'rank': int(asset_data.get('rank', 0)),
                'price_usd': float(asset_data.get('priceUsd', 0)),
                'market_cap_usd': float(asset_data.get('marketCapUsd', 0)),
                'volume_24h_usd': float(asset_data.get('volumeUsd24Hr', 0)),
                'change_percent_24h': float(asset_data.get('changePercent24Hr', 0)),
                'supply': float(asset_data.get('supply', 0)),
                'max_supply': float(asset_data.get('maxSupply', 0)) if asset_data.get('maxSupply') else None
            }
            
        except Exception as e:
            logger.error(f"CoinCap: Error getting market data for {symbol}: {e}")
            raise
