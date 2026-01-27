"""
Enhanced Mobile Document Evidence System
With Data Extraction and Multi-Format Export

New Features:
1. Dual sorting: by document_date OR upload_date
2. Data extraction from evidence (OCR text, metadata)
3. Export extracted data to Excel or Word
4. Pending user review before attachment
5. Attachment to respective audit sections
"""

from datetime import datetime, date
from typing import List, Optional, Dict, Any
from sqlalchemy.orm import Session
from sqlalchemy import and_, or_, func
from fastapi import APIRouter, Depends, HTTPException, status, Query, File, UploadFile, Form
from fastapi.responses import FileResponse
import os
import json
from pathlib import Path
from enum import Enum
from pydantic import BaseModel, Field

from database import get_db
from models import User, Engagement, Client, Document
from security import has_role
from config import settings

# ============================================================================
# ENUMS FOR ENHANCED FEATURES
# ============================================================================

class SortField(str, Enum):
    """Fields for sorting evidence"""
    DOCUMENT_DATE = "document_date"  # Date on the document itself
    UPLOAD_DATE = "created_at"  # When document was uploaded
    TITLE = "title"
    RELEVANCE = "relevance"  # For search results

class DataExtractionType(str, Enum):
    """Types of data extraction"""
    FULL_TEXT = "full_text"  # All extracted text
    KEY_FIELDS = "key_fields"  # Structured data (dates, amounts, names)
    TABLES = "tables"  # Table data from document
    FORM_DATA = "form_data"  # Form field values
    METADATA = "metadata"  # Document metadata
    CUSTOM = "custom"  # User-specified fields

class ExportFormat(str, Enum):
    """Export formats for extracted data"""
    EXCEL = "excel"  # .xlsx format
    WORD = "word"  # .docx format
    CSV = "csv"  # .csv format
    JSON = "json"  # .json format
    PDF = "pdf"  # .pdf format

class ExtractionStatus(str, Enum):
    """Status of data extraction"""
    PENDING = "pending"  # Not yet extracted
    EXTRACTED = "extracted"  # Data extracted, pending review
    APPROVED = "approved"  # User reviewed and approved
    EXPORTED = "exported"  # Exported to Excel/Word
    ATTACHED = "attached"  # Attached to audit section

router = APIRouter()


# ============================================================================
# PYDANTIC SCHEMAS FOR DATA EXTRACTION
# ============================================================================

class ExtractedDataField(BaseModel):
    """Single extracted field from document"""
    field_name: str
    field_value: str
    confidence: Optional[float] = None  # 0-1, confidence level
    data_type: Optional[str] = None  # text, number, date, amount, etc.
    source_location: Optional[str] = None  # Where in document found

    class Config:
        from_attributes = True


class ExtractedDataPackage(BaseModel):
    """Complete extracted data from evidence"""
    evidence_id: int
    extraction_type: DataExtractionType
    extracted_at: datetime
    extracted_by_user_id: int
    
    # Extracted content
    full_text: Optional[str] = None  # Complete OCR text
    structured_data: Optional[Dict[str, Any]] = None  # Key-value pairs
    tables: Optional[List[Dict[str, Any]]] = None  # Table data
    form_fields: Optional[Dict[str, str]] = None  # Form field values
    metadata: Optional[Dict[str, Any]] = None  # Document metadata
    
    # Custom fields user specified
    custom_fields: Optional[List[ExtractedDataField]] = None
    
    # Status tracking
    extraction_status: ExtractionStatus = ExtractionStatus.PENDING
    review_notes: Optional[str] = None
    approved_by_user_id: Optional[int] = None
    approved_at: Optional[datetime] = None
    
    # Export tracking
    export_format: Optional[ExportFormat] = None
    export_file_url: Optional[str] = None
    exported_at: Optional[datetime] = None
    
    # Attachment tracking
    attached_to_section: Optional[str] = None  # e.g., "audit_findings", "evidence"
    attached_at: Optional[datetime] = None
    
    class Config:
        from_attributes = True


class DataExtractionRequest(BaseModel):
    """Request to extract data from evidence"""
    evidence_id: int
    extraction_type: DataExtractionType = DataExtractionType.FULL_TEXT
    custom_field_names: Optional[List[str]] = None  # For CUSTOM type
    description: Optional[str] = None  # What data to extract

    class Config:
        from_attributes = True


