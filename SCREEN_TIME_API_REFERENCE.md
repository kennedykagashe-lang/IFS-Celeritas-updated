# Screen Time Capture API Reference

## Quick Start

### Start Tracking Time
```bash
curl -X POST "http://localhost:8000/api/v1/time/screen-sessions/start" \
  -H "Authorization: Bearer {token}" \
  -H "Content-Type: application/json" \
  -d '{
    "engagement_id": "A2025-CLIENT1",
    "task_description": "Risk assessment"
  }'
```

### Stop Tracking
```bash
curl -X POST "http://localhost:8000/api/v1/time/screen-sessions/42/end" \
  -H "Authorization: Bearer {token}"
```

### Convert to Time Entry
```bash
curl -X POST "http://localhost:8000/api/v1/time/screen-sessions/42/log-entry" \
  -H "Authorization: Bearer {token}"
```

### View Daily Summary
```bash
curl -X GET "http://localhost:8000/api/v1/time/summary/daily?target_date=2025-01-15" \
  -H "Authorization: Bearer {token}"
```

### View Weekly Summary
```bash
curl -X GET "http://localhost:8000/api/v1/time/summary/weekly?start_date=2025-01-13" \
  -H "Authorization: Bearer {token}"
```

---

## Endpoint Reference

| Method | Endpoint | Purpose |
|--------|----------|---------|
| POST | `/api/v1/time/screen-sessions/start` | Start new tracking session |
| POST | `/api/v1/time/screen-sessions/{id}/end` | End tracking session |
| GET | `/api/v1/time/screen-sessions/active` | Get current active session |
| GET | `/api/v1/time/screen-sessions` | List all sessions with filters |
| GET | `/api/v1/time/screen-sessions/{id}` | Get specific session details |
| POST | `/api/v1/time/screen-sessions/{id}/log-entry` | Convert session to TimeEntry |
| POST | `/api/v1/time/entries` | Manual time entry (unchanged) |
| POST | `/api/v1/time/entries/approve` | Approve time entries (unchanged) |
| GET | `/api/v1/time/entries` | List time entries (unchanged) |
| GET | `/api/v1/time/summary/daily` | Daily time breakdown by engagement |
| GET | `/api/v1/time/summary/weekly` | Weekly time breakdown by engagement |

---

## HTTP Status Codes

| Code | Meaning | Common Causes |
|------|---------|---------------|
| 200 | OK | Request successful |
| 201 | Created | Resource created (sessions, entries) |
| 400 | Bad Request | Active session exists, session closed, invalid duration |
| 401 | Unauthorized | Missing/invalid token |
| 403 | Forbidden | User role not authorized |
| 404 | Not Found | Session/engagement/entry doesn't exist |

---

## Error Response Format

```json
{
  "detail": "User already has an active session for engagement A2025-CLIENT1. End it before starting a new one."
}
```

---

## Data Types

### ScreenTimeSession
```json
{
  "id": 42,
  "user_id": 5,
  "engagement_id": "A2025-CLIENT1",
  "start_time": "2025-01-15T10:30:00",
  "end_time": "2025-01-15T12:00:00",
  "elapsed_minutes": 90,
  "elapsed_hours": 1.5,
  "task_description": "Risk assessment",
  "is_active": false,
  "time_entry_logged": true,
  "created_at": "2025-01-15T10:30:00"
}
```

### TimeEntry
```json
{
  "id": 99,
  "user_id": 5,
  "engagement_id": "A2025-CLIENT1",
  "date": "2025-01-15T10:30:00",
  "hours": 1.5,
  "description": "Auto-logged from screen time: Risk assessment",
  "is_approved": false,
  "screen_time_session_id": 42
}
```

### DailyTimeReport
```json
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
    }
  ]
}
```

### WeeklyTimeReport
```json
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
}
```

---

## Authentication

All endpoints require Bearer token authentication:

```
Authorization: Bearer eyJhbGciOiJIUzI1NiIsInR5cCI6IkpXVCJ9...
```

Obtain token via:
```bash
POST /api/v1/auth/token
{
  "email": "user@firm.com",
  "password": "password"
}
```

---

## Pagination

List endpoints support pagination:

```bash
GET /api/v1/time/screen-sessions?skip=20&limit=10
```

- `skip`: Number of records to skip (default: 0)
- `limit`: Number of records to return (default: 10, max: 100)

---

## Filtering

### By Engagement
```bash
GET /api/v1/time/screen-sessions?engagement_id=A2025-CLIENT1
```

### By Date Range
```bash
GET /api/v1/time/screen-sessions?date_from=2025-01-01&date_to=2025-01-31
```

### Combined
```bash
GET /api/v1/time/screen-sessions?engagement_id=A2025-CLIENT1&date_from=2025-01-01&limit=50
```

---

## Common Workflow: Daily Time Tracking

### Step 1: Check Active Session (9:00 AM)
```bash
GET /api/v1/time/screen-sessions/active
# Returns: null (no active session)
```

### Step 2: Start Working on Engagement
```bash
POST /api/v1/time/screen-sessions/start
{
  "engagement_id": "A2025-CLIENT1",
  "task_description": "Inventory count observation"
}
# Returns: session_id = 123
```

