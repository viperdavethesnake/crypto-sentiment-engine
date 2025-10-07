# 🏗️ Crypto Sentiment Engine - Project Structure

## 📁 **Complete Directory Organization**

This document provides a comprehensive overview of the project's clean, professional directory structure.

```
crypto-sentiment-engine/
├── 📖 README.md                    # Main project overview
├── 📋 CHANGELOG.md                 # Version history
├── ⚙️ pyproject.toml               # Poetry project configuration
├── 🔒 poetry.lock                  # Dependency lock file
├── 🚀 main.py                      # Main application entry point
├── ⚙️ price_sources_config.json    # Price data source configuration
├── 🚫 .gitignore                   # Git ignore rules
│
├── 📚 docs/                        # 📖 ORGANIZED DOCUMENTATION
│   ├── README.md                   # Documentation hub
│   ├── setup/                      # 🚀 Setup & Getting Started
│   │   ├── QUICKSTART.md
│   │   └── SETUP_GUIDE.md
│   ├── architecture/               # 🏗️ Architecture & Design
│   │   ├── DATA_PIPELINE_ARCHITECTURE.md
│   │   ├── REDIS_INTEGRATION.md
│   │   └── STORAGE_UPGRADE.md
│   ├── status/                     # 📊 Status & Reports
│   │   ├── PROJECT_SUMMARY.md
│   │   ├── STATUS_REPORT_2025-10-06.md
│   │   ├── PREDICTION_STATUS.md
│   │   ├── IMPLEMENTATION_COMPLETE.md
│   │   ├── PHASE_6_KNOWLEDGE_TRANSFER_SUMMARY.md
│   │   ├── PHASE_6_SOURCE_PROJECT_AUDIT.md
│   │   ├── PHASE_8_IMPLEMENTATION_VERIFICATION.md
│   │   ├── PHASE_8_MLOPS_COMPLETE.md
│   │   ├── FINAL_CLEANUP.md
│   │   └── CLEANUP_RECOMMENDATIONS.md
│   ├── management/                 # 🔧 Management & Operations
│   │   └── PROJECT_MANAGEMENT.md
│   └── api/                        # 🌐 API Documentation
│       └── API_DOCUMENTATION.md
│
├── 🛠️ scripts/                     # 🛠️ ORGANIZED SCRIPTS
│   ├── README.md                   # Script organization guide
│   ├── management/                 # 🔧 Core Project Management
│   │   ├── project_manager.py     # Main orchestration engine
│   │   ├── manage.sh              # User-friendly wrapper
│   │   └── orchestrator.py        # Pipeline orchestrator
│   └── utilities/                  # 🔨 Development & Maintenance Tools
│       ├── docs_organizer.py      # Documentation management
│       ├── complete_system_audit.py # System health audit
│       ├── purge_fake_data.py     # Remove fake/mock data
│       ├── test_multi_source.py   # Test multi-source system
│       ├── auto_record_predictions.py # Auto-record predictions
│       ├── generate_temp_signals.py # Generate investment signals
│       └── monitor_system.py      # System monitoring
│
├── 🌐 web/                         # 🌐 Web Interface
│   └── dashboard.py               # Streamlit dashboard
│
├── 🔌 api/                         # 🔌 API Layer
│   └── api.py                     # FastAPI application
│
├── 📊 data/                        # 📊 Data Management
│   ├── cache/                     # Cached data
│   ├── features/                  # Feature data
│   ├── models/                    # ML models
│   └── output/                    # Generated outputs
│       └── investment_signals.csv # Investment signals
│
├── 🔮 prediction/                  # 🔮 Prediction System
│   ├── __init__.py
│   ├── backtester.py              # Backtesting tools
│   ├── feature_engineer.py        # Feature engineering
│   ├── lstm_model.py              # LSTM prediction model
│   ├── lstm_predictor.py          # LSTM predictor
│   └── prediction_tracker.py      # Prediction tracking
│
├── 📈 data_collectors/             # 📈 Data Collection
│   ├── __init__.py
│   ├── binance_collector.py       # Binance data collector
│   ├── binance_data_source.py     # Binance data source
│   ├── coincap_data_source.py     # CoinCap data source
│   ├── coingecko_data_source.py   # CoinGecko data source
│   ├── kraken_data_source.py      # Kraken data source
│   ├── multi_source_price_manager.py # Multi-source price manager
│   ├── price_data_source.py       # Abstract price data source
│   ├── reddit_collector.py        # Reddit data collector
│   └── x_collector.py             # X/Twitter data collector
│
├── ⚙️ main_pipeline/               # ⚙️ Core Processing Pipeline
│   ├── __init__.py
│   ├── clickhouse_store.py        # ClickHouse data storage
│   ├── config_manager.py          # Configuration management
│   ├── investment_ranker.py       # Investment ranking
│   ├── pipeline.py                # Main pipeline
│   └── pipeline_orchestrator.py   # Pipeline orchestration
│
├── 🧠 nlp_tools/                   # 🧠 Natural Language Processing
│   ├── __init__.py
│   ├── sentiment_analyzer.py      # Sentiment analysis
│   └── text_preprocessor.py       # Text preprocessing
│
├── 📊 analysis/                    # 📊 Data Analysis
│   ├── __init__.py
│   ├── hype_scorer.py             # Hype scoring
│   └── trend_analyzer.py          # Trend analysis
│
├── 🔧 utils/                       # 🔧 Utility Functions
│   ├── __init__.py
│   ├── db_viewer.py               # Database viewer
│   └── monitoring.py              # Monitoring utilities
│
├── 🧪 tests/                       # 🧪 Test Suites
│   ├── __init__.py
│   ├── test_hype_scorer.py        # Hype scorer tests
│   └── test_sentiment_analyzer.py # Sentiment analyzer tests
│
└── 📝 logs/                        # 📝 System Logs
    └── orchestrator.log           # Orchestrator logs
```

