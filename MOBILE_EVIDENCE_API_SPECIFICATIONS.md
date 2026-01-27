# Mobile Evidence Enhanced - API Endpoint Specifications

## 📚 Complete API Reference

All endpoints support the same authentication as existing IFS Celeritas API (JWT Bearer token).

---

## 🔤 DUAL SORTING ENDPOINTS

### 1. Sort by Document Date

**Endpoint:**
```
GET /api/v1/evidence/sorted/by-document-date
```

**Authentication:** Required (JWT)

**Required Parameters:**
```json
{
    "engagement_id": "E2025-ABC1"
}
```

**Optional Parameters:**
```json
{
    "sort_order": "desc",  // "asc" or "desc"
    "limit": 50,           // Results per page
    "offset": 0,           // Pagination offset
    "date_from": "2025-01-01",  // Filter start date
    "date_to": "2025-03-31"     // Filter end date
}
```

**Response (200 OK):**
```json
{
    "success": true,
    "data": {
        "total_count": 25,
        "returned_count": 20,
        "sort_by": "document_date",
        "sort_order": "desc",
        "pagination": {
            "offset": 0,
            "limit": 50,
            "has_more": false
        },
        "evidence": [
            {
                "id": 150,
                "title": "Bank Statement March 2025",
                "category": "bank_reconciliation",
                "document_date": "2025-03-15",
                "created_at": "2025-03-15T14:30:00Z",
                "uploaded_by": "john.doe@firm.com",
                "approval_status": "approved",
                "days_since_document": 0,
                "days_in_system": 0,
                "extraction_status": "none",
                "file_size_mb": 2.5,
                "page_count": 2,
                "thumbnail_url": "/api/v1/evidence/150/thumbnail"
            },
            {
                "id": 148,
                "title": "Bank Statement February 2025",
                "category": "bank_reconciliation",
                "document_date": "2025-02-28",
                "created_at": "2025-03-10T10:15:00Z",
                "uploaded_by": "jane.smith@firm.com",
                "approval_status": "approved",
                "days_since_document": 15,
                "days_in_system": 5,
                "extraction_status": "none",
                "file_size_mb": 2.3,
                "page_count": 2,
                "thumbnail_url": "/api/v1/evidence/148/thumbnail"
            }
        ]
    }
}
```

**Error Responses:**
```json
// 404: Engagement not found
{
    "success": false,
    "error": "Engagement E2025-ABC1 not found",
    "status_code": 404
}

// 400: Invalid sort order
{
    "success": false,
    "error": "Invalid sort_order. Must be 'asc' or 'desc'",
    "status_code": 400
}
```

---

### 2. Sort by Upload Date

**Endpoint:**
```
GET /api/v1/evidence/sorted/by-upload-date
```

**Parameters:** Same as above

**Response:** Same structure, but sorted by `created_at` instead of `document_date`

**Unique Fields in Response:**
```json
{
    "evidence": [
        {
            "id": 150,
            "document_date": "2025-03-15",
            "created_at": "2025-03-15T14:30:00Z",
            "upload_lag_days": 0,  // Days between document date and upload
            "upload_gap_note": "Uploaded same day"
        }
    ]
}
```

---

### 3. Advanced Dual Sorting

**Endpoint:**
```
GET /api/v1/evidence/sorted/advanced
```

**Parameters:**
```json
{
    "engagement_id": "E2025-ABC1",
    "sort_by_primary": "document_date",    // OR "created_at"
    "sort_order_primary": "desc",           // "asc" or "desc"
    "sort_by_secondary": "created_at",      // OR "title"
    "sort_order_secondary": "desc",         // "asc" or "desc"
    "limit": 50,
    "offset": 0
}
```

**Response:** Same as above, but sorted by primary then secondary

---

### 4. Dual View (Both Sorts)

**Endpoint:**
```
GET /api/v1/evidence/sorted/dual-view
```

**Parameters:**
```json
{
    "engagement_id": "E2025-ABC1",
    "limit": 20
}
```

**Response:**
```json
{
    "success": true,
    "data": {
        "engagement_id": "E2025-ABC1",
        "by_document_date": [
            {
                "id": 150,
                "title": "Bank Statement March 2025",
                "document_date": "2025-03-15",
                "created_at": "2025-03-15T14:30:00Z"
            }
        ],
        "by_upload_date": [
            {
                "id": 150,
                "title": "Bank Statement March 2025",
                "document_date": "2025-03-15",
                "created_at": "2025-03-15T14:30:00Z"
            }
        ],
        "analysis": {
            "total_evidence": 25,
            "oldest_document_date": "2024-12-01",
            "newest_document_date": "2025-03-15",
            "oldest_upload_date": "2024-12-05",
            "newest_upload_date": "2025-03-15",
            "avg_upload_lag_days": 3.2,
            "max_upload_lag_days": 15,
            "documents_uploaded_late": 3  // > 5 days after document date
        }
    }
}
```

---

## 📋 DATA EXTRACTION ENDPOINTS

### 5. Extract Data from Evidence

