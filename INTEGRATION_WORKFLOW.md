# INTEGRATION_WORKFLOW.md - Step-by-Step Integration Guide

## Complete Integration Workflow

Follow these steps to integrate the error handling and validation system into your IFS Celeritas API.

---

## Phase 1: Setup (30 minutes)

### Step 1.1: Verify Files Created

Confirm these files exist in your workspace:
```
error_handling.py          ✓
rate_limiting.py           ✓
input_validation.py        ✓
ERROR_HANDLING_GUIDE.md    ✓
TESTING_GUIDE.md           ✓
QUICK_REFERENCE.md         ✓
```

### Step 1.2: Update main.py

Open `main.py` and add these imports at the top (after existing imports):

```python
import logging
import asyncio
from error_handling import setup_exception_handlers
from input_validation import RequestValidationMiddleware
from rate_limiting import global_rate_limiter
```

### Step 1.3: Configure Logging

Add logging configuration after imports:

```python
logging.basicConfig(
    level=logging.INFO,
    format='%(asctime)s - %(name)s - %(levelname)s - %(message)s'
)
logger = logging.getLogger(__name__)
```

### Step 1.4: Setup Exception Handlers

After creating the FastAPI app, add:

```python
app = FastAPI(
    title="IFS Celeritas Management API",
    description="RESTful API system for a professional audit firm.",
    version="v1",
    lifespan=lifespan,
)

# IMPORTANT: Add these two lines
setup_exception_handlers(app)
app.add_middleware(RequestValidationMiddleware)
```

### Step 1.5: Add Rate Limiter Cleanup

Update the lifespan function in main.py:

```python
async def cleanup_rate_limiter():
    """Periodic cleanup of rate limiter"""
    while True:
        await asyncio.sleep(300)  # 5 minutes
        global_rate_limiter.cleanup()
        logger.debug("Rate limiter cleanup completed")

@asynccontextmanager
async def lifespan(app: FastAPI):
    # Startup
    try:
        Base.metadata.create_all(bind=engine)
        with SessionLocal() as db:
            create_initial_admin_user(db)
        print("IFS-CMS API Backend started successfully. Database initialized.")
        
        # Start cleanup task
        cleanup_task = asyncio.create_task(cleanup_rate_limiter())
        
    except Exception as e:
        logger.error(f"ERROR during lifespan startup: {e}", exc_info=True)
        raise
    
    yield
    
    # Shutdown
    if 'cleanup_task' in locals():
        cleanup_task.cancel()
        try:
            await cleanup_task
        except asyncio.CancelledError:
            pass
```

### Step 1.6: Test Integration

Run the API:
```bash
python -m uvicorn main:app --reload
```

Verify no import errors occur. Check console for:
```
IFS-CMS API Backend started successfully. Database initialized.
```

---

## Phase 2: Update Authentication Route (30 minutes)

### Step 2.1: Update auth.py

Open `auth.py` and replace the login endpoint:

```python
from fastapi import Request, Depends
from error_handling import (
    AuthenticationError,
    DatabaseError,
    FieldValidator,
    ValidationError
)
from input_validation import InputSanitizer
from rate_limiting import check_rate_limit

@router.post("/token", response_model=TokenSchema)
async def login(
    credentials: LoginSchema,
    request: Request,
    db: Session = Depends(get_db),
    rate_limit_info = Depends(lambda req: check_rate_limit(req, "auth.login"))
):
    """
    Login endpoint with error handling and rate limiting.
    
    Rate limited to 5 attempts per 60 seconds to prevent brute force attacks.
    """
    try:
        # Validate email format
        email = FieldValidator.validate_email(credentials.email)
        
        # Sanitize email (lowercase)
        email = InputSanitizer.sanitize_string(email).lower()
        
        # Query user from database
        user = db.query(User).filter(User.email == email).first()
        
        if not user:
            raise AuthenticationError("Invalid email or password")
        
        # Verify password
        if not verify_password(credentials.password, user.password_hash):
            raise AuthenticationError("Invalid email or password")
        
        # Create JWT token
        token = create_access_token(
            data={"email": user.email, "role": user.role},
            expires_delta=timedelta(minutes=30)
        )
        
        return {
            "access_token": token,
            "token_type": "bearer",
            "expires_in": 1800  # 30 minutes in seconds
        }
        
    except ValidationError:
        raise
    except AuthenticationError:
        raise
    except Exception as e:
        logger.error(f"Login error: {str(e)}", exc_info=True)
        raise DatabaseError("login", str(e), "User")
```

