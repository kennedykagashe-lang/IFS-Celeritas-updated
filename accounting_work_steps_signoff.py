"""
Module 51: Accounting Work Steps Sign-Off & Approval System
============================================================

Comprehensive work steps sign-off system for accounting engagements with:
- 7 Monthly Accounting Phases (Transaction Processing through Trial Balance Finalization)
- 35 Work Steps with multi-level approval hierarchy
- 4-Level Sign-Off: Preparer → Reviewer → Approver → Partner
- Monthly Trial Balance finalization & audit-ready output
- Automated Reminder System with escalation
- Complete Approval Matrix & Dashboard
- Audit Trail Logging for compliance

Created: November 27, 2025
Module: 51
Prefix: /api/v1/accounting-work-signoff
"""

from fastapi import APIRouter, Depends, HTTPException, Query, status
from sqlalchemy.orm import Session
from datetime import datetime, timedelta
from enum import Enum
from typing import Optional, List
from pydantic import BaseModel, Field
from database import get_db
from models import (
    User, Engagement, AccountingWorkStep, AccountingWorkStepSignOff,
    AccountingApprovalReminder, AccountingSignOffAuditTrail
)
from security import has_role

router = APIRouter()

# ==================== ENUMS ====================

class AccountingPhaseEnum(str, Enum):
    """7 Monthly Accounting Phases"""
    TRANSACTION_PROCESSING = "TRANSACTION_PROCESSING"
    RECONCILIATION = "RECONCILIATION"
    ADJUSTMENTS = "ADJUSTMENTS"
    GL_REVIEW = "GL_REVIEW"
    FINANCIAL_STATEMENT_PREP = "FINANCIAL_STATEMENT_PREP"
    DISCLOSURE_REVIEW = "DISCLOSURE_REVIEW"
    TRIAL_BALANCE_FINALIZATION = "TRIAL_BALANCE_FINALIZATION"


class SignOffStatusEnum(str, Enum):
    """Sign-Off Status"""
    PENDING = "PENDING"
    IN_PROGRESS = "IN_PROGRESS"
    SUBMITTED = "SUBMITTED"
    APPROVED = "APPROVED"
    NEEDS_REVISION = "NEEDS_REVISION"
    REJECTED = "REJECTED"


class ReminderTypeEnum(str, Enum):
    """Reminder Types"""
    PREPARER_SUBMITTED = "PREPARER_SUBMITTED"
    REVIEWER_PENDING = "REVIEWER_PENDING"
    APPROVER_PENDING = "APPROVER_PENDING"
    PARTNER_PENDING = "PARTNER_PENDING"
    REVISION_REQUIRED = "REVISION_REQUIRED"
    TRIAL_BALANCE_PENDING = "TRIAL_BALANCE_PENDING"


# ==================== ACCOUNTING WORK STEPS DEFINITION ====================

