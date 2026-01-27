# api/field_visits.py - Field Visit / Out of Office Tracking Module
"""
Field Visit Management Module for IFS Celeritas
Tracks staff out-of-office activities including:
- Client visits and field work
- Transport allowances and expenses
- Time and cost tracking per engagement
- Daily and weekly reports for partners
"""

from datetime import datetime, date, timedelta
from typing import List, Optional
from fastapi import APIRouter, Depends, HTTPException, status, Query
from sqlalchemy.orm import Session
from sqlalchemy import func, extract, and_, or_
from pydantic import BaseModel, Field
from enum import Enum
import uuid

# For PDF generation
from io import BytesIO
from fastapi.responses import StreamingResponse

# Absolute imports
from database import get_db
from models import User, Client, Engagement, FieldVisit, BoltRideIntegration, BoltMonthlyReport
from security import User as CurrentUser, has_role
from config import settings
import json

router = APIRouter()


# =============================================================================
# ENUMS AND CONSTANTS
# =============================================================================

class TransportMode(str, Enum):
    """Available transport modes"""
    COMPANY_CAR = "COMPANY_CAR"
    PERSONAL_CAR = "PERSONAL_CAR"
    PUBLIC_TRANSPORT = "PUBLIC_TRANSPORT"
    TAXI_UBER = "TAXI_UBER"
    MOTORCYCLE = "MOTORCYCLE"
    WALKING = "WALKING"
    OTHER = "OTHER"


class VisitStatus(str, Enum):
    """Field visit statuses"""
    PENDING = "PENDING"
    APPROVED = "APPROVED"
    REJECTED = "REJECTED"
    COMPLETED = "COMPLETED"
    CANCELLED = "CANCELLED"


TRANSPORT_RATES = {
    "PERSONAL_CAR": {
        "rate_per_km": 800,  # TZS per km
        "description": "Personal vehicle mileage reimbursement"
    },
    "MOTORCYCLE": {
        "rate_per_km": 400,  # TZS per km
        "description": "Motorcycle mileage reimbursement"
    },
    "PUBLIC_TRANSPORT": {
        "allowance": "Actual cost",
        "description": "Public transport reimbursement at actual cost"
    },
    "TAXI_UBER": {
        "allowance": "Actual cost (with receipt)",
        "description": "Taxi/ride-hailing reimbursement"
    }
}


# =============================================================================
# PYDANTIC SCHEMAS
# =============================================================================

class FieldVisitCreate(BaseModel):
    """Schema for creating a field visit request"""
    visit_date: date
    departure_time: str = Field(..., pattern=r"^\d{2}:\d{2}$", example="09:00")
    expected_return_time: str = Field(..., pattern=r"^\d{2}:\d{2}$", example="17:00")
    destination: str = Field(..., min_length=5, max_length=500)
    visit_purpose: str = Field(..., min_length=10, max_length=2000)
    client_id: Optional[int] = None
    client_name: Optional[str] = None
    engagement_id: Optional[str] = None
    engagement_code: Optional[str] = None
    transport_required: bool = False
    transport_mode: Optional[TransportMode] = None
    transport_allowance_requested: Optional[float] = 0.0
    mileage_km: Optional[float] = None
    fuel_advance_requested: Optional[float] = 0.0
    other_expenses_estimated: Optional[float] = 0.0
    expense_description: Optional[str] = None


class FieldVisitUpdate(BaseModel):
    """Schema for updating field visit after completion"""
    actual_transport_cost: Optional[float] = None
    actual_other_expenses: Optional[float] = None
    actual_hours_spent: Optional[float] = None
    billable_hours: Optional[float] = None
    visit_notes: Optional[str] = None
    follow_up_required: bool = False
    follow_up_notes: Optional[str] = None


class FieldVisitResponse(BaseModel):
    visit_id: str
    user_id: int
    visit_date: date
    destination: str
    visit_purpose: str
    client_name: Optional[str]
    engagement_code: Optional[str]
    transport_allowance_requested: float
    status: str
    submitted_at: datetime
    
    class Config:
        from_attributes = True


# =============================================================================
# HELPER FUNCTIONS
# =============================================================================

def calculate_transport_allowance(transport_mode: str, mileage_km: Optional[float] = None) -> dict:
    """Calculate transport allowance based on mode and mileage"""
    if transport_mode == "PERSONAL_CAR" and mileage_km:
        allowance = mileage_km * TRANSPORT_RATES["PERSONAL_CAR"]["rate_per_km"]
        return {
            "mode": transport_mode,
            "mileage_km": mileage_km,
            "rate_per_km": TRANSPORT_RATES["PERSONAL_CAR"]["rate_per_km"],
            "total_allowance": allowance
        }
    elif transport_mode == "MOTORCYCLE" and mileage_km:
        allowance = mileage_km * TRANSPORT_RATES["MOTORCYCLE"]["rate_per_km"]
        return {
            "mode": transport_mode,
            "mileage_km": mileage_km,
            "rate_per_km": TRANSPORT_RATES["MOTORCYCLE"]["rate_per_km"],
            "total_allowance": allowance
        }
    else:
        return {
            "mode": transport_mode,
            "allowance_type": "Actual cost with receipt"
        }


# =============================================================================
# API ENDPOINTS - FIELD VISIT MANAGEMENT
# =============================================================================

