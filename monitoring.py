# monitoring.py - Monitoring Hooks & Performance Tracking

import time
from typing import Optional, Dict, Any
from datetime import datetime
from functools import wraps
import logging

from logging_config import (
    get_logger,
    get_access_logger,
    get_performance_logger,
    AccessLogInfo,
    PerformanceMetrics
)

logger = get_logger(__name__)
access_logger = get_access_logger()
perf_logger = get_performance_logger()


class PerformanceMonitor:
    """Monitor and track application performance"""
    
    # In-memory metrics storage
    metrics: Dict[str, list] = {}
    
    @classmethod
    def record_endpoint_call(
        cls,
        endpoint: str,
        method: str,
        response_time_ms: float,
        status_code: int,
        error: bool = False
    ):
        """Record endpoint performance metrics"""
        if endpoint not in cls.metrics:
            cls.metrics[endpoint] = []
        
        metric = {
            'timestamp': datetime.utcnow().isoformat(),
            'method': method,
            'response_time_ms': response_time_ms,
            'status_code': status_code,
            'error': error
        }
        
        cls.metrics[endpoint].append(metric)
        
        # Keep only last 1000 metrics per endpoint
        if len(cls.metrics[endpoint]) > 1000:
            cls.metrics[endpoint] = cls.metrics[endpoint][-1000:]
    
    @classmethod
    def get_metrics(cls, endpoint: Optional[str] = None) -> Dict[str, Any]:
        """Get performance metrics"""
        if endpoint and endpoint in cls.metrics:
            metrics = cls.metrics[endpoint]
        elif endpoint:
            return {'endpoint': endpoint, 'data': []}
        else:
            metrics = cls.metrics
        
        if isinstance(metrics, list):
            # Calculate statistics for endpoint
            if not metrics:
                return {'endpoint': endpoint, 'data': [], 'stats': {}}
            
            response_times = [m['response_time_ms'] for m in metrics]
            status_codes = [m['status_code'] for m in metrics]
            errors = [m['error'] for m in metrics]
            
            return {
                'endpoint': endpoint,
                'call_count': len(metrics),
                'stats': {
                    'avg_response_time_ms': sum(response_times) / len(response_times),
                    'min_response_time_ms': min(response_times),
                    'max_response_time_ms': max(response_times),
                    'error_count': sum(errors),
                    'error_rate': sum(errors) / len(metrics),
                    'status_codes': {code: status_codes.count(code) for code in set(status_codes)}
                },
                'data': metrics[-10:]  # Last 10 calls
            }
        else:
            # All endpoints
            return {
                'endpoints': {
                    ep: {
                        'call_count': len(cls.metrics[ep]),
                        'avg_response_time_ms': sum(m['response_time_ms'] for m in cls.metrics[ep]) / len(cls.metrics[ep]) if cls.metrics[ep] else 0,
                        'error_count': sum(1 for m in cls.metrics[ep] if m['error'])
                    }
                    for ep in cls.metrics
                }
            }
    
    @classmethod
    def clear_metrics(cls, endpoint: Optional[str] = None):
        """Clear metrics"""
        if endpoint:
            if endpoint in cls.metrics:
                del cls.metrics[endpoint]
        else:
            cls.metrics.clear()


class RequestLogger:
    """Log HTTP requests and responses"""
    
    @staticmethod
    def log_request(
        method: str,
        path: str,
        status_code: int,
        duration_ms: float,
        client_ip: str = None,
        user_id: str = None,
        error: str = None
    ):
        """Log HTTP request/response"""
        info = AccessLogInfo(
            method=method,
            path=path,
            status_code=status_code,
            duration_ms=duration_ms,
            client_ip=client_ip,
            user_id=user_id,
            error=error
        )
        
        access_logger.info(info.to_log_message())
    
    @staticmethod
    def log_error(
        endpoint: str,
        error_code: str,
        error_message: str,
        user_id: str = None
    ):
        """Log application error"""
        logger.error(
            f"Error in {endpoint}: [{error_code}] {error_message}",
            extra={'user_id': user_id}
        )
    
    @staticmethod
    def log_database_query(query: str, duration_ms: float, success: bool = True):
        """Log database query"""
        status = "SUCCESS" if success else "FAILED"
        logger.debug(f"DB Query [{status}] ({duration_ms:.1f}ms): {query[:100]}...")


