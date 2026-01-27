# Audit Knowledge Chatbot & Guidance Module Documentation

## Module Overview

The **Audit Knowledge Chatbot** is a comprehensive guidance system that provides step-by-step assistance to audit team members throughout the audit engagement lifecycle. It combines a structured knowledge base with an intelligent chatbot interface that supports both text and voice interactions.

### Key Features

✅ **Multi-Phase Audit Guidance** - Support for all audit phases from planning to reporting
✅ **Interactive Chatbot** - Text and voice-based conversational guidance
✅ **Knowledge Base** - 15+ audit procedures with detailed guidance
✅ **Intent Detection** - Smart recognition of user questions and needs
✅ **Session Management** - Persistent chat sessions with conversation history
✅ **Progress Tracking** - Monitor user progress through audit steps
✅ **Real-Time Chat** - WebSocket support for continuous conversations
✅ **Feedback System** - Collect user feedback on chatbot responses
✅ **Search Functionality** - Full-text search across knowledge base
✅ **Best Practices** - ISA and GAAS compliant guidance

---

## Module Architecture

### 1. Database Models

#### `AuditKnowledgeBase`
Stores audit procedures, standards, and guidance information.

```python
CREATE TABLE audit_knowledge_base (
    knowledge_id VARCHAR(50) PRIMARY KEY,
    audit_phase VARCHAR(50),           # planning, risk_assessment, fieldwork, etc.
    audit_step VARCHAR(100),           # Specific audit step
    title VARCHAR(255),                # Step title
    description TEXT,                  # Description of the step
    detailed_guidance TEXT,            # Step-by-step guidance
    key_points JSON,                   # List of key points
    common_mistakes JSON,              # Common errors to avoid
    reference_materials JSON,          # Links to reference docs
    related_steps JSON,                # Related audit steps
    risk_areas JSON,                   # Associated risk areas
    required_documentation JSON,       # Required documents
    estimated_hours FLOAT,             # Time estimate for step
    difficulty_level VARCHAR(20),      # beginner, intermediate, advanced
    is_active BOOLEAN DEFAULT TRUE,
    created_date DATETIME,
    updated_date DATETIME
);
```

#### `AuditChatMessage`
Stores individual chatbot messages and responses.

```python
CREATE TABLE audit_chat_messages (
    message_id VARCHAR(50) PRIMARY KEY,
    user_id INTEGER NOT NULL,
    engagement_id VARCHAR(50) NOT NULL,
    current_phase VARCHAR(50),
    current_step VARCHAR(100),
    user_message TEXT,
    user_message_type VARCHAR(20),     # text or voice
    intent_detected VARCHAR(50),       # Step guidance, procedure question, etc.
    chatbot_response TEXT,
    response_type VARCHAR(50),         # guidance, reference, best_practice, etc.
    is_helpful BOOLEAN,                # User feedback
    created_date DATETIME,
    updated_date DATETIME
);
```

#### `AuditStepProgress`
Tracks user progress through audit steps and phases.

```python
CREATE TABLE audit_step_progress (
    user_id INTEGER PRIMARY KEY,
    engagement_id VARCHAR(50) PRIMARY KEY,
    audit_phase VARCHAR(50),
    current_step VARCHAR(100),
    steps_completed JSON,              # List of completed steps
    current_progress_percentage INTEGER,
    is_phase_complete BOOLEAN DEFAULT FALSE,
    time_spent_minutes INTEGER,
    chat_interactions INTEGER,
    last_step_accessed DATETIME,
    phase_started_date DATETIME,
    phase_completed_date DATETIME
);
```

#### `AuditChatSession`
Manages chat session information and conversation logs.

```python
CREATE TABLE audit_chat_sessions (
    session_id VARCHAR(100) PRIMARY KEY,
    user_id INTEGER NOT NULL,
    engagement_id VARCHAR(50) NOT NULL,
    audit_phase VARCHAR(50),
    started_date DATETIME,
    last_activity_date DATETIME,
    message_count INTEGER,
    session_duration_minutes INTEGER,
    conversation_log JSON,             # Full conversation history
    session_status VARCHAR(20),        # active, completed, paused
    satisfaction_rating INTEGER        # 1-5 star rating
);
```

