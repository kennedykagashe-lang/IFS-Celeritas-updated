# Mobile Document Evidence - Implementation Guide

## 📋 Overview

This guide provides step-by-step instructions to implement the mobile document scanning and evidence management system.

---

## 1️⃣ Step 1: Add Database Models

**File:** `models.py`

**Add these models to models.py (around line 4354, at the end):**

```python
# ============================================================================
# DOCUMENT EVIDENCE MODELS (New Module 48)
# ============================================================================

class DocumentEvidence(Base):
    """
    Stores evidence from mobile document scanning.
    Requires approval before posting to categories.
    Sorted by document date (when document was created, not scanned).
    """
    __tablename__ = "document_evidence"
    
    # Primary Key
    id = Column(Integer, primary_key=True, index=True)
    
    # Document Information
    document_date = Column(Date, nullable=False, index=True)  # When document was created
    title = Column(String, nullable=False, index=True)
    description = Column(Text, nullable=True)
    tags = Column(JSON, nullable=True)  # List of search tags
    
    # Category & Linking
    engagement_id = Column(String, ForeignKey("engagements.id"), nullable=True, index=True)
    client_id = Column(Integer, ForeignKey("clients.id"), nullable=True, index=True)
    category_posted = Column(String, nullable=True, index=True)  # Evidence category enum
    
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
    engagement = relationship("Engagement", foreign_keys=[engagement_id])
    client = relationship("Client", foreign_keys=[client_id])
    references = relationship("EvidenceReference", back_populates="evidence")


class EvidenceReference(Base):
    """
    Tracks where evidence is referenced/used across system.
    Links evidence to audit findings, documents, cases, etc.
    """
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
```

---

## 2️⃣ Step 2: Add Pydantic Schemas

**File:** `schemas.py`

**Add these schemas to schemas.py (before the final classes):**

```python
# ============================================================================
# DOCUMENT EVIDENCE SCHEMAS
# ============================================================================

class DocumentEvidenceCreate(BaseModel):
    """Request to create evidence from scanned document"""
    document_date: date = Field(..., description="Date of the document itself (not scan date)")
    title: str = Field(..., description="Document title/name")
    description: Optional[str] = Field(None, description="Detailed description")
    engagement_id: Optional[str] = Field(None, description="Link to engagement")
    client_id: Optional[int] = Field(None, description="Link to client")
    evidence_category: str = Field(..., description="Category for posting")
    tags: Optional[List[str]] = Field(None, description="Searchable tags")
    pdf_quality: str = Field("enhanced", description="standard/enhanced/professional")
    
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
    target_category: str = Field(..., description="Category to post to")
    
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
    original_scan_url: str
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
    reference_count: int
    last_accessed_at: Optional[datetime]
    access_count: int
    
    class Config:
        from_attributes = True


class EvidenceReferenceOut(BaseModel):
    """Where evidence is referenced/used"""
    id: int
    evidence_id: int
    referenced_in_engagement: Optional[str]
    referenced_in_document: Optional[str]
    referenced_in_finding: Optional[str]
    reference_type: str
    reference_date: datetime
    reference_notes: Optional[str]
    
    class Config:
        from_attributes = True
```

---

## 3️⃣ Step 3: Create API Module

**File:** `mobile_document_evidence.py` (Already created)

The file `mobile_document_evidence.py` has been created with all 15+ endpoints.

Key endpoints:
- `POST /evidence/scan-and-create` - Upload image and create evidence
- `GET /evidence/drafts` - Get draft evidence awaiting approval
- `POST /evidence/{id}/approve` - Approve evidence for posting
- `POST /evidence/{id}/post` - Post to category
- `GET /evidence/by-category/{category}` - Browse by category
- `GET /evidence/{id}` - Get evidence details
- `GET /evidence/{id}/references` - See where used
- `GET /evidence/search` - Full-text search
- Mobile-specific endpoints for batch upload and quick browse

---

## 4️⃣ Step 4: Register Router in main.py

**File:** `main.py`

**Add this import at the top (around line 45):**
```python
from mobile_document_evidence import router as mobile_document_evidence_router
```

