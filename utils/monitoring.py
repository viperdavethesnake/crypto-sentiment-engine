"""
MLOps Monitoring and Health Checks

This module provides critical health checks for the crypto sentiment engine
to ensure data pipeline integrity and system availability.

Main Functions:
- Redis connectivity checks
- ClickHouse connectivity checks
- Data freshness validation
- System health status reporting
"""

import os
import logging
from datetime import datetime, timedelta
from typing import Dict, Optional
import redis
from clickhouse_driver import Client

logger = logging.getLogger(__name__)


class PipelineHealthStatus:
    """
    Health status result for pipeline monitoring.
    """
    def __init__(self):
        self.redis_connected = False
        self.clickhouse_connected = False
        self.data_fresh = False
        self.last_data_timestamp = None
        self.errors = []
    
    @property
    def is_healthy(self) -> bool:
        """Check if all health checks passed."""
        return self.redis_connected and self.clickhouse_connected and self.data_fresh
    
    def to_dict(self) -> Dict:
        """Convert health status to dictionary."""
        return {
            'redis_connected': self.redis_connected,
            'clickhouse_connected': self.clickhouse_connected,
            'data_fresh': self.data_fresh,
            'last_data_timestamp': str(self.last_data_timestamp) if self.last_data_timestamp else None,
            'is_healthy': self.is_healthy,
            'errors': self.errors
        }


def check_redis_connectivity(
    host: str = None,
    port: int = None,
    db: int = None,
    password: str = None
) -> bool:
    """
    Check if Redis is accessible and responsive.
    
    Args:
        host: Redis host (defaults to env var or localhost)
        port: Redis port (defaults to env var or 6379)
        db: Redis database number (defaults to env var or 0)
        password: Redis password (optional)
    
    Returns:
        True if Redis is connected and responsive, False otherwise
    """
    try:
        redis_host = host or os.getenv('REDIS_HOST', 'localhost')
        redis_port = int(port or os.getenv('REDIS_PORT', 6379))
        redis_db = int(db or os.getenv('REDIS_DB', 0))
        redis_password = password or os.getenv('REDIS_PASSWORD', None)
        
        # Create Redis client
        redis_client = redis.Redis(
            host=redis_host,
            port=redis_port,
            db=redis_db,
            password=redis_password,
            socket_connect_timeout=5,
            socket_timeout=5,
            decode_responses=True
        )
        
        # Test connection with PING
        redis_client.ping()
        
        logger.info(f"✓ Redis connectivity check passed: {redis_host}:{redis_port}/{redis_db}")
        return True
        
    except redis.ConnectionError as e:
        logger.critical(f"✗ Redis connectivity check FAILED - Connection error: {e}")
        return False
    except redis.TimeoutError as e:
        logger.critical(f"✗ Redis connectivity check FAILED - Timeout error: {e}")
        return False
    except Exception as e:
        logger.critical(f"✗ Redis connectivity check FAILED - Unexpected error: {e}")
        return False


def check_clickhouse_connectivity(
    host: str = None,
    port: int = None,
    database: str = None,
    user: str = None,
    password: str = None
) -> bool:
    """
    Check if ClickHouse is accessible and responsive.
    
    Args:
        host: ClickHouse host (defaults to env var or localhost)
        port: ClickHouse port (defaults to env var or 9000)
        database: Database name (defaults to env var or crypto101)
        user: ClickHouse user (defaults to env var or click)
        password: ClickHouse password (defaults to env var or house)
    
    Returns:
        True if ClickHouse is connected and responsive, False otherwise
    """
    try:
        ch_host = host or os.getenv('CLICKHOUSE_HOST', 'localhost')
        ch_port = int(port or os.getenv('CLICKHOUSE_PORT', 9000))
        ch_database = database or os.getenv('CLICKHOUSE_DATABASE', 'crypto101')
        ch_user = user or os.getenv('CLICKHOUSE_USER', 'click')
        ch_password = password or os.getenv('CLICKHOUSE_PASSWORD', 'house')
        
        # Create ClickHouse client
        client = Client(
            host=ch_host,
            port=ch_port,
            database=ch_database,
            user=ch_user,
            password=ch_password,
            connect_timeout=5,
            send_receive_timeout=5
        )
        
        # Test connection with simple query
        result = client.execute('SELECT 1')
        
        if result and result[0][0] == 1:
            logger.info(f"✓ ClickHouse connectivity check passed: {ch_host}:{ch_port}/{ch_database}")
            return True
        else:
            logger.critical("✗ ClickHouse connectivity check FAILED - Invalid response")
            return False
        
    except Exception as e:
        logger.critical(f"✗ ClickHouse connectivity check FAILED: {e}")
        return False


