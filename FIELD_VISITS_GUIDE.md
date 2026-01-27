# Field Visits & Out of Office Tracking Module

## Overview
The Field Visits module tracks staff out-of-office activities, client visits, transport allowances, and associated costs. It includes an admin approval workflow and generates daily/weekly reports for partners.

---

## Features

### 1. **Field Visit Request Submission**
Staff can submit field visit requests with:
- **Visit Details**: Date, departure time, expected return time
- **Destination & Purpose**: Where they're going and why
- **Client/Engagement Linkage**: Associate visit with specific client and engagement for cost allocation
- **Transport Requirements**: 
  - Mode of transport (Company car, Personal car, Public transport, Taxi/Uber, Motorcycle, Walking)
  - Mileage tracking for personal vehicle reimbursement
  - Transport allowance calculation
  - Fuel advance requests
  - Other estimated expenses

### 2. **Transport Allowance Rates**
Automatic calculation based on firm policy:
- **Personal Car**: 800 TZS per km
- **Motorcycle**: 400 TZS per km
- **Public Transport**: Actual cost reimbursement
- **Taxi/Uber**: Actual cost with receipt

### 3. **Approval Workflow**
- All field visit requests require admin approval
- Admins can adjust transport allowances if needed
- Rejection requires reason documentation
- Status tracking: PENDING → APPROVED → COMPLETED

### 4. **Cost Tracking**
- **Estimated Costs**: Submitted with initial request
  - Transport allowance
  - Fuel advance
  - Other expenses
- **Actual Costs**: Recorded after visit completion
  - Actual transport costs
  - Actual other expenses
  - Total cost reconciliation
- **Time Tracking**: 
  - Actual hours spent
  - Billable hours allocation

### 5. **Reporting for Partners**
- **Daily Reports**: All field visits for a specific date
- **Weekly Reports**: Summary of visits for the week
- **Client-Specific Reports**: All visits to a particular client
- **Engagement Reports**: All costs charged to a specific engagement

---

## API Endpoints

### Staff Endpoints

#### 1. Submit Field Visit Request
```http
POST /api/v1/field-visits/request
Authorization: Bearer <token>
Content-Type: application/json

{
  "visit_date": "2025-02-01",
  "departure_time": "09:00",
  "expected_return_time": "17:00",
  "destination": "ABC Corporation Headquarters, Dar es Salaam",
  "visit_purpose": "Conduct physical inventory count and review year-end financial statements",
  "client_id": 123,
  "client_name": "ABC Corporation Ltd",
  "engagement_id": "A2025-ABC1",
  "engagement_code": "A2025-ABC1",
  "transport_required": true,
  "transport_mode": "PERSONAL_CAR",
  "mileage_km": 45.5,
  "fuel_advance_requested": 50000,
  "other_expenses_estimated": 20000,
  "expense_description": "Parking fees and lunch"
}
```

**Response:**
```json
{
  "message": "Field visit request submitted successfully",
  "visit_id": "FV-2025-A1B2C3D4",
  "visit_date": "2025-02-01",
  "destination": "ABC Corporation Headquarters, Dar es Salaam",
  "client_name": "ABC Corporation Ltd",
  "engagement_code": "A2025-ABC1",
  "transport_allowance": 36400.0,
  "fuel_advance": 50000.0,
  "estimated_total_cost": 106400.0,
  "status": "PENDING",
  "requires_approval": true
}
```

#### 2. View My Field Visits
```http
GET /api/v1/field-visits/my-visits?status=APPROVED&from_date=2025-01-01&to_date=2025-01-31
Authorization: Bearer <token>
```

**Response:**
```json
{
  "visits": [
    {
      "visit_id": "FV-2025-A1B2C3D4",
      "visit_date": "2025-01-15",
      "departure_time": "09:00",
      "destination": "ABC Corporation Headquarters",
      "visit_purpose": "Inventory count",
      "client_name": "ABC Corporation Ltd",
      "engagement_code": "A2025-ABC1",
      "transport_allowance": 36400.0,
      "status": "APPROVED",
      "submitted_at": "2025-01-10T10:30:00",
      "approved_at": "2025-01-10T14:15:00"
    }
  ],
  "total": 1
}
```