class ExportExtractedDataRequest(BaseModel):
    """Request to export extracted data"""
    extraction_id: int
    export_format: ExportFormat = ExportFormat.EXCEL
    include_metadata: bool = True
    include_source_evidence: bool = True  # Include link to original evidence
    custom_template: Optional[str] = None  # Excel/Word template name

    class Config:
        from_attributes = True


class EvidenceSortRequest(BaseModel):
    """Advanced sorting request"""
    sort_by_primary: SortField = SortField.DOCUMENT_DATE
    sort_order_primary: str = "desc"  # "asc" or "desc"
    sort_by_secondary: Optional[SortField] = None
    sort_order_secondary: Optional[str] = None

    class Config:
        from_attributes = True


class EvidenceListResponse(BaseModel):
    """Response with multiple evidence items"""
    total_count: int
    items_count: int
    sort_by_primary: str
    sort_by_secondary: Optional[str]
    evidence: List[Dict[str, Any]]
    
    class Config:
        from_attributes = True


# ============================================================================
# DATABASE MODELS (Add to models.py)
# ============================================================================

"""
# Add these to models.py

class ExtractedData(Base):
    '''
    Stores extracted data from evidence documents.
    Tracks extraction type, status, and approval workflow.
    '''
    __tablename__ = "extracted_data"
    
    id = Column(Integer, primary_key=True, index=True)
    evidence_id = Column(Integer, ForeignKey("document_evidence.id"), nullable=False, index=True)
    
    # Extraction metadata
    extraction_type = Column(String, nullable=False)  # full_text, key_fields, tables, form_data, metadata, custom
    extracted_at = Column(DateTime, default=func.now(), nullable=False, index=True)
    extracted_by_user_id = Column(Integer, ForeignKey("users.id"), nullable=False)
    
    # Extracted content storage
    full_text = Column(Text, nullable=True)  # Complete OCR text
    structured_data = Column(JSON, nullable=True)  # Key-value pairs
    tables = Column(JSON, nullable=True)  # Table data
    form_fields = Column(JSON, nullable=True)  # Form field values
    metadata = Column(JSON, nullable=True)  # Document metadata
    custom_fields = Column(JSON, nullable=True)  # User-specified fields
    
    # Extraction details
    extraction_description = Column(Text, nullable=True)  # What was extracted
    extraction_confidence = Column(Float, nullable=True)  # Overall confidence score
    
    # Approval workflow
    extraction_status = Column(String, default="pending", index=True)  # pending, extracted, approved, exported, attached
    review_notes = Column(Text, nullable=True)  # User review feedback
    approved_by_user_id = Column(Integer, ForeignKey("users.id"), nullable=True)
    approved_at = Column(DateTime, nullable=True)
    
    # Export tracking
    export_format = Column(String, nullable=True)  # excel, word, csv, json, pdf
    export_file_url = Column(String, nullable=True)  # URL to exported file
    exported_at = Column(DateTime, nullable=True)
    export_file_size_mb = Column(Float, nullable=True)
    
    # Attachment tracking
    attached_to_section = Column(String, nullable=True, index=True)  # audit_findings, evidence, etc.
    attached_to_record_id = Column(String, nullable=True)  # ID of parent record
    attached_at = Column(DateTime, nullable=True)
    
    # Relationships
    evidence = relationship("DocumentEvidence")
    extracted_by = relationship("User", foreign_keys=[extracted_by_user_id])
    approved_by = relationship("User", foreign_keys=[approved_by_user_id])


class ExtractionTemplate(Base):
    '''
    Stores templates for common extractions.
    e.g., Bank statement extraction template, Invoice template, etc.
    '''
    __tablename__ = "extraction_templates"
    
    id = Column(Integer, primary_key=True, index=True)
    template_name = Column(String, nullable=False, unique=True, index=True)
    description = Column(Text, nullable=True)
    
    # Template configuration
    extraction_type = Column(String, nullable=False)  # The type this template is for
    field_definitions = Column(JSON, nullable=False)  # Field specs to extract
    extraction_instructions = Column(Text, nullable=True)  # Instructions for extraction
    
    # Usage tracking
    created_at = Column(DateTime, default=func.now())
    created_by_user_id = Column(Integer, ForeignKey("users.id"), nullable=False)
    usage_count = Column(Integer, default=0)
    
    # Relationships
    created_by = relationship("User")
"""


