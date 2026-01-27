# Engagement Letter Referencing & Tracking System

## 📋 Overview

**Module Name:** Engagement Letter Referencing & Tracking  
**Module #:** 48  
**Version:** 1.0  
**Status:** ✅ Production Ready  
**Integration Date:** November 27, 2025  

The Engagement Referencing System automatically generates sequential engagement letter reference numbers for all engagements in IFS Celeritas. It provides automatic code generation, maintains reference listings by department, and tracks all engagement letter details with audit trail.

---

## 🎯 Key Features

### 1. **Automatic Sequential Code Generation**
- Sequential engagement codes per department per year
- Format: `YYYY######` (e.g., 2026000001, 2026000002)
- Prevents duplicate codes automatically
- Annual reset per department

### 2. **Engagement Letter Reference Formatting**
**Format:** `IFS/TPL/EL/AUD/2026100/01/26`

Components:
| Position | Name | Example | Description |
|----------|------|---------|-------------|
| 1 | Company ID | IFS | Firm identifier (fixed) |
| 2 | Client Initials | TPL | From client name (3 chars max) |
| 3 | Letter Type | EL | Engagement Letter (fixed) |
| 4 | Department | AUD | Audit, Tax, Accounting, Advisory |
| 5 | Engagement Code | 2026001 | Year + sequential number |
| 6 | Folio Number | 01 | 01-99 (resets annually) |
| 7 | Period | 26 | Accounting period (last 2 digits of year) |

### 3. **Department-Wise Reference Management**
- Track references per department (AUD, TAX, ACC, ADV)
- Folio numbering resets annually
- Department-specific listings and exports
- Access control by department assignment

### 4. **Reference Listing for Staff Access**
Displays to all authorized staff:
- **Date** - When reference was created
- **Client Name** - From client master
- **Engagement Code** - Sequential number
- **Reference Number** - Complete formatted reference
- **Manager** - Assigned manager name
- **Partner** - Assigned partner name
- **Prepared By** - Creating staff member

### 5. **Complete Audit Trail**
- Creation date and user tracking
- Modification date and user
- Signature status
- Notes for changes
- Status tracking (Active/Inactive)

---

## 📊 Reference Examples

### Example 1: Audit Engagement
```
IFS/TPL/EL/AUD/2026001/01/26

Breakdown:
- Company: IFS
- Client: Tech Pro Limited (TPL)
- Type: Engagement Letter (EL)
- Department: Audit (AUD)
- Code: 2026 + 000001 (Year 2026, 1st engagement)
- Folio: 01 (1st folio for AUD/2026)
- Period: 26 (Year 2026)
```

### Example 2: Tax Engagement
```
IFS/ABC/EL/TAX/2026002/02/26

Breakdown:
- Company: IFS
- Client: ABC Corporation (ABC)
- Type: Engagement Letter (EL)
- Department: Tax (TAX)
- Code: 2026 + 000002 (Year 2026, 2nd engagement)
- Folio: 02 (2nd folio for TAX/2026)
- Period: 26 (Year 2026)
```

---

## 🔄 Workflow

### Creating an Engagement Reference

**Step 1: Initial Setup**
```
Engagement Created
        ↓
Manager/Partner initiates reference creation
        ↓
Specify department (AUD/TAX/ACC/ADV)
        ↓
Assign manager, partner, and preparer
```

**Step 2: Automatic Generation**
```
System extracts client initials
        ↓
Gets next sequential code
        ↓
Assigns next folio number
        ↓
Generates complete reference
```

**Step 3: Reference Created**
```
Reference stored in database
        ↓
Audit trail recorded
        ↓
Available for all authorized staff
        ↓
Can be printed on engagement letter
```

### Example Request

```bash
POST /api/v1/engagement-referencing/create-reference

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
  "notes": "Annual audit engagement for TPL"
}
```

### Example Response

```json
{
  "status": "success",
  "message": "Engagement reference created successfully",
  "reference": {
    "id": 1,
    "reference_number": "IFS/TPL/EL/AUD/2026001/01/26",
    "engagement_id": "A2025-ABC1",
    "client_id": 42,
    "engagement_code": 1,
    "folio_number": 1,
    "accounting_period": 2025,
    "department": "AUD",
    "client_initials": "TPL",
    "manager_id": 5,
    "partner_id": 3,
    "prepared_by_id": 2,
    "created_date": "2025-11-27T10:30:45",
    "engagement_start_date": "2025-11-27T00:00:00",
    "engagement_end_date": "2026-03-31T00:00:00",
    "is_active": true,
    "is_signed": false,
    "updated_date": "2025-11-27T10:30:45",
    "notes": "Annual audit engagement for TPL"
  },
  "reference_number": "IFS/TPL/EL/AUD/2026001/01/26",
  "breakdown": {
    "company_id": "IFS",
    "client_initials": "TPL",
    "engagement_letter_indicator": "EL",
    "department": "AUD",
    "engagement_code": "2026001",
    "folio_number": "01",
    "accounting_period": "26"
  }
}
```