**Endpoint:**
```
POST /api/v1/evidence/{evidence_id}/extract
```

**Parameters (in body):**
```json
{
    "extraction_type": "key_fields",  // full_text, key_fields, tables, form_data, metadata, custom
    "description": "Extract bank statement key fields",
    "use_template": false,
    "custom_fields": null,  // For extraction_type="custom"
    "confidence_threshold": 0.75,  // 0-1 (only return matches above this confidence)
    "include_source_info": true  // Include page/location info
}
```

**Response (200 OK):**
```json
{
    "success": true,
    "data": {
        "extraction_id": 456,
        "evidence_id": 150,
        "evidence_title": "Bank Statement March 2025",
        "extraction_type": "key_fields",
        "status": "extracted",  // pending_approval, approved, rejected, awaiting_review
        "extraction_time_ms": 2500,
        "confidence_score": 0.94,  // Overall extraction confidence
        "extracted_at": "2025-03-15T15:00:00Z",
        "extracted_by_user_id": 5,
        
        "key_fields": [
            {
                "field_name": "bank_name",
                "field_value": "ABC Bank",
                "confidence": 0.99,
                "data_type": "text",
                "source_page": 1,
                "source_coordinates": { "x": 100, "y": 50, "width": 150, "height": 20 }
            },
            {
                "field_name": "account_number",
                "field_value": "****5678",
                "confidence": 0.98,
                "data_type": "text",
                "source_page": 1
            },
            {
                "field_name": "statement_date",
                "field_value": "2025-03-15",
                "confidence": 0.97,
                "data_type": "date",
                "source_page": 1
            },
            {
                "field_name": "opening_balance",
                "field_value": "50000.00",
                "confidence": 0.96,
                "data_type": "amount",
                "source_page": 1
            },
            {
                "field_name": "closing_balance",
                "field_value": "52000.00",
                "confidence": 0.96,
                "data_type": "amount",
                "source_page": 2
            }
        ],
        
        "quality_metrics": {
            "document_quality": "excellent",
            "ocr_quality": "high",
            "field_completeness": 0.95,
            "data_readability": 0.98
        },
        
        "next_actions": [
            {
                "action": "review_extraction",
                "url": "/api/v1/extraction/456/review"
            },
            {
                "action": "approve_extraction",
                "url": "/api/v1/extraction/456/approve"
            },
            {
                "action": "reject_extraction",
                "url": "/api/v1/extraction/456/reject"
            }
        ]
    }
}
```

**Error Responses:**
```json
// 400: Evidence not found
{
    "success": false,
    "error": "Evidence with ID 150 not found",
    "status_code": 404
}

// 400: Invalid extraction type
{
    "success": false,
    "error": "Invalid extraction_type. Allowed: full_text, key_fields, tables, form_data, metadata, custom",
    "status_code": 400
}

// 400: Document quality too poor
{
    "success": false,
    "error": "Document quality insufficient for OCR extraction. Score: 0.45/1.0",
    "status_code": 400
}
```

---

### 6. Extract Using Predefined Template

**Endpoint:**
```
POST /api/v1/evidence/{evidence_id}/extract-with-template
```

**Parameters:**
```json
{
    "template_name": "bank_statement",  // bank_statement, invoice, receipt, check, contract, etc.
    "description": "Extract using standard template"
}
```

**Response:** Same as above, but uses template-specific field definitions

**Available Templates:**
```
bank_statement - Bank statements and reconciliations
invoice - Invoices and credit memos
receipt - Receipts and purchase orders
check - Check images
contract - Contracts and agreements
po_receipt - Purchase order receipts
expense_report - Expense reports
vendor_master - Vendor master data
customer_master - Customer master data
gl_listing - General ledger listings
trial_balance - Trial balance data
```

---

### 7. View Extraction Details

**Endpoint:**
```
GET /api/v1/extraction/{extraction_id}/review
```

**Response:**
```json
{
    "success": true,
    "data": {
        "extraction_id": 456,
        "evidence_id": 150,
        "evidence_title": "Bank Statement March 2025",
        "extracted_by": {
            "user_id": 5,
            "full_name": "John Doe",
            "email": "john.doe@firm.com"
        },
        "extraction_type": "key_fields",
        "status": "pending_approval",
        "extracted_at": "2025-03-15T15:00:00Z",
        
        "extracted_fields": [
            {
                "field_id": 1,
                "field_name": "bank_name",
                "field_value": "ABC Bank",
                "confidence": 0.99,
                "data_type": "text",
                "correction_status": "none",  // none, edited, flagged_for_manual
                "editable": true,
                "allow_manual_entry": true
            },
            {
                "field_id": 2,
                "field_name": "account_number",
                "field_value": "****5678",
                "confidence": 0.98,
                "data_type": "text",
                "correction_status": "none",
                "editable": true
            }
        ],
        
        "quality_check": {
            "overall_confidence": 0.96,
            "fields_with_low_confidence": [],
            "recommended_actions": ["Approve - all fields have high confidence"]
        },
        
        "actions": {
            "can_approve": true,
            "can_reject": true,
            "can_edit": true,
            "can_export": false  // Must approve first
        }
    }
}
```

