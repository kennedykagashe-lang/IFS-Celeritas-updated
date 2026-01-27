# test_clients_integration.py - Integration Tests for Client Endpoints

import pytest
from fastapi.testclient import TestClient
from sqlalchemy import create_engine
from sqlalchemy.orm import sessionmaker
from unittest.mock import patch

from main import app, get_db
from models import Base, User, Client
from database import get_db
from security import hash_password, create_jwt_token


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
    """Create test user with Partner role"""
    user = User(
        email="partner@firm.com",
        password=hash_password("password123"),
        role="Partner"
    )
    db_session.add(user)
    db_session.commit()
    db_session.refresh(user)
    return user


@pytest.fixture
def auth_headers(test_user):
    """Create auth headers with valid JWT token"""
    token = create_jwt_token(
        data={"email": test_user.email, "role": test_user.role},
        expires_delta=None
    )
    return {"Authorization": f"Bearer {token}"}


@pytest.fixture
def test_client_data(db_session):
    """Create test client in database"""
    client = Client(
        name="Test Company",
        email="test@company.com",
        classification="Public",
        unique_code="TC001",
        is_deleted=False
    )
    db_session.add(client)
    db_session.commit()
    db_session.refresh(client)
    return client


# ============================================================================
# CREATE CLIENT TESTS
# ============================================================================

class TestCreateClient:
    """Test POST /api/v1/clients"""
    
    def test_create_client_success(self, client, auth_headers):
        """Test successful client creation"""
        response = client.post(
            "/api/v1/clients",
            json={
                "name": "New Company LLC",
                "email": "contact@newco.com",
                "classification": "Private",
                "unique_code": "NC001"
            },
            headers=auth_headers
        )
        
        assert response.status_code == 200
        data = response.json()
        assert data["name"] == "New Company LLC"
        assert data["email"] == "contact@newco.com"
    
    def test_create_client_missing_required_fields(self, client, auth_headers):
        """Test client creation with missing required fields"""
        response = client.post(
            "/api/v1/clients",
            json={
                "name": "Incomplete Company"
                # Missing email
            },
            headers=auth_headers
        )
        
        assert response.status_code == 422  # Unprocessable Entity
        data = response.json()
        assert "error_code" in data
    
    def test_create_client_invalid_email(self, client, auth_headers):
        """Test client creation with invalid email"""
        response = client.post(
            "/api/v1/clients",
            json={
                "name": "Test Company",
                "email": "not-an-email",
                "classification": "Public"
            },
            headers=auth_headers
        )
        
        assert response.status_code == 422
        data = response.json()
        assert "VALIDATION_ERROR" in data.get("error_code", "")
    
    def test_create_client_name_too_short(self, client, auth_headers):
        """Test client creation with name too short"""
        response = client.post(
            "/api/v1/clients",
            json={
                "name": "A",  # Less than 2 characters
                "email": "test@example.com",
                "classification": "Public"
            },
            headers=auth_headers
        )
        
        assert response.status_code == 422
        data = response.json()
        assert "name" in data.get("message", "").lower() or "validation" in data.get("error_code", "").lower()
    
    def test_create_client_name_too_long(self, client, auth_headers):
        """Test client creation with name too long"""
        long_name = "A" * 101  # More than 100 characters
        response = client.post(
            "/api/v1/clients",
            json={
                "name": long_name,
                "email": "test@example.com",
                "classification": "Public"
            },
            headers=auth_headers
        )
        
        assert response.status_code == 422
    
    def test_create_client_duplicate_email(self, client, auth_headers, test_client_data):
        """Test client creation with duplicate email"""
        response = client.post(
            "/api/v1/clients",
            json={
                "name": "Different Company",
                "email": test_client_data.email,  # Same email as existing client
                "classification": "Public"
            },
            headers=auth_headers
        )
        
        assert response.status_code == 409  # Conflict
        data = response.json()
        assert "CONFLICT_ERROR" in data.get("error_code", "")
    
    def test_create_client_email_sanitization(self, client, auth_headers):
        """Test that email is sanitized before saving"""
        response = client.post(
            "/api/v1/clients",
            json={
                "name": "Test Company",
                "email": "  test@example.com  ",  # Whitespace
                "classification": "Public"
            },
            headers=auth_headers
        )
        
        assert response.status_code == 200
        data = response.json()
        assert data["email"] == "test@example.com"  # Whitespace removed


# ============================================================================
# LIST CLIENTS TESTS
# ============================================================================

