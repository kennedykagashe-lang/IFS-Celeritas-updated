# office_management.py - Office Management System Router
# Handles document scanning, sharing, task management, and AI reminders
# Foundation for complete office operations tracking

from fastapi import APIRouter, Depends, HTTPException, Query
from sqlalchemy.orm import Session
from sqlalchemy import func, and_, or_, desc
from datetime import datetime, timedelta
from typing import List, Optional
from models import (
    DocumentScan, DocumentShare, OfficeManagementTask, AIReminder,
    OfficeOperationMetrics, DocumentReceipt, Client, Engagement, User
)
from schemas import (
    DocumentScanCreate, DocumentScanUpdate, DocumentScanOut,
    DocumentShareCreate, DocumentShareUpdate, DocumentShareOut,
    OfficeManagementTaskCreate, OfficeManagementTaskUpdate, OfficeManagementTaskOut,
    AIReminderCreate, AIReminderUpdate, AIReminderOut,
    OfficeOperationMetricsOut,
    DocumentScanListOut, TaskSummaryOut, LateResponseAlertOut,
    OfficeManagementDashboardOut
)
from database import get_db
from security import has_role

router = APIRouter(
    prefix="/api/v1/office-management",
    tags=["Office Management"],
    responses={404: {"description": "Not found"}}
)

# ============================================================================
# DOCUMENT SCANNING ENDPOINTS
# ============================================================================

@router.post("/scans", response_model=DocumentScanOut)
def create_document_scan(
    scan: DocumentScanCreate,
    db: Session = Depends(get_db),
    current_user: User = Depends(has_role(["Partner", "Manager", "Senior Associate", "Associate"]))
):
    """
    Create a new document scan record.
    Records when a received document is scanned by a team member.
    
    Args:
        scan: DocumentScanCreate with receipt_id, client_id, and scan details
        
    Returns:
        DocumentScanOut with scan record details and metadata
        
    Raises:
        HTTPException 404: If receipt, client, or engagement not found
    """
    # Validate receipt exists
    receipt = db.query(DocumentReceipt).filter(DocumentReceipt.id == scan.receipt_id).first()
    if not receipt:
        raise HTTPException(status_code=404, detail="Document receipt not found")
    
    # Validate client exists
    client = db.query(Client).filter(Client.id == scan.client_id).first()
    if not client:
        raise HTTPException(status_code=404, detail="Client not found")
    
    # Validate engagement if provided
    if scan.engagement_id:
        engagement = db.query(Engagement).filter(Engagement.id == scan.engagement_id).first()
        if not engagement:
            raise HTTPException(status_code=404, detail="Engagement not found")
    
    # Create scan record
    db_scan = DocumentScan(
        receipt_id=scan.receipt_id,
        client_id=scan.client_id,
        engagement_id=scan.engagement_id,
        scanned_by_user_id=scan.scanned_by_user_id,
        document_name=scan.document_name,
        document_type=scan.document_type,
        document_description=scan.document_description,
        scan_quality=scan.scan_quality,
        page_count=scan.page_count,
        file_size_mb=scan.file_size_mb,
        scan_file_url=scan.scan_file_url,
        thumbnail_url=scan.thumbnail_url,
        ocr_enabled=scan.ocr_enabled,
        metadata_extracted=scan.metadata_extracted,
        extracted_text=scan.extracted_text,
        scanning_notes=scan.scanning_notes,
        status="SCANNED"
    )
    
    db.add(db_scan)
    db.commit()
    db.refresh(db_scan)
    
    return db_scan


@router.get("/scans", response_model=List[DocumentScanOut])
def list_document_scans(
    client_id: Optional[int] = Query(None),
    engagement_id: Optional[str] = Query(None),
    status: Optional[str] = Query(None),
    skip: int = Query(0, ge=0),
    limit: int = Query(50, ge=1, le=100),
    db: Session = Depends(get_db),
    current_user: User = Depends(has_role(["Partner", "Manager", "Senior Associate", "Associate", "Support Staff"]))
):
    """
    List document scans with optional filtering.
    
    Args:
        client_id: Filter by client ID
        engagement_id: Filter by engagement ID
        status: Filter by scan status
        skip: Number of records to skip
        limit: Maximum records to return
        
    Returns:
        List of DocumentScanOut records
    """
    query = db.query(DocumentScan)
    
    if client_id:
        query = query.filter(DocumentScan.client_id == client_id)
    
    if engagement_id:
        query = query.filter(DocumentScan.engagement_id == engagement_id)
    
    if status:
        query = query.filter(DocumentScan.status == status)
    
    scans = query.order_by(desc(DocumentScan.scan_date)).offset(skip).limit(limit).all()
    return scans


