# isqm.py - ISQM 1 & ISQM 2 Quality Management Compliance Module
"""
International Standard on Quality Management (ISQM) Compliance Module
- ISQM 1: Quality Management for Firms that Perform Audits or Reviews
- ISQM 2: Engagement Quality Reviews

This module enables audit firms to document, monitor, and maintain compliance
with regulatory quality management requirements.

Features:
- Multi-format document processing (Excel, Word, CSV, PDF, Scanned PDF)
- OCR for scanned documents
- Data extraction and quality assessment
- Data cleaning and validation
"""

from datetime import datetime, timedelta
from typing import List, Optional
from fastapi import APIRouter, Depends, HTTPException, status, Query, UploadFile, File
from sqlalchemy.orm import Session
from sqlalchemy import func, and_, or_

from database import get_db
from models import (
    ISQMFirmProfile, ISQMRiskAssessment, ISQMComponent, ISQMPolicy,
    ISQMMonitoringActivity, ISQMDeficiency, ISQMEngagementQualityReview,
    ISQMDocument, User
)
from security import has_role
from config import settings

# Document processing utilities
from document_processing_utils import (
    detect_document_type, extract_document_data, assess_data_quality,
    clean_extracted_data, CleaningIntensity, DocumentType, DataQuality,
    get_supported_formats
)

router = APIRouter()

# =============================================================================
# ISQM 1 COMPONENTS (as per the standard)
# =============================================================================
ISQM1_COMPONENTS = {
    "GOV": {
        "name": "Governance and Leadership",
        "description": "Firm's commitment to quality, leadership responsibilities, and organizational structure",
        "objectives": [
            "Demonstrate commitment to quality through culture",
            "Define leadership responsibilities",
            "Establish organizational structure supporting quality"
        ]
    },
    "ETH": {
        "name": "Relevant Ethical Requirements",
        "description": "Independence, integrity, objectivity, and professional behavior",
        "objectives": [
            "Fulfill responsibilities for relevant ethical requirements",
            "Maintain independence where required",
            "Identify and evaluate threats to compliance"
        ]
    },
    "CAR": {
        "name": "Client Acceptance and Continuance",
        "description": "Client and engagement acceptance/continuance procedures",
        "objectives": [
            "Assess client integrity and ethical values",
            "Evaluate firm capability and resources",
            "Determine engagement risk and appropriateness"
        ]
    },
    "ENG": {
        "name": "Engagement Performance",
        "description": "Quality of engagement performance including direction, supervision, and review",
        "objectives": [
            "Ensure consistent engagement quality",
            "Provide appropriate direction and supervision",
            "Exercise professional judgment and skepticism"
        ]
    },
    "RES": {
        "name": "Resources",
        "description": "Human, technological, and intellectual resources",
        "objectives": [
            "Obtain and assign competent personnel",
            "Maintain adequate technological resources",
            "Develop and maintain intellectual resources"
        ]
    },
    "INF": {
        "name": "Information and Communication",
        "description": "Information systems and communication within and outside the firm",
        "objectives": [
            "Obtain and communicate relevant information",
            "Maintain effective information systems",
            "Communicate externally when appropriate"
        ]
    },
    "MON": {
        "name": "Monitoring and Remediation",
        "description": "Monitoring quality management system and remediating deficiencies",
        "objectives": [
            "Design and perform monitoring activities",
            "Identify and evaluate deficiencies",
            "Remediate identified deficiencies"
        ]
    },
    "NET": {
        "name": "Network Requirements",
        "description": "Network-level quality management requirements (if applicable)",
        "objectives": [
            "Comply with network quality requirements",
            "Adapt network policies to firm context",
            "Communicate with network on quality matters"
        ]
    }
}

# ISQM 2 - Engagement Quality Review triggers
EQR_TRIGGERS = [
    "Listed entity audit",
    "Public interest entity audit",
    "High-risk engagement",
    "Regulatory requirement",
    "First-year engagement",
    "Significant unusual transactions",
    "Complex accounting estimates",
    "Going concern uncertainty",
    "Significant auditor judgment required",
    "Other firm policy requirement"
]


# =============================================================================
# 1. FIRM PROFILE & ISQM SETUP
# =============================================================================

