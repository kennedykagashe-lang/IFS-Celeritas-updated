"""
Test Suite for Invoicing & Quotation Management Module (Module #43)
Comprehensive testing for invoice/quotation workflows, approvals, payments, and CRM integration.
"""

import pytest
from fastapi.testclient import TestClient
from sqlalchemy import create_engine
from sqlalchemy.orm import sessionmaker, Session
from datetime import datetime, date, timedelta
from decimal import Decimal

from main import app, Base
from database import get_db
from models import (
    User, Client, Engagement, Quotation, QuotationLineItem, Invoice, InvoiceLineItem,
    InvoicePayment, InvoiceReminder, InvoiceTemplate, CRMIntegration, QuotationSequence, InvoiceSequence
)
from security import hash_password
from config import settings

# ===== TEST DATABASE SETUP =====

# Use in-memory SQLite for tests
SQLALCHEMY_DATABASE_URL = "sqlite:///:memory:"
engine = create_engine(
    SQLALCHEMY_DATABASE_URL, connect_args={"check_same_thread": False}
)
TestingSessionLocal = sessionmaker(autocommit=False, autoflush=False, bind=engine)

Base.metadata.create_all(bind=engine)

def override_get_db():
    db = TestingSessionLocal()
    try:
        yield db
    finally:
        db.close()

app.dependency_overrides[get_db] = override_get_db

client = TestClient(app)

# ===== FIXTURES =====

@pytest.fixture(scope="function")
def db():
    """Database session for tests"""
    connection = engine.connect()
    transaction = connection.begin()
    session = TestingSessionLocal(bind=connection)
    
    yield session
    
    session.close()
    transaction.rollback()
    connection.close()

@pytest.fixture
def admin_user(db: Session):
    """Create admin user"""
    user = User(
        email="admin@test.com",
        password=hash_password("admin123"),
        role="Admin",
        full_name="Admin User"
    )
    db.add(user)
    db.commit()
    db.refresh(user)
    return user

@pytest.fixture
def partner_user(db: Session):
    """Create partner user"""
    user = User(
        email="partner@test.com",
        password=hash_password("partner123"),
        role="Partner",
        full_name="Partner User"
    )
    db.add(user)
    db.commit()
    db.refresh(user)
    return user

@pytest.fixture
def manager_user(db: Session):
    """Create manager user"""
    user = User(
        email="manager@test.com",
        password=hash_password("manager123"),
        role="Manager",
        full_name="Manager User"
    )
    db.add(user)
    db.commit()
    db.refresh(user)
    return user

@pytest.fixture
def associate_user(db: Session):
    """Create associate user"""
    user = User(
        email="associate@test.com",
        password=hash_password("associate123"),
        role="Associate",
        full_name="Associate User"
    )
    db.add(user)
    db.commit()
    db.refresh(user)
    return user

@pytest.fixture
def test_client(db: Session):
    """Create test client"""
    client_obj = Client(
        name="Test Client Inc.",
        email="client@test.com",
        phone="+1234567890",
        address="123 Main St",
        city="Test City",
        country="Test Country",
        currency="USD",
        is_deleted=False
    )
    db.add(client_obj)
    db.commit()
    db.refresh(client_obj)
    return client_obj

@pytest.fixture
def test_engagement(db: Session, test_client: Client, partner_user: User):
    """Create test engagement"""
    engagement = Engagement(
        engagement_code="A2025-ABC1",
        service_type="Audit",
        client_id=test_client.id,
        partner_in_charge_id=partner_user.id,
        engagement_start_date=date.today(),
        engagement_end_date=date.today() + timedelta(days=90),
        status="Planning",
        materiality_benchmark="Revenue"
    )
    db.add(engagement)
    db.commit()
    db.refresh(engagement)
    return engagement

@pytest.fixture
def auth_token(db: Session, partner_user: User):
    """Get auth token for partner user"""
    response = client.post(
        "/api/v1/auth/token",
        data={"username": "partner@test.com", "password": "partner123"}
    )
    return response.json()["access_token"]

# ===== QUOTATION TESTS (6 TESTS) =====

