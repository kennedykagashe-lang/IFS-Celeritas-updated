# GUEST PORTAL SYSTEM - COMPREHENSIVE DOCUMENTATION

## Overview

The Guest Portal is a secure, view-only access system that allows external consultants, partners, and specialists to participate in audit engagements without access to sensitive firm data. Guests can:

✅ **View procedures** - Read-only access to all audit procedures  
✅ **View documents** - Web-based document viewing only  
❌ **Download documents** - Explicitly blocked with 403 Forbidden  
❌ **Modify anything** - Complete read-only access  
✅ **Secure access** - Unique tokens with expiration dates  
✅ **Full audit trail** - All access logged for compliance  

---

## Architecture

### Models (3 new SQLAlchemy models)

#### 1. GuestPortalAccess
```python
__tablename__ = "guest_portal_access"

# Guest Identity
- engagement_id: str (FK to engagements.id)
- guest_email: str (unique per engagement)
- guest_name: str
- guest_title: str (optional - job title/role)

# Access Control
- access_token: str (unique, base64-encoded)
- reason_for_access: str (audit trail)
- expiration_date: datetime (when access ends)
- is_active: bool (soft deactivation)

# Audit Trail
- date_added: datetime
- date_revoked: datetime (null if still active)
- added_by_user_id: int (FK to users.id)
- revoked_by_user_id: int (FK to users.id, nullable)
- updated_by_user_id: int (FK to users.id, nullable)
```

#### 2. GuestDocumentView
```python
__tablename__ = "guest_document_views"

# Records every document view
- guest_access_id: int (FK to guest_portal_access.id)
- document_id: int
- document_name: str (snapshot at view time)
- view_timestamp: datetime
- view_duration_seconds: int (optional)
```

#### 3. GuestAccessAudit
```python
__tablename__ = "guest_access_audits"

# Complete audit trail of all guest activities
- guest_access_id: int (FK to guest_portal_access.id)
- action: str (VERIFY_TOKEN, VIEW_PROCEDURES, VIEW_DOCUMENT, ATTEMPT_DOWNLOAD, etc.)
- resource_type: str (ACCESS_TOKEN, PROCEDURES, DOCUMENTS, DOCUMENT, etc.)
- resource_id: str (ID of accessed resource)
- access_timestamp: datetime (when action occurred)
- ip_address: str (optional, for security)
```

### Schemas (4 new Pydantic schemas)

```python
# Request/Response Models
GuestPortalAccessBase - Base guest info
GuestPortalAccessCreate - Request to add guest (includes expiration_date)
GuestPortalAccessOut - Response with full details
GuestDocumentViewOut - Document view audit record
GuestAccessAuditOut - Access audit trail record
```

---

## API ENDPOINTS (15 total)

### 1. GUEST MANAGEMENT (Admin/Partner/Manager only)

#### Add Guest to Engagement
```
POST /api/v1/guest/guests/add
Authorization: Required (Admin, Partner, or Manager)

Request Body:
{
    "engagement_id": "A2025-ABC123",
    "guest_email": "consultant@external.com",
    "guest_name": "John Consultant",
    "guest_title": "External Auditor",
    "reason": "ISO 9001 Compliance Review",
    "expiration_date": "2025-12-31T23:59:59"
}

Response (201 Created):
{
    "id": 1,
    "engagement_id": "A2025-ABC123",
    "guest_email": "consultant@external.com",
    "guest_name": "John Consultant",
    "guest_title": "External Auditor",
    "access_token": "QTIwMjUtQUJDMTIzOmNvbnN1bHRhbnRAZXh0ZXJuYWwuY29tOmFiY2RlZjEyMzQ1Ng==",
    "expiration_date": "2025-12-31T23:59:59",
    "is_active": true,
    "date_added": "2025-11-27T10:00:00",
    "date_revoked": null
}
```

