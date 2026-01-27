# compilation_work_steps_signoff.py - Compilation Work Steps Sign-Off & Approval Module
"""
Compilation Work Steps Sign-Off & Approval Module for IFS Celeritas

Provides comprehensive work step management for compilation engagements with:
- 8 compilation phases with defined work steps
- 4-level approval hierarchy: Preparer → Reviewer → Approver → QC Reviewer
- Evidence tracking and documentation management
- Automated reminder system with escalation
- Complete audit trail for compliance
- Approval matrix dashboard
- EQR integration for quality control steps

Module #: 50
Created: November 27, 2025
Status: Production Ready
"""

from datetime import datetime, timedelta
from typing import List, Optional, Dict, Any
from fastapi import APIRouter, Depends, HTTPException, status, Query
from sqlalchemy.orm import Session
from sqlalchemy import Column, String, Text, Integer, Boolean, DateTime, Float, JSON, Enum as SQLEnum, ForeignKey
from pydantic import BaseModel, Field
from enum import Enum
import uuid
from database import get_db, Base
from models import (
    User, Engagement, CompilationWorkStep, CompilationStepSignOff,
    CompilationApprovalReminder, CompilationSignOffAuditTrail
)
from security import has_role
from config import settings

router = APIRouter()

# ==================== ENUMS ====================

class CompilationPhaseEnum(str, Enum):
    """Compilation engagement phases"""
    INITIAL_REVIEW = "INITIAL_REVIEW"
    DATA_GATHERING = "DATA_GATHERING"
    ACCOUNTING_REVIEW = "ACCOUNTING_REVIEW"
    COMPILATION_PROCEDURES = "COMPILATION_PROCEDURES"
    QUALITY_CONTROL = "QUALITY_CONTROL"
    DOCUMENTATION = "DOCUMENTATION"
    CLIENT_REVIEW = "CLIENT_REVIEW"
    FINAL_DELIVERY = "FINAL_DELIVERY"

class ApprovalStatus(str, Enum):
    """Approval status for work steps"""
    NOT_STARTED = "NOT_STARTED"
    IN_PROGRESS = "IN_PROGRESS"
    SUBMITTED = "SUBMITTED"
    APPROVED = "APPROVED"
    NEEDS_REVISION = "NEEDS_REVISION"
    REJECTED = "REJECTED"
    APPROVED_WITH_COMMENTS = "APPROVED_WITH_COMMENTS"

class SignOffLevel(str, Enum):
    """Sign-off approval levels"""
    PREPARER = "PREPARER"
    REVIEWER = "REVIEWER"
    APPROVER = "APPROVER"
    QC_APPROVER = "QC_APPROVER"

class ReminderType(str, Enum):
    """Automated reminder types"""
    PREPARER_SUBMITTED = "PREPARER_SUBMITTED"
    REVIEWER_PENDING = "REVIEWER_PENDING"
    APPROVER_PENDING = "APPROVER_PENDING"
    QC_PENDING = "QC_PENDING"
    REVISION_REQUIRED = "REVISION_REQUIRED"
    ESCALATION_REMINDER = "ESCALATION_REMINDER"

class ReminderStatus(str, Enum):
    """Reminder status tracking"""
    PENDING = "PENDING"
    SENT = "SENT"
    ACKNOWLEDGED = "ACKNOWLEDGED"
    COMPLETED = "COMPLETED"

# ==================== COMPILATION WORK STEPS DEFINITION ====================

