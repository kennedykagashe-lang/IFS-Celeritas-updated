# Enhanced Mobile Evidence - Data Extraction & Export Features

## 📋 New Features Added

**Enhanced System v2.0** adds three powerful capabilities:

1. **Dual Sorting** - Sort by document date OR upload date
2. **Data Extraction** - Extract structured data from evidence
3. **Smart Export** - Export to Excel, Word, PDF for review and attachment

---

## 1️⃣ DUAL SORTING CAPABILITY

### Why Both Sort Options?

**Document Date Sorting:**
- When evidence actually occurred
- Chronological audit trail
- "What happened when" analysis
- Finding evidence by event date

**Upload Date Sorting:**
- When added to system
- Recent activity monitoring
- Collection progress tracking
- Workflow status visibility

### API Endpoints for Sorting

#### Sort by Document Date (When It Happened)
```http
GET /api/v1/evidence/sorted/by-document-date?sort_order=desc&engagement_id=E2025-ABC1
```

**Response:**
```json
{
    "total_count": 15,
    "items_count": 10,
    "sort_by_primary": "document_date",
    "sort_by_secondary": null,
    "evidence": [
        {
            "id": 150,
            "document_date": "2025-03-15",
            "created_at": "2025-03-15T14:30:00Z",
            "title": "Bank Statement March 2025",
            "category": "bank_reconciliation",
            "days_since_document": 0,
            "days_since_upload": 0
        },
        {
            "id": 148,
            "document_date": "2025-03-01",
            "created_at": "2025-03-10T10:15:00Z",
            "title": "Bank Statement February 2025",
            "category": "bank_reconciliation",
            "days_since_document": 14,
            "days_since_upload": 5
        },
        {
            "id": 145,
            "document_date": "2025-02-15",
            "created_at": "2025-02-20T09:00:00Z",
            "title": "Invoice ABC Corp",
            "category": "audit_evidence",
            "days_since_document": 29,
            "days_since_upload": 24
        }
    ]
}
```

#### Sort by Upload Date (When Added)
```http
GET /api/v1/evidence/sorted/by-upload-date?sort_order=desc&engagement_id=E2025-ABC1
```

**Response:**
```json
{
    "total_count": 15,
    "items_count": 10,
    "sort_by_primary": "created_at",
    "sort_by_secondary": null,
    "evidence": [
        {
            "id": 150,
            "document_date": "2025-03-15",
            "created_at": "2025-03-15T14:30:00Z",
            "title": "Bank Statement March 2025",
            "upload_lag_days": 0
        },
        {
            "id": 151,
            "document_date": "2025-02-28",
            "created_at": "2025-03-15T14:25:00Z",
            "title": "Invoice February 2025",
            "upload_lag_days": 15
        },
        {
            "id": 148,
            "document_date": "2025-03-01",
            "created_at": "2025-03-10T10:15:00Z",
            "title": "Bank Statement February 2025",
            "upload_lag_days": 9
        }
    ]
}
```

#### Advanced Sort (Primary + Secondary)
```http
GET /api/v1/evidence/sorted/advanced
?sort_by_primary=document_date
&sort_order_primary=desc
&sort_by_secondary=upload_date
&sort_order_secondary=desc
&engagement_id=E2025-ABC1
```

**Use Cases:**
- Primary: document_date DESC, Secondary: upload_date DESC
  → Newest documents, grouped by upload batch
  
- Primary: document_date ASC, Secondary: upload_date ASC
  → Oldest documents first (audit trail)
  
- Primary: upload_date DESC, Secondary: document_date ASC
  → Recent uploads, but within each batch show oldest docs first

#### Dual View (Both Sorts Side-by-Side)
```http
GET /api/v1/evidence/sorted/dual-view?engagement_id=E2025-ABC1
```

