# api/hr.py - Human Resources (HR) and Performance Management Module
from datetime import datetime, date, timedelta
from typing import List, Optional
from fastapi import APIRouter, Depends, HTTPException, status, Query
from sqlalchemy.orm import Session 
from sqlalchemy import func, extract, and_, or_
from pydantic import BaseModel, Field
from enum import Enum
import uuid

# Absolute imports
from database import get_db
from models import User, PerformanceReview, TrainingRecord, LeaveBalance, LeaveApplication, LeaveCarryOver
from schemas import UserCostRateUpdate, ReviewCreate, ReviewOut, TrainingCreate, TrainingOut
from security import User as CurrentUser, has_role
from config import settings

router = APIRouter()


# =============================================================================
# ENUMS AND CONSTANTS - LEAVE MANAGEMENT
# =============================================================================

class LeaveType(str, Enum):
    """Leave types available in the system"""
    ANNUAL = "ANNUAL"
    SICK = "SICK"
    STUDY = "STUDY"
    MATERNITY = "MATERNITY"
    PATERNITY = "PATERNITY"
    COMPASSIONATE = "COMPASSIONATE"
    LEAVE_WITHOUT_PAY = "LEAVE_WITHOUT_PAY"


LEAVE_TYPE_CONFIG = {
    "ANNUAL": {
        "name": "Annual Leave",
        "default_entitlement": 28.0,
        "monthly_accrual": 2.33,  # 28 days / 12 months = 2.33 days per month
        "requires_approval": True,
        "can_carry_over": True,
        "max_carry_over": 10.0,
        "advance_notice_days": 14,
        "requires_documents": False,
        "description": "Paid annual vacation leave (28 days per year, accrued at 2.33 days per month)"
    },
    "SICK": {
        "name": "Sick Leave",
        "default_entitlement": 14.0,
        "requires_approval": True,
        "can_carry_over": False,
        "max_carry_over": 0,
        "advance_notice_days": 0,
        "requires_documents": True,
        "document_required_after_days": 3,
        "description": "Paid sick leave (medical certificate required after 3 days)"
    },
    "STUDY": {
        "name": "Study Leave",
        "default_entitlement": 5.0,
        "requires_approval": True,
        "can_carry_over": False,
        "max_carry_over": 0,
        "advance_notice_days": 30,
        "requires_documents": True,
        "description": "Paid leave for examinations and professional studies"
    },
    "MATERNITY": {
        "name": "Maternity Leave",
        "default_entitlement": 84.0,  # 12 weeks
        "requires_approval": True,
        "can_carry_over": False,
        "max_carry_over": 0,
        "advance_notice_days": 30,
        "requires_documents": True,
        "description": "Paid maternity leave (12 weeks per Employment Act)"
    },
    "PATERNITY": {
        "name": "Paternity Leave",
        "default_entitlement": 3.0,
        "requires_approval": True,
        "can_carry_over": False,
        "max_carry_over": 0,
        "advance_notice_days": 7,
        "requires_documents": True,
        "description": "Paid paternity leave (3 days)"
    },
    "COMPASSIONATE": {
        "name": "Compassionate Leave",
        "default_entitlement": 3.0,
        "requires_approval": True,
        "can_carry_over": False,
        "max_carry_over": 0,
        "advance_notice_days": 0,
        "requires_documents": False,
        "description": "Paid leave for bereavement or family emergencies"
    },
    "LEAVE_WITHOUT_PAY": {
        "name": "Leave Without Pay",
        "default_entitlement": 0,
        "requires_approval": True,
        "can_carry_over": False,
        "max_carry_over": 0,
        "advance_notice_days": 14,
        "requires_documents": False,
        "description": "Unpaid leave (does not affect leave balance)"
    }
}


# =============================================================================
# PYDANTIC SCHEMAS - LEAVE MANAGEMENT
# =============================================================================

class LeaveApplicationCreate(BaseModel):
    """Schema for creating a leave application"""
    leave_type: LeaveType
    start_date: date
    end_date: date
    reason: str = Field(..., min_length=10, max_length=1000)
    handover_notes: Optional[str] = None
    emergency_contact: Optional[str] = None