## 🎯 **Directory Purposes**

### **📚 Documentation (`docs/`)**
- **Purpose**: All project documentation organized by category
- **Structure**: Setup, Architecture, Status, Management, API
- **Usage**: Central hub for all project information

### **🛠️ Scripts (`scripts/`)**
- **Purpose**: All utility and management scripts
- **Structure**: Management (core), Utilities (development)
- **Usage**: Project orchestration and maintenance tools

### **🌐 Web Interface (`web/`)**
- **Purpose**: Web-based user interfaces
- **Contents**: Streamlit dashboard
- **Usage**: User-facing web applications

### **🔌 API Layer (`api/`)**
- **Purpose**: API endpoints and services
- **Contents**: FastAPI application
- **Usage**: Programmatic access to system

### **📊 Data Management (`data/`)**
- **Purpose**: All data storage and management
- **Structure**: Cache, Features, Models, Output
- **Usage**: Organized data storage by type

### **🔮 Prediction System (`prediction/`)**
- **Purpose**: Machine learning and prediction components
- **Contents**: Models, feature engineering, tracking
- **Usage**: AI/ML prediction capabilities

### **📈 Data Collection (`data_collectors/`)**
- **Purpose**: External data source integration
- **Contents**: Collectors and data sources
- **Usage**: Multi-source data acquisition

### **⚙️ Core Pipeline (`main_pipeline/`)**
- **Purpose**: Main data processing pipeline
- **Contents**: Processing, storage, orchestration
- **Usage**: Core business logic execution

### **🧠 NLP Tools (`nlp_tools/`)**
- **Purpose**: Natural language processing
- **Contents**: Sentiment analysis, text preprocessing
- **Usage**: Text analysis capabilities

### **📊 Analysis (`analysis/`)**
- **Purpose**: Data analysis and scoring
- **Contents**: Trend analysis, hype scoring
- **Usage**: Market analysis tools

### **🔧 Utilities (`utils/`)**
- **Purpose**: Common utility functions
- **Contents**: Database tools, monitoring
- **Usage**: Shared functionality

### **🧪 Tests (`tests/`)**
- **Purpose**: Test suites and validation
- **Contents**: Unit tests, integration tests
- **Usage**: Code quality assurance

## 🎉 **Benefits of This Structure**

### **Professional Organization:**
- ✅ **Clear separation** - Each directory has a specific purpose
- ✅ **Logical grouping** - Related files are together
- ✅ **Scalable structure** - Easy to add new components

### **Developer Experience:**
- ✅ **Easy navigation** - Find files quickly
- ✅ **Clear boundaries** - Understand system architecture
- ✅ **Maintainable code** - Organized for long-term development

### **User Experience:**
- ✅ **Professional appearance** - Clean, organized project
- ✅ **Clear documentation** - Easy to understand and use
- ✅ **Consistent structure** - Predictable organization

## 🚀 **Usage Guidelines**

### **Adding New Files:**
1. **Determine purpose** - Which directory fits best?
2. **Follow naming conventions** - Use descriptive names
3. **Update documentation** - Keep docs current
4. **Test thoroughly** - Ensure functionality works

### **Maintaining Structure:**
1. **Keep directories focused** - Don't mix purposes
2. **Use consistent naming** - Follow established patterns
3. **Document changes** - Update relevant documentation
4. **Clean regularly** - Remove unused files

---

## 🎯 **Result: Enterprise-Grade Organization**

**This structure transforms the project from a collection of files into a professionally organized, enterprise-grade system that any developer can understand, maintain, and extend! 🚀**