### Step 3: Continue Working...
(System tracks time automatically)

### Step 4: End Session (12:30 PM)
```bash
POST /api/v1/time/screen-sessions/123/end
# Returns: elapsed_hours = 3.5
```

### Step 5: Start Next Session (1:30 PM)
```bash
POST /api/v1/time/screen-sessions/start
{
  "engagement_id": "A2025-CLIENT1",
  "task_description": "Documentation review"
}
# Returns: session_id = 124
```

### Step 6: End Workday (5:00 PM)
```bash
POST /api/v1/time/screen-sessions/124/end
# Returns: elapsed_hours = 3.5
```

### Step 7: Convert Sessions to Entries
```bash
POST /api/v1/time/screen-sessions/123/log-entry
# Returns: TimeEntry with 3.5 hours

POST /api/v1/time/screen-sessions/124/log-entry
# Returns: TimeEntry with 3.5 hours
```

### Step 8: View Daily Summary
```bash
GET /api/v1/time/summary/daily?target_date=2025-01-15
# Shows: Engagement A: 7 hours total
```

### Step 9: Manager Approves (Next Day)
```bash
POST /api/v1/time/entries/approve
{
  "entry_ids": [990, 991]
}
# Both entries now approved for billing
```

---

## Common Workflow: Weekly Review

### View Entire Week
```bash
GET /api/v1/time/summary/weekly?start_date=2025-01-13
```

**Response**: 
- Shows all engagements worked on
- Daily breakdown (Mon-Sun)
- Total hours by engagement
- Helps identify:
  - Which engagements consumed time
  - Daily utilization rate
  - Balance across week
  - Over/under allocation

---

## Troubleshooting

### Problem: "User already has an active session"

**Cause**: Trying to start second session while one is already running

**Solution**:
```bash
# Check current session
GET /api/v1/time/screen-sessions/active

# End it
POST /api/v1/time/screen-sessions/{id}/end

# Then start new session
POST /api/v1/time/screen-sessions/start
```

---

### Problem: "Session has no measurable duration"

**Cause**: Trying to log entry from session with zero duration

**Solution**:
- Verify session start and end times are different
- Check session was properly ended (end_time is not null)
- Elapsed hours must be > 0

---

### Problem: "Cannot create time entry from active session"

**Cause**: Trying to convert a session that's still running

**Solution**:
```bash
# End the session first
POST /api/v1/time/screen-sessions/{id}/end

# Then convert
POST /api/v1/time/screen-sessions/{id}/log-entry
```

---

### Problem: "Engagement not found"

**Cause**: engagement_id doesn't exist in system

**Solution**:
- Verify engagement code is correct
- Check engagement is active (not deleted)
- Engagement must exist in system before creating sessions

---

## Performance Tips

1. **Use Daily Summary for EOD Review**
   - Single call shows all engagements worked on
   - Better than listing individual sessions

2. **Use Weekly Summary for Planning**
   - See engagement trends
   - Identify underutilized areas
   - Plan next week allocation

3. **Pagination for Long Session Lists**
   - Don't fetch all history at once
   - Use skip/limit parameters
   - Better for mobile apps

4. **Batch Approval**
   - Approve multiple entries in one call
   - Reduces API overhead

---

## Integration Examples

### Python Client
```python
import requests

# Login
response = requests.post(
  "http://localhost:8000/api/v1/auth/token",
  json={"email": "user@firm.com", "password": "pass"}
)
token = response.json()["access_token"]

# Start session
headers = {"Authorization": f"Bearer {token}"}
response = requests.post(
  "http://localhost:8000/api/v1/time/screen-sessions/start",
  headers=headers,
  json={
    "engagement_id": "A2025-CLIENT1",
    "task_description": "Risk assessment"
  }
)
session_id = response.json()["id"]

# End session
response = requests.post(
  f"http://localhost:8000/api/v1/time/screen-sessions/{session_id}/end",
  headers=headers
)
elapsed_hours = response.json()["elapsed_hours"]
```

### JavaScript/React
```javascript
// Start tracking
const response = await fetch('/api/v1/time/screen-sessions/start', {
  method: 'POST',
  headers: {
    'Authorization': `Bearer ${token}`,
    'Content-Type': 'application/json'
  },
  body: JSON.stringify({
    engagement_id: 'A2025-CLIENT1',
    task_description: 'Risk assessment'
  })
});
const session = await response.json();

// Stop tracking
const endResponse = await fetch(`/api/v1/time/screen-sessions/${session.id}/end`, {
  method: 'POST',
  headers: { 'Authorization': `Bearer ${token}` }
});
const endedSession = await endResponse.json();
```

---

## Rate Limiting

No rate limiting currently enforced. Production deployment should consider:
- Max 100 requests/minute per user
- Max 1000 requests/minute per IP
- Session creation: Max 1 per minute per user

---

## Changelog

### v1.0 (Initial Release)
- Start/stop screen time sessions
- Session duration calculation
- Convert sessions to time entries
- Daily time summaries
- Weekly time breakdowns
- Integration with existing time entry approval

---

## Support

For issues or questions:
1. Check this guide's Troubleshooting section
2. Review the comprehensive implementation guide
3. Check application logs
4. Contact system administrator