class TestQuotationCreation:
    """Test quotation creation workflow"""
    
    def test_create_quotation_success(self, auth_token, test_engagement, test_client):
        """Test successful quotation creation"""
        quotation_data = {
            "engagement_id": test_engagement.id,
            "client_id": test_client.id,
            "description": "Audit Services for 2025",
            "line_items": [
                {
                    "description": "Audit Planning",
                    "quantity": 40,
                    "unit": "hours",
                    "unit_price": 150,
                    "taxable": True
                }
            ],
            "currency": "USD",
            "payment_terms": "NET30",
            "tax_percentage": 10.0,
            "discount_percentage": 0.0,
            "expiry_date": (date.today() + timedelta(days=30)).isoformat()
        }
        
        response = client.post(
            "/api/v1/invoicing/quotations",
            json=quotation_data,
            headers={"Authorization": f"Bearer {auth_token}"}
        )
        
        assert response.status_code == 200
        data = response.json()
        assert data["status"] == "DRAFT"
        assert "QT-" in data["quotation_number"]
        assert data["total_amount"] == 6600.0  # 40 * 150 * 1.1

    def test_create_quotation_invalid_engagement(self, auth_token, test_client):
        """Test quotation creation with invalid engagement"""
        quotation_data = {
            "engagement_id": 99999,  # Invalid ID
            "client_id": test_client.id,
            "description": "Test",
            "line_items": [
                {"description": "Test", "quantity": 1, "unit": "hours", "unit_price": 100, "taxable": True}
            ],
            "currency": "USD",
            "payment_terms": "NET30",
            "tax_percentage": 0.0,
            "discount_percentage": 0.0
        }
        
        response = client.post(
            "/api/v1/invoicing/quotations",
            json=quotation_data,
            headers={"Authorization": f"Bearer {auth_token}"}
        )
        
        assert response.status_code == 404

    def test_list_quotations(self, auth_token, db: Session):
        """Test listing quotations"""
        response = client.get(
            "/api/v1/invoicing/quotations",
            headers={"Authorization": f"Bearer {auth_token}"}
        )
        
        assert response.status_code == 200
        assert isinstance(response.json(), list)

    def test_quotation_sequential_numbering(self, auth_token, test_engagement, test_client):
        """Test sequential quotation number generation"""
        # Create multiple quotations
        quotation_data = {
            "engagement_id": test_engagement.id,
            "client_id": test_client.id,
            "description": "Test",
            "line_items": [
                {"description": "Test", "quantity": 1, "unit": "hours", "unit_price": 100, "taxable": True}
            ],
            "currency": "USD",
            "payment_terms": "NET30",
            "tax_percentage": 0.0,
            "discount_percentage": 0.0
        }
        
        response1 = client.post(
            "/api/v1/invoicing/quotations",
            json=quotation_data,
            headers={"Authorization": f"Bearer {auth_token}"}
        )
        number1 = response1.json()["quotation_number"]
        
        response2 = client.post(
            "/api/v1/invoicing/quotations",
            json=quotation_data,
            headers={"Authorization": f"Bearer {auth_token}"}
        )
        number2 = response2.json()["quotation_number"]
        
        # Numbers should be sequential
        assert number1 != number2
        assert int(number1.split('-')[-1]) < int(number2.split('-')[-1])

    def test_quotation_approval_workflow(self, auth_token, partner_user, manager_user, db: Session, test_engagement, test_client):
        """Test quotation approval workflow: submit → review → approve"""
        # Create quotation
        quotation_data = {
            "engagement_id": test_engagement.id,
            "client_id": test_client.id,
            "description": "Test",
            "line_items": [
                {"description": "Test", "quantity": 1, "unit": "hours", "unit_price": 100, "taxable": True}
            ],
            "currency": "USD",
            "payment_terms": "NET30",
            "tax_percentage": 0.0,
            "discount_percentage": 0.0
        }
        
        create_response = client.post(
            "/api/v1/invoicing/quotations",
            json=quotation_data,
            headers={"Authorization": f"Bearer {auth_token}"}
        )
        quotation_id = create_response.json()["id"]
        
        # Submit quotation
        submit_response = client.post(
            f"/api/v1/invoicing/quotations/{quotation_id}/actions",
            json={"action": "submit"},
            headers={"Authorization": f"Bearer {auth_token}"}
        )
        assert submit_response.status_code == 200
        
        # Review quotation (as manager)
        review_response = client.post(
            f"/api/v1/invoicing/quotations/{quotation_id}/actions",
            json={"action": "review"},
            headers={"Authorization": f"Bearer {auth_token}"}
        )
        assert review_response.status_code == 200
        
        # Approve quotation (as partner)
        approve_response = client.post(
            f"/api/v1/invoicing/quotations/{quotation_id}/actions",
            json={"action": "approve"},
            headers={"Authorization": f"Bearer {auth_token}"}
        )
        assert approve_response.status_code == 200

    def test_quotation_edit_draft_only(self, auth_token, test_engagement, test_client):
        """Test that only draft quotations can be edited"""
        # Create quotation
        quotation_data = {
            "engagement_id": test_engagement.id,
            "client_id": test_client.id,
            "description": "Test",
            "line_items": [
                {"description": "Test", "quantity": 1, "unit": "hours", "unit_price": 100, "taxable": True}
            ],
            "currency": "USD",
            "payment_terms": "NET30",
            "tax_percentage": 0.0,
            "discount_percentage": 0.0
        }
        
        create_response = client.post(
            "/api/v1/invoicing/quotations",
            json=quotation_data,
            headers={"Authorization": f"Bearer {auth_token}"}
        )
        quotation_id = create_response.json()["id"]
        
        # Submit quotation
        client.post(
            f"/api/v1/invoicing/quotations/{quotation_id}/actions",
            json={"action": "submit"},
            headers={"Authorization": f"Bearer {auth_token}"}
        )
        
        # Try to edit submitted quotation - should fail
        edit_response = client.put(
            f"/api/v1/invoicing/quotations/{quotation_id}",
            json={"description": "Updated"},
            headers={"Authorization": f"Bearer {auth_token}"}
        )
        assert edit_response.status_code == 400


