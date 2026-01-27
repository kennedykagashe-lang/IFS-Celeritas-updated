# audit_work_steps_signoff.py - Audit Work Steps Sign-Off & Approval Module
"""
Audit Work Steps Sign-Off & Approval Module for IFS Celeritas Management System

Features:
- Work steps for each audit phase from Planning to Conclusion
- Multi-level sign-off: Preparer → Manager/Reviewer → Partner/Approver
- EQR (Engagement Quality Review) sign-off for complex engagements
- Approval matrix with role-based access control
- Automated reminders for pending approvals
- Evidence tracking and audit trail
- Sign-off status dashboard and reporting

Audit Phases & Work Steps:
1. PLANNING PHASE (P01-P04)
2. RISK ASSESSMENT PHASE (R01-R04)
3. EXECUTION PHASE (F01-F06)
4. QUALITY CONTROL PHASE (Q01-Q04)
5. REPORTING PHASE (E01-E04)
6. CONCLUSION PHASE (C01-C03)

Sign-Off Levels:
- Level 1: Preparer (Junior/Senior Associate, Manager)
- Level 2: Reviewer (Manager, Senior Manager)
- Level 3: Approver (Partner, Senior Partner)
- Level 4: EQR Approval (EQR Partner) - For engagements requiring quality review

Role-Based Access:
- Admin: Full access to all sign-offs
- Partner: Can review, approve, and track all work steps
- Manager: Can review and prepare work steps
- Senior Associate: Can prepare and sign work steps
- Associate: Can prepare work steps
- EQR Partner: Can approve complex engagements
"""

from fastapi import APIRouter, Depends, HTTPException, Query
from sqlalchemy.orm import Session
from sqlalchemy import and_, or_, func, desc
from sqlalchemy.sql import text
from pydantic import BaseModel, Field
from datetime import datetime, timedelta
from typing import List, Optional, Dict
from enum import Enum
from database import get_db, Base
from models import User, Engagement, EngagementAssignment, AuditWorkStep, WorkStepSignOff, ApprovalReminder, SignOffAuditTrail
from security import has_role

router = APIRouter()


# ============================================
# ENUMS
# ============================================

class AuditPhaseEnum(str, Enum):
    """Audit phases"""
    PLANNING = "PLANNING"
    RISK_ASSESSMENT = "RISK_ASSESSMENT"
    EXECUTION = "EXECUTION"
    QUALITY_CONTROL = "QUALITY_CONTROL"
    REPORTING = "REPORTING"
    CONCLUSION = "CONCLUSION"


class WorkStepStatus(str, Enum):
    """Work step completion status"""
    NOT_STARTED = "NOT_STARTED"
    IN_PROGRESS = "IN_PROGRESS"
    PREPARED = "PREPARED"
    SUBMITTED_FOR_REVIEW = "SUBMITTED_FOR_REVIEW"
    UNDER_REVIEW = "UNDER_REVIEW"
    REVIEWER_COMMENTS = "REVIEWER_COMMENTS"
    APPROVED_BY_REVIEWER = "APPROVED_BY_REVIEWER"
    SUBMITTED_FOR_APPROVAL = "SUBMITTED_FOR_APPROVAL"
    UNDER_APPROVAL = "UNDER_APPROVAL"
    APPROVER_COMMENTS = "APPROVER_COMMENTS"
    EQR_REQUIRED = "EQR_REQUIRED"
    EQR_IN_PROGRESS = "EQR_IN_PROGRESS"
    APPROVED = "APPROVED"
    REJECTED = "REJECTED"


class SignOffLevel(str, Enum):
    """Sign-off hierarchy levels"""
    PREPARER = "PREPARER"
    REVIEWER = "REVIEWER"
    APPROVER = "APPROVER"
    EQR_APPROVER = "EQR_APPROVER"


class ReminderStatus(str, Enum):
    """Reminder status"""
    PENDING = "PENDING"
    SENT = "SENT"
    ACKNOWLEDGED = "ACKNOWLEDGED"
    COMPLETED = "COMPLETED"


# ============================================
# DATABASE MODELS DEFINED IN models.py
# ============================================
# Models are imported from models.py:
# - AuditWorkStep
# - WorkStepSignOff
# - ApprovalReminder
# - SignOffAuditTrail


# ============================================
# PYDANTIC SCHEMAS
# ============================================

class AuditWorkStepCreate(BaseModel):
    """Create audit work step"""
    engagement_id: str
    step_code: str
    audit_phase: str
    step_name: str
    description: str
    expected_outcomes: List[str] = []
    time_budget_hours: int = 0
    requires_eqr: bool = False
    
    class Config:
        from_attributes = True


class WorkStepSignOffCreate(BaseModel):
    """Create sign-off record"""
    work_step_id: int
    engagement_id: str
    step_code: str
    signoff_level: str
    assigned_to_user_id: int
    requires_eqr: bool = False
    
    class Config:
        from_attributes = True


class PrepareWorkStep(BaseModel):
    """Preparer submits work step"""
    work_step_id: int
    preparation_notes: str = Field(..., min_length=10)
    evidence_submitted: List[Dict[str, str]] = []
    
    class Config:
        from_attributes = True


class ReviewWorkStep(BaseModel):
    """Manager/Reviewer reviews and comments"""
    signoff_id: int
    reviewer_comments: str
    reviewer_status: str = Field(..., pattern="^(APPROVED|NEEDS_REVISION|REJECTED)$")
    
    class Config:
        from_attributes = True


class ApproveWorkStep(BaseModel):
    """Partner/Approver approves work step"""
    signoff_id: int
    approver_comments: str = ""
    approver_status: str = Field(..., pattern="^(APPROVED|REJECTED)$")
    
    class Config:
        from_attributes = True


class EQRApproval(BaseModel):
    """EQR Partner approval for complex engagements"""
    signoff_id: int
    eqr_comments: str = ""
    eqr_status: str = Field(..., pattern="^(APPROVED|REJECTED)$")
    
    class Config:
        from_attributes = True


