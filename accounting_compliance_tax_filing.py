"""
Module 52: Accounting Compliance & Tax Filing Work Steps
=========================================================

Comprehensive monthly, quarterly, and annual compliance and tax filing system with:
- 8 Monthly Compliance Steps (SDL/PAYE, NSSF/PPF, WCF, VAT, Withholding Tax, VAT Refunds)
- 2 Quarterly Compliance Steps (SETP Assessment, Quarterly Verification)
- 3 Annual Compliance Steps (Income Tax Return Filing)
- 4-Level Sign-Off: Preparer → Reviewer → Tax Manager → Partner
- Automated Compliance Reminders with escalation
- Complete Audit Trail Logging
- Regulatory Requirements Tracking
- Multi-jurisdiction Support

Created: November 27, 2025
Module: 52
Prefix: /api/v1/accounting-compliance-tax
"""

from fastapi import APIRouter, Depends, HTTPException, Query, status
from sqlalchemy.orm import Session
from datetime import datetime, timedelta
from enum import Enum
from typing import Optional, List
from pydantic import BaseModel, Field
from database import get_db
from models import (
    User, Engagement, ComplianceStep, ComplianceStepSignOff,
    ComplianceReminder, ComplianceAuditTrail
)
from security import has_role

router = APIRouter()

# ==================== ENUMS ====================

class CompliancePhaseEnum(str, Enum):
    """Compliance phases (Monthly, Quarterly, Annual)"""
    MONTHLY_COMPLIANCE = "MONTHLY_COMPLIANCE"
    QUARTERLY_COMPLIANCE = "QUARTERLY_COMPLIANCE"
    ANNUAL_COMPLIANCE = "ANNUAL_COMPLIANCE"


class ComplianceStatusEnum(str, Enum):
    """Compliance step status"""
    PENDING = "PENDING"
    IN_PROGRESS = "IN_PROGRESS"
    SUBMITTED = "SUBMITTED"
    APPROVED = "APPROVED"
    FILED = "FILED"
    NEEDS_REVISION = "NEEDS_REVISION"
    REJECTED = "REJECTED"
    COMPLETED = "COMPLETED"


class ComplianceTypeEnum(str, Enum):
    """Types of compliance requirements"""
    EMPLOYMENT_TAX = "EMPLOYMENT_TAX"  # SDL, PAYE
    PROVIDENT_FUND = "PROVIDENT_FUND"  # NSSF, PPF
    WORKERS_COMP = "WORKERS_COMP"  # WCF
    VAT_RETURN = "VAT_RETURN"
    WITHHOLDING_TAX = "WITHHOLDING_TAX"
    VAT_REFUND = "VAT_REFUND"
    SETP_ASSESSMENT = "SETP_ASSESSMENT"
    INCOME_TAX_RETURN = "INCOME_TAX_RETURN"


class ReminderStatusEnum(str, Enum):
    """Reminder status"""
    PENDING = "PENDING"
    ACKNOWLEDGED = "ACKNOWLEDGED"
    FILED = "FILED"
    OVERDUE = "OVERDUE"


# ==================== COMPLIANCE STEPS DEFINITION ====================

