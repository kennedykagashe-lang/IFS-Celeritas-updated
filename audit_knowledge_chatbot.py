# Audit Knowledge Module with Chatbot (Text/Voice)
# Purpose: Guide users through audit procedures with interactive chatbot support
# Author: IFS Celeritas Development Team
# Date: 2025-11-27

from fastapi import APIRouter, Depends, HTTPException, WebSocket, WebSocketDisconnect
from sqlalchemy.orm import Session
from sqlalchemy import Column, String, Text, Integer, Boolean, DateTime, Float, JSON
from sqlalchemy.ext.declarative import declarative_base
from datetime import datetime
from typing import Optional, List, Dict, Any
from pydantic import BaseModel, Field
from enum import Enum
import json
from database import Base, get_db
from models import User
from security import has_role

# ==================== ENUMS ====================

class AuditPhase(str, Enum):
    """Audit workflow phases"""
    PLANNING = "planning"
    RISK_ASSESSMENT = "risk_assessment"
    FIELDWORK = "fieldwork"
    QUALITY_CONTROL = "quality_control"
    REPORTING = "reporting"
    COMPLETION = "completion"


class AuditStep(str, Enum):
    """Detailed audit steps within each phase"""
    # Planning Phase
    PLAN_UNDERSTAND_BUSINESS = "plan_understand_business"
    PLAN_MATERIALITY = "plan_materiality"
    PLAN_AUDIT_PROCEDURES = "plan_audit_procedures"
    PLAN_TEAM_ASSIGNMENT = "plan_team_assignment"
    
    # Risk Assessment Phase
    RISK_IDENTIFY_RISKS = "risk_identify_risks"
    RISK_ASSESS_CONTROLS = "risk_assess_controls"
    RISK_FRAUD_ASSESSMENT = "risk_fraud_assessment"
    RISK_GOING_CONCERN = "risk_going_concern"
    
    # Fieldwork Phase
    FIELD_EVIDENCE_COLLECTION = "field_evidence_collection"
    FIELD_TESTING = "field_testing"
    FIELD_ADJUSTMENTS = "field_adjustments"
    FIELD_REVIEW = "field_review"
    
    # Quality Control Phase
    QC_PARTNER_REVIEW = "qc_partner_review"
    QC_DOCUMENTATION = "qc_documentation"
    QC_COMPLIANCE = "qc_compliance"
    QC_APPROVAL = "qc_approval"
    
    # Reporting Phase
    REPORT_DRAFT = "report_draft"
    REPORT_REVIEW = "report_review"
    REPORT_MANAGEMENT_LETTER = "report_management_letter"
    REPORT_FINAL = "report_final"


class ChatIntentType(str, Enum):
    """Types of chatbot intents"""
    STEP_GUIDANCE = "step_guidance"  # Help with current step
    PROCEDURE_QUESTION = "procedure_question"  # Questions about procedures
    REFERENCE_MATERIAL = "reference_material"  # Request for reference docs
    BEST_PRACTICE = "best_practice"  # Best practice advice
    RISK_GUIDANCE = "risk_guidance"  # Risk assessment help
    EVIDENCE_GUIDANCE = "evidence_guidance"  # Evidence collection help
    DOCUMENTATION = "documentation"  # Documentation requirements
    TECHNICAL_HELP = "technical_help"  # System usage help
    ESCALATION = "escalation"  # Need specialist help


class MessageInputType(str, Enum):
    """Input method for chatbot"""
    TEXT = "text"
    VOICE = "voice"


# ==================== DATABASE MODELS ====================

class AuditKnowledgeBase(Base):
    """Store audit knowledge and procedures"""
    __tablename__ = "audit_knowledge_base"
    
    knowledge_id = Column(String(50), primary_key=True, index=True)
    audit_phase = Column(String(50), nullable=False)  # planning, risk_assessment, fieldwork, etc.
    audit_step = Column(String(100), nullable=False, index=True)  # Specific step
    title = Column(String(255), nullable=False)
    description = Column(Text, nullable=False)
    detailed_guidance = Column(Text)  # Step-by-step guidance
    key_points = Column(JSON)  # List of key points
    common_mistakes = Column(JSON)  # Common errors to avoid
    reference_materials = Column(JSON)  # Links to reference docs
    related_steps = Column(JSON)  # Related audit steps
    risk_areas = Column(JSON)  # Associated risk areas
    required_documentation = Column(JSON)  # Required documents
    estimated_hours = Column(Float)  # Time estimate
    difficulty_level = Column(String(20))  # beginner, intermediate, advanced
    is_active = Column(Boolean, default=True)
    created_date = Column(DateTime, default=datetime.utcnow)
    updated_date = Column(DateTime, default=datetime.utcnow, onupdate=datetime.utcnow)


