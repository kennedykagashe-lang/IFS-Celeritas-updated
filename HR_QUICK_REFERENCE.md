# HR Module - Quick Reference

**IFS Celeritas Human Resources Management**  
**Version:** 1.0  
**Quick Lookup Guide**

---

## What's Included

✅ **18 API Endpoints** for leave management, performance reviews, and training tracking  
✅ **7 Leave Types** - Annual, Sick, Study, Maternity, Paternity, Compassionate, Unpaid  
✅ **Automatic Leave Deduction** - Balance updated immediately upon approval  
✅ **Leave Carry-Over** - Max 10 days annual leave to next year  
✅ **Year-End Processing** - Automated carry-over handling  
✅ **Performance Reviews** - Historical appraisal records per staff  
✅ **Training Tracking** - CPD hours logging per staff member  
✅ **Cost Rate Management** - Internal hourly rates for margin calculations  

---

## Quick Start

### For Staff: Apply for Leave

```bash
POST /api/v1/hr/leave/apply

{
  "leave_type": "ANNUAL",
  "start_date": "2025-12-15",
  "end_date": "2025-12-19",
  "reason": "Christmas vacation with family",
  "handover_notes": "Will brief John on pending audit review",
  "emergency_contact": "555-0123"
}

Response:
{
  "application_id": "LV-2025-ABC12345",
  "status": "PENDING",
  "total_days": 5
}
```

### For Manager: Approve Leave

```bash
PUT /api/v1/hr/leave/{application_id}/approve

Response:
{
  "message": "Leave approved and deducted from balance",
  "application_id": "LV-2025-ABC12345",
  "staff_name": "John Smith",
  "total_days": 5,
  "approved_at": "2025-11-27T10:30:00"
}
```

### For Staff: Check Leave Balance

```bash
GET /api/v1/hr/leave/balance

Response:
{
  "year": 2025,
  "balances": {
    "annual": {
      "entitlement": 28,
      "balance": 15.5,
      "pending": 5,
      "available": 10.5
    },
    "sick": {
      "entitlement": 14,
      "balance": 12
    }
  }
}
```

---

## 18 API Endpoints at a Glance

### Leave Management (11 Endpoints)

| Endpoint | Method | Purpose | Who |
|----------|--------|---------|-----|
| `/leave/apply` | POST | Apply for leave | All |
| `/leave/my-applications` | GET | View my applications | All |
| `/leave/balance` | GET | View my balance | All |
| `/leave/pending-approvals` | GET | View pending for approval | Mgr+ |
| `/leave/{id}/approve` | PUT | Approve leave | Mgr+ |
| `/leave/{id}/reject` | PUT | Reject leave | Mgr+ |
| `/leave/{id}/cancel` | DELETE | Cancel my application | All |
| `/leave/year-end-process/{year}` | POST | Process carry-over | Admin |
| `/leave/types` | GET | List leave types | All |
| `/leave/staff/{id}/balance` | GET | Staff balance (view) | Mgr+ |
| `/leave/accrued-calculation` | GET | Calculate accrued leave | All |

### Performance Management (2 Endpoints)

| Endpoint | Method | Purpose | Who |
|----------|--------|---------|-----|
| `/performance_reviews` | POST | Submit appraisal | Mgr+ |
| `/user/{id}/reviews` | GET | View history | Mgr+ |

### Training & CPD (2 Endpoints)

| Endpoint | Method | Purpose | Who |
|----------|--------|---------|-----|
| `/training` | POST | Log training hours | Mgr+ |
| (GET endpoint planned) | | View training history | Mgr+ |

### Compensation (1 Endpoint)

| Endpoint | Method | Purpose | Who |
|----------|--------|---------|-----|
| `/user/{id}/cost_rate` | PUT | Update cost rate | Admin |

---

## Leave Type Details

### Annual Leave
- **Entitlement:** 28 days/year
- **Accrual:** 2.33 days/month
- **Requires Approval:** Yes
- **Can Carry-Over:** Yes (max 10 days)
- **Requires Documents:** No
- **Advance Notice:** 14 days

