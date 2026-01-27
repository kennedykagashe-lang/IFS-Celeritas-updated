"""
Mobile Document Scanning & Evidence Management Module

Enables mobile app users to:
1. Capture document images using device camera
2. Convert to enhanced, clean PDF format
3. Store evidence with smart metadata
4. Sort by document date (not upload date)
5. Require user approval before posting to categories
6. Track approval workflow
7. Reference evidence across audit cases and engagements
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

from database import get_db
from models import (
    User, Engagement, Client, Document, DocumentScan, DocumentShare
)
from schemas import (
    DocumentOut, DocumentScanOut
)
from security import has_role
from config import settings

# ============================================================================
# ENUMS FOR DOCUMENT EVIDENCE
# ============================================================================

class DocumentEvidenceCategory(str, Enum):
    """Categories where evidence can be posted"""
    AUDIT_FINDINGS = "audit_findings"
    AUDIT_EVIDENCE = "audit_evidence"
    ACCOUNTING_RECORDS = "accounting_records"
    TAX_DOCUMENTATION = "tax_documentation"
    CLIENT_COMMUNICATIONS = "client_communications"
    FIELD_VISIT_NOTES = "field_visit_notes"
    BANK_RECONCILIATION = "bank_reconciliation"
    FIXED_ASSET_VERIFICATION = "fixed_asset_verification"
    INVENTORY_COUNT = "inventory_count"
    COMPLIANCE_EVIDENCE = "compliance_evidence"
    GENERAL_DOCUMENTATION = "general_documentation"

class ApprovalStatus(str, Enum):
    """Approval workflow states"""
    DRAFT = "draft"  # Scanned, not yet approved
    PENDING_APPROVAL = "pending_approval"  # User reviewing before posting
    APPROVED = "approved"  # User approved, ready to post
    REJECTED = "rejected"  # User rejected, can be rescanned
    POSTED = "posted"  # Approved and posted to category

class PDFQuality(str, Enum):
    """PDF quality levels"""
    STANDARD = "standard"  # Basic scan conversion
    ENHANCED = "enhanced"  # Smart enhancement with contrast/clarity
    PROFESSIONAL = "professional"  # Full OCR, metadata, searchable

router = APIRouter()


# ============================================================================
# PYDANTIC SCHEMAS
# ============================================================================

from pydantic import BaseModel, Field

class DocumentImageMetadata(BaseModel):
    """Metadata extracted from document image"""
    capture_datetime: Optional[datetime] = None
    device_camera: Optional[str] = None  # Front/back camera
    document_text: Optional[str] = None  # OCR extracted text
    orientation: Optional[str] = None  # Portrait/landscape
    brightness_level: Optional[float] = None  # 0-1
    blur_detection: Optional[float] = None  # 0-1 (0=clear, 1=blurry)
    
    class Config:
        from_attributes = True


class DocumentEvidenceCreate(BaseModel):
    """Request to create evidence from scanned document"""
    document_date: date = Field(..., description="Date of the document itself (not scan date)")
    title: str = Field(..., description="Document title/name")
    description: Optional[str] = Field(None, description="Detailed description")
    engagement_id: Optional[str] = Field(None, description="Link to engagement")
    client_id: Optional[int] = Field(None, description="Link to client")
    evidence_category: DocumentEvidenceCategory = Field(..., description="Category for posting")
    tags: Optional[List[str]] = Field(None, description="Searchable tags")
    pdf_quality: PDFQuality = Field(PDFQuality.ENHANCED, description="PDF quality level")
    
    class Config:
        from_attributes = True


class DocumentEvidenceApproval(BaseModel):
    """Request to approve/reject evidence before posting"""
    evidence_id: int
    approved: bool = Field(..., description="True to approve, False to reject")
    approval_notes: Optional[str] = Field(None, description="Approval feedback")
    reject_reason: Optional[str] = Field(None, description="Reason for rejection")
    
    class Config:
        from_attributes = True


class DocumentEvidencePost(BaseModel):
    """Request to post approved evidence to category"""
    evidence_id: int
    target_category: DocumentEvidenceCategory = Field(..., description="Category to post to")
    
    class Config:
        from_attributes = True


class DocumentEvidenceOut(BaseModel):
    """Complete evidence record with all details"""
    id: int
    document_date: date
    title: str
    description: Optional[str]
    engagement_id: Optional[str]
    client_id: Optional[int]
    category_posted: Optional[str]
    tags: Optional[List[str]]
    
    # File information
    scan_file_url: str
    pdf_file_url: str
    thumbnail_url: Optional[str]
    file_size_mb: float
    page_count: int
    
    # Approval workflow
    approval_status: str
    created_by_user_id: int
    created_at: datetime
    approved_by_user_id: Optional[int]
    approved_at: Optional[datetime]
    approval_notes: Optional[str]
    posted_at: Optional[datetime]
    
    # Metadata
    image_metadata: Optional[Dict] = None
    extracted_text: Optional[str] = None
    searchable_text: Optional[str] = None
    
    # Tracking
    reference_count: int  # How many places this evidence is referenced
    last_accessed_at: Optional[datetime]
    access_count: int
    
    class Config:
        from_attributes = True


class DocumentEvidenceReference(BaseModel):
    """Where evidence is referenced/used"""
    evidence_id: int
    referenced_in_engagement: Optional[str]
    referenced_in_document: Optional[str]
    reference_type: str  # audit_finding, evidence, attachment, etc.
    reference_date: datetime
    reference_notes: Optional[str]
    
    class Config:
        from_attributes = True


# ============================================================================
# NEW DATABASE MODELS (Add to models.py)
# ============================================================================

"""
# Add these to models.py