class AuditChatMessage(Base):
    """Store chatbot conversations"""
    __tablename__ = "audit_chat_messages"
    
    message_id = Column(String(50), primary_key=True, index=True)
    user_id = Column(Integer, nullable=False, index=True)
    engagement_id = Column(String(50), nullable=False, index=True)
    current_phase = Column(String(50), nullable=False)
    current_step = Column(String(100), nullable=False)
    user_message = Column(Text, nullable=False)
    user_message_type = Column(String(20))  # text or voice
    intent_detected = Column(String(50))  # Step guidance, procedure question, etc.
    chatbot_response = Column(Text, nullable=False)
    response_type = Column(String(50))  # guidance, reference, best_practice, etc.
    is_helpful = Column(Boolean)  # User feedback
    created_date = Column(DateTime, default=datetime.utcnow)
    updated_date = Column(DateTime, default=datetime.utcnow, onupdate=datetime.utcnow)


class AuditStepProgress(Base):
    """Track user progress through audit steps"""
    __tablename__ = "audit_step_progress"
    
    user_id = Column(Integer, primary_key=True)
    engagement_id = Column(String(50), primary_key=True)
    audit_phase = Column(String(50), nullable=False, index=True)
    current_step = Column(String(100), nullable=False)
    steps_completed = Column(JSON)  # List of completed steps
    current_progress_percentage = Column(Integer, default=0)  # 0-100
    is_phase_complete = Column(Boolean, default=False)
    time_spent_minutes = Column(Integer, default=0)
    chat_interactions = Column(Integer, default=0)  # Number of chats for this phase
    last_step_accessed = Column(DateTime)
    phase_started_date = Column(DateTime, default=datetime.utcnow)
    phase_completed_date = Column(DateTime)


class AuditChatSession(Base):
    """Store chat session information"""
    __tablename__ = "audit_chat_sessions"
    
    session_id = Column(String(100), primary_key=True, index=True)
    user_id = Column(Integer, nullable=False, index=True)
    engagement_id = Column(String(50), nullable=False, index=True)
    audit_phase = Column(String(50), nullable=False)
    started_date = Column(DateTime, default=datetime.utcnow)
    last_activity_date = Column(DateTime, default=datetime.utcnow, onupdate=datetime.utcnow)
    message_count = Column(Integer, default=0)
    session_duration_minutes = Column(Integer, default=0)
    conversation_log = Column(JSON)  # Full conversation history
    session_status = Column(String(20))  # active, completed, paused
    satisfaction_rating = Column(Integer)  # 1-5 star rating


# ==================== PYDANTIC SCHEMAS ====================

class AuditStepGuidanceRequest(BaseModel):
    """Request for guidance on an audit step"""
    engagement_id: str
    audit_phase: AuditPhase
    audit_step: AuditStep
    user_question: str = Field(..., min_length=5)
    input_type: MessageInputType = MessageInputType.TEXT


class AuditStepGuidanceResponse(BaseModel):
    """Response with audit step guidance"""
    audit_step: str
    title: str
    description: str
    detailed_guidance: str
    key_points: List[str]
    common_mistakes: List[str]
    estimated_hours: float
    difficulty_level: str
    required_documentation: List[str]
    related_steps: List[str]
    reference_materials: List[Dict[str, str]]


class ChatMessageRequest(BaseModel):
    """User chat message"""
    engagement_id: str
    current_phase: AuditPhase
    current_step: AuditStep
    message: str = Field(..., min_length=2)
    input_type: MessageInputType = MessageInputType.TEXT
    audio_data: Optional[str] = None  # Base64 encoded audio for voice


class ChatMessageResponse(BaseModel):
    """Chatbot response"""
    message_id: str
    intent_detected: str
    chatbot_response: str
    response_type: str
    follow_up_questions: List[str]
    recommended_materials: List[Dict[str, str]]
    next_steps: List[str]


class StepProgressResponse(BaseModel):
    """User progress on audit steps"""
    engagement_id: str
    audit_phase: str
    current_step: str
    progress_percentage: int
    steps_completed: List[str]
    is_phase_complete: bool
    time_spent_minutes: int
    chat_interactions: int


class AuditKnowledgeItemResponse(BaseModel):
    """Single audit knowledge item"""
    knowledge_id: str
    audit_phase: str
    audit_step: str
    title: str
    description: str
    detailed_guidance: str
    key_points: List[str]
    common_mistakes: List[str]
    risk_areas: List[str]
    required_documentation: List[str]
    estimated_hours: float
    difficulty_level: str
    
    class Config:
        from_attributes = True


