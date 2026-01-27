# api/journal_entries.py - Adjustment Journal Entries Module
"""
Adjustment Journal Entries Module for IFS Celeritas
Handles:
- Journal entry creation and posting
- Trial balance updates
- Lead schedule maintenance  
- Financial statement generation
- Work file integration
- Memorandum entries (non-adjusting)
"""

from datetime import datetime, date, timedelta
from typing import List, Optional, Dict, Any
from fastapi import APIRouter, Depends, HTTPException, status, Query
from sqlalchemy.orm import Session
from sqlalchemy import func, and_, or_, desc
from pydantic import BaseModel, Field
from enum import Enum
import uuid

# Absolute imports
from database import get_db
from models import (
    User, Client, Engagement, JournalEntry, JournalEntryLine, 
    TrialBalance, LeadSchedule, FinancialStatement, WorkFile, ChartOfAccount
)
from security import User as CurrentUser, has_role
from config import settings

router = APIRouter()


# =============================================================================
# ENUMS AND CONSTANTS
# =============================================================================

class JournalType(str, Enum):
    """Types of journal entries"""
    ADJUSTMENT = "ADJUSTMENT"
    RECLASSIFICATION = "RECLASSIFICATION"  
    ACCRUAL = "ACCRUAL"
    REVERSAL = "REVERSAL"
    DEPRECIATION = "DEPRECIATION"
    PROVISION = "PROVISION"


class JournalStatus(str, Enum):
    """Journal entry statuses"""
    DRAFT = "DRAFT"
    SUBMITTED = "SUBMITTED" 
    APPROVED = "APPROVED"
    REJECTED = "REJECTED"
    POSTED = "POSTED"


class FinancialStatementType(str, Enum):
    """Financial statement types"""
    BALANCE_SHEET = "BALANCE_SHEET"
    INCOME_STATEMENT = "INCOME_STATEMENT" 
    CASH_FLOW = "CASH_FLOW"
    EQUITY = "EQUITY"


# =============================================================================
# HELPER FUNCTIONS
# =============================================================================

def generate_journal_number(db: Session, client_id: int) -> str:
    """Generate unique journal entry number"""
    year = datetime.now().year
    
    # Get last journal number for this year and client
    last_journal = db.query(JournalEntry).filter(
        JournalEntry.client_id == client_id,
        func.extract('year', JournalEntry.journal_date) == year
    ).order_by(desc(JournalEntry.journal_number)).first()
    
    if last_journal and last_journal.journal_number:
        # Extract sequence number
        parts = last_journal.journal_number.split('-')
        if len(parts) >= 3:
            try:
                last_seq = int(parts[2])
                new_seq = last_seq + 1
            except ValueError:
                new_seq = 1
        else:
            new_seq = 1
    else:
        new_seq = 1
    
    return f"JE-{year}-{new_seq:03d}-C{client_id}"


def update_trial_balance(db: Session, journal_entry: JournalEntry):
    """Update trial balance when journal entry is posted"""
    
    for line in journal_entry.journal_lines:
        # Find or create trial balance record
        tb_record = db.query(TrialBalance).filter(
            TrialBalance.client_id == journal_entry.client_id,
            TrialBalance.engagement_id == journal_entry.engagement_id,
            TrialBalance.period_end_date == journal_entry.period_end_date,
            TrialBalance.account_code == line.account_code
        ).first()
        
        if not tb_record:
            # Create new trial balance record
            account = db.query(ChartOfAccount).filter(
                ChartOfAccount.account_code == line.account_code
            ).first()
            
            tb_record = TrialBalance(
                client_id=journal_entry.client_id,
                engagement_id=journal_entry.engagement_id,
                period_end_date=journal_entry.period_end_date,
                account_code=line.account_code,
                account_name=line.account_name or (account.account_name if account else ""),
                account_type=account.account_type if account else "",
                account_category=account.account_category if account else ""
            )
            db.add(tb_record)
        
        # Update adjustment amounts
        if line.debit_amount > 0:
            tb_record.adjustment_debits += line.debit_amount
        if line.credit_amount > 0:
            tb_record.adjustment_credits += line.credit_amount
        
        # Recalculate closing balance
        net_opening = tb_record.opening_balance_debit - tb_record.opening_balance_credit
        net_period = tb_record.period_debits - tb_record.period_credits  
        net_adjustments = tb_record.adjustment_debits - tb_record.adjustment_credits
        
        net_closing = net_opening + net_period + net_adjustments
        
        if net_closing >= 0:
            tb_record.closing_balance_debit = abs(net_closing)
            tb_record.closing_balance_credit = 0
        else:
            tb_record.closing_balance_debit = 0
            tb_record.closing_balance_credit = abs(net_closing)
    
    db.commit()


