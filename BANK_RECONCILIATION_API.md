# Bank Reconciliation Module - API Documentation

## Overview
The Bank Reconciliation Module provides comprehensive invoice-to-bank statement matching capabilities for the IFS Celeritas Management System. It tracks reconciliation periods, matches invoices to bank transactions, identifies discrepancies, and generates reconciliation summaries.

## Key Features

### 1. **Reconciliation Management**
- Create reconciliation records for specific bank statement periods
- Track bank balances vs. invoiced amounts
- Auto-calculate discrepancies
- Support multiple file formats (EXCEL, CSV, PDF, SCANNED_PDF)

### 2. **Invoice Matching**
- Match invoices to bank reconciliation records
- Track match status (MATCHED, PARTIAL, UNMATCHED)
- Support exact and partial amount matching
- Audit trail with match dates and notes

### 3. **Reporting & Summaries**
- Generate reconciliation summaries with match statistics
- Track unmatched invoices
- Calculate discrepancy percentages
- Period-based reconciliation views

### 4. **Multi-Format Support**
Bank statements can be uploaded in multiple formats:
- **EXCEL** (.xlsx, .xls) - for structured spreadsheet data
- **CSV** (.csv) - for comma-separated transaction lists
- **PDF** (.pdf) - for scanned or digital statements
- **SCANNED_PDF** (.pdf) - for OCR-processed documents

---

## API Endpoints

### 1. Create Bank Reconciliation
**POST** `/api/v1/bank/reconciliation`

Creates a new bank reconciliation record for a specified period.

#### Request Body
```json
{
  "reconciliation_period_start": "2025-10-01T00:00:00",
  "reconciliation_period_end": "2025-10-31T23:59:59",
  "bank_statement_file_type": "CSV",
  "total_bank_balance": 75000.00,
  "notes": "October 2025 bank reconciliation"
}
```

#### Response (201 Created)
```json
{
  "id": 1,
  "reconciliation_period_start": "2025-10-01T00:00:00",
  "reconciliation_period_end": "2025-10-31T23:59:59",
  "bank_statement_file_type": "CSV",
  "total_bank_balance": 75000.00,
  "total_invoiced_amount": 75000.00,
  "reconciliation_status": "RECONCILED",
  "discrepancy_amount": 0.00,
  "notes": "October 2025 bank reconciliation",
  "created_by_user_id": 1,
  "reconciliation_date": "2025-11-26T10:30:00"
}
```

#### Authorization
Required Role: `Partner`, `Manager`, `Support Staff`

---

### 2. Get Reconciliation Details
**GET** `/api/v1/bank/reconciliation/{recon_id}`

Retrieve details of a specific reconciliation record.

#### Response (200 OK)
Returns full reconciliation object with all fields.

#### Authorization
Required Role: Any (All roles can view)

---

### 3. List All Reconciliations
**GET** `/api/v1/bank/reconciliation`

Retrieve paginated list of reconciliations with optional filtering.

#### Query Parameters
- `skip`: Integer (default: 0) - Records to skip for pagination
- `limit`: Integer (default: 100) - Maximum records to return
- `status_filter`: String (optional) - Filter by status: `PENDING`, `RECONCILED`, `DISCREPANCY`

#### Response (200 OK)
```json
[
  {
    "id": 1,
    "reconciliation_period_start": "2025-10-01T00:00:00",
    "reconciliation_period_end": "2025-10-31T23:59:59",
    "bank_statement_file_type": "CSV",
    "total_bank_balance": 75000.00,
    "total_invoiced_amount": 75000.00,
    "reconciliation_status": "RECONCILED",
    "discrepancy_amount": 0.00,
    "notes": "October 2025 bank reconciliation",
    "created_by_user_id": 1,
    "reconciliation_date": "2025-10-01T09:00:00"
  }
]
```

#### Authorization
Required Role: Any (All roles can view)

---

### 4. Update Reconciliation
**PATCH** `/api/v1/bank/reconciliation/{recon_id}`

Update reconciliation status, notes, or discrepancy amount.

#### Request Body
```json
{
  "reconciliation_status": "RECONCILED",
  "notes": "Reconciliation complete - all invoices matched",
  "discrepancy_amount": 0.00
}
```