**Response:** Shows both sorts for comparison
```json
{
    "by_document_date": [
        { "id": 150, "document_date": "2025-03-15", ... },
        { "id": 148, "document_date": "2025-03-01", ... }
    ],
    "by_upload_date": [
        { "id": 150, "created_at": "2025-03-15T14:30:00Z", ... },
        { "id": 151, "created_at": "2025-03-15T14:25:00Z", ... }
    ]
}
```

---

## 2️⃣ DATA EXTRACTION FROM EVIDENCE

### What Can Be Extracted?

#### Full Text Extraction
Extract all text from document via OCR.

```http
POST /api/v1/evidence/123/extract
Content-Type: application/json

{
    "extraction_type": "full_text",
    "description": "Get all text from bank statement"
}
```

**Use For:**
- Complete text from invoices, receipts, statements
- Search and archival
- Compliance documentation

#### Key Fields Extraction
Extract structured data: dates, amounts, names, etc.

```http
POST /api/v1/evidence/123/extract

{
    "extraction_type": "key_fields",
    "description": "Extract bank statement details"
}
```

**Response:**
```json
{
    "extraction_type": "key_fields",
    "structured_data": {
        "document_type": "bank_statement",
        "bank_name": "ABC Bank",
        "account_number": "****5678",
        "statement_date": "2025-03-15",
        "statement_period": "2025-03-01 to 2025-03-31",
        "opening_balance": "50000.00",
        "closing_balance": "52000.00",
        "total_debits": "150000.00",
        "total_credits": "200000.00",
        "transaction_count": 45
    },
    "extraction_status": "extracted"
}
```

**Fields Extracted Automatically:**
- Dates (statement date, period, transaction dates)
- Amounts (balance, debits, credits, totals)
- Names (company, account holder, bank name)
- Account info (account number, branch, code)
- Transaction details (count, types, categories)

#### Table Extraction
Extract table data from documents.

```http
POST /api/v1/evidence/123/extract

{
    "extraction_type": "tables"
}
```

**Response:**
```json
{
    "extraction_type": "tables",
    "tables": [
        {
            "table_name": "Transactions",
            "rows": [
                {
                    "date": "2025-03-15",
                    "description": "Deposit - Client ABC",
                    "debit": null,
                    "credit": "50000.00",
                    "balance": "100000.00"
                },
                {
                    "date": "2025-03-14",
                    "description": "Check 12345",
                    "debit": "5000.00",
                    "credit": null,
                    "balance": "50000.00"
                }
            ],
            "column_count": 5,
            "row_count": 45
        }
    ]
}
```

#### Form Data Extraction
Extract data from forms, invoices, checks.

```http
POST /api/v1/evidence/123/extract

{
    "extraction_type": "form_data"
}
```

**Response:**
```json
{
    "extraction_type": "form_data",
    "form_fields": {
        "invoice_number": "INV-2025-001",
        "invoice_date": "2025-03-15",
        "vendor_name": "ABC Supplies Inc",
        "vendor_id": "VENDOR-123",
        "amount_subtotal": "10000.00",
        "amount_tax": "1000.00",
        "amount_total": "11000.00",
        "payment_terms": "Net 30",
        "due_date": "2025-04-14"
    }
}
```

#### Metadata Extraction
Extract document metadata.

```http
POST /api/v1/evidence/123/extract

{
    "extraction_type": "metadata"
}
```

**Response:**
```json
{
    "extraction_type": "metadata",
    "metadata": {
        "document_type": "bank_statement",
        "confidence_score": 0.95,
        "page_count": 2,
        "ocr_quality": "excellent",
        "language": "english",
        "scan_date": "2025-03-15",
        "document_date": "2025-03-15",
        "data_completeness": 0.98,
        "extraction_time_ms": 2500
    }
}
```

#### Custom Fields Extraction
Extract user-specified fields.

