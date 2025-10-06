# Crypto Sentiment Engine - API Documentation

## Overview

The Crypto Sentiment API provides real-time access to AI-generated cryptocurrency investment signals. All endpoints serve data from Redis cache for sub-millisecond response times without querying the analytical database.

**Base URL**: `http://localhost:8000`

---

## Quick Start

### Starting the API Server

```bash
cd crypto-sentiment-engine
poetry run python api.py
```

Or using uvicorn directly:
```bash
poetry run uvicorn api:app --host 0.0.0.0 --port 8000 --reload
```

The API will be available at `http://localhost:8000`

**Interactive Documentation**: `http://localhost:8000/docs`

---

## Endpoints

### 1. Get Top Investment Signals

**GET** `/api/v1/top-signals`

Returns the top 10 cryptocurrency investment opportunities ranked by AI analysis.

**Response (Success - 200)**:
```json
{
  "status": "success",
  "data": {
    "timestamp": "2025-01-06T14:30:22.123456",
    "count": 10,
    "signals": [
      {
        "asset": "Bitcoin",
        "final_score": 0.8543,
        "blended_score": 0.8912,
        "prediction": "Up",
        "confidence": 0.8523,
        "weighted_sentiment_score": 0.6521,
        "social_volume": 1847,
        "volume_change_24h": 0.1234,
        "normalized_sentiment": 0.8261,
        "normalized_volume_change": 0.5617
      },
      ...
    ]
  },
  "source": "cache",
  "cache_hit": true
}
```

**Response (Pipeline Running - 503)**:
```json
{
  "error": "Pipeline running",
  "message": "Investment signals are currently being generated. Please try again in a few moments.",
  "retry_after": 60
}
```

**Response (Cache Unavailable - 500)**:
```json
{
  "error": "Cache unavailable",
  "message": "Unable to connect to cache service. Please try again later."
}
```

### 2. Get Specific Asset Signal

**GET** `/api/v1/signal/{asset}`

Returns investment signal for a specific cryptocurrency.

**Parameters**:
- `asset` (path): Asset symbol (e.g., "Bitcoin", "Ethereum")

**Example Request**:
```bash
curl http://localhost:8000/api/v1/signal/Bitcoin
```

**Response (Success - 200)**:
```json
{
  "status": "success",
  "data": {
    "asset": "Bitcoin",
    "final_score": 0.8543,
    "prediction": "Up",
    "confidence": 0.8523,
    "weighted_sentiment_score": 0.6521,
    "social_volume": 1847,
    "volume_change_24h": 0.1234
  },
  "source": "cache",
  "cache_hit": true
}
```

**Response (Not Found - 404)**:
```json
{
  "error": "Signal not found",
  "message": "No cached signal found for asset: Dogecoin",
  "asset": "Dogecoin"
}
```

### 3. Health Check

**GET** `/health`

Check API and Redis connection health.

**Response (Healthy - 200)**:
```json
{
  "status": "healthy",
  "redis": "connected",
  "timestamp": "2025-01-06T14:30:22.123456"
}
```

**Response (Unhealthy - 503)**:
```json
{
  "status": "unhealthy",
  "redis": "disconnected",
  "timestamp": "2025-01-06T14:30:22.123456"
}
```

### 4. Cache Statistics

**GET** `/api/v1/stats`

Get cache performance metrics and statistics.

**Response (Success - 200)**:
```json
{
  "status": "success",
  "cache_stats": {
    "connected_clients": 3,
    "used_memory": "2.5M",
    "uptime_seconds": 86400,
    "total_commands_processed": 15234
  },
  "signals_cache": {
    "main_key_ttl": 245,
    "cached_assets_count": 10,
    "cache_active": true
  }
}
```

### 5. Clear Cache (Admin)

**DELETE** `/api/v1/cache/clear`

Clear all cached signals. Use with caution.

