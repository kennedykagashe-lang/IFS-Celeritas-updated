# Engagement Letter Referencing System - Complete Guide

**System:** IFS Celeritas Management System  
**Module:** Engagement Letter Referencing & Tracking (Module #48)  
**Status:** ✅ Production Ready  
**Date:** November 27, 2025  

---

## 🎯 What This System Does

The **Engagement Letter Referencing System** automatically creates and manages unique reference numbers for all engagement letters in the firm. It ensures:

✅ **Automatic Sequential Numbering** - No manual codes or duplication  
✅ **Standardized Format** - Consistent reference format: `IFS/TPL/EL/AUD/2026001/01/26`  
✅ **Department Tracking** - Separate sequences for Audit, Tax, Accounting, Advisory  
✅ **Staff Access** - All authorized staff can view engagement reference listing  
✅ **Complete Audit Trail** - Full tracking of who created/signed each reference  
✅ **Export Ready** - Generate reports and Excel exports anytime  

---

## 📋 Reference Number Format

Every engagement letter gets a unique reference in this format:

```
IFS / TPL / EL / AUD / 2026001 / 01 / 26
```

| Part | Example | Meaning |
|------|---------|---------|
| **1** | IFS | Company identifier (fixed) |
| **2** | TPL | Client initials from name (auto-extracted) |
| **3** | EL | Engagement Letter (fixed) |
| **4** | AUD | Department: AUD (Audit), TAX, ACC, or ADV |
| **5** | 2026001 | Year + Sequential code (auto-generated) |
| **6** | 01 | Folio number (01-99, resets annually) |
| **7** | 26 | Period year (last 2 digits) |

---

## 🚀 How It Works

### 1. **Create Engagement**
Manager/Partner creates engagement in the system

### 2. **Generate Reference** 
System automatically:
- Extracts client initials (e.g., "Tech Pro Limited" → "TPL")
- Gets next sequential code (0001, 0002, etc.)
- Assigns folio number (01, 02, etc.)
- Creates complete reference: `IFS/TPL/EL/AUD/2026001/01/26`

### 3. **Print on Letter**
Reference appears on engagement letter header

### 4. **Track & Access**
- All staff can view reference listing
- Shows: Date, Client, Code, Reference, Manager, Partner, Preparer
- Track signature status
- Export to Excel for reports

---

## 📍 Where to Access

### For Managers/Partners
```
Create Reference:
POST http://localhost:8000/api/v1/engagement-referencing/create-reference

View Department References:
GET http://localhost:8000/api/v1/engagement-referencing/department/AUD/references

Export Listing:
POST http://localhost:8000/api/v1/engagement-referencing/export/department-listing
```

### For All Staff
```
View Reference Listing (accessible view):
GET http://localhost:8000/api/v1/engagement-referencing/listing

View by Reference Number:
GET http://localhost:8000/api/v1/engagement-referencing/reference/IFS/TPL/EL/AUD/2026001/01/26
```

---

## 📊 What the Listing Shows

All staff see an organized listing:

```
┌─────────────────────────────────────────────────────────────────────┐
│ ENGAGEMENT REFERENCE LISTING - AUDIT DEPARTMENT 2025                 │
├────────────┬──────────────────┬────────┬────────────────────────────┤
│ Date       │ Client           │ Code   │ Reference #                │
├────────────┼──────────────────┼────────┼────────────────────────────┤
│ 2025-11-27 │ Tech Pro Ltd     │ 000001 │ IFS/TPL/EL/AUD/2026001/01  │
│ 2025-11-26 │ ABC Corporation  │ 000002 │ IFS/ABC/EL/AUD/2026002/02  │
│ 2025-11-25 │ XYZ Services     │ 000003 │ IFS/XYZ/EL/AUD/2026003/03  │
├────────────┼──────────────────┼────────┼────────────────────────────┤
│ Manager    │ Partner          │ Prepared By    │ Status              │
├────────────┼──────────────────┼────────────────┼─────────────────────┤
│ J. Smith   │ J. Doe           │ B. Wilson      │ Signed ✓            │
│ J. Smith   │ J. Doe           │ A. Brown       │ Pending Signature   │
│ M. Jones   │ P. Lee           │ C. Green       │ Signed ✓            │
└────────────┴──────────────────┴────────────────┴─────────────────────┘
```

---

## 🔑 Key Features

### 1. Automatic Code Generation
- Sequential numbers per department per year
- Example: AUD department gets 2026001, 2026002, 2026003...
- Prevents manual entry errors and duplication

### 2. Annual Folio Reset
- Folio numbers (01-99) reset each year
- Fresh numbering for new fiscal period
- Maximum 99 references per department per year

### 3. Multi-Department Support
| Department | Code | Use |
|------------|------|-----|
| AUD | AUD | Audit Services |
| TAX | TAX | Tax Compliance & Planning |
| ACC | ACC | Accounting & Bookkeeping |
| ADV | ADV | Advisory & Consulting |

### 4. Personnel Tracking
Each reference captures:
- **Manager** - Engagement manager
- **Partner** - Responsible partner
- **Prepared By** - Creating staff member

### 5. Signature Workflow
- Created as unsigned
- Can be marked signed once letter finalized
- Notes field for tracking changes
- Date/time audit trail

### 6. Department-Wise Access Control
- Managers see only their department references
- Partners see assigned department references
- Admin sees all
- Associates see only their own created references

---

## 📡 API Endpoints (9 Total)

### 1. Create Reference
```bash
POST /api/v1/engagement-referencing/create-reference

Required: Admin, Partner, Manager

Input:
{
  "engagement_id": "A2025-ABC1",
  "client_id": 42,
  "department": "AUD",
  "manager_id": 5,
  "partner_id": 3,
  "prepared_by_id": 2,
  "engagement_start_date": "2025-11-27T00:00:00",
  "engagement_end_date": "2026-03-31T00:00:00",
  "accounting_period": 2025,
  "notes": "Annual statutory audit"
}

Output: Complete reference with all details
```

### 2. View Reference by Number
```bash
GET /api/v1/engagement-referencing/reference/{reference_number}
```

### 3. View by Engagement ID
```bash
GET /api/v1/engagement-referencing/engagement/{engagement_id}/reference
```

### 4. Get Department References
```bash
GET /api/v1/engagement-referencing/department/{AUD}/references?year=2025&is_signed=false
```

### 5. Get Staff Listing
```bash
GET /api/v1/engagement-referencing/listing?department=AUD&year=2025
```

### 6. Update Reference
```bash
PUT /api/v1/engagement-referencing/reference/{id}

Input:
{
  "is_signed": true,
  "notes": "Signed by Partner J. Doe"
}
```

### 7. Get Statistics
```bash
GET /api/v1/engagement-referencing/statistics
```

### 8. Check Folio Usage
```bash
GET /api/v1/engagement-referencing/folio-usage/AUD/2025
```

### 9. Export for Reports
```bash
POST /api/v1/engagement-referencing/export/department-listing

Input:
{
  "department": "AUD",
  "year": 2025
}

Output: CSV data for Excel
```

---

## 👥 Who Has Access

| Role | Create | View Dept | Update | Export |
|------|--------|-----------|--------|--------|
| **Admin** | ✅ All | ✅ All | ✅ All | ✅ All |
| **Partner** | ✅ Assigned | ✅ Own Dept | ✅ Own | ✅ Own Dept |
| **Manager** | ✅ Assigned | ✅ Own Dept | ✅ Own | ✅ Own Dept |
| **Senior Associate** | ❌ | ❌ | ❌ | ❌ |
| **Associate** | ❌ | Own Only | ❌ | ❌ |
| **Support** | ❌ | ❌ | ❌ | ❌ |

---

## 💾 Database Tables

### engagement_references
Stores each engagement letter reference with:
- Reference number
- Engagement & client details
- Department & code information
- Manager, partner, preparer IDs
- Creation & signature tracking
- Notes and status

### engagement_reference_counts
Tracks sequential code counters:
- Per year, per department
- Last used code number
- Auto-incremented on each new reference

---

## 🎓 Real-World Example

### Scenario: Create Audit Reference

**Input Data:**
```
Client: Anderson Smith Legal (ASL)
Service: Annual Statutory Audit
Department: Audit (AUD)
Manager: John Smith
Partner: Jane Doe
Preparer: Bob Wilson
Period: 2026
```

**System Generates:**
```
Client Initials: ASL (extracted from name)
Next Code: 2026001 (first audit engagement for 2026)
Next Folio: 01 (first folio for AUD in 2026)

Complete Reference:
IFS/ASL/EL/AUD/2026001/01/26
```

**On Engagement Letter:**
```
─────────────────────────────────────────
ANDERSON SMITH LEGAL - ENGAGEMENT LETTER

Reference: IFS/ASL/EL/AUD/2026001/01/26
Date: 27 November 2025
Scope: Annual Statutory Audit
Year End: 30 November 2026

Manager: John Smith
Partner: Jane Doe
Prepared By: Bob Wilson
─────────────────────────────────────────
```

**In Staff Listing:**
```
Date       | Client              | Code   | Reference              | Manager | Partner | Preparer
2025-11-27 | Anderson Smith Legal| 000001 | IFS/ASL/EL/AUD/201601 | J Smith | J. Doe  | B. Wilson
```

---

## ✅ Installation & Deployment

### 1. Module Already Integrated
The module is ready to use:
- ✅ `engagement_referencing.py` created
- ✅ Database models added to `models.py`
- ✅ Router registered in `main.py` (Module #48)
- ✅ Tables auto-created on app startup

### 2. Start the System
```bash
uvicorn main:app --reload
```

### 3. Access Swagger Documentation
```
http://localhost:8000/docs
```
Navigate to "48. Engagement Letter Referencing & Tracking" section

### 4. Test Creation
```bash
curl -X POST "http://localhost:8000/api/v1/engagement-referencing/create-reference" \
  -H "Authorization: Bearer <JWT_TOKEN>" \
  -H "Content-Type: application/json" \
  -d '{
    "engagement_id": "A2025-ABC1",
    "client_id": 1,
    "department": "AUD",
    "manager_id": 1,
    "partner_id": 2,
    "prepared_by_id": 3,
    "engagement_start_date": "2025-11-27T00:00:00",
    "engagement_end_date": "2026-03-31T00:00:00",
    "accounting_period": 2025
  }'
```

---

## 📚 Documentation Files

1. **This File** - Overview and guide
2. **ENGAGEMENT_REFERENCING_QUICK_START.md** - Quick reference
3. **ENGAGEMENT_REFERENCING_DOCUMENTATION.md** - Complete technical reference
4. **ENGAGEMENT_REFERENCING_IMPLEMENTATION_SUMMARY.md** - Implementation details

---

## 🔍 Common Questions

### Q: How are client initials extracted?
**A:** First letter of each word in client name (max 3 chars)
- "Tech Pro Limited" → "TPL"
- "Anderson Smith Legal" → "ASL"
- "ABC Corporation" → "ABC"

### Q: Can I manually edit the reference number?
**A:** No. Reference numbers are auto-generated and cannot be manually modified.

### Q: What happens when folio numbers reach 99?
**A:** System raises an error. Cannot exceed 99 per department per year.

### Q: Do folio numbers reset?
**A:** Yes, annually. January 1st each year starts fresh at 01.

### Q: Can I create multiple references for one engagement?
**A:** No. System prevents duplicate references. One engagement = one reference.

### Q: How are permissions handled?
**A:** Role-based access control. Managers see their department only. Admins see all.

### Q: Can staff export references?
**A:** Yes, managers/partners can export department references as CSV for Excel.

### Q: How is signature tracked?
**A:** Boolean flag (is_signed). Mark true once letter is signed.

---

## 🎯 Business Benefits

1. **Standardization** - Consistent format across entire firm
2. **Compliance** - Meets engagement documentation requirements
3. **Audit Trail** - Complete history for regulatory reviews
4. **Efficiency** - No manual numbering, eliminates errors
5. **Accessibility** - All staff can view references anytime
6. **Reporting** - Easy export for year-end audit files
7. **Department Tracking** - Visibility into departmental workload
8. **Accountability** - Track who created and signed each reference

---

## 🔧 Technical Details

- **Framework:** FastAPI with Python
- **Database:** SQLAlchemy ORM
- **Authentication:** JWT tokens
- **Authorization:** Role-based access control (RBAC)
- **Validation:** Pydantic schemas
- **Tables:** 2 new database tables
- **Endpoints:** 9 REST API endpoints
- **Lines of Code:** ~1,400
- **Status:** Production ready

---

## 📞 Getting Help

**For API Documentation:**
- See ENGAGEMENT_REFERENCING_DOCUMENTATION.md

**For Quick Reference:**
- See ENGAGEMENT_REFERENCING_QUICK_START.md

**For Integration Details:**
- See ENGAGEMENT_REFERENCING_IMPLEMENTATION_SUMMARY.md

**For Swagger UI:**
- Navigate to http://localhost:8000/docs

---

## ✨ Module Position

- **Module Number:** 48
- **Module Name:** Engagement Letter Referencing & Tracking
- **API Prefix:** `/api/v1/engagement-referencing`
- **Status:** ✅ Production Ready
- **Version:** 1.0
- **Created:** November 27, 2025

---

**Ready to use! Start creating engagement references with the `/create-reference` endpoint.** 🚀