---

### 8. Approve Extraction

**Endpoint:**
```
POST /api/v1/extraction/{extraction_id}/approve
```

**Parameters:**
```json
{
    "approval_notes": "Extracted values match bank statement, verified amounts",
    "approved_by_user_id": 5
}
```

**Response:**
```json
{
    "success": true,
    "data": {
        "extraction_id": 456,
        "status": "approved",
        "approved_by": "John Doe",
        "approved_at": "2025-03-15T15:30:00Z",
        "approval_notes": "Extracted values match bank statement...",
        "next_actions": [
            {
                "action": "export_to_excel",
                "url": "/api/v1/extraction/456/export?export_format=excel"
            },
            {
                "action": "export_to_word",
                "url": "/api/v1/extraction/456/export?export_format=word"
            },
            {
                "action": "attach_to_section",
                "url": "/api/v1/extraction/456/attach"
            }
        ]
    }
}
```

---

### 9. Reject & Correct Extraction

**Endpoint:**
```
POST /api/v1/extraction/{extraction_id}/reject
```

**Parameters:**
```json
{
    "rejection_reason": "Account number doesn't match our records, needs re-extraction",
    "flag_for_manual_entry": true  // User will manually re-enter
}
```

**Response:**
```json
{
    "success": true,
    "data": {
        "extraction_id": 456,
        "status": "rejected",
        "rejection_reason": "Account number doesn't match...",
        "next_actions": [
            {
                "action": "correct_values",
                "url": "/api/v1/extraction/456/correct"
            },
            {
                "action": "re_extract",
                "url": "/api/v1/evidence/150/extract"
            },
            {
                "action": "upload_new_document",
                "url": "/api/v1/evidence/scan-and-create"
            }
        ]
    }
}
```

---

### 10. Correct Extracted Values

**Endpoint:**
```
POST /api/v1/extraction/{extraction_id}/correct
```

**Parameters:**
```json
{
    "corrections": [
        {
            "field_name": "account_number",
            "original_value": "****5678",
            "corrected_value": "****5679",
            "correction_reason": "Typo in original OCR"
        },
        {
            "field_name": "closing_balance",
            "original_value": "52000.00",
            "corrected_value": "52000.50",
            "correction_reason": "OCR missed decimal cents"
        }
    ],
    "correction_notes": "Manual corrections made and verified against statement"
}
```

**Response:**
```json
{
    "success": true,
    "data": {
        "extraction_id": 456,
        "status": "corrected",
        "corrections_made": 2,
        "corrected_at": "2025-03-15T16:00:00Z",
        "original_values_preserved": true,  // Can audit trail back
        "audit_trail": [
            {
                "action": "extracted",
                "timestamp": "2025-03-15T15:00:00Z",
                "field": "account_number",
                "value": "****5678"
            },
            {
                "action": "corrected",
                "timestamp": "2025-03-15T16:00:00Z",
                "field": "account_number",
                "value": "****5679",
                "reason": "Typo in original OCR"
            }
        ],
        "next_actions": [
            {
                "action": "approve_corrections",
                "url": "/api/v1/extraction/456/approve"
            }
        ]
    }
}
```

---

## 📊 EXPORT ENDPOINTS

### 11. Export to Excel

**Endpoint:**
```
POST /api/v1/extraction/{extraction_id}/export
```

**Parameters:**
```json
{
    "export_format": "excel",  // "excel", "word", "csv", "json"
    "template_name": "default",  // "default", "audit_workpaper", "invoice_analysis", etc.
    "include_metadata": true,
    "include_source_evidence": true,
    "include_confidence_scores": true,
    "file_name": "bank_statement_extract.xlsx"  // Optional custom filename
}
```

**Response (200 OK):**
```json
{
    "success": true,
    "data": {
        "export_id": 789,
        "extraction_id": 456,
        "evidence_id": 150,
        "export_format": "excel",
        "status": "generated",
        "file_url": "/api/v1/extraction/456/export/789/download",
        "file_name": "bank_statement_extract.xlsx",
        "file_size_mb": 0.85,
        "created_at": "2025-03-15T16:15:00Z",
        "expires_at": "2025-03-29T16:15:00Z",  // 14 day expiry
        
        "excel_details": {
            "sheets": [
                {
                    "name": "Data",
                    "rows": 8,
                    "columns": 3,
                    "content": "Extracted field values"
                },
                {
                    "name": "Summary",
                    "rows": 12,
                    "columns": 2,
                    "content": "Key totals and metrics"
                },
                {
                    "name": "Metadata",
                    "rows": 10,
                    "columns": 2,
                    "content": "Document info and confidence"
                },
                {
                    "name": "Audit Trail",
                    "rows": 3,
                    "columns": 4,
                    "content": "Extraction and review history"
                }
            ],
            "formatting": {
                "header_formatting": "applied",
                "number_formatting": "applied",
                "formula_protection": "enabled"
            }
        },
        
        "next_actions": [
            {
                "action": "download_file",
                "url": "/api/v1/extraction/456/export/789/download"
            },
            {
                "action": "view_preview",
                "url": "/api/v1/extraction/456/export/789/preview"
            },
            {
                "action": "attach_to_section",
                "url": "/api/v1/extraction/456/attach?export_id=789"
            }
        ]
    }
}
```

