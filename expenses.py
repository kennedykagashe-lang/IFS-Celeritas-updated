# expenses.py - Per Diem & Transport Allowance Management Module
"""
Staff Expense Management System
- Per Diem Allowances
- Transport Allowances
- Direct charging to engagement codes
- Engagement margin tracking integration
"""

from datetime import datetime, date, timedelta
from typing import List, Optional
from fastapi import APIRouter, Depends, HTTPException, status, Query
from sqlalchemy.orm import Session
from sqlalchemy import func, and_, or_
from decimal import Decimal

from database import get_db
from models import (
    ExpenseRequest, ExpenseType, ExpenseApproval, EngagementExpense,
    Engagement, User
)
from security import has_role
from config import settings

router = APIRouter()

# =============================================================================
# EXPENSE RATE CONFIGURATION (Can be moved to database/admin settings)
# =============================================================================

DEFAULT_EXPENSE_RATES = {
    "PER_DIEM": {
        "LOCAL": {"breakfast": 50.00, "lunch": 80.00, "dinner": 100.00, "full_day": 200.00},
        "DOMESTIC_TRAVEL": {"breakfast": 75.00, "lunch": 120.00, "dinner": 150.00, "full_day": 350.00},
        "INTERNATIONAL": {"breakfast": 100.00, "lunch": 180.00, "dinner": 250.00, "full_day": 500.00}
    },
    "TRANSPORT": {
        "MILEAGE_RATE": 0.65,  # Per km
        "TAXI_MAX_DAILY": 200.00,
        "RIDESHARE_MAX_DAILY": 180.00,
        "PUBLIC_TRANSPORT_MAX_DAILY": 50.00,
        "PARKING_MAX_DAILY": 80.00,
        "FUEL_REIMBURSEMENT_RATE": 0.55  # Per km for company vehicle
    }
}


# =============================================================================
# 1. EXPENSE TYPE MANAGEMENT (Admin)
# =============================================================================

@router.post("/types", status_code=status.HTTP_201_CREATED)
def create_expense_type(
    type_code: str,
    type_name: str,
    category: str,
    description: str,
    default_rate: float,
    requires_receipt: bool = True,
    max_daily_limit: Optional[float] = None,
    is_billable_to_client: bool = False,
    db: Session = Depends(get_db),
    current_user: User = Depends(has_role(["Admin", "Partner"]))
):
    """Create a new expense type (per diem category, transport type, etc.)."""
    
    # Check for duplicate code
    existing = db.query(ExpenseType).filter(ExpenseType.type_code == type_code).first()
    if existing:
        raise HTTPException(status_code=400, detail="Expense type code already exists")
    
    expense_type = ExpenseType(
        type_code=type_code,
        type_name=type_name,
        category=category,  # PER_DIEM, TRANSPORT, OTHER
        description=description,
        default_rate=default_rate,
        requires_receipt=requires_receipt,
        max_daily_limit=max_daily_limit,
        is_billable_to_client=is_billable_to_client,
        is_active=True,
        created_by_user_id=current_user.id
    )
    
    db.add(expense_type)
    db.commit()
    db.refresh(expense_type)
    
    return {
        "message": "Expense type created successfully",
        "expense_type_id": expense_type.id,
        "type_code": type_code
    }


@router.get("/types")
def list_expense_types(
    category: Optional[str] = None,
    active_only: bool = True,
    db: Session = Depends(get_db),
    current_user: User = Depends(has_role(["Admin", "Partner", "Manager", "Senior Associate", "Associate", "Support Staff"]))
):
    """List all available expense types."""
    query = db.query(ExpenseType)
    
    if category:
        query = query.filter(ExpenseType.category == category)
    
    if active_only:
        query = query.filter(ExpenseType.is_active == True)
    
    expense_types = query.all()
    
    return [
        {
            "id": et.id,
            "type_code": et.type_code,
            "type_name": et.type_name,
            "category": et.category,
            "description": et.description,
            "default_rate": et.default_rate,
            "requires_receipt": et.requires_receipt,
            "max_daily_limit": et.max_daily_limit,
            "is_billable_to_client": et.is_billable_to_client
        }
        for et in expense_types
    ]


# =============================================================================
# 2. EXPENSE REQUEST SUBMISSION
# =============================================================================

@router.post("/requests", status_code=status.HTTP_201_CREATED)
def submit_expense_request(
    engagement_id: str,
    expense_type_id: int,
    expense_date: date,
    amount: float,
    description: str,
    quantity: float = 1.0,
    distance_km: Optional[float] = None,
    origin_location: Optional[str] = None,
    destination_location: Optional[str] = None,
    receipt_reference: Optional[str] = None,
    notes: Optional[str] = None,
    db: Session = Depends(get_db),
    current_user: User = Depends(has_role(["Admin", "Partner", "Manager", "Senior Associate", "Associate", "Support Staff"]))
):
    """
    Submit an expense request (per diem or transport allowance).
    The expense is directly linked to an engagement code for margin tracking.
    """
    
    # Validate engagement exists
    engagement = db.query(Engagement).filter(Engagement.id == engagement_id).first()
    if not engagement:
        raise HTTPException(status_code=404, detail="Engagement not found")
    
    # Validate expense type
    expense_type = db.query(ExpenseType).filter(ExpenseType.id == expense_type_id).first()
    if not expense_type:
        raise HTTPException(status_code=404, detail="Expense type not found")
    
    if not expense_type.is_active:
        raise HTTPException(status_code=400, detail="This expense type is no longer active")
    
    # Validate amount against limits
    if expense_type.max_daily_limit and amount > expense_type.max_daily_limit:
        raise HTTPException(
            status_code=400,
            detail=f"Amount exceeds daily limit of {expense_type.max_daily_limit}"
        )
    
    # Check for duplicate submission on same day for same expense type
    existing = db.query(ExpenseRequest).filter(
        ExpenseRequest.user_id == current_user.id,
        ExpenseRequest.expense_type_id == expense_type_id,
        ExpenseRequest.expense_date == expense_date,
        ExpenseRequest.engagement_id == engagement_id,
        ExpenseRequest.status != "Rejected"
    ).first()
    
    if existing:
        raise HTTPException(
            status_code=400,
            detail="An expense request for this type already exists for this date and engagement"
        )
    
    # Calculate total amount
    total_amount = amount * quantity
    
    # For mileage-based transport, calculate from distance
    if distance_km and expense_type.category == "TRANSPORT":
        mileage_rate = DEFAULT_EXPENSE_RATES["TRANSPORT"]["MILEAGE_RATE"]
        total_amount = distance_km * mileage_rate
    
    # Generate request reference
    request_ref = f"EXP-{datetime.now().strftime('%Y%m%d')}-{current_user.id}-{db.query(ExpenseRequest).count() + 1:04d}"
    
    expense_request = ExpenseRequest(
        request_reference=request_ref,
        user_id=current_user.id,
        engagement_id=engagement_id,
        expense_type_id=expense_type_id,
        expense_date=expense_date,
        amount=amount,
        quantity=quantity,
        total_amount=total_amount,
        distance_km=distance_km,
        origin_location=origin_location,
        destination_location=destination_location,
        description=description,
        receipt_reference=receipt_reference,
        notes=notes,
        status="Pending",
        submitted_date=datetime.now()
    )
    
    db.add(expense_request)
    db.commit()
    db.refresh(expense_request)
    
    return {
        "message": "Expense request submitted successfully",
        "request_id": expense_request.id,
        "request_reference": request_ref,
        "total_amount": total_amount,
        "status": "Pending",
        "engagement_id": engagement_id
    }