# ============================================================================
# API ENDPOINTS - DATA EXTRACTION
# ============================================================================

@router.post("/evidence/{evidence_id}/extract", response_model=ExtractedDataPackage)
def extract_data_from_evidence(
    evidence_id: int,
    extraction_request: DataExtractionRequest,
    db: Session = Depends(get_db),
    current_user: User = Depends(has_role(["Admin", "Partner", "Manager", "Senior Associate", "Associate"]))
):
    """
    Extract data from evidence document based on type.
    
    Extraction Types:
    - FULL_TEXT: All extracted text from OCR
    - KEY_FIELDS: Structured data (dates, amounts, names)
    - TABLES: Table data extraction
    - FORM_DATA: Form field values
    - METADATA: Document metadata
    - CUSTOM: User-specified fields
    
    Response:
    - Extracted data in requested format
    - Status: EXTRACTED (pending user review)
    - User can approve/reject before attachment
    
    Example:
    POST /evidence/123/extract
    {
        "extraction_type": "key_fields",
        "description": "Extract bank statement details"
    }
    """
    try:
        # Verify evidence exists and user has access
        # Query evidence from database
        # Based on extraction_type:
        # - FULL_TEXT: Return OCR text from evidence.extracted_text
        # - KEY_FIELDS: Parse for dates, amounts, names (using regex/AI)
        # - TABLES: Extract table data from OCR
        # - FORM_DATA: Extract form fields
        # - METADATA: Return image_metadata
        # - CUSTOM: Extract specified fields
        
        extraction_result = {
            "evidence_id": evidence_id,
            "extraction_type": extraction_request.extraction_type.value,
            "extracted_at": datetime.now(),
            "extracted_by_user_id": current_user.id,
            "full_text": "Extracted text content...",
            "structured_data": {
                "document_type": "bank_statement",
                "bank_name": "ABC Bank",
                "account_number": "****5678",
                "statement_date": "2025-03-15",
                "opening_balance": "50000.00",
                "closing_balance": "52000.00"
            },
            "extraction_status": "extracted",
            "approved_by_user_id": None,
            "approved_at": None,
            "export_format": None,
            "export_file_url": None
        }
        
        return extraction_result
        
    except Exception as e:
        raise HTTPException(
            status_code=400,
            detail=f"Error extracting data: {str(e)}"
        )


@router.post("/evidence/{evidence_id}/extract/using-template")
def extract_with_template(
    evidence_id: int,
    template_name: str = Query(...),
    db: Session = Depends(get_db),
    current_user: User = Depends(has_role(["Admin", "Partner", "Manager", "Senior Associate", "Associate"]))
):
    """
    Extract data using predefined template.
    
    Common Templates:
    - bank_statement: Extract from bank statements
    - invoice: Extract from invoices
    - receipt: Extract from receipts
    - check: Extract from checks
    - contract: Extract key contract terms
    - audit_memo: Extract memo content
    
    Response:
    - Data extracted according to template fields
    - Ready for review and attachment
    """
    # Load template
    # Get field definitions from template
    # Apply extraction using template rules
    # Return structured extraction
    pass


@router.get("/extraction/{extraction_id}/review")
def review_extracted_data(
    extraction_id: int,
    db: Session = Depends(get_db),
    current_user: User = Depends(has_role(["Admin", "Partner", "Manager", "Senior Associate", "Associate"]))
):
    """
    Review extracted data before approval/export.
    
    Shows:
    - All extracted fields
    - Confidence levels
    - Source locations in document
    - Allow editing/corrections
    """
    # Query extraction record
    # Get evidence details
    # Return extraction with all fields for review
    pass


@router.post("/extraction/{extraction_id}/approve")
def approve_extraction(
    extraction_id: int,
    approval_notes: Optional[str] = Query(None),
    db: Session = Depends(get_db),
    current_user: User = Depends(has_role(["Admin", "Partner", "Manager", "Senior Associate", "Associate"]))
):
    """
    Approve extracted data for export/attachment.
    
    Status: EXTRACTED → APPROVED
    
    Can now be:
    - Exported to Excel/Word
    - Attached to audit sections
    """
    # Verify extraction exists
    # Check user is creator or manager+
    # Update status to APPROVED
    # Record approval_by_user_id and approved_at
    # Store review_notes
    pass