@router.post("/request", status_code=status.HTTP_201_CREATED)
def create_field_visit_request(
    visit: FieldVisitCreate,
    db: Session = Depends(get_db),
    current_user: CurrentUser = Depends(has_role(settings.ROLES))
):
    """
    POST /api/v1/field-visits/request
    Staff submits field visit/out-of-office request with client details and transport needs.
    """
    # Validate visit date
    if visit.visit_date < date.today():
        raise HTTPException(
            status_code=400,
            detail="Visit date cannot be in the past"
        )
    
    # Validate client/engagement if provided
    if visit.client_id:
        client = db.query(Client).filter(Client.id == visit.client_id).first()
        if not client:
            raise HTTPException(status_code=404, detail="Client not found")
        client_name = client.name
    else:
        client_name = visit.client_name
    
    if visit.engagement_id:
        engagement = db.query(Engagement).filter(Engagement.id == visit.engagement_id).first()
        if not engagement:
            raise HTTPException(status_code=404, detail="Engagement not found")
        engagement_code = engagement.id
    else:
        engagement_code = visit.engagement_code
    
    # Calculate transport allowance if applicable
    transport_allowance = 0.0
    if visit.transport_required and visit.transport_mode:
        if visit.transport_mode.value in ["PERSONAL_CAR", "MOTORCYCLE"] and visit.mileage_km:
            calc = calculate_transport_allowance(visit.transport_mode.value, visit.mileage_km)
            transport_allowance = calc.get("total_allowance", 0.0)
        else:
            transport_allowance = visit.transport_allowance_requested or 0.0
    
    # Generate visit ID
    visit_id = f"FV-{datetime.now().year}-{str(uuid.uuid4())[:8].upper()}"
    
    # Create field visit record
    new_visit = FieldVisit(
        visit_id=visit_id,
        user_id=current_user.id,
        visit_date=visit.visit_date,
        departure_time=visit.departure_time,
        expected_return_time=visit.expected_return_time,
        destination=visit.destination,
        visit_purpose=visit.visit_purpose,
        client_id=visit.client_id,
        client_name=client_name,
        engagement_id=visit.engagement_id,
        engagement_code=engagement_code,
        transport_required=visit.transport_required,
        transport_mode=visit.transport_mode.value if visit.transport_mode else None,
        transport_allowance_requested=transport_allowance,
        mileage_km=visit.mileage_km,
        fuel_advance_requested=visit.fuel_advance_requested or 0.0,
        other_expenses_estimated=visit.other_expenses_estimated or 0.0,
        expense_description=visit.expense_description,
        status="PENDING"
    )
    
    db.add(new_visit)
    db.commit()
    db.refresh(new_visit)
    
    return {
        "message": "Field visit request submitted successfully",
        "visit_id": visit_id,
        "visit_date": visit.visit_date.isoformat(),
        "destination": visit.destination,
        "client_name": client_name,
        "engagement_code": engagement_code,
        "transport_allowance": transport_allowance,
        "fuel_advance": visit.fuel_advance_requested or 0.0,
        "estimated_total_cost": transport_allowance + (visit.fuel_advance_requested or 0.0) + (visit.other_expenses_estimated or 0.0),
        "status": "PENDING",
        "requires_approval": True
    }


@router.get("/my-visits")
def get_my_field_visits(
    status: Optional[str] = None,
    from_date: Optional[date] = None,
    to_date: Optional[date] = None,
    db: Session = Depends(get_db),
    current_user: CurrentUser = Depends(has_role(settings.ROLES))
):
    """
    GET /api/v1/field-visits/my-visits
    Get all field visit requests for current user.
    """
    query = db.query(FieldVisit).filter(FieldVisit.user_id == current_user.id)
    
    if status:
        query = query.filter(FieldVisit.status == status.upper())
    
    if from_date:
        query = query.filter(FieldVisit.visit_date >= from_date)
    
    if to_date:
        query = query.filter(FieldVisit.visit_date <= to_date)
    
    visits = query.order_by(FieldVisit.visit_date.desc()).all()
    
    return {
        "visits": [
            {
                "visit_id": v.visit_id,
                "visit_date": v.visit_date,
                "departure_time": v.departure_time,
                "destination": v.destination,
                "visit_purpose": v.visit_purpose,
                "client_name": v.client_name,
                "engagement_code": v.engagement_code,
                "transport_allowance": v.transport_allowance_requested,
                "status": v.status,
                "submitted_at": v.submitted_at,
                "approved_at": v.approved_at
            }
            for v in visits
        ],
        "total": len(visits)
    }


@router.get("/pending-approvals")
def get_pending_field_visit_approvals(
    db: Session = Depends(get_db),
    current_user: CurrentUser = Depends(has_role(["Admin", "Partner", "Manager"]))
):
    """
    GET /api/v1/field-visits/pending-approvals
    Get all pending field visit requests for approval (Admin only).
    """
    visits = db.query(FieldVisit).filter(
        FieldVisit.status == "PENDING"
    ).order_by(FieldVisit.submitted_at.asc()).all()
    
    result = []
    for v in visits:
        user = db.query(User).filter(User.id == v.user_id).first()
        result.append({
            "visit_id": v.visit_id,
            "staff_name": user.name if user else "Unknown",
            "staff_email": user.email if user else None,
            "visit_date": v.visit_date,
            "departure_time": v.departure_time,
            "expected_return_time": v.expected_return_time,
            "destination": v.destination,
            "visit_purpose": v.visit_purpose,
            "client_name": v.client_name,
            "engagement_code": v.engagement_code,
            "transport_required": v.transport_required,
            "transport_mode": v.transport_mode,
            "transport_allowance": v.transport_allowance_requested,
            "fuel_advance": v.fuel_advance_requested,
            "other_expenses": v.other_expenses_estimated,
            "total_estimated_cost": (v.transport_allowance_requested or 0) + (v.fuel_advance_requested or 0) + (v.other_expenses_estimated or 0),
            "submitted_at": v.submitted_at,
            "days_pending": (datetime.now() - v.submitted_at).days
        })
    
    return {
        "pending_visits": result,
        "total": len(result),
        "total_estimated_cost": sum(v["total_estimated_cost"] for v in result)
    }


@router.put("/{visit_id}/approve")
def approve_field_visit(
    visit_id: str,
    approved_transport_allowance: Optional[float] = None,
    approved_fuel_advance: Optional[float] = None,
    notes: Optional[str] = None,
    db: Session = Depends(get_db),
    current_user: CurrentUser = Depends(has_role(["Admin"]))
):
    """
    PUT /api/v1/field-visits/{visit_id}/approve
    Approve field visit request. Admin can adjust transport allowance if needed.
    """
    visit = db.query(FieldVisit).filter(FieldVisit.visit_id == visit_id).first()
    
    if not visit:
        raise HTTPException(status_code=404, detail="Field visit request not found")
    
    if visit.status != "PENDING":
        raise HTTPException(
            status_code=400,
            detail=f"Cannot approve visit with status: {visit.status}"
        )
    
    # Update approved amounts if provided
    if approved_transport_allowance is not None:
        visit.transport_allowance_requested = approved_transport_allowance
    
    if approved_fuel_advance is not None:
        visit.fuel_advance_requested = approved_fuel_advance
    
    visit.status = "APPROVED"
    visit.approved_by = current_user.id
    visit.approved_at = datetime.utcnow()
    
    db.commit()
    
    # Get user details
    user = db.query(User).filter(User.id == visit.user_id).first()
    
    return {
        "message": "Field visit approved",
        "visit_id": visit_id,
        "staff_name": user.name if user else None,
        "visit_date": visit.visit_date.isoformat(),
        "destination": visit.destination,
        "client_name": visit.client_name,
        "engagement_code": visit.engagement_code,
        "approved_transport_allowance": visit.transport_allowance_requested,
        "approved_fuel_advance": visit.fuel_advance_requested,
        "approved_by": current_user.name,
        "approved_at": visit.approved_at.isoformat()
    }


