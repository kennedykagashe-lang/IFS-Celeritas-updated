# Attendance Reporting System - Sample Reports & Examples

## Sample Data - Real-World Examples

### Example 1: Morning Team Standup Report

**Scenario:** Partner running morning standup on November 27, 2025

**Request:**
```json
POST /api/v1/time/attendance/team-daily
{
  "start_date": "2025-11-27",
  "end_date": "2025-11-27",
  "departments": ["Audit"],
  "include_leaves": true,
  "staff_ids": null
}
```

**Response:**
```json
{
  "report_date": "2025-11-27",
  "department": "Audit",
  "total_staff_count": 12,
  "present_count": 11,
  "absent_count": 0,
  "on_leave_count": 1,
  "half_day_count": 0,
  "attendance_percentage": 91.67,
  "total_engagement_hours": 88.5,
  "avg_hours_per_staff": 7.38,
  "avg_efficiency_score": 86.25,
  "staff_details": [
    {
      "staff_id": 1,
      "staff_name": "John Smith",
      "staff_role": "Senior Associate",
      "attendance_date": "2025-11-27",
      "arrival_time": "2025-11-27T08:45:00",
      "departure_time": "2025-11-27T17:30:00",
      "total_hours": 8.75,
      "total_sessions": 3,
      "engagements": [
        {
          "engagement_id": "A2025-ABC1",
          "engagement_name": "ABC Corp - Year End Audit",
          "hours_logged": 7.5,
          "hours_tracked": 7.5
        },
        {
          "engagement_id": "A2025-XYZ2",
          "engagement_name": "XYZ Ltd - Interim Review",
          "hours_logged": 1.0,
          "hours_tracked": 1.0
        }
      ],
      "efficiency_score": 85.71,
      "avg_session_duration_minutes": 175,
      "longest_session_minutes": 225,
      "is_present": true,
      "notes": null
    },
    {
      "staff_id": 2,
      "staff_name": "Sarah Johnson",
      "staff_role": "Associate",
      "attendance_date": "2025-11-27",
      "arrival_time": "2025-11-27T09:15:00",
      "departure_time": "2025-11-27T17:45:00",
      "total_hours": 8.5,
      "total_sessions": 4,
      "engagements": [
        {
          "engagement_id": "A2025-ABC1",
          "engagement_name": "ABC Corp - Year End Audit",
          "hours_logged": 8.5,
          "hours_tracked": 8.5
        }
      ],
      "efficiency_score": 100.0,
      "avg_session_duration_minutes": 127.5,
      "longest_session_minutes": 180,
      "is_present": true,
      "notes": null
    },
    {
      "staff_id": 3,
      "staff_name": "Mike Chen",
      "staff_role": "Manager",
      "attendance_date": "2025-11-27",
      "arrival_time": "2025-11-27T08:30:00",
      "departure_time": "2025-11-27T17:15:00",
      "total_hours": 8.75,
      "total_sessions": 5,
      "engagements": [
        {
          "engagement_id": "A2025-ABC1",
          "engagement_name": "ABC Corp - Year End Audit",
          "hours_logged": 6.0,
          "hours_tracked": 6.0
        },
        {
          "engagement_id": "A2025-DEF3",
          "engagement_name": "DEF Inc - Tax Audit",
          "hours_logged": 1.5,
          "hours_tracked": 1.5
        }
      ],
      "efficiency_score": 85.71,
      "avg_session_duration_minutes": 105,
      "longest_session_minutes": 150,
      "is_present": true,
      "notes": "Client meeting 2:00-3:00 PM"
    },
    {
      "staff_id": 4,
      "staff_name": "Lisa Patel",
      "staff_role": "Associate",
      "attendance_date": "2025-11-27",
      "arrival_time": null,
      "departure_time": null,
      "total_hours": 0.0,
      "total_sessions": 0,
      "engagements": [],
      "efficiency_score": 0.0,
      "avg_session_duration_minutes": null,
      "longest_session_minutes": null,
      "is_present": false,
      "notes": "Annual leave approved"
    }
  ]
}
```

**Interpretation for Morning Standup:**

✅ **Overall Status:** Excellent
- **Attendance:** 91.67% (11/12, 1 on approved leave) - Green light
- **Team Efficiency:** 86.25% average - Above target (>75%)
- **Engagement Hours:** 88.5 billable hours - Very productive day

