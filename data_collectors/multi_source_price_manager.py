"""
Multi-Source Price Data Manager

Professional-grade price data aggregation system that manages multiple data sources
with intelligent fallback, data validation, and cross-source verification.
"""

import pandas as pd
import numpy as np
from datetime import datetime, timedelta
from typing import Dict, List, Optional, Tuple
import logging
import json
import os
from concurrent.futures import ThreadPoolExecutor, as_completed
import statistics

from .price_data_source import PriceDataSource
from .coingecko_data_source import CoinGeckoDataSource
from .kraken_data_source import KrakenDataSource
from .coincap_data_source import CoinCapDataSource
from .binance_data_source import BinanceDataSource

logger = logging.getLogger(__name__)


class MultiSourcePriceManager:
    """
    Manages multiple price data sources with intelligent fallback and validation.
    
    Features:
    - Priority-based source selection
    - Cross-source price validation
    - Automatic source health monitoring
    - Data quality assurance
    - Configurable validation thresholds
    """
    
    def __init__(self, config_file: Optional[str] = None):
        """
        Initialize the multi-source price manager.
        
        Args:
            config_file: Optional path to configuration file
        """
        self.sources: List[PriceDataSource] = []
        self.config = self._load_config(config_file)
        self.validation_threshold = self.config.get('validation_threshold', 0.05)  # 5% max difference
        self.min_sources_for_validation = self.config.get('min_sources_for_validation', 2)
        self.max_concurrent_requests = self.config.get('max_concurrent_requests', 3)
        
        # Initialize data sources
        self._initialize_sources()
        
        # Sort sources by priority (lower number = higher priority)
        self.sources.sort(key=lambda x: x.priority)
        
        logger.info(f"MultiSourcePriceManager initialized with {len(self.sources)} sources")
    
    def _load_config(self, config_file: Optional[str]) -> Dict:
        """Load configuration from file or use defaults."""
        default_config = {
            'validation_threshold': 0.05,
            'min_sources_for_validation': 2,
            'max_concurrent_requests': 3,
            'enable_coingecko': True,
            'enable_kraken': True,
            'enable_coincap': True,
            'enable_binance': True,
            'coingecko_api_key': None,
            'coincap_api_key': None,
            'binance_api_key': None,
            'binance_api_secret': None
        }
        
        if config_file and os.path.exists(config_file):
            try:
                with open(config_file, 'r') as f:
                    file_config = json.load(f)
                default_config.update(file_config)
                logger.info(f"Loaded configuration from {config_file}")
            except Exception as e:
                logger.warning(f"Failed to load config file {config_file}: {e}")
        
        return default_config
    
    def _initialize_sources(self):
        """Initialize all available data sources."""
        try:
            # CoinGecko (highest priority - no geo restrictions)
            if self.config.get('enable_coingecko', True):
                coingecko_api_key = self.config.get('coingecko_api_key') or os.getenv('COINGECKO_API_KEY')
                self.sources.append(CoinGeckoDataSource(api_key=coingecko_api_key))
                logger.info("Initialized CoinGecko data source")
        except Exception as e:
            logger.error(f"Failed to initialize CoinGecko: {e}")
        
        try:
            # Kraken (medium-high priority - professional exchange)
            if self.config.get('enable_kraken', True):
                self.sources.append(KrakenDataSource())
                logger.info("Initialized Kraken data source")
        except Exception as e:
            logger.error(f"Failed to initialize Kraken: {e}")
        
        try:
            # CoinCap (medium priority - reliable backup)
            if self.config.get('enable_coincap', True):
                coincap_api_key = self.config.get('coincap_api_key') or os.getenv('COINCAP_API_KEY')
                self.sources.append(CoinCapDataSource(api_key=coincap_api_key))
                logger.info("Initialized CoinCap data source")
        except Exception as e:
            logger.error(f"Failed to initialize CoinCap: {e}")
        
        try:
            # Binance (very high priority when available - best data quality)
            if self.config.get('enable_binance', True):
                binance_api_key = self.config.get('binance_api_key') or os.getenv('BINANCE_API_KEY')
                binance_api_secret = self.config.get('binance_api_secret') or os.getenv('BINANCE_API_SECRET')
                binance_source = BinanceDataSource(api_key=binance_api_key, api_secret=binance_api_secret)
                
                # Test connection to check for geo-restrictions
                if binance_source.test_connection():
                    self.sources.append(binance_source)
                    logger.info("Initialized Binance data source")
                else:
                    logger.warning("Binance data source failed connection test, skipping")
        except Exception as e:
            logger.error(f"Failed to initialize Binance: {e}")
        
        if not self.sources:
            raise RuntimeError("No data sources could be initialized")
    
    def get_current_price(self, symbol: str, validate: bool = True) -> Tuple[float, Dict]:
        """
        Get current price with cross-source validation.
        
        Args:
            symbol: Cryptocurrency symbol
            validate: Whether to perform cross-source validation
            
        Returns:
            Tuple of (price, metadata) where metadata contains source info and validation results
        """
        prices = {}
        errors = {}
        
        # Get healthy sources
        healthy_sources = [s for s in self.sources if s.is_healthy]
        
        if not healthy_sources:
            logger.warning("No healthy sources available, trying all sources")
            healthy_sources = self.sources
        
        # Try sources in priority order
        for source in healthy_sources:
            try:
                price = source.get_current_price(symbol)
                prices[source.name] = price
                logger.debug(f"Got price from {source.name}: ${price}")
                
                # If validation is disabled or we only need one source, return immediately
                if not validate or len(prices) >= self.min_sources_for_validation:
                    break
                    
            except Exception as e:
                errors[source.name] = str(e)
                logger.warning(f"Failed to get price from {source.name}: {e}")
                continue
        
        if not prices:
            raise RuntimeError(f"Failed to get price for {symbol} from any source. Errors: {errors}")
        
        # Perform validation if we have multiple prices
        validated_price, validation_result = self._validate_prices(prices, symbol)
        
        metadata = {
            'symbol': symbol,
            'timestamp': datetime.now().isoformat(),
            'sources_used': list(prices.keys()),
            'all_prices': prices,
            'validation_result': validation_result,
            'errors': errors,
            'final_price': validated_price
        }
        
        return validated_price, metadata
    
    def get_historical_data(self, symbol: str, days: int = 7, interval: str = '4h', 
                          validate: bool = True) -> Tuple[pd.DataFrame, Dict]:
        """
        Get historical data with cross-source validation.
        
        Args:
            symbol: Cryptocurrency symbol
            days: Number of days of historical data
            interval: Data interval
            validate: Whether to perform cross-source validation
            
        Returns:
            Tuple of (DataFrame, metadata)
        """
        datasets = {}
        errors = {}
        
        # Get healthy sources
        healthy_sources = [s for s in self.sources if s.is_healthy]
        
        if not healthy_sources:
            logger.warning("No healthy sources available, trying all sources")
            healthy_sources = self.sources
        
        # Try sources in priority order
        for source in healthy_sources:
            try:
                data = source.get_historical_data(symbol, days, interval)
                if not data.empty:
                    datasets[source.name] = data
                    logger.info(f"Got {len(data)} historical data points from {source.name}")
                    
                    # If validation is disabled, return the first successful result
                    if not validate:
                        break
                        
            except Exception as e:
                errors[source.name] = str(e)
                logger.warning(f"Failed to get historical data from {source.name}: {e}")
                continue
        
        if not datasets:
            raise RuntimeError(f"Failed to get historical data for {symbol} from any source. Errors: {errors}")
        
        # Select the best dataset (highest priority source with valid data)
        primary_source = None
        primary_data = None
        
        for source in healthy_sources:
            if source.name in datasets:
                primary_source = source.name
                primary_data = datasets[source.name]
                break
        
        # Perform validation if we have multiple datasets
        validation_result = {}
        if validate and len(datasets) > 1:
            validation_result = self._validate_historical_data(datasets, symbol)
        
        metadata = {
            'symbol': symbol,
            'days': days,
            'interval': interval,
            'timestamp': datetime.now().isoformat(),
            'primary_source': primary_source,
            'sources_used': list(datasets.keys()),
            'data_points': len(primary_data) if primary_data is not None else 0,
            'validation_result': validation_result,
            'errors': errors
        }
        
        return primary_data, metadata
    
    def _validate_prices(self, prices: Dict[str, float], symbol: str) -> Tuple[float, Dict]:
        """
        Validate current prices across multiple sources.
        
        Args:
            prices: Dictionary of source_name -> price
            symbol: Cryptocurrency symbol
            
        Returns:
            Tuple of (validated_price, validation_result)
        """
        if len(prices) < 2:
            # No validation possible with single source
            price = list(prices.values())[0]
            return price, {'status': 'single_source', 'confidence': 'medium'}
        
        price_values = list(prices.values())
        median_price = statistics.median(price_values)
        mean_price = statistics.mean(price_values)
        std_dev = statistics.stdev(price_values) if len(price_values) > 1 else 0
        
        # Check for outliers
        outliers = []
        valid_prices = []
        
        for source, price in prices.items():
            deviation = abs(price - median_price) / median_price
            if deviation > self.validation_threshold:
                outliers.append({'source': source, 'price': price, 'deviation': deviation})
                logger.warning(f"Price outlier detected: {source} = ${price} (deviation: {deviation:.2%})")
            else:
                valid_prices.append(price)
        
        # Determine final price and confidence
        if not valid_prices:
            # All prices are outliers, use median
            final_price = median_price
            confidence = 'low'
            status = 'all_outliers'
        elif len(valid_prices) == len(price_values):
            # All prices are valid, use median
            final_price = statistics.median(valid_prices)
            confidence = 'high'
            status = 'validated'
        else:
            # Some outliers, use median of valid prices
            final_price = statistics.median(valid_prices)
            confidence = 'medium'
            status = 'partial_validation'
        
        validation_result = {
            'status': status,
            'confidence': confidence,
            'median_price': median_price,
            'mean_price': mean_price,
            'std_dev': std_dev,
            'outliers': outliers,
            'valid_sources': len(valid_prices),
            'total_sources': len(prices),
            'validation_threshold': self.validation_threshold
        }
        
        logger.info(f"Price validation for {symbol}: ${final_price:.4f} ({confidence} confidence)")
        
        return final_price, validation_result
    
    def _validate_historical_data(self, datasets: Dict[str, pd.DataFrame], symbol: str) -> Dict:
        """
        Validate historical data across multiple sources.
        
        Args:
            datasets: Dictionary of source_name -> DataFrame
            symbol: Cryptocurrency symbol
            
        Returns:
            Dictionary with validation results
        """
        validation_result = {
            'symbol': symbol,
            'sources_compared': list(datasets.keys()),
            'data_quality_scores': {},
            'price_correlations': {},
            'timestamp_alignment': {},
            'overall_quality': 'unknown'
        }
        
        try:
            # Calculate data quality scores for each source
            for source_name, df in datasets.items():
                quality_score = self._calculate_data_quality_score(df)
                validation_result['data_quality_scores'][source_name] = quality_score
            
            # Compare prices between sources if we have overlapping timestamps
            if len(datasets) >= 2:
                source_names = list(datasets.keys())
                for i in range(len(source_names)):
                    for j in range(i + 1, len(source_names)):
                        source1, source2 = source_names[i], source_names[j]
                        correlation = self._calculate_price_correlation(
                            datasets[source1], datasets[source2]
                        )
                        validation_result['price_correlations'][f"{source1}_vs_{source2}"] = correlation
            
            # Determine overall quality
            avg_quality = np.mean(list(validation_result['data_quality_scores'].values()))
            if avg_quality >= 0.8:
                validation_result['overall_quality'] = 'high'
            elif avg_quality >= 0.6:
                validation_result['overall_quality'] = 'medium'
            else:
                validation_result['overall_quality'] = 'low'
            
        except Exception as e:
            logger.error(f"Error during historical data validation: {e}")
            validation_result['error'] = str(e)
        
        return validation_result
    
    def _calculate_data_quality_score(self, df: pd.DataFrame) -> float:
        """Calculate a quality score for historical data."""
        if df.empty:
            return 0.0
        
        score = 1.0
        
        # Check for missing values
        missing_ratio = df.isnull().sum().sum() / (len(df) * len(df.columns))
        score -= missing_ratio * 0.3
        
        # Check for duplicate timestamps
        duplicate_ratio = df.duplicated(subset=['timestamp']).sum() / len(df)
        score -= duplicate_ratio * 0.2
        
        # Check for reasonable price ranges
        if 'close' in df.columns:
            price_changes = df['close'].pct_change().abs()
            extreme_changes = (price_changes > 0.5).sum() / len(df)  # >50% changes
            score -= extreme_changes * 0.3
        
        # Check OHLC consistency
        if all(col in df.columns for col in ['open', 'high', 'low', 'close']):
            inconsistent = ~((df['high'] >= df['low']) & 
                           (df['high'] >= df['open']) & 
                           (df['high'] >= df['close']) &
                           (df['low'] <= df['open']) & 
                           (df['low'] <= df['close']))
            inconsistent_ratio = inconsistent.sum() / len(df)
            score -= inconsistent_ratio * 0.2
        
        return max(0.0, score)
    
    def _calculate_price_correlation(self, df1: pd.DataFrame, df2: pd.DataFrame) -> float:
        """Calculate price correlation between two datasets."""
        try:
            # Align timestamps and calculate correlation
            df1_aligned = df1.set_index('timestamp')['close'].resample('1H').last()
            df2_aligned = df2.set_index('timestamp')['close'].resample('1H').last()
            
            # Find common timestamps
            common_index = df1_aligned.index.intersection(df2_aligned.index)
            
            if len(common_index) < 2:
                return 0.0
            
            prices1 = df1_aligned.loc[common_index].dropna()
            prices2 = df2_aligned.loc[common_index].dropna()
            
            if len(prices1) < 2 or len(prices2) < 2:
                return 0.0
            
            correlation = np.corrcoef(prices1, prices2)[0, 1]
            return correlation if not np.isnan(correlation) else 0.0
            
        except Exception as e:
            logger.warning(f"Failed to calculate price correlation: {e}")
            return 0.0
    
    def get_source_health_status(self) -> List[Dict]:
        """Get health status of all data sources."""
        return [source.get_health_status() for source in self.sources]
    
    def reset_source_health(self):
        """Reset health status for all sources."""
        for source in self.sources:
            source.is_healthy = True
            source.error_count = 0
            source.success_count = 0
            source.last_error = None
        logger.info("Reset health status for all data sources")
    
    def get_supported_symbols(self) -> List[str]:
        """Get list of symbols supported by at least one data source."""
        all_symbols = set()
        for source in self.sources:
            if hasattr(source, 'symbol_mapping'):
                all_symbols.update(source.symbol_mapping.keys())
        return sorted(list(all_symbols))