class LeaveApplicationResponse(BaseModel):
    application_id: str
    user_id: int
    leave_type: str
    start_date: date
    end_date: date
    total_days: float
    status: str
    submitted_at: datetime
    approved_at: Optional[datetime]
    
    class Config:
        from_attributes = True


class LeaveBalanceResponse(BaseModel):
    year: int
    annual_balance: float
    annual_entitlement: float
    sick_balance: float
    study_balance: float
    maternity_balance: float
    paternity_balance: float
    compassionate_balance: float
    carried_over: float
    
    class Config:
        from_attributes = True


# =============================================================================
# HELPER FUNCTIONS
# =============================================================================

def calculate_leave_days(start_date: date, end_date: date) -> float:
    """Calculate working days between two dates (excluding weekends)"""
    if start_date > end_date:
        raise ValueError("Start date cannot be after end date")
    
    days = 0
    current = start_date
    while current <= end_date:
        # Skip Saturdays (5) and Sundays (6)
        if current.weekday() < 5:
            days += 1
        current += timedelta(days=1)
    
    return float(days)


def get_or_create_leave_balance(db: Session, user_id: int, year: int) -> LeaveBalance:
    """Get or create leave balance for a user and year"""
    balance = db.query(LeaveBalance).filter(
        LeaveBalance.user_id == user_id,
        LeaveBalance.year == year
    ).first()
    
    if not balance:
        # Check for carry over from previous year
        carry_over = db.query(LeaveCarryOver).filter(
            LeaveCarryOver.user_id == user_id,
            LeaveCarryOver.to_year == year
        ).first()
        
        carried_over_days = carry_over.carried_over_days if carry_over else 0.0
        
        balance = LeaveBalance(
            user_id=user_id,
            year=year,
            annual_entitlement=LEAVE_TYPE_CONFIG["ANNUAL"]["default_entitlement"],
            annual_balance=LEAVE_TYPE_CONFIG["ANNUAL"]["default_entitlement"] + carried_over_days,
            sick_balance=LEAVE_TYPE_CONFIG["SICK"]["default_entitlement"],
            study_balance=LEAVE_TYPE_CONFIG["STUDY"]["default_entitlement"],
            maternity_balance=LEAVE_TYPE_CONFIG["MATERNITY"]["default_entitlement"],
            paternity_balance=LEAVE_TYPE_CONFIG["PATERNITY"]["default_entitlement"],
            compassionate_balance=LEAVE_TYPE_CONFIG["COMPASSIONATE"]["default_entitlement"],
            carried_over=carried_over_days
        )
        db.add(balance)
        db.commit()
        db.refresh(balance)
    
    return balance


def deduct_leave_from_balance(db: Session, application: LeaveApplication):
    """Deduct leave days from balance after approval"""
    year = application.start_date.year
    balance = get_or_create_leave_balance(db, application.user_id, year)
    
    leave_type = application.leave_type
    days = application.total_days
    
    if leave_type == "ANNUAL":
        if balance.annual_balance < days:
            raise HTTPException(
                status_code=400,
                detail=f"Insufficient annual leave balance. Available: {balance.annual_balance} days"
            )
        balance.annual_balance -= days
    elif leave_type == "SICK":
        if balance.sick_balance < days:
            raise HTTPException(
                status_code=400,
                detail=f"Insufficient sick leave balance. Available: {balance.sick_balance} days"
            )
        balance.sick_balance -= days
    elif leave_type == "STUDY":
        if balance.study_balance < days:
            raise HTTPException(
                status_code=400,
                detail=f"Insufficient study leave balance. Available: {balance.study_balance} days"
            )
        balance.study_balance -= days
    elif leave_type == "MATERNITY":
        if balance.maternity_balance < days:
            raise HTTPException(
                status_code=400,
                detail=f"Insufficient maternity leave balance. Available: {balance.maternity_balance} days"
            )
        balance.maternity_balance -= days
    elif leave_type == "PATERNITY":
        if balance.paternity_balance < days:
            raise HTTPException(
                status_code=400,
                detail=f"Insufficient paternity leave balance. Available: {balance.paternity_balance} days"
            )
        balance.paternity_balance -= days
    elif leave_type == "COMPASSIONATE":
        if balance.compassionate_balance < days:
            raise HTTPException(
                status_code=400,
                detail=f"Insufficient compassionate leave balance. Available: {balance.compassionate_balance} days"
            )
        balance.compassionate_balance -= days
    # LEAVE_WITHOUT_PAY doesn't deduct from any balance
    
    application.deducted = True
    application.deduction_date = datetime.utcnow()
    
    db.commit()


