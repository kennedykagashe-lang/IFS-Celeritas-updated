# api/accounting.py - Accounting Services Portal Module
from datetime import datetime
from typing import List

# FastAPI and SQLAlchemy imports
from fastapi import APIRouter, Depends, HTTPException, status 
from sqlalchemy.orm import Session 
import uuid

# Absolute imports
from database import get_db
from models import Engagement, Client, JournalEntry, JournalEntryLine, ChartOfAccount
from schemas import EngagementBase, JournalEntryCreate, JournalEntryOut
from security import User, has_role
from config import settings

router = APIRouter()

@router.post("/engagements", status_code=status.HTTP_201_CREATED)
def create_accounting_engagement(
    engagement: EngagementBase,
    db: Session = Depends(get_db),
    current_user: User = Depends(has_role(["Partner", "Manager"]))
):
    """
    POST /api/v1/accounting/engagements - Create a new accounting/bookkeeping engagement.
    RBAC: Requires Partner or Manager role.
    """
    engagement_id = f"K{datetime.now().year}-{str(uuid.uuid4())[:4].upper()}" # 'K' for Keeps/Bookkeeping
    
    new_engagement = Engagement(
        id=engagement_id,
        client_id=engagement.client_id,
        service_type="Accounting/Bookkeeping",
        status="Monthly Cycle Setup",
    )
    
    db.add(new_engagement)
    db.commit()
    db.refresh(new_engagement)
    return {"id": engagement_id, "message": "Accounting service engagement initiated."}

@router.put("/engagements/{id}/close_period")
def close_accounting_period(
    engagement_id: str,
    period: str, # e.g., "2025-10"
    db: Session = Depends(get_db),
    current_user: User = Depends(has_role(["Manager", "Senior Associate"]))
):
    """
    PUT /api/v1/accounting/engagements/{id}/close_period - Finalizes a monthly or quarterly period.
    RBAC: Manager or Senior Associate can close a period.
    BUSINESS LOGIC: Checks for necessary reconciliation completion.
    """
    engagement = db.query(Engagement).filter(Engagement.id == engagement_id, Engagement.service_type.like("%Accounting%")).first()
    if not engagement:
        raise HTTPException(status_code=404, detail="Accounting engagement not found.")

    # Simplified check: in a real system, this would confirm all reconciliation tasks are complete.
    if engagement.status == "Monthly Review Pending":
        engagement.status = f"Closed - {period}"
        db.commit()
        return {"message": f"Accounting period {period} successfully closed and finalized."}
    else:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST, 
            detail="Period cannot be closed. Still awaiting final review or data."
        )


# =============================================================================
# JOURNAL ENTRIES FOR ACCOUNTING SERVICES
# =============================================================================

@router.post("/journal-entries", status_code=status.HTTP_201_CREATED)
def create_accounting_journal_entry(
    entry: JournalEntryCreate,
    db: Session = Depends(get_db),
    current_user: User = Depends(has_role(["Partner", "Manager", "Senior Associate"]))
):
    """
    POST /api/v1/accounting/journal-entries
    Create journal entry for accounting services (bookkeeping, compilations).
    Supports both adjustment and memorandum entries.
    """
    # Generate entry number for accounting department
    entry_count = db.query(JournalEntry).filter(
        JournalEntry.department == "ACCOUNTING"
    ).count()
    entry_number = f"ACC-JE-{datetime.now().year}-{entry_count + 1:04d}"
    
    # Create journal entry
    journal_entry = JournalEntry(
        entry_number=entry_number,
        engagement_id=entry.engagement_id,
        entry_date=entry.entry_date,
        description=entry.description,
        reference=entry.reference,
        entry_type="ACCOUNTING",
        department="ACCOUNTING",
        is_adjustment=entry.is_adjustment,
        is_posted=entry.is_adjustment,  # Auto-post adjustments, memorandums stay unposted
        prepared_by=current_user.id
    )
    
    db.add(journal_entry)
    db.flush()
    
    # Add journal entry lines
    total_debits = 0.0
    total_credits = 0.0
    
    for line in entry.lines:
        entry_line = JournalEntryLine(
            journal_entry_id=journal_entry.id,
            account_code=line.account_code,
            description=line.description,
            debit_amount=line.debit_amount or 0.0,
            credit_amount=line.credit_amount or 0.0
        )
        db.add(entry_line)
        total_debits += line.debit_amount or 0.0
        total_credits += line.credit_amount or 0.0
    
    # Validate balancing
    if abs(total_debits - total_credits) > 0.01:
        raise HTTPException(
            status_code=400,
            detail=f"Journal entry not balanced. Debits: {total_debits}, Credits: {total_credits}"
        )
    
    journal_entry.total_amount = total_debits
    
    db.commit()
    db.refresh(journal_entry)
    
    return {
        "message": "Accounting journal entry created successfully",
        "entry_number": entry_number,
        "entry_type": "ACCOUNTING",
        "is_adjustment": entry.is_adjustment,
        "is_posted": journal_entry.is_posted,
        "total_amount": total_debits,
        "status": "Posted" if journal_entry.is_posted else "Memorandum"
    }