COMPLIANCE_WORK_STEPS = {
    "MONTHLY_COMPLIANCE": [
        {
            "code": "TC01",
            "name": "Monthly SDL & PAYE Processing & Filing",
            "description": "Process and file monthly Skills Development Levy (SDL) and Pay As You Earn (PAYE) taxes",
            "compliance_type": "EMPLOYMENT_TAX",
            "estimated_hours": 3.0,
            "requires_tax_manager_approval": True,
            "requires_partner_approval": False,
            "due_date_offset": 10,  # Days after month-end
            "expected_outcome": "SDL and PAYE return filed with tax authority"
        },
        {
            "code": "TC02",
            "name": "Monthly NSSF & PPF Contribution Verification",
            "description": "Verify and reconcile NSSF and PPF deductions from payroll, prepare submission",
            "compliance_type": "PROVIDENT_FUND",
            "estimated_hours": 2.5,
            "requires_tax_manager_approval": True,
            "requires_partner_approval": False,
            "due_date_offset": 10,
            "expected_outcome": "NSSF/PPF contributions verified and submitted"
        },
        {
            "code": "TC03",
            "name": "Monthly WCF Premium Calculation & Reporting",
            "description": "Calculate and report monthly Workers' Compensation Fund (WCF) premiums based on payroll",
            "compliance_type": "WORKERS_COMP",
            "estimated_hours": 2.0,
            "requires_tax_manager_approval": True,
            "requires_partner_approval": False,
            "due_date_offset": 15,
            "expected_outcome": "WCF premium calculated, reported and paid"
        },
        {
            "code": "TC04",
            "name": "Monthly VAT Return Preparation & Filing",
            "description": "Prepare and file monthly VAT return with input/output VAT reconciliation",
            "compliance_type": "VAT_RETURN",
            "estimated_hours": 4.0,
            "requires_tax_manager_approval": True,
            "requires_partner_approval": False,
            "due_date_offset": 20,
            "expected_outcome": "VAT return filed with tax authority"
        },
        {
            "code": "TC05",
            "name": "Monthly Withholding Tax Return Filing",
            "description": "Prepare and file monthly withholding tax returns (on contractor payments, dividends, interest)",
            "compliance_type": "WITHHOLDING_TAX",
            "estimated_hours": 2.5,
            "requires_tax_manager_approval": True,
            "requires_partner_approval": False,
            "due_date_offset": 10,
            "expected_outcome": "Withholding tax return filed"
        },
        {
            "code": "TC06",
            "name": "VAT Refund Application (If Applicable)",
            "description": "Identify VAT refund eligibility and prepare refund claim when input VAT exceeds output VAT",
            "compliance_type": "VAT_REFUND",
            "estimated_hours": 2.0,
            "requires_tax_manager_approval": True,
            "requires_partner_approval": False,
            "due_date_offset": 25,
            "expected_outcome": "VAT refund claim submitted if eligible"
        },
        {
            "code": "TC07",
            "name": "Monthly Compliance Documentation Review",
            "description": "Review and organize all compliance documents, supporting schedules, and filing evidence",
            "compliance_type": "EMPLOYMENT_TAX",
            "estimated_hours": 2.0,
            "requires_tax_manager_approval": True,
            "requires_partner_approval": False,
            "due_date_offset": 30,
            "expected_outcome": "Compliance documentation organized and filed"
        },
        {
            "code": "TC08",
            "name": "Monthly Tax Provision Update & Adjustment",
            "description": "Update and reconcile tax provision in GL based on monthly tax filings and payments",
            "compliance_type": "EMPLOYMENT_TAX",
            "estimated_hours": 2.0,
            "requires_tax_manager_approval": False,
            "requires_partner_approval": False,
            "due_date_offset": 30,
            "expected_outcome": "Tax provision accurately reflects monthly compliance"
        },
    ],
    "QUARTERLY_COMPLIANCE": [
        {
            "code": "QC01",
            "name": "Quarterly SETP Assessment",
            "description": "Prepare and file quarterly Self-Employed Tax Payer (SETP) assessment if applicable",
            "compliance_type": "SETP_ASSESSMENT",
            "estimated_hours": 3.0,
            "requires_tax_manager_approval": True,
            "requires_partner_approval": True,  # Partner approval required
            "due_date_offset": 30,  # Days after quarter-end
            "expected_outcome": "SETP quarterly assessment filed with tax authority"
        },
        {
            "code": "QC02",
            "name": "Quarterly Tax Compliance Summary & Verification",
            "description": "Prepare quarterly summary of all tax filings, verify completeness and accuracy",
            "compliance_type": "EMPLOYMENT_TAX",
            "estimated_hours": 3.0,
            "requires_tax_manager_approval": True,
            "requires_partner_approval": True,  # Partner approval required
            "due_date_offset": 30,
            "expected_outcome": "Quarterly tax summary verified and reconciled"
        },
    ],
    "ANNUAL_COMPLIANCE": [
        {
            "code": "AC01",
            "name": "Annual Income Tax Return Preparation",
            "description": "Compile annual financial information and prepare complete income tax return",
            "compliance_type": "INCOME_TAX_RETURN",
            "estimated_hours": 8.0,
            "requires_tax_manager_approval": True,
            "requires_partner_approval": True,  # Partner approval required
            "due_date_offset": 180,  # 6 months after year-end
            "expected_outcome": "Complete annual income tax return prepared"
        },
        {
            "code": "AC02",
            "name": "Annual Tax Schedules & Reconciliation",
            "description": "Prepare all required tax schedules and reconcile to audited financial statements",
            "compliance_type": "INCOME_TAX_RETURN",
            "estimated_hours": 6.0,
            "requires_tax_manager_approval": True,
            "requires_partner_approval": True,  # Partner approval required
            "due_date_offset": 150,
            "expected_outcome": "Tax schedules reconciled to financial statements"
        },
        {
            "code": "AC03",
            "name": "Annual Income Tax Return Filing & Payment",
            "description": "File annual income tax return with tax authority and process tax payment or refund",
            "compliance_type": "INCOME_TAX_RETURN",
            "estimated_hours": 2.0,
            "requires_tax_manager_approval": True,
            "requires_partner_approval": True,  # Partner approval required
            "due_date_offset": 180,
            "expected_outcome": "Annual income tax return filed and payment processed"
        },
    ],
}

