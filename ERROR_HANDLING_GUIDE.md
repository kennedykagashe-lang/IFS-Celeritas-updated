# ERROR_HANDLING_GUIDE.md - Implementation Guide for Error Handling & Validation

## Overview

This guide explains how to use the new error handling, validation, and rate limiting modules to make the IFS Celeritas API more robust and user-friendly.

## Modules Created

### 1. **error_handling.py**
Custom exceptions, error response formatting, and database operation wrappers.

### 2. **rate_limiting.py**
Rate limiting to prevent abuse and request timeout handling.

### 3. **input_validation.py**
Input sanitization, validation middleware, and parameter validation.

---

## Implementation Guide

### Step 1: Setup Exception Handlers in main.py

```python
from fastapi import FastAPI
from error_handling import setup_exception_handlers
from input_validation import RequestValidationMiddleware

app = FastAPI()

# Setup custom exception handlers
setup_exception_handlers(app)

# Add request validation middleware
app.add_middleware(RequestValidationMiddleware)
```

### Step 2: Using Custom Exceptions in Routes

#### Example 1: Not Found Error

```python
from fastapi import APIRouter
from sqlalchemy.orm import Session
from database import get_db
from error_handling import NotFoundError
from models import Client

router = APIRouter()

@router.get("/clients/{client_id}")
def get_client(client_id: int, db: Session = Depends(get_db)):
    client = db.query(Client).filter(Client.id == client_id).first()
    
    if not client:
        raise NotFoundError("Client", client_id)
    
    return client
```

#### Example 2: Authorization Error

```python
from error_handling import AuthorizationError
from security import has_role

@router.delete("/clients/{client_id}")
def delete_client(
    client_id: int,
    db: Session = Depends(get_db),
    current_user: User = Depends(has_role(["Partner", "Admin"]))
):
    if current_user.role not in ["Partner", "Admin"]:
        raise AuthorizationError("Only Partners and Admins can delete clients")
    
    # Perform deletion
    return {"message": "Client deleted"}
```

#### Example 3: Validation Error

```python
from error_handling import ValidationError

@router.post("/clients")
def create_client(client_data: ClientCreate, db: Session = Depends(get_db)):
    # Validate email format
    if "@" not in client_data.email:
        raise ValidationError("email", "Invalid email format")
    
    # Create and return client
    new_client = Client(**client_data.dict())
    db.add(new_client)
    db.commit()
    return new_client
```

#### Example 4: Database Error

```python
from error_handling import DatabaseError, safe_db_operation

@router.post("/clients")
@safe_db_operation("create", "Client")
def create_client(client_data: ClientCreate, db: Session = Depends(get_db)):
    try:
        new_client = Client(**client_data.dict())
        db.add(new_client)
        db.commit()
        db.refresh(new_client)
        return new_client
    except Exception as e:
        raise DatabaseError("create", str(e), "Client")
```

### Step 3: Using Field Validators

```python
from error_handling import FieldValidator

@router.post("/users")
def create_user(user_data: UserCreate, db: Session = Depends(get_db)):
    # Validate email
    email = FieldValidator.validate_email(user_data.email)
    
    # Validate name length
    name = FieldValidator.validate_length(user_data.name, "name", min_len=2, max_len=100)
    
    # Validate billing hours
    hours = FieldValidator.validate_number_range(
        user_data.hours,
        "hours",
        min_val=0.5,
        max_val=24
    )
    
    # Validate role
    role = FieldValidator.validate_enum(
        user_data.role,
        "role",
        allowed_values=["Associate", "Senior Associate", "Manager", "Partner"]
    )
    
    # Create user with validated data
    new_user = User(email=email, name=name, hours=hours, role=role)
    db.add(new_user)
    db.commit()
    return new_user
```

### Step 4: Using File Validators

```python
from fastapi import UploadFile, File
from error_handling import FileValidator

@router.post("/documents/upload")
async def upload_document(file: UploadFile = File(...), db: Session = Depends(get_db)):
    # Read file content
    content = await file.read()
    
    # Validate file size
    FileValidator.validate_file_size(len(content), "file")
    
    # Validate file type (PDF, DOCX, XLSX only)
    FileValidator.validate_file_type(
        file.filename,
        "file",
        allowed_types=["pdf", "docx", "xlsx"]
    )
    
    # Validate file content (check magic bytes)
    FileValidator.validate_file_content(content, file.filename, "file")
    
    # Save file to database or storage
    document = Document(filename=file.filename, content=content)
    db.add(document)
    db.commit()
    
    return {"filename": file.filename, "size": len(content)}
```

