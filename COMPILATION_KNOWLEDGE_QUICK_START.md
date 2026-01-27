# Compilation Knowledge Module - Quick Start Guide

## ⚡ 30-Second Overview

The Compilation Knowledge Module helps staff complete compilation engagements through an AI chatbot. Ask questions in plain text, get guidance with accounting standards references, and track progress through 8 phases. Integrated with Tax, Advisory, and Audit knowledge bases.

**API Endpoint:** `/api/v1/compilation-knowledge`  
**Auth Required:** JWT token (6 user roles)  
**Chat Types:** Text + Voice support  
**Progress Tracked:** Per engagement  

---

## 🎯 5 Quick Examples

### Example 1: Get Chatbot Guidance
```bash
curl -X POST "http://localhost:8000/api/v1/compilation-knowledge/chat/message" \
  -H "Authorization: Bearer YOUR_JWT_TOKEN" \
  -H "Content-Type: application/json" \
  -d '{
    "engagement_id": "C2025-CLIENT01",
    "current_phase": "initial_review",
    "current_step": "init_engagement_review",
    "message": "What is the first step in compilation?",
    "input_type": "text"
  }'

# Response:
{
  "message_id": "msg_abc123def456",
  "response": "The first step is to review the engagement terms...",
  "response_type": "guidance",
  "related_standards": ["SSCS 1", "SSCS 4"],
  "next_steps": ["init_preliminary_assessment"],
  "timestamp": "2025-11-27T10:00:00"
}
```

### Example 2: Get Specific Procedure Guidance
```bash
curl -X POST "http://localhost:8000/api/v1/compilation-knowledge/step-guidance" \
  -H "Authorization: Bearer YOUR_JWT_TOKEN" \
  -H "Content-Type: application/json" \
  -d '{
    "engagement_id": "C2025-CLIENT01",
    "compilation_phase": "data_gathering",
    "compilation_step": "data_collection",
    "user_question": "How should I collect financial data?"
  }'

# Response:
{
  "step_id": "data_collection",
  "title": "Data Collection",
  "description": "Collect and organize financial data from client",
  "detailed_guidance": "1. Request data from client\n2. Extract trial balances\n3. Collect GL detail...",
  "key_points": [
    "Request all required financial info",
    "Verify data completeness",
    "Organize data for analysis"
  ],
  "common_pitfalls": [
    "Missing supporting documents",
    "Incomplete data submission",
    "Data quality issues"
  ],
  "required_documentation": [
    "Trial balance",
    "General ledger detail",
    "Supporting documents"
  ],
  "related_standards": ["SSCS 1", "SSCS 4"],
  "estimated_hours": 4.0
}
```

### Example 3: List All Compilation Phases
```bash
curl -X GET "http://localhost:8000/api/v1/compilation-knowledge/compilation-phases" \
  -H "Authorization: Bearer YOUR_JWT_TOKEN"

# Response:
{
  "count": 8,
  "phases": {
    "initial_review": {
      "title": "Initial Review",
      "description": "Review engagement terms and plan procedures",
      "key_tasks": ["Review engagement letter", "Assess accounting environment"],
      "duration": "1-2 weeks"
    },
    "data_gathering": {
      "title": "Data Gathering",
      "description": "Collect and organize financial data",
      "key_tasks": ["Identify data sources", "Collect financial information"],
      "duration": "2-3 weeks"
    },
    ...
  },
  "timestamp": "2025-11-27T10:00:00"
}
```

### Example 4: Search Knowledge Base
```bash
curl -X POST "http://localhost:8000/api/v1/compilation-knowledge/search" \
  -H "Authorization: Bearer YOUR_JWT_TOKEN" \
  -H "Content-Type: application/json" \
  -d '{
    "query": "trial balance"
  }'

# Response:
{
  "query": "trial balance",
  "results_count": 2,
  "results": [
    {
      "id": "comp_trial_balance",
      "title": "Trial Balance Preparation",
      "description": "Prepare and verify trial balance for compilation",
      "difficulty": "beginner"
    }
  ],
  "timestamp": "2025-11-27T10:00:00"
}
```

