# 🚀 Crypto Sentiment Engine - Project Management

## Overview

The **Project Manager** provides comprehensive orchestration for the entire Crypto Sentiment Engine system. It handles environment validation, dependency management, service lifecycle, and health monitoring.

## 🎯 **WHAT THIS SOLVES**

### **Before (The Problems):**
- ❌ **Scattered Scripts**: Multiple scripts with no coordination
- ❌ **Manual Dependencies**: Had to manually start ClickHouse, Redis, etc.
- ❌ **No Health Checks**: Services could fail silently
- ❌ **Bootstrap Chaos**: No clear way to set up the project from scratch
- ❌ **Process Management**: No way to track/stop background services

### **After (The Solution):**
- ✅ **Unified Management**: Single command interface for everything
- ✅ **Automatic Dependencies**: Ensures required services are running
- ✅ **Health Monitoring**: Real-time status of all components
- ✅ **One-Command Bootstrap**: `./manage.sh setup` does everything
- ✅ **Process Tracking**: Proper PID management and graceful shutdown

## 🛠️ **Quick Start**

### **First Time Setup:**
```bash
# Clone and enter project
cd /space/projects/crypto-sentiment-engine

# Bootstrap everything (dependencies, services, initial data)
./manage.sh setup
```

### **Daily Operations:**
```bash
# Check what's running
./manage.sh status

# Start everything
./manage.sh start

# Start just the dashboard
./manage.sh dashboard

# Stop everything
./manage.sh stop

# Health check
./manage.sh health
```

## 📋 **Available Commands**

### **Quick Commands:**
| Command | Description |
|---------|-------------|
| `./manage.sh setup` | **Bootstrap entire project** (first time setup) |
| `./manage.sh start` | Start all services |
| `./manage.sh stop` | Stop all services |
| `./manage.sh status` | Show status of all services |
| `./manage.sh dashboard` | Start just the dashboard |
| `./manage.sh pipeline` | Start just the pipeline |

### **Advanced Commands:**
| Command | Description |
|---------|-------------|
| `./manage.sh health` | Comprehensive health check |
| `./manage.sh logs [service]` | Show logs for service |
| `./manage.sh restart` | Restart all services |
| `./manage.sh start [service]` | Start specific service |
| `./manage.sh stop [service]` | Stop specific service |

### **Services:**
- **`clickhouse`** - Database (required)
- **`redis`** - Cache (required) 
- **`pipeline`** - Data collection & analysis
- **`dashboard`** - Web interface

## 🏥 **Health Monitoring**

The project manager continuously monitors:

### **Environment Health:**
- ✅ Python version (3.9+)
- ✅ Poetry installation
- ✅ Docker availability
- ✅ Required files & directories
- ✅ Environment variables
- ✅ Poetry dependencies

### **Service Health:**
- 🟢 **Running & Healthy** - Service is operational
- 🟡 **Running but Issues** - Service running with problems
- 🔴 **Stopped** - Service not running
- ❌ **Error** - Service in error state

### **Resource Monitoring:**
- **Memory Usage** - RAM consumption per service
- **CPU Usage** - Processor utilization
- **Process IDs** - Active process tracking
- **Container Status** - Docker container health

## 🔧 **Architecture**

### **Service Types:**

#### **Docker Services (Infrastructure):**
- **ClickHouse** - Primary database
- **Redis** - Caching layer
- Managed via Docker commands
- Health checked via connection tests

#### **Python Services (Application):**
- **Pipeline** - Data collection orchestrator
- **Dashboard** - Streamlit web interface  
- Managed via process spawning
- PID files for tracking
- Graceful shutdown (SIGTERM → SIGKILL)

### **Bootstrap Sequence:**
1. **Environment Validation** - Check Python, Poetry, Docker, files
2. **Dependency Installation** - `poetry install`
3. **Infrastructure Startup** - Start ClickHouse & Redis
4. **Initial Data Generation** - Create `investment_signals.csv`
5. **Readiness Confirmation** - All systems operational

### **Process Management:**
- **PID Files** - `.pipeline.pid`, `.dashboard.pid`
- **Graceful Shutdown** - SIGTERM first, then SIGKILL
- **Health Checks** - Connection tests + process existence
- **Auto-Recovery** - Restart failed required services

## 🚨 **Troubleshooting**

### **Common Issues:**

#### **"Poetry not found"**
```bash
# Install Poetry
curl -sSL https://install.python-poetry.org | python3 -
```

#### **"Docker not available"**
```bash
# Start Docker service
sudo systemctl start docker
```

#### **"ClickHouse connection failed"**
```bash
# Check Docker containers
docker ps -a

# Restart ClickHouse
./manage.sh restart clickhouse
```

#### **"Environment validation failed"**
```bash
# Check what's missing
./manage.sh health

# Fix missing .env file
cp .env.example .env  # Edit with your credentials
```

#### **"Investment signals file not found"**
```bash
# Generate initial signals
poetry run python generate_temp_signals.py

# Or bootstrap again
./manage.sh setup
```

### **Debug Commands:**
```bash
# Detailed health check
./manage.sh health

# Check service logs
./manage.sh logs clickhouse
./manage.sh logs redis

# Manual service management
poetry run python project_manager.py status
poetry run python project_manager.py start pipeline
```

## 🎯 **Best Practices**

### **Development Workflow:**
1. **Start Development**: `./manage.sh setup` (first time)
2. **Daily Start**: `./manage.sh start`
3. **Check Status**: `./manage.sh status` 
4. **View Dashboard**: http://localhost:8501
5. **Stop Work**: `./manage.sh stop`

### **Production Deployment:**
1. **Bootstrap**: `./manage.sh setup`
2. **Health Check**: `./manage.sh health`
3. **Start Services**: `./manage.sh start`
4. **Monitor**: Regular `./manage.sh status` checks

### **Maintenance:**
- **Weekly**: `./manage.sh health` - Full system check
- **Monthly**: `poetry update` - Update dependencies
- **As Needed**: `./manage.sh restart` - Refresh services

## 🔄 **Integration with Existing Scripts**

The project manager **replaces** the need for:
- ❌ `run_pipeline.sh` - Use `./manage.sh pipeline`
- ❌ `start_dashboard.sh` - Use `./manage.sh dashboard`  
- ❌ `orchestrator.py` directly - Managed automatically
- ❌ Manual Docker commands - Handled automatically

**Migration Path:**
- **Old**: `./run_pipeline.sh` → **New**: `./manage.sh pipeline`
- **Old**: `./start_dashboard.sh` → **New**: `./manage.sh dashboard`
- **Old**: Manual setup → **New**: `./manage.sh setup`

## 📊 **Status Output Example**

```
🟢 CLICKHOUSE (REQUIRED)
   Status: running
   Type: docker
   Container: running

🟢 REDIS (REQUIRED)  
   Status: running
   Type: docker
   Container: running

🟢 PIPELINE
   Status: running
   Type: python
   PID: 12345
   Memory: 156.2 MB
   CPU: 2.1%

🟢 DASHBOARD
   Status: running
   Type: streamlit
   PID: 12346
   Memory: 89.4 MB
   CPU: 0.8%
```

---

## 🎉 **Result: Professional System Management**

**Before**: Chaotic collection of scripts requiring manual coordination  
**After**: Professional-grade orchestration with health monitoring, graceful shutdown, and one-command bootstrap

**This transforms the project from a "collection of scripts" into a "managed system"! 🚀**
