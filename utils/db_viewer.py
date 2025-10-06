"""
Database Viewer Utility

A simple utility script for viewing and debugging sentiment data stored
in the ClickHouse database.
"""

from clickhouse_driver import Client
import pandas as pd
import sys
from datetime import datetime
import argparse
import os


def view_last_entries(host: str = None, port: int = None, limit: int = 10):
    """
    Display the last N entries from the sentiment_data table.
    
    Args:
        host: ClickHouse server host
        port: ClickHouse server port
        limit: Number of entries to display
    """
    try:
        host = host or os.getenv('CLICKHOUSE_HOST', 'localhost')
        port = port or int(os.getenv('CLICKHOUSE_PORT', 9000))
        database = os.getenv('CLICKHOUSE_DATABASE', 'crypto_sentiment')
        
        client = Client(host=host, port=port, database=database)
        
        query = """
        SELECT 
            asset_symbol,
            timestamp,
            source,
            sentiment_label,
            sentiment_score,
            polarity_score,
            weighted_score,
            social_volume,
            created_at
        FROM sentiment_data
        ORDER BY created_at DESC
        LIMIT %(limit)s
        """
        
        result = client.execute(query, {'limit': limit})
        client.disconnect()
        
        if not result:
            print("No data found in the database.")
            return
        
        df = pd.DataFrame(
            result,
            columns=[
                'asset_symbol', 'timestamp', 'source', 'sentiment_label',
                'sentiment_score', 'polarity_score', 'weighted_score',
                'social_volume', 'created_at'
            ]
        )
        
        if df.empty:
            print("No data found in the database.")
            return
        
        print("\n" + "=" * 100)
        print(f"LAST {limit} ENTRIES FROM ClickHouse")
        print("=" * 100 + "\n")
        
        # Format and display each entry
        for idx, row in df.iterrows():
            print(f"Entry #{idx + 1}")
            print(f"  Asset:            {row['asset_symbol']}")
            print(f"  Timestamp:        {row['timestamp']}")
            print(f"  Source:           {row['source']}")
            print(f"  Sentiment:        {row['sentiment_label']} (score: {row['sentiment_score']:.4f})")
            print(f"  Polarity Score:   {row['polarity_score']:.4f}")
            print(f"  Weighted Score:   {row['weighted_score']:.4f}")
            print(f"  Social Volume:    {row['social_volume']}")
            print(f"  Created At:       {row['created_at']}")
            print("-" * 100)
        
        print(f"\nTotal entries displayed: {len(df)}\n")
        
    except Exception as e:
        print(f"An error occurred: {e}")
        print(f"Please ensure ClickHouse is running at {host}:{port}")


def view_asset_summary(db_path: str = "crypto_sentiment.db", asset: str = None):
    """
    Display summary statistics for a specific asset or all assets.
    
    Args:
        db_path: Path to the SQLite database file
        asset: Optional asset name to filter by
    """
    try:
        conn = sqlite3.connect(db_path)
        
        if asset:
            query = """
            SELECT 
                asset,
                COUNT(*) as total_posts,
                AVG(sentiment_score) as avg_sentiment,
                AVG(polarity_score) as avg_polarity,
                AVG(weighted_score) as avg_weighted_score,
                MAX(social_volume) as social_volume,
                MIN(timestamp) as first_timestamp,
                MAX(timestamp) as last_timestamp
            FROM sentiment_data
            WHERE asset = ?
            GROUP BY asset
            """
            df = pd.read_sql_query(query, conn, params=(asset,))
        else:
            query = """
            SELECT 
                asset,
                COUNT(*) as total_posts,
                AVG(sentiment_score) as avg_sentiment,
                AVG(polarity_score) as avg_polarity,
                AVG(weighted_score) as avg_weighted_score,
                MAX(social_volume) as social_volume,
                MIN(timestamp) as first_timestamp,
                MAX(timestamp) as last_timestamp
            FROM sentiment_data
            GROUP BY asset
            ORDER BY total_posts DESC
            """
            df = pd.read_sql_query(query, conn)
        
        conn.close()
        
        if df.empty:
            print(f"No data found{' for ' + asset if asset else ''}.")
            return
        
        print("\n" + "=" * 100)
        print(f"SENTIMENT SUMMARY{' FOR ' + asset.upper() if asset else ' - ALL ASSETS'}")
        print("=" * 100 + "\n")
        
        for idx, row in df.iterrows():
            print(f"Asset: {row['asset']}")
            print(f"  Total Posts:          {int(row['total_posts']):,}")
            print(f"  Avg Sentiment Score:  {row['avg_sentiment']:.4f}")
            print(f"  Avg Polarity Score:   {row['avg_polarity']:.4f}")
            print(f"  Avg Weighted Score:   {row['avg_weighted_score']:.4f}")
            print(f"  Social Volume:        {int(row['social_volume']):,}")
            print(f"  Date Range:           {row['first_timestamp']} to {row['last_timestamp']}")
            print("-" * 100)
        
        print(f"\nTotal assets: {len(df)}\n")
        
    except Exception as e:
        print(f"An error occurred: {e}")


def main():
    """Main function for the database viewer utility."""
    parser = argparse.ArgumentParser(
        description="View and debug crypto sentiment database"
    )
    parser.add_argument(
        "--db",
        default="crypto_sentiment.db",
        help="Path to database file (default: crypto_sentiment.db)"
    )
    parser.add_argument(
        "--limit",
        type=int,
        default=10,
        help="Number of entries to display (default: 10)"
    )
    parser.add_argument(
        "--asset",
        help="View summary for specific asset"
    )
    parser.add_argument(
        "--summary",
        action="store_true",
        help="Show summary statistics instead of raw entries"
    )
    
    args = parser.parse_args()
    
    if args.summary:
        view_asset_summary(args.db, args.asset)
    else:
        view_last_entries(args.db, args.limit)


if __name__ == "__main__":
    main()

