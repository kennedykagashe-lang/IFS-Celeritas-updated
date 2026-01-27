# Mobile Document Evidence - API Examples & Testing Guide

## 🔌 API Overview

All endpoints require authentication with Bearer token.  
Base URL: `http://localhost:8000/api/v1/evidence`

---

## 1️⃣ Scanning Documents

### Scan Document & Create Evidence

**Endpoint:**
```http
POST /evidence/scan-and-create
Content-Type: multipart/form-data
```

**Request (Python with requests library):**
```python
import requests
from datetime import date

# Prepare file
with open("bank_statement.jpg", "rb") as f:
    files = {
        "image_file": f,
    }
    data = {
        "document_date": "2025-03-15",
        "title": "Bank Statement March 2025",
        "description": "Client ABC bank reconciliation",
        "engagement_id": "E2025-ABC1",
        "client_id": 1,
        "evidence_category": "bank_reconciliation",
        "tags": '["bank", "reconciliation", "march"]',
        "pdf_quality": "enhanced"
    }
    
    headers = {
        "Authorization": "Bearer YOUR_TOKEN_HERE"
    }
    
    response = requests.post(
        "http://localhost:8000/api/v1/evidence/scan-and-create",
        files=files,
        data=data,
        headers=headers
    )

# Response
print(response.json())
```

**Request (JavaScript with fetch):**
```javascript
const formData = new FormData();
formData.append("document_date", "2025-03-15");
formData.append("title", "Bank Statement March 2025");
formData.append("description", "Client ABC bank reconciliation");
formData.append("engagement_id", "E2025-ABC1");
formData.append("client_id", 1);
formData.append("evidence_category", "bank_reconciliation");
formData.append("tags", JSON.stringify(["bank", "reconciliation"]));
formData.append("pdf_quality", "enhanced");

const imageInput = document.getElementById("imageFile");
formData.append("image_file", imageInput.files[0]);

const response = await fetch(
    "http://localhost:8000/api/v1/evidence/scan-and-create",
    {
        method: "POST",
        headers: {
            "Authorization": `Bearer ${token}`
        },
        body: formData
    }
);

const evidence = await response.json();
console.log(evidence);
```

**Response:**
```json
{
    "id": 123,
    "document_date": "2025-03-15",
    "title": "Bank Statement March 2025",
    "description": "Client ABC bank reconciliation",
    "engagement_id": "E2025-ABC1",
    "client_id": 1,
    "category_posted": null,
    "tags": ["bank", "reconciliation", "march"],
    "original_scan_url": "/api/v1/evidence/files/scans/42/2025/03/1710542400_bank_statement.jpg",
    "pdf_file_url": "/api/v1/evidence/files/pdfs/42/2025/03/1710542400_enhanced.pdf",
    "thumbnail_url": "/api/v1/evidence/files/thumbnails/42/2025/03/1710542400_thumbnail.jpg",
    "file_size_mb": 2.5,
    "page_count": 1,
    "approval_status": "draft",
    "created_by_user_id": 42,
    "created_at": "2025-03-15T14:20:00Z",
    "approved_by_user_id": null,
    "approved_at": null,
    "approval_notes": null,
    "posted_at": null,
    "image_metadata": {
        "camera": "back",
        "orientation": "portrait",
        "brightness": 0.8
    },
    "extracted_text": "Bank Statement March 2025...",
    "searchable_text": "Bank Statement March 2025...",
    "reference_count": 0,
    "last_accessed_at": null,
    "access_count": 0
}
```

---

## 2️⃣ Approval Workflow

### Get Draft Evidence (Pending Approval)

**Endpoint:**
```http
GET /evidence/drafts?skip=0&limit=10&sort_by=document_date
```

**Request (cURL):**
```bash
curl -X GET \
  "http://localhost:8000/api/v1/evidence/drafts?limit=10&sort_by=document_date" \
  -H "Authorization: Bearer YOUR_TOKEN_HERE"
```

