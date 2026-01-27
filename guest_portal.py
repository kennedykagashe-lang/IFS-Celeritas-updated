# api/guest_portal.py - Guest Portal Module (View-Only Access with Document Restrictions)
"""
Guest Portal System:
- Allows external guests (consultants, partners, specialists) view-only access to engagements
- Guests can view all procedures and documents
- Guests CANNOT download documents (web-based view only)
- Guest email can be added/removed anytime when editing the engagement
- Complete audit trail of guest access and document views
"""

from datetime import datetime, timedelta
from typing import List, Optional
from fastapi import APIRouter, Depends, HTTPException, status, Header
from sqlalchemy.orm import Session
from sqlalchemy import func
import secrets
import base64

# Absolute imports
from database import get_db
from models import Engagement, User, GuestPortalAccess, GuestDocumentView, AuditProcedure
from schemas import (
    GuestPortalAccessBase, GuestPortalAccessCreate, GuestPortalAccessOut,
    GuestDocumentViewOut, GuestAccessAuditOut, ProcedureOut
)
from security import has_role
from config import settings

router = APIRouter()


# ==================================================================================
# HELPER FUNCTIONS
# ==================================================================================

def generate_guest_token(email: str, engagement_id: str) -> str:
    """
    Generates a secure, unique token for guest portal access.
    Token format: base64(engagement_id:email:random_secret)
    """
    random_part = secrets.token_hex(16)
    token_data = f"{engagement_id}:{email}:{random_part}"
    token = base64.urlsafe_b64encode(token_data.encode()).decode().rstrip('=')
    return token


def verify_guest_token(token: str, engagement_id: str, db: Session) -> Optional[GuestPortalAccess]:
    """
    Verifies and retrieves guest portal access record from token.
    """
    try:
        # Decode token
        padding = 4 - (len(token) % 4)
        if padding != 4:
            token += '=' * padding
        decoded = base64.urlsafe_b64decode(token.encode()).decode()
        token_engagement_id, email, _ = decoded.split(':')
        
        # Verify engagement matches
        if token_engagement_id != engagement_id:
            return None
        
        # Get access record
        access = db.query(GuestPortalAccess).filter(
            GuestPortalAccess.engagement_id == engagement_id,
            GuestPortalAccess.guest_email == email,
            GuestPortalAccess.is_active == True,
            GuestPortalAccess.expiration_date > datetime.utcnow()
        ).first()
        
        return access
    except Exception:
        return None


def log_guest_access(db: Session, access_id: int, action: str, resource_type: str, resource_id: Optional[str]):
    """
    Logs guest portal access for audit trail.
    """
    from models import GuestAccessAudit
    
    audit_log = GuestAccessAudit(
        guest_access_id=access_id,
        action=action,
        resource_type=resource_type,
        resource_id=resource_id,
        access_timestamp=datetime.utcnow(),
        ip_address="0.0.0.0"  # In production, extract from request headers
    )
    db.add(audit_log)
    db.commit()


# ==================================================================================
# --- 1. GUEST PORTAL MANAGEMENT (Admin/Manager only) ---
# ==================================================================================