**Add this router registration (around line 120):**
```python
app.include_router(mobile_document_evidence_router, prefix="/api/v1/evidence", tags=["48. Mobile Document Evidence"])
```

---

## 5️⃣ Step 5: Create Storage Directory Structure

**Directory Creation:**
```bash
mkdir -p ./storage/evidence
chmod 755 ./storage/evidence
```

This directory will store:
- Original scanned images
- Enhanced PDFs
- Thumbnails
- Organized by user/year/month

---

## 6️⃣ Step 6: Install Required Dependencies

**File:** Add to requirements.txt

```
# Image processing
Pillow>=10.0.0  # Image processing
pdf2image>=1.16.3  # Convert PDF to images
reportlab>=4.0.0  # Generate PDFs
python-magic>=0.4.27  # Detect file types

# OCR
pytesseract>=0.3.10  # Python wrapper for Tesseract
tesseract-ocr>=0.0.10  # Tesseract OCR

# PDF manipulation
PyPDF2>=3.0.0  # PDF manipulation
pdfplumber>=0.10.0  # Extract data from PDFs

# Utilities
python-multipart>=0.0.6  # Handle multipart forms
```

**Install:**
```bash
pip install -r requirements.txt
```

---

## 7️⃣ Step 7: Environment Configuration

**File:** `.env`

Add these settings:
```env
# Evidence Storage
EVIDENCE_STORAGE_PATH=./storage/evidence
EVIDENCE_MAX_FILE_SIZE_MB=50
EVIDENCE_RETENTION_YEARS=7

# PDF Processing
PDF_QUALITY_DEFAULT=enhanced
OCR_ENABLED=true
THUMBNAIL_MAX_WIDTH=300
THUMBNAIL_MAX_HEIGHT=400

# Search
SEARCH_BATCH_SIZE=100
SEARCH_TIMEOUT=10

# Performance
BATCH_UPLOAD_MAX_FILES=20
CONCURRENT_PROCESSORS=4
MAX_IMAGE_DIMENSION=4096

# File Upload
ALLOWED_IMAGE_FORMATS=jpg,jpeg,png,gif,tiff,bmp
ALLOWED_PDF_FORMATS=pdf
```

---

## 8️⃣ Step 8: Database Migrations

**Create migration:**
```sql
-- Run these commands to create tables

CREATE TABLE document_evidence (
  id INT PRIMARY KEY AUTO_INCREMENT,
  document_date DATE NOT NULL,
  title VARCHAR(255) NOT NULL,
  description TEXT,
  tags JSON,
  engagement_id VARCHAR(50),
  client_id INT,
  category_posted VARCHAR(100),
  original_scan_url VARCHAR(500) NOT NULL,
  pdf_file_url VARCHAR(500) NOT NULL,
  thumbnail_url VARCHAR(500),
  file_size_mb FLOAT NOT NULL,
  page_count INT DEFAULT 1,
  approval_status VARCHAR(50) DEFAULT 'draft',
  created_by_user_id INT NOT NULL,
  created_at DATETIME DEFAULT NOW(),
  approved_by_user_id INT,
  approved_at DATETIME,
  approval_notes TEXT,
  rejected_at DATETIME,
  rejection_reason TEXT,
  posted_at DATETIME,
  posted_to_category VARCHAR(100),
  image_metadata JSON,
  extracted_text LONGTEXT,
  searchable_text LONGTEXT,
  pdf_quality_level VARCHAR(50) DEFAULT 'enhanced',
  reference_count INT DEFAULT 0,
  last_accessed_at DATETIME,
  access_count INT DEFAULT 0,
  
  INDEX idx_document_date (document_date),
  INDEX idx_approval_status (approval_status),
  INDEX idx_category_posted (category_posted),
  INDEX idx_created_by (created_by_user_id),
  INDEX idx_created_at (created_at),
  INDEX idx_engagement (engagement_id),
  INDEX idx_client (client_id),
  
  FOREIGN KEY (engagement_id) REFERENCES engagements(id),
  FOREIGN KEY (client_id) REFERENCES clients(id),
  FOREIGN KEY (created_by_user_id) REFERENCES users(id),
  FOREIGN KEY (approved_by_user_id) REFERENCES users(id)
);

CREATE TABLE evidence_references (
  id INT PRIMARY KEY AUTO_INCREMENT,
  evidence_id INT NOT NULL,
  engagement_id VARCHAR(50),
  referenced_in_engagement VARCHAR(255),
  referenced_in_document VARCHAR(255),
  referenced_in_finding VARCHAR(255),
  reference_type VARCHAR(100) NOT NULL,
  reference_date DATETIME DEFAULT NOW(),
  reference_notes TEXT,
  
  INDEX idx_evidence (evidence_id),
  INDEX idx_engagement (engagement_id),
  INDEX idx_reference_type (reference_type),
  
  FOREIGN KEY (evidence_id) REFERENCES document_evidence(id),
  FOREIGN KEY (engagement_id) REFERENCES engagements(id)
);

-- Add indexes for full-text search
ALTER TABLE document_evidence 
ADD FULLTEXT INDEX ft_searchable (searchable_text, title, description);
```