#### List Engagement Guests
```
GET /api/v1/guest/guests/{engagement_id}
Authorization: Required (Admin, Partner, or Manager)

Response (200 OK):
[
    {
        "id": 1,
        "engagement_id": "A2025-ABC123",
        "guest_email": "consultant@external.com",
        "guest_name": "John Consultant",
        "is_active": true,
        "date_added": "2025-11-27T10:00:00"
    },
    {
        "id": 2,
        "engagement_id": "A2025-ABC123",
        "guest_email": "auditor@external.com",
        "guest_name": "Jane Auditor",
        "is_active": false,
        "date_added": "2025-10-15T14:30:00",
        "date_revoked": "2025-11-20T16:45:00"
    }
]
```

#### Update Guest Access
```
PUT /api/v1/guest/guests/{guest_access_id}
Authorization: Required (Admin, Partner, or Manager)

Request Body (any combination):
{
    "guest_title": "Lead Auditor",
    "reason": "Extended scope - additional testing",
    "expiration_date": "2025-12-31T23:59:59"
}

Note: Cannot change guest_email or engagement_id

Response (200 OK): Updated GuestPortalAccessOut
```

#### Revoke Guest Access
```
DELETE /api/v1/guest/guests/{guest_access_id}
Authorization: Required (Admin, Partner, or Manager)

Response (204 No Content)

Effect: Sets is_active=false, records date_revoked and revoked_by_user_id
```

---

### 2. GUEST ACCESS VERIFICATION (No auth required - token-based)

#### Verify Guest Token
```
GET /api/v1/guest/access/verify/{engagement_id}/{token}

Response (200 OK) if valid:
{
    "valid": true,
    "guest_email": "consultant@external.com",
    "guest_name": "John Consultant",
    "guest_title": "External Auditor",
    "engagement_id": "A2025-ABC123",
    "expires_at": "2025-12-31T23:59:59"
}

Response (401 Unauthorized) if invalid/expired:
{
    "detail": "Invalid or expired guest access token"
}
```

---

### 3. PROCEDURE VIEWING (Guest with valid token)

#### View All Procedures
```
GET /api/v1/guest/procedures/{engagement_id}/{token}

Response (200 OK):
[
    {
        "id": 1,
        "engagement_id": "A2025-ABC123",
        "procedure_code": "P01",
        "procedure_name": "Perform preliminary activities and procedures",
        "status": "In Progress",
        "responsible_user_id": 5
    },
    ...
]

Note: View-only access. All views logged in audit trail.
```

#### View Procedure Details
```
GET /api/v1/guest/procedures/{engagement_id}/{procedure_id}/{token}

Response (200 OK):
{
    "id": 1,
    "engagement_id": "A2025-ABC123",
    "procedure_code": "P01",
    "procedure_name": "Perform preliminary activities and procedures",
    "status": "In Progress",
    "description": "Conduct preliminary procedures...",
    "responsible_user_id": 5,
    "assigned_date": "2025-11-01T09:00:00"
}
```

---

### 4. DOCUMENT VIEWING (Guest with valid token - WEB-BASED ONLY)

#### View Document List
```
GET /api/v1/guest/documents/{engagement_id}/{token}

Response (200 OK):
[
    {
        "id": 1,
        "document_name": "Audit Plan 2025",
        "document_type": "PDF",
        "file_size_mb": 2.5,
        "upload_date": "2025-11-01T10:00:00",
        "related_procedure": 1,
        "access_type": "VIEW_ONLY",
        "download_allowed": false,
        "view_url": "/api/v1/guest/documents/view/A2025-ABC123/1/{token}"
    },
    ...
]

Note: Metadata only. Document contents accessed via view_url.
```

#### View Document (Web-Based)
```
GET /api/v1/guest/documents/view/{engagement_id}/{document_id}/{token}

Response (200 OK):
{
    "id": 1,
    "document_name": "Audit Plan 2025",
    "document_type": "PDF",
    "file_size_mb": 2.5,
    "upload_date": "2025-11-01T10:00:00",
    "content_preview": "PDF content preview...",
    "access_type": "VIEW_ONLY",
    "download_allowed": false,
    "restrictions": {
        "download": "BLOCKED - This is a view-only session",
        "printing": "Restricted - Browser print-to-PDF only",
        "copying": "Restricted - Text copy not allowed",
        "modification": "Not allowed - Read-only access"
    },
    "message": "This document is displayed for viewing purposes only..."
}

Important: 
- Browser renders document inline (no save option)
- Download buttons are disabled
- User can print to PDF (browser's built-in function only)
- No API-level download capability
```