### 2. Enums

#### `AuditPhase`
Represents different phases of an audit engagement:
- `PLANNING` - Audit planning and engagement acceptance
- `RISK_ASSESSMENT` - Risk identification and assessment
- `FIELDWORK` - Performing audit procedures
- `QUALITY_CONTROL` - Partner quality control review
- `REPORTING` - Audit reporting
- `COMPLETION` - Engagement completion

#### `AuditStep`
Detailed audit steps within each phase:

**Planning Phase:**
- `PLAN_UNDERSTAND_BUSINESS` - Understanding client's business
- `PLAN_MATERIALITY` - Determining materiality
- `PLAN_AUDIT_PROCEDURES` - Planning audit procedures
- `PLAN_TEAM_ASSIGNMENT` - Assigning audit team

**Risk Assessment Phase:**
- `RISK_IDENTIFY_RISKS` - Identifying risks of misstatement
- `RISK_ASSESS_CONTROLS` - Assessing control environment
- `RISK_FRAUD_ASSESSMENT` - Fraud risk assessment
- `RISK_GOING_CONCERN` - Going concern evaluation

**Fieldwork Phase:**
- `FIELD_EVIDENCE_COLLECTION` - Collecting audit evidence
- `FIELD_TESTING` - Testing transactions and balances
- `FIELD_ADJUSTMENTS` - Recording adjustments
- `FIELD_REVIEW` - Reviewing fieldwork

**Quality Control Phase:**
- `QC_PARTNER_REVIEW` - Partner quality review
- `QC_DOCUMENTATION` - Documentation review
- `QC_COMPLIANCE` - Compliance with standards
- `QC_APPROVAL` - Approval for release

**Reporting Phase:**
- `REPORT_DRAFT` - Drafting audit report
- `REPORT_REVIEW` - Report review
- `REPORT_MANAGEMENT_LETTER` - Management letter
- `REPORT_FINAL` - Final report issuance

#### `ChatIntentType`
User intent detection types:
- `STEP_GUIDANCE` - Help with current step
- `PROCEDURE_QUESTION` - Questions about procedures
- `REFERENCE_MATERIAL` - Request for reference docs
- `BEST_PRACTICE` - Best practice advice
- `RISK_GUIDANCE` - Risk assessment help
- `EVIDENCE_GUIDANCE` - Evidence collection help
- `DOCUMENTATION` - Documentation requirements
- `TECHNICAL_HELP` - System usage help
- `ESCALATION` - Need specialist help

---

## API Endpoints

### 1. Audit Step Guidance

#### GET `/api/v1/audit-knowledge/step/{step_id}`
Retrieve knowledge base entry for a specific audit step.

**Parameters:**
- `step_id` (path) - The audit step ID (e.g., "plan_understand_business")

**Response:**
```json
{
    "knowledge_id": "KNOW-ABC123",
    "audit_phase": "planning",
    "audit_step": "plan_understand_business",
    "title": "Understanding the Client's Business",
    "description": "Comprehensive understanding of the client's business model...",
    "detailed_guidance": "Step 1: Gather background information...",
    "key_points": ["Obtain understanding of entity", "Identify business risks"],
    "common_mistakes": ["Insufficient documentation", "Overlooking risks"],
    "difficulty_level": "beginner",
    "estimated_hours": 8.0
}
```

**Access:** Admin, Manager, Partner, Senior Associate, Associate

---

#### POST `/api/v1/audit-knowledge/step-guidance`
Get detailed guidance for a specific audit step with context.

**Request Body:**
```json
{
    "engagement_id": "A2025-CLIENT1",
    "audit_phase": "planning",
    "audit_step": "plan_understand_business",
    "user_question": "How do I start understanding the client's business?",
    "input_type": "text"
}
```

