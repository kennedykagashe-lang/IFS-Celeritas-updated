# api/review_points.py - Review Points Management Module
"""
Review Points Management for IFS Celeritas
Track all outstanding issues raised during audit work.
Partners, Managers and Staff can create, assign and manage review points.
"""

from datetime import datetime, date
from typing import List, Optional
from fastapi import APIRouter, Depends, HTTPException, status, Query
from sqlalchemy.orm import Session
from sqlalchemy import func, and_, or_
from pydantic import BaseModel, Field
from enum import Enum

# Absolute imports
from database import get_db
from models import User, Engagement, ReviewPoint, ReviewPointComment, ReviewPointAttachment
from security import User as CurrentUser, has_role
from config import settings

router = APIRouter()


# =============================================================================
# ENUMS AND CONSTANTS
# =============================================================================

class ReviewPointCategory(str, Enum):
    """Review point categories"""
    ADJUSTMENT = "ADJUSTMENT"
    DISCLOSURE = "DISCLOSURE"
    PRESENTATION = "PRESENTATION"
    COMPLIANCE = "COMPLIANCE"
    AUDIT_EVIDENCE = "AUDIT_EVIDENCE"
    OTHER = "OTHER"


class ReviewPointSeverity(str, Enum):
    """Review point severity levels"""
    LOW = "LOW"
    MEDIUM = "MEDIUM"
    HIGH = "HIGH"
    CRITICAL = "CRITICAL"


class ReviewPointStatus(str, Enum):
    """Review point status"""
    OPEN = "OPEN"
    IN_PROGRESS = "IN_PROGRESS"
    RESOLVED = "RESOLVED"
    CLEARED = "CLEARED"
    DEFERRED = "DEFERRED"


class ReviewPointPriority(str, Enum):
    """Review point priority"""
    LOW = "LOW"
    NORMAL = "NORMAL"
    HIGH = "HIGH"
    URGENT = "URGENT"


# =============================================================================
# PYDANTIC SCHEMAS
# =============================================================================

class ReviewPointCreate(BaseModel):
    """Schema for creating review point"""
    engagement_id: str
    title: str = Field(..., min_length=5, max_length=500)
    description: str = Field(..., min_length=10)
    work_paper_reference: Optional[str] = None
    financial_statement_area: Optional[str] = None
    account_code: Optional[str] = None
    category: ReviewPointCategory
    severity: ReviewPointSeverity = ReviewPointSeverity.MEDIUM
    issue_type: Optional[str] = None
    assigned_to: Optional[int] = None
    priority: ReviewPointPriority = ReviewPointPriority.NORMAL
    due_date: Optional[date] = None
    has_financial_impact: bool = False
    estimated_adjustment_amount: Optional[float] = 0.0


class ReviewPointUpdate(BaseModel):
    """Schema for updating review point"""
    title: Optional[str] = None
    description: Optional[str] = None
    status: Optional[ReviewPointStatus] = None
    priority: Optional[ReviewPointPriority] = None
    assigned_to: Optional[int] = None
    due_date: Optional[date] = None
    resolution_notes: Optional[str] = None


class ReviewPointCommentCreate(BaseModel):
    """Schema for creating review point comment"""
    comment_text: str = Field(..., min_length=5)
    comment_type: str = "NOTE"
    is_internal: bool = True


# =============================================================================
# REVIEW POINTS ENDPOINTS
# =============================================================================

@router.post("/", status_code=status.HTTP_201_CREATED)
def create_review_point(
    review_point: ReviewPointCreate,
    db: Session = Depends(get_db),
    current_user: CurrentUser = Depends(has_role(settings.ROLES))
):
    """
    POST /api/v1/review-points/
    Create new review point. All staff can raise review points.
    """
    # Validate engagement exists
    engagement = db.query(Engagement).filter(Engagement.id == review_point.engagement_id).first()
    if not engagement:
        raise HTTPException(status_code=404, detail="Engagement not found")
    
    # Generate review point ID
    year = datetime.now().year
    count = db.query(ReviewPoint).filter(
        func.extract('year', ReviewPoint.raised_date) == year
    ).count()
    review_point_id = f"RP-{year}-{count + 1:04d}"
    
    # Create review point
    new_point = ReviewPoint(
        review_point_id=review_point_id,
        engagement_id=review_point.engagement_id,
        title=review_point.title,
        description=review_point.description,
        work_paper_reference=review_point.work_paper_reference,
        financial_statement_area=review_point.financial_statement_area,
        account_code=review_point.account_code,
        category=review_point.category.value,
        severity=review_point.severity.value,
        issue_type=review_point.issue_type,
        raised_by=current_user.id,
        assigned_to=review_point.assigned_to,
        assigned_date=datetime.utcnow() if review_point.assigned_to else None,
        priority=review_point.priority.value,
        due_date=review_point.due_date,
        has_financial_impact=review_point.has_financial_impact,
        estimated_adjustment_amount=review_point.estimated_adjustment_amount or 0.0,
        status="OPEN"
    )
    
    db.add(new_point)
    db.commit()
    db.refresh(new_point)
    
    # Get assigned user name if assigned
    assigned_name = None
    if review_point.assigned_to:
        assigned_user = db.query(User).filter(User.id == review_point.assigned_to).first()
        assigned_name = assigned_user.name if assigned_user else None
    
    return {
        "message": "Review point created successfully",
        "review_point_id": review_point_id,
        "engagement_id": review_point.engagement_id,
        "title": review_point.title,
        "category": review_point.category.value,
        "severity": review_point.severity.value,
        "priority": review_point.priority.value,
        "status": "OPEN",
        "raised_by": current_user.name,
        "assigned_to": assigned_name,
        "has_financial_impact": review_point.has_financial_impact
    }


