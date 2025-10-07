#!/bin/bash
#
# Crypto Sentiment Engine - Management Script
# Simple wrapper around the Python project manager
#

set -e

PROJECT_ROOT="$(dirname "$(readlink -f "$0")")"
cd "$PROJECT_ROOT"

# Colors for output
RED='\033[0;31m'
GREEN='\033[0;32m'
YELLOW='\033[1;33m'
BLUE='\033[0;34m'
BOLD='\033[1m'
NC='\033[0m' # No Color

# Check if poetry is available
if ! command -v poetry &> /dev/null; then
    echo -e "${RED}❌ Poetry not found. Please install Poetry first:${NC}"
    echo "   curl -sSL https://install.python-poetry.org | python3 -"
    exit 1
fi

# If no arguments, show help
if [ $# -eq 0 ]; then
    echo -e "${BOLD}🚀 Crypto Sentiment Engine - Management Script${NC}"
    echo ""
    echo "Usage: $0 <command> [options]"
    echo ""
    echo -e "${BLUE}Quick Commands:${NC}"
    echo "  $0 setup          - Bootstrap the entire project (first time setup)"
    echo "  $0 start          - Start all services"
    echo "  $0 stop           - Stop all services"
    echo "  $0 status         - Show status of all services"
    echo "  $0 dashboard      - Start just the dashboard"
    echo "  $0 pipeline       - Start just the pipeline"
    echo ""
    echo -e "${BLUE}Advanced Commands:${NC}"
    echo "  $0 health         - Comprehensive health check"
    echo "  $0 logs [service] - Show logs for service"
    echo "  $0 restart        - Restart all services"
    echo ""
    echo -e "${BLUE}Individual Services:${NC}"
    echo "  clickhouse, redis, pipeline, dashboard"
    echo ""
    echo -e "${YELLOW}💡 First time? Run: $0 setup${NC}"
    exit 0
fi

COMMAND="$1"
shift

case "$COMMAND" in
    "setup"|"bootstrap")
        echo -e "${GREEN}🔧 Setting up Crypto Sentiment Engine...${NC}"
        poetry run python project_manager.py bootstrap
        ;;
    "start")
        if [ $# -eq 0 ]; then
            echo -e "${GREEN}🚀 Starting all services...${NC}"
            poetry run python project_manager.py start
        else
            echo -e "${GREEN}🚀 Starting $1...${NC}"
            poetry run python project_manager.py start "$1"
        fi
        ;;
    "stop")
        if [ $# -eq 0 ]; then
            echo -e "${YELLOW}🛑 Stopping all services...${NC}"
            poetry run python project_manager.py stop
        else
            echo -e "${YELLOW}🛑 Stopping $1...${NC}"
            poetry run python project_manager.py stop "$1"
        fi
        ;;
    "restart")
        if [ $# -eq 0 ]; then
            echo -e "${BLUE}🔄 Restarting all services...${NC}"
            poetry run python project_manager.py restart
        else
            echo -e "${BLUE}🔄 Restarting $1...${NC}"
            poetry run python project_manager.py restart "$1"
        fi
        ;;
    "status")
        poetry run python project_manager.py status
        ;;
    "health"|"health-check")
        poetry run python project_manager.py health-check
        ;;
    "logs")
        if [ $# -eq 0 ]; then
            poetry run python project_manager.py logs
        else
            poetry run python project_manager.py logs "$1"
        fi
        ;;
    "dashboard")
        echo -e "${GREEN}📊 Starting dashboard only...${NC}"
        poetry run python project_manager.py start dashboard
        echo ""
        echo -e "${BLUE}📊 Dashboard should be available at:${NC}"
        echo "   Local:  http://localhost:8501"
        echo "   Remote: http://$(hostname -I | awk '{print $1}'):8501"
        ;;
    "pipeline")
        echo -e "${GREEN}⚙️  Starting pipeline only...${NC}"
        poetry run python project_manager.py start pipeline
        ;;
    *)
        echo -e "${RED}❌ Unknown command: $COMMAND${NC}"
        echo "Run '$0' without arguments to see available commands."
        exit 1
        ;;
esac
