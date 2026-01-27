# api/time_billing.py - Time Tracking & Billing Module with Screen Time Capture
"""
Enhanced Time Tracking & Billing Module
- Manual time entry logging
- Automatic screen time capture for engagements
- Daily and weekly time summaries
- Time entry approval workflow
- Engagement-based time aggregation
- Real-time activity tracking
"""

from fastapi import APIRouter, Depends, HTTPException, status, Query
from sqlalchemy.orm import Session
from sqlalchemy import func, desc, and_, extract
from typing import List, Optional
from datetime import datetime, date, timedelta
from database import get_db
from models import TimeEntry, Engagement, User, ScreenTimeSession, AttendanceSession, StaffAttendance, EngagementAssignment
from schemas import (TimeEntryCreate, TimeEntryOut, ScreenTimeSessionCreate, ScreenTimeSessionOut, DailyTimeReport, 
                     WeeklyTimeReport, DailyStaffAttendanceReport, StaffDailyMetrics, TeamAttendanceReport, 
                     DetailedAttendanceReport, AttendanceFilterRequest, StaffAttendanceSession)
from security import has_role
from config import settings

router = APIRouter()


# ===== SCREEN TIME SESSION ENDPOINTS =====

@router.post("/screen-sessions/start", response_model=ScreenTimeSessionOut, status_code=status.HTTP_201_CREATED)
def start_screen_time_session(
    session_data: ScreenTimeSessionCreate,
    db: Session = Depends(get_db),
    current_user: User = Depends(has_role(settings.ROLES))
):
    """
    POST /api/v1/time/screen-sessions/start
    Start capturing screen time for a specific engagement.
    
    When a user switches to working on an engagement, this endpoint records
    the start time and engagement context. The system will track screen time
    until the session ends.
    
    Response: ScreenTimeSession object with session_id for later reference
    """
    engagement = db.query(Engagement).filter(Engagement.id == session_data.engagement_id).first()
    if not engagement:
        raise HTTPException(status_code=404, detail="Engagement not found.")
    
    # Check for existing active sessions for this user
    active_session = db.query(ScreenTimeSession).filter(
        and_(
            ScreenTimeSession.user_id == current_user.id,
            ScreenTimeSession.end_time == None,
            ScreenTimeSession.is_active == True
        )
    ).first()
    
    if active_session:
        raise HTTPException(
            status_code=400, 
            detail=f"User already has an active session for engagement {active_session.engagement_id}. End it before starting a new one."
        )
    
    screen_session = ScreenTimeSession(
        user_id=current_user.id,
        engagement_id=session_data.engagement_id,
        start_time=datetime.utcnow(),
        task_description=session_data.task_description,
        is_active=True
    )
    db.add(screen_session)
    db.commit()
    db.refresh(screen_session)
    
    return screen_session


@router.post("/screen-sessions/{session_id}/end", response_model=ScreenTimeSessionOut)
def end_screen_time_session(
    session_id: int,
    db: Session = Depends(get_db),
    current_user: User = Depends(has_role(settings.ROLES))
):
    """
    POST /api/v1/time/screen-sessions/{session_id}/end
    End screen time tracking for the specified session.
    
    When a user finishes working on an engagement and switches contexts,
    this endpoint closes the tracking session and calculates elapsed time.
    
    The elapsed time is then available for review and can be logged as
    a formal time entry.
    """
    screen_session = db.query(ScreenTimeSession).filter(
        and_(
            ScreenTimeSession.id == session_id,
            ScreenTimeSession.user_id == current_user.id
        )
    ).first()
    
    if not screen_session:
        raise HTTPException(status_code=404, detail="Screen time session not found or access denied.")
    
    if not screen_session.is_active:
        raise HTTPException(status_code=400, detail="Session is already closed.")
    
    screen_session.end_time = datetime.utcnow()
    screen_session.is_active = False
    screen_session.elapsed_minutes = int(
        (screen_session.end_time - screen_session.start_time).total_seconds() / 60
    )
    screen_session.elapsed_hours = round(screen_session.elapsed_minutes / 60, 2)
    
    db.add(screen_session)
    db.commit()
    db.refresh(screen_session)
    
    return screen_session


