"""
Document Dispatch & Receipt Management - FastAPI Router
Tracks all documents dispatched outside the office and received by officers in charge
Records: Date, Client Code, Client Name, Document Name, Prepared by, Received by
"""

from fastapi import APIRouter, Depends, HTTPException, Query
from sqlalchemy.orm import Session
from sqlalchemy import and_, or_, desc
from datetime import datetime, timedelta
from typing import List, Optional

from database import get_db
from models import (
    User, Client, Engagement, DocumentDispatch, DocumentReceipt
)
from schemas import (
    DocumentDispatchCreate, DocumentDispatchUpdate, DocumentDispatchOut,
    DocumentDispatchReceiveUpdate,
    DocumentReceiptCreate, DocumentReceiptUpdate, DocumentReceiptOut,
    DocumentReceiptFileUpdate,
    DocumentMovementSummaryOut, DocumentTrackingOut
)
from security import has_role

router = APIRouter()


# ============================================================================
# DOCUMENT DISPATCH - Record Documents Sent Outside Office
# ============================================================================

@router.post("/api/v1/documents/dispatch", response_model=DocumentDispatchOut, tags=["Document Dispatch & Receipt"])
def create_document_dispatch(
    dispatch: DocumentDispatchCreate,
    db: Session = Depends(get_db),
    current_user: User = Depends(has_role(["Admin", "Partner", "Manager", "Senior Associate"]))
):
    """
    Record a document being dispatched outside the office.
    Tracks: date, client, document name, prepared by, dispatched by, recipient info
    """
    # Verify client exists
    client = db.query(Client).filter(Client.id == dispatch.client_id).first()
    if not client:
        raise HTTPException(status_code=404, detail="Client not found")
    
    # Verify engagement if provided
    if dispatch.engagement_id:
        engagement = db.query(Engagement).filter(Engagement.id == dispatch.engagement_id).first()
        if not engagement:
            raise HTTPException(status_code=404, detail="Engagement not found")
    
    # Create dispatch record
    db_dispatch = DocumentDispatch(
        client_id=dispatch.client_id,
        engagement_id=dispatch.engagement_id,
        dispatch_date=datetime.utcnow(),
        document_name=dispatch.document_name,
        document_type=dispatch.document_type,
        dispatch_destination=dispatch.dispatch_destination,
        dispatch_method=dispatch.dispatch_method,
        tracking_number=dispatch.tracking_number,
        prepared_by_user_id=dispatch.prepared_by_user_id,
        dispatched_by_user_id=dispatch.dispatched_by_user_id,
        recipient_name=dispatch.recipient_name,
        recipient_contact=dispatch.recipient_contact,
        expected_receipt_date=dispatch.expected_receipt_date,
        document_description=dispatch.document_description,
        reference_number=dispatch.reference_number,
        quantity=dispatch.quantity,
        status="DISPATCHED"
    )
    
    db.add(db_dispatch)
    db.commit()
    db.refresh(db_dispatch)
    
    return db_dispatch


@router.get("/api/v1/documents/dispatch", response_model=List[DocumentDispatchOut], tags=["Document Dispatch & Receipt"])
def list_document_dispatches(
    client_id: Optional[int] = Query(None),
    status: Optional[str] = Query(None),
    document_type: Optional[str] = Query(None),
    dispatch_method: Optional[str] = Query(None),
    days_back: Optional[int] = Query(30, description="Show dispatches from past N days"),
    db: Session = Depends(get_db),
    current_user: User = Depends(has_role(["Admin", "Partner", "Manager", "Senior Associate", "Associate"]))
):
    """
    List all document dispatches with optional filters.
    Can filter by client, status, document type, method, and time range.
    """
    query = db.query(DocumentDispatch)
    
    if client_id:
        query = query.filter(DocumentDispatch.client_id == client_id)
    
    if status:
        query = query.filter(DocumentDispatch.status == status)
    
    if document_type:
        query = query.filter(DocumentDispatch.document_type == document_type)
    
    if dispatch_method:
        query = query.filter(DocumentDispatch.dispatch_method == dispatch_method)
    
    if days_back:
        cutoff_date = datetime.utcnow() - timedelta(days=days_back)
        query = query.filter(DocumentDispatch.dispatch_date >= cutoff_date)
    
    dispatches = query.order_by(desc(DocumentDispatch.dispatch_date)).all()
    
    return dispatches


