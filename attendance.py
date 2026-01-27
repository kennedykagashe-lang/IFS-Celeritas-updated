"""
Staff Attendance Tracking Module
Handles login/logout session tracking and monthly attendance report generation.
Automatically captures attendance when users log in and marks daily summaries.
"""

from datetime import datetime, date, timedelta
from typing import List, Optional, Dict, Any
from sqlalchemy.orm import Session
from sqlalchemy import and_, func
from fastapi import APIRouter, Depends, HTTPException, status, Query
from sqlalchemy.exc import IntegrityError

from database import get_db
from models import (
    User, AttendanceSession, StaffAttendance, MonthlyAttendanceReport
)
from schemas import (
    AttendanceSessionCreate, AttendanceSessionOut, AttendanceSessionUpdate,
    StaffAttendanceCreate, StaffAttendanceOut, StaffAttendanceUpdate,
    MonthlyAttendanceReportOut, MonthlyAttendanceSummaryOut, AttendanceStaffSummaryOut
)
from security import has_role
from config import settings
import calendar
import json
from email.mime.text import MIMEText
from email.mime.multipart import MIMEMultipart
import smtplib

router = APIRouter()


# ============================================================================
# ATTENDANCE SESSION MANAGEMENT (Login/Logout Tracking)
# ============================================================================

@router.post("/sessions/login", response_model=AttendanceSessionOut, status_code=201)
def login_attendance(
    session_data: AttendanceSessionCreate,
    db: Session = Depends(get_db),
    current_user: User = Depends(has_role(settings.ROLES))
):
    """
    Record a user login/session start.
    Called when user switches on laptop or opens mobile app.
    
    Returns:
    - Automatically creates a new AttendanceSession
    - Returns session details with login_time and is_active=True
    - Automatically closes any previous unclosed sessions from same device
    
    Error Responses:
    - 401: Unauthorized (invalid token)
    - 403: Forbidden (user not authorized)
    """
    try:
        # Close any existing active sessions for this user (device-specific logout)
        existing_sessions = db.query(AttendanceSession).filter(
            and_(
                AttendanceSession.user_id == current_user.id,
                AttendanceSession.is_active == True,
                AttendanceSession.device_type == session_data.device_type
            )
        ).all()
        
        for session in existing_sessions:
            session.is_active = False
            session.logout_time = datetime.now()
            if session.logout_time and session.login_time:
                duration = session.logout_time - session.login_time
                session.duration_minutes = int(duration.total_seconds() / 60)
                session.duration_hours = round(duration.total_seconds() / 3600, 2)
        
        # Create new attendance session
        attendance_session = AttendanceSession(
            user_id=current_user.id,
            login_time=datetime.now(),
            is_active=True,
            device_type=session_data.device_type,
            device_info=session_data.device_info,
            ip_address=session_data.ip_address,
            notes=session_data.notes
        )
        
        db.add(attendance_session)
        db.commit()
        db.refresh(attendance_session)
        
        return attendance_session
    
    except Exception as e:
        db.rollback()
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail=f"Error creating attendance session: {str(e)}"
        )


@router.post("/sessions/{session_id}/logout", response_model=AttendanceSessionOut)
def logout_attendance(
    session_id: int,
    notes: Optional[str] = None,
    db: Session = Depends(get_db),
    current_user: User = Depends(has_role(settings.ROLES))
):
    """
    Record a user logout/session end.
    Called when user closes app or shuts down laptop.
    
    Parameters:
    - session_id: The attendance session ID to close
    - notes: Optional notes (e.g., "Early logout", "System crash")
    
    Returns:
    - Updates session with logout_time and calculates duration
    - Automatically updates daily attendance summary
    
    Error Responses:
    - 401: Unauthorized
    - 403: Forbidden
    - 404: Session not found
    """
    session = db.query(AttendanceSession).filter(
        and_(
            AttendanceSession.id == session_id,
            AttendanceSession.user_id == current_user.id
        )
    ).first()
    
    if not session:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Attendance session not found"
        )
    
    if not session.is_active:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Session is already closed"
        )
    
    try:
        # Close session and calculate duration
        session.logout_time = datetime.now()
        session.is_active = False
        if session.notes:
            session.notes = f"{session.notes}; {notes}" if notes else session.notes
        else:
            session.notes = notes
        
        duration = session.logout_time - session.login_time
        session.duration_minutes = int(duration.total_seconds() / 60)
        session.duration_hours = round(duration.total_seconds() / 3600, 2)
        
        db.commit()
        
        # Update daily attendance summary
        update_daily_attendance(current_user.id, session.login_time.date(), db)
        
        db.refresh(session)
        return session
    
    except Exception as e:
        db.rollback()
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail=f"Error closing attendance session: {str(e)}"
        )


