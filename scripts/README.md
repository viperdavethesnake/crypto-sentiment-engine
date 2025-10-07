# 🛠️ Scripts Organization

This directory contains all utility and management scripts for the Crypto Sentiment Engine project, organized by purpose and usage.

## 📁 **Directory Structure**

### **🔧 [management/](management/) - Core Project Management**
**Purpose**: Essential scripts for project orchestration and service management

| Script | Purpose | Usage |
|--------|---------|-------|
| **`project_manager.py`** | 🎯 **Main orchestration engine** | `poetry run python scripts/management/project_manager.py status` |
| **`manage.sh`** | 🚀 **User-friendly wrapper** | `./scripts/management/manage.sh setup` |
| **`orchestrator.py`** | ⚙️ **Pipeline orchestrator** | `poetry run python scripts/management/orchestrator.py smart` |

**These are the PRIMARY scripts you should use for daily operations.**

### **🔨 [utilities/](utilities/) - Development & Maintenance Tools**
**Purpose**: Specialized tools for development, testing, and maintenance

| Script | Purpose | Usage |
|--------|---------|-------|
| **`docs_organizer.py`** | 📚 **Documentation management** | `poetry run python scripts/utilities/docs_organizer.py list` |
| **`complete_system_audit.py`** | 🔍 **System health audit** | `poetry run python scripts/utilities/complete_system_audit.py` |
| **`purge_fake_data.py`** | 🧹 **Remove fake/mock data** | `poetry run python scripts/utilities/purge_fake_data.py` |
| **`test_multi_source.py`** | 🧪 **Test multi-source price system** | `poetry run python scripts/utilities/test_multi_source.py` |
| **`auto_record_predictions.py`** | 📊 **Auto-record predictions** | `poetry run python scripts/utilities/auto_record_predictions.py` |
| **`generate_temp_signals.py`** | 🎯 **Generate investment signals** | `poetry run python scripts/utilities/generate_temp_signals.py` |
| **`monitor_system.py`** | 📈 **System monitoring** | `poetry run python scripts/utilities/monitor_system.py` |

**These are specialized tools for specific tasks.**

### **📜 Legacy Scripts - REMOVED**
**Purpose**: Old scripts that have been superseded by the project manager

**Status**: ✅ **CLEANED UP** - Legacy scripts have been removed to avoid confusion.

**Previous deprecated scripts:**
- ~~`start_dashboard.sh`~~ → Use `./scripts/management/manage.sh dashboard`
- ~~`check_status.sh`~~ → Use `./scripts/management/manage.sh status`  
- ~~`run_pipeline.sh`~~ → Use `./scripts/management/manage.sh pipeline`

**All functionality is now available through the unified management system.**

## 🎯 **Recommended Usage**

### **For Daily Operations:**
```bash
# Use the main management script
./scripts/management/manage.sh setup    # First time setup
./scripts/management/manage.sh start    # Start all services
./scripts/management/manage.sh status   # Check status
./scripts/management/manage.sh stop     # Stop all services
```

### **For Development:**
```bash
# Use utility scripts as needed
poetry run python scripts/utilities/docs_organizer.py list
poetry run python scripts/utilities/complete_system_audit.py
```

### **For Troubleshooting:**
```bash
# Use the project manager directly for advanced operations
poetry run python scripts/management/project_manager.py health-check
poetry run python scripts/management/project_manager.py logs clickhouse
```

## 🚫 **What NOT to Use**

### **Legacy Scripts (REMOVED):**
- ❌ ~~`start_dashboard.sh`~~ - **REMOVED** - Use `manage.sh dashboard` instead
- ❌ ~~`check_status.sh`~~ - **REMOVED** - Use `manage.sh status` instead  
- ❌ ~~`run_pipeline.sh`~~ - **REMOVED** - Use `manage.sh pipeline` instead

### **Why They Were Removed:**
- **No error handling** - Failed silently or with unclear errors
- **No dependency management** - Didn't ensure required services were running
- **No health checks** - Couldn't verify if services were actually working
- **No process management** - Couldn't track or stop background processes
- **No unified interface** - Each script worked independently
- **Confusion risk** - Could mislead users into using outdated methods

## 🔄 **Migration Guide**

### **Old Way → New Way:**
```bash
# OLD (deprecated)
./start_dashboard.sh
./check_status.sh  
./run_pipeline.sh

# NEW (recommended)
./scripts/management/manage.sh dashboard
./scripts/management/manage.sh status
./scripts/management/manage.sh pipeline
```

### **Benefits of New System:**
- ✅ **Unified interface** - One command for everything
- ✅ **Error handling** - Clear error messages and recovery
- ✅ **Dependency management** - Ensures required services are running
- ✅ **Health monitoring** - Real-time status of all components
- ✅ **Process management** - Proper PID tracking and graceful shutdown

## 🧹 **Cleanup Recommendations**

### **Scripts to Keep:**
- ✅ **`management/`** - Essential for daily operations
- ✅ **`utilities/`** - Useful for development and maintenance

### **Scripts to Consider Removing:**
- ✅ **`legacy/`** - **REMOVED** - Legacy scripts cleaned up
- ✅ **`ORGANIZATION_COMPLETE.md`** - **REMOVED** - Temporary summary file cleaned up

### **Cleanup Status:**
- ✅ **Legacy scripts removed** - No more deprecated scripts
- ✅ **Temporary files cleaned** - No clutter in project root
- ✅ **Documentation updated** - Reflects current clean structure

## 📋 **Maintenance Guidelines**

### **Adding New Scripts:**
1. **Determine category** - management, utilities, or legacy
2. **Place in appropriate folder** - Follow existing structure
3. **Update this README** - Document purpose and usage
4. **Test thoroughly** - Ensure it works with project structure

### **Updating Existing Scripts:**
1. **Maintain compatibility** - Don't break existing workflows
2. **Update documentation** - Keep this README current
3. **Test changes** - Verify functionality still works

### **Removing Scripts:**
1. **Check dependencies** - Ensure nothing depends on it
2. **Update documentation** - Remove references
3. **Archive if needed** - Move to legacy/ before deletion

---

## 🎉 **Result: Professional Script Organization**

**Before**: Scripts scattered in root directory with unclear purposes  
**After**: Organized, categorized, and well-documented script management system

**This transforms the project from "script chaos" into "professional script management"! 🛠️**
