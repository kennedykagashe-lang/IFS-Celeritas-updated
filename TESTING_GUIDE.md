# TESTING_GUIDE.md - Error Handling & Validation Testing

## Testing Overview

This guide provides comprehensive testing strategies for the error handling, validation, and rate limiting systems.

---

## Unit Testing Examples

### Test 1: Field Validator Tests

```python
# tests/test_field_validation.py

import pytest
from error_handling import FieldValidator, ValidationError

class TestFieldValidator:
    
    def test_validate_email_valid(self):
        """Test valid email validation"""
        email = FieldValidator.validate_email("user@example.com")
        assert email == "user@example.com"
    
    def test_validate_email_invalid(self):
        """Test invalid email raises error"""
        with pytest.raises(ValidationError) as exc_info:
            FieldValidator.validate_email("invalid-email")
        assert exc_info.value.error_code == "VALIDATION_ERROR"
        assert "email" in exc_info.value.message
    
    def test_validate_not_empty_empty_string(self):
        """Test empty string raises error"""
        with pytest.raises(ValidationError):
            FieldValidator.validate_not_empty("", "name")
    
    def test_validate_length_too_short(self):
        """Test string too short"""
        with pytest.raises(ValidationError):
            FieldValidator.validate_length("ab", "name", min_len=3)
    
    def test_validate_length_too_long(self):
        """Test string too long"""
        with pytest.raises(ValidationError):
            FieldValidator.validate_length("a" * 101, "name", max_len=100)
    
    def test_validate_number_range_below_min(self):
        """Test number below minimum"""
        with pytest.raises(ValidationError):
            FieldValidator.validate_number_range(-5, "age", min_val=0)
    
    def test_validate_number_range_above_max(self):
        """Test number above maximum"""
        with pytest.raises(ValidationError):
            FieldValidator.validate_number_range(25, "age", max_val=24)
    
    def test_validate_enum_valid(self):
        """Test valid enum value"""
        result = FieldValidator.validate_enum(
            "Partner",
            "role",
            ["Partner", "Manager", "Associate"]
        )
        assert result == "Partner"
    
    def test_validate_enum_invalid(self):
        """Test invalid enum value"""
        with pytest.raises(ValidationError):
            FieldValidator.validate_enum(
                "InvalidRole",
                "role",
                ["Partner", "Manager", "Associate"]
            )
```

### Test 2: File Validator Tests

```python
# tests/test_file_validation.py

import pytest
from error_handling import FileValidator, FileUploadError
from io import BytesIO

class TestFileValidator:
    
    def test_validate_file_size_valid(self):
        """Test valid file size"""
        size = FileValidator.validate_file_size(1024 * 1024, "file")  # 1 MB
        assert size == 1024 * 1024
    
    def test_validate_file_size_exceeds_limit(self):
        """Test file size exceeds limit"""
        with pytest.raises(FileUploadError):
            FileValidator.validate_file_size(
                60 * 1024 * 1024,  # 60 MB
                "file",
                max_size=50 * 1024 * 1024  # 50 MB limit
            )
    
    def test_validate_file_size_empty(self):
        """Test empty file"""
        with pytest.raises(FileUploadError):
            FileValidator.validate_file_size(0, "file")
    
    def test_validate_file_type_valid(self):
        """Test valid file type"""
        filename = FileValidator.validate_file_type(
            "document.pdf",
            "file",
            allowed_types=["pdf", "docx"]
        )
        assert filename == "document.pdf"
    
    def test_validate_file_type_invalid(self):
        """Test invalid file type"""
        with pytest.raises(FileUploadError):
            FileValidator.validate_file_type(
                "script.exe",
                "file",
                allowed_types=["pdf", "docx"]
            )
    
    def test_validate_pdf_content(self):
        """Test PDF file signature validation"""
        pdf_content = b"%PDF-1.4" + b"x" * 100
        result = FileValidator.validate_file_content(
            pdf_content,
            "document.pdf",
            "file"
        )
        assert result == pdf_content
    
    def test_validate_invalid_pdf_content(self):
        """Test invalid PDF file signature"""
        invalid_pdf = b"NOT_A_PDF" + b"x" * 100
        with pytest.raises(FileUploadError):
            FileValidator.validate_file_content(
                invalid_pdf,
                "fake.pdf",
                "file"
            )
```