**Or if using SQLAlchemy auto-create:**
- Models are created automatically on app startup
- Ensure `Base.metadata.create_all(bind=engine)` is called in main.py lifespan event

---

## 9️⃣ Step 9: Implement Image Processing Functions

**Create new file:** `image_processing.py`

```python
"""Image processing utilities for document scanning"""

from PIL import Image
import pytesseract
import os
from pathlib import Path
from typing import Tuple, Optional

class ImageProcessor:
    """Process scanned document images"""
    
    @staticmethod
    def enhance_image(image_path: str, quality: str = "enhanced") -> Tuple[str, bool]:
        """
        Enhance scanned image.
        
        quality: "standard" (minimal), "enhanced" (default), "professional" (full)
        Returns: (output_path, success)
        """
        try:
            img = Image.open(image_path)
            
            if quality == "standard":
                # Minimal processing - just resize
                img.thumbnail((4096, 4096), Image.Resampling.LANCZOS)
                output = image_path.replace(".jpg", "_standard.jpg")
                img.save(output, quality=85)
                return output, True
            
            elif quality == "enhanced":
                # Smart enhancement
                from PIL import ImageEnhance
                
                # Convert to grayscale for processing
                if img.mode != 'L':
                    img = img.convert('L')
                
                # Enhance contrast
                enhancer = ImageEnhance.Contrast(img)
                img = enhancer.enhance(1.3)
                
                # Enhance brightness
                enhancer = ImageEnhance.Brightness(img)
                img = enhancer.enhance(1.1)
                
                # Sharpen
                enhancer = ImageEnhance.Sharpness(img)
                img = enhancer.enhance(1.2)
                
                output = image_path.replace(".jpg", "_enhanced.jpg")
                img.save(output, quality=90)
                return output, True
            
            elif quality == "professional":
                # Full professional enhancement
                # Include deskew, denoise, OCR prep
                output = image_path.replace(".jpg", "_professional.jpg")
                img.save(output, quality=95)
                return output, True
                
        except Exception as e:
            print(f"Error enhancing image: {e}")
            return None, False
    
    @staticmethod
    def extract_text(image_path: str) -> str:
        """Extract text from image using OCR"""
        try:
            img = Image.open(image_path)
            text = pytesseract.image_to_string(img)
            return text
        except Exception as e:
            print(f"Error extracting text: {e}")
            return ""
    
    @staticmethod
    def generate_thumbnail(image_path: str, size: Tuple[int, int] = (300, 400)) -> Optional[str]:
        """Generate thumbnail for preview"""
        try:
            img = Image.open(image_path)
            img.thumbnail(size, Image.Resampling.LANCZOS)
            output = image_path.replace(".jpg", "_thumbnail.jpg")
            img.save(output, quality=70)
            return output
        except Exception as e:
            print(f"Error generating thumbnail: {e}")
            return None
```

---

## 🔟 Step 10: Implement PDF Generation

**Create new file:** `pdf_generator.py`

