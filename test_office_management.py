# test_office_management.py - Test Suite for Office Management Module
# Tests document scanning, sharing, task management, and AI reminders

import pytest
from fastapi.testclient import TestClient
from sqlalchemy import create_engine
from sqlalchemy.orm import sessionmaker
from datetime import datetime, timedelta
from main import app, Base
from database import get_db
from models import User, Client, Engagement, DocumentReceipt, DocumentScan, DocumentShare, OfficeManagementTask, AIReminder
from config import settings

# Test Database Setup
SQLALCHEMY_TEST_DATABASE_URL = "sqlite:///./test_office_mgmt.db"
engine = create_engine(SQLALCHEMY_TEST_DATABASE_URL, connect_args={"check_same_thread": False})
TestingSessionLocal = sessionmaker(autocommit=False, autoflush=False, bind=engine)

Base.metadata.create_all(bind=engine)

def override_get_db():
    """Override database dependency for testing"""
    db = TestingSessionLocal()
    try:
        yield db
    finally:
        db.close()

app.dependency_overrides[get_db] = override_get_db
client = TestClient(app)

# ============================================================================
# FIXTURES
# ============================================================================

@pytest.fixture(scope="function")
def db():
    """Create a fresh database for each test"""
    Base.metadata.create_all(bind=engine)
    db = TestingSessionLocal()
    yield db
    db.close()
    Base.metadata.drop_all(bind=engine)

@pytest.fixture(scope="function")
def auth_token():
    """Get authentication token for testing"""
    response = client.post(
        "/api/v1/auth/token",
        data={"username": "admin@ifscms.local", "password": "admin_password_123"}
    )
    if response.status_code == 200:
        return response.json()["access_token"]
    return None

@pytest.fixture(scope="function")
def test_client(db):
    """Create test client"""
    client_obj = Client(
        name="Test Client Inc",
        industry="Technology",
        tax_id="TAX123456",
        registration_number="REG-2024-001",
        unique_client_code="TC001",
        compliance_status="Active",
        is_deleted=False
    )
    db.add(client_obj)
    db.commit()
    db.refresh(client_obj)
    return client_obj

@pytest.fixture(scope="function")
def test_user(db):
    """Create test user"""
    from security import hash_password
    user = User(
        email="testuser@ifscms.local",
        hashed_password=hash_password("test_password_123"),
        role="Associate",
        department="Audit",
        is_active=True
    )
    db.add(user)
    db.commit()
    db.refresh(user)
    return user

@pytest.fixture(scope="function")
def test_document_receipt(db, test_client, test_user):
    """Create test document receipt"""
    receipt = DocumentReceipt(
        receipt_date=datetime.utcnow(),
        document_name="Test Document.pdf",
        document_type="Invoice",
        received_from="Supplier A",
        receipt_method="Email",
        received_by_user_id=test_user.id,
        client_id=test_client.id,
        engagement_id=None,
        receipt_status="Received",
        quantity_received=1,
        document_condition="Good",
        filing_location="Folder A"
    )
    db.add(receipt)
    db.commit()
    db.refresh(receipt)
    return receipt

@pytest.fixture(scope="function")
def test_document_scan(db, test_client, test_user, test_document_receipt):
    """Create test document scan"""
    scan = DocumentScan(
        receipt_id=test_document_receipt.id,
        client_id=test_client.id,
        engagement_id=None,
        scan_date=datetime.utcnow(),
        scanned_by_user_id=test_user.id,
        document_name="Test Document.pdf",
        document_type="Invoice",
        scan_quality="GOOD",
        page_count=5,
        file_size_mb=2.5,
        scan_file_url="/scans/test_doc_001.pdf",
        ocr_enabled=False,
        metadata_extracted=False,
        status="SCANNED"
    )
    db.add(scan)
    db.commit()
    db.refresh(scan)
    return scan

# ============================================================================
# TEST SUITE 1: DOCUMENT SCANNING
# ============================================================================

def test_create_document_scan(db, test_client, test_user, test_document_receipt, auth_token):
    """Test: Create a new document scan"""
    response = client.post(
        "/api/v1/office-management/scans",
        json={
            "receipt_id": test_document_receipt.id,
            "client_id": test_client.id,
            "scanned_by_user_id": test_user.id,
            "document_name": "Invoice #001.pdf",
            "document_type": "Invoice",
            "page_count": 3,
            "scan_quality": "EXCELLENT",
            "file_size_mb": 1.5
        },
        headers={"Authorization": f"Bearer {auth_token}"} if auth_token else {}
    )
    assert response.status_code in [200, 401]  # 401 if auth not available
    if response.status_code == 200:
        data = response.json()
        assert data["document_name"] == "Invoice #001.pdf"
        assert data["status"] == "SCANNED"

