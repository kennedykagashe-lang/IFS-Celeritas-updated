# test_overdue_reporting_api.py - API Integration Tests for Overdue Reporting
from datetime import datetime, timedelta
from fastapi.testclient import TestClient
from sqlalchemy import create_engine
from sqlalchemy.orm import sessionmaker
import os
import json

from main import app
from database import get_db, Base
from models import User, Invoice, Engagement, Client
from security import get_password_hash, create_jwt_token

# Setup test database
TEST_SQLALCHEMY_DATABASE_URL = "sqlite:///./test_overdue_api.db"
engine = create_engine(TEST_SQLALCHEMY_DATABASE_URL, connect_args={"check_same_thread": False})
TestingSessionLocal = sessionmaker(autocommit=False, autoflush=False, bind=engine)

def override_get_db():
    try:
        db = TestingSessionLocal()
        yield db
    finally:
        db.close()

app.dependency_overrides[get_db] = override_get_db
client = TestClient(app)

def setup_test_data():
    """Create test database and populate with sample data"""
    if os.path.exists("test_overdue_api.db"):
        os.remove("test_overdue_api.db")
    
    Base.metadata.create_all(bind=engine)
    db = TestingSessionLocal()
    
    try:
        # Create test users
        partner = User(
            email="partner@firm.com",
            role="Partner",
            department="Audit",
            hashed_password=get_password_hash("pass123"),
            is_active=True
        )
        manager = User(
            email="manager@firm.com",
            role="Manager",
            department="Finance",
            hashed_password=get_password_hash("pass123"),
            is_active=True
        )
        admin = User(
            email="admin@firm.com",
            role="Admin",
            department="IT",
            hashed_password=get_password_hash("pass123"),
            is_active=True
        )
        associate = User(
            email="associate@firm.com",
            role="Associate",
            department="Audit",
            hashed_password=get_password_hash("pass123"),
            is_active=True
        )
        db.add_all([partner, manager, admin, associate])
        db.commit()
        
        # Create test clients
        clients = [
            Client(name="ABC Corp", industry="Tech", registration_number="R1",
                   tax_id="T1", unique_client_code="C1"),
            Client(name="XYZ Ltd", industry="Finance", registration_number="R2",
                   tax_id="T2", unique_client_code="C2"),
            Client(name="123 Industries", industry="Manufacturing", registration_number="R3",
                   tax_id="T3", unique_client_code="C3"),
        ]
        db.add_all(clients)
        db.commit()
        
        # Create test engagements
        engagements = [
            Engagement(id="A2025-ABC", client_id=clients[0].id, service_type="Audit",
                      status="Active", start_date=datetime.now() - timedelta(days=120),
                      end_date=datetime.now(), unique_engagement_code="A2025-ABC"),
            Engagement(id="A2025-XYZ", client_id=clients[1].id, service_type="Audit",
                      status="Active", start_date=datetime.now() - timedelta(days=120),
                      end_date=datetime.now(), unique_engagement_code="A2025-XYZ"),
            Engagement(id="A2025-123", client_id=clients[2].id, service_type="Audit",
                      status="Active", start_date=datetime.now() - timedelta(days=120),
                      end_date=datetime.now(), unique_engagement_code="A2025-123"),
        ]
        db.add_all(engagements)
        db.commit()
        
        # Create test invoices
        invoices = [
            # Recent (not overdue)
            Invoice(engagement_id=engagements[0].id, invoice_date=datetime.now() - timedelta(days=5),
                   total_billed_amount=25000.00, status="Sent"),
            
            # 30-45 days overdue
            Invoice(engagement_id=engagements[0].id, invoice_date=datetime.now() - timedelta(days=35),
                   total_billed_amount=15000.00, status="Sent"),
            Invoice(engagement_id=engagements[1].id, invoice_date=datetime.now() - timedelta(days=42),
                   total_billed_amount=22000.00, status="Sent"),
            
            # 60-90 days overdue
            Invoice(engagement_id=engagements[1].id, invoice_date=datetime.now() - timedelta(days=75),
                   total_billed_amount=18000.00, status="Sent"),
            Invoice(engagement_id=engagements[2].id, invoice_date=datetime.now() - timedelta(days=85),
                   total_billed_amount=32000.00, status="Sent"),
            
            # 90+ days overdue
            Invoice(engagement_id=engagements[2].id, invoice_date=datetime.now() - timedelta(days=120),
                   total_billed_amount=45000.00, status="Sent"),
            Invoice(engagement_id=engagements[0].id, invoice_date=datetime.now() - timedelta(days=110),
                   total_billed_amount=38000.00, status="Sent"),
            
            # Paid (should be excluded)
            Invoice(engagement_id=engagements[1].id, invoice_date=datetime.now() - timedelta(days=50),
                   total_billed_amount=20000.00, status="Paid"),
        ]
        db.add_all(invoices)
        db.commit()
        
        return partner, manager, admin, associate
    finally:
        db.close()