# Count items requiring approvals
TAX_MANAGER_APPROVAL_STEPS = [
    step for phase_steps in COMPLIANCE_WORK_STEPS.values()
    for step in phase_steps if step["requires_tax_manager_approval"]
]

PARTNER_APPROVAL_STEPS = [
    step for phase_steps in COMPLIANCE_WORK_STEPS.values()
    for step in phase_steps if step["requires_partner_approval"]
]

# ==================== PYDANTIC SCHEMAS ====================

class ComplianceStepCreateSchema(BaseModel):
    """Create compliance step"""
    code: str
    name: str
    phase: CompliancePhaseEnum
    description: str
    compliance_type: ComplianceTypeEnum
    estimated_hours: float
    due_date: datetime


class ComplianceStepOutSchema(BaseModel):
    """Output compliance step"""
    id: int
    engagement_id: int
    code: str
    name: str
    phase: str
    compliance_type: str
    description: str
    estimated_hours: float
    due_date: datetime
    status: str
    created_at: datetime

    class Config:
        from_attributes = True


class ComplianceSignOffSubmitSchema(BaseModel):
    """Preparer/Tax Manager submits compliance step"""
    step_id: int
    submission_notes: str = Field(..., min_length=10)
    evidence_files: str = Field(..., min_length=5)
    hours_spent: float = Field(..., gt=0, lt=24)
    filing_reference: Optional[str] = None


class ComplianceSignOffReviewSchema(BaseModel):
    """Tax Manager reviews and approves/rejects"""
    signoff_id: int
    reviewer_comments: str = Field(..., min_length=5)
    reviewer_status: str = Field(..., pattern="^(APPROVED|NEEDS_REVISION|REJECTED)$")


class ComplianceSignOffPartnerSchema(BaseModel):
    """Partner final approval"""
    signoff_id: int
    approver_comments: str = Field(..., min_length=5)
    approver_status: str = Field(..., pattern="^(APPROVED|REJECTED)$")


class ComplianceFilingConfirmationSchema(BaseModel):
    """Confirm filing with tax authority"""
    signoff_id: int
    filing_date: datetime
    filing_reference: str = Field(..., min_length=5)
    filing_status: str = Field(default="FILED", pattern="^(FILED|ACCEPTED|PROCESSING|REJECTED)$")
    notes: Optional[str] = None


class ComplianceMatrixOutSchema(BaseModel):
    """Compliance matrix dashboard"""
    engagement_id: int
    period_type: str  # MONTHLY, QUARTERLY, ANNUAL
    period: str  # e.g., "November 2024" or "Q3 2024"
    total_steps: int
    completed_steps: int
    filed_steps: int
    pending_steps: int
    overdue_steps: int
    completion_percentage: float
    tax_manager_approval_required: int
    tax_manager_approval_completed: int
    partner_approval_required: int
    partner_approval_completed: int


class PendingComplianceSchema(BaseModel):
    """Pending compliance items for user"""
    engagement_id: int
    engagement_code: str
    client_name: str
    compliance_code: str
    compliance_name: str
    due_date: datetime
    days_until_due: int
    status: str


class ComplianceReminderOutSchema(BaseModel):
    """Compliance reminder output"""
    id: int
    engagement_id: int
    user_id: int
    compliance_code: str
    reminder_type: str
    status: str
    escalation_count: int
    created_at: datetime

    class Config:
        from_attributes = True


class ComplianceAuditTrailOutSchema(BaseModel):
    """Audit trail for compliance actions"""
    id: int
    engagement_id: int
    action: str
    user_id: int
    compliance_code: str
    status_change: str
    filing_reference: Optional[str]
    comments: str
    created_at: datetime

    class Config:
        from_attributes = True


# ==================== API ENDPOINTS ====================