@router.get("/scans/{scan_id}", response_model=DocumentScanOut)
def get_document_scan(
    scan_id: int,
    db: Session = Depends(get_db),
    current_user: User = Depends(has_role(["Partner", "Manager", "Senior Associate", "Associate", "Support Staff"]))
):
    """
    Get detailed information about a document scan.
    
    Args:
        scan_id: ID of the scan to retrieve
        
    Returns:
        DocumentScanOut with complete scan details
        
    Raises:
        HTTPException 404: If scan not found
    """
    scan = db.query(DocumentScan).filter(DocumentScan.id == scan_id).first()
    if not scan:
        raise HTTPException(status_code=404, detail="Document scan not found")
    
    return scan


@router.put("/scans/{scan_id}", response_model=DocumentScanOut)
def update_document_scan(
    scan_id: int,
    update: DocumentScanUpdate,
    db: Session = Depends(get_db),
    current_user: User = Depends(has_role(["Partner", "Manager", "Senior Associate", "Associate"]))
):
    """
    Update a document scan record.
    
    Args:
        scan_id: ID of the scan to update
        update: DocumentScanUpdate with fields to update
        
    Returns:
        Updated DocumentScanOut
        
    Raises:
        HTTPException 404: If scan not found
    """
    scan = db.query(DocumentScan).filter(DocumentScan.id == scan_id).first()
    if not scan:
        raise HTTPException(status_code=404, detail="Document scan not found")
    
    update_data = update.dict(exclude_unset=True)
    for field, value in update_data.items():
        setattr(scan, field, value)
    
    scan.updated_at = datetime.utcnow()
    db.commit()
    db.refresh(scan)
    
    return scan


# ============================================================================
# DOCUMENT SHARING ENDPOINTS
# ============================================================================

@router.post("/shares", response_model=DocumentShareOut)
def create_document_share(
    share: DocumentShareCreate,
    db: Session = Depends(get_db),
    current_user: User = Depends(has_role(["Partner", "Manager", "Senior Associate"]))
):
    """
    Share a scanned document with a team member.
    Creates task for the recipient with response expectations.
    
    Args:
        share: DocumentShareCreate with scan_id, shared_with_user_id, and task details
        
    Returns:
        DocumentShareOut with share details and tracking info
        
    Raises:
        HTTPException 404: If scan, receipt, or users not found
        HTTPException 400: If share validation fails
    """
    # Validate scan exists
    scan = db.query(DocumentScan).filter(DocumentScan.id == share.scan_id).first()
    if not scan:
        raise HTTPException(status_code=404, detail="Document scan not found")
    
    # Validate receipt exists
    receipt = db.query(DocumentReceipt).filter(DocumentReceipt.id == share.receipt_id).first()
    if not receipt:
        raise HTTPException(status_code=404, detail="Document receipt not found")
    
    # Validate users exist
    shared_with = db.query(User).filter(User.id == share.shared_with_user_id).first()
    if not shared_with:
        raise HTTPException(status_code=404, detail="Recipient user not found")
    
    shared_by = db.query(User).filter(User.id == share.shared_by_user_id).first()
    if not shared_by:
        raise HTTPException(status_code=404, detail="Sharing user not found")
    
    # Calculate expected response date if hours provided
    expected_response_date = share.expected_response_date
    if share.expected_response_time_hours and not expected_response_date:
        expected_response_date = datetime.utcnow() + timedelta(hours=share.expected_response_time_hours)
    
    # Create share record
    db_share = DocumentShare(
        scan_id=share.scan_id,
        receipt_id=share.receipt_id,
        client_id=share.client_id,
        engagement_id=share.engagement_id,
        shared_date=datetime.utcnow(),
        shared_by_user_id=share.shared_by_user_id,
        shared_with_user_id=share.shared_with_user_id,
        document_name=share.document_name,
        document_type=share.document_type,
        client_name=share.client_name,
        engagement_code=share.engagement_code,
        expected_response_date=expected_response_date,
        expected_response_time_hours=share.expected_response_time_hours,
        task_description=share.task_description,
        task_priority=share.task_priority,
        task_category=share.task_category,
        status="SHARED"
    )
    
    db.add(db_share)
    db.commit()
    db.refresh(db_share)
    
    return db_share