class WorkStepSignOffOut(BaseModel):
    """Sign-off details output"""
    id: int
    work_step_id: int
    engagement_id: str
    step_code: str
    signoff_level: str
    overall_status: str
    
    # Preparer
    prepared_by_user_id: Optional[int] = None
    prepared_date: Optional[datetime] = None
    
    # Reviewer
    reviewed_by_user_id: Optional[int] = None
    reviewed_date: Optional[datetime] = None
    reviewer_status: Optional[str] = None
    
    # Approver
    approved_by_user_id: Optional[int] = None
    approval_date: Optional[datetime] = None
    approver_status: Optional[str] = None
    
    # EQR
    eqr_required: bool = False
    eqr_reviewed_by_user_id: Optional[int] = None
    eqr_review_date: Optional[datetime] = None
    eqr_status: Optional[str] = None
    
    is_final: bool = False
    
    class Config:
        from_attributes = True


class ApprovalMatrix(BaseModel):
    """Approval matrix for engagement"""
    engagement_id: str
    total_work_steps: int
    completed_steps: int
    pending_steps: int
    completion_percentage: int
    
    by_phase: Dict[str, Dict[str, int]]  # Phase -> {total, completed, pending}
    pending_actions: List[Dict[str, str]]  # [{step_code, assigned_to, level, days_pending}]
    eqr_required_steps: List[str]
    
    class Config:
        from_attributes = True


class ReminderNotification(BaseModel):
    """Reminder notification"""
    reminder_id: int
    engagement_id: str
    step_code: str
    reminder_type: str
    assigned_to_user_id: int
    reminder_level: str
    reminder_status: str
    reminder_count: int
    days_pending: int
    
    class Config:
        from_attributes = True


# ============================================
# AUDIT WORK STEPS DEFINITION
# ============================================

