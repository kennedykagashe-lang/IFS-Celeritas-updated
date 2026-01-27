# Module #54: Tax Work Steps Sign-Off - Quick Start Guide
**Get up and running in 15 minutes**

---

## 1. Verify Integration (2 minutes)

### Check main.py
```bash
# Verify import exists (line ~66)
grep "tax_work_steps_signoff_router" main.py

# Verify router registered (line ~155)
grep "tax-work-signoff" main.py
```

### Check models.py
```bash
# Verify database models exist
grep "class TaxWorkStep" models.py
grep "class TaxSignOff" models.py
grep "class TaxReminder" models.py
grep "class TaxAuditTrail" models.py

# Verify Engagement relationships
grep -A 5 "tax_work_steps = relationship" models.py
```

### Expected Output
- ✅ 4 database models present
- ✅ 4 Engagement relationships configured
- ✅ Router imported and registered
- ✅ API prefix: /api/v1/tax-work-signoff

---

## 2. Start the API (2 minutes)

```powershell
# From workspace directory
cd "c:\Users\DELL\Downloads\IFS Celeritas py"

# Start FastAPI server
uvicorn main:app --host 0.0.0.0 --port 8000 --reload
```

**Expected Output:**
```
INFO:     Uvicorn running on http://0.0.0.0:8000
INFO:     Application startup complete
```

---

## 3. Access Swagger UI (1 minute)

**Open Browser:**
```
http://localhost:8000/docs
```

**Find Tax Endpoints:**
1. Scroll to section: **"54. Tax Work Steps Sign-Off & Approval"**
2. See 11 available endpoints
3. All endpoints visible and ready to test

---

## 4. Create Test Engagement (3 minutes)

### Step 1: Get Auth Token
**In Swagger UI, go to:** `POST /api/v1/auth/token`

**Request:**
```json
{
  "email": "admin@ifsceleritas.com",
  "password": "your_admin_password"
}
```

**Response:**
```json
{
  "access_token": "eyJhbGc...",
  "token_type": "bearer",
  "expires_in": 1800
}
```

**Copy the access_token**

---

### Step 2: Create Client
**In Swagger UI, go to:** `POST /api/v1/clients`

**Request:**
```json
{
  "client_name": "Test Tax Client",
  "industry": "Manufacturing",
  "headquarters_location": "New York, NY",
  "contact_email": "contact@taxclient.com",
  "contact_phone": "+1-555-0101",
  "client_category": "Strategic"
}
```

**Response (note client_id):**
```json
{
  "id": 42,
  "client_name": "Test Tax Client",
  ...
}
```

---

### Step 3: Create Engagement
**In Swagger UI, go to:** `POST /api/v1/audit/engagements`

**Request:**
```json
{
  "client_id": 42,
  "service_type": "Audit",
  "start_date": "2025-11-27T00:00:00Z",
  "end_date": "2025-12-31T23:59:59Z"
}
```

**Response (note engagement_id):**
```json
{
  "id": 1,
  "unique_engagement_code": "A2025-xxxxx",
  ...
}
```

---

## 5. Initialize Tax Work Steps (3 minutes)

**In Swagger UI, go to:** `POST /api/v1/tax-work-signoff/initialize/{engagement_id}`

**Path Parameter:**
```
engagement_id = 1
```

**Request Body:**
```json
{
  "service_type": "TRANSFER_PRICING",
  "selected_steps": ["TPD01", "TPD02", "TPD03", "TPD04", "TPD05", "TPD06"],
  "start_date": "2025-11-27T00:00:00Z"
}
```

**Response:**
```json
{
  "engagement_id": "1",
  "service_type": "TRANSFER_PRICING",
  "selected_steps": 6,
  "created_steps": ["TPD01", "TPD02", "TPD03", "TPD04", "TPD05", "TPD06"],
  "message": "Created 6 work steps for TRANSFER_PRICING"
}
```

✅ **Success!** Tax work steps created.

---

## 6. List Created Steps (2 minutes)

**In Swagger UI, go to:** `GET /api/v1/tax-work-signoff/steps/{engagement_id}`

**Path Parameter:**
```
engagement_id = 1
```