```http
POST /api/v1/evidence/123/extract

{
    "extraction_type": "custom",
    "custom_field_names": [
        "purchase_order_number",
        "receiving_date",
        "quantity_received",
        "unit_price",
        "total_amount",
        "variance_from_po"
    ],
    "description": "Extract purchase order receipt details"
}
```

**Response:**
```json
{
    "extraction_type": "custom",
    "custom_fields": [
        {
            "field_name": "purchase_order_number",
            "field_value": "PO-2025-001",
            "confidence": 0.98,
            "data_type": "text"
        },
        {
            "field_name": "receiving_date",
            "field_value": "2025-03-15",
            "confidence": 0.95,
            "data_type": "date"
        },
        {
            "field_name": "quantity_received",
            "field_value": "100",
            "confidence": 0.99,
            "data_type": "number"
        },
        {
            "field_name": "unit_price",
            "field_value": "50.00",
            "confidence": 0.97,
            "data_type": "amount"
        },
        {
            "field_name": "total_amount",
            "field_value": "5000.00",
            "confidence": 0.99,
            "data_type": "amount"
        }
    ]
}
```

### Using Templates for Quick Extraction

Pre-built templates for common documents:

```http
POST /api/v1/evidence/123/extract/using-template?template_name=bank_statement
```

**Available Templates:**
- `bank_statement` - Bank statements, reconciliations
- `invoice` - Invoices, credit memos
- `receipt` - Receipts, purchase orders
- `check` - Check images
- `contract` - Contracts, agreements
- `audit_memo` - Audit memos, notes
- `field_visit_notes` - Field visit documentation

### Extraction Review & Approval Workflow

**Step 1: Extract Data**
```http
POST /api/v1/evidence/123/extract
{ "extraction_type": "key_fields" }
```
→ Status: EXTRACTED (pending review)

**Step 2: Review Extraction**
```http
GET /api/v1/extraction/456/review
```

Returns extracted data with:
- All fields extracted
- Confidence levels for each
- Source location in document
- Allow editing/corrections

**Step 3A: Approve Extraction**
```http
POST /api/v1/extraction/456/approve
?approval_notes=Looks correct, amounts verified
```
→ Status: APPROVED (ready for export/attachment)

**Step 3B: Reject & Re-extract**
```http
POST /api/v1/extraction/456/reject
?rejection_reason=Amounts don't match bank statement, needs re-extraction
```
→ Status: REJECTED (can re-extract)

---

## 3️⃣ SMART EXPORT TO EXCEL & WORD

### Export to Excel (.xlsx)

**Request:**
```http
POST /api/v1/extraction/456/export
Content-Type: application/json

{
    "extraction_id": 456,
    "export_format": "excel",
    "include_metadata": true,
    "include_source_evidence": true
}
```

**Generated Excel Contains:**
1. **Data Sheet** - Extracted fields and values
2. **Summary Sheet** - Key metrics and totals
3. **Metadata Sheet** - Document info, confidence, dates
4. **Evidence Link Sheet** - Reference back to original evidence
5. **Notes Sheet** - Extraction notes, audit trail
6. **Formatting** - Professional styling, formulas, charts

**Example Output Structure:**
```
Sheet 1: Bank Statement Data
┌─────────────────────────────────────┐
│ Bank Statement Extract              │
│ Document Date: 2025-03-15           │
│ Extracted: 2025-03-15 14:30         │
├─────────────────────────────────────┤
│ Field Name          │ Value         │
├─────────────────────────────────────┤
│ Bank Name           │ ABC Bank      │
│ Account Number      │ ****5678      │
│ Statement Period    │ Mar 1-31      │
│ Opening Balance     │ $50,000.00    │
│ Closing Balance     │ $52,000.00    │
│ Total Transactions  │ 45            │
└─────────────────────────────────────┘

Sheet 2: Transaction Summary
[Transaction table with formulas]

Sheet 3: Metadata & Audit Trail
[Document info, confidence scores, dates]

Sheet 4: Evidence Link
[Link to original PDF, scan date, uploader]
```