### Sick Leave
- **Entitlement:** 14 days/year
- **Requires Approval:** Yes
- **Can Carry-Over:** No
- **Requires Documents:** Yes (after 3 days)
- **Advance Notice:** Not required

### Study Leave
- **Entitlement:** 5 days/year
- **Requires Approval:** Yes
- **Can Carry-Over:** No
- **Requires Documents:** Yes
- **Advance Notice:** 30 days

### Maternity Leave
- **Entitlement:** 84 days (12 weeks)
- **Requires Approval:** Yes
- **Can Carry-Over:** No
- **Requires Documents:** Yes
- **Advance Notice:** 30 days

### Paternity Leave
- **Entitlement:** 3 days
- **Requires Approval:** Yes
- **Can Carry-Over:** No
- **Requires Documents:** Yes
- **Advance Notice:** 7 days

### Compassionate Leave
- **Entitlement:** 3 days
- **Requires Approval:** Yes
- **Can Carry-Over:** No
- **Requires Documents:** No
- **Reason:** Family emergencies, bereavement

### Leave Without Pay
- **Entitlement:** Unlimited
- **Requires Approval:** Yes
- **Can Carry-Over:** No
- **Requires Documents:** No
- **Advance Notice:** 14 days

---

## Authorization Matrix

```
┌────────────────────┬────────┬─────────┬────────────┬──────────┐
│ Endpoint           │ Admin  │ Partner │ Manager    │ Staff    │
├────────────────────┼────────┼─────────┼────────────┼──────────┤
│ /leave/apply       │   ✓    │    ✓    │     ✓      │    ✓     │
│ /leave/balance     │   ✓    │    ✓    │     ✓      │    ✓*    │
│ /leave/pending     │   ✓    │    ✓    │     ✓      │    ✗     │
│ /leave/{id}/approve│   ✓    │    ✓    │     ✓      │    ✗     │
│ /leave/year-end    │   ✓    │    ✓    │     ✗      │    ✗     │
│ /performance_reviews│   ✓    │    ✓    │     ✓      │    ✗     │
│ /user/{id}/reviews │   ✓    │    ✓    │     ✓      │    ✗     │
│ /training          │   ✓    │    ✓    │     ✓      │    ✗     │
│ /cost_rate         │   ✓    │    ✓    │     ✗      │    ✗     │
└────────────────────┴────────┴─────────┴────────────┴──────────┘

* Staff can see own balance only
```

---

## Common Workflows

### Workflow 1: Apply for Annual Leave

```
1. Staff checks balance
   GET /leave/balance
   
2. Staff applies for leave
   POST /leave/apply
   
3. Application appears as PENDING
   
4. Manager gets notification
   GET /leave/pending-approvals
   
5. Manager approves
   PUT /leave/{id}/approve
   
6. Leave deducted from balance automatically
   Staff balance updated
```

### Workflow 2: Reject Leave

```
1. Manager views pending applications
   GET /leave/pending-approvals
   
2. Manager rejects with reason
   PUT /leave/{id}/reject?rejection_reason=Business_critical_period
   
3. Staff can see rejection
   GET /leave/my-applications
   
4. Staff balance unaffected (no deduction)
   Can apply again later
```

### Workflow 3: Year-End Processing

```
1. On Dec 31 or Jan 1, admin runs:
   POST /leave/year-end-process/2025
   
2. System checks all staff leave balances
   
3. For each staff member:
   - Calculates unused days
   - Carries over max 10 days
   - Forfeits excess days
   
4. Records created for audit trail
   
5. New year balance includes carried-over days
```

### Workflow 4: Calculate Accrued Leave

```
1. Use endpoint to calculate accrued
   GET /leave/accrued-calculation?employment_start_date=2024-03-15
   
2. System calculates months worked × 2.33 days/month
   
3. Returns accrued balance as of today
   
4. Result capped at annual entitlement per year completed
```

---

## Error Reference

### Common Error Codes

