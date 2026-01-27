# Audit Knowledge Chatbot - Quick Reference Guide

## Overview
The Audit Knowledge Chatbot provides interactive guidance for audit team members throughout the audit engagement lifecycle, supporting text and voice interactions with intent detection.

---

## Quick Start

### 1. Start a Chat Session
```bash
POST /api/v1/audit-knowledge/chat/session/start
?engagement_id=A2025-CLIENT1
&audit_phase=planning

Returns: session_id
```

### 2. Send a Message
```bash
POST /api/v1/audit-knowledge/chat/message
Body: {
    "engagement_id": "A2025-CLIENT1",
    "current_phase": "planning",
    "current_step": "plan_understand_business",
    "message": "How do I understand the client's business?",
    "input_type": "text"
}

Returns: Chatbot response with guidance
```

### 3. End Session
```bash
POST /api/v1/audit-knowledge/chat/session/{session_id}/end
?satisfaction_rating=5

Returns: Confirmation
```

---

## API Endpoints Summary

| Method | Endpoint | Purpose |
|--------|----------|---------|
| POST | `/chat/message` | Send chat message |
| POST | `/chat/voice` | Send voice message |
| POST | `/chat/session/start` | Start new chat |
| POST | `/chat/session/{id}/end` | End chat session |
| GET | `/chat/history/{engagement_id}` | Get chat history |
| POST | `/chat/feedback` | Rate response |
| GET | `/step/{step_id}` | Get step guidance |
| POST | `/step-guidance` | Get detailed guidance |
| GET | `/all-procedures` | List all procedures |
| POST | `/search` | Search knowledge base |
| GET | `/audit-phases` | List audit phases |
| GET | `/progress/{engagement_id}` | Get user progress |
| POST | `/get-recommendation` | Get recommendations |
| GET | `/phase/{phase_id}` | Get phase knowledge |
| WS | `/ws/{session_id}` | WebSocket chat |

---

## Audit Phases

```
PLANNING → RISK_ASSESSMENT → FIELDWORK → QUALITY_CONTROL → REPORTING
```

### Quick Phase Navigation

**Planning:** Understand business → Set materiality → Plan procedures → Assign team

**Risk Assessment:** Identify risks → Assess controls → Evaluate fraud → Check going concern

**Fieldwork:** Collect evidence → Test transactions → Record adjustments → Review work

**Quality Control:** Partner review → Documentation check → Verify compliance → Approve

**Reporting:** Draft report → Review → Prepare letter → Issue final report

---

## Audit Steps (By Phase)

### Planning Phase
- `plan_understand_business` - Business understanding
- `plan_materiality` - Materiality determination
- `plan_audit_procedures` - Procedure planning
- `plan_team_assignment` - Team assignment

### Risk Assessment Phase
- `risk_identify_risks` - Risk identification
- `risk_assess_controls` - Control assessment
- `risk_fraud_assessment` - Fraud risk evaluation
- `risk_going_concern` - Going concern check

### Fieldwork Phase
- `field_evidence_collection` - Evidence collection
- `field_testing` - Transaction testing
- `field_adjustments` - Adjustment recording
- `field_review` - Fieldwork review

### Quality Control Phase
- `qc_partner_review` - Partner review
- `qc_documentation` - Documentation check
- `qc_compliance` - Compliance verification
- `qc_approval` - Final approval

### Reporting Phase
- `report_draft` - Report drafting
- `report_review` - Report review
- `report_management_letter` - Management letter
- `report_final` - Final issuance

---

## Intent Types

The chatbot automatically detects and responds to:

| Intent | Keywords | Response |
|--------|----------|----------|
| `step_guidance` | how, help, guide, step | Detailed guidance |
| `procedure_question` | question, why, when, where | Procedure explanation |
| `reference_material` | reference, material, document | Links and resources |
| `best_practice` | best, practice, recommend | Best practices |
| `risk_guidance` | risk, concern, fraud, issue | Risk-focused help |
| `evidence_guidance` | evidence, collect, obtain | Evidence help |
| `documentation` | document, record, file | Documentation help |
| `technical_help` | system, button, error | System help |
| `escalation` | escalate, specialist, expert | Escalation |