### Step 5: Implementing Rate Limiting

#### Option A: Simple Rate Limit on Single Route

```python
from fastapi import Request, Depends
from rate_limiting import check_rate_limit

@router.post("/auth/token")
async def login(
    credentials: LoginSchema,
    request: Request,
    rate_limit_info = Depends(
        lambda req: check_rate_limit(req, "auth.login")
    )
):
    # Perform authentication
    token = generate_token(credentials)
    
    return {
        "access_token": token,
        "token_type": "bearer",
        "X-RateLimit-Remaining": rate_limit_info["remaining"],
        "X-RateLimit-Reset": rate_limit_info["reset"]
    }
```

#### Option B: Rate Limit Based on User Role

```python
@router.post("/reports/generate")
async def generate_report(
    request: Request,
    current_user: User = Depends(has_role(["Partner", "Manager"])),
    rate_limit_info = Depends(
        lambda req: check_rate_limit(
            req,
            "reports.generate",
            user_role=current_user.role,
            user_id=current_user.id
        )
    )
):
    # Generate report
    report = generate_audit_report()
    
    return report
```

### Step 6: Handling Request Timeouts

```python
from rate_limiting import RequestTimeout

@router.get("/heavy-computation")
async def heavy_computation():
    try:
        # Execute with timeout
        result = await RequestTimeout.execute_with_timeout(
            perform_heavy_computation(),
            timeout_type="slow"  # 120 seconds
        )
        return result
    except TimeoutError as e:
        # Handle timeout gracefully
        return {"error": str(e), "message": "Request took too long"}
```

### Step 7: Input Validation & Sanitization

```python
from input_validation import (
    InputSanitizer,
    QueryParamValidator,
    RequestValidator
)

@router.get("/clients")
def list_clients(
    skip: int = 0,
    limit: int = 100,
    sort: str = "name",
    status: Optional[str] = None,
    db: Session = Depends(get_db)
):
    # Validate pagination
    skip, limit = QueryParamValidator.validate_pagination(skip, limit)
    
    # Validate sort
    field, direction = QueryParamValidator.validate_sort(
        sort,
        allowed_fields=["name", "created_at", "email"]
    )
    
    # Validate filters
    filters = QueryParamValidator.validate_filters(
        {"status": status} if status else {},
        {"status": "enum:active,inactive,archived"}
    )
    
    # Sanitize and build query
    query = db.query(Client)
    
    # Apply filters
    if "status" in filters:
        query = query.filter(Client.status == filters["status"])
    
    # Apply sorting
    if direction == "desc":
        query = query.order_by(getattr(Client, field).desc())
    else:
        query = query.order_by(getattr(Client, field).asc())
    
    # Apply pagination
    clients = query.offset(skip).limit(limit).all()
    
    return clients

@router.post("/clients")
def create_client(client_data: ClientCreate, db: Session = Depends(get_db)):
    # Validate required fields
    data = RequestValidator.validate_required_fields(
        client_data.dict(),
        required_fields=["name", "email", "phone"]
    )
    
    # Sanitize string inputs
    data["name"] = InputSanitizer.sanitize_string(data["name"])
    data["email"] = InputSanitizer.sanitize_string(data["email"])
    
    # Validate email format
    if not InputSanitizer.validate_pattern(data["email"], "email"):
        raise ValidationError("email", "Invalid email format")
    
    # Create client
    new_client = Client(**data)
    db.add(new_client)
    db.commit()
    
    return new_client
```

### Step 8: Conditional Field Validation

```python
@router.post("/engagements")
def create_engagement(
    engagement_data: EngagementCreate,
    db: Session = Depends(get_db)
):
    data = engagement_data.dict()
    
    # Validate conditional fields
    RequestValidator.validate_conditional_fields(
        data,
        conditions={
            "service_type": {
                "audit": ["materiality_threshold", "risk_assessment"],
                "tax": ["tax_year", "entity_type"],
                "accounting": ["accounting_standards"]
            }
        }
    )
    
    # Create engagement
    new_engagement = Engagement(**data)
    db.add(new_engagement)
    db.commit()
    
    return new_engagement
```

