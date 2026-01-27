# Mobile Document Scanning & Evidence Management System

## 📱 Feature Overview

**Purpose:** Enable mobile app users to capture document images, convert them to clean, enhanced PDFs, and store them as evidence that can be sorted, approved, and posted to relevant audit categories.

**Key Capabilities:**
- 📸 Capture document images using mobile camera
- 🎨 Smart image enhancement (contrast, brightness, cleanup)
- 📄 Convert to professional PDF format
- ✅ User approval workflow before posting
- 🗂️ Sort by document date (not upload date)
- 🔍 Full-text search across evidence
- 🔗 Reference evidence in audit findings
- 📊 Track evidence usage and impact

---

## 🎯 User Workflows

### Workflow 1: Scan Document During Field Visit

**Scenario:** Auditor visits client site, needs to capture bank statements, invoices, receipts as evidence.

```
Step 1: Open Mobile App → Evidence Section
Step 2: Tap "Scan New Document"
Step 3: Camera opens, auditor captures clean image
Step 4: App processes image (enhance contrast, straighten, clean)
Step 5: Auditor confirms document is clear
Step 6: Enters document date, title, description
Step 7: Selects engagement and evidence category
Step 8: Saves as DRAFT
Step 9: Later, auditor reviews and approves
Step 10: Approved evidence posted to category
```

**Result:** Evidence is now:
- Stored as enhanced PDF
- Sorted by document date
- Searchable with extracted text
- Linked to engagement
- Can be referenced in findings

---

### Workflow 2: Batch Upload Multiple Documents

**Scenario:** Scanned 10 documents during field visit, want to upload all at once.

```
Step 1: Select multiple images from camera roll
Step 2: Batch upload with shared metadata (engagement, category)
Step 3: App creates evidence record for each
Step 4: All marked as DRAFT
Step 5: Review all together with thumbnails
Step 6: Approve in bulk or individually
Step 7: Post to category
```

---

### Workflow 3: Reference Evidence in Audit Finding

**Scenario:** Writing audit finding, need to attach evidence documents.

```
Step 1: Create audit finding
Step 2: Tap "Add Evidence"
Step 3: Search existing posted evidence
Step 4: Select relevant documents
Step 5: Evidence linked to finding
Step 6: Finding shows evidence for support
Step 7: Evidence shows "referenced in" count
```

---

### Workflow 4: Search Evidence Across Engagement

**Scenario:** Looking for bank reconciliation documents from 6 months ago.

```
Step 1: Open Evidence Search
Step 2: Category: Bank Reconciliation
Step 3: Date range: 6 months
Step 4: Search: "bank statement"
Step 5: Results sorted by document date (oldest first)
Step 6: Tap to view PDF
Step 7: View references/usage
```

---

## 📊 System Architecture

### Data Flow

```
Mobile Camera Image
    ↓
[Image Enhancement Processing]
- Straighten skewed documents
- Enhance contrast and brightness
- Remove shadows and glare
- Crop to document boundaries
    ↓
[PDF Conversion]
- Convert enhanced image to PDF
- Embed extracted text (OCR)
- Add metadata
    ↓
[Evidence Record Creation]
- Store PDF file
- Create thumbnail
- Extract searchable text
- Status: DRAFT
    ↓
[User Review & Approval]
- User reviews thumbnail/PDF
- Confirms accuracy
- Approves or rejects
    ↓
[Category Posting]
- User selects category
- Evidence posted
- Status: POSTED
- Indexed for search
    ↓
[Evidence Usage]
- Linked to engagements
- Referenced in findings
- Tracked in timeline
- Searchable and discoverable
```

### Database Structure

**DocumentEvidence Table**
```sql
id (PK)
document_date (DATE) - When document was created
title (VARCHAR)
description (TEXT)
tags (JSON) - Search tags
engagement_id (FK)
client_id (FK)
category_posted (VARCHAR) - Where it was posted

-- File Storage
original_scan_url (VARCHAR) - Original image
pdf_file_url (VARCHAR) - Enhanced PDF
thumbnail_url (VARCHAR) - Preview image
file_size_mb (FLOAT)
page_count (INT)

-- Approval Workflow
approval_status (ENUM) - draft/pending/approved/rejected/posted
created_by_user_id (FK)
created_at (DATETIME)
approved_by_user_id (FK)
approved_at (DATETIME)
approval_notes (TEXT)

-- Metadata & OCR
image_metadata (JSON) - Camera info, quality metrics
extracted_text (TEXT) - OCR extracted text
searchable_text (TEXT) - Combined for full-text search
pdf_quality_level (ENUM) - standard/enhanced/professional

-- Usage Tracking
reference_count (INT) - How many places referenced
last_accessed_at (DATETIME)
access_count (INT)

INDEXES:
- document_date (for sorting)
- approval_status (for filtering)
- category_posted (for browsing)
- created_by_user_id (for user's documents)
- created_at (for timeline)
```

