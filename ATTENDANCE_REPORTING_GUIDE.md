# Attendance Reporting System - Complete Implementation Guide

## 📋 Executive Summary

The Attendance Reporting System provides real-time, on-demand attendance visibility for Partners and Admin users. Track staff presence, arrival/departure times, engagement allocation, and comprehensive efficiency metrics at any time.

**Key Features:**
- Real-time daily attendance reports
- Team attendance dashboards
- Detailed engagement tracking per staff member
- Efficiency metrics (productive hours, idle time, context switches)
- Data export capabilities (JSON/CSV)
- Multi-criteria filtering and analytics

---

## 🎯 System Overview

### Core Components

```
Attendance Data Flow:
┌─────────────────────────────────────────────────────────────┐
│  Attendance Sessions (Login/Logout)                         │
│  └─ Device Info, IP Address, Session Duration              │
└────────────────┬────────────────────────────────────────────┘
                 ↓
┌─────────────────────────────────────────────────────────────┐
│  Daily Staff Attendance (Aggregated)                        │
│  └─ First Login, Last Logout, Total Hours, Session Count   │
└────────────────┬────────────────────────────────────────────┘
                 ↓
┌─────────────────────────────────────────────────────────────┐
│  Time Entries & Screen Time Sessions (Engagement Tracking)  │
│  └─ Engagement Hours, Task Description, Screen Time        │
└────────────────┬────────────────────────────────────────────┘
                 ↓
┌─────────────────────────────────────────────────────────────┐
│  Reporting Dashboard (Real-Time Analysis)                   │
│  ├─ Daily Staff Reports                                     │
│  ├─ Team Attendance Dashboard                               │
│  ├─ Detailed Efficiency Analysis                            │
│  └─ Data Export (JSON/CSV)                                  │
└─────────────────────────────────────────────────────────────┘
```

### Database Models Used

**AttendanceSession**
```
- Records individual laptop/app login/logout events
- Tracks: login_time, logout_time, duration, device_type, IP address
- Enables session-level audit trail
```

**StaffAttendance**
```
- Daily summary per staff member
- Aggregates attendance sessions
- Status flags: is_present, is_half_day, is_on_leave
- Metadata: first_login_time, last_logout_time, total_hours
```

**TimeEntry**
```
- Logged time entries per engagement
- Links staff to engagements and hours worked
- Formal record for billing and analytics
```

**ScreenTimeSession**
```
- Automatic time tracking when working on engagements
- Captures elapsed_hours and task_description
- Used to calculate efficiency metrics
```

---

## 📊 API Endpoints Reference

### 1. Daily Staff Attendance Report

**Endpoint:** `GET /api/v1/time/attendance/daily/{staff_id}`

**Authentication:** Bearer Token (Partner, Admin, Manager)

**Query Parameters:**
```
date_param: date  (required) - Format: YYYY-MM-DD
```

**Response:**
```json
{
  "staff_id": 1,
  "staff_name": "John Smith",
  "staff_email": "john.smith@company.com",
  "attendance_date": "2025-11-27",
  "arrival_time": "2025-11-27T08:45:00",
  "departure_time": "2025-11-27T17:30:00",
  "total_hours_worked": 8.5,
  "total_sessions": 4,
  "is_present": true,
  "is_half_day": false,
  "is_on_leave": false,
  "leave_reason": null,
  "primary_engagement_id": "A2025-ABC1",
  "primary_engagement_name": "ABC Corp - Audit 2025",
  "engagement_hours": 7.5,
  "sessions_count": 4,
  "avg_session_duration_minutes": 127.5,
  "most_productive_hour": "10:00-11:00"
}
```

**Use Case:** Quick check on individual staff member's daily attendance
**Frequency:** On-demand, multiple times per day

---

### 2. Team Daily Attendance Report

**Endpoint:** `POST /api/v1/time/attendance/team-daily`

**Authentication:** Bearer Token (Partner, Admin, Manager)

**Request Body:**
```json
{
  "start_date": "2025-11-27",
  "end_date": "2025-11-27",
  "staff_ids": null,
  "departments": ["Audit", "Tax"],
  "include_leaves": true,
  "min_hours_worked": 4.0
}
```

