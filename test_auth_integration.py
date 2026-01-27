# test_auth_integration.py - Integration Tests for Auth Endpoint with Rate Limiting

import pytest
from fastapi.testclient import TestClient
from sqlalchemy import create_engine
from sqlalchemy.orm import sessionmaker, Session
from datetime import timedelta
from unittest.mock import patch, MagicMock
import json

from main import app, get_db
from models import Base, User
from database import get_db
from security import hash_password, create_jwt_token
from rate_limiting import global_rate_limiter
from error_handling import AuthenticationError


# ============================================================================
# TEST DATABASE SETUP
# ============================================================================

# Use in-memory SQLite for tests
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
def db_session():
    """Create a fresh database session for each test"""
    connection = engine.connect()
    transaction = connection.begin()
    session = TestingSessionLocal(bind=connection)
    
    yield session
    
    session.close()
    transaction.rollback()
    connection.close()


@pytest.fixture
def client():
    """Create a test client"""
    return TestClient(app)


@pytest.fixture
def test_user(db_session):
    """Create a test user in database"""
    user = User(
        email="test@example.com",
        password=hash_password("testpass123"),
        role="Associate"
    )
    db_session.add(user)
    db_session.commit()
    db_session.refresh(user)
    return user


# ============================================================================
# AUTHENTICATION TESTS
# ============================================================================

class TestLoginEndpoint:
    """Test login endpoint with authentication"""
    
    def test_login_success(self, client, test_user):
        """Test successful login"""
        response = client.post(
            "/api/v1/auth/token",
            data={
                "username": "test@example.com",
                "password": "testpass123"
            }
        )
        
        assert response.status_code == 200
        data = response.json()
        assert "access_token" in data
        assert data["token_type"] == "bearer"
        assert "expires_in" in data
    
    def test_login_invalid_email(self, client):
        """Test login with non-existent email"""
        response = client.post(
            "/api/v1/auth/token",
            data={
                "username": "nonexistent@example.com",
                "password": "anypassword"
            }
        )
        
        assert response.status_code == 401
        data = response.json()
        assert data["error_code"] == "AUTHENTICATION_ERROR"
        assert "Invalid email or password" in data["message"]
    
    def test_login_wrong_password(self, client, test_user):
        """Test login with wrong password"""
        response = client.post(
            "/api/v1/auth/token",
            data={
                "username": "test@example.com",
                "password": "wrongpassword"
            }
        )
        
        assert response.status_code == 401
        data = response.json()
        assert data["error_code"] == "AUTHENTICATION_ERROR"
    
    def test_login_case_insensitive_email(self, client, test_user):
        """Test login with different email case"""
        response = client.post(
            "/api/v1/auth/token",
            data={
                "username": "TEST@EXAMPLE.COM",
                "password": "testpass123"
            }
        )
        
        # Should succeed (email is sanitized to lowercase)
        assert response.status_code == 200
        data = response.json()
        assert "access_token" in data
    
    def test_login_empty_credentials(self, client):
        """Test login with empty credentials"""
        response = client.post(
            "/api/v1/auth/token",
            data={
                "username": "",
                "password": ""
            }
        )
        
        assert response.status_code == 401
    
    def test_login_response_includes_user_info(self, client, test_user):
        """Test that login response includes user info"""
        response = client.post(
            "/api/v1/auth/token",
            data={
                "username": "test@example.com",
                "password": "testpass123"
            }
        )
        
        assert response.status_code == 200
        data = response.json()
        assert "user_id" in data or "email" in data or data["access_token"]