📊 **Team Breakdown:**
1. **John Smith** - 8.75 hrs, 85.71% efficient, working on 2 engagements
2. **Sarah Johnson** - 8.5 hrs, 100% efficient, focused on ABC Corp
3. **Mike Chen** - 8.75 hrs, 85.71% efficient, splitting between 2 engagements
4. **Lisa Patel** - On approved annual leave ✅

⚠️ **Action Items:**
- None - all metrics within acceptable ranges
- Monitor Mike's context switching (5 sessions) - but has management note about meeting
- Lisa's absence already approved

---

## Example 2: Individual Staff Deep Dive

**Scenario:** Admin investigating why John Smith has lower efficiency than usual

**Request:**
```bash
GET /api/v1/time/attendance/detailed/1?date_param=2025-11-27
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
  "total_hours_worked": 8.75,
  "total_sessions": 3,
  "sessions": [
    {
      "login_time": "2025-11-27T08:45:00",
      "logout_time": "2025-11-27T10:45:00",
      "duration_hours": 2.0,
      "duration_minutes": 120,
      "device_type": "laptop"
    },
    {
      "login_time": "2025-11-27T10:45:00",
      "logout_time": "2025-11-27T12:30:00",
      "duration_hours": 1.75,
      "duration_minutes": 105,
      "device_type": "laptop"
    },
    {
      "login_time": "2025-11-27T13:15:00",
      "logout_time": "2025-11-27T17:30:00",
      "duration_hours": 4.25,
      "duration_minutes": 255,
      "device_type": "laptop"
    }
  ],
  "engagements_worked_on": [
    {
      "engagement_id": "A2025-ABC1",
      "name": "ABC Corp - Year End Audit",
      "hours": 7.5,
      "start_time": "2025-11-27T08:45:00",
      "end_time": "2025-11-27T17:30:00"
    },
    {
      "engagement_id": "A2025-XYZ2",
      "name": "XYZ Ltd - Interim Review",
      "hours": 1.0,
      "start_time": "2025-11-27T15:30:00",
      "end_time": "2025-11-27T16:45:00"
    }
  ],
  "screen_time_tracked_hours": 8.0,
  "time_entries_logged_hours": 8.5,
  "efficiency_metrics": {
    "efficiency_score": 85.71,
    "productive_hours": 7.5,
    "idle_time": 1.25,
    "context_switches": 2
  },
  "is_present": true,
  "is_on_leave": false,
  "leave_reason": null,
  "admin_notes": null
}
```

**Deep Analysis:**

📝 **Session Breakdown:**
- **Session 1** (08:45-10:45): 2.0 hours - Deep focus work
- **Session 2** (10:45-12:30): 1.75 hours - Pre-lunch wrap up
- **Break** (12:30-13:15): 45 minutes - Lunch
- **Session 3** (13:15-17:30): 4.25 hours - Long afternoon session

⏱️ **Engagement Allocation:**
- **ABC Corp (87.97%)** - 7.5 hours - Main engagement
- **XYZ Ltd (11.76%)** - 1.0 hours - Secondary engagement

🎯 **Efficiency Insights:**
- **Efficiency Score: 85.71%** ✅ Excellent (>75%)
- **Productive Hours: 7.5** of 8.75 total
- **Idle Time: 1.25 hours** (~14% unaccounted) - Normal for breaks
- **Context Switches: 2** - Well-focused, only switched once afternoon

💾 **Time Tracking Consistency:**
- Screen time tracked: 8.0 hours
- Time entries logged: 8.5 hours
- Difference: 0.5 hours (likely includes time entry corrections or manual adjustments) ✅

**Admin Conclusion:**
✅ No issues. John is performing well:
- On time (8:45 arrival)
- Efficient (85.71%)
- Good focus (only 2 engagements)
- Consistent time logging (entries match screen time)

---

## Example 3: Problematic Staff - Investigation Case

**Scenario:** Partner notices Sarah Rodriguez has low efficiency (62%) - needs investigation

**Request:**
```bash
GET /api/v1/time/attendance/detailed/8?date_param=2025-11-27
```