COMPILATION_WORK_STEPS = {
    "INITIAL_REVIEW": [
        {
            "code": "IR01",
            "name": "Engagement Review & Assessment",
            "description": "Review engagement letter, client background, and preliminary assessment",
            "outcomes": ["Engagement confirmed", "Scope documented", "Timeline approved"],
            "requires_eqr": False,
            "estimated_hours": 4,
            "responsible_role": "Manager"
        },
        {
            "code": "IR02",
            "name": "Preliminary Data Assessment",
            "description": "Assess quality and completeness of preliminary client data",
            "outcomes": ["Data quality assessed", "Gaps identified", "Collection plan prepared"],
            "requires_eqr": False,
            "estimated_hours": 3,
            "responsible_role": "Associate"
        },
        {
            "code": "IR03",
            "name": "Accounting Policies Review",
            "description": "Review and document client's accounting policies",
            "outcomes": ["Policies documented", "Consistency verified", "Deviations noted"],
            "requires_eqr": False,
            "estimated_hours": 3,
            "responsible_role": "Associate"
        },
        {
            "code": "IR04",
            "name": "Procedures & Standards Planning",
            "description": "Plan compilation procedures and applicable standards",
            "outcomes": ["Procedures outlined", "Standards mapped", "Checklist prepared"],
            "requires_eqr": False,
            "estimated_hours": 3,
            "responsible_role": "Manager"
        }
    ],
    "DATA_GATHERING": [
        {
            "code": "DG01",
            "name": "Data Source Identification",
            "description": "Identify and document all data sources",
            "outcomes": ["Sources identified", "Access confirmed", "Format verified"],
            "requires_eqr": False,
            "estimated_hours": 4,
            "responsible_role": "Associate"
        },
        {
            "code": "DG02",
            "name": "Data Collection & Extraction",
            "description": "Collect and extract data from identified sources",
            "outcomes": ["Data extracted", "Completeness verified", "Stored securely"],
            "requires_eqr": False,
            "estimated_hours": 6,
            "responsible_role": "Associate"
        },
        {
            "code": "DG03",
            "name": "Data Reconciliation",
            "description": "Reconcile data between sources and verify accuracy",
            "outcomes": ["Reconciliation completed", "Differences resolved", "Adjustments documented"],
            "requires_eqr": False,
            "estimated_hours": 5,
            "responsible_role": "Senior Associate"
        },
        {
            "code": "DG04",
            "name": "Data Validation & Testing",
            "description": "Validate data completeness and perform analytical testing",
            "outcomes": ["Data validated", "Anomalies investigated", "Approval obtained"],
            "requires_eqr": False,
            "estimated_hours": 4,
            "responsible_role": "Senior Associate"
        }
    ],
    "ACCOUNTING_REVIEW": [
        {
            "code": "AR01",
            "name": "Accounting Policy Compliance",
            "description": "Review and verify client's accounting policies are appropriate and consistently applied",
            "outcomes": ["Policies reviewed", "Compliance confirmed", "Exceptions documented"],
            "requires_eqr": False,
            "estimated_hours": 4,
            "responsible_role": "Associate"
        },
        {
            "code": "AR02",
            "name": "Accounting Estimates Review",
            "description": "Evaluate reasonableness of accounting estimates and judgments",
            "outcomes": ["Estimates evaluated", "Support reviewed", "Reasonableness confirmed"],
            "requires_eqr": False,
            "estimated_hours": 5,
            "responsible_role": "Senior Associate"
        },
        {
            "code": "AR03",
            "name": "Related Party Transactions Review",
            "description": "Identify and review all related party transactions",
            "outcomes": ["Transactions identified", "Appropriateness confirmed", "Disclosures prepared"],
            "requires_eqr": True,
            "estimated_hours": 4,
            "responsible_role": "Manager"
        },
        {
            "code": "AR04",
            "name": "Subsequent Events Review",
            "description": "Review for subsequent events requiring disclosure",
            "outcomes": ["Events identified", "Disclosure determined", "Documentation complete"],
            "requires_eqr": False,
            "estimated_hours": 3,
            "responsible_role": "Associate"
        }
    ],
    "COMPILATION_PROCEDURES": [
        {
            "code": "CP01",
            "name": "Trial Balance Preparation",
            "description": "Prepare trial balance and verify general ledger controls",
            "outcomes": ["Trial balance prepared", "Controls verified", "Reconciliation complete"],
            "requires_eqr": False,
            "estimated_hours": 4,
            "responsible_role": "Associate"
        },
        {
            "code": "CP02",
            "name": "Adjustments & Reclassifications",
            "description": "Record necessary adjustments and reclassifications",
            "outcomes": ["Adjustments recorded", "Journal entries documented", "Approval obtained"],
            "requires_eqr": False,
            "estimated_hours": 5,
            "responsible_role": "Senior Associate"
        },
        {
            "code": "CP03",
            "name": "Consolidation (if applicable)",
            "description": "Consolidate multiple entities or segments if required",
            "outcomes": ["Consolidation completed", "Eliminations documented", "Verification complete"],
            "requires_eqr": False,
            "estimated_hours": 6,
            "responsible_role": "Senior Associate"
        },
        {
            "code": "CP04",
            "name": "Financial Statement Preparation",
            "description": "Prepare complete financial statements from trial balance",
            "outcomes": ["Statements prepared", "Formatting verified", "Accuracy confirmed"],
            "requires_eqr": False,
            "estimated_hours": 6,
            "responsible_role": "Senior Associate"
        },
        {
            "code": "CP05",
            "name": "Disclosure Notes Preparation",
            "description": "Prepare all required accounting policy and other disclosure notes",
            "outcomes": ["Notes prepared", "Standards compliance verified", "Completeness confirmed"],
            "requires_eqr": True,
            "estimated_hours": 7,
            "responsible_role": "Manager"
        }
    ],
    "QUALITY_CONTROL": [
        {
            "code": "QC01",
            "name": "Compilation Quality Review",
            "description": "Manager review of compilation process and results",
            "outcomes": ["Process reviewed", "Issues identified", "Corrections made"],
            "requires_eqr": False,
            "estimated_hours": 4,
            "responsible_role": "Manager"
        },
        {
            "code": "QC02",
            "name": "Standards & Compliance Verification",
            "description": "Verify compliance with SSAP and other applicable standards",
            "outcomes": ["Standards verified", "Compliance confirmed", "Exceptions noted"],
            "requires_eqr": True,
            "estimated_hours": 4,
            "responsible_role": "Partner"
        },
        {
            "code": "QC03",
            "name": "Disclosure Checklist Completion",
            "description": "Complete disclosure checklist and verify all items addressed",
            "outcomes": ["Checklist completed", "All items addressed", "Sign-off obtained"],
            "requires_eqr": False,
            "estimated_hours": 3,
            "responsible_role": "Associate"
        },
        {
            "code": "QC04",
            "name": "Engagement Quality Control Review",
            "description": "EQR partner review of key decisions and documentation",
            "outcomes": ["EQR review completed", "Key items verified", "Approval provided"],
            "requires_eqr": True,
            "estimated_hours": 4,
            "responsible_role": "Partner"
        }
    ],
    "DOCUMENTATION": [
        {
            "code": "DOC01",
            "name": "Working Papers Organization",
            "description": "Organize and index all compilation working papers",
            "outcomes": ["Papers organized", "Index prepared", "Filing complete"],
            "requires_eqr": False,
            "estimated_hours": 3,
            "responsible_role": "Associate"
        },
        {
            "code": "DOC02",
            "name": "Evidence & Support Documentation",
            "description": "File all supporting evidence and calculations",
            "outcomes": ["Evidence filed", "References documented", "Traceability confirmed"],
            "requires_eqr": False,
            "estimated_hours": 4,
            "responsible_role": "Associate"
        },
        {
            "code": "DOC03",
            "name": "Engagement Documentation Completion",
            "description": "Complete all engagement documentation requirements",
            "outcomes": ["Documentation complete", "Sign-off checklist signed", "File closure"],
            "requires_eqr": True,
            "estimated_hours": 3,
            "responsible_role": "Manager"
        }
    ],
    "CLIENT_REVIEW": [
        {
            "code": "CR01",
            "name": "Client Communication & Review",
            "description": "Present compiled statements to client for review and approval",
            "outcomes": ["Statements presented", "Client feedback received", "Changes implemented"],
            "requires_eqr": False,
            "estimated_hours": 3,
            "responsible_role": "Manager"
        },
        {
            "code": "CR02",
            "name": "Management Letter & Issues",
            "description": "Prepare management letter addressing any identified issues",
            "outcomes": ["Letter prepared", "Issues documented", "Recommendations provided"],
            "requires_eqr": False,
            "estimated_hours": 4,
            "responsible_role": "Senior Associate"
        },
        {
            "code": "CR03",
            "name": "Client Revisions & Final Approval",
            "description": "Implement client revisions and obtain final approval",
            "outcomes": ["Revisions completed", "Client approved", "Final docs ready"],
            "requires_eqr": False,
            "estimated_hours": 2,
            "responsible_role": "Manager"
        }
    ],
    "FINAL_DELIVERY": [
        {
            "code": "FD01",
            "name": "Report Finalization & Delivery",
            "description": "Finalize compiled financial statements and deliver to client",
            "outcomes": ["Report finalized", "Delivery confirmed", "Client received"],
            "requires_eqr": False,
            "estimated_hours": 2,
            "responsible_role": "Manager"
        },
        {
            "code": "FD02",
            "name": "File Closure & Archival",
            "description": "Archive compilation engagement file for record retention",
            "outcomes": ["File archived", "Location documented", "Access configured"],
            "requires_eqr": False,
            "estimated_hours": 2,
            "responsible_role": "Associate"
        },
        {
            "code": "FD03",
            "name": "Post-Delivery Support & Follow-up",
            "description": "Provide post-delivery support and follow-up as needed",
            "outcomes": ["Support provided", "Issues resolved", "Engagement closed"],
            "requires_eqr": False,
            "estimated_hours": 1,
            "responsible_role": "Manager"
        }
    ]
}

