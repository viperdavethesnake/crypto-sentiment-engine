"""
Kraken Data Source

Professional implementation of Kraken API for historical and current price data.
Kraken is a reputable exchange with reliable API and good data quality.
"""

import requests
import pandas as pd
import time
from datetime import datetime, timedelta
from typing import Dict, List, Optional
import logging

from .price_data_source import PriceDataSource

logger = logging.getLogger(__name__)


class KrakenDataSource(PriceDataSource):
    """
    Kraken API implementation for cryptocurrency price data.
    
    Advantages:
    - Professional exchange with high data quality
    - No geo-restrictions for public endpoints
    - Good API rate limits
    - Proper OHLC data available
    """
    
    def __init__(self):
        """Initialize Kraken data source."""
        super().__init__(name="Kraken", priority=20)  # Medium-high priority
        self.base_url = "https://api.kraken.com/0/public"
        self.rate_limit_delay = 0.5  # Conservative rate limiting
        
        # Symbol mapping from standard names to Kraken pairs
        self.symbol_mapping = {
            'Bitcoin': 'XBTUSD',
            'Ethereum': 'ETHUSD', 
            'Cardano': 'ADAUSD',
            'Solana': 'SOLUSD',
            'Polkadot': 'DOTUSD',
            'Chainlink': 'LINKUSD',
            'Litecoin': 'LTCUSD',
            'Dogecoin': 'DOGEUSD',
            'Avalanche': 'AVAXUSD',
            'Polygon': 'MATICUSD',
            'Uniswap': 'UNIUSD',
            'Cosmos': 'ATOMUSD',
            'Filecoin': 'FILUSD',
            'Stellar': 'XLMUSD',
            'Tron': 'TRXUSD',
            'Algorand': 'ALGOUSD',
            'Monero': 'XMRUSD',
            'XRP': 'XRPUSD'
        }
    
    def normalize_symbol(self, symbol: str) -> str:
        """Convert standard symbol to Kraken pair."""
        kraken_pair = self.symbol_mapping.get(symbol)
        if not kraken_pair:
            raise ValueError(f"Unsupported symbol for Kraken: {symbol}")
        return kraken_pair
    
    def get_current_price(self, symbol: str) -> float:
        """Get current price from Kraken."""
        try:
            kraken_pair = self.normalize_symbol(symbol)
            
            url = f"{self.base_url}/Ticker"
            params = {'pair': kraken_pair}
            
            response = requests.get(url, params=params, timeout=10)
            response.raise_for_status()
            
            data = response.json()
            
            if data.get('error'):
                raise Exception(f"Kraken API error: {data['error']}")
            
            # Kraken returns data with pair as key
            pair_data = list(data['result'].values())[0]
            price = float(pair_data['c'][0])  # Last trade price
            
            self.record_success()
            logger.debug(f"Kraken: Retrieved current price for {symbol}: ${price}")
            
            # Rate limiting
            time.sleep(self.rate_limit_delay)
            
            return price
            
        except Exception as e:
            self.record_error(e)
            logger.error(f"Kraken: Error getting current price for {symbol}: {e}")
            raise
    
    def get_historical_data(self, symbol: str, days: int = 7, interval: str = '4h') -> pd.DataFrame:
        """Get historical OHLCV data from Kraken."""
        try:
            kraken_pair = self.normalize_symbol(symbol)
            
            # Kraken interval mapping
            interval_mapping = {
                '1m': 1,
                '5m': 5,
                '15m': 15,
                '30m': 30,
                '1h': 60,
                '4h': 240,
                '1d': 1440,
                '1w': 10080
            }
            
            kraken_interval = interval_mapping.get(interval, 240)  # Default to 4h
            
            # Calculate since timestamp (Kraken uses Unix timestamp)
            since_time = datetime.now() - timedelta(days=days)
            since_timestamp = int(since_time.timestamp())
            
            url = f"{self.base_url}/OHLC"
            params = {
                'pair': kraken_pair,
                'interval': kraken_interval,
                'since': since_timestamp
            }
            
            response = requests.get(url, params=params, timeout=15)
            response.raise_for_status()
            
            data = response.json()
            
            if data.get('error'):
                raise Exception(f"Kraken API error: {data['error']}")
            
            # Extract OHLC data
            ohlc_data = list(data['result'].values())[0]  # First value is the OHLC array
            
            if not ohlc_data:
                raise ValueError("No OHLC data returned from Kraken")
            
            # Convert to DataFrame
            df_data = []
            for candle in ohlc_data:
                timestamp = datetime.fromtimestamp(int(candle[0]))
                df_data.append({
                    'timestamp': timestamp,
                    'open': float(candle[1]),
                    'high': float(candle[2]),
                    'low': float(candle[3]),
                    'close': float(candle[4]),
                    'volume': float(candle[6])  # Volume in base currency
                })
            
            df = pd.DataFrame(df_data)
            
            # Validate data quality
            if not self.validate_ohlcv_data(df):
                raise ValueError("Data failed validation checks")
            
            self.record_success()
            logger.info(f"Kraken: Retrieved {len(df)} historical data points for {symbol}")
            
            # Rate limiting
            time.sleep(self.rate_limit_delay)
            
            return df
            
        except Exception as e:
            self.record_error(e)
            logger.error(f"Kraken: Error getting historical data for {symbol}: {e}")
            raise
    
    def get_asset_info(self, symbol: str) -> Dict:
        """Get asset information from Kraken."""
        try:
            kraken_pair = self.normalize_symbol(symbol)
            
            url = f"{self.base_url}/AssetPairs"
            params = {'pair': kraken_pair}
            
            response = requests.get(url, params=params, timeout=10)
            response.raise_for_status()
            
            data = response.json()
            
            if data.get('error'):
                raise Exception(f"Kraken API error: {data['error']}")
            
            pair_info = list(data['result'].values())[0]
            
            return {
                'pair': kraken_pair,
                'base': pair_info.get('base'),
                'quote': pair_info.get('quote'),
                'lot_decimals': pair_info.get('lot_decimals'),
                'pair_decimals': pair_info.get('pair_decimals'),
                'lot_multiplier': pair_info.get('lot_multiplier'),
                'margin_call': pair_info.get('margin_call'),
                'margin_stop': pair_info.get('margin_stop')
            }
            
        except Exception as e:
            logger.error(f"Kraken: Error getting asset info for {symbol}: {e}")
            raise