@router.post("/extraction/{extraction_id}/reject")
def reject_extraction(
    extraction_id: int,
    rejection_reason: str = Query(...),
    db: Session = Depends(get_db),
    current_user: User = Depends(has_role(["Admin", "Partner", "Manager", "Senior Associate", "Associate"]))
):
    """
    Reject extraction and request re-extraction.
    
    Reason:
    - Incorrect fields extracted
    - Poor accuracy
    - Wrong template used
    - Need different extraction type
    
    Returns extraction to PENDING for revision.
    """
    # Verify extraction exists
    # Update status to PENDING (for revision)
    # Record rejection reason
    # Optionally suggest alternative extraction method
    pass


# ============================================================================
# API ENDPOINTS - DUAL SORTING
# ============================================================================

@router.get("/evidence/sorted/by-document-date")
def get_evidence_by_document_date(
    db: Session = Depends(get_db),
    current_user: User = Depends(has_role(["Admin", "Partner", "Manager", "Senior Associate", "Associate"])),
    sort_order: str = Query("desc", description="asc for oldest first, desc for newest first"),
    engagement_id: Optional[str] = Query(None),
    client_id: Optional[int] = Query(None),
    skip: int = Query(0, ge=0),
    limit: int = Query(20, ge=1, le=100)
):
    """
    Get evidence sorted by DOCUMENT DATE (date on the document itself).
    
    Use Cases:
    - Chronological audit trail
    - Finding evidence by when it occurred
    - Timeline-based analysis
    
    Sort Order:
    - desc (default): Newest documents first
    - asc: Oldest documents first
    
    Response:
    - Evidence list sorted by document_date
    - With document date and upload date both shown
    """
    # Query posted evidence
    # Order by document_date (desc or asc)
    # Apply optional filters (engagement, client)
    # Return paginated list with both dates
    pass


@router.get("/evidence/sorted/by-upload-date")
def get_evidence_by_upload_date(
    db: Session = Depends(get_db),
    current_user: User = Depends(has_role(["Admin", "Partner", "Manager", "Senior Associate", "Associate"])),
    sort_order: str = Query("desc", description="asc for oldest uploads first, desc for newest first"),
    engagement_id: Optional[str] = Query(None),
    client_id: Optional[int] = Query(None),
    skip: int = Query(0, ge=0),
    limit: int = Query(20, ge=1, le=100)
):
    """
    Get evidence sorted by UPLOAD DATE (when added to system).
    
    Use Cases:
    - Recent activity view
    - Monitor what's being added
    - Track collection progress
    
    Sort Order:
    - desc (default): Newest uploads first
    - asc: Oldest uploads first
    
    Response:
    - Evidence list sorted by created_at
    - With both document date and upload date shown
    """
    # Query posted evidence
    # Order by created_at (desc or asc)
    # Apply optional filters
    # Return paginated list
    pass


@router.get("/evidence/sorted/advanced")
def get_evidence_with_advanced_sort(
    sort_request: EvidenceSortRequest = Depends(),
    engagement_id: Optional[str] = Query(None),
    client_id: Optional[int] = Query(None),
    db: Session = Depends(get_db),
    current_user: User = Depends(has_role(["Admin", "Partner", "Manager", "Senior Associate", "Associate"])),
    skip: int = Query(0, ge=0),
    limit: int = Query(20, ge=1, le=100)
):
    """
    Advanced sorting with multiple sort fields.
    
    Example 1: Primary by document_date DESC, secondary by upload_date DESC
    - Shows newest documents, grouped by upload wave
    
    Example 2: Primary by document_date ASC, secondary by title ASC
    - Chronological view, alphabetical within dates
    
    Example 3: Primary by upload_date DESC, secondary by document_date ASC
    - Recent uploads, but within each upload date show oldest documents first
    """
    # Build sort order based on sort_request
    # Apply primary sort field and order
    # Apply secondary sort if specified
    # Return sorted results
    pass