---

### 12. Export to Word

**Endpoint:**
```
POST /api/v1/extraction/{extraction_id}/export
```

**Parameters:**
```json
{
    "export_format": "word",
    "template_name": "audit_workpaper",  // "audit_workpaper", "client_letter", "finding_support"
    "include_metadata": true,
    "include_source_image": true,
    "include_approval_section": true
}
```

**Response:** Same structure as Excel, but with Word-specific details

**Word Details:**
```json
{
    "word_details": {
        "sections": [
            {
                "name": "Title Page",
                "content": "Document title, extraction date, evidence reference"
            },
            {
                "name": "Executive Summary",
                "content": "Key findings, totals, verification status"
            },
            {
                "name": "Extracted Data",
                "content": "All fields with values and confidence"
            },
            {
                "name": "Audit Trail",
                "content": "Who, what, when history"
            },
            {
                "name": "Approval Section",
                "content": "Sign-off lines for reviewer"
            }
        ],
        "formatting": {
            "styles_applied": "professional",
            "page_breaks": "included",
            "headers_footers": "included"
        }
    }
}
```

---

### 13. Download Exported File

**Endpoint:**
```
GET /api/v1/extraction/{extraction_id}/export/{export_id}/download
```

**Response:**
```
Content-Type: application/vnd.openxmlformats-officedocument.spreadsheetml.sheet
Content-Disposition: attachment; filename="bank_statement_extract.xlsx"

[Binary file content]
```

**Error Responses:**
```json
{
    "success": false,
    "error": "Export file has expired (generated 15 days ago)",
    "status_code": 410  // 410 Gone
}
```

---

### 14. Preview Before Export

**Endpoint:**
```
GET /api/v1/extraction/{extraction_id}/export-preview?export_format=word
```

**Response:**
```json
{
    "success": true,
    "data": {
        "extraction_id": 456,
        "preview_format": "html",
        "preview_html": "<html>...formatted preview...</html>",
        "file_size_estimate_mb": 0.85,
        "expected_pages": 3,
        "quality_check": {
            "all_fields_present": true,
            "formatting_valid": true,
            "ready_to_export": true
        },
        "can_export": true
    }
}
```

---

## 🔗 ATTACHMENT ENDPOINTS

### 15. Attach Export to Service Section

**Endpoint:**
```
POST /api/v1/extraction/{extraction_id}/attach
```

**Description:**
Attach extracted data to any service section type (audit, tax, accounting, advisory, HR, compilation, etc.)

**Parameters:**
```json
{
    "export_id": 789,  // If exporting existing, or
    "export_format": "excel",  // If creating new export with attachment
    "attach_to_section": "audit_findings",  // Service section type - see supported types below
    "attach_to_record_id": "F2025-001",  // Finding/Record ID for the service section
    "attachment_notes": "Supporting evidence for cash discrepancy finding"
}
```

**Supported Section Types:**
- Audit: `audit_findings`, `audit_evidence`, `audit_workpapers`, `audit_communication`, `audit_management_letter`, `audit_risk_assessment`, `audit_quality_control`
- Tax: `tax_return`, `tax_workpapers`, `tax_compliance`, `tax_planning`, `tax_accruals`, `tax_intercompany`
- Accounting: `accounting_gl`, `accounting_accounts_payable`, `accounting_accounts_receivable`, `accounting_bank_reconciliation`, `accounting_journal_entries`, `accounting_accruals`
- Advisory: `advisory_strategy`, `advisory_operations`, `advisory_financial_analysis`, `advisory_valuations`, `advisory_special_projects`
- HR Services: `hr_payroll`, `hr_benefits`, `hr_compliance`, `hr_policies`, `hr_training`, `hr_performance`
- Compilation: `compilation_financial_statements`, `compilation_notes`, `compilation_disclosures`, `compilation_schedules`, `compilation_analysis`
- Other: `legal_matters`, `compliance_documentation`, `internal_controls`, `fraud_investigation`, `correspondence`, `other_services`

**Example Request - Audit:**
```json
{
    "export_id": 789,
    "attach_to_section": "audit_findings",
    "attach_to_record_id": "F2025-001",
    "attachment_notes": "Supporting evidence for cash discrepancy finding"
}
```

**Example Request - Tax:**
```json
{
    "export_id": 795,
    "attach_to_section": "tax_return",
    "attach_to_record_id": "TAX-2025-001",
    "attachment_notes": "Supporting schedules for Schedule C business income"
}
```

**Example Request - Accounting:**
```json
{
    "export_id": 800,
    "attach_to_section": "accounting_gl",
    "attach_to_record_id": "GL-2025-CASH",
    "attachment_notes": "Bank to GL reconciliation support"
}
```