def check_data_freshness(
    max_age_hours: int = 6,
    host: str = None,
    port: int = None,
    database: str = None,
    user: str = None,
    password: str = None
) -> tuple[bool, Optional[datetime]]:
    """
    Verify that the latest data in ClickHouse is recent (less than max_age_hours old).
    
    This check ensures the data pipeline is actively collecting and storing data.
    
    Args:
        max_age_hours: Maximum acceptable age of data in hours (default: 6)
        host: ClickHouse host (optional)
        port: ClickHouse port (optional)
        database: Database name (optional)
        user: ClickHouse user (optional)
        password: ClickHouse password (optional)
    
    Returns:
        Tuple of (is_fresh: bool, last_timestamp: datetime)
    """
    try:
        ch_host = host or os.getenv('CLICKHOUSE_HOST', 'localhost')
        ch_port = int(port or os.getenv('CLICKHOUSE_PORT', 9000))
        ch_database = database or os.getenv('CLICKHOUSE_DATABASE', 'crypto101')
        ch_user = user or os.getenv('CLICKHOUSE_USER', 'click')
        ch_password = password or os.getenv('CLICKHOUSE_PASSWORD', 'house')
        
        # Create ClickHouse client
        client = Client(
            host=ch_host,
            port=ch_port,
            database=ch_database,
            user=ch_user,
            password=ch_password,
            connect_timeout=5,
            send_receive_timeout=10
        )
        
        # Query for the latest timestamp in sentiment_data table
        query = """
        SELECT MAX(timestamp) as latest_timestamp
        FROM sentiment_data
        """
        
        result = client.execute(query)
        
        if not result or not result[0][0]:
            logger.critical("✗ Data freshness check FAILED - No data found in sentiment_data table")
            return False, None
        
        latest_timestamp = result[0][0]
        
        # Convert to datetime if needed
        if not isinstance(latest_timestamp, datetime):
            latest_timestamp = datetime.fromisoformat(str(latest_timestamp))
        
        # Calculate age
        now = datetime.now()
        age = now - latest_timestamp
        age_hours = age.total_seconds() / 3600
        
        is_fresh = age_hours <= max_age_hours
        
        if is_fresh:
            logger.info(
                f"✓ Data freshness check passed: Latest data is {age_hours:.1f} hours old "
                f"(threshold: {max_age_hours} hours) - {latest_timestamp}"
            )
        else:
            logger.critical(
                f"✗ Data freshness check FAILED: Latest data is {age_hours:.1f} hours old "
                f"(threshold: {max_age_hours} hours) - {latest_timestamp}"
            )
        
        return is_fresh, latest_timestamp
        
    except Exception as e:
        logger.critical(f"✗ Data freshness check FAILED: {e}")
        return False, None