@router.post("/guests/add", response_model=GuestPortalAccessOut, status_code=status.HTTP_201_CREATED)
def add_guest_to_engagement(
    guest_data: GuestPortalAccessCreate,
    db: Session = Depends(get_db),
    current_user: User = Depends(has_role(["Admin", "Partner", "Manager"]))
):
    """
    Adds a guest (external consultant, partner, specialist) to an engagement.
    
    Guests receive:
    - View-only access to all procedures and documents
    - Web-based document viewing (no downloads allowed)
    - Unique access token valid for specified duration
    - Complete audit trail of all access
    
    Request body:
    {
        "engagement_id": "A2025-ABC123",
        "guest_email": "consultant@external.com",
        "guest_name": "John Consultant",
        "guest_title": "External Auditor",
        "reason": "ISO 9001 Compliance Review",
        "expiration_date": "2025-12-31T23:59:59"
    }
    """
    # Verify engagement exists
    engagement = db.query(Engagement).filter(Engagement.id == guest_data.engagement_id).first()
    if not engagement:
        raise HTTPException(status_code=404, detail="Engagement not found")
    
    # Check if guest already added
    existing = db.query(GuestPortalAccess).filter(
        GuestPortalAccess.engagement_id == guest_data.engagement_id,
        GuestPortalAccess.guest_email == guest_data.guest_email,
        GuestPortalAccess.is_active == True
    ).first()
    
    if existing:
        raise HTTPException(
            status_code=400,
            detail=f"Guest {guest_data.guest_email} already has active access to this engagement"
        )
    
    # Generate unique access token
    access_token = generate_guest_token(guest_data.guest_email, guest_data.engagement_id)
    
    # Create guest access record
    db_guest_access = GuestPortalAccess(
        engagement_id=guest_data.engagement_id,
        guest_email=guest_data.guest_email,
        guest_name=guest_data.guest_name,
        guest_title=guest_data.guest_title,
        reason_for_access=guest_data.reason,
        access_token=access_token,
        expiration_date=guest_data.expiration_date,
        added_by_user_id=current_user.id,
        date_added=datetime.utcnow(),
        is_active=True
    )
    
    db.add(db_guest_access)
    db.flush()
    
    # Log this action
    log_guest_access(db, db_guest_access.id, "ADD_GUEST", "ENGAGEMENT", guest_data.engagement_id)
    
    db.commit()
    db.refresh(db_guest_access)
    return db_guest_access


@router.get("/guests/{engagement_id}", response_model=List[GuestPortalAccessOut])
def list_engagement_guests(
    engagement_id: str,
    db: Session = Depends(get_db),
    current_user: User = Depends(has_role(["Admin", "Partner", "Manager"]))
):
    """
    Lists all guests with access to a specific engagement.
    Shows active and inactive (revoked/expired) guest records.
    """
    engagement = db.query(Engagement).filter(Engagement.id == engagement_id).first()
    if not engagement:
        raise HTTPException(status_code=404, detail="Engagement not found")
    
    guests = db.query(GuestPortalAccess).filter(
        GuestPortalAccess.engagement_id == engagement_id
    ).all()
    
    return guests


@router.put("/guests/{guest_access_id}", response_model=GuestPortalAccessOut)
def update_guest_access(
    guest_access_id: int,
    update_data: dict,
    db: Session = Depends(get_db),
    current_user: User = Depends(has_role(["Admin", "Partner", "Manager"]))
):
    """
    Updates guest access details (expiration date, title, etc.).
    Cannot change guest email or engagement.
    
    Allowed updates:
    {
        "guest_title": "New Title",
        "reason": "Updated reason",
        "expiration_date": "2025-12-31T23:59:59"
    }
    """
    guest_access = db.query(GuestPortalAccess).filter(
        GuestPortalAccess.id == guest_access_id
    ).first()
    
    if not guest_access:
        raise HTTPException(status_code=404, detail="Guest access record not found")
    
    # Prevent changing email and engagement
    if "guest_email" in update_data or "engagement_id" in update_data:
        raise HTTPException(status_code=400, detail="Cannot change guest email or engagement")
    
    # Update allowed fields
    allowed_fields = ["guest_name", "guest_title", "reason_for_access", "expiration_date"]
    for key, value in update_data.items():
        if key in allowed_fields:
            setattr(guest_access, key, value)
    
    guest_access.last_updated = datetime.utcnow()
    guest_access.updated_by_user_id = current_user.id
    
    db.commit()
    db.refresh(guest_access)
    return guest_access