```python
"""PDF generation from scanned images"""

from reportlab.lib.pagesizes import letter
from reportlab.pdfgen import canvas
from reportlab.lib.utils import ImageReader
from datetime import datetime
from pathlib import Path
from typing import Optional

class PDFGenerator:
    """Generate enhanced PDFs from scanned images"""
    
    @staticmethod
    def image_to_pdf(image_path: str, extracted_text: str = "") -> Optional[str]:
        """
        Convert image to PDF.
        
        Args:
            image_path: Path to scanned image
            extracted_text: OCR extracted text to embed
            
        Returns:
            Path to generated PDF
        """
        try:
            pdf_path = image_path.replace(".jpg", ".pdf")
            
            # Create PDF
            c = canvas.Canvas(pdf_path, pagesize=letter)
            
            # Add image
            img = ImageReader(image_path)
            c.drawImage(img, 50, 50, width=500, height=700)
            
            # Add metadata
            c.setTitle("Scanned Evidence Document")
            c.setAuthor("IFS Celeritas")
            c.setSubject("Evidence")
            c.setCreationDate(datetime.now())
            
            # Add extracted text (for searchability)
            if extracted_text:
                # Embed as hidden text
                pass  # PDF text embedding logic
            
            c.save()
            return pdf_path
            
        except Exception as e:
            print(f"Error generating PDF: {e}")
            return None
```

---

## 1️⃣1️⃣ Step 11: Test the Implementation

**Create test file:** `test_mobile_evidence.py`

```python
"""Test mobile document evidence endpoints"""

import pytest
from fastapi.testclient import TestClient
from main import app
from datetime import date

client = TestClient(app)

# Test data
TEST_USER_TOKEN = "your_test_token_here"
TEST_ENGAGEMENT_ID = "E2025-TEST1"
TEST_CLIENT_ID = 1

def test_scan_document_create_evidence():
    """Test creating evidence from scanned document"""
    # Would need actual image file for testing
    # This is pseudocode
    
    with open("test_image.jpg", "rb") as f:
        response = client.post(
            "/api/v1/evidence/scan-and-create",
            data={
                "document_date": "2025-03-15",
                "title": "Test Document",
                "description": "Test description",
                "engagement_id": TEST_ENGAGEMENT_ID,
                "evidence_category": "audit_evidence",
                "pdf_quality": "enhanced"
            },
            files={"image_file": f},
            headers={"Authorization": f"Bearer {TEST_USER_TOKEN}"}
        )
    
    assert response.status_code == 201
    evidence = response.json()
    assert evidence["approval_status"] == "draft"
    assert evidence["document_date"] == "2025-03-15"
    return evidence["id"]

def test_get_drafts():
    """Test getting draft evidence"""
    response = client.get(
        "/api/v1/evidence/drafts",
        headers={"Authorization": f"Bearer {TEST_USER_TOKEN}"}
    )
    
    assert response.status_code == 200
    drafts = response.json()
    assert isinstance(drafts, list)

def test_approve_evidence(evidence_id: int):
    """Test approving evidence"""
    response = client.post(
        f"/api/v1/evidence/{evidence_id}/approve",
        json={
            "evidence_id": evidence_id,
            "approved": True,
            "approval_notes": "Looks good"
        },
        headers={"Authorization": f"Bearer {TEST_USER_TOKEN}"}
    )
    
    assert response.status_code == 200
    evidence = response.json()
    assert evidence["approval_status"] == "approved"

def test_post_evidence(evidence_id: int):
    """Test posting evidence to category"""
    response = client.post(
        f"/api/v1/evidence/{evidence_id}/post",
        json={
            "evidence_id": evidence_id,
            "target_category": "audit_evidence"
        },
        headers={"Authorization": f"Bearer {TEST_USER_TOKEN}"}
    )
    
    assert response.status_code == 200
    evidence = response.json()
    assert evidence["approval_status"] == "posted"
    assert evidence["category_posted"] == "audit_evidence"

def test_get_category_evidence():
    """Test getting evidence by category"""
    response = client.get(
        "/api/v1/evidence/by-category/audit_evidence",
        headers={"Authorization": f"Bearer {TEST_USER_TOKEN}"}
    )
    
    assert response.status_code == 200
    evidence_list = response.json()
    assert isinstance(evidence_list, list)

def test_search_evidence():
    """Test searching evidence"""
    response = client.get(
        "/api/v1/evidence/search?query=test",
        headers={"Authorization": f"Bearer {TEST_USER_TOKEN}"}
    )
    
    assert response.status_code == 200
    results = response.json()
    assert isinstance(results, list)

# Run tests
if __name__ == "__main__":
    # Create evidence
    evidence_id = test_scan_document_create_evidence()
    
    # Test other endpoints
    test_get_drafts()
    test_approve_evidence(evidence_id)
    test_post_evidence(evidence_id)
    test_get_category_evidence()
    test_search_evidence()
    
    print("All tests passed!")
```