# =============================================================================
# API ENDPOINTS - LEAVE MANAGEMENT
# =============================================================================

@router.post("/leave/apply", status_code=status.HTTP_201_CREATED)
def apply_for_leave(
    application: LeaveApplicationCreate,
    db: Session = Depends(get_db),
    current_user: CurrentUser = Depends(has_role(settings.ROLES))
):
    """
    POST /api/v1/hr/leave/apply
    Staff applies for leave. Leave days automatically deducted upon approval.
    """
    # Validate dates
    if application.start_date > application.end_date:
        raise HTTPException(status_code=400, detail="Start date cannot be after end date")
    
    if application.start_date < date.today():
        raise HTTPException(status_code=400, detail="Cannot apply for leave in the past")
    
    # Calculate leave days
    total_days = calculate_leave_days(application.start_date, application.end_date)
    
    if total_days <= 0:
        raise HTTPException(status_code=400, detail="Leave must be at least 1 working day")
    
    # Check balance (except for LEAVE_WITHOUT_PAY)
    year = application.start_date.year
    balance = get_or_create_leave_balance(db, current_user.id, year)
    
    leave_type = application.leave_type.value
    if leave_type == "ANNUAL" and balance.annual_balance < total_days:
        raise HTTPException(
            status_code=400,
            detail=f"Insufficient annual leave. Available: {balance.annual_balance} days, Requested: {total_days} days"
        )
    elif leave_type == "SICK" and balance.sick_balance < total_days:
        raise HTTPException(
            status_code=400,
            detail=f"Insufficient sick leave. Available: {balance.sick_balance} days"
        )
    elif leave_type == "STUDY" and balance.study_balance < total_days:
        raise HTTPException(
            status_code=400,
            detail=f"Insufficient study leave. Available: {balance.study_balance} days"
        )
    
    # Generate application ID
    application_id = f"LV-{datetime.now().year}-{str(uuid.uuid4())[:8].upper()}"
    
    # Create application
    new_application = LeaveApplication(
        application_id=application_id,
        user_id=current_user.id,
        leave_type=leave_type,
        start_date=application.start_date,
        end_date=application.end_date,
        total_days=total_days,
        reason=application.reason,
        handover_notes=application.handover_notes,
        emergency_contact=application.emergency_contact,
        status="PENDING"
    )
    
    db.add(new_application)
    db.commit()
    db.refresh(new_application)
    
    return {
        "message": "Leave application submitted successfully",
        "application_id": application_id,
        "leave_type": LEAVE_TYPE_CONFIG[leave_type]["name"],
        "start_date": application.start_date.isoformat(),
        "end_date": application.end_date.isoformat(),
        "total_days": total_days,
        "status": "PENDING",
        "requires_approval": LEAVE_TYPE_CONFIG[leave_type]["requires_approval"]
    }


@router.get("/leave/my-applications")
def get_my_leave_applications(
    status: Optional[str] = None,
    year: Optional[int] = None,
    db: Session = Depends(get_db),
    current_user: CurrentUser = Depends(has_role(settings.ROLES))
):
    """
    GET /api/v1/hr/leave/my-applications
    Get all leave applications for current user.
    """
    query = db.query(LeaveApplication).filter(LeaveApplication.user_id == current_user.id)
    
    if status:
        query = query.filter(LeaveApplication.status == status.upper())
    
    if year:
        query = query.filter(extract('year', LeaveApplication.start_date) == year)
    
    applications = query.order_by(LeaveApplication.submitted_at.desc()).all()
    
    return {
        "applications": [
            {
                "application_id": app.application_id,
                "leave_type": app.leave_type,
                "leave_type_name": LEAVE_TYPE_CONFIG.get(app.leave_type, {}).get("name", app.leave_type),
                "start_date": app.start_date,
                "end_date": app.end_date,
                "total_days": app.total_days,
                "reason": app.reason,
                "status": app.status,
                "submitted_at": app.submitted_at,
                "approved_at": app.approved_at
            }
            for app in applications
        ],
        "total": len(applications)
    }