### Test 3: Input Sanitizer Tests

```python
# tests/test_input_sanitization.py

import pytest
from input_validation import InputSanitizer

class TestInputSanitizer:
    
    def test_sanitize_string_removes_dangerous_chars(self):
        """Test dangerous character removal"""
        result = InputSanitizer.sanitize_string("test<script>alert('xss')</script>")
        assert "<" not in result
        assert ">" not in result
    
    def test_sanitize_string_strips_whitespace(self):
        """Test whitespace stripping"""
        result = InputSanitizer.sanitize_string("  test  ")
        assert result == "test"
    
    def test_sanitize_string_removes_sql_patterns(self):
        """Test SQL injection prevention"""
        result = InputSanitizer.sanitize_string("admin' DROP TABLE users; --")
        assert "DROP" not in result
    
    def test_sanitize_number_valid(self):
        """Test valid number sanitization"""
        result = InputSanitizer.sanitize_number(42.5, min_val=0, max_val=100)
        assert result == 42.5
    
    def test_sanitize_number_below_min(self):
        """Test number below minimum"""
        with pytest.raises(ValueError):
            InputSanitizer.sanitize_number(-5, min_val=0)
    
    def test_sanitize_number_above_max(self):
        """Test number above maximum"""
        with pytest.raises(ValueError):
            InputSanitizer.sanitize_number(150, max_val=100)
    
    def test_sanitize_dict_whitelist(self):
        """Test dictionary whitelist approach"""
        data = {"name": "John", "email": "john@example.com", "password": "secret"}
        result = InputSanitizer.sanitize_dict(
            data,
            allowed_keys=["name", "email"]
        )
        assert "password" not in result
        assert "name" in result
    
    def test_validate_pattern_email(self):
        """Test email pattern validation"""
        assert InputSanitizer.validate_pattern("user@example.com", "email")
        assert not InputSanitizer.validate_pattern("invalid-email", "email")
    
    def test_validate_pattern_uuid(self):
        """Test UUID pattern validation"""
        valid_uuid = "550e8400-e29b-41d4-a716-446655440000"
        assert InputSanitizer.validate_pattern(valid_uuid, "uuid")
```

### Test 4: Rate Limiter Tests

