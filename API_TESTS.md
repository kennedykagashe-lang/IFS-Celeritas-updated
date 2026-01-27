# API_TESTS.md - API Endpoint Testing Guide with cURL Examples

## Overview

This document provides comprehensive cURL examples for testing all API endpoints with various scenarios: success cases, error cases, edge cases, and validation scenarios.

## Prerequisites

Before running these tests:

```bash
# 1. Start the FastAPI server
uvicorn main:app --host 127.0.0.1 --port 8000

# 2. Get a valid JWT token first (needed for authenticated endpoints)
curl -X POST http://127.0.0.1:8000/api/v1/auth/token \
  -H "Content-Type: application/x-www-form-urlencoded" \
  -d "username=admin@example.com&password=admin123"

# Store the token in an environment variable
export TOKEN="eyJhbGciOiJIUzI1NiIsInR5cCI6IkpXVCJ9..."
```

---

## Authentication Endpoint Tests

### 1. Successful Login

**Purpose**: Test successful authentication and token generation

```bash
curl -X POST http://127.0.0.1:8000/api/v1/auth/token \
  -H "Content-Type: application/x-www-form-urlencoded" \
  -d "username=admin@example.com&password=admin123"
```

**Expected Response**: 200 OK
```json
{
  "access_token": "eyJhbGciOiJIUzI1NiIsInR5cCI6IkpXVCJ9...",
  "token_type": "bearer",
  "expires_in": 1800
}
```

---

### 2. Invalid Email

**Purpose**: Test authentication with non-existent email

```bash
curl -X POST http://127.0.0.1:8000/api/v1/auth/token \
  -H "Content-Type: application/x-www-form-urlencoded" \
  -d "username=nonexistent@example.com&password=anypassword"
```

**Expected Response**: 401 Unauthorized
```json
{
  "error_code": "AUTHENTICATION_ERROR",
  "message": "Invalid email or password",
  "timestamp": "2024-01-15T10:30:45.123456",
  "details": {}
}
```

---

### 3. Wrong Password

**Purpose**: Test authentication with incorrect password

```bash
curl -X POST http://127.0.0.1:8000/api/v1/auth/token \
  -H "Content-Type: application/x-www-form-urlencoded" \
  -d "username=admin@example.com&password=wrongpassword"
```

**Expected Response**: 401 Unauthorized
```json
{
  "error_code": "AUTHENTICATION_ERROR",
  "message": "Invalid email or password",
  "timestamp": "2024-01-15T10:30:45.123456"
}
```

---

### 4. Empty Credentials

**Purpose**: Test authentication with empty username/password

```bash
curl -X POST http://127.0.0.1:8000/api/v1/auth/token \
  -H "Content-Type: application/x-www-form-urlencoded" \
  -d "username=&password="
```

**Expected Response**: 401 Unauthorized

---

### 5. Case-Insensitive Email

**Purpose**: Test that email is case-insensitive

```bash
curl -X POST http://127.0.0.1:8000/api/v1/auth/token \
  -H "Content-Type: application/x-www-form-urlencoded" \
  -d "username=ADMIN@EXAMPLE.COM&password=admin123"
```

**Expected Response**: 200 OK (should succeed)

---

### 6. Rate Limiting Test (6 rapid requests)

**Purpose**: Test rate limiting on login endpoint (5 req/60s limit)

```bash
# Make 6 rapid requests
for i in {1..6}; do
  echo "Request $i:"
  curl -X POST http://127.0.0.1:8000/api/v1/auth/token \
    -H "Content-Type: application/x-www-form-urlencoded" \
    -d "username=admin@example.com&password=admin123"
  sleep 0.5
done
```

**Expected Response**: 
- Requests 1-5: 200 OK or 401 (depending on credentials)
- Request 6+: 429 Too Many Requests
```json
{
  "error_code": "RATE_LIMIT_ERROR",
  "message": "Too many requests. Please try again later.",
  "details": {
    "retry_after": 45,
    "limit": 5,
    "window": 60
  }
}
```

---

## Client Endpoints Tests

### Create Client Endpoint

#### 1. Successful Client Creation

**Purpose**: Test successful client creation with valid data

```bash
curl -X POST http://127.0.0.1:8000/api/v1/clients \
  -H "Authorization: Bearer $TOKEN" \
  -H "Content-Type: application/json" \
  -d '{
    "name": "ABC Corporation",
    "email": "contact@abc.com",
    "classification": "Public",
    "unique_code": "ABC001"
  }'
```

