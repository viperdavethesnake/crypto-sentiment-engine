# Complete Setup Guide - Crypto Sentiment Engine

## Prerequisites

- **Python 3.12+** (required for pandas-ta and numpy 2.x compatibility)
- Docker and Docker Compose
- Poetry 2.1.4+ for dependency management
- API credentials for Reddit and X (Twitter)
- CUDA-capable GPU (optional, for faster sentiment analysis)

---

## Step 1: Container Setup

### ClickHouse Container

ClickHouse is already running as a Docker container at `/space/docker/containers/clickhouse`

**Configuration**:
- Host: `localhost`
- Port: `9000` (native), `8123` (HTTP)
- Database: `crypto101`
- User: `click`
- Password: `house`

**Verify ClickHouse is running**:
```bash
docker ps | grep clickhouse
# Should show: clickhouse container running

# Test connection
docker exec -it clickhouse clickhouse-client --user click --password house --database crypto101
```

### Redis Container

Redis is already running as a Docker container at `/space/docker/containers/redis`

**Configuration**:
- Host: `localhost`
- Port: `6379`
- Database: `0`

**Verify Redis is running**:
```bash
docker ps | grep redis
# Should show: redis container running

# Test connection
redis-cli ping
# Expected: PONG
```

---

## Step 2: Project Setup

### Clone/Navigate to Project

```bash
cd /space/projects/crypto101/crypto-sentiment-engine
```

### Install Dependencies

```bash
# Install Poetry if not already installed
pip install poetry

# Install project dependencies
poetry install
```

This will install:
- **Core Dependencies**: PRAW, Tweepy, Transformers, PyTorch, Pandas, NumPy
- **Storage**: ClickHouse-driver, Redis, FastParquet, PyArrow
- **API**: FastAPI, Uvicorn
- **Dev Tools**: pytest, black, isort, mypy

---

## Step 3: Configuration

### Create Environment File

Create a `.env` file in the project root:

```bash
cat > .env << 'EOF'
# Reddit API Credentials
REDDIT_CLIENT_ID=your_reddit_client_id_here
REDDIT_CLIENT_SECRET=your_reddit_client_secret_here
REDDIT_USER_AGENT=crypto-sentiment-bot/1.0

# X (Twitter) API Credentials
X_BEARER_TOKEN=your_x_bearer_token_here

# ClickHouse Configuration
CLICKHOUSE_HOST=localhost
CLICKHOUSE_PORT=9000
CLICKHOUSE_DATABASE=crypto101
CLICKHOUSE_USER=click
CLICKHOUSE_PASSWORD=house

# Redis Configuration
REDIS_HOST=localhost
REDIS_PORT=6379
REDIS_DB=0

# Model Configuration
SENTIMENT_MODEL=ProsusAI/finbert
DEVICE=cpu

# Pipeline Configuration
DATA_COLLECTION_INTERVAL=3600
BATCH_SIZE=32
MAX_POSTS_PER_RUN=1000
EOF
```

### Get API Credentials

**Reddit API**:
1. Go to https://www.reddit.com/prefs/apps
2. Click "create another app"
3. Select "script" type
4. Copy Client ID and Secret

**X (Twitter) API**:
1. Go to https://developer.twitter.com/portal
2. Create a new project and app
3. Generate Bearer Token
4. Copy the token

---

## Step 4: Initialize Databases

### Initialize ClickHouse

The database will be automatically created on first run, but you can manually initialize:

```bash
# Connect to ClickHouse
docker exec -it clickhouse clickhouse-client --user click --password house --database crypto101

# Verify tables (after first run)
SHOW TABLES;

# Check data
SELECT count() FROM sentiment_data;

# Exit
exit
```

### Verify Redis

```bash
# Check Redis
redis-cli ping

# List keys (should be empty initially)
redis-cli keys '*'
```

---

## Step 5: Test the System

### Test 1: Quick Connection Test

Create a test script `test_connections.py`:

```python
from main_pipeline.clickhouse_store import ClickHouseDataStore
import redis

# Test ClickHouse
print("Testing ClickHouse connection...")
try:
    ch = ClickHouseDataStore()
    assets = ch.get_all_assets()
    print(f"✓ ClickHouse connected! Found {len(assets)} assets")
    ch.close()
except Exception as e:
    print(f"✗ ClickHouse error: {e}")

# Test Redis
print("\nTesting Redis connection...")
try:
    r = redis.Redis(host='localhost', port=6379, db=0)
    r.ping()
    print("✓ Redis connected!")
except Exception as e:
    print(f"✗ Redis error: {e}")
```