@router.get("/journal-entries/{engagement_id}")
def get_accounting_journal_entries(
    engagement_id: str,
    db: Session = Depends(get_db),
    current_user: User = Depends(has_role(settings.ROLES))
):
    """
    GET /api/v1/accounting/journal-entries/{engagement_id}
    Get all journal entries for an accounting engagement.
    """
    entries = db.query(JournalEntry).filter(
        JournalEntry.engagement_id == engagement_id,
        JournalEntry.department == "ACCOUNTING"
    ).order_by(JournalEntry.entry_date.desc()).all()
    
    return {
        "engagement_id": engagement_id,
        "department": "ACCOUNTING",
        "total_entries": len(entries),
        "entries": [
            {
                "entry_number": e.entry_number,
                "entry_date": e.entry_date,
                "description": e.description,
                "total_amount": e.total_amount,
                "is_adjustment": e.is_adjustment,
                "is_posted": e.is_posted,
                "status": "Posted" if e.is_posted else "Memorandum"
            }
            for e in entries
        ]
    }


@router.post("/compilation-journal-entries", status_code=status.HTTP_201_CREATED)
def create_compilation_journal_entry(
    entry: JournalEntryCreate,
    db: Session = Depends(get_db),
    current_user: User = Depends(has_role(["Partner", "Manager", "Senior Associate"]))
):
    """
    POST /api/v1/accounting/compilation-journal-entries
    Create journal entry specifically for compilation engagements.
    Follows ISRS 4410 compilation standards.
    """
    # Generate entry number for compilation
    entry_count = db.query(JournalEntry).filter(
        JournalEntry.entry_type == "COMPILATION"
    ).count()
    entry_number = f"COMP-JE-{datetime.now().year}-{entry_count + 1:04d}"
    
    # Create journal entry
    journal_entry = JournalEntry(
        entry_number=entry_number,
        engagement_id=entry.engagement_id,
        entry_date=entry.entry_date,
        description=entry.description,
        reference=entry.reference,
        entry_type="COMPILATION",
        department="ACCOUNTING",
        is_adjustment=entry.is_adjustment,
        is_posted=entry.is_adjustment,
        prepared_by=current_user.id
    )
    
    db.add(journal_entry)
    db.flush()
    
    # Add journal entry lines
    total_debits = 0.0
    total_credits = 0.0
    
    for line in entry.lines:
        entry_line = JournalEntryLine(
            journal_entry_id=journal_entry.id,
            account_code=line.account_code,
            description=line.description,
            debit_amount=line.debit_amount or 0.0,
            credit_amount=line.credit_amount or 0.0
        )
        db.add(entry_line)
        total_debits += line.debit_amount or 0.0
        total_credits += line.credit_amount or 0.0
    
    # Validate balancing
    if abs(total_debits - total_credits) > 0.01:
        raise HTTPException(
            status_code=400,
            detail=f"Journal entry not balanced. Debits: {total_debits}, Credits: {total_credits}"
        )
    
    journal_entry.total_amount = total_debits
    
    db.commit()
    db.refresh(journal_entry)
    
    return {
        "message": "Compilation journal entry created successfully",
        "entry_number": entry_number,
        "entry_type": "COMPILATION",
        "standard": "ISRS 4410",
        "is_adjustment": entry.is_adjustment,
        "is_posted": journal_entry.is_posted,
        "total_amount": total_debits,
        "status": "Posted" if journal_entry.is_posted else "Memorandum"
    }


@router.put("/journal-entries/{entry_number}/post")
def post_accounting_journal_entry(
    entry_number: str,
    db: Session = Depends(get_db),
    current_user: User = Depends(has_role(["Partner", "Manager"]))
):
    """
    PUT /api/v1/accounting/journal-entries/{entry_number}/post
    Post an accounting memorandum entry to make it an adjustment.
    """
    entry = db.query(JournalEntry).filter(
        JournalEntry.entry_number == entry_number,
        JournalEntry.department == "ACCOUNTING"
    ).first()
    
    if not entry:
        raise HTTPException(status_code=404, detail="Journal entry not found")
    
    if entry.is_posted:
        raise HTTPException(status_code=400, detail="Entry is already posted")
    
    entry.is_posted = True
    entry.is_adjustment = True
    entry.posted_by = current_user.id
    entry.posted_at = datetime.utcnow()
    
    db.commit()
    
    return {
        "message": "Journal entry posted successfully",
        "entry_number": entry_number,
        "posted_by": current_user.name,
        "posted_at": entry.posted_at.isoformat()
    }