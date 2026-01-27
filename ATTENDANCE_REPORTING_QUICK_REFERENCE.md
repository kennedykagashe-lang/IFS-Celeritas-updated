# Attendance Reporting System - Quick Reference

## 🚀 Quick Start (3 Minutes)

### For Partners: Daily Team Check (Morning Standup)

```bash
curl -X POST http://localhost:8000/api/v1/time/attendance/team-daily \
  -H "Authorization: Bearer YOUR_TOKEN" \
  -H "Content-Type: application/json" \
  -d '{
    "start_date": "2025-11-27",
    "end_date": "2025-11-27",
    "staff_ids": null,
    "departments": ["Audit"],
    "include_leaves": true
  }'
```

**Response Highlights:**
- `present_count`: How many staff are present today
- `attendance_percentage`: Team presence percentage
- `avg_efficiency_score`: Team productivity level
- `staff_details`: Individual metrics for each person

---

### For Admin: Individual Check (Anytime)

```bash
curl http://localhost:8000/api/v1/time/attendance/daily/5?date_param=2025-11-27 \
  -H "Authorization: Bearer YOUR_TOKEN"
```

**You Get:**
- Arrival and departure times
- Total hours worked
- Primary engagement they worked on
- Efficiency score
- Number of login/logout sessions

---

## 📊 4 Report Types

| Report | When to Use | Who Can Use | Response Time |
|--------|-------------|------------|--------------|
| **Daily Staff** | Check one person's attendance | Partner, Admin, Manager | Instant |
| **Team Daily** | Check whole team attendance | Partner, Admin, Manager | Instant |
| **Detailed** | Deep dive investigation | Partner, Admin only | Instant |
| **Export** | Payroll/external systems | Partner, Admin only | Few seconds |

---

## 🔍 Understanding the Reports

### Daily Report Explained

```json
{
  "staff_id": 1,                          // Who
  "staff_name": "John Smith",             
  "attendance_date": "2025-11-27",        // When
  "arrival_time": "08:45",                // What time arrived
  "departure_time": "17:30",              // What time left
  "total_hours_worked": 8.5,              // Total time at work
  "is_present": true,                     // Present today?
  "primary_engagement_id": "A2025-ABC1",  // Main project worked on
  "engagement_hours": 7.5,                // Hours logged to that project
  "sessions_count": 4                     // How many times logged in
}
```

**Quick Interpretation:**
- John arrived at 8:45 AM ✅
- Worked 8.5 hours total ✅
- Logged 7.5 hours to Audit engagement
- 1 hour unaccounted (admin, lunch, other tasks) ✅
- Logged in/out 4 times (normal) ✅

---

### Team Report Explained

```json
{
  "report_date": "2025-11-27",
  "total_staff_count": 15,
  "present_count": 14,                    // 14 out of 15 here
  "absent_count": 0,
  "on_leave_count": 1,                    // 1 person on approved leave
  "attendance_percentage": 93.3,          // 93.3% of team present
  "avg_efficiency_score": 87.5,           // Team avg 87.5% productive
  "avg_hours_per_staff": 7.5,
  "total_engagement_hours": 112.5,        // Total billable hours
  "staff_details": [...]                  // Individual breakdown
}
```

**Quick Interpretation:**
- ✅ 93% attendance - good
- ⚠️ One person on approved leave - no issue
- ✅ 87.5% efficiency - acceptable (>75% is good)
- ✅ 112.5 total hours - team is productive

---

## 📈 Key Metrics at a Glance

### Efficiency Score

**What:** % of time actually spent working on billable engagements

**Formula:** `(Hours logged to engagements / Total hours at work) × 100`

**Interpretation:**
- **90%+** → Excellent focus ⭐
- **75-89%** → Good productivity ✅
- **60-74%** → Acceptable (some admin/meetings)
- **<60%** → Needs follow-up ⚠️

**Example:** Staff worked 8 hours, logged 7 hours to projects = 87.5% efficient

---

### Attendance Percentage

**What:** % of staff showing up

**Formula:** `(Present / Total) × 100`

**Example:** 14 present out of 15 total = 93.3%

**Target:** >90% is excellent

---

### Session Duration

**What:** How long each work session is

**Interpretation:**
- **>2 hours** → Deep focus work
- **1-2 hours** → Normal work blocks
- **<1 hour** → Frequent context switches

---

## 🎯 Common Scenarios

### Scenario 1: Staff has low efficiency score (65%)

```
Possible Reasons:
1. Not logging time entries (screen time tracked but entries not logged)
2. In meetings most of the day
3. Administrative work not billed to engagement
4. New staff member learning job

Action:
- Check detailed report to see which engagements worked on
- Review if meetings were scheduled
- Discuss with staff about logging practices
```

---

### Scenario 2: Team attendance dropped (75% from normal 90%)

```
Possible Reasons:
1. Multiple staff on approved leave
2. Unscheduled absences
3. Remote work not being tracked properly

Action:
- Check "on_leave_count" field
- Investigate absences
- Follow up with absent staff
- Verify attendance system is capturing remote logins
```

---

### Scenario 3: Staff showing 0 hours but is_present = true

