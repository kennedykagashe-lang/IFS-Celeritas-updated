# QUICK_REFERENCE.md - Error Handling & Validation Quick Reference

## Files Created

| File | Purpose |
|------|---------|
| `error_handling.py` | Custom exceptions, error formatting, database operation wrappers |
| `rate_limiting.py` | Rate limiting, request throttling, timeout handling |
| `input_validation.py` | Input sanitization, validation middleware, parameter validators |
| `ERROR_HANDLING_GUIDE.md` | Comprehensive implementation guide |
| `MAIN_INTEGRATION_EXAMPLES.py` | Examples of integrating with main.py |
| `TESTING_GUIDE.md` | Unit, integration, and API testing examples |

---

## Quick Usage Examples

### 1. Raise Validation Error

```python
from error_handling import ValidationError

raise ValidationError("email", "Invalid email format", "user@invalid")
```

### 2. Raise Not Found Error

```python
from error_handling import NotFoundError

if not user:
    raise NotFoundError("User", user_id)
```

### 3. Validate Email

```python
from error_handling import FieldValidator

email = FieldValidator.validate_email(user_data.email)
```

### 4. Validate Number Range

```python
hours = FieldValidator.validate_number_range(
    value=8.5,
    field_name="hours",
    min_val=0.5,
    max_val=24
)
```

### 5. Validate File Size

```python
from error_handling import FileValidator

FileValidator.validate_file_size(len(file_content), "file", max_size=50*1024*1024)
```

### 6. Check Rate Limit

```python
from rate_limiting import check_rate_limit

rate_limit_info = await check_rate_limit(
    request=request,
    endpoint_name="auth.login"
)
```

### 7. Execute with Timeout

```python
from rate_limiting import RequestTimeout

result = await RequestTimeout.execute_with_timeout(
    heavy_computation(),
    timeout_type="slow"  # 120 seconds
)
```

### 8. Sanitize Input

```python
from input_validation import InputSanitizer

safe_input = InputSanitizer.sanitize_string(user_input)
```

### 9. Validate Query Parameters

```python
from input_validation import QueryParamValidator

skip, limit = QueryParamValidator.validate_pagination(skip=0, limit=100)
```

### 10. Validate Conditional Fields

```python
from input_validation import RequestValidator

RequestValidator.validate_conditional_fields(
    data,
    conditions={
        "engagement_type": {
            "audit": ["materiality", "risk_assessment"],
            "tax": ["tax_year"]
        }
    }
)
```

---

## Common Error Codes

| Code | HTTP Status | Cause | Solution |
|------|-------------|-------|----------|
| VALIDATION_ERROR | 422 | Field validation failed | Check field values and format |
| NOT_FOUND | 404 | Resource doesn't exist | Verify resource ID |
| AUTHORIZATION_ERROR | 403 | Insufficient permissions | Check user role |
| AUTH_ERROR | 401 | Authentication failed | Provide valid credentials |
| DATABASE_ERROR | 500 | Database operation failed | Check database connectivity |
| CONFLICT | 409 | Duplicate or constraint violation | Use unique values |
| RATE_LIMIT | 429 | Too many requests | Wait before retrying (see retry_after) |
| FILE_UPLOAD_ERROR | 400 | File validation failed | Check file size and type |
| TIMEOUT | 504 | Request timeout | Try again or use simpler operation |

---

## Rate Limiting Configuration

### Default Limits

```python
# In rate_limiting.py
ENDPOINTS = {
    "auth.login": {"max_requests": 5, "time_window": 60},
    "auth.register": {"max_requests": 3, "time_window": 3600},
    "reports.generate": {"max_requests": 10, "time_window": 300},
    ...
}

DEFAULT = {"max_requests": 100, "time_window": 60}
PREMIUM = {"max_requests": 500, "time_window": 60}
ADMIN = {"max_requests": 10000, "time_window": 60}
```

### Customize for Endpoint

```python
# In route handler
rate_limit_info = await check_rate_limit(
    request,
    endpoint_name="custom.endpoint",
    user_role=current_user.role  # Uses ADMIN limit if Admin
)
```

---

## File Upload Limits

| Type | Max Size | Allowed Extensions |
|------|----------|-------------------|
| General | 50 MB | pdf, doc, docx, xls, xlsx, csv, txt, jpg, png, gif, zip |
| Images | 10 MB | jpg, png, gif |
| Documents | 50 MB | pdf, docx, xlsx |

---

## Request Response Headers

```
X-RateLimit-Limit: 100
X-RateLimit-Remaining: 95
X-RateLimit-Reset: 1234567890
X-Request-ID: 550e8400-e29b-41d4-a716-446655440000
```

---

## Integration Checklist

- [ ] Import error_handling module
- [ ] Import rate_limiting module
- [ ] Import input_validation module
- [ ] Call `setup_exception_handlers(app)` in main.py
- [ ] Add `RequestValidationMiddleware` to app
- [ ] Add validation to route handlers
- [ ] Add rate limiting to sensitive endpoints
- [ ] Configure rate limits for your endpoints
- [ ] Add tests for error handling
- [ ] Test file upload validation
- [ ] Test rate limiting behavior
- [ ] Document custom error codes (if any)
- [ ] Setup structured logging

---

## Example Route with All Features

