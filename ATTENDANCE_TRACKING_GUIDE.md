# Staff Attendance Tracking System - Complete Implementation Guide

## 📋 Table of Contents

1. [Overview](#overview)
2. [How It Works](#how-it-works)
3. [Architecture](#architecture)
4. [API Endpoints](#api-endpoints)
5. [Database Models](#database-models)
6. [Implementation Details](#implementation-details)
7. [Monthly Report Generation](#monthly-report-generation)
8. [Integration Guide](#integration-guide)
9. [Testing Procedures](#testing-procedures)
10. [Troubleshooting](#troubleshooting)

---

## Overview

### Purpose
Automatically capture staff attendance from the moment they switch on their laptop or start using the mobile app until they switch off/stop using the app. Generate monthly attendance summaries and automatically send them to Administrators and Partners.

### Key Features
✅ **Automatic Session Tracking** - Captures login/logout automatically  
✅ **Daily Summaries** - Aggregates daily attendance metrics  
✅ **Monthly Reports** - Auto-generated monthly attendance summaries  
✅ **Email Notifications** - Automatically sends reports to Admin/Partners  
✅ **Attendance Analytics** - Tracks hours worked, attendance percentage  
✅ **Leave Management** - Supports marking leave, half-days  
✅ **Device Tracking** - Records laptop, mobile, tablet, web sessions  
✅ **Audit Trail** - IP address and device information logging  

### Business Benefits
- **Accountability**: Track staff work hours automatically
- **Compliance**: Maintain audit trail for regulatory requirements
- **Analytics**: Understand team utilization and productivity
- **Efficiency**: Eliminate manual attendance marking
- **Management**: Identify patterns and address attendance issues
- **Planning**: Better resource allocation based on attendance data

---

## How It Works

### User Journey - Step by Step

#### **Step 1: Staff Starts Working**
```
User switches on laptop/opens mobile app
    ↓
Attendance system records login
    ↓
Session created with check-in time
    ↓
API returns session ID to client
```

**What happens:**
- `POST /api/v1/attendance/sessions/login` is called
- System creates `AttendanceSession` record
- Returns session details including session ID
- Client stores session ID for logout

#### **Step 2: Staff Works During the Day**
```
Staff member can work, switch devices, restart app
    ↓
Each device change = new session
    ↓
Multiple sessions on same day are aggregated
```

**What happens:**
- Staff might have multiple sessions (lunch break, device change, etc.)
- Each session is tracked independently
- System automatically closes previous sessions on same device
- Daily summary aggregates all sessions

#### **Step 3: Staff Finishes Working**
```
User switches off laptop/closes mobile app
    ↓
Attendance system records logout
    ↓
Session duration calculated
    ↓
Daily summary updated
```

**What happens:**
- `POST /api/v1/attendance/sessions/{id}/logout` is called
- Duration calculated: logout_time - login_time
- Session marked as inactive
- Daily attendance record updated with totals

#### **Step 4: Monthly Report Generation**
```
1st of each month (automated) OR on-demand (manual)
    ↓
System aggregates all staff attendance for previous month
    ↓
Calculates attendance percentage, working hours, days present
    ↓
Generates HTML report
    ↓
Sends email to all Admins and Partners
```

**What happens:**
- `POST /api/v1/attendance/reports/generate-all-staff/{month}/{year}`
- System processes all staff attendance data
- Calculates monthly metrics
- Formats professional HTML email
- Sends to Admin and Partner roles
- Marks reports as sent with timestamp

### Timeline Example - Single Day

```
09:00 AM - User logs in via laptop
  → Session #1 created (laptop, 09:00)
  
13:00 PM - User closes laptop (lunch)
  → Session #1 closed (4 hours)
  
14:00 PM - User opens laptop again
  → Session #1 closed automatically
  → Session #2 created (laptop, 14:00)
  
18:00 PM - User shuts down
  → Session #2 closed (4 hours)

Daily Summary:
  • Total sessions: 2
  • Total hours: 8.0
  • First login: 09:00 AM
  • Last logout: 18:00 PM
  • Status: Present
```

---

## Architecture

### System Components

```
┌─────────────────────────────────────────────────────────┐
│           STAFF ATTENDANCE TRACKING SYSTEM              │
├─────────────────────────────────────────────────────────┤
│                                                         │
│  Client Layer                                           │
│  ├─ Web App                                             │
│  ├─ Mobile App                                          │
│  └─ Laptop Client                                       │
│         ↓                                               │
│  API Layer (FastAPI)                                    │
│  ├─ Session Management                                 │
│  ├─ Daily Summaries                                    │
│  ├─ Monthly Reports                                    │
│  └─ Admin Operations                                   │
│         ↓                                               │
│  Business Logic Layer                                  │
│  ├─ Session Tracking                                  │
│  ├─ Duration Calculation                              │
│  ├─ Daily Aggregation                                 │
│  └─ Report Generation                                 │
│         ↓                                               │
│  Data Layer (SQLAlchemy ORM)                          │
│  ├─ AttendanceSession                                 │
│  ├─ StaffAttendance                                   │
│  ├─ MonthlyAttendanceReport                           │
│  └─ User                                              │
│         ↓                                               │
│  Database (SQLite/PostgreSQL)                          │
│  └─ Persistent Storage                                │
│                                                         │
└─────────────────────────────────────────────────────────┘
```

### Data Flow

```
Login Event
    ↓
Create AttendanceSession
    ↓
User works...
    ↓
Logout Event
    ↓
Calculate Duration
    ↓
Update StaffAttendance (daily summary)
    ↓
(End of month)
    ↓
Aggregate all StaffAttendance → MonthlyAttendanceReport
    ↓
Generate HTML Report
    ↓
Send Email to Admins/Partners
```

### Database Schema

#### AttendanceSession Table
```sql
CREATE TABLE attendance_sessions (
    id INTEGER PRIMARY KEY,
    user_id INTEGER FOREIGN KEY,
    login_time DATETIME,
    logout_time DATETIME,
    duration_minutes INTEGER,
    duration_hours FLOAT,
    is_active BOOLEAN DEFAULT true,
    device_type VARCHAR,          -- 'laptop', 'mobile', 'tablet', 'web'
    device_info VARCHAR,
    ip_address VARCHAR,
    notes TEXT,
    created_at DATETIME,
    updated_at DATETIME
)
```

#### StaffAttendance Table
```sql
CREATE TABLE staff_attendance (
    id INTEGER PRIMARY KEY,
    user_id INTEGER FOREIGN KEY,
    attendance_date DATE,
    total_sessions INTEGER,
    total_hours FLOAT,
    total_minutes INTEGER,
    first_login_time DATETIME,
    last_logout_time DATETIME,
    is_present BOOLEAN DEFAULT true,
    is_half_day BOOLEAN DEFAULT false,
    is_on_leave BOOLEAN DEFAULT false,
    leave_reason VARCHAR,
    notes TEXT,
    created_at DATETIME,
    updated_at DATETIME,
    UNIQUE(user_id, attendance_date)
)
```

#### MonthlyAttendanceReport Table
```sql
CREATE TABLE monthly_attendance_reports (
    id INTEGER PRIMARY KEY,
    user_id INTEGER FOREIGN KEY,
    month INTEGER,              -- 1-12
    year INTEGER,
    report_date DATETIME,
    total_working_days INTEGER,
    days_present INTEGER,
    days_absent INTEGER,
    days_on_leave INTEGER,
    days_half_day INTEGER,
    total_hours_worked FLOAT,
    total_minutes_worked INTEGER,
    average_daily_hours FLOAT,
    attendance_percentage FLOAT,
    daily_breakdown JSON,
    is_sent BOOLEAN DEFAULT false,
    sent_at DATETIME,
    sent_to VARCHAR,            -- comma-separated emails
    created_at DATETIME,
    updated_at DATETIME,
    UNIQUE(user_id, month, year)
)
```

---

## API Endpoints

### 1. Session Management

#### Login / Check-In
```http
POST /api/v1/attendance/sessions/login
Content-Type: application/json
Authorization: Bearer <token>

Request Body:
{
    "device_type": "laptop",        // or "mobile", "tablet", "web"
    "device_info": "Windows 11",
    "ip_address": "192.168.1.100",
    "notes": "Optional notes"
}

Response (201 Created):
{
    "id": 1,
    "user_id": 5,
    "login_time": "2024-11-27T09:00:00",
    "logout_time": null,
    "duration_minutes": null,
    "duration_hours": null,
    "is_active": true,
    "device_type": "laptop",
    "device_info": "Windows 11",
    "ip_address": "192.168.1.100",
    "notes": "Optional notes",
    "created_at": "2024-11-27T09:00:00"
}
```

**Error Responses:**
- `401 Unauthorized` - Invalid/missing token
- `403 Forbidden` - User not authorized
- `400 Bad Request` - Invalid device type

---

#### Logout / Check-Out
```http
POST /api/v1/attendance/sessions/{session_id}/logout
Content-Type: application/json
Authorization: Bearer <token>

Query Parameters:
- notes (optional): "Early logout" or other notes

Response (200 OK):
{
    "id": 1,
    "user_id": 5,
    "login_time": "2024-11-27T09:00:00",
    "logout_time": "2024-11-27T17:00:00",
    "duration_minutes": 480,
    "duration_hours": 8.0,
    "is_active": false,
    "device_type": "laptop",
    "device_info": "Windows 11",
    "ip_address": "192.168.1.100",
    "notes": "Early logout",
    "created_at": "2024-11-27T09:00:00",
    "updated_at": "2024-11-27T17:00:00"
}
```

**Error Responses:**
- `404 Not Found` - Session doesn't exist
- `400 Bad Request` - Session already closed

---

#### Get Active Session
```http
GET /api/v1/attendance/sessions/active
Authorization: Bearer <token>

Response (200 OK):
{
    "id": 1,
    "user_id": 5,
    "login_time": "2024-11-27T09:00:00",
    "logout_time": null,
    "duration_minutes": null,
    "duration_hours": null,
    "is_active": true,
    ...
}

Response (200 OK - No active session):
null
```

**Used by:** Mobile app and laptop client to determine if user is currently logged in

---

#### List Sessions
```http
GET /api/v1/attendance/sessions
Authorization: Bearer <token>

Query Parameters:
- date_from (optional): "2024-01-01"
- date_to (optional): "2024-01-31"
- device_type (optional): "laptop" or "mobile"
- skip (optional): 0
- limit (optional): 10 (max 100)

Response (200 OK):
[
    {
        "id": 1,
        "user_id": 5,
        "login_time": "2024-11-27T09:00:00",
        "logout_time": "2024-11-27T17:00:00",
        "duration_minutes": 480,
        "duration_hours": 8.0,
        ...
    }
]
```

---

#### Get Session Details
```http
GET /api/v1/attendance/sessions/{session_id}
Authorization: Bearer <token>

Response (200 OK):
{
    "id": 1,
    "user_id": 5,
    ...
}
```

---

### 2. Daily Attendance

#### List Daily Attendance
```http
GET /api/v1/attendance/daily
Authorization: Bearer <token>

Query Parameters:
- date_from (optional): "2024-01-01"
- date_to (optional): "2024-01-31"
- skip (optional): 0
- limit (optional): 10

Response (200 OK):
[
    {
        "id": 1,
        "user_id": 5,
        "attendance_date": "2024-11-27",
        "total_sessions": 2,
        "total_hours": 8.0,
        "total_minutes": 480,
        "first_login_time": "2024-11-27T09:00:00",
        "last_logout_time": "2024-11-27T17:00:00",
        "is_present": true,
        "is_half_day": false,
        "is_on_leave": false,
        "leave_reason": null,
        "notes": null,
        "created_at": "2024-11-27T17:30:00"
    }
]
```

---

#### Get Daily Attendance for Specific Date
```http
GET /api/v1/attendance/daily/{target_date}
Authorization: Bearer <token>

Response (200 OK):
{
    "id": 1,
    "user_id": 5,
    "attendance_date": "2024-11-27",
    "total_sessions": 2,
    "total_hours": 8.0,
    ...
}
```

---

#### Create/Update Daily Attendance (Manual)
```http
POST /api/v1/attendance/daily/{target_date}
Content-Type: application/json
Authorization: Bearer <token>
User Role: Partner, Manager, or Admin

Request Body:
{
    "user_id": 5,
    "is_present": true,
    "is_half_day": false,
    "is_on_leave": false,
    "leave_reason": null,
    "notes": "Manual entry for correction"
}

Response (201 Created):
{
    "id": 1,
    "user_id": 5,
    "attendance_date": "2024-11-27",
    "is_present": true,
    "is_half_day": false,
    "is_on_leave": false,
    ...
}
```

---

#### Update Daily Attendance (Patch)
```http
PATCH /api/v1/attendance/daily/{target_date}
Content-Type: application/json
Authorization: Bearer <token>
User Role: Partner, Manager, or Admin

Request Body:
{
    "is_on_leave": true,
    "leave_reason": "Sick leave"
}

Response (200 OK):
{
    "id": 1,
    "user_id": 5,
    "attendance_date": "2024-11-27",
    "is_on_leave": true,
    "leave_reason": "Sick leave",
    ...
}
```

---

### 3. Monthly Reports

#### Generate Monthly Report (Single User)
```http
POST /api/v1/attendance/reports/generate/{month}/{year}
Authorization: Bearer <token>

Query Parameters:
- month (required): 1-12
- year (required): 2020+

Response (200 OK):
{
    "id": 1,
    "user_id": 5,
    "month": 11,
    "year": 2024,
    "report_date": "2024-11-27T10:00:00",
    "total_working_days": 20,
    "days_present": 18,
    "days_absent": 2,
    "days_on_leave": 0,
    "days_half_day": 0,
    "total_hours_worked": 144.0,
    "total_minutes_worked": 8640,
    "average_daily_hours": 8.0,
    "attendance_percentage": 90.0,
    "daily_breakdown": { ... },
    "is_sent": false,
    "sent_at": null,
    "sent_to": null
}
```

---

#### Generate All Staff Monthly Report (Admin/Partner)
```http
POST /api/v1/attendance/reports/generate-all-staff/{month}/{year}
Authorization: Bearer <token>
User Role: Admin or Partner

Query Parameters:
- month (required): 1-12
- year (required): 2020+
- send_email (optional): true (sends to all Admins/Partners)

Response (200 OK):
{
    "month": 11,
    "year": 2024,
    "report_date": "2024-11-27T10:00:00",
    "total_staff": 25,
    "staff_summaries": [
        {
            "user_id": 5,
            "user_name": "John Doe",
            "user_email": "john@company.com",
            "user_role": "Associate",
            "days_present": 18,
            "days_absent": 2,
            "days_on_leave": 0,
            "days_half_day": 0,
            "total_hours_worked": 144.0,
            "attendance_percentage": 90.0
        },
        ...
    ],
    "is_sent": true,
    "sent_at": "2024-11-27T10:05:00"
}
```

---

#### Get Monthly Report
```http
GET /api/v1/attendance/reports
Authorization: Bearer <token>

Query Parameters:
- month (optional): 1-12
- year (optional): 2020+
- skip (optional): 0
- limit (optional): 10

Response (200 OK):
[
    {
        "id": 1,
        "user_id": 5,
        "month": 11,
        "year": 2024,
        ...
    }
]
```

---

#### Get Specific Monthly Report
```http
GET /api/v1/attendance/reports/{report_id}
Authorization: Bearer <token>

Response (200 OK):
{
    "id": 1,
    "user_id": 5,
    "month": 11,
    "year": 2024,
    ...
}
```

---

#### Get All Staff Reports (Admin/Partner)
```http
GET /api/v1/attendance/admin/reports/{month}/{year}
Authorization: Bearer <token>
User Role: Admin or Partner

Response (200 OK):
{
    "month": 11,
    "year": 2024,
    "total_staff": 25,
    "staff_summaries": [...]
}
```

---

#### Get Staff Reports (Admin/Partner)
```http
GET /api/v1/attendance/admin/staff/{user_id}/reports
Authorization: Bearer <token>
User Role: Admin or Partner

Response (200 OK):
[
    {
        "id": 1,
        "user_id": 5,
        "month": 10,
        "year": 2024,
        ...
    },
    {
        "id": 2,
        "user_id": 5,
        "month": 11,
        "year": 2024,
        ...
    }
]
```

---

### 4. Admin Operations

#### Auto-Generate Monthly Reports (Scheduler)
```http
POST /api/v1/attendance/scheduler/auto-generate-monthly-reports
Authorization: Bearer <token>
User Role: Admin (only)

Response (200 OK):
{
    "status": "success",
    "message": "Monthly reports generated and sent for November 2024",
    "reports_generated": 25,
    "recipients": 3
}
```

**Called automatically:** 1st of each month at scheduled time

---

## Database Models

### AttendanceSession Model

```python
class AttendanceSession(Base):
    """
    Tracks individual staff login/logout sessions.
    When a staff member switches on their laptop or starts using the mobile app,
    a session is created. When they logout/close the app, the session ends.
    """
    __tablename__ = "attendance_sessions"
    
    # Primary Key
    id: int = Column(Integer, primary_key=True, index=True)
    
    # Foreign Key
    user_id: int = Column(Integer, ForeignKey("users.id"), nullable=False, index=True)
    
    # Session Timing
    login_time: datetime = Column(DateTime, default=func.now(), nullable=False, index=True)
    logout_time: Optional[datetime] = Column(DateTime, nullable=True, index=True)
    
    # Duration Calculation (calculated when session ends)
    duration_minutes: Optional[int] = Column(Integer, nullable=True)
    duration_hours: Optional[float] = Column(Float, nullable=True)
    
    # Session Status
    is_active: bool = Column(Boolean, default=True, index=True)
    
    # Device Information
    device_type: Optional[str] = Column(String, nullable=True)  # 'laptop', 'mobile', 'tablet', 'web'
    device_info: Optional[str] = Column(String, nullable=True)  # User agent, device name
    ip_address: Optional[str] = Column(String, nullable=True)  # IP address for audit
    
    # Notes
    notes: Optional[str] = Column(Text, nullable=True)
    
    # Relationships
    user = relationship("User", back_populates="attendance_sessions")
```

**Key Fields:**
- `login_time`: When session started
- `logout_time`: When session ended (NULL while active)
- `duration_hours`: Automatically calculated when logout
- `device_type`: Identifies device (laptop, mobile, etc.)
- `ip_address`: Audit trail for security

---

### StaffAttendance Model

```python
class StaffAttendance(Base):
    """
    Daily attendance summary for each staff member.
    Auto-generated from AttendanceSession data.
    Aggregates all sessions for a single day.
    """
    __tablename__ = "staff_attendance"
    
    # Primary Key
    id: int = Column(Integer, primary_key=True, index=True)
    
    # Foreign Key
    user_id: int = Column(Integer, ForeignKey("users.id"), nullable=False, index=True)
    
    # Date
    attendance_date: date = Column(Date, nullable=False, index=True)
    
    # Daily Metrics (aggregated from all sessions)
    total_sessions: int = Column(Integer, default=0)  # Number of login/logout cycles
    total_hours: float = Column(Float, default=0)     # Total hours for the day
    total_minutes: int = Column(Integer, default=0)   # Total minutes for the day
    
    # First/Last times of the day
    first_login_time: Optional[datetime] = Column(DateTime, nullable=True)
    last_logout_time: Optional[datetime] = Column(DateTime, nullable=True)
    
    # Status Flags
    is_present: bool = Column(Boolean, default=True)   # Attended work
    is_half_day: bool = Column(Boolean, default=False) # Working half-day
    is_on_leave: bool = Column(Boolean, default=False) # On leave
    leave_reason: Optional[str] = Column(String, nullable=True)  # Reason for leave
    
    # Notes
    notes: Optional[str] = Column(Text, nullable=True)
    
    # Constraints
    __table_args__ = (
        UniqueConstraint('user_id', 'attendance_date', name='unique_user_daily_attendance'),
    )
    
    # Relationships
    user = relationship("User", back_populates="daily_attendance")
```

**Key Decisions:**
- One record per user per day
- Auto-created from attendance sessions
- Can be manually created for leave, corrections
- Status flags for different absence types

---

### MonthlyAttendanceReport Model

```python
class MonthlyAttendanceReport(Base):
    """
    Monthly attendance summary report for staff.
    Auto-generated on the 1st of each month or on-demand.
    Aggregates daily attendance data for the previous month.
    """
    __tablename__ = "monthly_attendance_reports"
    
    # Primary Key
    id: int = Column(Integer, primary_key=True, index=True)
    
    # Foreign Key
    user_id: int = Column(Integer, ForeignKey("users.id"), nullable=False, index=True)
    
    # Report Period
    month: int = Column(Integer, nullable=False)  # 1-12
    year: int = Column(Integer, nullable=False)   # e.g., 2024
    report_date: datetime = Column(DateTime, default=func.now(), nullable=False)
    
    # Monthly Metrics
    total_working_days: int = Column(Integer, default=0)  # Excluding weekends
    days_present: int = Column(Integer, default=0)        # Attended
    days_absent: int = Column(Integer, default=0)         # Didn't attend
    days_on_leave: int = Column(Integer, default=0)       # Approved leave
    days_half_day: int = Column(Integer, default=0)       # Half-day work
    
    # Time Metrics
    total_hours_worked: float = Column(Float, default=0)      # Total hours
    total_minutes_worked: int = Column(Integer, default=0)    # Total minutes
    average_daily_hours: float = Column(Float, default=0)     # Hours per day
    
    # Attendance Percentage
    attendance_percentage: float = Column(Float, default=0)   # (present/working_days)*100
    
    # Daily Breakdown
    daily_breakdown: dict = Column(JSON, nullable=True)  # Detailed daily data
    
    # Email Status
    is_sent: bool = Column(Boolean, default=False)
    sent_at: Optional[datetime] = Column(DateTime, nullable=True)
    sent_to: Optional[str] = Column(String, nullable=True)  # Comma-separated emails
    
    # Constraints
    __table_args__ = (
        UniqueConstraint('user_id', 'month', 'year', name='unique_user_monthly_report'),
    )
    
    # Relationships
    user = relationship("User", back_populates="monthly_attendance_reports")
```

**Key Features:**
- One record per user per month
- Automatically excludes weekends
- Calculates attendance percentage
- Stores JSON for detailed daily breakdown
- Tracks email sending for audit

---

## Implementation Details

### Session Management Logic

#### When User Logs In:
```python
1. Check if active session exists on same device
2. If yes, close previous session (calculate duration)
3. Create new AttendanceSession
4. Set is_active = True
5. Return session ID to client
```

#### When User Logs Out:
```python
1. Find session by ID and user
2. Verify session is active
3. Set logout_time = now()
4. Calculate duration = logout_time - login_time
5. Set is_active = False
6. Update StaffAttendance (daily summary)
7. Return updated session
```

#### Daily Summary Update:
```python
Triggered after each logout:
1. Find all sessions for user on that date
2. Sum duration_hours from all sessions
3. Count total sessions
4. Set first_login_time = earliest login
5. Set last_logout_time = latest logout
6. Update StaffAttendance record
```

### Monthly Report Generation

#### When Report Triggered:
```python
For each staff member:
  1. Get all StaffAttendance records for month
  2. Count days by type (present, absent, leave, half-day)
  3. Sum total_hours from all days
  4. Calculate working days (exclude weekends)
  5. Calculate attendance_percentage = (days_present / working_days) * 100
  6. Create MonthlyAttendanceReport
  
If sending emails:
  7. Get all Admin and Partner users
  8. Format HTML report with staff summaries
  9. Send email to each recipient
  10. Mark report as sent with timestamp
```

### Email Report Format

**HTML Email Contains:**
- Report header with month/year
- Summary statistics (total staff, hours, attendance rate)
- Staff table with columns:
  - Staff Name
  - Email
  - Role
  - Days Present
  - Days Absent
  - Days on Leave
  - Total Hours
  - Attendance %
- Footer with generation timestamp

**Recipients:**
- All users with role = "Admin"
- All users with role = "Partner"

---

## Monthly Report Generation

### Automatic Generation (Scheduler)

**Trigger:** 1st of each month (configurable via scheduler)

**Process:**
```
Cron job on 1st of month at 06:00 AM
    ↓
POST /api/v1/attendance/scheduler/auto-generate-monthly-reports
    ↓
System generates reports for all staff
    ↓
Email sent to all Admins and Partners
    ↓
Logged in system for audit trail
```

**Configuration Needed:**
1. Set up cron job or task scheduler
2. Call endpoint with system admin credentials
3. Monitor job logs for success/failure

### Manual Generation (On-Demand)

**Access:** Admin and Partner roles only

**Endpoint:**
```http
POST /api/v1/attendance/reports/generate-all-staff/{month}/{year}
?send_email=true
```

**Use Cases:**
- Regenerate report if errors found
- Generate report for previous months
- Re-send report if email failed

### Report Content

**Monthly metrics calculated:**
- Total working days (Mon-Fri, excluding holidays)
- Days present (actually worked)
- Days absent (no login recorded)
- Days on leave (marked as leave)
- Days half-day (less than standard hours)
- Total hours worked
- Average daily hours
- Attendance percentage

**Daily breakdown includes:**
```json
{
  "2024-11-01": {
    "hours": 8.0,
    "minutes": 480,
    "sessions": 2,
    "status": "present"
  },
  "2024-11-02": {
    "hours": 4.0,
    "minutes": 240,
    "sessions": 1,
    "status": "half_day"
  },
  "2024-11-03": {
    "hours": 0,
    "minutes": 0,
    "sessions": 0,
    "status": "on_leave"
  }
}
```

---

## Integration Guide

### Client-Side Integration

#### Web App (React/Vue/Angular)

```javascript
// Start session when app initializes
async function startAttendanceSession() {
    const response = await fetch('/api/v1/attendance/sessions/login', {
        method: 'POST',
        headers: {
            'Authorization': `Bearer ${authToken}`,
            'Content-Type': 'application/json'
        },
        body: JSON.stringify({
            device_type: 'web',
            device_info: navigator.userAgent,
            ip_address: clientIp // Get from server
        })
    });
    
    const session = await response.json();
    sessionStorage.setItem('attendanceSessionId', session.id);
}

// End session on logout
async function endAttendanceSession() {
    const sessionId = sessionStorage.getItem('attendanceSessionId');
    if (!sessionId) return;
    
    await fetch(`/api/v1/attendance/sessions/${sessionId}/logout`, {
        method: 'POST',
        headers: {
            'Authorization': `Bearer ${authToken}`,
            'Content-Type': 'application/json'
        }
    });
    
    sessionStorage.removeItem('attendanceSessionId');
}

// Check if already logged in
async function checkActiveSession() {
    const response = await fetch('/api/v1/attendance/sessions/active', {
        headers: {
            'Authorization': `Bearer ${authToken}`
        }
    });
    
    return await response.json();
}
```

#### Mobile App (Flutter/React Native)

```dart
// Flutter example
import 'package:http/http.dart' as http;

Future<void> startAttendance() async {
    final response = await http.post(
        Uri.parse('${apiBaseUrl}/api/v1/attendance/sessions/login'),
        headers: {
            'Authorization': 'Bearer $token',
            'Content-Type': 'application/json',
        },
        body: jsonEncode({
            'device_type': 'mobile',
            'device_info': _getDeviceInfo(),
            'ip_address': _getIpAddress(),
        }),
    );
    
    if (response.statusCode == 201) {
        final session = jsonDecode(response.body);
        await storage.write(key: 'sessionId', value: session['id'].toString());
    }
}

Future<void> endAttendance() async {
    final sessionId = await storage.read(key: 'sessionId');
    if (sessionId == null) return;
    
    await http.post(
        Uri.parse('${apiBaseUrl}/api/v1/attendance/sessions/$sessionId/logout'),
        headers: {
            'Authorization': 'Bearer $token',
        },
    );
    
    await storage.delete(key: 'sessionId');
}
```

#### Desktop Client (Electron)

```javascript
// Electron example
const electron = require('electron');

const { ipcMain } = electron;

// Start session on app startup
ipcMain.handle('attendance:start', async (event) => {
    const response = await fetch(`${API_URL}/api/v1/attendance/sessions/login`, {
        method: 'POST',
        headers: {
            'Authorization': `Bearer ${authToken}`,
            'Content-Type': 'application/json'
        },
        body: JSON.stringify({
            device_type: 'laptop',
            device_info: `${os.platform()} ${os.arch()}`,
            ip_address: getLocalIp()
        })
    });
    
    const session = await response.json();
    sessionId = session.id;
    return session;
});

// End session before app closes
ipcMain.handle('attendance:end', async (event) => {
    if (!sessionId) return;
    
    await fetch(`${API_URL}/api/v1/attendance/sessions/${sessionId}/logout`, {
        method: 'POST',
        headers: {
            'Authorization': `Bearer ${authToken}`
        }
    });
});

app.on('before-quit', async () => {
    await ipcMain.invoke('attendance:end');
});
```

### Laptop Client Integration

**For Windows:**
```batch
@echo off
REM Add to Startup folder to run on login
cd %APPDATA%\Microsoft\Windows\Start Menu\Programs\Startup
REM Start attendance client
start "" "C:\path\to\attendance-client.exe"
```

**For macOS:**
```bash
# Add to LaunchAgents
~/Library/LaunchAgents/com.ifsceleritas.attendance.plist

<?xml version="1.0" encoding="UTF-8"?>
<!DOCTYPE plist PUBLIC "-//Apple//DTD PLIST 1.0//EN" "http://www.apple.com/DTDs/PropertyList-1.0.dtd">
<plist version="1.0">
<dict>
    <key>Label</key>
    <string>com.ifsceleritas.attendance</string>
    <key>ProgramArguments</key>
    <array>
        <string>/usr/local/bin/attendance-client</string>
    </array>
    <key>RunAtLoad</key>
    <true/>
    <key>KeepAlive</key>
    <true/>
</dict>
</plist>
```

**For Linux:**
```bash
# Add to ~/.config/autostart/
[Desktop Entry]
Type=Application
Name=IFS Attendance Client
Exec=/usr/bin/attendance-client
AutomaticRestart=true
```

---

## Testing Procedures

### Manual Testing

#### Test 1: Basic Login
```
1. Call POST /api/v1/attendance/sessions/login
2. Verify response includes session ID
3. Verify is_active = true
4. Verify login_time is set
5. Verify logout_time is null
```

#### Test 2: Basic Logout
```
1. Note the session ID from Test 1
2. Call POST /api/v1/attendance/sessions/{id}/logout
3. Verify response includes session ID
4. Verify is_active = false
5. Verify logout_time is set
6. Verify duration_hours is calculated
7. Verify duration_hours > 0
```

#### Test 3: Multiple Sessions
```
1. Login with device_type="laptop"
2. Verify session 1 created
3. Login again with device_type="laptop" (same device)
4. Verify session 1 is auto-closed
5. Verify session 2 created and is_active=true
```

#### Test 4: Daily Summary
```
1. Create 3 sessions with different times
   - Session 1: 09:00-12:00 (3 hours)
   - Session 2: 13:00-17:00 (4 hours)
   - Session 3: 18:00-19:00 (1 hour)
2. Call GET /api/v1/attendance/daily/2024-11-27
3. Verify total_hours = 8.0
4. Verify total_sessions = 3
5. Verify first_login_time = 09:00
6. Verify last_logout_time = 19:00
```

#### Test 5: Monthly Report Generation
```
1. Create attendance records for full month
2. Call POST /api/v1/attendance/reports/generate/11/2024
3. Verify report created
4. Verify days_present calculated correctly
5. Verify attendance_percentage calculated
6. Verify total_hours_worked summed correctly
```

#### Test 6: All Staff Report
```
1. As Admin, call POST /api/v1/attendance/reports/generate-all-staff/11/2024?send_email=true
2. Verify response includes all staff
3. Verify summary statistics calculated
4. Check email sent to admin/partners
5. Verify report marked as_sent=true
```

### Automated Testing (Pytest)

```python
import pytest
from fastapi.testclient import TestClient
from datetime import datetime, timedelta

client = TestClient(app)

@pytest.fixture
def auth_headers():
    # Login and get token
    response = client.post("/api/v1/auth/token", json={
        "email": "test@company.com",
        "password": "password123"
    })
    token = response.json()["access_token"]
    return {"Authorization": f"Bearer {token}"}

def test_login_session(auth_headers):
    response = client.post(
        "/api/v1/attendance/sessions/login",
        headers=auth_headers,
        json={
            "device_type": "laptop",
            "device_info": "Test",
            "ip_address": "127.0.0.1"
        }
    )
    assert response.status_code == 201
    data = response.json()
    assert data["is_active"] == True
    assert data["logout_time"] is None
    assert "id" in data

def test_logout_session(auth_headers):
    # Create session first
    login_resp = client.post(
        "/api/v1/attendance/sessions/login",
        headers=auth_headers,
        json={"device_type": "laptop"}
    )
    session_id = login_resp.json()["id"]
    
    # Logout
    response = client.post(
        f"/api/v1/attendance/sessions/{session_id}/logout",
        headers=auth_headers
    )
    assert response.status_code == 200
    data = response.json()
    assert data["is_active"] == False
    assert data["logout_time"] is not None
    assert data["duration_hours"] > 0

def test_active_session(auth_headers):
    # Create session
    client.post(
        "/api/v1/attendance/sessions/login",
        headers=auth_headers,
        json={"device_type": "laptop"}
    )
    
    # Get active session
    response = client.get(
        "/api/v1/attendance/sessions/active",
        headers=auth_headers
    )
    assert response.status_code == 200
    data = response.json()
    assert data is not None
    assert data["is_active"] == True

def test_daily_summary(auth_headers):
    response = client.get(
        "/api/v1/attendance/daily",
        headers=auth_headers
    )
    assert response.status_code == 200
    data = response.json()
    assert isinstance(data, list)

def test_monthly_report_generation(auth_headers):
    response = client.post(
        "/api/v1/attendance/reports/generate/11/2024",
        headers=auth_headers
    )
    assert response.status_code == 200
    data = response.json()
    assert data["month"] == 11
    assert data["year"] == 2024
    assert "attendance_percentage" in data

def test_all_staff_report(admin_headers):
    response = client.post(
        "/api/v1/attendance/reports/generate-all-staff/11/2024?send_email=false",
        headers=admin_headers
    )
    assert response.status_code == 200
    data = response.json()
    assert data["total_staff"] > 0
    assert "staff_summaries" in data
```

---

## Troubleshooting

### Common Issues & Solutions

#### Issue 1: Sessions Not Being Created

**Symptom:** POST /attendance/sessions/login returns 401 Unauthorized

**Causes:**
- Invalid or expired token
- User not authenticated

**Solutions:**
1. Verify token is valid
2. Check Authorization header format: `Bearer {token}`
3. Ensure user is logged in before calling endpoint
4. Check token expiration

```bash
# Test with curl
curl -X POST http://localhost:8000/api/v1/attendance/sessions/login \
  -H "Authorization: Bearer YOUR_TOKEN_HERE" \
  -H "Content-Type: application/json" \
  -d '{"device_type":"laptop"}'
```

---

#### Issue 2: Duration Not Calculated

**Symptom:** Session created but duration_hours is null after logout

**Causes:**
- Logout called too quickly (< 1 second)
- Database connection issue
- Session already closed

**Solutions:**
1. Verify logout called after sufficient time
2. Check database logs for errors
3. Ensure session is still active (is_active=true)

---

#### Issue 3: Daily Summary Not Updated

**Symptom:** Logout successful but daily summary not updated

**Causes:**
- Automatic update failed
- No StaffAttendance record created
- Database transaction issue

**Solutions:**
1. Check system logs
2. Manually create/update daily attendance
3. Run database maintenance check

---

#### Issue 4: Email Not Sent

**Symptom:** Report generated but email not received

**Causes:**
- SMTP not configured
- No Admin/Partner users in system
- Email address invalid
- Network issue

**Solutions:**
1. Configure SMTP settings:
```python
# In settings
SMTP_SERVER = "smtp.gmail.com"
SMTP_PORT = 587
SMTP_USER = "noreply@company.com"
SMTP_PASSWORD = "password"
EMAIL_FROM = "noreply@company.com"
```

2. Verify Admin/Partner users exist
3. Check logs for email errors
4. Test email with simple test

```python
# Test email function
from attendance import send_email_report

send_email_report(
    recipients=["admin@company.com"],
    subject="Test Email",
    html_content="<p>Test</p>",
    plain_text="Test"
)
```

---

#### Issue 5: High CPU Usage

**Symptom:** API slow, CPU usage high during report generation

**Causes:**
- Large number of sessions to process
- Inefficient database query
- Missing indexes

**Solutions:**
1. Check if indexes are created:
```sql
SELECT * FROM sqlite_master 
WHERE type='index' 
AND tbl_name IN ('attendance_sessions', 'staff_attendance');
```

2. Add missing indexes:
```sql
CREATE INDEX idx_attendance_sessions_user_id ON attendance_sessions(user_id);
CREATE INDEX idx_attendance_sessions_is_active ON attendance_sessions(is_active);
CREATE INDEX idx_staff_attendance_user_date ON staff_attendance(user_id, attendance_date);
```

3. Generate reports during off-hours
4. Batch report generation across multiple jobs

---

### Performance Optimization

**Database Optimization:**
```python
# Use select_in_subqueries=False for better query performance
from sqlalchemy import select_in_subqueries

# Create indexes for frequently used queries
CREATE INDEX idx_sessions_user_date ON attendance_sessions(user_id, login_time);
CREATE INDEX idx_daily_user_date ON staff_attendance(user_id, attendance_date);
```

**API Optimization:**
```python
# Add pagination to prevent large result sets
@router.get("/sessions")
def list_sessions(
    skip: int = Query(0, ge=0),
    limit: int = Query(10, ge=1, le=100)  # Enforce max 100
):
    # Only fetch necessary fields
    return db.query(
        AttendanceSession.id,
        AttendanceSession.login_time,
        AttendanceSession.logout_time,
        AttendanceSession.duration_hours
    ).offset(skip).limit(limit).all()
```

**Report Generation Optimization:**
```python
# Cache reports if not changed
from functools import lru_cache

@lru_cache(maxsize=32)
def get_monthly_report(user_id: int, month: int, year: int):
    # Cached for performance
    pass

# Batch email sending
def send_reports_async():
    # Use background tasks or celery
    reports = db.query(MonthlyAttendanceReport).all()
    for report in reports:
        # Queue for async processing
        background_tasks.add_task(send_email, report)
```

---

## Summary

The Staff Attendance Tracking System provides:

✅ **Automatic attendance capture** from device login/logout  
✅ **Real-time session tracking** with duration calculation  
✅ **Daily summaries** automatically generated  
✅ **Monthly reports** with attendance analytics  
✅ **Email notifications** to Admin and Partners  
✅ **Leave management** for different absence types  
✅ **Audit trail** with IP and device tracking  
✅ **Flexible API** for integration with web, mobile, desktop  
✅ **Admin controls** for manual adjustments  
✅ **Performance optimized** for scalability  

Ready for production deployment!