@router.post("/requests/bulk", status_code=status.HTTP_201_CREATED)
def submit_bulk_expense_requests(
    expenses: List[dict],
    db: Session = Depends(get_db),
    current_user: User = Depends(has_role(["Admin", "Partner", "Manager", "Senior Associate", "Associate", "Support Staff"]))
):
    """
    Submit multiple expense requests at once (e.g., week's worth of per diem).
    Each expense in the list should contain: engagement_id, expense_type_id, expense_date, amount, description
    """
    created_requests = []
    errors = []
    
    for idx, expense in enumerate(expenses):
        try:
            # Validate required fields
            required_fields = ["engagement_id", "expense_type_id", "expense_date", "amount", "description"]
            for field in required_fields:
                if field not in expense:
                    raise ValueError(f"Missing required field: {field}")
            
            # Validate engagement
            engagement = db.query(Engagement).filter(Engagement.id == expense["engagement_id"]).first()
            if not engagement:
                raise ValueError(f"Engagement {expense['engagement_id']} not found")
            
            # Validate expense type
            expense_type = db.query(ExpenseType).filter(ExpenseType.id == expense["expense_type_id"]).first()
            if not expense_type or not expense_type.is_active:
                raise ValueError(f"Invalid or inactive expense type")
            
            # Parse date
            expense_date = expense["expense_date"]
            if isinstance(expense_date, str):
                expense_date = datetime.strptime(expense_date, "%Y-%m-%d").date()
            
            # Generate request reference
            request_ref = f"EXP-{datetime.now().strftime('%Y%m%d')}-{current_user.id}-{db.query(ExpenseRequest).count() + len(created_requests) + 1:04d}"
            
            total_amount = expense["amount"] * expense.get("quantity", 1.0)
            
            expense_request = ExpenseRequest(
                request_reference=request_ref,
                user_id=current_user.id,
                engagement_id=expense["engagement_id"],
                expense_type_id=expense["expense_type_id"],
                expense_date=expense_date,
                amount=expense["amount"],
                quantity=expense.get("quantity", 1.0),
                total_amount=total_amount,
                distance_km=expense.get("distance_km"),
                origin_location=expense.get("origin_location"),
                destination_location=expense.get("destination_location"),
                description=expense["description"],
                receipt_reference=expense.get("receipt_reference"),
                notes=expense.get("notes"),
                status="Pending",
                submitted_date=datetime.now()
            )
            
            db.add(expense_request)
            created_requests.append({
                "request_reference": request_ref,
                "expense_date": str(expense_date),
                "total_amount": total_amount
            })
            
        except Exception as e:
            errors.append({"index": idx, "error": str(e)})
    
    if created_requests:
        db.commit()
    
    return {
        "message": f"Processed {len(expenses)} expense requests",
        "created": len(created_requests),
        "failed": len(errors),
        "created_requests": created_requests,
        "errors": errors
    }


@router.get("/requests/my")
def get_my_expense_requests(
    status_filter: Optional[str] = None,
    from_date: Optional[date] = None,
    to_date: Optional[date] = None,
    engagement_id: Optional[str] = None,
    db: Session = Depends(get_db),
    current_user: User = Depends(has_role(["Admin", "Partner", "Manager", "Senior Associate", "Associate", "Support Staff"]))
):
    """Get current user's expense requests."""
    query = db.query(ExpenseRequest).filter(ExpenseRequest.user_id == current_user.id)
    
    if status_filter:
        query = query.filter(ExpenseRequest.status == status_filter)
    
    if from_date:
        query = query.filter(ExpenseRequest.expense_date >= from_date)
    
    if to_date:
        query = query.filter(ExpenseRequest.expense_date <= to_date)
    
    if engagement_id:
        query = query.filter(ExpenseRequest.engagement_id == engagement_id)
    
    requests = query.order_by(ExpenseRequest.expense_date.desc()).all()
    
    return [
        {
            "id": r.id,
            "request_reference": r.request_reference,
            "engagement_id": r.engagement_id,
            "expense_type_id": r.expense_type_id,
            "expense_date": r.expense_date,
            "amount": r.amount,
            "quantity": r.quantity,
            "total_amount": r.total_amount,
            "description": r.description,
            "status": r.status,
            "submitted_date": r.submitted_date,
            "approved_date": r.approved_date,
            "rejection_reason": r.rejection_reason
        }
        for r in requests
    ]


@router.get("/requests/{request_id}")
def get_expense_request(
    request_id: int,
    db: Session = Depends(get_db),
    current_user: User = Depends(has_role(["Admin", "Partner", "Manager", "Senior Associate", "Associate", "Support Staff"]))
):
    """Get details of a specific expense request."""
    expense_request = db.query(ExpenseRequest).filter(ExpenseRequest.id == request_id).first()
    
    if not expense_request:
        raise HTTPException(status_code=404, detail="Expense request not found")
    
    # Users can only view their own requests unless they're Manager/Partner/Admin
    if expense_request.user_id != current_user.id and current_user.role not in ["Admin", "Partner", "Manager"]:
        raise HTTPException(status_code=403, detail="Access denied")
    
    expense_type = db.query(ExpenseType).filter(ExpenseType.id == expense_request.expense_type_id).first()
    
    return {
        "id": expense_request.id,
        "request_reference": expense_request.request_reference,
        "user_id": expense_request.user_id,
        "engagement_id": expense_request.engagement_id,
        "expense_type": {
            "id": expense_type.id,
            "type_code": expense_type.type_code,
            "type_name": expense_type.type_name,
            "category": expense_type.category
        },
        "expense_date": expense_request.expense_date,
        "amount": expense_request.amount,
        "quantity": expense_request.quantity,
        "total_amount": expense_request.total_amount,
        "distance_km": expense_request.distance_km,
        "origin_location": expense_request.origin_location,
        "destination_location": expense_request.destination_location,
        "description": expense_request.description,
        "receipt_reference": expense_request.receipt_reference,
        "notes": expense_request.notes,
        "status": expense_request.status,
        "submitted_date": expense_request.submitted_date,
        "approved_date": expense_request.approved_date,
        "approved_by_user_id": expense_request.approved_by_user_id,
        "rejection_reason": expense_request.rejection_reason,
        "charged_to_engagement": expense_request.charged_to_engagement
    }


# =============================================================================
# 3. EXPENSE APPROVAL WORKFLOW
# =============================================================================

@router.get("/requests/pending")
def get_pending_expense_requests(
    engagement_id: Optional[str] = None,
    user_id: Optional[int] = None,
    category: Optional[str] = None,
    db: Session = Depends(get_db),
    current_user: User = Depends(has_role(["Admin", "Partner", "Manager"]))
):
    """Get all pending expense requests for approval."""
    query = db.query(ExpenseRequest).filter(ExpenseRequest.status == "Pending")
    
    if engagement_id:
        query = query.filter(ExpenseRequest.engagement_id == engagement_id)
    
    if user_id:
        query = query.filter(ExpenseRequest.user_id == user_id)
    
    if category:
        # Join with ExpenseType to filter by category
        query = query.join(ExpenseType).filter(ExpenseType.category == category)
    
    requests = query.order_by(ExpenseRequest.submitted_date.asc()).all()
    
    result = []
    for r in requests:
        expense_type = db.query(ExpenseType).filter(ExpenseType.id == r.expense_type_id).first()
        user = db.query(User).filter(User.id == r.user_id).first()
        
        result.append({
            "id": r.id,
            "request_reference": r.request_reference,
            "user": {"id": user.id, "email": user.email} if user else None,
            "engagement_id": r.engagement_id,
            "expense_type": expense_type.type_name if expense_type else None,
            "category": expense_type.category if expense_type else None,
            "expense_date": r.expense_date,
            "total_amount": r.total_amount,
            "description": r.description,
            "submitted_date": r.submitted_date
        })
    
    return result


