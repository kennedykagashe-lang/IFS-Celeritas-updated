# api/capacity.py - Resource and Capacity Planning Module
from datetime import datetime, timedelta
from typing import List
from fastapi import APIRouter, Depends, HTTPException, status 
from sqlalchemy.orm import Session 
from sqlalchemy import func

# Absolute imports
from database import get_db
from models import User, EngagementAssignment, TimeOff, Skill, Engagement
from schemas import AssignmentCreate, AssignmentOut, TimeOffCreate, TimeOffOut, UserCapacityReport, SkillCreate, SkillOut, UserOut
from security import User as CurrentUser, has_role
from config import settings

router = APIRouter()
STANDARD_WEEKLY_HOURS = 40.0 # Assumed standard full-time capacity

# --- 1. SKILL MANAGEMENT ---

@router.post("/skills", response_model=SkillOut, status_code=status.HTTP_201_CREATED)
def add_user_skill(
    skill_data: SkillCreate,
    db: Session = Depends(get_db),
    current_user: CurrentUser = Depends(has_role(["Admin", "Manager"]))
):
    """
    POST /api/v1/capacity/skills - Adds a skill and proficiency level to a user's profile.
    """
    if not db.query(User).filter(User.id == skill_data.user_id).first():
        raise HTTPException(status_code=404, detail="User not found.")
    
    db_skill = Skill(**skill_data.model_dump())
    db.add(db_skill)
    db.commit()
    db.refresh(db_skill)
    return db_skill

@router.get("/skills/match", response_model=List[UserOut])
def find_staff_by_skill(
    skill_name: str, 
    proficiency_level: str,
    db: Session = Depends(get_db),
    current_user: CurrentUser = Depends(has_role(["Partner", "Manager"]))
):
    """
    GET /api/v1/capacity/skills/match - Finds staff with a specific skill and proficiency.
    Addresses the 'determine the need for specialized skills on the team' requirement.
    """
    matching_users = db.query(User).join(Skill).filter(
        Skill.skill_name == skill_name,
        Skill.proficiency == proficiency_level
    ).all()
    
    return [UserOut.model_validate(u) for u in matching_users]

# --- 2. TIME OFF (Capacity Reduction) ---

@router.post("/time_off", response_model=TimeOffOut, status_code=status.HTTP_201_CREATED)
def submit_time_off_request(
    time_off_data: TimeOffCreate,
    db: Session = Depends(get_db),
    current_user: CurrentUser = Depends(has_role(settings.ROLES)) # Any user can submit a request
):
    """
    POST /api/v1/capacity/time_off - Submits a request for time off.
    """
    # Auto-approve for Managers/Partners for simplicity, or keep pending for Admin/HR review
    is_approved = current_user.role in ["Admin", "Partner", "Manager"] 
    
    db_time_off = TimeOff(**time_off_data.model_dump(), is_approved=is_approved)
    db.add(db_time_off)
    db.commit()
    db.refresh(db_time_off)
    return db_time_off

# --- 3. ENGAGEMENT ASSIGNMENT (Capacity Demand) ---

@router.post("/assignments", response_model=AssignmentOut, status_code=status.HTTP_201_CREATED)
def create_engagement_assignment(
    assignment_data: AssignmentCreate,
    db: Session = Depends(get_db),
    current_user: CurrentUser = Depends(has_role(["Admin", "Partner", "Manager"]))
):
    """
    POST /api/v1/capacity/assignments - Assigns a staff member to an engagement with a budgeted hour commitment.
    """
    engagement = db.query(Engagement).filter(Engagement.unique_engagement_code == assignment_data.engagement_code).first()
    user = db.query(User).filter(User.id == assignment_data.user_id).first()
    
    if not engagement or not user:
        raise HTTPException(status_code=404, detail="Engagement or User not found.")

    db_assignment = EngagementAssignment(
        engagement_id=engagement.id, # Store internal ID for FK relationship
        user_id=assignment_data.user_id,
        budgeted_hours=assignment_data.budgeted_hours,
        start_date=assignment_data.start_date,
        end_date=assignment_data.end_date,
        role_on_engagement=assignment_data.role_on_engagement
    )
    
    db.add(db_assignment)
    db.commit()
    db.refresh(db_assignment)
    return assignment_data # Return the Pydantic input/output, not the DB object

# --- 4. CAPACITY REPORTING (The core analysis) ---

@router.get("/user_report/{user_id}", response_model=UserCapacityReport)
def get_user_capacity_report(
    user_id: int,
    start_date_str: str, # YYYY-MM-DD
    end_date_str: str,   # YYYY-MM-DD
    db: Session = Depends(get_db),
    current_user: CurrentUser = Depends(has_role(["Admin", "Partner", "Manager"]))
):
    """
    GET /api/v1/capacity/user_report/{id} - Calculates a staff member's net available capacity and utilization for a given period.
    """
    try:
        start_date = datetime.strptime(start_date_str, "%Y-%m-%d")
        end_date = datetime.strptime(end_date_str, "%Y-%m-%d")
    except ValueError:
        raise HTTPException(status_code=400, detail="Invalid date format. Use YYYY-MM-DD.")

    user = db.query(User).filter(User.id == user_id).first()
    if not user:
        raise HTTPException(status_code=404, detail="User not found.")

    # 1. Standard Capacity Calculation (assumes standard work week)
    days_in_period = (end_date - start_date).days + 1
    weeks_in_period = days_in_period / 7
    total_standard_capacity = round(weeks_in_period * STANDARD_WEEKLY_HOURS, 2)
    
    # 2. Time Off Booked (Capacity Reduction)
    # Convert time off days to hours (assuming 8 hours/day for leave)
    time_off_days = db.query(func.sum(TimeOff.end_date - TimeOff.start_date)).filter(
        TimeOff.user_id == user_id,
        TimeOff.is_approved == True,
        TimeOff.start_date <= end_date,
        TimeOff.end_date >= start_date
    ).scalar() or timedelta(0)
    
    time_off_hours = round(time_off_days.total_seconds() / 3600, 2)
    
    # 3. Budgeted Demand (Capacity Consumption)
    budgeted_demand = db.query(func.sum(EngagementAssignment.budgeted_hours)).filter(
        EngagementAssignment.user_id == user_id,
        EngagementAssignment.start_date <= end_date,
        EngagementAssignment.end_date >= start_date
    ).scalar() or 0.0
    
    # 4. Final Calculation
    effective_capacity = total_standard_capacity - time_off_hours
    net_available_capacity = effective_capacity - budgeted_demand
    
    utilization_percentage = round((budgeted_demand / effective_capacity) * 100, 2) if effective_capacity > 0 else 0.0
    
    return UserCapacityReport(
        user_id=user_id,
        user_email=user.email,
        total_standard_capacity=total_standard_capacity,
        time_off_booked=time_off_hours,
        budgeted_demand=round(budgeted_demand, 2),
        net_available_capacity=round(net_available_capacity, 2),
        utilization_percentage=utilization_percentage
    )