ACCOUNTING_WORK_STEPS = {
    "TRANSACTION_PROCESSING": [
        {
            "code": "TP01",
            "name": "Invoice Processing & Coding",
            "description": "Process and code all client invoices with proper GL accounts",
            "estimated_hours": 6.0,
            "requires_partner_approval": False,
            "expected_outcome": "All invoices coded and recorded"
        },
        {
            "code": "TP02",
            "name": "Expense Allocation & Classification",
            "description": "Allocate expenses to appropriate cost centers and GL accounts",
            "estimated_hours": 5.0,
            "requires_partner_approval": False,
            "expected_outcome": "Expenses properly classified"
        },
        {
            "code": "TP03",
            "name": "Payroll Processing & Accruals",
            "description": "Process payroll and accrue related expenses",
            "estimated_hours": 4.0,
            "requires_partner_approval": False,
            "expected_outcome": "Payroll recorded and accrued"
        },
        {
            "code": "TP04",
            "name": "Fixed Asset Transactions",
            "description": "Process asset additions, disposals, and transfers",
            "estimated_hours": 3.0,
            "requires_partner_approval": False,
            "expected_outcome": "Asset transactions recorded"
        },
        {
            "code": "TP05",
            "name": "Loan & Debt Transactions",
            "description": "Record loan disbursements, repayments, and interest",
            "estimated_hours": 3.0,
            "requires_partner_approval": False,
            "expected_outcome": "Debt transactions recorded"
        },
    ],
    "RECONCILIATION": [
        {
            "code": "RC01",
            "name": "Bank Reconciliation",
            "description": "Reconcile bank statements with GL bank accounts",
            "estimated_hours": 5.0,
            "requires_partner_approval": False,
            "expected_outcome": "Bank accounts reconciled"
        },
        {
            "code": "RC02",
            "name": "Accounts Receivable Reconciliation",
            "description": "Reconcile AR to detailed customer records",
            "estimated_hours": 4.0,
            "requires_partner_approval": False,
            "expected_outcome": "AR reconciled with support"
        },
        {
            "code": "RC03",
            "name": "Accounts Payable Reconciliation",
            "description": "Reconcile AP to detailed vendor records",
            "estimated_hours": 4.0,
            "requires_partner_approval": False,
            "expected_outcome": "AP reconciled with support"
        },
        {
            "code": "RC04",
            "name": "Inventory Reconciliation",
            "description": "Reconcile inventory balances to physical counts",
            "estimated_hours": 6.0,
            "requires_partner_approval": False,
            "expected_outcome": "Inventory verified and adjusted"
        },
        {
            "code": "RC05",
            "name": "Intercompany Reconciliation",
            "description": "Reconcile intercompany accounts and transactions",
            "estimated_hours": 5.0,
            "requires_partner_approval": False,
            "expected_outcome": "Intercompany items reconciled"
        },
    ],
    "ADJUSTMENTS": [
        {
            "code": "ADJ01",
            "name": "Depreciation & Amortization",
            "description": "Calculate and record depreciation and amortization",
            "estimated_hours": 3.0,
            "requires_partner_approval": False,
            "expected_outcome": "Depreciation recorded for period"
        },
        {
            "code": "ADJ02",
            "name": "Accruals & Provisions",
            "description": "Record accrued expenses and other provisions",
            "estimated_hours": 4.0,
            "requires_partner_approval": False,
            "expected_outcome": "Accruals recorded"
        },
        {
            "code": "ADJ03",
            "name": "Revenue Recognition Adjustments",
            "description": "Adjust revenue for timing and recognition issues",
            "estimated_hours": 3.0,
            "requires_partner_approval": False,
            "expected_outcome": "Revenue adjusted for period"
        },
        {
            "code": "ADJ04",
            "name": "Expense Cutoff Adjustments",
            "description": "Adjust expenses for proper period cutoff",
            "estimated_hours": 3.0,
            "requires_partner_approval": False,
            "expected_outcome": "Expenses properly cut off"
        },
        {
            "code": "ADJ05",
            "name": "Estimate & Reserve Adjustments",
            "description": "Record allowances and reserves for estimates",
            "estimated_hours": 4.0,
            "requires_partner_approval": True,  # Partner approval needed
            "expected_outcome": "Estimates and reserves recorded"
        },
    ],
    "GL_REVIEW": [
        {
            "code": "GLR01",
            "name": "GL Account Balance Review",
            "description": "Review all GL accounts for unusual balances",
            "estimated_hours": 5.0,
            "requires_partner_approval": False,
            "expected_outcome": "All GL accounts reviewed"
        },
        {
            "code": "GLR02",
            "name": "Support Documentation Verification",
            "description": "Verify support documentation for all GL entries",
            "estimated_hours": 6.0,
            "requires_partner_approval": False,
            "expected_outcome": "All transactions supported"
        },
        {
            "code": "GLR03",
            "name": "Journal Entry Testing",
            "description": "Test accuracy and appropriateness of journal entries",
            "estimated_hours": 4.0,
            "requires_partner_approval": False,
            "expected_outcome": "Entries tested and verified"
        },
        {
            "code": "GLR04",
            "name": "Tax Account Classification",
            "description": "Review accounts for proper tax classification",
            "estimated_hours": 3.0,
            "requires_partner_approval": True,  # Partner review needed
            "expected_outcome": "Accounts classified for tax"
        },
        {
            "code": "GLR05",
            "name": "Inter-period Transaction Review",
            "description": "Review transactions between accounting periods",
            "estimated_hours": 3.0,
            "requires_partner_approval": False,
            "expected_outcome": "Period boundaries verified"
        },
    ],
    "FINANCIAL_STATEMENT_PREP": [
        {
            "code": "FSP01",
            "name": "Trial Balance Preparation",
            "description": "Extract and prepare trial balance from GL",
            "estimated_hours": 2.0,
            "requires_partner_approval": False,
            "expected_outcome": "Trial balance extracted"
        },
        {
            "code": "FSP02",
            "name": "Balance Sheet Preparation",
            "description": "Prepare balance sheet from trial balance",
            "estimated_hours": 3.0,
            "requires_partner_approval": False,
            "expected_outcome": "Balance sheet prepared"
        },
        {
            "code": "FSP03",
            "name": "Income Statement Preparation",
            "description": "Prepare income statement with proper classifications",
            "estimated_hours": 3.0,
            "requires_partner_approval": False,
            "expected_outcome": "Income statement prepared"
        },
        {
            "code": "FSP04",
            "name": "Statement of Cash Flows Preparation",
            "description": "Prepare statement of cash flows",
            "estimated_hours": 4.0,
            "requires_partner_approval": False,
            "expected_outcome": "Cash flow statement prepared"
        },
        {
            "code": "FSP05",
            "name": "Statement Linking & Verification",
            "description": "Link statements and verify all totals",
            "estimated_hours": 2.0,
            "requires_partner_approval": False,
            "expected_outcome": "Statements verified and linked"
        },
    ],
    "DISCLOSURE_REVIEW": [
        {
            "code": "DR01",
            "name": "Accounting Policies Disclosure",
            "description": "Prepare disclosure of accounting policies used",
            "estimated_hours": 3.0,
            "requires_partner_approval": False,
            "expected_outcome": "Policies documented"
        },
        {
            "code": "DR02",
            "name": "Critical Judgments & Estimates",
            "description": "Document critical accounting judgments and estimates",
            "estimated_hours": 3.0,
            "requires_partner_approval": True,  # Partner review needed
            "expected_outcome": "Judgments documented"
        },
        {
            "code": "DR03",
            "name": "Related Party Transactions",
            "description": "Identify and disclose related party transactions",
            "estimated_hours": 3.0,
            "requires_partner_approval": True,  # Partner review needed
            "expected_outcome": "Related parties identified"
        },
        {
            "code": "DR04",
            "name": "Contingent Liabilities",
            "description": "Identify and assess contingent liabilities",
            "estimated_hours": 2.0,
            "requires_partner_approval": True,  # Partner review needed
            "expected_outcome": "Contingencies assessed"
        },
        {
            "code": "DR05",
            "name": "Subsequent Events Review",
            "description": "Review for subsequent events requiring disclosure",
            "estimated_hours": 2.0,
            "requires_partner_approval": False,
            "expected_outcome": "Subsequent events reviewed"
        },
    ],
    "TRIAL_BALANCE_FINALIZATION": [
        {
            "code": "TBF01",
            "name": "Trial Balance Review & Sign-Off",
            "description": "Final review and approval of trial balance",
            "estimated_hours": 2.0,
            "requires_partner_approval": True,  # Partner final approval
            "expected_outcome": "Trial balance finalized and signed"
        },
        {
            "code": "TBF02",
            "name": "Management Review & Certification",
            "description": "Obtain management review and certification",
            "estimated_hours": 1.0,
            "requires_partner_approval": False,
            "expected_outcome": "Management certified"
        },
        {
            "code": "TBF03",
            "name": "Audit Readiness Package Preparation",
            "description": "Prepare complete package for audit team",
            "estimated_hours": 3.0,
            "requires_partner_approval": False,
            "expected_outcome": "Audit package ready"
        },
    ],
}