@router.post("/requests/{request_id}/approve")
def approve_expense_request(
    request_id: int,
    approval_notes: Optional[str] = None,
    db: Session = Depends(get_db),
    current_user: User = Depends(has_role(["Admin", "Partner", "Manager"]))
):
    """Approve an expense request and charge it to the engagement."""
    expense_request = db.query(ExpenseRequest).filter(ExpenseRequest.id == request_id).first()
    
    if not expense_request:
        raise HTTPException(status_code=404, detail="Expense request not found")
    
    if expense_request.status != "Pending":
        raise HTTPException(status_code=400, detail=f"Request is already {expense_request.status}")
    
    # Users cannot approve their own requests (unless Admin)
    if expense_request.user_id == current_user.id and current_user.role != "Admin":
        raise HTTPException(status_code=403, detail="You cannot approve your own expense request")
    
    # Update request status
    expense_request.status = "Approved"
    expense_request.approved_date = datetime.now()
    expense_request.approved_by_user_id = current_user.id
    expense_request.approval_notes = approval_notes
    expense_request.charged_to_engagement = True
    
    # Create engagement expense record for margin tracking
    expense_type = db.query(ExpenseType).filter(ExpenseType.id == expense_request.expense_type_id).first()
    
    engagement_expense = EngagementExpense(
        engagement_id=expense_request.engagement_id,
        expense_request_id=expense_request.id,
        expense_category=expense_type.category if expense_type else "OTHER",
        expense_type=expense_type.type_name if expense_type else "Unknown",
        amount=expense_request.total_amount,
        expense_date=expense_request.expense_date,
        description=expense_request.description,
        is_billable=expense_type.is_billable_to_client if expense_type else False,
        staff_user_id=expense_request.user_id,
        recorded_date=datetime.now(),
        recorded_by_user_id=current_user.id
    )
    
    db.add(engagement_expense)
    
    # Create approval record
    approval = ExpenseApproval(
        expense_request_id=expense_request.id,
        approver_user_id=current_user.id,
        approval_action="Approved",
        approval_date=datetime.now(),
        notes=approval_notes
    )
    
    db.add(approval)
    db.commit()
    
    return {
        "message": "Expense request approved and charged to engagement",
        "request_id": expense_request.id,
        "request_reference": expense_request.request_reference,
        "engagement_id": expense_request.engagement_id,
        "amount_charged": expense_request.total_amount
    }


@router.post("/requests/{request_id}/reject")
def reject_expense_request(
    request_id: int,
    rejection_reason: str,
    db: Session = Depends(get_db),
    current_user: User = Depends(has_role(["Admin", "Partner", "Manager"]))
):
    """Reject an expense request."""
    expense_request = db.query(ExpenseRequest).filter(ExpenseRequest.id == request_id).first()
    
    if not expense_request:
        raise HTTPException(status_code=404, detail="Expense request not found")
    
    if expense_request.status != "Pending":
        raise HTTPException(status_code=400, detail=f"Request is already {expense_request.status}")
    
    expense_request.status = "Rejected"
    expense_request.rejection_reason = rejection_reason
    expense_request.approved_date = datetime.now()
    expense_request.approved_by_user_id = current_user.id
    
    # Create approval record
    approval = ExpenseApproval(
        expense_request_id=expense_request.id,
        approver_user_id=current_user.id,
        approval_action="Rejected",
        approval_date=datetime.now(),
        notes=rejection_reason
    )
    
    db.add(approval)
    db.commit()
    
    return {
        "message": "Expense request rejected",
        "request_id": expense_request.id,
        "request_reference": expense_request.request_reference,
        "rejection_reason": rejection_reason
    }


@router.post("/requests/bulk-approve")
def bulk_approve_expense_requests(
    request_ids: List[int],
    approval_notes: Optional[str] = None,
    db: Session = Depends(get_db),
    current_user: User = Depends(has_role(["Admin", "Partner", "Manager"]))
):
    """Approve multiple expense requests at once."""
    approved = []
    errors = []
    
    for request_id in request_ids:
        try:
            expense_request = db.query(ExpenseRequest).filter(ExpenseRequest.id == request_id).first()
            
            if not expense_request:
                errors.append({"request_id": request_id, "error": "Not found"})
                continue
            
            if expense_request.status != "Pending":
                errors.append({"request_id": request_id, "error": f"Already {expense_request.status}"})
                continue
            
            if expense_request.user_id == current_user.id and current_user.role != "Admin":
                errors.append({"request_id": request_id, "error": "Cannot approve own request"})
                continue
            
            # Update request
            expense_request.status = "Approved"
            expense_request.approved_date = datetime.now()
            expense_request.approved_by_user_id = current_user.id
            expense_request.approval_notes = approval_notes
            expense_request.charged_to_engagement = True
            
            # Create engagement expense
            expense_type = db.query(ExpenseType).filter(ExpenseType.id == expense_request.expense_type_id).first()
            
            engagement_expense = EngagementExpense(
                engagement_id=expense_request.engagement_id,
                expense_request_id=expense_request.id,
                expense_category=expense_type.category if expense_type else "OTHER",
                expense_type=expense_type.type_name if expense_type else "Unknown",
                amount=expense_request.total_amount,
                expense_date=expense_request.expense_date,
                description=expense_request.description,
                is_billable=expense_type.is_billable_to_client if expense_type else False,
                staff_user_id=expense_request.user_id,
                recorded_date=datetime.now(),
                recorded_by_user_id=current_user.id
            )
            
            db.add(engagement_expense)
            
            approved.append({
                "request_id": request_id,
                "request_reference": expense_request.request_reference,
                "amount": expense_request.total_amount
            })
            
        except Exception as e:
            errors.append({"request_id": request_id, "error": str(e)})
    
    db.commit()
    
    return {
        "message": f"Bulk approval completed",
        "approved_count": len(approved),
        "error_count": len(errors),
        "approved": approved,
        "errors": errors
    }


# =============================================================================
# 4. ENGAGEMENT EXPENSE TRACKING & MARGIN ANALYSIS
# =============================================================================