def update_lead_schedules(db: Session, journal_entry: JournalEntry):
    """Update lead schedules based on posted journal entries"""
    
    for line in journal_entry.journal_lines:
        if line.lead_schedule_code:
            # Find lead schedule
            lead_schedule = db.query(LeadSchedule).filter(
                LeadSchedule.client_id == journal_entry.client_id,
                LeadSchedule.engagement_id == journal_entry.engagement_id,
                LeadSchedule.period_end_date == journal_entry.period_end_date,
                LeadSchedule.lead_schedule_code == line.lead_schedule_code
            ).first()
            
            if lead_schedule:
                # Update adjustment amounts
                if line.debit_amount > 0:
                    lead_schedule.adjustments_debit += line.debit_amount
                if line.credit_amount > 0:
                    lead_schedule.adjustments_credit += line.credit_amount
                
                # Recalculate adjusted balance
                lead_schedule.adjusted_balance = (
                    lead_schedule.unadjusted_balance + 
                    lead_schedule.adjustments_debit - 
                    lead_schedule.adjustments_credit
                )
    
    db.commit()


def update_financial_statements(db: Session, client_id: int, engagement_id: str, period_end_date: date):
    """Regenerate financial statements from lead schedules"""
    
    # Get all lead schedules
    lead_schedules = db.query(LeadSchedule).filter(
        LeadSchedule.client_id == client_id,
        LeadSchedule.engagement_id == engagement_id,
        LeadSchedule.period_end_date == period_end_date
    ).order_by(LeadSchedule.financial_statement_order).all()
    
    # Delete existing financial statement records
    db.query(FinancialStatement).filter(
        FinancialStatement.client_id == client_id,
        FinancialStatement.engagement_id == engagement_id,
        FinancialStatement.period_end_date == period_end_date
    ).delete()
    
    # Recreate financial statement lines from lead schedules
    for schedule in lead_schedules:
        fs_line = FinancialStatement(
            client_id=client_id,
            engagement_id=engagement_id,
            period_end_date=period_end_date,
            statement_type=schedule.financial_statement,
            statement_name=f"{schedule.financial_statement.replace('_', ' ').title()}",
            line_description=schedule.lead_schedule_name,
            line_type="ACCOUNT",
            current_year_amount=schedule.adjusted_balance,
            lead_schedule_code=schedule.lead_schedule_code,
            display_order=schedule.financial_statement_order
        )
        db.add(fs_line)
    
    db.commit()


# =============================================================================
# API ENDPOINTS - JOURNAL ENTRY MANAGEMENT
# =============================================================================