---

## Code Examples

### Python - Get Step Guidance
```python
import requests

headers = {"Authorization": f"Bearer {token}"}
url = "http://localhost:8000/api/v1/audit-knowledge/step-guidance"

payload = {
    "engagement_id": "A2025-CLIENT1",
    "audit_phase": "planning",
    "audit_step": "plan_materiality",
    "user_question": "How do I calculate materiality?",
    "input_type": "text"
}

response = requests.post(url, json=payload, headers=headers)
guidance = response.json()
print(guidance["detailed_guidance"])
```

### JavaScript - Start Chat
```javascript
const startChat = async (engagementId, phase) => {
    const response = await fetch(
        `/api/v1/audit-knowledge/chat/session/start?` +
        `engagement_id=${engagementId}&audit_phase=${phase}`,
        {
            method: 'POST',
            headers: {
                'Authorization': `Bearer ${token}`,
                'Content-Type': 'application/json'
            }
        }
    );
    return response.json();
};
```

### JavaScript - Send Chat Message
```javascript
const sendMessage = async (engagementId, phase, step, message) => {
    const response = await fetch(
        '/api/v1/audit-knowledge/chat/message',
        {
            method: 'POST',
            headers: {
                'Authorization': `Bearer ${token}`,
                'Content-Type': 'application/json'
            },
            body: JSON.stringify({
                engagement_id: engagementId,
                current_phase: phase,
                current_step: step,
                message: message,
                input_type: 'text'
            })
        }
    );
    return response.json();
};
```

### JavaScript - WebSocket Chat
```javascript
const socket = new WebSocket(
    `ws://localhost:8000/audit/chat/ws/${sessionId}`
);

socket.onopen = () => {
    socket.send(JSON.stringify({
        message: "How do I test revenue completeness?",
        current_step: "field_evidence_collection",
        engagement_id: "A2025-CLIENT1"
    }));
};

socket.onmessage = (event) => {
    const response = JSON.parse(event.data);
    console.log(response.response);
};
```

---

## Common Workflows

### Workflow 1: Start Audit on Materiality Step
```bash
# 1. Get materiality step guidance
GET /api/v1/audit-knowledge/step/plan_materiality

# 2. Start chat session for this phase
POST /api/v1/audit-knowledge/chat/session/start
  ?engagement_id=A2025-ABC&audit_phase=planning

# 3. Ask specific questions
POST /api/v1/audit-knowledge/chat/message
  {engagement_id, current_phase, current_step, message}

# 4. End session with rating
POST /api/v1/audit-knowledge/chat/session/{id}/end
  ?satisfaction_rating=4
```

### Workflow 2: Search for Risk Assessment Info
```bash
# 1. Search knowledge base
POST /api/v1/audit-knowledge/search
  ?query=fraud%20risk&phase=risk_assessment

# 2. Get detailed info on selected result
GET /api/v1/audit-knowledge/step/risk_fraud_assessment

# 3. Chat about specific questions
POST /api/v1/audit-knowledge/chat/message
  {engagement_id, current_phase, current_step, message}
```

### Workflow 3: Track Progress Through Phase
```bash
# 1. Get phase guidance
GET /api/v1/audit-knowledge/audit-phases

# 2. Get current progress
GET /api/v1/audit-knowledge/progress/{engagement_id}

# 3. Get recommendations
POST /api/v1/audit-knowledge/get-recommendation
  ?engagement_id={id}&current_phase=planning&risk_level=medium

# 4. Access needed procedures
GET /api/v1/audit-knowledge/all-procedures
  ?phase=planning
```

---

## Database Initialization

The knowledge base is automatically populated on first run with sample procedures:

```python
# In audit_knowledge_chatbot.py
def create_sample_audit_knowledge(db: Session):
    # Creates 5+ sample procedures covering all phases
    # Should be called in main.py lifespan event
    pass