#### 3. Complete Field Visit (Submit Actual Costs)
```http
PUT /api/v1/field-visits/FV-2025-A1B2C3D4/complete
Authorization: Bearer <token>
Content-Type: application/json

{
  "actual_transport_cost": 35000.0,
  "actual_other_expenses": 18000.0,
  "actual_hours_spent": 7.5,
  "billable_hours": 6.5,
  "visit_notes": "Successfully completed inventory count. Client has some unrecorded items that need follow-up.",
  "follow_up_required": true,
  "follow_up_notes": "Need to review 15 unrecorded inventory items in next visit"
}
```

#### 4. Cancel Field Visit
```http
DELETE /api/v1/field-visits/FV-2025-A1B2C3D4/cancel?cancellation_reason=Client rescheduled meeting to next week
Authorization: Bearer <token>
```

---

### Admin Endpoints

#### 5. View Pending Approvals
```http
GET /api/v1/field-visits/pending-approvals
Authorization: Bearer <admin_token>
```

**Response:**
```json
{
  "pending_visits": [
    {
      "visit_id": "FV-2025-A1B2C3D4",
      "staff_name": "John Kamala",
      "staff_email": "john.kamala@ifsceleritas.com",
      "visit_date": "2025-02-01",
      "departure_time": "09:00",
      "expected_return_time": "17:00",
      "destination": "ABC Corporation Headquarters",
      "visit_purpose": "Inventory count and financial review",
      "client_name": "ABC Corporation Ltd",
      "engagement_code": "A2025-ABC1",
      "transport_required": true,
      "transport_mode": "PERSONAL_CAR",
      "transport_allowance": 36400.0,
      "fuel_advance": 50000.0,
      "other_expenses": 20000.0,
      "total_estimated_cost": 106400.0,
      "submitted_at": "2025-01-25T10:30:00",
      "days_pending": 2
    }
  ],
  "total": 1,
  "total_estimated_cost": 106400.0
}
```

#### 6. Approve Field Visit
```http
PUT /api/v1/field-visits/FV-2025-A1B2C3D4/approve
Authorization: Bearer <admin_token>
Content-Type: application/json

{
  "approved_transport_allowance": 36400.0,
  "approved_fuel_advance": 50000.0,
  "notes": "Approved as requested"
}
```

#### 7. Reject Field Visit
```http
PUT /api/v1/field-visits/FV-2025-A1B2C3D4/reject?rejection_reason=Transport allowance exceeds budget. Please use company vehicle instead.
Authorization: Bearer <admin_token>
```

---

### Partner/Manager Reporting Endpoints

#### 8. Daily Field Visits Report
```http
GET /api/v1/field-visits/daily-report?report_date=2025-01-15
Authorization: Bearer <partner_token>
```

**Response:**
```json
{
  "report_type": "Daily Field Visits Report",
  "report_date": "2025-01-15",
  "generated_at": "2025-01-15T18:00:00",
  "generated_by": "Partner Name",
  "summary": {
    "total_visits": 5,
    "total_transport_cost": 182000.0,
    "total_other_expenses": 95000.0,
    "total_costs": 277000.0,
    "total_hours": 37.5
  },
  "visits": [
    {
      "visit_id": "FV-2025-A1B2C3D4",
      "staff_name": "John Kamala",
      "staff_role": "Senior Associate",
      "departure_time": "09:00",
      "expected_return": "17:00",
      "destination": "ABC Corporation Headquarters",
      "purpose": "Inventory count",
      "client_name": "ABC Corporation Ltd",
      "engagement_code": "A2025-ABC1",
      "transport_mode": "PERSONAL_CAR",
      "transport_cost": 35000.0,
      "other_expenses": 18000.0,
      "hours_spent": 7.5,
      "status": "COMPLETED"
    }
  ]
}
```

#### 9. Weekly Field Visits Report
```http
GET /api/v1/field-visits/weekly-report?week_start_date=2025-01-13
Authorization: Bearer <partner_token>
```

**Response:**
```json
{
  "report_type": "Weekly Field Visits Report",
  "week_start": "2025-01-13",
  "week_end": "2025-01-19",
  "generated_at": "2025-01-19T18:00:00",
  "generated_by": "Partner Name",
  "summary": {
    "total_visits": 25,
    "total_transport_cost": 910000.0,
    "total_other_expenses": 475000.0,
    "total_costs": 1385000.0,
    "total_hours": 187.5,
    "days_with_visits": 5
  },
  "visits_by_date": {
    "2025-01-13": [...],
    "2025-01-14": [...],
    "2025-01-15": [...]
  }
}
```

