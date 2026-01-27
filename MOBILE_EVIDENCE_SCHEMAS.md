# Mobile Evidence Enhanced - Pydantic Schema Specifications

All schemas should be added to `schemas.py`

---

## 📋 EXTRACTION DATA SCHEMAS

### 1. Extraction Field Schema

```python
class ExtractionField(BaseModel):
    """Single extracted field with metadata"""
    field_id: Optional[int] = None
    field_name: str  # e.g., "bank_name", "invoice_amount"
    field_value: str
    data_type: str  # "text", "number", "date", "amount", "percentage"
    confidence: float = Field(..., ge=0, le=1)  # 0-1 confidence score
    source_page: Optional[int] = None  # Which page extracted from
    source_coordinates: Optional[dict] = None  # {"x": int, "y": int, "width": int, "height": int}
    correction_status: str = "none"  # "none", "edited", "flagged"
    
    class Config:
        from_attributes = True
```

### 2. Extraction Create Schema

```python
class ExtractionCreate(BaseModel):
    """Request to extract data from evidence"""
    extraction_type: str  # "full_text", "key_fields", "tables", "form_data", "metadata", "custom"
    description: Optional[str] = None
    use_template: bool = False
    template_name: Optional[str] = None
    custom_fields: Optional[List[str]] = None  # For extraction_type="custom"
    confidence_threshold: float = Field(0.75, ge=0, le=1)
    include_source_info: bool = True
    
    class Config:
        json_schema_extra = {
            "example": {
                "extraction_type": "key_fields",
                "description": "Extract bank statement details",
                "use_template": True,
                "template_name": "bank_statement",
                "confidence_threshold": 0.75,
                "include_source_info": True
            }
        }
```

### 3. Extraction Response Schema

```python
class QualityMetrics(BaseModel):
    """Document quality assessment"""
    document_quality: str  # "excellent", "good", "fair", "poor"
    ocr_quality: str  # "high", "medium", "low"
    field_completeness: float = Field(..., ge=0, le=1)  # % of fields found
    data_readability: float = Field(..., ge=0, le=1)  # % readable
    
    class Config:
        from_attributes = True

class ExtractionOut(BaseModel):
    """Extracted data from evidence"""
    extraction_id: int
    evidence_id: int
    evidence_title: str
    extraction_type: str
    status: str  # "extracted", "pending_approval", "approved", "rejected", "corrected"
    extraction_time_ms: int
    confidence_score: float = Field(..., ge=0, le=1)
    extracted_at: datetime
    extracted_by_user_id: int
    
    # Extracted content (varies by extraction_type)
    full_text: Optional[str] = None
    key_fields: Optional[List[ExtractionField]] = None
    tables: Optional[List[dict]] = None
    form_fields: Optional[dict] = None
    metadata: Optional[dict] = None
    
    quality_metrics: Optional[QualityMetrics] = None
    
    next_actions: Optional[List[dict]] = None
    
    class Config:
        from_attributes = True
        json_schema_extra = {
            "example": {
                "extraction_id": 456,
                "evidence_id": 150,
                "evidence_title": "Bank Statement March 2025",
                "extraction_type": "key_fields",
                "status": "extracted",
                "confidence_score": 0.94,
                "key_fields": [
                    {
                        "field_name": "bank_name",
                        "field_value": "ABC Bank",
                        "confidence": 0.99
                    }
                ]
            }
        }
```

### 4. Extraction Review Schema