@router.post("/create", status_code=status.HTTP_201_CREATED)
def create_journal_entry(
    client_id: int,
    engagement_id: str,
    journal_data: dict,
    db: Session = Depends(get_db),
    current_user: CurrentUser = Depends(has_role(["Admin", "Partner", "Manager", "Senior Associate"]))
):
    """
    POST /api/v1/journal-entries/create
    Create new adjustment journal entry with multiple line items.
    """
    
    # Validate client and engagement exist
    client = db.query(Client).filter(Client.id == client_id).first()
    if not client:
        raise HTTPException(status_code=404, detail="Client not found")
    
    engagement = db.query(Engagement).filter(Engagement.id == engagement_id).first()
    if not engagement:
        raise HTTPException(status_code=404, detail="Engagement not found")
    
    # Generate journal number
    journal_number = generate_journal_number(db, client_id)
    
    # Extract journal entry data
    journal_date = datetime.strptime(journal_data['journal_date'], '%Y-%m-%d').date()
    period_end_date = datetime.strptime(journal_data['period_end_date'], '%Y-%m-%d').date()
    
    # Create journal entry header
    journal_entry = JournalEntry(
        journal_number=journal_number,
        client_id=client_id,
        engagement_id=engagement_id,
        journal_date=journal_date,
        period_end_date=period_end_date,
        reference=journal_data.get('reference', ''),
        description=journal_data['description'],
        journal_type=journal_data.get('journal_type', 'ADJUSTMENT'),
        is_adjusted=journal_data.get('is_adjusted', True),  # False for memorandum entries
        lead_schedule_code=journal_data.get('lead_schedule_code'),
        work_file_reference=journal_data.get('work_file_reference'),
        prepared_by_user_id=current_user.id
    )
    
    db.add(journal_entry)
    db.flush()  # Get the ID
    
    # Add journal entry lines
    total_debits = 0.0
    total_credits = 0.0
    
    for i, line_data in enumerate(journal_data['journal_lines'], 1):
        # Validate account code exists
        account = db.query(ChartOfAccount).filter(
            ChartOfAccount.account_code == line_data['account_code']
        ).first()
        
        if not account:
            raise HTTPException(
                status_code=400,
                detail=f"Account code {line_data['account_code']} not found in chart of accounts"
            )
        
        debit_amount = float(line_data.get('debit_amount', 0))
        credit_amount = float(line_data.get('credit_amount', 0))
        
        # Validate line has either debit or credit, not both
        if (debit_amount > 0 and credit_amount > 0) or (debit_amount == 0 and credit_amount == 0):
            raise HTTPException(
                status_code=400,
                detail=f"Line {i}: Must have either debit or credit amount, not both or neither"
            )
        
        journal_line = JournalEntryLine(
            journal_entry_id=journal_entry.id,
            line_number=i,
            account_code=line_data['account_code'],
            account_name=account.account_name,
            debit_amount=debit_amount,
            credit_amount=credit_amount,
            description=line_data['description'],
            cost_center=line_data.get('cost_center'),
            project_code=line_data.get('project_code'),
            department=line_data.get('department'),
            lead_schedule_code=line_data.get('lead_schedule_code'),
            trial_balance_code=line_data.get('trial_balance_code')
        )
        
        db.add(journal_line)
        
        total_debits += debit_amount
        total_credits += credit_amount
    
    # Validate journal entry balances
    if abs(total_debits - total_credits) > 0.01:  # Allow for rounding differences
        raise HTTPException(
            status_code=400,
            detail=f"Journal entry does not balance. Debits: {total_debits}, Credits: {total_credits}"
        )
    
    # Update totals
    journal_entry.total_debits = total_debits
    journal_entry.total_credits = total_credits
    
    # Set financial statement impact flags
    for line in journal_data['journal_lines']:
        account = db.query(ChartOfAccount).filter(
            ChartOfAccount.account_code == line['account_code']
        ).first()
        
        if account:
            if account.account_type in ['ASSET', 'LIABILITY', 'EQUITY']:
                journal_entry.affects_balance_sheet = True
            elif account.account_type in ['REVENUE', 'EXPENSE']:
                journal_entry.affects_income_statement = True
            # Cash flow impact would need specific account analysis
    
    db.commit()
    db.refresh(journal_entry)
    
    return {
        "message": "Journal entry created successfully",
        "journal_number": journal_number,
        "journal_id": journal_entry.id,
        "client_name": client.name,
        "engagement_code": engagement_id,
        "journal_date": journal_date.isoformat(),
        "description": journal_entry.description,
        "total_amount": total_debits,
        "is_adjusted": journal_entry.is_adjusted,
        "status": journal_entry.status,
        "line_count": len(journal_data['journal_lines']),
        "affects_balance_sheet": journal_entry.affects_balance_sheet,
        "affects_income_statement": journal_entry.affects_income_statement,
        "next_step": "Submit for review and approval before posting to trial balance"
    }