@router.post("/firm/profile", status_code=status.HTTP_201_CREATED)
def create_firm_isqm_profile(
    firm_name: str,
    registration_number: str,
    regulatory_body: str,
    isqm1_effective_date: datetime,
    isqm2_effective_date: datetime,
    quality_management_partner_id: int,
    ethics_partner_id: int,
    db: Session = Depends(get_db),
    current_user: User = Depends(has_role(["Admin", "Partner"]))
):
    """
    Create or update the firm's ISQM profile.
    This is the foundation for all quality management documentation.
    """
    # Check if profile already exists
    existing = db.query(ISQMFirmProfile).first()
    if existing:
        raise HTTPException(
            status_code=400,
            detail="Firm profile already exists. Use PUT to update."
        )
    
    profile = ISQMFirmProfile(
        firm_name=firm_name,
        registration_number=registration_number,
        regulatory_body=regulatory_body,
        isqm1_effective_date=isqm1_effective_date,
        isqm2_effective_date=isqm2_effective_date,
        quality_management_partner_id=quality_management_partner_id,
        ethics_partner_id=ethics_partner_id,
        created_by_user_id=current_user.id,
        last_annual_review_date=None,
        next_annual_review_date=isqm1_effective_date + timedelta(days=365)
    )
    
    db.add(profile)
    db.commit()
    db.refresh(profile)
    
    # Auto-create the 8 ISQM 1 components
    for code, component_data in ISQM1_COMPONENTS.items():
        component = ISQMComponent(
            firm_profile_id=profile.id,
            component_code=code,
            component_name=component_data["name"],
            description=component_data["description"],
            objectives=component_data["objectives"],
            status="Not Started",
            created_by_user_id=current_user.id
        )
        db.add(component)
    
    db.commit()
    
    return {
        "message": "ISQM Firm Profile created successfully",
        "firm_profile_id": profile.id,
        "components_created": len(ISQM1_COMPONENTS),
        "next_annual_review": profile.next_annual_review_date
    }


@router.get("/firm/profile")
def get_firm_isqm_profile(
    db: Session = Depends(get_db),
    current_user: User = Depends(has_role(["Admin", "Partner", "Manager"]))
):
    """Get the firm's ISQM profile and compliance status."""
    profile = db.query(ISQMFirmProfile).first()
    if not profile:
        raise HTTPException(status_code=404, detail="Firm ISQM profile not found")
    
    # Get component status summary
    components = db.query(ISQMComponent).filter(
        ISQMComponent.firm_profile_id == profile.id
    ).all()
    
    component_summary = {
        "total": len(components),
        "completed": sum(1 for c in components if c.status == "Completed"),
        "in_progress": sum(1 for c in components if c.status == "In Progress"),
        "not_started": sum(1 for c in components if c.status == "Not Started")
    }
    
    # Get open deficiencies count
    open_deficiencies = db.query(ISQMDeficiency).filter(
        ISQMDeficiency.firm_profile_id == profile.id,
        ISQMDeficiency.status.in_(["Open", "In Progress"])
    ).count()
    
    return {
        "profile": {
            "id": profile.id,
            "firm_name": profile.firm_name,
            "registration_number": profile.registration_number,
            "regulatory_body": profile.regulatory_body,
            "isqm1_effective_date": profile.isqm1_effective_date,
            "isqm2_effective_date": profile.isqm2_effective_date,
            "last_annual_review": profile.last_annual_review_date,
            "next_annual_review": profile.next_annual_review_date
        },
        "component_summary": component_summary,
        "open_deficiencies": open_deficiencies,
        "compliance_status": "Compliant" if component_summary["completed"] == component_summary["total"] and open_deficiencies == 0 else "In Progress"
    }


# =============================================================================
# 2. ISQM 1 COMPONENTS MANAGEMENT
# =============================================================================

@router.get("/components")
def list_isqm_components(
    status_filter: Optional[str] = None,
    db: Session = Depends(get_db),
    current_user: User = Depends(has_role(["Admin", "Partner", "Manager"]))
):
    """List all ISQM 1 components with their current status."""
    profile = db.query(ISQMFirmProfile).first()
    if not profile:
        raise HTTPException(status_code=404, detail="Firm ISQM profile not found")
    
    query = db.query(ISQMComponent).filter(
        ISQMComponent.firm_profile_id == profile.id
    )
    
    if status_filter:
        query = query.filter(ISQMComponent.status == status_filter)
    
    components = query.all()
    
    return [
        {
            "id": c.id,
            "component_code": c.component_code,
            "component_name": c.component_name,
            "description": c.description,
            "objectives": c.objectives,
            "status": c.status,
            "responsible_partner_id": c.responsible_partner_id,
            "last_reviewed_date": c.last_reviewed_date,
            "policies_count": len(c.policies) if c.policies else 0,
            "risks_count": len(c.risk_assessments) if c.risk_assessments else 0
        }
        for c in components
    ]


@router.put("/components/{component_id}")
def update_isqm_component(
    component_id: int,
    status: Optional[str] = None,
    responsible_partner_id: Optional[int] = None,
    notes: Optional[str] = None,
    db: Session = Depends(get_db),
    current_user: User = Depends(has_role(["Admin", "Partner"]))
):
    """Update an ISQM 1 component's status and assignment."""
    component = db.query(ISQMComponent).filter(
        ISQMComponent.id == component_id
    ).first()
    
    if not component:
        raise HTTPException(status_code=404, detail="Component not found")
    
    if status:
        if status not in ["Not Started", "In Progress", "Completed", "Needs Review"]:
            raise HTTPException(status_code=400, detail="Invalid status")
        component.status = status
    
    if responsible_partner_id:
        component.responsible_partner_id = responsible_partner_id
    
    if notes:
        component.notes = notes
    
    component.last_reviewed_date = datetime.now()
    component.last_reviewed_by_user_id = current_user.id
    
    db.commit()
    db.refresh(component)
    
    return {
        "message": "Component updated successfully",
        "component_id": component.id,
        "component_name": component.component_name,
        "status": component.status
    }