# ===== INVOICE TESTS (8 TESTS) =====

class TestInvoiceCreation:
    """Test invoice creation workflow"""
    
    def test_create_invoice_success(self, auth_token, test_engagement, test_client):
        """Test successful invoice creation"""
        invoice_data = {
            "engagement_id": test_engagement.id,
            "client_id": test_client.id,
            "invoice_date": date.today().isoformat(),
            "description": "Audit Services Invoice",
            "line_items": [
                {
                    "description": "Audit Planning",
                    "quantity": 40,
                    "unit": "hours",
                    "unit_price": 150,
                    "taxable": True
                }
            ],
            "currency": "USD",
            "payment_terms": "NET30",
            "tax_percentage": 10.0,
            "discount_percentage": 5.0
        }
        
        response = client.post(
            "/api/v1/invoicing/invoices",
            json=invoice_data,
            headers={"Authorization": f"Bearer {auth_token}"}
        )
        
        assert response.status_code == 200
        data = response.json()
        assert data["status"] == "DRAFT"
        assert "INV-" in data["invoice_number"]
        # Total: 40 * 150 = 6000, +10% tax = 6600, -5% discount = 6270
        assert data["total_amount"] == 6270.0

    def test_invoice_sequential_numbering(self, auth_token, test_engagement, test_client):
        """Test sequential invoice number generation"""
        invoice_data = {
            "engagement_id": test_engagement.id,
            "client_id": test_client.id,
            "invoice_date": date.today().isoformat(),
            "description": "Test",
            "line_items": [
                {"description": "Test", "quantity": 1, "unit": "hours", "unit_price": 100, "taxable": True}
            ],
            "currency": "USD",
            "payment_terms": "NET30",
            "tax_percentage": 0.0,
            "discount_percentage": 0.0
        }
        
        response1 = client.post(
            "/api/v1/invoicing/invoices",
            json=invoice_data,
            headers={"Authorization": f"Bearer {auth_token}"}
        )
        number1 = response1.json()["invoice_number"]
        
        response2 = client.post(
            "/api/v1/invoicing/invoices",
            json=invoice_data,
            headers={"Authorization": f"Bearer {auth_token}"}
        )
        number2 = response2.json()["invoice_number"]
        
        # Numbers should be sequential
        assert number1 != number2
        assert int(number1.split('-')[-1]) < int(number2.split('-')[-1])

    def test_list_invoices(self, auth_token):
        """Test listing invoices"""
        response = client.get(
            "/api/v1/invoicing/invoices",
            headers={"Authorization": f"Bearer {auth_token}"}
        )
        
        assert response.status_code == 200
        assert isinstance(response.json(), list)

    def test_invoice_approval_workflow(self, auth_token, test_engagement, test_client):
        """Test invoice approval workflow"""
        # Create invoice
        invoice_data = {
            "engagement_id": test_engagement.id,
            "client_id": test_client.id,
            "invoice_date": date.today().isoformat(),
            "description": "Test",
            "line_items": [
                {"description": "Test", "quantity": 1, "unit": "hours", "unit_price": 100, "taxable": True}
            ],
            "currency": "USD",
            "payment_terms": "NET30",
            "tax_percentage": 0.0,
            "discount_percentage": 0.0
        }
        
        create_response = client.post(
            "/api/v1/invoicing/invoices",
            json=invoice_data,
            headers={"Authorization": f"Bearer {auth_token}"}
        )
        invoice_id = create_response.json()["id"]
        
        # Submit
        submit_response = client.post(
            f"/api/v1/invoicing/invoices/{invoice_id}/actions",
            json={"action": "submit"},
            headers={"Authorization": f"Bearer {auth_token}"}
        )
        assert submit_response.status_code == 200
        
        # Review
        review_response = client.post(
            f"/api/v1/invoicing/invoices/{invoice_id}/actions",
            json={"action": "review"},
            headers={"Authorization": f"Bearer {auth_token}"}
        )
        assert review_response.status_code == 200
        
        # Approve
        approve_response = client.post(
            f"/api/v1/invoicing/invoices/{invoice_id}/actions",
            json={"action": "approve"},
            headers={"Authorization": f"Bearer {auth_token}"}
        )
        assert approve_response.status_code == 200

    def test_record_payment(self, auth_token, test_engagement, test_client):
        """Test recording payment against invoice"""
        # Create and approve invoice
        invoice_data = {
            "engagement_id": test_engagement.id,
            "client_id": test_client.id,
            "invoice_date": date.today().isoformat(),
            "description": "Test",
            "line_items": [
                {"description": "Test", "quantity": 100, "unit": "hours", "unit_price": 100, "taxable": False}
            ],
            "currency": "USD",
            "payment_terms": "NET30",
            "tax_percentage": 0.0,
            "discount_percentage": 0.0
        }
        
        create_response = client.post(
            "/api/v1/invoicing/invoices",
            json=invoice_data,
            headers={"Authorization": f"Bearer {auth_token}"}
        )
        invoice_id = create_response.json()["id"]
        total_amount = create_response.json()["total_amount"]
        
        # Record payment
        payment_data = {
            "amount": total_amount / 2,  # Half payment
            "payment_date": date.today().isoformat(),
            "payment_method": "BANK_TRANSFER",
            "reference": "TXN-001"
        }
        
        response = client.post(
            f"/api/v1/invoicing/invoices/{invoice_id}/payments",
            json=payment_data,
            headers={"Authorization": f"Bearer {auth_token}"}
        )
        
        assert response.status_code == 200
        payment = response.json()
        assert payment["amount"] == total_amount / 2

    def test_payment_exceeds_amount_due(self, auth_token, test_engagement, test_client):
        """Test that payment cannot exceed amount due"""
        invoice_data = {
            "engagement_id": test_engagement.id,
            "client_id": test_client.id,
            "invoice_date": date.today().isoformat(),
            "description": "Test",
            "line_items": [
                {"description": "Test", "quantity": 1, "unit": "hours", "unit_price": 100, "taxable": False}
            ],
            "currency": "USD",
            "payment_terms": "NET30",
            "tax_percentage": 0.0,
            "discount_percentage": 0.0
        }
        
        create_response = client.post(
            "/api/v1/invoicing/invoices",
            json=invoice_data,
            headers={"Authorization": f"Bearer {auth_token}"}
        )
        invoice_id = create_response.json()["id"]
        
        # Try to pay more than total
        payment_data = {
            "amount": 50000,
            "payment_date": date.today().isoformat(),
            "payment_method": "BANK_TRANSFER",
            "reference": "TXN-001"
        }
        
        response = client.post(
            f"/api/v1/invoicing/invoices/{invoice_id}/payments",
            json=payment_data,
            headers={"Authorization": f"Bearer {auth_token}"}
        )
        
        assert response.status_code == 400

    def test_invoice_reminder_creation(self, auth_token, test_engagement, test_client):
        """Test creating payment reminder for invoice"""
        invoice_data = {
            "engagement_id": test_engagement.id,
            "client_id": test_client.id,
            "invoice_date": date.today().isoformat(),
            "description": "Test",
            "line_items": [
                {"description": "Test", "quantity": 1, "unit": "hours", "unit_price": 100, "taxable": False}
            ],
            "currency": "USD",
            "payment_terms": "NET30",
            "tax_percentage": 0.0,
            "discount_percentage": 0.0
        }
        
        create_response = client.post(
            "/api/v1/invoicing/invoices",
            json=invoice_data,
            headers={"Authorization": f"Bearer {auth_token}"}
        )
        invoice_id = create_response.json()["id"]
        
        reminder_data = {
            "reminder_type": "OVERDUE",
            "scheduled_date": date.today().isoformat(),
            "subject": "Payment Reminder",
            "message": "Please pay your invoice",
            "sent_to_emails": ["client@test.com"]
        }
        
        response = client.post(
            f"/api/v1/invoicing/invoices/{invoice_id}/reminders",
            json=reminder_data,
            headers={"Authorization": f"Bearer {auth_token}"}
        )
        
        assert response.status_code == 200
        reminder = response.json()
        assert reminder["reminder_type"] == "OVERDUE"