@router.get("/leave/balance")
def get_my_leave_balance(
    year: Optional[int] = None,
    db: Session = Depends(get_db),
    current_user: CurrentUser = Depends(has_role(settings.ROLES))
):
    """
    GET /api/v1/hr/leave/balance
    Get leave balance for current user.
    """
    if not year:
        year = datetime.now().year
    
    balance = get_or_create_leave_balance(db, current_user.id, year)
    
    # Get pending applications that haven't been deducted
    pending = db.query(LeaveApplication).filter(
        LeaveApplication.user_id == current_user.id,
        LeaveApplication.status == "PENDING",
        LeaveApplication.deducted == False,
        extract('year', LeaveApplication.start_date) == year
    ).all()
    
    pending_annual = sum(app.total_days for app in pending if app.leave_type == "ANNUAL")
    pending_sick = sum(app.total_days for app in pending if app.leave_type == "SICK")
    
    return {
        "year": year,
        "balances": {
            "annual": {
                "entitlement": balance.annual_entitlement,
                "balance": balance.annual_balance,
                "pending": pending_annual,
                "available": balance.annual_balance - pending_annual,
                "carried_over": balance.carried_over
            },
            "sick": {
                "entitlement": LEAVE_TYPE_CONFIG["SICK"]["default_entitlement"],
                "balance": balance.sick_balance,
                "pending": pending_sick,
                "available": balance.sick_balance - pending_sick
            },
            "study": {
                "entitlement": LEAVE_TYPE_CONFIG["STUDY"]["default_entitlement"],
                "balance": balance.study_balance
            },
            "maternity": {
                "entitlement": LEAVE_TYPE_CONFIG["MATERNITY"]["default_entitlement"],
                "balance": balance.maternity_balance
            },
            "paternity": {
                "entitlement": LEAVE_TYPE_CONFIG["PATERNITY"]["default_entitlement"],
                "balance": balance.paternity_balance
            },
            "compassionate": {
                "entitlement": LEAVE_TYPE_CONFIG["COMPASSIONATE"]["default_entitlement"],
                "balance": balance.compassionate_balance
            }
        },
        "summary": {
            "total_annual_used": balance.annual_entitlement + balance.carried_over - balance.annual_balance,
            "total_sick_used": LEAVE_TYPE_CONFIG["SICK"]["default_entitlement"] - balance.sick_balance
        }
    }


@router.get("/leave/pending-approvals")
def get_pending_leave_approvals(
    db: Session = Depends(get_db),
    current_user: CurrentUser = Depends(has_role(["Admin", "Partner", "Manager"]))
):
    """
    GET /api/v1/hr/leave/pending-approvals
    Get all pending leave applications for approval (Manager/Partner/Admin only).
    """
    applications = db.query(LeaveApplication).filter(
        LeaveApplication.status == "PENDING"
    ).order_by(LeaveApplication.submitted_at.asc()).all()
    
    result = []
    for app in applications:
        user = db.query(User).filter(User.id == app.user_id).first()
        result.append({
            "application_id": app.application_id,
            "staff_name": user.name if user else "Unknown",
            "staff_email": user.email if user else None,
            "leave_type": app.leave_type,
            "leave_type_name": LEAVE_TYPE_CONFIG.get(app.leave_type, {}).get("name", app.leave_type),
            "start_date": app.start_date,
            "end_date": app.end_date,
            "total_days": app.total_days,
            "reason": app.reason,
            "submitted_at": app.submitted_at,
            "days_pending": (datetime.now() - app.submitted_at).days
        })
    
    return {
        "pending_applications": result,
        "total": len(result)
    }