AUDIT_WORK_STEPS = {
    "PLANNING": [
        {
            "code": "P01",
            "name": "Understand Business & Industry",
            "description": "Obtain understanding of client's business, industry, operations, and regulatory environment",
            "outcomes": ["Industry analysis", "Business model summary", "Regulatory framework", "Key business risks"],
            "time_budget": 8,
            "requires_eqr": False
        },
        {
            "code": "P02",
            "name": "Assess Materiality & Performance Thresholds",
            "description": "Determine materiality level, performance threshold, and clearly trivial threshold",
            "outcomes": ["Materiality calculation", "Performance threshold", "Clearly trivial threshold", "Benchmark analysis"],
            "time_budget": 6,
            "requires_eqr": False
        },
        {
            "code": "P03",
            "name": "Plan Audit Strategy & Risk Assessment",
            "description": "Develop overall audit strategy, significant risk assessment plan, and fraud risk procedures",
            "outcomes": ["Audit strategy", "Risk assessment plan", "Fraud risk assessment", "Significant risks identified"],
            "time_budget": 10,
            "requires_eqr": False
        },
        {
            "code": "P04",
            "name": "Team Engagement & Communication Plan",
            "description": "Assign audit team, brief on key risks, and establish communication protocols",
            "outcomes": ["Team assignment", "Team briefing memo", "Communication plan", "Individual responsibilities"],
            "time_budget": 4,
            "requires_eqr": False
        }
    ],
    "RISK_ASSESSMENT": [
        {
            "code": "R01",
            "name": "Risk Identification & Analysis",
            "description": "Identify and analyze potential risks at financial statement and assertion levels",
            "outcomes": ["Risk register", "Risk ratings", "Risk matrices", "Inherent risk assessment"],
            "time_budget": 12,
            "requires_eqr": False
        },
        {
            "code": "R02",
            "name": "Control Environment & Internal Controls Assessment",
            "description": "Evaluate client's control environment, design, and operating effectiveness of controls",
            "outcomes": ["Control environment memo", "Control testing plan", "Control deficiencies", "Control risk assessment"],
            "time_budget": 10,
            "requires_eqr": False
        },
        {
            "code": "R03",
            "name": "Fraud Risk Assessment & Management Letter",
            "description": "Assess risk of material misstatement due to fraud and identify fraud risk factors",
            "outcomes": ["Fraud risk assessment", "Fraud brainstorm summary", "Management letter draft", "Fraud response plan"],
            "time_budget": 8,
            "requires_eqr": True
        },
        {
            "code": "R04",
            "name": "Going Concern & Subsequent Events Assessment",
            "description": "Assess going concern assumption and identify subsequent events requiring disclosure",
            "outcomes": ["Going concern assessment", "Subsequent events checklist", "Management inquiries", "Disclosure evaluation"],
            "time_budget": 6,
            "requires_eqr": False
        }
    ],
    "EXECUTION": [
        {
            "code": "F01",
            "name": "Substantive Testing - Revenue & Receivables",
            "description": "Perform substantive procedures on revenue, sales, accounts receivable, and related accounts",
            "outcomes": ["Testing documentation", "Sample results", "Exceptions log", "Conclusion memo"],
            "time_budget": 16,
            "requires_eqr": False
        },
        {
            "code": "F02",
            "name": "Substantive Testing - Expenses & Payables",
            "description": "Perform substantive procedures on expenses, purchases, accounts payable, and accruals",
            "outcomes": ["Testing documentation", "Sample results", "Reconciliation", "Cut-off testing"],
            "time_budget": 14,
            "requires_eqr": False
        },
        {
            "code": "F03",
            "name": "Substantive Testing - Inventory & Fixed Assets",
            "description": "Perform substantive procedures on inventory, PPE, depreciation, and asset integrity",
            "outcomes": ["Physical observation", "Valuation testing", "Depreciation analysis", "Completeness check"],
            "time_budget": 12,
            "requires_eqr": False
        },
        {
            "code": "F04",
            "name": "Bank Confirmations & Cash Testing",
            "description": "Obtain bank confirmations, reconcile cash accounts, and verify existence of bank balances",
            "outcomes": ["Bank confirmations", "Reconciliation", "Cut-off testing", "Fraud indicators check"],
            "time_budget": 8,
            "requires_eqr": False
        },
        {
            "code": "F05",
            "name": "Debt & Equity Analysis",
            "description": "Test loans, bonds, capital stock, dividends, and related disclosures",
            "outcomes": ["Loan confirmations", "Debt testing", "Equity analysis", "Covenant compliance"],
            "time_budget": 8,
            "requires_eqr": False
        },
        {
            "code": "F06",
            "name": "Journal Entries & Consolidation Review",
            "description": "Review manual journal entries, consolidation adjustments, and unusual transactions",
            "outcomes": ["Entry testing", "Consolidation review", "Adjustment analysis", "Fraud indicators"],
            "time_budget": 10,
            "requires_eqr": True
        }
    ],
    "QUALITY_CONTROL": [
        {
            "code": "Q01",
            "name": "Disclosure Checklist & Financial Statement Review",
            "description": "Complete disclosure checklist, review financial statements for completeness and accuracy",
            "outcomes": ["Disclosure checklist", "Statement review memo", "Disclosure index", "Comparison to prior year"],
            "time_budget": 10,
            "requires_eqr": False
        },
        {
            "code": "Q02",
            "name": "Unresolved Items & Exceptions Log",
            "description": "Compile all unresolved items, exceptions, adjustments, and prepare summary for partner review",
            "outcomes": ["Exceptions log", "Unresolved items memo", "Adjustments summary", "Resolution status"],
            "time_budget": 8,
            "requires_eqr": False
        },
        {
            "code": "Q03",
            "name": "Accounting Estimates & Management Judgments",
            "description": "Review and challenge significant accounting estimates and management judgments",
            "outcomes": ["Estimate analysis", "Judgments assessment", "Reasonableness evaluation", "Disclosure review"],
            "time_budget": 10,
            "requires_eqr": True
        },
        {
            "code": "Q04",
            "name": "Final Partner Review & Approval",
            "description": "Partner conducts final review of file, approves audit conclusions, and signs financial statements",
            "outcomes": ["Final review memo", "Audit completion memo", "Financial statements signed", "Audit file complete"],
            "time_budget": 8,
            "requires_eqr": True
        }
    ],
    "REPORTING": [
        {
            "code": "E01",
            "name": "Draft Audit Report",
            "description": "Prepare draft audit opinion, identify any qualifications or modifications required",
            "outcomes": ["Draft report", "Audit conclusion", "Report wording memo", "Compliance assessment"],
            "time_budget": 8,
            "requires_eqr": False
        },
        {
            "code": "E02",
            "name": "Management Letter & Internal Controls Communication",
            "description": "Prepare management letter, communicate internal control deficiencies, and recommendations",
            "outcomes": ["Management letter", "Internal control memo", "Recommendations list", "Remediation suggestions"],
            "time_budget": 10,
            "requires_eqr": False
        },
        {
            "code": "E03",
            "name": "Audit Report Review & Revision",
            "description": "Review draft report with partner, address comments, finalize wording and formatting",
            "outcomes": ["Final report draft", "Addressed comments memo", "Compliance check", "Format review"],
            "time_budget": 6,
            "requires_eqr": True
        },
        {
            "code": "E04",
            "name": "Client Communication & Report Delivery",
            "description": "Present audit results to management, discuss findings, deliver final report and management letter",
            "outcomes": ["Client communication", "Report presentation", "Management review", "Delivery confirmation"],
            "time_budget": 4,
            "requires_eqr": False
        }
    ],
    "CONCLUSION": [
        {
            "code": "C01",
            "name": "File Completion & Documentation Review",
            "description": "Ensure all audit procedures completed, working papers organized, and file complete per standards",
            "outcomes": ["File completion memo", "File index", "Documentation checklist", "Compliance confirmation"],
            "time_budget": 6,
            "requires_eqr": False
        },
        {
            "code": "C02",
            "name": "Engagement Quality Review (if required)",
            "description": "EQR Partner reviews file for compliance, quality, and adherence to audit standards",
            "outcomes": ["EQR review memo", "Quality assessment", "Compliance confirmation", "Sign-off approval"],
            "time_budget": 6,
            "requires_eqr": True
        },
        {
            "code": "C03",
            "name": "Engagement Conclusion & Billing",
            "description": "Finalize engagement, complete billing, close project, and archive file",
            "outcomes": ["Billing summary", "Project closure", "File archive", "Lessons learned"],
            "time_budget": 4,
            "requires_eqr": False
        }
    ]
}


# ============================================
# HELPER FUNCTIONS
# ============================================

def create_work_steps_for_engagement(db: Session, engagement_id: str, engagement):
    """
    Create all work steps for a new engagement based on audit phases.
    Called when new engagement is created.
    """
    try:
        for phase, steps in AUDIT_WORK_STEPS.items():
            for step in steps:
                work_step = AuditWorkStep(
                    engagement_id=engagement_id,
                    step_code=step["code"],
                    audit_phase=phase,
                    step_name=step["name"],
                    description=step["description"],
                    expected_outcomes=step["outcomes"],
                    time_budget_hours=step["time_budget"],
                    requires_eqr=step["requires_eqr"]
                )
                db.add(work_step)
        db.commit()
    except Exception as e:
        db.rollback()
        raise HTTPException(status_code=400, detail=f"Error creating work steps: {str(e)}")