@router.put("/{visit_id}/reject")
def reject_field_visit(
    visit_id: str,
    rejection_reason: str = Query(..., min_length=10),
    db: Session = Depends(get_db),
    current_user: CurrentUser = Depends(has_role(["Admin"]))
):
    """
    PUT /api/v1/field-visits/{visit_id}/reject
    Reject field visit request.
    """
    visit = db.query(FieldVisit).filter(FieldVisit.visit_id == visit_id).first()
    
    if not visit:
        raise HTTPException(status_code=404, detail="Field visit request not found")
    
    if visit.status != "PENDING":
        raise HTTPException(
            status_code=400,
            detail=f"Cannot reject visit with status: {visit.status}"
        )
    
    visit.status = "REJECTED"
    visit.approved_by = current_user.id
    visit.approved_at = datetime.utcnow()
    visit.rejection_reason = rejection_reason
    
    db.commit()
    
    return {
        "message": "Field visit rejected",
        "visit_id": visit_id,
        "rejection_reason": rejection_reason
    }


@router.put("/{visit_id}/complete")
def complete_field_visit(
    visit_id: str,
    completion: FieldVisitUpdate,
    db: Session = Depends(get_db),
    current_user: CurrentUser = Depends(has_role(settings.ROLES))
):
    """
    PUT /api/v1/field-visits/{visit_id}/complete
    Complete field visit and submit actual costs incurred.
    """
    visit = db.query(FieldVisit).filter(
        FieldVisit.visit_id == visit_id,
        FieldVisit.user_id == current_user.id
    ).first()
    
    if not visit:
        raise HTTPException(status_code=404, detail="Field visit not found")
    
    if visit.status != "APPROVED":
        raise HTTPException(
            status_code=400,
            detail=f"Can only complete approved visits. Current status: {visit.status}"
        )
    
    # Update actual costs
    visit.actual_transport_cost = completion.actual_transport_cost
    visit.actual_other_expenses = completion.actual_other_expenses
    visit.total_actual_cost = (completion.actual_transport_cost or 0) + (completion.actual_other_expenses or 0)
    
    # Update time tracking
    visit.actual_hours_spent = completion.actual_hours_spent
    visit.billable_hours = completion.billable_hours or completion.actual_hours_spent
    
    # Update notes and follow-up
    visit.visit_notes = completion.visit_notes
    visit.follow_up_required = completion.follow_up_required
    visit.follow_up_notes = completion.follow_up_notes
    
    visit.status = "COMPLETED"
    visit.completed_at = datetime.utcnow()
    
    db.commit()
    
    return {
        "message": "Field visit completed successfully",
        "visit_id": visit_id,
        "visit_date": visit.visit_date.isoformat(),
        "client_name": visit.client_name,
        "engagement_code": visit.engagement_code,
        "costs": {
            "estimated_transport": visit.transport_allowance_requested,
            "actual_transport": visit.actual_transport_cost,
            "actual_other": visit.actual_other_expenses,
            "total_actual": visit.total_actual_cost
        },
        "time": {
            "hours_spent": visit.actual_hours_spent,
            "billable_hours": visit.billable_hours
        },
        "follow_up_required": visit.follow_up_required,
        "completed_at": visit.completed_at.isoformat()
    }


@router.delete("/{visit_id}/cancel")
def cancel_field_visit(
    visit_id: str,
    cancellation_reason: str = Query(..., min_length=10),
    db: Session = Depends(get_db),
    current_user: CurrentUser = Depends(has_role(settings.ROLES))
):
    """
    DELETE /api/v1/field-visits/{visit_id}/cancel
    Cancel own pending field visit request.
    """
    visit = db.query(FieldVisit).filter(
        FieldVisit.visit_id == visit_id,
        FieldVisit.user_id == current_user.id
    ).first()
    
    if not visit:
        raise HTTPException(status_code=404, detail="Field visit not found")
    
    if visit.status not in ["PENDING", "APPROVED"]:
        raise HTTPException(
            status_code=400,
            detail=f"Cannot cancel visit with status: {visit.status}"
        )
    
    visit.status = "CANCELLED"
    visit.visit_notes = f"Cancelled: {cancellation_reason}"
    
    db.commit()
    
    return {
        "message": "Field visit cancelled",
        "visit_id": visit_id
    }


# =============================================================================
# REPORTING ENDPOINTS
# =============================================================================

@router.get("/daily-report")
def get_daily_field_visits_report(
    report_date: date = Query(default_factory=date.today),
    db: Session = Depends(get_db),
    current_user: CurrentUser = Depends(has_role(["Admin", "Partner", "Manager"]))
):
    """
    GET /api/v1/field-visits/daily-report
    Get daily field visits report for specified date (Partner/Admin access).
    """
    visits = db.query(FieldVisit).filter(
        FieldVisit.visit_date == report_date,
        FieldVisit.status.in_(["APPROVED", "COMPLETED"])
    ).order_by(FieldVisit.user_id).all()
    
    report_data = []
    total_transport = 0.0
    total_expenses = 0.0
    total_hours = 0.0
    
    for v in visits:
        user = db.query(User).filter(User.id == v.user_id).first()
        
        visit_data = {
            "visit_id": v.visit_id,
            "staff_name": user.name if user else "Unknown",
            "staff_role": user.role if user else None,
            "departure_time": v.departure_time,
            "expected_return": v.expected_return_time,
            "destination": v.destination,
            "purpose": v.visit_purpose,
            "client_name": v.client_name,
            "engagement_code": v.engagement_code,
            "transport_mode": v.transport_mode,
            "transport_cost": v.actual_transport_cost or v.transport_allowance_requested,
            "other_expenses": v.actual_other_expenses or v.other_expenses_estimated,
            "hours_spent": v.actual_hours_spent,
            "status": v.status
        }
        
        report_data.append(visit_data)
        
        total_transport += visit_data["transport_cost"] or 0
        total_expenses += visit_data["other_expenses"] or 0
        total_hours += visit_data["hours_spent"] or 0
    
    return {
        "report_type": "Daily Field Visits Report",
        "report_date": report_date.isoformat(),
        "generated_at": datetime.now().isoformat(),
        "generated_by": current_user.name,
        "summary": {
            "total_visits": len(visits),
            "total_transport_cost": total_transport,
            "total_other_expenses": total_expenses,
            "total_costs": total_transport + total_expenses,
            "total_hours": total_hours
        },
        "visits": report_data
    }