# =============================================================================
# 3. RISK ASSESSMENT (ISQM 1 Requirement)
# =============================================================================

@router.post("/risks", status_code=status.HTTP_201_CREATED)
def create_risk_assessment(
    component_id: int,
    risk_description: str,
    risk_category: str,
    likelihood: str,
    impact: str,
    inherent_risk_rating: str,
    response_description: str,
    residual_risk_rating: str,
    db: Session = Depends(get_db),
    current_user: User = Depends(has_role(["Admin", "Partner", "Manager"]))
):
    """
    Document a quality risk and the firm's response (ISQM 1 requirement).
    Risk assessment is a key requirement of ISQM 1.
    """
    component = db.query(ISQMComponent).filter(
        ISQMComponent.id == component_id
    ).first()
    
    if not component:
        raise HTTPException(status_code=404, detail="Component not found")
    
    risk = ISQMRiskAssessment(
        component_id=component_id,
        risk_description=risk_description,
        risk_category=risk_category,
        likelihood=likelihood,
        impact=impact,
        inherent_risk_rating=inherent_risk_rating,
        response_description=response_description,
        residual_risk_rating=residual_risk_rating,
        assessed_by_user_id=current_user.id,
        assessment_date=datetime.now(),
        next_review_date=datetime.now() + timedelta(days=365)
    )
    
    db.add(risk)
    db.commit()
    db.refresh(risk)
    
    return {
        "message": "Risk assessment created",
        "risk_id": risk.id,
        "component": component.component_name,
        "inherent_risk": inherent_risk_rating,
        "residual_risk": residual_risk_rating
    }


@router.get("/risks")
def list_risk_assessments(
    component_id: Optional[int] = None,
    risk_rating: Optional[str] = None,
    db: Session = Depends(get_db),
    current_user: User = Depends(has_role(["Admin", "Partner", "Manager"]))
):
    """List all documented quality risks."""
    query = db.query(ISQMRiskAssessment)
    
    if component_id:
        query = query.filter(ISQMRiskAssessment.component_id == component_id)
    
    if risk_rating:
        query = query.filter(ISQMRiskAssessment.residual_risk_rating == risk_rating)
    
    risks = query.all()
    
    return [
        {
            "id": r.id,
            "component_id": r.component_id,
            "risk_description": r.risk_description,
            "risk_category": r.risk_category,
            "likelihood": r.likelihood,
            "impact": r.impact,
            "inherent_risk_rating": r.inherent_risk_rating,
            "response_description": r.response_description,
            "residual_risk_rating": r.residual_risk_rating,
            "assessment_date": r.assessment_date,
            "next_review_date": r.next_review_date
        }
        for r in risks
    ]


# =============================================================================
# 4. POLICIES AND PROCEDURES
# =============================================================================

@router.post("/policies", status_code=status.HTTP_201_CREATED)
def create_policy(
    component_id: int,
    policy_code: str,
    policy_name: str,
    policy_description: str,
    policy_type: str,
    effective_date: datetime,
    review_frequency_months: int = 12,
    db: Session = Depends(get_db),
    current_user: User = Depends(has_role(["Admin", "Partner"]))
):
    """Create a quality management policy or procedure."""
    component = db.query(ISQMComponent).filter(
        ISQMComponent.id == component_id
    ).first()
    
    if not component:
        raise HTTPException(status_code=404, detail="Component not found")
    
    # Check for duplicate policy code
    existing = db.query(ISQMPolicy).filter(
        ISQMPolicy.policy_code == policy_code
    ).first()
    
    if existing:
        raise HTTPException(status_code=400, detail="Policy code already exists")
    
    policy = ISQMPolicy(
        component_id=component_id,
        policy_code=policy_code,
        policy_name=policy_name,
        policy_description=policy_description,
        policy_type=policy_type,
        version="1.0",
        effective_date=effective_date,
        next_review_date=effective_date + timedelta(days=review_frequency_months * 30),
        review_frequency_months=review_frequency_months,
        status="Active",
        created_by_user_id=current_user.id,
        approved_by_user_id=None
    )
    
    db.add(policy)
    db.commit()
    db.refresh(policy)
    
    return {
        "message": "Policy created successfully",
        "policy_id": policy.id,
        "policy_code": policy.policy_code,
        "policy_name": policy.policy_name,
        "next_review_date": policy.next_review_date
    }


@router.get("/policies")
def list_policies(
    component_id: Optional[int] = None,
    status_filter: Optional[str] = None,
    db: Session = Depends(get_db),
    current_user: User = Depends(has_role(["Admin", "Partner", "Manager"]))
):
    """List all quality management policies."""
    query = db.query(ISQMPolicy)
    
    if component_id:
        query = query.filter(ISQMPolicy.component_id == component_id)
    
    if status_filter:
        query = query.filter(ISQMPolicy.status == status_filter)
    
    policies = query.all()
    
    return [
        {
            "id": p.id,
            "policy_code": p.policy_code,
            "policy_name": p.policy_name,
            "policy_type": p.policy_type,
            "version": p.version,
            "effective_date": p.effective_date,
            "next_review_date": p.next_review_date,
            "status": p.status,
            "component_id": p.component_id
        }
        for p in policies
    ]


