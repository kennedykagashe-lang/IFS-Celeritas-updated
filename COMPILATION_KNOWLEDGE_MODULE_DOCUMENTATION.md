# Compilation Knowledge Module - Complete Technical Documentation

## 📑 Table of Contents
1. [Module Overview](#module-overview)
2. [Database Models](#database-models)
3. [Pydantic Schemas](#pydantic-schemas)
4. [API Endpoints](#api-endpoints)
5. [Integration Details](#integration-details)
6. [Code Examples](#code-examples)
7. [Authorization Matrix](#authorization-matrix)
8. [Troubleshooting](#troubleshooting)

---

## Module Overview

**Module Name:** Compilation Knowledge & Guidance Chatbot  
**Module #:** 47  
**Language:** Python 3.x  
**Framework:** FastAPI  
**File:** `compilation_knowledge.py` (1,200+ lines)  
**Status:** Production Ready  
**Dependencies:** SQLAlchemy, Pydantic, FastAPI, python-jose  

### Architecture
```
compilation_knowledge.py
├── Database Models (4)
│   ├── CompilationKnowledgeBase
│   ├── CompilationChatMessage
│   ├── CompilationStepProgress
│   └── CompilationChatSession
├── Pydantic Schemas (4+)
│   ├── ChatMessageRequest/Response
│   ├── CompilationStepGuidanceRequest/Response
│   └── Supporting schemas
├── Enums (4)
│   ├── CompilationPhase (8 values)
│   ├── CompilationStep (20+ values)
│   ├── CompilationCategory (7 values)
│   └── InputMode (2 values)
├── Knowledge Base
│   └── COMPILATION_KNOWLEDGE dictionary (24+ procedures)
├── Chatbot Class
│   ├── get_phase_guidance()
│   └── answer_question()
└── API Router
    ├── 13 REST endpoints
    └── 1 WebSocket endpoint
```

---

## Database Models

### 1. CompilationKnowledgeBase
Stores compilation knowledge procedures and guidance.

```python
class CompilationKnowledgeBase(Base):
    __tablename__ = "compilation_knowledge_base"
    
    knowledge_id: str (Primary Key)
    compilation_phase: str (indexed)
    compilation_step: str (indexed)
    title: str
    description: str
    detailed_guidance: str
    key_points: JSON
    common_pitfalls: JSON
    related_standards: JSON
    required_documentation: JSON
    estimated_hours: float
    difficulty_level: str
    is_active: bool
    created_date: datetime
    updated_date: datetime
```

**Use Cases:**
- Store procedures for specific compilation steps
- Retrieve guidance for current phase
- Search procedures by keyword
- Track standards compliance

### 2. CompilationChatMessage
Stores all chatbot conversations and interactions.

```python
class CompilationChatMessage(Base):
    __tablename__ = "compilation_chat_messages"
    
    message_id: str (Primary Key)
    user_id: int (indexed)
    engagement_id: str (indexed)
    current_phase: str
    current_step: str
    user_message: str
    input_type: str (text/voice)
    intent_detected: str
    chatbot_response: str
    response_type: str
    is_helpful: bool
    created_date: datetime
```

**Use Cases:**
- Log all chat interactions
- Track user questions and responses
- Analyze common questions
- Improve chatbot responses

### 3. CompilationStepProgress
Tracks user progress through compilation phases.

```python
class CompilationStepProgress(Base):
    __tablename__ = "compilation_step_progress"
    
    user_id: int (Part of Primary Key)
    engagement_id: str (Part of Primary Key)
    compilation_phase: str (indexed)
    current_step: str
    steps_completed: JSON
    progress_percentage: int
    is_phase_complete: bool
    time_spent_minutes: int
    chat_interactions: int
    last_accessed: datetime
    phase_started: datetime
    phase_completed: datetime
```

**Use Cases:**
- Track per-engagement progress
- Monitor time spent
- Count chat interactions
- Generate completion reports

### 4. CompilationChatSession
Stores chat session metadata and information.

```python
class CompilationChatSession(Base):
    __tablename__ = "compilation_chat_sessions"
    
    session_id: str (Primary Key)
    user_id: int (indexed)
    engagement_id: str (indexed)
    compilation_phase: str
    started_date: datetime
    last_activity: datetime
    message_count: int
    session_duration_minutes: int
    conversation_log: JSON
    session_status: str
    satisfaction_rating: int
```

**Use Cases:**
- Manage active chat sessions
- Track session duration
- Store conversation logs
- Capture user satisfaction

---

## Pydantic Schemas

### ChatMessageRequest
```python
class ChatMessageRequest(BaseModel):
    engagement_id: str
    current_phase: CompilationPhase
    current_step: CompilationStep
    message: str = Field(..., min_length=1, max_length=2000)
    input_type: InputMode = InputMode.TEXT
    context: Optional[Dict[str, Any]] = None
```

**Validation Rules:**
- `message`: Required, 1-2000 chars
- `input_type`: TEXT or VOICE
- `current_phase`: Must be valid CompilationPhase
- `current_step`: Must be valid CompilationStep

### ChatMessageResponse
```python
class ChatMessageResponse(BaseModel):
    message_id: str
    response: str
    response_type: str
    related_standards: Optional[List[str]] = None
    next_steps: Optional[List[str]] = None
    references: Optional[List[Dict[str, str]]] = None
    timestamp: datetime
```

### CompilationStepGuidanceRequest
```python
class CompilationStepGuidanceRequest(BaseModel):
    engagement_id: str
    compilation_phase: CompilationPhase
    compilation_step: CompilationStep
    user_question: str = Field(..., min_length=5)
```

**Validation Rules:**
- `user_question`: Required, minimum 5 chars
- `compilation_phase`: Must be valid
- `compilation_step`: Must be valid

### CompilationStepGuidanceResponse
```python
class CompilationStepGuidanceResponse(BaseModel):
    step_id: str
    title: str
    description: str
    detailed_guidance: str
    key_points: List[str]
    common_pitfalls: List[str]
    required_documentation: List[str]
    related_standards: List[str]
    estimated_hours: float
```

---

## API Endpoints

### 1. POST /chat/message
Send message to compilation chatbot.

```
POST /api/v1/compilation-knowledge/chat/message
Authorization: Bearer JWT_TOKEN
Content-Type: application/json

Request:
{
  "engagement_id": "C2025-CLIENT01",
  "current_phase": "initial_review",
  "current_step": "init_engagement_review",
  "message": "What should I do during initial review?",
  "input_type": "text"
}

Response (200 OK):
{
  "message_id": "msg_abc123def456",
  "response": "During initial review, you should...",
  "response_type": "guidance",
  "related_standards": ["SSCS 1", "SSCS 4"],
  "next_steps": ["init_preliminary_assessment"],
  "timestamp": "2025-11-27T10:00:00"
}
```

**Access:** Admin, Partner, Manager, Senior Associate, Associate  
**Rate Limit:** None specified  
**Errors:** 400 (validation), 401 (auth), 500 (server)

### 2. POST /step-guidance
Get detailed guidance for specific compilation step.

```
POST /api/v1/compilation-knowledge/step-guidance
Authorization: Bearer JWT_TOKEN
Content-Type: application/json

Request:
{
  "engagement_id": "C2025-CLIENT01",
  "compilation_phase": "data_gathering",
  "compilation_step": "data_collection",
  "user_question": "How should I collect financial data?"
}

Response (200 OK):
{
  "step_id": "data_collection",
  "title": "Data Collection",
  "description": "Collect and organize financial data from client",
  "detailed_guidance": "1. Request data from client\n2. Extract trial balances\n...",
  "key_points": ["Request all required info", "Verify completeness", "Organize for analysis"],
  "common_pitfalls": ["Missing documents", "Incomplete data", "Quality issues"],
  "required_documentation": ["Trial balance", "GL detail", "Supporting docs"],
  "related_standards": ["SSCS 1", "SSCS 4"],
  "estimated_hours": 4.0
}
```

**Access:** Admin, Partner, Manager, Senior Associate  
**Errors:** 404 (step not found), 400 (validation), 401 (auth)

### 3. GET /all-procedures
List all compilation procedures with optional phase filter.

```
GET /api/v1/compilation-knowledge/all-procedures?phase=data_gathering
Authorization: Bearer JWT_TOKEN

Response (200 OK):
{
  "count": 4,
  "procedures": {
    "data_source_identification": {
      "title": "Data Source Identification",
      "description": "Identify and document all required data sources",
      "difficulty": "beginner",
      "hours": 3.0,
      "phase": "data_gathering"
    },
    ...
  },
  "timestamp": "2025-11-27T10:00:00"
}
```

**Access:** Admin, Partner, Manager, Senior Associate, Associate  
**Query Parameters:**
- `phase`: Optional, filter by CompilationPhase

### 4. GET /compilation-phases
Get all compilation phases with guidance.

```
GET /api/v1/compilation-knowledge/compilation-phases
Authorization: Bearer JWT_TOKEN

Response (200 OK):
{
  "count": 8,
  "phases": {
    "initial_review": {
      "title": "Initial Review",
      "description": "Review engagement terms and plan procedures",
      "key_tasks": ["Review engagement letter", "Assess accounting environment", "Plan procedures"],
      "duration": "1-2 weeks"
    },
    ...
  },
  "timestamp": "2025-11-27T10:00:00"
}
```

**Access:** Admin, Partner, Manager, Senior Associate, Associate

### 5. POST /search
Search knowledge base by query string.

```
POST /api/v1/compilation-knowledge/search
Authorization: Bearer JWT_TOKEN
Content-Type: application/json

Request:
{
  "query": "trial balance"
}

Response (200 OK):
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

**Access:** Admin, Partner, Manager, Senior Associate  
**Search Scope:** Title and description fields

### 6. POST /chat/session/start
Start new compilation chat session.

```
POST /api/v1/compilation-knowledge/chat/session/start
Authorization: Bearer JWT_TOKEN
Content-Type: application/json

Request:
{
  "engagement_id": "C2025-CLIENT01",
  "compilation_phase": "initial_review"
}

Response (200 OK):
{
  "session_id": "CMP-a1b2c3d4e5f6g7h8",
  "engagement_id": "C2025-CLIENT01",
  "compilation_phase": "initial_review",
  "started_date": "2025-11-27T10:00:00",
  "status": "active"
}
```

**Access:** Admin, Partner, Manager, Senior Associate, Associate

### 7. POST /chat/session/{session_id}/end
End active chat session.

```
POST /api/v1/compilation-knowledge/chat/session/CMP-a1b2c3d4e5f6g7h8/end
Authorization: Bearer JWT_TOKEN
Content-Type: application/json

Request:
{
  "satisfaction_rating": 5
}

Response (200 OK):
{
  "status": "completed",
  "session_id": "CMP-a1b2c3d4e5f6g7h8",
  "rating": 5
}
```

**Access:** Admin, Partner, Manager, Senior Associate, Associate

### 8. GET /progress/{engagement_id}
Get user progress through compilation.

```
GET /api/v1/compilation-knowledge/progress/C2025-CLIENT01
Authorization: Bearer JWT_TOKEN

Response (200 OK):
{
  "engagement_id": "C2025-CLIENT01",
  "compilation_phase": "initial_review",
  "progress_percentage": 0,
  "timestamp": "2025-11-27T10:00:00"
}
```

**Access:** Admin, Partner, Manager, Senior Associate

### 9. POST /chat/feedback
Submit feedback on chatbot response.

```
POST /api/v1/compilation-knowledge/chat/feedback
Authorization: Bearer JWT_TOKEN
Content-Type: application/json

Request:
{
  "message_id": "msg_abc123def456",
  "is_helpful": true
}

Response (200 OK):
{
  "status": "recorded",
  "message_id": "msg_abc123def456",
  "helpful": true
}
```

**Access:** Admin, Partner, Manager, Senior Associate, Associate

### 10. GET /reference-materials
Get references to Tax, Advisory, and Audit knowledge bases.

```
GET /api/v1/compilation-knowledge/reference-materials
Authorization: Bearer JWT_TOKEN

Response (200 OK):
{
  "knowledge_bases": {
    "tax": {
      "endpoint": "/api/v1/tax-knowledge",
      "purpose": "Tax compliance and planning",
      "relevant_topics": ["tax_compliance", "deferred_taxes", "tax_provisions"]
    },
    "advisory": {
      "endpoint": "/api/v1/advisory-knowledge",
      "purpose": "Advisory and business guidance",
      "relevant_topics": ["internal_controls", "financial_analysis", "compliance"]
    },
    "audit": {
      "endpoint": "/api/v1/audit-knowledge",
      "purpose": "Audit procedures and standards",
      "relevant_topics": ["accounting_estimates", "disclosures", "audit_compliance"]
    }
  },
  "timestamp": "2025-11-27T10:00:00"
}
```

**Access:** Admin, Partner, Manager, Senior Associate

### 10. GET /reference-materials
Get references to Tax, Advisory, Audit knowledge bases **and IFAC guides**.

```
GET /api/v1/compilation-knowledge/reference-materials
Authorization: Bearer JWT_TOKEN

Response (200 OK):
{
  "knowledge_bases": {
    "tax": { "endpoint": "/api/v1/tax-knowledge", ... },
    "advisory": { "endpoint": "/api/v1/advisory-knowledge", ... },
    "audit": { "endpoint": "/api/v1/audit-knowledge", ... }
  },
  "ifac_guides": {
    "compilation": {
      "title": "IFAC SMP Guide to Compilation Engagements",
      "file": "IFAC-SMPC-Guide-to-Compilation-Engagements-UL.pdf",
      "path": "App building\\IFAC-SMPC-Guide-to-Compilation-Engagements-UL.pdf",
      "key_sections": [...],
      "coverage": "All compilation phases and procedures"
    },
    "review": {
      "title": "IFAC SMP Guide to Review Engagements",
      "file": "IFAC-SMP-Guide-to-Review-Engagements_0.pdf",
      "path": "App building\\IFAC-SMP-Guide-to-Review-Engagements_0.pdf",
      "key_sections": [...],
      "coverage": "Quality control and analytical procedures"
    }
  },
  "timestamp": "2025-11-27T10:00:00"
}
```

**Access:** Admin, Manager, Partner, Senior Associate

### 11. GET /ifac-guides-details
Get detailed information about IFAC guides and chapter mapping.

```
GET /api/v1/compilation-knowledge/ifac-guides-details
Authorization: Bearer JWT_TOKEN

Response (200 OK):
{
  "ifac_compilation_guide": {
    "title": "IFAC SMP Guide to Compilation Engagements - Revised Guidance",
    "document_id": "IFAC-SMPC-Guide-to-Compilation-Engagements-UL",
    "published_by": "International Federation of Accountants (IFAC)",
    "type": "Small and Medium Practices (SMP) Guide",
    "file_location": "App building\\IFAC-SMPC-Guide-to-Compilation-Engagements-UL.pdf",
    "content_overview": [
      "Definition and objectives of compilation engagements",
      "Acceptance and continuance of engagements",
      "Understanding engagement terms and scope",
      ...
    ],
    "sections_by_phase": {
      "initial_review": "Ch 1-3: Understanding and Planning",
      "data_gathering": "Ch 4: Compilation Process - Data Phase",
      "accounting_review": "Ch 4: Compilation Process - Review Phase",
      "compilation_procedures": "Ch 4: Compilation Process - Preparation Phase",
      "quality_control": "Ch 5: Quality Control",
      "documentation": "Ch 6: Documentation",
      "client_review": "Ch 7: Reporting and Presentation",
      "final_delivery": "Ch 7: Reporting and Delivery"
    }
  },
  "ifac_review_guide": { ... },
  "standards_alignment": {
    "sscs_standards": ["SSCS 1", "SSCS 2", "SSCS 4"],
    "audit_standards": ["ISA", "GAAS"],
    "framework_standards": ["IFRS", "GAAP"]
  },
  "how_to_use_guides": [
    "1. Consult compilation guide during engagement planning",
    "2. Reference guide sections for each compilation phase",
    "3. Use review guide to enhance quality control procedures",
    "4. Check guide requirements when questions arise",
    "5. Document compliance with IFAC guidance"
  ],
  "timestamp": "2025-11-27T10:00:00"
}
```

**Access:** Admin, Manager, Partner, Senior Associate

### 12. WS /ws/{session_id}
Real-time WebSocket chat endpoint.

```javascript
// Connect
const ws = new WebSocket('ws://localhost:8000/api/v1/compilation-knowledge/ws/CMP-abc123');

// Send message
ws.send(JSON.stringify({
  message: "How do I reconcile data?"
}));

// Receive response
ws.onmessage = (event) => {
  const data = JSON.parse(event.data);
  console.log(data.response);
  console.log(data.standards);
  console.log(data.related_steps);
};
```

**Features:**
- Real-time bidirectional communication
- Automatic response generation
- Standards references included
- Related steps suggestions

---

## Integration Details

### Cross-Module References

The Compilation Knowledge Module integrates with:

```
Compilation Knowledge (#47)
├── Tax Knowledge (#31) - for tax compliance issues
├── Advisory Knowledge (#32) - for business guidance
├── Audit Knowledge (#45) - for audit procedures
└── Accounting Knowledge (#46) - for accounting standards
```

### Endpoint Cross-References

```
/api/v1/compilation-knowledge
├── References: /api/v1/tax-knowledge
├── References: /api/v1/advisory-knowledge
└── References: /api/v1/audit-knowledge
```

### Database Table Relationships

```
compilation_knowledge_base (procedures)
    ↓
compilation_chat_messages (interactions)
    ↓
compilation_chat_sessions (session tracking)
    ↓
compilation_step_progress (engagement progress)
```

### Standards Covered

**Financial Reporting:**
- IFRS (International Financial Reporting Standards)
- GAAP (Generally Accepted Accounting Principles)

**Compilation Standards:**
- SSCS 1: General Principles for Compilation Services
- SSCS 2: Compilation of Financial Statements
- SSCS 4: Compilation of Financial Statements for Small Entities

**Auditing Standards:**
- ISA (International Standards on Auditing)
- GAAS (Generally Accepted Auditing Standards)

---

## Code Examples

### Example 1: Calling Chat Endpoint
```python
import requests
import json

# Setup
token = "YOUR_JWT_TOKEN"
headers = {
    "Authorization": f"Bearer {token}",
    "Content-Type": "application/json"
}

# Send message
payload = {
    "engagement_id": "C2025-ABC01",
    "current_phase": "initial_review",
    "current_step": "init_engagement_review",
    "message": "What documentation do I need for initial review?",
    "input_type": "text"
}

response = requests.post(
    "http://localhost:8000/api/v1/compilation-knowledge/chat/message",
    headers=headers,
    json=payload
)

data = response.json()
print(f"Response: {data['response']}")
print(f"Standards: {data['related_standards']}")
print(f"Next Steps: {data['next_steps']}")
```

### Example 2: Getting Step Guidance
```python
import requests

token = "YOUR_JWT_TOKEN"
headers = {"Authorization": f"Bearer {token}"}

payload = {
    "engagement_id": "C2025-ABC01",
    "compilation_phase": "compilation_procedures",
    "compilation_step": "comp_statement_prep",
    "user_question": "How do I prepare financial statements?"
}

response = requests.post(
    "http://localhost:8000/api/v1/compilation-knowledge/step-guidance",
    headers=headers,
    json=payload
)

guidance = response.json()
print(f"Title: {guidance['title']}")
print(f"Estimated Hours: {guidance['estimated_hours']}")
print(f"Key Points: {guidance['key_points']}")
```

### Example 3: Searching Knowledge Base
```python
import requests

token = "YOUR_JWT_TOKEN"
headers = {"Authorization": f"Bearer {token}"}

response = requests.post(
    "http://localhost:8000/api/v1/compilation-knowledge/search",
    headers=headers,
    json={"query": "adjustments"}
)

results = response.json()
print(f"Found {results['results_count']} procedures")
for proc in results['results']:
    print(f"- {proc['title']} ({proc['difficulty']})")
```

### Example 4: WebSocket Chat
```javascript
// Connect to WebSocket
const sessionId = "CMP-abc123def456";
const ws = new WebSocket(`ws://localhost:8000/api/v1/compilation-knowledge/ws/${sessionId}`);

// Handle connection open
ws.onopen = () => {
  console.log("Connected to compilation chatbot");
  
  // Send first message
  ws.send(JSON.stringify({
    message: "What's the compilation process?"
  }));
};

// Handle incoming messages
ws.onmessage = (event) => {
  const response = JSON.parse(event.data);
  console.log("Chatbot:", response.response);
  console.log("Standards:", response.standards);
  console.log("Related Steps:", response.related_steps);
};

// Handle errors
ws.onerror = (error) => {
  console.error("WebSocket error:", error);
};

// Handle connection close
ws.onclose = () => {
  console.log("Disconnected from chatbot");
};
```

---

## Authorization Matrix

| Feature | Admin | Partner | Manager | Sr Associate | Associate | Support |
|---------|:-----:|:-------:|:-------:|:------------:|:---------:|:-------:|
| Chat Message | ✅ | ✅ | ✅ | ✅ | ✅ | ❌ |
| Step Guidance | ✅ | ✅ | ✅ | ✅ | ✅ | ❌ |
| List Procedures | ✅ | ✅ | ✅ | ✅ | ✅ | ❌ |
| List Phases | ✅ | ✅ | ✅ | ✅ | ✅ | ❌ |
| Search | ✅ | ✅ | ✅ | ✅ | ✅ | ❌ |
| Session Start | ✅ | ✅ | ✅ | ✅ | ✅ | ❌ |
| Session End | ✅ | ✅ | ✅ | ✅ | ✅ | ❌ |
| Progress Tracking | ✅ | ✅ | ✅ | ✅ | ✅ | ❌ |
| Feedback | ✅ | ✅ | ✅ | ✅ | ✅ | ❌ |
| References | ✅ | ✅ | ✅ | ✅ | ✅ | ❌ |
| WebSocket Chat | ✅ | ✅ | ✅ | ✅ | ✅ | ❌ |

---

## Troubleshooting

### Issue 1: "401 Unauthorized"
**Symptoms:** All API calls return 401  
**Causes:**
- JWT token expired (30-minute validity)
- Invalid token format
- User role not authorized for endpoint

**Solutions:**
1. Get new JWT token: `POST /api/v1/auth/token`
2. Verify token format: `Bearer {token}` in Authorization header
3. Check user role in authorization matrix above

### Issue 2: "Step not found"
**Symptoms:** POST /step-guidance returns 404  
**Causes:**
- Invalid compilation_step value
- Typo in enum name

**Solutions:**
1. Use exact enum values (lowercase with underscores)
2. Reference valid values from CompilationStep enum
3. Check COMPILATION_KNOWLEDGE dictionary

### Issue 3: Empty Search Results
**Symptoms:** Search query returns 0 results  
**Causes:**
- Query doesn't match titles or descriptions
- Typo in search terms

**Solutions:**
1. Try broader search terms
2. Use keywords from procedure titles
3. Check exact spelling

### Issue 4: WebSocket Connection Fails
**Symptoms:** WebSocket connection refused  
**Causes:**
- Server not running
- Invalid session ID
- Firewall blocking WebSocket

**Solutions:**
1. Verify API server is running: `uvicorn main:app --reload`
2. Check session_id is valid from chat/session/start
3. Ensure firewall allows WebSocket connections

### Issue 5: Chat Response is Generic
**Symptoms:** Chatbot returns generic response  
**Causes:**
- Question doesn't match intent detection
- Keywords not in KNOWLEDGE_BASE
- Question too vague

**Solutions:**
1. Rephrase question with specific keywords
2. Ask about specific procedures (trial balance, adjustments, etc.)
3. Reference specific compilation phases

---

## Performance Considerations

- **Knowledge Base:** 24+ procedures loaded in memory
- **Chat Response Time:** <200ms for intent detection
- **Database Queries:** Indexed on user_id, engagement_id, phase, step
- **Concurrent Users:** Supports multiple simultaneous sessions

---

**Status:** ✅ Production Ready  
**Last Updated:** November 27, 2025  
**Version:** 1.0