```python
# tests/test_rate_limiting.py

import pytest
from fastapi import Request
from fastapi.testclient import TestClient
from rate_limiting import RateLimiter, RateLimitConfig
from main import app

client = TestClient(app)

class TestRateLimiter:
    
    def test_rate_limit_allows_requests_within_limit(self):
        """Test requests within limit are allowed"""
        limiter = RateLimiter()
        
        # Mock request object
        class MockRequest:
            client = type('Client', (), {'host': '127.0.0.1'})()
            headers = {}
        
        request = MockRequest()
        
        # Make 5 requests (limit is typically higher)
        for i in range(5):
            is_allowed, info = limiter.is_allowed(request, max_requests=10, time_window=60)
            assert is_allowed
            assert info["remaining"] == 10 - (i + 1)
    
    def test_rate_limit_blocks_excessive_requests(self):
        """Test requests exceeding limit are blocked"""
        limiter = RateLimiter()
        
        class MockRequest:
            client = type('Client', (), {'host': '127.0.0.1'})()
            headers = {}
        
        request = MockRequest()
        
        # Make requests up to limit
        for i in range(5):
            limiter.is_allowed(request, max_requests=5, time_window=60)
        
        # Next request should be blocked
        is_allowed, info = limiter.is_allowed(request, max_requests=5, time_window=60)
        assert not is_allowed
        assert info["remaining"] == 0
    
    def test_rate_limit_config_default(self):
        """Test default rate limit configuration"""
        config = RateLimitConfig.get_config("unknown_endpoint")
        assert config["max_requests"] == 100
        assert config["time_window"] == 60
    
    def test_rate_limit_config_admin(self):
        """Test admin rate limit configuration"""
        config = RateLimitConfig.get_config("reports.generate", user_role="Admin")
        assert config["max_requests"] == 10000
    
    def test_rate_limit_config_endpoint_specific(self):
        """Test endpoint-specific configuration"""
        config = RateLimitConfig.get_config("auth.login")
        assert config["max_requests"] == 5
        assert config["time_window"] == 60

# Integration tests
class TestRateLimitingIntegration:
    
    def test_login_rate_limit(self):
        """Test rate limiting on login endpoint"""
        # Make 6 login attempts (limit is 5)
        responses = []
        for i in range(6):
            response = client.post("/api/v1/auth/token", json={
                "email": f"test{i}@example.com",
                "password": "password123"
            })
            responses.append(response)
        
        # Last response should be rate limited
        assert responses[-1].status_code == 429
        data = responses[-1].json()
        assert data["error"]["code"] == "RATE_LIMIT"
```

---

## Integration Testing

### Test 1: Full Workflow - Create Client

```python
# tests/integration/test_create_client.py

import pytest
from fastapi.testclient import TestClient
from main import app
from database import SessionLocal
from models import User, Client
from security import hash_password

client = TestClient(app)

@pytest.fixture
def auth_token():
    """Create test user and return auth token"""
    db = SessionLocal()
    
    # Create test partner
    partner = User(
        email="partner@test.com",
        password_hash=hash_password("password123"),
        role="Partner",
        firm_id=1
    )
    db.add(partner)
    db.commit()
    
    # Login and get token
    response = client.post("/api/v1/auth/token", json={
        "email": "partner@test.com",
        "password": "password123"
    })
    
    db.close()
    return response.json()["access_token"]

def test_create_client_with_validation(auth_token):
    """Test creating client with proper validation"""
    response = client.post(
        "/api/v1/clients",
        json={
            "name": "Acme Corporation",
            "email": "contact@acme.com",
            "phone": "+1234567890"
        },
        headers={"Authorization": f"Bearer {auth_token}"}
    )
    
    assert response.status_code == 200
    data = response.json()
    assert data["name"] == "Acme Corporation"
    assert data["email"] == "contact@acme.com"

def test_create_client_validation_error(auth_token):
    """Test client creation with invalid data"""
    response = client.post(
        "/api/v1/clients",
        json={
            "name": "",  # Empty name
            "email": "invalid-email"  # Invalid email
        },
        headers={"Authorization": f"Bearer {auth_token}"}
    )
    
    assert response.status_code == 422
    data = response.json()
    assert data["error"]["code"] == "VALIDATION_ERROR"

def test_create_duplicate_client(auth_token):
    """Test creating duplicate client"""
    # Create first client
    client.post(
        "/api/v1/clients",
        json={
            "name": "Test Corp",
            "email": "test@corp.com"
        },
        headers={"Authorization": f"Bearer {auth_token}"}
    )
    
    # Try to create duplicate
    response = client.post(
        "/api/v1/clients",
        json={
            "name": "Test Corp 2",
            "email": "test@corp.com"
        },
        headers={"Authorization": f"Bearer {auth_token}"}
    )
    
    assert response.status_code == 409  # Conflict
    data = response.json()
    assert data["error"]["code"] == "CONFLICT"
```

---

## API Testing with cURL

### Test 1: Validation Error