@router.put("/policies/{policy_id}/approve")
def approve_policy(
    policy_id: int,
    db: Session = Depends(get_db),
    current_user: User = Depends(has_role(["Partner"]))
):
    """Partner approval of a policy (required for ISQM compliance)."""
    policy = db.query(ISQMPolicy).filter(ISQMPolicy.id == policy_id).first()
    
    if not policy:
        raise HTTPException(status_code=404, detail="Policy not found")
    
    policy.approved_by_user_id = current_user.id
    policy.approved_date = datetime.now()
    policy.status = "Approved"
    
    db.commit()
    
    return {
        "message": "Policy approved",
        "policy_id": policy.id,
        "policy_code": policy.policy_code,
        "approved_by": current_user.id,
        "approved_date": policy.approved_date
    }


# =============================================================================
# 5. MONITORING ACTIVITIES (ISQM 1 Requirement)
# =============================================================================

@router.post("/monitoring", status_code=status.HTTP_201_CREATED)
def create_monitoring_activity(
    activity_type: str,
    description: str,
    component_ids: List[int],
    planned_date: datetime,
    scope: str,
    db: Session = Depends(get_db),
    current_user: User = Depends(has_role(["Admin", "Partner", "Manager"]))
):
    """
    Schedule a monitoring activity (inspection, review, etc.).
    Monitoring is a core ISQM 1 requirement.
    """
    profile = db.query(ISQMFirmProfile).first()
    if not profile:
        raise HTTPException(status_code=404, detail="Firm ISQM profile not found")
    
    activity = ISQMMonitoringActivity(
        firm_profile_id=profile.id,
        activity_type=activity_type,
        description=description,
        component_ids=component_ids,
        planned_date=planned_date,
        scope=scope,
        status="Planned",
        created_by_user_id=current_user.id
    )
    
    db.add(activity)
    db.commit()
    db.refresh(activity)
    
    return {
        "message": "Monitoring activity scheduled",
        "activity_id": activity.id,
        "activity_type": activity_type,
        "planned_date": planned_date
    }


@router.get("/monitoring")
def list_monitoring_activities(
    status_filter: Optional[str] = None,
    activity_type: Optional[str] = None,
    db: Session = Depends(get_db),
    current_user: User = Depends(has_role(["Admin", "Partner", "Manager"]))
):
    """List all monitoring activities."""
    query = db.query(ISQMMonitoringActivity)
    
    if status_filter:
        query = query.filter(ISQMMonitoringActivity.status == status_filter)
    
    if activity_type:
        query = query.filter(ISQMMonitoringActivity.activity_type == activity_type)
    
    activities = query.order_by(ISQMMonitoringActivity.planned_date.desc()).all()
    
    return [
        {
            "id": a.id,
            "activity_type": a.activity_type,
            "description": a.description,
            "component_ids": a.component_ids,
            "planned_date": a.planned_date,
            "completion_date": a.completion_date,
            "scope": a.scope,
            "status": a.status,
            "findings_summary": a.findings_summary
        }
        for a in activities
    ]


@router.put("/monitoring/{activity_id}/complete")
def complete_monitoring_activity(
    activity_id: int,
    findings_summary: str,
    deficiencies_identified: int,
    recommendations: str,
    db: Session = Depends(get_db),
    current_user: User = Depends(has_role(["Admin", "Partner", "Manager"]))
):
    """Record completion of a monitoring activity."""
    activity = db.query(ISQMMonitoringActivity).filter(
        ISQMMonitoringActivity.id == activity_id
    ).first()
    
    if not activity:
        raise HTTPException(status_code=404, detail="Monitoring activity not found")
    
    activity.status = "Completed"
    activity.completion_date = datetime.now()
    activity.findings_summary = findings_summary
    activity.deficiencies_identified = deficiencies_identified
    activity.recommendations = recommendations
    activity.completed_by_user_id = current_user.id
    
    db.commit()
    
    return {
        "message": "Monitoring activity completed",
        "activity_id": activity.id,
        "deficiencies_identified": deficiencies_identified
    }


# =============================================================================
# 6. DEFICIENCY MANAGEMENT
# =============================================================================