### Export to Word (.docx)

**Request:**
```http
POST /api/v1/extraction/456/export

{
    "extraction_id": 456,
    "export_format": "word",
    "include_metadata": true,
    "include_source_evidence": true
}
```

**Generated Word Document Contains:**
1. **Title Page** - Document title, extraction date, evidence link
2. **Executive Summary** - Key findings, totals, metrics
3. **Extracted Data** - All fields formatted professionally
4. **Tables** - Extracted tables formatted with borders
5. **Attachments** - Original evidence thumbnail
6. **Audit Trail** - Who, what, when
7. **Approval Section** - Spaces for sign-off

**Example Output Structure:**
```
═══════════════════════════════════════
    EXTRACTED DATA - BANK STATEMENT
═══════════════════════════════════════

Extraction Date: March 15, 2025
Evidence: Bank Statement March 2025
Evidence ID: 123

───────────────────────────────────────
KEY FINANCIAL SUMMARY
───────────────────────────────────────

Opening Balance .................. $50,000.00
Closing Balance .................. $52,000.00
Net Change ....................... +$2,000.00

Total Debits ..................... $150,000.00
Total Credits .................... $200,000.00
Transaction Count ................ 45

───────────────────────────────────────
DETAILED EXTRACTED DATA
───────────────────────────────────────

Bank Information:
  Bank Name: ABC Bank
  Account Number: ****5678
  Routing: 123456789

Statement Period:
  From: March 1, 2025
  To: March 31, 2025

Transaction Details:
[Formatted transaction table]

───────────────────────────────────────
AUDIT TRAIL
───────────────────────────────────────

Extracted By: John Doe
Extraction Date: March 15, 2025 2:30 PM
Reviewed By: [Pending Approval]
Approval Date: [Pending]

Original Evidence:
  Document: Bank Statement March 2025
  Document Date: March 15, 2025
  Upload Date: March 15, 2025
  File: /evidence/scans/bank_statement_march.pdf

───────────────────────────────────────
APPROVAL & SIGN-OFF
───────────────────────────────────────

Reviewed By: ___________________
Date: ___________________
Signature: ___________________

Attached To: ___________________
Date: ___________________
```

### Export with Custom Templates

Use organization or engagement-specific templates:

```http
POST /api/v1/extraction/456/export-with-template

{
    "export_format": "word",
    "template_name": "audit_evidence_template_v2"
}
```

**Built-in Templates:**
- `audit_evidence_template` - Standard audit working paper
- `bank_reconciliation_template` - Bank reconciliation analysis
- `invoice_analysis_template` - Invoice detail workpaper
- `finding_support_template` - Audit finding support doc
- `management_summary_template` - Executive summary format

### Export Preview Before Finalizing

Preview the export before generating:

```http
GET /api/v1/extraction/456/export-preview?export_format=word
```

Returns HTML preview so you can:
- Verify field mapping
- Check formatting
- Edit before final export
- Adjust template if needed

---

## 4️⃣ ATTACHING TO AUDIT SECTIONS

### Export → Review → Attach Workflow

```
1. EXTRACT DATA
   POST /evidence/123/extract
   Status: EXTRACTED

2. REVIEW
   GET /extraction/456/review
   Verify extracted fields

3. APPROVE
   POST /extraction/456/approve
   Status: APPROVED

4. EXPORT
   POST /extraction/456/export
   Status: EXPORTED
   File: extraction_456_bank_statement.xlsx

5. ATTACH
   POST /extraction/456/attach
   ?attach_to_section=audit_findings
   ?attach_to_record_id=F2025-001
   Status: ATTACHED
```

### Attach to Service Sections

Extracted data can be attached to any service type section, supporting audit, tax, accounting, advisory, HR services, compilation, and other service categories.

**Available Sections (Service Types):**