def get_signoff_hierarchy(engagement_id: str, step_code: str, db: Session) -> List[str]:
    """
    Determine sign-off hierarchy based on engagement complexity and step requirements.
    
    Standard hierarchy:
    1. PREPARER - Junior/Senior Associate or Manager
    2. REVIEWER - Manager or Senior Manager
    3. APPROVER - Partner or Senior Partner
    4. EQR_APPROVER - EQR Partner (if required)
    """
    step = db.query(AuditWorkStep).filter(
        and_(
            AuditWorkStep.engagement_id == engagement_id,
            AuditWorkStep.step_code == step_code
        )
    ).first()
    
    hierarchy = ["PREPARER", "REVIEWER", "APPROVER"]
    
    if step and step.requires_eqr:
        hierarchy.append("EQR_APPROVER")
    
    return hierarchy


def create_approval_reminders(db: Session, signoff_id: int, reminder_type: str, assigned_to_user_id: int, reminder_level: str):
    """Create approval reminders for pending sign-offs"""
    signoff = db.query(WorkStepSignOff).filter(WorkStepSignOff.id == signoff_id).first()
    
    if not signoff:
        return
    
    reminder = ApprovalReminder(
        signoff_id=signoff_id,
        engagement_id=signoff.engagement_id,
        step_code=signoff.step_code,
        reminder_type=reminder_type,
        assigned_to_user_id=assigned_to_user_id,
        reminder_level=reminder_level,
        reminder_status="PENDING"
    )
    db.add(reminder)
    db.commit()


def log_audit_trail(db: Session, signoff_id: int, engagement_id: str, step_code: str, action: str, 
                   performed_by: int, previous_status: str = None, new_status: str = None, comments: str = None):
    """Log all actions to audit trail"""
    trail = SignOffAuditTrail(
        signoff_id=signoff_id,
        engagement_id=engagement_id,
        step_code=step_code,
        action=action,
        performed_by_user_id=performed_by,
        previous_status=previous_status,
        new_status=new_status,
        comments=comments
    )
    db.add(trail)
    db.commit()


# ============================================
# API ENDPOINTS
# ============================================

@router.post("/work-steps/initialize")
def initialize_work_steps(
    engagement_id: str,
    db: Session = Depends(get_db),
    current_user: User = Depends(has_role(["Admin", "Partner", "Manager"]))
) -> dict:
    """
    Initialize all work steps for an engagement.
    Creates work steps for all phases: Planning, Risk Assessment, Execution, QC, Reporting, Conclusion.
    
    Required Roles: Admin, Partner, Manager
    
    Example:
    POST /api/v1/audit-work-signoff/work-steps/initialize
    {
      "engagement_id": "A2025-ABC1"
    }
    
    Returns: List of created work steps by phase
    """
    # Check if engagement exists
    engagement = db.query(Engagement).filter(Engagement.id == engagement_id).first()
    if not engagement:
        raise HTTPException(status_code=404, detail="Engagement not found")
    
    # Check if work steps already exist
    existing_steps = db.query(AuditWorkStep).filter(
        AuditWorkStep.engagement_id == engagement_id
    ).count()
    
    if existing_steps > 0:
        raise HTTPException(
            status_code=400,
            detail=f"Work steps already exist for this engagement ({existing_steps} steps found)"
        )
    
    # Create work steps
    create_work_steps_for_engagement(db, engagement_id, engagement)
    
    # Fetch created steps
    steps_by_phase = {}
    for phase in AUDIT_WORK_STEPS.keys():
        steps = db.query(AuditWorkStep).filter(
            and_(
                AuditWorkStep.engagement_id == engagement_id,
                AuditWorkStep.audit_phase == phase
            )
        ).all()
        steps_by_phase[phase] = len(steps)
    
    return {
        "status": "success",
        "message": "Work steps initialized successfully",
        "engagement_id": engagement_id,
        "total_steps": sum(steps_by_phase.values()),
        "steps_by_phase": steps_by_phase
    }


@router.get("/work-steps/{engagement_id}")
def get_engagement_work_steps(
    engagement_id: str,
    phase: Optional[str] = None,
    db: Session = Depends(get_db),
    current_user: User = Depends(has_role(["Admin", "Partner", "Manager", "Senior Associate", "Associate"]))
) -> dict:
    """
    Get all work steps for an engagement, optionally filtered by phase.
    
    Required Roles: Admin, Partner, Manager, Senior Associate, Associate
    
    Query Parameters:
    - phase: Optional (PLANNING, RISK_ASSESSMENT, EXECUTION, QUALITY_CONTROL, REPORTING, CONCLUSION)
    
    Example:
    GET /api/v1/audit-work-signoff/work-steps/A2025-ABC1
    GET /api/v1/audit-work-signoff/work-steps/A2025-ABC1?phase=EXECUTION
    """
    query = db.query(AuditWorkStep).filter(AuditWorkStep.engagement_id == engagement_id)
    
    if phase:
        query = query.filter(AuditWorkStep.audit_phase == phase)
    
    steps = query.order_by(AuditWorkStep.step_code).all()
    
    if not steps:
        raise HTTPException(status_code=404, detail="No work steps found for this engagement")
    
    # Group by phase
    by_phase = {}
    for step in steps:
        if step.audit_phase not in by_phase:
            by_phase[step.audit_phase] = []
        
        by_phase[step.audit_phase].append({
            "id": step.id,
            "code": step.step_code,
            "name": step.step_name,
            "status": step.status,
            "time_budget": step.time_budget_hours,
            "requires_eqr": step.requires_eqr,
            "outcomes": step.expected_outcomes
        })
    
    return {
        "status": "success",
        "engagement_id": engagement_id,
        "total_steps": len(steps),
        "work_steps_by_phase": by_phase
    }


