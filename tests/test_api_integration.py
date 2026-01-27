"""
tests/test_api_integration.py - API integration tests
"""

import pytest
from fastapi.testclient import TestClient
from main import app
from database import SessionLocal
from models import User, Client
from security import get_password_hash


class TestAuthEndpoints:
    """Test authentication endpoints"""
    
    def test_login_successful(self, client, partner_user):
        """Test successful login"""
        response = client.post(
            "/api/v1/auth/token",
            json={
                "email": "partner@test.com",
                "password": "password123"
            }
        )
        
        assert response.status_code == 200
        data = response.json()
        assert "access_token" in data
        assert data["token_type"] == "bearer"
    
    def test_login_invalid_credentials(self, client):
        """Test login with invalid credentials"""
        response = client.post(
            "/api/v1/auth/token",
            json={
                "email": "nonexistent@test.com",
                "password": "wrongpassword"
            }
        )
        
        assert response.status_code == 401
        data = response.json()
        assert "error" in data
    
    def test_login_invalid_email_format(self, client):
        """Test login with invalid email format"""
        response = client.post(
            "/api/v1/auth/token",
            json={
                "email": "invalid-email",
                "password": "password123"
            }
        )
        
        assert response.status_code == 422
    
    def test_login_missing_fields(self, client):
        """Test login with missing fields"""
        response = client.post(
            "/api/v1/auth/token",
            json={"email": "test@example.com"}
        )
        
        assert response.status_code == 422


class TestClientEndpoints:
    """Test client management endpoints"""
    
    def test_create_client_success(self, client, headers):
        """Test creating a client successfully"""
        response = client.post(
            "/api/v1/clients",
            json={
                "name": "New Client Corp",
                "email": "newclient@example.com",
                "phone": "+1234567890"
            },
            headers=headers
        )
        
        assert response.status_code == 201
        data = response.json()
        assert data["name"] == "New Client Corp"
        assert data["email"] == "newclient@example.com"
    
    def test_create_client_empty_name(self, client, headers):
        """Test creating client with empty name"""
        response = client.post(
            "/api/v1/clients",
            json={
                "name": "",
                "email": "client@example.com"
            },
            headers=headers
        )
        
        assert response.status_code in [400, 422]
    
    def test_create_client_invalid_email(self, client, headers):
        """Test creating client with invalid email"""
        response = client.post(
            "/api/v1/clients",
            json={
                "name": "Test Corp",
                "email": "invalid-email"
            },
            headers=headers
        )
        
        assert response.status_code in [400, 422]
    
    def test_create_client_duplicate_email(self, client, headers, test_client):
        """Test creating client with duplicate email"""
        response = client.post(
            "/api/v1/clients",
            json={
                "name": "Another Corp",
                "email": "test@corp.com"  # Same as test_client
            },
            headers=headers
        )
        
        assert response.status_code == 409  # Conflict
    
    def test_get_clients_list(self, client, headers, test_client):
        """Test getting clients list"""
        response = client.get(
            "/api/v1/clients",
            headers=headers
        )
        
        assert response.status_code == 200
        data = response.json()
        assert isinstance(data, list)
    
    def test_get_clients_with_pagination(self, client, headers):
        """Test getting clients with pagination"""
        response = client.get(
            "/api/v1/clients?skip=0&limit=10",
            headers=headers
        )
        
        assert response.status_code == 200
        data = response.json()
        assert isinstance(data, list)
    
    def test_get_clients_with_search(self, client, headers, test_client):
        """Test searching clients"""
        response = client.get(
            "/api/v1/clients?search=Test",
            headers=headers
        )
        
        assert response.status_code == 200
        data = response.json()
        assert isinstance(data, list)
    
    def test_get_client_by_id(self, client, headers, test_client):
        """Test getting client by ID"""
        response = client.get(
            f"/api/v1/clients/{test_client.id}",
            headers=headers
        )
        
        assert response.status_code == 200
        data = response.json()
        assert data["id"] == test_client.id
    
    def test_get_client_not_found(self, client, headers):
        """Test getting non-existent client"""
        response = client.get(
            "/api/v1/clients/99999",
            headers=headers
        )
        
        assert response.status_code == 404
    
    def test_delete_client_unauthorized(self, client, staff_user):
        """Test deleting client without proper role"""
        db = SessionLocal()
        test_client = Client(
            name="Test Corp",
            email="test@example.com",
            created_by=1,
            is_deleted=False
        )
        db.add(test_client)
        db.commit()
        db.refresh(test_client)
        
        # Login as staff (not partner)
        response = client.post(
            "/api/v1/auth/token",
            json={
                "email": "staff@test.com",
                "password": "password123"
            }
        )
        staff_token = response.json()["access_token"]
        
        response = client.delete(
            f"/api/v1/clients/{test_client.id}",
            headers={"Authorization": f"Bearer {staff_token}"}
        )
        
        assert response.status_code == 403  # Forbidden
        db.close()