---

## 🔐 Role-Based Access Control

| Role | Create | View All | View Own | Update | Export |
|------|--------|----------|----------|--------|--------|
| Admin | ✅ | ✅ | ✅ | ✅ | ✅ |
| Partner | ✅ | Department | ✅ | ✅ | Department |
| Manager | ✅ | Department | ✅ | ✅ | Department |
| Senior Associate | ❌ | Own | ✅ | ❌ | ❌ |
| Associate | ❌ | Own | ✅ | ❌ | ❌ |
| Support Staff | ❌ | ❌ | ❌ | ❌ | ❌ |

---

## 📡 API Endpoints

### 1. Create Engagement Reference
```
POST /api/v1/engagement-referencing/create-reference

Required Roles: Admin, Partner, Manager

Request Body:
{
  "engagement_id": "string",
  "client_id": integer,
  "department": "AUD|TAX|ACC|ADV",
  "manager_id": integer,
  "partner_id": integer,
  "prepared_by_id": integer,
  "engagement_start_date": "2025-11-27T00:00:00",
  "engagement_end_date": "2026-03-31T00:00:00",
  "accounting_period": integer,
  "notes": "string (optional)"
}

Response: 201 Created + Reference details
```

### 2. Get Reference by Number
```
GET /api/v1/engagement-referencing/reference/{reference_number}

Required Roles: Admin, Partner, Manager, Senior Associate, Associate

Path Parameters:
- reference_number: Full reference (e.g., IFS/TPL/EL/AUD/2026001/01/26)

Response: Reference details with client and user information
```

### 3. Get Reference by Engagement ID
```
GET /api/v1/engagement-referencing/engagement/{engagement_id}/reference

Required Roles: Admin, Partner, Manager, Senior Associate, Associate

Path Parameters:
- engagement_id: Engagement ID (e.g., A2025-ABC1)

Response: Reference for the engagement
```

### 4. Get Department References
```
GET /api/v1/engagement-referencing/department/{department}/references

Required Roles: Admin, Partner, Manager

Path Parameters:
- department: AUD, TAX, ACC, or ADV

Query Parameters:
- year: Optional accounting period (e.g., 2025)
- is_signed: Optional boolean (true/false)

Response: List of references for department
```

### 5. Get Complete Reference Listing
```
GET /api/v1/engagement-referencing/listing

Required Roles: Admin, Partner, Manager, Senior Associate

Query Parameters:
- department: Optional (AUD|TAX|ACC|ADV)
- year: Optional (e.g., 2025)
- is_signed: Optional (true|false)
- manager_id: Optional filter by manager
- partner_id: Optional filter by partner

Response: Comprehensive listing with summary statistics
```

### 6. Update Reference
```
PUT /api/v1/engagement-referencing/reference/{reference_id}

Required Roles: Admin, Partner, Manager

Path Parameters:
- reference_id: Integer reference ID

Request Body:
{
  "manager_id": integer (optional),
  "partner_id": integer (optional),
  "is_signed": boolean (optional),
  "engagement_end_date": datetime (optional),
  "notes": "string (optional)"
}

Response: Updated reference with timestamp
```

### 7. Get Statistics
```
GET /api/v1/engagement-referencing/statistics

Required Roles: Admin, Partner, Manager

Query Parameters:
- year: Optional accounting period

Response: Statistics by department, status, and year
```

### 8. Get Folio Usage
```
GET /api/v1/engagement-referencing/folio-usage/{department}/{year}

Required Roles: Admin, Partner, Manager

Path Parameters:
- department: AUD, TAX, ACC, or ADV
- year: Accounting period (e.g., 2025)

Response: Used and available folio numbers (01-99)
```

### 9. Export Department Listing
```
POST /api/v1/engagement-referencing/export/department-listing

Required Roles: Admin, Partner, Manager

Request Body:
{
  "department": "AUD|TAX|ACC|ADV",
  "year": integer (optional)
}

Response: CSV-formatted data for Excel/reports
```

---

## 💾 Database Schema