@router.get("/screen-sessions/active", response_model=Optional[ScreenTimeSessionOut])
def get_active_screen_session(
    db: Session = Depends(get_db),
    current_user: User = Depends(has_role(settings.ROLES))
):
    """
    GET /api/v1/time/screen-sessions/active
    Get current active screen time session for the logged-in user.
    
    Returns the currently active session (if any) showing which engagement
    the user is currently tracking time for and how long the session has been active.
    """
    active_session = db.query(ScreenTimeSession).filter(
        and_(
            ScreenTimeSession.user_id == current_user.id,
            ScreenTimeSession.is_active == True
        )
    ).first()
    
    return active_session


@router.get("/screen-sessions", response_model=List[ScreenTimeSessionOut])
def list_screen_time_sessions(
    engagement_id: Optional[str] = None,
    date_from: Optional[date] = None,
    date_to: Optional[date] = None,
    skip: int = Query(0, ge=0),
    limit: int = Query(10, ge=1, le=100),
    db: Session = Depends(get_db),
    current_user: User = Depends(has_role(settings.ROLES))
):
    """
    GET /api/v1/time/screen-sessions
    List all screen time sessions for the current user with optional filtering.
    
    Query Parameters:
    - engagement_id: Filter by specific engagement
    - date_from: Filter sessions from this date onwards
    - date_to: Filter sessions up to this date
    - skip: Pagination offset
    - limit: Pagination limit
    """
    query = db.query(ScreenTimeSession).filter(ScreenTimeSession.user_id == current_user.id)
    
    if engagement_id:
        query = query.filter(ScreenTimeSession.engagement_id == engagement_id)
    
    if date_from:
        query = query.filter(func.date(ScreenTimeSession.start_time) >= date_from)
    
    if date_to:
        query = query.filter(func.date(ScreenTimeSession.start_time) <= date_to)
    
    sessions = query.order_by(desc(ScreenTimeSession.start_time)).offset(skip).limit(limit).all()
    
    return sessions


@router.get("/screen-sessions/{session_id}", response_model=ScreenTimeSessionOut)
def get_screen_time_session(
    session_id: int,
    db: Session = Depends(get_db),
    current_user: User = Depends(has_role(settings.ROLES))
):
    """
    GET /api/v1/time/screen-sessions/{session_id}
    Get detailed information about a specific screen time session.
    """
    screen_session = db.query(ScreenTimeSession).filter(
        and_(
            ScreenTimeSession.id == session_id,
            ScreenTimeSession.user_id == current_user.id
        )
    ).first()
    
    if not screen_session:
        raise HTTPException(status_code=404, detail="Screen time session not found or access denied.")
    
    return screen_session


@router.post("/screen-sessions/{session_id}/log-entry", response_model=TimeEntryOut, status_code=status.HTTP_201_CREATED)
def log_time_entry_from_screen_session(
    session_id: int,
    db: Session = Depends(get_db),
    current_user: User = Depends(has_role(settings.ROLES))
):
    """
    POST /api/v1/time/screen-sessions/{session_id}/log-entry
    Create a formal time entry from a completed screen time session.
    
    This converts the captured screen time into an official time entry
    that can be reviewed and approved for billing.
    """
    screen_session = db.query(ScreenTimeSession).filter(
        and_(
            ScreenTimeSession.id == session_id,
            ScreenTimeSession.user_id == current_user.id
        )
    ).first()
    
    if not screen_session:
        raise HTTPException(status_code=404, detail="Screen time session not found or access denied.")
    
    if screen_session.is_active:
        raise HTTPException(status_code=400, detail="Cannot create time entry from active session. End the session first.")
    
    if screen_session.elapsed_hours is None or screen_session.elapsed_hours == 0:
        raise HTTPException(status_code=400, detail="Screen time session has no measurable duration.")
    
    # Create time entry from screen session
    time_entry = TimeEntry(
        user_id=current_user.id,
        engagement_id=screen_session.engagement_id,
        date=screen_session.start_time,
        hours=screen_session.elapsed_hours,
        description=f"Auto-logged from screen time: {screen_session.task_description or 'Work on engagement'}",
        is_approved=False,
        screen_time_session_id=session_id
    )
    
    screen_session.time_entry_logged = True
    db.add(time_entry)
    db.add(screen_session)
    db.commit()
    db.refresh(time_entry)
    
    return time_entry


# ===== MANUAL TIME ENTRY ENDPOINTS =====