@router.get("/list")
def get_journal_entries(
    client_id: Optional[int] = None,
    engagement_id: Optional[str] = None,
    status: Optional[str] = None,
    journal_type: Optional[str] = None,
    from_date: Optional[date] = None,
    to_date: Optional[date] = None,
    only_adjusting: Optional[bool] = None,
    db: Session = Depends(get_db),
    current_user: CurrentUser = Depends(has_role(settings.ROLES))
):
    """
    GET /api/v1/journal-entries/list
    Get journal entries with filtering options.
    """
    
    query = db.query(JournalEntry).order_by(desc(JournalEntry.journal_date))
    
    if client_id:
        query = query.filter(JournalEntry.client_id == client_id)
    
    if engagement_id:
        query = query.filter(JournalEntry.engagement_id == engagement_id)
    
    if status:
        query = query.filter(JournalEntry.status == status.upper())
    
    if journal_type:
        query = query.filter(JournalEntry.journal_type == journal_type.upper())
    
    if from_date:
        query = query.filter(JournalEntry.journal_date >= from_date)
    
    if to_date:
        query = query.filter(JournalEntry.journal_date <= to_date)
    
    if only_adjusting is not None:
        query = query.filter(JournalEntry.is_adjusted == only_adjusting)
    
    journal_entries = query.all()
    
    result = []
    for je in journal_entries:
        client = db.query(Client).filter(Client.id == je.client_id).first()
        prepared_by = db.query(User).filter(User.id == je.prepared_by_user_id).first()
        
        result.append({
            "journal_id": je.id,
            "journal_number": je.journal_number,
            "client_name": client.name if client else "Unknown",
            "engagement_id": je.engagement_id,
            "journal_date": je.journal_date,
            "description": je.description,
            "journal_type": je.journal_type,
            "total_debits": je.total_debits,
            "total_credits": je.total_credits,
            "status": je.status,
            "is_adjusted": je.is_adjusted,
            "is_posted": je.is_posted,
            "prepared_by": prepared_by.name if prepared_by else "Unknown",
            "prepared_date": je.prepared_date,
            "affects_balance_sheet": je.affects_balance_sheet,
            "affects_income_statement": je.affects_income_statement,
            "lead_schedule_code": je.lead_schedule_code,
            "work_file_reference": je.work_file_reference
        })
    
    return {
        "journal_entries": result,
        "total": len(result),
        "filters_applied": {
            "client_id": client_id,
            "engagement_id": engagement_id,
            "status": status,
            "journal_type": journal_type,
            "only_adjusting": only_adjusting,
            "date_range": f"{from_date} to {to_date}" if from_date or to_date else None
        }
    }