**Example Request - HR Services:**
```json
{
    "export_id": 805,
    "attach_to_section": "hr_payroll",
    "attach_to_record_id": "HR-2025-PAYROLL-Q1",
    "attachment_notes": "Payroll register analysis and reconciliation"
}
```

**Response (Audit):**
```json
{
    "success": true,
    "data": {
        "attachment_id": 1234,
        "extraction_id": 456,
        "export_id": 789,
        "export_file_url": "/api/v1/extraction/456/export/789/download",
        "attached_to_section": "audit_findings",
        "attached_to_record_id": "F2025-001",
        "attachment_status": "attached",
        "attached_at": "2025-03-15T16:30:00Z",
        "attached_by_user": "john.doe@firm.com",
        "attachment_notes": "Supporting evidence for cash discrepancy finding",
        
        "attachment_visible_in": [
            {
                "location": "Audit Finding F2025-001",
                "url": "/api/v1/audit-findings/F2025-001"
            },
            {
                "location": "Evidence Library",
                "url": "/api/v1/evidence/sorted/by-document-date"
            },
            {
                "location": "Extraction History",
                "url": "/api/v1/extraction/456/attachments"
            }
        ]
    }
}
```

**Response (Tax):**
```json
{
    "success": true,
    "data": {
        "attachment_id": 1240,
        "extraction_id": 457,
        "export_id": 795,
        "export_file_url": "/api/v1/extraction/457/export/795/download",
        "attached_to_section": "tax_return",
        "attached_to_record_id": "TAX-2025-001",
        "attachment_status": "attached",
        "attached_at": "2025-03-15T16:45:00Z",
        "attached_by_user": "jane.smith@firm.com",
        "attachment_notes": "Supporting schedules for Schedule C business income",
        
        "attachment_visible_in": [
            {
                "location": "Tax Return TAX-2025-001",
                "url": "/api/v1/tax-returns/TAX-2025-001"
            },
            {
                "location": "Evidence Library",
                "url": "/api/v1/evidence/sorted/by-document-date"
            },
            {
                "location": "Extraction History",
                "url": "/api/v1/extraction/457/attachments"
            }
        ]
    }
}
```

**Response (Accounting):**
```json
{
    "success": true,
    "data": {
        "attachment_id": 1245,
        "extraction_id": 458,
        "export_id": 800,
        "export_file_url": "/api/v1/extraction/458/export/800/download",
        "attached_to_section": "accounting_gl",
        "attached_to_record_id": "GL-2025-CASH",
        "attachment_status": "attached",
        "attached_at": "2025-03-15T17:00:00Z",
        "attached_by_user": "bob.johnson@firm.com",
        "attachment_notes": "Bank to GL reconciliation support",
        
        "attachment_visible_in": [
            {
                "location": "GL Reconciliation GL-2025-CASH",
                "url": "/api/v1/accounting/gl/GL-2025-CASH"
            },
            {
                "location": "Evidence Library",
                "url": "/api/v1/evidence/sorted/by-document-date"
            },
            {
                "location": "Extraction History",
                "url": "/api/v1/extraction/458/attachments"
            }
        ]
    }
}
```

---

### 16. Bulk Attach Multiple Extractions to Service Section

**Endpoint:**
```
POST /api/v1/service-section/{section_type}/{record_id}/add-extracted-data
```

**Description:**
Attach multiple extracted data files to a single service section record in one operation.

**Examples:**
```
POST /api/v1/service-section/audit_findings/F2025-001/add-extracted-data
POST /api/v1/service-section/tax_return/TAX-2025-001/add-extracted-data
POST /api/v1/service-section/accounting_gl/GL-2025-CASH/add-extracted-data
POST /api/v1/service-section/hr_payroll/HR-2025-PAYROLL-Q1/add-extracted-data
```

**Parameters:**
```json
{
    "extraction_ids": [456, 457, 458],
    "attachment_notes": "Complete evidence package for section",
    "attach_as_single_package": true
}
```

**Response (Audit Finding):**
```json
{
    "success": true,
    "data": {
        "section_type": "audit_findings",
        "record_id": "F2025-001",
        "attachments_added": 3,
        "total_attachments_on_record": 5,
        "package_id": "PKG-2025-001",
        "attachments": [
            {
                "attachment_id": 1234,
                "extraction_id": 456,
                "evidence_title": "Bank Statement March 2025",
                "attached_at": "2025-03-15T16:30:00Z"
            },
            {
                "attachment_id": 1235,
                "extraction_id": 457,
                "evidence_title": "Bank Reconciliation Workpaper",
                "attached_at": "2025-03-15T16:30:00Z"
            },
            {
                "attachment_id": 1236,
                "extraction_id": 458,
                "evidence_title": "GL Analysis",
                "attached_at": "2025-03-15T16:30:00Z"
            }
        ]
    }
}
```