# ==================== DATABASE MODELS ====================

# Models are imported from models.py

# ==================== PYDANTIC SCHEMAS ====================

class CompilationWorkStepCreate(BaseModel):
    """Schema for creating compilation work steps"""
    engagement_id: str
    phase: str = Field(..., description="Compilation phase")
    
class CompilationStepSignOffPrepare(BaseModel):
    """Schema for preparer submission"""
    step_id: str
    engagement_id: str
    preparation_notes: str
    evidence_submitted: List[Dict[str, str]] = Field(default_factory=list)

class CompilationStepSignOffReview(BaseModel):
    """Schema for manager review"""
    signoff_id: str
    reviewer_status: str = Field(..., description="APPROVED, NEEDS_REVISION, or REJECTED")
    reviewer_comments: str = ""
    review_hours: float = 0

class CompilationStepSignOffApprove(BaseModel):
    """Schema for partner approval"""
    signoff_id: str
    approver_status: str = Field(..., description="APPROVED or REJECTED")
    approver_comments: str = ""
    approval_hours: float = 0

class CompilationStepSignOffQC(BaseModel):
    """Schema for QC/EQR approval"""
    signoff_id: str
    qc_status: str = Field(..., description="APPROVED or REJECTED")
    qc_comments: str = ""
    qc_hours: float = 0

class CompilationWorkStepResponse(BaseModel):
    """Response schema for work step"""
    step_id: str
    engagement_id: str
    phase: str
    step_code: str
    step_name: str
    description: Optional[str]
    outcomes: List[str]
    requires_eqr: bool
    estimated_hours: float
    responsible_role: str
    current_status: str
    progress_percentage: int
    
    class Config:
        from_attributes = True

class CompilationApprovalMatrixItem(BaseModel):
    """Item in approval matrix dashboard"""
    step_code: str
    step_name: str
    phase: str
    preparer_status: str
    reviewer_status: str
    approver_status: str
    qc_status: Optional[str]
    overall_status: str
    days_pending: Optional[int]
    requires_eqr: bool

# ==================== HELPER FUNCTIONS ====================

def create_compilation_reminders(db: Session, signoff_id: str, engagement_id: str, step_data: dict):
    """Create initial reminders for work step"""
    signoff = db.query(CompilationStepSignOff).filter(
        CompilationStepSignOff.signoff_id == signoff_id
    ).first()
    
    if not signoff:
        return
    
    # Create reminder for reviewer
    reviewer_reminder = CompilationApprovalReminder(
        signoff_id=signoff_id,
        engagement_id=engagement_id,
        assigned_to_user_id=0,  # Will be set by engagement manager
        reminder_type="REVIEWER_PENDING",
        due_date=datetime.utcnow() + timedelta(days=2)
    )
    db.add(reviewer_reminder)
    
    if step_data.get("requires_eqr"):
        # Create reminder for QC reviewer
        qc_reminder = CompilationApprovalReminder(
            signoff_id=signoff_id,
            engagement_id=engagement_id,
            assigned_to_user_id=0,  # Will be set by EQR partner
            reminder_type="QC_PENDING",
            due_date=datetime.utcnow() + timedelta(days=3)
        )
        db.add(qc_reminder)
    
    db.commit()