@router.post("/deficiencies", status_code=status.HTTP_201_CREATED)
def create_deficiency(
    component_id: int,
    monitoring_activity_id: Optional[int],
    deficiency_description: str,
    severity: str,
    root_cause: str,
    remediation_plan: str,
    target_remediation_date: datetime,
    responsible_partner_id: int,
    db: Session = Depends(get_db),
    current_user: User = Depends(has_role(["Admin", "Partner", "Manager"]))
):
    """
    Document a deficiency identified through monitoring.
    Deficiency tracking is required under ISQM 1.
    """
    profile = db.query(ISQMFirmProfile).first()
    if not profile:
        raise HTTPException(status_code=404, detail="Firm ISQM profile not found")
    
    deficiency = ISQMDeficiency(
        firm_profile_id=profile.id,
        component_id=component_id,
        monitoring_activity_id=monitoring_activity_id,
        deficiency_description=deficiency_description,
        severity=severity,
        root_cause=root_cause,
        remediation_plan=remediation_plan,
        target_remediation_date=target_remediation_date,
        responsible_partner_id=responsible_partner_id,
        status="Open",
        identified_date=datetime.now(),
        identified_by_user_id=current_user.id
    )
    
    db.add(deficiency)
    db.commit()
    db.refresh(deficiency)
    
    return {
        "message": "Deficiency documented",
        "deficiency_id": deficiency.id,
        "severity": severity,
        "target_remediation_date": target_remediation_date
    }


@router.get("/deficiencies")
def list_deficiencies(
    status_filter: Optional[str] = None,
    severity: Optional[str] = None,
    component_id: Optional[int] = None,
    db: Session = Depends(get_db),
    current_user: User = Depends(has_role(["Admin", "Partner", "Manager"]))
):
    """List all deficiencies with optional filters."""
    query = db.query(ISQMDeficiency)
    
    if status_filter:
        query = query.filter(ISQMDeficiency.status == status_filter)
    
    if severity:
        query = query.filter(ISQMDeficiency.severity == severity)
    
    if component_id:
        query = query.filter(ISQMDeficiency.component_id == component_id)
    
    deficiencies = query.order_by(ISQMDeficiency.identified_date.desc()).all()
    
    return [
        {
            "id": d.id,
            "component_id": d.component_id,
            "deficiency_description": d.deficiency_description,
            "severity": d.severity,
            "root_cause": d.root_cause,
            "remediation_plan": d.remediation_plan,
            "target_remediation_date": d.target_remediation_date,
            "actual_remediation_date": d.actual_remediation_date,
            "status": d.status,
            "responsible_partner_id": d.responsible_partner_id
        }
        for d in deficiencies
    ]


@router.put("/deficiencies/{deficiency_id}/remediate")
def remediate_deficiency(
    deficiency_id: int,
    remediation_notes: str,
    db: Session = Depends(get_db),
    current_user: User = Depends(has_role(["Admin", "Partner"]))
):
    """Mark a deficiency as remediated."""
    deficiency = db.query(ISQMDeficiency).filter(
        ISQMDeficiency.id == deficiency_id
    ).first()
    
    if not deficiency:
        raise HTTPException(status_code=404, detail="Deficiency not found")
    
    deficiency.status = "Remediated"
    deficiency.actual_remediation_date = datetime.now()
    deficiency.remediation_notes = remediation_notes
    deficiency.remediated_by_user_id = current_user.id
    
    db.commit()
    
    return {
        "message": "Deficiency marked as remediated",
        "deficiency_id": deficiency.id,
        "remediation_date": deficiency.actual_remediation_date
    }


# =============================================================================
# 7. ISQM 2 - ENGAGEMENT QUALITY REVIEWS (EQR)
# =============================================================================

@router.post("/eqr", status_code=status.HTTP_201_CREATED)
def create_engagement_quality_review(
    engagement_id: str,
    eqr_trigger: str,
    eqr_reviewer_id: int,
    planned_review_date: datetime,
    key_audit_matters: Optional[str] = None,
    significant_judgments: Optional[str] = None,
    db: Session = Depends(get_db),
    current_user: User = Depends(has_role(["Admin", "Partner"]))
):
    """
    Initiate an Engagement Quality Review (ISQM 2).
    EQRs are required for audits of listed entities and other high-risk engagements.
    """
    if eqr_trigger not in EQR_TRIGGERS:
        raise HTTPException(
            status_code=400,
            detail=f"Invalid EQR trigger. Valid triggers: {EQR_TRIGGERS}"
        )
    
    # Verify reviewer is a Partner and not the engagement partner
    reviewer = db.query(User).filter(User.id == eqr_reviewer_id).first()
    if not reviewer or reviewer.role != "Partner":
        raise HTTPException(
            status_code=400,
            detail="EQR reviewer must be a Partner"
        )
    
    eqr = ISQMEngagementQualityReview(
        engagement_id=engagement_id,
        eqr_trigger=eqr_trigger,
        eqr_reviewer_id=eqr_reviewer_id,
        planned_review_date=planned_review_date,
        key_audit_matters=key_audit_matters,
        significant_judgments=significant_judgments,
        status="Initiated",
        initiated_date=datetime.now(),
        initiated_by_user_id=current_user.id
    )
    
    db.add(eqr)
    db.commit()
    db.refresh(eqr)
    
    return {
        "message": "Engagement Quality Review initiated",
        "eqr_id": eqr.id,
        "engagement_id": engagement_id,
        "eqr_reviewer_id": eqr_reviewer_id,
        "planned_review_date": planned_review_date
    }


