#!/usr/bin/env python3
"""
Crypto Sentiment Engine - Project Manager

A comprehensive orchestration script that manages the entire project lifecycle:
- Environment validation
- Dependency management  
- Service management (start/stop/status)
- Health monitoring
- Bootstrap operations
- Recovery procedures

Usage:
    python project_manager.py status
    python project_manager.py start [service]
    python project_manager.py stop [service]
    python project_manager.py restart [service]
    python project_manager.py bootstrap
    python project_manager.py health-check
    python project_manager.py logs [service]
"""

import os
import sys
import json
import time
import signal
import subprocess
import threading
import logging
from datetime import datetime
from pathlib import Path
from typing import Dict, List, Optional, Tuple
import psutil
import docker
from clickhouse_driver import Client
import redis

# Configure logging
logging.basicConfig(
    level=logging.INFO,
    format='%(asctime)s - %(name)s - %(levelname)s - %(message)s'
)
logger = logging.getLogger(__name__)

class Colors:
    """ANSI color codes for terminal output."""
    RED = '\033[91m'
    GREEN = '\033[92m'
    YELLOW = '\033[93m'
    BLUE = '\033[94m'
    MAGENTA = '\033[95m'
    CYAN = '\033[96m'
    WHITE = '\033[97m'
    BOLD = '\033[1m'
    END = '\033[0m'

