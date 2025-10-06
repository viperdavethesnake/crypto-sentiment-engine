"""
FastAPI Wrapper for Crypto Sentiment Engine

Provides low-latency REST API endpoints that serve cached investment signals
from Redis without querying the analytical database.
"""

from fastapi import FastAPI, HTTPException, status
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import JSONResponse
import redis
import json
import os
import logging
from typing import Dict, List, Optional
from datetime import datetime

# Configure logging
logging.basicConfig(
    level=logging.INFO,
    format='%(asctime)s - %(name)s - %(levelname)s - %(message)s'
)
logger = logging.getLogger(__name__)

# Initialize FastAPI app
app = FastAPI(
    title="Crypto Sentiment API",
    description="Real-time cryptocurrency investment signals powered by AI sentiment analysis",
    version="1.0.0"
)

# Configure CORS
app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],  # Configure appropriately for production
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

# Redis configuration
REDIS_HOST = os.getenv('REDIS_HOST', 'localhost')
REDIS_PORT = int(os.getenv('REDIS_PORT', 6379))
REDIS_DB = int(os.getenv('REDIS_DB', 0))


def get_redis_client() -> redis.Redis:
    """Get a Redis client connection."""
    return redis.Redis(
        host=REDIS_HOST,
        port=REDIS_PORT,
        db=REDIS_DB,
        decode_responses=True
    )


@app.get("/")
def root():
    """Root endpoint with API information."""
    return {
        "name": "Crypto Sentiment API",
        "version": "1.0.0",
        "status": "running",
        "endpoints": {
            "top_signals": "/api/v1/top-signals",
            "asset_signal": "/api/v1/signal/{asset}",
            "health": "/health"
        }
    }


@app.get("/health")
def health_check():
    """Health check endpoint."""
    try:
        redis_client = get_redis_client()
        redis_client.ping()
        redis_client.close()
        return {
            "status": "healthy",
            "redis": "connected",
            "timestamp": datetime.now().isoformat()
        }
    except redis.ConnectionError:
        return JSONResponse(
            status_code=status.HTTP_503_SERVICE_UNAVAILABLE,
            content={
                "status": "unhealthy",
                "redis": "disconnected",
                "timestamp": datetime.now().isoformat()
            }
        )


@app.get("/api/v1/top-signals")
def get_top_signals() -> Dict:
    """
    Get the top 10 cryptocurrency investment signals.
    
    This endpoint reads from Redis cache only and does NOT query
    the analytical database, ensuring sub-millisecond response times.
    
    Returns:
        JSON with top investment signals
        
    Raises:
        HTTPException 503: If cache is empty (pipeline still running)
        HTTPException 500: If Redis connection fails
    """
    try:
        # Connect to Redis
        redis_client = get_redis_client()
        
        # Attempt to read cached signals
        cached_data = redis_client.get('top_investment_signals')
        
        # Close connection
        redis_client.close()
        
        # Check if data exists
        if cached_data is None:
            logger.warning("Cache miss: top_investment_signals key not found")
            raise HTTPException(
                status_code=status.HTTP_503_SERVICE_UNAVAILABLE,
                detail={
                    "error": "Pipeline running",
                    "message": "Investment signals are currently being generated. Please try again in a few moments.",
                    "retry_after": 60
                }
            )
        
        # Parse JSON data
        signals_data = json.loads(cached_data)
        
        logger.info(f"Served {signals_data['count']} signals from cache")
        
        return {
            "status": "success",
            "data": signals_data,
            "source": "cache",
            "cache_hit": True
        }
        
    except redis.ConnectionError as e:
        logger.error(f"Redis connection error: {e}")
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail={
                "error": "Cache unavailable",
                "message": "Unable to connect to cache service. Please try again later."
            }
        )
    except json.JSONDecodeError as e:
        logger.error(f"JSON decode error: {e}")
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail={
                "error": "Data corruption",
                "message": "Cached data is corrupted. Pipeline will regenerate on next run."
            }
        )
    except Exception as e:
        logger.error(f"Unexpected error: {e}")
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail={
                "error": "Internal server error",
                "message": str(e)
            }
        )