#### 10. Client-Specific Field Visits
```http
GET /api/v1/field-visits/client-visits/123?from_date=2025-01-01&to_date=2025-01-31
Authorization: Bearer <partner_token>
```

**Response:**
```json
{
  "client_id": 123,
  "client_name": "ABC Corporation Ltd",
  "period": {
    "from": "2025-01-01",
    "to": "2025-01-31"
  },
  "summary": {
    "total_visits": 8,
    "total_transport_cost": 291200.0,
    "total_other_expenses": 144000.0,
    "total_costs": 435200.0,
    "total_hours": 60.0
  },
  "visits": [...]
}
```

#### 11. Engagement-Specific Field Visits
```http
GET /api/v1/field-visits/engagement-visits/A2025-ABC1
Authorization: Bearer <partner_token>
```

**Response:**
```json
{
  "engagement_id": "A2025-ABC1",
  "service_type": "AUDIT",
  "summary": {
    "total_visits": 12,
    "total_transport_cost": 436800.0,
    "total_other_expenses": 216000.0,
    "total_costs": 652800.0,
    "total_hours": 90.0,
    "billable_hours": 78.0
  },
  "visits": [...]
}
```

---

### Reference Endpoints

#### 12. Get Transport Rates
```http
GET /api/v1/field-visits/transport-rates
Authorization: Bearer <token>
```

**Response:**
```json
{
  "transport_rates": [
    {
      "mode": "PERSONAL_CAR",
      "rate_per_km": 800,
      "description": "Personal vehicle mileage reimbursement"
    },
    {
      "mode": "MOTORCYCLE",
      "rate_per_km": 400,
      "description": "Motorcycle mileage reimbursement"
    },
    {
      "mode": "PUBLIC_TRANSPORT",
      "allowance": "Actual cost",
      "description": "Public transport reimbursement at actual cost"
    },
    {
      "mode": "TAXI_UBER",
      "allowance": "Actual cost (with receipt)",
      "description": "Taxi/ride-hailing reimbursement"
    }
  ],
  "currency": "TZS",
  "note": "Rates are subject to firm policy and may be updated"
}
```

#### 13. Get Field Visit Details
```http
GET /api/v1/field-visits/detail/FV-2025-A1B2C3D4
Authorization: Bearer <token>
```

---

## Database Schema

### FieldVisit Model
```python
class FieldVisit:
    id: int
    visit_id: str  # Format: FV-YYYY-XXXXXXXX
    user_id: int
    
    # Visit details
    visit_date: date
    departure_time: str
    expected_return_time: str
    destination: str
    visit_purpose: str
    
    # Client/Engagement
    client_id: int (optional)
    client_name: str (optional)
    engagement_id: str (optional)
    engagement_code: str (optional)
    
    # Transport
    transport_required: bool
    transport_mode: str
    transport_allowance_requested: float
    mileage_km: float
    fuel_advance_requested: float
    
    # Expenses
    other_expenses_estimated: float
    expense_description: str
    actual_transport_cost: float
    actual_other_expenses: float
    total_actual_cost: float
    expense_receipt_uploaded: bool
    
    # Time tracking
    actual_hours_spent: float
    billable_hours: float
    
    # Approval workflow
    status: str  # PENDING, APPROVED, REJECTED, COMPLETED, CANCELLED
    submitted_at: datetime
    approved_by: int
    approved_at: datetime
    rejection_reason: str
    
    # Completion
    completed_at: datetime
    visit_notes: str
    follow_up_required: bool
    follow_up_notes: str
```

---

## Workflow

### 1. Staff Submits Request
1. Staff plans to visit client
2. Fills out field visit form with all details
3. System calculates transport allowance based on mileage (if applicable)
4. Request submitted with status: **PENDING**

### 2. Admin Reviews and Approves
1. Admin views pending approvals
2. Reviews estimated costs
3. Can adjust transport allowance if needed
4. Approves or rejects with reason
5. Status changes to: **APPROVED** or **REJECTED**

### 3. Staff Completes Visit
1. After returning from field visit
2. Staff logs actual costs incurred
3. Records actual hours spent
4. Submits completion details
5. Status changes to: **COMPLETED**

### 4. Partner Reviews Reports
1. Partners access daily/weekly reports
2. Review all field visit costs
3. Track costs per client/engagement
4. Monitor staff productivity and expenses

---

## Business Rules

