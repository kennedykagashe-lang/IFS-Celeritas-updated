# api/crm.py - Business Development and CRM Module
from datetime import datetime
from typing import List, Optional
from fastapi import APIRouter, Depends, HTTPException, status 
from sqlalchemy.orm import Session 
from sqlalchemy import func

# Absolute imports
from database import get_db
from models import Lead, Client, CommunicationLog, ServiceProposal, ClientFeedback
from schemas import (
    LeadCreate, LeadUpdate, LeadOut, 
    CommunicationLogCreate, 
    ProposalCreate, ProposalOut, 
    FeedbackCreate
)
from security import User as CurrentUser, has_role
from config import settings


router = APIRouter()

# --- 1. LEAD AND PIPELINE MANAGEMENT (Growth Strategy) ---

@router.post("/leads", response_model=LeadOut, status_code=status.HTTP_201_CREATED)
def create_new_lead(
    lead_data: LeadCreate,
    db: Session = Depends(get_db),
    current_user: CurrentUser = Depends(has_role(["Partner", "Manager"]))
):
    """
    POST /api/v1/crm/leads - Creates a new prospective client lead and adds it to the pipeline.
    """
    db_lead = Lead(**lead_data.model_dump())
    db.add(db_lead)
    db.commit()
    db.refresh(db_lead)
    return db_lead

@router.put("/leads/{lead_id}/stage")
def update_lead_stage(
    lead_id: int,
    update_data: LeadUpdate,
    db: Session = Depends(get_db),
    current_user: CurrentUser = Depends(has_role(["Partner", "Manager"]))
):
    """
    PUT /api/v1/crm/leads/{id}/stage - Updates the lead's pipeline stage (e.g., from Inquiry to Proposal).
    """
    lead = db.query(Lead).filter(Lead.id == lead_id).first()
    if not lead:
        raise HTTPException(status_code=404, detail="Lead not found.")

    lead.current_stage = update_data.current_stage
    if update_data.estimated_fee is not None:
        lead.estimated_fee = update_data.estimated_fee
        
    db.commit()
    return {"message": f"Lead {lead_id} updated. Current Stage: {lead.current_stage}."}

# --- 2. COMMUNICATION LOGGING (CRM System) ---

@router.post("/communication_log", status_code=status.HTTP_201_CREATED)
def log_client_communication(
    log_data: CommunicationLogCreate,
    db: Session = Depends(get_db),
    current_user: CurrentUser = Depends(has_role(settings.ROLES))
):
    """
    POST /api/v1/crm/communication_log - Logs a client or lead interaction (call, meeting, email).
    """
    # Validation check to ensure the target exists (client or lead)
    if log_data.target_type == 'Client':
        target = db.query(Client).filter(Client.id == log_data.target_id).first()
    elif log_data.target_type == 'Lead':
        target = db.query(Lead).filter(Lead.id == log_data.target_id).first()
    else:
        raise HTTPException(status_code=400, detail="Invalid target_type. Must be 'Client' or 'Lead'.")

    if not target:
        raise HTTPException(status_code=404, detail=f"{log_data.target_type} not found.")

    db_log = CommunicationLog(
        **log_data.model_dump(),
        logged_by_user_id=current_user.id
    )
    db.add(db_log)
    db.commit()
    return {"message": f"Communication logged for {log_data.target_type} ID {log_data.target_id}."}


# --- 3. PROPOSAL & FEE TRACKING (Coping with Pricing Pressures) ---

@router.post("/proposals", response_model=ProposalOut, status_code=status.HTTP_201_CREATED)
def create_service_proposal(
    proposal_data: ProposalCreate,
    db: Session = Depends(get_db),
    current_user: CurrentUser = Depends(has_role(["Partner", "Manager"]))
):
    """
    POST /api/v1/crm/proposals - Creates a formal fee proposal for a lead or existing client.
    """
    if not proposal_data.lead_id and not proposal_data.client_id:
        raise HTTPException(status_code=400, detail="Proposal must be linked to a lead or an existing client.")
        
    db_proposal = ServiceProposal(
        **proposal_data.model_dump(),
        submitted_by_user_id=current_user.id
    )
    db.add(db_proposal)
    db.commit()
    db.refresh(db_proposal)
    return db_proposal

# --- 4. CLIENT FEEDBACK (Quality and Client Satisfaction) ---

@router.post("/feedback", status_code=status.HTTP_201_CREATED)
def submit_client_feedback(
    feedback_data: FeedbackCreate,
    db: Session = Depends(get_db),
):
    """
    POST /api/v1/crm/feedback - Submits client satisfaction feedback post-engagement.
    NOTE: This endpoint is often external and might not require user authentication.
    """
    db_feedback = ClientFeedback(**feedback_data.model_dump())
    db.add(db_feedback)
    db.commit()
    return {"message": f"Client feedback submitted successfully for engagement {feedback_data.engagement_code}."}