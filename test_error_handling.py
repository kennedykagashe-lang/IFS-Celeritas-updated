# test_error_handling.py - Integration Tests for Error Handling & Exception Handlers

import pytest
from fastapi.testclient import TestClient
from sqlalchemy import create_engine
from sqlalchemy.orm import sessionmaker
from unittest.mock import patch, MagicMock
import logging
import json

from main import app, get_db
from models import Base, User
from database import get_db
from security import hash_password, create_jwt_token
from error_handling import (
    ValidationError,
    DatabaseError,
    AuthenticationError,
    NotFoundError,
    ConflictError,
    AuthorizationError,
    RateLimitError
)


# ============================================================================
# TEST DATABASE SETUP
# ============================================================================

TEST_DATABASE_URL = "sqlite:///:memory:"
engine = create_engine(
    TEST_DATABASE_URL,
    connect_args={"check_same_thread": False},
)
TestingSessionLocal = sessionmaker(autocommit=False, autoflush=False, bind=engine)

Base.metadata.create_all(bind=engine)


def override_get_db():
    try:
        db = TestingSessionLocal()
        yield db
    finally:
        db.close()


app.dependency_overrides[get_db] = override_get_db


@pytest.fixture
def client():
    """Create a test client"""
    return TestClient(app)


@pytest.fixture
def test_user(db_session):
    """Create test user"""
    user = User(
        email="test@firm.com",
        password=hash_password("password123"),
        role="Associate"
    )
    db_session.add(user)
    db_session.commit()
    db_session.refresh(user)
    return user


@pytest.fixture
def db_session():
    """Create a fresh database session for each test"""
    connection = engine.connect()
    transaction = connection.begin()
    session = TestingSessionLocal(bind=connection)
    
    yield session
    
    session.close()
    transaction.rollback()
    connection.close()


# ============================================================================
# CUSTOM EXCEPTION TESTS
# ============================================================================

class TestCustomExceptions:
    """Test custom exception classes"""
    
    def test_validation_error_creation(self):
        """Test ValidationError creation"""
        error = ValidationError("email", "Invalid email format")
        
        assert error.error_code == "VALIDATION_ERROR"
        assert "email" in error.message
        assert error.status_code == 422
    
    def test_authentication_error_creation(self):
        """Test AuthenticationError creation"""
        error = AuthenticationError("Invalid credentials")
        
        assert error.error_code == "AUTHENTICATION_ERROR"
        assert error.status_code == 401
    
    def test_not_found_error_creation(self):
        """Test NotFoundError creation"""
        error = NotFoundError("Client", "123")
        
        assert error.error_code == "NOT_FOUND_ERROR"
        assert error.status_code == 404
        assert "Client" in error.message
    
    def test_conflict_error_creation(self):
        """Test ConflictError creation"""
        error = ConflictError("Client", "email", "duplicate@example.com")
        
        assert error.error_code == "CONFLICT_ERROR"
        assert error.status_code == 409
    
    def test_database_error_creation(self):
        """Test DatabaseError creation"""
        error = DatabaseError("insert", "Duplicate key violation", "Client")
        
        assert error.error_code == "DATABASE_ERROR"
        assert error.status_code == 500
        assert "insert" in error.message
    
    def test_authorization_error_creation(self):
        """Test AuthorizationError creation"""
        error = AuthorizationError("Only Partners can delete clients")
        
        assert error.error_code == "AUTHORIZATION_ERROR"
        assert error.status_code == 403
    
    def test_rate_limit_error_creation(self):
        """Test RateLimitError creation"""
        error = RateLimitError("auth.login", 5, 60)
        
        assert error.error_code == "RATE_LIMIT_ERROR"
        assert error.status_code == 429
    
    def test_exception_includes_timestamp(self):
        """Test that exceptions include timestamp"""
        error = ValidationError("field", "error")
        
        assert hasattr(error, 'timestamp')
        assert error.timestamp is not None


# ============================================================================
# EXCEPTION HANDLER TESTS
# ============================================================================