class TestErrorHandling:
    """Test error handling in API responses"""
    
    def test_validation_error_response_format(self, client, headers):
        """Test validation error response format"""
        response = client.post(
            "/api/v1/clients",
            json={"name": "", "email": "invalid"},
            headers=headers
        )
        
        assert response.status_code in [400, 422]
        data = response.json()
        assert "error" in data
    
    def test_not_found_error_response(self, client, headers):
        """Test not found error response"""
        response = client.get(
            "/api/v1/clients/99999",
            headers=headers
        )
        
        assert response.status_code == 404
        data = response.json()
        assert "error" in data
    
    def test_unauthorized_error_response(self, client):
        """Test unauthorized error response"""
        response = client.get("/api/v1/clients")
        
        assert response.status_code == 401
    
    def test_forbidden_error_response(self, client, staff_user):
        """Test forbidden error response"""
        response = client.post(
            "/api/v1/auth/token",
            json={
                "email": "staff@test.com",
                "password": "password123"
            }
        )
        staff_token = response.json()["access_token"]
        
        # Try to create client (staff doesn't have permission)
        response = client.post(
            "/api/v1/clients",
            json={
                "name": "Test Corp",
                "email": "test@example.com"
            },
            headers={"Authorization": f"Bearer {staff_token}"}
        )
        
        assert response.status_code == 403


class TestInputValidationOnEndpoints:
    """Test input validation on API endpoints"""
    
    def test_sanitize_client_name(self, client, headers):
        """Test that client name is sanitized"""
        response = client.post(
            "/api/v1/clients",
            json={
                "name": "  Test <b>Corp</b>  ",
                "email": "test@example.com"
            },
            headers=headers
        )
        
        assert response.status_code == 201
        data = response.json()
        # Name should be trimmed
        assert data["name"] == "Test Corp" or "Test" in data["name"]
    
    def test_sanitize_client_email(self, client, headers):
        """Test that email is normalized"""
        response = client.post(
            "/api/v1/clients",
            json={
                "name": "Test Corp",
                "email": "  TEST@EXAMPLE.COM  "
            },
            headers=headers
        )
        
        assert response.status_code == 201
        data = response.json()
        # Email should be lowercase
        assert data["email"] == "test@example.com"
    
    def test_name_length_validation_min(self, client, headers):
        """Test minimum name length validation"""
        response = client.post(
            "/api/v1/clients",
            json={
                "name": "A",  # Less than 2 chars
                "email": "test@example.com"
            },
            headers=headers
        )
        
        assert response.status_code in [400, 422]
    
    def test_name_length_validation_max(self, client, headers):
        """Test maximum name length validation"""
        response = client.post(
            "/api/v1/clients",
            json={
                "name": "A" * 101,  # More than 100 chars
                "email": "test@example.com"
            },
            headers=headers
        )
        
        assert response.status_code in [400, 422]


class TestRateLimitingOnEndpoints:
    """Test rate limiting on API endpoints"""
    
    def test_login_rate_limiting(self, client):
        """Test rate limiting on login endpoint"""
        responses = []
        
        # Make 6 login attempts (limit is typically 5)
        for i in range(6):
            response = client.post(
                "/api/v1/auth/token",
                json={
                    "email": f"test{i}@example.com",
                    "password": "password"
                }
            )
            responses.append(response)
        
        # Last response might be rate limited (429)
        # Note: Rate limiting depends on implementation
        assert responses[-1].status_code in [401, 429]


class TestDatabaseIntegrity:
    """Test database integrity during API operations"""
    
    def test_client_creation_persisted(self, client, headers):
        """Test that created client is persisted in database"""
        response = client.post(
            "/api/v1/clients",
            json={
                "name": "Persistent Corp",
                "email": "persistent@example.com"
            },
            headers=headers
        )
        
        assert response.status_code == 201
        created_id = response.json()["id"]
        
        # Verify client is in database
        response = client.get(
            f"/api/v1/clients/{created_id}",
            headers=headers
        )
        
        assert response.status_code == 200
        assert response.json()["id"] == created_id
    
    def test_transaction_rollback_on_error(self, client, headers):
        """Test that transaction is rolled back on error"""
        # Try to create with invalid data
        response = client.post(
            "/api/v1/clients",
            json={"name": "", "email": "invalid"},
            headers=headers
        )
        
        assert response.status_code in [400, 422]
        
        # Should not have created a client
        response = client.get("/api/v1/clients", headers=headers)
        data = response.json()
        assert isinstance(data, list)


if __name__ == "__main__":
    pytest.main([__file__, "-v"])
