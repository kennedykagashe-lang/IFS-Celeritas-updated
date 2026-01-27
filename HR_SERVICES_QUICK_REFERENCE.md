# HR Services Module - Quick Reference Guide

**Last Updated:** November 27, 2025

---

## 🚀 Quick Start

### Server Status
```bash
# Server is running at:
http://127.0.0.1:8000

# Access API Documentation:
http://127.0.0.1:8000/docs

# All HR routes are under:
/api/v1/hr*
/api/v1/hr-*
```

---

## 📋 HR Work Steps & Signoff Module

### Get All HR Work Steps
```bash
GET /api/v1/hr-work-signoff/work-steps/catalog
```

**Response:**
```json
{
  "steps": [
    {
      "step_id": "HR-001",
      "step_code": "RECRUIT",
      "step_name": "Recruitment Planning",
      "description": "Define job requirements and position...",
      "phase": "Planning",
      "service_type": "Recruitment & Onboarding",
      "estimated_hours": 8
    }
  ]
}
```

### Initialize Work Steps for Engagement
```bash
POST /api/v1/hr-work-signoff/work-steps/{engagement_id}/initialize

{
  "service_type": "Recruitment & Onboarding",
  "start_phase": "Planning"
}
```

### Submit Work for Manager Review
```bash
POST /api/v1/hr-work-signoff/signoff/submit

{
  "step_id": "HR-001",
  "engagement_id": "A2025-ABC1",
  "preparation_notes": "Recruitment assessment completed",
  "evidence_submitted": [
    {
      "type": "document",
      "description": "Job analysis",
      "path": "/docs/job_analysis.pdf"
    }
  ]
}
```

### Manager Review & Comment
```bash
POST /api/v1/hr-work-signoff/signoff/manager-review

{
  "signoff_id": "sig-12345",
  "reviewer_comments": "Job requirements look good",
  "reviewer_status": "APPROVED",
  "review_hours": 2.5
}
```

### Partner Final Approval
```bash
POST /api/v1/hr-work-signoff/signoff/partner-approval

{
  "signoff_id": "sig-12345",
  "approver_comments": "Approved for next phase",
  "approver_status": "APPROVED",
  "approval_hours": 1
}
```

### Check Pending Reminders
```bash
GET /api/v1/hr-work-signoff/reminders/{engagement_id}
```

### View Audit Trail
```bash
GET /api/v1/hr-work-signoff/audit-trail/{engagement_id}
```

---

## 📚 HR Knowledge Base Module

### Search Knowledge Base Articles
```bash
GET /api/v1/hr-knowledge/knowledge-base/articles?category=leave&search=vacation
```

**Response:**
```json
{
  "articles": [
    {
      "article_id": "kb-001",
      "title": "Annual Leave Policy",
      "category": "Leave Management",
      "content": "Comprehensive guide to annual leave...",
      "keywords": ["vacation", "days off", "entitlement"],
      "related_articles": ["kb-002", "kb-003"]
    }
  ]
}
```

### Get Specific Article
```bash
GET /api/v1/hr-knowledge/knowledge-base/article/kb-001
```

### Get Step-by-Step Guidance
```bash
GET /api/v1/hr-knowledge/knowledge-base/steps/RECRUIT
```

**Response:**
```json
{
  "step_code": "RECRUIT",
  "step_name": "Recruitment Planning",
  "steps": [
    {
      "order": 1,
      "title": "Define Job Requirements",
      "description": "...",
      "related_articles": ["kb-001"]
    }
  ]
}
```

### Get Related Knowledge from Other Services
```bash
GET /api/v1/hr-knowledge/related-knowledge/integration/tax
```

**Response:**
```json
{
  "service_type": "tax",
  "references": [
    {
      "title": "Tax Implications of Benefits",
      "source": "Tax Services",
      "url": "/api/v1/tax/..."
    }
  ]
}
```

---

## 💬 HR Chatbot Module

### Create Chat Session
```bash
POST /api/v1/hr-chatbot/chatbot/session

{
  "user_id": 123,
  "engagement_id": "A2025-ABC1",
  "session_type": "text"
}
```

**Response:**
```json
{
  "session_id": "sess-abc123",
  "created_at": "2025-11-27T10:30:00Z",
  "engagement_id": "A2025-ABC1",
  "messages": []
}
```

### Send Text Message to Chatbot
```bash
POST /api/v1/hr-chatbot/chatbot/message

{
  "session_id": "sess-abc123",
  "message": "How do I apply for leave?",
  "message_type": "text",
  "engagement_id": "A2025-ABC1"
}
```

**Response:**
```json
{
  "message_id": "msg-12345",
  "session_id": "sess-abc123",
  "user_message": "How do I apply for leave?",
  "bot_response": "To apply for leave, follow these steps...",
  "confidence_score": 0.95,
  "suggested_articles": ["kb-001", "kb-002"],
  "timestamp": "2025-11-27T10:35:00Z"
}
```

### Send Voice Message
```bash
POST /api/v1/hr-chatbot/chatbot/voice-transcribe

Content-Type: multipart/form-data
file: <audio_file.wav>
session_id: sess-abc123
engagement_id: A2025-ABC1
```

**Response:**
```json
{
  "transcription": "How do I apply for leave?",
  "confidence": 0.92,
  "bot_response": "To apply for leave, follow these steps...",
  "audio_processing_time_ms": 245
}
```

### Get FAQ
```bash
GET /api/v1/hr-chatbot/chatbot/faq?category=leave&limit=10
```

**Response:**
```json
{
  "faqs": [
    {
      "question": "How much leave am I entitled to?",
      "answer": "Standard entitlement is 20 days per year...",
      "category": "Leave Management",
      "helpful_count": 234
    }
  ]
}
```

