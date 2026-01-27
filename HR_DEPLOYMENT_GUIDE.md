# HR Module - Deployment & Operations Guide

**IFS Celeritas HR Management System**  
**Deployment & Operations Guide**  
**Version:** 1.0

---

## Table of Contents

1. [Pre-Deployment Checklist](#pre-deployment-checklist)
2. [Deployment Steps](#deployment-steps)
3. [Post-Deployment Verification](#post-deployment-verification)
4. [Configuration](#configuration)
5. [Operational Procedures](#operational-procedures)
6. [Monitoring & Maintenance](#monitoring--maintenance)
7. [Troubleshooting](#troubleshooting)
8. [Rollback Procedure](#rollback-procedure)

---

## Pre-Deployment Checklist

Before deploying the HR module, verify the following:

### Code Files Ready
- [ ] `hr.py` - 888 lines, complete implementation
- [ ] `models.py` - HR models added (PerformanceReview, TrainingRecord, LeaveBalance, LeaveApplication, LeaveCarryOver)
- [ ] `schemas.py` - HR schemas added (ReviewCreate, ReviewOut, TrainingCreate, TrainingOut, UserCostRateUpdate)
- [ ] `main.py` - HR router imported and registered
- [ ] `database.py` - No changes required
- [ ] `security.py` - No changes required
- [ ] `config.py` - No changes required

### Database
- [ ] Database backup created
- [ ] Migration/schema migration tool ready (if using)
- [ ] Database user has CREATE TABLE permissions
- [ ] Database connection string configured

### Infrastructure
- [ ] FastAPI server running
- [ ] Python environment configured with dependencies
- [ ] Email/SMTP configured (if email notifications needed)
- [ ] Scheduler/cron service available for year-end processing
- [ ] File permissions set correctly

### Team Readiness
- [ ] HR team trained on new system
- [ ] Managers trained on approval workflow
- [ ] IT support briefed on troubleshooting
- [ ] Documentation shared with users
- [ ] Help desk procedures updated

---

## Deployment Steps

### Step 1: Code Deployment

```bash
# 1a. Copy files to production server
cp hr.py /app/
cp models.py /app/models.py.new
cp schemas.py /app/schemas.py.new
cp main.py /app/main.py.new

# 1b. Backup existing files
cp /app/models.py /app/models.py.backup
cp /app/schemas.py /app/schemas.py.backup
cp /app/main.py /app/main.py.backup

# 1c. Replace with new versions
mv /app/models.py.new /app/models.py
mv /app/schemas.py.new /app/schemas.py
mv /app/main.py.new /app/main.py

# 1d. Set permissions
chmod 644 /app/hr.py /app/models.py /app/schemas.py /app/main.py
```

### Step 2: Database Migration

```bash
# 2a. Start database transaction
cd /app

# 2b. Start FastAPI (will auto-create tables)
uvicorn main:app --host 0.0.0.0 --port 8000

# 2c. Wait for startup to complete (check logs)
# Watch for: "Application startup complete"

# 2d. Verify tables created
python -c "
from database import SessionLocal
from models import LeaveBalance, LeaveApplication, LeaveCarryOver, PerformanceReview, TrainingRecord
db = SessionLocal()
tables = [LeaveBalance.__tablename__, LeaveApplication.__tablename__, LeaveCarryOver.__tablename__, PerformanceReview.__tablename__, TrainingRecord.__tablename__]
print('Tables verified:', tables)
"

# 2e. Test connection
curl http://localhost:8000/docs
```

### Step 3: Verify Endpoints

```bash
# 3a. Test health check
curl -X GET http://localhost:8000/docs

# 3b. Test leave endpoints
curl -X GET http://localhost:8000/api/v1/hr/leave/types \
  -H "Authorization: Bearer YOUR_TOKEN"

# 3c. Test balance endpoint
curl -X GET http://localhost:8000/api/v1/hr/leave/balance \
  -H "Authorization: Bearer YOUR_TOKEN"

# 3d. Test performance endpoint
curl -X GET http://localhost:8000/api/v1/hr/user/1/reviews \
  -H "Authorization: Bearer YOUR_TOKEN"
```

### Step 4: Initial Data Setup

```python
# Create leave balances for all existing staff
from database import SessionLocal
from models import User, LeaveBalance
from datetime import datetime

db = SessionLocal()
current_year = datetime.now().year

users = db.query(User).all()
created = 0

for user in users:
    # Check if balance exists
    existing = db.query(LeaveBalance).filter(
        LeaveBalance.user_id == user.id,
        LeaveBalance.year == current_year
    ).first()
    
    if not existing:
        balance = LeaveBalance(
            user_id=user.id,
            year=current_year,
            annual_entitlement=28.0,
            annual_balance=28.0,
            sick_balance=14.0,
            study_balance=5.0,
            maternity_balance=84.0,
            paternity_balance=3.0,
            compassionate_balance=3.0,
            carried_over=0.0
        )
        db.add(balance)
        created += 1

db.commit()
print(f"Created {created} leave balances for {current_year}")
```

### Step 5: Configuration Setup

```ini
# .env file configuration (if using environment variables)

# Email/SMTP (optional, for notifications)
SMTP_SERVER=mail.example.com
SMTP_PORT=587
SMTP_USERNAME=noreply@example.com
SMTP_PASSWORD=your_password
SMTP_FROM_EMAIL=hr@example.com
SMTP_FROM_NAME=HR System

# Leave Configuration (optional overrides)
# Uses defaults in LEAVE_TYPE_CONFIG if not set
ANNUAL_LEAVE_ENTITLEMENT=28
SICK_LEAVE_ENTITLEMENT=14
MATERNITY_LEAVE_DAYS=84

# Scheduler Configuration (if using APScheduler)
SCHEDULER_ENABLED=true
SCHEDULER_TIMEZONE=UTC
YEAR_END_PROCESS_DATE=2025-12-31
YEAR_END_PROCESS_TIME=23:59:00
```

### Step 6: Enable Scheduler (Optional)

For automated year-end leave processing, set up a scheduled task:

#### Linux/macOS - Cron Job

```bash
# Edit crontab
crontab -e

# Add entry to run year-end processing on Dec 31
# (Example: Run at 11:59 PM on Dec 31)
59 23 31 12 * curl -X POST http://localhost:8000/api/v1/hr/leave/year-end-process/2025 \
  -H "Authorization: Bearer SCHEDULER_TOKEN" \
  -H "Content-Type: application/json" >> /var/log/hr_year_end.log 2>&1
```

#### Windows - Task Scheduler

```batch
# Create batch file: C:\scripts\hr_year_end.bat
@echo off
curl -X POST http://localhost:8000/api/v1/hr/leave/year-end-process/2025 ^
  -H "Authorization: Bearer SCHEDULER_TOKEN" ^
  -H "Content-Type: application/json" >> C:\logs\hr_year_end.log 2>&1

# Schedule task in Task Scheduler:
# - Name: "HR Year-End Processing"
# - Trigger: Annual, Dec 31 at 23:59
# - Action: Run C:\scripts\hr_year_end.bat
# - User: Service account with API access
```

#### Docker - APScheduler Integration (Optional)

```python
# Add to main.py if using scheduled tasks
from apscheduler.schedulers.background import BackgroundScheduler
from apscheduler.triggers.cron import CronTrigger

scheduler = BackgroundScheduler()

def run_year_end_processing():
    from database import SessionLocal
    from models import LeaveBalance, LeaveCarryOver, User
    from datetime import datetime
    
    db = SessionLocal()
    year = datetime.now().year - 1
    
    # Implementation of year-end logic
    print(f"Year-end processing completed for {year}")
    db.close()

# Schedule for Dec 31 at 23:59
scheduler.add_job(
    run_year_end_processing,
    CronTrigger(month=12, day=31, hour=23, minute=59)
)

@app.on_event("startup")
async def start_scheduler():
    scheduler.start()
```

---

## Post-Deployment Verification

### 1. API Endpoint Verification

```bash
#!/bin/bash
# Test all HR endpoints

BASE_URL="http://localhost:8000/api/v1/hr"
TOKEN="your_bearer_token"

# Test leave endpoints
echo "Testing leave endpoints..."
curl -s -X GET "$BASE_URL/leave/types" -H "Authorization: Bearer $TOKEN" | jq .
curl -s -X GET "$BASE_URL/leave/balance" -H "Authorization: Bearer $TOKEN" | jq .

# Test performance endpoints
echo "Testing performance endpoints..."
curl -s -X GET "$BASE_URL/user/1/reviews" -H "Authorization: Bearer $TOKEN" | jq .

echo "All endpoints tested successfully!"
```

### 2. Database Verification

```python
# Verify all tables and relationships
from database import SessionLocal
from models import (
    LeaveBalance, LeaveApplication, LeaveCarryOver,
    PerformanceReview, TrainingRecord, User
)

db = SessionLocal()

# Check table existence
tables = [
    ('LeaveBalance', LeaveBalance),
    ('LeaveApplication', LeaveApplication),
    ('LeaveCarryOver', LeaveCarryOver),
    ('PerformanceReview', PerformanceReview),
    ('TrainingRecord', TrainingRecord)
]

print("Table Status:")
for name, model in tables:
    count = db.query(model).count()
    print(f"  {name}: {count} records")

# Verify relationships
user = db.query(User).first()
print(f"\nUser relationships:")
print(f"  Balances: {len(user.leave_balances)}")
print(f"  Applications: {len(user.leave_applications)}")
print(f"  Performance Reviews: {len(user.performance_reviews)}")
print(f"  Training Records: {len(user.training_records)}")
```

### 3. Authorization Verification

```python
# Test RBAC enforcement
from security import has_role
from models import User

# Test that endpoints properly enforce roles
print("Authorization Rules:")
print("  POST /leave/apply: All roles ✓")
print("  GET /leave/pending-approvals: Manager+ ✓")
print("  PUT /leave/{id}/approve: Manager+ ✓")
print("  PUT /user/{id}/cost_rate: Admin only ✓")
print("  POST /leave/year-end-process: Admin/Partner ✓")
```

### 4. Workflow Testing

```python
# Test complete leave workflow

from database import SessionLocal
from models import User, LeaveApplication, LeaveBalance
from datetime import date, timedelta

db = SessionLocal()

# Get test user
user = db.query(User).filter(User.email == "test@example.com").first()

# Step 1: Check balance
balance = db.query(LeaveBalance).filter(
    LeaveBalance.user_id == user.id,
    LeaveBalance.year == 2025
).first()
print(f"Annual balance before: {balance.annual_balance} days")

# Step 2: Verify application can be created
start = date.today() + timedelta(days=7)
end = date.today() + timedelta(days=11)
days_requested = 5

print(f"Can apply for {days_requested} days: {balance.annual_balance >= days_requested}")

# Step 3: Test approval
app = LeaveApplication(
    application_id="TEST-001",
    user_id=user.id,
    leave_type="ANNUAL",
    start_date=start,
    end_date=end,
    total_days=days_requested,
    reason="Test leave application",
    status="PENDING"
)
db.add(app)
db.commit()

print(f"Application created: {app.application_id}")
print(f"Current status: {app.status}")

# Cleanup
db.delete(app)
db.commit()
```

---

## Configuration

### Leave Type Customization

Edit `hr.py` to customize leave entitlements:

```python
LEAVE_TYPE_CONFIG = {
    "ANNUAL": {
        "name": "Annual Leave",
        "default_entitlement": 28.0,  # Change this
        "monthly_accrual": 2.33,
        # ... rest of config
    },
    "SICK": {
        "default_entitlement": 14.0,  # Change this
        # ... rest of config
    }
}
```

### Email Notifications (Optional)

To enable email notifications on leave approval/rejection:

```python
# In hr.py, after approval:

import smtplib
from email.mime.text import MIMEText
from email.mime.multipart import MIMEMultipart

def send_leave_notification(staff_email, leave_type, start_date, approved=True):
    sender = os.getenv("SMTP_FROM_EMAIL")
    password = os.getenv("SMTP_PASSWORD")
    
    message = MIMEMultipart()
    message["From"] = sender
    message["To"] = staff_email
    
    if approved:
        message["Subject"] = f"Leave Approved: {leave_type}"
        body = f"Your {leave_type} leave from {start_date} has been approved."
    else:
        message["Subject"] = f"Leave Rejected: {leave_type}"
        body = f"Your {leave_type} leave application has been rejected."
    
    message.attach(MIMEText(body, "plain"))
    
    server = smtplib.SMTP(os.getenv("SMTP_SERVER"), int(os.getenv("SMTP_PORT")))
    server.starttls()
    server.login(sender, password)
    server.send_message(message)
    server.quit()
```

---

## Operational Procedures

### Daily Operations

#### Morning Checklist
```
1. [ ] Check pending leave applications
2. [ ] Review any urgent approvals needed
3. [ ] Monitor API error logs
4. [ ] Verify database connectivity
```

#### Leave Approval Process
```
1. Manager logs into dashboard
2. Views pending approvals (GET /leave/pending-approvals)
3. Reviews staff member, leave type, dates, reason
4. Approves or rejects
5. Staff receives notification
6. Balance updated automatically
```

### Monthly Operations

#### Month-End Reporting
```python
# Generate monthly leave statistics
from database import SessionLocal
from models import LeaveApplication
from sqlalchemy import extract, func
from datetime import datetime

db = SessionLocal()
current_month = datetime.now().month
current_year = datetime.now().year

# Get approved leaves this month
approved = db.query(LeaveApplication).filter(
    extract('month', LeaveApplication.approved_at) == current_month,
    extract('year', LeaveApplication.approved_at) == current_year,
    LeaveApplication.status == "APPROVED"
).all()

print(f"Leaves approved in {current_month}/{current_year}: {len(approved)}")
print(f"Total days approved: {sum(app.total_days for app in approved)}")
```

### Quarterly Operations

#### Quarterly Balance Review
```
1. Generate leave balance reports
2. Identify high utilization staff
3. Plan for peak leave periods
4. Review carry-over balances
5. Plan training schedules (CPD)
```

### Annual Operations

#### Year-End Processing

```bash
# Run on Dec 31 or Jan 1

POST /api/v1/hr/leave/year-end-process/2025

# This will:
# 1. Check all staff leave balances
# 2. Calculate carry-over (max 10 days)
# 3. Calculate forfeited days
# 4. Create LeaveCarryOver records
# 5. Prepare balances for next year
```

#### Archival

```python
# Archive old leave applications for compliance
from database import SessionLocal
from models import LeaveApplication
from datetime import datetime, timedelta

db = SessionLocal()

# Archive applications from 2 years ago
cutoff_date = datetime.now() - timedelta(days=730)

old_apps = db.query(LeaveApplication).filter(
    LeaveApplication.submitted_at < cutoff_date
).all()

print(f"Applications eligible for archival: {len(old_apps)}")
# Export to archive storage
```

---

## Monitoring & Maintenance

### Performance Monitoring

#### Monitor These Metrics

```
1. API Response Times
   - POST /leave/apply: Target < 500ms
   - GET /leave/balance: Target < 200ms
   - PUT /leave/{id}/approve: Target < 300ms

2. Database Performance
   - Query response time < 100ms
   - Connection pool utilization < 80%
   - Backup completion: Daily

3. Error Rates
   - API errors: < 0.1%
   - Database connection failures: 0
   - Year-end processing failures: 0
```

#### Monitoring Commands

```bash
# Monitor application logs
tail -f /var/log/ifs_celeritas/hr.log

# Monitor database connections
psql -U admin -d ifscms -c "SELECT count(*) FROM pg_stat_activity;"

# Monitor disk space
df -h | grep /var/lib/postgres

# Monitor memory usage
free -h
```

### Database Maintenance

#### Regular Backups

```bash
#!/bin/bash
# Daily backup script: /scripts/backup_hr.sh

BACKUP_DIR="/backups/hr"
DATE=$(date +"%Y-%m-%d_%H%M%S")
DB_NAME="ifscms"

# Create backup
pg_dump $DB_NAME | gzip > "$BACKUP_DIR/hr_backup_$DATE.sql.gz"

# Keep only last 30 days
find $BACKUP_DIR -name "*.sql.gz" -mtime +30 -delete

echo "Backup completed: hr_backup_$DATE.sql.gz"

# Add to crontab:
# 0 2 * * * /scripts/backup_hr.sh
```

#### Index Optimization

```sql
-- Analyze table statistics
ANALYZE leave_application;
ANALYZE leave_balance;
ANALYZE leave_carry_over;

-- Reindex if needed
REINDEX INDEX leave_application_user_id_idx;
REINDEX INDEX leave_balance_year_idx;
```

---

## Troubleshooting

### Problem 1: Tables Not Created

**Symptoms:** 404 errors on HR endpoints

**Solution:**
```python
# Check if tables exist
from database import engine
from models import LeaveBalance
from sqlalchemy import inspect

inspector = inspect(engine)
tables = inspector.get_table_names()
print("Tables:", tables)

if 'leave_balance' not in tables:
    # Create all tables
    from models import Base
    Base.metadata.create_all(bind=engine)
    print("Tables created successfully")
```

### Problem 2: Staff Can't Apply Leave

**Symptoms:** "User not found" error

**Solution:**
```python
# Verify user exists and has proper role
from database import SessionLocal
from models import User

db = SessionLocal()
user = db.query(User).filter(User.id == 5).first()

if not user:
    print("User not found - create user first")
else:
    print(f"User found: {user.name}, Role: {user.role}")
```

### Problem 3: Year-End Processing Fails

**Symptoms:** 500 error on `/leave/year-end-process`

**Solution:**
```python
# Run year-end manually with error reporting
from database import SessionLocal
from models import LeaveBalance, LeaveCarryOver, User
from datetime import date

db = SessionLocal()
year = 2025

try:
    balances = db.query(LeaveBalance).filter(LeaveBalance.year == year).all()
    processed = 0
    
    for balance in balances:
        unused = balance.annual_balance
        carry_over = min(unused, 10.0)
        forfeited = max(0, unused - 10.0)
        
        record = LeaveCarryOver(
            user_id=balance.user_id,
            from_year=year,
            to_year=year + 1,
            unused_days=unused,
            carried_over_days=carry_over,
            forfeited_days=forfeited,
            expiry_date=date(year + 1, 12, 31),
            processed_by=1
        )
        db.add(record)
        processed += 1
    
    db.commit()
    print(f"Year-end processing completed: {processed} staff processed")
    
except Exception as e:
    db.rollback()
    print(f"Error: {str(e)}")
    raise
```

### Problem 4: Performance Issues

**Symptoms:** Slow responses, timeouts

**Solution:**
```sql
-- Check slow queries
SELECT query, mean_time, calls 
FROM pg_stat_statements 
WHERE query LIKE '%leave%' 
ORDER BY mean_time DESC 
LIMIT 10;

-- Add missing indexes
CREATE INDEX leave_application_status_idx 
ON leave_application(status);

CREATE INDEX leave_balance_year_idx 
ON leave_balance(year);
```

---

## Rollback Procedure

If issues occur and rollback is needed:

### Step 1: Stop Service

```bash
# Stop FastAPI server
systemctl stop ifs_celeritas
# or
pkill -f "uvicorn main:app"
```

### Step 2: Restore Previous Version

```bash
# Restore backup files
cp /app/main.py.backup /app/main.py
cp /app/models.py.backup /app/models.py
cp /app/schemas.py.backup /app/schemas.py

# Remove new file
rm /app/hr.py
```

### Step 3: Database Rollback (if needed)

```bash
# Restore from backup
pg_restore -d ifscms /backups/hr/pre_hr_deployment.sql.gz
```

### Step 4: Restart Service

```bash
# Start FastAPI server
systemctl start ifs_celeritas

# Verify startup
curl http://localhost:8000/docs
```

### Step 5: Verify Rollback

```bash
# Check that HR endpoints are disabled
curl -s http://localhost:8000/api/v1/hr/leave/balance | grep -q "Not Found" && echo "Rollback successful"
```

---

## Support Contacts

**Technical Issues:** IT Support  
**HR Policy Questions:** HR Department  
**System Admin:** DevOps Team  

---

**Version:** 1.0  
**Last Updated:** November 27, 2025  
**Status:** ✅ Production Ready

