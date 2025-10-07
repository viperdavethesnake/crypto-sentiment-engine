"""
ClickHouse Data Store

This module handles all interactions with the ClickHouse analytical database,
providing high-performance storage and retrieval of time-series sentiment data.
"""

from clickhouse_driver import Client
import pandas as pd
from datetime import datetime, timedelta
from typing import List, Dict, Optional
import logging
import os

logger = logging.getLogger(__name__)


class ClickHouseDataStore:
    """
    Manages ClickHouse connections and operations for sentiment data storage.
    
    Uses the MergeTree engine optimized for time-series analytical queries.
    """
    
    def __init__(self, host: str = None, port: int = None, database: str = None, 
                 user: str = None, password: str = None):
        """
        Initialize the ClickHouse data store.
        
        Args:
            host: ClickHouse server host (defaults to env var or localhost)
            port: ClickHouse server port (defaults to env var or 9000)
            database: Database name (defaults to env var or crypto101)
            user: ClickHouse user (defaults to env var or click)
            password: ClickHouse password (defaults to env var or house)
        """
        self.host = host or os.getenv('CLICKHOUSE_HOST', 'localhost')
        self.port = int(port or os.getenv('CLICKHOUSE_PORT', 9000))
        self.database = database or os.getenv('CLICKHOUSE_DATABASE', 'crypto101')
        self.user = user or os.getenv('CLICKHOUSE_USER', 'click')
        self.password = password or os.getenv('CLICKHOUSE_PASSWORD', 'house')
        
        try:
            self.client = Client(
                host=self.host,
                port=self.port,
                database=self.database,
                user=self.user,
                password=self.password
            )
            logger.info(f"Connected to ClickHouse at {self.host}:{self.port}/{self.database} as {self.user}")
        except Exception as e:
            logger.error(f"Failed to connect to ClickHouse: {e}")
            raise
        
        # Create database and table if they don't exist
        self._initialize_database()
    
    def _initialize_database(self):
        """Create the database and sentiment data table with MergeTree engine."""
        try:
            # Create database if it doesn't exist
            self.client.execute(f"CREATE DATABASE IF NOT EXISTS {self.database}")
            
            # Create the main sentiment data table with MergeTree engine
            create_table_query = """
            CREATE TABLE IF NOT EXISTS sentiment_data (
                asset_symbol String,
                timestamp DateTime,
                source String,
                raw_text String,
                cleaned_text String,
                sentiment_label String,
                sentiment_score Float64,
                polarity_score Float64,
                author_follower_count UInt32,
                upvote_score UInt32,
                weighted_score Float64,
                social_volume UInt32,
                post_id String,
                subreddit String,
                author_id String,
                created_at DateTime DEFAULT now()
            ) ENGINE = MergeTree()
            ORDER BY (asset_symbol, timestamp)
            PARTITION BY toYYYYMM(timestamp)
            SETTINGS index_granularity = 8192
            """
            
            self.client.execute(create_table_query)
            logger.info("ClickHouse table 'sentiment_data' created/verified with MergeTree engine")
            
        except Exception as e:
            logger.error(f"Error initializing ClickHouse database: {e}")
            raise
    
    def insert_sentiment_data(self, data: List[Dict]):
        """
        Insert sentiment data into ClickHouse.
        
        Args:
            data: List of dictionaries containing sentiment data
        """
        if not data:
            logger.warning("No data to insert")
            return
        
        try:
            # Prepare data for insertion
            records = []
            for record in data:
                records.append({
                    'asset_symbol': record.get('asset', ''),
                    'timestamp': record.get('timestamp', datetime.now()),
                    'source': record.get('source', ''),
                    'raw_text': record.get('raw_text', ''),
                    'cleaned_text': record.get('cleaned_text', ''),
                    'sentiment_label': record.get('sentiment_label', 'neutral'),
                    'sentiment_score': float(record.get('sentiment_score', 0.0)),
                    'polarity_score': float(record.get('polarity_score', 0.0)),
                    'author_follower_count': int(record.get('author_follower_count', 0)),
                    'upvote_score': int(record.get('upvote_score', 0)),
                    'weighted_score': float(record.get('weighted_score', 0.0)),
                    'social_volume': int(record.get('social_volume', 0)),
                    'post_id': record.get('post_id', ''),
                    'subreddit': record.get('subreddit', ''),
                    'author_id': record.get('author_id', '')
                })
            
            # Insert data (created_at will use DEFAULT now())
            self.client.execute(
                'INSERT INTO sentiment_data (asset_symbol, timestamp, source, raw_text, cleaned_text, sentiment_label, sentiment_score, polarity_score, author_follower_count, upvote_score, weighted_score, social_volume, post_id, subreddit, author_id) VALUES',
                records
            )
            
            logger.info(f"Inserted {len(records)} records into ClickHouse")
            
        except Exception as e:
            logger.error(f"Error inserting data into ClickHouse: {e}")
            raise
    
    def insert_data(self, df: pd.DataFrame):
        """
        Insert data from a Pandas DataFrame using high-speed columnar inserts.
        
        This method uses clickhouse-driver's optimized DataFrame insertion for
        maximum performance with large datasets.
        
        Args:
            df: Pandas DataFrame with sentiment data
        """
        if df.empty:
            logger.warning("Empty DataFrame, nothing to insert")
            return
        
        try:
            # Ensure required columns exist
            required_columns = {
                'asset_symbol', 'timestamp', 'weighted_score', 'social_volume'
            }
            
            if not required_columns.issubset(df.columns):
                missing = required_columns - set(df.columns)
                raise ValueError(f"DataFrame missing required columns: {missing}")
            
            # Prepare DataFrame for insertion
            df_to_insert = df.copy()
            
            # Ensure proper data types
            df_to_insert['timestamp'] = pd.to_datetime(df_to_insert['timestamp'])
            df_to_insert['weighted_score'] = df_to_insert['weighted_score'].astype(float)
            df_to_insert['social_volume'] = df_to_insert['social_volume'].astype(int)
            
            # Convert DataFrame to list of tuples for insertion
            columns = list(df_to_insert.columns)
            data = [tuple(row) for row in df_to_insert.values]
            
            # Build insert query
            placeholders = ', '.join(['%s'] * len(columns))
            query = f"INSERT INTO sentiment_data ({', '.join(columns)}) VALUES"
            
            # Execute batch insert
            self.client.execute(query, data)
            
            logger.info(f"Inserted {len(data)} rows from DataFrame using columnar insert")
            
        except Exception as e:
            logger.error(f"Error inserting DataFrame into ClickHouse: {e}")
            raise
    
    def fetch_historical_data(self, symbol: str, days: int = 7) -> pd.DataFrame:
        """
        Query ClickHouse for historical sentiment data needed for feature engineering.
        
        Args:
            symbol: Asset symbol to query (e.g., 'Bitcoin')
            days: Number of days of historical data to retrieve
            
        Returns:
            Clean Pandas DataFrame with sentiment data, efficiently filtered by 
            asset symbol and time range
        """
        try:
            # Calculate the date range
            end_date = datetime.now()
            start_date = end_date - timedelta(days=days)
            
            # Query with efficient filtering
            query = """
            SELECT 
                asset_symbol,
                timestamp,
                sentiment_label,
                sentiment_score,
                polarity_score,
                weighted_score,
                social_volume,
                author_follower_count,
                upvote_score,
                source
            FROM sentiment_data
            WHERE asset_symbol = %(symbol)s
              AND timestamp >= %(start_date)s
              AND timestamp <= %(end_date)s
            ORDER BY timestamp ASC
            """
            
            # Execute query and convert to DataFrame
            result = self.client.execute(
                query,
                {'symbol': symbol, 'start_date': start_date, 'end_date': end_date}
            )
            
            # Convert to DataFrame with proper column names
            if result:
                df = pd.DataFrame(
                    result,
                    columns=[
                        'asset_symbol', 'timestamp', 'sentiment_label', 'sentiment_score',
                        'polarity_score', 'weighted_score', 'social_volume',
                        'author_follower_count', 'upvote_score', 'source'
                    ]
                )
                
                # Ensure proper data types
                df['timestamp'] = pd.to_datetime(df['timestamp'])
                df['sentiment_score'] = df['sentiment_score'].astype(float)
                df['polarity_score'] = df['polarity_score'].astype(float)
                df['weighted_score'] = df['weighted_score'].astype(float)
                
                logger.info(f"Retrieved {len(df)} records for {symbol} from last {days} days")
                return df
            else:
                logger.warning(f"No historical data found for {symbol}")
                return pd.DataFrame()
                
        except Exception as e:
            logger.error(f"Error fetching historical data for {symbol}: {e}")
            return pd.DataFrame()
    
    def get_aggregated_sentiment(self, symbol: str, hours: int = 24) -> Dict:
        """
        Get aggregated sentiment metrics for an asset over a time period.
        
        Args:
            symbol: Asset symbol to query
            hours: Number of hours to aggregate over
            
        Returns:
            Dictionary with aggregated metrics
        """
        try:
            start_time = datetime.now() - timedelta(hours=hours)
            
            query = """
            SELECT 
                avg(weighted_score) as avg_weighted_score,
                avg(sentiment_score) as avg_sentiment_score,
                sum(social_volume) as total_volume,
                count(*) as post_count,
                max(timestamp) as latest_timestamp
            FROM sentiment_data
            WHERE asset_symbol = %(symbol)s
              AND timestamp >= %(start_time)s
            """
            
            result = self.client.execute(
                query,
                {'symbol': symbol, 'start_time': start_time}
            )
            
            if result and result[0]:
                return {
                    'avg_weighted_score': float(result[0][0] or 0.0),
                    'avg_sentiment_score': float(result[0][1] or 0.0),
                    'total_volume': int(result[0][2] or 0),
                    'post_count': int(result[0][3] or 0),
                    'latest_timestamp': result[0][4]
                }
            else:
                return {
                    'avg_weighted_score': 0.0,
                    'avg_sentiment_score': 0.0,
                    'total_volume': 0,
                    'post_count': 0,
                    'latest_timestamp': None
                }
                
        except Exception as e:
            logger.error(f"Error getting aggregated sentiment for {symbol}: {e}")
            return {}
    
    def get_all_assets(self) -> List[str]:
        """
        Get list of all unique asset symbols in the database.
        
        Returns:
            List of asset symbols
        """
        try:
            query = "SELECT DISTINCT asset_symbol FROM sentiment_data ORDER BY asset_symbol"
            result = self.client.execute(query)
            return [row[0] for row in result]
        except Exception as e:
            logger.error(f"Error fetching asset list: {e}")
            return []
    
    def close(self):
        """Close the ClickHouse connection."""
        try:
            self.client.disconnect()
            logger.info("ClickHouse connection closed")
        except Exception as e:
            logger.warning(f"Error closing ClickHouse connection: {e}")

