# Bolt Business Rides Integration Guide

## Overview
The Bolt integration automatically links company Bolt rides from the business dashboard to staff members, field visits, and engagement codes. This ensures accurate cost tracking and client billing for all transportation expenses.

**Bolt Company Dashboard**: https://business.bolt.eu/company/316195/rides/orders

---

## Key Features

### 1. **Automatic Staff Linking**
- Links Bolt rides to staff using:
  - Staff name
  - Staff email
  - Staff cell phone number
- Retrieved from User records in the system

### 2. **Engagement Code Association**
- Each ride is associated with an engagement code
- Enables accurate client billing
- Supports monthly cost tracking per engagement

### 3. **Field Visit Integration**
- Bolt rides can be linked to specific field visit requests
- Automatically updates field visit transport costs
- Eliminates manual expense entry

### 4. **Monthly Reporting**
- Generates monthly Bolt ride summaries per staff
- Breaks down costs by engagement code
- Shows client-wise distribution
- Tracks total distance traveled

---

## Database Models

### BoltRideIntegration
Main model for tracking individual Bolt rides:

```python
class BoltRideIntegration:
    # Staff information
    user_id: int
    staff_name: str
    staff_email: str
    staff_phone: str
    
    # Bolt ride details
    bolt_order_id: str (unique)
    bolt_company_url: str (https://business.bolt.eu/company/316195/rides/orders)
    ride_date: date
    pickup_location: str
    dropoff_location: str
    ride_cost: float
    ride_distance_km: float
    ride_duration_minutes: int
    
    # Engagement linkage
    field_visit_id: int (optional)
    engagement_code: str
    engagement_id: str
    client_id: int
    client_name: str
    
    # Monthly tracking
    ride_month: int (1-12)
    ride_year: int
    billing_period: str (YYYY-MM)
    
    # Integration status
    integration_status: str (PENDING, LINKED, VERIFIED, BILLED, FAILED)
    linked_at: datetime
    verified_by: int (user_id)
    verified_at: datetime
    
    # Cost allocation
    allocated_to_client: bool
    reimbursable: bool
    billable_amount: float
    
    # Notes
    ride_purpose: str
    verification_notes: str
```

### BoltMonthlyReport
Monthly summary of Bolt rides:

```python
class BoltMonthlyReport:
    # Reporting period
    report_month: int
    report_year: int
    billing_period: str (YYYY-MM, unique)
    
    # Staff summary
    user_id: int
    staff_name: str
    total_rides: int
    total_cost: float
    total_distance_km: float
    
    # Breakdowns (JSON)
    engagement_breakdown: str (JSON)
    client_breakdown: str (JSON)
    
    # Billing status
    report_status: str (DRAFT, SUBMITTED, APPROVED, BILLED)
    generated_at: datetime
    approved_by: int
    approved_at: datetime
    
    # Totals
    billable_amount: float
    reimbursable_amount: float
```

### FieldVisit (Updated)
Enhanced with Bolt integration fields:

```python
class FieldVisit:
    # ... existing fields ...
    
    # NEW: Bolt ride integration
    bolt_ride_used: bool
    bolt_ride_id: str
    bolt_ride_cost: float
    bolt_integration_status: str (PENDING, LINKED, VERIFIED, FAILED)
```

---

## API Endpoints

### 1. Link Bolt Ride to Field Visit

**Endpoint**: `POST /api/v1/field-visits/bolt/link-ride`

**Description**: Links a Bolt ride from business account to a field visit and engagement code.

**Request Body**:
```json
{
  "bolt_order_id": "BOLT12345ABC",
  "ride_date": "2025-11-26",
  "pickup_location": "IFS Celeritas Office, Masaki",
  "dropoff_location": "XYZ Corp HQ, Upanga",
  "ride_cost": 25000.0,
  "ride_distance_km": 12.5,
  "ride_duration_minutes": 35,
  "field_visit_id": 123,
  "engagement_code": "A2025-XYZ1",
  "ride_purpose": "Client audit fieldwork"
}
```

