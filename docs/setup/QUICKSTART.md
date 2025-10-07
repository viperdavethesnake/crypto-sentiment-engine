# Crypto Sentiment Engine - Quick Start Guide

Get up and running with the Crypto Sentiment Engine in 5 minutes!

## Prerequisites

- **Python 3.12 or higher** (required for latest dependencies)
- Poetry 2.1.4+ (install with: `pip install poetry`)
- API credentials for Reddit and X (Twitter)
- Docker (for ClickHouse and Redis) - optional but recommended

---

## Step 1: Install Dependencies

```bash
cd crypto-sentiment-engine
poetry install
```

This will install all required dependencies including:
- Transformers & PyTorch (for LSTM and FinBERT)
- PRAW & Tweepy (for social media APIs)
- Pandas, NumPy, scikit-learn (for data processing)

---

## Step 2: Set Up API Credentials

Create a `.env` file in the project root:

```bash
# Reddit API (Get from: https://www.reddit.com/prefs/apps)
REDDIT_CLIENT_ID=your_reddit_client_id
REDDIT_CLIENT_SECRET=your_reddit_client_secret
REDDIT_USER_AGENT=crypto-sentiment-bot/1.0

# X (Twitter) API (Get from: https://developer.twitter.com)
X_BEARER_TOKEN=your_x_bearer_token
```

### How to Get API Credentials

**Reddit:**
1. Go to https://www.reddit.com/prefs/apps
2. Click "create another app"
3. Select "script" as the app type
4. Copy the client ID and secret

**X (Twitter):**
1. Go to https://developer.twitter.com/portal
2. Create a new project and app
3. Generate a Bearer Token
4. Copy the token

---

## Step 3: Run the Engine

### Option A: Automated Script (Recommended) 🚀

```bash
# Make script executable (first time only)
chmod +x run_pipeline.sh

# Run the pipeline
./run_pipeline.sh
```

The script will automatically:
- ✅ Validate your `.env` file
- ✅ Check all required environment variables
- ✅ Verify Poetry installation
- ✅ Execute the pipeline with error handling
- ✅ Provide color-coded progress logs

### Option B: Manual Execution

```bash
poetry run python main.py
```

Both methods will:
1. ✓ Collect social media data for 20 major cryptocurrencies
2. ✓ Analyze sentiment using FinBERT
3. ✓ Train LSTM models for predictions
4. ✓ Rank investment opportunities
5. ✓ Display top 10 signals

**Expected Output:**
```
================================================================================
TOP CRYPTO INVESTMENT SIGNALS
================================================================================

#1 - Bitcoin
   Final Score:          0.7843
   Prediction:           Up (Confidence: 85.23%)
   Sentiment Score:      0.6521
   Social Volume:        1,847
   24h Volume Change:    +12.34%
--------------------------------------------------------------------------------
...
```

---

## Step 4: View Results

### Check the Database

```bash
# View last 10 entries
poetry run python utils/db_viewer.py

# View summary for Bitcoin
poetry run python utils/db_viewer.py --summary --asset Bitcoin

# View all assets summary
poetry run python utils/db_viewer.py --summary
```

### Export Results

The ranking is automatically saved to `investment_signals.csv` in the project directory.

---

## Common Issues & Solutions

### Issue 1: API Rate Limits
**Error:** "Rate limit exceeded"
**Solution:** The APIs have rate limits. Wait a few minutes and try again.

### Issue 2: No Data Found
**Error:** "No data found for [asset]"
**Solution:** The asset name might not match Reddit/X discussions. Try popular coins like "Bitcoin" or "Ethereum".

### Issue 3: Model Training Slow
**Note:** Training LSTM models takes time, especially without GPU.
**Solution:** 
- For faster testing, reduce epochs in `main.py` (line 130)
- Enable GPU if available (PyTorch will auto-detect CUDA)

### Issue 4: Missing Dependencies
**Error:** "ModuleNotFoundError"
**Solution:** Run `poetry install` again to ensure all dependencies are installed.

---

## Customization

### Analyze Different Assets

Edit `main.py` line 94-99:
```python
crypto_assets = [
    'Bitcoin', 'Ethereum', 'Cardano',  # Add your assets here
]
```

### Adjust Ranking Weights

Edit `main_pipeline/investment_ranker.py` line 61:
```python
# Change from 70% sentiment / 30% volume to your preference
blended_score = (0.7 * normalized_sentiment) + (0.3 * normalized_volume_change)
```

### Change Hype Score Multiplier

Edit `analysis/hype_scorer.py` line 43:
```python
# Change from 2.5x to your preference
weights[x_condition | reddit_condition] = 2.5
```

---

## Next Steps

### 1. **Schedule Regular Runs**
Set up a cron job to run the engine daily:
```bash
0 9 * * * cd /path/to/crypto-sentiment-engine && poetry run python main.py
```

### 2. **Integrate with Trading Bot**
Use the output CSV to feed your trading algorithms:
```python
import pandas as pd
signals = pd.read_csv('investment_signals.csv')
top_signal = signals.iloc[0]
# Execute trade based on top_signal
```

### 3. **Build a Dashboard**
Create a web interface to visualize results:
- Use Flask/FastAPI for backend
- Plotly/Chart.js for interactive charts
- Real-time updates with WebSockets

### 4. **Backtest Strategies**
Validate the model's historical performance:
- Collect historical sentiment data
- Compare predictions to actual price movements
- Calculate accuracy, precision, recall

---

## Additional Resources

- **Full Documentation:** See `README.md`
- **Project Summary:** See `PROJECT_SUMMARY.md`
- **API Documentation:**
  - PRAW: https://praw.readthedocs.io
  - Tweepy: https://docs.tweepy.org
  - Transformers: https://huggingface.co/docs/transformers

---

## Support

For issues or questions:
1. Check the logs for detailed error messages
2. Verify API credentials are correct
3. Ensure you have sufficient API quota
4. Review the code comments for inline documentation

---

## Success Checklist

- [ ] Poetry installed and dependencies loaded
- [ ] API credentials configured in `.env`
- [ ] Successfully ran `main.py`
- [ ] Viewed database with `db_viewer.py`
- [ ] Reviewed `investment_signals.csv`
- [ ] Ready to integrate or customize!

**Congratulations! Your Crypto Sentiment Engine is now operational! 🎉**