def get_auth_token(email, role):
    """Generate JWT token for testing"""
    return create_jwt_token(
        data={"sub": email, "role": role},
        expires_delta=timedelta(minutes=30)
    )

def test_overdue_report_endpoint():
    """Test GET /api/v1/reporting/overdue-report"""
    print("\n" + "="*80)
    print("TEST 1: GET /api/v1/reporting/overdue-report")
    print("="*80)
    
    partner, _, _, _ = setup_test_data()
    token = get_auth_token(partner.email, partner.role)
    headers = {"Authorization": f"Bearer {token}"}
    
    # Test default threshold (30 days)
    response = client.get("/api/v1/reporting/overdue-report", headers=headers)
    assert response.status_code == 200, f"Expected 200, got {response.status_code}: {response.text}"
    data = response.json()
    
    assert "total_count" in data
    assert "total_amount" in data
    assert "overdue_invoices" in data
    assert len(data["overdue_invoices"]) == 6  # 6 invoices >30 days old
    assert data["total_count"] == 6
    
    print(f"✓ Response status: {response.status_code}")
    print(f"✓ Overdue invoices (30+ days): {data['total_count']}")
    print(f"✓ Total amount overdue: ${data['total_amount']:,.2f}")
    
    # Test custom threshold (60 days)
    response = client.get("/api/v1/reporting/overdue-report?days_threshold=60", headers=headers)
    assert response.status_code == 200
    data = response.json()
    assert len(data["overdue_invoices"]) == 4  # 4 invoices >60 days old
    print(f"✓ Overdue invoices (60+ days): {data['total_count']}")
    
    # Test custom threshold (90 days)
    response = client.get("/api/v1/reporting/overdue-report?days_threshold=90", headers=headers)
    assert response.status_code == 200
    data = response.json()
    assert len(data["overdue_invoices"]) == 2  # 2 invoices >90 days old
    print(f"✓ Overdue invoices (90+ days): {data['total_count']}")
    
    print("✅ GET /overdue-report test passed!")

def test_overdue_by_client_endpoint():
    """Test GET /api/v1/reporting/overdue-by-client"""
    print("\n" + "="*80)
    print("TEST 2: GET /api/v1/reporting/overdue-by-client")
    print("="*80)
    
    manager, _, _, _ = setup_test_data()
    token = get_auth_token(manager.email, manager.role)
    headers = {"Authorization": f"Bearer {token}"}
    
    response = client.get("/api/v1/reporting/overdue-by-client", headers=headers)
    assert response.status_code == 200
    data = response.json()
    
    assert "total_clients_with_overdue" in data
    assert "by_client" in data
    assert data["total_clients_with_overdue"] == 3
    
    print(f"✓ Response status: {response.status_code}")
    print(f"✓ Clients with overdue invoices: {data['total_clients_with_overdue']}")
    print(f"✓ Clients included:")
    for client_data in data["by_client"]:
        print(f"  - {client_data['client_name']}: ${client_data['total_amount']:,.2f} ({client_data['invoice_count']} invoices)")
    
    # Verify aggregation
    assert any(c["client_name"] == "ABC Corp" for c in data["by_client"])
    assert any(c["client_name"] == "XYZ Ltd" for c in data["by_client"])
    assert any(c["client_name"] == "123 Industries" for c in data["by_client"])
    
    print("✅ GET /overdue-by-client test passed!")