```python
class ExtractionFieldForReview(BaseModel):
    """Field for review/approval"""
    field_id: int
    field_name: str
    field_value: str
    confidence: float
    data_type: str
    correction_status: str
    editable: bool = True
    allow_manual_entry: bool = True
    
    class Config:
        from_attributes = True

class ExtractionReviewRequest(BaseModel):
    """Get extraction for review"""
    include_quality_check: bool = True
    include_confidence_scores: bool = True
    include_source_info: bool = True
    
    class Config:
        json_schema_extra = {
            "example": {
                "include_quality_check": True,
                "include_confidence_scores": True,
                "include_source_info": True
            }
        }

class ExtractionReviewResponse(BaseModel):
    """Extraction ready for review"""
    extraction_id: int
    evidence_id: int
    evidence_title: str
    extracted_by: dict  # {"user_id": int, "full_name": str, "email": str}
    extraction_type: str
    status: str
    extracted_at: datetime
    extracted_fields: List[ExtractionFieldForReview]
    
    quality_check: dict  # {"overall_confidence": float, "fields_with_low_confidence": List[str]}
    
    actions: dict  # {"can_approve": bool, "can_reject": bool, "can_edit": bool, "can_export": bool}
    
    class Config:
        from_attributes = True
```

### 5. Approval/Rejection Schemas

```python
class ExtractionApprove(BaseModel):
    """Approve extracted data"""
    approval_notes: Optional[str] = Field(None, max_length=500)
    approved_by_user_id: Optional[int] = None  # If not using JWT context
    
    class Config:
        json_schema_extra = {
            "example": {
                "approval_notes": "Verified amounts match bank statement"
            }
        }

class ExtractionReject(BaseModel):
    """Reject extracted data"""
    rejection_reason: str = Field(..., max_length=500)
    flag_for_manual_entry: bool = False
    
    class Config:
        json_schema_extra = {
            "example": {
                "rejection_reason": "Account number doesn't match records",
                "flag_for_manual_entry": True
            }
        }

class ExtractionCorrection(BaseModel):
    """Individual field correction"""
    field_name: str
    original_value: str
    corrected_value: str
    correction_reason: str = Field(..., max_length=200)
    
    class Config:
        from_attributes = True

class ExtractionCorrectRequest(BaseModel):
    """Correct extracted values"""
    corrections: List[ExtractionCorrection]
    correction_notes: Optional[str] = Field(None, max_length=500)
    
    class Config:
        json_schema_extra = {
            "example": {
                "corrections": [
                    {
                        "field_name": "account_number",
                        "original_value": "****5678",
                        "corrected_value": "****5679",
                        "correction_reason": "OCR typo"
                    }
                ],
                "correction_notes": "Manual verification done"
            }
        }

class ExtractionStatusUpdate(BaseModel):
    """Generic status update response"""
    extraction_id: int
    status: str
    updated_at: datetime
    next_actions: Optional[List[dict]] = None
    
    class Config:
        from_attributes = True
```

---

## 📊 EXPORT SCHEMAS

### 6. Export Request Schema

```python
class ExportRequest(BaseModel):
    """Request to export extracted data"""
    export_format: str = Field(..., pattern="^(excel|word|csv|json|pdf)$")
    template_name: str = "default"  # Template for formatting
    include_metadata: bool = True
    include_source_evidence: bool = True
    include_confidence_scores: bool = True
    include_approval_section: bool = True  # For Word only
    file_name: Optional[str] = None  # Custom filename
    
    class Config:
        json_schema_extra = {
            "example": {
                "export_format": "excel",
                "template_name": "default",
                "include_metadata": True,
                "include_source_evidence": True,
                "file_name": "bank_statement_extract.xlsx"
            }
        }

class ExcelExportDetails(BaseModel):
    """Excel export specifications"""
    sheets: List[dict]  # List of sheet info
    formatting: dict  # {"header_formatting": bool, "number_formatting": bool}
    
    class Config:
        from_attributes = True

class WordExportDetails(BaseModel):
    """Word export specifications"""
    sections: List[dict]  # List of section info
    formatting: dict  # {"styles_applied": str, "page_breaks": bool}
    
    class Config:
        from_attributes = True

class ExportResponse(BaseModel):
    """Export created successfully"""
    export_id: int
    extraction_id: int
    evidence_id: int
    export_format: str
    status: str  # "generated", "failed"
    file_url: str  # Download URL
    file_name: str
    file_size_mb: float
    created_at: datetime
    expires_at: datetime
    
    excel_details: Optional[ExcelExportDetails] = None
    word_details: Optional[WordExportDetails] = None
    
    next_actions: Optional[List[dict]] = None
    
    class Config:
        from_attributes = True
        json_schema_extra = {
            "example": {
                "export_id": 789,
                "extraction_id": 456,
                "evidence_id": 150,
                "export_format": "excel",
                "status": "generated",
                "file_url": "/api/v1/extraction/456/export/789/download",
                "file_name": "bank_statement_extract.xlsx",
                "file_size_mb": 0.85,
                "created_at": "2025-03-15T16:15:00Z",
                "expires_at": "2025-03-29T16:15:00Z"
            }
        }

class ExportPreview(BaseModel):
    """Preview of export before finalizing"""
    extraction_id: int
    preview_format: str  # "html"
    preview_html: str  # HTML content
    file_size_estimate_mb: float
    expected_pages: int
    quality_check: dict  # {"all_fields_present": bool, "formatting_valid": bool}
    can_export: bool
    
    class Config:
        from_attributes = True
```

