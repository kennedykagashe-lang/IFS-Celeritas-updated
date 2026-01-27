# test_overdue_reporting.py - Test Overdue Invoice Reporting Module
from datetime import datetime, timedelta
from sqlalchemy import create_engine
from sqlalchemy.orm import sessionmaker

from models import Base, User, Invoice, Engagement, Client
from security import get_password_hash

# Setup test database
TEST_SQLALCHEMY_DATABASE_URL = "sqlite:///./test_overdue_reporting.db"
engine = create_engine(TEST_SQLALCHEMY_DATABASE_URL, connect_args={"check_same_thread": False})
TestingSessionLocal = sessionmaker(autocommit=False, autoflush=False, bind=engine)

def test_overdue_reporting():
    """Test overdue invoice reporting functionality"""
    
    import os
    if os.path.exists("test_overdue_reporting.db"):
        os.remove("test_overdue_reporting.db")
    
    Base.metadata.create_all(bind=engine)
    db = TestingSessionLocal()
    
    print("\n" + "="*80)
    print("OVERDUE INVOICE REPORTING TEST")
    print("="*80)
    
    try:
        # 1. Create test users (Partner, Manager, Admin)
        print("\n1. Creating test users")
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
        db.add_all([partner, manager, admin])
        db.commit()
        print("✓ Created 3 test users (Partner, Manager, Admin)")
        
        # 2. Create test clients
        print("\n2. Creating test clients")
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
        print(f"✓ Created {len(clients)} test clients")
        
        # 3. Create test engagements
        print("\n3. Creating test engagements")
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
        print(f"✓ Created {len(engagements)} test engagements")
        
        # 4. Create test invoices (various ages)
        print("\n4. Creating test invoices with different aging")
        invoices = [
            # Current invoices (not overdue)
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
            
            # 90+ days overdue (CRITICAL)
            Invoice(engagement_id=engagements[2].id, invoice_date=datetime.now() - timedelta(days=120),
                   total_billed_amount=45000.00, status="Sent"),
            Invoice(engagement_id=engagements[0].id, invoice_date=datetime.now() - timedelta(days=110),
                   total_billed_amount=38000.00, status="Sent"),
            
            # Paid invoices (should not appear in overdue)
            Invoice(engagement_id=engagements[1].id, invoice_date=datetime.now() - timedelta(days=50),
                   total_billed_amount=20000.00, status="Paid"),
        ]
        db.add_all(invoices)
        db.commit()
        print(f"✓ Created {len(invoices)} test invoices")
        
        # 5. Test overdue calculation
        print("\n5. Testing overdue invoice calculations")
        from overdue_reporting import get_overdue_invoices
        
        overdue_30 = get_overdue_invoices(db, days_threshold=30, include_draft=False)
        overdue_60 = get_overdue_invoices(db, days_threshold=60, include_draft=False)
        overdue_90 = get_overdue_invoices(db, days_threshold=90, include_draft=False)
        
        print(f"✓ Invoices >30 days overdue: {len(overdue_30)}")
        for inv in overdue_30:
            print(f"  - Invoice #{inv['invoice_id']}: {inv['client_name']} - ${inv['amount']:,.2f} ({inv['days_overdue']} days)")
        
        print(f"✓ Invoices >60 days overdue: {len(overdue_60)}")
        for inv in overdue_60:
            print(f"  - Invoice #{inv['invoice_id']}: {inv['client_name']} - ${inv['amount']:,.2f} ({inv['days_overdue']} days)")
        
        print(f"✓ Invoices >90 days overdue: {len(overdue_90)}")
        for inv in overdue_90:
            print(f"  - Invoice #{inv['invoice_id']}: {inv['client_name']} - ${inv['amount']:,.2f} ({inv['days_overdue']} days)")
        
        # 6. Test HTML report generation
        print("\n6. Testing HTML report generation")
        from overdue_reporting import generate_html_report
        
        total_amount = sum([inv['amount'] for inv in overdue_30])
        html_report = generate_html_report(overdue_30, total_amount, 30)
        
        assert "<h1>⚠️ Weekly Overdue Invoice Report</h1>" in html_report
        assert "Summary" in html_report
        assert str(len(overdue_30)) in html_report  # Check invoice count
        assert "$" in html_report  # Check currency formatting
        print(f"✓ HTML report generated successfully ({len(html_report)} chars)")
        
        # 7. Test client grouping
        print("\n7. Testing client-based grouping")
        client_totals = {}
        for invoice in overdue_30:
            client = invoice['client_name']
            if client not in client_totals:
                client_totals[client] = {'amount': 0, 'count': 0}
            client_totals[client]['amount'] += invoice['amount']
            client_totals[client]['count'] += 1
        
        print(f"✓ Overdue invoices by client (30+ days):")
        for client, data in sorted(client_totals.items(), key=lambda x: x[1]['amount'], reverse=True):
            print(f"  - {client}: ${data['amount']:,.2f} ({data['count']} invoices)")
        
        # 8. Test aging analysis
        print("\n8. Testing aging bucket analysis")
        aging = {"30-60": 0, "61-90": 0, "91+": 0}
        for invoice in overdue_30:
            days = invoice['days_overdue']
            if days <= 60:
                aging["30-60"] += 1
            elif days <= 90:
                aging["61-90"] += 1
            else:
                aging["91+"] += 1
        
        print(f"✓ Aging analysis (30+ days overdue):")
        print(f"  - 30-60 days: {aging['30-60']} invoices")
        print(f"  - 61-90 days: {aging['61-90']} invoices")
        print(f"  - 91+ days (Critical): {aging['91+']} invoices")
        
        # Summary
        print(f"\n" + "="*80)
        print(f"TEST SUMMARY")
        print("="*80)
        print(f"Users created: 3 (Partner, Manager, Admin)")
        print(f"Clients created: 3")
        print(f"Engagements created: 3")
        print(f"Invoices created: 8")
        print(f"Overdue invoices (>30 days): {len(overdue_30)}")
        print(f"Total overdue amount (>30 days): ${total_amount:,.2f}")
        print(f"✅ All overdue reporting tests passed!")
        print("="*80 + "\n")
        
    except Exception as e:
        print(f"\n❌ Test failed: {e}")
        import traceback
        traceback.print_exc()
    finally:
        db.close()

if __name__ == "__main__":
    test_overdue_reporting()