@router.get("/api/v1/documents/dispatch/{dispatch_id}", response_model=DocumentDispatchOut, tags=["Document Dispatch & Receipt"])
def get_dispatch_details(
    dispatch_id: int,
    db: Session = Depends(get_db),
    current_user: User = Depends(has_role(["Admin", "Partner", "Manager", "Senior Associate", "Associate"]))
):
    """
    Get detailed information about a specific dispatch.
    """
    dispatch = db.query(DocumentDispatch).filter(DocumentDispatch.id == dispatch_id).first()
    
    if not dispatch:
        raise HTTPException(status_code=404, detail="Dispatch not found")
    
    return dispatch


@router.put("/api/v1/documents/dispatch/{dispatch_id}", response_model=DocumentDispatchOut, tags=["Document Dispatch & Receipt"])
def update_dispatch(
    dispatch_id: int,
    update: DocumentDispatchUpdate,
    db: Session = Depends(get_db),
    current_user: User = Depends(has_role(["Admin", "Partner", "Manager", "Senior Associate"]))
):
    """
    Update dispatch details before receipt is confirmed.
    """
    dispatch = db.query(DocumentDispatch).filter(DocumentDispatch.id == dispatch_id).first()
    
    if not dispatch:
        raise HTTPException(status_code=404, detail="Dispatch not found")
    
    if dispatch.status == "RECEIVED":
        raise HTTPException(status_code=400, detail="Cannot edit dispatch after receipt confirmed")
    
    if update.document_name:
        dispatch.document_name = update.document_name
    if update.dispatch_destination:
        dispatch.dispatch_destination = update.dispatch_destination
    if update.recipient_name:
        dispatch.recipient_name = update.recipient_name
    if update.expected_receipt_date:
        dispatch.expected_receipt_date = update.expected_receipt_date
    if update.tracking_number:
        dispatch.tracking_number = update.tracking_number
    
    dispatch.updated_at = datetime.utcnow()
    dispatch.updated_by_user_id = current_user.id
    
    db.commit()
    db.refresh(dispatch)
    
    return dispatch


@router.post("/api/v1/documents/dispatch/{dispatch_id}/receive", response_model=DocumentDispatchOut, tags=["Document Dispatch & Receipt"])
def record_dispatch_receipt(
    dispatch_id: int,
    receipt_update: DocumentDispatchReceiveUpdate,
    db: Session = Depends(get_db),
    current_user: User = Depends(has_role(["Admin", "Partner", "Manager", "Senior Associate"]))
):
    """
    Record receipt of a dispatched document.
    Officer in charge confirms document was received.
    """
    dispatch = db.query(DocumentDispatch).filter(DocumentDispatch.id == dispatch_id).first()
    
    if not dispatch:
        raise HTTPException(status_code=404, detail="Dispatch not found")
    
    if dispatch.status == "RECEIVED":
        raise HTTPException(status_code=400, detail="Receipt already recorded for this dispatch")
    
    dispatch.status = "RECEIVED"
    dispatch.received_by_user_id = receipt_update.received_by_user_id
    dispatch.actual_receipt_date = datetime.utcnow()
    dispatch.receipt_confirmation_date = datetime.utcnow()
    dispatch.receipt_notes = receipt_update.receipt_notes
    
    db.commit()
    db.refresh(dispatch)
    
    return dispatch


# ============================================================================
# DOCUMENT RECEIPT - Record Documents Received by Officers
# ============================================================================