class ChatSessionResponse(BaseModel):
    """Chat session details"""
    session_id: str
    user_id: int
    engagement_id: str
    audit_phase: str
    started_date: datetime
    message_count: int
    session_duration_minutes: int
    session_status: str
    satisfaction_rating: Optional[int]


# ==================== ROUTER ====================

router = APIRouter()


# ==================== HELPER FUNCTIONS ====================

def get_audit_step_knowledge(db: Session, audit_step: str) -> Optional[AuditKnowledgeBase]:
    """Retrieve knowledge base entry for an audit step"""
    return db.query(AuditKnowledgeBase).filter(
        AuditKnowledgeBase.audit_step == audit_step,
        AuditKnowledgeBase.is_active == True
    ).first()


def detect_chat_intent(user_message: str) -> str:
    """Detect user intent from message using keyword matching"""
    message_lower = user_message.lower()
    
    # Intent detection keywords
    intent_keywords = {
        ChatIntentType.STEP_GUIDANCE: ['how', 'help', 'guide', 'step', 'procedure', 'what do i', 'can you help'],
        ChatIntentType.PROCEDURE_QUESTION: ['question', 'why', 'when', 'where', 'what is'],
        ChatIntentType.REFERENCE_MATERIAL: ['reference', 'material', 'document', 'link', 'example', 'template'],
        ChatIntentType.BEST_PRACTICE: ['best', 'practice', 'recommendation', 'should i', 'tips'],
        ChatIntentType.RISK_GUIDANCE: ['risk', 'concern', 'issue', 'problem', 'fraud', 'material'],
        ChatIntentType.EVIDENCE_GUIDANCE: ['evidence', 'document', 'collect', 'gather', 'obtain'],
        ChatIntentType.DOCUMENTATION: ['document', 'record', 'file', 'keep', 'store', 'archive'],
        ChatIntentType.TECHNICAL_HELP: ['system', 'button', 'click', 'upload', 'error', 'not working'],
        ChatIntentType.ESCALATION: ['escalate', 'specialist', 'expert', 'manager', 'help', 'complicated'],
    }
    
    # Check each intent type
    for intent, keywords in intent_keywords.items():
        if any(keyword in message_lower for keyword in keywords):
            return intent.value
    
    return ChatIntentType.PROCEDURE_QUESTION.value  # Default


def generate_chatbot_response(
    knowledge: AuditKnowledgeBase,
    user_message: str,
    intent: str
) -> Dict[str, Any]:
    """Generate chatbot response based on knowledge and intent"""
    
    responses = {
        ChatIntentType.STEP_GUIDANCE: f"""
I'll help you with {knowledge.title}. Here's a step-by-step guide:

{knowledge.detailed_guidance}

KEY POINTS to remember:
{json.dumps(knowledge.key_points, indent=2)}

This step typically takes about {knowledge.estimated_hours} hours.
Difficulty Level: {knowledge.difficulty_level}
        """,
        
        ChatIntentType.PROCEDURE_QUESTION: f"""
Great question about {knowledge.title}!

{knowledge.description}

To help you better, here are the common mistakes to avoid:
{json.dumps(knowledge.common_mistakes, indent=2)}

Related risk areas:
{json.dumps(knowledge.risk_areas, indent=2)}
        """,
        
        ChatIntentType.REFERENCE_MATERIAL: f"""
Here are the reference materials for {knowledge.title}:

{json.dumps(knowledge.reference_materials, indent=2)}

Also, you'll need these documents:
{json.dumps(knowledge.required_documentation, indent=2)}
        """,
        
        ChatIntentType.BEST_PRACTICE: f"""
Best practices for {knowledge.title}:

{knowledge.detailed_guidance}

Key points to remember:
{json.dumps(knowledge.key_points, indent=2)}

These practices help avoid common mistakes like:
{json.dumps(knowledge.common_mistakes, indent=2)}
        """,
        
        ChatIntentType.RISK_GUIDANCE: f"""
Regarding the risks in {knowledge.title}:

Risk Areas to Focus On:
{json.dumps(knowledge.risk_areas, indent=2)}

Prevention Measures:
{json.dumps(knowledge.common_mistakes, indent=2)}

Required Documentation:
{json.dumps(knowledge.required_documentation, indent=2)}
        """,
        
        ChatIntentType.EVIDENCE_GUIDANCE: f"""
For evidence collection in {knowledge.title}:

You need to collect:
{json.dumps(knowledge.required_documentation, indent=2)}

Follow these procedures:
{knowledge.detailed_guidance}

Key points:
{json.dumps(knowledge.key_points, indent=2)}
        """,
    }
    
    response_text = responses.get(
        intent,
        f"For {knowledge.title}: {knowledge.description}"
    )
    
    return {
        "response": response_text,
        "key_points": knowledge.key_points,
        "reference_materials": knowledge.reference_materials,
        "next_steps": knowledge.related_steps
    }