### EngagementReference Table
```sql
CREATE TABLE engagement_references (
  id INT PRIMARY KEY,
  engagement_id VARCHAR UNIQUE,
  client_id INT,
  reference_number VARCHAR UNIQUE,
  engagement_code INT,
  folio_number INT,
  accounting_period INT,
  department VARCHAR,
  client_initials VARCHAR,
  manager_id INT,
  partner_id INT,
  prepared_by_id INT,
  created_date DATETIME,
  engagement_start_date DATETIME,
  engagement_end_date DATETIME,
  is_active BOOLEAN,
  is_signed BOOLEAN,
  updated_date DATETIME,
  notes VARCHAR
);
```

### EngagementReferenceCount Table
```sql
CREATE TABLE engagement_reference_counts (
  id INT PRIMARY KEY,
  year INT,
  department VARCHAR,
  last_engagement_code INT,
  created_date DATETIME,
  UNIQUE (year, department)
);
```

---

## 🔍 Usage Examples

### Example 1: Create Annual Audit Reference
```bash
curl -X POST "http://localhost:8000/api/v1/engagement-referencing/create-reference" \
  -H "Authorization: Bearer <JWT_TOKEN>" \
  -H "Content-Type: application/json" \
  -d '{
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
  }'
```

### Example 2: Get Department References (All Unsigned)
```bash
curl -X GET "http://localhost:8000/api/v1/engagement-referencing/department/AUD/references?is_signed=false" \
  -H "Authorization: Bearer <JWT_TOKEN>"
```

### Example 3: Get Complete Listing for Display
```bash
curl -X GET "http://localhost:8000/api/v1/engagement-referencing/listing?department=AUD&year=2025" \
  -H "Authorization: Bearer <JWT_TOKEN>"
```

### Example 4: Mark Reference as Signed
```bash
curl -X PUT "http://localhost:8000/api/v1/engagement-referencing/reference/1" \
  -H "Authorization: Bearer <JWT_TOKEN>" \
  -H "Content-Type: application/json" \
  -d '{
    "is_signed": true,
    "notes": "Signed by partner J. Smith on 2025-11-27"
  }'
```

### Example 5: Export References for Report
```bash
curl -X POST "http://localhost:8000/api/v1/engagement-referencing/export/department-listing" \
  -H "Authorization: Bearer <JWT_TOKEN>" \
  -H "Content-Type: application/json" \
  -d '{
    "department": "AUD",
    "year": 2025
  }'
```

---

## 🔧 Configuration

### Department Codes
| Code | Name |
|------|------|
| AUD | Audit |
| TAX | Tax |
| ACC | Accounting |
| ADV | Advisory |

### Folio Number Range
- Minimum: 01
- Maximum: 99
- Resets: Annually per department
- Error: Raised when limit (99) exceeded

---

## 📈 Best Practices

### 1. **Creating References**
- Always assign both manager and partner for audit engagements
- Use meaningful notes for reference tracking
- Create reference immediately after engagement initiation
- Ensure accounting period matches engagement fiscal year

### 2. **Maintaining References**
- Sign references once engagement letter is finalized
- Update notes with any significant changes
- Archive old references by setting is_active = false
- Review folio usage annually to prevent capacity issues

### 3. **Access & Reporting**
- Filter listing by department for relevant staff
- Use statistics endpoint for year-end reporting
- Export listings quarterly for audit file
- Monitor signature status for pending items

### 4. **Client Initials**
- System auto-extracts from client name
- Ensure client names are properly formatted
- For multi-word names: First letter of each word
- Example: "Anderson Smith Legal" → "ASL"

---

## ⚠️ Important Notes

1. **Sequential Codes**: Codes are strictly sequential per department per year. Cannot be manually overridden.

2. **Folio Numbers**: Annual reset ensures clean numbering. Ensure year transitions are handled correctly.

3. **Duplicate Prevention**: System prevents duplicate references for same engagement automatically.

4. **Audit Trail**: All changes recorded with timestamp and user ID for compliance.

5. **Reference Format**: Fixed format ensures consistency. No custom variations allowed.

---

## 🚀 Deployment Checklist

- [x] Code module created: `engagement_referencing.py`
- [x] Database models added to `models.py`
- [x] Router integrated in `main.py` (Module #48)
- [x] Pydantic schemas defined
- [x] All endpoints implemented (9 total)
- [x] RBAC configured
- [x] Documentation complete
- [x] Error handling implemented
- [x] Ready for production deployment

---

## 📞 Support

For issues or questions:
1. Check API documentation above
2. Review example requests
3. Verify department code format
4. Check JWT token validity
5. Ensure proper user role assignment