```
Possible Reasons:
1. Staff logged in but didn't log any time entries
2. Screen time not being tracked
3. System lag in data sync

Action:
- Check detailed report for attendance sessions (they did login)
- Verify time entries exist or will be logged
- Check screen time sessions if using automatic tracking
- May be normal for support/admin staff without time entry requirement
```

---

## 🔐 Who Can See What

```
ROLE: Partner
CAN SEE:
├─ Daily report for any staff ✅
├─ Team daily report ✅
├─ Detailed report with all metrics ✅
└─ Export data ✅

ROLE: Admin
CAN SEE:
├─ Daily report for any staff ✅
├─ Team daily report ✅
├─ Detailed report with all metrics ✅
└─ Export data ✅

ROLE: Manager
CAN SEE:
├─ Daily report for team members ✅
├─ Team daily report ✅
└─ Cannot see detailed (audit restricted) ❌

ROLE: Any Staff
CAN SEE:
├─ Own daily report ✅
└─ Cannot see others ❌
```

---

## 💻 API Endpoints Quick List

```
GET    /api/v1/time/attendance/daily/{staff_id}?date_param=YYYY-MM-DD
       → Single staff daily report

POST   /api/v1/time/attendance/team-daily
       → Team attendance dashboard

GET    /api/v1/time/attendance/detailed/{staff_id}?date_param=YYYY-MM-DD
       → Deep dive (Partner/Admin only)

GET    /api/v1/time/attendance/export?start_date=YYYY-MM-DD&end_date=YYYY-MM-DD
       → Bulk export for analysis
```

---

## 📱 Usage Patterns

### Morning (9:00 AM)
**Partner checks:** Team daily report
- Who's absent/on leave
- Overall attendance %
- Early productivity snapshot

---

### Midday (12:00 PM)
**Manager checks:** Daily report for specific staff
- Verify key staff are working
- Check engagement assignments
- Spot check efficiency

---

### Afternoon (4:00 PM)
**Admin checks:** Detailed report if needed
- Investigate unusual patterns
- Verify time entries logged
- Prepare for end-of-day summary

---

### End of Week (Friday)
**Partner does:** Export weekly data
- Weekly efficiency trends
- Hours per engagement
- Staff utilization analysis
- Identify top/bottom performers

---

### End of Month (30th)
**HR does:** Export monthly data for payroll
- Total hours per staff
- Attendance records for leave/half-day marking
- Compliance documentation

---

## 🚨 Red Flags to Watch

| Flag | What It Means | Action |
|------|--------------|--------|
| Efficiency <60% | Low productivity | Check with staff, review workload |
| Arrival >10 min late | Potential issue | Monitor pattern, discuss if chronic |
| No sessions (but is_present) | Attendance not tracked | Verify system, check manual entry |
| Multiple context switches | Distraction/interruptions | Review workload, adjust assignments |
| Attendance <80% | High absence rate | Investigate reason, check approvals |

---

## 📲 Mobile Access

Partners can access daily/team reports via mobile:

```
https://api.yourcompany.com/api/v1/time/attendance/daily/5?date_param=2025-11-27
```

Recommended mobile dashboard app would:
- ✅ Show team attendance at glance
- ✅ Drill down to individual staff
- ✅ Push notifications for absences
- ✅ Offline caching of last report

---

## 🔧 Troubleshooting

### "Staff not found" error
- Verify staff_id is correct
- Check staff is active (not deleted)

### "No attendance data"
- Check date format: YYYY-MM-DD
- Verify staff logged in on that date
- Check AttendanceSession records exist

### "Permission denied"
- Verify you have Partner/Admin role
- Check token is valid and not expired

### Export takes too long
- Reduce date range (try 1 week instead of 1 month)
- Try JSON format instead of CSV
- Filter to specific staff IDs

---

## 📊 Integration Points

### Can integrate with:
- **Payroll Systems** - Export attendance for hours/leave tracking
- **Project Management** - Link engagement hours to project timelines
- **BI/Analytics Tools** - Import for custom dashboards
- **HR Systems** - Feed attendance data to leave/absence tracking
- **Mobile Apps** - Real-time team status
- **Slack Bots** - Daily attendance summaries
- **Email Reports** - Scheduled daily/weekly summaries

---

## 🎓 Training Checklist

- [ ] Partners trained on daily team report
- [ ] Managers trained on individual daily reports
- [ ] Admins trained on detailed reports & exports
- [ ] HR trained on payroll export process
- [ ] IT trained on system access & troubleshooting
- [ ] All users aware of data privacy (GDPR/local laws)

---

## 📞 Quick Help

**Q: How often should I check reports?**
A: Daily for Partners (morning standup), as-needed for others

**Q: What if attendance looks wrong?**
A: Check detailed report for session-level data, verify time entries are logged

**Q: Can I see past data?**
A: Yes, export any date range in history

**Q: How is efficiency calculated?**
A: (Hours logged to engagements / Total hours at work) × 100

**Q: Who can see what data?**
A: See "🔐 Who Can See What" section above

---

**Last Updated:** November 27, 2025  
**For Issues:** Contact IT Support or System Admin  
**Documentation:** See ATTENDANCE_REPORTING_GUIDE.md for complete details