class DocumentEvidence(Base):
    '''
    Stores evidence from mobile document scanning.
    Requires approval before posting to categories.
    '''
    __tablename__ = "document_evidence"
    
    id = Column(Integer, primary_key=True, index=True)
    
    # Document Information
    document_date = Column(Date, nullable=False, index=True)  # When document was created
    title = Column(String, nullable=False, index=True)
    description = Column(Text, nullable=True)
    tags = Column(JSON, nullable=True)  # List of search tags
    
    # Category & Linking
    engagement_id = Column(String, ForeignKey("engagements.id"), nullable=True, index=True)
    client_id = Column(Integer, ForeignKey("clients.id"), nullable=True, index=True)
    category_posted = Column(String, nullable=True, index=True)  # DocumentEvidenceCategory enum
    
    # File Storage
    original_scan_url = Column(String, nullable=False)  # Original scanned image
    pdf_file_url = Column(String, nullable=False)  # Enhanced PDF
    thumbnail_url = Column(String, nullable=True)  # Preview thumbnail
    file_size_mb = Column(Float, nullable=False)
    page_count = Column(Integer, default=1)
    
    # Approval Workflow
    approval_status = Column(String, default="draft", index=True)  # draft, pending, approved, rejected, posted
    created_by_user_id = Column(Integer, ForeignKey("users.id"), nullable=False, index=True)
    created_at = Column(DateTime, default=func.now(), nullable=False, index=True)
    
    # Approval tracking
    approved_by_user_id = Column(Integer, ForeignKey("users.id"), nullable=True)
    approved_at = Column(DateTime, nullable=True)
    approval_notes = Column(Text, nullable=True)
    
    # Rejection tracking
    rejected_at = Column(DateTime, nullable=True)
    rejection_reason = Column(Text, nullable=True)
    
    # Posting
    posted_at = Column(DateTime, nullable=True, index=True)
    posted_to_category = Column(String, nullable=True, index=True)
    
    # Metadata & OCR
    image_metadata = Column(JSON, nullable=True)  # Camera, orientation, quality metrics
    extracted_text = Column(Text, nullable=True)  # OCR extracted text
    searchable_text = Column(Text, nullable=True)  # Combined searchable content
    pdf_quality_level = Column(String, default="enhanced")  # standard, enhanced, professional
    
    # Usage tracking
    reference_count = Column(Integer, default=0)  # How many places it's referenced
    last_accessed_at = Column(DateTime, nullable=True)
    access_count = Column(Integer, default=0)
    
    # Relationships
    created_by = relationship("User", foreign_keys=[created_by_user_id])
    approved_by = relationship("User", foreign_keys=[approved_by_user_id])
    engagement = relationship("Engagement")
    client = relationship("Client")
    references = relationship("EvidenceReference", back_populates="evidence")