**Response:**
```json
{
  "report_date": "2025-11-27",
  "department": "Audit",
  "total_staff_count": 15,
  "present_count": 14,
  "absent_count": 1,
  "on_leave_count": 0,
  "half_day_count": 0,
  "attendance_percentage": 93.3,
  "total_engagement_hours": 112.5,
  "avg_hours_per_staff": 7.5,
  "avg_efficiency_score": 87.5,
  "staff_details": [
    {
      "staff_id": 1,
      "staff_name": "John Smith",
      "staff_role": "Senior Associate",
      "attendance_date": "2025-11-27",
      "arrival_time": "2025-11-27T08:45:00",
      "departure_time": "2025-11-27T17:30:00",
      "total_hours": 8.5,
      "total_sessions": 4,
      "engagements": [
        {
          "engagement_id": "A2025-ABC1",
          "engagement_name": "ABC Corp - Audit 2025",
          "hours_logged": 7.5,
          "hours_tracked": 7.5
        }
      ],
      "efficiency_score": 88.2,
      "avg_session_duration_minutes": 127.5,
      "longest_session_minutes": 180,
      "is_present": true,
      "notes": null
    }
  ]
}
```

**Metrics Provided:**
- **Attendance Percentage:** (Present / Total) × 100
- **Total Engagement Hours:** Sum of all logged hours
- **Avg Efficiency Score:** Average productive hours / total hours
- **Staff Details:** Individual metrics for each team member

**Use Case:** Daily team status check, identify absences, verify productivity
**Frequency:** Daily review, 9:00 AM start of day

---

### 3. Detailed Attendance Report

**Endpoint:** `GET /api/v1/time/attendance/detailed/{staff_id}`

**Authentication:** Bearer Token (Partner, Admin only)

**Query Parameters:**
```
date_param: date  (required) - Format: YYYY-MM-DD
```

**Response:**
```json
{
  "staff_id": 1,
  "staff_name": "John Smith",
  "staff_email": "john.smith@company.com",
  "staff_role": "Senior Associate",
  "attendance_date": "2025-11-27",
  "arrival_time": "2025-11-27T08:45:00",
  "departure_time": "2025-11-27T17:30:00",
  "total_hours_worked": 8.5,
  "total_sessions": 4,
  "sessions": [
    {
      "login_time": "2025-11-27T08:45:00",
      "logout_time": "2025-11-27T10:30:00",
      "duration_hours": 1.75,
      "duration_minutes": 105,
      "device_type": "laptop"
    },
    {
      "login_time": "2025-11-27T10:45:00",
      "logout_time": "2025-11-27T12:00:00",
      "duration_hours": 1.25,
      "duration_minutes": 75,
      "device_type": "laptop"
    }
  ],
  "engagements_worked_on": [
    {
      "engagement_id": "A2025-ABC1",
      "name": "ABC Corp - Audit 2025",
      "hours": 7.5,
      "start_time": "2025-11-27T08:45:00",
      "end_time": "2025-11-27T17:30:00"
    },
    {
      "engagement_id": "T2025-XYZ2",
      "name": "XYZ Ltd - Tax Planning",
      "hours": 1.0,
      "start_time": "2025-11-27T16:00:00",
      "end_time": "2025-11-27T17:30:00"
    }
  ],
  "screen_time_tracked_hours": 8.0,
  "time_entries_logged_hours": 8.5,
  "efficiency_metrics": {
    "efficiency_score": 88.2,
    "productive_hours": 7.5,
    "idle_time": 0.75,
    "context_switches": 2
  },
  "is_present": true,
  "is_on_leave": false,
  "leave_reason": null,
  "admin_notes": "On site at client location"
}
```

**Deep Dive Insights:**
- **Session-by-Session Breakdown:** Every login/logout recorded
- **Engagement Timeline:** Which engagements worked on and when
- **Screen Time vs Logged Time:** Automatic tracking vs manual entries
- **Efficiency Metrics:**
  - **Efficiency Score:** % of time spent on billable engagement work
  - **Productive Hours:** Time logged to engagements
  - **Idle Time:** Unaccounted time gaps
  - **Context Switches:** Number of engagement changes during day

**Use Case:** Deep dive into staff performance, identify distractions, verify time entries
**Frequency:** Spot checks, investigations, performance reviews

---

### 4. Export Attendance Report

**Endpoint:** `GET /api/v1/time/attendance/export`

**Authentication:** Bearer Token (Partner, Admin only)