class ProjectManager:
    """Main project orchestration class."""
    
    def __init__(self):
        self.project_root = Path(__file__).parent
        self.services = {
            'clickhouse': {
                'type': 'docker',
                'container': 'clickhouse',
                'health_check': self._check_clickhouse_health,
                'start_cmd': 'docker start clickhouse',
                'stop_cmd': 'docker stop clickhouse',
                'required': True
            },
            'redis': {
                'type': 'docker', 
                'container': 'redis',
                'health_check': self._check_redis_health,
                'start_cmd': 'docker start redis',
                'stop_cmd': 'docker stop redis', 
                'required': True
            },
            'pipeline': {
                'type': 'python',
                'script': 'orchestrator.py',
                'health_check': self._check_pipeline_health,
                'start_cmd': 'poetry run python orchestrator.py smart',
                'stop_cmd': None,  # Will use PID management
                'required': False,
                'pid_file': '.pipeline.pid'
            },
            'dashboard': {
                'type': 'streamlit',
                'script': 'web/dashboard.py', 
                'health_check': self._check_dashboard_health,
                'start_cmd': 'poetry run streamlit run web/dashboard.py --server.port 8501 --server.address 0.0.0.0',
                'stop_cmd': None,  # Will use PID management
                'required': False,
                'pid_file': '.dashboard.pid',
                'port': 8501
            }
        }
        self.required_files = [
            '.env',
            'pyproject.toml', 
            'main.py',
            'orchestrator.py',
            'web/dashboard.py',
            'price_sources_config.json'
        ]
        self.required_dirs = [
            'data_collectors',
            'main_pipeline',
            'nlp_tools',
            'prediction'
        ]
        
    def print_banner(self):
        """Print project banner."""
        print(f"""
{Colors.CYAN}{Colors.BOLD}
╔══════════════════════════════════════════════════════════════╗
║                 CRYPTO SENTIMENT ENGINE                      ║
║                    Project Manager                           ║
╚══════════════════════════════════════════════════════════════╝
{Colors.END}""")

    def validate_environment(self) -> Tuple[bool, List[str]]:
        """Validate project environment and dependencies."""
        issues = []
        
        print(f"{Colors.YELLOW}🔍 Validating Environment...{Colors.END}")
        
        # Check Python version
        if sys.version_info < (3, 9):
            issues.append(f"Python 3.9+ required, found {sys.version}")
            
        # Check Poetry
        try:
            result = subprocess.run(['poetry', '--version'], capture_output=True, text=True)
            if result.returncode != 0:
                issues.append("Poetry not installed or not in PATH")
            else:
                print(f"  ✅ Poetry: {result.stdout.strip()}")
        except FileNotFoundError:
            issues.append("Poetry not found - install with: pip install poetry")
            
        # Check Docker
        try:
            docker_client = docker.from_env()
            docker_client.ping()
            print(f"  ✅ Docker: Connected")
        except Exception as e:
            issues.append(f"Docker not available: {e}")
            
        # Check required files
        for file_path in self.required_files:
            if not (self.project_root / file_path).exists():
                issues.append(f"Missing required file: {file_path}")
            else:
                print(f"  ✅ File: {file_path}")
                
        # Check required directories
        for dir_path in self.required_dirs:
            if not (self.project_root / dir_path).is_dir():
                issues.append(f"Missing required directory: {dir_path}")
            else:
                print(f"  ✅ Directory: {dir_path}")
                
        # Check environment variables
        env_vars = ['CH_USER', 'X_BEARER_TOKEN', 'REDDIT_CLIENT_ID', 'REDDIT_CLIENT_SECRET']
        missing_vars = []
        
        if (self.project_root / '.env').exists():
            # Load .env file
            with open(self.project_root / '.env') as f:
                for line in f:
                    if '=' in line and not line.startswith('#'):
                        key, value = line.strip().split('=', 1)
                        os.environ[key] = value
                        
        for var in env_vars:
            if not os.getenv(var):
                missing_vars.append(var)
                
        if missing_vars:
            issues.append(f"Missing environment variables: {', '.join(missing_vars)}")
        else:
            print(f"  ✅ Environment variables: All required vars present")
            
        # Check Poetry dependencies
        try:
            result = subprocess.run(['poetry', 'check'], capture_output=True, text=True, cwd=self.project_root)
            if result.returncode != 0:
                issues.append(f"Poetry dependencies issue: {result.stderr}")
            else:
                print(f"  ✅ Poetry dependencies: Valid")
        except Exception as e:
            issues.append(f"Could not check Poetry dependencies: {e}")
            
        return len(issues) == 0, issues
    
    def _check_clickhouse_health(self) -> bool:
        """Check ClickHouse health."""
        try:
            client = Client(
                host=os.getenv('CLICKHOUSE_HOST', 'localhost'),
                port=int(os.getenv('CLICKHOUSE_PORT', 9000)),
                database=os.getenv('CLICKHOUSE_DATABASE', 'crypto101'),
                user=os.getenv('CH_USER', 'click'),
                password=os.getenv('CH_PASSWORD', 'house')
            )
            client.execute('SELECT 1')
            client.disconnect()
            return True
        except Exception:
            return False
            
    def _check_redis_health(self) -> bool:
        """Check Redis health."""
        try:
            r = redis.Redis(
                host=os.getenv('REDIS_HOST', 'localhost'),
                port=int(os.getenv('REDIS_PORT', 6379)),
                db=int(os.getenv('REDIS_DB', 0))
            )
            r.ping()
            r.close()
            return True
        except Exception:
            return False
            
    def _check_pipeline_health(self) -> bool:
        """Check pipeline health."""
        pid_file = self.project_root / self.services['pipeline']['pid_file']
        if not pid_file.exists():
            return False
            
        try:
            with open(pid_file) as f:
                pid = int(f.read().strip())
            return psutil.pid_exists(pid)
        except Exception:
            return False
            
    def _check_dashboard_health(self) -> bool:
        """Check dashboard health."""
        pid_file = self.project_root / self.services['dashboard']['pid_file']
        if not pid_file.exists():
            return False
            
        try:
            with open(pid_file) as f:
                pid = int(f.read().strip())
            if not psutil.pid_exists(pid):
                return False
                
            # Also check if port is listening
            import socket
            sock = socket.socket(socket.AF_INET, socket.SOCK_STREAM)
            result = sock.connect_ex(('localhost', 8501))
            sock.close()
            return result == 0
        except Exception:
            return False
    
    def get_service_status(self) -> Dict:
        """Get status of all services."""
        status = {}
        
        for service_name, config in self.services.items():
            try:
                is_healthy = config['health_check']()
                status[service_name] = {
                    'status': 'running' if is_healthy else 'stopped',
                    'healthy': is_healthy,
                    'required': config['required'],
                    'type': config['type']
                }
                
                # Add additional info for different service types
                if config['type'] == 'docker':
                    try:
                        docker_client = docker.from_env()
                        container = docker_client.containers.get(config['container'])
                        status[service_name]['container_status'] = container.status
                    except Exception:
                        status[service_name]['container_status'] = 'not_found'
                        
                elif config['type'] in ['python', 'streamlit']:
                    pid_file = self.project_root / config.get('pid_file', f'.{service_name}.pid')
                    if pid_file.exists():
                        try:
                            with open(pid_file) as f:
                                pid = int(f.read().strip())
                            status[service_name]['pid'] = pid
                            if psutil.pid_exists(pid):
                                proc = psutil.Process(pid)
                                status[service_name]['memory_mb'] = proc.memory_info().rss / 1024 / 1024
                                status[service_name]['cpu_percent'] = proc.cpu_percent()
                        except Exception:
                            status[service_name]['pid'] = None
                            
            except Exception as e:
                status[service_name] = {
                    'status': 'error',
                    'healthy': False,
                    'error': str(e),
                    'required': config['required'],
                    'type': config['type']
                }
                
        return status
    
    def print_status(self):
        """Print formatted status of all services."""
        print(f"\n{Colors.BOLD}📊 SERVICE STATUS{Colors.END}")
        print("=" * 60)
        
        status = self.get_service_status()
        
        for service_name, info in status.items():
            # Status icon and color
            if info['status'] == 'running' and info['healthy']:
                icon = "🟢"
                color = Colors.GREEN
            elif info['status'] == 'running':
                icon = "🟡" 
                color = Colors.YELLOW
            elif info['status'] == 'stopped':
                icon = "🔴"
                color = Colors.RED
            else:
                icon = "❌"
                color = Colors.RED
                
            required_text = " (REQUIRED)" if info['required'] else ""
            
            print(f"{icon} {color}{service_name.upper()}{Colors.END}{required_text}")
            print(f"   Status: {info['status']}")
            print(f"   Type: {info['type']}")
            
            if 'container_status' in info:
                print(f"   Container: {info['container_status']}")
            if 'pid' in info and info['pid']:
                print(f"   PID: {info['pid']}")
            if 'memory_mb' in info:
                print(f"   Memory: {info['memory_mb']:.1f} MB")
            if 'cpu_percent' in info:
                print(f"   CPU: {info['cpu_percent']:.1f}%")
            if 'error' in info:
                print(f"   Error: {info['error']}")
                
            print()
    
    def start_service(self, service_name: str) -> bool:
        """Start a specific service."""
        if service_name not in self.services:
            print(f"{Colors.RED}❌ Unknown service: {service_name}{Colors.END}")
            return False
            
        config = self.services[service_name]
        print(f"{Colors.BLUE}🚀 Starting {service_name}...{Colors.END}")
        
        try:
            if config['type'] == 'docker':
                result = subprocess.run(config['start_cmd'].split(), capture_output=True, text=True)
                if result.returncode == 0:
                    print(f"  ✅ Docker container started")
                    # Wait a moment for container to initialize
                    time.sleep(2)
                    return config['health_check']()
                else:
                    print(f"  ❌ Failed to start: {result.stderr}")
                    return False
                    
            elif config['type'] in ['python', 'streamlit']:
                # Start as background process
                process = subprocess.Popen(
                    config['start_cmd'].split(),
                    cwd=self.project_root,
                    stdout=subprocess.DEVNULL,
                    stderr=subprocess.DEVNULL,
                    preexec_fn=os.setsid  # Create new process group
                )
                
                # Save PID
                pid_file = self.project_root / config['pid_file']
                with open(pid_file, 'w') as f:
                    f.write(str(process.pid))
                    
                print(f"  ✅ Started with PID: {process.pid}")
                
                # Wait a moment for service to initialize
                time.sleep(3)
                return config['health_check']()
                
        except Exception as e:
            print(f"  ❌ Error starting {service_name}: {e}")
            return False
    
    def stop_service(self, service_name: str) -> bool:
        """Stop a specific service."""
        if service_name not in self.services:
            print(f"{Colors.RED}❌ Unknown service: {service_name}{Colors.END}")
            return False
            
        config = self.services[service_name]
        print(f"{Colors.YELLOW}🛑 Stopping {service_name}...{Colors.END}")
        
        try:
            if config['type'] == 'docker':
                result = subprocess.run(config['stop_cmd'].split(), capture_output=True, text=True)
                if result.returncode == 0:
                    print(f"  ✅ Docker container stopped")
                    return True
                else:
                    print(f"  ❌ Failed to stop: {result.stderr}")
                    return False
                    
            elif config['type'] in ['python', 'streamlit']:
                pid_file = self.project_root / config['pid_file']
                if not pid_file.exists():
                    print(f"  ⚠️  PID file not found, service may not be running")
                    return True
                    
                try:
                    with open(pid_file) as f:
                        pid = int(f.read().strip())
                        
                    if psutil.pid_exists(pid):
                        # Try graceful shutdown first
                        os.kill(pid, signal.SIGTERM)
                        time.sleep(2)
                        
                        # Force kill if still running
                        if psutil.pid_exists(pid):
                            os.kill(pid, signal.SIGKILL)
                            
                    # Remove PID file
                    pid_file.unlink()
                    print(f"  ✅ Process stopped (PID: {pid})")
                    return True
                    
                except Exception as e:
                    print(f"  ❌ Error stopping process: {e}")
                    # Try to remove PID file anyway
                    if pid_file.exists():
                        pid_file.unlink()
                    return False
                    
        except Exception as e:
            print(f"  ❌ Error stopping {service_name}: {e}")
            return False
    
    def bootstrap(self) -> bool:
        """Bootstrap the project - ensure everything is ready to run."""
        print(f"{Colors.MAGENTA}🔧 BOOTSTRAPPING PROJECT{Colors.END}")
        print("=" * 60)
        
        # 1. Validate environment
        is_valid, issues = self.validate_environment()
        if not is_valid:
            print(f"\n{Colors.RED}❌ Environment validation failed:{Colors.END}")
            for issue in issues:
                print(f"  - {issue}")
            return False
            
        # 2. Install dependencies
        print(f"\n{Colors.BLUE}📦 Installing dependencies...{Colors.END}")
        try:
            result = subprocess.run(['poetry', 'install'], capture_output=True, text=True, cwd=self.project_root)
            if result.returncode != 0:
                print(f"  ❌ Poetry install failed: {result.stderr}")
                return False
            print(f"  ✅ Dependencies installed")
        except Exception as e:
            print(f"  ❌ Error installing dependencies: {e}")
            return False
            
        # 3. Start required services
        print(f"\n{Colors.BLUE}🚀 Starting required services...{Colors.END}")
        for service_name, config in self.services.items():
            if config['required']:
                if not self.start_service(service_name):
                    print(f"  ❌ Failed to start required service: {service_name}")
                    return False
                    
        # 4. Generate initial data if needed
        print(f"\n{Colors.BLUE}📊 Generating initial data...{Colors.END}")
        if not (self.project_root / 'investment_signals.csv').exists():
            try:
                result = subprocess.run(
                    ['poetry', 'run', 'python', 'generate_temp_signals.py'],
                    capture_output=True, text=True, cwd=self.project_root
                )
                if result.returncode == 0:
                    print(f"  ✅ Initial investment signals generated")
                else:
                    print(f"  ⚠️  Could not generate initial signals: {result.stderr}")
            except Exception as e:
                print(f"  ⚠️  Error generating initial signals: {e}")
        else:
            print(f"  ✅ Investment signals already exist")
            
        print(f"\n{Colors.GREEN}🎉 BOOTSTRAP COMPLETE!{Colors.END}")
        return True
    
    def health_check(self):
        """Perform comprehensive health check."""
        print(f"{Colors.MAGENTA}🏥 HEALTH CHECK{Colors.END}")
        print("=" * 60)
        
        # Environment check
        is_valid, issues = self.validate_environment()
        if is_valid:
            print(f"{Colors.GREEN}✅ Environment: HEALTHY{Colors.END}")
        else:
            print(f"{Colors.RED}❌ Environment: ISSUES FOUND{Colors.END}")
            for issue in issues:
                print(f"  - {issue}")
                
        # Service status
        print(f"\n{Colors.BLUE}📊 Service Health:{Colors.END}")
        status = self.get_service_status()
        
        all_required_healthy = True
        for service_name, info in status.items():
            if info['required'] and not info['healthy']:
                all_required_healthy = False
                
            health_icon = "✅" if info['healthy'] else "❌"
            print(f"  {health_icon} {service_name}: {'HEALTHY' if info['healthy'] else 'UNHEALTHY'}")
            
        # Overall status
        print(f"\n{Colors.BOLD}🎯 OVERALL STATUS:{Colors.END}")
        if is_valid and all_required_healthy:
            print(f"{Colors.GREEN}✅ SYSTEM READY{Colors.END}")
        else:
            print(f"{Colors.RED}❌ SYSTEM NOT READY{Colors.END}")
            
    def show_logs(self, service_name: str = None):
        """Show logs for a service."""
        if service_name and service_name not in self.services:
            print(f"{Colors.RED}❌ Unknown service: {service_name}{Colors.END}")
            return
            
        if not service_name:
            print(f"{Colors.BLUE}📋 Available services for logs:{Colors.END}")
            for name in self.services.keys():
                print(f"  - {name}")
            return
            
        config = self.services[service_name]
        print(f"{Colors.BLUE}📋 Logs for {service_name}:{Colors.END}")
        
        if config['type'] == 'docker':
            try:
                result = subprocess.run(['docker', 'logs', '--tail', '50', config['container']], 
                                     capture_output=True, text=True)
                print(result.stdout)
                if result.stderr:
                    print(f"{Colors.RED}{result.stderr}{Colors.END}")
            except Exception as e:
                print(f"❌ Error getting logs: {e}")
        else:
            print("📝 Python/Streamlit services log to console when started")
            print("   Use 'python project_manager.py start <service>' to see live output")