@router.post("/entries", response_model=TimeEntryOut, status_code=status.HTTP_201_CREATED)
def log_time_entry(
    entry: TimeEntryCreate,
    db: Session = Depends(get_db),
    current_user: User = Depends(has_role(settings.ROLES))
):
    """
    POST /api/v1/time/entries - Log a manual time entry.
    
    Allows staff to manually log time spent on specific engagements.
    Hours must be between 0 and 24.
    """
    engagement = db.query(Engagement).filter(Engagement.id == entry.engagement_id).first()
    if not engagement:
        raise HTTPException(status_code=404, detail="Engagement not found.")
        
    db_entry = TimeEntry(**entry.model_dump(), user_id=current_user.id)
    db.add(db_entry)
    db.commit()
    db.refresh(db_entry)
    return db_entry


@router.post("/entries/approve")
def approve_time_entries(
    entry_ids: List[int],
    db: Session = Depends(get_db),
    current_user: User = Depends(has_role(["Partner", "Manager"]))
):
    """
    POST /api/v1/time/entries/approve - Approve time entries.
    
    RBAC: Only Partners and Managers can approve time.
    Time entry approval is a required step before WIP/Billing.
    """
    entries_to_approve = db.query(TimeEntry).filter(TimeEntry.id.in_(entry_ids)).all()
    
    if not entries_to_approve:
        raise HTTPException(status_code=404, detail="No valid entries found for approval.")
        
    count = 0
    for entry in entries_to_approve:
        if not entry.is_approved:
            entry.is_approved = True
            db.add(entry)
            count += 1
            
    db.commit()
    return {"message": f"Successfully approved {count} time entries."}


@router.get("/entries", response_model=List[TimeEntryOut])
def list_time_entries(
    engagement_id: Optional[str] = None,
    date_from: Optional[date] = None,
    date_to: Optional[date] = None,
    is_approved: Optional[bool] = None,
    skip: int = Query(0, ge=0),
    limit: int = Query(10, ge=1, le=100),
    db: Session = Depends(get_db),
    current_user: User = Depends(has_role(settings.ROLES))
):
    """
    GET /api/v1/time/entries
    List time entries with optional filtering by engagement, date range, and approval status.
    """
    query = db.query(TimeEntry).filter(TimeEntry.user_id == current_user.id)
    
    if engagement_id:
        query = query.filter(TimeEntry.engagement_id == engagement_id)
    
    if date_from:
        query = query.filter(func.date(TimeEntry.date) >= date_from)
    
    if date_to:
        query = query.filter(func.date(TimeEntry.date) <= date_to)
    
    if is_approved is not None:
        query = query.filter(TimeEntry.is_approved == is_approved)
    
    entries = query.order_by(desc(TimeEntry.date)).offset(skip).limit(limit).all()
    
    return entries


# ===== TIME SUMMARY & REPORTING ENDPOINTS =====

@router.get("/summary/daily", response_model=List[DailyTimeReport])
def get_daily_time_summary(
    target_date: Optional[date] = None,
    db: Session = Depends(get_db),
    current_user: User = Depends(has_role(settings.ROLES))
):
    """
    GET /api/v1/time/summary/daily
    Get time tracked by engagement for a specific day.
    
    Query Parameters:
    - target_date: Date to summarize (default: today)
    
    Returns breakdown of hours spent on each engagement during the specified day.
    Includes both manual entries and logged screen time sessions.
    """
    if target_date is None:
        target_date = date.today()
    
    # Get manual time entries for the day
    time_entries = db.query(TimeEntry).filter(
        and_(
            TimeEntry.user_id == current_user.id,
            func.date(TimeEntry.date) == target_date
        )
    ).all()
    
    # Get screen time sessions for the day
    screen_sessions = db.query(ScreenTimeSession).filter(
        and_(
            ScreenTimeSession.user_id == current_user.id,
            func.date(ScreenTimeSession.start_time) == target_date,
            ScreenTimeSession.is_active == False
        )
    ).all()
    
    # Aggregate by engagement
    engagement_totals = {}
    
    for entry in time_entries:
        if entry.engagement_id not in engagement_totals:
            engagement_totals[entry.engagement_id] = {"hours": 0, "minutes": 0, "entries": []}
        engagement_totals[entry.engagement_id]["hours"] += entry.hours
        engagement_totals[entry.engagement_id]["minutes"] += int(entry.hours * 60)
        engagement_totals[entry.engagement_id]["entries"].append({
            "type": "manual",
            "hours": entry.hours,
            "description": entry.description
        })
    
    for session in screen_sessions:
        if session.engagement_id not in engagement_totals:
            engagement_totals[session.engagement_id] = {"hours": 0, "minutes": 0, "entries": []}
        if session.elapsed_hours:
            engagement_totals[session.engagement_id]["hours"] += session.elapsed_hours
            engagement_totals[session.engagement_id]["minutes"] += session.elapsed_minutes
            engagement_totals[session.engagement_id]["entries"].append({
                "type": "screen_time",
                "hours": session.elapsed_hours,
                "description": session.task_description or "Screen time tracking"
            })
    
    # Build response
    daily_reports = []
    for engagement_id, totals in engagement_totals.items():
        engagement = db.query(Engagement).filter(Engagement.id == engagement_id).first()
        daily_reports.append(DailyTimeReport(
            date=target_date,
            engagement_id=engagement_id,
            engagement_name=engagement.engagement_code if engagement else "Unknown",
            total_hours=round(totals["hours"], 2),
            total_minutes=totals["minutes"],
            entry_count=len(totals["entries"]),
            entries=totals["entries"]
        ))
    
    return sorted(daily_reports, key=lambda x: x.total_hours, reverse=True)