#### Response (200 OK)
Returns updated reconciliation object.

#### Authorization
Required Role: `Partner`, `Manager`

---

### 5. Match Invoice to Reconciliation
**POST** `/api/v1/bank/reconciliation/{recon_id}/match-invoice`

Link an invoice to the bank reconciliation record.

#### Request Body
```json
{
  "invoice_id": 1,
  "engagement_id": "A2025-ABC123",
  "matched_amount": 40000.00,
  "notes": "Matched to bank deposit CHK-001"
}
```

#### Response (200 OK)
```json
{
  "id": 1,
  "bank_reconciliation_id": 1,
  "invoice_id": 1,
  "engagement_id": "A2025-ABC123",
  "match_status": "MATCHED",
  "matched_date": "2025-11-26T10:35:00",
  "matched_amount": 40000.00,
  "notes": "Matched to bank deposit CHK-001"
}
```

#### Notes
- If `matched_amount` equals invoice's `total_billed_amount`, status is `MATCHED`
- If `matched_amount` differs, status is `PARTIAL`
- If invoice not matched at all, status is `UNMATCHED`
- Prevents duplicate matching of the same invoice

#### Authorization
Required Role: `Partner`, `Manager`, `Support Staff`

---

### 6. Get Matched Invoices
**GET** `/api/v1/bank/reconciliation/{recon_id}/matched-invoices`

Retrieve all invoices matched to a reconciliation record.

#### Query Parameters
- `status_filter`: String (optional) - Filter by match status: `MATCHED`, `PARTIAL`, `UNMATCHED`

#### Response (200 OK)
```json
[
  {
    "id": 1,
    "bank_reconciliation_id": 1,
    "invoice_id": 1,
    "engagement_id": "A2025-ABC123",
    "match_status": "MATCHED",
    "matched_date": "2025-11-26T10:35:00",
    "matched_amount": 40000.00,
    "notes": "Matched to bank deposit CHK-001"
  },
  {
    "id": 2,
    "bank_reconciliation_id": 1,
    "invoice_id": 2,
    "engagement_id": "A2025-ABC123",
    "match_status": "MATCHED",
    "matched_date": "2025-11-26T10:36:00",
    "matched_amount": 35000.00,
    "notes": "Matched to bank deposit CHK-002"
  }
]
```

#### Authorization
Required Role: Any (All roles can view)

---

### 7. Get Reconciliation Summary
**GET** `/api/v1/bank/reconciliation/{recon_id}/summary`

Retrieve aggregated reconciliation statistics.

#### Response (200 OK)
```json
{
  "reconciliation_id": 1,
  "period": "2025-10-27 to 2025-11-26",
  "total_bank_balance": 75000.00,
  "total_invoiced_amount": 75000.00,
  "matched_invoices": 2,
  "unmatched_invoices": 0,
  "partial_matches": 0,
  "reconciliation_status": "RECONCILED",
  "discrepancy_amount": 0.00,
  "discrepancy_percentage": 0.0
}
```

#### Response Fields
- **matched_invoices**: Count of fully matched invoices
- **unmatched_invoices**: Count of invoices with no match
- **partial_matches**: Count of invoices with partial matches
- **discrepancy_percentage**: `(discrepancy_amount / total_invoiced_amount) * 100`

#### Authorization
Required Role: Any (All roles can view)

---

### 8. Get Unmatched Invoices
**GET** `/api/v1/bank/reconciliation/{recon_id}/unmatched-invoices`

Retrieve list of invoices that haven't been matched to this reconciliation.

#### Response (200 OK)
```json
[
  {
    "invoice_id": 3,
    "engagement_id": "A2025-DEF456",
    "invoice_date": "2025-10-15T00:00:00",
    "amount": 50000.00,
    "status": "Paid"
  }
]
```

#### Authorization
Required Role: Any (All roles can view)

---

### 9. Remove Invoice Match
**DELETE** `/api/v1/bank/reconciliation/{recon_id}/match/{match_id}`

Remove a matched invoice from the reconciliation (unlink).

#### Response (204 No Content)
No response body on success.