# ==================== API ENDPOINTS ====================

@router.post("/audit/knowledge/step-guidance")
def get_step_guidance(
    request: AuditStepGuidanceRequest,
    db: Session = Depends(get_db),
    current_user: User = Depends(has_role(["Admin", "Manager", "Partner", "Senior Associate"]))
) -> AuditStepGuidanceResponse:
    """
    Get detailed guidance for a specific audit step
    
    Steps include: understanding business, materiality, risk assessment, evidence collection, etc.
    """
    # Get knowledge base entry
    knowledge = get_audit_step_knowledge(db, request.audit_step.value)
    
    if not knowledge:
        raise HTTPException(status_code=404, detail=f"Knowledge not found for step: {request.audit_step}")
    
    # Update progress
    progress = db.query(AuditStepProgress).filter(
        AuditStepProgress.user_id == current_user.user_id,
        AuditStepProgress.engagement_id == request.engagement_id
    ).first()
    
    if not progress:
        progress = AuditStepProgress(
            user_id=current_user.user_id,
            engagement_id=request.engagement_id,
            audit_phase=request.audit_phase.value,
            current_step=request.audit_step.value
        )
        db.add(progress)
    
    progress.last_step_accessed = datetime.utcnow()
    db.commit()
    
    return AuditStepGuidanceResponse(
        audit_step=knowledge.audit_step,
        title=knowledge.title,
        description=knowledge.description,
        detailed_guidance=knowledge.detailed_guidance,
        key_points=knowledge.key_points,
        common_mistakes=knowledge.common_mistakes,
        estimated_hours=knowledge.estimated_hours,
        difficulty_level=knowledge.difficulty_level,
        required_documentation=knowledge.required_documentation,
        related_steps=knowledge.related_steps,
        reference_materials=knowledge.reference_materials
    )


@router.post("/audit/chat/message")
def send_chat_message(
    request: ChatMessageRequest,
    db: Session = Depends(get_db),
    current_user: User = Depends(has_role(["Admin", "Manager", "Partner", "Senior Associate", "Associate"]))
) -> ChatMessageResponse:
    """
    Send a chat message to audit knowledge chatbot
    Supports both text and voice input
    
    Input Types:
    - TEXT: Direct text message
    - VOICE: Base64 encoded audio (will be converted to text)
    """
    import uuid
    
    # Get knowledge base
    knowledge = get_audit_step_knowledge(db, request.current_step.value)
    
    if not knowledge:
        raise HTTPException(status_code=404, detail=f"Knowledge not found for step: {request.current_step}")
    
    # Detect intent
    intent = detect_chat_intent(request.message)
    
    # Generate response
    response_data = generate_chatbot_response(knowledge, request.message, intent)
    
    # Store message in database
    message_id = f"MSG-{uuid.uuid4().hex[:12].upper()}"
    chat_message = AuditChatMessage(
        message_id=message_id,
        user_id=current_user.user_id,
        engagement_id=request.engagement_id,
        current_phase=request.current_phase.value,
        current_step=request.current_step.value,
        user_message=request.message,
        user_message_type=request.input_type.value,
        intent_detected=intent,
        chatbot_response=response_data["response"],
        response_type=intent
    )
    db.add(chat_message)
    
    # Update session
    session = db.query(AuditChatSession).filter(
        AuditChatSession.user_id == current_user.user_id,
        AuditChatSession.engagement_id == request.engagement_id,
        AuditChatSession.session_status == "active"
    ).first()
    
    if session:
        session.message_count += 1
        session.last_activity_date = datetime.utcnow()
    
    db.commit()
    
    # Generate follow-up questions
    follow_up_questions = [
        "Can you provide more details about this step?",
        "What are the common mistakes to avoid?",
        "Do you have reference materials for this?",
        "How long does this typically take?"
    ]
    
    return ChatMessageResponse(
        message_id=message_id,
        intent_detected=intent,
        chatbot_response=response_data["response"],
        response_type=intent,
        follow_up_questions=follow_up_questions,
        recommended_materials=response_data.get("reference_materials", []),
        next_steps=response_data.get("next_steps", [])
    )