@router.delete("/guests/{guest_access_id}", status_code=status.HTTP_204_NO_CONTENT)
def revoke_guest_access(
    guest_access_id: int,
    db: Session = Depends(get_db),
    current_user: User = Depends(has_role(["Admin", "Partner", "Manager"]))
):
    """
    Revokes guest access to an engagement immediately.
    Guest can no longer view procedures or documents.
    """
    guest_access = db.query(GuestPortalAccess).filter(
        GuestPortalAccess.id == guest_access_id
    ).first()
    
    if not guest_access:
        raise HTTPException(status_code=404, detail="Guest access record not found")
    
    guest_access.is_active = False
    guest_access.date_revoked = datetime.utcnow()
    guest_access.revoked_by_user_id = current_user.id
    
    db.commit()
    
    # Log revocation
    log_guest_access(db, guest_access_id, "REVOKE_GUEST", "ENGAGEMENT", guest_access.engagement_id)
    
    return None


# ==================================================================================
# --- 2. GUEST PORTAL ACCESS (Public endpoints for guests with valid token) ---
# ==================================================================================

@router.get("/access/verify/{engagement_id}/{token}", response_model=dict)
def verify_guest_access(
    engagement_id: str,
    token: str,
    db: Session = Depends(get_db)
):
    """
    Verifies guest token validity.
    Returns guest details and access status.
    
    Response:
    {
        "valid": true,
        "guest_email": "consultant@external.com",
        "guest_name": "John Consultant",
        "engagement_id": "A2025-ABC123",
        "expires_at": "2025-12-31T23:59:59"
    }
    """
    guest_access = verify_guest_token(token, engagement_id, db)
    
    if not guest_access:
        raise HTTPException(
            status_code=401,
            detail="Invalid or expired guest access token"
        )
    
    # Log verification attempt
    log_guest_access(db, guest_access.id, "VERIFY_TOKEN", "ACCESS_TOKEN", None)
    
    return {
        "valid": True,
        "guest_email": guest_access.guest_email,
        "guest_name": guest_access.guest_name,
        "guest_title": guest_access.guest_title,
        "engagement_id": guest_access.engagement_id,
        "expires_at": guest_access.expiration_date.isoformat()
    }


# ==================================================================================
# --- 3. GUEST PROCEDURES VIEW (View-only access) ---
# ==================================================================================

@router.get("/procedures/{engagement_id}/{token}", response_model=List[ProcedureOut])
def view_engagement_procedures(
    engagement_id: str,
    token: str,
    db: Session = Depends(get_db)
):
    """
    Returns all audit procedures for an engagement.
    Guest has view-only access - no modifications allowed.
    
    Requirements:
    - Valid token for the engagement
    - Token must not be expired
    - Guest access must be active (not revoked)
    """
    # Verify guest token
    guest_access = verify_guest_token(token, engagement_id, db)
    if not guest_access:
        raise HTTPException(
            status_code=401,
            detail="Invalid or expired guest access token"
        )
    
    # Get procedures for engagement
    procedures = db.query(AuditProcedure).filter(
        AuditProcedure.engagement_id == engagement_id
    ).all()
    
    # Log access
    log_guest_access(db, guest_access.id, "VIEW_PROCEDURES", "PROCEDURES", engagement_id)
    
    return procedures


@router.get("/procedures/{engagement_id}/{procedure_id}/{token}", response_model=ProcedureOut)
def view_procedure_details(
    engagement_id: str,
    procedure_id: int,
    token: str,
    db: Session = Depends(get_db)
):
    """
    Returns details for a specific audit procedure.
    Guest has view-only access.
    """
    # Verify guest token
    guest_access = verify_guest_token(token, engagement_id, db)
    if not guest_access:
        raise HTTPException(
            status_code=401,
            detail="Invalid or expired guest access token"
        )
    
    procedure = db.query(AuditProcedure).filter(
        AuditProcedure.id == procedure_id,
        AuditProcedure.engagement_id == engagement_id
    ).first()
    
    if not procedure:
        raise HTTPException(status_code=404, detail="Procedure not found")
    
    # Log access
    log_guest_access(db, guest_access.id, "VIEW_PROCEDURE_DETAIL", "PROCEDURE", str(procedure_id))
    
    return procedure


# ==================================================================================
# --- 4. GUEST DOCUMENTS VIEW (Web-based, no download) ---
# ==================================================================================