**Response:**
```json
[
    {
        "id": 123,
        "document_date": "2025-03-15",
        "title": "Bank Statement March 2025",
        "approval_status": "draft",
        "created_at": "2025-03-15T14:20:00Z",
        "created_by_user_id": 42,
        "thumbnail_url": "/api/v1/evidence/files/thumbnails/42/2025/03/1710542400_thumbnail.jpg",
        "file_size_mb": 2.5,
        "tags": ["bank", "reconciliation"]
    },
    {
        "id": 124,
        "document_date": "2025-03-14",
        "title": "Invoice ABC Corp",
        "approval_status": "draft",
        "created_at": "2025-03-15T14:15:00Z",
        "created_by_user_id": 42,
        "thumbnail_url": "/api/v1/evidence/files/thumbnails/42/2025/03/1710542100_thumbnail.jpg",
        "file_size_mb": 1.8,
        "tags": ["invoice", "client"]
    }
]
```

### Approve Evidence

**Endpoint:**
```http
POST /evidence/{evidence_id}/approve
Content-Type: application/json
```

**Request (Python):**
```python
import requests

evidence_id = 123

response = requests.post(
    f"http://localhost:8000/api/v1/evidence/{evidence_id}/approve",
    json={
        "evidence_id": evidence_id,
        "approved": True,
        "approval_notes": "Clear image, good quality. Ready to post."
    },
    headers={
        "Authorization": "Bearer YOUR_TOKEN_HERE"
    }
)

print(response.json())
```

**Request (JavaScript):**
```javascript
const evidenceId = 123;

const response = await fetch(
    `http://localhost:8000/api/v1/evidence/${evidenceId}/approve`,
    {
        method: "POST",
        headers: {
            "Authorization": `Bearer ${token}`,
            "Content-Type": "application/json"
        },
        body: JSON.stringify({
            evidence_id: evidenceId,
            approved: true,
            approval_notes: "Clear image, good quality."
        })
    }
);

const evidence = await response.json();
```

**Response:**
```json
{
    "id": 123,
    "document_date": "2025-03-15",
    "title": "Bank Statement March 2025",
    "approval_status": "approved",
    "created_at": "2025-03-15T14:20:00Z",
    "approved_by_user_id": 42,
    "approved_at": "2025-03-15T14:25:00Z",
    "approval_notes": "Clear image, good quality. Ready to post.",
    ...
}
```

### Reject Evidence

**Request (Python):**
```python
response = requests.post(
    f"http://localhost:8000/api/v1/evidence/{evidence_id}/approve",
    json={
        "evidence_id": evidence_id,
        "approved": False,
        "reject_reason": "Image too blurry, please rescan"
    },
    headers={
        "Authorization": "Bearer YOUR_TOKEN_HERE"
    }
)
```

**Response:**
```json
{
    "id": 123,
    "approval_status": "rejected",
    "rejected_at": "2025-03-15T14:26:00Z",
    "rejection_reason": "Image too blurry, please rescan",
    ...
}
```

---

## 3️⃣ Posting to Categories

### Post Approved Evidence

**Endpoint:**
```http
POST /evidence/{evidence_id}/post
Content-Type: application/json
```

**Request (Python):**
```python
response = requests.post(
    f"http://localhost:8000/api/v1/evidence/{evidence_id}/post",
    json={
        "evidence_id": evidence_id,
        "target_category": "bank_reconciliation"
    },
    headers={
        "Authorization": "Bearer YOUR_TOKEN_HERE"
    }
)

evidence = response.json()
print(f"Posted to {evidence['category_posted']}")
```

**Response:**
```json
{
    "id": 123,
    "approval_status": "posted",
    "category_posted": "bank_reconciliation",
    "posted_at": "2025-03-15T14:30:00Z",
    "posted_to_category": "bank_reconciliation",
    ...
}
```

---

## 4️⃣ Browsing Evidence

### Get Evidence by Category

**Endpoint:**
```http
GET /evidence/by-category/{category}?engagement_id=E2025-ABC1&sort_by=document_date&limit=20
```

**Request (cURL):**
```bash
curl -X GET \
  "http://localhost:8000/api/v1/evidence/by-category/bank_reconciliation?engagement_id=E2025-ABC1&sort_by=document_date&limit=20" \
  -H "Authorization: Bearer YOUR_TOKEN_HERE"
```

**Request (JavaScript):**
```javascript
const params = new URLSearchParams({
    engagement_id: "E2025-ABC1",
    sort_by: "document_date",
    limit: 20
});