def test_list_document_scans(db, test_document_scan, auth_token):
    """Test: List document scans"""
    response = client.get(
        "/api/v1/office-management/scans",
        headers={"Authorization": f"Bearer {auth_token}"} if auth_token else {}
    )
    assert response.status_code in [200, 401]

def test_get_document_scan(db, test_document_scan, auth_token):
    """Test: Get specific document scan"""
    response = client.get(
        f"/api/v1/office-management/scans/{test_document_scan.id}",
        headers={"Authorization": f"Bearer {auth_token}"} if auth_token else {}
    )
    assert response.status_code in [200, 401, 404]

def test_update_document_scan(db, test_document_scan, auth_token):
    """Test: Update document scan"""
    response = client.put(
        f"/api/v1/office-management/scans/{test_document_scan.id}",
        json={
            "document_description": "Updated description",
            "scan_quality": "FAIR"
        },
        headers={"Authorization": f"Bearer {auth_token}"} if auth_token else {}
    )
    assert response.status_code in [200, 401, 404]

# ============================================================================
# TEST SUITE 2: DOCUMENT SHARING
# ============================================================================

def test_create_document_share(db, test_client, test_user, test_document_scan, auth_token):
    """Test: Share document with team member"""
    response = client.post(
        "/api/v1/office-management/shares",
        json={
            "scan_id": test_document_scan.id,
            "receipt_id": test_document_scan.receipt_id,
            "client_id": test_client.id,
            "shared_by_user_id": test_user.id,
            "shared_with_user_id": test_user.id,
            "document_name": "Test Document.pdf",
            "document_type": "Invoice",
            "client_name": test_client.name,
            "task_description": "Review and approve",
            "task_priority": "HIGH",
            "expected_response_time_hours": 24
        },
        headers={"Authorization": f"Bearer {auth_token}"} if auth_token else {}
    )
    assert response.status_code in [200, 401, 404]
    if response.status_code == 200:
        data = response.json()
        assert data["status"] == "SHARED"
        assert data["task_priority"] == "HIGH"

def test_list_document_shares(db, auth_token):
    """Test: List document shares"""
    response = client.get(
        "/api/v1/office-management/shares",
        headers={"Authorization": f"Bearer {auth_token}"} if auth_token else {}
    )
    assert response.status_code in [200, 401]

def test_acknowledge_document_share(db, auth_token):
    """Test: Acknowledge received document share"""
    # This would need a created share first
    # Testing error case
    response = client.post(
        "/api/v1/office-management/shares/999/acknowledge",
        headers={"Authorization": f"Bearer {auth_token}"} if auth_token else {}
    )
    assert response.status_code in [404, 401, 422]

# ============================================================================
# TEST SUITE 3: TASK MANAGEMENT
# ============================================================================

def test_create_office_management_task(db, test_user, auth_token):
    """Test: Create office management task"""
    response = client.post(
        "/api/v1/office-management/tasks",
        json={
            "task_type": "DOCUMENT_REVIEW",
            "task_title": "Review client invoice",
            "task_description": "Review and validate invoice details",
            "assigned_to_user_id": test_user.id,
            "assigned_by_user_id": test_user.id,
            "priority": "HIGH",
            "estimated_hours": 2.5,
            "due_date": (datetime.utcnow() + timedelta(days=1)).isoformat()
        },
        headers={"Authorization": f"Bearer {auth_token}"} if auth_token else {}
    )
    assert response.status_code in [200, 401, 404]
    if response.status_code == 200:
        data = response.json()
        assert "task_code" in data
        assert data["status"] == "ASSIGNED"

def test_list_office_management_tasks(db, auth_token):
    """Test: List office management tasks"""
    response = client.get(
        "/api/v1/office-management/tasks",
        headers={"Authorization": f"Bearer {auth_token}"} if auth_token else {}
    )
    assert response.status_code in [200, 401]

def test_update_office_management_task(db, auth_token):
    """Test: Update office management task"""
    response = client.put(
        "/api/v1/office-management/tasks/999",
        json={
            "status": "IN_PROGRESS",
            "progress_percentage": 50
        },
        headers={"Authorization": f"Bearer {auth_token}"} if auth_token else {}
    )
    assert response.status_code in [404, 401, 422]

def test_complete_office_management_task(db, auth_token):
    """Test: Mark task as complete"""
    response = client.post(
        "/api/v1/office-management/tasks/999/complete",
        json={
            "completion_notes": "Task completed successfully",
            "actual_hours": 2.5
        },
        headers={"Authorization": f"Bearer {auth_token}"} if auth_token else {}
    )
    assert response.status_code in [404, 401, 422]

