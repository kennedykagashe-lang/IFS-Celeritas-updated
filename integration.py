# api/integration.py - External Systems Integration and Security Module
from datetime import datetime, date
from typing import List, Dict, Any, Optional
from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy.orm import Session
from sqlalchemy import func
from pydantic import BaseModel

# Absolute imports
from database import get_db
from models import IntegrationCredential, SecurityAuditLog, User, Engagement, TimeEntry, AuditProcedure, Document
from schemas import CredentialCreate, CredentialOut, ExternalTimeEntrySync, DocumentSyncOut, DocumentSyncMetadata
from security import has_role
from config import settings

router = APIRouter()

# Pydantic schema for receiving procedure updates
class ExternalProcedureSync(BaseModel):
    procedure_id: int
    is_completed: bool
    completion_comment: Optional[str] = None
    # Add a client-side timestamp for conflict resolution
    client_timestamp: datetime

# --- 1. CREDENTIAL MANAGEMENT (Secure Storage) ---

@router.post("/credentials", response_model=CredentialOut, status_code=status.HTTP_201_CREATED)
def store_integration_credential(
    credential_data: CredentialCreate,
    db: Session = Depends(get_db),
    current_user: User = Depends(has_role(["Admin", "Partner"]))
):
    """
    POST /api/v1/integration/credentials - Stores an encrypted key for third-party system integration.
    """
    db_cred = IntegrationCredential(**credential_data.model_dump())
    db.add(db_cred)
    db.commit()
    
    # Log the access/creation of this highly sensitive data
    db_log = SecurityAuditLog(
        user_id=current_user.id,
        event_type="Credential Stored",
        details=f"New credential stored for system: {credential_data.system_name}"
    )
    db.add(db_log)
    db.commit()
    
    return db_cred

# --- 2. DATA SYNCHRONIZATION HOOKS (Automation) ---

@router.post("/sync/time_entries", status_code=status.HTTP_200_OK)
def sync_external_time_entries(
    time_data: List[ExternalTimeEntrySync],
    db: Session = Depends(get_db),
    # NOTE: This endpoint would typically use a separate, non-user API key for external systems
    current_user: User = Depends(has_role(["Admin", "Manager"]))
):
    """
    POST /api/v1/integration/sync/time_entries - Receives time entries from an external system (e.g., a time clock app).
    """
    imported_count = 0
    for entry in time_data:
        user = db.query(User).filter(User.email == entry.user_email).first()
        engagement = db.query(Engagement).filter(Engagement.unique_engagement_code == entry.engagement_code).first()

        if user and engagement:
            db_entry = TimeEntry(
                user_id=user.id,
                engagement_id=engagement.id,
                hours=entry.hours,
                work_date=entry.work_date,
                description=entry.description,
                is_billable=True, # Assuming external system tracks billable status
                is_synced=True
            )
            db.add(db_entry)
            imported_count += 1
            
    db.commit()
    
    db_log = SecurityAuditLog(
        event_type="External Sync Success",
        details=f"Successfully imported {imported_count} of {len(time_data)} time entries from external system."
    )
    db.add(db_log)
    db.commit()
    
    return {"message": f"Time sync complete. Successfully imported {imported_count} entries."}

# --- 3. SECURITY AUDITING LOG (Compliance) ---

@router.get("/security_audit", status_code=status.HTTP_200_OK)
def get_security_audit_log(
    db: Session = Depends(get_db),
    current_user: User = Depends(has_role(["Admin", "Partner"]))
) -> List[Dict[str, Any]]:
    """
    GET /api/v1/integration/security_audit - Retrieves the log of critical security events (credential access, syncs, failed logins).
    """
    logs = db.query(SecurityAuditLog).order_by(SecurityAuditLog.timestamp.desc()).limit(100).all()
    
    # Simple serialization for demonstration
    return [
        {"timestamp": l.timestamp.isoformat(), "user_id": l.user_id, "event_type": l.event_type, "details": l.details}
        for l in logs
    ]

# --- 4. AUDIT PROCEDURE SYNC ---

@router.post("/sync/audit_procedures", status_code=status.HTTP_200_OK)
def sync_external_audit_procedures(
    procedure_data: List[ExternalProcedureSync],
    db: Session = Depends(get_db),
    current_user: User = Depends(has_role(settings.ROLES))
):
    """
    POST /api/v1/integration/sync/audit_procedures - Receives batch updates from mobile clients for audit step completion.
    """
    successful_updates = []
    
    for client_update in procedure_data:
        db_proc = db.query(AuditProcedure).filter(AuditProcedure.id == client_update.procedure_id).first()
        
        if not db_proc:
            # Skip if procedure is not found or deleted on the server
            continue 

        # Simple Conflict Resolution: Server side review trumps client side completion
        if db_proc.review_date is not None:
             # Procedure has already been reviewed/approved on the server. Reject client update.
             continue
        
        # Apply the update
        db_proc.is_completed = client_update.is_completed
        if client_update.is_completed:
            db_proc.completion_date = client_update.client_timestamp
            db_proc.responsible_user_id = current_user.id # Confirm the user
        
        successful_updates.append({"procedure_id": db_proc.id, "server_timestamp": datetime.now().isoformat()})

    db.commit()
    return {"message": f"Successfully synced {len(successful_updates)} audit procedure updates.", "synced_procedures": successful_updates}

# --- NEW: DOCUMENT METADATA SYNCHRONIZATION HOOKS ---

@router.post("/sync/document_metadata", response_model=List[DocumentSyncOut], status_code=status.HTTP_200_OK)
def sync_document_metadata(
    metadata_updates: List[DocumentSyncMetadata],
    db: Session = Depends(get_db),
    current_user: User = Depends(has_role(settings.ROLES))
):
    """
    POST /api/v1/integration/sync/document_metadata
    Receives batch metadata updates (read status, annotations) from mobile clients.
    """
    results: List[Dict] = []
    server_timestamp = datetime.now()
    
    for client_update in metadata_updates:
        doc = db.query(Document).filter(Document.id == client_update.document_id).first()
        
        if not doc:
            results.append({"document_id": client_update.document_id, "server_timestamp": server_timestamp, "message": "Document not found."})
            continue

        # 1. Update Core Statuses
        doc.is_read = client_update.is_read # Assuming is_read is an existing field
        
        # 2. Handle Annotation/Local Edits
        if client_update.client_annotation:
            # IMPORTANT: In a real system, this should trigger an update to a separate
            # Annotation model, not overwrite core document data. For simplicity:
            doc.has_offline_annotations = True
            
        # 3. Update Sync Timestamp (Crucial for the mobile client's next Delta Sync)
        doc.last_mobile_sync = server_timestamp
        
        # 4. Log the sync event (for auditing)
        # log_security_event(db, current_user.id, "Document Metadata Sync", f"Doc ID {doc.id} synced.")

        results.append({"document_id": doc.id, "server_timestamp": server_timestamp, "message": "Metadata successfully applied."})

    db.commit()
    
    return results
