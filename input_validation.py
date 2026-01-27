# input_validation.py - Input Validation Middleware & Utilities

from fastapi import Request, HTTPException, status
from fastapi.responses import JSONResponse
from typing import Callable, Optional, Dict, Any, List
import logging
import re

logger = logging.getLogger(__name__)


# ============================================================================
# INPUT SANITIZATION
# ============================================================================

class InputSanitizer:
    """Sanitize user inputs to prevent injection attacks and data corruption"""
    
    # Regex patterns for common validations
    PATTERNS = {
        "email": r"^[a-zA-Z0-9._%+-]+@[a-zA-Z0-9.-]+\.[a-zA-Z]{2,}$",
        "phone": r"^\+?1?\d{9,15}$",
        "url": r"^https?:\/\/.+",
        "alphanumeric": r"^[a-zA-Z0-9_-]+$",
        "numeric": r"^\d+$",
        "uuid": r"^[0-9a-f]{8}-[0-9a-f]{4}-[0-9a-f]{4}-[0-9a-f]{4}-[0-9a-f]{12}$",
    }
    
    # Characters to strip from user input
    DANGEROUS_CHARS = ['<', '>', '"', "'", '&', ';', '|', '\\']
    
    @staticmethod
    def sanitize_string(value: str, allow_special: bool = False) -> str:
        """
        Sanitize string input.
        
        Args:
            value: String to sanitize
            allow_special: If True, allow common special characters
        
        Returns:
            Sanitized string
        """
        if not isinstance(value, str):
            return str(value)
        
        # Remove leading/trailing whitespace
        value = value.strip()
        
        # Remove potentially dangerous characters (unless allowing special)
        if not allow_special:
            for char in InputSanitizer.DANGEROUS_CHARS:
                value = value.replace(char, '')
        
        # Prevent SQL injection patterns (basic check)
        dangerous_sql = ["DROP", "DELETE", "INSERT", "UPDATE", "SELECT", "--", "/*", "*/"]
        value_upper = value.upper()
        for pattern in dangerous_sql:
            if pattern in value_upper:
                # Log suspicious input
                logger.warning(f"Suspicious SQL pattern detected in input: {pattern}")
                # Remove pattern (more aggressive approach for names/strings)
                # Escape special regex characters in the pattern
                escaped_pattern = re.escape(pattern)
                value = re.sub(escaped_pattern, '', value, flags=re.IGNORECASE)
        
        return value
    
    @staticmethod
    def sanitize_number(value: Any, min_val: float = None, max_val: float = None) -> float:
        """Sanitize and validate numeric input"""
        try:
            num = float(value)
            
            if min_val is not None and num < min_val:
                raise ValueError(f"Value must be >= {min_val}")
            if max_val is not None and num > max_val:
                raise ValueError(f"Value must be <= {max_val}")
            
            return num
        except (TypeError, ValueError) as e:
            raise ValueError(f"Invalid numeric value: {str(e)}")
    
    @staticmethod
    def sanitize_dict(data: Dict[str, Any], allowed_keys: Optional[List[str]] = None) -> Dict[str, Any]:
        """
        Sanitize dictionary input.
        
        Args:
            data: Dictionary to sanitize
            allowed_keys: If provided, only keep these keys (whitelist approach)
        
        Returns:
            Sanitized dictionary
        """
        if allowed_keys:
            # Whitelist approach - only allow specified keys
            return {k: data[k] for k in allowed_keys if k in data}
        
        # Sanitize all values
        sanitized = {}
        for key, value in data.items():
            if isinstance(value, str):
                sanitized[key] = InputSanitizer.sanitize_string(value)
            elif isinstance(value, dict):
                sanitized[key] = InputSanitizer.sanitize_dict(value)
            elif isinstance(value, list):
                sanitized[key] = [
                    InputSanitizer.sanitize_string(v) if isinstance(v, str) else v
                    for v in value
                ]
            else:
                sanitized[key] = value
        
        return sanitized
    
    @staticmethod
    def validate_pattern(value: str, pattern_name: str) -> bool:
        """Validate string matches a known pattern"""
        if pattern_name not in InputSanitizer.PATTERNS:
            raise ValueError(f"Unknown pattern: {pattern_name}")
        
        pattern = InputSanitizer.PATTERNS[pattern_name]
        return bool(re.match(pattern, value, re.IGNORECASE))


# ============================================================================
# QUERY PARAMETER VALIDATION
# ============================================================================