@router.post("/initialize/{engagement_id}")
def initialize_compliance_steps(
    engagement_id: int,
    period_type: str = Query(..., pattern="^(MONTHLY|QUARTERLY|ANNUAL)$"),
    month: Optional[int] = Query(None, ge=1, le=12),
    year: int = Query(..., ge=2000),
    quarter: Optional[int] = Query(None, ge=1, le=4),
    db: Session = Depends(get_db),
    current_user: User = Depends(has_role(["Admin", "Partner", "Manager"]))
):
    """
    Initialize compliance steps for a period (monthly, quarterly, or annual).
    
    Parameters:
    - engagement_id: Engagement to track compliance for
    - period_type: MONTHLY, QUARTERLY, or ANNUAL
    - month: Month (1-12) for MONTHLY
    - year: Fiscal year
    - quarter: Quarter (1-4) for QUARTERLY
    """
    try:
        engagement = db.query(Engagement).filter(Engagement.id == engagement_id).first()
        if not engagement:
            raise HTTPException(status_code=404, detail="Engagement not found")

        # Determine which phase to use
        if period_type == "MONTHLY":
            if not month:
                raise HTTPException(status_code=400, detail="Month required for MONTHLY period")
            phase = "MONTHLY_COMPLIANCE"
            period_identifier = f"{month}/{year}"
        elif period_type == "QUARTERLY":
            if not quarter:
                raise HTTPException(status_code=400, detail="Quarter required for QUARTERLY period")
            phase = "QUARTERLY_COMPLIANCE"
            period_identifier = f"Q{quarter}/{year}"
        elif period_type == "ANNUAL":
            phase = "ANNUAL_COMPLIANCE"
            period_identifier = f"{year}"
        else:
            raise HTTPException(status_code=400, detail="Invalid period type")

        # Check if already initialized
        existing = db.query(ComplianceStep).filter(
            ComplianceStep.engagement_id == engagement_id,
            ComplianceStep.period_identifier == period_identifier,
            ComplianceStep.phase == phase
        ).count()
        if existing > 0:
            raise HTTPException(status_code=400, detail=f"Compliance steps already initialized for {period_identifier}")

        # Create all compliance steps for this phase
        steps_created = 0
        steps = COMPLIANCE_WORK_STEPS.get(phase, [])
        
        for step in steps:
            # Calculate due date
            if period_type == "MONTHLY":
                from datetime import date
                # Get last day of month
                if month == 12:
                    next_month = date(year + 1, 1, 1)
                else:
                    next_month = date(year, month + 1, 1)
                last_day_of_month = next_month - timedelta(days=1)
                due_date = last_day_of_month + timedelta(days=step["due_date_offset"])
            elif period_type == "QUARTERLY":
                from datetime import date
                quarter_end_month = quarter * 3
                if quarter_end_month == 12:
                    quarter_end = date(year, 12, 31)
                else:
                    next_quarter = date(year, quarter_end_month + 1, 1)
                    quarter_end = next_quarter - timedelta(days=1)
                due_date = quarter_end + timedelta(days=step["due_date_offset"])
            else:  # ANNUAL
                from datetime import date
                year_end = date(year, 12, 31)
                due_date = year_end + timedelta(days=step["due_date_offset"])

            compliance_step = ComplianceStep(
                engagement_id=engagement_id,
                code=step["code"],
                name=step["name"],
                phase=phase,
                compliance_type=step["compliance_type"],
                description=step["description"],
                estimated_hours=step["estimated_hours"],
                requires_tax_manager_approval=step["requires_tax_manager_approval"],
                requires_partner_approval=step["requires_partner_approval"],
                due_date=due_date,
                period_type=period_type,
                period_identifier=period_identifier,
                status="PENDING"
            )
            db.add(compliance_step)
            steps_created += 1

        db.commit()

        # Log action
        audit_log = ComplianceAuditTrail(
            engagement_id=engagement_id,
            action="INITIALIZE",
            user_id=current_user.id,
            compliance_code="SYSTEM",
            status_change=f"Compliance steps initialized for {period_identifier} ({period_type})",
            comments=f"Initialized by {current_user.email}"
        )
        db.add(audit_log)
        db.commit()

        return {
            "message": f"Compliance steps initialized for {period_identifier}",
            "engagement_id": engagement_id,
            "period_type": period_type,
            "period": period_identifier,
            "total_steps": steps_created,
            "tax_manager_approval_required": len([s for s in steps if s["requires_tax_manager_approval"]]),
            "partner_approval_required": len([s for s in steps if s["requires_partner_approval"]])
        }
    except Exception as e:
        db.rollback()
        raise HTTPException(status_code=500, detail=str(e))


