# api/grc.py - Governance, Risk, and Compliance (GRC) Module
from datetime import datetime
from typing import List, Optional
from fastapi import APIRouter, Depends, HTTPException, status 
from sqlalchemy.orm import Session 
from sqlalchemy import func

# Absolute imports
from database import get_db
from models import ClientRiskReview, IndependenceCheck, QualityIncident, User, Client
from schemas import RiskReviewCreate, RiskReviewOut, IndependenceCheckCreate, IncidentCreate, IncidentUpdate
from security import User as CurrentUser, has_role
from config import settings

router = APIRouter()

# --- 1. CLIENT RISK & ACCEPTANCE (ISQM 1: Acceptance and Continuance) ---

@router.post("/client_risk_review", response_model=RiskReviewOut, status_code=status.HTTP_201_CREATED)
def conduct_client_risk_review(
    review_data: RiskReviewCreate,
    db: Session = Depends(get_db),
    current_user: CurrentUser = Depends(has_role(["Admin", "Partner"]))
):
    """
    POST /api/v1/grc/client_risk_review - Logs an annual or ad-hoc client risk assessment (e.g., integrity risk).
    """
    client = db.query(Client).filter(Client.id == review_data.client_id).first()
    if not client:
        raise HTTPException(status_code=404, detail="Client not found.")
        
    db_review = ClientRiskReview(
        **review_data.model_dump(), 
        reviewer_user_id=current_user.id
    )
    db.add(db_review)
    db.commit()
    db.refresh(db_review)
    
    # Update client's risk assessment score
    client.risk_assessment_score = review_data.risk_score
    db.commit()
    
    return db_review

# --- 2. ETHICS & INDEPENDENCE (ISQM 1: Ethical Requirements) ---

@router.post("/independence_check", status_code=status.HTTP_201_CREATED)
def log_independence_check(
    check_data: IndependenceCheckCreate,
    db: Session = Depends(get_db),
    current_user: CurrentUser = Depends(has_role(["Admin", "Partner", "Manager"]))
):
    """
    POST /api/v1/grc/independence_check - Logs a check of staff independence for a specific engagement.
    """
    if not check_data.is_independent and not check_data.details:
        raise HTTPException(status_code=400, detail="Independence failure requires 'details'.")

    db_check = IndependenceCheck(**check_data.model_dump())
    db.add(db_check)
    db.commit()
    return {"message": f"Independence check logged for user {check_data.user_id} on engagement {check_data.engagement_code}."}


# --- 3. QUALITY INCIDENTS (ISQM 1: Monitoring and Remediation) ---

@router.post("/quality_incident", status_code=status.HTTP_201_CREATED)
def report_quality_incident(
    incident_data: IncidentCreate,
    db: Session = Depends(get_db),
    current_user: CurrentUser = Depends(has_role(settings.ROLES))
):
    """
    POST /api/v1/grc/quality_incident - Report a quality or compliance failure for review.
    """
    db_incident = QualityIncident(
        **incident_data.model_dump(),
        reported_by_user_id=current_user.id
    )
    db.add(db_incident)
    db.commit()
    db.refresh(db_incident)
    return {"message": "Quality incident reported successfully.", "incident_id": db_incident.id}

@router.put("/quality_incident/{incident_id}")
def update_quality_incident(
    incident_id: int,
    update_data: IncidentUpdate,
    db: Session = Depends(get_db),
    current_user: CurrentUser = Depends(has_role(["Admin", "Partner"]))
):
    """
    PUT /api/v1/grc/quality_incident/{id} - Update the status and remediation plan of an incident.
    """
    incident = db.query(QualityIncident).filter(QualityIncident.id == incident_id).first()
    if not incident:
        raise HTTPException(status_code=404, detail="Incident not found.")

    if update_data.remediation_plan:
        incident.remediation_plan = update_data.remediation_plan
    if update_data.status:
        incident.status = update_data.status
        
    db.commit()
    return {"message": f"Incident {incident_id} updated. Status: {incident.status}."}