@router.get("/summary/weekly", response_model=List[WeeklyTimeReport])
def get_weekly_time_summary(
    start_date: Optional[date] = None,
    db: Session = Depends(get_db),
    current_user: User = Depends(has_role(settings.ROLES))
):
    """
    GET /api/v1/time/summary/weekly
    Get time tracked by engagement for the current or specified week.
    
    Query Parameters:
    - start_date: Monday of the week (default: current week's Monday)
    
    Returns daily breakdown and weekly totals for each engagement.
    """
    if start_date is None:
        # Get Monday of current week
        today = date.today()
        start_date = today - timedelta(days=today.weekday())
    
    end_date = start_date + timedelta(days=6)
    
    # Get all time entries for the week
    time_entries = db.query(TimeEntry).filter(
        and_(
            TimeEntry.user_id == current_user.id,
            func.date(TimeEntry.date) >= start_date,
            func.date(TimeEntry.date) <= end_date
        )
    ).all()
    
    # Get all screen time sessions for the week
    screen_sessions = db.query(ScreenTimeSession).filter(
        and_(
            ScreenTimeSession.user_id == current_user.id,
            func.date(ScreenTimeSession.start_time) >= start_date,
            func.date(ScreenTimeSession.start_time) <= end_date,
            ScreenTimeSession.is_active == False
        )
    ).all()
    
    # Aggregate by engagement
    engagement_totals = {}
    daily_breakdown = {}
    
    for entry in time_entries:
        entry_date = entry.date.date()
        if entry.engagement_id not in engagement_totals:
            engagement_totals[entry.engagement_id] = {"hours": 0, "minutes": 0}
        engagement_totals[entry.engagement_id]["hours"] += entry.hours
        engagement_totals[entry.engagement_id]["minutes"] += int(entry.hours * 60)
        
        if entry.engagement_id not in daily_breakdown:
            daily_breakdown[entry.engagement_id] = {}
        if entry_date not in daily_breakdown[entry.engagement_id]:
            daily_breakdown[entry.engagement_id][entry_date] = 0
        daily_breakdown[entry.engagement_id][entry_date] += entry.hours
    
    for session in screen_sessions:
        session_date = session.start_time.date()
        if session.engagement_id not in engagement_totals:
            engagement_totals[session.engagement_id] = {"hours": 0, "minutes": 0}
        if session.elapsed_hours:
            engagement_totals[session.engagement_id]["hours"] += session.elapsed_hours
            engagement_totals[session.engagement_id]["minutes"] += session.elapsed_minutes
            
            if session.engagement_id not in daily_breakdown:
                daily_breakdown[session.engagement_id] = {}
            if session_date not in daily_breakdown[session.engagement_id]:
                daily_breakdown[session.engagement_id][session_date] = 0
            daily_breakdown[session.engagement_id][session_date] += session.elapsed_hours
    
    # Build response
    weekly_reports = []
    for engagement_id, totals in engagement_totals.items():
        engagement = db.query(Engagement).filter(Engagement.id == engagement_id).first()
        daily_hours = daily_breakdown.get(engagement_id, {})
        
        weekly_reports.append(WeeklyTimeReport(
            week_start_date=start_date,
            week_end_date=end_date,
            engagement_id=engagement_id,
            engagement_name=engagement.engagement_code if engagement else "Unknown",
            total_hours=round(totals["hours"], 2),
            total_minutes=totals["minutes"],
            monday_hours=round(daily_hours.get(start_date, 0), 2),
            tuesday_hours=round(daily_hours.get(start_date + timedelta(days=1), 0), 2),
            wednesday_hours=round(daily_hours.get(start_date + timedelta(days=2), 0), 2),
            thursday_hours=round(daily_hours.get(start_date + timedelta(days=3), 0), 2),
            friday_hours=round(daily_hours.get(start_date + timedelta(days=4), 0), 2),
            saturday_hours=round(daily_hours.get(start_date + timedelta(days=5), 0), 2),
            sunday_hours=round(daily_hours.get(start_date + timedelta(days=6), 0), 2)
        ))
    
    return sorted(weekly_reports, key=lambda x: x.total_hours, reverse=True)