**Expected Response**: 200 OK
```json
{
  "id": 1,
  "name": "ABC Corporation",
  "email": "contact@abc.com",
  "classification": "Public",
  "unique_code": "ABC001",
  "is_deleted": false,
  "created_at": "2024-01-15T10:30:45.123456"
}
```

---

#### 2. Missing Required Field (Email)

**Purpose**: Test validation of required fields

```bash
curl -X POST http://127.0.0.1:8000/api/v1/clients \
  -H "Authorization: Bearer $TOKEN" \
  -H "Content-Type: application/json" \
  -d '{
    "name": "Company Name"
  }'
```

**Expected Response**: 422 Unprocessable Entity
```json
{
  "error_code": "VALIDATION_ERROR",
  "message": "Validation failed for field 'email': This field is required",
  "details": {"field": "email"}
}
```

---

#### 3. Invalid Email Format

**Purpose**: Test email format validation

```bash
curl -X POST http://127.0.0.1:8000/api/v1/clients \
  -H "Authorization: Bearer $TOKEN" \
  -H "Content-Type: application/json" \
  -d '{
    "name": "Company Name",
    "email": "not-an-email",
    "classification": "Public"
  }'
```

**Expected Response**: 422 Unprocessable Entity
```json
{
  "error_code": "VALIDATION_ERROR",
  "message": "Validation failed for field 'email': Invalid email format",
  "details": {"field": "email", "value": "not-an-email"}
}
```

---

#### 4. Name Too Short

**Purpose**: Test string length validation (min 2 chars)

```bash
curl -X POST http://127.0.0.1:8000/api/v1/clients \
  -H "Authorization: Bearer $TOKEN" \
  -H "Content-Type: application/json" \
  -d '{
    "name": "A",
    "email": "test@example.com",
    "classification": "Public"
  }'
```

**Expected Response**: 422 Unprocessable Entity
```json
{
  "error_code": "VALIDATION_ERROR",
  "message": "Validation failed for field 'name': Must be between 2 and 100 characters",
  "details": {"field": "name"}
}
```

---

#### 5. Name Too Long

**Purpose**: Test string length validation (max 100 chars)

```bash
curl -X POST http://127.0.0.1:8000/api/v1/clients \
  -H "Authorization: Bearer $TOKEN" \
  -H "Content-Type: application/json" \
  -d '{
    "name": "'"$(printf 'A%.0s' {1..101})"'",
    "email": "test@example.com",
    "classification": "Public"
  }'
```

**Expected Response**: 422 Unprocessable Entity

---

#### 6. Duplicate Email

**Purpose**: Test duplicate email detection

```bash
# First request (will succeed)
curl -X POST http://127.0.0.1:8000/api/v1/clients \
  -H "Authorization: Bearer $TOKEN" \
  -H "Content-Type: application/json" \
  -d '{
    "name": "Company 1",
    "email": "duplicate@example.com",
    "classification": "Public"
  }'

# Second request with same email (will fail)
curl -X POST http://127.0.0.1:8000/api/v1/clients \
  -H "Authorization: Bearer $TOKEN" \
  -H "Content-Type: application/json" \
  -d '{
    "name": "Company 2",
    "email": "duplicate@example.com",
    "classification": "Public"
  }'
```

**Expected Response (2nd request)**: 409 Conflict
```json
{
  "error_code": "CONFLICT_ERROR",
  "message": "Client with email 'duplicate@example.com' already exists",
  "details": {"field": "email", "value": "duplicate@example.com"}
}
```

---

#### 7. Email with Whitespace (Sanitization Test)

**Purpose**: Test input sanitization

```bash
curl -X POST http://127.0.0.1:8000/api/v1/clients \
  -H "Authorization: Bearer $TOKEN" \
  -H "Content-Type: application/json" \
  -d '{
    "name": "Test Company",
    "email": "  test@example.com  ",
    "classification": "Public"
  }'
```

**Expected Response**: 200 OK (whitespace removed)
```json
{
  "id": 2,
  "email": "test@example.com",
  "name": "Test Company"
}
```

---

### List Clients Endpoint

#### 1. List All Clients

**Purpose**: Test basic client listing

```bash
curl -X GET http://127.0.0.1:8000/api/v1/clients \
  -H "Authorization: Bearer $TOKEN"
```