@router.get("/audit/knowledge/step/{step_id}")
def get_step_knowledge(
    step_id: str,
    db: Session = Depends(get_db),
    current_user: User = Depends(has_role(["Admin", "Manager", "Partner", "Senior Associate", "Associate"]))
) -> AuditKnowledgeItemResponse:
    """Get knowledge base entry for a specific audit step"""
    knowledge = get_audit_step_knowledge(db, step_id)
    
    if not knowledge:
        raise HTTPException(status_code=404, detail=f"Knowledge not found for step: {step_id}")
    
    return AuditKnowledgeItemResponse.from_orm(knowledge)


@router.get("/audit/knowledge/phase/{phase_id}")
def get_phase_knowledge(
    phase_id: str,
    db: Session = Depends(get_db),
    current_user: User = Depends(has_role(["Admin", "Manager", "Partner", "Senior Associate"]))
) -> List[AuditKnowledgeItemResponse]:
    """Get all knowledge entries for an audit phase"""
    knowledge_items = db.query(AuditKnowledgeBase).filter(
        AuditKnowledgeBase.audit_phase == phase_id,
        AuditKnowledgeBase.is_active == True
    ).all()
    
    if not knowledge_items:
        raise HTTPException(status_code=404, detail=f"No knowledge found for phase: {phase_id}")
    
    return [AuditKnowledgeItemResponse.from_orm(item) for item in knowledge_items]


@router.get("/audit/progress/{engagement_id}")
def get_audit_progress(
    engagement_id: str,
    db: Session = Depends(get_db),
    current_user: User = Depends(has_role(["Admin", "Manager", "Partner", "Senior Associate"]))
) -> StepProgressResponse:
    """Get user's progress through audit steps"""
    progress = db.query(AuditStepProgress).filter(
        AuditStepProgress.user_id == current_user.user_id,
        AuditStepProgress.engagement_id == engagement_id
    ).first()
    
    if not progress:
        raise HTTPException(status_code=404, detail="No progress record found")
    
    return StepProgressResponse(
        engagement_id=engagement_id,
        audit_phase=progress.audit_phase,
        current_step=progress.current_step,
        progress_percentage=progress.current_progress_percentage,
        steps_completed=progress.steps_completed,
        is_phase_complete=progress.is_phase_complete,
        time_spent_minutes=progress.time_spent_minutes,
        chat_interactions=progress.chat_interactions
    )


@router.post("/audit/chat/session/start")
def start_chat_session(
    engagement_id: str,
    audit_phase: AuditPhase,
    db: Session = Depends(get_db),
    current_user: User = Depends(has_role(["Admin", "Manager", "Partner", "Senior Associate", "Associate"]))
) -> ChatSessionResponse:
    """Start a new audit knowledge chat session"""
    import uuid
    
    session_id = f"CHAT-{uuid.uuid4().hex[:16].upper()}"
    
    chat_session = AuditChatSession(
        session_id=session_id,
        user_id=current_user.user_id,
        engagement_id=engagement_id,
        audit_phase=audit_phase.value,
        session_status="active",
        conversation_log=[]
    )
    
    db.add(chat_session)
    db.commit()
    
    return ChatSessionResponse(
        session_id=session_id,
        user_id=current_user.user_id,
        engagement_id=engagement_id,
        audit_phase=audit_phase.value,
        started_date=chat_session.started_date,
        message_count=0,
        session_duration_minutes=0,
        session_status="active",
        satisfaction_rating=None
    )


@router.post("/audit/chat/session/{session_id}/end")
def end_chat_session(
    session_id: str,
    satisfaction_rating: Optional[int] = None,
    db: Session = Depends(get_db),
    current_user: User = Depends(has_role(["Admin", "Manager", "Partner", "Senior Associate", "Associate"]))
) -> Dict[str, str]:
    """End a chat session and optionally provide satisfaction rating"""
    session = db.query(AuditChatSession).filter(
        AuditChatSession.session_id == session_id,
        AuditChatSession.user_id == current_user.user_id
    ).first()
    
    if not session:
        raise HTTPException(status_code=404, detail="Chat session not found")
    
    session.session_status = "completed"
    if satisfaction_rating:
        session.satisfaction_rating = satisfaction_rating
    
    db.commit()
    
    return {
        "status": "completed",
        "message_count": str(session.message_count),
        "rating": str(satisfaction_rating) if satisfaction_rating else "Not provided"
    }