**EvidenceReference Table**
```sql
id (PK)
evidence_id (FK) → DocumentEvidence
engagement_id (FK)
referenced_in_finding (VARCHAR)
referenced_in_document (VARCHAR)
reference_type (VARCHAR) - audit_evidence, attachment, etc.
reference_date (DATETIME)
reference_notes (TEXT)

Used to track where evidence is referenced.
```

---

## 🔐 Approval Workflow

### Status Flow

```
DRAFT
  ↓
  User reviews in mobile app
  ↓
PENDING_APPROVAL (or AUTO-APPROVED by user)
  ↓
  [User Decision]
  ├─ APPROVED → Ready to post
  └─ REJECTED → Can be rescanned
      ↓
      [Rescanned version created as new record]
      ↓
      DRAFT (for rescanned image)
      ↓
      APPROVED (if good)
      ↓
      POSTED
```

### Approval States Explained

**DRAFT**
- Just scanned
- Not reviewed yet
- User can delete and rescan
- Not searchable or posted

**PENDING_APPROVAL**
- User is reviewing
- Checking quality and accuracy
- Deciding to approve/reject
- Not yet in system

**APPROVED**
- User confirmed quality
- Accuracy verified
- Ready to post to category
- Can be posted to one or more categories

**REJECTED**
- User found issue
- Needs to be rescanned
- Original stays in history
- New scan can be created

**POSTED**
- Approved and posted to category
- Now indexed and searchable
- Can be referenced in findings
- Part of evidence base

---

## 📁 Evidence Categories

**Available Categories:**
```
AUDIT_FINDINGS - Audit finding documentation
AUDIT_EVIDENCE - Supporting evidence for audit
ACCOUNTING_RECORDS - Accounting documentation
TAX_DOCUMENTATION - Tax-related documents
CLIENT_COMMUNICATIONS - Email, letters, memos
FIELD_VISIT_NOTES - Notes from field visits
BANK_RECONCILIATION - Bank statements, reconciliations
FIXED_ASSET_VERIFICATION - Asset photos, lists, tags
INVENTORY_COUNT - Inventory documentation
COMPLIANCE_EVIDENCE - Compliance testing evidence
GENERAL_DOCUMENTATION - Other documents
```

Each category can have multiple documents sorted by document date.

---

## 🎨 PDF Quality Levels

### STANDARD
- Basic scan-to-PDF conversion
- Minimal processing
- Smallest file size
- Suitable for simple text documents

### ENHANCED (Default)
- Smart image enhancement:
  - Straighten skewed pages
  - Enhance contrast
  - Remove shadows/glare
  - Improve readability
- OCR extraction
- Searchable text
- Better for photos and poor quality scans

### PROFESSIONAL
- Full enhancement
- Full OCR with confidence scoring
- Metadata extraction (dates, amounts, names)
- Optimized PDF with compression
- Page detection and separation
- Suitable for critical evidence

---

## 🔍 Search & Discovery

### Full-Text Search

**Searches Across:**
- Title
- Description
- Tags
- Extracted text (OCR)
- Category
- Engagement code
- Client name

**Example Searches:**
```
"bank reconciliation" → Finds all bank docs
"2025-Q3" + "audit" → Q3 audit documents
"client ABC" → All evidence for client ABC
"invoice #12345" → Specific invoice evidence
```

### Filtering

**Available Filters:**
- Category (single or multiple)
- Engagement ID
- Client ID
- Date range (document date)
- Tags
- Approval status
- User who created

**Example Filters:**
```
Category: BANK_RECONCILIATION
Engagement: E2025-001
Date Range: 2025-01-01 to 2025-03-31
Result: All bank documents for engagement in Q1 2025
```