**Response**:
```json
{
  "message": "Bolt ride linked successfully",
  "bolt_order_id": "BOLT12345ABC",
  "staff_name": "John Kamala",
  "staff_email": "john.kamala@ifsceleritas.com",
  "engagement_code": "A2025-XYZ1",
  "client_name": "XYZ Corporation Ltd",
  "ride_cost": 25000.0,
  "ride_date": "2025-11-26",
  "billing_period": "2025-11",
  "bolt_company_url": "https://business.bolt.eu/company/316195/rides/orders"
}
```

**Access**: All authenticated staff

---

### 2. Get My Bolt Rides

**Endpoint**: `GET /api/v1/field-visits/bolt/my-rides`

**Query Parameters**:
- `month` (optional): Filter by month (1-12)
- `year` (optional): Filter by year
- `engagement_code` (optional): Filter by engagement

**Response**:
```json
{
  "staff_name": "John Kamala",
  "staff_email": "john.kamala@ifsceleritas.com",
  "bolt_company_url": "https://business.bolt.eu/company/316195/rides/orders",
  "filters": {
    "month": 11,
    "year": 2025,
    "engagement_code": "A2025-XYZ1"
  },
  "summary": {
    "total_rides": 15,
    "total_cost": 375000.0,
    "total_distance_km": 187.5
  },
  "rides": [
    {
      "bolt_order_id": "BOLT12345ABC",
      "ride_date": "2025-11-26",
      "pickup": "IFS Celeritas Office, Masaki",
      "dropoff": "XYZ Corp HQ, Upanga",
      "cost": 25000.0,
      "distance_km": 12.5,
      "engagement_code": "A2025-XYZ1",
      "client_name": "XYZ Corporation Ltd",
      "integration_status": "LINKED"
    }
  ]
}
```

**Access**: All authenticated staff (own rides only)

---

### 3. Generate Monthly Bolt Report

**Endpoint**: `GET /api/v1/field-visits/bolt/monthly-report`

**Query Parameters**:
- `month` (required): Month (1-12)
- `year` (required): Year (e.g., 2025)
- `user_id` (optional): Staff member ID (defaults to current user)

**Response**:
```json
{
  "report_type": "Bolt Monthly Rides Report",
  "billing_period": "2025-11",
  "month": 11,
  "year": 2025,
  "staff": {
    "user_id": 5,
    "name": "John Kamala",
    "email": "john.kamala@ifsceleritas.com",
    "phone": "+255712345678"
  },
  "bolt_company_url": "https://business.bolt.eu/company/316195/rides/orders",
  "summary": {
    "total_rides": 15,
    "total_cost": 375000.0,
    "total_distance_km": 187.5,
    "billable_amount": 375000.0
  },
  "engagement_breakdown": {
    "A2025-XYZ1": {
      "rides": 8,
      "cost": 200000.0,
      "distance_km": 100.0,
      "client_name": "XYZ Corporation Ltd"
    },
    "A2025-ABC2": {
      "rides": 5,
      "cost": 125000.0,
      "distance_km": 62.5,
      "client_name": "ABC Industries Ltd"
    },
    "UNALLOCATED": {
      "rides": 2,
      "cost": 50000.0,
      "distance_km": 25.0,
      "client_name": null
    }
  },
  "client_breakdown": {
    "XYZ Corporation Ltd": {
      "rides": 8,
      "cost": 200000.0
    },
    "ABC Industries Ltd": {
      "rides": 5,
      "cost": 125000.0
    },
    "UNALLOCATED": {
      "rides": 2,
      "cost": 50000.0
    }
  },
  "rides": [...]
}
```

**Access**: Admin, Partner, Manager

---

### 4. Get Bolt Rides by Engagement Code

**Endpoint**: `GET /api/v1/field-visits/bolt/engagement-rides/{engagement_code}`