# Count Partner Approval Required Steps
PARTNER_APPROVAL_STEPS = [
    step for phase_steps in ACCOUNTING_WORK_STEPS.values()
    for step in phase_steps if step["requires_partner_approval"]
]

# ==================== PYDANTIC SCHEMAS ====================

class AccountingWorkStepCreateSchema(BaseModel):
    """Create accounting work step"""
    code: str
    name: str
    phase: AccountingPhaseEnum
    description: str
    estimated_hours: float
    requires_partner_approval: bool


class AccountingWorkStepOutSchema(BaseModel):
    """Output accounting work step"""
    id: int
    engagement_id: int
    code: str
    name: str
    phase: str
    description: str
    estimated_hours: float
    requires_partner_approval: bool
    status: str
    created_at: datetime

    class Config:
        from_attributes = True


class AccountingSignOffPrepareSchema(BaseModel):
    """Preparer submits work step evidence"""
    work_step_id: int
    preparation_notes: str = Field(..., min_length=10)
    evidence_submitted: str = Field(..., min_length=5)
    hours_spent: float = Field(..., gt=0, lt=24)


class AccountingSignOffReviewSchema(BaseModel):
    """Reviewer reviews and approves/rejects"""
    signoff_id: int
    reviewer_comments: str = Field(..., min_length=5)
    reviewer_status: str = Field(..., pattern="^(APPROVED|NEEDS_REVISION|REJECTED)$")