### Sorting

**Default:** Sort by document_date (newest first)
**Options:**
- document_date (when document was created)
- posted_date (when added to system)
- title (alphabetical)
- relevance (for search results)

---

## 📱 Mobile App Integration Points

### Required Mobile Features

1. **Camera Interface**
   - Use device camera
   - Manual capture button
   - Continuous preview
   - Quality indicator
   - Multiple shots per document

2. **Image Preview**
   - Show captured image
   - Allow retake
   - Quality feedback
   - Straightness indicator

3. **Batch Upload**
   - Select multiple images
   - Upload progress
   - Retry on failure
   - Offline queuing

4. **Evidence Review**
   - Thumbnail gallery
   - Swipe to review
   - Approve/reject buttons
   - Comments field

5. **Approval Status Display**
   - Draft count badge
   - Pending approval count
   - Recently posted

6. **Offline Support**
   - Queue scans when offline
   - Upload when connected
   - Save metadata locally
   - Sync status indicator

---

## 🔗 Integration with Audit Workflow

### Linking Evidence to Audit Findings

```
Audit Finding
  ↓
Add Evidence
  ↓
Search/Select Posted Evidence
  ↓
Evidence Reference Created
  ↓
Finding displays evidence PDFs
Evidence shows "used in 3 findings"
```

### Timeline View

**Chronological display of evidence:**
```
March 15, 2025: Bank Statement - March 2025
March 12, 2025: Invoice - Client ABC
March 10, 2025: Receipt - Travel Expense
March 8, 2025: Field Visit Notes
March 1, 2025: Inventory Count
```

### Engagement Dashboard

**Show evidence linked to engagement:**
```
Engagement: E2025-ABC1
Evidence Count: 23
By Category:
- Audit Evidence: 12
- Bank Reconciliation: 8
- Field Visit Notes: 3

Recent Evidence:
[Show last 5 with thumbnails]
```

---

## 📊 API Endpoints

### Document Scanning

```http
POST /api/v1/evidence/scan-and-create
Content-Type: multipart/form-data

Parameters:
  document_date: 2025-03-15
  title: "Bank Statement March 2025"
  description: "Client ABC bank reconciliation"
  engagement_id: "E2025-ABC1"
  evidence_category: "bank_reconciliation"
  pdf_quality: "enhanced"
  image_file: [image data]
  image_metadata_json: {"camera": "back", ...}

Response: {
  id: 123,
  approval_status: "draft",
  pdf_file_url: "/api/v1/evidence/files/pdfs/..."
  ...
}
```

### Getting Draft Evidence (For Approval)

```http
GET /api/v1/evidence/drafts?sort_by=document_date&limit=10

Response: [
  {
    id: 123,
    document_date: 2025-03-15,
    title: "Bank Statement",
    approval_status: "draft",
    thumbnail_url: "...",
    ...
  },
  ...
]
```

### Approving Evidence

```http
POST /api/v1/evidence/123/approve
Content-Type: application/json

{
  "approved": true,
  "approval_notes": "Clear, good quality"
}

Response: {
  id: 123,
  approval_status: "approved",
  approved_at: "2025-03-15T14:30:00Z",
  approved_by_user_id: 42,
  ...
}
```

### Posting to Category

```http
POST /api/v1/evidence/123/post
Content-Type: application/json

{
  "target_category": "bank_reconciliation"
}

Response: {
  id: 123,
  approval_status: "posted",
  category_posted: "bank_reconciliation",
  posted_at: "2025-03-15T14:35:00Z",
  ...
}
```

### Browse by Category

```http
GET /api/v1/evidence/by-category/bank_reconciliation?
  engagement_id=E2025-ABC1&
  sort_by=document_date&
  limit=20

Response: [
  {
    id: 128,
    document_date: 2025-03-15,  ← Sorted by this
    title: "Bank Statement March",
    category_posted: "bank_reconciliation",
    ...
  },
  ...
]
```

### Search Evidence

```http
GET /api/v1/evidence/search?
  query=bank%20reconciliation&
  categories=bank_reconciliation,audit_evidence&
  from_date=2025-01-01&
  to_date=2025-03-31

Response: [
  { ... matching evidence ... }
]
```

### Get Evidence References