#### Authorization
Required Role: `Partner`, `Manager`

---

### 10. Upload Bank Statement
**POST** `/api/v1/bank/reconciliation/{recon_id}/upload-statement`

Upload a bank statement file for the reconciliation.

#### Request
- Content-Type: `multipart/form-data`
- File parameter: `file` (required)
- Supported formats: `.xlsx`, `.xls`, `.csv`, `.pdf`

#### Response (200 OK)
```json
{
  "message": "Bank statement uploaded successfully",
  "filename": "bank_statement_oct_2025.csv",
  "reconciliation_id": 1,
  "file_type": "CSV",
  "file_path": "/uploads/bank_statements/1/bank_statement_oct_2025.csv"
}
```

#### Notes
- File size validation recommended (e.g., max 50MB)
- PDF parsing requires OCR for scanned documents
- CSV format: Expected columns are `Date`, `Description`, `Debit`, `Credit`, `Balance`
- Excel format: Transaction data expected in first sheet

#### Authorization
Required Role: `Partner`, `Manager`, `Support Staff`

---

## Data Models

### BankReconciliation
```python
{
  "id": int (primary key),
  "reconciliation_period_start": datetime,
  "reconciliation_period_end": datetime,
  "bank_statement_file_type": str (EXCEL|CSV|PDF|SCANNED_PDF),
  "total_bank_balance": float,
  "total_invoiced_amount": float,
  "reconciliation_status": str (PENDING|RECONCILED|DISCREPANCY),
  "discrepancy_amount": float,
  "bank_statement_filename": str (optional),
  "bank_statement_file_path": str (optional),
  "notes": str (optional),
  "created_by_user_id": int (foreign key to User),
  "last_reviewed_by_user_id": int (optional, foreign key to User),
  "last_reviewed_date": datetime (optional),
  "reconciliation_date": datetime (auto-set to now)
}
```

### BankStatement
```python
{
  "id": int (primary key),
  "reconciliation_id": int (foreign key to BankReconciliation),
  "transaction_date": datetime,
  "description": str,
  "debit_amount": float (optional),
  "credit_amount": float (optional),
  "running_balance": float,
  "bank_reference": str (optional, check number or ref ID)
}
```

### InvoiceReconciliation
```python
{
  "id": int (primary key),
  "bank_reconciliation_id": int (foreign key to BankReconciliation),
  "invoice_id": int (foreign key to Invoice),
  "engagement_id": str (foreign key to Engagement),
  "match_status": str (MATCHED|PARTIAL|UNMATCHED),
  "matched_date": datetime,
  "matched_amount": float,
  "notes": str (optional)
}
```

---

## Workflow Example

### Typical Reconciliation Process

```mermaid
1. Create Reconciliation
   POST /api/v1/bank/reconciliation
   - Set period dates
   - Enter bank balance from statement
   
2. Upload Bank Statement
   POST /api/v1/bank/reconciliation/{id}/upload-statement
   - Upload CSV/Excel/PDF file
   
3. Get Unmatched Invoices
   GET /api/v1/bank/reconciliation/{id}/unmatched-invoices
   - Review invoices for period
   
4. Match Invoices
   POST /api/v1/bank/reconciliation/{id}/match-invoice (multiple times)
   - Link invoice 1 → Bank deposit CHK-001
   - Link invoice 2 → Bank deposit CHK-002
   - etc.
   
5. Review Summary
   GET /api/v1/bank/reconciliation/{id}/summary
   - Verify all matches
   - Check discrepancies
   
6. Update Status
   PATCH /api/v1/bank/reconciliation/{id}
   - Set status to RECONCILED
   - Add final notes
```

### Example Response Flow

```
Period: Oct 1-31, 2025
Bank Statement Balance: $75,000
Invoiced Amounts: $75,000

After Matching:
✓ Invoice 1: $40,000 (MATCHED)
✓ Invoice 2: $35,000 (MATCHED)

Summary:
- Matched: 2 invoices ($75,000)
- Unmatched: 0 invoices ($0)
- Discrepancy: $0 (0%)
- Status: RECONCILED ✓
```

---

## Error Handling

### HTTP Status Codes