1. **Visit Date Validation**: Cannot request field visits for past dates
2. **Transport Allowance Calculation**: 
   - Personal car: Automatic calculation at 800 TZS/km
   - Motorcycle: Automatic calculation at 400 TZS/km
   - Others: Manual entry with actual costs
3. **Approval Required**: All visits must be approved before execution
4. **Status Progression**: PENDING → APPROVED → COMPLETED (linear flow)
5. **Cost Reconciliation**: Actual costs recorded after visit completion
6. **Time Tracking**: Both actual hours and billable hours must be tracked
7. **Engagement Linkage**: Optional but recommended for proper cost allocation

---

## Integration Points

### With Time Tracking Module
- Billable hours from field visits can be synchronized with time entries
- Engagement codes link field visit time to billable hours

### With Expense Management
- Transport allowances and other expenses flow to expense tracking
- Receipt uploads for reimbursement processing

### With Engagement Financials
- Field visit costs contribute to total engagement costs
- Used in engagement profitability analysis

### With Client Billing
- Transport costs can be billed to clients
- Included in final engagement invoicing

---

## Reporting Capabilities

### Daily Reports
- All field visits for a specific date
- Summary of costs and hours
- Staff-wise breakdown

### Weekly Reports
- Week-long summary of field activities
- Day-by-day grouping
- Total costs and hours tracking

### Client Reports
- All visits to a specific client
- Total costs incurred for client
- Time spent on client site

### Engagement Reports
- All field visits charged to an engagement
- Total transport and other costs
- Billable vs non-billable hours

---

## Access Control

### Staff Users
- Submit field visit requests
- View own field visits
- Complete field visits with actual costs
- Cancel own pending visits

### Managers
- All staff permissions
- View all field visits
- Access reporting endpoints

### Partners
- All manager permissions
- Access all reporting endpoints
- Strategic oversight of field activities

### Admins
- All permissions
- Approve/reject field visit requests
- Adjust transport allowances
- Manage workflow

---

## Status Tracking

| Status | Description | Allowed Actions |
|--------|-------------|----------------|
| PENDING | Request submitted, awaiting approval | Admin: Approve/Reject<br>Staff: Cancel |
| APPROVED | Admin approved request | Staff: Complete or Cancel |
| REJECTED | Admin rejected request | No further actions |
| COMPLETED | Visit finished, actual costs submitted | View only (archived) |
| CANCELLED | Staff cancelled request | View only (archived) |

---

## Total Routes in System

After adding Field Visits module:
- **Total routers**: 25
- **Total endpoints**: ~246 (estimate with 16 new field visit endpoints)
- **New module**: "25. Field Visits & Out of Office"

---

## Technical Notes

### Transport Allowance Calculation
```python
def calculate_transport_allowance(transport_mode, mileage_km):
    if transport_mode == "PERSONAL_CAR" and mileage_km:
        return mileage_km * 800  # TZS per km
    elif transport_mode == "MOTORCYCLE" and mileage_km:
        return mileage_km * 400  # TZS per km
    else:
        return "Actual cost with receipt"
```

### Visit ID Generation
```python
visit_id = f"FV-{datetime.now().year}-{str(uuid.uuid4())[:8].upper()}"
# Example: FV-2025-A1B2C3D4
```

### Cost Reconciliation
```python
total_actual_cost = actual_transport_cost + actual_other_expenses
variance = total_actual_cost - (transport_allowance_requested + other_expenses_estimated)
```

---

## Future Enhancements

1. **Receipt Upload**: Support for uploading expense receipts
2. **GPS Tracking**: Integration with mobile app for location verification
3. **Route Optimization**: Suggest optimal routes to minimize costs
4. **Bulk Approval**: Admin approves multiple requests at once
5. **Email Notifications**: Auto-notify staff when requests are approved/rejected
6. **Mobile App**: Dedicated mobile interface for field staff
7. **Expense Settlement**: Automatic reimbursement processing
8. **Budget Controls**: Set monthly/quarterly limits on transport expenses

---

## API Documentation

All endpoints are fully documented in the Swagger UI:
- Access at: `http://localhost:8000/docs`
- Tag: "25. Field Visits & Out of Office"
- Interactive testing available

---

## Support

For issues or questions about the Field Visits module, contact:
- Development Team: IFS Celeritas Engineering
- Module: field_visits.py
- Database Model: FieldVisit (models.py)
- Schemas: FieldVisit* schemas (schemas.py)
