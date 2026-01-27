# rate_limiting.py - Rate Limiting & Request Throttling

from fastapi import Request
from datetime import datetime, timedelta
from typing import Dict, Optional, Tuple
import asyncio
import logging

logger = logging.getLogger(__name__)


# ============================================================================
# RATE LIMITER CLASS
# ============================================================================

class RateLimiter:
    """
    In-memory rate limiter for request throttling.
    
    Tracks requests per client (by IP address or user ID) and enforces
    rate limits to prevent abuse.
    """
    
    def __init__(self):
        # Format: {key: [(timestamp, count), ...]}
        self.requests: Dict[str, list] = {}
        # Cleanup task will run periodically
        self._cleanup_interval = 300  # 5 minutes
    
    def _get_client_key(self, request: Request, user_id: Optional[str] = None) -> str:
        """Get unique identifier for client"""
        if user_id:
            return f"user:{user_id}"
        
        # Try X-Forwarded-For for proxied requests
        forwarded_for = request.headers.get("x-forwarded-for")
        if forwarded_for:
            return f"ip:{forwarded_for.split(',')[0].strip()}"
        
        # Fall back to client IP
        client_ip = request.client.host if request.client else "unknown"
        return f"ip:{client_ip}"
    
    def is_allowed(
        self,
        request: Request,
        max_requests: int = 100,
        time_window: int = 60,
        user_id: Optional[str] = None
    ) -> Tuple[bool, Dict[str, any]]:
        """
        Check if request is allowed under rate limit.
        
        Args:
            request: FastAPI request object
            max_requests: Maximum requests allowed
            time_window: Time window in seconds
            user_id: Optional user ID (takes precedence over IP)
        
        Returns:
            Tuple of (is_allowed, rate_limit_info)
            rate_limit_info contains:
                - limit: Max requests allowed
                - remaining: Requests remaining
                - reset: Timestamp when limit resets
                - retry_after: Seconds to wait if rate limited
        """
        now = datetime.utcnow()
        client_key = self._get_client_key(request, user_id)
        
        # Initialize if new client
        if client_key not in self.requests:
            self.requests[client_key] = []
        
        # Remove old requests outside time window
        cutoff_time = now - timedelta(seconds=time_window)
        self.requests[client_key] = [
            req_time for req_time in self.requests[client_key]
            if req_time > cutoff_time
        ]
        
        # Count current requests
        current_count = len(self.requests[client_key])
        
        # Calculate reset time
        if self.requests[client_key]:
            oldest_request = min(self.requests[client_key])
            reset_time = oldest_request + timedelta(seconds=time_window)
        else:
            reset_time = now + timedelta(seconds=time_window)
        
        # Build rate limit info
        remaining = max(0, max_requests - current_count)
        retry_after = int((reset_time - now).total_seconds()) + 1
        
        rate_limit_info = {
            "limit": max_requests,
            "remaining": remaining,
            "reset": int(reset_time.timestamp()),
            "retry_after": retry_after
        }
        
        # Check if allowed
        if current_count >= max_requests:
            logger.warning(f"Rate limit exceeded for {client_key}: {current_count}/{max_requests}")
            return False, rate_limit_info
        
        # Record this request
        self.requests[client_key].append(now)
        return True, rate_limit_info
    
    def cleanup(self):
        """Remove expired entries (cleanup old data)"""
        now = datetime.utcnow()
        cutoff_time = now - timedelta(seconds=self._cleanup_interval * 2)
        
        keys_to_delete = []
        for key, timestamps in self.requests.items():
            # Remove old timestamps
            self.requests[key] = [ts for ts in timestamps if ts > cutoff_time]
            # Remove key if empty
            if not self.requests[key]:
                keys_to_delete.append(key)
        
        for key in keys_to_delete:
            del self.requests[key]
        
        logger.debug(f"Rate limiter cleanup: removed {len(keys_to_delete)} expired entries")
    
    def reset(self, client_key: Optional[str] = None):
        """Reset rate limit for specific client or all clients"""
        if client_key:
            if client_key in self.requests:
                del self.requests[client_key]
        else:
            self.requests.clear()


# ============================================================================
# GLOBAL RATE LIMITER INSTANCE
# ============================================================================

global_rate_limiter = RateLimiter()


# ============================================================================
# RATE LIMIT CONFIGURATIONS
# ============================================================================