@router.get("/shares", response_model=List[DocumentShareOut])
def list_document_shares(
    client_id: Optional[int] = Query(None),
    status: Optional[str] = Query(None),
    shared_with_user_id: Optional[int] = Query(None),
    engagement_code: Optional[str] = Query(None),
    skip: int = Query(0, ge=0),
    limit: int = Query(50, ge=1, le=100),
    db: Session = Depends(get_db),
    current_user: User = Depends(has_role(["Partner", "Manager", "Senior Associate", "Associate", "Support Staff"]))
):
    """
    List document shares with optional filtering.
    
    Args:
        client_id: Filter by client
        status: Filter by share status
        shared_with_user_id: Filter by recipient
        engagement_code: Filter by engagement code
        skip: Number of records to skip
        limit: Maximum records to return
        
    Returns:
        List of DocumentShareOut records
    """
    query = db.query(DocumentShare)
    
    if client_id:
        query = query.filter(DocumentShare.client_id == client_id)
    
    if status:
        query = query.filter(DocumentShare.status == status)
    
    if shared_with_user_id:
        query = query.filter(DocumentShare.shared_with_user_id == shared_with_user_id)
    
    if engagement_code:
        query = query.filter(DocumentShare.engagement_code == engagement_code)
    
    shares = query.order_by(desc(DocumentShare.shared_date)).offset(skip).limit(limit).all()
    return shares


@router.get("/shares/{share_id}", response_model=DocumentShareOut)
def get_document_share(
    share_id: int,
    db: Session = Depends(get_db),
    current_user: User = Depends(has_role(["Partner", "Manager", "Senior Associate", "Associate", "Support Staff"]))
):
    """
    Get detailed information about a document share.
    
    Args:
        share_id: ID of the share to retrieve
        
    Returns:
        DocumentShareOut with complete share details
        
    Raises:
        HTTPException 404: If share not found
    """
    share = db.query(DocumentShare).filter(DocumentShare.id == share_id).first()
    if not share:
        raise HTTPException(status_code=404, detail="Document share not found")
    
    return share


@router.put("/shares/{share_id}", response_model=DocumentShareOut)
def update_document_share(
    share_id: int,
    update: DocumentShareUpdate,
    db: Session = Depends(get_db),
    current_user: User = Depends(has_role(["Partner", "Manager", "Senior Associate", "Associate"]))
):
    """
    Update a document share record.
    Can update status, response details, and completion info.
    
    Args:
        share_id: ID of the share to update
        update: DocumentShareUpdate with fields to update
        
    Returns:
        Updated DocumentShareOut
        
    Raises:
        HTTPException 404: If share not found
    """
    share = db.query(DocumentShare).filter(DocumentShare.id == share_id).first()
    if not share:
        raise HTTPException(status_code=404, detail="Document share not found")
    
    update_data = update.dict(exclude_unset=True)
    for field, value in update_data.items():
        setattr(share, field, value)
    
    # Auto-calculate response time if response date provided
    if "response_date" in update_data and update_data["response_date"]:
        if share.expected_response_date:
            time_diff = update_data["response_date"] - share.expected_response_date
            share.time_to_response_hours = time_diff.total_seconds() / 3600
            share.response_was_late = time_diff.total_seconds() > 0
    
    share.updated_at = datetime.utcnow()
    share.updated_by_user_id = current_user.id
    db.commit()
    db.refresh(share)
    
    return share


@router.post("/shares/{share_id}/acknowledge")
def acknowledge_document_share(
    share_id: int,
    acknowledgement_notes: Optional[str] = Query(None),
    db: Session = Depends(get_db),
    current_user: User = Depends(has_role(["Partner", "Manager", "Senior Associate", "Associate"]))
):
    """
    Acknowledge receipt of a shared document.
    Team member confirms they received and understood the task.
    
    Args:
        share_id: ID of the share to acknowledge
        acknowledgement_notes: Optional notes from recipient
        
    Returns:
        Updated DocumentShareOut with acknowledgement details
        
    Raises:
        HTTPException 404: If share not found
    """
    share = db.query(DocumentShare).filter(DocumentShare.id == share_id).first()
    if not share:
        raise HTTPException(status_code=404, detail="Document share not found")
    
    share.status = "ACKNOWLEDGED"
    share.acknowledgement_date = datetime.utcnow()
    share.acknowledgement_notes = acknowledgement_notes
    share.updated_at = datetime.utcnow()
    share.updated_by_user_id = current_user.id
    
    db.commit()
    db.refresh(share)
    
    return share