@router.get("/engagement/{engagement_id}/expenses")
def get_engagement_expenses(
    engagement_id: str,
    from_date: Optional[date] = None,
    to_date: Optional[date] = None,
    category: Optional[str] = None,
    db: Session = Depends(get_db),
    current_user: User = Depends(has_role(["Admin", "Partner", "Manager"]))
):
    """Get all expenses charged to an engagement."""
    query = db.query(EngagementExpense).filter(EngagementExpense.engagement_id == engagement_id)
    
    if from_date:
        query = query.filter(EngagementExpense.expense_date >= from_date)
    
    if to_date:
        query = query.filter(EngagementExpense.expense_date <= to_date)
    
    if category:
        query = query.filter(EngagementExpense.expense_category == category)
    
    expenses = query.order_by(EngagementExpense.expense_date.desc()).all()
    
    # Calculate totals
    total_expenses = sum(e.amount for e in expenses)
    billable_expenses = sum(e.amount for e in expenses if e.is_billable)
    non_billable_expenses = total_expenses - billable_expenses
    
    per_diem_total = sum(e.amount for e in expenses if e.expense_category == "PER_DIEM")
    transport_total = sum(e.amount for e in expenses if e.expense_category == "TRANSPORT")
    other_total = sum(e.amount for e in expenses if e.expense_category not in ["PER_DIEM", "TRANSPORT"])
    
    return {
        "engagement_id": engagement_id,
        "summary": {
            "total_expenses": total_expenses,
            "billable_expenses": billable_expenses,
            "non_billable_expenses": non_billable_expenses,
            "per_diem_total": per_diem_total,
            "transport_total": transport_total,
            "other_expenses": other_total,
            "expense_count": len(expenses)
        },
        "expenses": [
            {
                "id": e.id,
                "expense_category": e.expense_category,
                "expense_type": e.expense_type,
                "amount": e.amount,
                "expense_date": e.expense_date,
                "description": e.description,
                "is_billable": e.is_billable,
                "staff_user_id": e.staff_user_id
            }
            for e in expenses
        ]
    }


@router.get("/engagement/{engagement_id}/margin-analysis")
def get_engagement_margin_analysis(
    engagement_id: str,
    db: Session = Depends(get_db),
    current_user: User = Depends(has_role(["Admin", "Partner", "Manager"]))
):
    """
    Analyze engagement margin including all expenses.
    Determines if engagement budget/margin targets have been achieved.
    """
    engagement = db.query(Engagement).filter(Engagement.id == engagement_id).first()
    
    if not engagement:
        raise HTTPException(status_code=404, detail="Engagement not found")
    
    # Get all engagement expenses
    expenses = db.query(EngagementExpense).filter(
        EngagementExpense.engagement_id == engagement_id
    ).all()
    
    total_expenses = sum(e.amount for e in expenses)
    billable_expenses = sum(e.amount for e in expenses if e.is_billable)
    
    # Category breakdown
    expense_by_category = {}
    for e in expenses:
        if e.expense_category not in expense_by_category:
            expense_by_category[e.expense_category] = 0.0
        expense_by_category[e.expense_category] += e.amount
    
    # Get engagement budget (if exists)
    engagement_budget = getattr(engagement, 'budget', None) or 0.0
    engagement_fee = getattr(engagement, 'agreed_fee', None) or getattr(engagement, 'fee', None) or 0.0
    
    # Calculate margin
    if engagement_fee > 0:
        gross_margin = engagement_fee - total_expenses
        margin_percentage = (gross_margin / engagement_fee) * 100
        budget_utilization = (total_expenses / engagement_budget * 100) if engagement_budget > 0 else 0
    else:
        gross_margin = 0
        margin_percentage = 0
        budget_utilization = 0
    
    # Determine margin status
    if margin_percentage >= 30:
        margin_status = "Excellent"
    elif margin_percentage >= 20:
        margin_status = "Good"
    elif margin_percentage >= 10:
        margin_status = "Acceptable"
    elif margin_percentage >= 0:
        margin_status = "Low"
    else:
        margin_status = "Negative"
    
    # Staff expense breakdown
    staff_expenses = {}
    for e in expenses:
        if e.staff_user_id not in staff_expenses:
            staff_expenses[e.staff_user_id] = {"per_diem": 0.0, "transport": 0.0, "other": 0.0, "total": 0.0}
        
        if e.expense_category == "PER_DIEM":
            staff_expenses[e.staff_user_id]["per_diem"] += e.amount
        elif e.expense_category == "TRANSPORT":
            staff_expenses[e.staff_user_id]["transport"] += e.amount
        else:
            staff_expenses[e.staff_user_id]["other"] += e.amount
        
        staff_expenses[e.staff_user_id]["total"] += e.amount
    
    return {
        "engagement_id": engagement_id,
        "financial_summary": {
            "engagement_fee": engagement_fee,
            "engagement_budget": engagement_budget,
            "total_expenses": total_expenses,
            "billable_expenses": billable_expenses,
            "non_billable_expenses": total_expenses - billable_expenses,
            "gross_margin": gross_margin,
            "margin_percentage": round(margin_percentage, 2),
            "budget_utilization_percentage": round(budget_utilization, 2),
            "margin_status": margin_status
        },
        "expense_breakdown": expense_by_category,
        "staff_expense_summary": staff_expenses,
        "target_achieved": margin_percentage >= 20,  # Assuming 20% is target margin
        "recommendations": _generate_margin_recommendations(margin_percentage, expense_by_category, engagement_budget, total_expenses)
    }


def _generate_margin_recommendations(margin_pct, expense_breakdown, budget, total_expenses):
    """Generate recommendations based on margin analysis."""
    recommendations = []
    
    if margin_pct < 20:
        recommendations.append("Margin below target 20%. Review expense claims for this engagement.")
    
    if margin_pct < 0:
        recommendations.append("ALERT: Engagement is currently unprofitable. Immediate review required.")
    
    per_diem = expense_breakdown.get("PER_DIEM", 0)
    transport = expense_breakdown.get("TRANSPORT", 0)
    
    if budget > 0:
        if per_diem > budget * 0.15:
            recommendations.append(f"Per diem expenses ({per_diem:.2f}) exceed 15% of budget. Consider cost optimization.")
        
        if transport > budget * 0.10:
            recommendations.append(f"Transport expenses ({transport:.2f}) exceed 10% of budget. Review travel requirements.")
    
    if not recommendations:
        recommendations.append("Engagement expenses are within acceptable limits.")
    
    return recommendations


# =============================================================================
# 5. EXPENSE REPORTS & ANALYTICS
# =============================================================================

@router.get("/reports/summary")
def get_expense_summary_report(
    from_date: date,
    to_date: date,
    group_by: str = "category",  # category, user, engagement
    db: Session = Depends(get_db),
    current_user: User = Depends(has_role(["Admin", "Partner", "Manager"]))
):
    """Get expense summary report for a date range."""
    expenses = db.query(EngagementExpense).filter(
        EngagementExpense.expense_date >= from_date,
        EngagementExpense.expense_date <= to_date
    ).all()
    
    total = sum(e.amount for e in expenses)
    
    if group_by == "category":
        grouped = {}
        for e in expenses:
            if e.expense_category not in grouped:
                grouped[e.expense_category] = {"count": 0, "total": 0.0}
            grouped[e.expense_category]["count"] += 1
            grouped[e.expense_category]["total"] += e.amount
        
        return {
            "report_period": {"from": str(from_date), "to": str(to_date)},
            "total_expenses": total,
            "grouped_by": "category",
            "breakdown": grouped
        }
    
    elif group_by == "user":
        grouped = {}
        for e in expenses:
            user_id = e.staff_user_id or 0
            if user_id not in grouped:
                user = db.query(User).filter(User.id == user_id).first()
                grouped[user_id] = {
                    "user_email": user.email if user else "Unknown",
                    "count": 0,
                    "total": 0.0
                }
            grouped[user_id]["count"] += 1
            grouped[user_id]["total"] += e.amount
        
        return {
            "report_period": {"from": str(from_date), "to": str(to_date)},
            "total_expenses": total,
            "grouped_by": "user",
            "breakdown": grouped
        }
    
    elif group_by == "engagement":
        grouped = {}
        for e in expenses:
            if e.engagement_id not in grouped:
                grouped[e.engagement_id] = {"count": 0, "total": 0.0, "billable": 0.0, "non_billable": 0.0}
            grouped[e.engagement_id]["count"] += 1
            grouped[e.engagement_id]["total"] += e.amount
            if e.is_billable:
                grouped[e.engagement_id]["billable"] += e.amount
            else:
                grouped[e.engagement_id]["non_billable"] += e.amount
        
        return {
            "report_period": {"from": str(from_date), "to": str(to_date)},
            "total_expenses": total,
            "grouped_by": "engagement",
            "breakdown": grouped
        }
    
    else:
        raise HTTPException(status_code=400, detail="Invalid group_by value. Use: category, user, or engagement")