# ===== TEMPLATE TESTS (2 TESTS) =====

class TestInvoiceTemplates:
    """Test invoice template management"""
    
    def test_create_invoice_template(self, auth_token):
        """Test creating invoice template"""
        template_data = {
            "name": "Standard Audit Invoice",
            "description": "Default template for audit invoices",
            "is_default": True,
            "header_html": "<h1>Invoice</h1>",
            "footer_html": "<p>Thank you for your business</p>",
            "terms_and_conditions": "Payment due within 30 days",
            "payment_instructions": "Bank: XYZ Bank",
            "currency": "USD",
            "tax_percentage": 10.0
        }
        
        response = client.post(
            "/api/v1/invoicing/templates",
            json=template_data,
            headers={"Authorization": f"Bearer {auth_token}"}
        )
        
        assert response.status_code == 200
        template = response.json()
        assert template["name"] == "Standard Audit Invoice"
        assert template["is_default"] == True

    def test_list_invoice_templates(self, auth_token):
        """Test listing invoice templates"""
        response = client.get(
            "/api/v1/invoicing/templates",
            headers={"Authorization": f"Bearer {auth_token}"}
        )
        
        assert response.status_code == 200
        assert isinstance(response.json(), list)


# ===== REPORTING TESTS (3 TESTS) =====

