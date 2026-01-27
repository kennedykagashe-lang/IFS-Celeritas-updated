# Screen Time Capture System - Testing & Deployment Guide

## Testing the Implementation

### 1. Database Setup

The system uses SQLAlchemy ORM with auto-creation of tables. No migrations needed.

**Verify tables created**:
```sql
-- Check screen_time_sessions table
SELECT * FROM screen_time_sessions LIMIT 1;

-- Check updated time_entries table
PRAGMA table_info(time_entries);
-- Should show: screen_time_session_id column
```

---

### 2. Manual Testing via FastAPI Docs

Navigate to: `http://localhost:8000/docs`

#### Test 1: Start Screen Time Session
1. Click **POST /api/v1/time/screen-sessions/start**
2. Click "Try it out"
3. Enter JSON:
```json
{
  "engagement_id": "A2025-001",
  "task_description": "Test session for risk assessment"
}
```
4. Click "Execute"
5. **Expected**: 201 Created with session data including `is_active: true`

#### Test 2: Get Active Session
1. Click **GET /api/v1/time/screen-sessions/active**
2. Click "Try it out" → "Execute"
3. **Expected**: 200 OK with the session created in Test 1

#### Test 3: Try Starting Another Session (Should Fail)
1. Click **POST /api/v1/time/screen-sessions/start** again
2. Same engagement or different
3. **Expected**: 400 Bad Request with message about active session

#### Test 4: End Session
1. Click **POST /api/v1/time/screen-sessions/{session_id}/end**
2. Replace {session_id} with ID from Test 1
3. Click "Execute"
4. **Expected**: 200 OK with `is_active: false`, `elapsed_minutes` and `elapsed_hours` populated

#### Test 5: Convert to Time Entry
1. Click **POST /api/v1/time/screen-sessions/{session_id}/log-entry**
2. Use session_id from previous test
3. Click "Execute"
4. **Expected**: 201 Created with TimeEntry object