@router.get("/detail/{journal_id}")
def get_journal_entry_detail(
    journal_id: int,
    db: Session = Depends(get_db),
    current_user: CurrentUser = Depends(has_role(settings.ROLES))
):
    """
    GET /api/v1/journal-entries/detail/{journal_id}
    Get detailed journal entry with all line items.
    """
    
    journal_entry = db.query(JournalEntry).filter(JournalEntry.id == journal_id).first()
    
    if not journal_entry:
        raise HTTPException(status_code=404, detail="Journal entry not found")
    
    # Get related entities
    client = db.query(Client).filter(Client.id == journal_entry.client_id).first()
    engagement = db.query(Engagement).filter(Engagement.id == journal_entry.engagement_id).first()
    prepared_by = db.query(User).filter(User.id == journal_entry.prepared_by_user_id).first()
    reviewed_by = db.query(User).filter(User.id == journal_entry.reviewed_by_user_id).first() if journal_entry.reviewed_by_user_id else None
    approved_by = db.query(User).filter(User.id == journal_entry.approved_by_user_id).first() if journal_entry.approved_by_user_id else None
    
    # Get journal lines
    journal_lines = []
    for line in journal_entry.journal_lines:
        journal_lines.append({
            "line_number": line.line_number,
            "account_code": line.account_code,
            "account_name": line.account_name,
            "description": line.description,
            "debit_amount": line.debit_amount,
            "credit_amount": line.credit_amount,
            "cost_center": line.cost_center,
            "project_code": line.project_code,
            "department": line.department,
            "lead_schedule_code": line.lead_schedule_code,
            "trial_balance_code": line.trial_balance_code
        })
    
    return {
        "journal_entry": {
            "journal_id": journal_entry.id,
            "journal_number": journal_entry.journal_number,
            "journal_date": journal_entry.journal_date,
            "period_end_date": journal_entry.period_end_date,
            "reference": journal_entry.reference,
            "description": journal_entry.description,
            "journal_type": journal_entry.journal_type,
            "is_adjusted": journal_entry.is_adjusted,
            "is_posted": journal_entry.is_posted,
            "status": journal_entry.status,
            "total_debits": journal_entry.total_debits,
            "total_credits": journal_entry.total_credits
        },
        "client": {
            "client_id": journal_entry.client_id,
            "client_name": client.name if client else "Unknown",
            "client_code": client.unique_client_code if client else "Unknown"
        },
        "engagement": {
            "engagement_id": journal_entry.engagement_id,
            "service_type": engagement.service_type if engagement else "Unknown"
        },
        "workflow": {
            "prepared_by": prepared_by.name if prepared_by else "Unknown",
            "prepared_date": journal_entry.prepared_date,
            "reviewed_by": reviewed_by.name if reviewed_by else None,
            "reviewed_date": journal_entry.reviewed_date,
            "approved_by": approved_by.name if approved_by else None,
            "approved_date": journal_entry.approved_date,
            "posted_date": journal_entry.posted_date
        },
        "work_files": {
            "lead_schedule_code": journal_entry.lead_schedule_code,
            "work_file_reference": journal_entry.work_file_reference
        },
        "financial_impact": {
            "affects_balance_sheet": journal_entry.affects_balance_sheet,
            "affects_income_statement": journal_entry.affects_income_statement,
            "affects_cash_flow": journal_entry.affects_cash_flow
        },
        "journal_lines": journal_lines,
        "notes": {
            "review_notes": journal_entry.review_notes,
            "approval_notes": journal_entry.approval_notes
        }
    }


@router.put("/{journal_id}/approve")
def approve_journal_entry(
    journal_id: int,
    approval_notes: Optional[str] = None,
    db: Session = Depends(get_db),
    current_user: CurrentUser = Depends(has_role(["Admin", "Partner", "Manager"]))
):
    """
    PUT /api/v1/journal-entries/{journal_id}/approve
    Approve journal entry for posting (Manager/Partner/Admin only).
    """
    
    journal_entry = db.query(JournalEntry).filter(JournalEntry.id == journal_id).first()
    
    if not journal_entry:
        raise HTTPException(status_code=404, detail="Journal entry not found")
    
    if journal_entry.status != "SUBMITTED":
        raise HTTPException(
            status_code=400,
            detail=f"Cannot approve journal entry with status: {journal_entry.status}"
        )
    
    # Update approval details
    journal_entry.status = "APPROVED"
    journal_entry.approved_by_user_id = current_user.id
    journal_entry.approved_date = datetime.utcnow()
    journal_entry.approval_notes = approval_notes
    
    db.commit()
    
    return {
        "message": "Journal entry approved successfully",
        "journal_number": journal_entry.journal_number,
        "approved_by": current_user.name,
        "approved_date": journal_entry.approved_date.isoformat(),
        "status": journal_entry.status,
        "ready_for_posting": True
    }