# ============================================================================
# TASK MANAGEMENT ENDPOINTS
# ============================================================================

@router.post("/tasks", response_model=OfficeManagementTaskOut)
def create_office_management_task(
    task: OfficeManagementTaskCreate,
    db: Session = Depends(get_db),
    current_user: User = Depends(has_role(["Partner", "Manager"]))
):
    """
    Create a new office management task.
    Tasks track daily operations and document-related work.
    
    Args:
        task: OfficeManagementTaskCreate with task details and assignment
        
    Returns:
        OfficeManagementTaskOut with task record and tracking info
        
    Raises:
        HTTPException 404: If assigned_to user not found
        HTTPException 400: If task validation fails
    """
    # Validate assignee exists
    assignee = db.query(User).filter(User.id == task.assigned_to_user_id).first()
    if not assignee:
        raise HTTPException(status_code=404, detail="Assigned user not found")
    
    # Validate share if provided
    if task.share_id:
        share = db.query(DocumentShare).filter(DocumentShare.id == task.share_id).first()
        if not share:
            raise HTTPException(status_code=404, detail="Document share not found")
    
    # Generate task code
    task_count = db.query(OfficeManagementTask).count() + 1
    task_code = f"TASK-{datetime.utcnow().year}-{task_count:05d}"
    
    # Create task record
    db_task = OfficeManagementTask(
        share_id=task.share_id,
        client_id=task.client_id,
        engagement_id=task.engagement_id,
        task_code=task_code,
        task_type=task.task_type,
        task_title=task.task_title,
        task_description=task.task_description,
        assigned_to_user_id=task.assigned_to_user_id,
        assigned_by_user_id=task.assigned_by_user_id,
        start_date=task.start_date,
        due_date=task.due_date,
        estimated_hours=task.estimated_hours,
        priority=task.priority,
        is_urgent=task.is_urgent,
        urgency_reason=task.urgency_reason,
        tags=task.tags,
        department=task.department,
        status="ASSIGNED"
    )
    
    db.add(db_task)
    db.commit()
    db.refresh(db_task)
    
    return db_task


@router.get("/tasks", response_model=List[OfficeManagementTaskOut])
def list_office_management_tasks(
    assigned_to_user_id: Optional[int] = Query(None),
    status: Optional[str] = Query(None),
    priority: Optional[str] = Query(None),
    task_type: Optional[str] = Query(None),
    engagement_id: Optional[str] = Query(None),
    show_overdue: Optional[bool] = Query(None),
    skip: int = Query(0, ge=0),
    limit: int = Query(50, ge=1, le=100),
    db: Session = Depends(get_db),
    current_user: User = Depends(has_role(["Partner", "Manager", "Senior Associate", "Associate", "Support Staff"]))
):
    """
    List office management tasks with optional filtering.
    
    Args:
        assigned_to_user_id: Filter by assignee
        status: Filter by task status
        priority: Filter by priority level
        task_type: Filter by task type
        engagement_id: Filter by engagement
        show_overdue: Show only overdue tasks if True
        skip: Number of records to skip
        limit: Maximum records to return
        
    Returns:
        List of OfficeManagementTaskOut records
    """
    query = db.query(OfficeManagementTask)
    
    if assigned_to_user_id:
        query = query.filter(OfficeManagementTask.assigned_to_user_id == assigned_to_user_id)
    
    if status:
        query = query.filter(OfficeManagementTask.status == status)
    
    if priority:
        query = query.filter(OfficeManagementTask.priority == priority)
    
    if task_type:
        query = query.filter(OfficeManagementTask.task_type == task_type)
    
    if engagement_id:
        query = query.filter(OfficeManagementTask.engagement_id == engagement_id)
    
    if show_overdue:
        query = query.filter(
            and_(
                OfficeManagementTask.due_date < datetime.utcnow(),
                OfficeManagementTask.status != "COMPLETED"
            )
        )
    
    tasks = query.order_by(
        OfficeManagementTask.priority.desc(),
        OfficeManagementTask.due_date
    ).offset(skip).limit(limit).all()
    
    return tasks