**Response:**
```json
{
  "staff_id": 8,
  "staff_name": "Sarah Rodriguez",
  "staff_email": "sarah.rodriguez@company.com",
  "staff_role": "Associate",
  "attendance_date": "2025-11-27",
  "arrival_time": "2025-11-27T09:30:00",
  "departure_time": "2025-11-27T18:15:00",
  "total_hours_worked": 8.75,
  "total_sessions": 8,
  "sessions": [
    {
      "login_time": "2025-11-27T09:30:00",
      "logout_time": "2025-11-27T10:15:00",
      "duration_hours": 0.75,
      "duration_minutes": 45,
      "device_type": "laptop"
    },
    {
      "login_time": "2025-11-27T10:15:00",
      "logout_time": "2025-11-27T10:45:00",
      "duration_hours": 0.5,
      "duration_minutes": 30,
      "device_type": "laptop"
    },
    {
      "login_time": "2025-11-27T10:45:00",
      "logout_time": "2025-11-27T11:30:00",
      "duration_hours": 0.75,
      "duration_minutes": 45,
      "device_type": "mobile"
    },
    {
      "login_time": "2025-11-27T13:00:00",
      "logout_time": "2025-11-27T14:15:00",
      "duration_hours": 1.25,
      "duration_minutes": 75,
      "device_type": "laptop"
    },
    {
      "login_time": "2025-11-27T14:15:00",
      "logout_time": "2025-11-27T15:00:00",
      "duration_hours": 0.75,
      "duration_minutes": 45,
      "device_type": "mobile"
    },
    {
      "login_time": "2025-11-27T15:30:00",
      "logout_time": "2025-11-27T16:15:00",
      "duration_hours": 0.75,
      "duration_minutes": 45,
      "device_type": "laptop"
    },
    {
      "login_time": "2025-11-27T16:15:00",
      "logout_time": "2025-11-27T17:00:00",
      "duration_hours": 0.75,
      "duration_minutes": 45,
      "device_type": "mobile"
    },
    {
      "login_time": "2025-11-27T17:30:00",
      "logout_time": "2025-11-27T18:15:00",
      "duration_hours": 0.75,
      "duration_minutes": 45,
      "device_type": "laptop"
    }
  ],
  "engagements_worked_on": [
    {
      "engagement_id": "A2025-ABC1",
      "name": "ABC Corp - Year End Audit",
      "hours": 3.5,
      "start_time": "2025-11-27T09:30:00",
      "end_time": "2025-11-27T18:15:00"
    },
    {
      "engagement_id": "A2025-GHI5",
      "name": "GHI Corp - Preliminary Review",
      "hours": 2.0,
      "start_time": "2025-11-27T09:30:00",
      "end_time": "2025-11-27T18:15:00"
    }
  ],
  "screen_time_tracked_hours": 5.5,
  "time_entries_logged_hours": 5.5,
  "efficiency_metrics": {
    "efficiency_score": 62.86,
    "productive_hours": 5.5,
    "idle_time": 3.25,
    "context_switches": 5
  },
  "is_present": true,
  "is_on_leave": false,
  "leave_reason": null,
  "admin_notes": null
}
```

**Red Flags Identified:**

🚨 **Critical Issues:**

1. **Low Efficiency (62.86%)** ⚠️
   - Well below 75% target
   - Only 5.5 productive hours out of 8.75 = 3.25 hours unaccounted (37%)

2. **Excessive Session Switching** ⚠️
   - 8 login/logout sessions in 8.75 hours
   - Avg session duration: only 65 minutes
   - Suggests constant interruptions or distraction

3. **Device Switching** ⚠️
   - Mixed laptop (5 sessions) and mobile (3 sessions)
   - Mobile usage during work hours suggests:
     - Working from multiple locations
     - Frequent context switches
     - Possible lack of focus

4. **Huge Idle Time** ⚠️
   - 3.25 hours unaccounted for (37% of work day)
   - Logged 5.5 hours but worked 8.75 hours
   - Gap of 3.25 hours not explained by breaks

5. **Moderate Context Switching** ⚠️
   - 5 engagement switches in one day
   - Multiple small sessions suggest meeting-heavy day or interruptions

📋 **Possible Root Causes:**

- [ ] **Meetings:** Was Sarah in multiple meetings today?
- [ ] **Training:** Is she in onboarding/training period?
- [ ] **Workload:** Is work overallocated across too many engagements?
- [ ] **Tracking:** Is she forgetting to log time?
- [ ] **Environment:** Is work environment too distracting?
- [ ] **System:** Is attendance system capturing time correctly?

✅ **Recommended Actions:**

1. **Immediate:** Contact Sarah to discuss
   - "Hey, I noticed your time entries showed 5.5 hours but you were here 8.75 hours. Can you help me understand where the 3.25 hour gap is?"
   - Ask about: Meetings, breaks, admin work, system issues

2. **If Pattern Continues:**
   - Review workload allocation
   - Discuss focus/time management
   - Provide coaching on time logging