@router.get("/weekly-report")
def get_weekly_field_visits_report(
    week_start_date: Optional[date] = None,
    db: Session = Depends(get_db),
    current_user: CurrentUser = Depends(has_role(["Admin", "Partner", "Manager"]))
):
    """
    GET /api/v1/field-visits/weekly-report
    Get weekly field visits report (Partner/Admin access).
    """
    if not week_start_date:
        # Default to start of current week (Monday)
        today = date.today()
        week_start_date = today - timedelta(days=today.weekday())
    
    week_end_date = week_start_date + timedelta(days=6)
    
    visits = db.query(FieldVisit).filter(
        FieldVisit.visit_date >= week_start_date,
        FieldVisit.visit_date <= week_end_date,
        FieldVisit.status.in_(["APPROVED", "COMPLETED"])
    ).order_by(FieldVisit.visit_date, FieldVisit.user_id).all()
    
    # Group by date
    visits_by_date = {}
    total_transport = 0.0
    total_expenses = 0.0
    total_hours = 0.0
    
    for v in visits:
        date_str = v.visit_date.isoformat()
        if date_str not in visits_by_date:
            visits_by_date[date_str] = []
        
        user = db.query(User).filter(User.id == v.user_id).first()
        
        visit_data = {
            "visit_id": v.visit_id,
            "staff_name": user.name if user else "Unknown",
            "destination": v.destination,
            "client_name": v.client_name,
            "engagement_code": v.engagement_code,
            "transport_cost": v.actual_transport_cost or v.transport_allowance_requested or 0,
            "other_expenses": v.actual_other_expenses or v.other_expenses_estimated or 0,
            "hours_spent": v.actual_hours_spent,
            "status": v.status
        }
        
        visits_by_date[date_str].append(visit_data)
        
        total_transport += visit_data["transport_cost"]
        total_expenses += visit_data["other_expenses"]
        total_hours += visit_data["hours_spent"] or 0
    
    return {
        "report_type": "Weekly Field Visits Report",
        "week_start": week_start_date.isoformat(),
        "week_end": week_end_date.isoformat(),
        "generated_at": datetime.now().isoformat(),
        "generated_by": current_user.name,
        "summary": {
            "total_visits": len(visits),
            "total_transport_cost": total_transport,
            "total_other_expenses": total_expenses,
            "total_costs": total_transport + total_expenses,
            "total_hours": total_hours,
            "days_with_visits": len(visits_by_date)
        },
        "visits_by_date": visits_by_date
    }


@router.get("/client-visits/{client_id}")
def get_client_field_visits(
    client_id: int,
    from_date: Optional[date] = None,
    to_date: Optional[date] = None,
    db: Session = Depends(get_db),
    current_user: CurrentUser = Depends(has_role(["Admin", "Partner", "Manager"]))
):
    """
    GET /api/v1/field-visits/client-visits/{client_id}
    Get all field visits for a specific client (for cost tracking).
    """
    query = db.query(FieldVisit).filter(
        FieldVisit.client_id == client_id,
        FieldVisit.status.in_(["APPROVED", "COMPLETED"])
    )
    
    if from_date:
        query = query.filter(FieldVisit.visit_date >= from_date)
    
    if to_date:
        query = query.filter(FieldVisit.visit_date <= to_date)
    
    visits = query.order_by(FieldVisit.visit_date.desc()).all()
    
    # Get client name
    client = db.query(Client).filter(Client.id == client_id).first()
    
    total_transport = sum(v.actual_transport_cost or v.transport_allowance_requested or 0 for v in visits)
    total_expenses = sum(v.actual_other_expenses or v.other_expenses_estimated or 0 for v in visits)
    total_hours = sum(v.actual_hours_spent or 0 for v in visits)
    
    return {
        "client_id": client_id,
        "client_name": client.name if client else None,
        "period": {
            "from": from_date.isoformat() if from_date else None,
            "to": to_date.isoformat() if to_date else None
        },
        "summary": {
            "total_visits": len(visits),
            "total_transport_cost": total_transport,
            "total_other_expenses": total_expenses,
            "total_costs": total_transport + total_expenses,
            "total_hours": total_hours
        },
        "visits": [
            {
                "visit_id": v.visit_id,
                "visit_date": v.visit_date,
                "staff_name": db.query(User).filter(User.id == v.user_id).first().name,
                "destination": v.destination,
                "engagement_code": v.engagement_code,
                "transport_cost": v.actual_transport_cost or v.transport_allowance_requested,
                "other_expenses": v.actual_other_expenses or v.other_expenses_estimated,
                "hours_spent": v.actual_hours_spent
            }
            for v in visits
        ]
    }


@router.get("/engagement-visits/{engagement_id}")
def get_engagement_field_visits(
    engagement_id: str,
    db: Session = Depends(get_db),
    current_user: CurrentUser = Depends(has_role(["Admin", "Partner", "Manager"]))
):
    """
    GET /api/v1/field-visits/engagement-visits/{engagement_id}
    Get all field visits charged to a specific engagement.
    """
    visits = db.query(FieldVisit).filter(
        FieldVisit.engagement_id == engagement_id,
        FieldVisit.status.in_(["APPROVED", "COMPLETED"])
    ).order_by(FieldVisit.visit_date.desc()).all()
    
    # Get engagement details
    engagement = db.query(Engagement).filter(Engagement.id == engagement_id).first()
    
    total_transport = sum(v.actual_transport_cost or v.transport_allowance_requested or 0 for v in visits)
    total_expenses = sum(v.actual_other_expenses or v.other_expenses_estimated or 0 for v in visits)
    total_hours = sum(v.actual_hours_spent or 0 for v in visits)
    billable_hours = sum(v.billable_hours or 0 for v in visits)
    
    return {
        "engagement_id": engagement_id,
        "service_type": engagement.service_type if engagement else None,
        "summary": {
            "total_visits": len(visits),
            "total_transport_cost": total_transport,
            "total_other_expenses": total_expenses,
            "total_costs": total_transport + total_expenses,
            "total_hours": total_hours,
            "billable_hours": billable_hours
        },
        "visits": [
            {
                "visit_id": v.visit_id,
                "visit_date": v.visit_date,
                "staff_name": db.query(User).filter(User.id == v.user_id).first().name,
                "destination": v.destination,
                "transport_cost": v.actual_transport_cost or v.transport_allowance_requested,
                "other_expenses": v.actual_other_expenses or v.other_expenses_estimated,
                "hours_spent": v.actual_hours_spent,
                "billable_hours": v.billable_hours
            }
            for v in visits
        ]
    }


@router.get("/transport-rates")
def get_transport_rates(
    current_user: CurrentUser = Depends(has_role(settings.ROLES))
):
    """
    GET /api/v1/field-visits/transport-rates
    Get current transport reimbursement rates.
    """
    return {
        "transport_rates": [
            {
                "mode": mode,
                **rates
            }
            for mode, rates in TRANSPORT_RATES.items()
        ],
        "currency": "TZS",
        "note": "Rates are subject to firm policy and may be updated"
    }