@router.get("/reports/staff/{user_id}")
def get_staff_expense_report(
    user_id: int,
    from_date: Optional[date] = None,
    to_date: Optional[date] = None,
    db: Session = Depends(get_db),
    current_user: User = Depends(has_role(["Admin", "Partner", "Manager"]))
):
    """Get detailed expense report for a specific staff member."""
    query = db.query(ExpenseRequest).filter(ExpenseRequest.user_id == user_id)
    
    if from_date:
        query = query.filter(ExpenseRequest.expense_date >= from_date)
    
    if to_date:
        query = query.filter(ExpenseRequest.expense_date <= to_date)
    
    requests = query.all()
    
    user = db.query(User).filter(User.id == user_id).first()
    
    # Summary calculations
    total_submitted = sum(r.total_amount for r in requests)
    total_approved = sum(r.total_amount for r in requests if r.status == "Approved")
    total_pending = sum(r.total_amount for r in requests if r.status == "Pending")
    total_rejected = sum(r.total_amount for r in requests if r.status == "Rejected")
    
    # By engagement
    by_engagement = {}
    for r in requests:
        if r.status == "Approved":
            if r.engagement_id not in by_engagement:
                by_engagement[r.engagement_id] = 0.0
            by_engagement[r.engagement_id] += r.total_amount
    
    return {
        "user": {"id": user_id, "email": user.email if user else "Unknown"},
        "report_period": {
            "from": str(from_date) if from_date else "All time",
            "to": str(to_date) if to_date else "Present"
        },
        "summary": {
            "total_requests": len(requests),
            "total_submitted": total_submitted,
            "total_approved": total_approved,
            "total_pending": total_pending,
            "total_rejected": total_rejected,
            "approval_rate": round((sum(1 for r in requests if r.status == "Approved") / len(requests) * 100), 2) if requests else 0
        },
        "by_engagement": by_engagement,
        "requests": [
            {
                "id": r.id,
                "reference": r.request_reference,
                "engagement_id": r.engagement_id,
                "expense_date": r.expense_date,
                "amount": r.total_amount,
                "status": r.status
            }
            for r in requests
        ]
    }


@router.get("/reports/monthly-trend")
def get_monthly_expense_trend(
    year: int,
    db: Session = Depends(get_db),
    current_user: User = Depends(has_role(["Admin", "Partner", "Manager"]))
):
    """Get monthly expense trend for a given year."""
    expenses = db.query(EngagementExpense).filter(
        func.extract('year', EngagementExpense.expense_date) == year
    ).all()
    
    monthly_data = {i: {"per_diem": 0.0, "transport": 0.0, "other": 0.0, "total": 0.0} for i in range(1, 13)}
    
    for e in expenses:
        month = e.expense_date.month
        if e.expense_category == "PER_DIEM":
            monthly_data[month]["per_diem"] += e.amount
        elif e.expense_category == "TRANSPORT":
            monthly_data[month]["transport"] += e.amount
        else:
            monthly_data[month]["other"] += e.amount
        monthly_data[month]["total"] += e.amount
    
    return {
        "year": year,
        "monthly_breakdown": monthly_data,
        "annual_total": sum(m["total"] for m in monthly_data.values()),
        "annual_per_diem": sum(m["per_diem"] for m in monthly_data.values()),
        "annual_transport": sum(m["transport"] for m in monthly_data.values())
    }


# =============================================================================
# 6. EXPENSE RATES MANAGEMENT
# =============================================================================

@router.get("/rates")
def get_expense_rates(
    db: Session = Depends(get_db),
    current_user: User = Depends(has_role(["Admin", "Partner", "Manager", "Senior Associate", "Associate", "Support Staff"]))
):
    """Get current expense rate configuration."""
    return {
        "message": "Current expense rate configuration",
        "rates": DEFAULT_EXPENSE_RATES,
        "note": "These are default rates. Custom rates can be set per expense type."
    }


@router.put("/types/{type_id}/rate")
def update_expense_type_rate(
    type_id: int,
    new_rate: float,
    new_max_daily_limit: Optional[float] = None,
    effective_date: Optional[date] = None,
    db: Session = Depends(get_db),
    current_user: User = Depends(has_role(["Admin", "Partner"]))
):
    """Update the rate for an expense type."""
    expense_type = db.query(ExpenseType).filter(ExpenseType.id == type_id).first()
    
    if not expense_type:
        raise HTTPException(status_code=404, detail="Expense type not found")
    
    old_rate = expense_type.default_rate
    expense_type.default_rate = new_rate
    
    if new_max_daily_limit is not None:
        expense_type.max_daily_limit = new_max_daily_limit
    
    expense_type.last_updated_date = datetime.now()
    expense_type.last_updated_by_user_id = current_user.id
    
    db.commit()
    
    return {
        "message": "Expense type rate updated",
        "type_code": expense_type.type_code,
        "old_rate": old_rate,
        "new_rate": new_rate,
        "effective_date": str(effective_date) if effective_date else "Immediate"
    }


# =============================================================================
# 7. ENGAGEMENT DIRECT COSTS (All Other Client Work Costs)
# =============================================================================

# Cost categories for engagement work
ENGAGEMENT_COST_CATEGORIES = {
    "SUBCONTRACTOR": "External subcontractor/specialist fees",
    "SOFTWARE_LICENSE": "Software licenses purchased for engagement",
    "PROFESSIONAL_FEES": "Expert/professional consultation fees",
    "PRINTING_STATIONERY": "Printing, binding, stationery costs",
    "COURIER_POSTAGE": "Courier and postage charges",
    "FILING_FEES": "Regulatory/statutory filing fees",
    "SUBSCRIPTION_DATA": "Data subscriptions and research materials",
    "EQUIPMENT_RENTAL": "Equipment rental for engagement",
    "VENUE_FACILITIES": "Meeting room/venue hire",
    "COMMUNICATION": "Client communication costs (calls, conferencing)",
    "INSURANCE": "Engagement-specific insurance",
    "LEGAL_FEES": "Legal fees related to engagement",
    "TRAINING": "Client-specific training costs",
    "OTHER_DIRECT": "Other direct engagement costs"
}