**Query Parameters (Optional):**
```
service_type = TRANSFER_PRICING
phase = (leave empty to see all)
status = (leave empty to see all)
```

**Response:**
```json
[
  {
    "id": 1,
    "code": "TPD01",
    "name": "Transfer Pricing Analysis Plan",
    "phase": "PLANNING",
    "status": "NOT_STARTED",
    "estimated_hours": 8.0,
    "service_type": "TRANSFER_PRICING"
  },
  {
    "id": 2,
    "code": "TPD02",
    "name": "Economic Analysis & Comparables Research",
    "phase": "RESEARCH",
    "status": "NOT_STARTED",
    "estimated_hours": 14.0,
    "service_type": "TRANSFER_PRICING"
  },
  ...
]
```

✅ **Success!** Steps displayed.

---

## 7. Test 3-Level Approval Workflow (Optional, 5 minutes)

### Phase 1: Preparer Submits Work
**In Swagger UI, go to:** `POST /api/v1/tax-work-signoff/submit`

**Request:**
```json
{
  "step_id": 1,
  "preparer_notes": "Transfer pricing analysis completed. Three comparable companies identified.",
  "evidence_files": "tp_model.xlsx, comparables.pdf",
  "hours_spent": 9.5,
  "key_findings": "Arm's length pricing range: 8.5% - 9.2%",
  "risks_identified": "Comparable #2 has different business model",
  "professional_opinion": "Position is defensible and compliant with OECD guidelines"
}
```

**Response:**
```json
{
  "signoff_id": 1,
  "status": "PENDING_MANAGER_REVIEW",
  "message": "Work submitted for manager review. Reminder created.",
  "reminder_type": "MANAGER_REVIEW_AWAITING"
}
```

---

### Phase 2: Manager Reviews Work
**In Swagger UI, go to:** `POST /api/v1/tax-work-signoff/review`

**Request:**
```json
{
  "signoff_id": 1,
  "manager_notes": "Analysis is thorough and well-documented. Comparable analysis is strong.",
  "quality_assessment": "EXCELLENT",
  "manager_status": "APPROVED",
  "requires_partner_review": true,
  "manager_recommendation": "Recommend partner approval. Position is well-supported."
}
```

**Response:**
```json
{
  "signoff_id": 1,
  "status": "PENDING_PARTNER_APPROVAL",
  "message": "Manager review completed. Forwarding to partner for approval."
}
```

---

### Phase 3: Partner Approves
**In Swagger UI, go to:** `POST /api/v1/tax-work-signoff/partner-approve`

**Request:**
```json
{
  "signoff_id": 1,
  "partner_notes": "Transfer pricing position approved. Strong documentation.",
  "partner_status": "SIGNED_OFF",
  "recommendations": "Include in tax position memo."
}
```

**Response:**
```json
{
  "signoff_id": 1,
  "status": "SIGNED_OFF",
  "message": "Partner approval completed. Status: SIGNED_OFF"
}
```

✅ **Workflow Complete!** Work step signed off.

---

## 8. View Dashboards (2 minutes)

### Completion Matrix
**In Swagger UI, go to:** `GET /api/v1/tax-work-signoff/matrix/{engagement_id}`

**Response:**
```json
{
  "engagement_id": "1",
  "total_steps": 6,
  "completed_steps": 1,
  "completion_percentage": 16.67,
  "pending_items": 5,
  "overdue_items": 0,
  "service_type": "TRANSFER_PRICING"
}
```

### Executive Dashboard
**In Swagger UI, go to:** `GET /api/v1/tax-work-signoff/dashboard/{engagement_id}`

**Response:**
```json
{
  "engagement_id": "1",
  "total_steps": 6,
  "status_breakdown": {
    "SIGNED_OFF": 1,
    "IN_PROGRESS": 0,
    "PENDING_MANAGER_REVIEW": 5
  },
  "completion_percentage": 16.67
}
```

---

## Common Scenarios

### Scenario 1: Minimal Tax Audit
**Service:** TAX_AUDIT_SUPPORT  
**Steps Selected:** TAU01, TAU02, TAU05, TAU08  
**Duration:** 1-2 weeks  
**Complexity:** Low  