**Audit Services:**
- `audit_findings` - Link to specific audit finding
- `audit_evidence` - Add to audit evidence library
- `audit_workpapers` - Add to audit working papers
- `audit_communication` - Include in audit client letters
- `audit_management_letter` - Items for management letter
- `audit_risk_assessment` - Risk assessment documentation
- `audit_quality_control` - Quality control review files

**Tax Services:**
- `tax_return` - Attach to tax return preparation
- `tax_workpapers` - Tax working papers and calculations
- `tax_compliance` - Tax compliance documentation
- `tax_planning` - Tax planning and strategy memos
- `tax_accruals` - Tax accrual workpapers
- `tax_intercompany` - Intercompany transaction documentation

**Accounting Services:**
- `accounting_gl` - General ledger reconciliations
- `accounting_accounts_payable` - AP aging and support
- `accounting_accounts_receivable` - AR aging and analysis
- `accounting_bank_reconciliation` - Bank reconciliation details
- `accounting_journal_entries` - Journal entry support
- `accounting_accruals` - Accrual calculation workpapers

**Advisory Services:**
- `advisory_strategy` - Strategic planning documentation
- `advisory_operations` - Operational analysis workpapers
- `advisory_financial_analysis` - Financial analysis support
- `advisory_valuations` - Valuation documentation
- `advisory_special_projects` - Special project files

**HR Services:**
- `hr_payroll` - Payroll analysis and reconciliation
- `hr_benefits` - Benefits documentation
- `hr_compliance` - HR compliance files
- `hr_policies` - Policy and procedure documentation
- `hr_training` - Training records and materials
- `hr_performance` - Performance evaluation support

**Compilation Services:**
- `compilation_financial_statements` - FS preparation workpapers
- `compilation_notes` - Note to financial statements
- `compilation_disclosures` - Required disclosures support
- `compilation_schedules` - Supporting schedules
- `compilation_analysis` - Analytical procedures

**Other Services:**
- `legal_matters` - Legal matter documentation
- `compliance_documentation` - Regulatory compliance files
- `internal_controls` - Internal control testing
- `fraud_investigation` - Fraud investigation files
- `correspondence` - Client/internal correspondence
- `other_services` - Miscellaneous service files

#### Example 1: Attach to Audit Finding (Original Workflow)

**Request:**
```http
POST /api/v1/extraction/456/attach
?attach_to_section=audit_findings
?attach_to_record_id=F2025-001
?attachment_notes=Supporting evidence for cash discrepancy finding
```

**Response:**
```json
{
    "extraction_id": 456,
    "attachment_id": 789,
    "attached_to_section": "audit_findings",
    "attached_to_record_id": "F2025-001",
    "attachment_notes": "Supporting evidence for cash discrepancy...",
    "attached_at": "2025-03-15T15:00:00Z",
    "status": "attached",
    "export_file_url": "/api/v1/evidence/files/exports/.../extraction_456.xlsx"
}
```

#### Example 2: Attach to Tax Return Workpapers

**Request:**
```http
POST /api/v1/extraction/457/attach
?attach_to_section=tax_return
?attach_to_record_id=TAX-2025-001
?attachment_notes=Supporting schedules for Schedule C business income
```

**Response:**
```json
{
    "extraction_id": 457,
    "attachment_id": 790,
    "attached_to_section": "tax_return",
    "attached_to_record_id": "TAX-2025-001",
    "attachment_notes": "Supporting schedules for Schedule C business income",
    "attached_at": "2025-03-15T15:30:00Z",
    "status": "attached",
    "export_file_url": "/api/v1/evidence/files/exports/.../extraction_457.xlsx"
}
```

#### Example 3: Attach to Accounting GL Reconciliation

**Request:**
```http
POST /api/v1/extraction/458/attach
?attach_to_section=accounting_gl
?attach_to_record_id=GL-2025-CASH
?attachment_notes=Bank to GL reconciliation support
```