class QueryParamValidator:
    """Validate and sanitize query parameters"""
    
    @staticmethod
    def validate_pagination(skip: int = 0, limit: int = 100) -> tuple:
        """
        Validate pagination parameters.
        
        Returns:
            Tuple of (skip, limit) with safe values
        """
        from error_handling import ValidationError
        
        # Validate skip
        if skip < 0:
            raise ValidationError("skip", "Must be >= 0", skip)
        
        # Validate limit
        if limit < 1:
            raise ValidationError("limit", "Must be >= 1", limit)
        if limit > 1000:
            # Cap at 1000 to prevent resource exhaustion
            logger.warning(f"Limit capped at 1000, requested: {limit}")
            limit = 1000
        
        return skip, limit
    
    @staticmethod
    def validate_sort(sort_field: str, allowed_fields: List[str]) -> tuple:
        """
        Validate sort parameters.
        
        Args:
            sort_field: Field to sort by (format: "field" or "-field" for desc)
            allowed_fields: List of fields allowed to sort by
        
        Returns:
            Tuple of (field_name, direction)
        """
        from error_handling import ValidationError
        
        # Handle descending order (-)
        direction = "asc"
        field = sort_field
        if sort_field.startswith("-"):
            direction = "desc"
            field = sort_field[1:]
        
        if field not in allowed_fields:
            raise ValidationError(
                "sort",
                f"Can only sort by: {', '.join(allowed_fields)}",
                sort_field
            )
        
        return field, direction
    
    @staticmethod
    def validate_filters(filters: Dict[str, Any], allowed_filters: Dict[str, str]) -> Dict[str, Any]:
        """
        Validate filter parameters.
        
        Args:
            filters: Filter dictionary from query params
            allowed_filters: Mapping of allowed filter names to validation type
                           Example: {"status": "enum:active,inactive", "min_age": "number"}
        
        Returns:
            Validated filters
        """
        from error_handling import ValidationError
        
        validated = {}
        
        for key, value in filters.items():
            if key not in allowed_filters:
                raise ValidationError("filter", f"Unknown filter: {key}")
            
            validation_type = allowed_filters[key]
            
            # Enum validation
            if validation_type.startswith("enum:"):
                allowed_values = validation_type.split(":")[1].split(",")
                if value not in allowed_values:
                    raise ValidationError(key, f"Must be one of: {', '.join(allowed_values)}", value)
            
            # Number validation
            elif validation_type == "number":
                try:
                    validated[key] = float(value)
                except ValueError:
                    raise ValidationError(key, "Must be a valid number", value)
            
            # String validation
            elif validation_type == "string":
                validated[key] = InputSanitizer.sanitize_string(value)
            
            # Date validation
            elif validation_type == "date":
                from datetime import datetime
                try:
                    datetime.fromisoformat(value)
                    validated[key] = value
                except ValueError:
                    raise ValidationError(key, "Must be ISO format date (YYYY-MM-DD)", value)
        
        return validated


# ============================================================================
# REQUEST BODY VALIDATION
# ============================================================================

class RequestValidator:
    """Validate request bodies and data models"""
    
    @staticmethod
    def validate_required_fields(data: Dict[str, Any], required_fields: List[str]) -> Dict[str, Any]:
        """
        Check that all required fields are present.
        
        Args:
            data: Request data dictionary
            required_fields: List of field names that must be present
        
        Raises:
            ValidationError if any required field is missing or empty
        """
        from error_handling import ValidationError
        
        missing_fields = []
        for field in required_fields:
            if field not in data or data[field] is None or (isinstance(data[field], str) and not data[field].strip()):
                missing_fields.append(field)
        
        if missing_fields:
            raise ValidationError(
                "required_fields",
                f"Missing required fields: {', '.join(missing_fields)}"
            )
        
        return data
    
    @staticmethod
    def validate_conditional_fields(
        data: Dict[str, Any],
        conditions: Dict[str, Dict[str, List[str]]]
    ) -> Dict[str, Any]:
        """
        Validate conditional required fields.
        
        Example:
            conditions = {
                "engagement_type": {
                    "audit": ["materiality", "risk_assessment"],
                    "tax": ["tax_year"]
                }
            }
        
        This means: if engagement_type is "audit", then materiality and 
        risk_assessment are required.
        """
        from error_handling import ValidationError
        
        for condition_field, condition_rules in conditions.items():
            if condition_field in data:
                condition_value = data[condition_field]
                
                if condition_value in condition_rules:
                    required_fields = condition_rules[condition_value]
                    
                    missing = []
                    for req_field in required_fields:
                        if req_field not in data or data[req_field] is None:
                            missing.append(req_field)
                    
                    if missing:
                        raise ValidationError(
                            "conditional_fields",
                            f"When {condition_field} is '{condition_value}', "
                            f"these fields are required: {', '.join(missing)}"
                        )
        
        return data


# ============================================================================
# REQUEST VALIDATION MIDDLEWARE
# ============================================================================

class RequestValidationMiddleware:
    """
    Middleware to validate all incoming requests.
    
    Usage in main.py:
        app.add_middleware(RequestValidationMiddleware)
    """
    
    def __init__(self, app):
        self.app = app
    
    async def __call__(self, scope, receive, send):
        """Validate request before passing to handler"""
        
        # Only validate HTTP requests
        if scope["type"] != "http":
            await self.app(scope, receive, send)
            return
        
        # Check request size (prevent large uploads)
        content_length = scope.get("headers", [])
        for header_name, header_value in content_length:
            if header_name == b"content-length":
                try:
                    size = int(header_value.decode())
                    if size > 100 * 1024 * 1024:  # 100 MB limit
                        await send({
                            "type": "http.response.start",
                            "status": 413,
                            "headers": [[b"content-type", b"application/json"]],
                        })
                        await send({
                            "type": "http.response.body",
                            "body": b'{"error":{"code":"REQUEST_TOO_LARGE","message":"Request body exceeds 100MB limit"}}',
                        })
                        return
                except ValueError:
                    pass
        
        # Check for Content-Type header on POST/PUT/PATCH
        method = scope.get("method", "")
        if method in ["POST", "PUT", "PATCH"]:
            has_content_type = any(
                header_name == b"content-type" 
                for header_name, _ in scope.get("headers", [])
            )
            if not has_content_type:
                await send({
                    "type": "http.response.start",
                    "status": 400,
                    "headers": [[b"content-type", b"application/json"]],
                })
                await send({
                    "type": "http.response.body",
                    "body": b'{"error":{"code":"MISSING_HEADER","message":"Content-Type header required"}}',
                })
                return
        
        # Add request ID if not present
        headers = dict(scope.get("headers", []))
        if b"x-request-id" not in headers:
            import uuid
            scope["X-Request-ID"] = str(uuid.uuid4())
        
        # Call the next middleware/app
        await self.app(scope, receive, send)