@router.post("/api/v1/documents/receipt", response_model=DocumentReceiptOut, tags=["Document Dispatch & Receipt"])
def create_document_receipt(
    receipt: DocumentReceiptCreate,
    db: Session = Depends(get_db),
    current_user: User = Depends(has_role(["Admin", "Partner", "Manager", "Senior Associate"]))
):
    """
    Record a document received by an officer in charge.
    Tracks: date received, client, document name, received by, sender info
    """
    # Verify client exists
    client = db.query(Client).filter(Client.id == receipt.client_id).first()
    if not client:
        raise HTTPException(status_code=404, detail="Client not found")
    
    # Verify engagement if provided
    if receipt.engagement_id:
        engagement = db.query(Engagement).filter(Engagement.id == receipt.engagement_id).first()
        if not engagement:
            raise HTTPException(status_code=404, detail="Engagement not found")
    
    # Verify dispatch if provided
    if receipt.dispatch_id:
        dispatch = db.query(DocumentDispatch).filter(DocumentDispatch.id == receipt.dispatch_id).first()
        if not dispatch:
            raise HTTPException(status_code=404, detail="Dispatch not found")
    
    # Create receipt record
    db_receipt = DocumentReceipt(
        client_id=receipt.client_id,
        engagement_id=receipt.engagement_id,
        dispatch_id=receipt.dispatch_id,
        receipt_date=datetime.utcnow(),
        document_name=receipt.document_name,
        document_type=receipt.document_type,
        received_from=receipt.received_from,
        receipt_method=receipt.receipt_method,
        tracking_number=receipt.tracking_number,
        received_by_user_id=receipt.received_by_user_id,
        sender_name=receipt.sender_name,
        sender_contact=receipt.sender_contact,
        quantity_received=receipt.quantity_received,
        document_condition=receipt.document_condition,
        document_description=receipt.document_description,
        reference_number=receipt.reference_number,
        receipt_notes=receipt.receipt_notes,
        action_required=receipt.action_required,
        action_notes=receipt.action_notes,
        receipt_status="RECEIVED"
    )
    
    db.add(db_receipt)
    db.commit()
    db.refresh(db_receipt)
    
    return db_receipt


@router.get("/api/v1/documents/receipt", response_model=List[DocumentReceiptOut], tags=["Document Dispatch & Receipt"])
def list_document_receipts(
    client_id: Optional[int] = Query(None),
    status: Optional[str] = Query(None),
    document_type: Optional[str] = Query(None),
    receipt_method: Optional[str] = Query(None),
    action_required: Optional[bool] = Query(None),
    days_back: Optional[int] = Query(30),
    db: Session = Depends(get_db),
    current_user: User = Depends(has_role(["Admin", "Partner", "Manager", "Senior Associate", "Associate"]))
):
    """
    List all document receipts with optional filters.
    Can filter by client, status, document type, receipt method, and action required.
    """
    query = db.query(DocumentReceipt)
    
    if client_id:
        query = query.filter(DocumentReceipt.client_id == client_id)
    
    if status:
        query = query.filter(DocumentReceipt.receipt_status == status)
    
    if document_type:
        query = query.filter(DocumentReceipt.document_type == document_type)
    
    if receipt_method:
        query = query.filter(DocumentReceipt.receipt_method == receipt_method)
    
    if action_required is not None:
        query = query.filter(DocumentReceipt.action_required == action_required)
    
    if days_back:
        cutoff_date = datetime.utcnow() - timedelta(days=days_back)
        query = query.filter(DocumentReceipt.receipt_date >= cutoff_date)
    
    receipts = query.order_by(desc(DocumentReceipt.receipt_date)).all()
    
    return receipts


@router.get("/api/v1/documents/receipt/{receipt_id}", response_model=DocumentReceiptOut, tags=["Document Dispatch & Receipt"])
def get_receipt_details(
    receipt_id: int,
    db: Session = Depends(get_db),
    current_user: User = Depends(has_role(["Admin", "Partner", "Manager", "Senior Associate", "Associate"]))
):
    """
    Get detailed information about a specific receipt.
    """
    receipt = db.query(DocumentReceipt).filter(DocumentReceipt.id == receipt_id).first()
    
    if not receipt:
        raise HTTPException(status_code=404, detail="Receipt not found")
    
    return receipt