**Response:**
```json
{
    "extraction_id": 458,
    "attachment_id": 791,
    "attached_to_section": "accounting_gl",
    "attached_to_record_id": "GL-2025-CASH",
    "attachment_notes": "Bank to GL reconciliation support",
    "attached_at": "2025-03-15T15:45:00Z",
    "status": "attached",
    "export_file_url": "/api/v1/evidence/files/exports/.../extraction_458.xlsx"
}
```

#### Example 4: Attach to HR Payroll Analysis

**Request:**
```http
POST /api/v1/extraction/459/attach
?attach_to_section=hr_payroll
?attach_to_record_id=HR-2025-PAYROLL-Q1
?attachment_notes=Payroll register analysis and reconciliation
```

**Response:**
```json
{
    "extraction_id": 459,
    "attachment_id": 792,
    "attached_to_section": "hr_payroll",
    "attached_to_record_id": "HR-2025-PAYROLL-Q1",
    "attachment_notes": "Payroll register analysis and reconciliation",
    "attached_at": "2025-03-15T16:00:00Z",
    "status": "attached",
    "export_file_url": "/api/v1/evidence/files/exports/.../extraction_459.xlsx"
}
```

### Bulk Attach to Service Section

Add multiple extracted data files to a single section record across any service type:

```http
POST /api/v1/service-section/{section_type}/{record_id}/add-extracted-data

{
    "extraction_ids": [456, 457, 458],
    "attachment_notes": "Complete evidence package for section",
    "attach_as_single_package": true
}
```

**Examples:**

Attach to Audit Finding:
```http
POST /api/v1/service-section/audit_findings/F2025-001/add-extracted-data
```

Attach to Tax Return:
```http
POST /api/v1/service-section/tax_return/TAX-2025-001/add-extracted-data
```

Attach to Accounting GL:
```http
POST /api/v1/service-section/accounting_gl/GL-2025-CASH/add-extracted-data
```

Attach to HR Payroll:
```http
POST /api/v1/service-section/hr_payroll/HR-2025-PAYROLL-Q1/add-extracted-data
```

**Result:** Section record now shows:
- Multiple extracted data attachments
- Each with its own Excel/Word file
- Complete evidence package for the service section

### View Attachments in Service Section

Get all extracted data attached to any service section:

```http
GET /api/v1/section/{section_type}/attachments
?engagement_id=E2025-ABC1
```

**Examples:**

View Audit Findings attachments:
```http
GET /api/v1/section/audit_findings/attachments?engagement_id=E2025-ABC1
```

View Tax Return attachments:
```http
GET /api/v1/section/tax_return/attachments?engagement_id=E2025-ABC1
```

View Accounting GL attachments:
```http
GET /api/v1/section/accounting_gl/attachments?engagement_id=E2025-ABC1
```

View HR Payroll attachments:
```http
GET /api/v1/section/hr_payroll/attachments?engagement_id=E2025-ABC1
```

**Response (Example - Audit Findings):**
```json
{
    "section": "audit_findings",
    "total_attachments": 8,
    "attachments": [
        {
            "extraction_id": 456,
            "evidence_title": "Bank Statement March 2025",
            "export_format": "excel",
            "export_file_url": ".../extraction_456.xlsx",
            "attached_to_finding": "F2025-001",
            "attachment_date": "2025-03-15",
            "extraction_type": "key_fields"
        },
        {
            "extraction_id": 457,
            "evidence_title": "GL Entry Report",
            "export_format": "word",
            "export_file_url": ".../extraction_457.docx",
            "attached_to_finding": "F2025-001",
            "attachment_date": "2025-03-15",
            "extraction_type": "tables"
        }
    ]
}
```