const response = await fetch(
    `http://localhost:8000/api/v1/evidence/by-category/bank_reconciliation?${params}`,
    {
        headers: {
            "Authorization": `Bearer ${token}`
        }
    }
);

const evidence = await response.json();
```

**Response:**
```json
[
    {
        "id": 130,
        "document_date": "2025-03-15",
        "title": "Bank Statement - March 2025",
        "category_posted": "bank_reconciliation",
        "engagement_id": "E2025-ABC1",
        "pdf_file_url": "/api/v1/evidence/files/pdfs/...",
        "thumbnail_url": "/api/v1/evidence/files/thumbnails/...",
        "file_size_mb": 2.5,
        "posted_at": "2025-03-15T14:30:00Z",
        "reference_count": 2
    },
    {
        "id": 128,
        "document_date": "2025-03-01",
        "title": "Bank Statement - February 2025",
        "category_posted": "bank_reconciliation",
        "engagement_id": "E2025-ABC1",
        "pdf_file_url": "/api/v1/evidence/files/pdfs/...",
        "thumbnail_url": "/api/v1/evidence/files/thumbnails/...",
        "file_size_mb": 2.4,
        "posted_at": "2025-03-10T10:15:00Z",
        "reference_count": 1
    }
]
```

---

## 5️⃣ Searching Evidence

### Full-Text Search

**Endpoint:**
```http
GET /evidence/search?query=bank+statement&categories=bank_reconciliation&from_date=2025-01-01&to_date=2025-03-31
```

**Request (Python):**
```python
response = requests.get(
    "http://localhost:8000/api/v1/evidence/search",
    params={
        "query": "bank statement",
        "categories": ["bank_reconciliation", "audit_evidence"],
        "from_date": "2025-01-01",
        "to_date": "2025-03-31",
        "limit": 20
    },
    headers={
        "Authorization": "Bearer YOUR_TOKEN_HERE"
    }
)

results = response.json()
for evidence in results:
    print(f"{evidence['document_date']}: {evidence['title']}")
```

**Response:**
```json
[
    {
        "id": 130,
        "document_date": "2025-03-15",
        "title": "Bank Statement - March 2025",
        "category_posted": "bank_reconciliation",
        "extracted_text": "Bank Statement March 2025 ABC Bank... Balance: $50,000...",
        "pdf_file_url": "/api/v1/evidence/files/pdfs/..."
    },
    {
        "id": 128,
        "document_date": "2025-03-01",
        "title": "Bank Statement - February 2025",
        "category_posted": "bank_reconciliation",
        "extracted_text": "Bank Statement February 2025 ABC Bank... Balance: $45,000...",
        "pdf_file_url": "/api/v1/evidence/files/pdfs/..."
    },
    {
        "id": 126,
        "document_date": "2025-02-15",
        "title": "Bank Reconciliation February",
        "category_posted": "bank_reconciliation",
        "extracted_text": "Reconciliation of ABC Bank account for February...",
        "pdf_file_url": "/api/v1/evidence/files/pdfs/..."
    }
]
```

---

## 6️⃣ Evidence Details & References

### Get Evidence Details

**Endpoint:**
```http
GET /evidence/{evidence_id}
```

**Request (cURL):**
```bash
curl -X GET \
  "http://localhost:8000/api/v1/evidence/123" \
  -H "Authorization: Bearer YOUR_TOKEN_HERE"