@app.get("/api/v1/signal/{asset}")
def get_asset_signal(asset: str) -> Dict:
    """
    Get investment signal for a specific cryptocurrency asset.
    
    Args:
        asset: Asset symbol (e.g., 'Bitcoin', 'Ethereum')
        
    Returns:
        JSON with asset-specific signal data
        
    Raises:
        HTTPException 404: If asset signal not found in cache
        HTTPException 500: If Redis connection fails
    """
    try:
        # Connect to Redis
        redis_client = get_redis_client()
        
        # Attempt to read cached signal
        asset_key = f"signal:{asset}"
        cached_data = redis_client.get(asset_key)
        
        # Close connection
        redis_client.close()
        
        # Check if data exists
        if cached_data is None:
            logger.warning(f"Cache miss: signal for {asset} not found")
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND,
                detail={
                    "error": "Signal not found",
                    "message": f"No cached signal found for asset: {asset}",
                    "asset": asset
                }
            )
        
        # Parse JSON data
        signal_data = json.loads(cached_data)
        
        logger.info(f"Served signal for {asset} from cache")
        
        return {
            "status": "success",
            "data": signal_data,
            "source": "cache",
            "cache_hit": True
        }
        
    except redis.ConnectionError as e:
        logger.error(f"Redis connection error: {e}")
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail={
                "error": "Cache unavailable",
                "message": "Unable to connect to cache service."
            }
        )
    except json.JSONDecodeError as e:
        logger.error(f"JSON decode error: {e}")
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail={
                "error": "Data corruption",
                "message": "Cached data is corrupted."
            }
        )


@app.get("/api/v1/stats")
def get_cache_stats() -> Dict:
    """
    Get cache statistics and metadata.
    
    Returns:
        JSON with cache statistics
    """
    try:
        redis_client = get_redis_client()
        
        # Get cache info
        info = redis_client.info()
        
        # Check TTL of main key
        ttl = redis_client.ttl('top_investment_signals')
        
        # Count cached signals
        signal_keys = redis_client.keys('signal:*')
        
        redis_client.close()
        
        return {
            "status": "success",
            "cache_stats": {
                "connected_clients": info.get('connected_clients', 0),
                "used_memory": info.get('used_memory_human', 'N/A'),
                "uptime_seconds": info.get('uptime_in_seconds', 0),
                "total_commands_processed": info.get('total_commands_processed', 0)
            },
            "signals_cache": {
                "main_key_ttl": ttl if ttl > 0 else 0,
                "cached_assets_count": len(signal_keys),
                "cache_active": ttl > 0
            }
        }
        
    except Exception as e:
        logger.error(f"Error getting cache stats: {e}")
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail={"error": "Failed to retrieve cache stats"}
        )


@app.delete("/api/v1/cache/clear")
def clear_cache() -> Dict:
    """
    Clear all cached signals (admin endpoint).
    
    Returns:
        JSON with operation status
    """
    try:
        redis_client = get_redis_client()
        
        # Delete main key
        deleted_main = redis_client.delete('top_investment_signals')
        
        # Delete all signal keys
        signal_keys = redis_client.keys('signal:*')
        deleted_signals = 0
        if signal_keys:
            deleted_signals = redis_client.delete(*signal_keys)
        
        redis_client.close()
        
        logger.info(f"Cache cleared: {deleted_main + deleted_signals} keys deleted")
        
        return {
            "status": "success",
            "message": "Cache cleared successfully",
            "deleted_keys": deleted_main + deleted_signals
        }
        
    except Exception as e:
        logger.error(f"Error clearing cache: {e}")
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail={"error": "Failed to clear cache"}
        )


if __name__ == "__main__":
    import uvicorn
    
    # Run the API server
    uvicorn.run(
        "api:app",
        host="0.0.0.0",
        port=8000,
        reload=True,
        log_level="info"
    )