@router.get("/engagement/{engagement_id}")
def get_engagement_review_points(
    engagement_id: str,
    status: Optional[str] = None,
    category: Optional[str] = None,
    severity: Optional[str] = None,
    assigned_to: Optional[int] = None,
    db: Session = Depends(get_db),
    current_user: CurrentUser = Depends(has_role(settings.ROLES))
):
    """
    GET /api/v1/review-points/engagement/{engagement_id}
    Get all review points for an engagement with optional filters.
    """
    query = db.query(ReviewPoint).filter(ReviewPoint.engagement_id == engagement_id)
    
    if status:
        query = query.filter(ReviewPoint.status == status.upper())
    if category:
        query = query.filter(ReviewPoint.category == category.upper())
    if severity:
        query = query.filter(ReviewPoint.severity == severity.upper())
    if assigned_to:
        query = query.filter(ReviewPoint.assigned_to == assigned_to)
    
    points = query.order_by(ReviewPoint.raised_date.desc()).all()
    
    result = []
    for point in points:
        raised_by_user = db.query(User).filter(User.id == point.raised_by).first()
        assigned_user = db.query(User).filter(User.id == point.assigned_to).first() if point.assigned_to else None
        
        result.append({
            "review_point_id": point.review_point_id,
            "title": point.title,
            "category": point.category,
            "severity": point.severity,
            "priority": point.priority,
            "status": point.status,
            "raised_by": raised_by_user.name if raised_by_user else "Unknown",
            "raised_date": point.raised_date,
            "assigned_to": assigned_user.name if assigned_user else None,
            "due_date": point.due_date,
            "has_financial_impact": point.has_financial_impact,
            "estimated_adjustment_amount": point.estimated_adjustment_amount
        })
    
    return {
        "engagement_id": engagement_id,
        "total_points": len(points),
        "review_points": result
    }


@router.get("/my-review-points")
def get_my_review_points(
    status: Optional[str] = None,
    db: Session = Depends(get_db),
    current_user: CurrentUser = Depends(has_role(settings.ROLES))
):
    """
    GET /api/v1/review-points/my-review-points
    Get review points assigned to current user or raised by current user.
    """
    query = db.query(ReviewPoint).filter(
        or_(
            ReviewPoint.assigned_to == current_user.id,
            ReviewPoint.raised_by == current_user.id
        )
    )
    
    if status:
        query = query.filter(ReviewPoint.status == status.upper())
    
    points = query.order_by(ReviewPoint.raised_date.desc()).all()
    
    assigned_to_me = []
    raised_by_me = []
    
    for point in points:
        engagement = db.query(Engagement).filter(Engagement.id == point.engagement_id).first()
        
        point_data = {
            "review_point_id": point.review_point_id,
            "engagement_id": point.engagement_id,
            "engagement_name": engagement.client_id if engagement else None,
            "title": point.title,
            "category": point.category,
            "severity": point.severity,
            "priority": point.priority,
            "status": point.status,
            "due_date": point.due_date,
            "raised_date": point.raised_date
        }
        
        if point.assigned_to == current_user.id:
            assigned_to_me.append(point_data)
        if point.raised_by == current_user.id:
            raised_by_me.append(point_data)
    
    return {
        "assigned_to_me": {
            "count": len(assigned_to_me),
            "points": assigned_to_me
        },
        "raised_by_me": {
            "count": len(raised_by_me),
            "points": raised_by_me
        }
    }