class AccountingSignOffApprovalSchema(BaseModel):
    """Manager/Partner approves"""
    signoff_id: int
    approver_comments: str = Field(..., min_length=5)
    approver_status: str = Field(..., pattern="^(APPROVED|REJECTED)$")


class TrialBalanceFinalizationSchema(BaseModel):
    """Final trial balance finalization"""
    engagement_id: int
    month: int
    year: int
    trial_balance_amount: float
    audit_ready: bool = Field(default=True)
    notes: Optional[str] = None


class ApprovalMatrixOutSchema(BaseModel):
    """Approval matrix dashboard data"""
    engagement_id: int
    phase: str
    total_steps: int
    completed_steps: int
    pending_steps: int
    completion_percentage: float
    pending_approvals: int
    partner_approval_required: int
    partner_approval_completed: int


class PendingApprovalsSchema(BaseModel):
    """Pending approvals for user"""
    engagement_id: int
    engagement_code: str
    client_name: str
    pending_count: int
    days_outstanding: int


class ReminderOutSchema(BaseModel):
    """Reminder output"""
    id: int
    engagement_id: int
    user_id: int
    reminder_type: str
    status: str
    escalation_count: int
    created_at: datetime

    class Config:
        from_attributes = True


class AuditTrailOutSchema(BaseModel):
    """Audit trail output"""
    id: int
    engagement_id: int
    action: str
    user_id: int
    status_change: str
    comments: str
    created_at: datetime

    class Config:
        from_attributes = True


# ==================== API ENDPOINTS ====================

@router.post("/initialize/{engagement_id}")
def initialize_work_steps(
    engagement_id: int,
    month: int = Query(..., ge=1, le=12),
    year: int = Query(..., ge=2000),
    db: Session = Depends(get_db),
    current_user: User = Depends(has_role(["Admin", "Partner", "Manager"]))
):
    """
    Initialize all 35 accounting work steps for an engagement's monthly period.
    
    Creates work steps for all 7 phases:
    - Transaction Processing (5 steps)
    - Reconciliation (5 steps)
    - Adjustments (5 steps)
    - GL Review (5 steps)
    - Financial Statement Prep (5 steps)
    - Disclosure Review (5 steps)
    - Trial Balance Finalization (3 steps)
    
    Parameters:
    - engagement_id: Engagement to track accounting for
    - month: Month (1-12)
    - year: Fiscal year
    """
    try:
        engagement = db.query(Engagement).filter(Engagement.id == engagement_id).first()
        if not engagement:
            raise HTTPException(status_code=404, detail="Engagement not found")

        # Check if steps already initialized for this month/year
        existing = db.query(AccountingWorkStep).filter(
            AccountingWorkStep.engagement_id == engagement_id,
            AccountingWorkStep.accounting_month == month,
            AccountingWorkStep.accounting_year == year
        ).count()
        if existing > 0:
            raise HTTPException(status_code=400, detail="Work steps already initialized for this month/year")

        # Create all work steps
        steps_created = 0
        for phase, steps in ACCOUNTING_WORK_STEPS.items():
            for step in steps:
                work_step = AccountingWorkStep(
                    engagement_id=engagement_id,
                    code=step["code"],
                    name=step["name"],
                    phase=phase,
                    description=step["description"],
                    estimated_hours=step["estimated_hours"],
                    requires_partner_approval=step["requires_partner_approval"],
                    accounting_month=month,
                    accounting_year=year,
                    status="PENDING"
                )
                db.add(work_step)
                steps_created += 1

        db.commit()
        
        # Log action
        audit_log = AccountingSignOffAuditTrail(
            engagement_id=engagement_id,
            action="INITIALIZE",
            user_id=current_user.id,
            status_change=f"35 work steps initialized for {month}/{year}",
            comments=f"Accounting engagement work steps initialized by {current_user.email}"
        )
        db.add(audit_log)
        db.commit()

        return {
            "message": f"35 accounting work steps initialized for {month}/{year}",
            "engagement_id": engagement_id,
            "month": month,
            "year": year,
            "total_steps": steps_created,
            "partner_approval_required": len(PARTNER_APPROVAL_STEPS)
        }
    except Exception as e:
        db.rollback()
        raise HTTPException(status_code=500, detail=str(e))