# ===== ATTENDANCE REPORTING ENDPOINTS (Partners & Admin Only) =====

@router.get("/attendance/daily/{staff_id}", response_model=DailyStaffAttendanceReport)
def get_staff_daily_attendance(
    staff_id: int,
    date_param: date = Query(...),
    db: Session = Depends(get_db),
    current_user: User = Depends(has_role(["Partner", "Admin", "Manager"]))
):
    """
    GET /api/v1/time/attendance/daily/{staff_id}?date_param=2025-11-27
    
    Get daily attendance report for a specific staff member on a specific date.
    Shows arrival time, departure time, total hours worked, engagement details, and efficiency metrics.
    
    Accessible by: Partner, Admin, Manager (can view team members)
    """
    staff = db.query(User).filter(User.id == staff_id).first()
    if not staff:
        raise HTTPException(status_code=404, detail="Staff member not found")
    
    # Manager can only view their own team (if implementing team structure)
    if current_user.role == "Manager" and staff_id != current_user.id:
        # Could add team-based access control here
        pass
    
    # Get daily attendance record
    daily_attendance = db.query(StaffAttendance).filter(
        and_(
            StaffAttendance.user_id == staff_id,
            StaffAttendance.attendance_date == date_param
        )
    ).first()
    
    # Get all attendance sessions for the day
    sessions = db.query(AttendanceSession).filter(
        and_(
            AttendanceSession.user_id == staff_id,
            func.date(AttendanceSession.login_time) == date_param
        )
    ).all()
    
    # Get time entries for the day
    time_entries = db.query(TimeEntry).filter(
        and_(
            TimeEntry.user_id == staff_id,
            func.date(TimeEntry.date) == date_param
        )
    ).all()
    
    # Get primary engagement (most hours logged)
    primary_engagement_id = None
    primary_engagement_name = None
    engagement_hours = 0.0
    
    if time_entries:
        engagement_hours_dict = {}
        for entry in time_entries:
            if entry.engagement_id not in engagement_hours_dict:
                engagement_hours_dict[entry.engagement_id] = 0.0
            engagement_hours_dict[entry.engagement_id] += entry.hours
        
        primary_engagement_id = max(engagement_hours_dict, key=engagement_hours_dict.get)
        engagement_hours = engagement_hours_dict[primary_engagement_id]
        
        engagement = db.query(Engagement).filter(Engagement.id == primary_engagement_id).first()
        if engagement:
            primary_engagement_name = engagement.unique_engagement_code or engagement.id
    
    # Calculate efficiency metrics
    avg_session_duration = None
    if sessions:
        total_session_duration = sum([s.duration_minutes or 0 for s in sessions])
        avg_session_duration = total_session_duration / len(sessions) if len(sessions) > 0 else None
    
    return DailyStaffAttendanceReport(
        staff_id=staff_id,
        staff_name=staff.name or f"User {staff_id}",
        staff_email=staff.email,
        attendance_date=date_param,
        arrival_time=daily_attendance.first_login_time if daily_attendance else None,
        departure_time=daily_attendance.last_logout_time if daily_attendance else None,
        total_hours_worked=daily_attendance.total_hours if daily_attendance else 0.0,
        total_sessions=daily_attendance.total_sessions if daily_attendance else len(sessions),
        is_present=daily_attendance.is_present if daily_attendance else len(sessions) > 0,
        is_half_day=daily_attendance.is_half_day if daily_attendance else False,
        is_on_leave=daily_attendance.is_on_leave if daily_attendance else False,
        leave_reason=daily_attendance.leave_reason if daily_attendance else None,
        primary_engagement_id=primary_engagement_id,
        primary_engagement_name=primary_engagement_name,
        engagement_hours=engagement_hours,
        sessions_count=len(sessions),
        avg_session_duration_minutes=avg_session_duration,
        most_productive_hour=None  # Can be calculated from session times
    )