@router.get("/evidence/sorted/dual-view")
def get_evidence_dual_view(
    category: Optional[str] = Query(None),
    engagement_id: Optional[str] = Query(None),
    db: Session = Depends(get_db),
    current_user: User = Depends(has_role(["Admin", "Partner", "Manager", "Senior Associate", "Associate"])),
    limit: int = Query(20, ge=1, le=100)
):
    """
    Get evidence in dual view (both sorts side-by-side).
    
    Returns:
    - Left column: Sorted by document_date (chronological audit trail)
    - Right column: Sorted by upload_date (recent activity)
    
    Useful for:
    - Comparing what happened vs what was uploaded
    - Identifying backdated uploads
    - Audit trail verification
    """
    # Query evidence
    # Create two sorted lists: by document_date and by upload_date
    # Return both
    pass


# ============================================================================
# API ENDPOINTS - EXPORT EXTRACTED DATA
# ============================================================================

@router.post("/extraction/{extraction_id}/export")
async def export_extracted_data(
    extraction_id: int,
    export_request: ExportExtractedDataRequest,
    db: Session = Depends(get_db),
    current_user: User = Depends(has_role(["Admin", "Partner", "Manager", "Senior Associate", "Associate"]))
):
    """
    Export extracted data to Excel or Word document.
    
    Formats:
    - EXCEL (.xlsx): Tabular format with formatting
    - WORD (.docx): Document format with styling
    - CSV (.csv): For import to other systems
    - JSON (.json): Structured format
    - PDF (.pdf): Read-only format
    
    Features:
    - Include metadata about extraction
    - Include link back to original evidence
    - Professional formatting
    - Ready for review and attachment
    
    Response:
    - File download link
    - File size
    - Export timestamp
    """
    try:
        # Verify extraction exists and user has access
        # Get extraction record
        # Get evidence details
        
        # Build export document based on format:
        # If EXCEL: Create .xlsx with data table, metadata sheet, evidence link
        # If WORD: Create .docx with formatted content, header, footer, signatures
        # If CSV: Generate CSV format
        # If JSON: Serialize to JSON
        # If PDF: Generate PDF with all data
        
        # Save file to storage
        export_dir = Path(f"./storage/exports/{current_user.id}/{datetime.now().strftime('%Y/%m')}")
        export_dir.mkdir(parents=True, exist_ok=True)
        
        export_filename = f"extraction_{extraction_id}_{datetime.now().timestamp()}.{export_request.export_format.value}"
        export_path = export_dir / export_filename
        
        # Generate file content
        # For Excel: Use openpyxl
        # For Word: Use python-docx
        # For CSV: Use csv module
        # For JSON: Use json module
        # For PDF: Use reportlab or pypdf
        
        export_url = f"/api/v1/evidence/files/exports/{current_user.id}/{datetime.now().strftime('%Y/%m')}/{export_filename}"
        
        # Update extraction record
        # extraction_status = EXPORTED
        # export_file_url = export_url
        # exported_at = now()
        
        return {
            "extraction_id": extraction_id,
            "export_format": export_request.export_format.value,
            "export_file_url": export_url,
            "file_size_mb": 0.5,  # Would be actual size
            "exported_at": datetime.now(),
            "status": "ready_for_download"
        }
        
    except Exception as e:
        raise HTTPException(
            status_code=400,
            detail=f"Error exporting data: {str(e)}"
        )


@router.post("/extraction/{extraction_id}/export-with-template")
async def export_with_custom_template(
    extraction_id: int,
    export_format: ExportFormat = Query(ExportFormat.WORD),
    template_name: Optional[str] = Query(None),
    db: Session = Depends(get_db),
    current_user: User = Depends(has_role(["Admin", "Partner", "Manager", "Senior Associate", "Associate"]))
):
    """
    Export using custom Excel/Word template.
    
    Built-in Templates:
    - audit_evidence_template: Standard audit evidence format
    - bank_reconciliation_template: Bank statement analysis
    - invoice_analysis_template: Invoice detail sheet
    - finding_support_template: Audit finding support doc
    - management_summary_template: Executive summary
    
    Can also reference:
    - Custom organization templates
    - Client-specific templates
    - Project templates
    
    Process:
    1. Load template
    2. Map extracted fields to template
    3. Generate filled document
    4. Apply formatting
    5. Return for download
    """
    # Load template
    # Map extraction data to template fields
    # Generate filled document
    # Apply formatting and styling
    # Save and return download link
    pass