@router.put("/leave/{application_id}/approve")
def approve_leave_application(
    application_id: str,
    notes: Optional[str] = None,
    db: Session = Depends(get_db),
    current_user: CurrentUser = Depends(has_role(["Admin", "Partner", "Manager"]))
):
    """
    PUT /api/v1/hr/leave/{application_id}/approve
    Approve a leave application. Automatically deducts from staff balance.
    """
    application = db.query(LeaveApplication).filter(
        LeaveApplication.application_id == application_id
    ).first()
    
    if not application:
        raise HTTPException(status_code=404, detail="Leave application not found")
    
    if application.status != "PENDING":
        raise HTTPException(
            status_code=400,
            detail=f"Cannot approve application with status: {application.status}"
        )
    
    # Deduct from balance
    try:
        deduct_leave_from_balance(db, application)
    except HTTPException as e:
        raise e
    
    # Update application status
    application.status = "APPROVED"
    application.approved_by = current_user.id
    application.approved_at = datetime.utcnow()
    
    db.commit()
    
    # Get user details
    user = db.query(User).filter(User.id == application.user_id).first()
    
    return {
        "message": "Leave approved and deducted from balance",
        "application_id": application_id,
        "staff_name": user.name if user else None,
        "leave_type": application.leave_type,
        "total_days": application.total_days,
        "start_date": application.start_date.isoformat(),
        "end_date": application.end_date.isoformat(),
        "approved_by": current_user.name,
        "approved_at": application.approved_at.isoformat(),
        "balance_deducted": True
    }


@router.put("/leave/{application_id}/reject")
def reject_leave_application(
    application_id: str,
    rejection_reason: str = Query(..., min_length=10),
    db: Session = Depends(get_db),
    current_user: CurrentUser = Depends(has_role(["Admin", "Partner", "Manager"]))
):
    """
    PUT /api/v1/hr/leave/{application_id}/reject
    Reject a leave application.
    """
    application = db.query(LeaveApplication).filter(
        LeaveApplication.application_id == application_id
    ).first()
    
    if not application:
        raise HTTPException(status_code=404, detail="Leave application not found")
    
    if application.status != "PENDING":
        raise HTTPException(
            status_code=400,
            detail=f"Cannot reject application with status: {application.status}"
        )
    
    application.status = "REJECTED"
    application.approved_by = current_user.id
    application.approved_at = datetime.utcnow()
    application.rejection_reason = rejection_reason
    
    db.commit()
    
    return {
        "message": "Leave application rejected",
        "application_id": application_id,
        "rejection_reason": rejection_reason
    }


@router.delete("/leave/{application_id}/cancel")
def cancel_leave_application(
    application_id: str,
    db: Session = Depends(get_db),
    current_user: CurrentUser = Depends(has_role(settings.ROLES))
):
    """
    DELETE /api/v1/hr/leave/{application_id}/cancel
    Cancel own pending leave application.
    """
    application = db.query(LeaveApplication).filter(
        LeaveApplication.application_id == application_id,
        LeaveApplication.user_id == current_user.id
    ).first()
    
    if not application:
        raise HTTPException(status_code=404, detail="Leave application not found")
    
    if application.status != "PENDING":
        raise HTTPException(
            status_code=400,
            detail=f"Cannot cancel application with status: {application.status}"
        )
    
    application.status = "CANCELLED"
    db.commit()
    
    return {
        "message": "Leave application cancelled",
        "application_id": application_id
    }