@router.post("/attendance/team-daily", response_model=TeamAttendanceReport)
def get_team_daily_attendance(
    filter_request: AttendanceFilterRequest,
    db: Session = Depends(get_db),
    current_user: User = Depends(has_role(["Partner", "Admin", "Manager"]))
):
    """
    POST /api/v1/time/attendance/team-daily
    
    Get team attendance report for a specific date range.
    Shows attendance status, hours worked, engagement summary, and team efficiency.
    
    Request body:
    {
        "start_date": "2025-11-27",
        "end_date": "2025-11-27",
        "staff_ids": null,  // null = all staff
        "departments": null,
        "include_leaves": true,
        "min_hours_worked": null
    }
    
    Accessible by: Partner, Admin, Manager
    """
    # Get all staff (filter by department if specified)
    staff_query = db.query(User).filter(User.is_active == True)
    
    if filter_request.departments:
        staff_query = staff_query.filter(User.department.in_(filter_request.departments))
    
    if filter_request.staff_ids:
        staff_query = staff_query.filter(User.id.in_(filter_request.staff_ids))
    
    staff_members = staff_query.all()
    
    # For single date reports (start_date == end_date)
    report_date = filter_request.start_date
    
    present_count = 0
    absent_count = 0
    on_leave_count = 0
    half_day_count = 0
    total_engagement_hours = 0.0
    efficiency_scores = []
    
    staff_details_list = []
    
    for staff in staff_members:
        # Get daily attendance
        daily_attendance = db.query(StaffAttendance).filter(
            and_(
                StaffAttendance.user_id == staff.id,
                StaffAttendance.attendance_date == report_date
            )
        ).first()
        
        # Get attendance sessions
        sessions = db.query(AttendanceSession).filter(
            and_(
                AttendanceSession.user_id == staff.id,
                func.date(AttendanceSession.login_time) == report_date
            )
        ).all()
        
        # Get time entries
        time_entries = db.query(TimeEntry).filter(
            and_(
                TimeEntry.user_id == staff.id,
                func.date(TimeEntry.date) == report_date
            )
        ).all()
        
        # Build engagement list
        engagement_hours_dict = {}
        for entry in time_entries:
            if entry.engagement_id not in engagement_hours_dict:
                engagement_hours_dict[entry.engagement_id] = 0.0
            engagement_hours_dict[entry.engagement_id] += entry.hours
        
        engagements = []
        total_hours = 0.0
        for eng_id, hours in engagement_hours_dict.items():
            engagement = db.query(Engagement).filter(Engagement.id == eng_id).first()
            engagements.append({
                "engagement_id": eng_id,
                "engagement_name": engagement.unique_engagement_code if engagement else "Unknown",
                "hours_logged": hours,
                "hours_tracked": hours  # Would be screen time tracked
            })
            total_hours += hours
        
        total_engagement_hours += total_hours
        
        # Calculate efficiency score
        total_worked_hours = daily_attendance.total_hours if daily_attendance else sum([s.duration_hours or 0 for s in sessions])
        efficiency_score = 0.0
        if total_worked_hours > 0:
            efficiency_score = (total_hours / total_worked_hours * 100) if total_worked_hours > 0 else 0
        efficiency_scores.append(efficiency_score)
        
        # Count attendance status
        is_present = daily_attendance.is_present if daily_attendance else len(sessions) > 0
        if daily_attendance:
            if daily_attendance.is_on_leave:
                on_leave_count += 1
            elif daily_attendance.is_half_day:
                half_day_count += 1
            elif is_present:
                present_count += 1
            else:
                absent_count += 1
        elif is_present:
            present_count += 1
        else:
            absent_count += 1
        
        # Build staff detail
        avg_session_duration = None
        if sessions:
            total_session_duration = sum([s.duration_minutes or 0 for s in sessions])
            avg_session_duration = total_session_duration / len(sessions) if len(sessions) > 0 else None
        
        staff_detail = StaffDailyMetrics(
            staff_id=staff.id,
            staff_name=staff.name or f"User {staff.id}",
            staff_role=staff.role,
            attendance_date=report_date,
            arrival_time=daily_attendance.first_login_time if daily_attendance else (sessions[0].login_time if sessions else None),
            departure_time=daily_attendance.last_logout_time if daily_attendance else (sessions[-1].logout_time if sessions else None),
            total_hours=total_worked_hours,
            total_sessions=len(sessions),
            engagements=engagements,
            efficiency_score=efficiency_score,
            avg_session_duration_minutes=avg_session_duration,
            longest_session_minutes=max([s.duration_minutes or 0 for s in sessions]) if sessions else None,
            is_present=is_present,
            notes=daily_attendance.notes if daily_attendance else None
        )
        staff_details_list.append(staff_detail)
    
    # Calculate team metrics
    total_staff = len(staff_members)
    avg_efficiency = sum(efficiency_scores) / len(efficiency_scores) if efficiency_scores else 0
    avg_hours_per_staff = total_engagement_hours / total_staff if total_staff > 0 else 0
    attendance_percentage = (present_count / total_staff * 100) if total_staff > 0 else 0
    
    return TeamAttendanceReport(
        report_date=report_date,
        department=filter_request.departments[0] if filter_request.departments else None,
        total_staff_count=total_staff,
        present_count=present_count,
        absent_count=absent_count,
        on_leave_count=on_leave_count,
        half_day_count=half_day_count,
        attendance_percentage=attendance_percentage,
        total_engagement_hours=total_engagement_hours,
        avg_hours_per_staff=avg_hours_per_staff,
        avg_efficiency_score=avg_efficiency,
        staff_details=staff_details_list
    )