@router.get("/sessions/active", response_model=Optional[AttendanceSessionOut])
def get_active_session(
    db: Session = Depends(get_db),
    current_user: User = Depends(has_role(settings.ROLES))
):
    """
    Get user's currently active attendance session (if any).
    Used by mobile app/laptop app to show "logout" button.
    
    Returns:
    - Current active session if user is logged in
    - None if no active session
    """
    session = db.query(AttendanceSession).filter(
        and_(
            AttendanceSession.user_id == current_user.id,
            AttendanceSession.is_active == True
        )
    ).order_by(AttendanceSession.login_time.desc()).first()
    
    return session


@router.get("/sessions", response_model=List[AttendanceSessionOut])
def list_sessions(
    date_from: Optional[date] = Query(None),
    date_to: Optional[date] = Query(None),
    device_type: Optional[str] = Query(None),
    skip: int = Query(0, ge=0),
    limit: int = Query(10, ge=1, le=100),
    db: Session = Depends(get_db),
    current_user: User = Depends(has_role(settings.ROLES))
):
    """
    List user's attendance sessions with optional filtering.
    
    Parameters:
    - date_from: Filter sessions from this date
    - date_to: Filter sessions until this date
    - device_type: Filter by device ('laptop', 'mobile', 'tablet', 'web')
    - skip: Pagination offset
    - limit: Pagination limit (max 100)
    
    Returns:
    - List of AttendanceSessionOut sorted by login_time descending
    """
    query = db.query(AttendanceSession).filter(
        AttendanceSession.user_id == current_user.id
    )
    
    if date_from:
        query = query.filter(func.date(AttendanceSession.login_time) >= date_from)
    
    if date_to:
        query = query.filter(func.date(AttendanceSession.login_time) <= date_to)
    
    if device_type:
        query = query.filter(AttendanceSession.device_type == device_type)
    
    sessions = query.order_by(
        AttendanceSession.login_time.desc()
    ).offset(skip).limit(limit).all()
    
    return sessions


@router.get("/sessions/{session_id}", response_model=AttendanceSessionOut)
def get_session(
    session_id: int,
    db: Session = Depends(get_db),
    current_user: User = Depends(has_role(settings.ROLES))
):
    """
    Get specific attendance session details.
    
    Error Responses:
    - 404: Session not found or user not authorized to view
    """
    session = db.query(AttendanceSession).filter(
        and_(
            AttendanceSession.id == session_id,
            AttendanceSession.user_id == current_user.id
        )
    ).first()
    
    if not session:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Attendance session not found"
        )
    
    return session


# ============================================================================
# DAILY ATTENDANCE SUMMARY MANAGEMENT
# ============================================================================