```
400 - Bad Request
  - Dates invalid (start > end)
  - Past date application
  - Insufficient balance
  - Invalid leave type
  
401 - Unauthorized
  - Missing or invalid token
  - Token expired
  
403 - Forbidden
  - User role not authorized
  - Cannot review own performance
  
404 - Not Found
  - Application ID not found
  - User not found
```

### Example Error Response

```json
{
  "status_code": 400,
  "detail": "Insufficient annual leave. Available: 5 days, Requested: 7 days"
}
```

---

## Database Tables Summary

| Table | Purpose | Key Fields | Updates |
|-------|---------|-----------|---------|
| `leave_balance` | Track leave balance | user_id, year, annual_balance | On approval, year-end |
| `leave_application` | Track applications | application_id, status, total_days | On action |
| `leave_carry_over` | Year-end carry-over | from_year, to_year, carried_days | Once per year |
| `performance_review` | Appraisals | user_id, review_year, rating | Manually by manager |
| `training_record` | CPD hours | user_id, course_name, hours | Manually by manager |

---

## API Response Examples

### Leave Balance Response

```json
{
  "year": 2025,
  "balances": {
    "annual": {
      "entitlement": 28,
      "balance": 15.5,
      "pending": 5,
      "available": 10.5,
      "carried_over": 8
    },
    "sick": {
      "entitlement": 14,
      "balance": 12,
      "pending": 0,
      "available": 12
    },
    "study": {
      "entitlement": 5,
      "balance": 5
    }
  },
  "summary": {
    "total_annual_used": 12.5,
    "total_sick_used": 2
  }
}
```

### Leave Application Response

```json
{
  "message": "Leave application submitted successfully",
  "application_id": "LV-2025-ABC12345",
  "leave_type": "Annual Leave",
  "start_date": "2025-12-15",
  "end_date": "2025-12-19",
  "total_days": 5,
  "status": "PENDING",
  "requires_approval": true
}
```

### Pending Approvals Response

```json
{
  "pending_applications": [
    {
      "application_id": "LV-2025-ABC12345",
      "staff_name": "Jane Doe",
      "staff_email": "jane.doe@ifsceleritas.com",
      "leave_type": "ANNUAL",
      "leave_type_name": "Annual Leave",
      "start_date": "2025-12-15",
      "end_date": "2025-12-19",
      "total_days": 5,
      "reason": "Year-end vacation",
      "submitted_at": "2025-11-27T09:30:00",
      "days_pending": 3
    }
  ],
  "total": 1
}
```

---

## Testing Checklist

- [ ] Apply for leave with various types
- [ ] Check balance before and after approval
- [ ] Verify weekend exclusion in day calculation
- [ ] Test manager approval workflow
- [ ] Test rejection workflow
- [ ] Test insufficient balance error
- [ ] Test year-end carry-over calculation
- [ ] Verify role-based access control
- [ ] Test accrual calculation with different start dates
- [ ] Verify performance review submission
- [ ] Verify training hour logging
- [ ] Test cost rate update (admin only)

---

## Configuration Tips

### For Managers
1. Check pending approvals daily
2. Approve within 2-3 business days
3. Provide feedback on rejections
4. Monitor team leave utilization

### For HR Admins
1. Run year-end process on schedule
2. Archive completed applications yearly
3. Monitor carry-over balances
4. Maintain leave policy documentation
5. Track high leave utilization trends

### For IT/DevOps
1. Ensure database has proper backups
2. Monitor API response times
3. Set up error alerting
4. Test year-end process in staging first
5. Schedule maintenance windows

---

## Support Resources

**Need Help?**
- Check full guide: `HR_MODULE_GUIDE.md`
- API Docs: `/docs` (Swagger UI)
- Database Schema: `models.py`
- Contact: HR Team / IT Support

**Quick Links:**
- [Full HR Guide](#) - Complete documentation
- [Database Schema](#) - Table definitions
- [API Standards](#) - Endpoint patterns
- [Security Guide](#) - RBAC implementation

---

**Version:** 1.0  
**Last Updated:** November 27, 2025  
**Status:** ✅ Production Ready