---

## 🔗 ATTACHMENT SCHEMAS

### 7. Attachment Schemas

```python
class AttachmentRequest(BaseModel):
    """Attach export to any service section type"""
    export_id: int
    attach_to_section: str  # Service section type
    attach_to_record_id: str  # Finding/Record ID for the service section
    attachment_notes: Optional[str] = Field(None, max_length=500)
    
    class Config:
        json_schema_extra = {
            "examples": {
                "audit_finding": {
                    "export_id": 789,
                    "attach_to_section": "audit_findings",
                    "attach_to_record_id": "F2025-001",
                    "attachment_notes": "Supporting evidence for cash discrepancy"
                },
                "tax_return": {
                    "export_id": 795,
                    "attach_to_section": "tax_return",
                    "attach_to_record_id": "TAX-2025-001",
                    "attachment_notes": "Supporting schedules for Schedule C"
                },
                "accounting_gl": {
                    "export_id": 800,
                    "attach_to_section": "accounting_gl",
                    "attach_to_record_id": "GL-2025-CASH",
                    "attachment_notes": "Bank to GL reconciliation support"
                },
                "hr_payroll": {
                    "export_id": 805,
                    "attach_to_section": "hr_payroll",
                    "attach_to_record_id": "HR-2025-PAYROLL-Q1",
                    "attachment_notes": "Payroll analysis and reconciliation"
                },
                "advisory_strategy": {
                    "export_id": 810,
                    "attach_to_section": "advisory_strategy",
                    "attach_to_record_id": "ADV-2025-STRAT-001",
                    "attachment_notes": "Strategic recommendations"
                },
                "compilation_notes": {
                    "export_id": 815,
                    "attach_to_section": "compilation_notes",
                    "attach_to_record_id": "COMP-2025-001",
                    "attachment_notes": "Note disclosures"
                }
            }
        }

class AttachmentLocation(BaseModel):
    """Where attachment is visible"""
    location: str
    url: str
    
    class Config:
        from_attributes = True

class AttachmentResponse(BaseModel):
    """Attachment successful"""
    attachment_id: int
    extraction_id: int
    export_id: int
    export_file_url: str
    attached_to_section: str
    attached_to_record_id: str
    attachment_status: str  # "attached"
    attached_at: datetime
    attached_by_user: str
    attachment_notes: Optional[str] = None
    
    attachment_visible_in: List[AttachmentLocation]
    
    class Config:
        from_attributes = True
        json_schema_extra = {
            "examples": {
                "audit": {
                    "attachment_id": 1234,
                    "extraction_id": 456,
                    "export_id": 789,
                    "attached_to_section": "audit_findings",
                    "attached_to_record_id": "F2025-001",
                    "attachment_status": "attached",
                    "attached_at": "2025-03-15T16:30:00Z"
                },
                "tax": {
                    "attachment_id": 1240,
                    "extraction_id": 460,
                    "export_id": 795,
                    "attached_to_section": "tax_return",
                    "attached_to_record_id": "TAX-2025-001",
                    "attachment_status": "attached",
                    "attached_at": "2025-03-15T16:45:00Z"
                },
                "accounting": {
                    "attachment_id": 1245,
                    "extraction_id": 465,
                    "export_id": 800,
                    "attached_to_section": "accounting_gl",
                    "attached_to_record_id": "GL-2025-CASH",
                    "attachment_status": "attached",
                    "attached_at": "2025-03-15T17:00:00Z"
                }
            }
        }

class BulkAttachmentRequest(BaseModel):
    """Attach multiple extractions to a service section"""
    extraction_ids: List[int]
    attachment_notes: Optional[str] = Field(None, max_length=500)
    attach_as_single_package: bool = True
    
    class Config:
        json_schema_extra = {
            "examples": {
                "audit": {
                    "extraction_ids": [456, 457, 458],
                    "attachment_notes": "Complete evidence package",
                    "attach_as_single_package": True
                },
                "tax": {
                    "extraction_ids": [460, 461, 462],
                    "attachment_notes": "All tax return supporting schedules",
                    "attach_as_single_package": True
                },
                "accounting": {
                    "extraction_ids": [463, 464, 465],
                    "attachment_notes": "Complete GL reconciliation package",
                    "attach_as_single_package": True
                }
            }
        }

class BulkAttachmentResponse(BaseModel):
    """Multiple attachments created"""
    section_type: str
    record_id: str
    attachments_added: int
    total_attachments_on_record: int
    package_id: Optional[str] = None
    attachments: List[dict]
    
    class Config:
        from_attributes = True

class SectionAttachmentsResponse(BaseModel):
    """All attachments in a service section"""
    section_type: str
    record_id: str
    record_title: str
    total_attachments: int
    
    attachments: List[dict]  # Contains: attachment_id, extraction_id, evidence_title, file_url, etc.
    
    class Config:
        from_attributes = True

# Service Type Constants - All Supported Attachment Sections
SUPPORTED_SERVICE_SECTIONS = {
    # Audit Services (7 types)
    "audit_findings": "Link to specific audit finding",
    "audit_evidence": "Add to audit evidence library",
    "audit_workpapers": "Add to audit working papers",
    "audit_communication": "Include in audit client letters",
    "audit_management_letter": "Items for management letter",
    "audit_risk_assessment": "Risk assessment documentation",
    "audit_quality_control": "Quality control review files",
    
    # Tax Services (6 types)
    "tax_return": "Attach to tax return preparation",
    "tax_workpapers": "Tax working papers and calculations",
    "tax_compliance": "Tax compliance documentation",
    "tax_planning": "Tax planning and strategy memos",
    "tax_accruals": "Tax accrual workpapers",
    "tax_intercompany": "Intercompany transaction documentation",
    
    # Accounting Services (6 types)
    "accounting_gl": "General ledger reconciliations",
    "accounting_accounts_payable": "AP aging and support",
    "accounting_accounts_receivable": "AR aging and analysis",
    "accounting_bank_reconciliation": "Bank reconciliation details",
    "accounting_journal_entries": "Journal entry support",
    "accounting_accruals": "Accrual calculation workpapers",
    
    # Advisory Services (5 types)
    "advisory_strategy": "Strategic planning documentation",
    "advisory_operations": "Operational analysis workpapers",
    "advisory_financial_analysis": "Financial analysis support",
    "advisory_valuations": "Valuation documentation",
    "advisory_special_projects": "Special project files",
    
    # HR Services (6 types)
    "hr_payroll": "Payroll analysis and reconciliation",
    "hr_benefits": "Benefits documentation",
    "hr_compliance": "HR compliance files",
    "hr_policies": "Policy and procedure documentation",
    "hr_training": "Training records and materials",
    "hr_performance": "Performance evaluation support",
    
    # Compilation Services (5 types)
    "compilation_financial_statements": "FS preparation workpapers",
    "compilation_notes": "Note to financial statements",
    "compilation_disclosures": "Required disclosures support",
    "compilation_schedules": "Supporting schedules",
    "compilation_analysis": "Analytical procedures",
    
    # Other Services (6 types)
    "legal_matters": "Legal matter documentation",
    "compliance_documentation": "Regulatory compliance files",
    "internal_controls": "Internal control testing",
    "fraud_investigation": "Fraud investigation files",
    "correspondence": "Client/internal correspondence",
    "other_services": "Miscellaneous service files"
}
```