@router.get("/detail/{visit_id}")
def get_field_visit_detail(
    visit_id: str,
    db: Session = Depends(get_db),
    current_user: CurrentUser = Depends(has_role(settings.ROLES))
):
    """
    GET /api/v1/field-visits/detail/{visit_id}
    Get detailed information about a specific field visit.
    """
    visit = db.query(FieldVisit).filter(FieldVisit.visit_id == visit_id).first()
    
    if not visit:
        raise HTTPException(status_code=404, detail="Field visit not found")
    
    # Get user and approver details
    user = db.query(User).filter(User.id == visit.user_id).first()
    approver = db.query(User).filter(User.id == visit.approved_by).first() if visit.approved_by else None
    
    return {
        "visit_id": visit.visit_id,
        "staff": {
            "id": visit.user_id,
            "name": user.name if user else None,
            "email": user.email if user else None,
            "role": user.role if user else None
        },
        "visit_details": {
            "date": visit.visit_date,
            "departure_time": visit.departure_time,
            "expected_return_time": visit.expected_return_time,
            "destination": visit.destination,
            "purpose": visit.visit_purpose
        },
        "client_engagement": {
            "client_id": visit.client_id,
            "client_name": visit.client_name,
            "engagement_id": visit.engagement_id,
            "engagement_code": visit.engagement_code
        },
        "transport": {
            "required": visit.transport_required,
            "mode": visit.transport_mode,
            "mileage_km": visit.mileage_km,
            "requested_allowance": visit.transport_allowance_requested,
            "fuel_advance": visit.fuel_advance_requested,
            "actual_cost": visit.actual_transport_cost
        },
        "expenses": {
            "estimated_other": visit.other_expenses_estimated,
            "description": visit.expense_description,
            "actual_other": visit.actual_other_expenses,
            "total_actual": visit.total_actual_cost,
            "receipt_uploaded": visit.expense_receipt_uploaded
        },
        "time_tracking": {
            "actual_hours": visit.actual_hours_spent,
            "billable_hours": visit.billable_hours
        },
        "approval": {
            "status": visit.status,
            "submitted_at": visit.submitted_at,
            "approved_by": approver.name if approver else None,
            "approved_at": visit.approved_at,
            "rejection_reason": visit.rejection_reason
        },
        "completion": {
            "completed_at": visit.completed_at,
            "notes": visit.visit_notes,
            "follow_up_required": visit.follow_up_required,
            "follow_up_notes": visit.follow_up_notes
        },
        "bolt_integration": {
            "bolt_ride_used": visit.bolt_ride_used,
            "bolt_ride_id": visit.bolt_ride_id,
            "bolt_ride_cost": visit.bolt_ride_cost,
            "integration_status": visit.bolt_integration_status
        }
    }


# =============================================================================
# BOLT RIDE INTEGRATION ENDPOINTS
# =============================================================================

class BoltRideCreate(BaseModel):
    """Schema for linking a Bolt ride to field visit"""
    bolt_order_id: str
    ride_date: date
    pickup_location: str
    dropoff_location: str
    ride_cost: float
    ride_distance_km: Optional[float] = None
    ride_duration_minutes: Optional[int] = None
    field_visit_id: Optional[int] = None
    engagement_code: Optional[str] = None
    ride_purpose: Optional[str] = None


@router.post("/bolt/link-ride")
def link_bolt_ride_to_field_visit(
    ride: BoltRideCreate,
    db: Session = Depends(get_db),
    current_user: CurrentUser = Depends(has_role(settings.ROLES))
):
    """
    POST /api/v1/field-visits/bolt/link-ride
    Link a Bolt ride from business account to field visit and engagement code.
    Staff can link rides manually or admin can bulk import.
    """
    # Check if Bolt ride already exists
    existing_ride = db.query(BoltRideIntegration).filter(
        BoltRideIntegration.bolt_order_id == ride.bolt_order_id
    ).first()
    
    if existing_ride:
        raise HTTPException(
            status_code=400,
            detail=f"Bolt ride {ride.bolt_order_id} is already linked"
        )
    
    # Get field visit details if provided
    field_visit = None
    engagement_id = None
    client_id = None
    client_name = None
    engagement_code = ride.engagement_code
    
    if ride.field_visit_id:
        field_visit = db.query(FieldVisit).filter(
            FieldVisit.id == ride.field_visit_id,
            FieldVisit.user_id == current_user.id
        ).first()
        
        if not field_visit:
            raise HTTPException(status_code=404, detail="Field visit not found")
        
        # Update field visit with Bolt ride info
        field_visit.bolt_ride_used = True
        field_visit.bolt_ride_id = ride.bolt_order_id
        field_visit.bolt_ride_cost = ride.ride_cost
        field_visit.bolt_integration_status = "LINKED"
        field_visit.actual_transport_cost = ride.ride_cost
        
        engagement_code = field_visit.engagement_code
        engagement_id = field_visit.engagement_id
        client_id = field_visit.client_id
        client_name = field_visit.client_name
    
    # Get engagement details if code provided
    if engagement_code and not engagement_id:
        engagement = db.query(Engagement).filter(Engagement.id == engagement_code).first()
        if engagement:
            engagement_id = engagement.id
            client_id = engagement.client_id
            if client_id:
                client = db.query(Client).filter(Client.id == client_id).first()
                if client:
                    client_name = client.name
    
    # Create Bolt ride integration record
    bolt_ride = BoltRideIntegration(
        user_id=current_user.id,
        staff_name=current_user.name,
        staff_email=current_user.email,
        staff_phone=getattr(current_user, 'phone', None),
        bolt_order_id=ride.bolt_order_id,
        bolt_company_url="https://business.bolt.eu/company/316195/rides/orders",
        ride_date=ride.ride_date,
        pickup_location=ride.pickup_location,
        dropoff_location=ride.dropoff_location,
        ride_cost=ride.ride_cost,
        ride_distance_km=ride.ride_distance_km,
        ride_duration_minutes=ride.ride_duration_minutes,
        field_visit_id=ride.field_visit_id,
        engagement_code=engagement_code,
        engagement_id=engagement_id,
        client_id=client_id,
        client_name=client_name,
        ride_month=ride.ride_date.month,
        ride_year=ride.ride_date.year,
        billing_period=f"{ride.ride_date.year}-{ride.ride_date.month:02d}",
        integration_status="LINKED",
        linked_at=datetime.utcnow(),
        ride_purpose=ride.ride_purpose,
        billable_amount=ride.ride_cost
    )
    
    db.add(bolt_ride)
    db.commit()
    db.refresh(bolt_ride)
    
    return {
        "message": "Bolt ride linked successfully",
        "bolt_order_id": ride.bolt_order_id,
        "staff_name": current_user.name,
        "staff_email": current_user.email,
        "engagement_code": engagement_code,
        "client_name": client_name,
        "ride_cost": ride.ride_cost,
        "ride_date": ride.ride_date.isoformat(),
        "billing_period": bolt_ride.billing_period,
        "bolt_company_url": "https://business.bolt.eu/company/316195/rides/orders"
    }


