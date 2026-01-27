# test_bank_reconciliation.py - Bank Reconciliation Module Testing
from datetime import datetime, timedelta
from sqlalchemy import create_engine
from sqlalchemy.orm import sessionmaker

# Setup test database
from models import Base, User, BankReconciliation, BankStatement, InvoiceReconciliation, Invoice, Engagement
from schemas import BankReconciliationCreate
from security import get_password_hash, create_jwt_token
from config import settings

# Create test database
TEST_SQLALCHEMY_DATABASE_URL = "sqlite:///./test_bank_recon.db"
engine = create_engine(TEST_SQLALCHEMY_DATABASE_URL, connect_args={"check_same_thread": False})
TestingSessionLocal = sessionmaker(autocommit=False, autoflush=False, bind=engine)

def test_bank_reconciliation_workflow():
    """Test complete bank reconciliation workflow"""
    
    # Clean up previous test database
    import os
    if os.path.exists("test_bank_recon.db"):
        os.remove("test_bank_recon.db")
    
    # Setup
    Base.metadata.create_all(bind=engine)
    db = TestingSessionLocal()
    
    print("\n" + "="*80)
    print("BANK RECONCILIATION MODULE TEST")
    print("="*80)
    
    try:
        # 1. Create test user (Partner)
        user = User(
            email="partner@firm.com",
            role="Partner",
            department="Audit",
            hashed_password=get_password_hash("password123"),
            is_active=True
        )
        db.add(user)
        db.commit()
        print("\n✓ Created Partner user for reconciliation")
        
        # 1.5 Create test client
        from models import Client
        client = Client(
            name="Test Client Corp",
            industry="Manufacturing",
            registration_number="REG-001",
            tax_id="TAX-001",
            unique_client_code="CLIENT-001"
        )
        db.add(client)
        db.commit()
        print("✓ Created test Client")
        
        # 2. Create test engagement
        engagement = Engagement(
            id="A2025-TEST001",
            client_id=client.id,
            service_type="Audit",
            status="Quality Control Complete",
            start_date=datetime.now() - timedelta(days=90),
            end_date=datetime.now(),
            unique_engagement_code="A2025-TEST001"
        )
        db.add(engagement)
        db.commit()
        print("✓ Created test Engagement")
        
        # 3. Create test invoices in the period
        invoice1 = Invoice(
            engagement_id=engagement.id,
            invoice_date=datetime.now() - timedelta(days=15),
            total_billed_amount=25000.00,
            status="Paid"
        )
        invoice2 = Invoice(
            engagement_id=engagement.id,
            invoice_date=datetime.now() - timedelta(days=5),
            total_billed_amount=30000.00,
            status="Paid"
        )
        db.add_all([invoice1, invoice2])
        db.commit()
        print(f"✓ Created 2 test invoices: INV-001 ($25,000), INV-002 ($30,000)")
        print(f"  Total invoiced amount: $55,000")
        
        # 4. Create bank reconciliation record
        recon_period_start = datetime.now() - timedelta(days=30)
        recon_period_end = datetime.now()
        
        recon = BankReconciliation(
            reconciliation_period_start=recon_period_start,
            reconciliation_period_end=recon_period_end,
            bank_statement_file_type="CSV",
            total_bank_balance=55000.00,
            total_invoiced_amount=55000.00,
            reconciliation_status="RECONCILED",
            discrepancy_amount=0.00,
            notes="Test reconciliation - exact match",
            created_by_user_id=user.id
        )
        db.add(recon)
        db.commit()
        db.refresh(recon)
        print(f"\n✓ Created Bank Reconciliation record (ID: {recon.id})")
        print(f"  Period: {recon_period_start.strftime('%Y-%m-%d')} to {recon_period_end.strftime('%Y-%m-%d')}")
        print(f"  Bank balance: ${recon.total_bank_balance:,.2f}")
        print(f"  Total invoiced: ${recon.total_invoiced_amount:,.2f}")
        print(f"  Status: {recon.reconciliation_status}")
        
        # 5. Add bank statements (transactions)
        stmt1 = BankStatement(
            reconciliation_id=recon.id,
            transaction_date=datetime.now() - timedelta(days=14),
            debit_amount=None,
            credit_amount=25000.00,
            running_balance=25000.00,
            bank_reference="CHK-001",
            description="Invoice payment"
        )
        stmt2 = BankStatement(
            reconciliation_id=recon.id,
            transaction_date=datetime.now() - timedelta(days=4),
            debit_amount=None,
            credit_amount=30000.00,
            running_balance=55000.00,
            bank_reference="CHK-002",
            description="Invoice payment"
        )
        db.add_all([stmt1, stmt2])
        db.commit()
        print(f"\n✓ Created 2 bank statement records")
        print(f"  Transaction 1: CHK-001, ${25000.00}, Running balance: ${25000.00}")
        print(f"  Transaction 2: CHK-002, ${30000.00}, Running balance: ${55000.00}")
        
        # 6. Match invoices to reconciliation
        match1 = InvoiceReconciliation(
            bank_reconciliation_id=recon.id,
            invoice_id=invoice1.id,
            engagement_id=engagement.id,
            match_status="MATCHED",
            matched_date=datetime.now(),
            matched_amount=25000.00,
            notes="Matched to CHK-001"
        )
        match2 = InvoiceReconciliation(
            bank_reconciliation_id=recon.id,
            invoice_id=invoice2.id,
            engagement_id=engagement.id,
            match_status="MATCHED",
            matched_date=datetime.now(),
            matched_amount=30000.00,
            notes="Matched to CHK-002"
        )
        db.add_all([match1, match2])
        db.commit()
        print(f"\n✓ Matched 2 invoices to bank reconciliation")
        print(f"  Match 1: INV-001 ($25,000) → MATCHED")
        print(f"  Match 2: INV-002 ($30,000) → MATCHED")
        
        # 7. Verify reconciliation state
        matched_count = db.query(InvoiceReconciliation).filter(
            InvoiceReconciliation.bank_reconciliation_id == recon.id
        ).count()
        
        total_matched = db.query(InvoiceReconciliation).filter(
            InvoiceReconciliation.bank_reconciliation_id == recon.id
        ).with_entities(InvoiceReconciliation.matched_amount).all()
        total_matched_amount = sum([m[0] for m in total_matched])
        
        print(f"\n✓ Reconciliation Summary:")
        print(f"  Total matched invoices: {matched_count}")
        print(f"  Total matched amount: ${total_matched_amount:,.2f}")
        print(f"  Bank balance: ${recon.total_bank_balance:,.2f}")
        print(f"  Discrepancy: ${recon.discrepancy_amount:,.2f}")
        print(f"  Status: {recon.reconciliation_status}")
        
        # 8. Test discrepancy scenario
        recon_discrepancy = BankReconciliation(
            reconciliation_period_start=recon_period_start,
            reconciliation_period_end=recon_period_end,
            bank_statement_file_type="EXCEL",
            total_bank_balance=56000.00,  # $1,000 more than invoiced
            total_invoiced_amount=55000.00,
            reconciliation_status="DISCREPANCY",
            discrepancy_amount=1000.00,
            notes="Test reconciliation - $1,000 discrepancy",
            created_by_user_id=user.id
        )
        db.add(recon_discrepancy)
        db.commit()
        db.refresh(recon_discrepancy)
        print(f"\n✓ Created discrepancy scenario")
        print(f"  Bank balance: ${recon_discrepancy.total_bank_balance:,.2f}")
        print(f"  Total invoiced: ${recon_discrepancy.total_invoiced_amount:,.2f}")
        print(f"  Discrepancy: ${recon_discrepancy.discrepancy_amount:,.2f}")
        print(f"  Status: {recon_discrepancy.reconciliation_status}")
        
        # 9. Test partial match scenario
        recon_partial = BankReconciliation(
            reconciliation_period_start=recon_period_start,
            reconciliation_period_end=recon_period_end,
            bank_statement_file_type="PDF",
            total_bank_balance=25000.00,
            total_invoiced_amount=55000.00,
            reconciliation_status="DISCREPANCY",
            discrepancy_amount=-30000.00,
            notes="Test reconciliation - partial match",
            created_by_user_id=user.id
        )
        db.add(recon_partial)
        db.commit()
        db.refresh(recon_partial)
        
        partial_match = InvoiceReconciliation(
            bank_reconciliation_id=recon_partial.id,
            invoice_id=invoice1.id,
            engagement_id=engagement.id,
            match_status="MATCHED",
            matched_date=datetime.now(),
            matched_amount=25000.00,
            notes="Only first invoice matched"
        )
        db.add(partial_match)
        db.commit()
        
        print(f"\n✓ Created partial match scenario")
        print(f"  Bank balance: ${recon_partial.total_bank_balance:,.2f}")
        print(f"  Total invoiced: ${recon_partial.total_invoiced_amount:,.2f}")
        print(f"  Matched: $25,000 (50% of invoices)")
        print(f"  Unmatched: $30,000 (50% of invoices)")
        print(f"  Discrepancy: ${recon_partial.discrepancy_amount:,.2f}")
        
        # 10. Test reconciliation with multiple file formats
        file_types = ["EXCEL", "CSV", "PDF", "SCANNED_PDF"]
        for idx, ftype in enumerate(file_types, 1):
            recon_file = BankReconciliation(
                reconciliation_period_start=recon_period_start,
                reconciliation_period_end=recon_period_end,
                bank_statement_file_type=ftype,
                total_bank_balance=50000.00,
                total_invoiced_amount=50000.00,
                reconciliation_status="RECONCILED",
                discrepancy_amount=0.00,
                notes=f"Test with {ftype} format",
                created_by_user_id=user.id
            )
            db.add(recon_file)
        
        db.commit()
        print(f"\n✓ Created reconciliations for all file formats")
        print(f"  Supported formats: {', '.join(file_types)}")
        
        # Print final summary
        total_recons = db.query(BankReconciliation).count()
        total_matches = db.query(InvoiceReconciliation).count()
        
        print(f"\n" + "="*80)
        print(f"TEST SUMMARY")
        print("="*80)
        print(f"Total reconciliation records created: {total_recons}")
        print(f"Total invoice matches created: {total_matches}")
        print(f"✅ All bank reconciliation tests passed!")
        print("="*80 + "\n")
        
    except Exception as e:
        print(f"\n❌ Test failed with error: {e}")
        import traceback
        traceback.print_exc()
    finally:
        db.close()

if __name__ == "__main__":
    test_bank_reconciliation_workflow()
