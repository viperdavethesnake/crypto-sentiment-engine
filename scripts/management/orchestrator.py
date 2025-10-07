#!/usr/bin/env python3
"""
Crypto Sentiment Engine - Intelligent Orchestrator

A comprehensive orchestrator that handles environment checks, dependency validation,
infrastructure monitoring, and intelligent pipeline execution.
"""

import os
import sys
import time
import json
import yaml
import logging
import argparse
import subprocess
import signal
from datetime import datetime, timedelta
from pathlib import Path
from typing import Dict, List, Optional, Tuple
import threading
from dataclasses import dataclass

# Try to import optional dependencies
try:
    import docker
    DOCKER_AVAILABLE = True
except ImportError:
    DOCKER_AVAILABLE = False

try:
    from clickhouse_driver import Client
    import redis
    DB_CLIENTS_AVAILABLE = True
except ImportError:
    DB_CLIENTS_AVAILABLE = False

@dataclass
class OrchestrationConfig:
    """Configuration for the orchestrator."""
    mode: str = "smart"  # smart, once, continuous
    interval: str = "6h"  # 1h, 6h, 12h, 1d
    max_retries: int = 3
    retry_delay: int = 300  # 5 minutes
    log_level: str = "INFO"
    check_containers: bool = True
    auto_fix: bool = True
    data_threshold: int = 1000
    prediction_days: int = 7