@router.get("/bolt/my-rides")
def get_my_bolt_rides(
    month: Optional[int] = None,
    year: Optional[int] = None,
    engagement_code: Optional[str] = None,
    db: Session = Depends(get_db),
    current_user: CurrentUser = Depends(has_role(settings.ROLES))
):
    """
    GET /api/v1/field-visits/bolt/my-rides
    Get all Bolt rides for current user with optional filters.
    """
    query = db.query(BoltRideIntegration).filter(
        BoltRideIntegration.user_id == current_user.id
    )
    
    if month:
        query = query.filter(BoltRideIntegration.ride_month == month)
    
    if year:
        query = query.filter(BoltRideIntegration.ride_year == year)
    
    if engagement_code:
        query = query.filter(BoltRideIntegration.engagement_code == engagement_code)
    
    rides = query.order_by(BoltRideIntegration.ride_date.desc()).all()
    
    total_cost = sum(r.ride_cost or 0 for r in rides)
    total_distance = sum(r.ride_distance_km or 0 for r in rides)
    
    return {
        "staff_name": current_user.name,
        "staff_email": current_user.email,
        "bolt_company_url": "https://business.bolt.eu/company/316195/rides/orders",
        "filters": {
            "month": month,
            "year": year,
            "engagement_code": engagement_code
        },
        "summary": {
            "total_rides": len(rides),
            "total_cost": total_cost,
            "total_distance_km": total_distance
        },
        "rides": [
            {
                "bolt_order_id": r.bolt_order_id,
                "ride_date": r.ride_date,
                "pickup": r.pickup_location,
                "dropoff": r.dropoff_location,
                "cost": r.ride_cost,
                "distance_km": r.ride_distance_km,
                "engagement_code": r.engagement_code,
                "client_name": r.client_name,
                "integration_status": r.integration_status
            }
            for r in rides
        ]
    }


@router.get("/bolt/monthly-report")
def get_bolt_monthly_report(
    month: int = Query(..., ge=1, le=12),
    year: int = Query(..., ge=2020),
    user_id: Optional[int] = None,
    db: Session = Depends(get_db),
    current_user: CurrentUser = Depends(has_role(["Admin", "Partner", "Manager"]))
):
    """
    GET /api/v1/field-visits/bolt/monthly-report
    Generate monthly Bolt rides report for a staff member (Admin/Partner/Manager access).
    Links all Bolt rides to engagement codes for the month.
    """
    billing_period = f"{year}-{month:02d}"
    
    # Determine which user to report on
    target_user_id = user_id if user_id else current_user.id
    user = db.query(User).filter(User.id == target_user_id).first()
    
    if not user:
        raise HTTPException(status_code=404, detail="User not found")
    
    # Get all Bolt rides for the period
    rides = db.query(BoltRideIntegration).filter(
        BoltRideIntegration.user_id == target_user_id,
        BoltRideIntegration.ride_month == month,
        BoltRideIntegration.ride_year == year
    ).all()
    
    # Group by engagement code
    engagement_breakdown = {}
    client_breakdown = {}
    
    for ride in rides:
        # Engagement breakdown
        eng_code = ride.engagement_code or "UNALLOCATED"
        if eng_code not in engagement_breakdown:
            engagement_breakdown[eng_code] = {
                "rides": 0,
                "cost": 0.0,
                "distance_km": 0.0,
                "client_name": ride.client_name
            }
        
        engagement_breakdown[eng_code]["rides"] += 1
        engagement_breakdown[eng_code]["cost"] += ride.ride_cost or 0
        engagement_breakdown[eng_code]["distance_km"] += ride.ride_distance_km or 0
        
        # Client breakdown
        client_name = ride.client_name or "UNALLOCATED"
        if client_name not in client_breakdown:
            client_breakdown[client_name] = {
                "rides": 0,
                "cost": 0.0
            }
        
        client_breakdown[client_name]["rides"] += 1
        client_breakdown[client_name]["cost"] += ride.ride_cost or 0
    
    total_cost = sum(r.ride_cost or 0 for r in rides)
    total_distance = sum(r.ride_distance_km or 0 for r in rides)
    
    # Check if monthly report record exists
    existing_report = db.query(BoltMonthlyReport).filter(
        BoltMonthlyReport.user_id == target_user_id,
        BoltMonthlyReport.billing_period == billing_period
    ).first()
    
    if not existing_report:
        # Create new monthly report record
        monthly_report = BoltMonthlyReport(
            report_month=month,
            report_year=year,
            billing_period=billing_period,
            user_id=target_user_id,
            staff_name=user.name,
            total_rides=len(rides),
            total_cost=total_cost,
            total_distance_km=total_distance,
            engagement_breakdown=json.dumps(engagement_breakdown),
            client_breakdown=json.dumps(client_breakdown),
            billable_amount=total_cost,
            reimbursable_amount=total_cost,
            report_status="DRAFT"
        )
        
        db.add(monthly_report)
        db.commit()
        db.refresh(monthly_report)
    
    return {
        "report_type": "Bolt Monthly Rides Report",
        "billing_period": billing_period,
        "month": month,
        "year": year,
        "staff": {
            "user_id": target_user_id,
            "name": user.name,
            "email": user.email,
            "phone": getattr(user, 'phone', None)
        },
        "bolt_company_url": "https://business.bolt.eu/company/316195/rides/orders",
        "summary": {
            "total_rides": len(rides),
            "total_cost": total_cost,
            "total_distance_km": total_distance,
            "billable_amount": total_cost
        },
        "engagement_breakdown": engagement_breakdown,
        "client_breakdown": client_breakdown,
        "rides": [
            {
                "bolt_order_id": r.bolt_order_id,
                "date": r.ride_date,
                "pickup": r.pickup_location,
                "dropoff": r.dropoff_location,
                "cost": r.ride_cost,
                "distance_km": r.ride_distance_km,
                "engagement_code": r.engagement_code,
                "client_name": r.client_name,
                "purpose": r.ride_purpose
            }
            for r in rides
        ]
    }


@router.get("/bolt/rides")
def get_bolt_rides(
    engagement_code: Optional[str] = None,
    staff_email: Optional[str] = None,
    from_date: Optional[date] = None,
    to_date: Optional[date] = None,
    db: Session = Depends(get_db),
    current_user: CurrentUser = Depends(has_role(["Admin", "Partner", "Manager"]))
):
    """
    GET /api/v1/field-visits/bolt/rides
    Get Bolt rides with optional filtering by engagement code, staff, or date range.
    """
    query = db.query(BoltRideIntegration)
    
    if engagement_code:
        query = query.filter(BoltRideIntegration.engagement_code == engagement_code)
    
    if staff_email:
        query = query.filter(BoltRideIntegration.staff_email == staff_email)
    
    if from_date:
        query = query.filter(BoltRideIntegration.ride_date >= from_date)
    
    if to_date:
        query = query.filter(BoltRideIntegration.ride_date <= to_date)
    
    rides = query.order_by(BoltRideIntegration.ride_date.desc()).all()
    
    total_cost = sum(r.ride_cost or 0 for r in rides)
    total_distance = sum(r.ride_distance_km or 0 for r in rides)
    
    return {
        "total_rides": len(rides),
        "total_cost": total_cost,
        "total_distance_km": total_distance,
        "bolt_company_url": "https://business.bolt.eu/company/316195/rides/orders",
        "filters": {
            "engagement_code": engagement_code,
            "staff_email": staff_email,
            "from_date": from_date.isoformat() if from_date else None,
            "to_date": to_date.isoformat() if to_date else None
        },
        "rides": [
            {
                "bolt_order_id": r.bolt_order_id,
                "ride_date": r.ride_date,
                "staff_name": r.staff_name,
                "staff_email": r.staff_email,
                "pickup_location": r.pickup_location,
                "dropoff_location": r.dropoff_location,
                "ride_cost": r.ride_cost,
                "ride_distance_km": r.ride_distance_km,
                "engagement_code": r.engagement_code,
                "client_name": r.client_name,
                "integration_status": r.integration_status
            }
            for r in rides
        ]
    }