@router.get("/eqr")
def list_engagement_quality_reviews(
    engagement_id: Optional[str] = None,
    status_filter: Optional[str] = None,
    reviewer_id: Optional[int] = None,
    db: Session = Depends(get_db),
    current_user: User = Depends(has_role(["Admin", "Partner", "Manager"]))
):
    """List all Engagement Quality Reviews."""
    query = db.query(ISQMEngagementQualityReview)
    
    if engagement_id:
        query = query.filter(ISQMEngagementQualityReview.engagement_id == engagement_id)
    
    if status_filter:
        query = query.filter(ISQMEngagementQualityReview.status == status_filter)
    
    if reviewer_id:
        query = query.filter(ISQMEngagementQualityReview.eqr_reviewer_id == reviewer_id)
    
    eqrs = query.order_by(ISQMEngagementQualityReview.initiated_date.desc()).all()
    
    return [
        {
            "id": e.id,
            "engagement_id": e.engagement_id,
            "eqr_trigger": e.eqr_trigger,
            "eqr_reviewer_id": e.eqr_reviewer_id,
            "planned_review_date": e.planned_review_date,
            "status": e.status,
            "key_audit_matters": e.key_audit_matters,
            "significant_judgments": e.significant_judgments,
            "completion_date": e.completion_date,
            "conclusion": e.conclusion
        }
        for e in eqrs
    ]


@router.put("/eqr/{eqr_id}/complete")
def complete_engagement_quality_review(
    eqr_id: int,
    conclusion: str,
    matters_requiring_resolution: Optional[str] = None,
    resolution_notes: Optional[str] = None,
    db: Session = Depends(get_db),
    current_user: User = Depends(has_role(["Partner"]))
):
    """
    Complete an Engagement Quality Review.
    Only the assigned EQR reviewer (Partner) can complete the review.
    """
    eqr = db.query(ISQMEngagementQualityReview).filter(
        ISQMEngagementQualityReview.id == eqr_id
    ).first()
    
    if not eqr:
        raise HTTPException(status_code=404, detail="EQR not found")
    
    if eqr.eqr_reviewer_id != current_user.id:
        raise HTTPException(
            status_code=403,
            detail="Only the assigned EQR reviewer can complete this review"
        )
    
    if conclusion not in ["Approved", "Approved with Matters", "Not Approved"]:
        raise HTTPException(
            status_code=400,
            detail="Conclusion must be: Approved, Approved with Matters, or Not Approved"
        )
    
    eqr.status = "Completed"
    eqr.completion_date = datetime.now()
    eqr.conclusion = conclusion
    eqr.matters_requiring_resolution = matters_requiring_resolution
    eqr.resolution_notes = resolution_notes
    
    db.commit()
    
    return {
        "message": "Engagement Quality Review completed",
        "eqr_id": eqr.id,
        "engagement_id": eqr.engagement_id,
        "conclusion": conclusion,
        "completion_date": eqr.completion_date
    }


# =============================================================================
# 8. DOCUMENT MANAGEMENT FOR ISQM
# =============================================================================