def check_phase_completion(db: Session, engagement_id: str, phase: str) -> Dict[str, Any]:
    """Check completion status of all steps in a phase"""
    steps = db.query(CompilationWorkStep).filter(
        CompilationWorkStep.engagement_id == engagement_id,
        CompilationWorkStep.phase == phase
    ).all()
    
    if not steps:
        return {"phase": phase, "total_steps": 0, "completed": 0, "percentage": 0}
    
    completed = sum(1 for s in steps if s.current_status == "APPROVED")
    total = len(steps)
    
    return {
        "phase": phase,
        "total_steps": total,
        "completed": completed,
        "percentage": (completed / total * 100) if total > 0 else 0
    }

# ==================== API ENDPOINTS ====================

@router.post("/initialize")
def initialize_compilation_work_steps(
    request: CompilationWorkStepCreate,
    db: Session = Depends(get_db),
    current_user: User = Depends(has_role(["Manager", "Partner", "Admin"]))
):
    """
    Initialize all compilation work steps for an engagement.
    
    Creates:
    - 30 work steps across 8 phases
    - Sign-off tracking records
    - Automated reminder system
    - Audit trail logging
    
    Parameters:
    - engagement_id: ID of compilation engagement
    - phase: Optional (INITIAL_REVIEW, DATA_GATHERING, ACCOUNTING_REVIEW, COMPILATION_PROCEDURES, QUALITY_CONTROL, DOCUMENTATION, CLIENT_REVIEW, FINAL_DELIVERY)
    
    Example:
    POST /api/v1/compilation-work-signoff/initialize
    {
      "engagement_id": "C2025-CLIENT01",
      "phase": "INITIAL_REVIEW"
    }
    """
    
    engagement = db.query(Engagement).filter(
        Engagement.engagement_id == request.engagement_id
    ).first()
    
    if not engagement:
        raise HTTPException(status_code=404, detail="Engagement not found")
    
    # Check if steps already exist
    existing = db.query(CompilationWorkStep).filter(
        CompilationWorkStep.engagement_id == request.engagement_id
    ).first()
    
    if existing:
        raise HTTPException(status_code=400, detail="Work steps already initialized for this engagement")
    
    try:
        steps_created = 0
        
        for phase, steps in COMPILATION_WORK_STEPS.items():
            for step_data in steps:
                # Create work step
                work_step = CompilationWorkStep(
                    engagement_id=request.engagement_id,
                    phase=phase,
                    step_code=step_data["code"],
                    step_name=step_data["name"],
                    description=step_data["description"],
                    outcomes=step_data["outcomes"],
                    requires_eqr=step_data.get("requires_eqr", False),
                    estimated_hours=step_data.get("estimated_hours", 0),
                    responsible_role=step_data.get("responsible_role", ""),
                    current_status="NOT_STARTED"
                )
                db.add(work_step)
                db.flush()
                
                # Create sign-off record
                signoff = CompilationStepSignOff(
                    step_id=work_step.step_id,
                    engagement_id=request.engagement_id,
                    overall_status="NOT_STARTED"
                )
                db.add(signoff)
                db.flush()
                
                # Create reminders
                create_compilation_reminders(db, signoff.signoff_id, request.engagement_id, step_data)
                
                steps_created += 1
        
        # Create audit trail entry
        trail = CompilationSignOffAuditTrail(
            signoff_id="SYSTEM",
            engagement_id=request.engagement_id,
            action="work_steps_initialized",
            action_by_user_id=current_user.id,
            status_after="INITIALIZED",
            level="SYSTEM",
            comments=f"All {steps_created} work steps initialized for compilation engagement"
        )
        db.add(trail)
        db.commit()
        
        return {
            "status": "success",
            "engagement_id": request.engagement_id,
            "total_steps_created": steps_created,
            "phases": len(COMPILATION_WORK_STEPS),
            "message": f"Successfully created {steps_created} work steps across {len(COMPILATION_WORK_STEPS)} phases"
        }
    except Exception as e:
        db.rollback()
        raise HTTPException(status_code=500, detail=f"Error initializing work steps: {str(e)}")

@router.get("/work-steps/{engagement_id}")
def get_compilation_work_steps(
    engagement_id: str,
    phase: Optional[str] = Query(None, description="Filter by phase"),
    db: Session = Depends(get_db),
    current_user: User = Depends(has_role(settings.ROLES))
):
    """
    Get compilation work steps for an engagement.
    
    Parameters:
    - engagement_id: Compilation engagement ID
    - phase: Optional (INITIAL_REVIEW, DATA_GATHERING, ACCOUNTING_REVIEW, COMPILATION_PROCEDURES, QUALITY_CONTROL, DOCUMENTATION, CLIENT_REVIEW, FINAL_DELIVERY)
    
    Example:
    GET /api/v1/compilation-work-signoff/work-steps/C2025-CLIENT01?phase=INITIAL_REVIEW
    """
    
    query = db.query(CompilationWorkStep).filter(
        CompilationWorkStep.engagement_id == engagement_id
    )
    
    if phase:
        query = query.filter(CompilationWorkStep.phase == phase)
    
    steps = query.order_by(CompilationWorkStep.phase).all()
    
    if not steps:
        raise HTTPException(status_code=404, detail="No work steps found for this engagement")
    
    return [CompilationWorkStepResponse.from_orm(step) for step in steps]