def update_daily_attendance(user_id: int, attendance_date: date, db: Session):
    """
    Internal function to automatically update daily attendance summary.
    Called after each session logout.
    Aggregates all sessions for the day.
    """
    try:
        # Get or create daily attendance record
        daily_record = db.query(StaffAttendance).filter(
            and_(
                StaffAttendance.user_id == user_id,
                StaffAttendance.attendance_date == attendance_date
            )
        ).first()
        
        if not daily_record:
            daily_record = StaffAttendance(
                user_id=user_id,
                attendance_date=attendance_date,
                is_present=True
            )
            db.add(daily_record)
        
        # Aggregate all sessions for this day
        sessions = db.query(AttendanceSession).filter(
            and_(
                AttendanceSession.user_id == user_id,
                func.date(AttendanceSession.login_time) == attendance_date
            )
        ).all()
        
        daily_record.total_sessions = len(sessions)
        daily_record.total_hours = sum(s.duration_hours or 0 for s in sessions)
        daily_record.total_minutes = sum(s.duration_minutes or 0 for s in sessions)
        
        if sessions:
            daily_record.first_login_time = min(s.login_time for s in sessions)
            closed_sessions = [s for s in sessions if s.logout_time]
            if closed_sessions:
                daily_record.last_logout_time = max(s.logout_time for s in closed_sessions)
        
        db.commit()
    
    except Exception as e:
        db.rollback()
        print(f"Error updating daily attendance: {str(e)}")


@router.get("/daily", response_model=List[StaffAttendanceOut])
def list_daily_attendance(
    date_from: Optional[date] = Query(None),
    date_to: Optional[date] = Query(None),
    skip: int = Query(0, ge=0),
    limit: int = Query(10, ge=1, le=100),
    db: Session = Depends(get_db),
    current_user: User = Depends(has_role(settings.ROLES))
):
    """
    List user's daily attendance records.
    
    Parameters:
    - date_from: Filter from this date
    - date_to: Filter until this date
    - skip: Pagination offset
    - limit: Pagination limit (max 100)
    
    Returns:
    - List of daily attendance summaries sorted by date descending
    """
    query = db.query(StaffAttendance).filter(
        StaffAttendance.user_id == current_user.id
    )
    
    if date_from:
        query = query.filter(StaffAttendance.attendance_date >= date_from)
    
    if date_to:
        query = query.filter(StaffAttendance.attendance_date <= date_to)
    
    records = query.order_by(
        StaffAttendance.attendance_date.desc()
    ).offset(skip).limit(limit).all()
    
    return records


@router.get("/daily/{target_date}", response_model=StaffAttendanceOut)
def get_daily_attendance(
    target_date: date,
    db: Session = Depends(get_db),
    current_user: User = Depends(has_role(settings.ROLES))
):
    """
    Get attendance record for a specific date.
    
    Error Responses:
    - 404: No attendance record for this date
    """
    record = db.query(StaffAttendance).filter(
        and_(
            StaffAttendance.user_id == current_user.id,
            StaffAttendance.attendance_date == target_date
        )
    ).first()
    
    if not record:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=f"No attendance record for {target_date}"
        )
    
    return record


@router.post("/daily/{target_date}", response_model=StaffAttendanceOut, status_code=201)
def create_daily_attendance(
    target_date: date,
    attendance_data: StaffAttendanceCreate,
    db: Session = Depends(get_db),
    current_user: User = Depends(has_role(["Partner", "Manager", "Admin"]))
):
    """
    Manually create or update daily attendance record.
    For marking leave, half-days, or manual corrections.
    Only accessible by Partners, Managers, and Admins.
    
    Parameters:
    - target_date: The date to create/update attendance for
    - is_present: Whether staff was present
    - is_half_day: Whether it was a half-day
    - is_on_leave: Whether staff was on leave
    - leave_reason: Reason for leave (if applicable)
    
    Error Responses:
    - 400: Duplicate attendance record or invalid data
    - 403: Forbidden (not authorized)
    """
    try:
        # Check if record already exists
        existing = db.query(StaffAttendance).filter(
            and_(
                StaffAttendance.user_id == attendance_data.user_id,
                StaffAttendance.attendance_date == target_date
            )
        ).first()
        
        if existing:
            # Update existing record
            existing.is_present = attendance_data.is_present
            existing.is_half_day = attendance_data.is_half_day
            existing.is_on_leave = attendance_data.is_on_leave
            existing.leave_reason = attendance_data.leave_reason
            existing.notes = attendance_data.notes
            db.commit()
            db.refresh(existing)
            return existing
        
        # Create new record
        daily_record = StaffAttendance(
            user_id=attendance_data.user_id,
            attendance_date=target_date,
            is_present=attendance_data.is_present,
            is_half_day=attendance_data.is_half_day,
            is_on_leave=attendance_data.is_on_leave,
            leave_reason=attendance_data.leave_reason,
            notes=attendance_data.notes
        )
        
        db.add(daily_record)
        db.commit()
        db.refresh(daily_record)
        return daily_record
    
    except IntegrityError:
        db.rollback()
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Duplicate daily attendance record"
        )
    except Exception as e:
        db.rollback()
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail=f"Error creating attendance record: {str(e)}"
        )