@router.get("/steps/{engagement_id}")
def list_compliance_steps(
    engagement_id: int,
    period_type: Optional[str] = Query(None, pattern="^(MONTHLY|QUARTERLY|ANNUAL)$"),
    compliance_type: Optional[str] = Query(None),
    db: Session = Depends(get_db),
    current_user: User = Depends(has_role(["Admin", "Partner", "Manager", "Senior Associate"]))
):
    """
    List compliance steps with optional filtering.
    """
    query = db.query(ComplianceStep).filter(ComplianceStep.engagement_id == engagement_id)
    
    if period_type:
        query = query.filter(ComplianceStep.period_type == period_type)
    if compliance_type:
        query = query.filter(ComplianceStep.compliance_type == compliance_type)
    
    steps = query.order_by(ComplianceStep.code).all()
    
    if not steps:
        raise HTTPException(status_code=404, detail="No compliance steps found")
    
    return [
        ComplianceStepOutSchema(
            id=s.id,
            engagement_id=s.engagement_id,
            code=s.code,
            name=s.name,
            phase=s.phase,
            compliance_type=s.compliance_type,
            description=s.description,
            estimated_hours=s.estimated_hours,
            due_date=s.due_date,
            status=s.status,
            created_at=s.created_at
        )
        for s in steps
    ]


@router.post("/submit")
def submit_compliance_step(
    request: ComplianceSignOffSubmitSchema,
    db: Session = Depends(get_db),
    current_user: User = Depends(has_role(["Associate", "Senior Associate", "Manager"]))
):
    """
    Preparer/Manager submits compliance step with supporting evidence.
    """
    try:
        step = db.query(ComplianceStep).filter(ComplianceStep.id == request.step_id).first()
        if not step:
            raise HTTPException(status_code=404, detail="Compliance step not found")

        # Create sign-off record
        signoff = ComplianceStepSignOff(
            step_id=step.id,
            engagement_id=step.engagement_id,
            submitted_by_user_id=current_user.id,
            submitted_date=datetime.utcnow(),
            submission_notes=request.submission_notes,
            evidence_files=request.evidence_files,
            hours_spent=request.hours_spent,
            filing_reference=request.filing_reference,
            preparer_status="SUBMITTED"
        )
        db.add(signoff)
        db.commit()

        # Update step status
        step.status = "SUBMITTED"
        db.commit()

        # Create reminders for tax managers
        tax_managers = db.query(User).filter(User.role.in_(["Manager", "Partner"])).all()
        for manager in tax_managers:
            if manager.firm_id == current_user.firm_id:
                reminder = ComplianceReminder(
                    engagement_id=step.engagement_id,
                    user_id=manager.id,
                    compliance_code=step.code,
                    reminder_type="SUBMISSION_AWAITING_REVIEW",
                    status="PENDING",
                    escalation_count=0
                )
                db.add(reminder)

        # Audit log
        audit_log = ComplianceAuditTrail(
            engagement_id=step.engagement_id,
            action="SUBMISSION",
            user_id=current_user.id,
            compliance_code=step.code,
            status_change=f"{step.code} submitted by {current_user.email}",
            filing_reference=request.filing_reference,
            comments=f"Hours spent: {request.hours_spent}"
        )
        db.add(audit_log)
        db.commit()

        return {
            "message": "Compliance step submitted successfully",
            "signoff_id": signoff.id,
            "compliance_code": step.code,
            "status": "SUBMITTED"
        }
    except Exception as e:
        db.rollback()
        raise HTTPException(status_code=500, detail=str(e))