@router.post("/leave/year-end-process/{year}")
def process_year_end_leave(
    year: int,
    db: Session = Depends(get_db),
    current_user: CurrentUser = Depends(has_role(["Admin", "Partner"]))
):
    """
    POST /api/v1/hr/leave/year-end-process/{year}
    Process year-end leave carry-over. Max 10 days can be carried to next year.
    Admin/Partner only.
    """
    if year >= datetime.now().year:
        raise HTTPException(
            status_code=400,
            detail="Can only process year-end for past years"
        )
    
    # Get all users with leave balances for this year
    balances = db.query(LeaveBalance).filter(LeaveBalance.year == year).all()
    
    processed = []
    for balance in balances:
        unused_annual = balance.annual_balance
        
        if unused_annual > 0:
            # Max 10 days can be carried over
            carried_over = min(unused_annual, 10.0)
            forfeited = max(0, unused_annual - 10.0)
            
            # Create carry over record
            carry_over = LeaveCarryOver(
                user_id=balance.user_id,
                from_year=year,
                to_year=year + 1,
                unused_days=unused_annual,
                carried_over_days=carried_over,
                forfeited_days=forfeited,
                expiry_date=date(year + 1, 12, 31),
                processed_by=current_user.id
            )
            
            db.add(carry_over)
            
            # Get user name
            user = db.query(User).filter(User.id == balance.user_id).first()
            
            processed.append({
                "user_id": balance.user_id,
                "user_name": user.name if user else None,
                "unused_days": unused_annual,
                "carried_over": carried_over,
                "forfeited": forfeited
            })
    
    db.commit()
    
    return {
        "message": f"Year-end leave processing complete for {year}",
        "year": year,
        "next_year": year + 1,
        "staff_processed": len(processed),
        "total_days_carried_over": sum(p["carried_over"] for p in processed),
        "total_days_forfeited": sum(p["forfeited"] for p in processed),
        "details": processed
    }


@router.get("/leave/types")
def get_leave_types(
    current_user: CurrentUser = Depends(has_role(settings.ROLES))
):
    """
    GET /api/v1/hr/leave/types
    Get all available leave types with their configurations.
    """
    return {
        "leave_types": [
            {
                "code": code,
                **config
            }
            for code, config in LEAVE_TYPE_CONFIG.items()
        ],
        "carry_over_policy": {
            "max_days": 10,
            "applicable_to": ["ANNUAL"],
            "expiry": "End of following year",
            "note": "Maximum 10 days annual leave can be carried to next year. Excess days are forfeited."
        }
    }


@router.get("/leave/staff/{user_id}/balance")
def get_staff_leave_balance(
    user_id: int,
    year: Optional[int] = None,
    db: Session = Depends(get_db),
    current_user: CurrentUser = Depends(has_role(["Admin", "Partner", "Manager"]))
):
    """
    GET /api/v1/hr/leave/staff/{user_id}/balance
    Get leave balance for specific staff member (Manager/Partner/Admin only).
    """
    if not year:
        year = datetime.now().year
    
    # Verify user exists
    user = db.query(User).filter(User.id == user_id).first()
    if not user:
        raise HTTPException(status_code=404, detail="User not found")
    
    balance = get_or_create_leave_balance(db, user_id, year)
    
    # Get all applications for this year
    applications = db.query(LeaveApplication).filter(
        LeaveApplication.user_id == user_id,
        extract('year', LeaveApplication.start_date) == year
    ).all()
    
    return {
        "user_id": user_id,
        "user_name": user.name,
        "year": year,
        "annual_balance": balance.annual_balance,
        "annual_entitlement": balance.annual_entitlement,
        "carried_over": balance.carried_over,
        "sick_balance": balance.sick_balance,
        "study_balance": balance.study_balance,
        "applications_this_year": len(applications),
        "approved_applications": len([a for a in applications if a.status == "APPROVED"]),
        "pending_applications": len([a for a in applications if a.status == "PENDING"])
    }