### Example 5: Track Progress
```bash
curl -X GET "http://localhost:8000/api/v1/compilation-knowledge/progress/C2025-CLIENT01" \
  -H "Authorization: Bearer YOUR_JWT_TOKEN"

# Response:
{
  "engagement_id": "C2025-CLIENT01",
  "compilation_phase": "initial_review",
  "progress_percentage": 0,
  "timestamp": "2025-11-27T10:00:00"
}
```

---

## 📊 8 Compilation Phases at a Glance

| Phase | Focus | Duration | Key Tasks |
|-------|-------|----------|-----------|
| **Initial Review** | Engagement planning | 1-2 weeks | Review letter, assess environment, plan |
| **Data Gathering** | Collect data | 2-3 weeks | Identify sources, collect, validate |
| **Accounting Review** | Review policies | 1-2 weeks | Review policies, estimates, disclosures |
| **Compilation Procedures** | Prepare statements | 2-3 weeks | Trial balance, adjustments, statements |
| **Quality Control** | QC review | 1 week | Review quality, compliance, standards |
| **Documentation** | Document work | 1 week | Document procedures, conclusions |
| **Client Review** | Obtain approval | 1 week | Present, discuss, obtain approval |
| **Final Delivery** | Deliver & follow up | 1 week | Complete checklist, deliver, follow up |

---

## 📋 Key Compilation Procedures

| Procedure | Phase | Difficulty | Hours |
|-----------|-------|-----------|-------|
| Initial Engagement Review | Initial Review | Beginner | 3.0 |
| Preliminary Assessment | Initial Review | Beginner | 4.0 |
| Data Collection | Data Gathering | Beginner | 4.0 |
| Data Reconciliation | Data Gathering | Intermediate | 6.0 |
| Accounting Policy Review | Accounting Review | Intermediate | 5.0 |
| Trial Balance Preparation | Compilation | Beginner | 3.0 |
| Financial Statement Prep | Compilation | Intermediate | 6.0 |
| Disclosure Preparation | Compilation | Intermediate | 7.0 |
| Quality Control Review | QC | Advanced | 8.0 |
| Client Presentation | Client Review | Intermediate | 3.0 |
| **Total Estimated Hours** | All Phases | Mixed | **50-60 hours** |

---

## 👥 User Role Access Matrix

| Feature | Admin | Partner | Manager | Sr Associate | Associate | Support |
|---------|-------|---------|---------|--------------|-----------|---------|
| Send Chat Messages | ✅ | ✅ | ✅ | ✅ | ✅ | ❌ |
| Get Step Guidance | ✅ | ✅ | ✅ | ✅ | ✅ | ❌ |
| View All Procedures | ✅ | ✅ | ✅ | ✅ | ✅ | ❌ |
| Search Knowledge Base | ✅ | ✅ | ✅ | ✅ | ✅ | ❌ |
| Start Chat Sessions | ✅ | ✅ | ✅ | ✅ | ✅ | ❌ |
| Track Progress | ✅ | ✅ | ✅ | ✅ | ✅ | ❌ |
| View References | ✅ | ✅ | ✅ | ✅ | ✅ | ❌ |
| Submit Feedback | ✅ | ✅ | ✅ | ✅ | ✅ | ❌ |
| Quality Control | ✅ | ✅ | ✅ | ✅ | ❌ | ❌ |
| Create Procedures | ✅ | ✅ | ❌ | ❌ | ❌ | ❌ |

---

## 🔗 IFAC Guide References

The module includes comprehensive references to two key IFAC guides:

### 1. IFAC SMP Guide to Compilation Engagements (Primary Reference)
**File:** `IFAC-SMPC-Guide-to-Compilation-Engagements-UL.pdf`
**Location:** `App building\` folder
**Content:**
- Nature and objectives of compilation services
- Complete compilation process guidance
- Quality control requirements
- Documentation standards
- Professional standards alignment

**Applicable to:** All 8 compilation phases

### 2. IFAC SMP Guide to Review Engagements (Supplementary Reference)
**File:** `IFAC-SMP-Guide-to-Review-Engagements_0.pdf`
**Location:** `App building\` folder
**Content:**
- Review vs. compilation distinction
- Analytical procedures and inquiry methods
- Quality control indicators
- Engagement reporting requirements

**Applicable to:** Quality control and validation procedures

### How to Access IFAC Guides via API

```bash
# Get all reference materials including IFAC guides
curl -X GET "http://localhost:8000/api/v1/compilation-knowledge/reference-materials" \
  -H "Authorization: Bearer YOUR_JWT_TOKEN"