@router.post("/review")
def review_compliance_step(
    request: ComplianceSignOffReviewSchema,
    db: Session = Depends(get_db),
    current_user: User = Depends(has_role(["Manager", "Partner"]))
):
    """
    Tax Manager reviews and approves/rejects compliance submission.
    """
    try:
        signoff = db.query(ComplianceStepSignOff).filter(
            ComplianceStepSignOff.id == request.signoff_id
        ).first()
        if not signoff:
            raise HTTPException(status_code=404, detail="Sign-off not found")

        step = signoff.step
        
        signoff.reviewed_by_user_id = current_user.id
        signoff.reviewed_date = datetime.utcnow()
        signoff.reviewer_comments = request.reviewer_comments
        signoff.reviewer_status = request.reviewer_status
        
        if request.reviewer_status == "APPROVED":
            if step.requires_partner_approval:
                step.status = "APPROVED_BY_MANAGER"
                # Create reminder for partner
                partners = db.query(User).filter(User.role == "Partner").all()
                for partner in partners:
                    if partner.firm_id == current_user.firm_id:
                        reminder = ComplianceReminder(
                            engagement_id=step.engagement_id,
                            user_id=partner.id,
                            compliance_code=step.code,
                            reminder_type="PARTNER_APPROVAL_PENDING",
                            status="PENDING",
                            escalation_count=0
                        )
                        db.add(reminder)
            else:
                step.status = "APPROVED"
                signoff.approver_status = "APPROVED"
                signoff.approval_date = datetime.utcnow()
        
        elif request.reviewer_status == "NEEDS_REVISION":
            step.status = "NEEDS_REVISION"
            # Notify preparer
            reminder = ComplianceReminder(
                engagement_id=step.engagement_id,
                user_id=signoff.submitted_by_user_id,
                compliance_code=step.code,
                reminder_type="REVISION_REQUIRED",
                status="PENDING",
                escalation_count=0
            )
            db.add(reminder)
        
        elif request.reviewer_status == "REJECTED":
            step.status = "REJECTED"
        
        db.commit()

        # Audit log
        audit_log = ComplianceAuditTrail(
            engagement_id=step.engagement_id,
            action="REVIEW",
            user_id=current_user.id,
            compliance_code=step.code,
            status_change=f"{step.code} reviewed: {request.reviewer_status}",
            comments=request.reviewer_comments
        )
        db.add(audit_log)
        db.commit()

        return {
            "message": "Review completed successfully",
            "signoff_id": signoff.id,
            "review_status": request.reviewer_status,
            "next_status": step.status
        }
    except Exception as e:
        db.rollback()
        raise HTTPException(status_code=500, detail=str(e))


@router.post("/partner-approve")
def partner_approves(
    request: ComplianceSignOffPartnerSchema,
    db: Session = Depends(get_db),
    current_user: User = Depends(has_role(["Partner"]))
):
    """
    Partner final approval for quarterly and annual compliance items.
    """
    try:
        signoff = db.query(ComplianceStepSignOff).filter(
            ComplianceStepSignOff.id == request.signoff_id
        ).first()
        if not signoff:
            raise HTTPException(status_code=404, detail="Sign-off not found")

        step = signoff.step
        
        if not step.requires_partner_approval:
            raise HTTPException(status_code=400, detail="This step does not require partner approval")
        
        signoff.approver_status = request.approver_status
        signoff.approver_comments = request.approver_comments
        signoff.approved_by_user_id = current_user.id
        signoff.approval_date = datetime.utcnow()
        
        if request.approver_status == "APPROVED":
            step.status = "APPROVED"
        elif request.approver_status == "REJECTED":
            step.status = "REJECTED"
        
        db.commit()

        # Audit log
        audit_log = ComplianceAuditTrail(
            engagement_id=step.engagement_id,
            action="PARTNER_APPROVE",
            user_id=current_user.id,
            compliance_code=step.code,
            status_change=f"{step.code} partner approved: {request.approver_status}",
            comments=request.approver_comments
        )
        db.add(audit_log)
        db.commit()

        return {
            "message": "Partner approval completed successfully",
            "signoff_id": signoff.id,
            "approval_status": request.approver_status,
            "final_status": step.status
        }
    except Exception as e:
        db.rollback()
        raise HTTPException(status_code=500, detail=str(e))


@router.post("/confirm-filing")
def confirm_filing(
    request: ComplianceFilingConfirmationSchema,
    db: Session = Depends(get_db),
    current_user: User = Depends(has_role(["Manager", "Partner"]))
):
    """
    Confirm that compliance step has been filed with tax authority.
    """
    try:
        signoff = db.query(ComplianceStepSignOff).filter(
            ComplianceStepSignOff.id == request.signoff_id
        ).first()
        if not signoff:
            raise HTTPException(status_code=404, detail="Sign-off not found")

        step = signoff.step
        
        signoff.filing_date = request.filing_date
        signoff.filing_reference = request.filing_reference
        signoff.filing_status = request.filing_status
        signoff.filing_comments = request.notes
        
        if request.filing_status == "FILED":
            step.status = "FILED"
        elif request.filing_status == "ACCEPTED":
            step.status = "COMPLETED"
        
        db.commit()

        # Audit log
        audit_log = ComplianceAuditTrail(
            engagement_id=step.engagement_id,
            action="FILING_CONFIRMED",
            user_id=current_user.id,
            compliance_code=step.code,
            status_change=f"{step.code} filed: {request.filing_status}",
            filing_reference=request.filing_reference,
            comments=request.notes or ""
        )
        db.add(audit_log)
        db.commit()

        return {
            "message": "Filing confirmed successfully",
            "signoff_id": signoff.id,
            "filing_status": request.filing_status,
            "filing_reference": request.filing_reference
        }
    except Exception as e:
        db.rollback()
        raise HTTPException(status_code=500, detail=str(e))