@router.post("/signoff/prepare")
def prepare_compilation_step(
    request: CompilationStepSignOffPrepare,
    db: Session = Depends(get_db),
    current_user: User = Depends(has_role(["Associate", "Senior Associate", "Manager", "Partner"]))
):
    """
    Preparer submits completed work step with evidence.
    
    Step Status Flow: NOT_STARTED → IN_PROGRESS → SUBMITTED
    
    Example:
    POST /api/v1/compilation-work-signoff/signoff/prepare
    {
      "step_id": "step_uuid_123",
      "engagement_id": "C2025-CLIENT01",
      "preparation_notes": "Completed revenue reconciliation for 2024 with all supporting documents",
      "evidence_submitted": [
        {"name": "Revenue Schedule", "path": "/files/revenue_2024.xlsx"},
        {"name": "Bank Reconciliation", "path": "/files/bank_recon.xlsx"}
      ]
    }
    """
    
    signoff = db.query(CompilationStepSignOff).filter(
        CompilationStepSignOff.signoff_id == request.step_id
    ).first()
    
    if not signoff:
        raise HTTPException(status_code=404, detail="Sign-off record not found")
    
    signoff.prepared_by_user_id = current_user.id
    signoff.prepared_date = datetime.utcnow()
    signoff.preparation_notes = request.preparation_notes
    signoff.evidence_submitted = request.evidence_submitted
    signoff.preparer_status = "SUBMITTED"
    signoff.overall_status = "SUBMITTED"
    
    # Update work step status
    work_step = db.query(CompilationWorkStep).filter(
        CompilationWorkStep.step_id == signoff.step_id
    ).first()
    
    if work_step:
        work_step.current_status = "SUBMITTED"
        work_step.progress_percentage = 25
    
    # Log to audit trail
    trail = CompilationSignOffAuditTrail(
        signoff_id=signoff.signoff_id,
        engagement_id=signoff.engagement_id,
        action="prepared",
        action_by_user_id=current_user.id,
        status_before="NOT_STARTED",
        status_after="SUBMITTED",
        level="PREPARER",
        comments=request.preparation_notes
    )
    db.add(trail)
    db.commit()
    
    return {
        "status": "success",
        "signoff_id": signoff.signoff_id,
        "message": "Work step submitted for review",
        "next_action": "Awaiting manager review"
    }

@router.post("/signoff/review")
def review_compilation_step(
    request: CompilationStepSignOffReview,
    db: Session = Depends(get_db),
    current_user: User = Depends(has_role(["Manager", "Senior Associate", "Partner"]))
):
    """
    Manager reviews prepared work step.
    
    Step Status Flow: SUBMITTED → APPROVED or NEEDS_REVISION
    
    Reviewer status values:
    - APPROVED: Work meets quality standards
    - NEEDS_REVISION: Requires changes before approval
    - REJECTED: Does not meet standards, restart required
    
    Example:
    POST /api/v1/compilation-work-signoff/signoff/review
    {
      "signoff_id": "signoff_uuid_123",
      "reviewer_status": "APPROVED",
      "reviewer_comments": "Reconciliation properly documented and supported",
      "review_hours": 1.5
    }
    """
    
    signoff = db.query(CompilationStepSignOff).filter(
        CompilationStepSignOff.signoff_id == request.signoff_id
    ).first()
    
    if not signoff:
        raise HTTPException(status_code=404, detail="Sign-off record not found")
    
    if signoff.preparer_status != "SUBMITTED":
        raise HTTPException(status_code=400, detail="Work step must be submitted before review")
    
    signoff.reviewed_by_user_id = current_user.id
    signoff.reviewed_date = datetime.utcnow()
    signoff.reviewer_comments = request.reviewer_comments
    signoff.reviewer_status = request.reviewer_status
    signoff.review_hours = request.review_hours
    
    # Determine overall status
    if request.reviewer_status == "NEEDS_REVISION":
        signoff.overall_status = "NEEDS_REVISION"
    elif request.reviewer_status == "REJECTED":
        signoff.overall_status = "REJECTED"
    else:  # APPROVED
        signoff.overall_status = "APPROVED" if not db.query(CompilationWorkStep).filter(
            CompilationWorkStep.step_id == signoff.step_id
        ).first().requires_eqr else "PENDING_QC"
    
    # Update work step
    work_step = db.query(CompilationWorkStep).filter(
        CompilationWorkStep.step_id == signoff.step_id
    ).first()
    
    if work_step:
        if request.reviewer_status == "NEEDS_REVISION":
            work_step.current_status = "NEEDS_REVISION"
            work_step.progress_percentage = 40
        else:
            work_step.current_status = request.reviewer_status
            work_step.progress_percentage = 50
    
    # Log to audit trail
    trail = CompilationSignOffAuditTrail(
        signoff_id=signoff.signoff_id,
        engagement_id=signoff.engagement_id,
        action="reviewed",
        action_by_user_id=current_user.id,
        status_before="SUBMITTED",
        status_after=signoff.overall_status,
        level="REVIEWER",
        comments=request.reviewer_comments,
        hours_spent=request.review_hours
    )
    db.add(trail)
    db.commit()
    
    return {
        "status": "success",
        "signoff_id": signoff.signoff_id,
        "reviewer_status": request.reviewer_status,
        "message": f"Work step reviewed: {request.reviewer_status}",
        "next_action": "Awaiting partner approval" if request.reviewer_status == "APPROVED" else "Return to preparer for revision"
    }

