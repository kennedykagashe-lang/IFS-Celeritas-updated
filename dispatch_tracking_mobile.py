"""
Dispatch Tracking Mobile App - FastAPI Router
Staff mobile app tracking for document dispatch confirmation, delivery receipts, and follow-up comments.
Allows staff to confirm secure dispatch, receive automatic delivery updates, and post expectations/requirements.
"""

from fastapi import APIRouter, Depends, HTTPException, Query
from sqlalchemy.orm import Session
from sqlalchemy import and_, or_, desc
from datetime import datetime, timedelta
from typing import List, Optional

from database import get_db
from models import (
    User, Client, Engagement, DocumentDispatch, 
    DispatchTracking, DeliveryReceipt, DispatchComment
)
from schemas import (
    DispatchTrackingCreate, DispatchTrackingUpdate, DispatchTrackingConfirmation, DispatchTrackingOut,
    DeliveryReceiptCreate, DeliveryReceiptOut,
    DispatchCommentCreate, DispatchCommentUpdate, DispatchCommentAcknowledge, DispatchCommentOut,
    DispatchTrackingDetailOut, DispatchStatusSummaryOut
)
from security import has_role

router = APIRouter()


# ============================================================================
# DISPATCH TRACKING - Mobile App Staff Confirmation
# ============================================================================

@router.post("/api/v1/dispatch-tracking/{dispatch_id}/confirm-dispatch", 
             response_model=DispatchTrackingOut, tags=["Dispatch Tracking Mobile"])
def confirm_secure_dispatch(
    dispatch_id: int,
    confirmation: DispatchTrackingConfirmation,
    db: Session = Depends(get_db),
    current_user: User = Depends(has_role(["Admin", "Partner", "Manager", "Senior Associate"]))
):
    """
    Staff confirms that document has been securely dispatched via mobile app.
    Creates/updates tracking record with confirmation details.
    """
    # Verify dispatch exists
    dispatch = db.query(DocumentDispatch).filter(DocumentDispatch.id == dispatch_id).first()
    if not dispatch:
        raise HTTPException(status_code=404, detail="Dispatch not found")
    
    # Check if tracking already exists
    tracking = db.query(DispatchTracking).filter(
        DispatchTracking.dispatch_id == dispatch_id
    ).first()
    
    if tracking:
        # Update existing tracking
        tracking.status = "SECURELY_DISPATCHED"
        tracking.staff_user_id = confirmation.staff_user_id
        tracking.confirmation_date = datetime.utcnow()
        tracking.confirmation_notes = confirmation.confirmation_notes
        tracking.device_location = confirmation.device_location
        tracking.device_timestamp = datetime.utcnow()
        tracking.expected_delivery_date = confirmation.expected_delivery_date
        tracking.expected_delivery_time_window = confirmation.expected_delivery_time_window
        tracking.updated_at = datetime.utcnow()
    else:
        # Create new tracking record
        tracking = DispatchTracking(
            dispatch_id=dispatch_id,
            client_id=dispatch.client_id,
            status="SECURELY_DISPATCHED",
            staff_user_id=confirmation.staff_user_id,
            confirmation_date=datetime.utcnow(),
            confirmation_notes=confirmation.confirmation_notes,
            device_location=confirmation.device_location,
            device_timestamp=datetime.utcnow(),
            expected_delivery_date=confirmation.expected_delivery_date,
            expected_delivery_time_window=confirmation.expected_delivery_time_window
        )
    
    db.add(tracking)
    db.commit()
    db.refresh(tracking)
    
    return tracking


@router.get("/api/v1/dispatch-tracking/{dispatch_id}", 
            response_model=DispatchTrackingOut, tags=["Dispatch Tracking Mobile"])