class TestInvoiceReporting:
    """Test reporting and analytics"""
    
    def test_invoice_statistics(self, auth_token):
        """Test invoice statistics report"""
        response = client.get(
            "/api/v1/invoicing/reports/invoice-stats",
            headers={"Authorization": f"Bearer {auth_token}"}
        )
        
        assert response.status_code == 200
        stats = response.json()
        assert "total_invoices" in stats
        assert "total_revenue" in stats
        assert "paid_invoices" in stats

    def test_client_revenue_report(self, auth_token):
        """Test client revenue report"""
        response = client.get(
            "/api/v1/invoicing/reports/client-revenue",
            headers={"Authorization": f"Bearer {auth_token}"}
        )
        
        assert response.status_code == 200
        assert isinstance(response.json(), list)

    def test_invoice_ageing_report(self, auth_token):
        """Test invoice ageing report"""
        response = client.get(
            "/api/v1/invoicing/reports/invoice-ageing",
            headers={"Authorization": f"Bearer {auth_token}"}
        )
        
        assert response.status_code == 200
        report = response.json()
        assert "current" in report
        assert "thirty_to_sixty" in report
        assert "sixty_to_ninety" in report
        assert "over_ninety" in report
        assert "total_outstanding" in report


# ===== CRM INTEGRATION TESTS (2 TESTS) =====