@router.get("/bolt/engagement-rides/{engagement_code}")
def get_bolt_rides_by_engagement(
    engagement_code: str,
    from_date: Optional[date] = None,
    to_date: Optional[date] = None,
    db: Session = Depends(get_db),
    current_user: CurrentUser = Depends(has_role(["Admin", "Partner", "Manager"]))
):
    """
    GET /api/v1/field-visits/bolt/engagement-rides/{engagement_code}
    Get all Bolt rides charged to a specific engagement code.
    """
    query = db.query(BoltRideIntegration).filter(
        BoltRideIntegration.engagement_code == engagement_code
    )
    
    if from_date:
        query = query.filter(BoltRideIntegration.ride_date >= from_date)
    
    if to_date:
        query = query.filter(BoltRideIntegration.ride_date <= to_date)
    
    rides = query.order_by(BoltRideIntegration.ride_date.desc()).all()
    
    # Group by staff
    staff_breakdown = {}
    for ride in rides:
        staff_name = ride.staff_name
        if staff_name not in staff_breakdown:
            staff_breakdown[staff_name] = {
                "email": ride.staff_email,
                "phone": ride.staff_phone,
                "rides": 0,
                "cost": 0.0
            }
        
        staff_breakdown[staff_name]["rides"] += 1
        staff_breakdown[staff_name]["cost"] += ride.ride_cost or 0
    
    total_cost = sum(r.ride_cost or 0 for r in rides)
    
    return {
        "engagement_code": engagement_code,
        "client_name": rides[0].client_name if rides else None,
        "bolt_company_url": "https://business.bolt.eu/company/316195/rides/orders",
        "period": {
            "from": from_date.isoformat() if from_date else None,
            "to": to_date.isoformat() if to_date else None
        },
        "summary": {
            "total_rides": len(rides),
            "total_cost": total_cost,
            "unique_staff": len(staff_breakdown)
        },
        "staff_breakdown": staff_breakdown,
        "rides": [
            {
                "bolt_order_id": r.bolt_order_id,
                "ride_date": r.ride_date,
                "staff_name": r.staff_name,
                "staff_email": r.staff_email,
                "staff_phone": r.staff_phone,
                "pickup": r.pickup_location,
                "dropoff": r.dropoff_location,
                "cost": r.ride_cost,
                "distance_km": r.ride_distance_km
            }
            for r in rides
        ]
    }


@router.post("/bolt/bulk-import")
def bulk_import_bolt_rides(
    rides: List[BoltRideCreate],
    db: Session = Depends(get_db),
    current_user: CurrentUser = Depends(has_role(["Admin"]))
):
    """
    POST /api/v1/field-visits/bolt/bulk-import
    Bulk import Bolt rides from Bolt business dashboard (Admin only).
    Links rides to staff emails and engagement codes.
    """
    imported = []
    skipped = []
    errors = []
    
    for ride_data in rides:
        try:
            # Check if already exists
            existing = db.query(BoltRideIntegration).filter(
                BoltRideIntegration.bolt_order_id == ride_data.bolt_order_id
            ).first()
            
            if existing:
                skipped.append({
                    "bolt_order_id": ride_data.bolt_order_id,
                    "reason": "Already imported"
                })
                continue
            
            # Create new record
            bolt_ride = BoltRideIntegration(
                user_id=current_user.id,  # Can be updated later when matched to staff
                staff_name=current_user.name,
                staff_email=current_user.email,
                bolt_order_id=ride_data.bolt_order_id,
                bolt_company_url="https://business.bolt.eu/company/316195/rides/orders",
                ride_date=ride_data.ride_date,
                pickup_location=ride_data.pickup_location,
                dropoff_location=ride_data.dropoff_location,
                ride_cost=ride_data.ride_cost,
                ride_distance_km=ride_data.ride_distance_km,
                ride_duration_minutes=ride_data.ride_duration_minutes,
                engagement_code=ride_data.engagement_code,
                ride_month=ride_data.ride_date.month,
                ride_year=ride_data.ride_date.year,
                billing_period=f"{ride_data.ride_date.year}-{ride_data.ride_date.month:02d}",
                integration_status="PENDING",
                billable_amount=ride_data.ride_cost
            )
            
            db.add(bolt_ride)
            imported.append(ride_data.bolt_order_id)
            
        except Exception as e:
            errors.append({
                "bolt_order_id": ride_data.bolt_order_id,
                "error": str(e)
            })
    
    db.commit()
    
    return {
        "message": "Bolt rides bulk import completed",
        "summary": {
            "imported": len(imported),
            "skipped": len(skipped),
            "errors": len(errors)
        },
        "imported_rides": imported,
        "skipped_rides": skipped,
        "errors": errors
    }


@router.get("/bolt/staff-directory")
def get_bolt_staff_directory(
    db: Session = Depends(get_db),
    current_user: CurrentUser = Depends(has_role(["Admin", "Partner", "Manager"]))
):
    """
    GET /api/v1/field-visits/bolt/staff-directory
    Get all staff with their email and phone for Bolt ride matching.
    Uses Bolt company profile: https://business.bolt.eu/company/316195/people/users
    """
    users = db.query(User).filter(User.is_active == True).all()
    
    return {
        "bolt_company_id": "316195",
        "bolt_rides_url": "https://business.bolt.eu/company/316195/rides/orders",
        "bolt_staff_url": "https://business.bolt.eu/company/316195/people/users",
        "bolt_administrators_url": "https://business.bolt.eu/company/316195/people/administrators",
        "staff_count": len(users),
        "staff": [
            {
                "user_id": u.id,
                "name": u.name,
                "email": u.email,
                "phone": getattr(u, 'phone', None),
                "role": u.role,
                "department": u.department,
                "bolt_profile_linked": bool(getattr(u, 'phone', None)),
                "is_bolt_admin": u.role in ["Admin", "Partner"]
            }
            for u in users
        ],
        "instructions": {
            "bolt_rides": "Access monthly rides at the bolt_rides_url",
            "bolt_staff": "Verify staff profiles at the bolt_staff_url",
            "bolt_admins": "Manage administrators at the bolt_administrators_url",
            "matching": "Rides are matched to staff by email address"
        }
    }