**Expected Response**: 200 OK
```json
[
  {
    "id": 1,
    "name": "ABC Corporation",
    "email": "abc@example.com",
    "classification": "Public",
    "is_deleted": false
  },
  {
    "id": 2,
    "name": "XYZ Limited",
    "email": "xyz@example.com",
    "classification": "Private",
    "is_deleted": false
  }
]
```

---

#### 2. List Clients with Pagination

**Purpose**: Test pagination parameters

```bash
curl -X GET "http://127.0.0.1:8000/api/v1/clients?skip=0&limit=10" \
  -H "Authorization: Bearer $TOKEN"
```

**Expected Response**: 200 OK (max 10 clients)

---

#### 3. List Clients with Sorting

**Purpose**: Test sorting by field

```bash
curl -X GET "http://127.0.0.1:8000/api/v1/clients?sort=name" \
  -H "Authorization: Bearer $TOKEN"
```

**Expected Response**: 200 OK (sorted by name ascending)

---

#### 4. List Clients with Descending Sort

**Purpose**: Test descending sort

```bash
curl -X GET "http://127.0.0.1:8000/api/v1/clients?sort=-name" \
  -H "Authorization: Bearer $TOKEN"
```

**Expected Response**: 200 OK (sorted by name descending)

---

#### 5. Invalid Skip Parameter

**Purpose**: Test pagination validation

```bash
curl -X GET "http://127.0.0.1:8000/api/v1/clients?skip=-1&limit=10" \
  -H "Authorization: Bearer $TOKEN"
```

**Expected Response**: 422 Unprocessable Entity
```json
{
  "error_code": "VALIDATION_ERROR",
  "message": "skip must be >= 0"
}
```

---

#### 6. Invalid Limit Parameter

**Purpose**: Test limit bounds validation

```bash
curl -X GET "http://127.0.0.1:8000/api/v1/clients?skip=0&limit=2000" \
  -H "Authorization: Bearer $TOKEN"
```

**Expected Response**: 422 Unprocessable Entity (limit > 1000)

---

#### 7. Invalid Sort Field

**Purpose**: Test sort field validation

```bash
curl -X GET "http://127.0.0.1:8000/api/v1/clients?sort=invalid_field" \
  -H "Authorization: Bearer $TOKEN"
```

**Expected Response**: 422 Unprocessable Entity
```json
{
  "error_code": "VALIDATION_ERROR",
  "message": "Invalid sort field: invalid_field"
}
```

---

### Get Client Endpoint

#### 1. Get Existing Client

**Purpose**: Test retrieving a single client

```bash
curl -X GET http://127.0.0.1:8000/api/v1/clients/1 \
  -H "Authorization: Bearer $TOKEN"
```

**Expected Response**: 200 OK
```json
{
  "id": 1,
  "name": "ABC Corporation",
  "email": "abc@example.com",
  "classification": "Public",
  "unique_code": "ABC001",
  "is_deleted": false
}
```

---

#### 2. Get Non-Existent Client

**Purpose**: Test 404 error handling

```bash
curl -X GET http://127.0.0.1:8000/api/v1/clients/99999 \
  -H "Authorization: Bearer $TOKEN"
```

**Expected Response**: 404 Not Found
```json
{
  "error_code": "NOT_FOUND_ERROR",
  "message": "Client with ID '99999' not found",
  "timestamp": "2024-01-15T10:30:45.123456"
}
```

---

#### 3. Get Deleted Client

**Purpose**: Test that deleted clients return 404

```bash
# Note: Requires manually setting is_deleted=true in database
curl -X GET http://127.0.0.1:8000/api/v1/clients/1 \
  -H "Authorization: Bearer $TOKEN"
```

**Expected Response**: 404 Not Found

---

### Delete Client Endpoint

#### 1. Successful Client Deletion (Partner Only)

**Purpose**: Test soft delete functionality

```bash
curl -X DELETE http://127.0.0.1:8000/api/v1/clients/1 \
  -H "Authorization: Bearer $PARTNER_TOKEN"
```

**Expected Response**: 200 OK
```json
{
  "message": "Client deleted successfully",
  "id": 1,
  "name": "ABC Corporation"
}
```

---

#### 2. Delete Non-Existent Client

**Purpose**: Test 404 on delete

```bash
curl -X DELETE http://127.0.0.1:8000/api/v1/clients/99999 \
  -H "Authorization: Bearer $PARTNER_TOKEN"
```

**Expected Response**: 404 Not Found

---

#### 3. Non-Partner Attempting Delete