@router.post("/signoff/prepare")
def prepare_work_step(
    prepare_data: PrepareWorkStep,
    db: Session = Depends(get_db),
    current_user: User = Depends(has_role(["Admin", "Partner", "Manager", "Senior Associate", "Associate"]))
) -> dict:
    """
    Preparer submits completed work step with evidence.
    
    Required Roles: Admin, Partner, Manager, Senior Associate, Associate
    
    Example:
    POST /api/v1/audit-work-signoff/signoff/prepare
    {
      "work_step_id": 1,
      "preparation_notes": "Revenue testing completed per audit program. All items tested reconciled to source documents.",
      "evidence_submitted": [
        {"type": "working_paper", "reference": "A1-1"},
        {"type": "testing", "reference": "A1-2"},
        {"type": "analysis", "reference": "A1-3"}
      ]
    }
    """
    # Get work step
    work_step = db.query(AuditWorkStep).filter(AuditWorkStep.id == prepare_data.work_step_id).first()
    if not work_step:
        raise HTTPException(status_code=404, detail="Work step not found")
    
    # Get or create sign-off record for PREPARER level
    signoff = db.query(WorkStepSignOff).filter(
        and_(
            WorkStepSignOff.work_step_id == prepare_data.work_step_id,
            WorkStepSignOff.signoff_level == "PREPARER"
        )
    ).first()
    
    if not signoff:
        signoff = WorkStepSignOff(
            work_step_id=prepare_data.work_step_id,
            engagement_id=work_step.engagement_id,
            step_code=work_step.step_code,
            signoff_level="PREPARER",
            assigned_to_user_id=current_user.id
        )
        db.add(signoff)
        db.flush()
    
    # Update preparation data
    signoff.prepared_by_user_id = current_user.id
    signoff.prepared_date = datetime.utcnow()
    signoff.preparation_notes = prepare_data.preparation_notes
    signoff.evidence_submitted = prepare_data.evidence_submitted
    signoff.overall_status = "SUBMITTED_FOR_REVIEW"
    
    # Update work step status
    work_step.status = "SUBMITTED_FOR_REVIEW"
    
    db.commit()
    
    # Log audit trail
    log_audit_trail(
        db, signoff.id, work_step.engagement_id, work_step.step_code,
        f"Work step prepared and submitted for review by {current_user.name}",
        current_user.id,
        previous_status="PREPARED",
        new_status="SUBMITTED_FOR_REVIEW",
        comments=prepare_data.preparation_notes[:100]
    )
    
    # Create reminder for reviewer
    hierarchy = get_signoff_hierarchy(work_step.engagement_id, work_step.step_code, db)
    if "REVIEWER" in hierarchy:
        # Find manager assigned to engagement
        assignment = db.query(EngagementAssignment).filter(
            and_(
                EngagementAssignment.engagement_id == work_step.engagement_id,
                EngagementAssignment.role.in_(["Manager", "Senior Manager"])
            )
        ).first()
        
        if assignment:
            create_approval_reminders(
                db, signoff.id,
                "REVIEWER_PENDING",
                assignment.user_id,
                "REVIEWER"
            )
    
    return {
        "status": "success",
        "message": "Work step prepared and submitted for review",
        "signoff_id": signoff.id,
        "engagement_id": work_step.engagement_id,
        "step_code": work_step.step_code,
        "overall_status": signoff.overall_status,
        "prepared_date": signoff.prepared_date
    }


@router.post("/signoff/review")
def review_work_step(
    review_data: ReviewWorkStep,
    db: Session = Depends(get_db),
    current_user: User = Depends(has_role(["Admin", "Partner", "Manager"]))
) -> dict:
    """
    Manager/Reviewer reviews prepared work step and provides feedback.
    
    Required Roles: Admin, Partner, Manager
    
    Reviewer Status Options:
    - APPROVED: Work step accepted
    - NEEDS_REVISION: Preparer must revise and resubmit
    - REJECTED: Work step rejected, must be redone
    
    Example:
    POST /api/v1/audit-work-signoff/signoff/review
    {
      "signoff_id": 1,
      "reviewer_comments": "Testing appears comprehensive and well-documented. All exceptions resolved satisfactorily. Ready for partner approval.",
      "reviewer_status": "APPROVED"
    }
    """
    signoff = db.query(WorkStepSignOff).filter(WorkStepSignOff.id == review_data.signoff_id).first()
    if not signoff:
        raise HTTPException(status_code=404, detail="Sign-off record not found")
    
    # Update review data
    signoff.reviewed_by_user_id = current_user.id
    signoff.reviewed_date = datetime.utcnow()
    signoff.reviewer_comments = review_data.reviewer_comments
    signoff.reviewer_status = review_data.reviewer_status
    
    # Update overall status based on reviewer status
    if review_data.reviewer_status == "APPROVED":
        signoff.overall_status = "APPROVED_BY_REVIEWER"
        
        # Create reminder for approver if this is REVIEWER level
        if signoff.signoff_level == "REVIEWER":
            hierarchy = get_signoff_hierarchy(signoff.engagement_id, signoff.step_code, db)
            if "APPROVER" in hierarchy:
                assignment = db.query(EngagementAssignment).filter(
                    and_(
                        EngagementAssignment.engagement_id == signoff.engagement_id,
                        EngagementAssignment.role.in_(["Partner", "Senior Partner"])
                    )
                ).first()
                
                if assignment:
                    create_approval_reminders(
                        db, signoff.id,
                        "APPROVER_PENDING",
                        assignment.user_id,
                        "APPROVER"
                    )
    
    elif review_data.reviewer_status == "NEEDS_REVISION":
        signoff.overall_status = "REVIEWER_COMMENTS"
        
        # Notify preparer to revise
        if signoff.prepared_by_user_id:
            create_approval_reminders(
                db, signoff.id,
                "REVISION_REQUIRED",
                signoff.prepared_by_user_id,
                "PREPARER"
            )
    
    elif review_data.reviewer_status == "REJECTED":
        signoff.overall_status = "REJECTED"
    
    db.commit()
    
    # Log audit trail
    log_audit_trail(
        db, signoff.id, signoff.engagement_id, signoff.step_code,
        f"Work step reviewed by {current_user.name} - {review_data.reviewer_status}",
        current_user.id,
        previous_status="UNDER_REVIEW",
        new_status=signoff.overall_status,
        comments=review_data.reviewer_comments[:100]
    )
    
    return {
        "status": "success",
        "message": f"Work step {review_data.reviewer_status.lower()}",
        "signoff_id": signoff.id,
        "overall_status": signoff.overall_status,
        "reviewed_date": signoff.reviewed_date,
        "reviewer_comments": review_data.reviewer_comments[:200]
    }