**Response:**
```json
{
    "audit_step": "plan_understand_business",
    "title": "Understanding the Client's Business",
    "description": "Comprehensive understanding...",
    "detailed_guidance": "Step-by-step guidance...",
    "key_points": ["Key point 1", "Key point 2"],
    "common_mistakes": ["Mistake 1", "Mistake 2"],
    "estimated_hours": 8.0,
    "difficulty_level": "beginner",
    "required_documentation": ["Business Form", "Notes"],
    "related_steps": ["plan_materiality", "risk_identify_risks"],
    "reference_materials": [
        {"name": "ISA 315", "link": "https://..."}
    ]
}
```

**Access:** Admin, Manager, Partner, Senior Associate, Associate

---

### 2. Chat Endpoints

#### POST `/api/v1/audit-knowledge/chat/message`
Send a text message to the audit knowledge chatbot.

**Request Body:**
```json
{
    "engagement_id": "A2025-CLIENT1",
    "current_phase": "planning",
    "current_step": "plan_understand_business",
    "message": "How do I evaluate the control environment?",
    "input_type": "text"
}
```

**Response:**
```json
{
    "message_id": "MSG-ABC123",
    "intent_detected": "procedure_question",
    "chatbot_response": "The control environment includes...",
    "response_type": "procedure_question",
    "follow_up_questions": [
        "Can you provide more details?",
        "What are common mistakes?"
    ],
    "recommended_materials": [
        {"name": "ISA 315", "link": "..."}
    ],
    "next_steps": ["risk_assess_controls", "risk_fraud_assessment"]
}
```

**Access:** Admin, Manager, Partner, Senior Associate, Associate

---

#### POST `/api/v1/audit-knowledge/chat/voice`
Process voice input and return text response.

**Request Body:**
```json
{
    "audio_base64": "UklGRi4A...",
    "language": "en-US",
    "engagement_id": "A2025-CLIENT1",
    "current_phase": "planning"
}
```

**Response:**
```json
{
    "status": "processing",
    "message": "Voice message received. Converting to text...",
    "timestamp": "2025-01-15T10:30:00"
}
```

**Note:** Requires speech-to-text service integration (Google Cloud Speech, AWS Transcribe)

**Access:** Admin, Manager, Partner, Senior Associate, Associate

---

#### POST `/api/v1/audit-knowledge/chat/session/start`
Start a new audit knowledge chat session.

**Request Parameters:**
- `engagement_id` (query) - Engagement ID
- `audit_phase` (query) - Current audit phase

**Response:**
```json
{
    "session_id": "CHAT-ABC123DEF456",
    "user_id": 5,
    "engagement_id": "A2025-CLIENT1",
    "audit_phase": "planning",
    "started_date": "2025-01-15T10:30:00",
    "message_count": 0,
    "session_duration_minutes": 0,
    "session_status": "active"
}
```

**Access:** Admin, Manager, Partner, Senior Associate, Associate

---

#### POST `/api/v1/audit-knowledge/chat/session/{session_id}/end`
End a chat session and optionally provide satisfaction rating.

**Request Parameters:**
- `session_id` (path) - Session ID
- `satisfaction_rating` (query) - Optional rating (1-5)

**Response:**
```json
{
    "status": "completed",
    "message_count": "15",
    "rating": "5"
}
```

**Access:** Admin, Manager, Partner, Senior Associate, Associate

---

#### GET `/api/v1/audit-knowledge/chat/history/{engagement_id}`
Retrieve chat message history for an engagement.

**Request Parameters:**
- `engagement_id` (path) - Engagement ID
- `limit` (query) - Max results (default: 50)

**Response:**
```json
{
    "engagement_id": "A2025-CLIENT1",
    "total_messages": 35,
    "total_sessions": 5,
    "recent_messages": [
        {
            "message_id": "MSG-ABC",
            "user_message": "How do I evaluate control environment?",
            "intent": "procedure_question",
            "created_date": "2025-01-15T10:30:00",
            "is_helpful": true
        }
    ]
}
```

