# api/advisory.py - Advisory Project Hub Module
from datetime import datetime
from typing import List

# FastAPI and SQLAlchemy imports
from fastapi import APIRouter, Depends, HTTPException, status 
from sqlalchemy.orm import Session 
import uuid

# Absolute imports
from database import get_db
from models import Engagement
from schemas import EngagementBase
from security import User, has_role
from config import settings

router = APIRouter()

@router.post("/engagements", status_code=status.HTTP_201_CREATED)
def create_advisory_engagement(
    engagement: EngagementBase,
    scope_of_work: str, # Unique input for advisory projects
    fixed_fee_agreed: float = None, # Advisory often uses fixed or value-based billing
    db: Session = Depends(get_db),
    current_user: User = Depends(has_role(["Partner", "Manager"]))
):
    """
    POST /api/v1/advisory/engagements - Create new advisory/consulting project.
    RBAC: Requires Partner or Manager role.
    """
    engagement_id = f"V{datetime.now().year}-{str(uuid.uuid4())[:4].upper()}" # 'V' for Value-added/Advisory
    
    new_engagement = Engagement(
        id=engagement_id,
        client_id=engagement.client_id,
        service_type="Advisory/Consulting",
        status="Scoping & Contract",
    )
    
    # Placeholder for advisory specific details (e.g., fee structure, scope)
    # This data would usually go into a linked AdvisoryDetails table
    print(f"Advisory Fee: {f'${fixed_fee_agreed}' if fixed_fee_agreed else 'Time & Materials'}")
    
    db.add(new_engagement)
    db.commit()
    db.refresh(new_engagement)
    return {"id": engagement_id, "message": "Advisory project created. Scope of work documented.", "fixed_fee": fixed_fee_agreed}

@router.put("/engagements/{id}/milestone_complete")
def mark_milestone_complete(
    engagement_id: str,
    milestone_name: str,
    db: Session = Depends(get_db),
    current_user: User = Depends(has_role(["Partner", "Manager", "Senior Associate"]))
):
    """
    PUT /api/v1/advisory/engagements/{id}/milestone_complete - Mark a project milestone as complete.
    BUSINESS LOGIC: Triggers next stage or potential milestone billing.
    """
    engagement = db.query(Engagement).filter(Engagement.id == engagement_id, Engagement.service_type == "Advisory/Consulting").first()
    if not engagement:
        raise HTTPException(status_code=404, detail="Advisory engagement not found.")

    # Logic to record milestone completion and update status
    engagement.status = f"Milestone: {milestone_name} Complete"
    # A background task would be triggered here to generate a progress invoice
    
    db.commit()
    return {"message": f"Advisory milestone '{milestone_name}' marked complete. Billing review triggered."}