@router.post("/bolt/sync-staff-profiles")
def sync_bolt_staff_profiles(
    staff_profiles: List[dict],
    db: Session = Depends(get_db),
    current_user: CurrentUser = Depends(has_role(["Admin"]))
):
    """
    POST /api/v1/field-visits/bolt/sync-staff-profiles
    Sync staff profiles from Bolt Business Portal (https://business.bolt.eu/company/316195/people/users).
    Updates staff email and phone numbers from Bolt to enable ride matching.
    
    Expected format:
    [
        {
            "name": "John Doe",
            "email": "john.doe@company.com",
            "phone": "+255712345678",
            "bolt_user_id": "bolt_user_123"
        }
    ]
    """
    updated = []
    created = []
    skipped = []
    
    for profile in staff_profiles:
        email = profile.get('email')
        name = profile.get('name')
        phone = profile.get('phone')
        bolt_user_id = profile.get('bolt_user_id')
        
        if not email:
            skipped.append({
                "name": name,
                "reason": "Missing email address"
            })
            continue
        
        # Find user by email
        user = db.query(User).filter(User.email == email).first()
        
        if user:
            # Update existing user with Bolt profile data
            if phone and hasattr(user, 'phone'):
                user.phone = phone
            if name and not user.name:
                user.name = name
            
            updated.append({
                "user_id": user.id,
                "name": user.name,
                "email": email,
                "phone": phone,
                "status": "Updated from Bolt profile"
            })
        else:
            # User doesn't exist in system
            skipped.append({
                "name": name,
                "email": email,
                "reason": "User not found in system. Create user first."
            })
    
    db.commit()
    
    return {
        "message": "Bolt staff profiles sync completed",
        "bolt_company_id": "316195",
        "bolt_staff_url": "https://business.bolt.eu/company/316195/people/users",
        "bolt_administrators_url": "https://business.bolt.eu/company/316195/people/administrators",
        "summary": {
            "updated": len(updated),
            "skipped": len(skipped)
        },
        "updated_users": updated,
        "skipped_profiles": skipped,
        "next_steps": [
            "1. Go to https://business.bolt.eu/company/316195/people/users",
            "2. Verify all staff profiles are up to date",
            "3. Check administrators at https://business.bolt.eu/company/316195/people/administrators",
            "4. Download monthly rides from https://business.bolt.eu/company/316195/rides/orders",
            "5. Import rides using /bolt/bulk-import endpoint"
        ]
    }


@router.get("/bolt/connection-info")
def get_bolt_connection_info(
    current_user: CurrentUser = Depends(has_role(["Admin", "Partner"]))
):
    """
    GET /api/v1/field-visits/bolt/connection-info
    Get Bolt Business account connection information (Admin/Partner only).
    Provides URLs and credentials for accessing Bolt Business dashboard.
    """
    return {
        "bolt_company_id": settings.BOLT_COMPANY_ID,
        "bolt_account": {
            "username": settings.BOLT_USERNAME,
            "note": "Use this account to access Bolt Business dashboard"
        },
        "bolt_urls": {
            "rides": settings.BOLT_RIDES_URL,
            "staff": settings.BOLT_STAFF_URL,
            "administrators": settings.BOLT_ADMIN_URL,
            "main_dashboard": f"https://business.bolt.eu/company/{settings.BOLT_COMPANY_ID}"
        },
        "integration_workflow": [
            {
                "step": 1,
                "action": "Login to Bolt Business",
                "url": "https://business.bolt.eu",
                "credentials": {
                    "username": settings.BOLT_USERNAME,
                    "password": "Stored in system config"
                }
            },
            {
                "step": 2,
                "action": "Verify Staff Profiles",
                "url": settings.BOLT_STAFF_URL,
                "description": "Ensure all staff have correct email addresses matching system users"
            },
            {
                "step": 3,
                "action": "Check Administrators",
                "url": settings.BOLT_ADMIN_URL,
                "description": "Verify admin access for ride approval and management"
            },
            {
                "step": 4,
                "action": "Download Monthly Rides",
                "url": settings.BOLT_RIDES_URL,
                "description": "Export ride data for the month and import using /bolt/bulk-import"
            },
            {
                "step": 5,
                "action": "Match Rides to Engagements",
                "endpoint": "POST /api/v1/field-visits/bolt/bulk-import",
                "description": "Import rides and link to engagement codes from field visits"
            }
        ],
        "data_matching": {
            "staff_matching": "Rides matched to staff by email address",
            "engagement_linking": "Each ride linked to engagement code specified in field visit",
            "cost_allocation": "All Bolt ride costs automatically allocated to client engagements"
        }
    }


@router.get("/bolt/dashboard-access")
def get_bolt_dashboard_access(
    current_user: CurrentUser = Depends(has_role(["Admin"]))
):
    """
    GET /api/v1/field-visits/bolt/dashboard-access
    Get full Bolt Business dashboard access credentials (Admin only).
    Returns login credentials for Bolt Business portal.
    """
    return {
        "message": "Bolt Business Dashboard Access",
        "company_id": settings.BOLT_COMPANY_ID,
        "login_url": "https://business.bolt.eu/login",
        "credentials": {
            "username": settings.BOLT_USERNAME,
            "password": settings.BOLT_PASSWORD,
            "note": "Keep these credentials secure. Do not share with unauthorized users."
        },
        "dashboard_sections": {
            "rides": {
                "url": settings.BOLT_RIDES_URL,
                "description": "View and download all company rides",
                "features": ["Filter by date", "Filter by staff", "Export to CSV/Excel"]
            },
            "staff": {
                "url": settings.BOLT_STAFF_URL,
                "description": "Manage staff profiles and access",
                "features": ["Add/remove staff", "Set spending limits", "Track usage"]
            },
            "administrators": {
                "url": settings.BOLT_ADMIN_URL,
                "description": "Manage admin users and permissions",
                "features": ["Add admins", "Set permissions", "View admin activity"]
            }
        },
        "monthly_workflow": [
            "1. Login to Bolt Business dashboard",
            "2. Navigate to Rides > Orders",
            "3. Set date filter for the month",
            "4. Export ride data (CSV/Excel)",
            "5. Import into IFS Celeritas using /bolt/bulk-import",
            "6. Verify all rides matched to engagement codes",
            "7. Generate monthly report for partner review"
        ],
        "security_note": "This endpoint is restricted to Admin users only. Credentials are stored securely in system configuration."
    }