**Access:** Admin, Manager, Partner, Senior Associate

---

#### POST `/api/v1/audit-knowledge/chat/feedback`
Submit feedback on a chatbot response.

**Request Parameters:**
- `message_id` (query) - Message ID
- `is_helpful` (query) - Was response helpful? (true/false)

**Response:**
```json
{
    "status": "feedback_recorded",
    "helpful": "true"
}
```

**Access:** Admin, Manager, Partner, Senior Associate, Associate

---

### 3. Knowledge Base Search

#### GET `/api/v1/audit-knowledge/all-procedures`
List all available audit procedures.

**Request Parameters:**
- `phase` (query) - Optional phase filter (planning, risk_assessment, fieldwork, etc.)

**Response:**
```json
{
    "count": 15,
    "phase_filter": "all",
    "procedures": {
        "planning_001": {
            "phase": "planning",
            "title": "Engagement Planning",
            "description": "Plan the audit engagement...",
            "procedures": ["Evaluate client background", "Assess independence"]
        }
    },
    "timestamp": "2025-01-15T10:30:00"
}
```

**Access:** Admin, Manager, Partner, Senior Associate, Associate

---

#### POST `/api/v1/audit-knowledge/search`
Search audit knowledge base by query.

**Request Parameters:**
- `query` (query) - Search query (title or description)
- `category` (query) - Optional category filter

**Response:**
```json
{
    "query": "materiality",
    "results_count": 5,
    "results": [
        {
            "type": "procedure",
            "id": "planning_002",
            "content": {
                "title": "Determining Materiality",
                "description": "Calculate overall materiality..."
            }
        }
    ],
    "timestamp": "2025-01-15T10:30:00"
}
```

**Access:** Admin, Manager, Partner, Senior Associate

---

### 4. Phase & Progress Endpoints

#### GET `/api/v1/audit-knowledge/audit-phases`
Get all audit phases with descriptions.

**Response:**
```json
{
    "phases": [
        {
            "phase": "planning",
            "guidance": {
                "phase_title": "Engagement Planning",
                "description": "Plan the audit engagement...",
                "key_activities": ["Accept engagement", "Understand business"],
                "duration": "1-2 weeks",
                "success_criteria": ["Engagement letter signed", "Materiality documented"]
            }
        }
    ],
    "timestamp": "2025-01-15T10:30:00"
}
```

**Access:** Admin, Manager, Partner, Senior Associate, Associate

---

#### GET `/api/v1/audit-knowledge/progress/{engagement_id}`
Get user's progress through audit steps.

**Request Parameters:**
- `engagement_id` (path) - Engagement ID

**Response:**
```json
{
    "engagement_id": "A2025-CLIENT1",
    "audit_phase": "planning",
    "current_step": "plan_understand_business",
    "progress_percentage": 45,
    "steps_completed": ["plan_understand_business"],
    "is_phase_complete": false,
    "time_spent_minutes": 240,
    "chat_interactions": 8
}
```

**Access:** Admin, Manager, Partner, Senior Associate

---

#### POST `/api/v1/audit-knowledge/get-recommendation`
Get AI-recommended procedures based on engagement context.

**Request Parameters:**
- `engagement_id` (query) - Engagement ID
- `current_phase` (query) - Current audit phase
- `risk_level` (query) - Risk level (low, medium, high)

**Response:**
```json
{
    "engagement_id": "A2025-CLIENT1",
    "current_phase": "risk_assessment",
    "risk_level": "high",
    "recommended_procedures": {
        "risk_001": {
            "title": "Fraud Risk Assessment",
            "description": "Comprehensive fraud risk assessment procedures"
        }
    },
    "recommendations": [
        "Increase sample sizes",
        "Use more senior staff",
        "Implement additional analytical procedures"
    ],
    "timestamp": "2025-01-15T10:30:00"
}
```

**Access:** Admin, Manager, Partner, Senior Associate, Associate

---

### 5. WebSocket Endpoint