@router.post("/signoff/approve")
def approve_compilation_step(
    request: CompilationStepSignOffApprove,
    db: Session = Depends(get_db),
    current_user: User = Depends(has_role(["Partner", "Manager"]))
):
    """
    Partner provides final approval.
    
    Step Status Flow: PENDING_APPROVAL → APPROVED or REJECTED
    
    Example:
    POST /api/v1/compilation-work-signoff/signoff/approve
    {
      "signoff_id": "signoff_uuid_123",
      "approver_status": "APPROVED",
      "approver_comments": "Revenue testing appropriately scoped and completed",
      "approval_hours": 0.5
    }
    """
    
    signoff = db.query(CompilationStepSignOff).filter(
        CompilationStepSignOff.signoff_id == request.signoff_id
    ).first()
    
    if not signoff:
        raise HTTPException(status_code=404, detail="Sign-off record not found")
    
    if signoff.reviewer_status != "APPROVED":
        raise HTTPException(status_code=400, detail="Manager review must be approved before partner approval")
    
    signoff.approved_by_user_id = current_user.id
    signoff.approval_date = datetime.utcnow()
    signoff.approver_comments = request.approver_comments
    signoff.approver_status = request.approver_status
    signoff.approval_hours = request.approval_hours
    
    # Check if QC review is required
    work_step = db.query(CompilationWorkStep).filter(
        CompilationWorkStep.step_id == signoff.step_id
    ).first()
    
    if request.approver_status == "APPROVED":
        if work_step and work_step.requires_eqr:
            signoff.overall_status = "PENDING_QC"
            work_step.progress_percentage = 75
        else:
            signoff.overall_status = "APPROVED"
            signoff.final_approval_date = datetime.utcnow()
            work_step.progress_percentage = 100
            work_step.current_status = "APPROVED"
    else:
        signoff.overall_status = "REJECTED"
        work_step.current_status = "REJECTED"
    
    # Log to audit trail
    trail = CompilationSignOffAuditTrail(
        signoff_id=signoff.signoff_id,
        engagement_id=signoff.engagement_id,
        action="approved",
        action_by_user_id=current_user.id,
        status_before="PENDING_APPROVAL",
        status_after=signoff.overall_status,
        level="APPROVER",
        comments=request.approver_comments,
        hours_spent=request.approval_hours
    )
    db.add(trail)
    db.commit()
    
    return {
        "status": "success",
        "signoff_id": signoff.signoff_id,
        "approver_status": request.approver_status,
        "message": f"Work step approved by partner: {request.approver_status}",
        "next_action": "QC review required" if (work_step and work_step.requires_eqr) else "Work step complete"
    }

@router.post("/signoff/qc-approval")
def qc_approve_compilation_step(
    request: CompilationStepSignOffQC,
    db: Session = Depends(get_db),
    current_user: User = Depends(has_role(["Partner"]))
):
    """
    EQR/QC Partner provides quality control approval.
    
    Step Status Flow: PENDING_QC → APPROVED or REJECTED
    
    Example:
    POST /api/v1/compilation-work-signoff/signoff/qc-approval
    {
      "signoff_id": "signoff_uuid_123",
      "qc_status": "APPROVED",
      "qc_comments": "Related party disclosures appropriately reviewed and complete",
      "qc_hours": 1.0
    }
    """
    
    signoff = db.query(CompilationStepSignOff).filter(
        CompilationStepSignOff.signoff_id == request.signoff_id
    ).first()
    
    if not signoff:
        raise HTTPException(status_code=404, detail="Sign-off record not found")
    
    if signoff.overall_status != "PENDING_QC":
        raise HTTPException(status_code=400, detail="QC review only applies to steps requiring EQR")
    
    signoff.qc_reviewed_by_user_id = current_user.id
    signoff.qc_review_date = datetime.utcnow()
    signoff.qc_comments = request.qc_comments
    signoff.qc_status = request.qc_status
    signoff.qc_hours = request.qc_hours
    
    if request.qc_status == "APPROVED":
        signoff.overall_status = "APPROVED"
        signoff.final_approval_date = datetime.utcnow()
    else:
        signoff.overall_status = "REJECTED"
    
    # Update work step
    work_step = db.query(CompilationWorkStep).filter(
        CompilationWorkStep.step_id == signoff.step_id
    ).first()
    
    if work_step:
        if request.qc_status == "APPROVED":
            work_step.current_status = "APPROVED"
            work_step.progress_percentage = 100
        else:
            work_step.current_status = "REJECTED"
    
    # Log to audit trail
    trail = CompilationSignOffAuditTrail(
        signoff_id=signoff.signoff_id,
        engagement_id=signoff.engagement_id,
        action="qc_approved",
        action_by_user_id=current_user.id,
        status_before="PENDING_QC",
        status_after=signoff.overall_status,
        level="QC_APPROVER",
        comments=request.qc_comments,
        hours_spent=request.qc_hours
    )
    db.add(trail)
    db.commit()
    
    return {
        "status": "success",
        "signoff_id": signoff.signoff_id,
        "qc_status": request.qc_status,
        "message": f"QC approval completed: {request.qc_status}",
        "next_action": "Work step complete" if request.qc_status == "APPROVED" else "Return to reviewer for revision"
    }