class CryptoSentimentOrchestrator:
    """Intelligent orchestrator for the crypto sentiment engine."""
    
    def __init__(self, config: OrchestrationConfig):
        self.config = config
        self.project_root = Path(__file__).parent
        self.running = True
        self.setup_logging()
        self.setup_signal_handlers()
        
    def setup_logging(self):
        """Setup structured logging."""
        log_level = getattr(logging, self.config.log_level.upper())
        
        # Create logs directory
        (self.project_root / "logs").mkdir(exist_ok=True)
        
        # Setup logging format
        formatter = logging.Formatter(
            '%(asctime)s - %(name)s - %(levelname)s - %(message)s'
        )
        
        # File handler
        file_handler = logging.FileHandler(self.project_root / "logs" / "orchestrator.log")
        file_handler.setFormatter(formatter)
        
        # Console handler
        console_handler = logging.StreamHandler()
        console_handler.setFormatter(formatter)
        
        # Setup logger
        self.logger = logging.getLogger("orchestrator")
        self.logger.setLevel(log_level)
        self.logger.addHandler(file_handler)
        self.logger.addHandler(console_handler)
        
    def setup_signal_handlers(self):
        """Setup graceful shutdown handlers."""
        signal.signal(signal.SIGINT, self._signal_handler)
        signal.signal(signal.SIGTERM, self._signal_handler)
        
    def _signal_handler(self, signum, frame):
        """Handle shutdown signals gracefully."""
        self.logger.info(f"Received signal {signum}, shutting down gracefully...")
        self.running = False
        
    def log_banner(self, title: str):
        """Log a formatted banner."""
        self.logger.info("=" * 80)
        self.logger.info(f"🚀 {title}")
        self.logger.info("=" * 80)
        
    def check_python_environment(self) -> bool:
        """Check Python version and environment."""
        self.logger.info("🐍 Checking Python environment...")
        
        # Check Python version
        if sys.version_info < (3, 12):
            self.logger.error(f"Python 3.12+ required, found {sys.version}")
            return False
        self.logger.info(f"✅ Python {sys.version.split()[0]}")
        
        # Check if we're in the right directory
        if not (self.project_root / "pyproject.toml").exists():
            self.logger.error("pyproject.toml not found - are we in the right directory?")
            return False
        self.logger.info("✅ Project directory confirmed")
        
        # Check Poetry
        try:
            result = subprocess.run(["poetry", "--version"], capture_output=True, text=True)
            if result.returncode == 0:
                self.logger.info(f"✅ {result.stdout.strip()}")
            else:
                self.logger.error("Poetry not found or not working")
                return False
        except FileNotFoundError:
            self.logger.error("Poetry not installed")
            return False
            
        return True
        
    def check_dependencies(self) -> bool:
        """Check if all dependencies are installed."""
        self.logger.info("📦 Checking dependencies...")
        
        try:
            # Check if virtual environment is active and has packages
            result = subprocess.run(
                ["poetry", "run", "python", "-c", "import pandas, torch, transformers; print('Dependencies OK')"],
                capture_output=True, text=True, cwd=self.project_root
            )
            
            if result.returncode == 0:
                self.logger.info("✅ All dependencies available")
                return True
            else:
                self.logger.warning("❌ Dependencies missing or incomplete")
                if self.config.auto_fix:
                    return self.install_dependencies()
                return False
                
        except Exception as e:
            self.logger.error(f"Error checking dependencies: {e}")
            return False
            
    def install_dependencies(self) -> bool:
        """Install missing dependencies."""
        self.logger.info("📦 Installing dependencies...")
        
        try:
            result = subprocess.run(
                ["poetry", "install"], 
                capture_output=True, text=True, cwd=self.project_root
            )
            
            if result.returncode == 0:
                self.logger.info("✅ Dependencies installed successfully")
                return True
            else:
                self.logger.error(f"Failed to install dependencies: {result.stderr}")
                return False
                
        except Exception as e:
            self.logger.error(f"Error installing dependencies: {e}")
            return False
            
    def check_environment_file(self) -> bool:
        """Check if .env file exists and has required variables."""
        self.logger.info("🔧 Checking environment configuration...")
        
        env_file = self.project_root / ".env"
        if not env_file.exists():
            self.logger.error("❌ .env file not found")
            return False
            
        # Load and check required variables
        required_vars = ["CH_USER", "X_BEARER_TOKEN", "REDDIT_CLIENT_ID", "REDDIT_CLIENT_SECRET"]
        missing_vars = []
        
        try:
            with open(env_file) as f:
                env_content = f.read()
                for var in required_vars:
                    if f"{var}=" not in env_content:
                        missing_vars.append(var)
                        
            if missing_vars:
                self.logger.error(f"❌ Missing environment variables: {', '.join(missing_vars)}")
                return False
            else:
                self.logger.info("✅ Environment variables configured")
                return True
                
        except Exception as e:
            self.logger.error(f"Error reading .env file: {e}")
            return False
            
    def check_infrastructure(self) -> bool:
        """Check database connections and Docker containers."""
        self.logger.info("🏗️ Checking infrastructure...")
        
        if not DB_CLIENTS_AVAILABLE:
            self.logger.warning("⚠️ Database clients not available, skipping connection tests")
            return True
            
        # Check ClickHouse
        try:
            client = Client(
                host=os.getenv('CLICKHOUSE_HOST', 'localhost'), 
                port=int(os.getenv('CLICKHOUSE_PORT', 9000)), 
                database=os.getenv('CLICKHOUSE_DATABASE', 'crypto101'), 
                user=os.getenv('CH_USER', 'click'), 
                password=os.getenv('CH_PASSWORD', 'house')
            )
            client.execute("SELECT 1")
            client.disconnect()
            self.logger.info("✅ ClickHouse connection OK")
        except Exception as e:
            self.logger.error(f"❌ ClickHouse connection failed: {e}")
            if not self.config.auto_fix:
                return False
                
        # Check Redis
        try:
            r = redis.Redis(host='localhost', port=6379, db=0)
            r.ping()
            self.logger.info("✅ Redis connection OK")
        except Exception as e:
            self.logger.error(f"❌ Redis connection failed: {e}")
            if not self.config.auto_fix:
                return False
                
        # Check Docker containers if available
        if DOCKER_AVAILABLE and self.config.check_containers:
            return self.check_docker_containers()
            
        return True
        
    def check_docker_containers(self) -> bool:
        """Check Docker container health."""
        self.logger.info("🐳 Checking Docker containers...")
        
        try:
            client = docker.from_env()
            required_containers = ['clickhouse', 'redis']
            
            for container_name in required_containers:
                try:
                    container = client.containers.get(container_name)
                    if container.status == 'running':
                        # Check health if available
                        if hasattr(container.attrs['State'], 'Health'):
                            health = container.attrs['State']['Health']['Status']
                            if health == 'healthy':
                                self.logger.info(f"✅ {container_name}: running and healthy")
                            else:
                                self.logger.warning(f"⚠️ {container_name}: running but {health}")
                        else:
                            self.logger.info(f"✅ {container_name}: running")
                    else:
                        self.logger.error(f"❌ {container_name}: {container.status}")
                        if self.config.auto_fix:
                            self.logger.info(f"🔧 Attempting to start {container_name}...")
                            container.start()
                            
                except docker.errors.NotFound:
                    self.logger.error(f"❌ {container_name}: container not found")
                    
        except Exception as e:
            self.logger.warning(f"⚠️ Docker check failed: {e}")
            
        return True
        
    def get_data_status(self) -> Dict:
        """Get current data status from database."""
        if not DB_CLIENTS_AVAILABLE:
            return {"records": 0, "ready_for_predictions": False}
            
        try:
            client = Client(
                host=os.getenv('CLICKHOUSE_HOST', 'localhost'), 
                port=int(os.getenv('CLICKHOUSE_PORT', 9000)), 
                database=os.getenv('CLICKHOUSE_DATABASE', 'crypto101'), 
                user=os.getenv('CH_USER', 'click'), 
                password=os.getenv('CH_PASSWORD', 'house')
            )
            
            # Get total records
            total_records = client.execute("SELECT COUNT(*) FROM sentiment_data")[0][0]
            
            # Get recent records (last 24 hours)
            recent_records = client.execute(
                "SELECT COUNT(*) FROM sentiment_data WHERE timestamp >= now() - INTERVAL 1 DAY"
            )[0][0]
            
            # Get oldest record date
            oldest_date = None
            if total_records > 0:
                oldest_result = client.execute("SELECT MIN(timestamp) FROM sentiment_data")
                if oldest_result and oldest_result[0][0]:
                    oldest_date = oldest_result[0][0]
                    
            client.disconnect()
            
            # Calculate days of data
            days_of_data = 0
            if oldest_date:
                days_of_data = (datetime.now() - oldest_date).days
                
            ready_for_predictions = total_records >= self.config.data_threshold and days_of_data >= self.config.prediction_days
            
            return {
                "records": total_records,
                "recent_records": recent_records,
                "days_of_data": days_of_data,
                "ready_for_predictions": ready_for_predictions,
                "oldest_date": oldest_date
            }
            
        except Exception as e:
            self.logger.error(f"Error getting data status: {e}")
            return {"records": 0, "ready_for_predictions": False}
            
    def determine_smart_interval(self, data_status: Dict) -> int:
        """Determine optimal interval based on data status."""
        records = data_status.get("records", 0)
        days = data_status.get("days_of_data", 0)
        
        if records < 500:
            # Building initial data - run frequently
            return 1 * 3600  # 1 hour
        elif records < self.config.data_threshold:
            # Building towards prediction threshold
            return 3 * 3600  # 3 hours
        elif days < self.config.prediction_days:
            # Building historical data
            return 6 * 3600  # 6 hours
        else:
            # Maintenance mode
            return 12 * 3600  # 12 hours
            
    def parse_interval(self, interval_str: str) -> int:
        """Parse interval string to seconds."""
        if interval_str.endswith('h'):
            return int(interval_str[:-1]) * 3600
        elif interval_str.endswith('m'):
            return int(interval_str[:-1]) * 60
        elif interval_str.endswith('d'):
            return int(interval_str[:-1]) * 86400
        else:
            return int(interval_str) * 3600  # Default to hours
            
    def run_pipeline(self) -> bool:
        """Execute the pipeline."""
        self.logger.info("🚀 Starting pipeline execution...")
        
        try:
            # Run the pipeline script
            result = subprocess.run(
                ["./run_pipeline.sh"],
                cwd=self.project_root,
                capture_output=True,
                text=True
            )
            
            if result.returncode == 0:
                self.logger.info("✅ Pipeline completed successfully")
                # Log some key metrics from output
                if "Inserted" in result.stdout:
                    for line in result.stdout.split('\n'):
                        if "Inserted" in line and "records" in line:
                            self.logger.info(f"📊 {line.strip()}")
                return True
            else:
                self.logger.error(f"❌ Pipeline failed with exit code {result.returncode}")
                if result.stderr:
                    self.logger.error(f"Error output: {result.stderr}")
                return False
                
        except Exception as e:
            self.logger.error(f"Error running pipeline: {e}")
            return False
            
    def run_with_retries(self) -> bool:
        """Run pipeline with retry logic."""
        for attempt in range(1, self.config.max_retries + 1):
            self.logger.info(f"🎯 Pipeline attempt {attempt}/{self.config.max_retries}")
            
            if self.run_pipeline():
                return True
                
            if attempt < self.config.max_retries:
                self.logger.warning(f"⏳ Retrying in {self.config.retry_delay} seconds...")
                time.sleep(self.config.retry_delay)
            else:
                self.logger.error("❌ All retry attempts failed")
                
        return False
        
    def run_once(self) -> bool:
        """Run the pipeline once with full checks."""
        self.log_banner("SINGLE PIPELINE EXECUTION")
        
        # Pre-flight checks
        if not self.preflight_checks():
            return False
            
        # Get data status
        data_status = self.get_data_status()
        self.logger.info(f"📊 Current data: {data_status['records']} records")
        
        # Run pipeline
        success = self.run_with_retries()
        
        if success:
            # Post-run status
            new_data_status = self.get_data_status()
            added_records = new_data_status['records'] - data_status['records']
            self.logger.info(f"📈 Added {added_records} new records")
            
            if new_data_status['ready_for_predictions']:
                self.logger.info("🎯 System ready for predictions!")
            else:
                needed_records = self.config.data_threshold - new_data_status['records']
                needed_days = self.config.prediction_days - new_data_status.get('days_of_data', 0)
                if needed_records > 0:
                    self.logger.info(f"📊 Need {needed_records} more records for predictions")
                if needed_days > 0:
                    self.logger.info(f"📅 Need {needed_days} more days of data for predictions")
                    
        return success
        
    def run_continuous(self):
        """Run the pipeline continuously with smart intervals."""
        self.log_banner("CONTINUOUS PIPELINE EXECUTION")
        
        # Initial checks
        if not self.preflight_checks():
            return False
            
        self.logger.info("🔄 Starting continuous mode...")
        
        while self.running:
            try:
                # Get current data status
                data_status = self.get_data_status()
                
                # Determine interval
                if self.config.mode == "smart":
                    interval_seconds = self.determine_smart_interval(data_status)
                    interval_hours = interval_seconds / 3600
                    self.logger.info(f"🧠 Smart interval: {interval_hours}h based on data status")
                else:
                    interval_seconds = self.parse_interval(self.config.interval)
                    
                # Run pipeline
                self.logger.info(f"📊 Current status: {data_status['records']} records, {data_status.get('days_of_data', 0)} days")
                success = self.run_with_retries()
                
                if not success:
                    self.logger.error("Pipeline failed, but continuing...")
                    
                # Wait for next run
                if self.running:
                    self.logger.info(f"⏰ Next run in {interval_seconds/3600:.1f} hours")
                    
                    # Sleep with periodic checks for shutdown
                    sleep_remaining = interval_seconds
                    while sleep_remaining > 0 and self.running:
                        sleep_time = min(60, sleep_remaining)  # Check every minute
                        time.sleep(sleep_time)
                        sleep_remaining -= sleep_time
                        
            except KeyboardInterrupt:
                self.logger.info("🛑 Received interrupt signal")
                break
            except Exception as e:
                self.logger.error(f"Unexpected error in continuous mode: {e}")
                time.sleep(300)  # Wait 5 minutes before retrying
                
        self.logger.info("🏁 Continuous mode stopped")
        
    def preflight_checks(self) -> bool:
        """Run all preflight checks."""
        self.log_banner("PRE-FLIGHT CHECKS")
        
        checks = [
            ("Python Environment", self.check_python_environment),
            ("Dependencies", self.check_dependencies),
            ("Environment File", self.check_environment_file),
            ("Infrastructure", self.check_infrastructure),
        ]
        
        all_passed = True
        for check_name, check_func in checks:
            try:
                if not check_func():
                    all_passed = False
                    self.logger.error(f"❌ {check_name} check failed")
                else:
                    self.logger.info(f"✅ {check_name} check passed")
            except Exception as e:
                self.logger.error(f"❌ {check_name} check error: {e}")
                all_passed = False
                
        if all_passed:
            self.logger.info("🎯 All preflight checks passed!")
        else:
            self.logger.error("❌ Some preflight checks failed")
            
        return all_passed
        
    def run(self):
        """Main orchestrator entry point."""
        self.log_banner("CRYPTO SENTIMENT ENGINE ORCHESTRATOR")
        self.logger.info(f"🎛️ Mode: {self.config.mode}")
        self.logger.info(f"⏰ Interval: {self.config.interval}")
        self.logger.info(f"🔧 Auto-fix: {self.config.auto_fix}")
        
        if self.config.mode == "once":
            return self.run_once()
        elif self.config.mode in ["continuous", "smart"]:
            self.run_continuous()
            return True
        else:
            self.logger.error(f"Unknown mode: {self.config.mode}")
            return False