**Response (Example - Tax Return):**
```json
{
    "section": "tax_return",
    "total_attachments": 12,
    "attachments": [
        {
            "extraction_id": 457,
            "evidence_title": "Schedule C - Business Income",
            "export_format": "excel",
            "export_file_url": ".../extraction_457.xlsx",
            "attached_to_record": "TAX-2025-001",
            "attachment_date": "2025-03-15",
            "extraction_type": "key_fields"
        },
        {
            "extraction_id": 460,
            "evidence_title": "Schedule E - Rental Income",
            "export_format": "word",
            "export_file_url": ".../extraction_460.docx",
            "attached_to_record": "TAX-2025-001",
            "attachment_date": "2025-03-16",
            "extraction_type": "tables"
        }
    ]
}
```

---

## 5️⃣ COMPLETE EXAMPLE WORKFLOWS

### Workflow 1: Quick Bank Reconciliation

**Scenario:** Need to reconcile bank statement with GL

```
Step 1: Scan bank statement
  POST /evidence/scan-and-create
  Document Date: March 15, 2025
  Category: bank_reconciliation
  Status: DRAFT → APPROVED → POSTED

Step 2: Extract key fields
  POST /evidence/123/extract/using-template?template_name=bank_statement
  Extracts: Dates, amounts, balances, transactions
  Status: EXTRACTED → APPROVED

Step 3: Export to Excel
  POST /extraction/456/export
  Format: EXCEL
  Result: bank_statement_extract.xlsx

Step 4: Review & reconcile
  Open Excel file
  Compare with GL balances
  Add reconciliation notes

Step 5: Attach to finding
  POST /extraction/456/attach
  Section: audit_findings
  Finding: F2025-001 (Bank reconciliation)
  Result: Evidence attached to finding
```

### Workflow 2: Invoice Batch Processing

**Scenario:** Process 10 invoices for reconciliation

```
Step 1: Batch scan invoices
  Scan 10 invoice images
  Batch upload all at once
  Evidence IDs: 100-109

Step 2: Batch extract
  POST /evidence/batch-extract
  evidence_ids: [100-109]
  extraction_type: key_fields (using invoice template)
  Extracts all invoices together

Step 3: Review extractions
  GET /extraction/500-509/review
  Verify amounts, dates, vendors
  Approve 8, reject 2 (poor quality)

Step 4: Export approved extractions
  POST /extraction/500-507/export-with-template
  Format: EXCEL
  Template: invoice_analysis_template
  Result: invoice_summary.xlsx with all 8 invoices

Step 5: Attach to section
  POST /audit-finding/F2025-002/add-extracted-data
  extraction_ids: [500-507]
  Attachment: Complete invoice reconciliation package

Step 6: Send to client/management
  Share invoice_summary.xlsx
  Includes: All extracted data, totals, audit trail
```

### Workflow 3: Dual Date Analysis

**Scenario:** Identify documents uploaded late (document date vs upload date)

```
Step 1: Get evidence by document date
  GET /evidence/sorted/by-document-date?sort_order=asc
  Shows: Oldest documents first
  Timeline: Feb 1 → Mar 15

Step 2: Get evidence by upload date
  GET /evidence/sorted/by-upload-date?sort_order=asc
  Shows: Oldest uploads first
  Timeline: Feb 1 → Mar 15

Step 3: Compare dual views
  GET /evidence/sorted/dual-view
  Left: Document date order
  Right: Upload date order
  Identifies: Gaps in upload timeline

Step 4: Extract from backdated documents
  Find documents with large lag (uploaded weeks after document date)
  POST /evidence/123/extract
  extraction_type: metadata
  Captures: Why was upload delayed?

Step 5: Export metadata analysis
  POST /extraction/456/export
  Format: EXCEL
  Result: upload_timeline_analysis.xlsx
  Shows: Each document with dates and lag
```

---

## 6️⃣ DATABASE SCHEMA (Add to models.py)