#### Attempt Document Download (Blocked)
```
GET /api/v1/guest/documents/download/{engagement_id}/{document_id}/{token}

Response (403 Forbidden):
{
    "detail": "Download not permitted for guest users. Use the view-only mode in your browser."
}

Security Feature: Blocks any programmatic download attempts
```

---

### 5. AUDIT & REPORTING (Admin/Partner/Manager only)

#### View Access Audit Log
```
GET /api/v1/guest/audit-log/{engagement_id}
Authorization: Required (Admin, Partner, or Manager)

Response (200 OK):
[
    {
        "id": 1,
        "guest_access_id": 1,
        "action": "VERIFY_TOKEN",
        "resource_type": "ACCESS_TOKEN",
        "resource_id": null,
        "access_timestamp": "2025-11-27T10:15:00",
        "ip_address": null
    },
    {
        "id": 2,
        "guest_access_id": 1,
        "action": "VIEW_DOCUMENT",
        "resource_type": "DOCUMENT",
        "resource_id": "1",
        "access_timestamp": "2025-11-27T10:16:30",
        "ip_address": null
    },
    {
        "id": 3,
        "guest_access_id": 1,
        "action": "ATTEMPT_DOWNLOAD",
        "resource_type": "DOCUMENT",
        "resource_id": "1",
        "access_timestamp": "2025-11-27T10:17:00",
        "ip_address": null
    }
]

Tracked Actions:
- VERIFY_TOKEN: Guest verified their access
- VIEW_PROCEDURES: Viewed procedure list
- VIEW_PROCEDURE_DETAIL: Viewed individual procedure
- VIEW_DOCUMENT_LIST: Viewed available documents
- VIEW_DOCUMENT: Viewed document content
- ATTEMPT_DOWNLOAD: Tried to download (blocked)
- ADD_GUEST: Guest added to engagement
- REVOKE_GUEST: Guest access revoked
```

#### View Document Access Log
```
GET /api/v1/guest/document-views/{engagement_id}
Authorization: Required (Admin, Partner, or Manager)

Response (200 OK):
[
    {
        "id": 1,
        "guest_access_id": 1,
        "document_id": 1,
        "document_name": "Audit Plan 2025",
        "view_timestamp": "2025-11-27T10:16:30",
        "view_duration_seconds": 180
    },
    {
        "id": 2,
        "guest_access_id": 1,
        "document_id": 2,
        "document_name": "Risk Assessment",
        "view_timestamp": "2025-11-27T10:18:00",
        "view_duration_seconds": 240
    }
]

Use Case: Track which documents guests reviewed and for how long
```

#### Get Access Summary
```
GET /api/v1/guest/access-summary/{engagement_id}
Authorization: Required (Admin, Partner, or Manager)

Response (200 OK):
{
    "engagement_id": "A2025-ABC123",
    "total_guests": 2,
    "active_guests": 1,
    "revoked_guests": 1,
    "total_document_views": 15,
    "unique_documents_viewed": 8,
    "most_viewed_document": 1,
    "guest_list": [
        {
            "name": "John Consultant",
            "email": "consultant@external.com",
            "title": "External Auditor",
            "status": "ACTIVE",
            "date_added": "2025-11-27T10:00:00",
            "expiration": "2025-12-31T23:59:59"
        },
        {
            "name": "Jane Auditor",
            "email": "auditor@external.com",
            "title": "Quality Reviewer",
            "status": "REVOKED",
            "date_added": "2025-10-15T14:30:00",
            "expiration": "2025-11-30T23:59:59"
        }
    ]
}

Use Case: Quick overview of guest access for engagement
```

---

### 6. ENGAGEMENT EDITING INTEGRATION

#### Add Guest When Editing Engagement
```
POST /api/v1/guest/engagement/{engagement_id}/add-guest
Authorization: Required (Admin, Partner, or Manager)

Request Body: Same as /guests/add endpoint
Response (201 Created): GuestPortalAccessOut

Use Case: When editing engagement details, add guests directly
```