---

## 📋 TEMPLATE SCHEMAS

### 8. Template Schemas

```python
class TemplateField(BaseModel):
    """Field definition in extraction template"""
    field_name: str
    pattern_or_label: str  # Regex pattern or UI label
    data_type: str = Field(..., pattern="^(text|number|date|amount|percentage)$")
    required: bool = False
    date_format: Optional[str] = None  # For date fields
    validation_regex: Optional[str] = None  # For validation
    
    class Config:
        json_schema_extra = {
            "example": {
                "field_name": "invoice_number",
                "pattern_or_label": "Invoice #",
                "data_type": "text",
                "required": True
            }
        }

class ExtractionTemplateCreate(BaseModel):
    """Create extraction template"""
    template_name: str = Field(..., min_length=3, max_length=50)
    description: Optional[str] = Field(None, max_length=500)
    category: str  # "invoice", "receipt", "bank_statement", "contract", etc.
    extraction_type: str  # "key_fields", "tables", "form_data", etc.
    fields_to_extract: List[TemplateField]
    extraction_instructions: Optional[str] = Field(None, max_length=1000)
    
    class Config:
        json_schema_extra = {
            "example": {
                "template_name": "my_invoice_template",
                "description": "Custom invoice extraction",
                "category": "invoice",
                "extraction_type": "key_fields",
                "fields_to_extract": [
                    {
                        "field_name": "invoice_number",
                        "pattern_or_label": "Invoice #",
                        "data_type": "text",
                        "required": True
                    }
                ],
                "extraction_instructions": "Look for invoice number in top right"
            }
        }

class ExtractionTemplateOut(ExtractionTemplateCreate):
    """Template response"""
    template_id: int
    is_system_template: bool = False
    created_by: Optional[str] = None
    created_at: datetime
    updated_at: Optional[datetime] = None
    usage_count: int = 0
    status: str = "active"  # "active", "inactive"
    use_url: str
    
    class Config:
        from_attributes = True
        json_schema_extra = {
            "example": {
                "template_id": 10,
                "template_name": "my_invoice_template",
                "category": "invoice",
                "created_at": "2025-03-15T17:00:00Z",
                "is_system_template": False,
                "usage_count": 5,
                "status": "active",
                "use_url": "/api/v1/evidence/extract-with-template?template_name=my_invoice_template"
            }
        }

class TemplateListResponse(BaseModel):
    """List of templates"""
    total_templates: int
    system_templates: int
    custom_templates: int
    templates: List[ExtractionTemplateOut]
    
    class Config:
        from_attributes = True
```