**Response (Tax Return):**
```json
{
    "success": true,
    "data": {
        "section_type": "tax_return",
        "record_id": "TAX-2025-001",
        "attachments_added": 3,
        "total_attachments_on_record": 8,
        "package_id": "PKG-TAX-2025-001",
        "attachments": [
            {
                "attachment_id": 1240,
                "extraction_id": 460,
                "evidence_title": "Schedule C - Business Income",
                "attached_at": "2025-03-15T17:15:00Z"
            },
            {
                "attachment_id": 1241,
                "extraction_id": 461,
                "evidence_title": "Schedule E - Rental Income",
                "attached_at": "2025-03-15T17:15:00Z"
            },
            {
                "attachment_id": 1242,
                "extraction_id": 462,
                "evidence_title": "Estimated Tax Payments",
                "attached_at": "2025-03-15T17:15:00Z"
            }
        ]
    }
}
```

**Response (Accounting GL):**
```json
{
    "success": true,
    "data": {
        "section_type": "accounting_gl",
        "record_id": "GL-2025-CASH",
        "attachments_added": 3,
        "total_attachments_on_record": 12,
        "package_id": "PKG-GL-2025-001",
        "attachments": [
            {
                "attachment_id": 1245,
                "extraction_id": 463,
                "evidence_title": "Bank Statement",
                "attached_at": "2025-03-15T17:30:00Z"
            },
            {
                "attachment_id": 1246,
                "extraction_id": 464,
                "evidence_title": "Bank Reconciliation",
                "attached_at": "2025-03-15T17:30:00Z"
            },
            {
                "attachment_id": 1247,
                "extraction_id": 465,
                "evidence_title": "Cash Count Details",
                "attached_at": "2025-03-15T17:30:00Z"
            }
        ]
    }
}
```

---

### 17. View Attachments in Service Section

**Endpoint:**
```
GET /api/v1/service-section/{section_type}/{record_id}/attachments
```

**Description:**
Retrieve all extracted data files attached to a specific service section record.

**Examples:**
```
GET /api/v1/service-section/audit_findings/F2025-001/attachments
GET /api/v1/service-section/tax_return/TAX-2025-001/attachments
GET /api/v1/service-section/accounting_gl/GL-2025-CASH/attachments
GET /api/v1/service-section/hr_payroll/HR-2025-PAYROLL-Q1/attachments
```

**Response (Audit Finding):**
```json
{
    "success": true,
    "data": {
        "section_type": "audit_findings",
        "record_id": "F2025-001",
        "record_title": "Cash Discrepancy of $5,000",
        "total_attachments": 3,
        "attachments": [
            {
                "attachment_id": 1234,
                "extraction_id": 456,
                "evidence_id": 150,
                "evidence_title": "Bank Statement March 2025",
                "export_format": "excel",
                "file_url": "/api/v1/extraction/456/export/789/download",
                "file_size_mb": 0.85,
                "attached_at": "2025-03-15T16:30:00Z",
                "attached_by": "john.doe@firm.com",
                "attachment_notes": "Supporting evidence for cash discrepancy"
            },
            {
                "attachment_id": 1235,
                "extraction_id": 457,
                "evidence_id": 151,
                "evidence_title": "Bank Reconciliation Workpaper",
                "export_format": "word",
                "file_url": "/api/v1/extraction/457/export/790/download",
                "file_size_mb": 1.2,
                "attached_at": "2025-03-15T16:30:00Z",
                "attached_by": "jane.smith@firm.com"
            },
            {
                "attachment_id": 1236,
                "extraction_id": 458,
                "evidence_id": 152,
                "evidence_title": "GL Analysis",
                "export_format": "excel",
                "file_url": "/api/v1/extraction/458/export/791/download",
                "file_size_mb": 0.65,
                "attached_at": "2025-03-15T16:30:00Z",
                "attached_by": "bob.johnson@firm.com"
            }
        ]
    }
}
```

**Response (Tax Return):**
```json
{
    "success": true,
    "data": {
        "section_type": "tax_return",
        "record_id": "TAX-2025-001",
        "record_title": "Individual Tax Return - John Smith",
        "total_attachments": 5,
        "attachments": [
            {
                "attachment_id": 1240,
                "extraction_id": 460,
                "evidence_id": 155,
                "evidence_title": "Schedule C - Business Income",
                "export_format": "excel",
                "file_url": "/api/v1/extraction/460/export/795/download",
                "file_size_mb": 0.45,
                "attached_at": "2025-03-15T17:15:00Z",
                "attached_by": "jane.smith@firm.com",
                "attachment_notes": "Business income schedules"
            },
            {
                "attachment_id": 1241,
                "extraction_id": 461,
                "evidence_id": 156,
                "evidence_title": "Schedule E - Rental Income",
                "export_format": "word",
                "file_url": "/api/v1/extraction/461/export/796/download",
                "file_size_mb": 0.75,
                "attached_at": "2025-03-15T17:15:00Z",
                "attached_by": "jane.smith@firm.com"
            },
            {
                "attachment_id": 1242,
                "extraction_id": 462,
                "evidence_id": 157,
                "evidence_title": "Estimated Tax Payments",
                "export_format": "excel",
                "file_url": "/api/v1/extraction/462/export/797/download",
                "file_size_mb": 0.35,
                "attached_at": "2025-03-15T17:15:00Z",
                "attached_by": "jane.smith@firm.com"
            },
            {
                "attachment_id": 1243,
                "extraction_id": 463,
                "evidence_id": 158,
                "evidence_title": "Capital Gains Distribution",
                "export_format": "word",
                "file_url": "/api/v1/extraction/463/export/798/download",
                "file_size_mb": 0.55,
                "attached_at": "2025-03-16T08:00:00Z",
                "attached_by": "jane.smith@firm.com"
            },
            {
                "attachment_id": 1244,
                "extraction_id": 464,
                "evidence_id": 159,
                "evidence_title": "Prior Year Carryforwards",
                "export_format": "excel",
                "file_url": "/api/v1/extraction/464/export/799/download",
                "file_size_mb": 0.25,
                "attached_at": "2025-03-16T08:00:00Z",
                "attached_by": "jane.smith@firm.com"
            }
        ]
    }
}
```