**Query Parameters**:
- `from_date` (optional): Start date filter
- `to_date` (optional): End date filter

**Example**: `/api/v1/field-visits/bolt/engagement-rides/A2025-XYZ1?from_date=2025-11-01&to_date=2025-11-30`

**Response**:
```json
{
  "engagement_code": "A2025-XYZ1",
  "client_name": "XYZ Corporation Ltd",
  "bolt_company_url": "https://business.bolt.eu/company/316195/rides/orders",
  "period": {
    "from": "2025-11-01",
    "to": "2025-11-30"
  },
  "summary": {
    "total_rides": 8,
    "total_cost": 200000.0,
    "unique_staff": 3
  },
  "staff_breakdown": {
    "John Kamala": {
      "email": "john.kamala@ifsceleritas.com",
      "phone": "+255712345678",
      "rides": 5,
      "cost": 125000.0
    },
    "Mary Mwangi": {
      "email": "mary.mwangi@ifsceleritas.com",
      "phone": "+255723456789",
      "rides": 2,
      "cost": 50000.0
    },
    "David Ndege": {
      "email": "david.ndege@ifsceleritas.com",
      "phone": "+255734567890",
      "rides": 1,
      "cost": 25000.0
    }
  },
  "rides": [...]
}
```

**Access**: Admin, Partner, Manager

---

### 5. Bulk Import Bolt Rides

**Endpoint**: `POST /api/v1/field-visits/bolt/bulk-import`

**Description**: Import multiple Bolt rides from Bolt business dashboard (Admin only).

**Request Body**:
```json
[
  {
    "bolt_order_id": "BOLT12345ABC",
    "ride_date": "2025-11-26",
    "pickup_location": "IFS Celeritas Office",
    "dropoff_location": "Client XYZ HQ",
    "ride_cost": 25000.0,
    "ride_distance_km": 12.5,
    "ride_duration_minutes": 35,
    "engagement_code": "A2025-XYZ1"
  },
  {
    "bolt_order_id": "BOLT12346DEF",
    "ride_date": "2025-11-26",
    "pickup_location": "Client ABC Office",
    "dropoff_location": "IFS Celeritas Office",
    "ride_cost": 28000.0,
    "ride_distance_km": 14.0,
    "engagement_code": "A2025-ABC2"
  }
]
```

**Response**:
```json
{
  "message": "Bolt rides bulk import completed",
  "summary": {
    "imported": 2,
    "skipped": 0,
    "errors": 0
  },
  "imported_rides": [
    "BOLT12345ABC",
    "BOLT12346DEF"
  ],
  "skipped_rides": [],
  "errors": []
}
```

**Access**: Admin only

---

### 6. Get Staff Directory for Bolt Matching

**Endpoint**: `GET /api/v1/field-visits/bolt/staff-directory`

**Description**: Get all active staff with email and phone for matching Bolt rides.

**Response**:
```json
{
  "bolt_company_url": "https://business.bolt.eu/company/316195/rides/orders",
  "staff_count": 15,
  "staff": [
    {
      "user_id": 5,
      "name": "John Kamala",
      "email": "john.kamala@ifsceleritas.com",
      "phone": "+255712345678",
      "role": "Senior Associate",
      "department": "Audit"
    },
    {
      "user_id": 7,
      "name": "Mary Mwangi",
      "email": "mary.mwangi@ifsceleritas.com",
      "phone": "+255723456789",
      "role": "Associate",
      "department": "Tax"
    }
  ]
}
```

**Access**: Admin, Partner, Manager

---

## Integration Workflows

### Workflow 1: Staff Links Ride to Field Visit