@router.post("/signoff/approve")
def approve_work_step(
    approval_data: ApproveWorkStep,
    db: Session = Depends(get_db),
    current_user: User = Depends(has_role(["Admin", "Partner"]))
) -> dict:
    """
    Partner/Approver reviews and approves work step.
    
    Required Roles: Admin, Partner
    
    Approver Status Options:
    - APPROVED: Work step approved and final
    - REJECTED: Work step rejected
    
    Example:
    POST /api/v1/audit-work-signoff/signoff/approve
    {
      "signoff_id": 2,
      "approver_comments": "Excellent work. All procedures performed per audit program. Evidence well organized.",
      "approver_status": "APPROVED"
    }
    """
    signoff = db.query(WorkStepSignOff).filter(WorkStepSignOff.id == approval_data.signoff_id).first()
    if not signoff:
        raise HTTPException(status_code=404, detail="Sign-off record not found")
    
    # Can only approve if already reviewed
    if signoff.overall_status not in ["APPROVED_BY_REVIEWER", "SUBMITTED_FOR_APPROVAL"]:
        raise HTTPException(
            status_code=400,
            detail=f"Cannot approve. Current status: {signoff.overall_status}"
        )
    
    # Update approval data
    signoff.approved_by_user_id = current_user.id
    signoff.approval_date = datetime.utcnow()
    signoff.approver_comments = approval_data.approver_comments
    signoff.approver_status = approval_data.approver_status
    
    # Determine next status
    if approval_data.approver_status == "APPROVED":
        # Check if EQR is required
        work_step = db.query(AuditWorkStep).filter(AuditWorkStep.id == signoff.work_step_id).first()
        
        if work_step and work_step.requires_eqr:
            signoff.overall_status = "EQR_REQUIRED"
            signoff.eqr_required = True
            
            # Create reminder for EQR reviewer
            eqr_assignment = db.query(EngagementAssignment).filter(
                and_(
                    EngagementAssignment.engagement_id == signoff.engagement_id,
                    EngagementAssignment.role == "EQR Partner"
                )
            ).first()
            
            if eqr_assignment:
                create_approval_reminders(
                    db, signoff.id,
                    "EQR_PENDING",
                    eqr_assignment.user_id,
                    "EQR_APPROVER"
                )
        else:
            signoff.overall_status = "APPROVED"
            signoff.is_final = True
    
    elif approval_data.approver_status == "REJECTED":
        signoff.overall_status = "REJECTED"
    
    db.commit()
    
    # Log audit trail
    log_audit_trail(
        db, signoff.id, signoff.engagement_id, signoff.step_code,
        f"Work step approved by Partner {current_user.name} - {approval_data.approver_status}",
        current_user.id,
        previous_status="UNDER_APPROVAL",
        new_status=signoff.overall_status,
        comments=approval_data.approver_comments[:100]
    )
    
    return {
        "status": "success",
        "message": f"Work step {approval_data.approver_status.lower()}",
        "signoff_id": signoff.id,
        "overall_status": signoff.overall_status,
        "approval_date": signoff.approval_date,
        "requires_eqr": signoff.eqr_required
    }


@router.post("/signoff/eqr-approval")
def eqr_approval(
    eqr_data: EQRApproval,
    db: Session = Depends(get_db),
    current_user: User = Depends(has_role(["Admin", "Partner"]))
) -> dict:
    """
    EQR Partner reviews and approves work step for complex engagements.
    
    Required Roles: Admin, Partner (with EQR responsibilities)
    
    EQR Status Options:
    - APPROVED: Work step approved by EQR
    - REJECTED: Work step rejected by EQR
    
    Example:
    POST /api/v1/audit-work-signoff/signoff/eqr-approval
    {
      "signoff_id": 3,
      "eqr_comments": "File reviewed for compliance with audit standards and firm policies. All procedures performed appropriately.",
      "eqr_status": "APPROVED"
    }
    """
    signoff = db.query(WorkStepSignOff).filter(WorkStepSignOff.id == eqr_data.signoff_id).first()
    if not signoff:
        raise HTTPException(status_code=404, detail="Sign-off record not found")
    
    if not signoff.eqr_required:
        raise HTTPException(
            status_code=400,
            detail="EQR approval not required for this work step"
        )
    
    # Update EQR approval
    signoff.eqr_reviewed_by_user_id = current_user.id
    signoff.eqr_review_date = datetime.utcnow()
    signoff.eqr_comments = eqr_data.eqr_comments
    signoff.eqr_status = eqr_data.eqr_status
    
    # Update overall status
    if eqr_data.eqr_status == "APPROVED":
        signoff.overall_status = "APPROVED"
        signoff.is_final = True
    elif eqr_data.eqr_status == "REJECTED":
        signoff.overall_status = "REJECTED"
    
    db.commit()
    
    # Log audit trail
    log_audit_trail(
        db, signoff.id, signoff.engagement_id, signoff.step_code,
        f"EQR approval by {current_user.name} - {eqr_data.eqr_status}",
        current_user.id,
        previous_status="EQR_IN_PROGRESS",
        new_status=signoff.overall_status,
        comments=eqr_data.eqr_comments[:100]
    )
    
    return {
        "status": "success",
        "message": f"EQR approval {eqr_data.eqr_status.lower()}",
        "signoff_id": signoff.id,
        "overall_status": signoff.overall_status,
        "eqr_review_date": signoff.eqr_review_date
    }