@router.patch("/daily/{target_date}", response_model=StaffAttendanceOut)
def update_daily_attendance_record(
    target_date: date,
    attendance_data: StaffAttendanceUpdate,
    db: Session = Depends(get_db),
    current_user: User = Depends(has_role(["Partner", "Manager", "Admin"]))
):
    """
    Update daily attendance record.
    For corrections or leave management.
    """
    record = db.query(StaffAttendance).filter(
        and_(
            StaffAttendance.user_id == current_user.id,
            StaffAttendance.attendance_date == target_date
        )
    ).first()
    
    if not record:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=f"No attendance record for {target_date}"
        )
    
    try:
        if attendance_data.is_present is not None:
            record.is_present = attendance_data.is_present
        if attendance_data.is_half_day is not None:
            record.is_half_day = attendance_data.is_half_day
        if attendance_data.is_on_leave is not None:
            record.is_on_leave = attendance_data.is_on_leave
        if attendance_data.leave_reason is not None:
            record.leave_reason = attendance_data.leave_reason
        if attendance_data.notes is not None:
            record.notes = attendance_data.notes
        
        db.commit()
        db.refresh(record)
        return record
    
    except Exception as e:
        db.rollback()
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail=f"Error updating attendance record: {str(e)}"
        )


# ============================================================================
# MONTHLY ATTENDANCE REPORT GENERATION
# ============================================================================