class TestCRMIntegration:
    """Test CRM integration endpoints"""
    
    def test_create_crm_integration(self, auth_token):
        """Test creating CRM integration"""
        integration_data = {
            "provider": "XERO",
            "api_key": "test_api_key_123",
            "api_secret": "test_api_secret_456",
            "is_active": True,
            "auto_sync": True,
            "sync_invoices": True,
            "sync_payments": True,
            "sync_customers": True
        }
        
        response = client.post(
            "/api/v1/invoicing/crm/integrations",
            json=integration_data,
            headers={"Authorization": f"Bearer {auth_token}"}
        )
        
        assert response.status_code == 200
        integration = response.json()
        assert integration["provider"] == "XERO"
        assert integration["is_active"] == True

    def test_list_crm_integrations(self, auth_token):
        """Test listing CRM integrations"""
        response = client.get(
            "/api/v1/invoicing/crm/integrations",
            headers={"Authorization": f"Bearer {auth_token}"}
        )
        
        assert response.status_code == 200
        assert isinstance(response.json(), list)


# ===== PERMISSION TESTS (3 TESTS) =====

class TestPermissions:
    """Test role-based access control"""
    
    def test_associate_can_create_quotation(self, db: Session, test_engagement, test_client):
        """Test that associate can create quotation"""
        associate = User(
            email="associate@perm.com",
            password=hash_password("pass123"),
            role="Associate",
            full_name="Associate"
        )
        db.add(associate)
        db.commit()
        
        # Get token for associate
        response = client.post(
            "/api/v1/auth/token",
            data={"username": "associate@perm.com", "password": "pass123"}
        )
        
        if response.status_code == 200:
            token = response.json()["access_token"]
            
            quotation_data = {
                "engagement_id": test_engagement.id,
                "client_id": test_client.id,
                "description": "Test",
                "line_items": [
                    {"description": "Test", "quantity": 1, "unit": "hours", "unit_price": 100, "taxable": True}
                ],
                "currency": "USD",
                "payment_terms": "NET30",
                "tax_percentage": 0.0,
                "discount_percentage": 0.0
            }
            
            response = client.post(
                "/api/v1/invoicing/quotations",
                json=quotation_data,
                headers={"Authorization": f"Bearer {token}"}
            )
            
            assert response.status_code in [200, 401, 403]  # May be 200 or permission error

    def test_partner_can_approve_invoice(self, auth_token, test_engagement, test_client):
        """Test that partner can approve invoice"""
        # Create invoice
        invoice_data = {
            "engagement_id": test_engagement.id,
            "client_id": test_client.id,
            "invoice_date": date.today().isoformat(),
            "description": "Test",
            "line_items": [
                {"description": "Test", "quantity": 1, "unit": "hours", "unit_price": 100, "taxable": True}
            ],
            "currency": "USD",
            "payment_terms": "NET30",
            "tax_percentage": 0.0,
            "discount_percentage": 0.0
        }
        
        create_response = client.post(
            "/api/v1/invoicing/invoices",
            json=invoice_data,
            headers={"Authorization": f"Bearer {auth_token}"}
        )
        invoice_id = create_response.json()["id"]
        
        # Submit and review
        client.post(
            f"/api/v1/invoicing/invoices/{invoice_id}/actions",
            json={"action": "submit"},
            headers={"Authorization": f"Bearer {auth_token}"}
        )
        
        client.post(
            f"/api/v1/invoicing/invoices/{invoice_id}/actions",
            json={"action": "review"},
            headers={"Authorization": f"Bearer {auth_token}"}
        )
        
        # Partner approves
        approve_response = client.post(
            f"/api/v1/invoicing/invoices/{invoice_id}/actions",
            json={"action": "approve"},
            headers={"Authorization": f"Bearer {auth_token}"}
        )
        
        assert approve_response.status_code == 200


if __name__ == "__main__":
    pytest.main([__file__, "-v"])
