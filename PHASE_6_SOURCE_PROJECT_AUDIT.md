# Phase 6: Knowledge Transfer & API Guardrails
## Source Project Audit Report

### Executive Summary

This report documents findings from analyzing two previous cryptocurrency trading projects (`barleycouncil` and `crypto_trafer`) to extract API configuration best practices, client library usage patterns, and rate limiting implementations for reuse in the **Crypto Sentiment Engine**.

---

## 1. API Key Environment Variables

### Discovered Environment Variables

| Variable Name | Purpose | Source Project | Notes |
|--------------|---------|----------------|-------|
| `X_BEARER_TOKEN` | X/Twitter API authentication | crypto101 (current) | Already implemented |
| `TWITTER_BEARER_TOKEN` | X/Twitter API authentication | barleycouncil | Alternative naming convention |
| `TWITTER_BEARER_TOKENS` | Multiple tokens for rotation | barleycouncil | Comma-separated for load distribution |
| `TWITTER_ACCESS_TOKEN` | OAuth 1.0a access token | barleycouncil | Legacy authentication method |
| `TWITTER_ACCESS_TOKEN_SECRET` | OAuth 1.0a secret | barleycouncil | Legacy authentication method |
| `REDDIT_CLIENT_ID` | Reddit OAuth2 client ID | Both projects | ✅ Already implemented |
| `REDDIT_CLIENT_SECRET` | Reddit OAuth2 client secret | Both projects | ✅ Already implemented |
| `REDDIT_CLIENTS` | Multiple Reddit app credentials | barleycouncil | Format: `id1:secret1,id2:secret2` |

### Key Findings

1. **Multiple Key Rotation Pattern**: `barleycouncil` implements API key rotation using comma-separated values for increased rate limits
2. **Standardized Naming**: Both projects use consistent `<SERVICE>_<CREDENTIAL_TYPE>` naming convention
3. **Security Best Practice**: All projects use `.env` files with `env.example` templates

---

## 2. Client Library Analysis

### X/Twitter API

| Aspect | Details |
|--------|---------|
| **Library** | `tweepy` |
| **Version** | Latest (2.x recommended based on crypto_trafer implementation) |
| **Authentication** | `tweepy.Client(bearer_token=<token>)` |
| **Primary Endpoint** | `GET /2/tweets/search/recent` (Twitter API v2) |
| **Best Practice** | Use Bearer Token authentication (simpler than OAuth 1.0a) |

**Implementation Reference** (from `crypto_trafer/src/ingestion/twitter_connector.py`):
```python
import tweepy
from tweepy import Client

# Initialize client
client = tweepy.Client(bearer_token=os.getenv('TWITTER_BEARER_TOKEN'))

# Search endpoint
endpoint = "https://api.twitter.com/2/tweets/search/recent"
```

### Reddit API

| Aspect | Details |
|--------|---------|
| **Library** | `praw` (Python Reddit API Wrapper) |
| **Version** | Latest stable (7.x recommended) |
| **Authentication** | OAuth2 with client credentials |
| **Initialization** | `praw.Reddit(client_id=..., client_secret=..., user_agent=...)` |
| **Best Practice** | Use OAuth2 for 60 requests/minute (vs 10/min unauthenticated) |

**Implementation Reference** (from `crypto_trafer/src/ingestion/reddit_connector.py`):
```python
import praw

# Initialize Reddit instance
reddit = praw.Reddit(
    client_id=os.getenv('REDDIT_CLIENT_ID'),
    client_secret=os.getenv('REDDIT_CLIENT_SECRET'),
    user_agent='CryptoSentimentEngine/1.0'
)
```

---

## 3. Rate Limiting Implementation Analysis

### Rate Limiter Architecture (from `barleycouncil`)

**File**: `/space/projects/barleycouncil/src/barleycouncil/utils_legacy/rate_limiter.py`

**Key Features**:
1. ✅ **Multiple Strategies**: Fixed Window, Sliding Window, Token Bucket, Adaptive
2. ✅ **Exponential Backoff**: Configurable backoff factor and max backoff time
3. ✅ **Thread-Safe**: Uses `threading.Lock()` for concurrent access
4. ✅ **Service-Specific Configs**: Pre-configured limits for Twitter, Reddit, etc.
5. ✅ **Decorator Support**: `@rate_limited(service='twitter')` decorator

**Pre-configured Rate Limits** (extracted from `RateLimiterManager._get_default_configs()`):

| Service | Requests/Min | Requests/Hour | Strategy | Burst Limit |
|---------|-------------|---------------|----------|-------------|
| `twitter` | 75 | 1,000 | Sliding Window | 15 |
| `reddit` | 60 | 1,000 | Sliding Window | 10 |
| `newsapi` | 100 | 1,000 | Token Bucket | 20 |
| `coingecko` | 30 | 1,000 | Sliding Window | 5 |

**Retry Logic** (from `crypto_trafer`):
- Uses `time.sleep()` with configurable delays
- Default rate limit delay: 2.0 seconds between requests
- Error handling for `PrawcoreException` and HTTP 429 errors

