# Engagement Letter Referencing - Quick Reference Guide

## 🎯 30-Second Overview

Automatically creates and manages engagement letter reference numbers in format:
**IFS/TPL/EL/AUD/2026001/01/26**

All staff can access the engagement letter reference listing showing Date, Client, Code, Reference, Manager, Partner, and Preparer.

---

## 📍 Reference Format Breakdown

```
IFS / TPL / EL / AUD / 2026001 / 01 / 26
 |     |    |    |      |       |    |
 |     |    |    |      |       |    └─ Period (Year YY: 26 = 2026)
 |     |    |    |      |       └────── Folio (01-99, annual)
 |     |    |    |      └────────────── Code (Year+Sequential)
 |     |    |    └─────────────────── Department (AUD/TAX/ACC/ADV)
 |     |    └─────────────────────── EL (Engagement Letter - Fixed)
 |     └──────────────────────────── Client Initials (Auto-extracted)
 └──────────────────────────────── Company (IFS - Fixed)
```

---

## 🚀 Quick Actions

### Create Reference
```bash
POST /api/v1/engagement-referencing/create-reference

Data:
- Engagement ID (e.g., A2025-ABC1)
- Client ID
- Department (AUD/TAX/ACC/ADV)
- Manager, Partner, Preparer IDs
- Engagement dates
- Accounting period

Returns: Complete reference number + all details
```

### View Engagement Reference Listing
```bash
GET /api/v1/engagement-referencing/listing

Optional Filters:
- department (AUD/TAX/ACC/ADV)
- year (2025, etc.)
- is_signed (true/false)
- manager_id or partner_id

Shows: Date | Client | Code | Reference | Manager | Partner | Preparer
```

### Get Department References
```bash
GET /api/v1/engagement-referencing/department/{AUD}/references
```

### Sign Reference
```bash
PUT /api/v1/engagement-referencing/reference/{ID}

Data: is_signed = true
```

### Export for Reports
```bash
POST /api/v1/engagement-referencing/export/department-listing

Data: department, year

Returns: CSV data for Excel
```

---

## 📊 Department Codes

| Code | Name |
|------|------|
| AUD | Audit Services |
| TAX | Tax Services |
| ACC | Accounting Services |
| ADV | Advisory Services |

---

## 👥 Who Can Access?

| Role | Create | View All | Export |
|------|--------|----------|--------|
| Admin | ✅ | ✅ | ✅ |
| Partner | ✅ | Own Dept | ✅ |
| Manager | ✅ | Own Dept | ✅ |
| Senior Associate | ❌ | Own Only | ❌ |
| Associate | ❌ | Own Only | ❌ |

---

## 💡 Key Features

✅ **Automatic Sequential Codes** - No manual numbering  
✅ **Annual Folio Reset** - Fresh 01-99 each year  
✅ **Department Tracking** - Separate sequences per department  
✅ **Staff Listing** - All staff can see references  
✅ **Signature Tracking** - Mark when signed  
✅ **Audit Trail** - Complete history of changes  
✅ **Export Ready** - Generate reports anytime  
✅ **Duplicate Prevention** - Can't create multiple for same engagement  

---

## 📋 Reference Listing Display

Staff see table with:

| Date | Client Name | Code | Reference # | Manager | Partner | Prepared By |
|------|-------------|------|-------------|---------|---------|-------------|
| 2025-11-27 | Tech Pro Limited | 000001 | IFS/TPL/EL/AUD/2026001/01/26 | John Smith | Jane Doe | Bob Wilson |
| 2025-11-26 | ABC Corp | 000002 | IFS/ABC/EL/AUD/2026002/02/26 | John Smith | Jane Doe | Alice Brown |

---

## 🔍 Common Tasks

### Task 1: Create New Audit Reference
1. Go to `POST /api/v1/engagement-referencing/create-reference`
2. Enter engagement details
3. Select AUD department
4. Assign manager and partner
5. Submit → Get reference number immediately

### Task 2: View All Audit References
1. Go to `GET /api/v1/engagement-referencing/department/AUD/references`
2. Optional: Filter by year or signature status
3. View complete list with client and personnel

### Task 3: Mark Reference as Signed
1. Get reference ID from listing
2. `PUT /api/v1/engagement-referencing/reference/{ID}`
3. Set `is_signed: true`
4. Add note: "Signed by Partner X on date"
5. Submit

### Task 4: Export for Year-End Report
1. `POST /api/v1/engagement-referencing/export/department-listing`
2. Select department (e.g., AUD)
3. Select year (e.g., 2025)
4. Get CSV data
5. Open in Excel

---

## 🔐 Important Rules

1. **One Reference per Engagement** - Can't create duplicate
2. **Sequential Codes** - Cannot skip or reorder
3. **Annual Folio Limit** - Maximum 99 per department per year
4. **Required Fields** - Engagement ID, Client, Department, Preparer
5. **Auto-Extract Initials** - Uses client name, max 3 letters

---

## 📞 Endpoints Summary

| Method | Endpoint | Purpose |
|--------|----------|---------|
| POST | `/create-reference` | Create new reference |
| GET | `/reference/{ref_num}` | Get by reference number |
| GET | `/engagement/{eng_id}/reference` | Get by engagement ID |
| GET | `/department/{dept}/references` | Get all in department |
| GET | `/listing` | View staff listing |
| PUT | `/reference/{id}` | Update reference |
| GET | `/statistics` | View statistics |
| GET | `/folio-usage/{dept}/{yr}` | Check folio usage |
| POST | `/export/department-listing` | Export as CSV |

---

## 🎓 Example Workflow

**Step 1: Manager Initiates Engagement**
```
Client: Tech Pro Limited
Service: Audit
Start: 2025-11-27
End: 2026-03-31
Year: 2026
```

**Step 2: Create Reference (Manager)**
```
POST /create-reference
- Engagement ID: A2025-ABC1
- Client ID: 42
- Department: AUD
- Manager: ID 5
- Partner: ID 3
- Preparer: ID 2
- Period: 2025
```

**Step 3: System Generates**
```
Client Initials: TPL
Next Code: 2026001 (1st for AUD in 2026)
Next Folio: 01 (1st folio for AUD in 2026)
Reference: IFS/TPL/EL/AUD/2026001/01/26
```

**Step 4: Staff Views Listing**
```
GET /listing
Shows in table:
Date: 2025-11-27
Client: Tech Pro Limited
Code: 000001
Reference: IFS/TPL/EL/AUD/2026001/01/26
Manager: John Smith
Partner: Jane Doe
Preparer: Bob Wilson
```

**Step 5: Mark as Signed**
```
PUT /reference/1
is_signed: true
notes: "Signed by Partner Jane Doe - 2025-11-27"
```

---

## 💼 Integration Points

- **Engagement Creation**: References generated on demand
- **Engagement Letter**: Print reference on letter header
- **Client Portal**: Reference visible in correspondence
- **Annual Close**: Export references for audit file
- **Partner Review**: Track signature status

---

## ✅ Deployment Status

- ✅ Module Created: engagement_referencing.py
- ✅ Added to main.py (Module #48)
- ✅ Database Tables Created
- ✅ 9 API Endpoints Implemented
- ✅ Role-Based Access Configured
- ✅ Documentation Complete
- ✅ Ready for Production

---

**Version:** 1.0 | **Status:** Production Ready | **Last Updated:** November 27, 2025

