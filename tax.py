# api/tax.py - Tax Compliance Center Module
from datetime import datetime
from typing import List

# FastAPI and SQLAlchemy imports
from fastapi import APIRouter, Depends, HTTPException, status 
from sqlalchemy.orm import Session 
import uuid

# Absolute imports
from database import get_db
from models import Engagement, Client
from schemas import EngagementBase, ClientOut
from security import User, has_role
from config import settings

router = APIRouter()

@router.post("/engagements", status_code=status.HTTP_201_CREATED)
def create_tax_engagement(
    engagement: EngagementBase,
    db: Session = Depends(get_db),
    current_user: User = Depends(has_role(["Partner", "Manager"]))
):
    """
    POST /api/v1/tax/engagements - Create new tax engagement (Compliance or Planning).
    RBAC: Requires Partner or Manager role.
    """
    client = db.query(Client).filter(Client.id == engagement.client_id).first()
    if not client:
        raise HTTPException(status_code=404, detail="Client not found.")
        
    engagement_id = f"T{datetime.now().year}-{str(uuid.uuid4())[:4].upper()}"
    
    new_engagement = Engagement(
        id=engagement_id,
        client_id=engagement.client_id,
        service_type="Tax",
        status="Data Collection", # Specific Tax workflow status
    )
    
    db.add(new_engagement)
    db.commit()
    db.refresh(new_engagement)
    return {"id": engagement_id, "message": "Tax engagement created. Ready for data intake."}

@router.post("/engagements/{id}/efile_authorize")
def authorize_e_file(
    engagement_id: str,
    db: Session = Depends(get_db),
    current_user: User = Depends(has_role(["Partner"]))
):
    """
    POST /api/v1/tax/engagements/{id}/efile_authorize - Authorize final tax return for e-filing.
    RBAC: Only Partner can authorize filing (high-stakes action).
    BUSINESS LOGIC: Enforces final review status.
    """
    engagement = db.query(Engagement).filter(Engagement.id == engagement_id, Engagement.service_type == "Tax").first()
    if not engagement:
        raise HTTPException(status_code=404, detail="Tax engagement not found.")

    if engagement.status != "Ready for Partner Review":
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST, 
            detail=f"Cannot authorize. Status must be 'Ready for Partner Review', currently '{engagement.status}'."
        )
        
    engagement.status = "E-Filed/Complete"
    db.commit()
    return {"message": f"Tax return for {engagement_id} authorized and marked as E-Filed."}

@router.get("/deadlines", response_model=List[dict])
def get_upcoming_deadlines(
    db: Session = Depends(get_db),
    current_user: User = Depends(has_role(settings.ROLES))
):
    """
    GET /api/v1/tax/deadlines - Retrieves critical tax filing deadlines.
    """
    # Mock data return for simplicity, in production this would query tax compliance tables
    return [
        {"deadline_date": "2026-03-15", "type": "Corporate Extension", "count_pending": 15},
        {"deadline_date": "2026-04-15", "type": "Personal Filing", "count_pending": 45},
    ]