def get_dispatch_tracking(
    dispatch_id: int,
    db: Session = Depends(get_db),
    current_user: User = Depends(has_role(["Admin", "Partner", "Manager", "Senior Associate", "Associate"]))
):
    """
    Get dispatch tracking status for a specific dispatch.
    Shows confirmation status, device location, and latest updates.
    """
    tracking = db.query(DispatchTracking).filter(
        DispatchTracking.dispatch_id == dispatch_id
    ).first()
    
    if not tracking:
        raise HTTPException(status_code=404, detail="Tracking not found. Dispatch not yet confirmed.")
    
    return tracking


@router.get("/api/v1/dispatch-tracking/staff/{staff_user_id}/pending", 
            response_model=List[DispatchTrackingOut], tags=["Dispatch Tracking Mobile"])
def get_pending_confirmations(
    staff_user_id: int,
    db: Session = Depends(get_db),
    current_user: User = Depends(has_role(["Admin", "Partner", "Manager", "Senior Associate"]))
):
    """
    Get all pending dispatch confirmations for a staff member (mobile app).
    Shows documents waiting for secure dispatch confirmation.
    """
    pending = db.query(DispatchTracking).filter(
        and_(
            DispatchTracking.staff_user_id == staff_user_id,
            DispatchTracking.status == "PENDING_CONFIRMATION"
        )
    ).order_by(desc(DispatchTracking.created_at)).all()
    
    return pending


@router.get("/api/v1/dispatch-tracking/staff/{staff_user_id}/confirmed", 
            response_model=List[DispatchTrackingOut], tags=["Dispatch Tracking Mobile"])
def get_confirmed_dispatches(
    staff_user_id: int,
    days_back: int = Query(30, ge=1, description="Show confirmations from past N days"),
    db: Session = Depends(get_db),
    current_user: User = Depends(has_role(["Admin", "Partner", "Manager", "Senior Associate", "Associate"]))
):
    """
    Get all confirmed dispatches by staff member with tracking updates.
    Shows recently dispatched documents with delivery status.
    """
    cutoff_date = datetime.utcnow() - timedelta(days=days_back)
    
    confirmed = db.query(DispatchTracking).filter(
        and_(
            DispatchTracking.staff_user_id == staff_user_id,
            DispatchTracking.status != "PENDING_CONFIRMATION",
            DispatchTracking.confirmation_date >= cutoff_date
        )
    ).order_by(desc(DispatchTracking.confirmation_date)).all()
    
    return confirmed


# ============================================================================
# DELIVERY RECEIPTS - Automatic Updates From Delivery Partners
# ============================================================================

@router.post("/api/v1/delivery-receipts/{dispatch_id}", 
             response_model=DeliveryReceiptOut, tags=["Delivery Receipts"])
def post_delivery_receipt(
    dispatch_id: int,
    receipt: DeliveryReceiptCreate,
    db: Session = Depends(get_db),
    current_user: User = Depends(has_role(["Admin", "Partner", "Manager"]))
):
    """
    Post automatic delivery receipt/update from delivery partner.
    Updates automatically appear in dispatch tracking for all related staff.
    """
    # Verify dispatch exists
    dispatch = db.query(DocumentDispatch).filter(DocumentDispatch.id == dispatch_id).first()
    if not dispatch:
        raise HTTPException(status_code=404, detail="Dispatch not found")
    
    # Get or create tracking
    tracking = db.query(DispatchTracking).filter(
        DispatchTracking.dispatch_id == dispatch_id
    ).first()
    
    if not tracking:
        # If no tracking yet, create one (should normally exist)
        tracking = DispatchTracking(
            dispatch_id=dispatch_id,
            client_id=dispatch.client_id,
            status="IN_TRANSIT"
        )
        db.add(tracking)
        db.flush()
    
    # Update tracking with latest delivery status
    tracking.status = "IN_TRANSIT"
    tracking.last_update = datetime.utcnow()
    tracking.last_update_message = receipt.message
    
    # Create delivery receipt record
    db_receipt = DeliveryReceipt(
        dispatch_id=dispatch_id,
        tracking_id=tracking.id,
        client_id=dispatch.client_id,
        receipt_type=receipt.receipt_type,
        receipt_timestamp=datetime.utcnow(),
        location=receipt.location,
        message=receipt.message,
        recipient_name=receipt.recipient_name,
        signed_by=receipt.signed_by,
        is_exception=receipt.is_exception,
        exception_reason=receipt.exception_reason,
        exception_details=receipt.exception_details,
        photo_url=receipt.photo_url,
        evidence_notes=receipt.evidence_notes
    )
    
    # If delivered, update tracking status
    if receipt.receipt_type == "DELIVERED":
        tracking.status = "DELIVERY_CONFIRMED"
    elif receipt.is_exception:
        tracking.status = "FAILED"
    
    db.add(db_receipt)
    db.commit()
    db.refresh(db_receipt)
    
    return db_receipt


