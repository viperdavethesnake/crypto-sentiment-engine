# Crypto Sentiment Engine 🚀

An enterprise-grade AI-powered cryptocurrency sentiment analysis platform that combines real-time social media monitoring, advanced NLP, machine learning predictions, and automated MLOps for production deployment.

![Python](https://img.shields.io/badge/Python-3.9%2B-blue)
![License](https://img.shields.io/badge/License-MIT-green)
![Architecture](https://img.shields.io/badge/Architecture-Production--Ready-brightgreen)

## 🏗️ Architecture Overview

```mermaid
graph TB
    subgraph "Data Sources"
        X[X/Twitter API]
        R[Reddit API]
        B[Binance API]
    end
    
    subgraph "Data Collection Layer"
        XC[X Collector]
        RC[Reddit Collector]
        BC[Binance Collector]
    end
    
    subgraph "Processing Layer"
        TP[Text Preprocessor]
        SA[FinBERT Sentiment Analyzer]
        HS[Hype Scorer]
        FE[Feature Engineer]
    end
    
    subgraph "Storage Tiers"
        CH[(ClickHouse<br/>Analytical Database)]
        PQ[(Parquet Files<br/>Feature Store)]
        RD[(Redis<br/>Real-time Cache)]
    end
    
    subgraph "ML/AI Layer"
        LSTM[LSTM Predictor]
        BT[Backtester]
        DD[Drift Detector]
    end
    
    subgraph "Output Layer"
        IR[Investment Ranker]
        API[FastAPI REST API]
        CSV[CSV Export]
    end
    
    subgraph "MLOps Layer"
        HM[Health Monitor]
        RT[Retraining Trigger]
    end
    
    X --> XC
    R --> RC
    B --> BC
    
    XC --> TP
    RC --> TP
    BC --> FE
    
    TP --> SA
    SA --> HS
    HS --> CH
    
    CH --> FE
    FE --> PQ
    PQ --> LSTM
    
    LSTM --> BT
    BT --> IR
    LSTM --> IR
    
    CH --> DD
    DD --> RT
    BT --> RT
    
    IR --> RD
    IR --> CSV
    RD --> API
    
    HM --> CH
    HM --> RD
```

## 🎯 Key Features

### 🔍 Multi-Source Data Collection
- **X/Twitter**: Real-time tweets with author influence metrics (follower count)
- **Reddit**: Hot discussions from major crypto subreddits
- **Binance**: Historical OHLCV price data for technical indicators

### 🧠 Advanced AI/ML Pipeline
- **FinBERT**: State-of-the-art financial sentiment analysis
- **LSTM Neural Network**: Time-series prediction with 48-hour price direction forecasting
- **Weighted Hype Scoring**: 2.5x weight for influential posts (>50k followers on X, >500 upvotes on Reddit)

### 💾 Three-Tier Storage Architecture
1. **ClickHouse** (Analytical Database)
   - Time-series optimized with MergeTree engine
   - Handles millions of sentiment records
   - Sub-second analytical queries
   
2. **Parquet Files** (ML Feature Store)
   - Columnar storage for fast feature loading
   - Versioned features with timestamp tracking
   - Compressed with Snappy for efficient I/O
   
3. **Redis** (Real-time Cache)
   - Low-latency API responses
   - 5-minute TTL for investment signals
   - Individual asset signal caching

### 🔄 Production MLOps
- **Automated Health Checks**: Redis, ClickHouse, and data freshness monitoring
- **Drift Detection**: Z-score analysis for sentiment and volume anomalies
- **Auto-Retraining**: Triggers on Sharpe Ratio < 0.4 or |Z-score| > 2.5
- **Comprehensive Backtesting**: 30-day validation with Sharpe, Drawdown, and Win Rate

### 📊 Investment Intelligence
- **Ranking Algorithm**: 70% sentiment + 30% volume change weighting
- **Confidence Filtering**: Only "Strong Up" signals (>75% confidence)
- **Risk Metrics**: Maximum drawdown and Sharpe ratio tracking

## 🚀 Quick Start

**Get running in 5 minutes!**

```bash
# 1. Clone and setup
git clone <repository-url>
cd crypto-sentiment-engine
poetry install

# 2. Configure environment (create .env file)
# See docs/setup/QUICKSTART_GUIDE.md for details

# 3. Start everything
chmod +x scripts/management/manage.sh
./scripts/management/manage.sh setup
./scripts/management/manage.sh start

# 4. Access dashboard
# http://localhost:8501
```

**📖 [Complete Quick Start Guide](docs/setup/QUICKSTART_GUIDE.md)** - Detailed 5-minute setup

### Prerequisites
- Python 3.12+
- Poetry (dependency management)
- Docker & Docker Compose
- API Keys: X/Twitter, Reddit

### Installation

```bash
# Clone the repository
git clone https://github.com/yourusername/crypto-sentiment-engine.git
cd crypto-sentiment-engine

# Install dependencies with Poetry
poetry install

# Set up infrastructure (ClickHouse & Redis)
docker-compose up -d

# Configure environment variables
cp .env.example .env
# Edit .env with your API credentials
```

### Running the Engine

```bash
# Run complete analysis pipeline
poetry run python main.py

# This executes:
# 1. MLOps health checks
# 2. Social media data collection
# 3. Sentiment analysis with FinBERT
# 4. LSTM training and predictions
# 5. Backtesting validation
# 6. Drift detection
# 7. Investment ranking
# 8. Results output to CSV and Redis
```

## 📁 Project Structure

```
crypto-sentiment-engine/
├── data_collectors/          # Data ingestion modules
│   ├── reddit_collector.py   # Reddit API integration (PRAW)
│   ├── x_collector.py        # X/Twitter API integration (Tweepy)
│   └── binance_collector.py  # Binance market data (python-binance)
├── nlp_tools/               # Natural Language Processing
│   ├── sentiment_analyzer.py # FinBERT implementation
│   └── text_preprocessor.py  # Text cleaning and normalization
├── analysis/                # Analytics and monitoring
│   ├── hype_scorer.py       # Weighted influence scoring
│   └── trend_analyzer.py    # Drift detection (Z-score analysis)
├── prediction/              # Machine Learning models
│   ├── lstm_model.py        # LSTM neural network
│   ├── feature_engineer.py  # Feature engineering with Parquet
│   └── backtester.py        # Trading strategy backtesting
├── main_pipeline/           # Core orchestration
│   ├── pipeline.py          # Main sentiment pipeline
│   ├── clickhouse_store.py  # ClickHouse data operations
│   ├── investment_ranker.py # Ranking algorithm with Redis cache
│   └── config_manager.py    # Configuration management
├── utils/                   # Utilities and monitoring
│   ├── monitoring.py        # MLOps health checks
│   └── db_viewer.py         # Database inspection tool
├── api.py                   # FastAPI REST endpoints
├── main.py                  # Main execution entry point
├── pyproject.toml          # Poetry dependencies
└── docker-compose.yml      # Infrastructure setup
```

## 🔧 Configuration

### Environment Variables

Create a `.env` file with the following variables:

```bash
# Social Media APIs
X_BEARER_TOKEN=your_x_bearer_token
REDDIT_CLIENT_ID=your_reddit_client_id
REDDIT_CLIENT_SECRET=your_reddit_client_secret
REDDIT_USER_AGENT=CryptoSentimentBot/1.0

# Market Data (Optional)
BINANCE_API_KEY=your_binance_api_key
BINANCE_API_SECRET=your_binance_api_secret

# Database Configuration
CLICKHOUSE_HOST=localhost
CLICKHOUSE_PORT=9000
CLICKHOUSE_DATABASE=crypto101
CLICKHOUSE_USER=click
CLICKHOUSE_PASSWORD=house

# Cache Configuration
REDIS_HOST=localhost
REDIS_PORT=6379
REDIS_DB=0
```

### Docker Infrastructure

```yaml
# docker-compose.yml
version: '3.8'

services:
  clickhouse:
    image: clickhouse/clickhouse-server:latest
    ports:
      - "9000:9000"
      - "8123:8123"
    environment:
      CLICKHOUSE_USER: click
      CLICKHOUSE_PASSWORD: house
      CLICKHOUSE_DB: crypto101
    volumes:
      - clickhouse_data:/var/lib/clickhouse

  redis:
    image: redis:7-alpine
    ports:
      - "6379:6379"
    command: redis-server --appendonly yes
    volumes:
      - redis_data:/data

volumes:
  clickhouse_data:
  redis_data:
```

## 📊 Core Dependencies

### Production Dependencies
- **Deep Learning**: `torch ^2.2.0`, `transformers ^4.38.0`
- **Data Processing**: `pandas ^2.2.0`, `numpy ^1.26.0`, `pandas-ta ^0.3.14b`
- **Social Media APIs**: `praw ^7.7.1`, `tweepy ^4.14.0`
- **Market Data**: `python-binance ^1.0.19`
- **Storage**: `clickhouse-driver ^0.2.7`, `redis ^5.0.1`, `fastparquet ^2024.2.0`
- **Web API**: `fastapi ^0.109.0`, `uvicorn ^0.27.0`
- **ML/Analytics**: `scikit-learn ^1.4.0`

### Development Dependencies
- **Testing**: `pytest ^8.0.0`
- **Code Quality**: `black ^24.2.0`, `flake8 ^7.0.0`, `mypy ^1.8.0`
- **Documentation**: `jupyter ^1.0.0`

## 🔌 API Endpoints

The FastAPI server provides real-time access to cached investment signals:

```bash
# Start the API server
poetry run uvicorn api:app --reload

# Available endpoints:
GET /health                    # System health status
GET /api/v1/top-signals       # Top 10 investment signals
GET /api/v1/signal/{symbol}   # Signal for specific asset
POST /api/v1/clear-cache      # Clear Redis cache
```

## 📈 Usage Examples

### View Database Analytics
```bash
# View recent sentiment data
poetry run python utils/db_viewer.py --limit 20

# Get summary for Bitcoin
poetry run python utils/db_viewer.py --summary --asset Bitcoin

# View all assets summary
poetry run python utils/db_viewer.py --summary
```

### Custom Analysis
```python
from main_pipeline.pipeline import SentimentPipeline
from prediction.feature_engineer import prepare_lstm_features
from prediction.lstm_model import LSTMSignalGenerator

# Run sentiment analysis for specific assets
pipeline = SentimentPipeline()
pipeline.run(['Bitcoin', 'Ethereum', 'Solana'])

# Prepare features and train model
features = prepare_lstm_features('Bitcoin', days=30)
model = LSTMSignalGenerator()
metrics = model.train_model(features, epochs=50)

# Make predictions
prediction = model.predict_signal(features)
print(f"Signal: {prediction['prediction']} ({prediction['confidence']:.2%})")
```

### Backtesting Strategy
```python
from prediction.backtester import Backtester

# Run 30-day backtest with Strong Up strategy
backtester = Backtester(
    validation_days=30,
    confidence_threshold=0.75,
    hold_hours=48
)

result = backtester.run("data/features/Bitcoin_latest.parquet")
print(result.to_markdown())
```

## 🔍 MLOps Monitoring

### Health Check Example
```python
from utils.monitoring import check_pipeline_health

# Run comprehensive health checks
health = check_pipeline_health(max_data_age_hours=6)

if not health.is_healthy:
    print(f"Pipeline issues detected: {health.errors}")
else:
    print("All systems operational!")
```

### Drift Detection
```python
from analysis.trend_analyzer import detect_sentiment_drift

# Check for model drift
drift_detected = detect_sentiment_drift(asset='Bitcoin')

if drift_detected:
    print("Model drift detected - retraining recommended!")
```

## 📊 Performance Metrics

The system tracks key performance indicators:

| Metric | Description | Target |
|--------|-------------|--------|
| **Sharpe Ratio** | Risk-adjusted returns | > 0.4 |
| **Max Drawdown** | Worst-case loss | < 20% |
| **Win Rate** | Profitable trade percentage | > 55% |
| **Data Freshness** | Latest data age | < 6 hours |
| **API Latency** | Response time | < 100ms |

## 🛠️ Development

### Running Tests
```bash
# Run all tests
poetry run pytest

# Run with coverage
poetry run pytest --cov=.

# Run specific test file
poetry run pytest tests/test_sentiment_analyzer.py
```

### Code Quality
```bash
# Format code
poetry run black .

# Sort imports
poetry run isort .

# Type checking
poetry run mypy .

# Linting
poetry run flake8 .
```

## 🚀 Deployment

### Production Checklist
- [ ] Configure production API keys
- [ ] Set up monitoring dashboards
- [ ] Configure backup strategies
- [ ] Implement rate limiting
- [ ] Set up SSL certificates
- [ ] Configure log aggregation
- [ ] Set up alerting rules
- [ ] Document runbooks

### Scaling Considerations
- **Horizontal Scaling**: Add more workers for parallel processing
- **Database Sharding**: Partition ClickHouse by asset and time
- **Cache Clustering**: Redis Sentinel for high availability
- **Load Balancing**: Nginx for API distribution

## 📚 Documentation

**📖 [Complete Documentation](docs/README.md)** - Organized documentation hub

### **Quick Links:**
- **[🚀 Quick Start](docs/setup/QUICKSTART_GUIDE.md)** - Get running in 5 minutes
- **[🔧 Setup Guide](docs/setup/SETUP_GUIDE.md)** - Detailed installation guide  
- **[🏗️ Architecture](docs/architecture/DATA_PIPELINE_ARCHITECTURE.md)** - System design overview
- **[📊 Status Report](docs/status/STATUS_REPORT_2025-10-06.md)** - Current system status
- **[🔧 Project Management](docs/management/PROJECT_MANAGEMENT.md)** - Service orchestration
- **[🌐 API Reference](docs/api/API_DOCUMENTATION.md)** - Complete API documentation
- **[🛠️ Scripts](scripts/README.md)** - Utility and management scripts
- **[📁 Project Structure](docs/PROJECT_STRUCTURE.md)** - Complete directory organization guide

## 🤝 Contributing

1. Fork the repository
2. Create a feature branch (`git checkout -b feature/amazing-feature`)
3. Commit changes (`git commit -m 'Add amazing feature'`)
4. Push to branch (`git push origin feature/amazing-feature`)
5. Open a Pull Request

## 📄 License

This project is licensed under the MIT License - see the [LICENSE](LICENSE) file for details.

## 🙏 Acknowledgments

- **FinBERT** by ProsusAI for financial sentiment analysis
- **PRAW** and **Tweepy** communities for excellent API wrappers
- **ClickHouse** team for the blazing-fast analytical database
- **Poetry** for modern Python dependency management

---

**Built with ❤️ by the Crypto Sentiment Engine Team**