**Purpose**: Test authorization check

```bash
curl -X DELETE http://127.0.0.1:8000/api/v1/clients/1 \
  -H "Authorization: Bearer $MANAGER_TOKEN"
```

**Expected Response**: 403 Forbidden
```json
{
  "error_code": "AUTHORIZATION_ERROR",
  "message": "Only Partners can delete clients"
}
```

---

### Get Client Engagements Endpoint

#### 1. Get Existing Client's Engagements

**Purpose**: Test retrieving client engagements

```bash
curl -X GET http://127.0.0.1:8000/api/v1/clients/1/engagements \
  -H "Authorization: Bearer $TOKEN"
```

**Expected Response**: 200 OK
```json
[
  {
    "id": "A2024-ABC1",
    "service_type": "Audit",
    "status": "Planning",
    "client_id": 1,
    "created_at": "2024-01-15T10:30:45.123456"
  }
]
```

---

#### 2. Get Engagements for Non-Existent Client

**Purpose**: Test error handling

```bash
curl -X GET http://127.0.0.1:8000/api/v1/clients/99999/engagements \
  -H "Authorization: Bearer $TOKEN"
```

**Expected Response**: 404 Not Found

---

## Error Response Format Tests

### Standard Error Response Structure

All error responses follow this format:

```json
{
  "error_code": "ERROR_TYPE",
  "message": "Human-readable error message",
  "timestamp": "2024-01-15T10:30:45.123456",
  "details": {
    "field": "fieldname",
    "value": "provided_value"
  }
}
```

---

## Performance & Stress Tests

### 1. Rapid Login Requests (Rate Limit Stress Test)

```bash
# Create a test script
cat > rate_limit_test.sh << 'EOF'
#!/bin/bash
for i in {1..20}; do
  echo "Request $i at $(date +%s.%N):"
  curl -s -X POST http://127.0.0.1:8000/api/v1/auth/token \
    -H "Content-Type: application/x-www-form-urlencoded" \
    -d "username=admin@example.com&password=admin123" | jq '.error_code // .access_token'
  sleep 0.2
done
EOF

chmod +x rate_limit_test.sh
./rate_limit_test.sh
```

**Expected**: First 5 requests succeed, requests 6-20 get rate limited

---

### 2. Large Pagination Request

```bash
curl -X GET "http://127.0.0.1:8000/api/v1/clients?skip=0&limit=1000" \
  -H "Authorization: Bearer $TOKEN" \
  -w "\nTime: %{time_total}s\n"
```

**Expected**: 200 OK (limit capped at 1000)

---

## Authentication Header Tests

### 1. Missing Authorization Header

```bash
curl -X GET http://127.0.0.1:8000/api/v1/clients
```

**Expected Response**: 401 Unauthorized

---

### 2. Invalid Token Format

```bash
curl -X GET http://127.0.0.1:8000/api/v1/clients \
  -H "Authorization: Bearer invalid_token"
```

**Expected Response**: 401 Unauthorized

---

### 3. Expired Token

```bash
curl -X GET http://127.0.0.1:8000/api/v1/clients \
  -H "Authorization: Bearer $EXPIRED_TOKEN"
```

**Expected Response**: 401 Unauthorized

---

## Running All Tests Automatically

```bash
# Install httpie for cleaner output (optional)
pip install httpie

# Run with pytest
pytest test_validators.py -v
pytest test_auth_integration.py -v
pytest test_clients_integration.py -v
pytest test_error_handling.py -v

# Run all tests at once
pytest test_*.py -v --tb=short
```

---

## Test Coverage Summary

| Test Category | Count | Status |
|---------------|-------|--------|
| Authentication | 6 | ✅ Complete |
| Rate Limiting | 1 | ✅ Complete |
| Client Creation | 7 | ✅ Complete |
| Client Listing | 7 | ✅ Complete |
| Client Retrieval | 3 | ✅ Complete |
| Client Deletion | 3 | ✅ Complete |
| Client Engagements | 2 | ✅ Complete |
| Error Handling | 12 | ✅ Complete |
| **TOTAL** | **41** | **✅ Complete** |

---

## Notes

- Replace `$TOKEN`, `$PARTNER_TOKEN`, `$MANAGER_TOKEN` with actual tokens from login
- All timestamps are in UTC format
- Test database resets between test runs
- Rate limiting window: 60 seconds
- Rate limit on auth.login: 5 requests per 60 seconds
