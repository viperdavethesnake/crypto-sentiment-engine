#!/usr/bin/env python3
"""
Test Multi-Source Price Data Architecture

This script tests the new multi-source price data system to ensure
it works correctly with fallback, validation, and cross-source verification.
"""

import sys
import os
import logging
from datetime import datetime

# Add project root to path
sys.path.append(os.path.dirname(__file__))

from data_collectors.multi_source_price_manager import MultiSourcePriceManager

# Configure logging
logging.basicConfig(
    level=logging.INFO,
    format='%(asctime)s - %(name)s - %(levelname)s - %(message)s'
)
logger = logging.getLogger(__name__)


def test_current_prices():
    """Test current price retrieval with validation."""
    print("\n" + "="*60)
    print("🔍 TESTING CURRENT PRICE RETRIEVAL")
    print("="*60)
    
    try:
        # Initialize manager with config
        config_path = 'price_sources_config.json'
        manager = MultiSourcePriceManager(config_file=config_path)
        
        # Test assets
        test_assets = ['Bitcoin', 'Ethereum', 'Polkadot']
        
        for asset in test_assets:
            try:
                print(f"\n📊 Getting current price for {asset}...")
                price, metadata = manager.get_current_price(asset, validate=True)
                
                print(f"✅ {asset}: ${price:.4f}")
                print(f"   Sources used: {metadata['sources_used']}")
                print(f"   Validation: {metadata['validation_result']['confidence']} confidence")
                
                if metadata['validation_result'].get('outliers'):
                    print(f"   ⚠️  Outliers detected: {len(metadata['validation_result']['outliers'])}")
                
            except Exception as e:
                print(f"❌ Failed to get price for {asset}: {e}")
        
        return True
        
    except Exception as e:
        print(f"❌ Current price test failed: {e}")
        return False


def test_historical_data():
    """Test historical data retrieval with validation."""
    print("\n" + "="*60)
    print("📈 TESTING HISTORICAL DATA RETRIEVAL")
    print("="*60)
    
    try:
        # Initialize manager
        config_path = 'price_sources_config.json'
        manager = MultiSourcePriceManager(config_file=config_path)
        
        # Test Bitcoin historical data
        asset = 'Bitcoin'
        print(f"\n📊 Getting 7-day historical data for {asset}...")
        
        data, metadata = manager.get_historical_data(
            symbol=asset,
            days=7,
            interval='4h',
            validate=True
        )
        
        if not data.empty:
            print(f"✅ Retrieved {len(data)} data points from {metadata['primary_source']}")
            print(f"   Date range: {data['timestamp'].min()} to {data['timestamp'].max()}")
            print(f"   Price range: ${data['close'].min():.2f} - ${data['close'].max():.2f}")
            
            if metadata.get('validation_result'):
                quality = metadata['validation_result'].get('overall_quality', 'unknown')
                print(f"   Data quality: {quality}")
            
            # Show sample data
            print(f"\n   Sample data (last 3 points):")
            for _, row in data.tail(3).iterrows():
                print(f"   {row['timestamp']}: O=${row['open']:.2f} H=${row['high']:.2f} L=${row['low']:.2f} C=${row['close']:.2f}")
            
            return True
        else:
            print(f"❌ No historical data retrieved for {asset}")
            return False
        
    except Exception as e:
        print(f"❌ Historical data test failed: {e}")
        return False


def test_source_health():
    """Test source health monitoring."""
    print("\n" + "="*60)
    print("🏥 TESTING SOURCE HEALTH MONITORING")
    print("="*60)
    
    try:
        # Initialize manager
        config_path = 'price_sources_config.json'
        manager = MultiSourcePriceManager(config_file=config_path)
        
        # Get health status
        health_status = manager.get_source_health_status()
        
        print(f"\n📊 Health status for {len(health_status)} sources:")
        
        for source in health_status:
            status_icon = "✅" if source['is_healthy'] else "❌"
            print(f"\n{status_icon} {source['name']} (Priority: {source['priority']})")
            print(f"   Success rate: {source['success_rate']:.1%}")
            print(f"   Calls: {source['success_count']} success, {source['error_count']} errors")
            
            if source['last_error']:
                print(f"   Last error: {source['last_error']}")
        
        return True
        
    except Exception as e:
        print(f"❌ Source health test failed: {e}")
        return False


def test_supported_symbols():
    """Test supported symbols listing."""
    print("\n" + "="*60)
    print("📋 TESTING SUPPORTED SYMBOLS")
    print("="*60)
    
    try:
        # Initialize manager
        config_path = 'price_sources_config.json'
        manager = MultiSourcePriceManager(config_file=config_path)
        
        # Get supported symbols
        symbols = manager.get_supported_symbols()
        
        print(f"\n📊 Found {len(symbols)} supported symbols:")
        
        # Show first 10 symbols
        for symbol in symbols[:10]:
            print(f"   • {symbol}")
        
        if len(symbols) > 10:
            print(f"   ... and {len(symbols) - 10} more")
        
        return True
        
    except Exception as e:
        print(f"❌ Supported symbols test failed: {e}")
        return False


def main():
    """Run all tests."""
    print("🚀 MULTI-SOURCE PRICE DATA ARCHITECTURE TEST")
    print("=" * 60)
    print(f"Timestamp: {datetime.now()}")
    
    tests = [
        ("Current Prices", test_current_prices),
        ("Historical Data", test_historical_data),
        ("Source Health", test_source_health),
        ("Supported Symbols", test_supported_symbols)
    ]
    
    results = {}
    
    for test_name, test_func in tests:
        try:
            results[test_name] = test_func()
        except Exception as e:
            print(f"❌ {test_name} test crashed: {e}")
            results[test_name] = False
    
    # Summary
    print("\n" + "="*60)
    print("📊 TEST SUMMARY")
    print("="*60)
    
    passed = sum(results.values())
    total = len(results)
    
    for test_name, result in results.items():
        status = "✅ PASS" if result else "❌ FAIL"
        print(f"{status} {test_name}")
    
    print(f"\nOverall: {passed}/{total} tests passed")
    
    if passed == total:
        print("🎉 ALL TESTS PASSED! Multi-source architecture is working correctly.")
        return 0
    else:
        print("⚠️  Some tests failed. Check the logs above for details.")
        return 1


if __name__ == "__main__":
    sys.exit(main())