@router.get("/tasks/{task_id}", response_model=OfficeManagementTaskOut)
def get_office_management_task(
    task_id: int,
    db: Session = Depends(get_db),
    current_user: User = Depends(has_role(["Partner", "Manager", "Senior Associate", "Associate", "Support Staff"]))
):
    """
    Get detailed information about an office management task.
    
    Args:
        task_id: ID of the task to retrieve
        
    Returns:
        OfficeManagementTaskOut with complete task details
        
    Raises:
        HTTPException 404: If task not found
    """
    task = db.query(OfficeManagementTask).filter(OfficeManagementTask.id == task_id).first()
    if not task:
        raise HTTPException(status_code=404, detail="Office management task not found")
    
    return task


@router.put("/tasks/{task_id}", response_model=OfficeManagementTaskOut)
def update_office_management_task(
    task_id: int,
    update: OfficeManagementTaskUpdate,
    db: Session = Depends(get_db),
    current_user: User = Depends(has_role(["Partner", "Manager", "Senior Associate", "Associate"]))
):
    """
    Update an office management task.
    
    Args:
        task_id: ID of the task to update
        update: OfficeManagementTaskUpdate with fields to update
        
    Returns:
        Updated OfficeManagementTaskOut
        
    Raises:
        HTTPException 404: If task not found
        HTTPException 400: If progress_percentage is invalid
    """
    task = db.query(OfficeManagementTask).filter(OfficeManagementTask.id == task_id).first()
    if not task:
        raise HTTPException(status_code=404, detail="Office management task not found")
    
    update_data = update.dict(exclude_unset=True)
    
    # Validate progress percentage
    if "progress_percentage" in update_data:
        if not (0 <= update_data["progress_percentage"] <= 100):
            raise HTTPException(status_code=400, detail="Progress percentage must be between 0 and 100")
    
    for field, value in update_data.items():
        setattr(task, field, value)
    
    # Auto-track when status changes
    if "status" in update_data:
        task.status_last_changed = datetime.utcnow()
        if update_data["status"] == "COMPLETED":
            task.completion_date = datetime.utcnow()
            task.progress_percentage = 100
    
    task.updated_at = datetime.utcnow()
    db.commit()
    db.refresh(task)
    
    return task


@router.post("/tasks/{task_id}/complete")
def complete_office_management_task(
    task_id: int,
    completion_notes: Optional[str] = Query(None),
    actual_hours: Optional[float] = Query(None),
    db: Session = Depends(get_db),
    current_user: User = Depends(has_role(["Partner", "Manager", "Senior Associate", "Associate"]))
):
    """
    Mark an office management task as complete.
    
    Args:
        task_id: ID of the task to complete
        completion_notes: Optional notes about completion
        actual_hours: Actual hours spent on task
        
    Returns:
        Updated OfficeManagementTaskOut
        
    Raises:
        HTTPException 404: If task not found
    """
    task = db.query(OfficeManagementTask).filter(OfficeManagementTask.id == task_id).first()
    if not task:
        raise HTTPException(status_code=404, detail="Office management task not found")
    
    task.status = "COMPLETED"
    task.completion_date = datetime.utcnow()
    task.completion_notes = completion_notes
    task.actual_hours = actual_hours
    task.progress_percentage = 100
    task.status_last_changed = datetime.utcnow()
    task.updated_at = datetime.utcnow()
    
    db.commit()
    db.refresh(task)
    
    return task


# ============================================================================
# AI REMINDER & ESCALATION ENDPOINTS
# ============================================================================

