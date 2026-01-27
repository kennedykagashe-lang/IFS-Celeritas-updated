# error_handling.py - Comprehensive Error Handling & Custom Exceptions

from fastapi import HTTPException, status
from fastapi.responses import JSONResponse
from datetime import datetime
from typing import Optional, Dict, Any
import logging

logger = logging.getLogger(__name__)


# ============================================================================
# CUSTOM EXCEPTION CLASSES
# ============================================================================

class IFSCeritasException(Exception):
    """Base exception for IFS Celeritas application"""
    
    def __init__(
        self,
        error_code: str,
        message: str,
        status_code: int = 400,
        details: Optional[Dict[str, Any]] = None,
        user_message: Optional[str] = None
    ):
        self.error_code = error_code
        self.message = message
        self.status_code = status_code
        self.details = details or {}
        self.user_message = user_message or message
        self.timestamp = datetime.utcnow()
        super().__init__(self.message)


class ValidationError(IFSCeritasException):
    """Field validation error"""
    def __init__(self, field: str, message: str, value: Any = None):
        super().__init__(
            error_code="VALIDATION_ERROR",
            message=f"Validation failed for field '{field}': {message}",
            status_code=status.HTTP_422_UNPROCESSABLE_ENTITY,
            details={"field": field, "value": value}
        )


class DatabaseError(IFSCeritasException):
    """Database operation error"""
    def __init__(self, operation: str, message: str, entity_type: Optional[str] = None):
        super().__init__(
            error_code="DATABASE_ERROR",
            message=f"Database {operation} failed: {message}",
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            details={"operation": operation, "entity_type": entity_type}
        )


class AuthenticationError(IFSCeritasException):
    """Authentication error"""
    def __init__(self, message: str = "Authentication failed"):
        super().__init__(
            error_code="AUTH_ERROR",
            message=message,
            status_code=status.HTTP_401_UNAUTHORIZED
        )


class AuthorizationError(IFSCeritasException):
    """Authorization/permission error"""
    def __init__(self, message: str = "Insufficient permissions"):
        super().__init__(
            error_code="AUTHORIZATION_ERROR",
            message=message,
            status_code=status.HTTP_403_FORBIDDEN
        )


class NotFoundError(IFSCeritasException):
    """Resource not found error"""
    def __init__(self, entity_type: str, entity_id: Any):
        super().__init__(
            error_code="NOT_FOUND",
            message=f"{entity_type} with ID '{entity_id}' not found",
            status_code=status.HTTP_404_NOT_FOUND,
            details={"entity_type": entity_type, "entity_id": entity_id}
        )


class ConflictError(IFSCeritasException):
    """Resource conflict (duplicate, constraint violation, etc.)"""
    def __init__(self, message: str, details: Optional[Dict] = None):
        super().__init__(
            error_code="CONFLICT",
            message=message,
            status_code=status.HTTP_409_CONFLICT,
            details=details
        )


class RateLimitError(IFSCeritasException):
    """Rate limit exceeded"""
    def __init__(self, retry_after: int = 60):
        super().__init__(
            error_code="RATE_LIMIT",
            message="Rate limit exceeded. Please try again later.",
            status_code=status.HTTP_429_TOO_MANY_REQUESTS,
            details={"retry_after": retry_after}
        )


class FileUploadError(IFSCeritasException):
    """File upload validation error"""
    def __init__(self, field: str, message: str):
        super().__init__(
            error_code="FILE_UPLOAD_ERROR",
            message=f"File upload failed: {message}",
            status_code=status.HTTP_400_BAD_REQUEST,
            details={"field": field}
        )


class TimeoutError(IFSCeritasException):
    """Request timeout error"""
    def __init__(self, service: str, timeout_seconds: int):
        super().__init__(
            error_code="TIMEOUT",
            message=f"Request to {service} timed out after {timeout_seconds} seconds",
            status_code=status.HTTP_504_GATEWAY_TIMEOUT,
            details={"service": service, "timeout_seconds": timeout_seconds}
        )


# ============================================================================
# ERROR RESPONSE FORMAT
# ============================================================================