```
1. Staff submits field visit request
   └─> Field visit created (FV-2025-XXXX)

2. Staff takes Bolt ride to client location
   └─> Bolt records ride in business dashboard

3. Staff links Bolt ride to field visit
   POST /api/v1/field-visits/bolt/link-ride
   {
     "bolt_order_id": "BOLT12345",
     "field_visit_id": 123,
     "engagement_code": "A2025-XYZ1",
     "ride_cost": 25000
   }

4. System automatically:
   - Links ride to staff (user_id, name, email, phone)
   - Associates with engagement code
   - Updates field visit transport cost
   - Sets integration_status: LINKED

5. Ride appears in:
   - Staff's "My Bolt Rides"
   - Engagement cost report
   - Monthly summary
```

---

### Workflow 2: Admin Bulk Import from Bolt Dashboard

```
1. Admin exports rides from Bolt dashboard
   https://business.bolt.eu/company/316195/rides/orders

2. Admin prepares JSON with ride details:
   - bolt_order_id
   - ride_date, pickup, dropoff
   - ride_cost, distance
   - engagement_code (if known)

3. Admin bulk imports
   POST /api/v1/field-visits/bolt/bulk-import
   [array of rides]

4. System creates BoltRideIntegration records
   Status: PENDING (awaiting staff/engagement matching)

5. Staff or admin links rides to engagement codes

6. Monthly reports auto-generated with breakdowns
```

---

### Workflow 3: Monthly Report Generation

```
1. End of month (e.g., November 30, 2025)

2. Admin/Partner generates monthly report
   GET /api/v1/field-visits/bolt/monthly-report?month=11&year=2025&user_id=5

3. System generates:
   - Total rides for staff
   - Total cost
   - Engagement breakdown
   - Client breakdown
   - Distance traveled

4. BoltMonthlyReport record created
   Status: DRAFT

5. Admin reviews and approves
   Status: APPROVED

6. Finance processes billing
   Status: BILLED

7. Costs allocated to client engagements
```

---

## Staff Information Linking

### How Staff Data is Retrieved

The system links Bolt rides to staff using three identifiers:

1. **Staff Name**: From `User.name`
2. **Staff Email**: From `User.email`
3. **Staff Cell Phone**: From `User.phone` (if available)

### Staff Directory Structure

```json
{
  "user_id": 5,
  "name": "John Kamala",
  "email": "john.kamala@ifsceleritas.com",
  "phone": "+255712345678",
  "role": "Senior Associate",
  "department": "Audit"
}
```

### Matching Logic

When a Bolt ride is imported:
1. System checks `current_user` for authenticated requests
2. For bulk imports, admin can specify staff by email/phone
3. Unmatched rides have status: PENDING
4. Staff can claim rides via "My Bolt Rides" endpoint

---

## Engagement Code Association

### What is an Engagement Code?

- Format: `A2025-XYZ1` (service type + year + client code)
- Links rides to specific client engagements
- Enables accurate cost allocation and billing

### How Rides are Linked to Engagements

1. **Via Field Visit**: Ride inherits engagement code from field visit
2. **Manual Entry**: Staff specifies engagement code when linking ride
3. **Bulk Import**: Admin includes engagement codes in import file
4. **Unallocated**: Rides without engagement code marked "UNALLOCATED"

### Monthly Engagement Breakdown

```json
{
  "A2025-XYZ1": {
    "rides": 8,
    "cost": 200000.0,
    "distance_km": 100.0,
    "client_name": "XYZ Corporation Ltd"
  },
  "A2025-ABC2": {
    "rides": 5,
    "cost": 125000.0,
    "distance_km": 62.5,
    "client_name": "ABC Industries Ltd"
  }
}
```

---

## Bolt Company Dashboard Integration

### Dashboard URL
**https://business.bolt.eu/company/316195/rides/orders**

### What Data to Export

From Bolt business dashboard, export:
- Order ID
- Date and time
- Pickup location
- Dropoff location
- Cost (TZS)
- Distance (km)
- Duration (minutes)
- Passenger name/email (matches staff)

### Export Format

Recommended: CSV or JSON format with columns:
```
order_id, date, pickup, dropoff, cost, distance_km, duration_min, passenger_email
```