@router.get("/api/v1/delivery-receipts/{dispatch_id}", 
            response_model=List[DeliveryReceiptOut], tags=["Delivery Receipts"])
def get_delivery_receipts(
    dispatch_id: int,
    db: Session = Depends(get_db),
    current_user: User = Depends(has_role(["Admin", "Partner", "Manager", "Senior Associate", "Associate"]))
):
    """
    Get all delivery receipt updates for a dispatch.
    Shows complete journey from pickup through delivery.
    """
    receipts = db.query(DeliveryReceipt).filter(
        DeliveryReceipt.dispatch_id == dispatch_id
    ).order_by(DeliveryReceipt.receipt_timestamp).all()
    
    if not receipts:
        raise HTTPException(status_code=404, detail="No delivery receipts found")
    
    return receipts


@router.get("/api/v1/delivery-receipts/{dispatch_id}/latest", 
            response_model=DeliveryReceiptOut, tags=["Delivery Receipts"])
def get_latest_delivery_receipt(
    dispatch_id: int,
    db: Session = Depends(get_db),
    current_user: User = Depends(has_role(["Admin", "Partner", "Manager", "Senior Associate", "Associate"]))
):
    """
    Get the latest delivery receipt/update for a dispatch.
    Shows current status of the document in transit.
    """
    latest = db.query(DeliveryReceipt).filter(
        DeliveryReceipt.dispatch_id == dispatch_id
    ).order_by(desc(DeliveryReceipt.receipt_timestamp)).first()
    
    if not latest:
        raise HTTPException(status_code=404, detail="No delivery receipts found")
    
    return latest


@router.get("/api/v1/delivery-receipts/client/{client_id}/recent", 
            response_model=List[DeliveryReceiptOut], tags=["Delivery Receipts"])
def get_client_delivery_receipts(
    client_id: int,
    days_back: int = Query(7, ge=1, description="Show receipts from past N days"),
    db: Session = Depends(get_db),
    current_user: User = Depends(has_role(["Admin", "Partner", "Manager", "Senior Associate"]))
):
    """
    Get recent delivery receipt updates for all documents to a specific client.
    """
    cutoff_date = datetime.utcnow() - timedelta(days=days_back)
    
    receipts = db.query(DeliveryReceipt).filter(
        and_(
            DeliveryReceipt.client_id == client_id,
            DeliveryReceipt.receipt_timestamp >= cutoff_date
        )
    ).order_by(desc(DeliveryReceipt.receipt_timestamp)).all()
    
    return receipts


# ============================================================================
# DISPATCH COMMENTS - Follow-up Notes & Department Expectations
# ============================================================================

@router.post("/api/v1/dispatch-comments/{dispatch_id}", 
             response_model=DispatchCommentOut, tags=["Dispatch Comments"])