@router.get("/{review_point_id}")
def get_review_point_detail(
    review_point_id: str,
    db: Session = Depends(get_db),
    current_user: CurrentUser = Depends(has_role(settings.ROLES))
):
    """
    GET /api/v1/review-points/{review_point_id}
    Get detailed information about a specific review point.
    """
    point = db.query(ReviewPoint).filter(ReviewPoint.review_point_id == review_point_id).first()
    
    if not point:
        raise HTTPException(status_code=404, detail="Review point not found")
    
    # Get user details
    raised_by_user = db.query(User).filter(User.id == point.raised_by).first()
    assigned_user = db.query(User).filter(User.id == point.assigned_to).first() if point.assigned_to else None
    resolved_user = db.query(User).filter(User.id == point.resolved_by).first() if point.resolved_by else None
    cleared_user = db.query(User).filter(User.id == point.cleared_by).first() if point.cleared_by else None
    
    # Get comments
    comments = db.query(ReviewPointComment).filter(
        ReviewPointComment.review_point_id == point.id
    ).order_by(ReviewPointComment.posted_at.desc()).all()
    
    comment_list = []
    for comment in comments:
        comment_user = db.query(User).filter(User.id == comment.posted_by).first()
        comment_list.append({
            "comment_text": comment.comment_text,
            "comment_type": comment.comment_type,
            "posted_by": comment_user.name if comment_user else "Unknown",
            "posted_at": comment.posted_at,
            "is_internal": comment.is_internal
        })
    
    return {
        "review_point_id": point.review_point_id,
        "engagement_id": point.engagement_id,
        "title": point.title,
        "description": point.description,
        "work_paper_reference": point.work_paper_reference,
        "financial_statement_area": point.financial_statement_area,
        "account_code": point.account_code,
        "category": point.category,
        "severity": point.severity,
        "issue_type": point.issue_type,
        "raised_by": raised_by_user.name if raised_by_user else "Unknown",
        "raised_date": point.raised_date,
        "assigned_to": assigned_user.name if assigned_user else None,
        "assigned_date": point.assigned_date,
        "status": point.status,
        "priority": point.priority,
        "due_date": point.due_date,
        "resolution_notes": point.resolution_notes,
        "resolution_date": point.resolution_date,
        "resolved_by": resolved_user.name if resolved_user else None,
        "cleared_by": cleared_user.name if cleared_user else None,
        "cleared_date": point.cleared_date,
        "clearance_notes": point.clearance_notes,
        "has_financial_impact": point.has_financial_impact,
        "estimated_adjustment_amount": point.estimated_adjustment_amount,
        "journal_entry_reference": point.journal_entry_reference,
        "communicated_to_client": point.communicated_to_client,
        "client_response": point.client_response,
        "comments_count": len(comment_list),
        "comments": comment_list
    }


@router.put("/{review_point_id}")
def update_review_point(
    review_point_id: str,
    update_data: ReviewPointUpdate,
    db: Session = Depends(get_db),
    current_user: CurrentUser = Depends(has_role(settings.ROLES))
):
    """
    PUT /api/v1/review-points/{review_point_id}
    Update review point details.
    """
    point = db.query(ReviewPoint).filter(ReviewPoint.review_point_id == review_point_id).first()
    
    if not point:
        raise HTTPException(status_code=404, detail="Review point not found")
    
    # Update fields
    if update_data.title:
        point.title = update_data.title
    if update_data.description:
        point.description = update_data.description
    if update_data.status:
        point.status = update_data.status.value
    if update_data.priority:
        point.priority = update_data.priority.value
    if update_data.assigned_to is not None:
        point.assigned_to = update_data.assigned_to
        point.assigned_date = datetime.utcnow()
    if update_data.due_date:
        point.due_date = update_data.due_date
    if update_data.resolution_notes:
        point.resolution_notes = update_data.resolution_notes
    
    point.updated_at = datetime.utcnow()
    
    db.commit()
    
    return {
        "message": "Review point updated successfully",
        "review_point_id": review_point_id,
        "updated_by": current_user.name
    }


@router.put("/{review_point_id}/resolve")
def resolve_review_point(
    review_point_id: str,
    resolution_notes: str = Query(..., min_length=10),
    journal_entry_reference: Optional[str] = None,
    db: Session = Depends(get_db),
    current_user: CurrentUser = Depends(has_role(settings.ROLES))
):
    """
    PUT /api/v1/review-points/{review_point_id}/resolve
    Mark review point as resolved.
    """
    point = db.query(ReviewPoint).filter(ReviewPoint.review_point_id == review_point_id).first()
    
    if not point:
        raise HTTPException(status_code=404, detail="Review point not found")
    
    if point.status == "CLEARED":
        raise HTTPException(status_code=400, detail="Cannot modify cleared review point")
    
    point.status = "RESOLVED"
    point.resolution_notes = resolution_notes
    point.resolution_date = datetime.utcnow()
    point.resolved_by = current_user.id
    
    if journal_entry_reference:
        point.journal_entry_reference = journal_entry_reference
    
    db.commit()
    
    return {
        "message": "Review point resolved successfully",
        "review_point_id": review_point_id,
        "resolved_by": current_user.name,
        "resolution_date": point.resolution_date.isoformat()
    }