class ErrorResponse:
    """Standard error response format"""
    
    @staticmethod
    def format_error(
        error_code: str,
        message: str,
        status_code: int,
        details: Optional[Dict[str, Any]] = None,
        request_id: Optional[str] = None
    ) -> Dict[str, Any]:
        """Format error response consistently"""
        return {
            "error": {
                "code": error_code,
                "message": message,
                "details": details or {},
                "timestamp": datetime.utcnow().isoformat(),
                "request_id": request_id,
                "status_code": status_code
            }
        }
    
    @staticmethod
    def from_exception(exc: IFSCeritasException, request_id: Optional[str] = None) -> Dict[str, Any]:
        """Convert exception to error response"""
        return ErrorResponse.format_error(
            error_code=exc.error_code,
            message=exc.user_message,
            status_code=exc.status_code,
            details=exc.details,
            request_id=request_id
        )


# ============================================================================
# VALIDATION UTILITIES
# ============================================================================

class FieldValidator:
    """Utility class for field-level validation"""
    
    @staticmethod
    def validate_email(email: str) -> str:
        """Validate email format"""
        import re
        pattern = r'^[a-zA-Z0-9._%+-]+@[a-zA-Z0-9.-]+\.[a-zA-Z]{2,}$'
        if not re.match(pattern, email):
            raise ValidationError("email", "Invalid email format", email)
        return email
    
    @staticmethod
    def validate_not_empty(value: Any, field_name: str) -> Any:
        """Validate field is not empty"""
        if value is None or (isinstance(value, str) and not value.strip()):
            raise ValidationError(field_name, "Field cannot be empty")
        return value
    
    @staticmethod
    def validate_length(value: str, field_name: str, min_len: int = 0, max_len: int = None) -> str:
        """Validate string length"""
        if len(value) < min_len:
            raise ValidationError(field_name, f"Must be at least {min_len} characters", value)
        if max_len and len(value) > max_len:
            raise ValidationError(field_name, f"Must be at most {max_len} characters", value)
        return value
    
    @staticmethod
    def validate_number_range(value: float, field_name: str, min_val: float = None, max_val: float = None) -> float:
        """Validate number is within range"""
        if min_val is not None and value < min_val:
            raise ValidationError(field_name, f"Must be at least {min_val}", value)
        if max_val is not None and value > max_val:
            raise ValidationError(field_name, f"Must be at most {max_val}", value)
        return value
    
    @staticmethod
    def validate_enum(value: str, field_name: str, allowed_values: list) -> str:
        """Validate value is in allowed list"""
        if value not in allowed_values:
            raise ValidationError(
                field_name,
                f"Must be one of: {', '.join(allowed_values)}",
                value
            )
        return value
    
    @staticmethod
    def validate_date_format(value: str, field_name: str, format: str = "%Y-%m-%d") -> str:
        """Validate date format"""
        from datetime import datetime as dt
        try:
            dt.strptime(value, format)
        except ValueError:
            raise ValidationError(field_name, f"Invalid date format. Expected {format}", value)
        return value


# ============================================================================
# FILE UPLOAD VALIDATION
# ============================================================================