@router.put("/{journal_id}/post")
def post_journal_entry(
    journal_id: int,
    db: Session = Depends(get_db),
    current_user: CurrentUser = Depends(has_role(["Admin", "Partner"]))
):
    """
    PUT /api/v1/journal-entries/{journal_id}/post
    Post approved journal entry to trial balance and update financial statements.
    Only adjusting entries (is_adjusted=True) affect trial balance.
    """
    
    journal_entry = db.query(JournalEntry).filter(JournalEntry.id == journal_id).first()
    
    if not journal_entry:
        raise HTTPException(status_code=404, detail="Journal entry not found")
    
    if journal_entry.status != "APPROVED":
        raise HTTPException(
            status_code=400,
            detail=f"Cannot post journal entry with status: {journal_entry.status}. Must be APPROVED first."
        )
    
    if journal_entry.is_posted:
        raise HTTPException(
            status_code=400,
            detail="Journal entry has already been posted"
        )
    
    # Post journal entry
    journal_entry.status = "POSTED"
    journal_entry.is_posted = True
    journal_entry.posted_date = datetime.utcnow()
    
    # Update trial balance only for adjusting entries
    if journal_entry.is_adjusted:
        update_trial_balance(db, journal_entry)
        update_lead_schedules(db, journal_entry)
        update_financial_statements(
            db, 
            journal_entry.client_id, 
            journal_entry.engagement_id, 
            journal_entry.period_end_date
        )
    
    db.commit()
    
    return {
        "message": "Journal entry posted successfully",
        "journal_number": journal_entry.journal_number,
        "posted_date": journal_entry.posted_date.isoformat(),
        "is_adjusting": journal_entry.is_adjusted,
        "trial_balance_updated": journal_entry.is_adjusted,
        "lead_schedules_updated": journal_entry.is_adjusted,
        "financial_statements_updated": journal_entry.is_adjusted,
        "total_amount": journal_entry.total_debits
    }


@router.get("/trial-balance")
def get_trial_balance(
    client_id: int,
    engagement_id: str,
    period_end_date: date,
    include_adjustments: bool = True,
    db: Session = Depends(get_db),
    current_user: CurrentUser = Depends(has_role(settings.ROLES))
):
    """
    GET /api/v1/journal-entries/trial-balance
    Get current trial balance showing original and adjusted balances.
    """
    
    trial_balance = db.query(TrialBalance).filter(
        TrialBalance.client_id == client_id,
        TrialBalance.engagement_id == engagement_id,
        TrialBalance.period_end_date == period_end_date
    ).order_by(TrialBalance.account_code).all()
    
    if not trial_balance:
        raise HTTPException(status_code=404, detail="Trial balance not found for this engagement period")
    
    # Group by account type for summary
    account_types = {}
    total_debits = 0.0
    total_credits = 0.0
    adjustment_debits = 0.0
    adjustment_credits = 0.0
    
    tb_data = []
    for tb in trial_balance:
        if include_adjustments:
            final_debit = tb.closing_balance_debit
            final_credit = tb.closing_balance_credit
        else:
            # Show unadjusted balance
            net_unadj = (tb.opening_balance_debit - tb.opening_balance_credit) + (tb.period_debits - tb.period_credits)
            if net_unadj >= 0:
                final_debit = net_unadj
                final_credit = 0
            else:
                final_debit = 0
                final_credit = abs(net_unadj)
        
        tb_data.append({
            "account_code": tb.account_code,
            "account_name": tb.account_name,
            "account_type": tb.account_type,
            "opening_balance_debit": tb.opening_balance_debit,
            "opening_balance_credit": tb.opening_balance_credit,
            "period_debits": tb.period_debits,
            "period_credits": tb.period_credits,
            "adjustment_debits": tb.adjustment_debits,
            "adjustment_credits": tb.adjustment_credits,
            "closing_balance_debit": final_debit,
            "closing_balance_credit": final_credit,
            "lead_schedule_code": tb.lead_schedule_code
        })
        
        # Add to account type summary
        if tb.account_type not in account_types:
            account_types[tb.account_type] = {"debit": 0.0, "credit": 0.0}
        
        account_types[tb.account_type]["debit"] += final_debit
        account_types[tb.account_type]["credit"] += final_credit
        
        total_debits += final_debit
        total_credits += final_credit
        adjustment_debits += tb.adjustment_debits
        adjustment_credits += tb.adjustment_credits
    
    return {
        "trial_balance": tb_data,
        "summary": {
            "total_debits": total_debits,
            "total_credits": total_credits,
            "adjustment_debits": adjustment_debits,
            "adjustment_credits": adjustment_credits,
            "is_balanced": abs(total_debits - total_credits) < 0.01,
            "include_adjustments": include_adjustments
        },
        "account_type_summary": account_types,
        "client_id": client_id,
        "engagement_id": engagement_id,
        "period_end_date": period_end_date.isoformat()
    }