3. **Next Steps:**
   - Monitor next few days
   - If still <75%, schedule formal performance discussion
   - Review if there are genuine business reasons (meetings, training, etc.)

---

## Example 4: End of Week Export for Analysis

**Scenario:** Partner exporting week Nov 24-28 for analysis

**Request:**
```bash
GET /api/v1/time/attendance/export?start_date=2025-11-24&end_date=2025-11-28&format=json
```

**Response (Partial - showing 3 days for 2 staff):**
```json
{
  "report_metadata": {
    "start_date": "2025-11-24",
    "end_date": "2025-11-28",
    "total_records": 50,
    "format": "json",
    "generated_at": "2025-11-28T16:30:15.123456"
  },
  "data": [
    {
      "staff_id": 1,
      "staff_name": "John Smith",
      "staff_email": "john.smith@company.com",
      "attendance_date": "2025-11-24",
      "first_login": "2025-11-24T08:30:00",
      "last_logout": "2025-11-24T17:15:00",
      "total_hours": 8.75,
      "total_sessions": 3,
      "is_present": true,
      "is_half_day": false,
      "is_on_leave": false,
      "leave_reason": null,
      "notes": null
    },
    {
      "staff_id": 1,
      "staff_name": "John Smith",
      "staff_email": "john.smith@company.com",
      "attendance_date": "2025-11-25",
      "first_login": "2025-11-25T08:45:00",
      "last_logout": "2025-11-25T17:30:00",
      "total_hours": 8.5,
      "total_sessions": 3,
      "is_present": true,
      "is_half_day": false,
      "is_on_leave": false,
      "leave_reason": null,
      "notes": null
    },
    {
      "staff_id": 1,
      "staff_name": "John Smith",
      "staff_email": "john.smith@company.com",
      "attendance_date": "2025-11-26",
      "first_login": "2025-11-26T09:00:00",
      "last_logout": "2025-11-26T18:00:00",
      "total_hours": 9.0,
      "total_sessions": 4,
      "is_present": true,
      "is_half_day": false,
      "is_on_leave": false,
      "leave_reason": null,
      "notes": "Client meeting"
    },
    {
      "staff_id": 1,
      "staff_name": "John Smith",
      "staff_email": "john.smith@company.com",
      "attendance_date": "2025-11-27",
      "first_login": "2025-11-27T08:45:00",
      "last_logout": "2025-11-27T17:30:00",
      "total_hours": 8.75,
      "total_sessions": 3,
      "is_present": true,
      "is_half_day": false,
      "is_on_leave": false,
      "leave_reason": null,
      "notes": null
    },
    {
      "staff_id": 1,
      "staff_name": "John Smith",
      "staff_email": "john.smith@company.com",
      "attendance_date": "2025-11-28",
      "first_login": "2025-11-28T08:30:00",
      "last_logout": "2025-11-28T17:00:00",
      "total_hours": 8.5,
      "total_sessions": 3,
      "is_present": true,
      "is_half_day": false,
      "is_on_leave": false,
      "leave_reason": null,
      "notes": null
    },
    {
      "staff_id": 2,
      "staff_name": "Sarah Johnson",
      "staff_email": "sarah.johnson@company.com",
      "attendance_date": "2025-11-24",
      "first_login": "2025-11-24T09:15:00",
      "last_logout": "2025-11-24T17:45:00",
      "total_hours": 8.5,
      "total_sessions": 4,
      "is_present": true,
      "is_half_day": false,
      "is_on_leave": false,
      "leave_reason": null,
      "notes": null
    },
    {
      "staff_id": 2,
      "staff_name": "Sarah Johnson",
      "staff_email": "sarah.johnson@company.com",
      "attendance_date": "2025-11-25",
      "first_login": null,
      "last_logout": null,
      "total_hours": 0.0,
      "total_sessions": 0,
      "is_present": false,
      "is_half_day": false,
      "is_on_leave": true,
      "leave_reason": "Sick Leave",
      "notes": null
    },
    {
      "staff_id": 2,
      "staff_name": "Sarah Johnson",
      "staff_email": "sarah.johnson@company.com",
      "attendance_date": "2025-11-26",
      "first_login": "2025-11-26T10:00:00",
      "last_logout": "2025-11-26T14:00:00",
      "total_hours": 4.0,
      "total_sessions": 1,
      "is_present": true,
      "is_half_day": true,
      "is_on_leave": false,
      "leave_reason": null,
      "notes": "Half-day return from sick leave"
    },
    {
      "staff_id": 2,
      "staff_name": "Sarah Johnson",
      "staff_email": "sarah.johnson@company.com",
      "attendance_date": "2025-11-27",
      "first_login": "2025-11-27T09:00:00",
      "last_logout": "2025-11-27T17:45:00",
      "total_hours": 8.75,
      "total_sessions": 3,
      "is_present": true,
      "is_half_day": false,
      "is_on_leave": false,
      "leave_reason": null,
      "notes": null
    },
    {
      "staff_id": 2,
      "staff_name": "Sarah Johnson",
      "staff_email": "sarah.johnson@company.com",
      "attendance_date": "2025-11-28",
      "first_login": "2025-11-28T08:45:00",
      "last_logout": "2025-11-28T17:00:00",
      "total_hours": 8.25,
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

**Weekly Analysis:**

📊 **John Smith - Week Summary:**
- **Mon 11/24:** 8.75 hrs ✅
- **Tue 11/25:** 8.5 hrs ✅
- **Wed 11/26:** 9.0 hrs ✅ (Client meeting)
- **Thu 11/27:** 8.75 hrs ✅
- **Fri 11/28:** 8.5 hrs ✅
- **Weekly Total:** 43.5 hours - Consistent, excellent attendance

📊 **Sarah Johnson - Week Summary:**
- **Mon 11/24:** 8.5 hrs ✅
- **Tue 11/25:** 0 hrs - Sick leave ⚠️
- **Wed 11/26:** 4.0 hrs - Half-day return ✅
- **Thu 11/27:** 8.75 hrs ✅
- **Fri 11/28:** 8.25 hrs ✅
- **Weekly Total:** 30.5 hours (adjusted: 29.5 working hrs)
- **Analysis:** Handled absence appropriately, gradual return with half-day

✅ **Key Insights:**
1. John is consistently strong (43.5 hrs, stable pattern)
2. Sarah had legitimate sick leave, proper return protocol
3. Both staff maintaining good attendance patterns
4. Team is reliable and predictable

---

## Example 5: Team Efficiency Dashboard (Friday)

**Scenario:** Partner reviewing team efficiency before weekend

**Request:**
```json
POST /api/v1/time/attendance/team-daily
{
  "start_date": "2025-11-28",
  "end_date": "2025-11-28",
  "departments": ["Audit", "Tax"],
  "include_leaves": false,
  "min_hours_worked": 7.0
}
```

**Response Summary:**
```json
{
  "report_date": "2025-11-28",
  "department": null,
  "total_staff_count": 20,
  "present_count": 19,
  "absent_count": 0,
  "on_leave_count": 1,
  "half_day_count": 1,
  "attendance_percentage": 95.0,
  "total_engagement_hours": 157.25,
  "avg_hours_per_staff": 7.86,
  "avg_efficiency_score": 88.45,
  "staff_details": [
    // ... 20 staff members
  ]
}
```

**Dashboard Metrics Summary:**

| Metric | Value | Status |
|--------|-------|--------|
| **Attendance** | 95.0% | 🟢 Excellent |
| **Efficiency** | 88.45% | 🟢 Excellent |
| **Total Hours** | 157.25 | 🟢 Strong Productivity |
| **Avg/Staff** | 7.86 hrs | 🟢 Above Standard |
| **Present Count** | 19/20 | 🟢 Strong Turnout |

**Weekly Assessment:**

✅ **Excellent Week Overall**
- High attendance maintained through Friday
- Strong efficiency across team
- Good engagement hours logged
- Team maintained focus toward week end (typical Friday patterns show fatigue, but this team is strong)

📈 **Performance Trends:**
- Consistent productivity (efficiency stable)
- No major red flags
- One half-day return (normal recovery)
- One planned absence

🎯 **Recommendations:**
- Maintain current pace
- No interventions needed
- Consider recognizing team effort in next week

---

## Report Interpretation Matrix

| Metric | Green ✅ | Yellow ⚠️ | Red 🚨 |
|--------|----------|-----------|---------|
| **Efficiency** | >85% | 75-85% | <75% |
| **Attendance** | >90% | 80-90% | <80% |
| **Total Hours** | >7.5/day | 6-7.5/day | <6/day |
| **Session Switches** | 1-2 | 3-4 | 5+ |
| **Arrival Time** | By 9:00 | By 9:15 | After 9:15 |
| **Idle Time** | <15% | 15-25% | >25% |

---

**Last Updated:** November 27, 2025  
**Version:** 1.0 - Complete Examples  
**Status:** Production Ready