def post_dispatch_comment(
    dispatch_id: int,
    comment: DispatchCommentCreate,
    db: Session = Depends(get_db),
    current_user: User = Depends(has_role(["Admin", "Partner", "Manager", "Senior Associate"]))
):
    """
    Post follow-up comment on dispatch.
    Used for expectations, requirements, instructions, and status updates.
    Notifies department what is expected of them.
    """
    # Verify dispatch exists
    dispatch = db.query(DocumentDispatch).filter(DocumentDispatch.id == dispatch_id).first()
    if not dispatch:
        raise HTTPException(status_code=404, detail="Dispatch not found")
    
    # Get tracking (create if doesn't exist)
    tracking = db.query(DispatchTracking).filter(
        DispatchTracking.dispatch_id == dispatch_id
    ).first()
    
    if not tracking:
        tracking = DispatchTracking(
            dispatch_id=dispatch_id,
            client_id=dispatch.client_id,
            status="PENDING_CONFIRMATION"
        )
        db.add(tracking)
        db.flush()
    
    # Create comment
    db_comment = DispatchComment(
        dispatch_id=dispatch_id,
        tracking_id=tracking.id,
        client_id=dispatch.client_id,
        comment_type=comment.comment_type,
        comment_text=comment.comment_text,
        posted_by_user_id=comment.posted_by_user_id,
        addressed_to_department=comment.addressed_to_department,
        addressed_to_user_id=comment.addressed_to_user_id,
        visibility=comment.visibility,
        priority=comment.priority,
        is_action_item=comment.is_action_item,
        action_due_date=comment.action_due_date,
        attachment_url=comment.attachment_url,
        attachment_type=comment.attachment_type
    )
    
    db.add(db_comment)
    db.commit()
    db.refresh(db_comment)
    
    return db_comment


@router.get("/api/v1/dispatch-comments/{dispatch_id}", 
            response_model=List[DispatchCommentOut], tags=["Dispatch Comments"])
def get_dispatch_comments(
    dispatch_id: int,
    comment_type: Optional[str] = Query(None, description="Filter by comment type"),
    priority: Optional[str] = Query(None, description="Filter by priority (HIGH, URGENT, NORMAL, LOW)"),
    include_resolved: bool = Query(False, description="Include resolved action items"),
    db: Session = Depends(get_db),
    current_user: User = Depends(has_role(["Admin", "Partner", "Manager", "Senior Associate", "Associate"]))
):
    """
    Get all comments for a dispatch.
    Shows expectations, requirements, instructions, and status updates.
    """
    query = db.query(DispatchComment).filter(
        DispatchComment.dispatch_id == dispatch_id
    )
    
    if comment_type:
        query = query.filter(DispatchComment.comment_type == comment_type)
    
    if priority:
        query = query.filter(DispatchComment.priority == priority)
    
    if not include_resolved:
        query = query.filter(DispatchComment.resolved_date.is_(None))
    
    comments = query.order_by(
        DispatchComment.priority.desc(),
        desc(DispatchComment.created_at)
    ).all()
    
    return comments


@router.get("/api/v1/dispatch-comments/{dispatch_id}/action-items", 
            response_model=List[DispatchCommentOut], tags=["Dispatch Comments"])
def get_dispatch_action_items(
    dispatch_id: int,
    db: Session = Depends(get_db),
    current_user: User = Depends(has_role(["Admin", "Partner", "Manager", "Senior Associate", "Associate"]))
):
    """
    Get pending action items for a dispatch.
    Shows tasks that department needs to complete.
    """
    action_items = db.query(DispatchComment).filter(
        and_(
            DispatchComment.dispatch_id == dispatch_id,
            DispatchComment.is_action_item == True,
            DispatchComment.resolved_date.is_(None)
        )
    ).order_by(
        DispatchComment.action_due_date.asc(),
        DispatchComment.priority.desc()
    ).all()
    
    return action_items


@router.get("/api/v1/dispatch-comments/{dispatch_id}/expectations", 
            response_model=List[DispatchCommentOut], tags=["Dispatch Comments"])
def get_dispatch_expectations(
    dispatch_id: int,
    db: Session = Depends(get_db),
    current_user: User = Depends(has_role(["Admin", "Partner", "Manager", "Senior Associate", "Associate"]))
):
    """
    Get expectations and requirements for a dispatch.
    Shows what department is expected to do with the document.
    """
    expectations = db.query(DispatchComment).filter(
        and_(
            DispatchComment.dispatch_id == dispatch_id,
            DispatchComment.comment_type.in_(["EXPECTATION", "REQUIREMENT", "INSTRUCTION"])
        )
    ).order_by(DispatchComment.priority.desc()).all()
    
    return expectations