@router.get("/lead-schedules")
def get_lead_schedules(
    client_id: int,
    engagement_id: str,
    period_end_date: date,
    financial_statement: Optional[str] = None,
    db: Session = Depends(get_db),
    current_user: CurrentUser = Depends(has_role(settings.ROLES))
):
    """
    GET /api/v1/journal-entries/lead-schedules
    Get lead schedules linking trial balance to financial statements.
    """
    
    query = db.query(LeadSchedule).filter(
        LeadSchedule.client_id == client_id,
        LeadSchedule.engagement_id == engagement_id,
        LeadSchedule.period_end_date == period_end_date
    )
    
    if financial_statement:
        query = query.filter(LeadSchedule.financial_statement == financial_statement.upper())
    
    lead_schedules = query.order_by(LeadSchedule.financial_statement_order).all()
    
    result = []
    for ls in lead_schedules:
        reviewed_by = db.query(User).filter(User.id == ls.reviewed_by_user_id).first() if ls.reviewed_by_user_id else None
        
        result.append({
            "lead_schedule_code": ls.lead_schedule_code,
            "lead_schedule_name": ls.lead_schedule_name,
            "financial_statement": ls.financial_statement,
            "major_group": ls.major_group,
            "sub_group": ls.sub_group,
            "unadjusted_balance": ls.unadjusted_balance,
            "adjustments_debit": ls.adjustments_debit,
            "adjustments_credit": ls.adjustments_credit,
            "adjusted_balance": ls.adjusted_balance,
            "financial_statement_order": ls.financial_statement_order,
            "work_file_reference": ls.work_file_reference,
            "reviewed": ls.reviewed,
            "reviewed_by": reviewed_by.name if reviewed_by else None,
            "reviewed_date": ls.reviewed_date
        })
    
    # Calculate totals by financial statement
    fs_totals = {}
    for ls in result:
        fs = ls["financial_statement"]
        if fs not in fs_totals:
            fs_totals[fs] = {
                "unadjusted_total": 0.0,
                "adjustment_debits": 0.0,
                "adjustment_credits": 0.0,
                "adjusted_total": 0.0
            }
        
        fs_totals[fs]["unadjusted_total"] += ls["unadjusted_balance"]
        fs_totals[fs]["adjustment_debits"] += ls["adjustments_debit"]
        fs_totals[fs]["adjustment_credits"] += ls["adjustments_credit"]
        fs_totals[fs]["adjusted_total"] += ls["adjusted_balance"]
    
    return {
        "lead_schedules": result,
        "financial_statement_totals": fs_totals,
        "client_id": client_id,
        "engagement_id": engagement_id,
        "period_end_date": period_end_date.isoformat(),
        "filtered_by_statement": financial_statement
    }