```http
GET /api/v1/evidence/123/references

Response: [
  {
    evidence_id: 123,
    referenced_in_finding: "F2025-001",
    reference_type: "audit_evidence",
    reference_date: "2025-03-15T14:40:00Z",
    reference_notes: "Supports finding on..."
  },
  ...
]
```

### Reference Evidence in Finding

```http
POST /api/v1/evidence/123/reference?
  finding_id=F2025-001&
  reference_type=audit_evidence&
  reference_notes=Supports finding...

Response: {
  id: 456,
  evidence_id: 123,
  referenced_in_finding: "F2025-001",
  reference_type: "audit_evidence",
  ...
}
```

### Mobile Batch Upload

```http
POST /api/v1/mobile/evidence/batch-upload
Content-Type: multipart/form-data

Parameters:
  files: [image1, image2, image3, ...]
  metadata_json: {
    "engagement_id": "E2025-ABC1",
    "category": "field_visit_notes",
    "documents": [
      {"date": "2025-03-15", "title": "Field Visit Notes"},
      ...
    ]
  }

Response: {
  created: 3,
  evidence: [
    { id: 123, ... },
    { id: 124, ... },
    { id: 125, ... }
  ]
}
```

---

## 🛡️ Security & Permissions

### Access Control

**Creating Evidence:**
- Admin, Partner, Manager, Senior Associate, Associate, Support Staff
- Can create evidence linked to their engagements

**Approving Evidence:**
- Owner can approve their own evidence
- Manager+ can approve team evidence
- Admin can approve any evidence

**Accessing Evidence:**
- Owner can always access
- Managers can access team's evidence
- Partners can access firm evidence
- Admin can access all

**Deleting Evidence:**
- Owner can delete draft evidence
- Admin can delete any draft
- Posted evidence cannot be deleted (only archived)

### File Security

**PDF Files:**
- Stored outside web root
- Access controlled via API with permission checks
- Path verified to prevent directory traversal
- Access logged for audit
- Never served directly from filesystem

**Thumbnails:**
- Generated on-demand
- Cached after generation
- Watermarked with "Draft" if not approved
- Security headers on downloads

---

## 💾 Storage Structure

```
./storage/evidence/
  ├── {user_id}/
  │   ├── 2025/
  │   │   ├── 01/
  │   │   │   ├── 1707900000_scan.jpg (original image)
  │   │   │   ├── 1707900000_enhanced.pdf (processed PDF)
  │   │   │   └── 1707900000_thumbnail.jpg
  │   │   ├── 02/
  │   │   ├── 03/
  │   │   │   ├── 1710492000_scan.jpg
  │   │   │   ├── 1710492000_enhanced.pdf
  │   │   │   └── 1710492000_thumbnail.jpg
  │   │   └── ...
  │   └── ...
  └── ...

Organized by: user → year → month → files
Allows fast bulk operations and cleanup.
```

---

## 📈 Metrics & Monitoring

### Evidence Metrics

```
Total Evidence Collected
- Per user
- Per engagement
- Per category
- Per time period

Quality Metrics
- Average file size
- OCR accuracy
- Processing time
- Page count distribution

Usage Metrics
- Documents posted
- Documents referenced
- Search frequency
- Average time to approval
- Rejection rate
```

### Performance Targets

```
Image Upload: < 2 seconds (with compression)
PDF Generation: < 5 seconds (enhanced)
OCR Processing: < 10 seconds (professional)
Search Query: < 1 second (indexed)
Reference Creation: < 500ms
```

---

## 🚀 Implementation Roadmap

### Phase 1 (Foundation)
- ✅ Basic scan and PDF conversion
- ✅ Evidence model and database
- ✅ Approval workflow
- ✅ Category storage

### Phase 2 (Enhancements)
- Image enhancement (contrast, straightening)
- OCR text extraction
- Full-text search indexing
- Thumbnail generation

### Phase 3 (Integration)
- Reference in audit findings
- Timeline view
- Engagement dashboard integration
- Search across evidence

### Phase 4 (Advanced)
- Batch operations
- Scheduled cleanup
- Evidence analytics
- AI-powered categorization
- Mobile optimizations

### Phase 5 (Intelligence)
- Anomaly detection
- Duplicate detection
- Auto-categorization
- Smart tagging

---

## 📚 User Guide

### For Field Staff