### Import Process

1. Export rides from Bolt dashboard
2. Format as JSON array
3. Use bulk import endpoint
4. System creates PENDING rides
5. Staff/admin links to engagement codes

---

## Cost Tracking & Billing

### Cost Allocation

Each Bolt ride tracks:
- **ride_cost**: Actual Bolt charge
- **billable_amount**: Amount to bill client (may differ)
- **allocated_to_client**: Whether cost is client-billable
- **reimbursable**: Whether staff gets reimbursed

### Monthly Cost Summary

```json
{
  "total_rides": 15,
  "total_cost": 375000.0,
  "billable_amount": 375000.0,
  "reimbursable_amount": 0.0
}
```

### Engagement-Level Costs

All Bolt rides for an engagement are aggregated:
```
GET /api/v1/field-visits/bolt/engagement-rides/A2025-XYZ1
```

Returns total transport costs to include in engagement billing.

---

## Integration Status Tracking

### Status Values

| Status | Description | Meaning |
|--------|-------------|---------|
| PENDING | Initial state | Ride imported, awaiting linkage |
| LINKED | Associated | Linked to staff and/or engagement |
| VERIFIED | Confirmed | Admin verified ride details |
| BILLED | Processed | Included in client billing |
| FAILED | Error | Integration issue occurred |

### Status Progression

```
PENDING → LINKED → VERIFIED → BILLED
```

### Verification Process

1. Ride imported (PENDING)
2. Staff/admin links to engagement (LINKED)
3. Admin verifies details (VERIFIED)
4. Finance processes billing (BILLED)

---

## Monthly Report Generation

### Automatic Report Creation

When monthly report endpoint is called:
1. System queries all rides for the period
2. Groups by engagement and client
3. Calculates totals
4. Creates `BoltMonthlyReport` record (DRAFT status)
5. Returns JSON report

### Report Approval Workflow

```
DRAFT → SUBMITTED → APPROVED → BILLED
```

1. **DRAFT**: Auto-generated, editable
2. **SUBMITTED**: Staff submits for approval
3. **APPROVED**: Admin/Partner approves
4. **BILLED**: Finance processes billing

---

## Best Practices

### For Staff

1. **Link rides immediately** after taking them
2. **Always specify engagement code** for client visits
3. **Add ride purpose** for audit trail
4. **Review monthly summary** before month-end

### For Admins

1. **Bulk import weekly** from Bolt dashboard
2. **Verify engagement codes** for all rides
3. **Generate monthly reports** by 5th of next month
4. **Approve reports** after review

### For Partners

1. **Review monthly summaries** for all staff
2. **Check engagement-level costs** for profitability
3. **Monitor unallocated rides** for correction
4. **Approve billing** before invoicing clients

---

## Reporting Capabilities

### Staff-Level Reports

- **My Bolt Rides**: All rides for current staff
- **Monthly Summary**: Total rides, cost, distance per month
- **Engagement Filter**: Rides for specific engagement

### Engagement-Level Reports

- **Engagement Rides**: All rides charged to engagement
- **Staff Breakdown**: Which staff took rides for engagement
- **Cost Tracking**: Total transport costs for billing

### Firm-Wide Reports

- **All Staff Monthly**: Summary for all staff members
- **Client Breakdown**: Total rides per client
- **Department Analysis**: Transport costs by department

---

## Access Control

### Staff Users
- Link own Bolt rides
- View own ride history
- Generate own monthly reports
- Cannot view other staff rides

### Managers
- All staff permissions
- View team ride reports
- Generate team monthly summaries

### Partners
- All manager permissions
- View all engagement ride costs
- Access firm-wide reports

### Admins
- All permissions
- Bulk import rides
- Verify and approve reports
- Manage staff directory

---

## Future Enhancements