**Response (Success - 200)**:
```json
{
  "status": "success",
  "message": "Cache cleared successfully",
  "deleted_keys": 11
}
```

### 6. Root Endpoint

**GET** `/`

Get API information and available endpoints.

**Response (Success - 200)**:
```json
{
  "name": "Crypto Sentiment API",
  "version": "1.0.0",
  "status": "running",
  "endpoints": {
    "top_signals": "/api/v1/top-signals",
    "asset_signal": "/api/v1/signal/{asset}",
    "health": "/health"
  }
}
```

---

## Data Model

### Signal Object

| Field | Type | Description |
|-------|------|-------------|
| `asset` | string | Cryptocurrency name |
| `final_score` | float | Final ranking score (0-1) |
| `blended_score` | float | Pre-confidence blended score |
| `prediction` | string | Price direction ("Up" or "Down") |
| `confidence` | float | LSTM model confidence (0-1) |
| `weighted_sentiment_score` | float | Sentiment score with influence weighting |
| `social_volume` | integer | Total number of social media posts |
| `volume_change_24h` | float | 24-hour change in social volume |
| `normalized_sentiment` | float | Normalized sentiment (0-1) |
| `normalized_volume_change` | float | Normalized volume change (0-1) |

---

## Cache Behavior

### TTL (Time-To-Live)
- **Duration**: 300 seconds (5 minutes)
- **Auto-refresh**: Pipeline automatically refreshes cache on completion
- **Expiry**: After 300s, cache expires and returns 503 until next refresh

### Cache Keys
- **Main signals**: `top_investment_signals`
- **Individual assets**: `signal:{asset_name}`

---

## Error Handling

### HTTP Status Codes

| Code | Meaning | Description |
|------|---------|-------------|
| 200 | Success | Request completed successfully |
| 404 | Not Found | Asset signal not found in cache |
| 500 | Internal Server Error | Server or cache connection error |
| 503 | Service Unavailable | Pipeline running, cache empty |

### Error Response Format

All error responses follow this structure:
```json
{
  "error": "Error type",
  "message": "Human-readable error message",
  "additional_field": "Additional context if applicable"
}
```

---

## Rate Limiting

Currently, no rate limiting is enforced. For production deployment, consider:
- Using FastAPI middleware for rate limiting
- Configuring Redis for connection pooling
- Implementing API key authentication

---

## CORS Configuration

The API currently allows all origins (`*`). For production:

```python
app.add_middleware(
    CORSMiddleware,
    allow_origins=["https://yourdomain.com"],  # Specify domains
    allow_credentials=True,
    allow_methods=["GET"],  # Limit methods
    allow_headers=["*"],
)
```

---

## Usage Examples

### Python

```python
import requests

# Get top signals
response = requests.get('http://localhost:8000/api/v1/top-signals')
data = response.json()

if data['status'] == 'success':
    signals = data['data']['signals']
    for signal in signals[:5]:
        print(f"{signal['asset']}: {signal['prediction']} "
              f"(confidence: {signal['confidence']:.2%})")

# Get specific asset
response = requests.get('http://localhost:8000/api/v1/signal/Bitcoin')
bitcoin_signal = response.json()['data']
print(f"Bitcoin Score: {bitcoin_signal['final_score']:.4f}")
```

### JavaScript (Fetch)

```javascript
// Get top signals
fetch('http://localhost:8000/api/v1/top-signals')
  .then(response => response.json())
  .then(data => {
    if (data.status === 'success') {
      data.data.signals.forEach(signal => {
        console.log(`${signal.asset}: ${signal.prediction}`);
      });
    }
  })
  .catch(error => console.error('Error:', error));
```

### cURL

```bash
# Get top signals
curl -X GET http://localhost:8000/api/v1/top-signals

# Get specific asset
curl -X GET http://localhost:8000/api/v1/signal/Bitcoin

# Health check
curl -X GET http://localhost:8000/health

# Cache stats
curl -X GET http://localhost:8000/api/v1/stats

# Clear cache (admin)
curl -X DELETE http://localhost:8000/api/v1/cache/clear
```