#### Test 6: Daily Summary
1. Click **GET /api/v1/time/summary/daily**
2. Add query param `target_date=2025-01-15` (or today's date)
3. Click "Execute"
4. **Expected**: 200 OK with list of daily reports showing time by engagement

#### Test 7: Weekly Summary
1. Click **GET /api/v1/time/summary/weekly**
2. Add query param `start_date=2025-01-13` (a Monday)
3. Click "Execute"
4. **Expected**: 200 OK with list of weekly reports with daily breakdown

#### Test 8: Manual Time Entry Still Works
1. Click **POST /api/v1/time/entries**
2. Enter:
```json
{
  "engagement_id": "A2025-002",
  "date": "2025-01-15T14:00:00",
  "hours": 2.5,
  "description": "Manual entry test"
}
```
3. **Expected**: 201 Created with TimeEntry (no screen_time_session_id)

#### Test 9: Approval Workflow
1. Click **POST /api/v1/time/entries/approve**
2. Enter body:
```json
["99", "100"]
```
(Use IDs from previous entries)
3. **Expected**: 200 OK with message about approved entries

---

## Programmatic Testing (Pytest)

Create `test_screen_time.py`:

```python
import pytest
from fastapi.testclient import TestClient
from datetime import datetime, timedelta
from sqlalchemy import create_engine
from sqlalchemy.orm import sessionmaker

from main import app
from database import Base, get_db
from models import User, Engagement, ScreenTimeSession, TimeEntry
from security import get_password_hash

# Test database setup
SQLALCHEMY_TEST_DATABASE_URL = "sqlite:///./test_ifs.db"
engine = create_engine(SQLALCHEMY_TEST_DATABASE_URL, connect_args={"check_same_thread": False})
TestingSessionLocal = sessionmaker(autocommit=False, autoflush=False, bind=engine)

Base.metadata.create_all(bind=engine)

def override_get_db():
    db = TestingSessionLocal()
    try:
        yield db
    finally:
        db.close()

app.dependency_overrides[get_db] = override_get_db
client = TestClient(app)

# Fixtures
@pytest.fixture(scope="function")
def test_db():
    Base.metadata.create_all(bind=engine)
    yield TestingSessionLocal()
    Base.metadata.drop_all(bind=engine)

@pytest.fixture
def test_user(test_db):
    user = User(
        email="testuser@firm.com",
        hashed_password=get_password_hash("testpass"),
        role="Associate",
        is_active=True,
        name="Test User",
        department="Audit"
    )
    test_db.add(user)
    test_db.commit()
    test_db.refresh(user)
    return user

@pytest.fixture
def test_engagement(test_db):
    engagement = Engagement(
        id="A2025-TEST01",
        client_id=1,
        service_type="Audit",
        status="Planning",
        unique_engagement_code="A2025-TEST01"
    )
    test_db.add(engagement)
    test_db.commit()
    test_db.refresh(engagement)
    return engagement

@pytest.fixture
def auth_token(test_user):
    # Simulate login to get token
    response = client.post(
        "/api/v1/auth/token",
        data={"username": test_user.email, "password": "testpass"}
    )
    return response.json()["access_token"]

# Tests

def test_start_screen_time_session(auth_token, test_engagement):
    """Test starting a screen time session"""
    response = client.post(
        "/api/v1/time/screen-sessions/start",
        headers={"Authorization": f"Bearer {auth_token}"},
        json={
            "engagement_id": test_engagement.id,
            "task_description": "Test work"
        }
    )
    assert response.status_code == 201
    data = response.json()
    assert data["is_active"] == True
    assert data["engagement_id"] == test_engagement.id
    assert data["elapsed_hours"] is None
    return data["id"]

def test_cannot_start_duplicate_session(auth_token, test_engagement):
    """Test that user can't have two active sessions"""
    # Start first session
    response1 = client.post(
        "/api/v1/time/screen-sessions/start",
        headers={"Authorization": f"Bearer {auth_token}"},
        json={"engagement_id": test_engagement.id, "task_description": "Session 1"}
    )
    assert response1.status_code == 201
    
    # Try to start second session
    response2 = client.post(
        "/api/v1/time/screen-sessions/start",
        headers={"Authorization": f"Bearer {auth_token}"},
        json={"engagement_id": test_engagement.id, "task_description": "Session 2"}
    )
    assert response2.status_code == 400
    assert "already has an active session" in response2.json()["detail"]

def test_get_active_session(auth_token, test_engagement):
    """Test retrieving active session"""
    # Start session
    start_response = client.post(
        "/api/v1/time/screen-sessions/start",
        headers={"Authorization": f"Bearer {auth_token}"},
        json={"engagement_id": test_engagement.id}
    )
    session_id = start_response.json()["id"]
    
    # Get active session
    response = client.get(
        "/api/v1/time/screen-sessions/active",
        headers={"Authorization": f"Bearer {auth_token}"}
    )
    assert response.status_code == 200
    data = response.json()
    assert data["id"] == session_id
    assert data["is_active"] == True

def test_end_screen_time_session(auth_token, test_engagement):
    """Test ending a screen time session"""
    # Start session
    start_response = client.post(
        "/api/v1/time/screen-sessions/start",
        headers={"Authorization": f"Bearer {auth_token}"},
        json={"engagement_id": test_engagement.id}
    )
    session_id = start_response.json()["id"]
    
    # Wait a bit to have measurable duration
    import time
    time.sleep(1)
    
    # End session
    end_response = client.post(
        f"/api/v1/time/screen-sessions/{session_id}/end",
        headers={"Authorization": f"Bearer {auth_token}"}
    )
    assert end_response.status_code == 200
    data = end_response.json()
    assert data["is_active"] == False
    assert data["end_time"] is not None
    assert data["elapsed_minutes"] is not None
    assert data["elapsed_hours"] is not None

def test_cannot_end_inactive_session(auth_token, test_engagement):
    """Test that can't end an already-ended session"""
    # Start and end session
    start_response = client.post(
        "/api/v1/time/screen-sessions/start",
        headers={"Authorization": f"Bearer {auth_token}"},
        json={"engagement_id": test_engagement.id}
    )
    session_id = start_response.json()["id"]
    
    # End it
    client.post(
        f"/api/v1/time/screen-sessions/{session_id}/end",
        headers={"Authorization": f"Bearer {auth_token}"}
    )
    
    # Try to end again
    response = client.post(
        f"/api/v1/time/screen-sessions/{session_id}/end",
        headers={"Authorization": f"Bearer {auth_token}"}
    )
    assert response.status_code == 400
    assert "already closed" in response.json()["detail"]

def test_log_entry_from_session(auth_token, test_engagement):
    """Test converting session to time entry"""
    # Start and end session
    start_response = client.post(
        "/api/v1/time/screen-sessions/start",
        headers={"Authorization": f"Bearer {auth_token}"},
        json={"engagement_id": test_engagement.id}
    )
    session_id = start_response.json()["id"]
    
    import time
    time.sleep(1)
    
    client.post(
        f"/api/v1/time/screen-sessions/{session_id}/end",
        headers={"Authorization": f"Bearer {auth_token}"}
    )
    
    # Convert to entry
    response = client.post(
        f"/api/v1/time/screen-sessions/{session_id}/log-entry",
        headers={"Authorization": f"Bearer {auth_token}"}
    )
    assert response.status_code == 201
    data = response.json()
    assert data["screen_time_session_id"] == session_id
    assert data["is_approved"] == False

def test_daily_summary(auth_token, test_engagement):
    """Test daily time summary"""
    # Create sessions and entries
    for i in range(2):
        start_response = client.post(
            "/api/v1/time/screen-sessions/start",
            headers={"Authorization": f"Bearer {auth_token}"},
            json={"engagement_id": test_engagement.id}
        )
        session_id = start_response.json()["id"]
        
        import time
        time.sleep(0.5)
        
        client.post(
            f"/api/v1/time/screen-sessions/{session_id}/end",
            headers={"Authorization": f"Bearer {auth_token}"}
        )
    
    # Get daily summary
    response = client.get(
        "/api/v1/time/summary/daily",
        headers={"Authorization": f"Bearer {auth_token}"}
    )
    assert response.status_code == 200
    data = response.json()
    assert len(data) > 0
    assert data[0]["engagement_id"] == test_engagement.id
    assert data[0]["total_hours"] > 0

def test_weekly_summary(auth_token, test_engagement):
    """Test weekly time summary"""
    # Create a session
    start_response = client.post(
        "/api/v1/time/screen-sessions/start",
        headers={"Authorization": f"Bearer {auth_token}"},
        json={"engagement_id": test_engagement.id}
    )
    session_id = start_response.json()["id"]
    
    import time
    time.sleep(1)
    
    client.post(
        f"/api/v1/time/screen-sessions/{session_id}/end",
        headers={"Authorization": f"Bearer {auth_token}"}
    )
    
    # Get weekly summary
    response = client.get(
        "/api/v1/time/summary/weekly",
        headers={"Authorization": f"Bearer {auth_token}"}
    )
    assert response.status_code == 200
    data = response.json()
    assert len(data) > 0

# Run tests
if __name__ == "__main__":
    pytest.main([__file__, "-v"])
```

**Run tests**:
```bash
pytest test_screen_time.py -v
```

---

## Integration Testing Checklist

- [ ] Database schema created correctly
- [ ] Can start screen time session
- [ ] Cannot start duplicate active session
- [ ] Can get active session
- [ ] Can end session with correct elapsed time
- [ ] Cannot end already-closed session
- [ ] Can convert session to time entry
- [ ] Cannot convert active session
- [ ] Cannot convert zero-duration session
- [ ] Daily summary aggregates correctly
- [ ] Weekly summary shows daily breakdown
- [ ] Manual time entries still work
- [ ] Approval workflow unchanged
- [ ] Different engagements tracked separately
- [ ] Multiple sessions per day work
- [ ] Date filtering works
- [ ] Pagination works
- [ ] Unauthorized access blocked (401)
- [ ] Forbidden access blocked (403)

---

## Deployment Checklist

### Pre-Deployment
- [ ] All tests passing (pytest)
- [ ] Manual testing via Swagger docs completed
- [ ] Code review completed
- [ ] Database migration plan (if applicable)
- [ ] Backup of production database taken
- [ ] Deployment rollback plan documented

### Deployment
- [ ] Deploy updated `time_billing.py`
- [ ] Deploy updated `models.py` with ScreenTimeSession
- [ ] Deploy updated `schemas.py` with new schemas
- [ ] Deploy main.py (already includes router)
- [ ] Tables auto-created on startup via ORM

### Post-Deployment
- [ ] Verify API docs load correctly
- [ ] Test endpoints via Swagger docs
- [ ] Verify database tables created
- [ ] Monitor application logs
- [ ] Smoke test: Create sample session
- [ ] Test approval workflow

### Rollback Plan (if needed)
- [ ] Revert code changes
- [ ] Restart application
- [ ] Verify old time entry endpoints work
- [ ] ScreenTimeSession data preserved in database (no data loss)

---

## Performance Monitoring

### Key Metrics to Monitor

1. **Response Times**
   - Session creation: < 100ms
   - End session: < 100ms
   - Daily summary: < 500ms
   - Weekly summary: < 1000ms

2. **Database Queries**
   - Monitor indexes on user_id, engagement_id
   - Check query plans for summary endpoints
   - Monitor slow queries

3. **Error Rates**
   - Track 400/401/403/404 errors
   - Monitor business logic errors (duplicate sessions, etc.)

### Query Optimization

Add indexes if not auto-created:
```sql
CREATE INDEX idx_screen_sessions_user ON screen_time_sessions(user_id);
CREATE INDEX idx_screen_sessions_engagement ON screen_time_sessions(engagement_id);
CREATE INDEX idx_screen_sessions_active ON screen_time_sessions(is_active, user_id);
CREATE INDEX idx_screen_sessions_date ON screen_time_sessions(start_time);
```

---

## User Training

### For Staff (End Users)

1. **Basic Workflow**
   - Open time tracking interface
   - Click "Start" button
   - Select engagement from dropdown
   - Optional: Add task description
   - Continue working
   - Click "Stop" when done
   - Sessions convert to time entries automatically

2. **Daily Best Practices**
   - Start session when beginning work on engagement
   - End session when switching tasks
   - Review daily summary at EOD
   - Convert sessions to entries for approval
   - Approve by manager next day

3. **Mobile App Usage**
   - Widget shows active session time
   - Notification if session running at EOD
   - Background tracking (if enabled)
   - Offline support (if implemented)

### For Managers

1. **Approval Workflow**
   - Review pending time entries
   - Check screen-time-sourced entries for reasonableness
   - Approve in bulk
   - Monitor staff utilization via summary reports

2. **Reporting**
   - Daily summary: Staff productivity by engagement
   - Weekly summary: Utilization rates, client focus
   - Identify over/under-allocated engagements

---

## Configuration Options (Future)

These can be added to config.py:

```python
# Screen Time Configuration
SCREEN_TIME_ENABLED = True
MAX_SESSION_HOURS = 12  # Maximum session duration
IDLE_TIMEOUT_MINUTES = 5  # Auto-pause after inactivity
ALLOW_PARALLEL_SESSIONS = False  # One active session per user
AUTO_CONVERT_TO_ENTRY = False  # Auto-create entry when session ends
REQUIRE_TASK_DESCRIPTION = False  # Mandate task description
```

---

## Monitoring & Alerting

### Recommended Alerts

1. **High Error Rate**
   - Alert if > 5% of requests return errors
   - Check for engagement not found, duplicate session errors

2. **Performance Degradation**
   - Alert if daily summary takes > 1 second
   - Alert if session creation takes > 200ms

3. **Data Anomalies**
   - Sessions with > 24 hour duration
   - Sessions with negative duration
   - Users with > 20 active sessions (data integrity issue)

---

## Maintenance Tasks

### Weekly
- Monitor error logs
- Check performance metrics
- Verify backup completeness

### Monthly
- Review analytics dashboard
- Analyze time tracking patterns
- Identify usage trends

### Quarterly
- Database optimization (VACUUM, ANALYZE)
- Performance tuning based on metrics
- Feature usage analysis
- User feedback review

---

## Support Contacts

- **Technical Issues**: Development team
- **User Issues**: Help desk / Training team
- **Data Issues**: Database administrator
- **Business Issues**: Engagement manager / Finance