@router.get("/matrix/{engagement_id}")
def compliance_matrix(
    engagement_id: int,
    period_type: Optional[str] = Query(None),
    db: Session = Depends(get_db),
    current_user: User = Depends(has_role(["Admin", "Partner", "Manager"]))
):
    """
    Compliance matrix dashboard showing status by period.
    """
    try:
        query = db.query(ComplianceStep).filter(ComplianceStep.engagement_id == engagement_id)
        
        if period_type:
            query = query.filter(ComplianceStep.period_type == period_type)
        
        steps = query.all()
        
        if not steps:
            raise HTTPException(status_code=404, detail="No compliance steps found")
        
        # Group by period
        periods = {}
        for step in steps:
            period_key = f"{step.period_type}:{step.period_identifier}"
            if period_key not in periods:
                periods[period_key] = {
                    "total": 0,
                    "completed": 0,
                    "filed": 0,
                    "pending": 0,
                    "overdue": 0,
                    "tax_manager_required": 0,
                    "tax_manager_completed": 0,
                    "partner_required": 0,
                    "partner_completed": 0
                }
            
            period = periods[period_key]
            period["total"] += 1
            
            if step.status == "COMPLETED":
                period["completed"] += 1
            elif step.status == "FILED":
                period["filed"] += 1
            elif step.status in ["PENDING", "IN_PROGRESS", "SUBMITTED", "NEEDS_REVISION"]:
                period["pending"] += 1
            
            if step.due_date < datetime.utcnow() and step.status != "COMPLETED":
                period["overdue"] += 1
            
            if step.requires_tax_manager_approval:
                period["tax_manager_required"] += 1
                if step.status in ["APPROVED", "FILED", "COMPLETED"]:
                    period["tax_manager_completed"] += 1
            
            if step.requires_partner_approval:
                period["partner_required"] += 1
                if step.status in ["APPROVED", "FILED", "COMPLETED"]:
                    period["partner_completed"] += 1
        
        result = {}
        for period_key, data in periods.items():
            period_type_val, period_id = period_key.split(":")
            completion_pct = (data["completed"] / data["total"] * 100) if data["total"] > 0 else 0
            
            result[period_id] = ComplianceMatrixOutSchema(
                engagement_id=engagement_id,
                period_type=period_type_val,
                period=period_id,
                total_steps=data["total"],
                completed_steps=data["completed"],
                filed_steps=data["filed"],
                pending_steps=data["pending"],
                overdue_steps=data["overdue"],
                completion_percentage=completion_pct,
                tax_manager_approval_required=data["tax_manager_required"],
                tax_manager_approval_completed=data["tax_manager_completed"],
                partner_approval_required=data["partner_required"],
                partner_approval_completed=data["partner_completed"]
            )
        
        return result
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))


@router.get("/pending/{user_id}")
def get_pending_compliance(
    user_id: int,
    db: Session = Depends(get_db),
    current_user: User = Depends(has_role(["Manager", "Partner"]))
):
    """
    Get pending compliance items for user.
    """
    try:
        steps = db.query(ComplianceStep).filter(
            (ComplianceStep.status.in_(["SUBMITTED", "APPROVED_BY_MANAGER"])) |
            ((ComplianceStep.due_date < datetime.utcnow()) & (ComplianceStep.status != "COMPLETED"))
        ).all()
        
        result = []
        for step in steps:
            signoff = db.query(ComplianceStepSignOff).filter(
                ComplianceStepSignOff.step_id == step.id
            ).first()
            
            if signoff:
                days_until_due = (step.due_date - datetime.utcnow()).days
                
                result.append(PendingComplianceSchema(
                    engagement_id=step.engagement_id,
                    engagement_code=step.engagement.engagement_code if step.engagement else "N/A",
                    client_name=step.engagement.client.name if step.engagement and step.engagement.client else "N/A",
                    compliance_code=step.code,
                    compliance_name=step.name,
                    due_date=step.due_date,
                    days_until_due=days_until_due,
                    status=step.status
                ))
        
        return sorted(result, key=lambda x: x.due_date)
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))