Run test:
```bash
poetry run python test_connections.py
```

### Test 2: Small Pipeline Run

Run a small test with minimal data:

```bash
# Edit main.py temporarily to use fewer assets
# Change line 94-99 to:
crypto_assets = ['Bitcoin', 'Ethereum']

# Run pipeline
poetry run python main.py
```

Expected output:
```
================================================================================
CRYPTO SENTIMENT ENGINE - STARTING
================================================================================
[STEP 1/4] Running Sentiment Analysis Pipeline...
✓ Sentiment analysis completed
[STEP 2/4] Generating LSTM Predictions...
✓ Bitcoin: Up (confidence: 85.23%)
...
```

---

## Step 6: Run the Complete System

### Quick Start with Automated Script (Recommended)

Use the provided `run_pipeline.sh` script for automated execution with built-in error checking:

```bash
cd /space/projects/crypto-sentiment-engine

# Make script executable (first time only)
chmod +x run_pipeline.sh

# Run the pipeline
./run_pipeline.sh
```

The script will automatically:
- ✅ Validate `.env` file exists
- ✅ Load all environment variables
- ✅ Verify required credentials are set
- ✅ Check Poetry installation
- ✅ Execute the pipeline with proper error handling
- ✅ Provide color-coded log output
- ✅ Report exit codes on failure

### Manual Execution (Alternative)

If you prefer to run manually:

```bash
cd /space/projects/crypto-sentiment-engine
poetry run python main.py
```

This will:
1. Collect data from Reddit and X
2. Analyze sentiment with FinBERT
3. Store data in ClickHouse
4. Save features to Parquet files
5. Train LSTM models
6. Generate predictions
7. Cache results in Redis

**Duration**: ~10-30 minutes depending on data volume

### Terminal 2: Run API Server

```bash
cd /space/projects/crypto101/crypto-sentiment-engine
poetry run python api.py
```

API will be available at `http://localhost:8000`

**Test the API**:
```bash
# Get top signals
curl http://localhost:8000/api/v1/top-signals

# Get specific asset
curl http://localhost:8000/api/v1/signal/Bitcoin

# Health check
curl http://localhost:8000/health

# Interactive docs
open http://localhost:8000/docs
```

---

## Step 7: Verify Data Storage

### Check ClickHouse Data

```bash
docker exec -it clickhouse clickhouse-client --user click --password house --database crypto101

# Count total records
SELECT count() FROM sentiment_data;

# Check by asset
SELECT asset_symbol, count() as records 
FROM sentiment_data 
GROUP BY asset_symbol 
ORDER BY records DESC;

# View recent data
SELECT asset_symbol, timestamp, sentiment_label, weighted_score 
FROM sentiment_data 
ORDER BY timestamp DESC 
LIMIT 10;
```

### Check Parquet Files

```bash
# List feature files
ls -lh data/features/

# Check file sizes
du -sh data/features/*

# View file details
poetry run python -c "
import pandas as pd
df = pd.read_parquet('data/features/Bitcoin_latest.parquet', engine='fastparquet')
print(f'Rows: {len(df)}')
print(f'Columns: {list(df.columns)}')
print(df.head())
"
```

### Check Redis Cache

```bash
# View cached signals
redis-cli get top_investment_signals | jq

# Check TTL
redis-cli ttl top_investment_signals

# List all keys
redis-cli keys '*'

# View specific asset
redis-cli get 'signal:Bitcoin' | jq
```

---

## Step 8: Database Viewer

Use the built-in database viewer utility:

```bash
# View last 10 entries
poetry run python utils/db_viewer.py

# View last 20 entries
poetry run python utils/db_viewer.py --limit 20

# View summary for all assets
poetry run python utils/db_viewer.py --summary

# View specific asset
poetry run python utils/db_viewer.py --summary --asset Bitcoin
```

---

## Troubleshooting

### Issue: ClickHouse Connection Failed

**Symptoms**: `Connection refused` or `Authentication failed`

**Solutions**:
```bash
# Check if container is running
docker ps | grep clickhouse

# Check logs
docker logs clickhouse

# Restart container
docker restart clickhouse

# Verify credentials in .env match compose.yaml
cat .env | grep CLICKHOUSE
```