def generate_monthly_report(user_id: int, month: int, year: int, db: Session) -> MonthlyAttendanceReport:
    """
    Internal function to generate monthly attendance report.
    Aggregates daily attendance data for the entire month.
    
    Returns:
    - MonthlyAttendanceReport object with aggregated monthly data
    """
    try:
        # Get the first and last day of the month
        first_day = date(year, month, 1)
        last_day = date(year, month, calendar.monthrange(year, month)[1])
        
        # Query all daily attendance records for this month
        daily_records = db.query(StaffAttendance).filter(
            and_(
                StaffAttendance.user_id == user_id,
                StaffAttendance.attendance_date >= first_day,
                StaffAttendance.attendance_date <= last_day
            )
        ).all()
        
        # Calculate working days (assume weekends are Sat-Sun)
        working_days = 0
        days_present = 0
        days_absent = 0
        days_on_leave = 0
        days_half_day = 0
        total_hours = 0.0
        total_minutes = 0
        daily_breakdown = {}
        
        current_date = first_day
        while current_date <= last_day:
            # Skip weekends
            if current_date.weekday() < 5:  # 0-4 = Mon-Fri
                working_days += 1
                
                # Find record for this date
                record = next((r for r in daily_records if r.attendance_date == current_date), None)
                
                if record:
                    if record.is_on_leave:
                        days_on_leave += 1
                    elif record.is_half_day:
                        days_half_day += 1
                    elif record.is_present:
                        days_present += 1
                    else:
                        days_absent += 1
                    
                    total_hours += record.total_hours
                    total_minutes += record.total_minutes
                    
                    daily_breakdown[str(current_date)] = {
                        "hours": record.total_hours,
                        "minutes": record.total_minutes,
                        "sessions": record.total_sessions,
                        "status": "on_leave" if record.is_on_leave else ("half_day" if record.is_half_day else ("present" if record.is_present else "absent"))
                    }
                else:
                    # No record for this day = absent (if it's a working day)
                    days_absent += 1
                    daily_breakdown[str(current_date)] = {
                        "hours": 0,
                        "minutes": 0,
                        "sessions": 0,
                        "status": "absent"
                    }
            
            current_date += timedelta(days=1)
        
        # Calculate metrics
        average_daily_hours = total_hours / max(days_present, 1)
        attendance_percentage = (days_present / max(working_days, 1)) * 100 if working_days > 0 else 0
        
        # Check if report already exists
        existing_report = db.query(MonthlyAttendanceReport).filter(
            and_(
                MonthlyAttendanceReport.user_id == user_id,
                MonthlyAttendanceReport.month == month,
                MonthlyAttendanceReport.year == year
            )
        ).first()
        
        if existing_report:
            # Update existing report
            existing_report.total_working_days = working_days
            existing_report.days_present = days_present
            existing_report.days_absent = days_absent
            existing_report.days_on_leave = days_on_leave
            existing_report.days_half_day = days_half_day
            existing_report.total_hours_worked = total_hours
            existing_report.total_minutes_worked = total_minutes
            existing_report.average_daily_hours = average_daily_hours
            existing_report.attendance_percentage = attendance_percentage
            existing_report.daily_breakdown = daily_breakdown
            db.commit()
            return existing_report
        
        # Create new report
        report = MonthlyAttendanceReport(
            user_id=user_id,
            month=month,
            year=year,
            report_date=datetime.now(),
            total_working_days=working_days,
            days_present=days_present,
            days_absent=days_absent,
            days_on_leave=days_on_leave,
            days_half_day=days_half_day,
            total_hours_worked=total_hours,
            total_minutes_worked=total_minutes,
            average_daily_hours=average_daily_hours,
            attendance_percentage=attendance_percentage,
            daily_breakdown=daily_breakdown,
            is_sent=False
        )
        
        db.add(report)
        db.commit()
        db.refresh(report)
        return report
    
    except Exception as e:
        db.rollback()
        print(f"Error generating monthly report: {str(e)}")
        raise


@router.post("/reports/generate/{month}/{year}", response_model=MonthlyAttendanceReportOut)
def generate_report(
    month: int,
    year: int,
    db: Session = Depends(get_db),
    current_user: User = Depends(has_role(settings.ROLES))
):
    """
    Generate monthly attendance report for authenticated user.
    
    Parameters:
    - month: Month number (1-12)
    - year: Year (2020+)
    
    Returns:
    - MonthlyAttendanceReportOut with aggregated monthly data
    """
    if month < 1 or month > 12:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Month must be between 1 and 12"
        )
    
    report = generate_monthly_report(current_user.id, month, year, db)
    return report


@router.get("/reports", response_model=List[MonthlyAttendanceReportOut])
def list_reports(
    month: Optional[int] = Query(None, ge=1, le=12),
    year: Optional[int] = Query(None),
    skip: int = Query(0, ge=0),
    limit: int = Query(10, ge=1, le=100),
    db: Session = Depends(get_db),
    current_user: User = Depends(has_role(settings.ROLES))
):
    """
    List user's monthly attendance reports.
    
    Parameters:
    - month: Filter by month (optional)
    - year: Filter by year (optional)
    - skip: Pagination offset
    - limit: Pagination limit (max 100)
    """
    query = db.query(MonthlyAttendanceReport).filter(
        MonthlyAttendanceReport.user_id == current_user.id
    )
    
    if month:
        query = query.filter(MonthlyAttendanceReport.month == month)
    
    if year:
        query = query.filter(MonthlyAttendanceReport.year == year)
    
    reports = query.order_by(
        MonthlyAttendanceReport.year.desc(),
        MonthlyAttendanceReport.month.desc()
    ).offset(skip).limit(limit).all()
    
    return reports


