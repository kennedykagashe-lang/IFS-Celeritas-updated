# logging_config.py - Structured Logging Configuration with File Rotation

import logging
import logging.handlers
import os
from pathlib import Path
from datetime import datetime


class LoggingSetup:
    """Configure structured logging for the application"""
    
    # Log directory
    LOG_DIR = Path("logs")
    
    # Log file names
    MAIN_LOG = LOG_DIR / "app.log"
    ERROR_LOG = LOG_DIR / "errors.log"
    ACCESS_LOG = LOG_DIR / "access.log"
    AUTH_LOG = LOG_DIR / "auth.log"
    PERFORMANCE_LOG = LOG_DIR / "performance.log"
    
    # Log levels
    DEBUG = logging.DEBUG
    INFO = logging.INFO
    WARNING = logging.WARNING
    ERROR = logging.ERROR
    CRITICAL = logging.CRITICAL
    
    @staticmethod
    def setup():
        """Initialize logging configuration"""
        # Create logs directory
        LoggingSetup.LOG_DIR.mkdir(exist_ok=True)
        
        # Get root logger
        root_logger = logging.getLogger()
        root_logger.setLevel(logging.DEBUG)
        
        # Remove existing handlers to avoid duplicates
        for handler in root_logger.handlers[:]:
            root_logger.removeHandler(handler)
        
        # Create formatters
        detailed_formatter = logging.Formatter(
            fmt='%(asctime)s - %(name)s - %(levelname)s - [%(filename)s:%(lineno)d] - %(message)s',
            datefmt='%Y-%m-%d %H:%M:%S'
        )
        
        simple_formatter = logging.Formatter(
            fmt='%(asctime)s - %(levelname)s - %(message)s',
            datefmt='%Y-%m-%d %H:%M:%S'
        )
        
        # =====================================================================
        # MAIN APPLICATION LOG (all levels)
        # =====================================================================
        main_handler = logging.handlers.RotatingFileHandler(
            filename=LoggingSetup.MAIN_LOG,
            maxBytes=10 * 1024 * 1024,  # 10 MB
            backupCount=5,  # Keep 5 backup files
            encoding='utf-8'
        )
        main_handler.setLevel(logging.DEBUG)
        main_handler.setFormatter(detailed_formatter)
        
        # =====================================================================
        # ERROR LOG (only ERROR and CRITICAL)
        # =====================================================================
        error_handler = logging.handlers.RotatingFileHandler(
            filename=LoggingSetup.ERROR_LOG,
            maxBytes=10 * 1024 * 1024,  # 10 MB
            backupCount=5,
            encoding='utf-8'
        )
        error_handler.setLevel(logging.ERROR)
        error_handler.setFormatter(detailed_formatter)
        
        # =====================================================================
        # ACCESS LOG (HTTP requests/responses)
        # =====================================================================
        access_handler = logging.handlers.RotatingFileHandler(
            filename=LoggingSetup.ACCESS_LOG,
            maxBytes=10 * 1024 * 1024,  # 10 MB
            backupCount=5,
            encoding='utf-8'
        )
        access_handler.setLevel(logging.INFO)
        access_handler.setFormatter(simple_formatter)
        
        # =====================================================================
        # AUTH LOG (authentication events)
        # =====================================================================
        auth_handler = logging.handlers.RotatingFileHandler(
            filename=LoggingSetup.AUTH_LOG,
            maxBytes=10 * 1024 * 1024,  # 10 MB
            backupCount=5,
            encoding='utf-8'
        )
        auth_handler.setLevel(logging.INFO)
        auth_handler.setFormatter(detailed_formatter)
        
        # =====================================================================
        # PERFORMANCE LOG (response times, metrics)
        # =====================================================================
        performance_handler = logging.handlers.RotatingFileHandler(
            filename=LoggingSetup.PERFORMANCE_LOG,
            maxBytes=10 * 1024 * 1024,  # 10 MB
            backupCount=5,
            encoding='utf-8'
        )
        performance_handler.setLevel(logging.INFO)
        performance_handler.setFormatter(simple_formatter)
        
        # =====================================================================
        # CONSOLE HANDLER (development/testing)
        # =====================================================================
        console_handler = logging.StreamHandler()
        console_handler.setLevel(logging.INFO)
        console_handler.setFormatter(simple_formatter)
        
        # Add handlers to root logger
        root_logger.addHandler(main_handler)
        root_logger.addHandler(error_handler)
        root_logger.addHandler(console_handler)
        
        # Get specific loggers for different components
        access_logger = logging.getLogger('access')
        access_logger.addHandler(access_handler)
        access_logger.setLevel(logging.INFO)
        
        auth_logger = logging.getLogger('auth')
        auth_logger.addHandler(auth_handler)
        auth_logger.setLevel(logging.INFO)
        
        performance_logger = logging.getLogger('performance')
        performance_logger.addHandler(performance_handler)
        performance_logger.setLevel(logging.INFO)
        
        return {
            'root': root_logger,
            'access': access_logger,
            'auth': auth_logger,
            'performance': performance_logger
        }