### Step 2.2: Test Login Endpoint

```bash
# Valid login
curl -X POST http://localhost:8000/api/v1/auth/token \
  -H "Content-Type: application/json" \
  -d '{"email": "admin@ifscms.local", "password": "admin123"}'

# Invalid email
curl -X POST http://localhost:8000/api/v1/auth/token \
  -H "Content-Type: application/json" \
  -d '{"email": "invalid", "password": "password"}'

# Rate limiting (make 6 requests rapidly)
for i in {1..6}; do
  curl -X POST http://localhost:8000/api/v1/auth/token \
    -H "Content-Type: application/json" \
    -d '{"email": "test@example.com", "password": "wrong"}'
done
```

Expected results:
- ✅ Valid login returns token
- ✅ Invalid email returns 422 VALIDATION_ERROR
- ✅ 6th request returns 429 RATE_LIMIT

---

## Phase 3: Update Client Management (30 minutes)

### Step 3.1: Update clients.py

Open `clients.py` and update the POST endpoint:

```python
from fastapi import Query
from error_handling import (
    NotFoundError,
    AuthorizationError,
    ConflictError,
    DatabaseError,
    FieldValidator,
    ValidationError
)
from input_validation import (
    InputSanitizer,
    QueryParamValidator,
    RequestValidator
)

@router.post("", response_model=ClientOut)
def create_client(
    client_data: ClientCreate,
    db: Session = Depends(get_db),
    current_user: User = Depends(has_role(["Partner", "Manager"]))
):
    """
    Create new client with comprehensive validation.
    """
    try:
        # Convert to dict
        data = client_data.dict()
        
        # Validate required fields
        data = RequestValidator.validate_required_fields(
            data,
            required_fields=["name", "email"]
        )
        
        # Validate email format
        email = FieldValidator.validate_email(data["email"])
        data["email"] = email
        
        # Sanitize string inputs
        data["name"] = InputSanitizer.sanitize_string(data["name"])
        data["email"] = email.lower()
        
        # Validate name length
        name = FieldValidator.validate_length(data["name"], "name", min_len=2, max_len=100)
        data["name"] = name
        
        # Check for duplicate email
        existing = db.query(Client).filter(
            Client.email == data["email"],
            Client.is_deleted == False
        ).first()
        
        if existing:
            raise ConflictError(
                f"Client with email '{data['email']}' already exists",
                {"field": "email", "value": data["email"]}
            )
        
        # Create client
        new_client = Client(**data, created_by=current_user.id)
        db.add(new_client)
        db.commit()
        db.refresh(new_client)
        
        logger.info(f"Client created: {new_client.id} by {current_user.email}")
        return new_client
        
    except (ValidationError, ConflictError):
        raise
    except Exception as e:
        db.rollback()
        logger.error(f"Error creating client: {str(e)}", exc_info=True)
        raise DatabaseError("create", str(e), "Client")

@router.get("", response_model=list[ClientOut])
def list_clients(
    skip: int = Query(0, ge=0),
    limit: int = Query(100, ge=1, le=1000),
    sort: str = Query("name"),
    db: Session = Depends(get_db),
    current_user: User = Depends(has_role(["Partner", "Manager", "Senior Associate"]))
):
    """
    List all clients with pagination and sorting.
    """
    # Validate pagination
    skip, limit = QueryParamValidator.validate_pagination(skip, limit)
    
    # Validate sort
    field, direction = QueryParamValidator.validate_sort(
        sort,
        allowed_fields=["name", "email", "created_at", "id"]
    )
    
    # Build query
    query = db.query(Client).filter(Client.is_deleted == False)
    
    # Apply sorting
    if direction == "desc":
        query = query.order_by(getattr(Client, field).desc())
    else:
        query = query.order_by(getattr(Client, field).asc())
    
    # Apply pagination
    clients = query.offset(skip).limit(limit).all()
    
    return clients

@router.get("/{client_id}", response_model=ClientOut)
def get_client(
    client_id: int,
    db: Session = Depends(get_db),
    current_user: User = Depends(has_role(["Partner", "Manager", "Senior Associate"]))
):
    """
    Get specific client by ID.
    """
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
    """
    Soft delete a client. Only Partners can delete.
    """
    if current_user.role != "Partner":
        raise AuthorizationError("Only Partners can delete clients")
    
    client = db.query(Client).filter(Client.id == client_id).first()
    
    if not client:
        raise NotFoundError("Client", client_id)
    
    try:
        client.is_deleted = True
        db.commit()
        logger.info(f"Client deleted: {client_id} by {current_user.email}")
        return {"message": f"Client {client_id} deleted successfully"}
    except Exception as e:
        db.rollback()
        logger.error(f"Error deleting client: {str(e)}", exc_info=True)
        raise DatabaseError("delete", str(e), "Client")
```