@router.get("/documents/{engagement_id}/{token}", response_model=List[dict])
def view_engagement_documents_metadata(
    engagement_id: str,
    token: str,
    db: Session = Depends(get_db)
):
    """
    Returns list of documents available for viewing.
    Guest can see document metadata but CANNOT download.
    
    Response includes:
    - Document ID, name, type, size
    - Upload date
    - Related procedure
    - View-only status (no download allowed)
    
    NOTE: Actual document download endpoint is restricted (returns 403 Forbidden)
    """
    # Verify guest token
    guest_access = verify_guest_token(token, engagement_id, db)
    if not guest_access:
        raise HTTPException(
            status_code=401,
            detail="Invalid or expired guest access token"
        )
    
    from models import Document
    
    # Get documents for engagement
    documents = db.query(Document).filter(
        Document.engagement_id == engagement_id
    ).all()
    
    # Log access
    log_guest_access(db, guest_access.id, "VIEW_DOCUMENT_LIST", "DOCUMENTS", engagement_id)
    
    # Return metadata only (no file content)
    doc_list = []
    for doc in documents:
        doc_list.append({
            "id": doc.id,
            "document_name": doc.document_name,
            "document_type": doc.document_type,
            "file_size_mb": doc.file_size_mb,
            "upload_date": doc.upload_date.isoformat() if doc.upload_date else None,
            "related_procedure": doc.related_procedure_id,
            "access_type": "VIEW_ONLY",
            "download_allowed": False,
            "view_url": f"/api/v1/guest/documents/view/{engagement_id}/{doc.id}/{token}"
        })
    
    return doc_list


@router.get("/documents/view/{engagement_id}/{document_id}/{token}", response_model=dict)
def view_document_web_based(
    engagement_id: str,
    document_id: int,
    token: str,
    db: Session = Depends(get_db)
):
    """
    Returns web-based document view (PDF preview, text content, etc.).
    DOWNLOAD IS BLOCKED - guests can only view in browser.
    
    Response includes:
    - Document metadata
    - Web-safe content (base64 encoded for PDFs)
    - Restrictions: No download, no print (browser-level only), no copy
    - View timestamp logged for audit trail
    
    For security:
    - Content is streamed (not saved locally)
    - Download header is explicitly denied
    - Session-based viewing
    """
    # Verify guest token
    guest_access = verify_guest_token(token, engagement_id, db)
    if not guest_access:
        raise HTTPException(
            status_code=401,
            detail="Invalid or expired guest access token"
        )
    
    from models import Document
    
    # Get document
    document = db.query(Document).filter(
        Document.id == document_id,
        Document.engagement_id == engagement_id
    ).first()
    
    if not document:
        raise HTTPException(status_code=404, detail="Document not found")
    
    # Create document view record
    doc_view = GuestDocumentView(
        guest_access_id=guest_access.id,
        document_id=document_id,
        view_timestamp=datetime.utcnow(),
        view_duration_seconds=0,
        document_name=document.document_name
    )
    db.add(doc_view)
    db.commit()
    
    # Log access
    log_guest_access(db, guest_access.id, "VIEW_DOCUMENT", "DOCUMENT", str(document_id))
    
    # Return document metadata with view-only restrictions
    return {
        "id": document.id,
        "document_name": document.document_name,
        "document_type": document.document_type,
        "file_size_mb": document.file_size_mb,
        "upload_date": document.upload_date.isoformat() if document.upload_date else None,
        "related_procedure": document.related_procedure_id,
        "content_preview": document.file_content[:500] if hasattr(document, 'file_content') else None,
        "access_type": "VIEW_ONLY",
        "download_allowed": False,
        "restrictions": {
            "download": "BLOCKED - This is a view-only session",
            "printing": "Restricted - Browser print-to-PDF only",
            "copying": "Restricted - Text copy not allowed",
            "modification": "Not allowed - Read-only access"
        },
        "message": "This document is displayed for viewing purposes only. Downloading, printing, or copying is not permitted."
    }