@router.get("/financial-statements")
def get_financial_statements(
    client_id: int,
    engagement_id: str,
    period_end_date: date,
    statement_type: Optional[str] = None,
    db: Session = Depends(get_db),
    current_user: CurrentUser = Depends(has_role(settings.ROLES))
):
    """
    GET /api/v1/journal-entries/financial-statements
    Get generated financial statements from lead schedules.
    """
    
    query = db.query(FinancialStatement).filter(
        FinancialStatement.client_id == client_id,
        FinancialStatement.engagement_id == engagement_id,
        FinancialStatement.period_end_date == period_end_date
    )
    
    if statement_type:
        query = query.filter(FinancialStatement.statement_type == statement_type.upper())
    
    fs_lines = query.order_by(
        FinancialStatement.statement_type,
        FinancialStatement.display_order
    ).all()
    
    # Group by statement type
    statements = {}
    
    for line in fs_lines:
        stmt_type = line.statement_type
        
        if stmt_type not in statements:
            statements[stmt_type] = {
                "statement_name": line.statement_name,
                "lines": []
            }
        
        statements[stmt_type]["lines"].append({
            "line_number": line.line_number,
            "line_description": line.line_description,
            "line_type": line.line_type,
            "current_year_amount": line.current_year_amount,
            "prior_year_amount": line.prior_year_amount,
            "lead_schedule_code": line.lead_schedule_code,
            "display_order": line.display_order,
            "indent_level": line.indent_level,
            "is_bold": line.is_bold,
            "is_total_line": line.is_total_line,
            "note_number": line.note_number
        })
    
    client = db.query(Client).filter(Client.id == client_id).first()
    engagement = db.query(Engagement).filter(Engagement.id == engagement_id).first()
    
    return {
        "financial_statements": statements,
        "client": {
            "client_id": client_id,
            "client_name": client.name if client else "Unknown",
            "client_code": client.unique_client_code if client else "Unknown"
        },
        "engagement": {
            "engagement_id": engagement_id,
            "service_type": engagement.service_type if engagement else "Unknown"
        },
        "period_end_date": period_end_date.isoformat(),
        "generated_at": datetime.now().isoformat(),
        "statement_types_available": list(statements.keys())
    }


@router.get("/chart-of-accounts")
def get_chart_of_accounts(
    account_type: Optional[str] = None,
    is_active: Optional[bool] = True,
    db: Session = Depends(get_db),
    current_user: CurrentUser = Depends(has_role(settings.ROLES))
):
    """
    GET /api/v1/journal-entries/chart-of-accounts
    Get chart of accounts for journal entry creation.
    """
    
    query = db.query(ChartOfAccount)
    
    if account_type:
        query = query.filter(ChartOfAccount.account_type == account_type.upper())
    
    if is_active is not None:
        query = query.filter(ChartOfAccount.is_active == is_active)
    
    accounts = query.order_by(ChartOfAccount.account_code).all()
    
    result = []
    account_types = {}
    
    for acc in accounts:
        result.append({
            "account_code": acc.account_code,
            "account_name": acc.account_name,
            "account_type": acc.account_type,
            "account_category": acc.account_category,
            "parent_account_code": acc.parent_account_code,
            "is_active": acc.is_active
        })
        
        # Group by account type
        if acc.account_type not in account_types:
            account_types[acc.account_type] = 0
        account_types[acc.account_type] += 1
    
    return {
        "accounts": result,
        "account_type_summary": account_types,
        "total_accounts": len(result),
        "filtered_by_type": account_type,
        "only_active": is_active
    }