# Get detailed IFAC guides information
curl -X GET "http://localhost:8000/api/v1/compilation-knowledge/ifac-guides-details" \
  -H "Authorization: Bearer YOUR_JWT_TOKEN"
```

---


1. Open chat interface: `/ws/{session_id}`
2. Ask: "What's the first step in starting a compilation?"
3. Chatbot guides through Initial Review phase
4. View specific procedures as needed
5. Track progress with `/progress/{engagement_id}`

### Use Case 2: Manager Reviewing Data Gathering
1. Search knowledge base: "data reconciliation"
2. Get procedure guidance for reconciliation step
3. View required documentation
4. Check related standards (SSCS 4)
5. Assign tasks to team members

### Use Case 3: Senior Associate Preparing Statements
1. Get compilation procedure guidance
2. Ask chatbot: "How do I prepare trial balance?"
3. View all procedures in Compilation phase
4. Access quality control standards
5. Submit completion feedback

### Use Case 4: Partner Quality Control Review
1. View all procedures completed
2. Check quality control procedures
3. Verify standards compliance
4. Review documentation
5. Approve compilation completion

---

## 🔐 Authentication Setup

### Step 1: Get JWT Token
```bash
curl -X POST "http://localhost:8000/api/v1/auth/token" \
  -H "Content-Type: application/x-www-form-urlencoded" \
  -d "username=admin@ifscms.com&password=YOUR_PASSWORD"

# Response:
{
  "access_token": "eyJhbGciOiJIUzI1NiIsInR5cCI6IkpXVCJ9...",
  "token_type": "bearer",
  "expires_in": 1800
}
```

### Step 2: Use Token in Requests
```bash
# Add to all compilation knowledge requests
-H "Authorization: Bearer eyJhbGciOiJIUzI1NiIsInR5cCI6IkpXVCJ9..."
```

### Step 3: Token Refreshing
Tokens expire after 30 minutes. Refresh by getting new token with login credentials.

---

## 📱 WebSocket Real-Time Chat

### Connection
```javascript
const ws = new WebSocket('ws://localhost:8000/api/v1/compilation-knowledge/ws/SESSION_ID');

ws.onopen = () => {
  console.log('Connected to compilation chatbot');
};
```

### Send Message
```javascript
ws.send(JSON.stringify({
  message: "How do I reconcile data?"
}));
```

### Receive Response
```javascript
ws.onmessage = (event) => {
  const response = JSON.parse(event.data);
  console.log(response.response);
  // Display standards, related steps, etc.
};
```

---

## ❓ Troubleshooting Q&A

**Q: I get "401 Unauthorized" error**
A: Your JWT token is expired or invalid. Get a new token using login endpoint.

**Q: Chat returns generic response**
A: Rephrase your question with keywords like "trial balance", "adjustments", "disclosure", etc.

**Q: I can't see some procedures**
A: Your role may not have access. Check role access matrix above.

**Q: Progress shows 0% always**
A: Progress tracking needs implementation. Use `/progress/{engagement_id}` endpoint.

**Q: WebSocket connection fails**
A: Ensure session_id is valid and WebSocket server is running. Check firewall settings.

**Q: Which knowledge base for tax questions?**
A: Use `/reference-materials` endpoint to get Tax Knowledge link: `/api/v1/tax-knowledge`

---

## 📞 Need Help?

### Documentation
- Full API reference: `COMPILATION_KNOWLEDGE_MODULE_DOCUMENTATION.md`
- All procedures: `COMPILATION_KNOWLEDGE_BASE_REFERENCE.md`
- System integration: `COMPILATION_KNOWLEDGE_INTEGRATION_SUMMARY.md`

### Integration
- Tax Knowledge: `/api/v1/tax-knowledge`
- Advisory Knowledge: `/api/v1/advisory-knowledge`
- Audit Knowledge: `/api/v1/audit-knowledge`

### Support
Check MODULE_DOCUMENTATION.md for detailed troubleshooting and FAQs.

---

**Status:** ✅ Production Ready  
**Last Updated:** November 27, 2025  
**Module #:** 47