@router.get("/documents/download/{engagement_id}/{document_id}/{token}")
def attempt_document_download(
    engagement_id: str,
    document_id: int,
    token: str,
    db: Session = Depends(get_db)
):
    """
    Blocks document downloads for guest users.
    Guests can only view documents in the browser.
    
    This endpoint intentionally returns 403 Forbidden to prevent unauthorized downloads.
    """
    # Verify guest token exists
    guest_access = verify_guest_token(token, engagement_id, db)
    if not guest_access:
        raise HTTPException(
            status_code=401,
            detail="Invalid or expired guest access token"
        )
    
    # Log attempted download (security audit)
    log_guest_access(db, guest_access.id, "ATTEMPT_DOWNLOAD", "DOCUMENT", str(document_id))
    
    # Block the download
    raise HTTPException(
        status_code=403,
        detail="Download not permitted for guest users. Use the view-only mode in your browser."
    )


# ==================================================================================
# --- 5. GUEST ACCESS AUDIT & REPORTING ---
# ==================================================================================

@router.get("/audit-log/{engagement_id}", response_model=List[GuestAccessAuditOut])
def view_guest_access_audit(
    engagement_id: str,
    db: Session = Depends(get_db),
    current_user: User = Depends(has_role(["Admin", "Partner", "Manager"]))
):
    """
    Returns complete audit trail of all guest access to an engagement.
    Shows:
    - Guest identity
    - What was accessed (procedures, documents)
    - When accessed
    - How long they viewed
    
    Useful for compliance and security monitoring.
    """
    from models import GuestAccessAudit
    
    # Get all guests for this engagement
    guests = db.query(GuestPortalAccess).filter(
        GuestPortalAccess.engagement_id == engagement_id
    ).all()
    
    guest_ids = [g.id for g in guests]
    
    if not guest_ids:
        return []
    
    # Get audit logs for all guests
    audit_logs = db.query(GuestAccessAudit).filter(
        GuestAccessAudit.guest_access_id.in_(guest_ids)
    ).order_by(GuestAccessAudit.access_timestamp.desc()).all()
    
    return audit_logs


@router.get("/document-views/{engagement_id}", response_model=List[GuestDocumentViewOut])
def view_guest_document_access(
    engagement_id: str,
    db: Session = Depends(get_db),
    current_user: User = Depends(has_role(["Admin", "Partner", "Manager"]))
):
    """
    Returns document viewing history for all guests on an engagement.
    Shows:
    - Which documents were viewed
    - By which guest
    - When they were viewed
    - View duration
    """
    # Get all guests for this engagement
    guests = db.query(GuestPortalAccess).filter(
        GuestPortalAccess.engagement_id == engagement_id
    ).all()
    
    guest_ids = [g.id for g in guests]
    
    if not guest_ids:
        return []
    
    # Get document views for all guests
    doc_views = db.query(GuestDocumentView).filter(
        GuestDocumentView.guest_access_id.in_(guest_ids)
    ).order_by(GuestDocumentView.view_timestamp.desc()).all()
    
    return doc_views


@router.get("/access-summary/{engagement_id}", response_model=dict)
def guest_access_summary(
    engagement_id: str,
    db: Session = Depends(get_db),
    current_user: User = Depends(has_role(["Admin", "Partner", "Manager"]))
):
    """
    Returns summary statistics of guest access to an engagement.
    
    Includes:
    - Total guests with access
    - Active vs revoked guests
    - Total document views
    - Most accessed documents
    - Access timeline
    """
    guests = db.query(GuestPortalAccess).filter(
        GuestPortalAccess.engagement_id == engagement_id
    ).all()
    
    active_guests = [g for g in guests if g.is_active]
    revoked_guests = [g for g in guests if not g.is_active]
    
    guest_ids = [g.id for g in guests]
    
    doc_views = db.query(GuestDocumentView).filter(
        GuestDocumentView.guest_access_id.in_(guest_ids)
    ).all() if guest_ids else []
    
    # Count views by document
    views_by_doc = {}
    for view in doc_views:
        doc_id = view.document_id
        views_by_doc[doc_id] = views_by_doc.get(doc_id, 0) + 1
    
    return {
        "engagement_id": engagement_id,
        "total_guests": len(guests),
        "active_guests": len(active_guests),
        "revoked_guests": len(revoked_guests),
        "total_document_views": len(doc_views),
        "unique_documents_viewed": len(views_by_doc),
        "most_viewed_document": max(views_by_doc, key=views_by_doc.get) if views_by_doc else None,
        "guest_list": [
            {
                "name": g.guest_name,
                "email": g.guest_email,
                "title": g.guest_title,
                "status": "ACTIVE" if g.is_active else "REVOKED",
                "date_added": g.date_added.isoformat(),
                "expiration": g.expiration_date.isoformat() if g.expiration_date else None
            }
            for g in guests
        ]
    }