**Response (Accounting GL):**
```json
{
    "success": true,
    "data": {
        "section_type": "accounting_gl",
        "record_id": "GL-2025-CASH",
        "record_title": "Cash GL Account Reconciliation",
        "total_attachments": 4,
        "attachments": [
            {
                "attachment_id": 1245,
                "extraction_id": 465,
                "evidence_id": 160,
                "evidence_title": "Bank Statement",
                "export_format": "excel",
                "file_url": "/api/v1/extraction/465/export/800/download",
                "file_size_mb": 0.95,
                "attached_at": "2025-03-15T17:30:00Z",
                "attached_by": "bob.johnson@firm.com"
            },
            {
                "attachment_id": 1246,
                "extraction_id": 466,
                "evidence_id": 161,
                "evidence_title": "Bank Reconciliation",
                "export_format": "word",
                "file_url": "/api/v1/extraction/466/export/801/download",
                "file_size_mb": 1.15,
                "attached_at": "2025-03-15T17:30:00Z",
                "attached_by": "bob.johnson@firm.com"
            },
            {
                "attachment_id": 1247,
                "extraction_id": 467,
                "evidence_id": 162,
                "evidence_title": "Cash Count Details",
                "export_format": "excel",
                "file_url": "/api/v1/extraction/467/export/802/download",
                "file_size_mb": 0.55,
                "attached_at": "2025-03-15T17:30:00Z",
                "attached_by": "bob.johnson@firm.com"
            },
            {
                "attachment_id": 1248,
                "extraction_id": 468,
                "evidence_id": 163,
                "evidence_title": "Outstanding Checks",
                "export_format": "excel",
                "file_url": "/api/v1/extraction/468/export/803/download",
                "file_size_mb": 0.35,
                "attached_at": "2025-03-16T09:00:00Z",
                "attached_by": "bob.johnson@firm.com"
            }
        ]
    }
}
```

---

## 📈 BATCH OPERATIONS

### 18. Batch Extract from Multiple Evidence

**Endpoint:**
```
POST /api/v1/evidence/batch-extract
```

**Parameters:**
```json
{
    "evidence_ids": [150, 151, 152],
    "extraction_type": "key_fields",
    "use_template": "bank_statement",
    "background_process": true,  // Process async, notify when done
    "notification_email": "john.doe@firm.com",
    "description": "Extract all bank statements for March"
}
```