#### Remove Guest When Editing Engagement
```
DELETE /api/v1/guest/engagement/{engagement_id}/remove-guest/{guest_email}
Authorization: Required (Admin, Partner, or Manager)

Response (204 No Content)

Effect: Revokes guest access immediately

Use Case: When editing engagement details, remove guests
```

---

## USAGE FLOW

### For Engagement Manager (Adding Guest)

1. **Open Engagement Edit Screen**
   - Navigate to engagement details

2. **Add Guest Email**
   ```
   POST /api/v1/guest/guests/add
   {
       "engagement_id": "A2025-ABC123",
       "guest_email": "consultant@external.com",
       "guest_name": "John Consultant",
       "guest_title": "External Auditor",
       "reason": "ISO compliance review",
       "expiration_date": "2025-12-31T23:59:59"
   }
   ```

3. **System Returns Access Token**
   - Unique, secure token generated
   - Share with guest (via email, secure message, etc.)
   - Database records all details

4. **Manage Guests**
   - View list: `GET /api/v1/guest/guests/{engagement_id}`
   - Revoke: `DELETE /api/v1/guest/guests/{guest_access_id}`
   - Update expiration: `PUT /api/v1/guest/guests/{guest_access_id}`

### For Guest (Accessing Portal)

1. **Receive Token**
   - Get unique access token from engagement manager
   - Token format: base64-encoded string

2. **Verify Access**
   ```
   GET /api/v1/guest/access/verify/A2025-ABC123/{token}
   ```
   - Returns guest details and expiration date
   - Confirms access is valid

3. **View Procedures**
   ```
   GET /api/v1/guest/procedures/A2025-ABC123/{token}
   ```
   - Read all audit procedures
   - View-only (cannot modify)

4. **View Documents**
   ```
   GET /api/v1/guest/documents/A2025-ABC123/{token}
   ```
   - See available documents
   - Click to view in browser

5. **Web-Based Document Viewing**
   ```
   GET /api/v1/guest/documents/view/A2025-ABC123/1/{token}
   ```
   - Document displays in browser
   - No download option available
   - Can print to PDF (browser function)

### For Compliance Officer (Audit)

1. **Check Guest Access**
   ```
   GET /api/v1/guest/access-summary/A2025-ABC123
   ```
   - See all guests, expiration dates, access status

2. **Review Access Log**
   ```
   GET /api/v1/guest/audit-log/A2025-ABC123
   ```
   - Complete timeline of all guest activities
   - Tracks verification, views, download attempts

3. **Document Access Report**
   ```
   GET /api/v1/guest/document-views/A2025-ABC123
   ```
   - Which documents guests viewed
   - When and for how long

---

## SECURITY FEATURES

### 1. Token-Based Access
- **Unique Token**: Each guest gets unique base64-encoded token
- **Format**: `{engagement_id}:{email}:{random_hex_secret}`
- **Validation**: Token verified on every request
- **Expiration**: Tokens expire at specified date
- **Revocation**: Can revoke immediately via API

### 2. Download Prevention
- **API Level**: `/documents/download` endpoint returns 403 Forbidden
- **UI Level**: Document view endpoint explicitly blocks downloads
- **Message**: Clear error message explaining restriction
- **Audit**: Download attempts logged for security review

### 3. View-Only Access
- **No Modifications**: Procedures and documents are read-only
- **No Deletions**: Guests cannot delete anything
- **No Uploads**: Guests cannot upload documents
- **No Changes**: Guests cannot modify engagement data

### 4. Comprehensive Audit Trail
- **Guest Addition**: Logged with who added and when
- **All Access**: Every procedure/document view logged
- **Failed Attempts**: Download attempts logged
- **Revocation**: When/who revoked access logged

### 5. Soft Deactivation
- **Non-Destructive**: Guest records never deleted
- **Reversible**: Can reactivate if needed
- **Audit**: Records when/who deactivated
- **History**: Access history preserved

---

## DATABASE SCHEMA

### Relationships
```
GuestPortalAccess (1) ──→ Engagement (M)
GuestPortalAccess (1) ──→ User (added_by)
GuestPortalAccess (1) ──→ User (revoked_by)
GuestPortalAccess (1) ──→ User (updated_by)

GuestDocumentView (1) ──→ GuestPortalAccess (M)
GuestAccessAudit (1) ──→ GuestPortalAccess (M)
```