**Initialize Request:**
```json
{
  "service_type": "TAX_AUDIT_SUPPORT",
  "selected_steps": ["TAU01", "TAU02", "TAU05", "TAU08"]
}
```

---

### Scenario 2: Transfer Pricing Documentation
**Service:** TRANSFER_PRICING  
**Steps Selected:** ALL (TPD01-TPD08)  
**Duration:** 2-4 months  
**Complexity:** High  

**Initialize Request:**
```json
{
  "service_type": "TRANSFER_PRICING",
  "selected_steps": ["TPD01", "TPD02", "TPD03", "TPD04", "TPD05", "TPD06", "TPD07", "TPD08"]
}
```

---

### Scenario 3: Tax Defense Case
**Service:** TAX_DEFENSE_SERVICES  
**Steps Selected:** TDF01-TDF08 (ALL)  
**Duration:** 6-12 months  
**Complexity:** Very High  

**Initialize Request:**
```json
{
  "service_type": "TAX_DEFENSE_SERVICES",
  "selected_steps": ["TDF01", "TDF02", "TDF03", "TDF04", "TDF05", "TDF06", "TDF07", "TDF08"]
}
```

---

### Scenario 4: Income Tax Return Preparation
**Service:** INCOME_TAX_COMPUTATION  
**Steps Selected:** ITC01, ITC02, ITC03, ITC04, ITC06, ITC08  
**Duration:** 3-6 weeks  
**Complexity:** Medium  

**Initialize Request:**
```json
{
  "service_type": "INCOME_TAX_COMPUTATION",
  "selected_steps": ["ITC01", "ITC02", "ITC03", "ITC04", "ITC06", "ITC08"]
}
```

---

## Troubleshooting

### Issue: "Router not registered"
**Solution:**
```bash
# Check main.py line ~155 for router registration
# Should contain: app.include_router(tax_work_steps_signoff_router, ...)
```

### Issue: "Database models not found"
**Solution:**
```bash
# Restart FastAPI (models created on startup)
# Check models.py for 4 TaxWorkStep, TaxSignOff, TaxReminder, TaxAuditTrail classes
```

### Issue: "Engagement has no tax relationships"
**Solution:**
```bash
# Verify Engagement model has relationships:
# tax_work_steps, tax_signoffs, tax_reminders, tax_audit_trail
```

### Issue: "Authorization denied"
**Solution:**
```
Ensure:
1. Access token is valid (not expired)
2. User has correct role (Partner for init, all roles for view)
3. Token included in Authorization header: Bearer {token}
```

---

## Service Categories Cheat Sheet

| Service | Code | Steps | Hours | Duration |
|---------|------|-------|-------|----------|
| Tax Audit | TAX_AUDIT_SUPPORT | 8 | 66 | 4-8 weeks |
| Tax Defense | TAX_DEFENSE_SERVICES | 8 | 78 | 6-12 months |
| Transfer Pricing | TRANSFER_PRICING | 8 | 76 | 2-4 months |
| Income Tax | INCOME_TAX_COMPUTATION | 8 | 60 | 3-6 weeks |
| Deferred Tax | DEFERRED_TAX_COMPUTATION | 8 | 56 | 2-4 weeks |
| Tax Planning | TAX_PLANNING_STRATEGY | 8 | 72 | 6-12 weeks |

**Total:** 6 services, 48 pre-configured steps, ~408 hours

---

## Next Steps

1. ✅ **Verify Integration** - Check main.py and models.py
2. ✅ **Start API** - Run uvicorn server
3. ✅ **Access Swagger** - Open http://localhost:8000/docs
4. ✅ **Create Test Data** - Client → Engagement → Tax Steps
5. ✅ **Test Workflow** - Submit → Review → Approve
6. ✅ **View Dashboards** - Completion matrix and executive dashboard
7. **Read Full Guide** - See TAX_WORK_SIGNOFF_GUIDE.md for details
8. **View Delivery Summary** - See TAX_WORK_SIGNOFF_DELIVERY_SUMMARY.md

**Status:** ✅ Module #54 ready for testing

---

**Questions?** Check TAX_WORK_SIGNOFF_GUIDE.md for complete documentation.