---

## 4. API Rate Limits (2025 Current Standards)

### X/Twitter API v2 Rate Limits

Based on official X API documentation ([docs.x.com](https://docs.x.com/x-api/fundamentals/rate-limits)):

| Endpoint | Tier | Limit | Window | Notes |
|----------|------|-------|--------|-------|
| `GET /2/tweets/search/recent` | Free | 450 requests | 15 minutes | ~30 requests/minute |
| `GET /2/tweets/search/recent` | Basic | 450 requests | 15 minutes | ~30 requests/minute |
| `GET /2/tweets/search/recent` | Pro | 900 requests | 15 minutes | ~60 requests/minute |

**Rate Limit Headers**:
- `X-RateLimit-Limit`: Maximum requests in window
- `X-RateLimit-Remaining`: Remaining requests in current window
- `X-RateLimit-Reset`: Unix timestamp when window resets

**HTTP Error Codes**:
- `429 Too Many Requests`: Rate limit exceeded
- `403 Forbidden`: Authentication error or suspended account

### Reddit API Rate Limits

Based on Reddit API documentation and PRAW implementation:

| Authentication | Limit | Window | Notes |
|---------------|-------|--------|-------|
| OAuth2 (Authenticated) | 60 requests | 1 minute | ✅ Recommended |
| Unauthenticated | 10 requests | 1 minute | Not suitable for production |

**Rate Limit Headers**:
- `X-RateLimit-Used`: Number of requests made in current window
- `X-RateLimit-Remaining`: Remaining requests in current window
- `X-RateLimit-Reset`: Seconds until window reset

**Best Practices**:
1. **Respect Retry-After Header**: When present in 429 response
2. **Use User-Agent Header**: Required by Reddit API (identifies your app)
3. **Batch Requests**: Use Reddit's multi-subreddit syntax when possible

---

## 5. Recommended Implementation Strategy

### Priority 1: Create Global Rate Limiter Utility

**File**: `utils/rate_limiter.py`

**Requirements**:
1. Exponential backoff retry decorator
2. Configurable max retries (default: 5)
3. Configurable initial delay (default: 5 seconds)
4. HTTP 429 error detection
5. Logging for retry attempts

### Priority 2: Update Collector Docstrings

**Files**:
- `data_collectors/x_collector.py`
- `data_collectors/reddit_collector.py`

**Add to each `fetch_*` method**:
```python
"""
...

API Rate Limits:
    X API (Free/Basic): 450 requests per 15 minutes (~30/minute)
    Requires exponential backoff on HTTP 429 errors.
    
Rate Limit Strategy:
    Uses exponential_backoff_retry() wrapper to handle rate limit errors.
    Monitors X-RateLimit-Reset header to determine optimal retry timing.

...
"""
```

### Priority 3: Integrate Rate Limiter

**Implementation**:
1. Wrap `tweepy.Client.search_recent_tweets()` call
2. Wrap `praw.Reddit.subreddit().search()` call
3. Log retry attempts with timestamps
4. Respect API-provided reset headers

---

## 6. Security & Compliance Checklist

- [x] Environment variables for all API credentials
- [x] `.env` file excluded from version control (`.gitignore`)
- [x] `env.example` template with placeholder values
- [ ] Rate limiting implemented for X API
- [ ] Rate limiting implemented for Reddit API
- [ ] Exponential backoff retry logic
- [ ] Rate limit logging and monitoring
- [ ] User-Agent header for Reddit API
- [ ] Error handling for 429 responses
- [ ] Graceful degradation when rate limits exceeded

---

## 7. Next Steps

1. ✅ **Complete this audit** (Step 6.1)
2. ⏳ **Update collector docstrings** (Step 6.3)
3. ⏳ **Create `utils/rate_limiter.py`** (Step 6.4)
4. ⏳ **Integrate rate limiter into collectors** (Step 6.5)
5. ⏳ **Test rate limiting with live API calls**
6. ⏳ **Add rate limit monitoring to logging**

---

## 8. References

### Source Files Analyzed

1. `/space/projects/barleycouncil/env.example` - API key configuration
2. `/space/projects/barleycouncil/src/barleycouncil/utils_legacy/rate_limiter.py` - Advanced rate limiting
3. `/space/projects/crypto_trafer/src/ingestion/twitter_connector.py` - Tweepy implementation
4. `/space/projects/crypto_trafer/src/ingestion/reddit_connector.py` - PRAW implementation
5. `/space/projects/crypto_trafer/src/utils/api_key_manager.py` - Key rotation logic

### External Documentation

1. X API Rate Limits: https://docs.x.com/x-api/fundamentals/rate-limits
2. Reddit API Rules: https://github.com/reddit-archive/reddit/wiki/API
3. PRAW Documentation: https://praw.readthedocs.io/
4. Tweepy Documentation: https://docs.tweepy.org/

---

**Audit Completed**: October 6, 2025  
**Auditor**: Senior Technical Auditor (Claude 4.5 Sonnet)  
**Status**: ✅ Ready for Implementation