# Convenience functions for getting loggers
def get_logger(name=None):
    """Get a logger instance"""
    return logging.getLogger(name or __name__)


def get_access_logger():
    """Get access logger for HTTP requests"""
    return logging.getLogger('access')


def get_auth_logger():
    """Get auth logger for authentication events"""
    return logging.getLogger('auth')


def get_performance_logger():
    """Get performance logger for metrics"""
    return logging.getLogger('performance')


class AccessLogInfo:
    """Container for access log information"""
    
    def __init__(
        self,
        method: str,
        path: str,
        status_code: int,
        duration_ms: float,
        client_ip: str = None,
        user_id: str = None,
        error: str = None
    ):
        self.method = method
        self.path = path
        self.status_code = status_code
        self.duration_ms = duration_ms
        self.client_ip = client_ip
        self.user_id = user_id
        self.error = error
        self.timestamp = datetime.utcnow()
    
    def to_log_message(self) -> str:
        """Format as log message"""
        parts = [
            self.method,
            self.path,
            str(self.status_code),
            f"{self.duration_ms:.1f}ms",
        ]
        
        if self.client_ip:
            parts.append(f"IP:{self.client_ip}")
        
        if self.user_id:
            parts.append(f"User:{self.user_id}")
        
        if self.error:
            parts.append(f"Error:{self.error}")
        
        return " | ".join(parts)


class PerformanceMetrics:
    """Container for performance metrics"""
    
    def __init__(
        self,
        endpoint: str,
        method: str,
        response_time_ms: float,
        status_code: int,
        database_queries: int = 0,
        cache_hits: int = 0,
        error_occurred: bool = False
    ):
        self.endpoint = endpoint
        self.method = method
        self.response_time_ms = response_time_ms
        self.status_code = status_code
        self.database_queries = database_queries
        self.cache_hits = cache_hits
        self.error_occurred = error_occurred
        self.timestamp = datetime.utcnow()
    
    def to_log_message(self) -> str:
        """Format as log message"""
        return (
            f"Endpoint:{self.endpoint} | Method:{self.method} | "
            f"ResponseTime:{self.response_time_ms:.1f}ms | "
            f"Status:{self.status_code} | "
            f"Queries:{self.database_queries} | "
            f"CacheHits:{self.cache_hits} | "
            f"Error:{self.error_occurred}"
        )


class LogStatistics:
    """Utility for log file statistics"""
    
    @staticmethod
    def get_log_sizes() -> dict:
        """Get size of each log file"""
        sizes = {}
        
        for log_file in [
            LoggingSetup.MAIN_LOG,
            LoggingSetup.ERROR_LOG,
            LoggingSetup.ACCESS_LOG,
            LoggingSetup.AUTH_LOG,
            LoggingSetup.PERFORMANCE_LOG,
        ]:
            if log_file.exists():
                sizes[log_file.name] = log_file.stat().st_size
            else:
                sizes[log_file.name] = 0
        
        return sizes
    
    @staticmethod
    def get_total_log_size() -> int:
        """Get total size of all log files"""
        total = 0
        if LoggingSetup.LOG_DIR.exists():
            for log_file in LoggingSetup.LOG_DIR.glob("*.log*"):
                total += log_file.stat().st_size
        return total
    
    @staticmethod
    def get_error_count(hours: int = 24) -> int:
        """Count errors in last N hours"""
        count = 0
        if LoggingSetup.ERROR_LOG.exists():
            with open(LoggingSetup.ERROR_LOG, 'r', encoding='utf-8') as f:
                lines = f.readlines()
                count = len(lines)
        return count
    
    @staticmethod
    def get_last_n_lines(log_file: Path, n: int = 50) -> list:
        """Get last N lines from a log file"""
        if not log_file.exists():
            return []
        
        with open(log_file, 'r', encoding='utf-8') as f:
            lines = f.readlines()
            return lines[-n:] if len(lines) > 0 else []
    
    @staticmethod
    def clear_old_logs(days: int = 30):
        """Clear log files older than N days"""
        if not LoggingSetup.LOG_DIR.exists():
            return
        
        cutoff_time = datetime.utcnow().timestamp() - (days * 86400)
        
        for log_file in LoggingSetup.LOG_DIR.glob("*.log*"):
            if log_file.stat().st_mtime < cutoff_time:
                log_file.unlink()
                logging.info(f"Deleted old log file: {log_file}")


# Initialize logging when module is imported
if __name__ != "__main__":
    try:
        LoggingSetup.setup()
    except Exception as e:
        print(f"Failed to setup logging: {e}")