```

**Response:**
```json
{
    "id": 123,
    "document_date": "2025-03-15",
    "title": "Bank Statement March 2025",
    "description": "Client ABC bank reconciliation",
    "engagement_id": "E2025-ABC1",
    "client_id": 1,
    "category_posted": "bank_reconciliation",
    "tags": ["bank", "reconciliation", "march"],
    "pdf_file_url": "/api/v1/evidence/files/pdfs/42/2025/03/1710542400_enhanced.pdf",
    "thumbnail_url": "/api/v1/evidence/files/thumbnails/42/2025/03/1710542400_thumbnail.jpg",
    "file_size_mb": 2.5,
    "page_count": 1,
    "approval_status": "posted",
    "created_by_user_id": 42,
    "created_at": "2025-03-15T14:20:00Z",
    "approved_by_user_id": 42,
    "approved_at": "2025-03-15T14:25:00Z",
    "approval_notes": "Clear image, good quality.",
    "posted_at": "2025-03-15T14:30:00Z",
    "image_metadata": {
        "camera": "back",
        "orientation": "portrait",
        "brightness": 0.8
    },
    "extracted_text": "Bank Statement March 2025... Balance: $50,000...",
    "searchable_text": "Bank Statement March 2025 bank reconciliation march...",
    "reference_count": 2,
    "last_accessed_at": "2025-03-15T15:40:00Z",
    "access_count": 3
}
```

### Get Evidence References

**Endpoint:**
```http
GET /evidence/{evidence_id}/references
```

**Request (Python):**
```python
response = requests.get(
    f"http://localhost:8000/api/v1/evidence/{evidence_id}/references",
    headers={
        "Authorization": "Bearer YOUR_TOKEN_HERE"
    }
)

references = response.json()
for ref in references:
    print(f"Used in: {ref['referenced_in_finding']} ({ref['reference_type']})")
```

**Response:**
```json
[
    {
        "id": 1,
        "evidence_id": 123,
        "referenced_in_engagement": "E2025-ABC1",
        "referenced_in_finding": "F2025-001",
        "reference_type": "audit_evidence",
        "reference_date": "2025-03-15T14:40:00Z",
        "reference_notes": "Supporting evidence for cash balance discrepancy"
    },
    {
        "id": 2,
        "evidence_id": 123,
        "referenced_in_engagement": "E2025-ABC1",
        "referenced_in_finding": "F2025-002",
        "reference_type": "audit_evidence",
        "reference_date": "2025-03-15T14:45:00Z",
        "reference_notes": "Evidence of reconciliation process"
    }
]
```

---

## 7️⃣ Referencing Evidence

### Reference Evidence in Finding

**Endpoint:**
```http
POST /evidence/{evidence_id}/reference?finding_id=F2025-001&reference_type=audit_evidence
```

**Request (Python):**
```python
response = requests.post(
    f"http://localhost:8000/api/v1/evidence/{evidence_id}/reference",
    params={
        "finding_id": "F2025-001",
        "reference_type": "audit_evidence",
        "reference_notes": "Supporting evidence for cash discrepancy"
    },
    headers={
        "Authorization": "Bearer YOUR_TOKEN_HERE"
    }
)

reference = response.json()
print(f"Evidence referenced in {reference['referenced_in_finding']}")
```

**Response:**
```json
{
    "id": 1,
    "evidence_id": 123,
    "referenced_in_finding": "F2025-001",
    "reference_type": "audit_evidence",
    "reference_date": "2025-03-15T14:40:00Z",
    "reference_notes": "Supporting evidence for cash discrepancy"
}
```

---

## 8️⃣ Mobile-Specific Endpoints

### Batch Upload Multiple Documents

**Endpoint:**
```http
POST /mobile/evidence/batch-upload
Content-Type: multipart/form-data
```

**Request (JavaScript):**
```javascript
const formData = new FormData();

// Add multiple image files
const imageFiles = document.getElementById("multiImageInput").files;
for (let i = 0; i < imageFiles.length; i++) {
    formData.append("files", imageFiles[i]);
}

// Add shared metadata
const metadata = {
    engagement_id: "E2025-ABC1",
    category: "field_visit_notes",
    documents: [
        {
            date: "2025-03-15",
            title: "Field Visit Notes - Day 1"
        },
        {
            date: "2025-03-15",
            title: "Equipment Verification Photos"
        },
        {
            date: "2025-03-15",
            title: "Inventory Count Documentation"
        }
    ]
};

formData.append("metadata_json", JSON.stringify(metadata));

const response = await fetch(
    "http://localhost:8000/api/v1/mobile/evidence/batch-upload",
    {
        method: "POST",
        headers: {
            "Authorization": `Bearer ${token}`
        },
        body: formData
    }
);