---

## ⚙️ BATCH OPERATION SCHEMAS

### 9. Batch Extraction Schemas

```python
class BatchExtractionCreate(BaseModel):
    """Request batch extraction"""
    evidence_ids: List[int] = Field(..., min_items=1, max_items=100)
    extraction_type: str
    use_template: bool = False
    template_name: Optional[str] = None
    background_process: bool = True  # Process async
    notification_email: Optional[str] = None
    description: Optional[str] = None
    
    class Config:
        json_schema_extra = {
            "example": {
                "evidence_ids": [150, 151, 152],
                "extraction_type": "key_fields",
                "use_template": True,
                "template_name": "bank_statement",
                "background_process": True,
                "description": "Extract all March bank statements"
            }
        }

class BatchProgress(BaseModel):
    """Batch operation progress"""
    completed: int
    pending: int
    failed: int
    total: int
    
    class Config:
        from_attributes = True

class BatchExtractionResponse(BaseModel):
    """Batch extraction started"""
    batch_id: str  # "BATCH-2025-001"
    evidence_count: int
    status: str  # "processing", "completed", "failed"
    extraction_type: str
    progress: BatchProgress
    estimated_completion_minutes: int
    created_at: datetime
    status_check_url: str
    cancel_url: str
    
    class Config:
        from_attributes = True
        json_schema_extra = {
            "example": {
                "batch_id": "BATCH-2025-001",
                "evidence_count": 3,
                "status": "processing",
                "progress": {
                    "completed": 0,
                    "pending": 3,
                    "failed": 0,
                    "total": 3
                },
                "estimated_completion_minutes": 5
            }
        }

class IndividualBatchResult(BaseModel):
    """Single extraction result in batch"""
    evidence_id: int
    evidence_title: str
    extraction_status: str  # "success", "failed"
    extraction_id: Optional[int] = None
    fields_extracted: Optional[int] = None
    confidence: Optional[float] = None
    error_message: Optional[str] = None
    
    class Config:
        from_attributes = True

class BatchExtractionStatus(BaseModel):
    """Batch status and results"""
    batch_id: str
    status: str  # "processing", "completed", "failed", "cancelled"
    total_evidence: int
    completed_extractions: int
    failed_extractions: int
    results: List[IndividualBatchResult]
    completed_at: Optional[datetime] = None
    next_actions: Optional[List[dict]] = None
    
    class Config:
        from_attributes = True
        json_schema_extra = {
            "example": {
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
                    }
                ]
            }
        }

class BatchExportRequest(BaseModel):
    """Export batch results"""
    export_format: str = Field(..., pattern="^(excel|word)$")
    combine_into_single_file: bool = True
    include_all_extractions: bool = True
    extraction_ids: Optional[List[int]] = None
    file_name: Optional[str] = None
    
    class Config:
        json_schema_extra = {
            "example": {
                "export_format": "excel",
                "combine_into_single_file": True,
                "include_all_extractions": True,
                "file_name": "march_bank_statements.xlsx"
            }
        }

class BatchExportResponse(BaseModel):
    """Batch export created"""
    batch_id: str
    export_count: int
    export_file_url: str
    file_name: str
    file_size_mb: float
    sheets_created: int
    created_at: datetime
    
    class Config:
        from_attributes = True
```