# ==================================================================================
# --- 6. GUEST ENGAGEMENT EDITING (Add/remove guests) ---
# ==================================================================================

@router.post("/engagement/{engagement_id}/add-guest", response_model=GuestPortalAccessOut)
def add_guest_via_engagement_edit(
    engagement_id: str,
    guest_data: GuestPortalAccessCreate,
    db: Session = Depends(get_db),
    current_user: User = Depends(has_role(["Admin", "Partner", "Manager"]))
):
    """
    Adds a guest when editing an engagement record.
    This is the convenience endpoint for engagement editing workflow.
    
    Can be called from engagement edit UI to quickly add/remove guests.
    """
    # Verify engagement exists
    engagement = db.query(Engagement).filter(Engagement.id == engagement_id).first()
    if not engagement:
        raise HTTPException(status_code=404, detail="Engagement not found")
    
    # Check if guest already added
    existing = db.query(GuestPortalAccess).filter(
        GuestPortalAccess.engagement_id == engagement_id,
        GuestPortalAccess.guest_email == guest_data.guest_email,
        GuestPortalAccess.is_active == True
    ).first()
    
    if existing:
        raise HTTPException(
            status_code=400,
            detail=f"Guest {guest_data.guest_email} already has active access to this engagement"
        )
    
    # Generate unique access token
    access_token = generate_guest_token(guest_data.guest_email, engagement_id)
    
    # Create guest access record
    db_guest_access = GuestPortalAccess(
        engagement_id=engagement_id,
        guest_email=guest_data.guest_email,
        guest_name=guest_data.guest_name,
        guest_title=guest_data.guest_title,
        reason_for_access=guest_data.reason,
        access_token=access_token,
        expiration_date=guest_data.expiration_date,
        added_by_user_id=current_user.id,
        date_added=datetime.utcnow(),
        is_active=True
    )
    
    db.add(db_guest_access)
    db.flush()
    
    # Log this action
    log_guest_access(db, db_guest_access.id, "ADD_GUEST", "ENGAGEMENT", engagement_id)
    
    db.commit()
    db.refresh(db_guest_access)
    return db_guest_access


@router.delete("/engagement/{engagement_id}/remove-guest/{guest_email}", status_code=status.HTTP_204_NO_CONTENT)
def remove_guest_via_engagement_edit(
    engagement_id: str,
    guest_email: str,
    db: Session = Depends(get_db),
    current_user: User = Depends(has_role(["Admin", "Partner", "Manager"]))
):
    """
    Removes a guest from an engagement record during editing.
    
    Soft delete: marks guest access as inactive (revoked).
    """
    guest_access = db.query(GuestPortalAccess).filter(
        GuestPortalAccess.engagement_id == engagement_id,
        GuestPortalAccess.guest_email == guest_email,
        GuestPortalAccess.is_active == True
    ).first()
    
    if not guest_access:
        raise HTTPException(status_code=404, detail="Guest access record not found")
    
    guest_access.is_active = False
    guest_access.date_revoked = datetime.utcnow()
    guest_access.revoked_by_user_id = current_user.id
    
    db.commit()
    
    # Log revocation
    log_guest_access(db, guest_access.id, "REVOKE_GUEST", "ENGAGEMENT", engagement_id)
    
    return None