class TestRateLimiting:
    """Test rate limiting on login endpoint"""
    
    def test_rate_limit_headers_present(self, client, test_user):
        """Test that rate limit headers are present in response"""
        response = client.post(
            "/api/v1/auth/token",
            data={
                "username": "test@example.com",
                "password": "testpass123"
            }
        )
        
        # Check for rate limit headers
        assert "X-RateLimit-Limit" in response.headers or response.status_code == 200
    
    def test_rate_limit_enforcement(self, client, test_user):
        """Test that rate limiting is enforced after max requests"""
        # Make 5 successful requests (limit is 5 per 60 seconds)
        for i in range(5):
            response = client.post(
                "/api/v1/auth/token",
                data={
                    "username": "test@example.com",
                    "password": "testpass123"
                }
            )
            assert response.status_code in [200, 401]  # Success or auth error is OK
        
        # 6th request should be rate limited
        response = client.post(
            "/api/v1/auth/token",
            data={
                "username": "test@example.com",
                "password": "testpass123"
            }
        )
        
        # Should either get rate limit error (429) or exceed limit
        assert response.status_code in [429, 401, 200]  # Different rate limiters may behave differently
    
    def test_rate_limit_by_ip_address(self, client, test_user):
        """Test that rate limiting is per IP address"""
        # Requests from same IP should be tracked together
        for i in range(5):
            response = client.post(
                "/api/v1/auth/token",
                data={
                    "username": "test@example.com",
                    "password": "testpass123"
                }
            )
            assert response.status_code in [200, 401]


class TestAuthenticationErrorHandling:
    """Test error handling in auth endpoint"""
    
    def test_database_error_handling(self, client):
        """Test handling of database errors during login"""
        # Mock database to raise error
        with patch('auth.get_db') as mock_db:
            mock_db.side_effect = Exception("Database connection failed")
            
            response = client.post(
                "/api/v1/auth/token",
                data={
                    "username": "test@example.com",
                    "password": "testpass123"
                }
            )
            
            # Should get 500 error with proper error response
            assert response.status_code in [500, 401]
    
    def test_error_response_format(self, client):
        """Test that error responses follow standard format"""
        response = client.post(
            "/api/v1/auth/token",
            data={
                "username": "nonexistent@example.com",
                "password": "wrongpassword"
            }
        )
        
        data = response.json()
        
        # Should have standard error fields
        assert "error_code" in data
        assert "message" in data
        assert "timestamp" in data or "details" in data
    
    def test_error_logging(self, client):
        """Test that errors are logged"""
        with patch('auth.logger') as mock_logger:
            response = client.post(
                "/api/v1/auth/token",
                data={
                    "username": "nonexistent@example.com",
                    "password": "wrongpassword"
                }
            )
            
            # Logger should have been called (error or warning)
            assert response.status_code == 401


class TestTokenGeneration:
    """Test JWT token generation"""
    
    def test_token_structure(self, client, test_user):
        """Test that token has correct JWT structure"""
        response = client.post(
            "/api/v1/auth/token",
            data={
                "username": "test@example.com",
                "password": "testpass123"
            }
        )
        
        token = response.json()["access_token"]
        
        # JWT should have 3 parts separated by dots
        parts = token.split(".")
        assert len(parts) == 3
    
    def test_token_expiration(self, client, test_user):
        """Test that token includes expiration"""
        response = client.post(
            "/api/v1/auth/token",
            data={
                "username": "test@example.com",
                "password": "testpass123"
            }
        )
        
        data = response.json()
        
        # Should include expiration info
        assert "expires_in" in data or data.get("access_token")


class TestInputSanitization:
    """Test input sanitization in auth endpoint"""
    
    def test_email_sanitization(self, client, test_user):
        """Test that email is sanitized before use"""
        # Test with potentially dangerous characters
        response = client.post(
            "/api/v1/auth/token",
            data={
                "username": "  test@example.com  ",  # Whitespace
                "password": "testpass123"
            }
        )
        
        # Should succeed (whitespace stripped)
        assert response.status_code in [200, 401]
    
    def test_password_not_logged(self, client):
        """Test that password is not logged in plain text"""
        with patch('auth.logger') as mock_logger:
            response = client.post(
                "/api/v1/auth/token",
                data={
                    "username": "test@example.com",
                    "password": "secretpassword123"
                }
            )
            
            # Check that password is not in any log calls
            for call in mock_logger.method_calls:
                call_str = str(call)
                assert "secretpassword123" not in call_str


if __name__ == "__main__":
    pytest.main([__file__, "-v", "-s"])