---

## 🔐 SORTING SCHEMAS

### 10. Sort/Filter Schemas

```python
class SortOptions(BaseModel):
    """Sorting configuration"""
    engagement_id: str
    sort_order: str = Field("desc", pattern="^(asc|desc)$")
    limit: int = Field(50, ge=1, le=100)
    offset: int = Field(0, ge=0)
    date_from: Optional[date] = None
    date_to: Optional[date] = None
    
    class Config:
        json_schema_extra = {
            "example": {
                "engagement_id": "E2025-ABC1",
                "sort_order": "desc",
                "limit": 50,
                "offset": 0
            }
        }

class AdvancedSortOptions(BaseModel):
    """Advanced multi-level sorting"""
    engagement_id: str
    sort_by_primary: str = Field("document_date", pattern="^(document_date|created_at|title)$")
    sort_order_primary: str = Field("desc", pattern="^(asc|desc)$")
    sort_by_secondary: Optional[str] = None
    sort_order_secondary: str = Field("desc", pattern="^(asc|desc)$")
    limit: int = Field(50, ge=1, le=100)
    offset: int = Field(0, ge=0)
    
    class Config:
        json_schema_extra = {
            "example": {
                "engagement_id": "E2025-ABC1",
                "sort_by_primary": "document_date",
                "sort_order_primary": "desc",
                "sort_by_secondary": "created_at",
                "sort_order_secondary": "desc"
            }
        }

class EvidenceMetadata(BaseModel):
    """Basic evidence metadata"""
    id: int
    title: str
    category: str
    document_date: date
    created_at: datetime
    uploaded_by: str
    approval_status: str
    extraction_status: str
    file_size_mb: float
    page_count: int
    thumbnail_url: str
    
    class Config:
        from_attributes = True

class PaginationInfo(BaseModel):
    """Pagination details"""
    offset: int
    limit: int
    has_more: bool
    total_count: int
    returned_count: int
    
    class Config:
        from_attributes = True

class SortedEvidenceResponse(BaseModel):
    """Sorted evidence list"""
    total_count: int
    returned_count: int
    sort_by: str
    sort_order: str
    pagination: PaginationInfo
    evidence: List[EvidenceMetadata]
    
    class Config:
        from_attributes = True

class AnalysisMetrics(BaseModel):
    """Analysis metrics for dual view"""
    total_evidence: int
    oldest_document_date: date
    newest_document_date: date
    oldest_upload_date: datetime
    newest_upload_date: datetime
    avg_upload_lag_days: float
    max_upload_lag_days: int
    documents_uploaded_late: int  # > 5 days after document date
    
    class Config:
        from_attributes = True

class DualViewResponse(BaseModel):
    """Sorted by both document and upload date"""
    engagement_id: str
    by_document_date: List[EvidenceMetadata]
    by_upload_date: List[EvidenceMetadata]
    analysis: AnalysisMetrics
    
    class Config:
        from_attributes = True
```