### Issue: Redis Connection Failed

**Symptoms**: `Redis connection error`

**Solutions**:
```bash
# Check if container is running
docker ps | grep redis

# Test connection
redis-cli ping

# Restart container
docker restart redis

# Check port binding
netstat -an | grep 6379
```

### Issue: API Returns 503

**Symptoms**: `/api/v1/top-signals` returns "Pipeline running"

**Solutions**:
```bash
# Run the pipeline
poetry run python main.py

# Check if cache exists
redis-cli get top_investment_signals

# Check TTL
redis-cli ttl top_investment_signals
```

### Issue: CUDA/GPU Errors

**Symptoms**: `CUDA error` or `GPU not available`

**Solution**: Edit `.env` to use CPU:
```bash
DEVICE=cpu
```

### Issue: Out of Memory

**Symptoms**: Process killed or OOM error

**Solutions**:
- Reduce batch size in `.env`: `BATCH_SIZE=16`
- Process fewer assets at once
- Increase Docker memory limit
- Use GPU if available

---

## Production Deployment

### Systemd Service (Linux)

Create `/etc/systemd/system/crypto-sentiment-pipeline.service`:

```ini
[Unit]
Description=Crypto Sentiment Pipeline
After=network.target docker.service

[Service]
Type=simple
User=your_user
WorkingDirectory=/space/projects/crypto101/crypto-sentiment-engine
Environment="PATH=/usr/local/bin:/usr/bin:/bin"
ExecStart=/usr/local/bin/poetry run python main.py
Restart=on-failure
RestartSec=300

[Install]
WantedBy=multi-user.target
```

Create `/etc/systemd/system/crypto-sentiment-api.service`:

```ini
[Unit]
Description=Crypto Sentiment API
After=network.target redis.service clickhouse.service

[Service]
Type=simple
User=your_user
WorkingDirectory=/space/projects/crypto101/crypto-sentiment-engine
Environment="PATH=/usr/local/bin:/usr/bin:/bin"
ExecStart=/usr/local/bin/poetry run python api.py
Restart=always

[Install]
WantedBy=multi-user.target
```

Enable and start:
```bash
sudo systemctl daemon-reload
sudo systemctl enable crypto-sentiment-pipeline
sudo systemctl enable crypto-sentiment-api
sudo systemctl start crypto-sentiment-api
```

### Cron Job for Regular Updates

```bash
crontab -e

# Add (runs every 6 hours):
0 */6 * * * cd /space/projects/crypto101/crypto-sentiment-engine && /usr/local/bin/poetry run python main.py >> /var/log/crypto-sentiment.log 2>&1
```

---

## Monitoring

### Log Files

```bash
# Pipeline logs
tail -f /var/log/crypto-sentiment.log

# API logs (if using systemd)
journalctl -u crypto-sentiment-api -f

# Docker logs
docker logs -f clickhouse
docker logs -f redis
```

### Metrics

```bash
# API stats
curl http://localhost:8000/api/v1/stats

# ClickHouse stats
docker exec -it clickhouse clickhouse-client --user click --password house -q "
SELECT 
    database,
    table,
    formatReadableSize(sum(bytes)) as size,
    count() as parts
FROM system.parts
WHERE database = 'crypto101'
GROUP BY database, table
"

# Redis stats
redis-cli info stats
```

---

## Next Steps

1. ✅ Set up automated pipeline runs (cron/systemd)
2. ✅ Configure monitoring and alerting
3. ✅ Set up backup strategy for ClickHouse
4. ✅ Implement dashboard/UI
5. ✅ Add more cryptocurrencies to track
6. ✅ Fine-tune LSTM model parameters
7. ✅ Integrate with trading platform

---

## Support

For issues or questions:
- Check logs for detailed error messages
- Verify all containers are running
- Ensure API credentials are valid
- Review documentation in project files

**Documentation Files**:
- `README.md` - Main project overview
- `QUICKSTART.md` - 5-minute quick start
- `STORAGE_UPGRADE.md` - Storage architecture
- `API_DOCUMENTATION.md` - API reference
- `REDIS_INTEGRATION.md` - Redis guide
- `PROJECT_SUMMARY.md` - Complete summary

---

**Setup Complete!** Your Crypto Sentiment Engine is ready to analyze the crypto market! 🚀

