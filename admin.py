# api/admin.py - System Administration and Configuration Module
from datetime import datetime
from typing import List, Dict, Any
from fastapi import APIRouter, Depends, HTTPException, status 
from sqlalchemy.orm import Session 
from sqlalchemy import func

# Absolute imports
from database import get_db
from models import User, SystemSetting, UserNotification
from schemas import SettingUpdate, SettingOut, NotificationOut, NotificationReadUpdate
from security import User as CurrentUser, has_role
from config import settings

router = APIRouter()

# --- 1. SYSTEM CONFIGURATION (Governance and Leadership) ---

@router.get("/config", response_model=List[SettingOut])
def get_all_settings(
    db: Session = Depends(get_db),
    current_user: CurrentUser = Depends(has_role(["Admin"]))
):
    """
    GET /api/v1/admin/config - Retrieves all system-wide configuration settings.
    """
    settings_list = db.query(SystemSetting).all()
    return settings_list

@router.put("/config/{key}", response_model=SettingOut)
def update_system_setting(
    key: str,
    update_data: SettingUpdate,
    db: Session = Depends(get_db),
    current_user: CurrentUser = Depends(has_role(["Admin"]))
):
    """
    PUT /api/v1/admin/config/{key} - Updates the value of a specific system setting.
    """
    setting = db.query(SystemSetting).filter(SystemSetting.key == key).first()
    if not setting:
        raise HTTPException(status_code=404, detail="Setting key not found.")
        
    setting.value = update_data.value
    db.commit()
    db.refresh(setting)
    return setting

# --- 2. USER ROLE MANAGEMENT (RBAC) ---

@router.put("/user/{user_id}/role")
def update_user_role(
    user_id: int,
    new_role: str,
    db: Session = Depends(get_db),
    current_user: CurrentUser = Depends(has_role(["Admin"]))
):
    """
    PUT /api/v1/admin/user/{id}/role - Updates a user's security role.
    """
    if new_role not in settings.ROLES:
        raise HTTPException(status_code=400, detail=f"Invalid role. Must be one of: {', '.join(settings.ROLES)}")
        
    user = db.query(User).filter(User.id == user_id).first()
    if not user:
        raise HTTPException(status_code=404, detail="User not found.")
        
    user.role = new_role
    db.commit()
    return {"message": f"User {user_id} role updated to '{new_role}'."}


# --- 3. NOTIFICATION SYSTEM (Information and Communication) ---

@router.get("/notifications", response_model=List[NotificationOut])
def get_user_notifications(
    db: Session = Depends(get_db),
    current_user: CurrentUser = Depends(has_role(settings.ROLES))
):
    """
    GET /api/v1/admin/notifications - Retrieves unread notifications for the current user.
    """
    notifications = db.query(UserNotification).filter(
        UserNotification.user_id == current_user.id,
        UserNotification.is_read == False
    ).order_by(UserNotification.created_at.desc()).all()
    
    return notifications

@router.post("/notifications/mark_read")
def mark_notifications_read(
    update_data: NotificationReadUpdate,
    db: Session = Depends(get_db),
    current_user: CurrentUser = Depends(has_role(settings.ROLES))
):
    """
    POST /api/v1/admin/notifications/mark_read - Marks specific notifications as read.
    """
    # Only allow users to mark their own notifications as read
    db.query(UserNotification).filter(
        UserNotification.id.in_(update_data.notification_ids),
        UserNotification.user_id == current_user.id
    ).update({"is_read": True})
    
    db.commit()
    return {"message": f"Successfully marked {len(update_data.notification_ids)} notifications as read."}

# --- 4. DATA MAINTENANCE (Technology Plan - Hooks for External Monitoring) ---

@router.post("/maintenance/data_integrity")
def trigger_data_integrity_check(
    db: Session = Depends(get_db),
    current_user: CurrentUser = Depends(has_role(["Admin"]))
):
    """
    POST /api/v1/admin/maintenance/data_integrity - Simulates triggering a background job for data consistency checks.
    """
    # In a real system, this would queue a non-blocking background job.
    return {"message": "Data integrity check initiated. Results will be logged in the Security Audit Log when complete."}