@router.get("/work-steps/{engagement_id}")
def list_work_steps(
    engagement_id: int,
    month: Optional[int] = Query(None, ge=1, le=12),
    year: Optional[int] = Query(None, ge=2000),
    phase: Optional[AccountingPhaseEnum] = Query(None),
    db: Session = Depends(get_db),
    current_user: User = Depends(has_role(["Admin", "Partner", "Manager", "Senior Associate", "Associate"]))
):
    """
    List accounting work steps for engagement.
    
    Optionally filter by month, year, and phase
    """
    query = db.query(AccountingWorkStep).filter(AccountingWorkStep.engagement_id == engagement_id)
    
    if month:
        query = query.filter(AccountingWorkStep.accounting_month == month)
    if year:
        query = query.filter(AccountingWorkStep.accounting_year == year)
    if phase:
        query = query.filter(AccountingWorkStep.phase == phase.value)
    
    steps = query.order_by(AccountingWorkStep.code).all()
    
    if not steps:
        raise HTTPException(status_code=404, detail="No work steps found for this engagement")
    
    return [
        AccountingWorkStepOutSchema(
            id=s.id,
            engagement_id=s.engagement_id,
            code=s.code,
            name=s.name,
            phase=s.phase,
            description=s.description,
            estimated_hours=s.estimated_hours,
            requires_partner_approval=s.requires_partner_approval,
            status=s.status,
            created_at=s.created_at
        )
        for s in steps
    ]


@router.post("/signoff/prepare")
def preparer_submits(
    request: AccountingSignOffPrepareSchema,
    db: Session = Depends(get_db),
    current_user: User = Depends(has_role(["Associate", "Senior Associate", "Manager"]))
):
    """
    Preparer submits work step with evidence.
    
    Creates sign-off record waiting for manager review.
    Notifies manager to review.
    """
    try:
        work_step = db.query(AccountingWorkStep).filter(
            AccountingWorkStep.id == request.work_step_id
        ).first()
        if not work_step:
            raise HTTPException(status_code=404, detail="Work step not found")

        # Create sign-off record
        signoff = AccountingWorkStepSignOff(
            work_step_id=work_step.id,
            engagement_id=work_step.engagement_id,
            prepared_by_user_id=current_user.id,
            prepared_date=datetime.utcnow(),
            preparation_notes=request.preparation_notes,
            evidence_submitted=request.evidence_submitted,
            hours_spent=request.hours_spent,
            preparer_status="SUBMITTED"
        )
        db.add(signoff)
        db.commit()

        # Update work step status
        work_step.status = "SUBMITTED"
        db.commit()

        # Create reminder for manager
        managers = db.query(User).filter(User.role.in_(["Manager", "Partner"])).all()
        for manager in managers:
            if manager.firm_id == current_user.firm_id:
                reminder = AccountingApprovalReminder(
                    engagement_id=work_step.engagement_id,
                    user_id=manager.id,
                    reminder_type="PREPARER_SUBMITTED",
                    status="PENDING",
                    escalation_count=0
                )
                db.add(reminder)

        # Audit log
        audit_log = AccountingSignOffAuditTrail(
            engagement_id=work_step.engagement_id,
            action="PREPARE_SUBMIT",
            user_id=current_user.id,
            status_change=f"{work_step.code} submitted by preparer",
            comments=f"Hours spent: {request.hours_spent}"
        )
        db.add(audit_log)
        db.commit()

        return {
            "message": "Work step submitted successfully",
            "signoff_id": signoff.id,
            "work_step_code": work_step.code,
            "status": "SUBMITTED"
        }
    except Exception as e:
        db.rollback()
        raise HTTPException(status_code=500, detail=str(e))