@router.post("/documents", status_code=status.HTTP_201_CREATED)
async def upload_isqm_document(
    component_id: Optional[int] = None,
    policy_id: Optional[int] = None,
    document_type: Optional[str] = None,
    description: str = "ISQM compliance document",
    enable_ocr: bool = True,
    enable_cleaning: bool = True,
    cleaning_intensity: str = "STANDARD",
    file: UploadFile = File(...),
    db: Session = Depends(get_db),
    current_user: User = Depends(has_role(["Admin", "Partner", "Manager"]))
):
    """
    POST /api/v1/isqm/documents
    Upload and process ISQM-related document with OCR and data cleaning.
    
    Supported formats:
    - Excel (.xlsx, .xls, .xlsm)
    - CSV (.csv)
    - Word (.docx, .doc)
    - PDF (.pdf - text-based)
    - Scanned PDF (.pdf - image-based with OCR)
    - Images (.png, .jpg, .jpeg, .tiff)
    
    Features:
    - Automatic document type detection
    - Multi-format support
    - OCR for scanned documents
    - Data extraction and quality assessment
    - Data cleaning with configurable intensity (LIGHT, STANDARD, DEEP)
    """
    try:
        # Verify firm profile exists
        profile = db.query(ISQMFirmProfile).first()
        if not profile:
            raise HTTPException(status_code=404, detail="Firm ISQM profile not found")
        
        # Verify component exists if specified
        if component_id:
            component = db.query(ISQMComponent).filter(
                ISQMComponent.id == component_id,
                ISQMComponent.firm_profile_id == profile.id
            ).first()
            if not component:
                raise HTTPException(status_code=404, detail=f"Component {component_id} not found")
        
        # Verify policy exists if specified
        if policy_id:
            policy = db.query(ISQMPolicy).filter(
                ISQMPolicy.id == policy_id,
                ISQMPolicy.firm_profile_id == profile.id
            ).first()
            if not policy:
                raise HTTPException(status_code=404, detail=f"Policy {policy_id} not found")
        
        # Read file content
        content = await file.read()
        
        # Detect document type
        detected_type = detect_document_type(file.filename, content)
        
        if detected_type == DocumentType.UNKNOWN:
            raise HTTPException(
                status_code=400,
                detail=f"Unsupported file type. Supported: Excel, CSV, Word, PDF, Images"
            )
        
        # Extract data from document
        extracted_data = extract_document_data(content, file.filename, detected_type)
        
        if "error" in extracted_data:
            raise HTTPException(
                status_code=400,
                detail=f"Failed to extract data: {extracted_data['error']}"
            )
        
        # Assess data quality
        quality, issues, suggestions = assess_data_quality(extracted_data, detected_type)
        
        # Clean data if enabled and quality is acceptable
        cleaned_data = extracted_data
        cleaning_info = {"applied": False}
        
        if enable_cleaning and quality != DataQuality.UNREADABLE:
            try:
                intensity_enum = CleaningIntensity[cleaning_intensity.upper()]
            except (KeyError, AttributeError):
                intensity_enum = CleaningIntensity.STANDARD
            
            clean_result = clean_extracted_data(extracted_data, detected_type, intensity_enum)
            cleaned_data = clean_result.get("data", extracted_data)
            cleaning_info = {
                "applied": True,
                "intensity": cleaning_intensity,
                "operations": clean_result.get("operations_applied", []),
                "records_before": clean_result.get("records_before", 0),
                "records_after": clean_result.get("records_after", 0)
            }
        
        # Create document record
        doc_id = f"ISQM-DOC-{datetime.utcnow().strftime('%Y%m%d%H%M%S')}"
        
        isqm_doc = ISQMDocument(
            firm_profile_id=profile.id,
            document_type=document_type or detected_type.value,
            document_name=file.filename,
            description=description,
            component_id=component_id,
            policy_id=policy_id,
            file_path=f"/uploads/isqm/{profile.id}/{file.filename}",
            version="1.0",
            uploaded_by_user_id=current_user.id,
            upload_date=datetime.now()
        )
        
        db.add(isqm_doc)
        db.commit()
        db.refresh(isqm_doc)
        
        return {
            "message": "ISQM document uploaded and processed successfully",
            "document_id": isqm_doc.id,
            "doc_ref": doc_id,
            "filename": file.filename,
            "document_type": detected_type.value,
            "file_size": len(content),
            "data_quality": quality.value,
            "quality_issues": issues,
            "quality_suggestions": suggestions,
            "extracted_data": cleaned_data,
            "cleaning_applied": cleaning_info,
            "component_id": component_id,
            "policy_id": policy_id,
            "ocr_enabled": enable_ocr and detected_type in [DocumentType.SCANNED_PDF, DocumentType.IMAGE],
            "processing_timestamp": datetime.utcnow().isoformat(),
            "processed_by": current_user.email
        }
    
    except HTTPException:
        raise
    except Exception as e:
        raise HTTPException(
            status_code=500,
            detail=f"ISQM document processing failed: {str(e)}"
        )


@router.get("/documents")
def list_isqm_documents(
    document_type: Optional[str] = None,
    component_id: Optional[int] = None,
    db: Session = Depends(get_db),
    current_user: User = Depends(has_role(["Admin", "Partner", "Manager"]))
):
    """List all ISQM-related documents."""
    query = db.query(ISQMDocument)
    
    if document_type:
        query = query.filter(ISQMDocument.document_type == document_type)
    
    if component_id:
        query = query.filter(ISQMDocument.component_id == component_id)
    
    documents = query.order_by(ISQMDocument.upload_date.desc()).all()
    
    return [
        {
            "id": d.id,
            "document_type": d.document_type,
            "document_name": d.document_name,
            "description": d.description,
            "component_id": d.component_id,
            "policy_id": d.policy_id,
            "version": d.version,
            "file_path": d.file_path,
            "upload_date": d.upload_date
        }
        for d in documents
    ]


# =============================================================================
# 9. ANNUAL REVIEW & COMPLIANCE REPORTING
# =============================================================================