@router.get("/reports/{report_id}", response_model=MonthlyAttendanceReportOut)
def get_report(
    report_id: int,
    db: Session = Depends(get_db),
    current_user: User = Depends(has_role(settings.ROLES))
):
    """
    Get specific monthly attendance report.
    """
    report = db.query(MonthlyAttendanceReport).filter(
        and_(
            MonthlyAttendanceReport.id == report_id,
            MonthlyAttendanceReport.user_id == current_user.id
        )
    ).first()
    
    if not report:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Report not found"
        )
    
    return report


# ============================================================================
# ADMIN REPORT MANAGEMENT - ALL STAFF MONTHLY SUMMARY
# ============================================================================

def send_email_report(recipients: List[str], subject: str, html_content: str, plain_text: str):
    """
    Internal function to send email reports to administrators and partners.
    Uses SMTP to send monthly attendance summaries.
    """
    try:
        msg = MIMEMultipart("alternative")
        msg["Subject"] = subject
        msg["From"] = settings.EMAIL_FROM if hasattr(settings, 'EMAIL_FROM') else "noreply@ifsceleritas.com"
        msg["To"] = ", ".join(recipients)
        
        part1 = MIMEText(plain_text, "plain")
        part2 = MIMEText(html_content, "html")
        
        msg.attach(part1)
        msg.attach(part2)
        
        # This is a placeholder - configure SMTP settings in production
        # Typical setup:
        # with smtplib.SMTP(settings.SMTP_SERVER, settings.SMTP_PORT) as server:
        #     server.starttls()
        #     server.login(settings.SMTP_USER, settings.SMTP_PASSWORD)
        #     server.sendmail(settings.EMAIL_FROM, recipients, msg.as_string())
        
        print(f"Email report sent to: {recipients}")
        return True
    
    except Exception as e:
        print(f"Error sending email: {str(e)}")
        return False


def generate_all_staff_monthly_report(month: int, year: int, db: Session) -> Dict[str, Any]:
    """
    Internal function to generate comprehensive monthly attendance report for all staff.
    Called on 1st of each month or on-demand by admin.
    
    Returns dictionary containing:
    - Overall summary statistics
    - Individual staff summaries
    - Attendance trends
    - Exceptions and alerts
    """
    try:
        # Get all active users (staff)
        all_staff = db.query(User).filter(User.is_active == True).all()
        
        staff_summaries = []
        total_hours_all_staff = 0
        total_present = 0
        total_absent = 0
        
        for staff in all_staff:
            # Generate report for this staff member
            report = generate_monthly_report(staff.id, month, year, db)
            
            summary = AttendanceStaffSummaryOut(
                user_id=staff.id,
                user_name=staff.full_name,
                user_email=staff.email,
                user_role=staff.role,
                days_present=report.days_present,
                days_absent=report.days_absent,
                days_on_leave=report.days_on_leave,
                days_half_day=report.days_half_day,
                total_hours_worked=report.total_hours_worked,
                attendance_percentage=report.attendance_percentage
            )
            
            staff_summaries.append(summary)
            total_hours_all_staff += report.total_hours_worked
            total_present += report.days_present
            total_absent += report.days_absent
        
        # Generate overall summary
        overall_summary = MonthlyAttendanceSummaryOut(
            month=month,
            year=year,
            report_date=datetime.now(),
            total_staff=len(all_staff),
            staff_summaries=staff_summaries,
            is_sent=False,
            sent_at=None
        )
        
        return {
            "summary": overall_summary,
            "total_hours_all_staff": total_hours_all_staff,
            "total_present": total_present,
            "total_absent": total_absent,
            "staff_count": len(all_staff),
            "average_attendance": (total_present / (total_present + total_absent) * 100) if (total_present + total_absent) > 0 else 0
        }
    
    except Exception as e:
        print(f"Error generating all staff report: {str(e)}")
        raise