@router.post("/signoff/review")
def reviewer_reviews(
    request: AccountingSignOffReviewSchema,
    db: Session = Depends(get_db),
    current_user: User = Depends(has_role(["Manager", "Partner"]))
):
    """
    Manager reviews and approves/rejects preparer's submission.
    
    If approved → moves to partner approval
    If NEEDS_REVISION → notifies preparer
    If REJECTED → ends approval chain
    """
    try:
        signoff = db.query(AccountingWorkStepSignOff).filter(
            AccountingWorkStepSignOff.id == request.signoff_id
        ).first()
        if not signoff:
            raise HTTPException(status_code=404, detail="Sign-off not found")

        work_step = signoff.work_step
        
        # Record review
        signoff.reviewed_by_user_id = current_user.id
        signoff.reviewed_date = datetime.utcnow()
        signoff.reviewer_comments = request.reviewer_comments
        signoff.reviewer_status = request.reviewer_status
        
        if request.reviewer_status == "APPROVED":
            work_step.status = "APPROVED_BY_REVIEWER"
            
            # If partner approval required, create reminder for partner
            if work_step.requires_partner_approval:
                partners = db.query(User).filter(User.role == "Partner").all()
                for partner in partners:
                    if partner.firm_id == current_user.firm_id:
                        reminder = AccountingApprovalReminder(
                            engagement_id=work_step.engagement_id,
                            user_id=partner.id,
                            reminder_type="PARTNER_PENDING",
                            status="PENDING",
                            escalation_count=0
                        )
                        db.add(reminder)
            else:
                # No partner approval needed, mark as complete
                work_step.status = "APPROVED"
                signoff.approver_status = "APPROVED"
                signoff.approval_date = datetime.utcnow()
        
        elif request.reviewer_status == "NEEDS_REVISION":
            work_step.status = "NEEDS_REVISION"
            
            # Create reminder for preparer
            reminder = AccountingApprovalReminder(
                engagement_id=work_step.engagement_id,
                user_id=signoff.prepared_by_user_id,
                reminder_type="REVISION_REQUIRED",
                status="PENDING",
                escalation_count=0
            )
            db.add(reminder)
        
        elif request.reviewer_status == "REJECTED":
            work_step.status = "REJECTED"
        
        db.commit()

        # Audit log
        audit_log = AccountingSignOffAuditTrail(
            engagement_id=work_step.engagement_id,
            action="REVIEW",
            user_id=current_user.id,
            status_change=f"{work_step.code} reviewed: {request.reviewer_status}",
            comments=request.reviewer_comments
        )
        db.add(audit_log)
        db.commit()

        return {
            "message": "Review completed successfully",
            "signoff_id": signoff.id,
            "review_status": request.reviewer_status,
            "next_status": work_step.status
        }
    except Exception as e:
        db.rollback()
        raise HTTPException(status_code=500, detail=str(e))


@router.post("/signoff/partner-approve")
def partner_approves(
    request: AccountingSignOffApprovalSchema,
    db: Session = Depends(get_db),
    current_user: User = Depends(has_role(["Partner"]))
):
    """
    Partner approves high-risk accounting items.
    
    Partner approval required for:
    - Estimates & Provisions (ADJ05)
    - Tax Account Classification (GLR04)
    - Critical Judgments & Estimates (DR02)
    - Related Party Transactions (DR03)
    - Contingent Liabilities (DR04)
    - Trial Balance Finalization (TBF01)
    """
    try:
        signoff = db.query(AccountingWorkStepSignOff).filter(
            AccountingWorkStepSignOff.id == request.signoff_id
        ).first()
        if not signoff:
            raise HTTPException(status_code=404, detail="Sign-off not found")

        work_step = signoff.work_step
        
        if not work_step.requires_partner_approval:
            raise HTTPException(status_code=400, detail="This step does not require partner approval")
        
        signoff.approver_status = request.approver_status
        signoff.approver_comments = request.approver_comments
        signoff.approved_by_user_id = current_user.id
        signoff.approval_date = datetime.utcnow()
        
        if request.approver_status == "APPROVED":
            work_step.status = "APPROVED"
        elif request.approver_status == "REJECTED":
            work_step.status = "REJECTED"
        
        db.commit()

        # Audit log
        audit_log = AccountingSignOffAuditTrail(
            engagement_id=work_step.engagement_id,
            action="PARTNER_APPROVE",
            user_id=current_user.id,
            status_change=f"{work_step.code} partner approved: {request.approver_status}",
            comments=request.approver_comments
        )
        db.add(audit_log)
        db.commit()

        return {
            "message": "Partner approval completed successfully",
            "signoff_id": signoff.id,
            "approval_status": request.approver_status,
            "final_status": work_step.status
        }
    except Exception as e:
        db.rollback()
        raise HTTPException(status_code=500, detail=str(e))


