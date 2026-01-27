# Screen Time Capture System - Implementation Guide

## Overview

The **Screen Time Capture System** enhances the Time & Billing Module (#7) with automatic time tracking capabilities. Instead of manually entering hours spent on engagements, users can now start/stop time tracking sessions and the system automatically converts captured time into billable entries.

### Key Benefits

- **Automatic Time Tracking**: Users start and stop sessions when working on engagements
- **Daily/Weekly Summaries**: Automatic aggregation showing time spent per engagement by day and week
- **Reduced Manual Entry**: Minimizes the need to remember hours worked
- **Audit Trail**: Complete session history with timestamps and descriptions
- **Easy Conversion**: Convert captured sessions to formal time entries with one click
- **Mobile-Friendly**: Simple start/stop interface suitable for mobile apps
- **Privacy-Respecting**: Only captures timestamps and user descriptions, no window monitoring

---

## Architecture

### Database Models

#### 1. **ScreenTimeSession** (NEW)
Represents a continuous tracking session for an engagement.

**Fields**:
- `id` - Primary key
- `user_id` - FK to User (who is tracking time)
- `engagement_id` - FK to Engagement (what they're working on)
- `start_time` - When session started (auto-set to now)
- `end_time` - When session ended (NULL while active)
- `elapsed_minutes` - Calculated total minutes (NULL until ended)
- `elapsed_hours` - Calculated total hours (NULL until ended)
- `task_description` - Optional description of work
- `is_active` - Boolean flag (TRUE = session running)
- `time_entry_logged` - Boolean flag (TRUE = converted to TimeEntry)
- `created_at` - Timestamp

**Relationships**:
- One-to-Many with `TimeEntry` (sessions can be converted to multiple entries theoretically, but typically 1:1)
- Many-to-One with `User` (user has many sessions)
- Many-to-One with `Engagement` (engagement has many sessions)

#### 2. **TimeEntry** (UPDATED)
Added screen_time_session_id field to link manual entries with screen time sessions.

**New Field**:
- `screen_time_session_id` - Optional FK to ScreenTimeSession

---

## API Endpoints

### 1. **Start Screen Time Session**
```
POST /api/v1/time/screen-sessions/start
```

**Purpose**: Begin tracking time on a specific engagement

**Request Body**:
```json
{
  "engagement_id": "A2025-CLIENT1",
  "task_description": "Risk assessment procedures for payroll cycle"
}
```

**Response** (201 Created):
```json
{
  "id": 42,
  "user_id": 5,
  "engagement_id": "A2025-CLIENT1",
  "start_time": "2025-01-15T10:30:00",
  "end_time": null,
  "elapsed_minutes": null,
  "elapsed_hours": null,
  "task_description": "Risk assessment procedures for payroll cycle",
  "is_active": true,
  "time_entry_logged": false,
  "created_at": "2025-01-15T10:30:00"
}
```

**Error Cases**:
- `404 Engagement not found` - If engagement_id doesn't exist
- `400 User already has active session` - Only one active session per user allowed
- `401 Unauthorized` - Invalid or expired token

**Business Logic**:
- Validates engagement exists
- Checks for existing active sessions for the user
- Raises error if user already tracking time on another engagement
- Automatically sets start_time to current timestamp

---

### 2. **End Screen Time Session**
```
POST /api/v1/time/screen-sessions/{session_id}/end
```

**Purpose**: Stop tracking time and finalize session duration

**Path Parameters**:
- `session_id` - The session ID to end (integer)

**Response** (200 OK):
```json
{
  "id": 42,
  "user_id": 5,
  "engagement_id": "A2025-CLIENT1",
  "start_time": "2025-01-15T10:30:00",
  "end_time": "2025-01-15T12:00:00",
  "elapsed_minutes": 90,
  "elapsed_hours": 1.5,
  "task_description": "Risk assessment procedures for payroll cycle",
  "is_active": false,
  "time_entry_logged": false,
  "created_at": "2025-01-15T10:30:00"
}
```

**Error Cases**:
- `404 Session not found` - Session doesn't exist or user doesn't have access
- `400 Session is already closed` - Can't end an already-ended session
- `401 Unauthorized` - Invalid token

**Business Logic**:
- Validates session exists and belongs to current user
- Calculates elapsed_minutes and elapsed_hours automatically
- Sets is_active to false
- Timestamps are captured in UTC (app server time)

---

### 3. **Get Active Session**
```
GET /api/v1/time/screen-sessions/active
```

**Purpose**: Retrieve the user's currently active session (if any)

**Response** (200 OK):
```json
{
  "id": 42,
  "user_id": 5,
  "engagement_id": "A2025-CLIENT1",
  "start_time": "2025-01-15T10:30:00",
  "end_time": null,
  "elapsed_minutes": null,
  "elapsed_hours": null,
  "task_description": "Risk assessment procedures for payroll cycle",
  "is_active": true,
  "time_entry_logged": false,
  "created_at": "2025-01-15T10:30:00"
}
```

**Response** (200 OK - no active session):
```json
null
```

**Use Cases**:
- Mobile app startup: Check if user has an active session
- UI state: Show "Stop" button vs "Start" button
- Prevention: Block multiple simultaneous sessions

---

### 4. **List Screen Time Sessions**
```
GET /api/v1/time/screen-sessions
```

**Query Parameters**:
- `engagement_id` (optional) - Filter by specific engagement
- `date_from` (optional) - Sessions from this date onwards (format: YYYY-MM-DD)
- `date_to` (optional) - Sessions up to this date
- `skip` (optional, default=0) - Pagination offset
- `limit` (optional, default=10) - Pagination limit (max 100)

**Example Request**:
```
GET /api/v1/time/screen-sessions?engagement_id=A2025-CLIENT1&date_from=2025-01-01&limit=20
```

**Response** (200 OK):
```json
[
  {
    "id": 42,
    "user_id": 5,
    "engagement_id": "A2025-CLIENT1",
    "start_time": "2025-01-15T10:30:00",
    "end_time": "2025-01-15T12:00:00",
    "elapsed_minutes": 90,
    "elapsed_hours": 1.5,
    "task_description": "Risk assessment procedures",
    "is_active": false,
    "time_entry_logged": true,
    "created_at": "2025-01-15T10:30:00"
  },
  {
    "id": 41,
    "user_id": 5,
    "engagement_id": "A2025-CLIENT1",
    "start_time": "2025-01-14T14:00:00",
    "end_time": "2025-01-14T16:30:00",
    "elapsed_minutes": 150,
    "elapsed_hours": 2.5,
    "task_description": "Inventory count observation",
    "is_active": false,
    "time_entry_logged": true,
    "created_at": "2025-01-14T14:00:00"
  }
]
```

---

### 5. **Get Specific Session**
```
GET /api/v1/time/screen-sessions/{session_id}
```

**Purpose**: Retrieve detailed information about a specific session

**Path Parameters**:
- `session_id` - Session ID to retrieve

**Response**: Same as session start response

---

### 6. **Convert Session to Time Entry**
```
POST /api/v1/time/screen-sessions/{session_id}/log-entry
```

**Purpose**: Create a formal TimeEntry from a completed screen time session

**Path Parameters**:
- `session_id` - Session ID to convert

**Response** (201 Created):
```json
{
  "id": 99,
  "user_id": 5,
  "engagement_id": "A2025-CLIENT1",
  "date": "2025-01-15T10:30:00",
  "hours": 1.5,
  "description": "Auto-logged from screen time: Risk assessment procedures for payroll cycle",
  "is_approved": false,
  "screen_time_session_id": 42
}
```

**Error Cases**:
- `404 Session not found` - Session doesn't exist
- `400 Session is active` - Can't convert active sessions
- `400 Session has no measurable duration` - elapsed_hours is 0 or null
- `401 Unauthorized` - Invalid token

**Business Logic**:
- Validates session is closed (end_time is set)
- Creates new TimeEntry with auto-generated description
- Links TimeEntry to ScreenTimeSession for traceability
- Sets is_approved to false (requires manager approval)
- Sets is_approved to false (requires manager approval)

---

### 7. **Daily Time Summary**
```
GET /api/v1/time/summary/daily
```

**Query Parameters**:
- `target_date` (optional, format: YYYY-MM-DD) - Date to summarize (default: today)

**Response** (200 OK):
```json
[
  {
    "date": "2025-01-15",
    "engagement_id": "A2025-CLIENT1",
    "engagement_name": "A2025-ABC123",
    "total_hours": 4.5,
    "total_minutes": 270,
    "entry_count": 3,
    "entries": [
      {
        "type": "screen_time",
        "hours": 1.5,
        "description": "Risk assessment procedures"
      },
      {
        "type": "manual",
        "hours": 2.0,
        "description": "Fieldwork testing"
      },
      {
        "type": "screen_time",
        "hours": 1.0,
        "description": "Documentation review"
      }
    ]
  },
  {
    "date": "2025-01-15",
    "engagement_id": "A2025-CLIENT2",
    "engagement_name": "A2025-XYZ789",
    "total_hours": 2.0,
    "total_minutes": 120,
    "entry_count": 1,
    "entries": [
      {
        "type": "manual",
        "hours": 2.0,
        "description": "Planning meeting"
      }
    ]
  }
]
```

**Features**:
- Aggregates both manual TimeEntry and ScreenTimeSession data
- Groups by engagement
- Shows breakdown of entry sources (manual vs screen_time)
- Sorted by total_hours descending
- Helps users review their daily time allocation

---

### 8. **Weekly Time Summary**
```
GET /api/v1/time/summary/weekly
```

**Query Parameters**:
- `start_date` (optional, format: YYYY-MM-DD) - Monday of the week (default: current week)

**Response** (200 OK):
```json
[
  {
    "week_start_date": "2025-01-13",
    "week_end_date": "2025-01-19",
    "engagement_id": "A2025-CLIENT1",
    "engagement_name": "A2025-ABC123",
    "total_hours": 18.5,
    "total_minutes": 1110,
    "monday_hours": 2.5,
    "tuesday_hours": 3.0,
    "wednesday_hours": 4.0,
    "thursday_hours": 5.0,
    "friday_hours": 4.0,
    "saturday_hours": 0.0,
    "sunday_hours": 0.0
  },
  {
    "week_start_date": "2025-01-13",
    "week_end_date": "2025-01-19",
    "engagement_id": "A2025-CLIENT2",
    "engagement_name": "A2025-XYZ789",
    "total_hours": 10.0,
    "total_minutes": 600,
    "monday_hours": 2.0,
    "tuesday_hours": 2.0,
    "wednesday_hours": 2.0,
    "thursday_hours": 2.0,
    "friday_hours": 2.0,
    "saturday_hours": 0.0,
    "sunday_hours": 0.0
  }
]
```

**Features**:
- Shows daily breakdown for each day of week
- Aggregates both manual and screen time entries
- Helps identify engagement balance across week
- Sorted by total_hours descending
- Perfect for billability analysis

---

## Workflow Examples

### Scenario 1: Daily Audit Fieldwork

**9:00 AM** - User arrives at client site
```bash
POST /api/v1/time/screen-sessions/start
{
  "engagement_id": "A2025-CLIENT1",
  "task_description": "Physical inventory count observation"
}
# Returns: session_id = 123
```

**12:30 PM** - User breaks for lunch, pauses current session
```bash
POST /api/v1/time/screen-sessions/123/end
# Returns: elapsed_hours = 3.5
```

**1:30 PM** - User resumes work on same engagement
```bash
POST /api/v1/time/screen-sessions/start
{
  "engagement_id": "A2025-CLIENT1",
  "task_description": "Continued inventory observation and documentation"
}
# Returns: session_id = 124
```

**5:00 PM** - User finishes for the day
```bash
POST /api/v1/time/screen-sessions/124/end
# Returns: elapsed_hours = 3.5
```

**End of Day** - User converts sessions to formal entries
```bash
POST /api/v1/time/screen-sessions/123/log-entry
# Returns: TimeEntry with 3.5 hours

POST /api/v1/time/screen-sessions/124/log-entry
# Returns: TimeEntry with 3.5 hours
```

**Manager Review** - Manager sees pending entries and approves
```bash
POST /api/v1/time/entries/approve
{
  "entry_ids": [990, 991]
}
# Both entries now billable
```

---

### Scenario 2: Multi-Engagement Day

**Day View** - Check all engagements worked on today
```bash
GET /api/v1/time/summary/daily?target_date=2025-01-15
# Shows:
# - Engagement 1: 4.5 hours
# - Engagement 2: 2.0 hours
# - Engagement 3: 1.5 hours
# Total: 8 hours
```

**Week View** - See allocation across the week
```bash
GET /api/v1/time/summary/weekly?start_date=2025-01-13
# Shows daily breakdown for 5 engagements
# Helps identify utilization rate
# Identifies underutilized engagements
```

---

### Scenario 3: Conversion to Billing

**Session Complete**
```bash
GET /api/v1/time/screen-sessions/active
# Returns: null (no active session)
```

**List Sessions for Engagement**
```bash
GET /api/v1/time/screen-sessions?engagement_id=A2025-CLIENT1
# Shows all historical sessions for engagement
```

**Convert to Entry**
```bash
POST /api/v1/time/screen-sessions/42/log-entry
# Creates TimeEntry ready for approval
```

**Approval Workflow**
```bash
POST /api/v1/time/entries/approve
{
  "entry_ids": [99]
}
# Entry now approved for WIP/Billing
```

---

## Integration with Existing System

### Manual Entry Still Works
Users can continue logging manual time entries if needed:
```bash
POST /api/v1/time/entries
{
  "engagement_id": "A2025-CLIENT1",
  "date": "2025-01-15T10:30:00",
  "hours": 2.5,
  "description": "Manual entry - remote work"
}
# Returns: TimeEntry without screen_time_session_id
```

### Approval Workflow Unchanged
Manager/Partner approval process remains the same:
```bash
POST /api/v1/time/entries/approve
{
  "entry_ids": [990, 991, 992]
}
# Works for both manual and screen-time-sourced entries
```

### Reporting Integration
Screen time entries appear in normal time reports:
```bash
GET /api/v1/time/entries?is_approved=false
# Shows all pending entries (both manual and screen-time-sourced)
```

---

## Technical Implementation Details

### Database Queries

**Get User's Active Session**:
```sql
SELECT * FROM screen_time_sessions 
WHERE user_id = ? AND is_active = TRUE
LIMIT 1
```

**Calculate Daily Totals**:
```sql
SELECT engagement_id, SUM(hours) as total_hours
FROM time_entries
WHERE user_id = ? AND DATE(date) = ?
GROUP BY engagement_id

UNION

SELECT engagement_id, SUM(elapsed_hours/60) as total_hours
FROM screen_time_sessions
WHERE user_id = ? AND DATE(start_time) = ? AND is_active = FALSE
GROUP BY engagement_id
```

**Get Weekly Breakdown**:
```sql
-- Aggregates by date and engagement
SELECT DATE(date) as entry_date, engagement_id, SUM(hours)
FROM time_entries
WHERE user_id = ? AND DATE(date) >= ? AND DATE(date) <= ?
GROUP BY DATE(date), engagement_id

UNION

SELECT DATE(start_time), engagement_id, SUM(elapsed_hours/60)
FROM screen_time_sessions
WHERE user_id = ? AND DATE(start_time) >= ? AND DATE(start_time) <= ? AND is_active = FALSE
GROUP BY DATE(start_time), engagement_id
```

---

## Constraints & Validation

1. **Only One Active Session Per User**
   - If user starts session on Engagement A, they must end it before starting on Engagement B
   - Prevents double-counting of time

2. **Hours Validation**
   - Automatically calculated from elapsed_minutes
   - Not manually editable
   - Maximum 24 hours per session (realistic limit)

3. **Session Must Be Closed**
   - Cannot convert active sessions to entries
   - Prevents incomplete time capture

4. **Engagement Must Exist**
   - Validates engagement_id exists before creating session
   - Returns 404 if engagement not found

5. **User Access Control**
   - Users can only view/edit their own sessions
   - RBAC: All roles can create/manage sessions
   - Only Partner/Manager can approve resulting entries

---

## Performance Considerations

1. **Indexing**
   - user_id: Indexed for fast lookup of user sessions
   - engagement_id: Indexed for engagement-based filtering
   - start_time: Indexed for date range queries
   - is_active: Indexed for "get active session" queries

2. **Pagination**
   - Default limit: 10 sessions
   - Maximum limit: 100 sessions
   - Prevents large dataset transfers

3. **Date Range Filtering**
   - Supports efficient range queries
   - Reduces result sets automatically
   - Helps with mobile app performance

---

## Configuration

### Environment Variables
None required; system uses existing settings from config.py

### Database Setup
Tables auto-created via SQLAlchemy ORM:
- `screen_time_sessions` - Session tracking
- `time_entries` - Updated with screen_time_session_id column

---

## Future Enhancements

1. **Idle Detection Algorithm**
   - Automatically pause sessions after X minutes of inactivity
   - Webhook-based client activity monitoring

2. **Batch Conversion**
   - Convert multiple sessions to entries in one request
   - Bulk approval of generated entries

3. **Mobile App Features**
   - Background tracking capability
   - Notification when session time exceeds estimate
   - Widget showing current session duration

4. **Analytics**
   - Time tracking accuracy metrics
   - Engagement profitability analysis
   - Staff utilization patterns
   - Engagement margin analysis

5. **Client Reporting**
   - Show client actual time spent on engagement
   - Daily time sheets by staff member
   - Service delivery analytics

---

## Support & Troubleshooting

### "User already has active session"
- Check current active session: `GET /api/v1/time/screen-sessions/active`
- End current session: `POST /api/v1/time/screen-sessions/{id}/end`
- Then start new session

### "Session has no measurable duration"
- Start and end time must be different
- Check that session was actually created and ended
- Elapsed time calculated automatically when session ends

### "Cannot convert active session"
- Session must be closed (end_time must be set)
- Call end session endpoint first
- Then convert to entry

### Engagement Not Found
- Verify engagement_id exists and is active
- Check spelling of engagement code
- Engagement must be in system before creating sessions

---

## Summary

The Screen Time Capture System provides a practical solution for time tracking without invasive monitoring. Users maintain control through simple start/stop sessions, while managers benefit from automated aggregation and reporting. The system integrates seamlessly with existing approval workflows while adding powerful daily and weekly summaries to help staff remember and account for their time.