### Step 3.2: Test Client Endpoints

```bash
# Get token first
TOKEN=$(curl -s -X POST http://localhost:8000/api/v1/auth/token \
  -H "Content-Type: application/json" \
  -d '{"email": "admin@ifscms.local", "password": "admin123"}' | jq -r '.access_token')

# Create client (valid)
curl -X POST http://localhost:8000/api/v1/clients \
  -H "Authorization: Bearer $TOKEN" \
  -H "Content-Type: application/json" \
  -d '{
    "name": "Acme Corporation",
    "email": "contact@acme.com",
    "phone": "+1234567890"
  }'

# Create client (invalid email)
curl -X POST http://localhost:8000/api/v1/clients \
  -H "Authorization: Bearer $TOKEN" \
  -H "Content-Type: application/json" \
  -d '{
    "name": "Bad Corp",
    "email": "invalid-email"
  }'

# List clients with pagination
curl -X GET "http://localhost:8000/api/v1/clients?skip=0&limit=10&sort=name" \
  -H "Authorization: Bearer $TOKEN"

# Get specific client
curl -X GET http://localhost:8000/api/v1/clients/1 \
  -H "Authorization: Bearer $TOKEN"

# Try to delete as non-Partner (should fail)
curl -X DELETE http://localhost:8000/api/v1/clients/1 \
  -H "Authorization: Bearer $PARTNER_TOKEN"
```

---

## Phase 4: Testing (30 minutes)

### Step 4.1: Run Unit Tests

Create `tests/test_validation.py`:

```python
import pytest
from error_handling import FieldValidator, ValidationError

def test_email_validation():
    # Valid email
    assert FieldValidator.validate_email("user@example.com") == "user@example.com"
    
    # Invalid email
    with pytest.raises(ValidationError):
        FieldValidator.validate_email("invalid")

def test_length_validation():
    # Valid length
    assert FieldValidator.validate_length("test", "name", min_len=2, max_len=10) == "test"
    
    # Too short
    with pytest.raises(ValidationError):
        FieldValidator.validate_length("a", "name", min_len=2)
```

Run tests:
```bash
pytest tests/test_validation.py -v
```

### Step 4.2: API Integration Tests

Create `tests/integration/test_clients.py`:

```python
from fastapi.testclient import TestClient
from main import app

client = TestClient(app)

def test_create_client_validation():
    # Get token
    response = client.post("/api/v1/auth/token", json={
        "email": "admin@ifscms.local",
        "password": "admin123"
    })
    token = response.json()["access_token"]
    
    # Create client with invalid email
    response = client.post(
        "/api/v1/clients",
        json={"name": "Test", "email": "invalid"},
        headers={"Authorization": f"Bearer {token}"}
    )
    
    assert response.status_code == 422
    assert response.json()["error"]["code"] == "VALIDATION_ERROR"

def test_create_duplicate_client():
    # Create first client
    response = client.post("/api/v1/clients", json={
        "name": "Test Corp",
        "email": "test@corp.com"
    })
    
    # Try to create duplicate
    response = client.post("/api/v1/clients", json={
        "name": "Test Corp 2",
        "email": "test@corp.com"
    })
    
    assert response.status_code == 409
    assert response.json()["error"]["code"] == "CONFLICT"
```