### Unique Constraints
```
UNIQUE(engagement_id, guest_email) on GuestPortalAccess
UNIQUE(access_token) on GuestPortalAccess
```

### Indexes
- engagement_id (faster lookups by engagement)
- guest_email (faster lookups by email)
- is_active (efficient filtering)
- access_token (fast token verification)
- expiration_date (identify expired tokens)
- action (on GuestAccessAudit for audit queries)
- access_timestamp (on GuestAccessAudit for timeline queries)

---

## COMPLIANCE & STANDARDS

### ISA/ISQM Compliance
✅ **Complete Audit Trail**: All access logged and traceable  
✅ **Access Control**: Only authorized roles can manage guests  
✅ **Data Restriction**: Guests cannot access sensitive data  
✅ **Segregation**: Guest access isolated from firm staff  

### GDPR/Privacy
✅ **Purpose Limitation**: Access only for stated purpose  
✅ **Data Minimization**: Only necessary data shared  
✅ **Access Control**: Restricted to engagement data only  
✅ **Right to Revoke**: Can revoke access anytime  

### SOC 2/Security
✅ **Encryption**: Tokens are base64 (recommended to use HTTPS)  
✅ **Authentication**: Token-based (no passwords)  
✅ **Authorization**: View-only, cannot modify  
✅ **Monitoring**: All access logged  

---

## CONFIGURATION

### Settings (in config.py)
```python
GUEST_PORTAL_ENABLED = True
GUEST_TOKEN_EXPIRY_DAYS = 30  # Default expiration if not specified
GUEST_SESSION_TIMEOUT = 60  # Minutes of inactivity before logout
ALLOW_GUEST_PRINT = True  # Allow browser print-to-PDF
ALLOW_GUEST_VIEW_PROCEDURES = True
ALLOW_GUEST_VIEW_DOCUMENTS = True
BLOCK_GUEST_DOWNLOADS = True  # Always block downloads
```

---

## ERROR HANDLING

### Invalid/Expired Token (401)
```json
{
    "detail": "Invalid or expired guest access token"
}
```

### Engagement Not Found (404)
```json
{
    "detail": "Engagement not found"
}
```

### Document Not Found (404)
```json
{
    "detail": "Document not found"
}
```

### Download Attempt (403)
```json
{
    "detail": "Download not permitted for guest users. Use the view-only mode in your browser."
}
```

### Insufficient Permissions (403)
```json
{
    "detail": "Not authenticated"
}
```

### Guest Already Exists (400)
```json
{
    "detail": "Guest consultant@external.com already has active access to this engagement"
}
```

---

## FUTURE ENHANCEMENTS

- [ ] Time-limited sessions (auto-logout after inactivity)
- [ ] IP whitelisting per guest
- [ ] Document access restrictions (by procedure/section)
- [ ] Email notifications on access/revocation
- [ ] Two-factor authentication for guest access
- [ ] Watermarking documents with guest email
- [ ] Export audit reports to PDF
- [ ] Real-time activity dashboard
- [ ] Guest feedback/comments on documents
- [ ] Rate limiting per guest

---

## TROUBLESHOOTING

### Guest Cannot Access Portal
1. Verify token is correct (case-sensitive)
2. Check expiration date hasn't passed
3. Verify guest_access.is_active = true
4. Verify engagement exists
5. Check /access/verify endpoint for error details

### Token Verification Fails
1. Token may be corrupted - request new one
2. Engagement ID must match URL parameter
3. Check for URL encoding issues (base64 characters)

### Documents Won't Display
1. Ensure document exists in engagement
2. Check document file_content is populated
3. Verify guest has active access to engagement

### Download Still Possible
1. Use /documents/download endpoint (returns 403)
2. Check browser's download settings
3. Document view response explicitly blocks downloads

---

## SUPPORT

For issues or questions:
1. Check audit log for access timeline
2. Verify token/engagement/guest records exist
3. Review error response details
4. Check main application logs

---

**Version**: 1.0  
**Last Updated**: 2025-11-27  
**Status**: Production Ready