@router.put("/api/v1/dispatch-comments/{comment_id}", 
            response_model=DispatchCommentOut, tags=["Dispatch Comments"])
def update_dispatch_comment(
    comment_id: int,
    comment_update: DispatchCommentUpdate,
    db: Session = Depends(get_db),
    current_user: User = Depends(has_role(["Admin", "Partner", "Manager", "Senior Associate"]))
):
    """
    Update a dispatch comment (posted by same user only).
    Can update text, priority, due date, and action item status.
    """
    comment = db.query(DispatchComment).filter(DispatchComment.id == comment_id).first()
    if not comment:
        raise HTTPException(status_code=404, detail="Comment not found")
    
    if comment.posted_by_user_id != current_user.id:
        raise HTTPException(status_code=403, detail="Only comment author can update")
    
    if comment_update.comment_text:
        comment.comment_text = comment_update.comment_text
    if comment_update.priority:
        comment.priority = comment_update.priority
    if comment_update.action_due_date:
        comment.action_due_date = comment_update.action_due_date
    if comment_update.is_action_item is not None:
        comment.is_action_item = comment_update.is_action_item
    
    comment.updated_at = datetime.utcnow()
    db.commit()
    db.refresh(comment)
    
    return comment


@router.post("/api/v1/dispatch-comments/{comment_id}/acknowledge", 
             response_model=DispatchCommentOut, tags=["Dispatch Comments"])
def acknowledge_dispatch_comment(
    comment_id: int,
    acknowledgement: DispatchCommentAcknowledge,
    db: Session = Depends(get_db),
    current_user: User = Depends(has_role(["Admin", "Partner", "Manager", "Senior Associate", "Associate"]))
):
    """
    Acknowledge a comment/action item from a department.
    Records who acknowledged and their response.
    """
    comment = db.query(DispatchComment).filter(DispatchComment.id == comment_id).first()
    if not comment:
        raise HTTPException(status_code=404, detail="Comment not found")
    
    comment.acknowledged_by_user_id = acknowledgement.acknowledged_by_user_id
    comment.acknowledged_date = datetime.utcnow()
    comment.acknowledgement_notes = acknowledgement.acknowledgement_notes
    
    db.commit()
    db.refresh(comment)
    
    return comment


@router.post("/api/v1/dispatch-comments/{comment_id}/resolve", 
             response_model=DispatchCommentOut, tags=["Dispatch Comments"])
def resolve_action_item(
    comment_id: int,
    db: Session = Depends(get_db),
    current_user: User = Depends(has_role(["Admin", "Partner", "Manager", "Senior Associate"]))
):
    """
    Mark action item as resolved.
    """
    comment = db.query(DispatchComment).filter(DispatchComment.id == comment_id).first()
    if not comment:
        raise HTTPException(status_code=404, detail="Comment not found")
    
    if not comment.is_action_item:
        raise HTTPException(status_code=400, detail="This is not an action item")
    
    comment.resolved_date = datetime.utcnow()
    db.commit()
    db.refresh(comment)
    
    return comment


# ============================================================================
# COMPLETE DISPATCH TRACKING - Comprehensive View
# ============================================================================

@router.get("/api/v1/dispatch-tracking/{dispatch_id}/complete", 
            response_model=DispatchTrackingDetailOut, tags=["Dispatch Tracking Mobile"])