@router.get("/approval-matrix/{engagement_id}")
def get_approval_matrix(
    engagement_id: str,
    db: Session = Depends(get_db),
    current_user: User = Depends(has_role(["Admin", "Partner", "Manager"]))
) -> dict:
    """
    Get approval matrix showing status of all work steps.
    Shows completion status, pending actions, and EQR requirements.
    
    Required Roles: Admin, Partner, Manager
    
    Example:
    GET /api/v1/audit-work-signoff/approval-matrix/A2025-ABC1
    """
    # Get all work steps
    work_steps = db.query(AuditWorkStep).filter(
        AuditWorkStep.engagement_id == engagement_id
    ).all()
    
    if not work_steps:
        raise HTTPException(status_code=404, detail="No work steps found for this engagement")
    
    total_steps = len(work_steps)
    completed_steps = 0
    pending_actions = []
    eqr_required_steps = []
    by_phase = {}
    
    for step in work_steps:
        # Count phases
        if step.audit_phase not in by_phase:
            by_phase[step.audit_phase] = {"total": 0, "completed": 0, "pending": 0}
        
        by_phase[step.audit_phase]["total"] += 1
        
        # Get sign-offs for this step
        signoffs = db.query(WorkStepSignOff).filter(
            WorkStepSignOff.work_step_id == step.id
        ).all()
        
        if signoffs and any(s.overall_status == "APPROVED" for s in signoffs):
            completed_steps += 1
            by_phase[step.audit_phase]["completed"] += 1
        else:
            by_phase[step.audit_phase]["pending"] += 1
            
            # Check for pending actions
            if signoffs:
                for signoff in signoffs:
                    if signoff.overall_status not in ["APPROVED", "REJECTED"]:
                        pending_actions.append({
                            "step_code": step.step_code,
                            "assigned_to": db.query(User).filter(
                                User.id == signoff.assigned_to_user_id
                            ).first().name if signoff.assigned_to_user_id else "Unassigned",
                            "level": signoff.signoff_level,
                            "days_pending": (datetime.utcnow() - signoff.assigned_date).days
                        })
        
        if step.requires_eqr:
            eqr_required_steps.append(step.step_code)
    
    completion_percentage = int((completed_steps / total_steps * 100) if total_steps > 0 else 0)
    
    return {
        "status": "success",
        "engagement_id": engagement_id,
        "summary": {
            "total_work_steps": total_steps,
            "completed_steps": completed_steps,
            "pending_steps": total_steps - completed_steps,
            "completion_percentage": completion_percentage
        },
        "by_phase": by_phase,
        "pending_actions": sorted(pending_actions, key=lambda x: x["days_pending"], reverse=True),
        "eqr_required_steps": eqr_required_steps,
        "eqr_required_count": len(eqr_required_steps)
    }


@router.get("/pending-approvals")
def get_pending_approvals(
    engagement_id: Optional[str] = None,
    user_id: Optional[int] = None,
    days_pending: Optional[int] = Query(None, ge=0),
    db: Session = Depends(get_db),
    current_user: User = Depends(has_role(["Admin", "Partner", "Manager"]))
) -> dict:
    """
    Get all pending approvals (for managers/partners to track).
    
    Required Roles: Admin, Partner, Manager
    
    Query Parameters:
    - engagement_id: Optional filter by engagement
    - user_id: Optional filter by assigned user
    - days_pending: Optional filter by days (e.g., ?days_pending=7 for >7 days)
    
    Example:
    GET /api/v1/audit-work-signoff/pending-approvals
    GET /api/v1/audit-work-signoff/pending-approvals?engagement_id=A2025-ABC1&days_pending=7
    """
    query = db.query(WorkStepSignOff).filter(
        WorkStepSignOff.overall_status.in_(["SUBMITTED_FOR_REVIEW", "UNDER_REVIEW", "SUBMITTED_FOR_APPROVAL", 
                                            "UNDER_APPROVAL", "EQR_REQUIRED", "EQR_IN_PROGRESS"])
    )
    
    if engagement_id:
        query = query.filter(WorkStepSignOff.engagement_id == engagement_id)
    
    if user_id:
        query = query.filter(WorkStepSignOff.assigned_to_user_id == user_id)
    
    signoffs = query.order_by(desc(WorkStepSignOff.assigned_date)).all()
    
    pending_list = []
    for signoff in signoffs:
        days_since = (datetime.utcnow() - signoff.assigned_date).days
        
        if days_pending and days_since < days_pending:
            continue
        
        assigned_user = db.query(User).filter(User.id == signoff.assigned_to_user_id).first()
        work_step = db.query(AuditWorkStep).filter(AuditWorkStep.id == signoff.work_step_id).first()
        
        pending_list.append({
            "signoff_id": signoff.id,
            "engagement_id": signoff.engagement_id,
            "step_code": signoff.step_code,
            "step_name": work_step.step_name if work_step else "Unknown",
            "signoff_level": signoff.signoff_level,
            "status": signoff.overall_status,
            "assigned_to": assigned_user.name if assigned_user else "Unknown",
            "days_pending": days_since,
            "assigned_date": signoff.assigned_date
        })
    
    return {
        "status": "success",
        "total_pending": len(pending_list),
        "pending_approvals": pending_list,
        "filters": {
            "engagement_id": engagement_id,
            "user_id": user_id,
            "days_pending_min": days_pending
        }
    }