```python
class ExtractedData(Base):
    __tablename__ = "extracted_data"
    
    id = Column(Integer, primary_key=True, index=True)
    evidence_id = Column(Integer, ForeignKey("document_evidence.id"), index=True)
    
    # Extraction metadata
    extraction_type = Column(String, index=True)  # full_text, key_fields, tables, etc.
    extracted_at = Column(DateTime, default=func.now(), index=True)
    extracted_by_user_id = Column(Integer, ForeignKey("users.id"))
    
    # Extracted content
    full_text = Column(Text)
    structured_data = Column(JSON)  # Key-value pairs
    tables = Column(JSON)  # Table data
    form_fields = Column(JSON)  # Form fields
    metadata = Column(JSON)  # Document metadata
    custom_fields = Column(JSON)  # Custom extraction
    
    # Approval workflow
    extraction_status = Column(String, default="pending", index=True)
    review_notes = Column(Text)
    approved_by_user_id = Column(Integer, ForeignKey("users.id"))
    approved_at = Column(DateTime)
    
    # Export tracking
    export_format = Column(String)  # excel, word, csv, json, pdf
    export_file_url = Column(String)
    exported_at = Column(DateTime)
    
    # Attachment tracking
    attached_to_section = Column(String, index=True)
    attached_to_record_id = Column(String)
    attached_at = Column(DateTime)


class ExtractionTemplate(Base):
    __tablename__ = "extraction_templates"
    
    id = Column(Integer, primary_key=True, index=True)
    template_name = Column(String, unique=True, index=True)
    description = Column(Text)
    
    # Template configuration
    extraction_type = Column(String)
    field_definitions = Column(JSON)  # Field specs to extract
    extraction_instructions = Column(Text)
    
    # Tracking
    created_at = Column(DateTime, default=func.now())
    created_by_user_id = Column(Integer, ForeignKey("users.id"))
    usage_count = Column(Integer, default=0)
```

---

## 7️⃣ DEPENDENCIES FOR EXPORT

Add to requirements.txt:

```
# Data extraction and export
openpyxl>=3.10.0  # Excel generation
python-docx>=0.8.11  # Word document generation
pandas>=2.0.0  # Data manipulation
pytesseract>=0.3.10  # OCR text extraction
pdf2image>=1.16.0  # PDF processing
reportlab>=4.0.0  # PDF generation

# Data utilities
numpy>=1.23.0  # Array operations
scikit-learn>=1.2.0  # ML for extraction confidence
```

---

## 8️⃣ IMPLEMENTATION PRIORITIES

### Phase 1: Dual Sorting (Easy - 1 day)
✅ Add document_date + created_at to sort options
✅ Implement all sorting endpoints
✅ Test with existing evidence

### Phase 2: Data Extraction (Medium - 3 days)
✅ Add ExtractedData model
✅ Implement full_text extraction
✅ Implement key_fields extraction
✅ Build extraction approval workflow

### Phase 3: Export (Medium - 3 days)
✅ Add Excel export (openpyxl)
✅ Add Word export (python-docx)
✅ Create formatting templates
✅ Implement export preview

### Phase 4: Attachment (Easy - 1 day)
✅ Link extractions to sections
✅ View attachments in sections
✅ Bulk attachment endpoint

### Phase 5: Templates & Utilities (Easy - 1 day)
✅ Create extraction templates
✅ Batch extraction
✅ Comparison tools

---

## 9️⃣ SECURITY CONSIDERATIONS

✅ **Access Control:**
- Only owner/manager can approve extractions
- Only approved data can be exported
- Attachment requires proper authorization

✅ **Data Protection:**
- Export files encrypted
- Temporary files cleaned up
- Access logged for audit

✅ **Audit Trail:**
- Track all extractions
- Log all approvals
- Record all exports
- Maintain attachment history

---

**Status: ✅ DESIGN COMPLETE - READY FOR IMPLEMENTATION**

**Next Steps:**
1. Review this guide with team
2. Approve feature priorities
3. Implement Phase by Phase
4. Test thoroughly
5. Deploy to production

