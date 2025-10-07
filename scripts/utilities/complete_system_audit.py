#!/usr/bin/env python3
"""
COMPLETE SYSTEM AUDIT - COMPREHENSIVE ANALYSIS

This script performs an exhaustive audit of the entire crypto sentiment engine
to identify ALL instances of mock data, hardcoded values, fake APIs, and
any other issues that could compromise data integrity.
"""

import os
import sys
import re
import json
import glob
import logging
from datetime import datetime
from typing import Dict, List, Tuple, Any
import ast
import subprocess

# Configure logging
logging.basicConfig(
    level=logging.INFO,
    format='%(asctime)s - %(levelname)s - %(message)s'
)
logger = logging.getLogger(__name__)


class SystemAuditor:
    """Comprehensive system auditor for detecting data integrity issues."""
    
    def __init__(self):
        self.issues = []
        self.warnings = []
        self.info = []
        self.file_count = 0
        
        # Patterns to detect problematic code
        self.mock_patterns = [
            r'mock|fake|dummy|test|sample',
            r'random\.|np\.random|uniform\(',
            r'1\.0|0\.0|100\.0',  # Suspicious hardcoded values
            r'localhost|127\.0\.0\.1',
            r'password.*=.*["\'][^"\']*["\']',  # Hardcoded passwords
            r'api_key.*=.*["\'][^"\']*["\']',   # Hardcoded API keys
            r'fallback|emergency|backup.*price',
            r'simulate|generate.*price',
            r'if.*fail.*return.*\d+',  # Fallback to hardcoded values
        ]
        
        self.critical_patterns = [
            r'return\s+\d+\.?\d*\s*#.*fallback',
            r'price\s*=\s*\d+\.?\d*',
            r'mock_.*=',
            r'fake_.*=',
            r'test_.*=.*\d+',
            r'#.*TODO.*remove',
            r'#.*HACK',
            r'#.*FIXME',
        ]
        
        # Files to examine
        self.python_files = []
        self.config_files = []
        self.data_files = []
    
    def scan_filesystem(self):
        """Scan the entire project for files to audit."""
        logger.info("🔍 Scanning filesystem for files to audit...")
        
        # Python files
        self.python_files = glob.glob("**/*.py", recursive=True)
        
        # Configuration files
        config_patterns = ["*.json", "*.yaml", "*.yml", "*.toml", "*.ini", "*.env*"]
        for pattern in config_patterns:
            self.config_files.extend(glob.glob(f"**/{pattern}", recursive=True))
        
        # Data files
        data_patterns = ["*.csv", "*.parquet", "*.pkl", "*.db", "*.sqlite"]
        for pattern in data_patterns:
            self.data_files.extend(glob.glob(f"**/{pattern}", recursive=True))
        
        total_files = len(self.python_files) + len(self.config_files) + len(self.data_files)
        logger.info(f"📊 Found {total_files} files to audit:")
        logger.info(f"   Python: {len(self.python_files)}")
        logger.info(f"   Config: {len(self.config_files)}")
        logger.info(f"   Data: {len(self.data_files)}")
    
    def audit_python_file(self, filepath: str) -> Dict:
        """Audit a single Python file for issues."""
        issues = []
        warnings = []
        info = []
        
        try:
            with open(filepath, 'r', encoding='utf-8') as f:
                content = f.read()
                lines = content.split('\n')
            
            # Check for mock patterns
            for i, line in enumerate(lines, 1):
                line_lower = line.lower()
                
                # Critical patterns
                for pattern in self.critical_patterns:
                    if re.search(pattern, line, re.IGNORECASE):
                        issues.append({
                            'file': filepath,
                            'line': i,
                            'content': line.strip(),
                            'issue': f'Critical pattern detected: {pattern}',
                            'severity': 'CRITICAL'
                        })
                
                # Mock patterns
                for pattern in self.mock_patterns:
                    if re.search(pattern, line_lower):
                        warnings.append({
                            'file': filepath,
                            'line': i,
                            'content': line.strip(),
                            'issue': f'Suspicious pattern: {pattern}',
                            'severity': 'WARNING'
                        })
                
                # Specific checks
                if 'binance' in line_lower and 'geo' in line_lower:
                    issues.append({
                        'file': filepath,
                        'line': i,
                        'content': line.strip(),
                        'issue': 'Binance geo-restriction handling',
                        'severity': 'HIGH'
                    })
                
                if 'coingecko' in line_lower and ('401' in line or 'unauthorized' in line_lower):
                    issues.append({
                        'file': filepath,
                        'line': i,
                        'content': line.strip(),
                        'issue': 'CoinGecko API authentication issue',
                        'severity': 'HIGH'
                    })
                
                if 'price' in line_lower and ('=' in line) and any(val in line for val in ['1.0', '0.0', '100.0']):
                    issues.append({
                        'file': filepath,
                        'line': i,
                        'content': line.strip(),
                        'issue': 'Hardcoded price value detected',
                        'severity': 'CRITICAL'
                    })
            
            # Check imports for problematic modules
            try:
                tree = ast.parse(content)
                for node in ast.walk(tree):
                    if isinstance(node, ast.Import):
                        for alias in node.names:
                            if any(word in alias.name.lower() for word in ['mock', 'fake', 'test']):
                                issues.append({
                                    'file': filepath,
                                    'line': node.lineno,
                                    'content': f'import {alias.name}',
                                    'issue': 'Importing mock/test module',
                                    'severity': 'HIGH'
                                })
            except:
                pass  # Skip AST parsing errors
            
        except Exception as e:
            warnings.append({
                'file': filepath,
                'line': 0,
                'content': '',
                'issue': f'Failed to read file: {e}',
                'severity': 'WARNING'
            })
        
        return {
            'issues': issues,
            'warnings': warnings,
            'info': info
        }
    
    def audit_config_file(self, filepath: str) -> Dict:
        """Audit configuration files."""
        issues = []
        warnings = []
        
        try:
            with open(filepath, 'r', encoding='utf-8') as f:
                content = f.read()
            
            # Check for hardcoded credentials
            if re.search(r'password.*=.*["\'][^"\']{3,}["\']', content, re.IGNORECASE):
                issues.append({
                    'file': filepath,
                    'line': 0,
                    'content': 'Contains hardcoded password',
                    'issue': 'Hardcoded credentials detected',
                    'severity': 'CRITICAL'
                })
            
            if re.search(r'api_key.*=.*["\'][^"\']{10,}["\']', content, re.IGNORECASE):
                issues.append({
                    'file': filepath,
                    'line': 0,
                    'content': 'Contains hardcoded API key',
                    'issue': 'Hardcoded API credentials detected',
                    'severity': 'CRITICAL'
                })
            
            # Check for localhost/test URLs
            if re.search(r'localhost|127\.0\.0\.1|test\.', content):
                warnings.append({
                    'file': filepath,
                    'line': 0,
                    'content': 'Contains localhost/test references',
                    'issue': 'Development/test configuration detected',
                    'severity': 'WARNING'
                })
            
        except Exception as e:
            warnings.append({
                'file': filepath,
                'line': 0,
                'content': '',
                'issue': f'Failed to read config file: {e}',
                'severity': 'WARNING'
            })
        
        return {
            'issues': issues,
            'warnings': warnings,
            'info': []
        }
    
    def check_database_integrity(self):
        """Check database for data integrity issues."""
        logger.info("🗄️  Checking database integrity...")
        
        try:
            # Check ClickHouse tables
            result = subprocess.run([
                'docker', 'exec', 'clickhouse', 'clickhouse-client',
                '--query', 'SELECT COUNT(*) FROM prediction_tracking',
                '--database', 'crypto101'
            ], capture_output=True, text=True)
            
            if result.returncode == 0:
                prediction_count = int(result.stdout.strip())
                if prediction_count > 0:
                    self.issues.append({
                        'component': 'Database',
                        'issue': f'Found {prediction_count} predictions in database after purge',
                        'severity': 'CRITICAL'
                    })
                else:
                    self.info.append({
                        'component': 'Database',
                        'info': 'Prediction tracking table is clean',
                        'severity': 'INFO'
                    })
            
            # Check sentiment data
            result = subprocess.run([
                'docker', 'exec', 'clickhouse', 'clickhouse-client',
                '--query', 'SELECT source, COUNT(*) FROM sentiment_data GROUP BY source',
                '--database', 'crypto101'
            ], capture_output=True, text=True)
            
            if result.returncode == 0:
                self.info.append({
                    'component': 'Database',
                    'info': f'Sentiment data sources: {result.stdout.strip()}',
                    'severity': 'INFO'
                })
            
        except Exception as e:
            self.warnings.append({
                'component': 'Database',
                'issue': f'Failed to check database: {e}',
                'severity': 'WARNING'
            })
    
    def check_environment_variables(self):
        """Check for hardcoded values in environment."""
        logger.info("🌍 Checking environment variables...")
        
        # Check .env file
        if os.path.exists('.env'):
            with open('.env', 'r') as f:
                content = f.read()
            
            # Check for suspicious values
            if 'password=house' in content.lower():
                self.issues.append({
                    'component': 'Environment',
                    'issue': 'Hardcoded password "house" in .env file',
                    'severity': 'HIGH'
                })
            
            if 'localhost' in content:
                self.warnings.append({
                    'component': 'Environment',
                    'issue': 'Localhost references in .env file',
                    'severity': 'WARNING'
                })
        
        # Check current environment
        suspicious_env_vars = [
            'BINANCE_API_KEY', 'BINANCE_API_SECRET',
            'COINGECKO_API_KEY', 'COINCAP_API_KEY'
        ]
        
        for var in suspicious_env_vars:
            if os.getenv(var):
                self.info.append({
                    'component': 'Environment',
                    'info': f'{var} is set in environment',
                    'severity': 'INFO'
                })
    
    def check_docker_configuration(self):
        """Check Docker setup for issues."""
        logger.info("🐳 Checking Docker configuration...")
        
        try:
            # Check if containers are running
            result = subprocess.run(['docker', 'ps'], capture_output=True, text=True)
            if 'clickhouse' not in result.stdout:
                self.warnings.append({
                    'component': 'Docker',
                    'issue': 'ClickHouse container not running',
                    'severity': 'WARNING'
                })
            
            # Check ClickHouse health
            result = subprocess.run([
                'docker', 'exec', 'clickhouse', 'clickhouse-client',
                '--query', 'SELECT 1'
            ], capture_output=True, text=True)
            
            if result.returncode != 0:
                self.issues.append({
                    'component': 'Docker',
                    'issue': 'ClickHouse is not responding',
                    'severity': 'HIGH'
                })
            
        except Exception as e:
            self.warnings.append({
                'component': 'Docker',
                'issue': f'Failed to check Docker: {e}',
                'severity': 'WARNING'
            })
    
    def check_api_connectivity(self):
        """Test API connectivity and authentication."""
        logger.info("🌐 Checking API connectivity...")
        
        try:
            import requests
            
            # Test CoinGecko
            try:
                response = requests.get('https://api.coingecko.com/api/v3/ping', timeout=5)
                if response.status_code == 200:
                    self.info.append({
                        'component': 'API',
                        'info': 'CoinGecko API is accessible',
                        'severity': 'INFO'
                    })
                else:
                    self.warnings.append({
                        'component': 'API',
                        'issue': f'CoinGecko API returned {response.status_code}',
                        'severity': 'WARNING'
                    })
            except Exception as e:
                self.warnings.append({
                    'component': 'API',
                    'issue': f'CoinGecko API test failed: {e}',
                    'severity': 'WARNING'
                })
            
            # Test Kraken
            try:
                response = requests.get('https://api.kraken.com/0/public/Time', timeout=5)
                if response.status_code == 200:
                    self.info.append({
                        'component': 'API',
                        'info': 'Kraken API is accessible',
                        'severity': 'INFO'
                    })
            except Exception as e:
                self.warnings.append({
                    'component': 'API',
                    'issue': f'Kraken API test failed: {e}',
                    'severity': 'WARNING'
                })
            
        except ImportError:
            self.warnings.append({
                'component': 'API',
                'issue': 'Requests module not available for API testing',
                'severity': 'WARNING'
            })
    
    def run_comprehensive_audit(self):
        """Run the complete audit."""
        logger.info("🚀 STARTING COMPREHENSIVE SYSTEM AUDIT")
        logger.info("=" * 60)
        
        # Scan filesystem
        self.scan_filesystem()
        
        # Audit Python files
        logger.info("🐍 Auditing Python files...")
        for filepath in self.python_files:
            result = self.audit_python_file(filepath)
            self.issues.extend(result['issues'])
            self.warnings.extend(result['warnings'])
            self.info.extend(result['info'])
            self.file_count += 1
        
        # Audit config files
        logger.info("⚙️  Auditing configuration files...")
        for filepath in self.config_files:
            result = self.audit_config_file(filepath)
            self.issues.extend(result['issues'])
            self.warnings.extend(result['warnings'])
            self.file_count += 1
        
        # Check database
        self.check_database_integrity()
        
        # Check environment
        self.check_environment_variables()
        
        # Check Docker
        self.check_docker_configuration()
        
        # Check APIs
        self.check_api_connectivity()
        
        # Generate report
        self.generate_report()
    
    def generate_report(self):
        """Generate comprehensive audit report."""
        logger.info("\n" + "=" * 60)
        logger.info("📊 COMPREHENSIVE AUDIT REPORT")
        logger.info("=" * 60)
        
        # Summary
        critical_count = len([i for i in self.issues if i.get('severity') == 'CRITICAL'])
        high_count = len([i for i in self.issues if i.get('severity') == 'HIGH'])
        warning_count = len(self.warnings)
        
        print(f"\n📈 AUDIT SUMMARY:")
        print(f"   Files Scanned: {self.file_count}")
        print(f"   🔴 Critical Issues: {critical_count}")
        print(f"   🟠 High Priority: {high_count}")
        print(f"   🟡 Warnings: {warning_count}")
        print(f"   ℹ️  Info Items: {len(self.info)}")
        
        # Critical Issues
        if critical_count > 0:
            print(f"\n🔴 CRITICAL ISSUES ({critical_count}):")
            for issue in self.issues:
                if issue.get('severity') == 'CRITICAL':
                    if 'file' in issue:
                        print(f"   📄 {issue['file']}:{issue['line']}")
                        print(f"      Issue: {issue['issue']}")
                        print(f"      Code: {issue['content']}")
                    else:
                        print(f"   🔧 {issue.get('component', 'System')}: {issue['issue']}")
                    print()
        
        # High Priority Issues
        if high_count > 0:
            print(f"\n🟠 HIGH PRIORITY ISSUES ({high_count}):")
            for issue in self.issues:
                if issue.get('severity') == 'HIGH':
                    if 'file' in issue:
                        print(f"   📄 {issue['file']}:{issue['line']}")
                        print(f"      Issue: {issue['issue']}")
                    else:
                        print(f"   🔧 {issue.get('component', 'System')}: {issue['issue']}")
                    print()
        
        # Warnings (show first 10)
        if warning_count > 0:
            print(f"\n🟡 WARNINGS (showing first 10 of {warning_count}):")
            for i, warning in enumerate(self.warnings[:10]):
                if 'file' in warning:
                    print(f"   📄 {warning['file']}:{warning['line']}")
                    print(f"      Warning: {warning['issue']}")
                else:
                    print(f"   🔧 {warning.get('component', 'System')}: {warning['issue']}")
                print()
        
        # Info items
        if len(self.info) > 0:
            print(f"\nℹ️  SYSTEM INFO:")
            for item in self.info:
                print(f"   ✅ {item.get('component', 'System')}: {item['info']}")
        
        # Overall assessment
        print(f"\n" + "=" * 60)
        if critical_count == 0 and high_count == 0:
            print("🎉 SYSTEM STATUS: CLEAN")
            print("✅ No critical or high-priority issues found")
        elif critical_count > 0:
            print("🚨 SYSTEM STATUS: CRITICAL ISSUES DETECTED")
            print("❌ Immediate action required")
        else:
            print("⚠️  SYSTEM STATUS: HIGH PRIORITY ISSUES")
            print("🔧 Issues should be addressed soon")
        
        print(f"Audit completed at: {datetime.now()}")


def main():
    """Run the comprehensive audit."""
    auditor = SystemAuditor()
    auditor.run_comprehensive_audit()
    return 0


if __name__ == "__main__":
    sys.exit(main())