def parse_args():
    """Parse command line arguments."""
    parser = argparse.ArgumentParser(description="Crypto Sentiment Engine Orchestrator")
    
    parser.add_argument("--mode", choices=["smart", "once", "continuous"], default="smart",
                       help="Execution mode (default: smart)")
    parser.add_argument("--interval", default="6h",
                       help="Interval for continuous mode (e.g., 1h, 6h, 12h, 1d)")
    parser.add_argument("--check-only", action="store_true",
                       help="Run preflight checks only")
    parser.add_argument("--log-level", choices=["DEBUG", "INFO", "WARNING", "ERROR"], default="INFO",
                       help="Logging level")
    parser.add_argument("--no-auto-fix", action="store_true",
                       help="Disable automatic fixes")
    parser.add_argument("--max-retries", type=int, default=3,
                       help="Maximum retry attempts")
    parser.add_argument("--config", type=str,
                       help="Configuration file path")
    
    return parser.parse_args()

def load_config(args) -> OrchestrationConfig:
    """Load configuration from args and optional config file."""
    config = OrchestrationConfig()
    
    # Load from config file if provided
    if args.config and Path(args.config).exists():
        with open(args.config) as f:
            if args.config.endswith('.yaml') or args.config.endswith('.yml'):
                file_config = yaml.safe_load(f)
            else:
                file_config = json.load(f)
                
        # Update config with file values
        for key, value in file_config.items():
            if hasattr(config, key):
                setattr(config, key, value)
    
    # Override with command line args
    config.mode = args.mode
    config.interval = args.interval
    config.log_level = args.log_level
    config.auto_fix = not args.no_auto_fix
    config.max_retries = args.max_retries
    
    return config

def main():
    """Main entry point."""
    args = parse_args()
    config = load_config(args)
    
    orchestrator = CryptoSentimentOrchestrator(config)
    
    if args.check_only:
        success = orchestrator.preflight_checks()
        sys.exit(0 if success else 1)
    else:
        success = orchestrator.run()
        sys.exit(0 if success else 1)

if __name__ == "__main__":
    main()