@router.post("/reminders", response_model=AIReminderOut)
def create_ai_reminder(
    reminder: AIReminderCreate,
    db: Session = Depends(get_db),
    current_user: User = Depends(has_role(["Partner", "Manager", "Admin"]))
):
    """
    Create an AI-generated reminder for a task.
    System or AI generates reminders for pending/overdue tasks.
    
    Args:
        reminder: AIReminderCreate with task_id, reminder type, and message
        
    Returns:
        AIReminderOut with reminder details
        
    Raises:
        HTTPException 404: If task or user not found
    """
    # Validate task exists
    task = db.query(OfficeManagementTask).filter(OfficeManagementTask.id == reminder.task_id).first()
    if not task:
        raise HTTPException(status_code=404, detail="Office management task not found")
    
    # Validate recipient exists
    recipient = db.query(User).filter(User.id == reminder.sent_to_user_id).first()
    if not recipient:
        raise HTTPException(status_code=404, detail="Recipient user not found")
    
    # Create reminder
    db_reminder = AIReminder(
        task_id=reminder.task_id,
        share_id=reminder.share_id,
        sent_to_user_id=reminder.sent_to_user_id,
        sent_by_ai=reminder.sent_by_ai,
        reminder_type=reminder.reminder_type,
        reminder_message=reminder.reminder_message,
        is_escalation=reminder.is_escalation,
        escalation_reason=reminder.escalation_reason,
        escalated_to_user_id=reminder.escalated_to_user_id
    )
    
    db.add(db_reminder)
    
    # Update task reminder tracking
    task.reminder_count = (task.reminder_count or 0) + 1
    task.last_reminder_date = datetime.utcnow()
    if reminder.is_escalation:
        task.escalation_triggered = True
        task.escalation_date = datetime.utcnow()
        task.escalation_level = (task.escalation_level or 0) + 1
    
    db.commit()
    db.refresh(db_reminder)
    
    return db_reminder


@router.get("/reminders", response_model=List[AIReminderOut])
def list_ai_reminders(
    sent_to_user_id: Optional[int] = Query(None),
    task_id: Optional[int] = Query(None),
    reminder_type: Optional[str] = Query(None),
    acknowledged: Optional[bool] = Query(None),
    skip: int = Query(0, ge=0),
    limit: int = Query(50, ge=1, le=100),
    db: Session = Depends(get_db),
    current_user: User = Depends(has_role(["Partner", "Manager", "Senior Associate", "Associate", "Support Staff"]))
):
    """
    List AI reminders with optional filtering.
    
    Args:
        sent_to_user_id: Filter by recipient
        task_id: Filter by task
        reminder_type: Filter by reminder type
        acknowledged: Filter by acknowledgement status
        skip: Number of records to skip
        limit: Maximum records to return
        
    Returns:
        List of AIReminderOut records
    """
    query = db.query(AIReminder)
    
    if sent_to_user_id:
        query = query.filter(AIReminder.sent_to_user_id == sent_to_user_id)
    
    if task_id:
        query = query.filter(AIReminder.task_id == task_id)
    
    if reminder_type:
        query = query.filter(AIReminder.reminder_type == reminder_type)
    
    if acknowledged is not None:
        query = query.filter(AIReminder.acknowledged == acknowledged)
    
    reminders = query.order_by(desc(AIReminder.reminder_date)).offset(skip).limit(limit).all()
    return reminders


@router.put("/reminders/{reminder_id}", response_model=AIReminderOut)
def update_ai_reminder(
    reminder_id: int,
    update: AIReminderUpdate,
    db: Session = Depends(get_db),
    current_user: User = Depends(has_role(["Partner", "Manager", "Senior Associate", "Associate"]))
):
    """
    Update an AI reminder (acknowledge or mark action taken).
    
    Args:
        reminder_id: ID of the reminder to update
        update: AIReminderUpdate with acknowledgement or action info
        
    Returns:
        Updated AIReminderOut
        
    Raises:
        HTTPException 404: If reminder not found
    """
    reminder = db.query(AIReminder).filter(AIReminder.id == reminder_id).first()
    if not reminder:
        raise HTTPException(status_code=404, detail="AI reminder not found")
    
    update_data = update.dict(exclude_unset=True)
    
    if "acknowledged" in update_data and update_data["acknowledged"]:
        reminder.acknowledged = True
        reminder.acknowledgement_date = datetime.utcnow()
    
    if "action_taken" in update_data and update_data["action_taken"]:
        reminder.action_taken = True
        reminder.action_date = datetime.utcnow()
    
    for field, value in update_data.items():
        if field not in ["acknowledged", "action_taken"]:
            setattr(reminder, field, value)
    
    db.commit()
    db.refresh(reminder)
    
    return reminder