def get_complete_dispatch_tracking(
    dispatch_id: int,
    db: Session = Depends(get_db),
    current_user: User = Depends(has_role(["Admin", "Partner", "Manager", "Senior Associate", "Associate"]))
):
    """
    Get complete dispatch tracking view for mobile app.
    Shows: confirmation status, delivery receipts, comments, and action items.
    """
    # Get dispatch and tracking
    dispatch = db.query(DocumentDispatch).filter(DocumentDispatch.id == dispatch_id).first()
    if not dispatch:
        raise HTTPException(status_code=404, detail="Dispatch not found")
    
    client = db.query(Client).filter(Client.id == dispatch.client_id).first()
    
    tracking = db.query(DispatchTracking).filter(
        DispatchTracking.dispatch_id == dispatch_id
    ).first()
    
    if not tracking:
        raise HTTPException(status_code=404, detail="Tracking not found. Dispatch not yet confirmed.")
    
    # Get delivery receipts
    receipts = db.query(DeliveryReceipt).filter(
        DeliveryReceipt.dispatch_id == dispatch_id
    ).order_by(DeliveryReceipt.receipt_timestamp).all()
    
    latest_receipt = receipts[-1] if receipts else None
    
    # Get comments
    comments = db.query(DispatchComment).filter(
        DispatchComment.dispatch_id == dispatch_id
    ).order_by(desc(DispatchComment.created_at)).all()
    
    action_items = [c for c in comments if c.is_action_item and not c.resolved_date]
    
    return DispatchTrackingDetailOut(
        dispatch_id=dispatch_id,
        client_id=dispatch.client_id,
        client_name=client.name if client else "Unknown",
        document_name=dispatch.document_name,
        document_type=dispatch.document_type,
        dispatch_date=dispatch.dispatch_date,
        tracking=tracking,
        latest_delivery_receipt=latest_receipt,
        delivery_receipts=receipts,
        comments=comments,
        pending_actions=action_items
    )


@router.get("/api/v1/dispatch-tracking/client/{client_id}/status-summary", 
            response_model=List[DispatchStatusSummaryOut], tags=["Dispatch Tracking Mobile"])
def get_client_dispatch_status_summary(
    client_id: int,
    days_back: int = Query(30, ge=1, description="Show from past N days"),
    db: Session = Depends(get_db),
    current_user: User = Depends(has_role(["Admin", "Partner", "Manager", "Senior Associate"]))
):
    """
    Get status summary of all dispatches to a client.
    Shows current status, latest updates, pending actions for each dispatch.
    """
    cutoff_date = datetime.utcnow() - timedelta(days=days_back)
    
    # Get all recent dispatches for client
    dispatches = db.query(DocumentDispatch).filter(
        and_(
            DocumentDispatch.client_id == client_id,
            DocumentDispatch.dispatch_date >= cutoff_date
        )
    ).order_by(desc(DocumentDispatch.dispatch_date)).all()
    
    summaries = []
    
    for dispatch in dispatches:
        tracking = db.query(DispatchTracking).filter(
            DispatchTracking.dispatch_id == dispatch.id
        ).first()
        
        if not tracking:
            continue
        
        # Get latest receipt
        latest_receipt = db.query(DeliveryReceipt).filter(
            DeliveryReceipt.dispatch_id == dispatch.id
        ).order_by(desc(DeliveryReceipt.receipt_timestamp)).first()
        
        # Count pending actions
        pending_actions = db.query(DispatchComment).filter(
            and_(
                DispatchComment.dispatch_id == dispatch.id,
                DispatchComment.is_action_item == True,
                DispatchComment.resolved_date.is_(None)
            )
        ).count()
        
        # Get latest comment
        latest_comment = db.query(DispatchComment).filter(
            DispatchComment.dispatch_id == dispatch.id
        ).order_by(desc(DispatchComment.created_at)).first()
        
        # Get high/urgent alerts
        alerts = db.query(DispatchComment).filter(
            and_(
                DispatchComment.dispatch_id == dispatch.id,
                DispatchComment.priority.in_(["HIGH", "URGENT"]),
                DispatchComment.resolved_date.is_(None)
            )
        ).all()
        
        # Check if overdue
        is_overdue = False
        if tracking.expected_delivery_date:
            is_overdue = datetime.utcnow() > tracking.expected_delivery_date
        
        summary = DispatchStatusSummaryOut(
            dispatch_id=dispatch.id,
            client_name=dispatch.client.name if dispatch.client else "Unknown",
            document_name=dispatch.document_name,
            current_status=tracking.status,
            last_update=tracking.last_update,
            last_update_message=tracking.last_update_message,
            expected_delivery_date=tracking.expected_delivery_date,
            is_overdue=is_overdue,
            pending_actions=pending_actions,
            latest_comment=latest_comment.comment_text if latest_comment else None,
            priority_alerts=[f"{a.priority}: {a.comment_text[:50]}" for a in alerts]
        )
        
        summaries.append(summary)
    
    return summaries