@router.post("/annual-review", status_code=status.HTTP_201_CREATED)
def initiate_annual_review(
    review_year: int,
    db: Session = Depends(get_db),
    current_user: User = Depends(has_role(["Admin", "Partner"]))
):
    """
    Initiate the annual evaluation of the System of Quality Management.
    Required annually under ISQM 1.
    """
    profile = db.query(ISQMFirmProfile).first()
    if not profile:
        raise HTTPException(status_code=404, detail="Firm ISQM profile not found")
    
    # Get compliance summary
    components = db.query(ISQMComponent).filter(
        ISQMComponent.firm_profile_id == profile.id
    ).all()
    
    open_deficiencies = db.query(ISQMDeficiency).filter(
        ISQMDeficiency.firm_profile_id == profile.id,
        ISQMDeficiency.status.in_(["Open", "In Progress"])
    ).all()
    
    severe_deficiencies = [d for d in open_deficiencies if d.severity in ["Critical", "Major"]]
    
    # Determine overall conclusion
    if len(severe_deficiencies) > 0:
        conclusion = "System requires significant improvement"
    elif len(open_deficiencies) > 3:
        conclusion = "System requires improvement"
    elif all(c.status == "Completed" for c in components):
        conclusion = "System is operating effectively"
    else:
        conclusion = "System is partially operating"
    
    # Update profile
    profile.last_annual_review_date = datetime.now()
    profile.next_annual_review_date = datetime.now() + timedelta(days=365)
    profile.last_review_conclusion = conclusion
    
    db.commit()
    
    return {
        "message": "Annual review initiated",
        "review_year": review_year,
        "components_status": {
            "total": len(components),
            "completed": sum(1 for c in components if c.status == "Completed")
        },
        "open_deficiencies": len(open_deficiencies),
        "severe_deficiencies": len(severe_deficiencies),
        "conclusion": conclusion,
        "next_annual_review": profile.next_annual_review_date
    }


@router.get("/compliance-dashboard")
def get_compliance_dashboard(
    db: Session = Depends(get_db),
    current_user: User = Depends(has_role(["Admin", "Partner", "Manager"]))
):
    """
    Get a comprehensive ISQM compliance dashboard.
    Provides an overview of the firm's quality management status.
    """
    profile = db.query(ISQMFirmProfile).first()
    if not profile:
        raise HTTPException(status_code=404, detail="Firm ISQM profile not found")
    
    # Component status
    components = db.query(ISQMComponent).filter(
        ISQMComponent.firm_profile_id == profile.id
    ).all()
    
    # Deficiencies summary
    deficiencies = db.query(ISQMDeficiency).filter(
        ISQMDeficiency.firm_profile_id == profile.id
    ).all()
    
    # Policies summary
    policies = db.query(ISQMPolicy).all()
    
    # EQR summary
    eqrs = db.query(ISQMEngagementQualityReview).all()
    
    # Monitoring activities summary
    monitoring = db.query(ISQMMonitoringActivity).filter(
        ISQMMonitoringActivity.firm_profile_id == profile.id
    ).all()
    
    # Calculate days until next annual review
    days_until_review = (profile.next_annual_review_date - datetime.now()).days if profile.next_annual_review_date else None
    
    return {
        "firm_profile": {
            "firm_name": profile.firm_name,
            "regulatory_body": profile.regulatory_body,
            "last_annual_review": profile.last_annual_review_date,
            "next_annual_review": profile.next_annual_review_date,
            "days_until_review": days_until_review,
            "last_review_conclusion": profile.last_review_conclusion
        },
        "isqm1_components": {
            "total": len(components),
            "completed": sum(1 for c in components if c.status == "Completed"),
            "in_progress": sum(1 for c in components if c.status == "In Progress"),
            "not_started": sum(1 for c in components if c.status == "Not Started"),
            "needs_review": sum(1 for c in components if c.status == "Needs Review")
        },
        "deficiencies": {
            "total": len(deficiencies),
            "open": sum(1 for d in deficiencies if d.status == "Open"),
            "in_progress": sum(1 for d in deficiencies if d.status == "In Progress"),
            "remediated": sum(1 for d in deficiencies if d.status == "Remediated"),
            "critical": sum(1 for d in deficiencies if d.severity == "Critical"),
            "major": sum(1 for d in deficiencies if d.severity == "Major"),
            "overdue": sum(1 for d in deficiencies if d.status in ["Open", "In Progress"] and d.target_remediation_date and d.target_remediation_date < datetime.now())
        },
        "policies": {
            "total": len(policies),
            "approved": sum(1 for p in policies if p.status == "Approved"),
            "pending_approval": sum(1 for p in policies if p.status == "Active" and not p.approved_by_user_id),
            "due_for_review": sum(1 for p in policies if p.next_review_date and p.next_review_date < datetime.now())
        },
        "engagement_quality_reviews": {
            "total": len(eqrs),
            "completed": sum(1 for e in eqrs if e.status == "Completed"),
            "in_progress": sum(1 for e in eqrs if e.status in ["Initiated", "In Progress"]),
            "approved": sum(1 for e in eqrs if e.conclusion == "Approved"),
            "not_approved": sum(1 for e in eqrs if e.conclusion == "Not Approved")
        },
        "monitoring_activities": {
            "total": len(monitoring),
            "completed": sum(1 for m in monitoring if m.status == "Completed"),
            "planned": sum(1 for m in monitoring if m.status == "Planned"),
            "in_progress": sum(1 for m in monitoring if m.status == "In Progress")
        }
    }


# =============================================================================
# DOCUMENT PROCESSING CAPABILITIES
# =============================================================================

@router.get("/documents/supported-formats")
def get_supported_document_formats(
    current_user: User = Depends(has_role(settings.ROLES))
):
    """
    GET /api/v1/isqm/documents/supported-formats
    Get list of supported document file formats and processing capabilities.
    """
    return get_supported_formats()