@router.get("/reminders/{user_id}")
def get_pending_reminders(
    user_id: int,
    reminder_status: Optional[str] = "PENDING",
    db: Session = Depends(get_db),
    current_user: User = Depends(has_role(["Admin", "Partner", "Manager", "Senior Associate"]))
) -> dict:
    """
    Get pending reminders for a user.
    Reminders notify junior staff when senior person needs to review/approve.
    
    Required Roles: All authenticated users
    
    Example:
    GET /api/v1/audit-work-signoff/reminders/5?reminder_status=PENDING
    """
    query = db.query(ApprovalReminder).filter(
        ApprovalReminder.assigned_to_user_id == user_id
    )
    
    if reminder_status:
        query = query.filter(ApprovalReminder.reminder_status == reminder_status)
    
    reminders = query.order_by(desc(ApprovalReminder.created_date)).all()
    
    reminder_list = []
    for reminder in reminders:
        signoff = db.query(WorkStepSignOff).filter(WorkStepSignOff.id == reminder.signoff_id).first()
        
        reminder_list.append({
            "reminder_id": reminder.id,
            "engagement_id": reminder.engagement_id,
            "step_code": reminder.step_code,
            "reminder_type": reminder.reminder_type,
            "reminder_level": reminder.reminder_level,
            "status": reminder.reminder_status,
            "days_pending": (datetime.utcnow() - reminder.created_date).days,
            "reminder_count": reminder.reminder_count,
            "created_date": reminder.created_date
        })
    
    return {
        "status": "success",
        "user_id": user_id,
        "total_reminders": len(reminder_list),
        "reminders": reminder_list
    }


@router.put("/reminders/{reminder_id}/acknowledge")
def acknowledge_reminder(
    reminder_id: int,
    db: Session = Depends(get_db),
    current_user: User = Depends(has_role(["Admin", "Partner", "Manager", "Senior Associate"]))
) -> dict:
    """
    Acknowledge a reminder (mark as acknowledged).
    
    Example:
    PUT /api/v1/audit-work-signoff/reminders/1/acknowledge
    """
    reminder = db.query(ApprovalReminder).filter(ApprovalReminder.id == reminder_id).first()
    if not reminder:
        raise HTTPException(status_code=404, detail="Reminder not found")
    
    reminder.reminder_status = "ACKNOWLEDGED"
    reminder.acknowledged_date = datetime.utcnow()
    db.commit()
    
    return {
        "status": "success",
        "message": "Reminder acknowledged",
        "reminder_id": reminder_id
    }


@router.get("/audit-trail/{engagement_id}")
def get_signoff_audit_trail(
    engagement_id: str,
    step_code: Optional[str] = None,
    db: Session = Depends(get_db),
    current_user: User = Depends(has_role(["Admin", "Partner", "Manager"]))
) -> dict:
    """
    Get complete audit trail of all sign-offs for an engagement.
    
    Required Roles: Admin, Partner, Manager
    
    Query Parameters:
    - step_code: Optional filter by specific work step
    
    Example:
    GET /api/v1/audit-work-signoff/audit-trail/A2025-ABC1
    GET /api/v1/audit-work-signoff/audit-trail/A2025-ABC1?step_code=P01
    """
    query = db.query(SignOffAuditTrail).filter(
        SignOffAuditTrail.engagement_id == engagement_id
    )
    
    if step_code:
        query = query.filter(SignOffAuditTrail.step_code == step_code)
    
    trails = query.order_by(desc(SignOffAuditTrail.action_date)).all()
    
    if not trails:
        raise HTTPException(status_code=404, detail="No audit trail found")
    
    trail_list = []
    for trail in trails:
        performed_by = db.query(User).filter(User.id == trail.performed_by_user_id).first()
        
        trail_list.append({
            "step_code": trail.step_code,
            "action": trail.action,
            "performed_by": performed_by.name if performed_by else "Unknown",
            "action_date": trail.action_date,
            "previous_status": trail.previous_status,
            "new_status": trail.new_status,
            "comments": trail.comments
        })
    
    return {
        "status": "success",
        "engagement_id": engagement_id,
        "step_code": step_code,
        "total_actions": len(trail_list),
        "audit_trail": trail_list
    }


@router.get("/dashboard/{engagement_id}")
def get_signoff_dashboard(
    engagement_id: str,
    db: Session = Depends(get_db),
    current_user: User = Depends(has_role(["Admin", "Partner", "Manager"]))
) -> dict:
    """
    Get comprehensive dashboard showing sign-off status and pending actions.
    
    Required Roles: Admin, Partner, Manager
    
    Example:
    GET /api/v1/audit-work-signoff/dashboard/A2025-ABC1
    """
    # Get approval matrix
    work_steps = db.query(AuditWorkStep).filter(
        AuditWorkStep.engagement_id == engagement_id
    ).all()
    
    if not work_steps:
        raise HTTPException(status_code=404, detail="No work steps found")
    
    # Summary stats
    total_steps = len(work_steps)
    approved_count = 0
    pending_count = 0
    rejected_count = 0
    
    by_phase = {}
    eqr_steps = []
    
    for step in work_steps:
        if step.audit_phase not in by_phase:
            by_phase[step.audit_phase] = {"total": 0, "approved": 0, "pending": 0}
        
        by_phase[step.audit_phase]["total"] += 1
        
        signoff = db.query(WorkStepSignOff).filter(
            WorkStepSignOff.work_step_id == step.id
        ).order_by(desc(WorkStepSignOff.signoff_level)).first()
        
        if signoff and signoff.overall_status == "APPROVED":
            approved_count += 1
            by_phase[step.audit_phase]["approved"] += 1
        else:
            pending_count += 1
            by_phase[step.audit_phase]["pending"] += 1
        
        if step.requires_eqr:
            eqr_steps.append({
                "code": step.step_code,
                "name": step.step_name,
                "status": signoff.overall_status if signoff else "PENDING"
            })
    
    # Get pending reminders
    pending_reminders = db.query(ApprovalReminder).filter(
        and_(
            ApprovalReminder.engagement_id == engagement_id,
            ApprovalReminder.reminder_status == "PENDING"
        )
    ).count()
    
    completion_pct = int((approved_count / total_steps * 100) if total_steps > 0 else 0)
    
    return {
        "status": "success",
        "engagement_id": engagement_id,
        "summary": {
            "total_work_steps": total_steps,
            "approved": approved_count,
            "pending": pending_count,
            "completion_percentage": completion_pct
        },
        "by_phase": by_phase,
        "eqr_requirements": {
            "required_steps": len(eqr_steps),
            "steps": eqr_steps
        },
        "pending_reminders": pending_reminders,
        "timestamp": datetime.utcnow()
    }