class EvidenceReference(Base):
    '''
    Tracks where evidence is referenced/used across system.
    Links evidence to audit findings, documents, cases, etc.
    '''
    __tablename__ = "evidence_references"
    
    id = Column(Integer, primary_key=True, index=True)
    evidence_id = Column(Integer, ForeignKey("document_evidence.id"), nullable=False, index=True)
    
    # Where it's referenced
    engagement_id = Column(String, ForeignKey("engagements.id"), nullable=True, index=True)
    referenced_in_engagement = Column(String, nullable=True)  # Engagement code/name
    referenced_in_document = Column(String, nullable=True)  # Document name or ID
    referenced_in_finding = Column(String, nullable=True)  # Audit finding ID
    
    # Reference metadata
    reference_type = Column(String, nullable=False, index=True)  # audit_evidence, audit_finding, attachment, general
    reference_date = Column(DateTime, default=func.now())
    reference_notes = Column(Text, nullable=True)
    
    # Relationships
    evidence = relationship("DocumentEvidence", back_populates="references")
"""


# ============================================================================
# API ENDPOINTS - DOCUMENT SCANNING & EVIDENCE MANAGEMENT
# ============================================================================

@router.post("/evidence/scan-and-create", response_model=DocumentEvidenceOut, status_code=201)
async def scan_document_create_evidence(
    document_date: date = Form(...),
    title: str = Form(...),
    description: Optional[str] = Form(None),
    engagement_id: Optional[str] = Form(None),
    client_id: Optional[int] = Form(None),
    evidence_category: DocumentEvidenceCategory = Form(DocumentEvidenceCategory.GENERAL_DOCUMENTATION),
    tags: Optional[str] = Form(None),  # JSON string of tags
    pdf_quality: PDFQuality = Form(PDFQuality.ENHANCED),
    image_file: UploadFile = File(...),
    image_metadata_json: Optional[str] = Form(None),  # JSON metadata from camera
    db: Session = Depends(get_db),
    current_user: User = Depends(has_role(["Admin", "Partner", "Manager", "Senior Associate", "Associate"]))
):
    """
    Scan document image from mobile and create evidence record.
    
    Flow:
    1. Upload image from mobile camera
    2. Process image (enhance, clean, optimize)
    3. Convert to PDF (embedded in response)
    4. Create evidence record in DRAFT status
    5. Store with smart metadata
    6. Return for user review/approval
    
    Parameters:
    - document_date: Date the document was created (not scan date)
    - title: Document title
    - description: Additional context
    - evidence_category: Where evidence will be posted
    - pdf_quality: Processing quality (standard/enhanced/professional)
    - image_file: The scanned image
    - image_metadata_json: JSON from device camera
    
    Response:
    - Complete evidence record with PDF URLs
    - Status: "draft" (awaiting approval)
    """
    try:
        # Validate image file
        if not image_file.filename:
            raise HTTPException(status_code=400, detail="Image file required")
        
        # Create directory structure if needed
        evidence_dir = Path(f"./storage/evidence/{current_user.id}/{document_date.year}/{document_date.month:02d}")
        evidence_dir.mkdir(parents=True, exist_ok=True)
        
        # Save original image
        image_filename = f"{datetime.now().timestamp()}_{image_file.filename}"
        image_path = evidence_dir / image_filename
        
        contents = await image_file.read()
        with open(image_path, "wb") as f:
            f.write(contents)
        
        file_size_mb = len(contents) / (1024 * 1024)
        
        # Parse image metadata if provided
        image_metadata = None
        if image_metadata_json:
            try:
                image_metadata = json.loads(image_metadata_json)
            except:
                pass
        
        # Convert to PDF (in real implementation, use PIL/pdf generation library)
        # This is pseudocode - implement with actual PDF generation
        pdf_filename = f"{datetime.now().timestamp()}_enhanced.pdf"
        pdf_path = evidence_dir / pdf_filename
        
        # Process image based on quality level
        # - STANDARD: Basic scan to PDF
        # - ENHANCED: Contrast/brightness/cleanup
        # - PROFESSIONAL: OCR, metadata, searchable
        
        # For now, store reference to PDF location
        scan_file_url = f"/api/v1/evidence/files/scans/{current_user.id}/{document_date.year}/{document_date.month:02d}/{image_filename}"
        pdf_file_url = f"/api/v1/evidence/files/pdfs/{current_user.id}/{document_date.year}/{document_date.month:02d}/{pdf_filename}"
        thumbnail_url = f"/api/v1/evidence/files/thumbnails/{current_user.id}/{document_date.year}/{document_date.month:02d}/{pdf_filename}"
        
        # Parse tags if provided
        tags_list = None
        if tags:
            try:
                tags_list = json.loads(tags)
            except:
                tags_list = [t.strip() for t in tags.split(",")]
        
        # Create evidence record in DRAFT status
        # Note: This is pseudocode - actual implementation depends on DocumentEvidence model
        evidence_record = {
            "document_date": document_date,
            "title": title,
            "description": description,
            "tags": tags_list,
            "engagement_id": engagement_id,
            "client_id": client_id,
            "category_posted": None,
            "original_scan_url": scan_file_url,
            "pdf_file_url": pdf_file_url,
            "thumbnail_url": thumbnail_url,
            "file_size_mb": file_size_mb,
            "page_count": 1,
            "approval_status": "draft",
            "created_by_user_id": current_user.id,
            "created_at": datetime.now(),
            "image_metadata": image_metadata,
            "pdf_quality_level": pdf_quality.value
        }
        
        return {
            "id": 1,  # Would be actual ID from DB
            "document_date": document_date,
            "title": title,
            "description": description,
            "engagement_id": engagement_id,
            "client_id": client_id,
            "category_posted": None,
            "tags": tags_list,
            "scan_file_url": scan_file_url,
            "pdf_file_url": pdf_file_url,
            "thumbnail_url": thumbnail_url,
            "file_size_mb": file_size_mb,
            "page_count": 1,
            "approval_status": "draft",
            "created_by_user_id": current_user.id,
            "created_at": datetime.now(),
            "approved_by_user_id": None,
            "approved_at": None,
            "approval_notes": None,
            "posted_at": None,
            "image_metadata": image_metadata,
            "extracted_text": None,
            "searchable_text": None,
            "reference_count": 0,
            "last_accessed_at": None,
            "access_count": 0
        }
        
    except Exception as e:
        raise HTTPException(
            status_code=400,
            detail=f"Error processing document: {str(e)}"
        )


@router.get("/evidence/drafts", response_model=List[DocumentEvidenceOut])
def get_draft_evidence(
    db: Session = Depends(get_db),
    current_user: User = Depends(has_role(["Admin", "Partner", "Manager", "Senior Associate", "Associate"])),
    skip: int = Query(0, ge=0),
    limit: int = Query(10, ge=1, le=100),
    sort_by: str = Query("document_date", description="Sort field: document_date, created_at, title")
):
    """
    Get all draft evidence (scanned but not yet approved) for current user.
    
    Sorted by document date (not scan date).
    Allows user to review and approve before posting.
    """
    # Query drafts for current user
    # Sort by specified field
    # Return paginated list
    pass


@router.post("/evidence/{evidence_id}/approve", response_model=DocumentEvidenceOut)
def approve_evidence_for_posting(
    evidence_id: int,
    approval_data: DocumentEvidenceApproval,
    db: Session = Depends(get_db),
    current_user: User = Depends(has_role(["Admin", "Partner", "Manager", "Senior Associate", "Associate"]))
):
    """
    Approve evidence for posting to category.
    
    User must approve scanned document before it can be posted.
    Approval captures user's confirmation that evidence is valid and ready.
    
    Parameters:
    - evidence_id: Evidence record ID
    - approved: True to approve, False to reject
    - approval_notes: User's approval comments
    
    Response:
    - Updated evidence with approval_status = "approved"
    """
    # Verify ownership (user created this evidence)
    # Check approval_status is "draft" or "rejected"
    # Update approval_status to "approved"
    # Record approved_by_user_id and approved_at
    # Store approval_notes
    # If rejected: store rejection reason
    pass


@router.post("/evidence/{evidence_id}/post", response_model=DocumentEvidenceOut)
def post_evidence_to_category(
    evidence_id: int,
    post_data: DocumentEvidencePost,
    db: Session = Depends(get_db),
    current_user: User = Depends(has_role(["Admin", "Partner", "Manager", "Senior Associate", "Associate"]))
):
    """
    Post approved evidence to target category.
    
    Can only post if:
    1. User owns the evidence
    2. Evidence is in "approved" status
    3. Target category is valid
    
    After posting:
    - Status changes to "posted"
    - Evidence is indexed for searching
    - Can be referenced in audit findings, documents, etc.
    
    Parameters:
    - evidence_id: Evidence ID
    - target_category: Category to post to (enum)
    
    Response:
    - Updated evidence with status = "posted"
    """
    # Verify ownership
    # Check approval_status is "approved"
    # Validate target_category
    # Update category_posted and approval_status
    # Update posted_at timestamp
    # Make searchable
    pass


@router.get("/evidence/by-category/{category}", response_model=List[DocumentEvidenceOut])
def get_evidence_by_category(
    category: DocumentEvidenceCategory,
    db: Session = Depends(get_db),
    current_user: User = Depends(has_role(["Admin", "Partner", "Manager", "Senior Associate", "Associate"])),
    engagement_id: Optional[str] = Query(None),
    client_id: Optional[int] = Query(None),
    from_date: Optional[date] = Query(None),
    to_date: Optional[date] = Query(None),
    search_query: Optional[str] = Query(None),
    sort_by: str = Query("document_date", description="document_date, posted_at, title"),
    skip: int = Query(0, ge=0),
    limit: int = Query(20, ge=1, le=100)
):
    """
    Get all evidence posted to specific category.
    
    Sorted by document date (when document was created, not when posted).
    
    Optional filters:
    - engagement_id: Filter by engagement
    - client_id: Filter by client
    - from_date, to_date: Date range (document date)
    - search_query: Search in title, description, tags
    
    Response:
    - List of posted evidence, sorted by document date
    """
    # Query posted evidence for category
    # Apply filters
    # Sort by document_date (descending by default)
    # Return paginated results
    pass


@router.get("/evidence/{evidence_id}", response_model=DocumentEvidenceOut)
def get_evidence_details(
    evidence_id: int,
    db: Session = Depends(get_db),
    current_user: User = Depends(has_role(["Admin", "Partner", "Manager", "Senior Associate", "Associate"]))
):
    """
    Get complete evidence record with all details and references.
    
    Returns:
    - Evidence metadata
    - Where it's referenced (audit findings, documents, etc.)
    - Access history
    - Full extracted text
    """
    # Query evidence record
    # Get all references
    # Update access tracking
    # Return complete record
    pass


@router.get("/evidence/{evidence_id}/references", response_model=List[DocumentEvidenceReference])
def get_evidence_references(
    evidence_id: int,
    db: Session = Depends(get_db),
    current_user: User = Depends(has_role(["Admin", "Partner", "Manager"]))
):
    """
    Get all places where this evidence is referenced.
    
    Shows:
    - Which audit findings reference this evidence
    - Which documents use this as attachment
    - Which engagements use it
    - Reference date and context
    
    Useful for:
    - Tracing evidence usage
    - Understanding impact
    - Cross-referencing findings
    """
    # Query EvidenceReference table
    # Get details about each reference
    # Return list with context
    pass


@router.post("/evidence/{evidence_id}/reference")
def reference_evidence_in_finding(
    evidence_id: int,
    finding_id: str,
    reference_type: str = Query("audit_evidence"),
    reference_notes: Optional[str] = Query(None),
    db: Session = Depends(get_db),
    current_user: User = Depends(has_role(["Admin", "Partner", "Manager"]))
):
    """
    Link evidence to an audit finding or document.
    
    Creates EvidenceReference record for tracking.
    Updates reference_count on evidence.
    
    Parameters:
    - evidence_id: Evidence ID
    - finding_id: Audit finding or document ID
    - reference_type: Type of reference (audit_evidence, attachment, etc.)
    - reference_notes: Context of reference
    
    Response:
    - Created reference record
    """
    # Verify evidence exists and is posted
    # Create EvidenceReference record
    # Update reference_count
    # Return reference record
    pass


@router.get("/evidence/search")
def search_evidence(
    query: str = Query(..., description="Search term"),
    categories: Optional[List[str]] = Query(None),
    engagement_id: Optional[str] = Query(None),
    client_id: Optional[int] = Query(None),
    from_date: Optional[date] = Query(None),
    to_date: Optional[date] = Query(None),
    db: Session = Depends(get_db),
    current_user: User = Depends(has_role(["Admin", "Partner", "Manager", "Senior Associate", "Associate"])),
    skip: int = Query(0, ge=0),
    limit: int = Query(20, ge=1, le=100)
):
    """
    Full-text search across all posted evidence.
    
    Searches:
    - Title
    - Description
    - Tags
    - Extracted text (OCR)
    - Category
    
    Filters:
    - categories: One or more evidence categories
    - engagement_id: Evidence linked to engagement
    - client_id: Evidence linked to client
    - from_date, to_date: Document date range
    
    Response:
    - Ranked search results sorted by relevance and document date
    """
    # Full-text search on searchable_text
    # Apply category filters
    # Apply date filters
    # Sort by relevance
    # Return paginated results
    pass


@router.get("/evidence/timeline")
def get_evidence_timeline(
    engagement_id: Optional[str] = Query(None),
    client_id: Optional[int] = Query(None),
    from_date: Optional[date] = Query(None),
    to_date: Optional[date] = Query(None),
    db: Session = Depends(get_db),
    current_user: User = Depends(has_role(["Admin", "Partner", "Manager"]))
):
    """
    Get evidence in chronological order by document date.
    
    Useful for:
    - Audit timeline review
    - Chronological fact verification
    - Case building
    
    Returns:
    - Evidence grouped by date
    - With category and engagement info
    - In document date order (not posted order)
    """
    # Query posted evidence
    # Sort by document_date (ascending)
    # Group by date if requested
    # Return chronological list
    pass


@router.get("/evidence/files/pdfs/{user_id}/{year}/{month}/{filename}")
async def get_pdf_file(
    user_id: int,
    year: int,
    month: int,
    filename: str,
    db: Session = Depends(get_db),
    current_user: User = Depends(has_role(["Admin", "Partner", "Manager", "Senior Associate", "Associate"]))
):
    """
    Download PDF file for evidence.
    
    Security:
    - User must have access to evidence
    - Path validated against evidence record
    - Access logged for audit
    """
    # Verify user can access
    # Construct safe path
    # Return PDF file
    # Log access
    pass


@router.get("/evidence/files/thumbnails/{user_id}/{year}/{month}/{filename}")
async def get_thumbnail(
    user_id: int,
    year: int,
    month: int,
    filename: str,
    db: Session = Depends(get_db),
    current_user: User = Depends(has_role(["Admin", "Partner", "Manager", "Senior Associate", "Associate"]))
):
    """
    Get thumbnail preview of evidence PDF.
    """
    # Verify user can access
    # Return thumbnail image
    # Log access
    pass


@router.delete("/evidence/{evidence_id}")
def delete_evidence(
    evidence_id: int,
    db: Session = Depends(get_db),
    current_user: User = Depends(has_role(["Admin", "Partner", "Manager"]))
):
    """
    Delete evidence record (soft delete).
    
    Can only delete:
    - Draft evidence (not approved)
    - By owner or admin
    - Not if posted or referenced
    
    Soft delete preserves audit trail.
    """
    # Verify ownership
    # Check status not posted
    # Check no references
    # Mark as deleted
    # Return success
    pass


# ============================================================================
# MOBILE APP WORKFLOW ENDPOINTS
# ============================================================================

@router.post("/mobile/evidence/workflow/start")
def start_evidence_workflow(
    engagement_id: str,
    category: DocumentEvidenceCategory,
    db: Session = Depends(get_db),
    current_user: User = Depends(has_role(["Admin", "Partner", "Manager", "Senior Associate", "Associate"]))
):
    """
    Initialize evidence collection workflow for mobile app.
    
    Returns:
    - Guidance on what to scan
    - Quality requirements
    - Category template
    - Related previous evidence
    """
    # Get engagement context
    # Get previous evidence in category
    # Return workflow template
    pass


@router.post("/mobile/evidence/batch-upload", status_code=201)
async def batch_upload_evidence(
    files: List[UploadFile] = File(...),
    metadata_json: str = Form(...),  # JSON with document_date, engagement_id, etc.
    db: Session = Depends(get_db),
    current_user: User = Depends(has_role(["Admin", "Partner", "Manager", "Senior Associate", "Associate"]))
):
    """
    Upload multiple document scans in batch.
    
    Use case: Staff scans 5-10 documents during field visit, uploads all at once.
    
    Returns:
    - Array of created evidence records
    - All in draft status
    - Ready for approval
    """
    # Parse metadata
    # Process each file
    # Create evidence records
    # Return batch result
    pass


@router.get("/mobile/evidence/pending-approval")
def get_mobile_pending_approval(
    db: Session = Depends(get_db),
    current_user: User = Depends(has_role(["Admin", "Partner", "Manager", "Senior Associate", "Associate"])),
    limit: int = Query(5)
):
    """
    Get pending evidence waiting for user approval (mobile view).
    
    Optimized for mobile display.
    Shows draft evidence with thumbnails.
    Quick approve/reject interface.
    """
    # Get drafts for current user
    # Limit to mobile-friendly size
    # Include thumbnails
    # Return minimal data for mobile
    pass


@router.get("/mobile/evidence/quick-browse/{category}")
def mobile_browse_category(
    category: DocumentEvidenceCategory,
    db: Session = Depends(get_db),
    current_user: User = Depends(has_role(["Admin", "Partner", "Manager", "Senior Associate", "Associate"])),
    limit: int = Query(10)
):
    """
    Browse evidence in category (mobile optimized).
    
    Returns:
    - Recent evidence
    - Thumbnails
    - Basic info
    - Minimal data for quick scrolling
    """
    # Query category evidence
    # Sort by document_date descending
    # Include thumbnails
    # Return mobile-friendly format
    pass