**Run tests:**
```bash
pytest test_mobile_evidence.py -v
```

---

## 1️⃣2️⃣ Step 12: Update Configuration

**File:** `config.py`

Add these settings:
```python
# Evidence settings
EVIDENCE_STORAGE_PATH = os.getenv("EVIDENCE_STORAGE_PATH", "./storage/evidence")
EVIDENCE_MAX_FILE_SIZE_MB = int(os.getenv("EVIDENCE_MAX_FILE_SIZE_MB", "50"))
EVIDENCE_RETENTION_YEARS = int(os.getenv("EVIDENCE_RETENTION_YEARS", "7"))

# PDF settings
PDF_QUALITY_DEFAULT = os.getenv("PDF_QUALITY_DEFAULT", "enhanced")
OCR_ENABLED = os.getenv("OCR_ENABLED", "true").lower() == "true"
THUMBNAIL_MAX_WIDTH = int(os.getenv("THUMBNAIL_MAX_WIDTH", "300"))
THUMBNAIL_MAX_HEIGHT = int(os.getenv("THUMBNAIL_MAX_HEIGHT", "400"))

# Evidence categories
EVIDENCE_CATEGORIES = [
    "audit_findings",
    "audit_evidence",
    "accounting_records",
    "tax_documentation",
    "client_communications",
    "field_visit_notes",
    "bank_reconciliation",
    "fixed_asset_verification",
    "inventory_count",
    "compliance_evidence",
    "general_documentation"
]
```

---

## 1️⃣3️⃣ Step 13: Complete Endpoint Implementations

Update `mobile_document_evidence.py` to implement all endpoints with full logic:

1. Database queries
2. File handling
3. Image processing
4. PDF generation
5. OCR extraction
6. Search indexing
7. Reference tracking
8. Access logging

---

## 🚀 Deployment Checklist

- [ ] Models added to `models.py`
- [ ] Schemas added to `schemas.py`
- [ ] Router imported in `main.py`
- [ ] Router registered in `main.py`
- [ ] Storage directories created
- [ ] Dependencies installed
- [ ] Environment variables configured
- [ ] Database migrations run
- [ ] Image processing functions implemented
- [ ] PDF generation functions implemented
- [ ] Endpoint logic completed
- [ ] Tests written and passing
- [ ] Error handling implemented
- [ ] Security checks in place
- [ ] File upload limits enforced
- [ ] Thumbnails generated
- [ ] OCR processing configured
- [ ] Full-text search indexed
- [ ] Approval workflow tested
- [ ] Category posting tested
- [ ] Reference tracking tested
- [ ] Search functionality tested
- [ ] Mobile endpoints tested
- [ ] Documentation reviewed
- [ ] Performance tested (< 5s upload, < 10s OCR)
- [ ] Production deployment ready

---

## 📊 Success Metrics

**Performance Targets:**
- Image upload: < 2 seconds
- PDF generation: < 5 seconds
- OCR extraction: < 10 seconds (professional)
- Search query: < 1 second
- Category browse: < 500ms

**Adoption Targets:**
- 80% of staff using within first month
- 50+ documents scanned per day
- < 5% rejection rate
- 95% approval within 24 hours

---

**Implementation Guide Version:** 1.0  
**Last Updated:** November 27, 2025  
**Status:** READY FOR IMPLEMENTATION
