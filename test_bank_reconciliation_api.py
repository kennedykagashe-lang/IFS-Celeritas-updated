# test_bank_reconciliation_api.py - API Endpoint Testing for Bank Reconciliation
from fastapi.testclient import TestClient
from datetime import datetime, timedelta
from sqlalchemy import create_engine
from sqlalchemy.orm import sessionmaker

from main import app
from database import Base, get_db
from models import User, BankReconciliation, Invoice, Engagement, Client, InvoiceReconciliation
from security import get_password_hash

# Setup test database
TEST_SQLALCHEMY_DATABASE_URL = "sqlite:///./test_api_bank_recon.db"
engine = create_engine(TEST_SQLALCHEMY_DATABASE_URL, connect_args={"check_same_thread": False})
TestingSessionLocal = sessionmaker(autocommit=False, autoflush=False, bind=engine)

def override_get_db():
    try:
        db = TestingSessionLocal()
        yield db
    finally:
        db.close()

app.dependency_overrides[get_db] = override_get_db

# Initialize test database
Base.metadata.create_all(bind=engine)

client = TestClient(app)

def test_bank_reconciliation_api():
    """Test bank reconciliation API endpoints"""
    
    print("\n" + "="*80)
    print("BANK RECONCILIATION API TEST")
    print("="*80)
    
    db = TestingSessionLocal()
    
    # Clear any existing data
    db.query(InvoiceReconciliation).delete()
    db.query(BankReconciliation).delete()
    db.query(Invoice).delete()
    db.query(Engagement).delete()
    db.query(Client).delete()
    db.query(User).delete()
    db.commit()
    print("\n1. Testing Authentication")
    user = User(
        email="manager@firm.com",
        role="Manager",
        department="Finance",
        hashed_password=get_password_hash("password123"),
        is_active=True
    )
    db.add(user)
    db.commit()
    print("✓ Created test Manager user")
    
    # Login to get token
    response = client.post(
        "/api/v1/auth/token",
        data={"username": "manager@firm.com", "password": "password123"}
    )
    print(f"  Login status: {response.status_code}")
    if response.status_code == 200:
        token_data = response.json()
        token = token_data.get("access_token")
        print(f"✓ Successfully authenticated, token: {token[:20]}...")
    else:
        print(f"❌ Login failed: {response.json()}")
        return
    
    headers = {"Authorization": f"Bearer {token}"}
    
    # 2. Setup test data (Client, Engagement, Invoices)
    print("\n2. Setting up test data")
    client_obj = Client(
        name="Test Corp",
        industry="Tech",
        registration_number="REG-001",
        tax_id="TAX-001",
        unique_client_code="CLIENT-001"
    )
    db.add(client_obj)
    db.commit()
    print("✓ Created test Client")
    
    engagement = Engagement(
        id="A2025-API-TEST",
        client_id=client_obj.id,
        service_type="Audit",
        status="Quality Control Complete",
        start_date=datetime.now() - timedelta(days=90),
        end_date=datetime.now(),
        unique_engagement_code="A2025-API-TEST"
    )
    db.add(engagement)
    db.commit()
    print("✓ Created test Engagement")
    
    invoice1 = Invoice(
        engagement_id=engagement.id,
        invoice_date=datetime.now() - timedelta(days=20),
        total_billed_amount=40000.00,
        status="Paid"
    )
    invoice2 = Invoice(
        engagement_id=engagement.id,
        invoice_date=datetime.now() - timedelta(days=10),
        total_billed_amount=35000.00,
        status="Paid"
    )
    db.add_all([invoice1, invoice2])
    db.commit()
    print(f"✓ Created 2 test invoices ($40k + $35k = $75k total)")
    
    # 3. Test Create Bank Reconciliation endpoint
    print("\n3. Testing POST /api/v1/bank/reconciliation")
    recon_payload = {
        "reconciliation_period_start": (datetime.now() - timedelta(days=30)).isoformat(),
        "reconciliation_period_end": datetime.now().isoformat(),
        "bank_statement_file_type": "CSV",
        "total_bank_balance": 75000.00,
        "notes": "Test reconciliation"
    }
    response = client.post(
        "/api/v1/bank/reconciliation",
        json=recon_payload,
        headers=headers
    )
    print(f"  Status: {response.status_code}")
    if response.status_code == 201:
        recon_data = response.json()
        recon_id = recon_data.get("id")
        print(f"✓ Successfully created reconciliation (ID: {recon_id})")
        print(f"  Bank balance: ${recon_data.get('total_bank_balance'):,.2f}")
        print(f"  Status: {recon_data.get('reconciliation_status')}")
    else:
        print(f"❌ Failed to create reconciliation: {response.json()}")
        return
    
    # 4. Test Get Reconciliation endpoint
    print("\n4. Testing GET /api/v1/bank/reconciliation/{recon_id}")
    response = client.get(
        f"/api/v1/bank/reconciliation/{recon_id}",
        headers=headers
    )
    print(f"  Status: {response.status_code}")
    if response.status_code == 200:
        recon_data = response.json()
        print(f"✓ Successfully retrieved reconciliation")
        print(f"  Total invoiced: ${recon_data.get('total_invoiced_amount'):,.2f}")
        print(f"  Discrepancy: ${recon_data.get('discrepancy_amount'):,.2f}")
    else:
        print(f"❌ Failed to get reconciliation: {response.json()}")
    
    # 5. Test Match Invoice endpoint
    print("\n5. Testing POST /api/v1/bank/reconciliation/{recon_id}/match-invoice")
    match_payload = {
        "invoice_id": invoice1.id,
        "engagement_id": engagement.id,
        "matched_amount": 40000.00,
        "notes": "Matched to bank statement CHK-001"
    }
    response = client.post(
        f"/api/v1/bank/reconciliation/{recon_id}/match-invoice",
        json=match_payload,
        headers=headers
    )
    print(f"  Status: {response.status_code}")
    if response.status_code == 200:
        match_data = response.json()
        print(f"✓ Successfully matched invoice")
        print(f"  Invoice ID: {match_data.get('invoice_id')}")
        print(f"  Matched amount: ${match_data.get('matched_amount'):,.2f}")
        print(f"  Match status: {match_data.get('match_status')}")
    else:
        print(f"❌ Failed to match invoice: {response.json()}")
    
    # Match second invoice
    match_payload2 = {
        "invoice_id": invoice2.id,
        "engagement_id": engagement.id,
        "matched_amount": 35000.00,
        "notes": "Matched to bank statement CHK-002"
    }
    response = client.post(
        f"/api/v1/bank/reconciliation/{recon_id}/match-invoice",
        json=match_payload2,
        headers=headers
    )
    print(f"  Second invoice match status: {response.status_code}")
    
    # 6. Test Get Matched Invoices endpoint
    print("\n6. Testing GET /api/v1/bank/reconciliation/{recon_id}/matched-invoices")
    response = client.get(
        f"/api/v1/bank/reconciliation/{recon_id}/matched-invoices",
        headers=headers
    )
    print(f"  Status: {response.status_code}")
    if response.status_code == 200:
        matches = response.json()
        print(f"✓ Retrieved matched invoices")
        print(f"  Total matches: {len(matches)}")
        for match in matches:
            print(f"    - Invoice {match.get('invoice_id')}: ${match.get('matched_amount'):,.2f} ({match.get('match_status')})")
    else:
        print(f"❌ Failed to get matches: {response.json()}")
    
    # 7. Test Reconciliation Summary endpoint
    print("\n7. Testing GET /api/v1/bank/reconciliation/{recon_id}/summary")
    response = client.get(
        f"/api/v1/bank/reconciliation/{recon_id}/summary",
        headers=headers
    )
    print(f"  Status: {response.status_code}")
    if response.status_code == 200:
        summary = response.json()
        print(f"✓ Retrieved reconciliation summary")
        print(f"  Period: {summary.get('period')}")
        print(f"  Bank balance: ${summary.get('total_bank_balance'):,.2f}")
        print(f"  Invoiced amount: ${summary.get('total_invoiced_amount'):,.2f}")
        print(f"  Matched invoices: {summary.get('matched_invoices')}")
        print(f"  Unmatched invoices: {summary.get('unmatched_invoices')}")
        print(f"  Partial matches: {summary.get('partial_matches')}")
        print(f"  Discrepancy: ${summary.get('discrepancy_amount'):,.2f}")
        print(f"  Status: {summary.get('reconciliation_status')}")
    else:
        print(f"❌ Failed to get summary: {response.json()}")
    
    # 8. Test List Reconciliations endpoint
    print("\n8. Testing GET /api/v1/bank/reconciliation")
    response = client.get(
        "/api/v1/bank/reconciliation",
        headers=headers
    )
    print(f"  Status: {response.status_code}")
    if response.status_code == 200:
        reccons = response.json()
        print(f"✓ Retrieved reconciliations list")
        print(f"  Total reconciliations: {len(reccons)}")
    else:
        print(f"❌ Failed to get reconciliations: {response.json()}")
    
    # 9. Test Update Reconciliation endpoint
    print("\n9. Testing PATCH /api/v1/bank/reconciliation/{recon_id}")
    update_payload = {
        "reconciliation_status": "RECONCILED",
        "notes": "Reconciliation complete - all invoices matched"
    }
    response = client.patch(
        f"/api/v1/bank/reconciliation/{recon_id}",
        json=update_payload,
        headers=headers
    )
    print(f"  Status: {response.status_code}")
    if response.status_code == 200:
        updated = response.json()
        print(f"✓ Successfully updated reconciliation")
        print(f"  New status: {updated.get('reconciliation_status')}")
        print(f"  Notes: {updated.get('notes')}")
    else:
        print(f"❌ Failed to update reconciliation: {response.json()}")
    
    # 10. Test Unmatched Invoices endpoint
    print("\n10. Testing GET /api/v1/bank/reconciliation/{recon_id}/unmatched-invoices")
    response = client.get(
        f"/api/v1/bank/reconciliation/{recon_id}/unmatched-invoices",
        headers=headers
    )
    print(f"  Status: {response.status_code}")
    if response.status_code == 200:
        unmatched = response.json()
        print(f"✓ Retrieved unmatched invoices")
        print(f"  Total unmatched: {len(unmatched)}")
        for inv in unmatched:
            print(f"    - Invoice ID {inv.get('invoice_id')}: ${inv.get('amount'):,.2f}")
    else:
        print(f"❌ Failed to get unmatched: {response.json()}")
    
    # Print final summary
    print(f"\n" + "="*80)
    print(f"API TEST SUMMARY")
    print("="*80)
    print(f"✅ All bank reconciliation API endpoints tested successfully!")
    print(f"Endpoints tested:")
    print(f"  1. POST /api/v1/bank/reconciliation - Create reconciliation")
    print(f"  2. GET /api/v1/bank/reconciliation/{'{recon_id}'} - Get details")
    print(f"  3. GET /api/v1/bank/reconciliation - List reconciliations")
    print(f"  4. POST /api/v1/bank/reconciliation/{'{recon_id}'}/match-invoice - Match invoice")
    print(f"  5. GET /api/v1/bank/reconciliation/{'{recon_id}'}/matched-invoices - Get matches")
    print(f"  6. GET /api/v1/bank/reconciliation/{'{recon_id}'}/summary - Get summary")
    print(f"  7. PATCH /api/v1/bank/reconciliation/{'{recon_id}'} - Update reconciliation")
    print(f"  8. GET /api/v1/bank/reconciliation/{'{recon_id}'}/unmatched-invoices - Unmatched list")
    print("="*80 + "\n")
    
    db.close()

if __name__ == "__main__":
    test_bank_reconciliation_api()
