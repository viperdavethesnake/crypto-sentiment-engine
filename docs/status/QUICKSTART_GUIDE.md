# 🚀 **Crypto Sentiment Engine - Quick Start Guide**

**Get your AI-powered crypto sentiment analysis system running in under 5 minutes!**

---

## 🎯 **What You'll Get**

- **Real-time sentiment analysis** of 20+ major cryptocurrencies
- **AI-powered investment signals** with confidence scores
- **Multi-source price data** from CoinGecko, Kraken, CoinCap
- **Professional web dashboard** for monitoring
- **Automated pipeline orchestration** with health monitoring
- **Prediction tracking** to measure AI performance

---

## ⚡ **Prerequisites (2 minutes)**

### **Required Software:**
- **Python 3.12+** - [Download here](https://python.org/downloads/)
- **Poetry** - Install with: `pip install poetry`
- **Docker** - [Download here](https://docker.com/get-started) (for databases)

### **API Credentials:**
- **Reddit API** - [Get credentials](https://reddit.com/prefs/apps)
- **X (Twitter) API** - [Get credentials](https://developer.twitter.com)

---

## 🏃‍♂️ **Quick Start (3 minutes)**

### **Step 1: Clone & Setup**
```bash
# Clone the repository
git clone <repository-url>
cd crypto-sentiment-engine

# Install dependencies
poetry install
```

### **Step 2: Configure Environment**
Create `.env` file in project root:
```bash
# Reddit API (Get from: https://reddit.com/prefs/apps)
REDDIT_CLIENT_ID=your_reddit_client_id
REDDIT_CLIENT_SECRET=your_reddit_client_secret
REDDIT_USER_AGENT=crypto-sentiment-bot/1.0

# X (Twitter) API (Get from: https://developer.twitter.com)
X_BEARER_TOKEN=your_x_bearer_token

# ClickHouse Database
CLICKHOUSE_HOST=localhost
CLICKHOUSE_PORT=9000
CLICKHOUSE_DATABASE=crypto101
CH_USER=click
CH_PASSWORD=house

# Redis Cache
REDIS_HOST=localhost
REDIS_PORT=6379
REDIS_DB=0

# AI Model Configuration
SENTIMENT_MODEL=ProsusAI/finbert
DEVICE=cuda  # or 'cpu' if no GPU
```

### **Step 3: Start Everything**
```bash
# Make management script executable
chmod +x scripts/management/manage.sh

# Bootstrap the entire system (first time)
./scripts/management/manage.sh setup

# Start all services
./scripts/management/manage.sh start
```

**That's it! 🎉** Your system is now running!

---

## 🌐 **Access Your Dashboard**

### **Web Dashboard:**
- **Local:** http://localhost:8501
- **Remote:** http://192.168.22.1:8501

### **What You'll See:**
- 📊 **Live investment signals** with buy/sell recommendations
- 📈 **Real-time price data** from multiple sources
- 🎯 **AI confidence scores** and reasoning
- 📋 **System health status** and monitoring
- 💰 **Trading recommendations** for $100 capital

---

## 🎮 **Daily Operations**

### **Check System Status:**
```bash
./scripts/management/manage.sh status
```

### **Start Services:**
```bash
./scripts/management/manage.sh start
```

### **Stop Services:**
```bash
./scripts/management/manage.sh stop
```

### **View Logs:**
```bash
./scripts/management/manage.sh logs
```

### **Run Pipeline Manually:**
```bash
./scripts/management/manage.sh pipeline
```

---

## 📊 **Understanding Your Results**

### **Investment Signals Dashboard:**
```
🎯 TOP CRYPTO INVESTMENT SIGNALS

#1 - Bitcoin (BTC)
   📈 Signal: BUY
   💪 Confidence: 87.3%
   💰 Price: $43,250
   📊 Sentiment: 0.78 (Very Positive)
   🔥 Hype Score: 2.4x
   ⏰ Last Updated: 2 minutes ago
```

### **Key Metrics:**
- **Signal Strength:** BUY/SELL/HOLD recommendation
- **Confidence:** AI's certainty (0-100%)
- **Sentiment Score:** Social media sentiment (-1 to +1)
- **Hype Score:** Social media volume multiplier
- **Price Data:** Real-time from multiple exchanges

---

## 🔧 **Troubleshooting**

### **Common Issues:**

#### **"Port 8501 already in use"**
```bash
# Stop existing dashboard
./scripts/management/manage.sh stop
# Then restart
./scripts/management/manage.sh start
```

#### **"API rate limit exceeded"**
- Wait 15 minutes and try again
- Check your API quota limits
- Consider upgrading API plans

#### **"No data found"**
- Verify API credentials in `.env`
- Check internet connection
- Ensure APIs are not geo-blocked

#### **"Docker containers not running"**
```bash
# Start Docker service
sudo systemctl start docker

# Restart containers
./scripts/management/manage.sh stop
./scripts/management/manage.sh start
```

### **Get Help:**
```bash
# View system health
./scripts/management/manage.sh health-check

# View detailed logs
./scripts/management/manage.sh logs clickhouse
./scripts/management/manage.sh logs redis
```

---

## 🎯 **Next Steps**

### **1. Customize Your Analysis**
Edit `main.py` to analyze different cryptocurrencies:
```python
crypto_assets = [
    'Bitcoin', 'Ethereum', 'Cardano', 'Solana',  # Add your favorites
    'Polygon', 'Chainlink', 'Uniswap', 'Aave'
]
```

### **2. Set Up Automation**
Run the pipeline every 2 hours:
```bash
# Add to crontab
0 */2 * * * cd /path/to/crypto-sentiment-engine && ./scripts/management/manage.sh pipeline
```

### **3. Integrate with Trading**
Use the dashboard's trading recommendations or export data:
```python
import pandas as pd
signals = pd.read_csv('data/output/investment_signals.csv')
top_signal = signals.iloc[0]
# Execute trade based on top_signal
```

### **4. Monitor Performance**
Track your AI's prediction accuracy:
- View prediction tracking in dashboard
- Monitor win rates and P&L
- Adjust confidence thresholds

---

## 📚 **Project Structure**

```
crypto-sentiment-engine/
├── 🚀 main.py                      # Main entry point
├── 🌐 web/dashboard.py             # Web dashboard
├── 🔌 api/api.py                   # API endpoints
├── 🛠️ scripts/management/          # Project management
├── 📊 data/output/                 # Generated results
├── 🔮 prediction/                  # AI prediction system
├── 📈 data_collectors/             # Multi-source data
├── 🧠 nlp_tools/                   # Sentiment analysis
└── 📚 docs/                        # Documentation
```

---

## 🎉 **Success Checklist**

- [ ] ✅ Poetry installed and dependencies loaded
- [ ] ✅ API credentials configured in `.env`
- [ ] ✅ Docker containers running (ClickHouse, Redis)
- [ ] ✅ Management system operational
- [ ] ✅ Dashboard accessible at http://localhost:8501
- [ ] ✅ Pipeline generating investment signals
- [ ] ✅ Real-time price data flowing
- [ ] ✅ AI predictions being tracked

---

## 🆘 **Need Help?**

### **Documentation:**
- **[Complete Documentation](docs/README.md)** - Full project docs
- **[Project Structure](docs/PROJECT_STRUCTURE.md)** - Directory organization
- **[API Reference](docs/api/API_DOCUMENTATION.md)** - API documentation

### **Management Commands:**
```bash
# Get help
./scripts/management/manage.sh --help

# View all available commands
./scripts/management/manage.sh
```

### **System Monitoring:**
```bash
# Check system health
./scripts/management/manage.sh health-check

# View service status
./scripts/management/manage.sh status

# View logs
./scripts/management/manage.sh logs
```

---

## 🚀 **You're Ready!**

**Congratulations! Your AI-powered crypto sentiment analysis system is now operational!**

**🎯 Start monitoring the dashboard, analyze the signals, and begin making data-driven crypto investment decisions!**

---

*For advanced configuration, customization, and troubleshooting, see the [Complete Documentation](docs/README.md).*