@router.put("/{review_point_id}/clear")
def clear_review_point(
    review_point_id: str,
    clearance_notes: Optional[str] = None,
    db: Session = Depends(get_db),
    current_user: CurrentUser = Depends(has_role(["Partner", "Manager"]))
):
    """
    PUT /api/v1/review-points/{review_point_id}/clear
    Clear (approve) a resolved review point. Partner/Manager only.
    """
    point = db.query(ReviewPoint).filter(ReviewPoint.review_point_id == review_point_id).first()
    
    if not point:
        raise HTTPException(status_code=404, detail="Review point not found")
    
    if point.status != "RESOLVED":
        raise HTTPException(
            status_code=400,
            detail=f"Cannot clear review point with status: {point.status}. Must be RESOLVED first."
        )
    
    point.status = "CLEARED"
    point.cleared_by = current_user.id
    point.cleared_date = datetime.utcnow()
    point.clearance_notes = clearance_notes
    
    db.commit()
    
    return {
        "message": "Review point cleared successfully",
        "review_point_id": review_point_id,
        "cleared_by": current_user.name,
        "cleared_date": point.cleared_date.isoformat()
    }


@router.post("/{review_point_id}/comments")
def add_review_point_comment(
    review_point_id: str,
    comment: ReviewPointCommentCreate,
    db: Session = Depends(get_db),
    current_user: CurrentUser = Depends(has_role(settings.ROLES))
):
    """
    POST /api/v1/review-points/{review_point_id}/comments
    Add comment to review point.
    """
    point = db.query(ReviewPoint).filter(ReviewPoint.review_point_id == review_point_id).first()
    
    if not point:
        raise HTTPException(status_code=404, detail="Review point not found")
    
    new_comment = ReviewPointComment(
        review_point_id=point.id,
        comment_text=comment.comment_text,
        comment_type=comment.comment_type,
        is_internal=comment.is_internal,
        posted_by=current_user.id
    )
    
    db.add(new_comment)
    db.commit()
    
    return {
        "message": "Comment added successfully",
        "review_point_id": review_point_id,
        "posted_by": current_user.name,
        "posted_at": new_comment.posted_at.isoformat()
    }


@router.get("/dashboard/summary")
def get_review_points_dashboard(
    engagement_id: Optional[str] = None,
    db: Session = Depends(get_db),
    current_user: CurrentUser = Depends(has_role(["Partner", "Manager"]))
):
    """
    GET /api/v1/review-points/dashboard/summary
    Get summary dashboard of all review points (Partner/Manager view).
    """
    query = db.query(ReviewPoint)
    
    if engagement_id:
        query = query.filter(ReviewPoint.engagement_id == engagement_id)
    
    all_points = query.all()
    
    # Calculate statistics
    total = len(all_points)
    open_count = len([p for p in all_points if p.status == "OPEN"])
    in_progress = len([p for p in all_points if p.status == "IN_PROGRESS"])
    resolved = len([p for p in all_points if p.status == "RESOLVED"])
    cleared = len([p for p in all_points if p.status == "CLEARED"])
    deferred = len([p for p in all_points if p.status == "DEFERRED"])
    
    critical = len([p for p in all_points if p.severity == "CRITICAL"])
    high = len([p for p in all_points if p.severity == "HIGH"])
    
    total_financial_impact = sum([p.estimated_adjustment_amount for p in all_points if p.has_financial_impact])
    
    # Overdue points
    today = date.today()
    overdue = len([p for p in all_points if p.due_date and p.due_date < today and p.status not in ["CLEARED", "RESOLVED"]])
    
    return {
        "summary": {
            "total_review_points": total,
            "open": open_count,
            "in_progress": in_progress,
            "resolved": resolved,
            "cleared": cleared,
            "deferred": deferred,
            "overdue": overdue
        },
        "severity_breakdown": {
            "critical": critical,
            "high": high,
            "medium": total - critical - high
        },
        "financial_impact": {
            "points_with_impact": len([p for p in all_points if p.has_financial_impact]),
            "total_estimated_adjustments": total_financial_impact
        },
        "engagement_filter": engagement_id
    }