@router.get("/reminders/pending/{user_id}", response_model=List[AIReminderOut])
def get_pending_reminders_for_user(
    user_id: int,
    db: Session = Depends(get_db),
    current_user: User = Depends(has_role(["Partner", "Manager", "Senior Associate", "Associate", "Support Staff"]))
):
    """
    Get all pending (unacknowledged) reminders for a user.
    
    Args:
        user_id: ID of the user
        
    Returns:
        List of pending AIReminderOut records
    """
    reminders = db.query(AIReminder).filter(
        and_(
            AIReminder.sent_to_user_id == user_id,
            AIReminder.acknowledged == False
        )
    ).order_by(desc(AIReminder.reminder_date)).all()
    
    return reminders


@router.get("/reminders/escalations", response_model=List[AIReminderOut])
def get_escalated_reminders(
    skip: int = Query(0, ge=0),
    limit: int = Query(50, ge=1, le=100),
    db: Session = Depends(get_db),
    current_user: User = Depends(has_role(["Partner", "Manager", "Admin"]))
):
    """
    Get all escalated reminders (high priority alerts).
    
    Args:
        skip: Number of records to skip
        limit: Maximum records to return
        
    Returns:
        List of escalated AIReminderOut records
    """
    reminders = db.query(AIReminder).filter(
        AIReminder.is_escalation == True
    ).order_by(desc(AIReminder.reminder_date)).offset(skip).limit(limit).all()
    
    return reminders


# ============================================================================
# DASHBOARD & ANALYTICS ENDPOINTS
# ============================================================================

@router.get("/dashboard", response_model=OfficeManagementDashboardOut)
def get_office_management_dashboard(
    db: Session = Depends(get_db),
    current_user: User = Depends(has_role(["Partner", "Manager", "Senior Associate"]))
):
    """
    Get complete office management dashboard.
    Shows daily metrics, pending tasks, late responses, and AI insights.
    
    Returns:
        OfficeManagementDashboardOut with comprehensive dashboard data
    """
    today = datetime.utcnow().date()
    
    # Get or create today's metrics
    metrics = db.query(OfficeOperationMetrics).filter(
        func.date(OfficeOperationMetrics.metric_date) == today
    ).first()
    
    if not metrics:
        metrics = OfficeOperationMetrics(metric_date=datetime.utcnow())
        db.add(metrics)
        db.commit()
        db.refresh(metrics)
    
    # Get pending tasks
    pending_tasks = db.query(OfficeManagementTask).filter(
        OfficeManagementTask.status.in_(["ASSIGNED", "ACKNOWLEDGED", "IN_PROGRESS"])
    ).order_by(OfficeManagementTask.due_date).all()
    
    # Get overdue tasks
    overdue_tasks = db.query(OfficeManagementTask).filter(
        and_(
            OfficeManagementTask.due_date < datetime.utcnow(),
            OfficeManagementTask.status != "COMPLETED"
        )
    ).order_by(OfficeManagementTask.due_date).all()
    
    # Get late responses
    late_responses = db.query(DocumentShare).filter(
        and_(
            DocumentShare.expected_response_date < datetime.utcnow(),
            DocumentShare.status != "COMPLETED"
        )
    ).all()
    
    late_response_alerts = [
        LateResponseAlertOut(
            share_id=share.id,
            document_name=share.document_name,
            client_name=share.client_name,
            shared_with_user_id=share.shared_with_user_id,
            expected_response_date=share.expected_response_date,
            days_overdue=int((datetime.utcnow() - share.expected_response_date).days),
            status=share.status,
            reminder_count=share.ai_reminder_count,
            escalation_level=0,
            ai_recommendation=share.ai_notes
        )
        for share in late_responses[:10]
    ]
    
    # Get recent scans
    recent_scans = db.query(DocumentScan).order_by(
        desc(DocumentScan.scan_date)
    ).limit(5).all()
    
    # Get pending reminders
    pending_reminders = db.query(AIReminder).filter(
        AIReminder.acknowledged == False
    ).order_by(desc(AIReminder.reminder_date)).limit(5).all()
    
    # Calculate task summary
    total_tasks = len(pending_tasks) + len(overdue_tasks)
    completed_today = len(db.query(OfficeManagementTask).filter(
        and_(
            func.date(OfficeManagementTask.completion_date) == today,
            OfficeManagementTask.status == "COMPLETED"
        )
    ).all())
    
    task_summary = TaskSummaryOut(
        total_tasks=total_tasks,
        pending_tasks=len(pending_tasks),
        overdue_tasks=len(overdue_tasks),
        in_progress_tasks=len([t for t in pending_tasks if t.status == "IN_PROGRESS"]),
        completed_today=completed_today,
        overdue_by_department={},
        most_urgent=pending_tasks[0] if pending_tasks else None,
        upcoming_due=pending_tasks[:3]
    )
    
    # Generate critical alerts
    critical_alerts = []
    if len(overdue_tasks) > 5:
        critical_alerts.append(f"⚠️ {len(overdue_tasks)} tasks are overdue")
    if len(late_responses) > 3:
        critical_alerts.append(f"⚠️ {len(late_responses)} document responses are late")
    if db.query(AIReminder).filter(AIReminder.acknowledged == False).count() > 10:
        critical_alerts.append("⚠️ 10+ pending reminders need attention")
    
    return OfficeManagementDashboardOut(
        date=datetime.utcnow(),
        metrics=metrics,
        pending_tasks=pending_tasks[:10],
        overdue_tasks=overdue_tasks[:10],
        late_responses=late_response_alerts,
        recent_scans=recent_scans,
        pending_reminders=pending_reminders,
        task_summary=task_summary,
        ai_insights=metrics.ai_insights,
        critical_alerts=critical_alerts
    )