const result = await response.json();
console.log(`Created ${result.created} evidence records`);
```

**Response:**
```json
{
    "created": 3,
    "evidence": [
        {
            "id": 145,
            "document_date": "2025-03-15",
            "title": "Field Visit Notes - Day 1",
            "approval_status": "draft",
            "category_posted": null,
            "pdf_file_url": "/api/v1/evidence/files/pdfs/..."
        },
        {
            "id": 146,
            "document_date": "2025-03-15",
            "title": "Equipment Verification Photos",
            "approval_status": "draft",
            "category_posted": null,
            "pdf_file_url": "/api/v1/evidence/files/pdfs/..."
        },
        {
            "id": 147,
            "document_date": "2025-03-15",
            "title": "Inventory Count Documentation",
            "approval_status": "draft",
            "category_posted": null,
            "pdf_file_url": "/api/v1/evidence/files/pdfs/..."
        }
    ]
}
```

### Mobile Pending Approval

**Endpoint:**
```http
GET /mobile/evidence/pending-approval?limit=5
```

**Request:**
```javascript
const response = await fetch(
    "http://localhost:8000/api/v1/mobile/evidence/pending-approval?limit=5",
    {
        headers: {
            "Authorization": `Bearer ${token}`
        }
    }
);

const pending = await response.json();
```

**Response:**
```json
[
    {
        "id": 147,
        "document_date": "2025-03-15",
        "title": "Inventory Count Documentation",
        "approval_status": "draft",
        "thumbnail_url": "/api/v1/evidence/files/thumbnails/...",
        "created_at": "2025-03-15T15:00:00Z"
    },
    {
        "id": 146,
        "document_date": "2025-03-15",
        "title": "Equipment Verification Photos",
        "approval_status": "draft",
        "thumbnail_url": "/api/v1/evidence/files/thumbnails/...",
        "created_at": "2025-03-15T14:55:00Z"
    }
]
```

---

## 9️⃣ Timeline & Analytics

### Get Evidence Timeline

**Endpoint:**
```http
GET /evidence/timeline?engagement_id=E2025-ABC1&from_date=2025-01-01&to_date=2025-03-31
```

**Request (cURL):**
```bash
curl -X GET \
  "http://localhost:8000/api/v1/evidence/timeline?engagement_id=E2025-ABC1" \
  -H "Authorization: Bearer YOUR_TOKEN_HERE"
```

**Response:**
```json
{
    "engagement_id": "E2025-ABC1",
    "date_range": {
        "from": "2025-01-01",
        "to": "2025-03-31"
    },
    "timeline": [
        {
            "date": "2025-03-15",
            "evidence": [
                {
                    "id": 130,
                    "title": "Bank Statement - March 2025",
                    "category": "bank_reconciliation",
                    "posted_at": "2025-03-15T14:30:00Z"
                },
                {
                    "id": 131,
                    "title": "Field Visit Notes",
                    "category": "field_visit_notes",
                    "posted_at": "2025-03-15T16:00:00Z"
                }
            ]
        },
        {
            "date": "2025-03-01",
            "evidence": [
                {
                    "id": 128,
                    "title": "Bank Statement - February 2025",
                    "category": "bank_reconciliation",
                    "posted_at": "2025-03-10T10:15:00Z"
                }
            ]
        }
    ]
}
```

---

## Error Responses

### 400 Bad Request
```json
{
    "detail": "Document date cannot be in the future"
}
```

### 401 Unauthorized
```json
{
    "detail": "Not authenticated"
}
```

### 403 Forbidden
```json
{
    "detail": "Not authorized to access this evidence"
}
```

### 404 Not Found
```json
{
    "detail": "Evidence not found"
}
```

---

## Testing Checklist

- [ ] Create evidence from image
- [ ] Get draft evidence
- [ ] Approve evidence
- [ ] Reject evidence
- [ ] Post to category
- [ ] Browse by category
- [ ] Search evidence
- [ ] Get evidence details
- [ ] Get references
- [ ] Reference in finding
- [ ] Batch upload
- [ ] Mobile pending approval
- [ ] Get timeline
- [ ] Download PDF
- [ ] Get thumbnail
- [ ] Test with different engagement IDs
- [ ] Test with different categories
- [ ] Test search with various queries
- [ ] Test date range filtering
- [ ] Test error conditions

---

**API Examples Version:** 1.0  
**Last Updated:** November 27, 2025  
**Ready for Testing & Integration**