def main():
    """Main CLI interface."""
    if len(sys.argv) < 2:
        print(f"""
{Colors.BOLD}Crypto Sentiment Engine - Project Manager{Colors.END}

Usage:
    python project_manager.py <command> [options]

Commands:
    status              Show status of all services
    start [service]     Start all services or specific service
    stop [service]      Stop all services or specific service  
    restart [service]   Restart all services or specific service
    bootstrap          Bootstrap project (setup + start required services)
    health-check       Perform comprehensive health check
    logs [service]     Show logs for service
    
Services: clickhouse, redis, pipeline, dashboard
        """)
        return
        
    manager = ProjectManager()
    command = sys.argv[1].lower()
    
    if command == 'status':
        manager.print_banner()
        manager.print_status()
        
    elif command == 'start':
        manager.print_banner()
        if len(sys.argv) > 2:
            service = sys.argv[2]
            manager.start_service(service)
        else:
            # Start all services
            for service_name in manager.services.keys():
                manager.start_service(service_name)
                
    elif command == 'stop':
        manager.print_banner()
        if len(sys.argv) > 2:
            service = sys.argv[2]
            manager.stop_service(service)
        else:
            # Stop all services
            for service_name in reversed(list(manager.services.keys())):
                manager.stop_service(service_name)
                
    elif command == 'restart':
        manager.print_banner()
        if len(sys.argv) > 2:
            service = sys.argv[2]
            manager.stop_service(service)
            time.sleep(1)
            manager.start_service(service)
        else:
            # Restart all services
            for service_name in reversed(list(manager.services.keys())):
                manager.stop_service(service_name)
            time.sleep(2)
            for service_name in manager.services.keys():
                manager.start_service(service_name)
                
    elif command == 'bootstrap':
        manager.print_banner()
        success = manager.bootstrap()
        sys.exit(0 if success else 1)
        
    elif command == 'health-check':
        manager.print_banner()
        manager.health_check()
        
    elif command == 'logs':
        service = sys.argv[2] if len(sys.argv) > 2 else None
        manager.show_logs(service)
        
    else:
        print(f"{Colors.RED}❌ Unknown command: {command}{Colors.END}")
        sys.exit(1)

if __name__ == '__main__':
    main()
