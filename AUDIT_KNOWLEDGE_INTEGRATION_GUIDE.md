# Audit Knowledge Chatbot - Integration & Implementation Guide

## Overview

This guide provides step-by-step instructions for integrating the Audit Knowledge Chatbot into your audit workflow and developing custom implementations.

---

## Table of Contents

1. [System Setup](#system-setup)
2. [Frontend Integration](#frontend-integration)
3. [Custom Implementations](#custom-implementations)
4. [Advanced Features](#advanced-features)
5. [Deployment](#deployment)
6. [Maintenance](#maintenance)

---

## System Setup

### Prerequisites

- FastAPI v0.104+ running
- SQLAlchemy with active database connection
- Python 3.10+
- JWT authentication configured
- Access to main.py for router registration

### Step 1: Verify Router Registration

Confirm in `main.py`:

```python
# Line ~50: Import
from audit_knowledge_chatbot import router as audit_knowledge_router

# Line ~140: Registration
app.include_router(
    audit_knowledge_router, 
    prefix="/api/v1/audit-knowledge", 
    tags=["45. Audit Knowledge Chatbot & Guidance"]
)
```

### Step 2: Initialize Database

Database tables are created automatically on app startup:
- `audit_knowledge_base` - Procedure knowledge
- `audit_chat_messages` - Chat history
- `audit_step_progress` - User progress
- `audit_chat_sessions` - Session management

Verify by checking database:
```sql
SELECT name FROM sqlite_master 
WHERE type='table' AND name LIKE 'audit_%';
```

### Step 3: Seed Sample Knowledge

On first run, sample knowledge is created. Verify:
```bash
GET /api/v1/audit-knowledge/all-procedures

Expected: 5+ procedures with guidance
```

---

## Frontend Integration

### Basic HTML/JavaScript Setup

#### Step 1: Create Chat Component

```html
<!-- audit-knowledge-chat.html -->
<div id="chat-container" class="chat-interface">
    <div id="chat-header" class="chat-header">
        <h2>Audit Knowledge Assistant</h2>
        <span id="phase-indicator">Phase: <strong id="current-phase">Planning</strong></span>
    </div>
    
    <div id="chat-messages" class="chat-messages"></div>
    
    <div class="chat-input-area">
        <input 
            type="text" 
            id="user-input" 
            placeholder="Ask about current audit step..."
            class="chat-input"
        />
        <button id="send-btn" class="send-btn">Send</button>
        <button id="voice-btn" class="voice-btn">🎤 Voice</button>
    </div>
    
    <div class="chat-controls">
        <button id="end-chat-btn">End Session</button>
        <div id="rating" class="rating">
            Rate this response: ⭐⭐⭐⭐⭐
        </div>
    </div>
</div>

<style>
.chat-interface {
    width: 400px;
    border: 1px solid #ddd;
    border-radius: 8px;
    display: flex;
    flex-direction: column;
    height: 600px;
    font-family: -apple-system, BlinkMacSystemFont, 'Segoe UI', Roboto;
}

.chat-header {
    background: #1e40af;
    color: white;
    padding: 15px;
    border-radius: 8px 8px 0 0;
}

.chat-messages {
    flex: 1;
    overflow-y: auto;
    padding: 15px;
    background: #f5f5f5;
}

.chat-message {
    margin: 10px 0;
    padding: 10px;
    border-radius: 6px;
}

.user-message {
    background: #1e40af;
    color: white;
    margin-left: 20%;
    text-align: right;
}

.bot-message {
    background: white;
    border-left: 3px solid #1e40af;
    margin-right: 20%;
}

.chat-input-area {
    display: flex;
    gap: 8px;
    padding: 10px;
    border-top: 1px solid #ddd;
}

.chat-input {
    flex: 1;
    padding: 8px;
    border: 1px solid #ddd;
    border-radius: 4px;
}

.send-btn, .voice-btn, #end-chat-btn {
    padding: 8px 12px;
    background: #1e40af;
    color: white;
    border: none;
    border-radius: 4px;
    cursor: pointer;
}

.send-btn:hover {
    background: #1e3a8a;
}
</style>
```

#### Step 2: Initialize Chat

```javascript
// audit-knowledge-chat.js

class AuditKnowledgeChat {
    constructor(config = {}) {
        this.token = config.token;
        this.engagementId = config.engagementId;
        this.currentPhase = config.phase || 'planning';
        this.currentStep = config.step || 'plan_understand_business';
        this.sessionId = null;
        this.apiBase = config.apiBase || '/api/v1/audit-knowledge';
        
        this.init();
    }
    
    async init() {
        // Start session
        const session = await this.startSession();
        this.sessionId = session.session_id;
        
        // Setup event listeners
        document.getElementById('send-btn').addEventListener('click', 
            () => this.sendMessage());
        document.getElementById('user-input').addEventListener('keypress', 
            (e) => e.key === 'Enter' && this.sendMessage());
        document.getElementById('voice-btn').addEventListener('click', 
            () => this.startVoiceInput());
        document.getElementById('end-chat-btn').addEventListener('click', 
            () => this.endSession());
        
        this.displayWelcome();
    }
    
    async startSession() {
        const response = await fetch(
            `${this.apiBase}/chat/session/start?` +
            `engagement_id=${this.engagementId}&` +
            `audit_phase=${this.currentPhase}`,
            {
                method: 'POST',
                headers: {
                    'Authorization': `Bearer ${this.token}`,
                    'Content-Type': 'application/json'
                }
            }
        );
        return response.json();
    }
    
    async sendMessage() {
        const input = document.getElementById('user-input');
        const message = input.value.trim();
        
        if (!message) return;
        
        // Display user message
        this.displayMessage(message, 'user');
        input.value = '';
        
        try {
            // Send to chatbot
            const response = await fetch(
                `${this.apiBase}/chat/message`,
                {
                    method: 'POST',
                    headers: {
                        'Authorization': `Bearer ${this.token}`,
                        'Content-Type': 'application/json'
                    },
                    body: JSON.stringify({
                        engagement_id: this.engagementId,
                        current_phase: this.currentPhase,
                        current_step: this.currentStep,
                        message: message,
                        input_type: 'text'
                    })
                }
            );
            
            const data = await response.json();
            
            // Display bot response
            this.displayMessage(data.chatbot_response, 'bot');
            
            // Show follow-up options
            if (data.follow_up_questions) {
                this.displayFollowUpQuestions(data.follow_up_questions);
            }
            
            // Store message ID for feedback
            this.lastMessageId = data.message_id;
            this.setupFeedback(data.message_id);
            
        } catch (error) {
            this.displayMessage('Error: Could not get response', 'error');
            console.error(error);
        }
    }
    
    displayMessage(text, type = 'bot') {
        const messagesDiv = document.getElementById('chat-messages');
        const messageEl = document.createElement('div');
        messageEl.className = `chat-message ${type}-message`;
        messageEl.textContent = text;
        messagesDiv.appendChild(messageEl);
        messagesDiv.scrollTop = messagesDiv.scrollHeight;
    }
    
    displayFollowUpQuestions(questions) {
        const messagesDiv = document.getElementById('chat-messages');
        const qDiv = document.createElement('div');
        qDiv.className = 'follow-up-questions';
        qDiv.innerHTML = '<strong>Related questions:</strong><br>';
        
        questions.forEach(q => {
            const btn = document.createElement('button');
            btn.textContent = q;
            btn.onclick = () => {
                document.getElementById('user-input').value = q;
                this.sendMessage();
            };
            btn.style.cssText = 'display:block; margin:5px 0; width:100%; text-align:left;';
            qDiv.appendChild(btn);
        });
        
        messagesDiv.appendChild(qDiv);
    }
    
    setupFeedback(messageId) {
        const ratingDiv = document.querySelector('.rating');
        ratingDiv.innerHTML = 'Was this helpful? ';
        
        const yesBtn = document.createElement('button');
        yesBtn.textContent = 'Yes ✓';
        yesBtn.onclick = () => this.submitFeedback(messageId, true);
        
        const noBtn = document.createElement('button');
        noBtn.textContent = 'No ✗';
        noBtn.onclick = () => this.submitFeedback(messageId, false);
        
        ratingDiv.appendChild(yesBtn);
        ratingDiv.appendChild(noBtn);
    }
    
    async submitFeedback(messageId, isHelpful) {
        await fetch(
            `${this.apiBase}/chat/feedback?` +
            `message_id=${messageId}&is_helpful=${isHelpful}`,
            {
                method: 'POST',
                headers: {
                    'Authorization': `Bearer ${this.token}`
                }
            }
        );
    }
    
    async startVoiceInput() {
        // Requires Web Audio API
        this.displayMessage('Voice input not yet implemented. Use text input.', 'bot');
    }
    
    async endSession() {
        await fetch(
            `${this.apiBase}/chat/session/${this.sessionId}/end?satisfaction_rating=4`,
            {
                method: 'POST',
                headers: {
                    'Authorization': `Bearer ${this.token}`
                }
            }
        );
        this.displayMessage('Session ended. Thank you!', 'bot');
    }
    
    displayWelcome() {
        this.displayMessage(
            `Welcome to Audit Knowledge Assistant! ` +
            `I'm here to help you with the ${this.currentPhase} phase. ` +
            `Ask me anything about audit procedures.`,
            'bot'
        );
    }
    
    updatePhase(phase, step) {
        this.currentPhase = phase;
        this.currentStep = step;
        document.getElementById('current-phase').textContent = phase;
        this.displayMessage(
            `Switched to ${phase} phase. Ready to help with ${step}!`,
            'bot'
        );
    }
}

// Initialize
const chat = new AuditKnowledgeChat({
    token: localStorage.getItem('access_token'),
    engagementId: 'A2025-CLIENT1',
    phase: 'planning',
    step: 'plan_understand_business'
});
```

#### Step 3: Add to Audit Page

```html
<!-- In your audit engagement page -->
<div class="page-layout">
    <div class="main-content">
        <!-- Audit engagement content -->
    </div>
    
    <div class="sidebar">
        <div id="audit-knowledge-chat"></div>
    </div>
</div>

<script src="/js/audit-knowledge-chat.js"></script>
<script>
    document.addEventListener('DOMContentLoaded', () => {
        const chat = new AuditKnowledgeChat({
            token: localStorage.getItem('access_token'),
            engagementId: getEngagementId(),
            phase: getCurrentPhase(),
            step: getCurrentStep()
        });
    });
</script>
```

---

## Custom Implementations

### Extend Chatbot with Custom Responses

```python
# custom_audit_responses.py

from audit_knowledge_chatbot import AuditKnowledgeChatbot

class CustomAuditChatbot(AuditKnowledgeChatbot):
    """Extended chatbot with custom firm knowledge"""
    
    CUSTOM_RESPONSES = {
        "materiality": """
        At our firm, we typically use:
        - Revenue: 5% for retail/manufacturing
        - Net Income: 5% for services
        - Assets: 1% for financial institutions
        
        Always discuss with the partner before finalizing.
        """,
        
        "documentation": """
        Required for all audits:
        1. Planning memo
        2. Risk assessment
        3. Testing workpapers
        4. Review notes
        5. Exception log
        
        Store in /S drive under engagement folder.
        """
    }
    
    @staticmethod
    def answer_question(question: str, category=None):
        """Override to include custom firm responses"""
        question_lower = question.lower()
        
        # Check custom responses first
        for keyword, response in CustomAuditChatbot.CUSTOM_RESPONSES.items():
            if keyword in question_lower:
                return {
                    "response": response,
                    "is_custom": True,
                    "related_standards": [],
                    "next_steps": []
                }
        
        # Fall back to base implementation
        return super().answer_question(question, category)
```

### Add Firm-Specific Procedures

```python
# In main.py startup
from audit_knowledge_chatbot import create_sample_audit_knowledge
from custom_audit_responses import add_firm_procedures

async def lifespan(app: FastAPI):
    try:
        Base.metadata.create_all(bind=engine)
        with SessionLocal() as db:
            create_initial_admin_user(db)
            create_sample_audit_knowledge(db)  # Default procedures
            add_firm_procedures(db)            # Custom firm procedures
        print("IFS-CMS API Backend started successfully.")
    except Exception as e:
        print(f"ERROR during startup: {e}")
    yield
```

---

## Advanced Features

### 1. Real-Time Chat with WebSocket

```python
# WebSocket client example
import asyncio
import websockets
import json

async def websocket_chat():
    uri = "ws://localhost:8000/audit/chat/ws/CHAT-ABC123"
    
    async with websockets.connect(uri) as websocket:
        # Send message
        await websocket.send(json.dumps({
            "message": "How do I test revenue completeness?",
            "current_step": "field_evidence_collection",
            "engagement_id": "A2025-CLIENT1"
        }))
        
        # Receive response
        response = await websocket.recv()
        print(json.loads(response))

# Run
asyncio.run(websocket_chat())
```

### 2. Bulk Import Procedures

```python
# Import procedures from Excel
import pandas as pd
from audit_knowledge_chatbot import AuditKnowledgeBase
from database import SessionLocal
import uuid

def import_procedures_from_excel(file_path: str):
    """Import audit procedures from Excel file"""
    df = pd.read_excel(file_path)
    db = SessionLocal()
    
    for _, row in df.iterrows():
        procedure = AuditKnowledgeBase(
            knowledge_id=f"KNOW-{uuid.uuid4().hex[:12].upper()}",
            audit_phase=row['phase'],
            audit_step=row['step'],
            title=row['title'],
            description=row['description'],
            detailed_guidance=row['guidance'],
            key_points=row['key_points'].split('|'),
            common_mistakes=row['mistakes'].split('|'),
            required_documentation=row['docs'].split('|'),
            estimated_hours=float(row['hours']),
            difficulty_level=row['level']
        )
        db.add(procedure)
    
    db.commit()
    print(f"Imported {len(df)} procedures")

# Usage
import_procedures_from_excel("Reference points - Audit.xlsx")
```

### 3. Analytics & Reporting

```python
# audit_analytics.py

from sqlalchemy import func
from audit_knowledge_chatbot import AuditChatMessage, AuditStepProgress
from database import SessionLocal

class AuditKnowledgeAnalytics:
    """Analytics for chatbot usage"""
    
    @staticmethod
    def get_most_asked_questions(limit=10):
        """Get most frequently asked questions"""
        db = SessionLocal()
        results = db.query(
            AuditChatMessage.user_message,
            func.count(AuditChatMessage.message_id).label('count')
        ).group_by(
            AuditChatMessage.user_message
        ).order_by(
            func.count(AuditChatMessage.message_id).desc()
        ).limit(limit).all()
        
        return results
    
    @staticmethod
    def get_avg_response_helpfulness():
        """Get average helpfulness rating"""
        db = SessionLocal()
        result = db.query(
            func.avg(AuditChatMessage.is_helpful)
        ).filter(
            AuditChatMessage.is_helpful.isnot(None)
        ).scalar()
        
        return result or 0
    
    @staticmethod
    def get_phase_completion_rates():
        """Get phase completion statistics"""
        db = SessionLocal()
        results = db.query(
            AuditStepProgress.audit_phase,
            func.count(AuditStepProgress.user_id).label('total'),
            func.sum(
                func.cast(AuditStepProgress.is_phase_complete, Integer)
            ).label('completed')
        ).group_by(
            AuditStepProgress.audit_phase
        ).all()
        
        return results
    
    @staticmethod
    def get_user_progress(user_id: int, engagement_id: str):
        """Get specific user progress"""
        db = SessionLocal()
        progress = db.query(AuditStepProgress).filter(
            AuditStepProgress.user_id == user_id,
            AuditStepProgress.engagement_id == engagement_id
        ).first()
        
        return {
            'phase': progress.audit_phase,
            'progress': progress.current_progress_percentage,
            'interactions': progress.chat_interactions,
            'time_spent_hours': progress.time_spent_minutes / 60
        }
```

---

## Deployment

### Production Checklist

- [ ] Database configured with PostgreSQL (not SQLite)
- [ ] Knowledge base tables indexed for performance
- [ ] JWT secret key configured securely
- [ ] CORS settings configured for frontend domain
- [ ] Rate limiting enabled for chat endpoints
- [ ] Logging configured for audit trail
- [ ] Backup strategy for knowledge base
- [ ] SSL/TLS certificates configured
- [ ] API documentation generated
- [ ] User training completed

### Docker Deployment

```dockerfile
# Dockerfile
FROM python:3.10-slim

WORKDIR /app

COPY requirements.txt .
RUN pip install -r requirements.txt

COPY . .

CMD ["uvicorn", "main:app", "--host", "0.0.0.0", "--port", "8000"]
```

```yaml
# docker-compose.yml
version: '3'
services:
  api:
    build: .
    ports:
      - "8000:8000"
    environment:
      - DATABASE_URL=postgresql://user:pass@db:5432/ifs_cms
      - SECRET_KEY=your-secret-key
    depends_on:
      - db
  
  db:
    image: postgres:15
    environment:
      POSTGRES_USER: user
      POSTGRES_PASSWORD: pass
      POSTGRES_DB: ifs_cms
    volumes:
      - postgres_data:/var/lib/postgresql/data

volumes:
  postgres_data:
```

---

## Maintenance

### Regular Tasks

#### Weekly
- Monitor chat volume and common questions
- Review exception log
- Check database performance

#### Monthly
- Analyze chatbot helpfulness ratings
- Update knowledge base with new procedures
- Review user feedback

#### Quarterly
- Audit knowledge base accuracy
- Update ISA/GAAS references
- Train new team members

### Troubleshooting

**Issue: Chat session not creating**
```python
# Check database connection
from database import SessionLocal
db = SessionLocal()
print("Database connection OK")

# Check session creation
from audit_knowledge_chatbot import AuditChatSession
session = db.query(AuditChatSession).first()
```

**Issue: Knowledge base empty**
```python
# Re-seed knowledge base
from audit_knowledge_chatbot import create_sample_audit_knowledge
from database import SessionLocal
db = SessionLocal()
create_sample_audit_knowledge(db)
```

---

## Support

For issues or questions:
1. Check this guide
2. Review API documentation
3. Contact system administrator
4. Check error logs in `/var/log/ifs-cms/`

---

**Last Updated:** January 15, 2025
**Status:** ✅ Ready for Implementation