### Escalate to Human Support
```bash
POST /api/v1/hr-chatbot/chatbot/escalate

{
  "session_id": "sess-abc123",
  "reason": "Complex policy question",
  "priority": "medium",
  "message": "I need help with my specific situation..."
}
```

**Response:**
```json
{
  "ticket_id": "TKT-12345",
  "assigned_to": "hr_support_team",
  "estimated_wait": "5 minutes",
  "message": "Your request has been escalated to our HR team."
}
```

### Submit Chatbot Feedback
```bash
POST /api/v1/hr-chatbot/chatbot/feedback

{
  "session_id": "sess-abc123",
  "rating": 5,
  "feedback": "Very helpful and clear answers",
  "would_recommend": true
}
```

---

## 👤 HR User Management Routes

### Get User Cost Rate
```bash
GET /api/v1/hr/user/{user_id}/cost_rate
```

### Get User Performance Reviews
```bash
GET /api/v1/hr/user/{user_id}/reviews
```

### Post Performance Review
```bash
POST /api/v1/hr/performance_reviews

{
  "user_id": 123,
  "review_period": "Q4 2025",
  "rating": "Excellent",
  "comments": "Outstanding performance..."
}
```

### Post Training Record
```bash
POST /api/v1/hr/training

{
  "user_id": 123,
  "course_name": "Advanced HR Analytics",
  "completion_date": "2025-11-27",
  "certification": true
}
```

---

## 🎯 Leave Management Routes

### Get Leave Types
```bash
GET /api/v1/hr/leave/types
```

### Check Leave Balance
```bash
GET /api/v1/hr/leave/balance

Response:
{
  "annual_leave": 15,
  "sick_leave": 5,
  "casual_leave": 3,
  "earned_leave": 2
}
```

### Apply for Leave
```bash
POST /api/v1/hr/leave/apply

{
  "leave_type": "annual",
  "start_date": "2025-12-01",
  "end_date": "2025-12-05",
  "reason": "Vacation",
  "approver_id": 456
}
```

### View My Leave Applications
```bash
GET /api/v1/hr/leave/my-applications
```

### Get Pending Approvals
```bash
GET /api/v1/hr/leave/pending-approvals
```

### Approve Leave Application
```bash
POST /api/v1/hr/leave/{application_id}/approve

{
  "comments": "Approved",
  "approver_id": 456
}
```

### Reject Leave Application
```bash
POST /api/v1/hr/leave/{application_id}/reject

{
  "comments": "Resource conflict",
  "approver_id": 456
}
```

### Cancel Leave Application
```bash
POST /api/v1/hr/leave/{application_id}/cancel

{
  "reason": "Changed plans"
}
```

### Get Staff Leave Balance
```bash
GET /api/v1/hr/leave/staff/{user_id}/balance
```

### Year-End Leave Processing
```bash
POST /api/v1/hr/leave/year-end-process/2025

{
  "carry_forward_limit": 5,
  "encash_excess": true
}
```

### Calculate Accrued Leave
```bash
GET /api/v1/hr/leave/accrued-calculation?user_id=123&month=11
```

---

## 🔐 Authentication

All routes require authentication header:

```bash
Authorization: Bearer {access_token}
X-User-Role: {role}
```

**Available Roles:**
- Admin - Full access
- Partner - Approval authority
- Manager - Review & sign-off
- Senior Associate - Step execution
- Associate - Data entry
- Support Staff - Limited viewing

---

## 📊 HR Service Categories (for routing)

1. **Recruitment & Onboarding**
2. **Compensation & Benefits**
3. **Leave Management**
4. **Performance Management**
5. **Training & Development**
6. **Employee Relations**
7. **Payroll & Statutory Compliance**
8. **HR Analytics & Reporting**

---

## 🔄 Workflow Example: Complete HR Process

### 1. Initialize Work Steps
```bash
POST /api/v1/hr-work-signoff/work-steps/A2025-ABC1/initialize
{"service_type": "Recruitment & Onboarding", "start_phase": "Planning"}
```

### 2. Get Guidance from Knowledge Base
```bash
GET /api/v1/hr-knowledge/knowledge-base/steps/RECRUIT
```

### 3. Ask Chatbot for Help
```bash
POST /api/v1/hr-chatbot/chatbot/message
{"session_id": "sess-123", "message": "What's the first step?"}
```

### 4. Submit Work for Review
```bash
POST /api/v1/hr-work-signoff/signoff/submit
{"step_id": "HR-001", "engagement_id": "A2025-ABC1", ...}
```

### 5. Manager Reviews
```bash
POST /api/v1/hr-work-signoff/signoff/manager-review
{"signoff_id": "sig-123", "reviewer_status": "APPROVED"}
```

### 6. Partner Approves
```bash
POST /api/v1/hr-work-signoff/signoff/partner-approval
{"signoff_id": "sig-123", "approver_status": "APPROVED"}
```

### 7. Proceed to Next Step
Repeat steps 2-6 for next work step

---

## 🛠️ Troubleshooting

### Chatbot Not Responding
- Check session is active
- Verify engagement_id is correct
- Check chatbot service logs

### Knowledge Base Article Not Found
- Use search functionality
- Check article category
- Try related articles link

### Voice Transcription Error
- Verify audio file format (WAV, MP3, FLAC)
- Check audio quality
- Ensure file size is reasonable

### Approval Stuck
- Check reminder status
- Review audit trail
- Escalate to management

---

## 📞 Support & Documentation

**Server Status:** http://127.0.0.1:8000
**API Docs:** http://127.0.0.1:8000/docs
**OpenAPI Schema:** http://127.0.0.1:8000/openapi.json

---

**Ready to use!** 🚀