```python
from fastapi import APIRouter, Depends, Request
from sqlalchemy.orm import Session
from database import get_db
from models import Client, User
from schemas import ClientCreate, ClientOut
from error_handling import (
    NotFoundError, AuthorizationError, ConflictError,
    DatabaseError, FieldValidator, ValidationError
)
from input_validation import InputSanitizer, RequestValidator
from rate_limiting import check_rate_limit
from security import has_role

router = APIRouter()

@router.post("", response_model=ClientOut)
async def create_client(
    request: Request,
    client_data: ClientCreate,
    db: Session = Depends(get_db),
    current_user: User = Depends(has_role(["Partner", "Manager"])),
    rate_limit_info = Depends(lambda req: check_rate_limit(req, "clients.create"))
):
    """Create new client with comprehensive validation and error handling"""
    
    try:
        # Validate required fields
        data = RequestValidator.validate_required_fields(
            client_data.dict(),
            required_fields=["name", "email"]
        )
        
        # Validate email format
        email = FieldValidator.validate_email(data["email"])
        data["email"] = email
        
        # Sanitize string inputs
        data["name"] = InputSanitizer.sanitize_string(data["name"])
        
        # Validate name length
        name = FieldValidator.validate_length(data["name"], "name", min_len=2, max_len=100)
        data["name"] = name
        
        # Check for duplicate
        existing = db.query(Client).filter(Client.email == email).first()
        if existing:
            raise ConflictError(f"Client with email '{email}' already exists")
        
        # Create client
        new_client = Client(**data, created_by=current_user.id)
        db.add(new_client)
        db.commit()
        db.refresh(new_client)
        
        return new_client
    
    except ValidationError:
        raise
    except ConflictError:
        raise
    except Exception as e:
        db.rollback()
        raise DatabaseError("create", str(e), "Client")

@router.get("/{client_id}", response_model=ClientOut)
def get_client(
    client_id: int,
    db: Session = Depends(get_db),
    current_user: User = Depends(has_role(["Partner", "Manager", "Senior Associate"]))
):
    """Get client with error handling"""
    
    client = db.query(Client).filter(
        Client.id == client_id,
        Client.is_deleted == False
    ).first()
    
    if not client:
        raise NotFoundError("Client", client_id)
    
    return client

@router.delete("/{client_id}")
def delete_client(
    client_id: int,
    db: Session = Depends(get_db),
    current_user: User = Depends(has_role(["Partner"]))
):
    """Delete client (Partners only)"""
    
    if current_user.role != "Partner":
        raise AuthorizationError("Only Partners can delete clients")
    
    client = db.query(Client).filter(Client.id == client_id).first()
    
    if not client:
        raise NotFoundError("Client", client_id)
    
    try:
        client.is_deleted = True
        db.commit()
        return {"message": f"Client {client_id} deleted"}
    except Exception as e:
        db.rollback()
        raise DatabaseError("delete", str(e), "Client")
```

---

## Debugging Tips

### Check Error Response Format

```python
# All errors return this structure:
{
    "error": {
        "code": "ERROR_CODE",
        "message": "User-friendly message",
        "details": {},  # Additional context
        "timestamp": "2025-11-27T10:30:00.000000",
        "request_id": "550e8400-e29b-41d4-a716-446655440000",
        "status_code": 400
    }
}
```

### Enable Debug Logging

```python
# In main.py
import logging

logging.basicConfig(
    level=logging.DEBUG,
    format='%(asctime)s - %(name)s - %(levelname)s - %(message)s'
)
```

### Check Request ID

All responses include `X-Request-ID` header - use this to correlate logs:

```bash
curl -v http://localhost:8000/api/v1/status
# Look for: < X-Request-ID: 550e8400-e29b-41d4-a716-446655440000
```

---

## Performance Considerations

1. **Rate Limiting**: Uses in-memory storage (fine for single server)
   - For distributed systems, use Redis: `pip install redis`
   - Consider implementing persistent rate limiter

2. **Input Sanitization**: O(n) complexity where n = input size
   - Minimal performance impact for typical inputs
   - Consider caching for repeated inputs

3. **File Validation**: Checks file signatures (magic bytes)
   - Adds small I/O overhead
   - Security benefit outweighs cost

---

## Next Steps

1. **Integrate modules into main.py**
2. **Update existing routes with validation**
3. **Run test suite**
4. **Monitor error logs**
5. **Adjust rate limits based on usage patterns**
6. **Consider adding Redis for distributed rate limiting**
7. **Setup error tracking (e.g., Sentry)**
8. **Document custom error codes**

---

## Support & Troubleshooting

### Issue: Rate limit not working

**Solution**: Ensure `check_rate_limit` is in route dependencies:
```python
rate_limit_info = Depends(lambda req: check_rate_limit(req, "endpoint.name"))
```

### Issue: File upload always fails

**Solution**: Check file extension and MIME type:
```python
FileValidator.validate_file_type(filename, "file", allowed_types=["pdf", "docx"])
```

### Issue: Validation errors not showing field names

**Solution**: Ensure ValidationError includes field_name parameter:
```python
raise ValidationError("field_name", "Error message", value)
```

### Issue: Database error doesn't show details

**Solution**: Enable logging and check logs for full error stack trace:
```python
logger.error(f"Database error: {str(e)}", exc_info=True)
```