```

To manually seed or refresh:
```python
from audit_knowledge_chatbot import create_sample_audit_knowledge
from database import SessionLocal

db = SessionLocal()
create_sample_audit_knowledge(db)
```

---

## Response Formats

### Step Guidance Response
```json
{
    "audit_step": "plan_materiality",
    "title": "Determining Materiality",
    "description": "Calculate overall materiality...",
    "detailed_guidance": "Step 1: Select benchmarks...",
    "key_points": ["Point 1", "Point 2"],
    "common_mistakes": ["Mistake 1", "Mistake 2"],
    "estimated_hours": 4.0,
    "difficulty_level": "intermediate",
    "required_documentation": ["Form 1", "Form 2"],
    "related_steps": ["step_id_1", "step_id_2"],
    "reference_materials": [
        {"name": "ISA 320", "link": "..."}
    ]
}
```

### Chat Message Response
```json
{
    "message_id": "MSG-ABC123",
    "intent_detected": "step_guidance",
    "chatbot_response": "To calculate materiality...",
    "response_type": "step_guidance",
    "follow_up_questions": ["Question 1?", "Question 2?"],
    "recommended_materials": [
        {"name": "Reference", "link": "..."}
    ],
    "next_steps": ["step_id_1", "step_id_2"]
}
```

---

## Error Responses

### 404 - Not Found
```json
{
    "detail": "Knowledge not found for step: invalid_step"
}
```

### 401 - Unauthorized
```json
{
    "detail": "Not authenticated"
}
```

### 403 - Forbidden
```json
{
    "detail": "Not enough permissions"
}
```

### 500 - Server Error
```json
{
    "detail": "Chatbot error: {error_message}"
}
```

---

## Performance Tips

1. **Cache Knowledge Base** - Knowledge items rarely change, consider client-side caching
2. **Use Search** - For large knowledge bases, search before fetching individual items
3. **Batch Messages** - Send multiple chat messages in single session
4. **WebSocket** - Use WebSocket for continuous conversations to reduce overhead
5. **Index Searches** - Knowledge base table should have indexes on frequently searched fields

---

## Security Notes

- All endpoints require JWT authentication
- Role-based access control (RBAC) enforced at endpoint level
- User can only view their own progress and chat history
- Admin can view all users' interactions
- No sensitive data stored in chat messages

---

## Testing

### Manual Testing
```bash
# 1. Get token
curl -X POST "http://localhost:8000/api/v1/auth/token" \
  -d "email=admin@firm.com&password=password"

# 2. Test endpoint with token
curl -X GET "http://localhost:8000/api/v1/audit-knowledge/audit-phases" \
  -H "Authorization: Bearer {token}"
```

### Unit Test Template
```python
def test_get_step_guidance():
    # Arrange
    token = get_test_token()
    payload = {...}
    
    # Act
    response = client.post(
        "/api/v1/audit-knowledge/step-guidance",
        headers={"Authorization": f"Bearer {token}"},
        json=payload
    )
    
    # Assert
    assert response.status_code == 200
    assert "detailed_guidance" in response.json()
```

---

## Frequently Asked Questions

**Q: How often is the knowledge base updated?**
A: Knowledge base is manually updated by administrators. Recommend quarterly reviews.

**Q: Can users customize their chat experience?**
A: Currently not, but future versions will support personalization.

**Q: Is there a mobile app?**
A: Mobile version available through responsive web interface. Native app planned for v2.0.

**Q: How do I add new audit procedures?**
A: Add entries to `AuditKnowledgeBase` table with required fields. Requires admin access.

**Q: Can the chatbot explain ISA standards?**
A: Yes, standards references are linked in responses. Full text integration planned.

---

## Version History

- **v1.0** (Jan 2025) - Initial release with 15+ audit procedures
- **v1.1** (Planned) - Voice support and AI-powered responses
- **v2.0** (Planned) - Mobile app and video tutorials

---

**Last Updated:** January 15, 2025
**Status:** ✅ Production Ready
