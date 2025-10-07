#!/bin/bash

# 🚀 Crypto Sentiment Engine Dashboard Launcher
# This script has been updated to use the new management system

echo "🚀 Starting Crypto Sentiment Engine Dashboard..."
echo "================================================"

# Check if the new management system exists
if [ -f "./scripts/management/manage.sh" ]; then
    echo "📊 Using new management system..."
    ./scripts/management/manage.sh dashboard
else
    echo "❌ Management system not found. Please run:"
    echo "   poetry run python web/dashboard.py"
    echo ""
    echo "📊 Dashboard will be available at:"
    echo "   Local:  http://localhost:8501"
    echo "   Remote: http://192.168.22.1:8501"
    echo "🔄 Auto-refresh enabled (30 seconds)"
    echo "⏹️  Press Ctrl+C to stop"
    echo ""
    
    # Fallback to direct execution
    poetry run python web/dashboard.py
fi