class TestListClients:
    """Test GET /api/v1/clients"""
    
    def test_list_clients_success(self, client, auth_headers, test_client_data):
        """Test successful client listing"""
        response = client.get(
            "/api/v1/clients",
            headers=auth_headers
        )
        
        assert response.status_code == 200
        data = response.json()
        assert isinstance(data, list)
        assert len(data) > 0
    
    def test_list_clients_excludes_deleted(self, client, auth_headers, db_session, test_client_data):
        """Test that deleted clients are excluded from listing"""
        # Mark client as deleted
        test_client_data.is_deleted = True
        db_session.commit()
        
        response = client.get(
            "/api/v1/clients",
            headers=auth_headers
        )
        
        data = response.json()
        # Deleted client should not be in list
        client_emails = [c.get("email") for c in data]
        assert test_client_data.email not in client_emails
    
    def test_list_clients_pagination(self, client, auth_headers):
        """Test client listing with pagination"""
        response = client.get(
            "/api/v1/clients?skip=0&limit=10",
            headers=auth_headers
        )
        
        assert response.status_code == 200
        data = response.json()
        assert isinstance(data, list)
    
    def test_list_clients_invalid_pagination(self, client, auth_headers):
        """Test client listing with invalid pagination"""
        # Skip must be >= 0
        response = client.get(
            "/api/v1/clients?skip=-1&limit=10",
            headers=auth_headers
        )
        
        assert response.status_code == 422
    
    def test_list_clients_limit_too_large(self, client, auth_headers):
        """Test that limit is capped at 1000"""
        response = client.get(
            "/api/v1/clients?skip=0&limit=2000",
            headers=auth_headers
        )
        
        # Should either cap at 1000 or return error
        assert response.status_code in [200, 422]
    
    def test_list_clients_with_sorting(self, client, auth_headers):
        """Test client listing with sorting"""
        response = client.get(
            "/api/v1/clients?sort=name",
            headers=auth_headers
        )
        
        assert response.status_code == 200
    
    def test_list_clients_with_descending_sort(self, client, auth_headers):
        """Test client listing with descending sort"""
        response = client.get(
            "/api/v1/clients?sort=-name",
            headers=auth_headers
        )
        
        assert response.status_code == 200
    
    def test_list_clients_invalid_sort_field(self, client, auth_headers):
        """Test client listing with invalid sort field"""
        response = client.get(
            "/api/v1/clients?sort=invalid_field",
            headers=auth_headers
        )
        
        assert response.status_code == 422


# ============================================================================
# GET CLIENT TESTS
# ============================================================================

class TestGetClient:
    """Test GET /api/v1/clients/{id}"""
    
    def test_get_client_success(self, client, auth_headers, test_client_data):
        """Test successful client retrieval"""
        response = client.get(
            f"/api/v1/clients/{test_client_data.id}",
            headers=auth_headers
        )
        
        assert response.status_code == 200
        data = response.json()
        assert data["id"] == test_client_data.id
        assert data["name"] == test_client_data.name
    
    def test_get_client_not_found(self, client, auth_headers):
        """Test retrieval of non-existent client"""
        response = client.get(
            "/api/v1/clients/99999",
            headers=auth_headers
        )
        
        assert response.status_code == 404
        data = response.json()
        assert "NOT_FOUND_ERROR" in data.get("error_code", "")
    
    def test_get_deleted_client_not_found(self, client, auth_headers, db_session, test_client_data):
        """Test that deleted client returns 404"""
        test_client_data.is_deleted = True
        db_session.commit()
        
        response = client.get(
            f"/api/v1/clients/{test_client_data.id}",
            headers=auth_headers
        )
        
        assert response.status_code == 404


# ============================================================================
# DELETE CLIENT TESTS
# ============================================================================

class TestDeleteClient:
    """Test DELETE /api/v1/clients/{id}"""
    
    def test_delete_client_success(self, client, auth_headers, test_client_data):
        """Test successful client deletion"""
        response = client.delete(
            f"/api/v1/clients/{test_client_data.id}",
            headers=auth_headers
        )
        
        assert response.status_code == 200
        
        # Verify client is now deleted (soft delete)
        response = client.get(
            f"/api/v1/clients/{test_client_data.id}",
            headers=auth_headers
        )
        assert response.status_code == 404
    
    def test_delete_client_not_found(self, client, auth_headers):
        """Test deletion of non-existent client"""
        response = client.delete(
            "/api/v1/clients/99999",
            headers=auth_headers
        )
        
        assert response.status_code == 404
    
    def test_delete_client_requires_partner_role(self, client, db_session):
        """Test that only Partner role can delete clients"""
        # Create user with different role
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
        
        # Create test client
        test_client = Client(
            name="Test Company",
            email="test@company.com",
            classification="Public",
            unique_code="TC001"
        )
        db_session.add(test_client)
        db_session.commit()
        
        # Try to delete with Manager role
        response = client.delete(
            f"/api/v1/clients/{test_client.id}",
            headers=headers
        )
        
        assert response.status_code == 403  # Forbidden


# ============================================================================
# CLIENT ENGAGEMENTS TESTS
# ============================================================================

class TestClientEngagements:
    """Test GET /api/v1/clients/{id}/engagements"""
    
    def test_get_client_engagements_success(self, client, auth_headers, test_client_data):
        """Test successful retrieval of client engagements"""
        response = client.get(
            f"/api/v1/clients/{test_client_data.id}/engagements",
            headers=auth_headers
        )
        
        assert response.status_code == 200
        data = response.json()
        assert isinstance(data, list)
    
    def test_get_client_engagements_not_found(self, client, auth_headers):
        """Test retrieval of engagements for non-existent client"""
        response = client.get(
            "/api/v1/clients/99999/engagements",
            headers=auth_headers
        )
        
        assert response.status_code == 404


# ============================================================================
# ERROR HANDLING TESTS
# ============================================================================

class TestClientErrorHandling:
    """Test error handling in client endpoints"""
    
    def test_error_response_format(self, client, auth_headers):
        """Test that error responses have standard format"""
        response = client.post(
            "/api/v1/clients",
            json={
                "name": "A",  # Too short
                "email": "invalid-email"
            },
            headers=auth_headers
        )
        
        assert response.status_code in [400, 422]
        data = response.json()
        
        # Standard error fields
        assert "error_code" in data or "detail" in data
    
    def test_database_error_handling(self, client, auth_headers):
        """Test handling of database errors"""
        with patch('clients.db.add') as mock_add:
            mock_add.side_effect = Exception("Database error")
            
            response = client.post(
                "/api/v1/clients",
                json={
                    "name": "Test Company",
                    "email": "test@example.com"
                },
                headers=auth_headers
            )
            
            # Should handle error gracefully
            assert response.status_code in [400, 500]


if __name__ == "__main__":
    pytest.main([__file__, "-v", "-s"])