#### WS `/audit/chat/ws/{session_id}`
Real-time chat via WebSocket for persistent connection.

**Message Format (Client to Server):**
```json
{
    "message": "How do I test revenue completeness?",
    "current_step": "field_evidence_collection",
    "engagement_id": "A2025-CLIENT1"
}
```

**Message Format (Server to Client):**
```json
{
    "type": "response",
    "response": "To test revenue completeness...",
    "intent": "procedure_question",
    "key_points": ["Check sales journal completeness"],
    "next_steps": ["field_testing", "field_adjustments"]
}
```

**Connection:** Supports persistent connections for continuous conversation

**Access:** Admin, Manager, Partner, Senior Associate, Associate

---

## Knowledge Base Content

### Audit Phases & Steps

#### 1. Planning Phase
- **Understanding Business** - Gather client background and business information
- **Materiality** - Calculate overall materiality and performance materiality
- **Audit Procedures** - Plan specific audit procedures
- **Team Assignment** - Assign appropriate audit team members

#### 2. Risk Assessment Phase
- **Identify Risks** - Identify risks of material misstatement
- **Assess Controls** - Evaluate internal control effectiveness
- **Fraud Risk** - Assess fraud risk factors
- **Going Concern** - Evaluate going concern

#### 3. Fieldwork Phase
- **Evidence Collection** - Collect sufficient appropriate evidence
- **Testing** - Test transactions and account balances
- **Adjustments** - Record identified adjustments
- **Review** - Review fieldwork documentation

#### 4. Quality Control Phase
- **Partner Review** - Conduct partner quality control review
- **Documentation** - Review documentation completeness
- **Compliance** - Verify compliance with standards
- **Approval** - Obtain approval for report issuance

#### 5. Reporting Phase
- **Draft Report** - Prepare audit report draft
- **Review** - Review report for accuracy and compliance
- **Management Letter** - Prepare management letter
- **Final Report** - Finalize and issue report

---

## Intent Detection

The chatbot automatically detects user intent using keyword matching:

| Intent Type | Keywords | Response Type |
|-------------|----------|---------------|
| Step Guidance | how, help, guide, step, procedure | Detailed step-by-step guidance |
| Procedure Question | question, why, when, where, what | Explanation of procedures |
| Reference Material | reference, material, document, link | Links and references |
| Best Practice | best, practice, recommendation, tips | Best practice advice |
| Risk Guidance | risk, concern, issue, problem, fraud | Risk-focused guidance |
| Evidence Guidance | evidence, collect, gather, obtain | Evidence collection help |
| Documentation | document, record, file, keep | Documentation requirements |
| Technical Help | system, button, click, error | System usage help |
| Escalation | escalate, specialist, expert, help | Escalation to specialist |

---

## Integration with Main System

### Import in main.py
```python
from audit_knowledge_chatbot import router as audit_knowledge_router
```

### Router Registration
```python
app.include_router(
    audit_knowledge_router, 
    prefix="/api/v1/audit-knowledge", 
    tags=["45. Audit Knowledge Chatbot & Guidance"]
)
```

### Initialization
Knowledge base tables are automatically created during app startup via the `Base.metadata.create_all()` call in the lifespan event.

---

## Usage Examples

### Example 1: Get Guidance on Materiality

**User Query:** "How do I determine materiality for this audit?"

**API Call:**
```bash
curl -X POST "http://localhost:8000/api/v1/audit-knowledge/step-guidance" \
  -H "Authorization: Bearer {token}" \
  -H "Content-Type: application/json" \
  -d {
    "engagement_id": "A2025-CLIENT1",
    "audit_phase": "planning",
    "audit_step": "plan_materiality",
    "user_question": "How do I determine materiality?"
  }
```

**Response:**
The system returns detailed guidance on materiality calculation including benchmarks, percentages, and documentation requirements.

---

### Example 2: Chat Session for Risk Assessment