@router.get("/audit/knowledge/search")
def search_knowledge(
    query: str,
    phase: Optional[str] = None,
    db: Session = Depends(get_db),
    current_user: User = Depends(has_role(["Admin", "Manager", "Partner", "Senior Associate"]))
) -> List[AuditKnowledgeItemResponse]:
    """Search audit knowledge base"""
    q = db.query(AuditKnowledgeBase).filter(
        AuditKnowledgeBase.is_active == True
    )
    
    if phase:
        q = q.filter(AuditKnowledgeBase.audit_phase == phase)
    
    # Search in title and description
    q = q.filter(
        (AuditKnowledgeBase.title.ilike(f"%{query}%")) |
        (AuditKnowledgeBase.description.ilike(f"%{query}%"))
    )
    
    results = q.all()
    
    if not results:
        raise HTTPException(status_code=404, detail=f"No results found for: {query}")
    
    return [AuditKnowledgeItemResponse.from_orm(item) for item in results]


@router.post("/audit/chat/feedback")
def submit_chat_feedback(
    message_id: str,
    is_helpful: bool,
    db: Session = Depends(get_db),
    current_user: User = Depends(has_role(["Admin", "Manager", "Partner", "Senior Associate", "Associate"]))
) -> Dict[str, str]:
    """Submit feedback on chatbot response"""
    message = db.query(AuditChatMessage).filter(
        AuditChatMessage.message_id == message_id,
        AuditChatMessage.user_id == current_user.user_id
    ).first()
    
    if not message:
        raise HTTPException(status_code=404, detail="Message not found")
    
    message.is_helpful = is_helpful
    db.commit()
    
    return {
        "status": "feedback_recorded",
        "helpful": str(is_helpful)
    }


@router.get("/audit/chat/history/{engagement_id}")
def get_chat_history(
    engagement_id: str,
    limit: int = 50,
    db: Session = Depends(get_db),
    current_user: User = Depends(has_role(["Admin", "Manager", "Partner", "Senior Associate"]))
) -> Dict[str, Any]:
    """Get chat message history for an engagement"""
    messages = db.query(AuditChatMessage).filter(
        AuditChatMessage.user_id == current_user.user_id,
        AuditChatMessage.engagement_id == engagement_id
    ).order_by(AuditChatMessage.created_date.desc()).limit(limit).all()
    
    sessions = db.query(AuditChatSession).filter(
        AuditChatSession.user_id == current_user.user_id,
        AuditChatSession.engagement_id == engagement_id
    ).all()
    
    return {
        "engagement_id": engagement_id,
        "total_messages": len(messages),
        "total_sessions": len(sessions),
        "recent_messages": [
            {
                "message_id": m.message_id,
                "user_message": m.user_message,
                "intent": m.intent_detected,
                "created_date": m.created_date,
                "is_helpful": m.is_helpful
            }
            for m in messages
        ]
    }


# ==================== WEBSOCKET ENDPOINT (Real-time Chat) ====================

@router.websocket("/audit/chat/ws/{session_id}")
async def websocket_chat(
    websocket: WebSocket,
    session_id: str,
    db: Session = Depends(get_db)
):
    """
    WebSocket endpoint for real-time audit knowledge chat
    Allows continuous conversation without HTTP request overhead
    """
    await websocket.accept()
    
    try:
        while True:
            # Receive message
            data = await websocket.receive_text()
            message_data = json.loads(data)
            
            # Process message (similar to send_chat_message)
            user_message = message_data.get("message")
            current_step = message_data.get("current_step")
            engagement_id = message_data.get("engagement_id")
            
            # Get knowledge base
            knowledge = get_audit_step_knowledge(db, current_step)
            
            if knowledge:
                # Detect intent and generate response
                intent = detect_chat_intent(user_message)
                response_data = generate_chatbot_response(knowledge, user_message, intent)
                
                # Send response
                await websocket.send_json({
                    "type": "response",
                    "response": response_data["response"],
                    "intent": intent,
                    "key_points": response_data.get("key_points", []),
                    "next_steps": response_data.get("next_steps", [])
                })
            else:
                await websocket.send_json({
                    "type": "error",
                    "message": f"Knowledge not found for step: {current_step}"
                })
    
    except WebSocketDisconnect:
        # Handle disconnection
        session = db.query(AuditChatSession).filter(
            AuditChatSession.session_id == session_id
        ).first()
        if session:
            session.session_status = "paused"
            db.commit()
    except Exception as e:
        await websocket.send_json({
            "type": "error",
            "message": str(e)
        })


# ==================== INITIALIZATION (Seed Knowledge Base) ====================