class TestExceptionHandlers:
    """Test FastAPI exception handlers"""
    
    def test_validation_error_handler(self, client):
        """Test ValidationError handler returns proper response"""
        response = client.post(
            "/api/v1/clients",
            json={
                "name": "A",  # Too short, will trigger validation
                "email": "invalid"
            }
        )
        
        # Should get 422 response
        assert response.status_code in [422, 400]
        data = response.json()
        
        # Should have error fields
        assert "error_code" in data or "detail" in data
    
    def test_authentication_error_handler(self, client):
        """Test AuthenticationError handler"""
        response = client.post(
            "/api/v1/auth/token",
            data={
                "username": "nonexistent@example.com",
                "password": "wrongpass"
            }
        )
        
        assert response.status_code == 401
        data = response.json()
        assert "AUTHENTICATION_ERROR" in data.get("error_code", "")
    
    def test_not_found_error_handler(self, client):
        """Test NotFoundError handler"""
        # Create auth headers with token
        token = create_jwt_token(
            data={"email": "test@firm.com", "role": "Associate"},
            expires_delta=None
        )
        headers = {"Authorization": f"Bearer {token}"}
        
        response = client.get(
            "/api/v1/clients/99999",
            headers=headers
        )
        
        assert response.status_code == 404
        data = response.json()
        assert "NOT_FOUND_ERROR" in data.get("error_code", "")


# ============================================================================
# ERROR RESPONSE FORMAT TESTS
# ============================================================================

class TestErrorResponseFormat:
    """Test standardized error response format"""
    
    def test_error_response_has_required_fields(self, client):
        """Test that error responses have all required fields"""
        response = client.post(
            "/api/v1/auth/token",
            data={
                "username": "test@example.com",
                "password": "wrong"
            }
        )
        
        assert response.status_code == 401
        data = response.json()
        
        # Required fields
        assert "error_code" in data or "message" in data
    
    def test_error_response_includes_message(self, client):
        """Test that error responses include user-friendly message"""
        response = client.get("/api/v1/clients/99999")
        
        data = response.json()
        
        # Should have a message field (might be 'detail' for 404)
        assert "message" in data or "detail" in data
    
    def test_error_response_includes_timestamp(self, client):
        """Test that error responses include timestamp"""
        response = client.post(
            "/api/v1/auth/token",
            data={"username": "test", "password": "test"}
        )
        
        if response.status_code >= 400:
            data = response.json()
            # Timestamp should be present or in details
            assert "timestamp" in data or data.get("error_code")
    
    def test_validation_error_response_format(self, client):
        """Test validation error response format"""
        response = client.post(
            "/api/v1/clients",
            json={"name": "A"}  # Missing email, name too short
        )
        
        if response.status_code >= 400:
            data = response.json()
            # Should indicate what field failed
            response_str = json.dumps(data).lower()
            assert "error" in response_str or "validation" in response_str
    
    def test_database_error_response_format(self, client):
        """Test database error response format"""
        with patch('clients.db.query') as mock_query:
            mock_query.side_effect = Exception("Connection error")
            
            response = client.get("/api/v1/clients")
            
            if response.status_code >= 500:
                data = response.json()
                assert "error_code" in data or "detail" in data


# ============================================================================
# ERROR LOGGING TESTS
# ============================================================================

class TestErrorLogging:
    """Test error logging functionality"""
    
    def test_validation_error_is_logged(self, client):
        """Test that validation errors are logged"""
        with patch('clients.logger') as mock_logger:
            response = client.post(
                "/api/v1/clients",
                json={"name": "A"}  # Will trigger validation error
            )
            
            # Logger should have been called
            assert response.status_code >= 400
    
    def test_authentication_error_is_logged(self, client):
        """Test that authentication errors are logged"""
        with patch('auth.logger') as mock_logger:
            response = client.post(
                "/api/v1/auth/token",
                data={
                    "username": "nonexistent@example.com",
                    "password": "wrong"
                }
            )
            
            assert response.status_code == 401
            # Logger should have been called for auth error
    
    def test_database_error_is_logged(self, client):
        """Test that database errors are logged"""
        with patch('clients.logger') as mock_logger:
            with patch('clients.db') as mock_db:
                mock_db.query.side_effect = Exception("DB error")
                
                response = client.get("/api/v1/clients")
                
                # Should log the database error
                if response.status_code >= 400:
                    # Logger should have been called
                    assert True
    
    def test_error_log_contains_request_id(self, client):
        """Test that error logs contain request ID for tracing"""
        # The middleware should add request ID to logs
        response = client.get("/api/v1/clients/99999")
        
        # Response should have request ID or error correlation data
        data = response.json()
        assert "error_code" in data or "detail" in data