@router.get("/attendance/detailed/{staff_id}", response_model=DetailedAttendanceReport)
def get_detailed_attendance_report(
    staff_id: int,
    date_param: date = Query(...),
    db: Session = Depends(get_db),
    current_user: User = Depends(has_role(["Partner", "Admin"]))
):
    """
    GET /api/v1/time/attendance/detailed/{staff_id}?date_param=2025-11-27
    
    Get comprehensive detailed attendance report including:
    - All attendance sessions with timing
    - Engagement tracking with hours
    - Screen time vs logged time comparison
    - Efficiency metrics (productive time, context switches, idle time)
    - Full audit trail
    
    Accessible by: Partner, Admin only
    """
    staff = db.query(User).filter(User.id == staff_id).first()
    if not staff:
        raise HTTPException(status_code=404, detail="Staff member not found")
    
    # Get daily attendance
    daily_attendance = db.query(StaffAttendance).filter(
        and_(
            StaffAttendance.user_id == staff_id,
            StaffAttendance.attendance_date == date_param
        )
    ).first()
    
    # Get all sessions
    sessions = db.query(AttendanceSession).filter(
        and_(
            AttendanceSession.user_id == staff_id,
            func.date(AttendanceSession.login_time) == date_param
        )
    ).order_by(AttendanceSession.login_time).all()
    
    # Get time entries
    time_entries = db.query(TimeEntry).filter(
        and_(
            TimeEntry.user_id == staff_id,
            func.date(TimeEntry.date) == date_param
        )
    ).all()
    
    # Get screen time sessions
    screen_sessions = db.query(ScreenTimeSession).filter(
        and_(
            ScreenTimeSession.user_id == staff_id,
            func.date(ScreenTimeSession.start_time) == date_param
        )
    ).all()
    
    # Build sessions list
    session_list = []
    for session in sessions:
        session_list.append(StaffAttendanceSession(
            login_time=session.login_time,
            logout_time=session.logout_time,
            duration_hours=session.duration_hours,
            duration_minutes=session.duration_minutes,
            device_type=session.device_type
        ))
    
    # Build engagements worked on
    engagements_worked = {}
    for entry in time_entries:
        if entry.engagement_id not in engagements_worked:
            engagement = db.query(Engagement).filter(Engagement.id == entry.engagement_id).first()
            engagements_worked[entry.engagement_id] = {
                "engagement_id": entry.engagement_id,
                "name": engagement.unique_engagement_code if engagement else "Unknown",
                "hours": 0,
                "start_time": entry.date,
                "end_time": entry.date
            }
        engagements_worked[entry.engagement_id]["hours"] += entry.hours
    
    for session in screen_sessions:
        if session.engagement_id not in engagements_worked:
            engagement = db.query(Engagement).filter(Engagement.id == session.engagement_id).first()
            engagements_worked[session.engagement_id] = {
                "engagement_id": session.engagement_id,
                "name": engagement.unique_engagement_code if engagement else "Unknown",
                "hours": session.elapsed_hours or 0,
                "start_time": session.start_time,
                "end_time": session.end_time
            }
        else:
            engagements_worked[session.engagement_id]["hours"] += session.elapsed_hours or 0
    
    # Calculate efficiency metrics
    time_entries_hours = sum([e.hours for e in time_entries])
    screen_time_hours = sum([s.elapsed_hours or 0 for s in screen_sessions])
    total_worked = daily_attendance.total_hours if daily_attendance else 0
    
    efficiency_score = 0.0
    if total_worked > 0:
        efficiency_score = min(100, (time_entries_hours / total_worked * 100))
    
    productive_hours = time_entries_hours
    idle_time = max(0, total_worked - productive_hours)
    context_switches = len(set([e.engagement_id for e in time_entries]))
    
    return DetailedAttendanceReport(
        staff_id=staff_id,
        staff_name=staff.name or f"User {staff_id}",
        staff_email=staff.email,
        staff_role=staff.role,
        attendance_date=date_param,
        arrival_time=daily_attendance.first_login_time if daily_attendance else (sessions[0].login_time if sessions else None),
        departure_time=daily_attendance.last_logout_time if daily_attendance else (sessions[-1].logout_time if sessions else None),
        total_hours_worked=total_worked,
        total_sessions=len(sessions),
        sessions=session_list,
        engagements_worked_on=list(engagements_worked.values()),
        screen_time_tracked_hours=screen_time_hours,
        time_entries_logged_hours=time_entries_hours,
        efficiency_metrics={
            "efficiency_score": round(efficiency_score, 2),
            "productive_hours": round(productive_hours, 2),
            "idle_time": round(idle_time, 2),
            "context_switches": context_switches
        },
        is_present=daily_attendance.is_present if daily_attendance else len(sessions) > 0,
        is_on_leave=daily_attendance.is_on_leave if daily_attendance else False,
        leave_reason=daily_attendance.leave_reason if daily_attendance else None,
        admin_notes=daily_attendance.notes if daily_attendance else None
    )