| Code | Scenario |
|------|----------|
| 200 | Success (GET, PATCH) |
| 201 | Resource created successfully |
| 204 | Resource deleted successfully (no content) |
| 400 | Bad request (invalid data, duplicate match) |
| 401 | Unauthorized (invalid/missing token) |
| 403 | Forbidden (insufficient permissions) |
| 404 | Not found (reconciliation, invoice, etc.) |
| 422 | Validation error (missing required fields) |

### Common Errors

```json
{
  "detail": "Reconciliation 999 not found."
}

{
  "detail": "Invoice already matched to this reconciliation."
}

{
  "detail": "Operation not permitted for this role"
}

{
  "detail": "Invalid file type. Supported: xlsx, xls, csv, pdf"
}
```

---

## Permission Matrix

| Endpoint | Partner | Manager | Support Staff | Associate |
|----------|---------|---------|---------------|-----------|
| POST /reconciliation | ✓ | ✓ | ✓ | ✗ |
| GET /reconciliation | ✓ | ✓ | ✓ | ✓ |
| PATCH /reconciliation | ✓ | ✓ | ✗ | ✗ |
| POST /match-invoice | ✓ | ✓ | ✓ | ✗ |
| GET /matched-invoices | ✓ | ✓ | ✓ | ✓ |
| GET /summary | ✓ | ✓ | ✓ | ✓ |
| POST /upload-statement | ✓ | ✓ | ✓ | ✗ |
| DELETE /match/{id} | ✓ | ✓ | ✗ | ✗ |

---

## Integration with Other Modules

### Time & Billing Module
- Invoice amounts pulled from `invoices.total_billed_amount`
- Links to time entries via engagement

### Client Management
- Client context via engagement.client_id
- Supports soft-deleted clients

### Document Management
- Bank statements stored as documents (optional)
- Can link PDF statements to engagement documents

### Audit Module
- Period-based reconciliation aligns with audit phases
- Quality control status tracked in engagement

---

## Testing

### Test Files Included
1. **test_bank_reconciliation.py** - Unit tests for models and schemas
2. **test_bank_reconciliation_api.py** - Full API endpoint integration tests

### Run Tests
```bash
# Model and schema tests
python test_bank_reconciliation.py

# API endpoint tests
python test_bank_reconciliation_api.py
```

### Test Coverage
- ✓ Create reconciliation with automatic discrepancy calculation
- ✓ Invoice matching (exact and partial amounts)
- ✓ Reconciliation summary with statistics
- ✓ Multiple file format support
- ✓ Permission-based access control
- ✓ Error handling for missing records
- ✓ Unmatched invoice tracking

---

## Future Enhancements

1. **Auto-Matching Algorithm**
   - Intelligent invoice-to-statement matching
   - Date range tolerance (±5 days)
   - Amount tolerance (±$1.00)
   - Reference number matching

2. **File Parsing**
   - CSV/Excel auto-parser with column detection
   - PDF text extraction (OCR for scanned documents)
   - Multi-currency support

3. **Reporting**
   - Export reconciliation summaries to PDF/Excel
   - Historical reconciliation trending
   - Aging analysis for unmatched amounts

4. **Discrepancy Management**
   - Flag high-value discrepancies
   - Investigator assignment workflow
   - Resolution tracking

5. **Integration**
   - Bank API integrations (Plaid, Yodlee)
   - Automatic bank statement import
   - Real-time balance verification

---

## Support & Troubleshooting

### Common Issues

**Q: Invoice match fails with "Invoice not found"**
A: Verify invoice ID exists for the engagement and period. Check that invoice is active (not soft-deleted).

**Q: File upload returns "Invalid file type"**
A: Ensure file extension is one of: .xlsx, .xls, .csv, .pdf. Check file is not corrupted.

**Q: Permission denied error**
A: Verify user role has required permissions. Use `GET /api/v1/auth/me` to check current role.

**Q: Discrepancy persists after matching**
A: Verify matched amounts match exactly or match statement balance. Recalculate using summary endpoint.

---

## Related Documentation
- [Time Billing API](time_billing.md)
- [Client Management API](clients.md)
- [Invoice Management](invoice.md)
- [Audit Engagements](audit.md)