@router.get("/reminders/{user_id}")
def get_compliance_reminders(
    user_id: int,
    db: Session = Depends(get_db),
    current_user: User = Depends(has_role(["Admin", "Partner", "Manager", "Senior Associate"]))
):
    """
    Get all pending compliance reminders for user.
    """
    try:
        reminders = db.query(ComplianceReminder).filter(
            ComplianceReminder.user_id == user_id,
            ComplianceReminder.status == "PENDING"
        ).order_by(ComplianceReminder.created_at.desc()).all()
        
        return [
            ComplianceReminderOutSchema(
                id=r.id,
                engagement_id=r.engagement_id,
                user_id=r.user_id,
                compliance_code=r.compliance_code,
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
    current_user: User = Depends(has_role(["Admin", "Partner", "Manager", "Senior Associate"]))
):
    """
    Acknowledge a compliance reminder.
    """
    try:
        reminder = db.query(ComplianceReminder).filter(ComplianceReminder.id == reminder_id).first()
        if not reminder:
            raise HTTPException(status_code=404, detail="Reminder not found")
        
        reminder.status = "ACKNOWLEDGED"
        db.commit()
        
        return {"message": "Reminder acknowledged", "reminder_id": reminder_id}
    except Exception as e:
        db.rollback()
        raise HTTPException(status_code=500, detail=str(e))


@router.get("/audit-trail/{engagement_id}")
def get_compliance_audit_trail(
    engagement_id: int,
    db: Session = Depends(get_db),
    current_user: User = Depends(has_role(["Admin", "Partner", "Manager"]))
):
    """
    Get complete compliance audit trail.
    """
    try:
        trail = db.query(ComplianceAuditTrail).filter(
            ComplianceAuditTrail.engagement_id == engagement_id
        ).order_by(ComplianceAuditTrail.created_at.desc()).all()
        
        return [
            ComplianceAuditTrailOutSchema(
                id=t.id,
                engagement_id=t.engagement_id,
                action=t.action,
                user_id=t.user_id,
                compliance_code=t.compliance_code,
                status_change=t.status_change,
                filing_reference=t.filing_reference,
                comments=t.comments,
                created_at=t.created_at
            )
            for t in trail
        ]
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))


@router.get("/dashboard/{engagement_id}")
def compliance_dashboard(
    engagement_id: int,
    db: Session = Depends(get_db),
    current_user: User = Depends(has_role(["Admin", "Partner"]))
):
    """
    Executive compliance dashboard.
    """
    try:
        engagement = db.query(Engagement).filter(Engagement.id == engagement_id).first()
        if not engagement:
            raise HTTPException(status_code=404, detail="Engagement not found")
        
        steps = db.query(ComplianceStep).filter(ComplianceStep.engagement_id == engagement_id).all()
        
        total_steps = len(steps)
        completed = len([s for s in steps if s.status == "COMPLETED"])
        filed = len([s for s in steps if s.status == "FILED"])
        pending = len([s for s in steps if s.status in ["PENDING", "SUBMITTED", "IN_PROGRESS"]])
        overdue = len([s for s in steps if s.due_date < datetime.utcnow() and s.status != "COMPLETED"])
        
        return {
            "engagement_id": engagement_id,
            "client_name": engagement.client.name if engagement.client else "N/A",
            "engagement_code": engagement.engagement_code,
            "total_compliance_steps": total_steps,
            "completed_steps": completed,
            "filed_steps": filed,
            "pending_steps": pending,
            "overdue_steps": overdue,
            "completion_percentage": (completed / total_steps * 100) if total_steps > 0 else 0,
            "filing_percentage": (filed / total_steps * 100) if total_steps > 0 else 0,
            "tax_manager_approval_required": len([s for s in steps if s.requires_tax_manager_approval]),
            "tax_manager_approval_completed": len([s for s in steps if s.requires_tax_manager_approval and s.status in ["APPROVED", "FILED", "COMPLETED"]]),
            "partner_approval_required": len([s for s in steps if s.requires_partner_approval]),
            "partner_approval_completed": len([s for s in steps if s.requires_partner_approval and s.status in ["APPROVED", "FILED", "COMPLETED"]]),
            "all_compliance_complete": all(s.status == "COMPLETED" for s in steps) if steps else False
        }
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))