---

## ✅ STANDARD RESPONSE WRAPPERS

### 11. Generic Response Schemas

```python
from typing import Generic, TypeVar

T = TypeVar('T')

class SuccessResponse(BaseModel, Generic[T]):
    """Standard success response"""
    success: bool = True
    data: T
    timestamp: datetime = Field(default_factory=datetime.utcnow)
    
    class Config:
        from_attributes = True

class ErrorDetail(BaseModel):
    """Error detail information"""
    field: Optional[str] = None
    issue: str
    
    class Config:
        from_attributes = True

class ErrorResponse(BaseModel):
    """Standard error response"""
    success: bool = False
    error: str  # Main error message
    error_code: str  # Error code like "EXTRACTION_FAILED"
    status_code: int
    details: Optional[List[ErrorDetail]] = None
    timestamp: datetime = Field(default_factory=datetime.utcnow)
    
    class Config:
        json_schema_extra = {
            "example": {
                "success": False,
                "error": "Document quality insufficient for extraction",
                "error_code": "DOCUMENT_QUALITY_LOW",
                "status_code": 400,
                "details": [
                    {
                        "field": "ocr_quality",
                        "issue": "OCR confidence score: 0.45/1.0"
                    }
                ],
                "timestamp": "2025-03-15T17:15:00Z"
            }
        }

class PaginatedResponse(BaseModel, Generic[T]):
    """Paginated response"""
    success: bool = True
    data: List[T]
    pagination: PaginationInfo
    timestamp: datetime = Field(default_factory=datetime.utcnow)
    
    class Config:
        from_attributes = True
```

---

## 📝 USAGE EXAMPLES

### Extract Data
```python
extraction_request = ExtractionCreate(
    extraction_type="key_fields",
    template_name="bank_statement",
    confidence_threshold=0.75,
    include_source_info=True
)

# In route:
response = SuccessResponse[ExtractionOut](
    data=extraction_data
)
```

### Create Template
```python
template_request = ExtractionTemplateCreate(
    template_name="invoice_standard",
    category="invoice",
    extraction_type="key_fields",
    fields_to_extract=[
        TemplateField(
            field_name="invoice_number",
            pattern_or_label="Invoice #",
            data_type="text",
            required=True
        ),
        TemplateField(
            field_name="amount",
            pattern_or_label="Total",
            data_type="amount",
            required=True
        )
    ]
)
```

### Export & Attach
```python
export_request = ExportRequest(
    export_format="excel",
    template_name="default",
    include_metadata=True
)

attachment_request = AttachmentRequest(
    export_id=789,
    attach_to_section="audit_findings",
    attach_to_record_id="F2025-001",
    attachment_notes="Evidence for finding"
)
```

### Batch Operation
```python
batch_request = BatchExtractionCreate(
    evidence_ids=[150, 151, 152],
    extraction_type="key_fields",
    template_name="bank_statement",
    background_process=True,
    notification_email="manager@firm.com"
)
```

---

**Status: ✅ SCHEMA SPECIFICATIONS COMPLETE**

**Next: Implement in schemas.py**

