#!/usr/bin/env python
"""
IFS Celeritas Deployment Verification Script

Comprehensive validation of deployment configuration, environment, dependencies,
database connectivity, API endpoints, security settings, and health checks.

Usage:
    python verify_deployment.py                 # Full validation
    python verify_deployment.py --quick         # Quick validation
    python verify_deployment.py --env staging   # Staging validation
"""

import os
import sys
import json
import subprocess
from datetime import datetime
from pathlib import Path
from typing import List, Tuple, Dict, Any


class Colors:
    """ANSI color codes for terminal output"""
    GREEN = '\033[92m'
    RED = '\033[91m'
    YELLOW = '\033[93m'
    BLUE = '\033[94m'
    RESET = '\033[0m'
    BOLD = '\033[1m'


class DeploymentVerifier:
    """Main deployment verification class"""

    def __init__(self, environment: str = 'development', quick: bool = False):
        self.environment = environment
        self.quick = quick
        self.checks_passed = 0
        self.checks_failed = 0
        self.checks_warned = 0
        self.results: List[Tuple[str, bool, str]] = []

    def print_header(self, text: str):
        """Print section header"""
        print(f"\n{Colors.BOLD}{Colors.BLUE}{'='*70}{Colors.RESET}")
        print(f"{Colors.BOLD}{Colors.BLUE}{text:^70}{Colors.RESET}")
        print(f"{Colors.BOLD}{Colors.BLUE}{'='*70}{Colors.RESET}\n")

    def print_check(self, name: str, passed: bool, message: str = ""):
        """Print check result"""
        status = f"{Colors.GREEN}✓ PASS{Colors.RESET}" if passed else f"{Colors.RED}✗ FAIL{Colors.RESET}"
        print(f"{status} | {name}")
        if message:
            print(f"       {Colors.YELLOW}→ {message}{Colors.RESET}")
        
        if passed:
            self.checks_passed += 1
        else:
            self.checks_failed += 1
        
        self.results.append((name, passed, message))

    def check_python_version(self):
        """Check Python version is 3.8+"""
        version = sys.version_info
        passed = version.major >= 3 and version.minor >= 8
        message = f"Python {version.major}.{version.minor}.{version.micro}"
        self.print_check("Python Version", passed, message)

    def check_dependencies(self):
        """Check required packages are installed"""
        required = ['fastapi', 'sqlalchemy', 'pydantic', 'python_jose', 'passlib']
        missing = []
        
        for package in required:
            try:
                __import__(package)
            except ImportError:
                missing.append(package)
        
        passed = len(missing) == 0
        message = f"{len(required)} packages found" if passed else f"Missing: {', '.join(missing)}"
        self.print_check("Dependencies", passed, message)

    def check_env_file(self):
        """Check .env file exists and is readable"""
        env_path = Path('.env')
        passed = env_path.exists() and env_path.is_file()
        message = "File found and readable" if passed else "File not found - copy from .env.example"
        self.print_check(".env File", passed, message)

    def check_env_variables(self):
        """Check required environment variables"""
        from dotenv import load_dotenv
        load_dotenv()
        
        required_vars = [
            'ENVIRONMENT', 'SECRET_KEY', 'DATABASE_URL',
            'ADMIN_EMAIL', 'CORS_ORIGINS'
        ]
        missing = [var for var in required_vars if not os.getenv(var)]
        
        passed = len(missing) == 0
        message = f"All {len(required_vars)} variables set" if passed else f"Missing: {', '.join(missing)}"
        self.print_check("Environment Variables", passed, message)

    def check_database_connection(self):
        """Check database connection"""
        try:
            from database import engine
            engine.connect().close()
            passed = True
            message = "Connection successful"
        except Exception as e:
            passed = False
            message = f"Connection failed: {str(e)[:50]}"
        
        self.print_check("Database Connection", passed, message)

    def check_database_tables(self):
        """Check database tables are created"""
        try:
            from database import engine
            from sqlalchemy import inspect
            
            inspector = inspect(engine)
            tables = inspector.get_table_names()
            passed = len(tables) >= 5  # Minimum expected tables
            message = f"{len(tables)} tables found" if passed else f"Only {len(tables)} tables (expected ≥5)"
        except Exception as e:
            passed = False
            message = f"Error: {str(e)[:50]}"
        
        self.print_check("Database Tables", passed, message)

    def check_admin_user(self):
        """Check admin user exists"""
        try:
            from database import SessionLocal
            from models import User
            
            db = SessionLocal()
            admin = db.query(User).filter_by(role='Admin').first()
            passed = admin is not None
            message = f"Admin user: {admin.email if admin else 'Not found'}"
        except Exception as e:
            passed = False
            message = f"Error: {str(e)[:50]}"
        
        self.print_check("Admin User", passed, message)

    def check_logging_config(self):
        """Check logging is configured"""
        try:
            from logging_config import LoggingSetup, get_logger
            LoggingSetup.setup()
            logger = get_logger(__name__)
            passed = True
            message = "Logging initialized successfully"
        except Exception as e:
            passed = False
            message = f"Error: {str(e)[:50]}"
        
        self.print_check("Logging Configuration", passed, message)

    def check_log_files(self):
        """Check log files directory"""
        log_dir = Path('logs')
        passed = log_dir.exists() and log_dir.is_dir()
        
        if passed and not self.quick:
            log_files = list(log_dir.glob('*.log'))
            message = f"Directory ready ({len(log_files)} log files)"
        else:
            message = "Directory ready" if passed else "Directory not found - will be created"
        
        self.print_check("Log Files Directory", passed, message)

    def check_security_key(self):
        """Check SECRET_KEY is configured"""
        secret_key = os.getenv('SECRET_KEY', '')
        passed = len(secret_key) >= 32
        message = f"Key length: {len(secret_key)} chars" + (" (too short!)" if not passed else "")
        self.print_check("SECRET_KEY Configuration", passed, message)

    def check_cors_config(self):
        """Check CORS is configured"""
        cors_origins = os.getenv('CORS_ORIGINS', '')
        passed = len(cors_origins) > 0
        message = f"Origins configured: {cors_origins[:40]}..." if passed else "Not configured"
        self.print_check("CORS Configuration", passed, message)

    def check_jwt_config(self):
        """Check JWT configuration"""
        try:
            from config import settings
            passed = (
                hasattr(settings, 'ALGORITHM') and
                hasattr(settings, 'ACCESS_TOKEN_EXPIRE_MINUTES') and
                settings.ALGORITHM in ['HS256', 'RS256', 'HS512']
            )
            message = f"Algorithm: {settings.ALGORITHM}, Expiry: {settings.ACCESS_TOKEN_EXPIRE_MINUTES}m"
        except Exception as e:
            passed = False
            message = f"Error: {str(e)[:50]}"
        
        self.print_check("JWT Configuration", passed, message)

    def check_import_main(self):
        """Check main.py imports without errors"""
        try:
            import main
            passed = hasattr(main, 'app')
            message = "Main module imported successfully"
        except Exception as e:
            passed = False
            message = f"Import error: {str(e)[:50]}"
        
        self.print_check("Main Module Import", passed, message)

    def check_import_routes(self):
        """Check route modules import without errors"""
        routes = ['auth', 'clients', 'audit', 'time_billing']
        errors = []
        
        for route in routes:
            try:
                __import__(route)
            except ImportError as e:
                errors.append(f"{route}: {str(e)[:30]}")
        
        passed = len(errors) == 0
        message = f"All {len(routes)} routes loaded" if passed else f"Errors: {errors[0]}"
        self.print_check("Route Modules", passed, message)

    def check_import_modules(self):
        """Check utility modules import without errors"""
        modules = ['error_handling', 'input_validation', 'rate_limiting', 'logging_config', 'monitoring']
        errors = []
        
        for module in modules:
            try:
                __import__(module)
            except ImportError as e:
                errors.append(f"{module}: {str(e)[:30]}")
        
        passed = len(errors) == 0
        message = f"All {len(modules)} modules loaded" if passed else f"Errors: {errors[0]}"
        self.print_check("Utility Modules", passed, message)

    def check_syntax_errors(self):
        """Check Python files for syntax errors"""
        if self.quick:
            return
        
        py_files = list(Path('.').glob('*.py'))
        errors = []
        
        for py_file in py_files:
            try:
                compile(py_file.read_text(), str(py_file), 'exec')
            except SyntaxError as e:
                errors.append(f"{py_file.name}: {str(e)[:40]}")
        
        passed = len(errors) == 0
        message = f"{len(py_files)} Python files valid" if passed else f"Errors in: {errors[0]}"
        self.print_check("Python Syntax", passed, message)

    def check_api_endpoints(self):
        """Check key API endpoints exist"""
        try:
            from main import app
            
            # Check for key route prefixes
            routes = [str(route) for route in app.routes]
            endpoints = [
                '/api/v1/auth',
                '/api/v1/clients',
                '/api/v1/engagements',
                '/api/v1/time',
            ]
            
            found = [e for e in endpoints if any(e in r for r in routes)]
            passed = len(found) == len(endpoints)
            message = f"{len(found)}/{len(endpoints)} endpoint groups found"
        except Exception as e:
            passed = False
            message = f"Error: {str(e)[:50]}"
        
        self.print_check("API Endpoints", passed, message)

    def check_monitoring(self):
        """Check monitoring is available"""
        try:
            from monitoring import PerformanceMonitor, HealthCheck, EventLogger
            passed = True
            message = "All monitoring components available"
        except Exception as e:
            passed = False
            message = f"Error: {str(e)[:50]}"
        
        self.print_check("Monitoring System", passed, message)

    def check_error_handling(self):
        """Check error handling is configured"""
        try:
            from error_handling import (
                ValidationError, AuthenticationError, AuthorizationError,
                ResourceNotFoundError, ConflictError, RateLimitError, DatabaseError
            )
            passed = True
            message = "All exception types available"
        except Exception as e:
            passed = False
            message = f"Error: {str(e)[:50]}"
        
        self.print_check("Error Handling", passed, message)

    def check_rate_limiting(self):
        """Check rate limiting is configured"""
        try:
            from rate_limiting import RateLimiter
            passed = True
            message = "Rate limiting available"
        except Exception as e:
            passed = False
            message = f"Error: {str(e)[:50]}"
        
        self.print_check("Rate Limiting", passed, message)

    def check_input_validation(self):
        """Check input validation is configured"""
        try:
            from input_validation import InputSanitizer, FieldValidator
            passed = True
            message = "Input validation available"
        except Exception as e:
            passed = False
            message = f"Error: {str(e)[:50]}"
        
        self.print_check("Input Validation", passed, message)

    def check_tests_exist(self):
        """Check test files exist"""
        test_files = [
            'test_validators.py',
            'test_auth_integration.py',
            'test_clients_integration.py',
            'test_error_handling.py',
        ]
        
        found = [f for f in test_files if Path(f).exists()]
        passed = len(found) == len(test_files)
        message = f"{len(found)}/{len(test_files)} test files found"
        self.print_check("Test Files", passed, message)

    def check_documentation(self):
        """Check documentation files exist"""
        docs = [
            'README.md',
            'LOGGING_GUIDE.md',
            'API_TESTS.md',
            'DEPLOYMENT_CHECKLIST.md',
            'DEPLOYMENT_GUIDE.md',
        ]
        
        found = [d for d in docs if Path(d).exists()]
        passed = len(found) >= 3  # At least 3 required
        message = f"{len(found)}/{len(docs)} documentation files found"
        self.print_check("Documentation", passed, message)

    def check_environment_match(self):
        """Check environment matches configuration"""
        env = os.getenv('ENVIRONMENT', 'development')
        passed = env == self.environment
        message = f"Environment: {env} (expected: {self.environment})"
        self.print_check("Environment Match", passed, message)

    def print_summary(self):
        """Print verification summary"""
        total = self.checks_passed + self.checks_failed + self.checks_warned
        pass_pct = (self.checks_passed / total * 100) if total > 0 else 0
        
        self.print_header("VERIFICATION SUMMARY")
        
        print(f"{Colors.GREEN}✓ PASSED: {self.checks_passed}/{total}{Colors.RESET}")
        print(f"{Colors.RED}✗ FAILED: {self.checks_failed}/{total}{Colors.RESET}")
        print(f"{Colors.YELLOW}⚠ WARNED: {self.checks_warned}/{total}{Colors.RESET}")
        print(f"\n{Colors.BOLD}Overall: {pass_pct:.0f}% passing{Colors.RESET}\n")
        
        if self.checks_failed == 0:
            print(f"{Colors.GREEN}{Colors.BOLD}✓ DEPLOYMENT READY{Colors.RESET}")
            return 0
        else:
            print(f"{Colors.RED}{Colors.BOLD}✗ DEPLOYMENT ISSUES DETECTED{Colors.RESET}")
            print(f"\n{Colors.BOLD}Failed Checks:{Colors.RESET}")
            for name, passed, message in self.results:
                if not passed:
                    print(f"  - {name}: {message}")
            return 1

    def run_all_checks(self):
        """Run all verification checks"""
        self.print_header(f"DEPLOYMENT VERIFICATION - {self.environment.upper()}")
        
        # Core Checks
        self.print_header("CORE ENVIRONMENT")
        self.check_python_version()
        self.check_dependencies()
        self.check_env_file()
        self.check_env_variables()
        self.check_environment_match()
        
        # Database Checks
        self.print_header("DATABASE")
        self.check_database_connection()
        self.check_database_tables()
        self.check_admin_user()
        
        # Configuration Checks
        self.print_header("CONFIGURATION")
        self.check_security_key()
        self.check_cors_config()
        self.check_jwt_config()
        self.check_logging_config()
        self.check_log_files()
        
        # Module Checks
        self.print_header("MODULES & IMPORTS")
        self.check_import_main()
        self.check_import_routes()
        self.check_import_modules()
        
        if not self.quick:
            self.check_syntax_errors()
        
        # Feature Checks
        self.print_header("FEATURES")
        self.check_api_endpoints()
        self.check_monitoring()
        self.check_error_handling()
        self.check_rate_limiting()
        self.check_input_validation()
        
        # Testing & Documentation
        self.print_header("TESTING & DOCS")
        self.check_tests_exist()
        self.check_documentation()
        
        # Final Summary
        return self.print_summary()


def main():
    """Main entry point"""
    environment = 'development'
    quick = False
    
    # Parse arguments
    if '--quick' in sys.argv:
        quick = True
    if '--env' in sys.argv:
        idx = sys.argv.index('--env')
        if idx + 1 < len(sys.argv):
            environment = sys.argv[idx + 1]
    
    # Run verification
    verifier = DeploymentVerifier(environment=environment, quick=quick)
    exit_code = verifier.run_all_checks()
    sys.exit(exit_code)


if __name__ == '__main__':
    main()