**Step 1: Start Session**
```bash
curl -X POST "http://localhost:8000/api/v1/audit-knowledge/chat/session/start?engagement_id=A2025-CLIENT1&audit_phase=risk_assessment"
```

**Step 2: Send Messages**
```bash
curl -X POST "http://localhost:8000/api/v1/audit-knowledge/chat/message" \
  -d {
    "engagement_id": "A2025-CLIENT1",
    "current_phase": "risk_assessment",
    "current_step": "risk_identify_risks",
    "message": "What are the main fraud risk factors I should consider?",
    "input_type": "text"
  }
```

**Step 3: End Session**
```bash
curl -X POST "http://localhost:8000/api/v1/audit-knowledge/chat/session/{session_id}/end?satisfaction_rating=5"
```

---

### Example 3: Search Knowledge Base

**Search for Evidence Collection Guidance**
```bash
curl -X POST "http://localhost:8000/api/v1/audit-knowledge/search?query=evidence&phase=fieldwork"
```

---

## Role-Based Access Control

All endpoints require authentication and follow RBAC:

| Role | Access |
|------|--------|
| Admin | Full access to all endpoints |
| Partner | Full access to guidance, search, and progress tracking |
| Manager | Full access to guidance, search, and progress tracking |
| Senior Associate | Full access except cannot view other user's progress |
| Associate | Limited access to guidance and chat |
| Support Staff | View-only access to guidance |

---

## Best Practices

### For Audit Team Members:

1. **Start with Phase Guidance** - Begin each phase by reviewing phase guidance
2. **Follow Step-by-Step** - Use step guidance for each audit step
3. **Leverage Search** - Search knowledge base for specific topics
4. **Use Chat for Questions** - Ask the chatbot about confusing areas
5. **Track Progress** - Monitor progress through audit phases
6. **Provide Feedback** - Rate helpful responses to improve system

### For System Administrators:

1. **Keep Knowledge Base Updated** - Regularly update procedures and guidance
2. **Monitor Chat Sessions** - Review chat logs for training opportunities
3. **Analyze Intent Distribution** - Use intent detection data to identify common questions
4. **Gather Feedback** - Collect user satisfaction ratings
5. **Update Standards** - Keep ISA/GAAS references current

---

## Future Enhancements

### Planned Features:

- [ ] **Voice Output** - Text-to-speech for accessibility
- [ ] **Multi-Language Support** - Guidance in multiple languages
- [ ] **AI-Powered Responses** - Integration with LLMs for dynamic responses
- [ ] **Video Tutorials** - Step-by-step video guidance
- [ ] **Mobile App** - Mobile-friendly chatbot interface
- [ ] **Analytics Dashboard** - Insights into audit team usage patterns
- [ ] **Integration with Industry Standards** - Auto-updated ISA/GAAS references
- [ ] **Peer Learning** - Share best practices across team
- [ ] **Performance Analytics** - Track team efficiency improvements

---

## Troubleshooting

### Issue: Chatbot Response Not Relevant

**Solution:**
1. Check intent detection - ensure keywords match intent type
2. Verify step ID is correct
3. Check knowledge base entry for completeness
4. Escalate to manager if needed

### Issue: Chat Session Not Starting

**Solution:**
1. Verify engagement_id exists
2. Check user authentication and permissions
3. Ensure audit_phase is valid
4. Review server logs for errors

### Issue: Progress Not Updating

**Solution:**
1. Verify step_id is in correct format
2. Ensure user is authenticated
3. Check database connectivity
4. Verify engagement_id matches user's engagements

---

## Support & Escalation

For issues or questions:
1. Review this documentation
2. Search knowledge base for similar topics
3. Contact your audit manager
4. Escalate to system administrator if needed

---

## Revision History

| Version | Date | Changes |
|---------|------|---------|
| 1.0 | 2025-01-15 | Initial release with 15 audit procedures |
| 1.1 | TBD | Voice support and AI responses |
| 2.0 | TBD | Mobile app and video tutorials |

---

**Last Updated:** January 15, 2025
**Module Status:** ✅ Active and Production-Ready