@router.put("/api/v1/documents/receipt/{receipt_id}", response_model=DocumentReceiptOut, tags=["Document Dispatch & Receipt"])
def update_receipt(
    receipt_id: int,
    update: DocumentReceiptUpdate,
    db: Session = Depends(get_db),
    current_user: User = Depends(has_role(["Admin", "Partner", "Manager", "Senior Associate"]))
):
    """
    Update receipt details and action tracking.
    """
    receipt = db.query(DocumentReceipt).filter(DocumentReceipt.id == receipt_id).first()
    
    if not receipt:
        raise HTTPException(status_code=404, detail="Receipt not found")
    
    if update.document_condition:
        receipt.document_condition = update.document_condition
    if update.receipt_status:
        receipt.receipt_status = update.receipt_status
    if update.filing_location:
        receipt.filing_location = update.filing_location
    if update.action_required is not None:
        receipt.action_required = update.action_required
    if update.action_notes:
        receipt.action_notes = update.action_notes
    if update.receipt_notes:
        receipt.receipt_notes = update.receipt_notes
    
    receipt.updated_at = datetime.utcnow()
    receipt.updated_by_user_id = current_user.id
    
    db.commit()
    db.refresh(receipt)
    
    return receipt


@router.post("/api/v1/documents/receipt/{receipt_id}/file", response_model=DocumentReceiptOut, tags=["Document Dispatch & Receipt"])
def file_document(
    receipt_id: int,
    file_update: DocumentReceiptFileUpdate,
    db: Session = Depends(get_db),
    current_user: User = Depends(has_role(["Admin", "Partner", "Manager", "Senior Associate"]))
):
    """
    Record filing location and archive date of a received document.
    """
    receipt = db.query(DocumentReceipt).filter(DocumentReceipt.id == receipt_id).first()
    
    if not receipt:
        raise HTTPException(status_code=404, detail="Receipt not found")
    
    receipt.filing_location = file_update.filing_location
    receipt.archived_date = datetime.utcnow()
    receipt.receipt_status = "ARCHIVED"
    
    db.commit()
    db.refresh(receipt)
    
    return receipt


# ============================================================================
# DOCUMENT TRACKING & ANALYTICS
# ============================================================================

@router.get("/api/v1/documents/client/{client_id}/summary", response_model=DocumentMovementSummaryOut, tags=["Document Dispatch & Receipt"])
def get_client_document_summary(
    client_id: int,
    db: Session = Depends(get_db),
    current_user: User = Depends(has_role(["Admin", "Partner", "Manager", "Senior Associate", "Associate"]))
):
    """
    Get comprehensive document movement summary for a client.
    Shows dispatch/receipt statistics and trends.
    """
    # Verify client exists
    client = db.query(Client).filter(Client.id == client_id).first()
    if not client:
        raise HTTPException(status_code=404, detail="Client not found")
    
    # Get all dispatches for this client
    dispatches = db.query(DocumentDispatch).filter(DocumentDispatch.client_id == client_id).all()
    
    # Get all receipts for this client
    receipts = db.query(DocumentReceipt).filter(DocumentReceipt.client_id == client_id).all()
    
    # Calculate statistics
    total_dispatched = len(dispatches)
    received_count = len([d for d in dispatches if d.status == "RECEIVED"])
    pending_count = len([d for d in dispatches if d.status != "RECEIVED"])
    
    total_received = len(receipts)
    
    # Document type breakdown
    document_types = {}
    for dispatch in dispatches:
        doc_type = dispatch.document_type
        document_types[doc_type] = document_types.get(doc_type, 0) + 1
    
    # Dispatch method breakdown
    dispatch_methods = {}
    for dispatch in dispatches:
        method = dispatch.dispatch_method
        dispatch_methods[method] = dispatch_methods.get(method, 0) + 1
    
    # Receipt method breakdown
    receipt_methods = {}
    for receipt in receipts:
        method = receipt.receipt_method
        receipt_methods[method] = receipt_methods.get(method, 0) + 1
    
    # Status breakdown
    statuses = {}
    for dispatch in dispatches:
        status = dispatch.status
        statuses[status] = statuses.get(status, 0) + 1
    
    # Last dates
    last_dispatch = max([d.dispatch_date for d in dispatches], default=None)
    last_receipt = max([r.receipt_date for r in receipts], default=None)
    
    return DocumentMovementSummaryOut(
        client_id=client_id,
        client_name=client.client_name,
        total_dispatched=total_dispatched,
        total_received=total_received,
        pending_receipt=pending_count,
        received_documents=received_count,
        document_types=document_types,
        by_dispatch_method=dispatch_methods,
        by_receipt_method=receipt_methods,
        by_status=statuses,
        last_dispatch_date=last_dispatch,
        last_receipt_date=last_receipt
    )