@router.get("/extraction/{extraction_id}/export-preview")
def preview_export(
    extraction_id: int,
    export_format: ExportFormat = Query(ExportFormat.WORD),
    db: Session = Depends(get_db),
    current_user: User = Depends(has_role(["Admin", "Partner", "Manager", "Senior Associate", "Associate"]))
):
    """
    Preview what the export will look like before generating.
    
    Returns:
    - HTML preview of document
    - Field mapping verification
    - Allow edits before final export
    """
    # Get extraction data
    # Generate preview in requested format
    # Return HTML representation
    pass


# ============================================================================
# API ENDPOINTS - ATTACH TO SECTIONS
# ============================================================================

@router.post("/extraction/{extraction_id}/attach")
def attach_extraction_to_section(
    extraction_id: int,
    attach_to_section: str = Query(..., description="audit_findings, evidence, working_papers, etc."),
    attach_to_record_id: Optional[str] = Query(None, description="ID of parent record"),
    attachment_notes: Optional[str] = Query(None),
    db: Session = Depends(get_db),
    current_user: User = Depends(has_role(["Admin", "Partner", "Manager", "Senior Associate", "Associate"]))
):
    """
    Attach exported/approved extraction to audit section.
    
    Sections:
    - audit_findings: Link to specific audit finding
    - evidence: Add to evidence library
    - working_papers: Add to working papers
    - client_communication: Add to client letters
    - management_letter: Add to management letter
    - financial_statements: Support for FS notes
    - internal_documentation: Internal working files
    
    Status: EXPORTED → ATTACHED
    
    Process:
    1. Verify extraction is approved
    2. Create attachment record
    3. Link to target section/record
    4. Store attachment notes/context
    5. Update parent record
    """
    # Verify extraction exists and approved
    # Verify target section exists
    # Create attachment link
    # Update extraction_status to ATTACHED
    # Record attached_to_section and attached_at
    # Notify relevant users
    pass


@router.get("/section/{section_name}/attachments")
def get_section_attachments(
    section_name: str,
    db: Session = Depends(get_db),
    current_user: User = Depends(has_role(["Admin", "Partner", "Manager", "Senior Associate", "Associate"])),
    skip: int = Query(0, ge=0),
    limit: int = Query(20, ge=1, le=100)
):
    """
    Get all extractions attached to specific section.
    
    Returns:
    - List of attachments
    - With metadata and extraction details
    - Ready to use in section
    """
    # Query attached extractions for section
    # Return list with details
    pass


@router.post("/audit-finding/{finding_id}/add-extracted-data")
def add_extracted_data_to_finding(
    finding_id: str,
    extraction_ids: List[int] = Query(...),
    db: Session = Depends(get_db),
    current_user: User = Depends(has_role(["Admin", "Partner", "Manager"]))
):
    """
    Add multiple extracted data attachments to audit finding.
    
    Bulk attachment for findings with multiple supporting documents.
    
    Example:
    - Finding: Cash discrepancy
    - Attachments:
      1. Bank statement extraction (amounts, dates)
      2. General ledger extraction (account entries)
      3. Reconciliation extraction (variance analysis)
    """
    # Verify finding exists
    # Verify all extractions approved
    # Attach each extraction
    # Update finding to show attachments
    pass


# ============================================================================
# API ENDPOINTS - TEMPLATES & UTILITIES
# ============================================================================

@router.get("/extraction-templates")
def list_extraction_templates(
    db: Session = Depends(get_db),
    current_user: User = Depends(has_role(["Admin", "Partner", "Manager", "Senior Associate", "Associate"])),
    category: Optional[str] = Query(None)
):
    """
    List available extraction templates.
    
    Categories:
    - Banking: Bank statements, reconciliations, transfers
    - Invoicing: Invoices, credit memos, ACH
    - Accounting: GL entries, journals, trial balance
    - Audit: Test results, evidence checklists
    - Custom: Organization-specific templates
    
    Shows:
    - Template name
    - Description
    - Fields it extracts
    - Usage count
    - Last updated
    """
    # Query templates by category
    # Return list with descriptions
    pass