1. **Automatic Ride Sync**: API integration with Bolt for auto-import
2. **Email Matching**: Auto-match rides by passenger email
3. **GPS Verification**: Verify pickup/dropoff locations
4. **Budget Controls**: Set monthly transport budgets per staff
5. **Alerts**: Notify when rides exceed budget
6. **Mobile App**: Link rides directly from mobile
7. **Receipt Upload**: Attach Bolt receipts to rides
8. **Expense Integration**: Sync with expense management module

---

## Technical Notes

### Database Relationships

```
User (1) ──has many──> BoltRideIntegration (M)
FieldVisit (1) ──has many──> BoltRideIntegration (M)
Engagement (1) ──has many──> BoltRideIntegration (M)
Client (1) ──has many──> BoltRideIntegration (M)
User (1) ──has many──> BoltMonthlyReport (M)
```

### Unique Constraints

- `bolt_order_id`: Prevents duplicate ride imports
- `billing_period` (in BoltMonthlyReport): One report per staff per month

### JSON Storage

Engagement and client breakdowns stored as JSON strings:
```python
engagement_breakdown = json.dumps({
    "A2025-XYZ1": {"rides": 8, "cost": 200000.0}
})
```

---

## Support

For Bolt integration issues:
- Module: field_visits.py (Bolt endpoints section)
- Models: BoltRideIntegration, BoltMonthlyReport
- Bolt Dashboard: https://business.bolt.eu/company/316195/rides/orders
- Contact: IFS Celeritas IT Support

---

## API Summary

| Endpoint | Method | Access | Purpose |
|----------|--------|--------|---------|
| `/bolt/link-ride` | POST | Staff | Link ride to field visit |
| `/bolt/my-rides` | GET | Staff | View own rides |
| `/bolt/monthly-report` | GET | Admin+ | Generate monthly summary |
| `/bolt/engagement-rides/{code}` | GET | Admin+ | Get rides by engagement |
| `/bolt/bulk-import` | POST | Admin | Import multiple rides |
| `/bolt/staff-directory` | GET | Admin+ | Get staff contact info |

Total: **6 new endpoints** for Bolt integration

---

## Complete Integration Flow

```
┌─────────────────────────────────────────────────────┐
│ 1. Staff takes Bolt ride to client                 │
│    https://business.bolt.eu/company/316195          │
└────────────────────┬────────────────────────────────┘
                     │
                     ▼
┌─────────────────────────────────────────────────────┐
│ 2. Admin exports rides from Bolt dashboard          │
│    - Order ID, date, locations, cost                │
└────────────────────┬────────────────────────────────┘
                     │
                     ▼
┌─────────────────────────────────────────────────────┐
│ 3. Bulk import to IFS Celeritas                     │
│    POST /bolt/bulk-import                           │
│    Status: PENDING                                  │
└────────────────────┬────────────────────────────────┘
                     │
                     ▼
┌─────────────────────────────────────────────────────┐
│ 4. Staff links ride to field visit/engagement       │
│    POST /bolt/link-ride                             │
│    - Links to staff (name, email, phone)            │
│    - Associates with engagement code                │
│    Status: LINKED                                   │
└────────────────────┬────────────────────────────────┘
                     │
                     ▼
┌─────────────────────────────────────────────────────┐
│ 5. Month-end: Generate monthly report               │
│    GET /bolt/monthly-report?month=11&year=2025      │
│    - Total rides per staff                          │
│    - Breakdown by engagement                        │
│    - Breakdown by client                            │
└────────────────────┬────────────────────────────────┘
                     │
                     ▼
┌─────────────────────────────────────────────────────┐
│ 6. Partner reviews and approves                     │
│    - Verifies engagement allocations                │
│    - Approves for billing                           │
│    Status: APPROVED                                 │
└────────────────────┬────────────────────────────────┘
                     │
                     ▼
┌─────────────────────────────────────────────────────┐
│ 7. Finance processes client billing                 │
│    - Includes Bolt costs in engagement invoice      │
│    Status: BILLED                                   │
└─────────────────────────────────────────────────────┘
```