---

## Error Response Format

All errors follow a consistent format:

```json
{
  "error": {
    "code": "VALIDATION_ERROR",
    "message": "User-friendly error message",
    "details": {
      "field": "email",
      "value": "invalid@"
    },
    "timestamp": "2025-11-27T10:30:00.000000",
    "request_id": "550e8400-e29b-41d4-a716-446655440000",
    "status_code": 422
  }
}
```

### Error Codes

| Code | HTTP Status | Meaning |
|------|-------------|---------|
| VALIDATION_ERROR | 422 | Field validation failed |
| DATABASE_ERROR | 500 | Database operation failed |
| AUTH_ERROR | 401 | Authentication failed |
| AUTHORIZATION_ERROR | 403 | Insufficient permissions |
| NOT_FOUND | 404 | Resource not found |
| CONFLICT | 409 | Resource conflict (duplicate, constraint) |
| RATE_LIMIT | 429 | Rate limit exceeded |
| FILE_UPLOAD_ERROR | 400 | File upload validation failed |
| TIMEOUT | 504 | Request timed out |

---

## Rate Limiting Configuration

Customize rate limits in `rate_limiting.py`:

```python
class RateLimitConfig:
    ENDPOINTS = {
        "auth.login": {"max_requests": 5, "time_window": 60},
        "reports.generate": {"max_requests": 10, "time_window": 300},
        # Add more as needed
    }
    
    PREMIUM = {"max_requests": 500, "time_window": 60}
    ADMIN = {"max_requests": 10000, "time_window": 60}
```

---

## Database Operation Best Practices

### Pattern 1: Try-Catch with Rollback

```python
try:
    new_client = Client(**data)
    db.add(new_client)
    db.commit()
    db.refresh(new_client)
    return new_client
except Exception as e:
    db.rollback()
    logger.error(f"Failed to create client: {str(e)}")
    raise DatabaseError("create", str(e), "Client")
```

### Pattern 2: Using Context Manager

```python
from contextlib import contextmanager

@contextmanager
def get_safe_session():
    session = SessionLocal()
    try:
        yield session
        session.commit()
    except Exception as e:
        session.rollback()
        logger.error(f"Database error: {str(e)}")
        raise DatabaseError("operation", str(e))
    finally:
        session.close()

# Usage:
with get_safe_session() as db:
    client = Client(**data)
    db.add(client)
```

---

## Testing the Implementation

### Test 1: Validation Error

```bash
curl -X POST http://localhost:8000/api/v1/clients \
  -H "Content-Type: application/json" \
  -d '{"name": "", "email": "invalid"}' \

# Response:
# {
#   "error": {
#     "code": "VALIDATION_ERROR",
#     "message": "Validation failed for field 'email': Invalid email format",
#     "status_code": 422
#   }
# }
```

### Test 2: Rate Limiting

```bash
# Make multiple requests rapidly
for i in {1..10}; do
  curl -X POST http://localhost:8000/api/v1/auth/token \
    -H "Content-Type: application/json" \
    -d '{"email": "test@test.com", "password": "wrong"}'
done

# Response after limit exceeded:
# {
#   "error": {
#     "code": "RATE_LIMIT",
#     "message": "Rate limit exceeded. Please try again later.",
#     "status_code": 429
#   }
# }
```

### Test 3: File Upload Validation

```bash
curl -X POST http://localhost:8000/api/v1/documents/upload \
  -F "file=@large_file.bin" \

# Response if file too large:
# {
#   "error": {
#     "code": "FILE_UPLOAD_ERROR",
#     "message": "File upload failed: File size exceeds 50MB limit",
#     "status_code": 400
#   }
# }
```

---

## Next Steps

1. **Integrate modules into main.py** - Add exception handlers and middleware
2. **Update existing routes** - Add error handling and validation
3. **Add logging** - Configure structured logging
4. **Implement caching** - Add Redis for rate limiter persistence
5. **Create tests** - Write unit tests for validation and error handling

---

## Summary

This error handling and validation system provides:

✅ **Robustness**: Comprehensive error handling across all layers
✅ **Security**: Input sanitization and SQL injection prevention
✅ **User-Friendliness**: Clear, consistent error messages
✅ **Performance**: Request timeout handling and rate limiting
✅ **Maintainability**: Reusable validators and error types
✅ **Debugging**: Request IDs and structured logging