**Query Parameters:**
```
start_date: date  (required) - Format: YYYY-MM-DD
end_date: date    (required) - Format: YYYY-MM-DD
staff_ids: string (optional) - Comma-separated: "1,2,3"
format: string    (optional) - "json" or "csv" (default: json)
```

**Example Request:**
```
GET /api/v1/time/attendance/export?start_date=2025-11-01&end_date=2025-11-30&format=json
```

**Response (JSON):**
```json
{
  "report_metadata": {
    "start_date": "2025-11-01",
    "end_date": "2025-11-30",
    "total_records": 350,
    "format": "json",
    "generated_at": "2025-11-27T14:32:15.123456"
  },
  "data": [
    {
      "staff_id": 1,
      "staff_name": "John Smith",
      "staff_email": "john.smith@company.com",
      "attendance_date": "2025-11-01",
      "first_login": "2025-11-01T08:30:00",
      "last_logout": "2025-11-01T17:45:00",
      "total_hours": 9.25,
      "total_sessions": 3,
      "is_present": true,
      "is_half_day": false,
      "is_on_leave": false,
      "leave_reason": null,
      "notes": null
    }
  ]
}
```

**Use Cases:**
- Payroll integration (export for payroll software)
- HR analytics (import to BI tools)
- Compliance reporting (audits, regulatory requirements)
- External reporting (client billing, project reports)

---

## 🔐 Authorization & Access Control

### Role-Based Access

| Operation | Partner | Admin | Manager | Senior Associate | Associate | Support Staff |
|-----------|---------|-------|---------|------------------|-----------|---------------|
| View own daily report | ✅ | ✅ | ✅ | ✅ (own only) | ✅ (own only) | ❌ |
| View team daily report | ✅ | ✅ | ✅ (own team) | ❌ | ❌ | ❌ |
| View detailed report | ✅ | ✅ | ❌ | ❌ | ❌ | ❌ |
| Export reports | ✅ | ✅ | ❌ | ❌ | ❌ | ❌ |
| View efficiency metrics | ✅ | ✅ | ✅ | ❌ | ❌ | ❌ |

### Data Isolation

- **Staff members** can only view their own attendance records
- **Managers** can view their direct reports (if team-based structure implemented)
- **Partners & Admin** have unrestricted access for oversight

---

## 📈 Key Metrics Explained

### Efficiency Score

**Formula:** `(Logged Hours on Engagements / Total Worked Hours) × 100`

**What It Measures:** Percentage of time spent on billable engagement work vs idle/untracked time

**Interpretation:**
- **90-100%:** Excellent focus, minimal distractions
- **75-89%:** Good, acceptable productivity
- **60-74%:** Moderate, some distractions or admin work
- **Below 60%:** Concerning, needs follow-up

**Example:**
- Total worked: 8 hours
- Logged to engagements: 7.2 hours
- Efficiency Score: (7.2 / 8) × 100 = **90%**

---

### Attendance Percentage

**Formula:** `(Days Present / Total Working Days) × 100`

**What It Measures:** Overall presence rate for team

**Example:**
- Team size: 15 staff
- Present today: 14 staff
- Attendance %: (14 / 15) × 100 = **93.3%**

---

### Session Duration

**What It Measures:** Average continuous work session length

**Interpretation:**
- **High (>120 min):** Deep focus, long uninterrupted work
- **Medium (60-120 min):** Normal working patterns
- **Low (<60 min):** Frequent context switches, possibly reactive work

**Suggests:** Correlation with efficiency score

---

### Context Switches

**What It Measures:** Number of times staff switched between different engagements during a day

**Interpretation:**
- **0-1 switches:** Focused day on single engagement
- **2-3 switches:** Normal multi-engagement day
- **4+ switches:** High context switching (potential productivity loss)

**Insight:** High context switches may correlate with lower efficiency scores

---

## 💼 Use Cases & Workflows

### 1. Daily Morning Standup

**Time:** 9:00 AM
**User:** Engagement Manager
**Action:** Call team-daily report for their team

```bash
POST /api/v1/time/attendance/team-daily
{
  "start_date": "2025-11-27",
  "end_date": "2025-11-27",
  "departments": ["Audit"],
  "include_leaves": true
}
```

**Output Review:**
- Who's absent/on leave
- Overall attendance percentage
- Which engagements are active
- Team efficiency snapshot

---

### 2. Individual Performance Check

**Time:** Anytime during day
**User:** Engagement Partner
**Action:** Pull detailed report on specific staff member