@router.get("/api/v1/dispatch-tracking/alerts/overdue", 
            response_model=List[DispatchStatusSummaryOut], tags=["Dispatch Tracking Mobile"])
def get_overdue_dispatches(
    db: Session = Depends(get_db),
    current_user: User = Depends(has_role(["Admin", "Partner", "Manager", "Senior Associate"]))
):
    """
    Get all overdue dispatches (past expected delivery date).
    Shows critical dispatches needing immediate attention.
    """
    now = datetime.utcnow()
    
    overdue = db.query(DispatchTracking).filter(
        and_(
            DispatchTracking.expected_delivery_date.is_not(None),
            DispatchTracking.expected_delivery_date < now,
            DispatchTracking.status != "DELIVERY_CONFIRMED"
        )
    ).all()
    
    summaries = []
    
    for tracking in overdue:
        dispatch = tracking.dispatch
        client = dispatch.client
        
        # Count pending actions
        pending_actions = db.query(DispatchComment).filter(
            and_(
                DispatchComment.dispatch_id == dispatch.id,
                DispatchComment.is_action_item == True,
                DispatchComment.resolved_date.is_(None)
            )
        ).count()
        
        # Get latest comment
        latest_comment = db.query(DispatchComment).filter(
            DispatchComment.dispatch_id == dispatch.id
        ).order_by(desc(DispatchComment.created_at)).first()
        
        # Get alerts
        alerts = db.query(DispatchComment).filter(
            and_(
                DispatchComment.dispatch_id == dispatch.id,
                DispatchComment.priority.in_(["HIGH", "URGENT"])
            )
        ).all()
        
        summary = DispatchStatusSummaryOut(
            dispatch_id=dispatch.id,
            client_name=client.name if client else "Unknown",
            document_name=dispatch.document_name,
            current_status=tracking.status,
            last_update=tracking.last_update,
            last_update_message=tracking.last_update_message,
            expected_delivery_date=tracking.expected_delivery_date,
            is_overdue=True,
            pending_actions=pending_actions,
            latest_comment=latest_comment.comment_text if latest_comment else None,
            priority_alerts=[f"{a.priority}: {a.comment_text[:50]}" for a in alerts]
        )
        
        summaries.append(summary)
    
    return summaries


@router.get("/api/v1/dispatch-tracking/alerts/exceptions", 
            response_model=List[dict], tags=["Dispatch Tracking Mobile"])
def get_delivery_exceptions(
    db: Session = Depends(get_db),
    current_user: User = Depends(has_role(["Admin", "Partner", "Manager", "Senior Associate"]))
):
    """
    Get all delivery exceptions (failed, damaged, etc.).
    Shows critical delivery issues requiring attention.
    """
    exceptions = db.query(DeliveryReceipt).filter(
        DeliveryReceipt.is_exception == True
    ).order_by(desc(DeliveryReceipt.receipt_timestamp)).all()
    
    result = []
    for exc in exceptions:
        dispatch = exc.dispatch
        client = dispatch.client
        
        result.append({
            "dispatch_id": dispatch.id,
            "client_name": client.name if client else "Unknown",
            "document_name": dispatch.document_name,
            "receipt_type": exc.receipt_type,
            "exception_reason": exc.exception_reason,
            "exception_details": exc.exception_details,
            "receipt_timestamp": exc.receipt_timestamp,
            "location": exc.location,
            "photo_url": exc.photo_url
        })
    
    return result