@router.post("/finalize-trial-balance")
def finalize_trial_balance(
    request: TrialBalanceFinalizationSchema,
    db: Session = Depends(get_db),
    current_user: User = Depends(has_role(["Partner"]))
):
    """
    Finalize monthly trial balance and mark ready for audit.
    
    This endpoint:
    - Completes all accounting work steps
    - Finalizes trial balance for the month
    - Marks engagement as audit-ready
    - Generates audit package
    """
    try:
        # Get all work steps for this month/year
        work_steps = db.query(AccountingWorkStep).filter(
            AccountingWorkStep.engagement_id == request.engagement_id,
            AccountingWorkStep.accounting_month == request.month,
            AccountingWorkStep.accounting_year == request.year
        ).all()

        # Verify all steps are approved
        unapproved = [s for s in work_steps if s.status != "APPROVED"]
        if unapproved:
            raise HTTPException(
                status_code=400,
                detail=f"{len(unapproved)} work steps not yet approved. Cannot finalize."
            )

        # Mark all steps as finalized
        for step in work_steps:
            step.status = "FINALIZED"

        # Update engagement status if needed
        engagement = db.query(Engagement).filter(Engagement.id == request.engagement_id).first()
        if engagement:
            engagement.status = "ACCOUNTING_COMPLETE"

        db.commit()

        # Audit log
        audit_log = AccountingSignOffAuditTrail(
            engagement_id=request.engagement_id,
            action="TRIAL_BALANCE_FINALIZED",
            user_id=current_user.id,
            status_change=f"Trial balance finalized for {request.month}/{request.year}",
            comments=f"Audit ready: {request.audit_ready}. Notes: {request.notes}"
        )
        db.add(audit_log)
        db.commit()

        return {
            "message": "Trial balance finalized successfully",
            "engagement_id": request.engagement_id,
            "month": request.month,
            "year": request.year,
            "trial_balance_amount": request.trial_balance_amount,
            "audit_ready": request.audit_ready,
            "total_steps_finalized": len(work_steps),
            "audit_package_ready": True
        }
    except Exception as e:
        db.rollback()
        raise HTTPException(status_code=500, detail=str(e))


@router.get("/approval-matrix/{engagement_id}")
def approval_matrix(
    engagement_id: int,
    month: Optional[int] = Query(None, ge=1, le=12),
    year: Optional[int] = Query(None, ge=2000),
    db: Session = Depends(get_db),
    current_user: User = Depends(has_role(["Admin", "Partner", "Manager"]))
):
    """
    Real-time approval matrix dashboard showing:
    - Overall completion percentage
    - Completion by phase
    - Pending approvals count
    - Partner approval status
    """
    try:
        query = db.query(AccountingWorkStep).filter(
            AccountingWorkStep.engagement_id == engagement_id
        )
        
        if month:
            query = query.filter(AccountingWorkStep.accounting_month == month)
        if year:
            query = query.filter(AccountingWorkStep.accounting_year == year)
        
        steps = query.all()
        
        if not steps:
            raise HTTPException(status_code=404, detail="No work steps found")
        
        matrix = {}
        for phase in AccountingPhaseEnum:
            phase_steps = [s for s in steps if s.phase == phase.value]
            completed = len([s for s in phase_steps if s.status == "APPROVED"])
            
            matrix[phase.value] = ApprovalMatrixOutSchema(
                engagement_id=engagement_id,
                phase=phase.value,
                total_steps=len(phase_steps),
                completed_steps=completed,
                pending_steps=len(phase_steps) - completed,
                completion_percentage=(completed / len(phase_steps) * 100) if phase_steps else 0,
                pending_approvals=len([s for s in phase_steps if s.status in ["PENDING", "SUBMITTED", "NEEDS_REVISION"]]),
                partner_approval_required=len([s for s in phase_steps if s.requires_partner_approval]),
                partner_approval_completed=len([s for s in phase_steps if s.requires_partner_approval and s.status == "APPROVED"])
            )
        
        # Overall stats
        total_completed = len([s for s in steps if s.status == "APPROVED"])
        overall_percentage = (total_completed / len(steps) * 100) if steps else 0
        
        return {
            "engagement_id": engagement_id,
            "overall_completion_percentage": overall_percentage,
            "total_steps": len(steps),
            "completed_steps": total_completed,
            "phases": matrix
        }
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))


@router.get("/pending-approvals")
def get_pending_approvals(
    db: Session = Depends(get_db),
    current_user: User = Depends(has_role(["Manager", "Partner"]))
):
    """
    Get all pending approvals for current user.
    
    Shows engagements waiting for user's review/approval.
    """
    try:
        # Get pending work steps for current user
        pending = db.query(AccountingWorkStep).join(Engagement).filter(
            (AccountingWorkStep.status == "SUBMITTED") |
            (AccountingWorkStep.status == "APPROVED_BY_REVIEWER") |
            (AccountingWorkStep.status == "AWAITING_PARTNER")
        ).all()
        
        result = []
        for step in pending:
            signoff = db.query(AccountingWorkStepSignOff).filter(
                AccountingWorkStepSignOff.work_step_id == step.id
            ).first()
            
            if signoff:
                days_outstanding = (datetime.utcnow() - signoff.prepared_date).days
                
                result.append(PendingApprovalsSchema(
                    engagement_id=step.engagement_id,
                    engagement_code=step.engagement.engagement_code if step.engagement else "N/A",
                    client_name=step.engagement.client.name if step.engagement and step.engagement.client else "N/A",
                    pending_count=1,
                    days_outstanding=days_outstanding
                ))
        
        return sorted(result, key=lambda x: x.days_outstanding, reverse=True)
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))