def test_overdue_aging_endpoint():
    """Test GET /api/v1/reporting/overdue-aging"""
    print("\n" + "="*80)
    print("TEST 3: GET /api/v1/reporting/overdue-aging")
    print("="*80)
    
    _, admin, _, _ = setup_test_data()
    token = get_auth_token(admin.email, admin.role)
    headers = {"Authorization": f"Bearer {token}"}
    
    response = client.get("/api/v1/reporting/overdue-aging", headers=headers)
    assert response.status_code == 200
    data = response.json()
    
    assert "30_to_60_days" in data
    assert "61_to_90_days" in data
    assert "over_90_days" in data
    
    print(f"✓ Response status: {response.status_code}")
    print(f"✓ 30-60 days: {data['30_to_60_days']['count']} invoices (${data['30_to_60_days']['total_amount']:,.2f})")
    print(f"✓ 61-90 days: {data['61_to_90_days']['count']} invoices (${data['61_to_90_days']['total_amount']:,.2f})")
    print(f"✓ 91+ days (Critical): {data['over_90_days']['count']} invoices (${data['over_90_days']['total_amount']:,.2f})")
    
    assert data["30_to_60_days"]["count"] == 2
    assert data["61_to_90_days"]["count"] == 2
    assert data["over_90_days"]["count"] == 2
    
    print("✅ GET /overdue-aging test passed!")

def test_send_weekly_report_endpoint():
    """Test POST /api/v1/reporting/send-weekly-report"""
    print("\n" + "="*80)
    print("TEST 4: POST /api/v1/reporting/send-weekly-report")
    print("="*80)
    
    _, _, admin, _ = setup_test_data()
    token = get_auth_token(admin.email, admin.role)
    headers = {"Authorization": f"Bearer {token}"}
    
    response = client.post("/api/v1/reporting/send-weekly-report", headers=headers)
    assert response.status_code == 200
    data = response.json()
    
    assert "message" in data
    assert "recipients_count" in data
    assert data["recipients_count"] > 0
    
    print(f"✓ Response status: {response.status_code}")
    print(f"✓ Message: {data['message']}")
    print(f"✓ Recipients count: {data['recipients_count']}")
    
    # Test with custom threshold
    response = client.post("/api/v1/reporting/send-weekly-report?days_threshold=60", headers=headers)
    assert response.status_code == 200
    print(f"✓ Custom threshold (60 days) accepted")
    
    print("✅ POST /send-weekly-report test passed!")

def test_authorization():
    """Test role-based access control"""
    print("\n" + "="*80)
    print("TEST 5: Authorization & RBAC")
    print("="*80)
    
    _, _, _, associate = setup_test_data()
    token = get_auth_token(associate.email, associate.role)
    headers = {"Authorization": f"Bearer {token}"}
    
    # Associate should be denied
    response = client.get("/api/v1/reporting/overdue-report", headers=headers)
    assert response.status_code == 403, f"Expected 403 Forbidden, got {response.status_code}"
    print(f"✓ Associate denied access (403): {response.status_code}")
    
    # No auth should be denied
    response = client.get("/api/v1/reporting/overdue-report")
    assert response.status_code == 403, f"Expected 403 Forbidden, got {response.status_code}"
    print(f"✓ No auth denied (403): {response.status_code}")
    
    print("✅ Authorization test passed!")

def test_invalid_threshold():
    """Test invalid threshold values"""
    print("\n" + "="*80)
    print("TEST 6: Input Validation")
    print("="*80)
    
    partner, _, _, _ = setup_test_data()
    token = get_auth_token(partner.email, partner.role)
    headers = {"Authorization": f"Bearer {token}"}
    
    # Negative threshold
    response = client.get("/api/v1/reporting/overdue-report?days_threshold=-5", headers=headers)
    assert response.status_code in [200, 422]  # Either processes with 0 or rejects with 422
    print(f"✓ Negative threshold handling: {response.status_code}")
    
    # Very large threshold
    response = client.get("/api/v1/reporting/overdue-report?days_threshold=999", headers=headers)
    assert response.status_code == 200
    data = response.json()
    assert data["total_count"] == 0  # No invoices older than 999 days
    print(f"✓ Large threshold (999 days): 0 invoices returned")
    
    print("✅ Input validation test passed!")

if __name__ == "__main__":
    try:
        test_overdue_report_endpoint()
        test_overdue_by_client_endpoint()
        test_overdue_aging_endpoint()
        test_send_weekly_report_endpoint()
        test_authorization()
        test_invalid_threshold()
        
        print("\n" + "="*80)
        print("✅ ALL API INTEGRATION TESTS PASSED!")
        print("="*80)
        
    except AssertionError as e:
        print(f"\n❌ Test failed: {e}")
        import traceback
        traceback.print_exc()
    except Exception as e:
        print(f"\n❌ Unexpected error: {e}")
        import traceback
        traceback.print_exc()
    finally:
        # Cleanup
        if os.path.exists("test_overdue_api.db"):
            os.remove("test_overdue_api.db")