class FileValidator:
    """Utility class for file upload validation"""
    
    # Allowed file types (MIME types)
    ALLOWED_TYPES = {
        'pdf': 'application/pdf',
        'doc': 'application/msword',
        'docx': 'application/vnd.openxmlformats-officedocument.wordprocessingml.document',
        'xls': 'application/vnd.ms-excel',
        'xlsx': 'application/vnd.openxmlformats-officedocument.spreadsheetml.sheet',
        'csv': 'text/csv',
        'txt': 'text/plain',
        'jpg': 'image/jpeg',
        'png': 'image/png',
        'gif': 'image/gif',
        'zip': 'application/zip'
    }
    
    # Size limits (in bytes)
    MAX_FILE_SIZE = 50 * 1024 * 1024  # 50 MB
    MAX_IMAGE_SIZE = 10 * 1024 * 1024  # 10 MB
    
    @staticmethod
    def validate_file_size(file_size: int, field_name: str, max_size: int = None) -> int:
        """Validate file size"""
        max_size = max_size or FileValidator.MAX_FILE_SIZE
        if file_size > max_size:
            max_size_mb = max_size / (1024 * 1024)
            raise FileUploadError(field_name, f"File size exceeds {max_size_mb}MB limit")
        if file_size == 0:
            raise FileUploadError(field_name, "File is empty")
        return file_size
    
    @staticmethod
    def validate_file_type(filename: str, field_name: str, allowed_types: list = None) -> str:
        """Validate file type by extension"""
        import os
        allowed_types = allowed_types or list(FileValidator.ALLOWED_TYPES.keys())
        
        file_ext = os.path.splitext(filename)[1].lower().lstrip('.')
        if file_ext not in allowed_types:
            raise FileUploadError(
                field_name,
                f"File type .{file_ext} not allowed. Allowed types: {', '.join(allowed_types)}"
            )
        return filename
    
    @staticmethod
    def validate_file_content(file_content: bytes, filename: str, field_name: str) -> bytes:
        """Basic file content validation"""
        import os
        file_ext = os.path.splitext(filename)[1].lower().lstrip('.')
        
        # Check file signature (magic bytes)
        if file_ext == 'pdf' and not file_content.startswith(b'%PDF'):
            raise FileUploadError(field_name, "Invalid PDF file")
        
        if file_ext in ['jpg', 'jpeg'] and not (file_content.startswith(b'\xFF\xD8\xFF')):
            raise FileUploadError(field_name, "Invalid JPEG file")
        
        if file_ext == 'png' and not file_content.startswith(b'\x89PNG'):
            raise FileUploadError(field_name, "Invalid PNG file")
        
        return file_content


# ============================================================================
# DATABASE OPERATION WRAPPER
# ============================================================================

def safe_db_operation(operation_name: str, entity_type: str = None):
    """Decorator for safe database operations with error handling"""
    def decorator(func):
        async def async_wrapper(*args, **kwargs):
            try:
                return await func(*args, **kwargs)
            except Exception as e:
                logger.error(f"Database error in {operation_name}: {str(e)}", exc_info=True)
                raise DatabaseError(operation_name, str(e), entity_type)
        
        def sync_wrapper(*args, **kwargs):
            try:
                return func(*args, **kwargs)
            except Exception as e:
                logger.error(f"Database error in {operation_name}: {str(e)}", exc_info=True)
                raise DatabaseError(operation_name, str(e), entity_type)
        
        # Return appropriate wrapper
        import asyncio
        if asyncio.iscoroutinefunction(func):
            return async_wrapper
        return sync_wrapper
    
    return decorator


# ============================================================================
# EXCEPTION HANDLERS FOR FASTAPI
# ============================================================================

def setup_exception_handlers(app):
    """Setup FastAPI exception handlers"""
    
    @app.exception_handler(IFSCeritasException)
    async def ifscms_exception_handler(request, exc: IFSCeritasException):
        """Handle IFS Celeritas custom exceptions"""
        request_id = request.headers.get("X-Request-ID", "unknown")
        logger.warning(f"Application error ({exc.error_code}): {exc.message}", extra={"request_id": request_id})
        
        return JSONResponse(
            status_code=exc.status_code,
            content=ErrorResponse.from_exception(exc, request_id)
        )
    
    @app.exception_handler(ValueError)
    async def value_error_handler(request, exc: ValueError):
        """Handle value errors"""
        request_id = request.headers.get("X-Request-ID", "unknown")
        logger.warning(f"Value error: {str(exc)}", extra={"request_id": request_id})
        
        return JSONResponse(
            status_code=status.HTTP_400_BAD_REQUEST,
            content=ErrorResponse.format_error(
                "VALUE_ERROR",
                str(exc),
                status.HTTP_400_BAD_REQUEST,
                request_id=request_id
            )
        )
    
    @app.exception_handler(Exception)
    async def generic_exception_handler(request, exc: Exception):
        """Handle all other exceptions"""
        request_id = request.headers.get("X-Request-ID", "unknown")
        logger.error(f"Unhandled exception: {str(exc)}", exc_info=True, extra={"request_id": request_id})
        
        return JSONResponse(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            content=ErrorResponse.format_error(
                "INTERNAL_ERROR",
                "An unexpected error occurred. Please contact support.",
                status.HTTP_500_INTERNAL_SERVER_ERROR,
                request_id=request_id
            )
        )