def monitor_endpoint(endpoint_name: str):
    """Decorator to monitor endpoint performance"""
    def decorator(func):
        @wraps(func)
        async def async_wrapper(*args, **kwargs):
            start_time = time.time()
            status_code = 200
            error = False
            
            try:
                result = await func(*args, **kwargs)
                # Extract status code from response if available
                if hasattr(result, 'status_code'):
                    status_code = result.status_code
                return result
            except Exception as e:
                error = True
                status_code = 500
                logger.error(f"Error in {endpoint_name}: {str(e)}")
                raise
            finally:
                duration_ms = (time.time() - start_time) * 1000
                PerformanceMonitor.record_endpoint_call(
                    endpoint=endpoint_name,
                    method='POST/GET/DELETE',
                    response_time_ms=duration_ms,
                    status_code=status_code,
                    error=error
                )
                
                perf_logger.info(
                    f"{endpoint_name} | {duration_ms:.1f}ms | Status:{status_code} | Error:{error}"
                )
        
        @wraps(func)
        def sync_wrapper(*args, **kwargs):
            start_time = time.time()
            status_code = 200
            error = False
            
            try:
                result = func(*args, **kwargs)
                if hasattr(result, 'status_code'):
                    status_code = result.status_code
                return result
            except Exception as e:
                error = True
                status_code = 500
                logger.error(f"Error in {endpoint_name}: {str(e)}")
                raise
            finally:
                duration_ms = (time.time() - start_time) * 1000
                PerformanceMonitor.record_endpoint_call(
                    endpoint=endpoint_name,
                    method='POST/GET/DELETE',
                    response_time_ms=duration_ms,
                    status_code=status_code,
                    error=error
                )
                
                perf_logger.info(
                    f"{endpoint_name} | {duration_ms:.1f}ms | Status:{status_code} | Error:{error}"
                )
        
        # Use async version if function is async
        if hasattr(func, '_is_coroutine'):
            return async_wrapper
        else:
            return sync_wrapper
        
        return func(*args, **kwargs) if not hasattr(func, '_is_coroutine') else async_wrapper
    
    return decorator


class HealthCheck:
    """Health check monitoring"""
    
    @staticmethod
    def get_system_health() -> Dict[str, Any]:
        """Get overall system health"""
        log_stats = {
            'log_files': LoggingSetup.get_log_sizes(),
            'total_log_size_bytes': LoggingSetup.get_total_log_size(),
            'error_count_24h': LoggingSetup.get_error_count(24)
        }
        
        performance_stats = PerformanceMonitor.get_metrics()
        
        return {
            'status': 'healthy',
            'timestamp': datetime.utcnow().isoformat(),
            'logging': log_stats,
            'performance': performance_stats
        }
    
    @staticmethod
    def get_endpoint_health(endpoint: str) -> Dict[str, Any]:
        """Get health status for specific endpoint"""
        metrics = PerformanceMonitor.get_metrics(endpoint)
        
        return {
            'endpoint': endpoint,
            'healthy': metrics.get('stats', {}).get('error_rate', 0) < 0.1,
            'metrics': metrics
        }


# Import LoggingSetup from logging_config
try:
    from logging_config import LoggingSetup
except ImportError:
    # Fallback if not available
    class LoggingSetup:
        @staticmethod
        def get_log_sizes():
            return {}
        
        @staticmethod
        def get_total_log_size():
            return 0
        
        @staticmethod
        def get_error_count(hours=24):
            return 0


class EventLogger:
    """Log important business events"""
    
    @staticmethod
    def log_user_action(
        user_id: str,
        action: str,
        resource: str,
        details: str = None
    ):
        """Log user action for audit trail"""
        logger.info(
            f"User:{user_id} | Action:{action} | Resource:{resource} | Details:{details}"
        )
    
    @staticmethod
    def log_data_change(
        entity_type: str,
        entity_id: str,
        change_type: str,  # 'CREATE', 'UPDATE', 'DELETE'
        changed_fields: Dict[str, Any] = None
    ):
        """Log data changes for audit trail"""
        fields_str = str(changed_fields) if changed_fields else ""
        logger.info(
            f"{entity_type}({entity_id}) | {change_type} | Fields:{fields_str}"
        )
    
    @staticmethod
    def log_security_event(
        event_type: str,
        severity: str,  # 'LOW', 'MEDIUM', 'HIGH', 'CRITICAL'
        details: str
    ):
        """Log security-related events"""
        if severity in ['HIGH', 'CRITICAL']:
            logger.error(f"SECURITY[{severity}] {event_type}: {details}")
        else:
            logger.warning(f"SECURITY[{severity}] {event_type}: {details}")
    
    @staticmethod
    def log_integration_event(
        system: str,
        event_type: str,
        status: str,  # 'SUCCESS', 'FAILURE'
        message: str
    ):
        """Log external system integration events"""
        level = logging.INFO if status == 'SUCCESS' else logging.ERROR
        logger.log(
            level,
            f"Integration:{system} | Type:{event_type} | Status:{status} | Message:{message}"
        )


if __name__ == "__main__":
    # Example usage
    PerformanceMonitor.record_endpoint_call(
        endpoint='/api/v1/clients',
        method='GET',
        response_time_ms=45.5,
        status_code=200
    )
    
    print("Metrics:", PerformanceMonitor.get_metrics('/api/v1/clients'))
    print("Health:", HealthCheck.get_system_health())