@router.get("/api/v1/documents/tracking", response_model=List[DocumentTrackingOut], tags=["Document Dispatch & Receipt"])
def get_document_tracking(
    status: Optional[str] = Query(None, description="DISPATCHED, IN_TRANSIT, RECEIVED, RETURNED, LOST"),
    days_back: Optional[int] = Query(30),
    db: Session = Depends(get_db),
    current_user: User = Depends(has_role(["Admin", "Partner", "Manager", "Senior Associate", "Associate"]))
):
    """
    Get document tracking information for dispatches.
    Shows dispatch journey: from dispatch to receipt.
    """
    query = db.query(DocumentDispatch)
    
    if status:
        query = query.filter(DocumentDispatch.status == status)
    
    if days_back:
        cutoff_date = datetime.utcnow() - timedelta(days=days_back)
        query = query.filter(DocumentDispatch.dispatch_date >= cutoff_date)
    
    dispatches = query.order_by(desc(DocumentDispatch.dispatch_date)).all()
    
    tracking_list = []
    for dispatch in dispatches:
        client = db.query(Client).filter(Client.id == dispatch.client_id).first()
        prepared_by = db.query(User).filter(User.id == dispatch.prepared_by_user_id).first()
        dispatched_by = db.query(User).filter(User.id == dispatch.dispatched_by_user_id).first()
        received_by = db.query(User).filter(User.id == dispatch.received_by_user_id).first() if dispatch.received_by_user_id else None
        
        # Calculate days in transit
        days_in_transit = None
        if dispatch.actual_receipt_date:
            days_in_transit = (dispatch.actual_receipt_date - dispatch.dispatch_date).days
        
        tracking = DocumentTrackingOut(
            dispatch_id=dispatch.id,
            client_id=dispatch.client_id,
            client_name=client.client_name,
            document_name=dispatch.document_name,
            document_type=dispatch.document_type,
            dispatch_date=dispatch.dispatch_date,
            dispatch_method=dispatch.dispatch_method,
            expected_receipt_date=dispatch.expected_receipt_date,
            actual_receipt_date=dispatch.actual_receipt_date,
            status=dispatch.status,
            prepared_by=prepared_by.email if prepared_by else "Unknown",
            dispatched_by=dispatched_by.email if dispatched_by else "Unknown",
            received_by=received_by.email if received_by else None,
            tracking_number=dispatch.tracking_number,
            days_in_transit=days_in_transit
        )
        tracking_list.append(tracking)
    
    return tracking_list


@router.get("/api/v1/documents/pending-receipt", response_model=List[DocumentDispatchOut], tags=["Document Dispatch & Receipt"])
def get_pending_receipts(
    db: Session = Depends(get_db),
    current_user: User = Depends(has_role(["Admin", "Partner", "Manager", "Senior Associate"]))
):
    """
    Get all dispatches awaiting receipt confirmation.
    Helps track documents in transit.
    """
    dispatches = db.query(DocumentDispatch).filter(
        DocumentDispatch.status.in_(["DISPATCHED", "IN_TRANSIT"])
    ).order_by(desc(DocumentDispatch.dispatch_date)).all()
    
    return dispatches


@router.get("/api/v1/documents/overdue-receipt", response_model=List[DocumentDispatchOut], tags=["Document Dispatch & Receipt"])
def get_overdue_receipts(
    db: Session = Depends(get_db),
    current_user: User = Depends(has_role(["Admin", "Partner", "Manager", "Senior Associate"]))
):
    """
    Get dispatches that are overdue (expected receipt date passed without confirmation).
    """
    now = datetime.utcnow()
    dispatches = db.query(DocumentDispatch).filter(
        and_(
            DocumentDispatch.status.in_(["DISPATCHED", "IN_TRANSIT"]),
            DocumentDispatch.expected_receipt_date < now
        )
    ).order_by(desc(DocumentDispatch.expected_receipt_date)).all()
    
    return dispatches