def check_pipeline_health(max_data_age_hours: int = 6) -> PipelineHealthStatus:
    """
    Perform comprehensive pipeline health checks.
    
    This function performs three critical checks:
    1. Redis connectivity
    2. ClickHouse connectivity
    3. Data freshness (latest data < max_data_age_hours old)
    
    If any check fails, a critical error is logged and the health status
    reflects the failure.
    
    Args:
        max_data_age_hours: Maximum acceptable age of data in hours (default: 6)
    
    Returns:
        PipelineHealthStatus object with detailed health information
    
    Example:
        >>> health = check_pipeline_health()
        >>> if not health.is_healthy:
        ...     print(f"Pipeline unhealthy: {health.errors}")
        ...     sys.exit(1)
    """
    logger.info("=" * 60)
    logger.info("PIPELINE HEALTH CHECK - STARTING")
    logger.info("=" * 60)
    
    status = PipelineHealthStatus()
    
    # Check 1: Redis Connectivity
    logger.info("\n[CHECK 1/3] Redis Connectivity...")
    status.redis_connected = check_redis_connectivity()
    if not status.redis_connected:
        status.errors.append("Redis connection failed")
    
    # Check 2: ClickHouse Connectivity
    logger.info("\n[CHECK 2/3] ClickHouse Connectivity...")
    status.clickhouse_connected = check_clickhouse_connectivity()
    if not status.clickhouse_connected:
        status.errors.append("ClickHouse connection failed")
    
    # Check 3: Data Freshness
    logger.info(f"\n[CHECK 3/3] Data Freshness (max age: {max_data_age_hours} hours)...")
    status.data_fresh, status.last_data_timestamp = check_data_freshness(max_data_age_hours)
    if not status.data_fresh:
        if status.last_data_timestamp:
            age_hours = (datetime.now() - status.last_data_timestamp).total_seconds() / 3600
            status.errors.append(f"Data is stale ({age_hours:.1f} hours old)")
        else:
            status.errors.append("No data found in ClickHouse")
    
    # Final health summary
    logger.info("\n" + "=" * 60)
    if status.is_healthy:
        logger.info("✓✓✓ PIPELINE HEALTH CHECK - ALL CHECKS PASSED ✓✓✓")
    else:
        logger.critical("✗✗✗ PIPELINE HEALTH CHECK - FAILURES DETECTED ✗✗✗")
        logger.critical(f"Errors: {', '.join(status.errors)}")
    logger.info("=" * 60)
    
    return status


def get_system_metrics() -> Dict:
    """
    Get additional system metrics for monitoring dashboards.
    
    Returns:
        Dictionary with system metrics
    """
    try:
        import psutil
        
        return {
            'cpu_percent': psutil.cpu_percent(interval=1),
            'memory_percent': psutil.virtual_memory().percent,
            'disk_percent': psutil.disk_usage('/').percent,
            'timestamp': datetime.now().isoformat()
        }
    except ImportError:
        logger.warning("psutil not installed, system metrics unavailable")
        return {}
    except Exception as e:
        logger.error(f"Error getting system metrics: {e}")
        return {}


def log_health_status_to_redis(
    health_status: PipelineHealthStatus,
    redis_host: str = None,
    redis_port: int = None
) -> bool:
    """
    Log the health status to Redis for external monitoring systems.
    
    Args:
        health_status: PipelineHealthStatus object
        redis_host: Redis host (optional)
        redis_port: Redis port (optional)
    
    Returns:
        True if successfully logged, False otherwise
    """
    try:
        if not health_status.redis_connected:
            # Don't try to log to Redis if Redis check failed
            return False
        
        import json
        
        redis_host = redis_host or os.getenv('REDIS_HOST', 'localhost')
        redis_port = int(redis_port or os.getenv('REDIS_PORT', 6379))
        
        redis_client = redis.Redis(
            host=redis_host,
            port=redis_port,
            decode_responses=True
        )
        
        # Store health status with TTL of 1 hour
        health_data = health_status.to_dict()
        health_data['checked_at'] = datetime.now().isoformat()
        
        redis_client.setex(
            'pipeline_health_status',
            3600,  # 1 hour TTL
            json.dumps(health_data)
        )
        
        logger.info("✓ Health status logged to Redis")
        return True
        
    except Exception as e:
        logger.error(f"Failed to log health status to Redis: {e}")
        return False