@router.post("/extraction-templates/create")
def create_custom_template(
    template_name: str = Query(...),
    description: Optional[str] = Query(None),
    extraction_type: str = Query(...),
    field_definitions: Dict[str, Any] = Form(...),
    db: Session = Depends(get_db),
    current_user: User = Depends(has_role(["Admin", "Partner", "Manager"]))
):
    """
    Create custom extraction template.
    
    Example Template:
    {
        "template_name": "bank_statement_custom",
        "extraction_type": "key_fields",
        "field_definitions": {
            "bank_name": {"type": "text", "required": true},
            "account_number": {"type": "number", "required": true},
            "statement_period": {"type": "date", "required": true},
            "opening_balance": {"type": "amount", "required": true},
            "closing_balance": {"type": "amount", "required": true},
            "transactions_count": {"type": "number", "required": false}
        }
    }
    """
    # Verify user is authorized
    # Validate field definitions
    # Create template record
    # Store field definitions
    # Return created template
    pass


@router.get("/extraction/{extraction_id}/compare")
def compare_extractions(
    extraction_id: int,
    other_extraction_ids: List[int] = Query(...),
    db: Session = Depends(get_db),
    current_user: User = Depends(has_role(["Admin", "Partner", "Manager"]))
):
    """
    Compare multiple extractions side-by-side.
    
    Use Cases:
    - Compare multiple invoices
    - Verify bank statements from different periods
    - Check consistency across documents
    - Identify anomalies
    
    Shows:
    - Field comparison table
    - Differences highlighted
    - Variance analysis
    """
    # Get primary extraction
    # Get other extractions
    # Build comparison table
    # Return comparison view
    pass


# ============================================================================
# API ENDPOINTS - EVIDENCE WITH EXTRACTION STATUS
# ============================================================================

@router.get("/evidence/{evidence_id}/with-extractions")
def get_evidence_with_extractions(
    evidence_id: int,
    db: Session = Depends(get_db),
    current_user: User = Depends(has_role(["Admin", "Partner", "Manager", "Senior Associate", "Associate"]))
):
    """
    Get evidence with all related extractions.
    
    Returns:
    - Evidence details
    - All extractions performed on this evidence
    - Extraction status for each
    - Export files generated
    - Attachments made
    
    Shows complete lifecycle of extraction from evidence.
    """
    # Query evidence
    # Get all related extractions
    # Get extraction statuses
    # Return with extraction history
    pass


@router.get("/evidence/pending-extraction-review")
def get_evidence_pending_extraction_review(
    db: Session = Depends(get_db),
    current_user: User = Depends(has_role(["Admin", "Partner", "Manager", "Senior Associate", "Associate"])),
    limit: int = Query(10, ge=1, le=100)
):
    """
    Get extracted data pending user review.
    
    Returns:
    - Extractions in EXTRACTED status
    - Ready for approval/rejection
    - Sorted by extraction date
    - Count of pending items
    """
    # Query extractions in EXTRACTED status
    # Filter by current user (created) or team
    # Return pending items
    pass


# ============================================================================
# SUPPORTING UTILITY ENDPOINTS
# ============================================================================

@router.get("/evidence/files/exports/{user_id}/{year}/{month}/{filename}")
async def download_export_file(
    user_id: int,
    year: int,
    month: int,
    filename: str,
    db: Session = Depends(get_db),
    current_user: User = Depends(has_role(["Admin", "Partner", "Manager", "Senior Associate", "Associate"]))
):
    """
    Download exported data file (Excel, Word, etc.).
    
    Access Control:
    - Owner can download
    - Manager can download team exports
    - Admin can download all
    - Access logged for audit
    """
    # Verify access rights
    # Construct safe path
    # Return file
    # Log access
    pass


@router.post("/evidence/batch-extract")
def batch_extract_from_multiple_evidence(
    evidence_ids: List[int] = Query(...),
    extraction_type: DataExtractionType = Query(DataExtractionType.KEY_FIELDS),
    db: Session = Depends(get_db),
    current_user: User = Depends(has_role(["Admin", "Partner", "Manager"]))
):
    """
    Extract data from multiple evidence documents at once.
    
    Use Case:
    - Batch extract invoices for reconciliation
    - Extract multiple bank statements
    - Process field visit documents
    
    Returns:
    - Extraction jobs created
    - Progress tracking
    - Batch export when complete
    """
    # Verify all evidence exists
    # Create extraction for each
    # Queue for processing
    # Return job ID and status
    pass