@router.post("/engagement-costs", status_code=status.HTTP_201_CREATED)
def add_engagement_direct_cost(
    engagement_id: str,
    cost_category: str,
    description: str,
    amount: float,
    cost_date: date,
    vendor_supplier: Optional[str] = None,
    invoice_reference: Optional[str] = None,
    is_billable_to_client: bool = False,
    notes: Optional[str] = None,
    db: Session = Depends(get_db),
    current_user: User = Depends(has_role(["Admin", "Partner", "Manager", "Senior Associate"]))
):
    """
    Add a direct cost to an engagement.
    These are costs beyond per diem and transport - subcontractors, software, fees, etc.
    All costs are tracked against the engagement code for margin analysis.
    """
    # Validate engagement
    engagement = db.query(Engagement).filter(Engagement.id == engagement_id).first()
    if not engagement:
        raise HTTPException(status_code=404, detail="Engagement not found")
    
    # Validate cost category
    if cost_category not in ENGAGEMENT_COST_CATEGORIES:
        raise HTTPException(
            status_code=400,
            detail=f"Invalid cost category. Valid categories: {list(ENGAGEMENT_COST_CATEGORIES.keys())}"
        )
    
    if amount <= 0:
        raise HTTPException(status_code=400, detail="Amount must be greater than zero")
    
    # Create engagement expense record
    engagement_expense = EngagementExpense(
        engagement_id=engagement_id,
        expense_request_id=None,  # Direct cost, not from expense request
        expense_category=cost_category,
        expense_type=ENGAGEMENT_COST_CATEGORIES[cost_category],
        amount=amount,
        expense_date=cost_date,
        description=description,
        is_billable=is_billable_to_client,
        vendor_supplier=vendor_supplier,
        invoice_reference=invoice_reference,
        notes=notes,
        staff_user_id=current_user.id,
        recorded_date=datetime.now(),
        recorded_by_user_id=current_user.id
    )
    
    db.add(engagement_expense)
    db.commit()
    db.refresh(engagement_expense)
    
    return {
        "message": "Direct cost added to engagement",
        "cost_id": engagement_expense.id,
        "engagement_id": engagement_id,
        "category": cost_category,
        "amount": amount,
        "is_billable": is_billable_to_client
    }


@router.post("/engagement-costs/bulk", status_code=status.HTTP_201_CREATED)
def add_bulk_engagement_costs(
    engagement_id: str,
    costs: List[dict],
    db: Session = Depends(get_db),
    current_user: User = Depends(has_role(["Admin", "Partner", "Manager"]))
):
    """
    Add multiple direct costs to an engagement at once.
    Each cost should have: cost_category, description, amount, cost_date
    """
    # Validate engagement
    engagement = db.query(Engagement).filter(Engagement.id == engagement_id).first()
    if not engagement:
        raise HTTPException(status_code=404, detail="Engagement not found")
    
    created = []
    errors = []
    
    for idx, cost in enumerate(costs):
        try:
            # Validate required fields
            if "cost_category" not in cost or "amount" not in cost or "description" not in cost:
                raise ValueError("Missing required fields: cost_category, amount, description")
            
            if cost["cost_category"] not in ENGAGEMENT_COST_CATEGORIES:
                raise ValueError(f"Invalid cost category: {cost['cost_category']}")
            
            cost_date = cost.get("cost_date", date.today())
            if isinstance(cost_date, str):
                cost_date = datetime.strptime(cost_date, "%Y-%m-%d").date()
            
            expense = EngagementExpense(
                engagement_id=engagement_id,
                expense_category=cost["cost_category"],
                expense_type=ENGAGEMENT_COST_CATEGORIES[cost["cost_category"]],
                amount=cost["amount"],
                expense_date=cost_date,
                description=cost["description"],
                is_billable=cost.get("is_billable", False),
                vendor_supplier=cost.get("vendor_supplier"),
                invoice_reference=cost.get("invoice_reference"),
                notes=cost.get("notes"),
                staff_user_id=current_user.id,
                recorded_date=datetime.now(),
                recorded_by_user_id=current_user.id
            )
            
            db.add(expense)
            created.append({
                "category": cost["cost_category"],
                "amount": cost["amount"],
                "description": cost["description"]
            })
            
        except Exception as e:
            errors.append({"index": idx, "error": str(e)})
    
    if created:
        db.commit()
    
    return {
        "message": f"Processed {len(costs)} cost entries",
        "engagement_id": engagement_id,
        "created": len(created),
        "failed": len(errors),
        "created_costs": created,
        "errors": errors
    }


@router.get("/engagement-costs/categories")
def get_engagement_cost_categories(
    current_user: User = Depends(has_role(["Admin", "Partner", "Manager", "Senior Associate", "Associate", "Support Staff"]))
):
    """Get list of valid engagement cost categories."""
    return {
        "categories": [
            {"code": code, "description": desc}
            for code, desc in ENGAGEMENT_COST_CATEGORIES.items()
        ]
    }


@router.get("/engagement/{engagement_id}/all-costs")
def get_all_engagement_costs(
    engagement_id: str,
    include_labor: bool = True,
    db: Session = Depends(get_db),
    current_user: User = Depends(has_role(["Admin", "Partner", "Manager"]))
):
    """
    Get ALL costs associated with an engagement including:
    - Per diem allowances
    - Transport allowances
    - Direct costs (subcontractors, software, fees, etc.)
    - Labor costs (from time entries) - optional
    """
    from models import TimeEntry
    
    engagement = db.query(Engagement).filter(Engagement.id == engagement_id).first()
    if not engagement:
        raise HTTPException(status_code=404, detail="Engagement not found")
    
    # Get all expense/cost records
    expenses = db.query(EngagementExpense).filter(
        EngagementExpense.engagement_id == engagement_id
    ).all()
    
    # Categorize costs
    per_diem_costs = [e for e in expenses if e.expense_category == "PER_DIEM"]
    transport_costs = [e for e in expenses if e.expense_category == "TRANSPORT"]
    direct_costs = [e for e in expenses if e.expense_category not in ["PER_DIEM", "TRANSPORT"]]
    
    # Calculate totals
    per_diem_total = sum(e.amount for e in per_diem_costs)
    transport_total = sum(e.amount for e in transport_costs)
    direct_cost_total = sum(e.amount for e in direct_costs)
    
    # Direct cost breakdown by category
    direct_cost_breakdown = {}
    for e in direct_costs:
        if e.expense_category not in direct_cost_breakdown:
            direct_cost_breakdown[e.expense_category] = {"count": 0, "total": 0.0, "billable": 0.0}
        direct_cost_breakdown[e.expense_category]["count"] += 1
        direct_cost_breakdown[e.expense_category]["total"] += e.amount
        if e.is_billable:
            direct_cost_breakdown[e.expense_category]["billable"] += e.amount
    
    # Labor costs from time entries
    labor_costs = 0.0
    labor_hours = 0.0
    labor_breakdown = {}
    
    if include_labor:
        time_entries = db.query(TimeEntry).filter(
            TimeEntry.engagement_id == engagement_id
        ).all()
        
        for te in time_entries:
            hours = getattr(te, 'hours', 0) or 0
            rate = getattr(te, 'billing_rate', 0) or getattr(te, 'hourly_rate', 0) or 150  # Default rate
            cost = hours * rate
            labor_costs += cost
            labor_hours += hours
            
            user_id = te.user_id
            if user_id not in labor_breakdown:
                user = db.query(User).filter(User.id == user_id).first()
                labor_breakdown[user_id] = {
                    "user_email": user.email if user else "Unknown",
                    "hours": 0,
                    "cost": 0.0
                }
            labor_breakdown[user_id]["hours"] += hours
            labor_breakdown[user_id]["cost"] += cost
    
    # Total engagement cost
    total_engagement_cost = per_diem_total + transport_total + direct_cost_total + labor_costs
    
    # Billable vs non-billable
    total_billable = sum(e.amount for e in expenses if e.is_billable)
    total_non_billable = (per_diem_total + transport_total + direct_cost_total) - total_billable
    
    return {
        "engagement_id": engagement_id,
        "cost_summary": {
            "total_engagement_cost": round(total_engagement_cost, 2),
            "per_diem_costs": round(per_diem_total, 2),
            "transport_costs": round(transport_total, 2),
            "direct_costs": round(direct_cost_total, 2),
            "labor_costs": round(labor_costs, 2),
            "labor_hours": round(labor_hours, 2),
            "billable_costs": round(total_billable, 2),
            "non_billable_costs": round(total_non_billable, 2)
        },
        "per_diem_details": [
            {"date": e.expense_date, "amount": e.amount, "description": e.description}
            for e in per_diem_costs
        ],
        "transport_details": [
            {"date": e.expense_date, "amount": e.amount, "description": e.description}
            for e in transport_costs
        ],
        "direct_cost_breakdown": direct_cost_breakdown,
        "direct_cost_details": [
            {
                "id": e.id,
                "category": e.expense_category,
                "type": e.expense_type,
                "amount": e.amount,
                "date": e.expense_date,
                "description": e.description,
                "vendor": e.vendor_supplier,
                "invoice_ref": e.invoice_reference,
                "is_billable": e.is_billable
            }
            for e in direct_costs
        ],
        "labor_breakdown": labor_breakdown if include_labor else None
    }