```bash
curl -X POST http://localhost:8000/api/v1/clients \
  -H "Content-Type: application/json" \
  -H "Authorization: Bearer <token>" \
  -d '{
    "name": "",
    "email": "invalid"
  }'

# Expected response (422):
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
# Make 6 rapid login attempts
for i in {1..6}; do
  echo "Attempt $i:"
  curl -X POST http://localhost:8000/api/v1/auth/token \
    -H "Content-Type: application/json" \
    -d '{
      "email": "test@example.com",
      "password": "wrong"
    }'
  echo ""
done

# After 5 attempts, response will be:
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
# Test with file that's too large
dd if=/dev/zero of=large_file.bin bs=1M count=60  # 60 MB file

curl -X POST http://localhost:8000/api/v1/documents/upload \
  -H "Authorization: Bearer <token>" \
  -F "file=@large_file.bin"

# Expected response (400):
# {
#   "error": {
#     "code": "FILE_UPLOAD_ERROR",
#     "message": "File upload failed: File size exceeds 50.0MB limit",
#     "status_code": 400
#   }
# }
```

### Test 4: Not Found Error

```bash
curl -X GET http://localhost:8000/api/v1/clients/99999 \
  -H "Authorization: Bearer <token>"

# Expected response (404):
# {
#   "error": {
#     "code": "NOT_FOUND",
#     "message": "Client with ID '99999' not found",
#     "status_code": 404
#   }
# }
```

### Test 5: Authorization Error

```bash
curl -X DELETE http://localhost:8000/api/v1/clients/1 \
  -H "Authorization: Bearer <associate_token>"  # Associate trying to delete

# Expected response (403):
# {
#   "error": {
#     "code": "AUTHORIZATION_ERROR",
#     "message": "Insufficient permissions",
#     "status_code": 403
#   }
# }
```

---

## Performance Testing

### Load Testing Script

```python
# tests/performance/load_test.py

import concurrent.futures
import time
import requests
from statistics import mean, stdev

def measure_endpoint(url, token, payload=None):
    """Measure single endpoint response time"""
    headers = {"Authorization": f"Bearer {token}"}
    
    start = time.time()
    if payload:
        response = requests.post(url, json=payload, headers=headers)
    else:
        response = requests.get(url, headers=headers)
    elapsed = time.time() - start
    
    return {
        "status": response.status_code,
        "time": elapsed
    }

def load_test_endpoint(url, token, num_requests=100, num_workers=10):
    """Load test an endpoint"""
    results = []
    
    with concurrent.futures.ThreadPoolExecutor(max_workers=num_workers) as executor:
        futures = [
            executor.submit(measure_endpoint, url, token)
            for _ in range(num_requests)
        ]
        
        for future in concurrent.futures.as_completed(futures):
            results.append(future.result())
    
    times = [r["time"] for r in results]
    
    print(f"\nLoad Test Results for {url}")
    print(f"  Total requests: {len(results)}")
    print(f"  Average time: {mean(times):.3f}s")
    print(f"  Min time: {min(times):.3f}s")
    print(f"  Max time: {max(times):.3f}s")
    print(f"  Std deviation: {stdev(times):.3f}s" if len(times) > 1 else "")
    print(f"  Status 200: {sum(1 for r in results if r['status'] == 200)}")
    print(f"  Status 429 (rate limited): {sum(1 for r in results if r['status'] == 429)}")

# Usage:
# load_test_endpoint("http://localhost:8000/api/v1/clients", token, num_requests=100)
```

---

## Checklist for Testing

- [ ] All error responses follow standard format
- [ ] Validation errors include field names and clear messages
- [ ] Rate limiting triggers at correct threshold
- [ ] File upload validation prevents oversized files
- [ ] File type validation works correctly
- [ ] Not found errors return 404 status
- [ ] Authorization errors return 403 status
- [ ] Database errors are logged and return 500
- [ ] Request IDs are generated for all requests
- [ ] Rate limit headers are included in responses
- [ ] Performance is acceptable under load
- [ ] Error responses don't leak sensitive information