@router.get("/attendance/export", response_model=dict)
def export_attendance_report(
    start_date: date = Query(...),
    end_date: date = Query(...),
    staff_ids: Optional[str] = Query(None),  # Comma-separated
    format: str = Query("json"),  # json or csv
    db: Session = Depends(get_db),
    current_user: User = Depends(has_role(["Partner", "Admin"]))
):
    """
    GET /api/v1/time/attendance/export?start_date=2025-11-01&end_date=2025-11-30&format=json
    
    Export attendance report for date range in JSON or CSV format.
    Useful for external reporting, payroll integration, HR analytics.
    
    Query parameters:
    - start_date: Report start date
    - end_date: Report end date
    - staff_ids: Comma-separated list of staff IDs (null = all)
    - format: json or csv
    
    Accessible by: Partner, Admin only
    """
    # Parse staff IDs if provided
    staff_id_list = None
    if staff_ids:
        try:
            staff_id_list = [int(x.strip()) for x in staff_ids.split(",")]
        except:
            raise HTTPException(status_code=400, detail="Invalid staff_ids format. Use comma-separated numbers.")
    
    # Get attendance records for date range
    query = db.query(StaffAttendance).filter(
        and_(
            StaffAttendance.attendance_date >= start_date,
            StaffAttendance.attendance_date <= end_date
        )
    )
    
    if staff_id_list:
        query = query.filter(StaffAttendance.user_id.in_(staff_id_list))
    
    records = query.order_by(StaffAttendance.attendance_date, StaffAttendance.user_id).all()
    
    # Build export data
    export_data = {
        "report_metadata": {
            "start_date": str(start_date),
            "end_date": str(end_date),
            "total_records": len(records),
            "format": format,
            "generated_at": datetime.utcnow().isoformat()
        },
        "data": []
    }
    
    for record in records:
        user = db.query(User).filter(User.id == record.user_id).first()
        
        data_row = {
            "staff_id": record.user_id,
            "staff_name": user.name if user else f"User {record.user_id}",
            "staff_email": user.email if user else "Unknown",
            "attendance_date": str(record.attendance_date),
            "first_login": str(record.first_login_time) if record.first_login_time else None,
            "last_logout": str(record.last_logout_time) if record.last_logout_time else None,
            "total_hours": round(record.total_hours, 2),
            "total_sessions": record.total_sessions,
            "is_present": record.is_present,
            "is_half_day": record.is_half_day,
            "is_on_leave": record.is_on_leave,
            "leave_reason": record.leave_reason,
            "notes": record.notes
        }
        export_data["data"].append(data_row)
    
    return export_data