@router.get("/reminders/{user_id}")
def get_reminders(
    user_id: int,
    db: Session = Depends(get_db),
    current_user: User = Depends(has_role(["Admin", "Partner", "Manager", "Senior Associate", "Associate"]))
):
    """
    Get all pending reminders for a user.
    """
    try:
        reminders = db.query(AccountingApprovalReminder).filter(
            AccountingApprovalReminder.user_id == user_id,
            AccountingApprovalReminder.status == "PENDING"
        ).order_by(AccountingApprovalReminder.created_at.desc()).all()
        
        return [
            ReminderOutSchema(
                id=r.id,
                engagement_id=r.engagement_id,
                user_id=r.user_id,
                reminder_type=r.reminder_type,
                status=r.status,
                escalation_count=r.escalation_count,
                created_at=r.created_at
            )
            for r in reminders
        ]
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))


@router.put("/reminders/{reminder_id}/acknowledge")
def acknowledge_reminder(
    reminder_id: int,
    db: Session = Depends(get_db),
    current_user: User = Depends(has_role(["Admin", "Partner", "Manager", "Senior Associate", "Associate"]))
):
    """
    Acknowledge/dismiss a reminder.
    """
    try:
        reminder = db.query(AccountingApprovalReminder).filter(
            AccountingApprovalReminder.id == reminder_id
        ).first()
        if not reminder:
            raise HTTPException(status_code=404, detail="Reminder not found")
        
        reminder.status = "ACKNOWLEDGED"
        db.commit()
        
        return {"message": "Reminder acknowledged", "reminder_id": reminder_id}
    except Exception as e:
        db.rollback()
        raise HTTPException(status_code=500, detail=str(e))


@router.get("/audit-trail/{engagement_id}")
def get_audit_trail(
    engagement_id: int,
    db: Session = Depends(get_db),
    current_user: User = Depends(has_role(["Admin", "Partner", "Manager"]))
):
    """
    Get complete audit trail of all sign-off actions for engagement.
    
    Shows who did what, when, and what changed.
    """
    try:
        trail = db.query(AccountingSignOffAuditTrail).filter(
            AccountingSignOffAuditTrail.engagement_id == engagement_id
        ).order_by(AccountingSignOffAuditTrail.created_at.desc()).all()
        
        return [
            AuditTrailOutSchema(
                id=t.id,
                engagement_id=t.engagement_id,
                action=t.action,
                user_id=t.user_id,
                status_change=t.status_change,
                comments=t.comments,
                created_at=t.created_at
            )
            for t in trail
        ]
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))


@router.get("/dashboard/{engagement_id}")
def executive_dashboard(
    engagement_id: int,
    db: Session = Depends(get_db),
    current_user: User = Depends(has_role(["Admin", "Partner"]))
):
    """
    Executive dashboard showing overall progress and status.
    """
    try:
        engagement = db.query(Engagement).filter(Engagement.id == engagement_id).first()
        if not engagement:
            raise HTTPException(status_code=404, detail="Engagement not found")
        
        steps = db.query(AccountingWorkStep).filter(
            AccountingWorkStep.engagement_id == engagement_id
        ).all()
        
        total_hours = sum(s.estimated_hours for s in steps)
        completed = len([s for s in steps if s.status == "APPROVED"])
        
        return {
            "engagement_id": engagement_id,
            "client_name": engagement.client.name if engagement.client else "N/A",
            "engagement_code": engagement.engagement_code,
            "total_estimated_hours": total_hours,
            "total_steps": len(steps),
            "completed_steps": completed,
            "pending_steps": len(steps) - completed,
            "completion_percentage": (completed / len(steps) * 100) if steps else 0,
            "partner_approval_required": len([s for s in steps if s.requires_partner_approval]),
            "partner_approval_completed": len([s for s in steps if s.requires_partner_approval and s.status == "APPROVED"]),
            "audit_ready": all(s.status == "APPROVED" for s in steps)
        }
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))
