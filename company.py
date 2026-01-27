# api/company.py - Company Management Module (Module 20)
from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy.orm import Session
from datetime import datetime
from typing import List, Optional
from pydantic import BaseModel

# Absolute imports
from database import get_db
from models import Company, User
from security import has_role
from config import settings

router = APIRouter()

# --- Pydantic Schemas for Company Module ---
class CompanyCreate(BaseModel):
    name: str
    subscription_level: str

class CompanyOut(BaseModel):
    id: int
    name: str
    is_active: bool
    subscription_level: str
    created_at: datetime
    
    class Config:
        from_attributes = True

# --- COMPANY MANAGEMENT ENDPOINTS ---

@router.post("/", response_model=CompanyOut, status_code=status.HTTP_201_CREATED)
def create_company(
    company_data: CompanyCreate,
    db: Session = Depends(get_db),
    current_user: User = Depends(has_role(["Admin"])) # Only Admin/Initial Setup User can create
):
    """
    Sets up a new subscribing firm/tenant on the platform.
    """
    db_company = Company(**company_data.model_dump())
    db.add(db_company)
    db.commit()
    db.refresh(db_company)
    
    # Critical Step: Link the creating user to the new company
    db_user = db.query(User).filter(User.id == current_user.id).first()
    if db_user:
        db_user.company_id = db_company.id
        db.commit()

    return db_company

@router.get("/{company_id}", response_model=CompanyOut)
def get_company(
    company_id: int,
    db: Session = Depends(get_db),
    current_user: User = Depends(has_role(settings.ROLES))
):
    """
    Retrieves company details (used for subscription checks).
    """
    company = db.query(Company).filter(Company.id == company_id).first()
    if not company:
        raise HTTPException(status_code=404, detail="Company not found.")
        
    # Security: Ensure user belongs to the company they are querying
    if company_id != current_user.company_id and current_user.role != "Admin":
        raise HTTPException(status_code=403, detail="Unauthorized access to this company's data.")
        
    return company