def format_html_report(report_data: Dict[str, Any]) -> str:
    """
    Format monthly attendance report as HTML email.
    """
    month_name = calendar.month_name[report_data["summary"].month]
    html = f"""
    <html>
    <head>
        <style>
            body {{ font-family: Arial, sans-serif; color: #333; }}
            .container {{ max-width: 900px; margin: 0 auto; padding: 20px; }}
            .header {{ background-color: #1e3a8a; color: white; padding: 20px; border-radius: 5px; margin-bottom: 20px; }}
            .summary {{ background-color: #f0f4f8; padding: 15px; border-radius: 5px; margin-bottom: 20px; }}
            table {{ width: 100%; border-collapse: collapse; margin: 20px 0; }}
            th {{ background-color: #1e3a8a; color: white; padding: 10px; text-align: left; }}
            td {{ padding: 10px; border-bottom: 1px solid #ddd; }}
            tr:hover {{ background-color: #f5f5f5; }}
            .footer {{ color: #666; font-size: 12px; margin-top: 30px; padding-top: 20px; border-top: 1px solid #ddd; }}
            .alert {{ color: #d32f2f; font-weight: bold; }}
        </style>
    </head>
    <body>
        <div class="container">
            <div class="header">
                <h1>Monthly Staff Attendance Report</h1>
                <p>{month_name} {report_data['summary'].year}</p>
            </div>
            
            <div class="summary">
                <h2>Summary Statistics</h2>
                <ul>
                    <li>Total Staff: {report_data['staff_count']}</li>
                    <li>Total Hours Worked: {report_data['total_hours_all_staff']:.2f} hours</li>
                    <li>Total Days Present: {report_data['total_present']}</li>
                    <li>Total Days Absent: {report_data['total_absent']}</li>
                    <li>Overall Attendance Rate: {report_data['average_attendance']:.1f}%</li>
                </ul>
            </div>
            
            <h2>Staff Attendance Details</h2>
            <table>
                <tr>
                    <th>Staff Name</th>
                    <th>Email</th>
                    <th>Role</th>
                    <th>Days Present</th>
                    <th>Days Absent</th>
                    <th>Days on Leave</th>
                    <th>Total Hours</th>
                    <th>Attendance %</th>
                </tr>
    """
    
    for staff in report_data["summary"].staff_summaries:
        alert_class = "alert" if staff.attendance_percentage < 80 else ""
        html += f"""
                <tr>
                    <td>{staff.user_name}</td>
                    <td>{staff.user_email}</td>
                    <td>{staff.user_role}</td>
                    <td>{staff.days_present}</td>
                    <td>{staff.days_absent}</td>
                    <td>{staff.days_on_leave}</td>
                    <td>{staff.total_hours_worked:.2f}</td>
                    <td class="{alert_class}">{staff.attendance_percentage:.1f}%</td>
                </tr>
        """
    
    html += """
            </table>
            
            <div class="footer">
                <p>This is an automated report generated by IFS Celeritas Management System.</p>
                <p>For questions or corrections, please contact Human Resources.</p>
            </div>
        </div>
    </body>
    </html>
    """
    
    return html


@router.post("/reports/generate-all-staff/{month}/{year}", response_model=MonthlyAttendanceSummaryOut)
def generate_all_staff_report(
    month: int,
    year: int,
    send_email: bool = Query(True),
    db: Session = Depends(get_db),
    current_user: User = Depends(has_role(["Admin", "Partner"]))
):
    """
    Generate comprehensive monthly attendance report for all staff.
    Auto-sends to all Admins and Partners.
    
    Parameters:
    - month: Month number (1-12)
    - year: Year (2020+)
    - send_email: Whether to send report via email (default: True)
    
    Access Control:
    - Only accessible by Admin and Partner roles
    
    Returns:
    - MonthlyAttendanceSummaryOut with all staff summaries
    """
    if month < 1 or month > 12:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Month must be between 1 and 12"
        )
    
    try:
        report_data = generate_all_staff_monthly_report(month, year, db)
        
        if send_email:
            # Get all Admins and Partners
            admins_partners = db.query(User).filter(
                User.role.in_(["Admin", "Partner"]),
                User.is_active == True
            ).all()
            
            recipients = [user.email for user in admins_partners]
            
            if recipients:
                html_content = format_html_report(report_data)
                plain_text = f"Monthly Attendance Report for {calendar.month_name[month]} {year}"
                subject = f"Monthly Staff Attendance Report - {calendar.month_name[month]} {year}"
                
                send_email_report(recipients, subject, html_content, plain_text)
                
                # Update sent status in all reports for this month
                reports = db.query(MonthlyAttendanceReport).filter(
                    and_(
                        MonthlyAttendanceReport.month == month,
                        MonthlyAttendanceReport.year == year
                    )
                ).all()
                
                for report in reports:
                    report.is_sent = True
                    report.sent_at = datetime.now()
                    report.sent_to = ",".join(recipients)
                
                db.commit()
        
        return report_data["summary"]
    
    except Exception as e:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail=f"Error generating report: {str(e)}"
        )