```bash
GET /api/v1/time/attendance/detailed/5?date_param=2025-11-27
```

**Investigation Points:**
- When did they arrive/leave?
- Which engagements worked on?
- Are hours tracked matching time spent?
- Any unusual session patterns?
- Context switches abnormal?

---

### 3. Weekly Efficiency Analysis

**Time:** Friday 4:00 PM
**User:** Partner
**Action:** Export week's data for analysis

```bash
GET /api/v1/time/attendance/export?start_date=2025-11-24&end_date=2025-11-28&format=json
```

**Analysis:**
- Weekly efficiency trends
- Engagement allocation patterns
- Hours per staff member
- Identify underutilized staff
- Identify overworked staff

---

### 4. Monthly Payroll Integration

**Time:** 30th of month
**User:** HR/Finance
**Action:** Export full month for payroll processing

```bash
GET /api/v1/time/attendance/export?start_date=2025-11-01&end_date=2025-11-30&format=json&staff_ids=1,2,3,4,5
```

**Deliverables:**
- Total hours per staff per day
- Attendance status for half-day/leave marking
- Data ready for payroll import
- Audit trail for compliance

---

### 5. Client Billing Verification

**Time:** Before invoicing
**User:** Billing Manager
**Action:** Verify engagement hours match time entries

**Process:**
1. Export engagement time report
2. Compare with detailed attendance data
3. Verify billing hours accuracy
4. Flag any discrepancies
5. Approve for invoicing

---

## 🔧 Integration Examples

### JavaScript/React Frontend

```javascript
// Daily attendance report
const getDailyAttendance = async (staffId, date) => {
  const response = await fetch(
    `/api/v1/time/attendance/daily/${staffId}?date_param=${date}`,
    {
      headers: { 'Authorization': `Bearer ${token}` }
    }
  );
  return response.json();
};

// Team dashboard
const getTeamAttendance = async (startDate, endDate) => {
  const response = await fetch(
    '/api/v1/time/attendance/team-daily',
    {
      method: 'POST',
      headers: {
        'Authorization': `Bearer ${token}`,
        'Content-Type': 'application/json'
      },
      body: JSON.stringify({
        start_date: startDate,
        end_date: endDate,
        departments: ['Audit'],
        include_leaves: true
      })
    }
  );
  return response.json();
};

// Display team dashboard
const displayTeamDashboard = (report) => {
  return `
    <h2>Team Attendance: ${report.report_date}</h2>
    <div class="metrics">
      <div>Present: ${report.present_count}/${report.total_staff_count}</div>
      <div>Attendance: ${report.attendance_percentage.toFixed(1)}%</div>
      <div>Avg Efficiency: ${report.avg_efficiency_score.toFixed(1)}%</div>
    </div>
    <table>
      <thead>
        <tr>
          <th>Staff</th>
          <th>Arrival</th>
          <th>Departure</th>
          <th>Total Hours</th>
          <th>Efficiency</th>
          <th>Primary Engagement</th>
        </tr>
      </thead>
      <tbody>
        ${report.staff_details.map(staff => `
          <tr>
            <td>${staff.staff_name}</td>
            <td>${new Date(staff.arrival_time).toLocaleTimeString()}</td>
            <td>${new Date(staff.departure_time).toLocaleTimeString()}</td>
            <td>${staff.total_hours.toFixed(1)} hrs</td>
            <td>${staff.efficiency_score.toFixed(1)}%</td>
            <td>${staff.engagements[0]?.engagement_name || '-'}</td>
          </tr>
        `).join('')}
      </tbody>
    </table>
  `;
};
```

### Python Integration