@router.get("/engagement/{engagement_id}/cost-completion-summary")
def get_engagement_completion_cost_summary(
    engagement_id: str,
    db: Session = Depends(get_db),
    current_user: User = Depends(has_role(["Admin", "Partner", "Manager"]))
):
    """
    Get a comprehensive cost summary for engagement completion.
    Pulls ALL associated costs for final engagement review and closure.
    """
    from models import TimeEntry
    
    engagement = db.query(Engagement).filter(Engagement.id == engagement_id).first()
    if not engagement:
        raise HTTPException(status_code=404, detail="Engagement not found")
    
    # Get engagement details
    client_id = engagement.client_id
    service_type = engagement.service_type
    engagement_status = engagement.status
    
    # Get client name
    from models import Client
    client = db.query(Client).filter(Client.id == client_id).first()
    client_name = client.name if client else "Unknown"
    
    # All expenses
    expenses = db.query(EngagementExpense).filter(
        EngagementExpense.engagement_id == engagement_id
    ).all()
    
    # Time entries
    time_entries = db.query(TimeEntry).filter(
        TimeEntry.engagement_id == engagement_id
    ).all()
    
    # Calculate labor
    total_hours = sum(getattr(te, 'hours', 0) or 0 for te in time_entries)
    avg_rate = 150  # Default average billing rate
    labor_cost = total_hours * avg_rate
    
    # Cost categorization
    costs_by_category = {
        "LABOR": {"description": "Staff time and effort", "amount": labor_cost, "hours": total_hours},
        "PER_DIEM": {"description": "Per diem allowances", "amount": 0.0, "count": 0},
        "TRANSPORT": {"description": "Transport allowances", "amount": 0.0, "count": 0}
    }
    
    for category in ENGAGEMENT_COST_CATEGORIES:
        costs_by_category[category] = {
            "description": ENGAGEMENT_COST_CATEGORIES[category],
            "amount": 0.0,
            "count": 0
        }
    
    for e in expenses:
        if e.expense_category in costs_by_category:
            costs_by_category[e.expense_category]["amount"] += e.amount
            costs_by_category[e.expense_category]["count"] = costs_by_category[e.expense_category].get("count", 0) + 1
    
    # Remove empty categories
    costs_by_category = {k: v for k, v in costs_by_category.items() if v["amount"] > 0}
    
    # Total calculations
    total_direct_costs = sum(e.amount for e in expenses)
    total_all_costs = total_direct_costs + labor_cost
    billable_amount = sum(e.amount for e in expenses if e.is_billable)
    
    # Budget comparison
    engagement_fee = getattr(engagement, 'agreed_fee', None) or getattr(engagement, 'fee', None) or 0
    engagement_budget = getattr(engagement, 'budget', None) or engagement_fee
    
    gross_margin = engagement_fee - total_all_costs if engagement_fee else 0
    margin_percentage = (gross_margin / engagement_fee * 100) if engagement_fee > 0 else 0
    budget_variance = engagement_budget - total_all_costs if engagement_budget else 0
    
    # Staff contribution
    staff_contributions = {}
    for te in time_entries:
        uid = te.user_id
        if uid not in staff_contributions:
            user = db.query(User).filter(User.id == uid).first()
            staff_contributions[uid] = {
                "user_email": user.email if user else "Unknown",
                "role": user.role if user else "Unknown",
                "hours": 0,
                "expenses_submitted": 0.0
            }
        staff_contributions[uid]["hours"] += getattr(te, 'hours', 0) or 0
    
    # Add expense submissions to staff
    expense_requests = db.query(ExpenseRequest).filter(
        ExpenseRequest.engagement_id == engagement_id,
        ExpenseRequest.status == "Approved"
    ).all()
    
    for er in expense_requests:
        uid = er.user_id
        if uid not in staff_contributions:
            user = db.query(User).filter(User.id == uid).first()
            staff_contributions[uid] = {
                "user_email": user.email if user else "Unknown",
                "role": user.role if user else "Unknown",
                "hours": 0,
                "expenses_submitted": 0.0
            }
        staff_contributions[uid]["expenses_submitted"] += er.total_amount
    
    return {
        "engagement_summary": {
            "engagement_id": engagement_id,
            "client_name": client_name,
            "service_type": service_type,
            "status": engagement_status,
            "engagement_fee": engagement_fee,
            "engagement_budget": engagement_budget
        },
        "cost_totals": {
            "total_labor_cost": round(labor_cost, 2),
            "total_labor_hours": round(total_hours, 2),
            "total_direct_costs": round(total_direct_costs, 2),
            "total_all_costs": round(total_all_costs, 2),
            "billable_to_client": round(billable_amount, 2),
            "non_billable": round(total_direct_costs - billable_amount, 2)
        },
        "financial_analysis": {
            "gross_margin": round(gross_margin, 2),
            "margin_percentage": round(margin_percentage, 2),
            "budget_variance": round(budget_variance, 2),
            "under_over_budget": "Under Budget" if budget_variance >= 0 else "Over Budget",
            "margin_status": _get_margin_status(margin_percentage)
        },
        "cost_breakdown": costs_by_category,
        "staff_contributions": list(staff_contributions.values()),
        "ready_for_closure": engagement_status in ["Completed", "Quality Control Complete"],
        "completion_checklist": {
            "all_time_entries_approved": True,  # Would need actual check
            "all_expenses_processed": len([e for e in expense_requests if e.status == "Pending"]) == 0,
            "margin_acceptable": margin_percentage >= 15,
            "within_budget": budget_variance >= 0
        }
    }


def _get_margin_status(margin_pct):
    """Determine margin status category."""
    if margin_pct >= 35:
        return "Excellent"
    elif margin_pct >= 25:
        return "Good"
    elif margin_pct >= 15:
        return "Acceptable"
    elif margin_pct >= 0:
        return "Low"
    else:
        return "Loss"