@router.get("/leave/accrued-calculation")
def calculate_accrued_leave(
    employment_start_date: date = Query(..., description="Employee's start date"),
    calculation_date: Optional[date] = Query(None, description="Date to calculate up to (default: today)"),
    current_user: CurrentUser = Depends(has_role(settings.ROLES))
):
    """
    GET /api/v1/hr/leave/accrued-calculation
    Calculate accrued annual leave based on months worked.
    Annual leave: 28 days per year = 2.33 days per month cumulative accrual.
    """
    if not calculation_date:
        calculation_date = date.today()
    
    if employment_start_date > calculation_date:
        raise HTTPException(
            status_code=400,
            detail="Employment start date cannot be after calculation date"
        )
    
    # Calculate months worked
    months_worked = (
        (calculation_date.year - employment_start_date.year) * 12 +
        (calculation_date.month - employment_start_date.month)
    )
    
    # Add partial month if days worked in current month > 15
    if calculation_date.day >= 15:
        months_worked += 1
    
    # Calculate accrued leave (2.33 days per month, rounded to 2 decimals)
    monthly_accrual = 2.33
    accrued_days = round(months_worked * monthly_accrual, 2)
    
    # Cap at annual entitlement (28 days per year)
    years_completed = months_worked // 12
    months_in_current_year = months_worked % 12
    
    max_accrued = (years_completed * 28.0) + (months_in_current_year * monthly_accrual)
    accrued_days = min(accrued_days, round(max_accrued, 2))
    
    return {
        "employment_start_date": employment_start_date.isoformat(),
        "calculation_date": calculation_date.isoformat(),
        "months_worked": months_worked,
        "years_completed": years_completed,
        "months_in_current_year": months_in_current_year,
        "accrual_rate": {
            "per_month": monthly_accrual,
            "per_year": 28.0,
            "description": "Annual leave accrues at 2.33 days per month (28 days per year)"
        },
        "accrued_leave_days": accrued_days,
        "explanation": f"Based on {months_worked} months of service at 2.33 days/month"
    }


# =============================================================================
# EXISTING PERFORMANCE MANAGEMENT ENDPOINTS
# =============================================================================

# --- 1. PERFORMANCE MANAGEMENT (Module 4: Formal Appraisal) ---

@router.post("/performance_reviews", response_model=ReviewOut, status_code=status.HTTP_201_CREATED)
def submit_performance_review(
    review_data: ReviewCreate,
    db: Session = Depends(get_db),
    current_user: CurrentUser = Depends(has_role(["Admin", "Partner", "Manager"]))
):
    """
    POST /api/v1/hr/performance_reviews - Submits a formal staff performance review record.
    RBAC: Restricted to review-approving roles.
    """
    if review_data.user_id == current_user.id:
        raise HTTPException(status_code=403, detail="Cannot submit a review for yourself.")
        
    db_review = PerformanceReview(
        **review_data.model_dump(),
        reviewer_user_id=current_user.id
    )
    db.add(db_review)
    db.commit()
    db.refresh(db_review)
    return db_review

@router.get("/user/{user_id}/reviews", response_model=List[ReviewOut])
def get_user_performance_history(
    user_id: int,
    db: Session = Depends(get_db),
    current_user: CurrentUser = Depends(has_role(["Admin", "Partner", "Manager"]))
):
    """
    GET /api/v1/hr/user/{id}/reviews - Retrieves a user's historical performance reviews.
    """
    reviews = db.query(PerformanceReview).filter(PerformanceReview.user_id == user_id).order_by(PerformanceReview.review_year.desc()).all()
    return reviews


# --- 2. COMPENSATION AND COST CONTROL ---

@router.put("/user/{user_id}/cost_rate")
def update_user_cost_rate(
    user_id: int,
    rate_update: UserCostRateUpdate,
    db: Session = Depends(get_db),
    current_user: CurrentUser = Depends(has_role(["Admin", "Partner"]))
):
    """
    PUT /api/v1/hr/user/{id}/cost_rate - Updates a user's confidential internal hourly cost rate.
    CRITICAL: This rate feeds the margin calculation in the firm_finance module.
    RBAC: Highly restricted access.
    """
    user = db.query(User).filter(User.id == user_id).first()
    if not user:
        raise HTTPException(status_code=404, detail="User not found.")

    user.internal_cost_rate = rate_update.internal_cost_rate
    db.commit()
    return {"message": f"Internal cost rate for User {user_id} updated to ${rate_update.internal_cost_rate:.2f}."}


# --- 3. TRAINING AND CPD TRACKING ---

@router.post("/training", response_model=TrainingOut, status_code=status.HTTP_201_CREATED)
def log_training_completion(
    training_data: TrainingCreate,
    db: Session = Depends(get_db),
    current_user: CurrentUser = Depends(has_role(["Admin", "Manager", "Senior Associate"]))
):
    """
    POST /api/v1/hr/training - Logs the completion of a training course, tracking CPD hours.
    """
    db_training = TrainingRecord(**training_data.model_dump())
    db.add(db_training)
    db.commit()
    db.refresh(db_training)
    return db_training