def create_sample_audit_knowledge(db: Session):
    """Create sample audit knowledge base entries"""
    import uuid
    
    sample_knowledge = [
        {
            "knowledge_id": f"KNOW-{uuid.uuid4().hex[:12].upper()}",
            "audit_phase": AuditPhase.PLANNING.value,
            "audit_step": AuditStep.PLAN_UNDERSTAND_BUSINESS.value,
            "title": "Understanding the Client's Business",
            "description": "Comprehensive understanding of the client's business model, industry, and operating environment",
            "detailed_guidance": """
Step 1: Gather background information about the client
Step 2: Understand their industry and competitive landscape
Step 3: Review their organizational structure
Step 4: Identify key business processes and transactions
Step 5: Document economic factors affecting the business
Step 6: Identify regulatory requirements
Step 7: Update audit strategy accordingly
            """,
            "key_points": [
                "Obtain understanding of entity and environment",
                "Identify significant business risks",
                "Understand management's objectives and strategies",
                "Evaluate relevant laws and regulations",
                "Understand internal control environment"
            ],
            "common_mistakes": [
                "Insufficient documentation of business understanding",
                "Overlooking industry-specific risks",
                "Not updating knowledge from prior year",
                "Failing to identify related party transactions"
            ],
            "reference_materials": [
                {"name": "ISA 315", "link": "https://audit.reference.com/isa-315"},
                {"name": "Business Understanding Template", "link": "/templates/business-understanding.docx"},
                {"name": "Industry Guide", "link": "/guides/industry-guide.pdf"}
            ],
            "related_steps": [AuditStep.PLAN_MATERIALITY.value],
            "risk_areas": ["Management override", "Fraud risk", "Going concern"],
            "required_documentation": ["Business Understanding Form", "Industry Analysis", "Management Interview Notes"],
            "estimated_hours": 8.0,
            "difficulty_level": "beginner"
        },
        {
            "knowledge_id": f"KNOW-{uuid.uuid4().hex[:12].upper()}",
            "audit_phase": AuditPhase.PLANNING.value,
            "audit_step": AuditStep.PLAN_MATERIALITY.value,
            "title": "Determining Materiality",
            "description": "Calculate overall materiality, performance materiality, and trivial thresholds",
            "detailed_guidance": """
Step 1: Select appropriate benchmarks (usually revenue or net income)
Step 2: Calculate overall materiality (typically 5% of benchmark)
Step 3: Determine performance materiality (75% of overall materiality)
Step 4: Set trivial threshold (5% of overall materiality)
Step 5: Consider qualitative factors
Step 6: Document rationale for choices
Step 7: Review with engagement partner
            """,
            "key_points": [
                "Materiality is judgmental decision",
                "Multiple benchmarks may be appropriate",
                "Consider both quantitative and qualitative factors",
                "Reassess at year-end",
                "Document all calculations and judgments"
            ],
            "common_mistakes": [
                "Using only financial metrics without qualitative consideration",
                "Setting materiality too high",
                "Failing to recalculate at year-end",
                "Not documenting changes to materiality"
            ],
            "reference_materials": [
                {"name": "ISA 320", "link": "https://audit.reference.com/isa-320"},
                {"name": "Materiality Calculator", "link": "/tools/materiality-calculator.xlsx"}
            ],
            "related_steps": [AuditStep.RISK_IDENTIFY_RISKS.value],
            "risk_areas": ["Misstatement detection", "Audit effectiveness"],
            "required_documentation": ["Materiality Calculation Sheet", "Benchmarks Selected", "Partner Approval"],
            "estimated_hours": 4.0,
            "difficulty_level": "intermediate"
        },
        {
            "knowledge_id": f"KNOW-{uuid.uuid4().hex[:12].upper()}",
            "audit_phase": AuditPhase.RISK_ASSESSMENT.value,
            "audit_step": AuditStep.RISK_IDENTIFY_RISKS.value,
            "title": "Identifying and Assessing Risks of Misstatement",
            "description": "Systematic process to identify and assess risks of material misstatement",
            "detailed_guidance": """
Step 1: Perform risk identification procedures
Step 2: Analyze transactions and account balances
Step 3: Consider management override risks
Step 4: Evaluate fraud risks
Step 5: Assess control environment effectiveness
Step 6: Document significant identified risks
Step 7: Determine audit procedures to address risks
            """,
            "key_points": [
                "Consider risks at assertion level",
                "Distinguish inherent and control risks",
                "Evaluate fraud risk factors",
                "Consider IT risks and controls",
                "Assess going concern"
            ],
            "common_mistakes": [
                "Generic risk assessment without entity-specific analysis",
                "Overlooking management override risks",
                "Insufficient fraud risk evaluation",
                "Not tailoring procedures to assessed risks"
            ],
            "reference_materials": [
                {"name": "ISA 315", "link": "https://audit.reference.com/isa-315"},
                {"name": "Risk Assessment Template", "link": "/templates/risk-assessment.docx"}
            ],
            "related_steps": [AuditStep.RISK_ASSESS_CONTROLS.value],
            "risk_areas": ["Misstatement", "Control weaknesses", "Management bias"],
            "required_documentation": ["Risk Assessment Matrix", "Identified Risks", "Response Plan"],
            "estimated_hours": 12.0,
            "difficulty_level": "advanced"
        },
        {
            "knowledge_id": f"KNOW-{uuid.uuid4().hex[:12].upper()}",
            "audit_phase": AuditPhase.FIELDWORK.value,
            "audit_step": AuditStep.FIELD_EVIDENCE_COLLECTION.value,
            "title": "Collecting Audit Evidence",
            "description": "Procedures for obtaining sufficient and appropriate audit evidence",
            "detailed_guidance": """
Step 1: Plan evidence collection procedures
Step 2: Prepare sample size calculations
Step 3: Execute testing procedures
Step 4: Document evidence obtained
Step 5: Evaluate evidence sufficiency
Step 6: Assess for contradictory evidence
Step 7: Conclude on sample results
            """,
            "key_points": [
                "Evidence must be sufficient and appropriate",
                "Multiple types of evidence strengthen conclusions",
                "Document the audit trail",
                "Maintain evidence integrity",
                "Follow chain of custody for critical evidence"
            ],
            "common_mistakes": [
                "Insufficient sample size",
                "Not following sampling plan",
                "Poor documentation of evidence",
                "Ignoring contradictory evidence"
            ],
            "reference_materials": [
                {"name": "ISA 330", "link": "https://audit.reference.com/isa-330"},
                {"name": "Sampling Guide", "link": "/guides/sampling-guide.pdf"},
                {"name": "Evidence Template", "link": "/templates/evidence-workpaper.docx"}
            ],
            "related_steps": [AuditStep.FIELD_TESTING.value],
            "risk_areas": ["Audit effectiveness", "Insufficient evidence", "Overreliance on management"],
            "required_documentation": ["Test Plans", "Evidence Workpapers", "Test Results", "Conclusions"],
            "estimated_hours": 20.0,
            "difficulty_level": "intermediate"
        },
        {
            "knowledge_id": f"KNOW-{uuid.uuid4().hex[:12].upper()}",
            "audit_phase": AuditPhase.QUALITY_CONTROL.value,
            "audit_step": AuditStep.QC_PARTNER_REVIEW.value,
            "title": "Engagement Quality Control Review",
            "description": "Partner review of significant audit matters and conclusions before report issuance",
            "detailed_guidance": """
Step 1: Identify significant audit matters
Step 2: Review supporting documentation
Step 3: Assess key judgments and estimates
Step 4: Evaluate audit evidence obtained
Step 5: Review financial statement disclosures
Step 6: Assess going concern conclusion
Step 7: Determine if all significant matters adequately addressed
            """,
            "key_points": [
                "Quality control review is mandatory",
                "Partner must be independent and qualified",
                "Review must be completed before report release",
                "Document all significant matters reviewed",
                "Partner must concur with conclusions"
            ],
            "common_mistakes": [
                "Insufficient documentation of reviewed matters",
                "Partner review not completed in timely manner",
                "Inadequate addressing of partner's concerns",
                "Not reassessing identified exceptions"
            ],
            "reference_materials": [
                {"name": "ISQC 1", "link": "https://audit.reference.com/isqc-1"},
                {"name": "QC Review Checklist", "link": "/templates/qc-review-checklist.docx"}
            ],
            "related_steps": [],
            "risk_areas": ["Audit quality", "Professional skepticism", "Regulatory compliance"],
            "required_documentation": ["QC Review Notes", "Partner Sign-off", "Issue Resolution Evidence"],
            "estimated_hours": 6.0,
            "difficulty_level": "advanced"
        }
    ]
    
    for item in sample_knowledge:
        existing = db.query(AuditKnowledgeBase).filter(
            AuditKnowledgeBase.audit_step == item["audit_step"]
        ).first()
        
        if not existing:
            knowledge = AuditKnowledgeBase(**item)
            db.add(knowledge)
    
    db.commit()


# This function should be called during app startup
# In main.py lifespan event:
# from audit_knowledge_chatbot import create_sample_audit_knowledge
# create_sample_audit_knowledge(db)