**Response:**
```
```json
{
    "success": true,
    "data": {
        "batch_id": "BATCH-2025-001",
        "evidence_count": 3,
        "status": "processing",
        "extraction_type": "key_fields",
        "progress": {
            "completed": 0,
            "pending": 3,
            "failed": 0,
            "total": 3
        },
        "estimated_completion_minutes": 5,
        "created_at": "2025-03-15T16:45:00Z",
        "status_check_url": "/api/v1/batch-extract/BATCH-2025-001/status",
        "cancel_url": "/api/v1/batch-extract/BATCH-2025-001/cancel"
    }
}
```

---

### 19. Get Batch Status

**Endpoint:**
```
GET /api/v1/batch-extract/{batch_id}/status
```

**Response:**
```json
{
    "success": true,
    "data": {
        "batch_id": "BATCH-2025-001",
        "status": "completed",
        "total_evidence": 3,
        "completed_extractions": 3,
        "failed_extractions": 0,
        "results": [
            {
                "evidence_id": 150,
                "evidence_title": "Bank Statement March 2025",
                "extraction_status": "success",
                "extraction_id": 456,
                "fields_extracted": 8,
                "confidence": 0.96
            },
            {
                "evidence_id": 151,
                "evidence_title": "Bank Statement February 2025",
                "extraction_status": "success",
                "extraction_id": 457,
                "fields_extracted": 8,
                "confidence": 0.94
            },
            {
                "evidence_id": 152,
                "evidence_title": "Bank Statement January 2025",
                "extraction_status": "success",
                "extraction_id": 458,
                "fields_extracted": 7,
                "confidence": 0.89
            }
        ],
        "completed_at": "2025-03-15T16:50:00Z",
        "next_actions": [
            {
                "action": "review_extractions",
                "url": "/api/v1/extraction/456/review"
            },
            {
                "action": "bulk_export",
                "url": "/api/v1/batch-extract/BATCH-2025-001/export?export_format=excel"
            },
            {
                "action": "bulk_attach",
                "url": "/api/v1/batch-extract/BATCH-2025-001/attach"
            }
        ]
    }
}
```

---

### 20. Batch Export

**Endpoint:**
```
POST /api/v1/batch-extract/{batch_id}/export
```

**Parameters:**
```json
{
    "export_format": "excel",
    "combine_into_single_file": true,  // Or separate file per extraction
    "include_all_extractions": true,  // Or specify extraction_ids
    "file_name": "march_bank_statements_export.xlsx"
}
```

**Response:**
```json
{
    "success": true,
    "data": {
        "batch_id": "BATCH-2025-001",
        "export_count": 1,  // 1 combined file
        "export_file_url": "/api/v1/batch-extract/BATCH-2025-001/export/download",
        "file_name": "march_bank_statements_export.xlsx",
        "file_size_mb": 2.5,
        "sheets_created": 3,  // One per extraction
        "created_at": "2025-03-15T16:55:00Z"
    }
}
```

---

## 📋 EXTRACTION TEMPLATE ENDPOINTS

### 21. Create Custom Template

**Endpoint:**
```
POST /api/v1/extraction-templates
```

**Parameters:**
```json
{
    "template_name": "my_invoice_template",
    "description": "Custom invoice extraction for our company",
    "category": "invoice",
    "extraction_type": "key_fields",
    "fields_to_extract": [
        {
            "field_name": "invoice_number",
            "pattern_or_label": "Invoice #",
            "data_type": "text",
            "required": true
        },
        {
            "field_name": "invoice_date",
            "pattern_or_label": "Date",
            "data_type": "date",
            "required": true,
            "date_format": "MM/DD/YYYY"
        },
        {
            "field_name": "total_amount",
            "pattern_or_label": "Total",
            "data_type": "amount",
            "required": true
        }
    ],
    "extraction_instructions": "Look for invoice number in top right, date below invoice number, total at bottom of invoice"
}
```

**Response:**
```json
{
    "success": true,
    "data": {
        "template_id": 10,
        "template_name": "my_invoice_template",
        "category": "invoice",
        "field_count": 3,
        "created_at": "2025-03-15T17:00:00Z",
        "created_by": "john.doe@firm.com",
        "status": "active",
        "usage_count": 0,
        "use_url": "/api/v1/evidence/extract-with-template?template_name=my_invoice_template"
    }
}
```

---

### 22. List Available Templates

**Endpoint:**
```
GET /api/v1/extraction-templates
```

**Optional Parameters:**
```json
{
    "category": "invoice",  // Filter by category
    "show_system_templates": true,
    "show_custom_templates": true,
    "limit": 50
}
```

**Response:**
```json
{
    "success": true,
    "data": {
        "total_templates": 15,
        "system_templates": 10,
        "custom_templates": 5,
        "templates": [
            {
                "template_id": 1,
                "template_name": "bank_statement",
                "category": "bank",
                "extraction_type": "key_fields",
                "field_count": 8,
                "is_system_template": true,
                "usage_count": 125
            },
            {
                "template_id": 10,
                "template_name": "my_invoice_template",
                "category": "invoice",
                "extraction_type": "key_fields",
                "field_count": 3,
                "is_system_template": false,
                "created_by": "john.doe@firm.com",
                "usage_count": 5
            }
        ]
    }
}
```

---

## ✅ ERROR HANDLING

All endpoints return standard error format:

```json
{
    "success": false,
    "error": "Descriptive error message",
    "error_code": "ERROR_CODE",
    "status_code": 400,
    "details": {
        "field": "field_name",
        "issue": "Additional context"
    }
}
```

**Common Error Codes:**
```
400 - BAD_REQUEST: Invalid parameters
401 - UNAUTHORIZED: Missing or invalid JWT
403 - FORBIDDEN: Insufficient permissions
404 - NOT_FOUND: Resource not found
409 - CONFLICT: Resource already exists / State conflict
422 - UNPROCESSABLE_ENTITY: Validation failed
500 - INTERNAL_ERROR: Server error
```

---

## 🔐 AUTHENTICATION & PERMISSIONS

All endpoints require:
- Valid JWT token in Authorization header
- User must have appropriate role/permissions for operation

**Required Roles by Operation:**
```
Extract Data:
  - Minimum: Associate (can initiate)
  - Reviews: Manager, Partner, Senior Associate

Approve Extraction:
  - Minimum: Manager, Partner
  - Cannot approve own extraction

Export:
  - Minimum: Associate (owner only)
  - Manager/Partner can export any

Attach to Section:
  - Minimum: Manager, Partner
  - Requires engagement access

Create Template:
  - Admin, Manager level only
```

---

**Status: ✅ API SPECIFICATIONS COMPLETE**

**Next: Implement endpoints using these specifications**