@router.get("/metrics/daily")
def get_daily_metrics(
    date: Optional[str] = Query(None, description="Date in YYYY-MM-DD format"),
    db: Session = Depends(get_db),
    current_user: User = Depends(has_role(["Partner", "Manager"]))
):
    """
    Get metrics for a specific day.
    
    Args:
        date: Date string in YYYY-MM-DD format (defaults to today)
        
    Returns:
        OfficeOperationMetricsOut with daily metrics
        
    Raises:
        HTTPException 404: If metrics not found for the date
    """
    if date:
        try:
            metric_date = datetime.strptime(date, "%Y-%m-%d").date()
        except ValueError:
            raise HTTPException(status_code=400, detail="Invalid date format. Use YYYY-MM-DD")
    else:
        metric_date = datetime.utcnow().date()
    
    metrics = db.query(OfficeOperationMetrics).filter(
        func.date(OfficeOperationMetrics.metric_date) == metric_date
    ).first()
    
    if not metrics:
        raise HTTPException(status_code=404, detail="Metrics not found for this date")
    
    return metrics


@router.get("/metrics/analytics")
def get_analytics(
    days: int = Query(7, ge=1, le=90, description="Number of days to analyze"),
    db: Session = Depends(get_db),
    current_user: User = Depends(has_role(["Partner", "Manager"]))
):
    """
    Get analytics and trends over a period.
    
    Args:
        days: Number of days to analyze (1-90)
        
    Returns:
        Dictionary with analytics data and trends
    """
    start_date = datetime.utcnow() - timedelta(days=days)
    
    # Get metrics for the period
    metrics = db.query(OfficeOperationMetrics).filter(
        OfficeOperationMetrics.metric_date >= start_date
    ).all()
    
    # Calculate aggregates
    total_scans = sum(m.documents_scanned_count for m in metrics)
    total_shares = sum(m.documents_shared_count for m in metrics)
    total_tasks = sum(m.tasks_created_count for m in metrics)
    total_completed = sum(m.tasks_completed_count for m in metrics)
    
    avg_response_time = (
        sum(m.avg_response_time_hours for m in metrics if m.avg_response_time_hours) / len([m for m in metrics if m.avg_response_time_hours])
        if any(m.avg_response_time_hours for m in metrics) else 0
    )
    
    on_time_percentage = (
        sum(m.on_time_response_percentage for m in metrics) / len(metrics)
        if metrics else 0
    )
    
    return {
        "period_days": days,
        "total_documents_scanned": total_scans,
        "total_documents_shared": total_shares,
        "total_tasks_created": total_tasks,
        "total_tasks_completed": total_completed,
        "avg_response_time_hours": round(avg_response_time, 2),
        "on_time_response_percentage": round(on_time_percentage, 2),
        "total_reminders_sent": sum(m.reminders_sent_count for m in metrics),
        "total_escalations": sum(m.escalations_triggered_count for m in metrics),
        "daily_metrics": len(metrics)
    }