class RateLimitConfig:
    """Rate limiting configuration for different endpoint types"""
    
    # Endpoint-specific limits (requests per time window)
    ENDPOINTS = {
        # Authentication endpoints (stricter)
        "auth.login": {"max_requests": 5, "time_window": 60},
        "auth.register": {"max_requests": 3, "time_window": 3600},
        "auth.password_reset": {"max_requests": 3, "time_window": 3600},
        
        # Standard endpoints (moderate)
        "clients.list": {"max_requests": 100, "time_window": 60},
        "clients.create": {"max_requests": 50, "time_window": 60},
        "engagements.list": {"max_requests": 100, "time_window": 60},
        "time.list": {"max_requests": 100, "time_window": 60},
        
        # Heavy computation endpoints (stricter)
        "reports.generate": {"max_requests": 10, "time_window": 300},
        "audit.risk_assessment": {"max_requests": 20, "time_window": 60},
    }
    
    # Default limits
    DEFAULT = {"max_requests": 100, "time_window": 60}
    
    # Premium user limits (more lenient)
    PREMIUM = {"max_requests": 500, "time_window": 60}
    
    # Admin limits (no practical limit)
    ADMIN = {"max_requests": 10000, "time_window": 60}
    
    @staticmethod
    def get_config(endpoint_name: str, user_role: Optional[str] = None) -> Dict[str, int]:
        """Get rate limit config for endpoint and user role"""
        # Check user role first
        if user_role == "Admin":
            return RateLimitConfig.ADMIN
        elif user_role == "Partner":
            return RateLimitConfig.PREMIUM
        
        # Check endpoint-specific config
        if endpoint_name in RateLimitConfig.ENDPOINTS:
            return RateLimitConfig.ENDPOINTS[endpoint_name]
        
        # Return default
        return RateLimitConfig.DEFAULT


# ============================================================================
# RATE LIMIT MIDDLEWARE & DEPENDENCIES
# ============================================================================

async def check_rate_limit(
    request: Request,
    endpoint_name: str = None,
    user_role: Optional[str] = None,
    user_id: Optional[str] = None
) -> Dict[str, any]:
    """
    Dependency to check rate limit for a request.
    
    Usage in route:
        @router.get("/endpoint")
        async def endpoint(
            request: Request,
            rate_limit_info = Depends(lambda req: check_rate_limit(req, "endpoint.name"))
        ):
            # Use rate_limit_info to add headers
            return {"data": ...}
    """
    # Get config
    config = RateLimitConfig.get_config(endpoint_name or "default", user_role)
    
    # Check if allowed
    is_allowed, rate_limit_info = global_rate_limiter.is_allowed(
        request,
        max_requests=config["max_requests"],
        time_window=config["time_window"],
        user_id=user_id
    )
    
    if not is_allowed:
        from error_handling import RateLimitError
        raise RateLimitError(retry_after=rate_limit_info["retry_after"])
    
    return rate_limit_info


# ============================================================================
# REQUEST TIMEOUT HANDLING
# ============================================================================

class RequestTimeout:
    """Utilities for handling request timeouts"""
    
    # Timeout configurations (seconds)    
    TIMEOUTS = {
        "fast": 5,          # Quick operations (login, status)
        "standard": 30,     # Normal operations (CRUD)
        "slow": 120,        # Long operations (reports, exports)
        "external": 10      # External API calls
    }
    
    @staticmethod
    async def execute_with_timeout(
        coroutine,
        timeout_type: str = "standard"
    ):
        """
        Execute async operation with timeout.
        
        Usage:
            result = await RequestTimeout.execute_with_timeout(
                db_operation(),
                timeout_type="slow"
            )
        """
        timeout_seconds = RequestTimeout.TIMEOUTS.get(timeout_type, 30)
        
        try:
            return await asyncio.wait_for(coroutine, timeout=timeout_seconds)
        except asyncio.TimeoutError:
            from error_handling import TimeoutError
            raise TimeoutError(
                service="Database/API",
                timeout_seconds=timeout_seconds
            )
    
    @staticmethod
    def execute_sync_with_timeout(
        func,
        args=None,
        kwargs=None,
        timeout_type: str = "standard"
    ):
        """
        Execute sync operation with timeout (for blocking calls).
        Note: This requires running in a thread pool.
        """
        timeout_seconds = RequestTimeout.TIMEOUTS.get(timeout_type, 30)
        
        # This would typically run in an executor
        # Example usage:
        # loop = asyncio.get_event_loop()
        # result = await loop.run_in_executor(
        #     None,
        #     RequestTimeout.execute_sync_with_timeout,
        #     func, args, kwargs, timeout_type
        # )
        
        import signal
        
        def timeout_handler(signum, frame):
            raise TimeoutError(
                service="External Service",
                timeout_seconds=timeout_seconds
            )
        
        # Set signal (Unix only)
        try:
            signal.signal(signal.SIGALRM, timeout_handler)
            signal.alarm(timeout_seconds)
            
            args = args or []
            kwargs = kwargs or {}
            result = func(*args, **kwargs)
            
            signal.alarm(0)  # Cancel alarm
            return result
        except:
            signal.alarm(0)  # Cancel alarm
            raise