Run tests:
```bash
pytest tests/integration/test_clients.py -v
```

---

## Phase 5: Monitoring & Logging (20 minutes)

### Step 5.1: Setup Error Logging

Create `logging_config.py`:

```python
import logging.config

LOGGING_CONFIG = {
    "version": 1,
    "disable_existing_loggers": False,
    "formatters": {
        "standard": {
            "format": "%(asctime)s [%(levelname)s] %(name)s: %(message)s"
        },
        "detailed": {
            "format": "%(asctime)s [%(levelname)s] %(name)s - %(pathname)s:%(lineno)d - %(message)s"
        },
    },
    "handlers": {
        "default": {
            "level": "INFO",
            "class": "logging.StreamHandler",
            "formatter": "standard",
        },
        "file": {
            "level": "ERROR",
            "class": "logging.FileHandler",
            "filename": "errors.log",
            "formatter": "detailed",
        },
    },
    "loggers": {
        "": {
            "handlers": ["default", "file"],
            "level": "INFO",
            "propagate": True
        }
    }
}

logging.config.dictConfig(LOGGING_CONFIG)
```

Use in main.py:
```python
from logging_config import LOGGING_CONFIG
import logging.config

logging.config.dictConfig(LOGGING_CONFIG)
```

### Step 5.2: Monitor Error Logs

```bash
# Watch error logs in real-time
tail -f errors.log

# Search for specific error codes
grep "VALIDATION_ERROR" errors.log
grep "DATABASE_ERROR" errors.log
grep "RATE_LIMIT" errors.log
```

---

## Phase 6: Deployment Checklist (10 minutes)

### Step 6.1: Pre-Deployment

- [ ] All unit tests pass
- [ ] All integration tests pass
- [ ] No import errors
- [ ] Error handling integrated into main.py
- [ ] Rate limiting configured
- [ ] Logging setup complete
- [ ] Documentation reviewed

### Step 6.2: Production Configuration

Update rate limits for production in `rate_limiting.py`:

```python
class RateLimitConfig:
    ENDPOINTS = {
        "auth.login": {"max_requests": 5, "time_window": 60},
        "auth.register": {"max_requests": 3, "time_window": 3600},
        "reports.generate": {"max_requests": 5, "time_window": 300},  # Stricter for production
        # ... other endpoints
    }
```

### Step 6.3: Deploy

```bash
# Build and test
python -m uvicorn main:app --host 0.0.0.0 --port 8000

# Monitor logs
tail -f errors.log
```

---

## Summary

### Phases Completed
✅ Phase 1: Setup (main.py integration)
✅ Phase 2: Auth endpoint updates
✅ Phase 3: Client endpoint updates
✅ Phase 4: Testing
✅ Phase 5: Logging & monitoring
✅ Phase 6: Deployment

### Time Investment
Total: ~2 hours for complete integration

### Outcomes
- ✅ Comprehensive error handling
- ✅ Input validation & sanitization
- ✅ Rate limiting on critical endpoints
- ✅ Structured error responses
- ✅ Request tracking with IDs
- ✅ Detailed error logging

---

## Next Steps

1. **Update remaining routes** (use client.py as template)
2. **Configure alert rules** for critical errors
3. **Setup error tracking** (e.g., Sentry)
4. **Implement distributed rate limiting** with Redis (optional)
5. **Create dashboards** for error monitoring
6. **Document custom error codes** specific to your domain

---

## Support & Troubleshooting

**Issue**: Import errors when starting app
**Solution**: Verify all three modules (error_handling.py, rate_limiting.py, input_validation.py) are in workspace root

**Issue**: Rate limiting not working
**Solution**: Ensure `check_rate_limit` dependency is in route signature

**Issue**: Validation errors not showing
**Solution**: Verify exception handler is registered with `setup_exception_handlers(app)`

**Issue**: Logs not appearing
**Solution**: Check logging configuration and verify file permissions

For more help, refer to:
- ERROR_HANDLING_GUIDE.md - Implementation details
- QUICK_REFERENCE.md - Quick lookup
- TESTING_GUIDE.md - Testing examples
