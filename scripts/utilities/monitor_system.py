#!/usr/bin/env python3
"""
Crypto Sentiment Engine - System Monitor

This script provides comprehensive monitoring of the crypto sentiment engine,
including database status, prediction results, and system health.
"""

import os
import sys
from datetime import datetime, timedelta
from clickhouse_driver import Client
import redis
import pandas as pd
from typing import Dict, List, Optional

def check_clickhouse_connection() -> Dict:
    """Check ClickHouse connection and data status."""
    try:
        host = os.getenv('CLICKHOUSE_HOST', 'localhost')
        port = int(os.getenv('CLICKHOUSE_PORT', 9000))
        database = os.getenv('CLICKHOUSE_DATABASE', 'crypto101')
        user = os.getenv('CH_USER', 'click')
        password = os.getenv('CH_PASSWORD', 'house')
        
        client = Client(host=host, port=port, database=database, user=user, password=password)
        
        # Check total records
        total_records = client.execute("SELECT COUNT(*) FROM sentiment_data")[0][0]
        
        # Check records by asset
        assets_query = """
        SELECT asset_symbol, COUNT(*) as count 
        FROM sentiment_data 
        GROUP BY asset_symbol 
        ORDER BY count DESC
        """
        assets_data = client.execute(assets_query)
        
        # Check recent data (last 24 hours)
        recent_query = """
        SELECT COUNT(*) 
        FROM sentiment_data 
        WHERE timestamp >= now() - INTERVAL 1 DAY
        """
        recent_records = client.execute(recent_query)[0][0]
        
        # Check data sources
        sources_query = """
        SELECT source, COUNT(*) as count 
        FROM sentiment_data 
        GROUP BY source
        """
        sources_data = client.execute(sources_query)
        
        client.disconnect()
        
        return {
            'status': 'connected',
            'total_records': total_records,
            'recent_records_24h': recent_records,
            'assets': dict(assets_data),
            'sources': dict(sources_data)
        }
        
    except Exception as e:
        return {'status': 'error', 'error': str(e)}

def check_redis_connection() -> Dict:
    """Check Redis connection and cache status."""
    try:
        host = os.getenv('REDIS_HOST', 'localhost')
        port = int(os.getenv('REDIS_PORT', 6379))
        db = int(os.getenv('REDIS_DB', 0))
        
        r = redis.Redis(host=host, port=port, db=db)
        r.ping()
        
        # Get key count
        key_count = r.dbsize()
        
        # Get some sample keys
        keys = r.keys('*')[:10]
        
        return {
            'status': 'connected',
            'key_count': key_count,
            'sample_keys': [k.decode() for k in keys]
        }
        
    except Exception as e:
        return {'status': 'error', 'error': str(e)}

def check_prediction_files() -> Dict:
    """Check for prediction and ranking files."""
    results = {
        'csv_files': [],
        'parquet_files': [],
        'model_files': []
    }
    
    # Check for CSV files
    for file in os.listdir('.'):
        if file.endswith('.csv'):
            results['csv_files'].append(file)
    
    # Check data directories
    data_dirs = ['data/features', 'data/models', 'data/cache']
    for dir_path in data_dirs:
        if os.path.exists(dir_path):
            for file in os.listdir(dir_path):
                if file.endswith('.parquet'):
                    results['parquet_files'].append(f"{dir_path}/{file}")
                elif file.endswith('.pkl') or file.endswith('.joblib'):
                    results['model_files'].append(f"{dir_path}/{file}")
    
    return results

def get_system_status() -> Dict:
    """Get comprehensive system status."""
    print("🔍 CRYPTO SENTIMENT ENGINE - SYSTEM MONITOR")
    print("=" * 60)
    print(f"📅 Check Time: {datetime.now().strftime('%Y-%m-%d %H:%M:%S')}")
    print()
    
    # Check ClickHouse
    print("📊 DATABASE STATUS (ClickHouse)")
    print("-" * 40)
    ch_status = check_clickhouse_connection()
    if ch_status['status'] == 'connected':
        print(f"✅ Connected to ClickHouse")
        print(f"📈 Total Records: {ch_status['total_records']:,}")
        print(f"🕐 Recent (24h): {ch_status['recent_records_24h']:,}")
        
        if ch_status['assets']:
            print(f"💰 Assets with data: {len(ch_status['assets'])}")
            for asset, count in list(ch_status['assets'].items())[:5]:
                print(f"   • {asset}: {count:,} records")
        else:
            print("⚠️  No asset data found")
            
        if ch_status['sources']:
            print(f"📱 Data sources: {', '.join(ch_status['sources'].keys())}")
    else:
        print(f"❌ ClickHouse Error: {ch_status['error']}")
    print()
    
    # Check Redis
    print("🚀 CACHE STATUS (Redis)")
    print("-" * 40)
    redis_status = check_redis_connection()
    if redis_status['status'] == 'connected':
        print(f"✅ Connected to Redis")
        print(f"🔑 Keys in cache: {redis_status['key_count']}")
        if redis_status['sample_keys']:
            print(f"📝 Sample keys: {', '.join(redis_status['sample_keys'][:3])}")
    else:
        print(f"❌ Redis Error: {redis_status['error']}")
    print()
    
    # Check Files
    print("📁 PREDICTION FILES")
    print("-" * 40)
    files = check_prediction_files()
    
    if files['csv_files']:
        print(f"📊 CSV Files: {len(files['csv_files'])}")
        for file in files['csv_files']:
            print(f"   • {file}")
    else:
        print("⚠️  No CSV files found")
    
    if files['parquet_files']:
        print(f"🗂️  Parquet Files: {len(files['parquet_files'])}")
        for file in files['parquet_files']:
            print(f"   • {file}")
    else:
        print("⚠️  No parquet files found")
    
    if files['model_files']:
        print(f"🤖 Model Files: {len(files['model_files'])}")
        for file in files['model_files']:
            print(f"   • {file}")
    else:
        print("⚠️  No model files found")
    print()
    
    # Prediction Status
    print("🔮 PREDICTION STATUS")
    print("-" * 40)
    if ch_status['status'] == 'connected' and ch_status['total_records'] > 0:
        if ch_status['total_records'] >= 1000:
            print("✅ Sufficient data for predictions")
            print("💡 Run pipeline to generate predictions")
        else:
            print(f"⚠️  Limited data ({ch_status['total_records']} records)")
            print("💡 Need more data for reliable predictions")
    else:
        print("❌ No data available for predictions")
        print("💡 Run pipeline to collect data first")
    print()
    
    # Recommendations
    print("💡 RECOMMENDATIONS")
    print("-" * 40)
    if ch_status['status'] == 'connected' and ch_status['total_records'] == 0:
        print("1. 🔧 Fix ClickHouse insert issue (created_at field)")
        print("2. 🚀 Run pipeline to collect data")
        print("3. 📊 Monitor data collection progress")
    elif ch_status['status'] == 'connected' and ch_status['total_records'] < 1000:
        print("1. 🚀 Run pipeline multiple times to build data")
        print("2. ⏰ Wait for 3-7 days of historical data")
        print("3. 📈 Predictions will activate automatically")
    elif ch_status['status'] == 'connected' and ch_status['total_records'] >= 1000:
        print("1. 🎯 Run pipeline to generate predictions")
        print("2. 📊 Check for investment rankings")
        print("3. 📈 Monitor prediction accuracy")
    else:
        print("1. 🔧 Fix database connection issues")
        print("2. 🚀 Run pipeline once fixed")
    
    return {
        'clickhouse': ch_status,
        'redis': redis_status,
        'files': files
    }

if __name__ == "__main__":
    get_system_status()