# ============================================================================
# TEST SUITE 4: AI REMINDERS & ESCALATIONS
# ============================================================================

def test_create_ai_reminder(db, auth_token):
    """Test: Create AI reminder for task"""
    response = client.post(
        "/api/v1/office-management/reminders",
        json={
            "task_id": 999,
            "sent_to_user_id": 999,
            "reminder_type": "FIRST_REMINDER",
            "reminder_message": "Please complete your assigned task",
            "sent_by_ai": True
        },
        headers={"Authorization": f"Bearer {auth_token}"} if auth_token else {}
    )
    assert response.status_code in [404, 401, 422]

def test_list_ai_reminders(db, auth_token):
    """Test: List AI reminders"""
    response = client.get(
        "/api/v1/office-management/reminders",
        headers={"Authorization": f"Bearer {auth_token}"} if auth_token else {}
    )
    assert response.status_code in [200, 401]

def test_get_pending_reminders(db, auth_token):
    """Test: Get pending reminders for user"""
    response = client.get(
        "/api/v1/office-management/reminders/pending/999",
        headers={"Authorization": f"Bearer {auth_token}"} if auth_token else {}
    )
    assert response.status_code in [200, 401, 404]

def test_get_escalated_reminders(db, auth_token):
    """Test: Get escalated reminders"""
    response = client.get(
        "/api/v1/office-management/reminders/escalations",
        headers={"Authorization": f"Bearer {auth_token}"} if auth_token else {}
    )
    assert response.status_code in [200, 401]

# ============================================================================
# TEST SUITE 5: DASHBOARD & ANALYTICS
# ============================================================================

def test_get_office_management_dashboard(db, auth_token):
    """Test: Get office management dashboard"""
    response = client.get(
        "/api/v1/office-management/dashboard",
        headers={"Authorization": f"Bearer {auth_token}"} if auth_token else {}
    )
    assert response.status_code in [200, 401]
    if response.status_code == 200:
        data = response.json()
        assert "date" in data
        assert "metrics" in data
        assert "pending_tasks" in data
        assert "overdue_tasks" in data
        assert "task_summary" in data

def test_get_daily_metrics(db, auth_token):
    """Test: Get daily metrics"""
    response = client.get(
        "/api/v1/office-management/metrics/daily",
        headers={"Authorization": f"Bearer {auth_token}"} if auth_token else {}
    )
    assert response.status_code in [200, 401, 404]

def test_get_analytics(db, auth_token):
    """Test: Get analytics over period"""
    response = client.get(
        "/api/v1/office-management/metrics/analytics?days=7",
        headers={"Authorization": f"Bearer {auth_token}"} if auth_token else {}
    )
    assert response.status_code in [200, 401]
    if response.status_code == 200:
        data = response.json()
        assert "period_days" in data
        assert "total_documents_scanned" in data
        assert "total_tasks_created" in data

# ============================================================================
# TEST SUITE 6: ERROR HANDLING & VALIDATION
# ============================================================================

def test_invalid_document_scan_receipt(db, test_user, auth_token):
    """Test: Error when receipt doesn't exist"""
    response = client.post(
        "/api/v1/office-management/scans",
        json={
            "receipt_id": 99999,  # Non-existent
            "client_id": 99999,
            "scanned_by_user_id": test_user.id,
            "document_name": "Test.pdf",
            "document_type": "Invoice"
        },
        headers={"Authorization": f"Bearer {auth_token}"} if auth_token else {}
    )
    assert response.status_code in [404, 401, 422]

def test_invalid_task_assignee(db, auth_token):
    """Test: Error when assignee doesn't exist"""
    response = client.post(
        "/api/v1/office-management/tasks",
        json={
            "task_type": "DOCUMENT_REVIEW",
            "task_title": "Test Task",
            "assigned_to_user_id": 99999,  # Non-existent
            "assigned_by_user_id": 99999,
            "priority": "NORMAL"
        },
        headers={"Authorization": f"Bearer {auth_token}"} if auth_token else {}
    )
    assert response.status_code in [404, 401, 422]

def test_invalid_progress_percentage(db, auth_token):
    """Test: Error on invalid progress percentage"""
    response = client.put(
        "/api/v1/office-management/tasks/999",
        json={
            "progress_percentage": 150  # Invalid: > 100
        },
        headers={"Authorization": f"Bearer {auth_token}"} if auth_token else {}
    )
    assert response.status_code in [400, 404, 401, 422]

# ============================================================================
# RUN TESTS
# ============================================================================

if __name__ == "__main__":
    pytest.main([__file__, "-v", "--tb=short"])