```python
import requests
from datetime import date, timedelta

class AttendanceReporter:
    def __init__(self, base_url, token):
        self.base_url = base_url
        self.headers = {'Authorization': f'Bearer {token}'}
    
    def get_daily_report(self, staff_id, report_date):
        """Get daily attendance for single staff"""
        url = f"{self.base_url}/api/v1/time/attendance/daily/{staff_id}"
        params = {'date_param': report_date.isoformat()}
        response = requests.get(url, headers=self.headers, params=params)
        return response.json()
    
    def get_team_report(self, start_date, end_date, departments=None):
        """Get team attendance report"""
        url = f"{self.base_url}/api/v1/time/attendance/team-daily"
        payload = {
            'start_date': start_date.isoformat(),
            'end_date': end_date.isoformat(),
            'departments': departments or [],
            'include_leaves': True
        }
        response = requests.post(url, headers=self.headers, json=payload)
        return response.json()
    
    def export_month(self, month, year):
        """Export full month of attendance"""
        start = date(year, month, 1)
        if month == 12:
            end = date(year + 1, 1, 1) - timedelta(days=1)
        else:
            end = date(year, month + 1, 1) - timedelta(days=1)
        
        url = f"{self.base_url}/api/v1/time/attendance/export"
        params = {
            'start_date': start.isoformat(),
            'end_date': end.isoformat(),
            'format': 'json'
        }
        response = requests.get(url, headers=self.headers, params=params)
        return response.json()

# Usage
reporter = AttendanceReporter('http://localhost:8000', token)

# Get today's team report
today = date.today()
team_report = reporter.get_team_report(today, today)
print(f"Attendance: {team_report['attendance_percentage']:.1f}%")

# Export November
november_data = reporter.export_month(11, 2025)
print(f"Exported {november_data['report_metadata']['total_records']} records")
```

---

## ✅ Best Practices

### For Partners

1. **Daily Review:** Check team report every morning to identify issues early
2. **Weekly Deep Dive:** Export weekly data for trend analysis
3. **Follow-up on Low Efficiency:** Investigate scores below 75% (may indicate training needs or workload issues)
4. **Context Switch Patterns:** High context switches suggest resource constraints

### For Managers

1. **Know Your Team:** Understand individual patterns and norms
2. **Red Flags:** 
   - Chronic lateness
   - Low efficiency scores
   - Frequent absences without approval
   - Unusual session patterns
3. **Proactive Engagement:** Use data for coaching conversations

### For HR

1. **Payroll Accuracy:** Always verify attendance data before payroll run
2. **Compliance:** Keep export records for audit trails
3. **Analytics:** Monthly trend analysis for workforce planning
4. **Anomaly Detection:** Flag unusual patterns for investigation

---

## 🚀 Performance Optimization

### Data Retrieval

- **Daily Report:** Cached for 5 minutes (varies by date)
- **Team Report:** Real-time calculation, ~100-500ms response time
- **Detailed Report:** Real-time, includes full audit trail
- **Export:** Asynchronous processing for large date ranges

### Best Query Practices

```
DO:
- Filter by specific dates (start_date, end_date)
- Filter by specific staff IDs when not needed for all
- Use team-daily for overviews
- Use detailed for investigations

DON'T:
- Request 6+ months in single export
- Query without date filters
- Excessive detailed report calls (cache results)
- Export during peak usage hours
```

---

## 📋 Implementation Checklist

- ✅ Attendance sessions being captured (laptop/mobile login)
- ✅ Daily attendance records auto-generated
- ✅ Time entries manually logged or from screen time
- ✅ Engagement assignments configured
- ✅ Roles configured (Partner, Admin, Manager)
- ✅ Authentication tokens working
- ✅ API endpoints responding
- ✅ Reports showing correct calculations
- ✅ Access controls enforced
- ✅ Email notifications for reports (optional)

---

## 📞 Support & Troubleshooting

### Issue: No attendance data showing

**Diagnosis:**
- Check AttendanceSession records: Are login/logout events being created?
- Verify staff member is active (User.is_active = True)
- Check date is correct (YYYY-MM-DD format)

**Solution:**
```sql
SELECT * FROM attendance_sessions 
WHERE user_id = 1 AND DATE(login_time) = '2025-11-27'
LIMIT 10;
```

---

### Issue: Low efficiency scores

**Possible Causes:**
1. Staff members not logging time entries
2. Screen time not being tracked
3. Long idle/lunch breaks not accounted for
4. Manual time entry lag

**Solution:**
- Verify time entries are logged
- Check screen time sessions are created
- Review for un-logged breaks
- Contact staff for clarification

---

### Issue: Missing engagement details

**Diagnosis:**
- Time entry not linked to engagement
- Engagement record missing
- Screen time session without engagement

**Solution:**
- Verify EngagementAssignment records exist
- Check TimeEntry.engagement_id is set
- Review ScreenTimeSession.engagement_id

---

## 📊 Sample Reports

See `ATTENDANCE_REPORTING_EXAMPLES.md` for sample report outputs and interpretation guides.

---

**Last Updated:** November 27, 2025
**Version:** 1.0 - Complete Implementation
**Status:** Production Ready