@router.get("/approval-matrix/{engagement_id}")
def get_approval_matrix_dashboard(
    engagement_id: str,
    db: Session = Depends(get_db),
    current_user: User = Depends(has_role(["Manager", "Partner", "Admin"]))
):
    """
    Get comprehensive approval matrix dashboard for engagement.
    
    Shows:
    - Phase-by-phase completion status
    - Step-by-step approval progress
    - Days pending for each step
    - EQR requirements and status
    - Overall engagement completion percentage
    
    Example:
    GET /api/v1/compilation-work-signoff/approval-matrix/C2025-CLIENT01
    """
    
    phases_data = {}
    total_steps = 0
    completed_steps = 0
    
    for phase in CompilationPhaseEnum:
        phase_completion = check_phase_completion(db, engagement_id, phase.value)
        phases_data[phase.value] = phase_completion
        total_steps += phase_completion["total_steps"]
        completed_steps += phase_completion["completed"]
        
        # Get detailed steps for phase
        steps = db.query(CompilationWorkStep).filter(
            CompilationWorkStep.engagement_id == engagement_id,
            CompilationWorkStep.phase == phase.value
        ).all()
        
        steps_detail = []
        for step in steps:
            signoff = db.query(CompilationStepSignOff).filter(
                CompilationStepSignOff.step_id == step.step_id
            ).first()
            
            days_pending = None
            if signoff and signoff.prepared_date:
                days_pending = (datetime.utcnow() - signoff.prepared_date).days
            
            steps_detail.append({
                "step_code": step.step_code,
                "step_name": step.step_name,
                "phase": phase.value,
                "preparer_status": signoff.preparer_status if signoff else "NOT_STARTED",
                "reviewer_status": signoff.reviewer_status if signoff else "NOT_STARTED",
                "approver_status": signoff.approver_status if signoff else "NOT_STARTED",
                "qc_status": signoff.qc_status if signoff else "N/A",
                "overall_status": signoff.overall_status if signoff else "NOT_STARTED",
                "days_pending": days_pending,
                "requires_eqr": step.requires_eqr
            })
        
        phases_data[phase.value]["steps"] = steps_detail
    
    overall_completion = (completed_steps / total_steps * 100) if total_steps > 0 else 0
    
    return {
        "engagement_id": engagement_id,
        "overall_completion_percentage": round(overall_completion, 2),
        "total_steps": total_steps,
        "completed_steps": completed_steps,
        "pending_steps": total_steps - completed_steps,
        "phases": phases_data,
        "timestamp": datetime.utcnow()
    }

@router.get("/pending-approvals")
def get_pending_approvals(
    role: Optional[str] = Query(None),
    db: Session = Depends(get_db),
    current_user: User = Depends(has_role(["Manager", "Partner", "Admin"]))
):
    """
    Get all pending approvals for current user by role.
    
    Shows:
    - Pending manager reviews
    - Pending partner approvals
    - Pending QC reviews
    - Days pending for each item
    
    Parameters:
    - role: Optional (REVIEWER, APPROVER, QC_APPROVER)
    
    Example:
    GET /api/v1/compilation-work-signoff/pending-approvals?role=APPROVER
    """
    
    query = db.query(CompilationStepSignOff, CompilationWorkStep).join(
        CompilationWorkStep,
        CompilationStepSignOff.step_id == CompilationWorkStep.step_id
    )
    
    if role == "REVIEWER" or role is None:
        query = query.filter(
            CompilationStepSignOff.preparer_status == "SUBMITTED",
            CompilationStepSignOff.reviewer_status == "NOT_STARTED"
        )
    elif role == "APPROVER":
        query = query.filter(
            CompilationStepSignOff.reviewer_status == "APPROVED",
            CompilationStepSignOff.approver_status == "NOT_STARTED"
        )
    elif role == "QC_APPROVER":
        query = query.filter(
            CompilationStepSignOff.overall_status == "PENDING_QC"
        )
    
    results = query.all()
    
    pending_items = []
    for signoff, step in results:
        pending_items.append({
            "signoff_id": signoff.signoff_id,
            "engagement_id": signoff.engagement_id,
            "step_code": step.step_code,
            "step_name": step.step_name,
            "phase": step.phase,
            "submitted_date": signoff.prepared_date,
            "days_pending": (datetime.utcnow() - signoff.prepared_date).days if signoff.prepared_date else None,
            "requires_eqr": step.requires_eqr,
            "preparer": signoff.prepared_by_user_id
        })
    
    return {
        "pending_count": len(pending_items),
        "items": pending_items,
        "timestamp": datetime.utcnow()
    }

@router.get("/reminders/{user_id}")
def get_user_reminders(
    user_id: int,
    status: Optional[str] = Query(None),
    db: Session = Depends(get_db),
    current_user: User = Depends(has_role(settings.ROLES))
):
    """
    Get pending reminders for a user.
    
    Parameters:
    - user_id: User ID to get reminders for
    - status: Optional filter (PENDING, SENT, ACKNOWLEDGED)
    
    Example:
    GET /api/v1/compilation-work-signoff/reminders/123?status=PENDING
    """
    
    query = db.query(CompilationApprovalReminder).filter(
        CompilationApprovalReminder.assigned_to_user_id == user_id
    )
    
    if status:
        query = query.filter(CompilationApprovalReminder.status == status)
    
    reminders = query.order_by(CompilationApprovalReminder.due_date).all()
    
    return {
        "user_id": user_id,
        "total_reminders": len(reminders),
        "reminders": [
            {
                "reminder_id": r.reminder_id,
                "engagement_id": r.engagement_id,
                "reminder_type": r.reminder_type,
                "due_date": r.due_date,
                "escalation_count": r.escalation_count,
                "status": r.status,
                "days_until_due": (r.due_date - datetime.utcnow()).days if r.due_date else 0
            }
            for r in reminders
        ],
        "timestamp": datetime.utcnow()
    }