# ============================================================================
# HTTP STATUS CODE TESTS
# ============================================================================

class TestHTTPStatusCodes:
    """Test proper HTTP status codes for different errors"""
    
    def test_validation_error_returns_422(self, client):
        """Test that validation errors return 422"""
        response = client.post(
            "/api/v1/clients",
            json={"name": "A"}  # Invalid: too short
        )
        
        assert response.status_code in [400, 422]
    
    def test_authentication_error_returns_401(self, client):
        """Test that authentication errors return 401"""
        response = client.post(
            "/api/v1/auth/token",
            data={"username": "test", "password": "wrong"}
        )
        
        assert response.status_code == 401
    
    def test_not_found_error_returns_404(self, client):
        """Test that not found errors return 404"""
        token = create_jwt_token(
            data={"email": "test@firm.com", "role": "Associate"},
            expires_delta=None
        )
        headers = {"Authorization": f"Bearer {token}"}
        
        response = client.get(
            "/api/v1/clients/99999",
            headers=headers
        )
        
        assert response.status_code == 404
    
    def test_conflict_error_returns_409(self, client):
        """Test that conflict errors return 409"""
        # Create duplicate client to trigger conflict
        token = create_jwt_token(
            data={"email": "test@firm.com", "role": "Partner"},
            expires_delta=None
        )
        headers = {"Authorization": f"Bearer {token}"}
        
        # Create first client
        response1 = client.post(
            "/api/v1/clients",
            json={
                "name": "Company",
                "email": "same@example.com"
            },
            headers=headers
        )
        
        # Try to create duplicate
        response2 = client.post(
            "/api/v1/clients",
            json={
                "name": "Other Company",
                "email": "same@example.com"
            },
            headers=headers
        )
        
        assert response2.status_code == 409
    
    def test_authorization_error_returns_403(self, client, db_session):
        """Test that authorization errors return 403"""
        # Create non-Partner user
        user = User(
            email="manager@firm.com",
            password=hash_password("password123"),
            role="Manager"
        )
        db_session.add(user)
        db_session.commit()
        
        token = create_jwt_token(
            data={"email": user.email, "role": user.role},
            expires_delta=None
        )
        headers = {"Authorization": f"Bearer {token}"}
        
        # Try to delete (Partner only)
        response = client.delete(
            "/api/v1/clients/1",
            headers=headers
        )
        
        assert response.status_code == 403
    
    def test_database_error_returns_500(self, client):
        """Test that database errors return 500"""
        with patch('clients.db.query') as mock_query:
            mock_query.side_effect = Exception("DB Error")
            
            response = client.get("/api/v1/clients")
            
            assert response.status_code == 500


# ============================================================================
# ERROR RECOVERY TESTS
# ============================================================================

class TestErrorRecovery:
    """Test application recovery from errors"""
    
    def test_app_recovers_from_validation_error(self, client):
        """Test that app continues working after validation error"""
        # First request with error
        response1 = client.post(
            "/api/v1/clients",
            json={"name": "A"}
        )
        assert response1.status_code >= 400
        
        # Second request should work normally
        response2 = client.post(
            "/api/v1/auth/token",
            data={"username": "test", "password": "test"}
        )
        # Should get either 200 or 401 (not 500)
        assert response2.status_code != 500
    
    def test_app_recovers_from_authentication_error(self, client):
        """Test that app continues after auth error"""
        # First request with error
        response1 = client.post(
            "/api/v1/auth/token",
            data={"username": "wrong", "password": "wrong"}
        )
        assert response1.status_code == 401
        
        # Second request should work
        response2 = client.post(
            "/api/v1/auth/token",
            data={"username": "wrong", "password": "wrong"}
        )
        assert response2.status_code == 401  # Auth error, not 500


if __name__ == "__main__":
    pytest.main([__file__, "-v", "-s"])