---

## Integration with Dashboard

### Real-time Updates

Use Server-Sent Events (SSE) or WebSockets for real-time updates:

```python
# Example SSE endpoint (add to api.py)
from fastapi import Response
import asyncio

@app.get("/api/v1/stream/signals")
async def stream_signals():
    async def event_generator():
        while True:
            # Fetch latest signals
            redis_client = get_redis_client()
            data = redis_client.get('top_investment_signals')
            redis_client.close()
            
            if data:
                yield f"data: {data}\n\n"
            
            await asyncio.sleep(5)  # Update every 5 seconds
    
    return Response(event_generator(), media_type="text/event-stream")
```

### Dashboard Example

```html
<!DOCTYPE html>
<html>
<head>
    <title>Crypto Signals Dashboard</title>
</head>
<body>
    <h1>Top Investment Signals</h1>
    <div id="signals"></div>
    
    <script>
        async function fetchSignals() {
            const response = await fetch('http://localhost:8000/api/v1/top-signals');
            const data = await response.json();
            
            if (data.status === 'success') {
                const signalsDiv = document.getElementById('signals');
                signalsDiv.innerHTML = '';
                
                data.data.signals.forEach((signal, index) => {
                    signalsDiv.innerHTML += `
                        <div>
                            <h3>#${index + 1} - ${signal.asset}</h3>
                            <p>Prediction: ${signal.prediction}</p>
                            <p>Confidence: ${(signal.confidence * 100).toFixed(2)}%</p>
                            <p>Score: ${signal.final_score.toFixed(4)}</p>
                        </div>
                    `;
                });
            }
        }
        
        // Refresh every 10 seconds
        fetchSignals();
        setInterval(fetchSignals, 10000);
    </script>
</body>
</html>
```

---

## Production Deployment

### Docker Deployment

```dockerfile
FROM python:3.9-slim

WORKDIR /app

# Install Poetry
RUN pip install poetry

# Copy project files
COPY pyproject.toml poetry.lock ./
RUN poetry install --no-dev

COPY . .

# Expose port
EXPOSE 8000

# Run API
CMD ["poetry", "run", "uvicorn", "api:app", "--host", "0.0.0.0", "--port", "8000"]
```

### Environment Variables

```bash
# Redis
REDIS_HOST=redis
REDIS_PORT=6379
REDIS_DB=0

# ClickHouse
CLICKHOUSE_HOST=clickhouse
CLICKHOUSE_PORT=9000
CLICKHOUSE_DATABASE=crypto_sentiment
```

### Nginx Reverse Proxy

```nginx
upstream api {
    server localhost:8000;
}

server {
    listen 80;
    server_name api.crypto-sentiment.com;

    location / {
        proxy_pass http://api;
        proxy_set_header Host $host;
        proxy_set_header X-Real-IP $remote_addr;
    }
}
```

---

## Monitoring

### Metrics to Track
- Request latency
- Cache hit rate
- Redis connection pool stats
- Error rates by endpoint

### Logging

Logs are written to stdout in the format:
```
2025-01-06 14:30:22 - api - INFO - Served 10 signals from cache
```

---

## Support & Troubleshooting

### Common Issues

**503 Service Unavailable**
- Solution: Wait for pipeline to complete (usually < 5 minutes)

**500 Internal Server Error with Redis**
- Check Redis is running: `docker ps | grep redis`
- Verify connection: `redis-cli ping`

**Empty signals list**
- Run main pipeline: `poetry run python main.py`
- Check logs for errors

---

## API Versioning

Current version: **v1**

Future versions will be available at `/api/v2/...` with backwards compatibility maintained for v1.

---

**Last Updated**: January 6, 2025  
**API Version**: 1.0.0