@router.put("/reminders/{reminder_id}/acknowledge")
def acknowledge_reminder(
    reminder_id: str,
    db: Session = Depends(get_db),
    current_user: User = Depends(has_role(settings.ROLES))
):
    """
    Acknowledge a reminder.
    
    Example:
    PUT /api/v1/compilation-work-signoff/reminders/reminder_uuid_123/acknowledge
    """
    
    reminder = db.query(CompilationApprovalReminder).filter(
        CompilationApprovalReminder.reminder_id == reminder_id
    ).first()
    
    if not reminder:
        raise HTTPException(status_code=404, detail="Reminder not found")
    
    reminder.status = "ACKNOWLEDGED"
    reminder.acknowledged_date = datetime.utcnow()
    reminder.acknowledged_by_user_id = current_user.id
    
    db.commit()
    
    return {
        "status": "success",
        "reminder_id": reminder_id,
        "message": "Reminder acknowledged"
    }

@router.get("/audit-trail/{engagement_id}")
def get_compilation_audit_trail(
    engagement_id: str,
    step_id: Optional[str] = Query(None),
    action: Optional[str] = Query(None),
    db: Session = Depends(get_db),
    current_user: User = Depends(has_role(["Manager", "Partner", "Admin"]))
):
    """
    Get complete audit trail for compilation engagement.
    
    Shows all actions (prepare, review, approve, reject) with:
    - User who performed action
    - Timestamp
    - Status changes
    - Comments
    - Hours spent
    
    Parameters:
    - engagement_id: Required
    - step_id: Optional filter by step
    - action: Optional filter by action type
    
    Example:
    GET /api/v1/compilation-work-signoff/audit-trail/C2025-CLIENT01?step_id=step_uuid&action=approved
    """
    
    query = db.query(CompilationSignOffAuditTrail).filter(
        CompilationSignOffAuditTrail.engagement_id == engagement_id
    )
    
    if step_id:
        query = query.filter(CompilationSignOffAuditTrail.signoff_id == step_id)
    
    if action:
        query = query.filter(CompilationSignOffAuditTrail.action == action)
    
    trails = query.order_by(CompilationSignOffAuditTrail.action_date.desc()).all()
    
    return {
        "engagement_id": engagement_id,
        "total_actions": len(trails),
        "audit_trail": [
            {
                "trail_id": t.trail_id,
                "action": t.action,
                "action_date": t.action_date,
                "action_by_user_id": t.action_by_user_id,
                "level": t.level,
                "status_before": t.status_before,
                "status_after": t.status_after,
                "comments": t.comments,
                "hours_spent": t.hours_spent
            }
            for t in trails
        ],
        "timestamp": datetime.utcnow()
    }

@router.get("/dashboard/{engagement_id}")
def get_compilation_dashboard(
    engagement_id: str,
    db: Session = Depends(get_db),
    current_user: User = Depends(has_role(settings.ROLES))
):
    """
    Get comprehensive engagement dashboard.
    
    Executive summary showing:
    - Overall completion status
    - Phase progress
    - Critical items pending
    - EQR status
    - Timeline tracking
    - Resource allocation
    
    Example:
    GET /api/v1/compilation-work-signoff/dashboard/C2025-CLIENT01
    """
    
    engagement = db.query(Engagement).filter(
        Engagement.engagement_id == engagement_id
    ).first()
    
    if not engagement:
        raise HTTPException(status_code=404, detail="Engagement not found")
    
    # Get approval matrix data
    approval_data = {}
    total_estimated_hours = 0
    
    for phase, steps in COMPILATION_WORK_STEPS.items():
        phase_completion = check_phase_completion(db, engagement_id, phase)
        approval_data[phase] = phase_completion
        total_estimated_hours += sum(s.get("estimated_hours", 0) for s in steps)
    
    # Count EQR required steps
    eqr_steps = db.query(CompilationWorkStep).filter(
        CompilationWorkStep.engagement_id == engagement_id,
        CompilationWorkStep.requires_eqr == True
    ).all()
    
    eqr_completed = sum(1 for s in eqr_steps if s.current_status == "APPROVED")
    
    # Get critical pending items
    critical_pending = db.query(CompilationStepSignOff).filter(
        CompilationStepSignOff.engagement_id == engagement_id,
        CompilationStepSignOff.overall_status.in_(["SUBMITTED", "NEEDS_REVISION"])
    ).all()
    
    # Calculate totals
    all_steps = db.query(CompilationWorkStep).filter(
        CompilationWorkStep.engagement_id == engagement_id
    ).all()
    
    completed = sum(1 for s in all_steps if s.current_status == "APPROVED")
    total = len(all_steps)
    
    return {
        "engagement_id": engagement_id,
        "engagement_status": engagement.status,
        "overall_completion_percentage": round((completed / total * 100) if total > 0 else 0, 2),
        "progress": {
            "total_steps": total,
            "completed_steps": completed,
            "pending_steps": total - completed,
            "approval_by_phase": approval_data
        },
        "eqr_status": {
            "total_eqr_required": len(eqr_steps),
            "eqr_completed": eqr_completed,
            "eqr_pending": len(eqr_steps) - eqr_completed
        },
        "critical_items": {
            "count": len(critical_pending),
            "items": [
                {
                    "signoff_id": s.signoff_id,
                    "status": s.overall_status,
                    "days_pending": (datetime.utcnow() - s.prepared_date).days if s.prepared_date else 0
                }
                for s in critical_pending[:10]  # Top 10 most critical
            ]
        },
        "resource_allocation": {
            "total_estimated_hours": total_estimated_hours,
            "phases": len(COMPILATION_WORK_STEPS),
            "work_steps": total
        },
        "timestamp": datetime.utcnow()
    }