1. **Capturing Documents**
   - Use well-lit environment
   - Keep document flat
   - Align with borders
   - Avoid shadows/glare
   - Take multiple shots if needed

2. **Creating Evidence**
   - Enter accurate document date (not scan date)
   - Use clear, descriptive title
   - Add relevant tags for search
   - Select correct engagement
   - Choose appropriate category

3. **Approval Process**
   - Review thumbnail/PDF
   - Check quality and clarity
   - Add approval notes if needed
   - Approve when satisfied
   - Post to final category

### For Partners/Managers

1. **Reviewing Evidence**
   - Check quality standards
   - Verify categorization
   - Ensure proper linking
   - Approve batch scans

2. **Using Evidence**
   - Search for supporting documents
   - Reference in findings
   - Link to engagement
   - Track usage

3. **Analytics**
   - Monitor evidence collection
   - Review approval metrics
   - Analyze evidence coverage
   - Identify gaps

---

## ❓ FAQ

**Q: What if I need to correct a document date after scanning?**
A: Edit the evidence record before posting. Once posted, date is locked to maintain chronological integrity.

**Q: Can I rescan a document?**
A: If rejected, you can create a new scan. Original stays in history as rejected. Both visible to admin.

**Q: How long are PDFs retained?**
A: Based on client retention policy (default 7 years). Archives automatically after period.

**Q: Can multiple people approve evidence?**
A: Only creator approves. Manager/Admin cannot override approval status.

**Q: What if document is multiple pages?**
A: Specify page count and ensure all pages are clear. OCR processes all pages for searchability.

**Q: How do I search across all categories?**
A: Use main search endpoint without category filter. Returns results from all categories.

**Q: Can evidence be linked to multiple findings?**
A: Yes. Each link creates a reference. Evidence shows all references.

**Q: What happens if I delete a referenced evidence?**
A: Cannot delete posted/referenced evidence. Must be unlinked first.

---

## 🔧 Technical Configuration

### Environment Variables

```env
# Evidence Storage
EVIDENCE_STORAGE_PATH=./storage/evidence
EVIDENCE_MAX_FILE_SIZE_MB=50
EVIDENCE_RETENTION_YEARS=7

# PDF Processing
PDF_QUALITY_DEFAULT=enhanced
OCR_ENABLED=true
THUMBNAIL_SIZE=300x400

# Search
SEARCH_INDEX_BATCH_SIZE=100
SEARCH_TIMEOUT_SECONDS=10

# Performance
BATCH_UPLOAD_MAX_FILES=20
CONCURRENT_PROCESSORS=4
```

### Database Migrations

```sql
-- Create DocumentEvidence table
CREATE TABLE document_evidence (
  id INT PRIMARY KEY AUTO_INCREMENT,
  document_date DATE NOT NULL INDEX,
  title VARCHAR(255) NOT NULL,
  description TEXT,
  ... [full schema from models.py]
  INDEX idx_document_date (document_date),
  INDEX idx_approval_status (approval_status),
  INDEX idx_category_posted (category_posted),
  INDEX idx_created_by (created_by_user_id)
);

-- Create EvidenceReference table
CREATE TABLE evidence_references (
  id INT PRIMARY KEY AUTO_INCREMENT,
  evidence_id INT NOT NULL INDEX,
  engagement_id VARCHAR(50) INDEX,
  reference_type VARCHAR(50) NOT NULL INDEX,
  reference_date DATETIME DEFAULT NOW(),
  ... [full schema from models.py]
  FOREIGN KEY (evidence_id) REFERENCES document_evidence(id)
);
```

---

## 📞 Support & Troubleshooting

### Common Issues

**Issue: PDF quality is poor**
- Solution: Try PROFESSIONAL quality level
- Ensure good lighting when capturing
- Hold camera steady

**Issue: Search not finding documents**
- Solution: OCR may not have completed
- Check searchable_text field is populated
- Search on title/description instead

**Issue: Evidence not appearing in category**
- Solution: Verify approval_status = "posted"
- Check category_posted matches query
- Verify user has access permission

**Issue: Batch upload fails**
- Solution: Try smaller batches (< 5 files)
- Check file sizes < max limit
- Verify network connectivity

---

**Document Version:** 1.0  
**Last Updated:** November 27, 2025  
**Status:** PRODUCTION READY