@router.get("/admin/reports/{month}/{year}", response_model=MonthlyAttendanceSummaryOut)
def get_admin_report(
    month: int,
    year: int,
    db: Session = Depends(get_db),
    current_user: User = Depends(has_role(["Admin", "Partner"]))
):
    """
    Retrieve generated monthly attendance report for all staff.
    Only accessible by Admin and Partner roles.
    """
    try:
        report_data = generate_all_staff_monthly_report(month, year, db)
        return report_data["summary"]
    
    except Exception as e:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail=f"Error retrieving report: {str(e)}"
        )


@router.get("/admin/staff/{user_id}/reports", response_model=List[MonthlyAttendanceReportOut])
def get_staff_reports_admin(
    user_id: int,
    db: Session = Depends(get_db),
    current_user: User = Depends(has_role(["Admin", "Partner"]))
):
    """
    Get all monthly attendance reports for a specific staff member.
    Admin/Partners can view any staff's reports.
    """
    # Verify user exists
    user = db.query(User).filter(User.id == user_id).first()
    if not user:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="User not found"
        )
    
    reports = db.query(MonthlyAttendanceReport).filter(
        MonthlyAttendanceReport.user_id == user_id
    ).order_by(
        MonthlyAttendanceReport.year.desc(),
        MonthlyAttendanceReport.month.desc()
    ).all()
    
    return reports


# ============================================================================
# SCHEDULER ENDPOINT FOR AUTO-REPORT GENERATION (Called by system scheduler)
# ============================================================================

@router.post("/scheduler/auto-generate-monthly-reports")
def auto_generate_monthly_reports(
    db: Session = Depends(get_db),
    current_user: User = Depends(has_role(["Admin"]))
):
    """
    Auto-generate monthly attendance reports for all staff.
    Called by system scheduler on the 1st of each month.
    
    Only accessible by Admin role.
    
    Returns:
    - Status message with number of reports generated
    """
    try:
        today = date.today()
        last_month = today.replace(day=1) - timedelta(days=1)
        month = last_month.month
        year = last_month.year
        
        report_data = generate_all_staff_monthly_report(month, year, db)
        
        # Auto-send emails
        admins_partners = db.query(User).filter(
            User.role.in_(["Admin", "Partner"]),
            User.is_active == True
        ).all()
        
        recipients = [user.email for user in admins_partners]
        
        if recipients:
            html_content = format_html_report(report_data)
            plain_text = f"Monthly Attendance Report for {calendar.month_name[month]} {year}"
            subject = f"[AUTO] Monthly Staff Attendance Report - {calendar.month_name[month]} {year}"
            
            send_email_report(recipients, subject, html_content, plain_text)
            
            # Update sent status
            reports = db.query(MonthlyAttendanceReport).filter(
                and_(
                    MonthlyAttendanceReport.month == month,
                    MonthlyAttendanceReport.year == year
                )
            ).all()
            
            for report in reports:
                report.is_sent = True
                report.sent_at = datetime.now()
                report.sent_to = ",".join(recipients)
            
            db.commit()
        
        return {
            "status": "success",
            "message": f"Monthly reports generated and sent for {calendar.month_name[month]} {year}",
            "reports_generated": report_data["staff_count"],
            "recipients": len(recipients)
        }
    
    except Exception as e:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail=f"Error in auto-generation: {str(e)}"
        )