@router.put("/engagement-costs/{cost_id}")
def update_engagement_cost(
    cost_id: int,
    amount: Optional[float] = None,
    description: Optional[str] = None,
    is_billable: Optional[bool] = None,
    vendor_supplier: Optional[str] = None,
    invoice_reference: Optional[str] = None,
    notes: Optional[str] = None,
    db: Session = Depends(get_db),
    current_user: User = Depends(has_role(["Admin", "Partner", "Manager"]))
):
    """Update an engagement direct cost entry."""
    cost = db.query(EngagementExpense).filter(EngagementExpense.id == cost_id).first()
    
    if not cost:
        raise HTTPException(status_code=404, detail="Cost entry not found")
    
    # Don't allow updating expense request-linked costs
    if cost.expense_request_id:
        raise HTTPException(
            status_code=400,
            detail="Cannot modify costs linked to expense requests. Update the expense request instead."
        )
    
    if amount is not None:
        cost.amount = amount
    if description is not None:
        cost.description = description
    if is_billable is not None:
        cost.is_billable = is_billable
    if vendor_supplier is not None:
        cost.vendor_supplier = vendor_supplier
    if invoice_reference is not None:
        cost.invoice_reference = invoice_reference
    if notes is not None:
        cost.notes = notes
    
    cost.last_updated_date = datetime.now()
    cost.last_updated_by_user_id = current_user.id
    
    db.commit()
    
    return {
        "message": "Cost entry updated",
        "cost_id": cost_id,
        "engagement_id": cost.engagement_id,
        "amount": cost.amount
    }


@router.delete("/engagement-costs/{cost_id}")
def delete_engagement_cost(
    cost_id: int,
    db: Session = Depends(get_db),
    current_user: User = Depends(has_role(["Admin", "Partner"]))
):
    """Delete an engagement direct cost entry (Partner/Admin only)."""
    cost = db.query(EngagementExpense).filter(EngagementExpense.id == cost_id).first()
    
    if not cost:
        raise HTTPException(status_code=404, detail="Cost entry not found")
    
    if cost.expense_request_id:
        raise HTTPException(
            status_code=400,
            detail="Cannot delete costs linked to expense requests. Reject the expense request instead."
        )
    
    engagement_id = cost.engagement_id
    amount = cost.amount
    
    db.delete(cost)
    db.commit()
    
    return {
        "message": "Cost entry deleted",
        "cost_id": cost_id,
        "engagement_id": engagement_id,
        "amount_removed": amount
    }


# =============================================================================
# 8. ENGAGEMENT COST REPORTS
# =============================================================================

@router.get("/reports/engagement-profitability")
def get_engagement_profitability_report(
    from_date: Optional[date] = None,
    to_date: Optional[date] = None,
    service_type: Optional[str] = None,
    min_margin: Optional[float] = None,
    db: Session = Depends(get_db),
    current_user: User = Depends(has_role(["Admin", "Partner", "Manager"]))
):
    """
    Get profitability report across all engagements.
    Shows which engagements are achieving margin targets.
    """
    from models import TimeEntry, Client
    
    # Get all engagements
    query = db.query(Engagement)
    
    if service_type:
        query = query.filter(Engagement.service_type == service_type)
    
    engagements = query.all()
    
    results = []
    
    for eng in engagements:
        # Get costs
        expenses = db.query(EngagementExpense).filter(
            EngagementExpense.engagement_id == eng.id
        )
        
        if from_date:
            expenses = expenses.filter(EngagementExpense.expense_date >= from_date)
        if to_date:
            expenses = expenses.filter(EngagementExpense.expense_date <= to_date)
        
        expenses = expenses.all()
        
        # Get time entries
        time_entries = db.query(TimeEntry).filter(
            TimeEntry.engagement_id == eng.id
        ).all()
        
        total_hours = sum(getattr(te, 'hours', 0) or 0 for te in time_entries)
        labor_cost = total_hours * 150  # Average rate
        
        direct_costs = sum(e.amount for e in expenses)
        total_cost = direct_costs + labor_cost
        
        # Get fee
        fee = getattr(eng, 'agreed_fee', None) or getattr(eng, 'fee', None) or 0
        
        margin = fee - total_cost if fee else -total_cost
        margin_pct = (margin / fee * 100) if fee > 0 else 0
        
        # Filter by minimum margin if specified
        if min_margin is not None and margin_pct < min_margin:
            continue
        
        # Get client name
        client = db.query(Client).filter(Client.id == eng.client_id).first()
        
        results.append({
            "engagement_id": eng.id,
            "client_name": client.name if client else "Unknown",
            "service_type": eng.service_type,
            "status": eng.status,
            "fee": fee,
            "total_cost": round(total_cost, 2),
            "labor_cost": round(labor_cost, 2),
            "direct_costs": round(direct_costs, 2),
            "margin": round(margin, 2),
            "margin_percentage": round(margin_pct, 2),
            "margin_status": _get_margin_status(margin_pct),
            "hours_logged": round(total_hours, 2)
        })
    
    # Sort by margin percentage
    results.sort(key=lambda x: x["margin_percentage"], reverse=True)
    
    # Summary statistics
    total_fees = sum(r["fee"] for r in results)
    total_costs = sum(r["total_cost"] for r in results)
    avg_margin = sum(r["margin_percentage"] for r in results) / len(results) if results else 0
    
    profitable = sum(1 for r in results if r["margin_percentage"] >= 0)
    target_met = sum(1 for r in results if r["margin_percentage"] >= 20)
    
    return {
        "report_period": {
            "from": str(from_date) if from_date else "All time",
            "to": str(to_date) if to_date else "Present"
        },
        "summary": {
            "total_engagements": len(results),
            "total_fees": round(total_fees, 2),
            "total_costs": round(total_costs, 2),
            "total_margin": round(total_fees - total_costs, 2),
            "average_margin_percentage": round(avg_margin, 2),
            "profitable_engagements": profitable,
            "target_margin_met": target_met,
            "loss_making": len(results) - profitable
        },
        "engagements": results
    }


@router.get("/reports/cost-analysis-by-category")
def get_cost_analysis_by_category(
    from_date: date,
    to_date: date,
    db: Session = Depends(get_db),
    current_user: User = Depends(has_role(["Admin", "Partner", "Manager"]))
):
    """Analyze all engagement costs by category across the firm."""
    expenses = db.query(EngagementExpense).filter(
        EngagementExpense.expense_date >= from_date,
        EngagementExpense.expense_date <= to_date
    ).all()
    
    # Category breakdown
    by_category = {}
    for e in expenses:
        cat = e.expense_category
        if cat not in by_category:
            by_category[cat] = {
                "description": ENGAGEMENT_COST_CATEGORIES.get(cat, cat),
                "count": 0,
                "total": 0.0,
                "billable": 0.0,
                "non_billable": 0.0,
                "avg_per_item": 0.0
            }
        by_category[cat]["count"] += 1
        by_category[cat]["total"] += e.amount
        if e.is_billable:
            by_category[cat]["billable"] += e.amount
        else:
            by_category[cat]["non_billable"] += e.amount
    
    # Calculate averages
    for cat in by_category:
        if by_category[cat]["count"] > 0:
            by_category[cat]["avg_per_item"] = round(
                by_category[cat]["total"] / by_category[cat]["count"], 2
            )
    
    # Total
    grand_total = sum(c["total"] for c in by_category.values())
    
    return {
        "report_period": {"from": str(from_date), "to": str(to_date)},
        "grand_total": round(grand_total, 2),
        "category_breakdown": by_category,
        "top_categories": sorted(
            [{"category": k, **v} for k, v in by_category.items()],
            key=lambda x: x["total"],
            reverse=True
        )[:5]
    }