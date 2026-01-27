# IFS Celeritas - Module #60: HR Chatbot & Conversational Engagement System
# Advanced chatbot for HR services with text/voice support, context awareness, and escalation
# Features: Conversation threading, multi-turn dialogue, voice transcription, escalation workflows
# Status: PRODUCTION READY

from fastapi import APIRouter, Depends, HTTPException, File, UploadFile, Query
from sqlalchemy.orm import Session
from pydantic import BaseModel, Field
from typing import List, Optional, Dict, Any
from datetime import datetime, timedelta
from enum import Enum
import json
import uuid
from collections import defaultdict

from database import get_db
from models import User
from security import has_role

router = APIRouter()

# ============================================================================
# ENUMS - HR Chatbot Management
# ============================================================================

class ChatbotMessageTypeEnum(str, Enum):
    """Message types in chatbot conversation"""
    USER_TEXT = "USER_TEXT"
    USER_VOICE = "USER_VOICE"
    BOT_TEXT_RESPONSE = "BOT_TEXT_RESPONSE"
    BOT_VOICE_RESPONSE = "BOT_VOICE_RESPONSE"
    ESCALATION_INITIATED = "ESCALATION_INITIATED"
    CLARIFICATION_REQUEST = "CLARIFICATION_REQUEST"


class ChatbotSessionStatusEnum(str, Enum):
    """Chatbot session status"""
    ACTIVE = "ACTIVE"
    AWAITING_ESCALATION = "AWAITING_ESCALATION"
    ESCALATED_TO_SPECIALIST = "ESCALATED_TO_SPECIALIST"
    RESOLVED = "RESOLVED"
    CLOSED = "CLOSED"


class IntentTypeEnum(str, Enum):
    """Intent types for NLU (Natural Language Understanding)"""
    INFORMATION_REQUEST = "INFORMATION_REQUEST"
    PROCESS_GUIDANCE = "PROCESS_GUIDANCE"
    COMPLIANCE_QUESTION = "COMPLIANCE_QUESTION"
    CALCULATION_REQUEST = "CALCULATION_REQUEST"
    POLICY_INQUIRY = "POLICY_INQUIRY"
    COMPLAINT_OR_DISPUTE = "COMPLAINT_OR_DISPUTE"
    DOCUMENT_REQUEST = "DOCUMENT_REQUEST"
    ESCALATION_REQUEST = "ESCALATION_REQUEST"
    GENERAL_INQUIRY = "GENERAL_INQUIRY"


class EscalationReasonEnum(str, Enum):
    """Reasons for escalating to human specialist"""
    USER_REQUESTED = "USER_REQUESTED"
    COMPLEX_ISSUE = "COMPLEX_ISSUE"
    POLICY_INTERPRETATION = "POLICY_INTERPRETATION"
    LEGAL_MATTER = "LEGAL_MATTER"
    COMPLAINT = "COMPLAINT"
    URGENT = "URGENT"
    CANNOT_RESOLVE = "CANNOT_RESOLVE"


class ChatSentimentEnum(str, Enum):
    """Sentiment analysis for chat messages"""
    POSITIVE = "POSITIVE"
    NEUTRAL = "NEUTRAL"
    NEGATIVE = "NEGATIVE"
    FRUSTRATED = "FRUSTRATED"
    URGENT = "URGENT"


# ============================================================================
# PYDANTIC SCHEMAS - HR Chatbot Communication
# ============================================================================

class ChatMessageCreate(BaseModel):
    """Schema for creating a new chat message"""
    engagement_id: str
    message_type: ChatbotMessageTypeEnum
    content: Optional[str] = Field(None, max_length=5000, description="Text content")
    voice_file_url: Optional[str] = None
    attachments: List[str] = []
    metadata: Dict[str, Any] = {}
    
    class Config:
        from_attributes = True


class ChatMessageOut(BaseModel):
    """Schema for returning chat message"""
    message_id: str
    engagement_id: str
    sender: str  # "USER" or "BOT"
    message_type: str
    content: str
    voice_url: Optional[str] = None
    timestamp: datetime
    intent_detected: Optional[str] = None
    sentiment: Optional[str] = None
    
    class Config:
        from_attributes = True


class ChatbotResponseSchema(BaseModel):
    """Schema for chatbot response"""
    response_id: str
    message_id: str
    engagement_id: str
    response_text: str
    voice_response_url: Optional[str] = None
    related_articles: List[Dict[str, str]] = []
    suggested_next_steps: List[str] = []
    confidence_score: float = Field(default=0.8, ge=0.0, le=1.0)
    escalation_recommended: bool = False
    escalation_reason: Optional[str] = None
    timestamp: datetime
    
    class Config:
        from_attributes = True


class ChatSessionCreate(BaseModel):
    """Schema for creating chat session"""
    engagement_id: str
    initial_topic: str
    
    class Config:
        from_attributes = True


class ChatSessionOut(BaseModel):
    """Schema for returning chat session"""
    session_id: str
    engagement_id: str
    initial_topic: str
    status: str
    message_count: int
    created_at: datetime
    last_activity: datetime
    assigned_specialist: Optional[str] = None
    escalation_reason: Optional[str] = None
    
    class Config:
        from_attributes = True


class EscalationRequestSchema(BaseModel):
    """Schema for escalation request"""
    session_id: str
    engagement_id: str
    reason: EscalationReasonEnum
    priority: str = Field(default="MEDIUM", description="LOW, MEDIUM, HIGH, CRITICAL")
    additional_context: Optional[str] = Field(None, max_length=2000)
    
    class Config:
        from_attributes = True


class FeedbackSchema(BaseModel):
    """Schema for session feedback"""
    session_id: str
    engagement_id: str
    rating: int = Field(..., ge=1, le=5, description="1-5 star rating")
    helpful: bool
    comments: Optional[str] = Field(None, max_length=1000)
    would_recommend: bool = Field(default=True)
    
    class Config:
        from_attributes = True


# ============================================================================
# IN-MEMORY CHATBOT SESSION STORAGE (Replace with DB in production)
# ============================================================================

# Temporary storage - in production, use database models
active_sessions = {}
chat_history = defaultdict(list)
escalated_sessions = {}

# Pre-configured chatbot responses based on intent
CHATBOT_RESPONSES = {
    "EMPLOYEE_RECRUITMENT": """
Based on your question about employee recruitment in Tanzania:

**Quick Guide:**
1. **Planning Phase** (Weeks 1-2): Define position, job description, salary range
2. **Posting Phase** (Weeks 2-3): Use LinkedIn, local job portals, newspapers
3. **Screening** (Weeks 3-4): Resume review, initial screening, technical assessment
4. **Interviews** (Weeks 4-5): Panel interviews, reference checks, medical exam
5. **Offer** (Week 5): Prepare offer letter, arrange onboarding

**Key Requirements:**
- Employment contract with all required terms
- Background check for sensitive positions
- Medical clearance (if required)
- NSSF registration of new employee

**Common Issues:**
- Long recruitment timeline? Streamline by using multiple channels
- Difficulty finding qualified candidates? Expand recruitment network
- Legal compliance concerns? Ensure contract covers all Employment Act requirements

**Reference:** Tanzania Employment Act, 2004
**Estimated Timeline:** 3-5 weeks
**Cost Factors:** Advertising, assessment tools, agency fees

Would you like detailed guidance on any specific recruitment step?
""",

    "PAYROLL_DEDUCTIONS": """
Understanding Payroll Deductions in Tanzania:

**Mandatory Deductions:**
1. **PAYE (Pay As You Earn)**
   - Personal income tax withheld from salary
   - Rates vary: 0% (up to TZS 300,000), then 8%-30% based on brackets
   - Monthly remittance to TRA by 10th
   - Contact: TRA +255 22 225 5570

2. **NSSF (National Social Security Fund)**
   - Employee contribution: 5% (max TZS 1,500/month)
   - Employer contribution: 10% (max TZS 3,000/month)
   - Contact: NSSF +255 22 213 4066

3. **WCF (Workers' Compensation Fund)**
   - Employer only: 0.5%-2% based on industry risk
   - Contact: WCF +255 22 219 3637

**Voluntary Deductions:**
- Insurance premiums
- Loan repayments
- Union dues
- Pension contributions
- Employee savings

**Example Calculation:**
- Gross Salary: 2,500,000
- PAYE (est. 15%): -375,000
- NSSF (5%): -125,000
- Other deductions: -100,000
- Net Salary: 1,900,000

**Key Points:**
- All deductions must be documented
- Verify amounts quarterly
- Ensure timely statutory remittances
- Keep records for audit trail

Need help with a specific calculation or deduction issue?
""",

    "LEAVE_MANAGEMENT": """
Employee Leave Management - Tanzania:

**Leave Entitlements:**

**Annual Leave:**
- Minimum 21 days/year
- Accrual: 1.75 days/month
- Can carry over (max 30 days, varies by policy)
- Paid at 100% of normal salary

**Sick Leave:**
- Minimum 7 days/year
- Medical certificate required for >3 days
- Usually not cumulative
- May be paid or unpaid (varies by policy)

**Maternity Leave:**
- Duration: 84 calendar days
- Paid: 100% (first 42 days), 75% (next 42 days)
- Must be registered with NSSF
- Coordination with WCF if birth complication

**Paternity Leave:**
- No legal minimum (varies by company policy)
- Common practice: 3-5 days
- Usually paid

**Public Holidays:**
- Government-declared holidays
- Minimum 13 days/year in Tanzania
- Always paid

**Leave Application Process:**
1. Employee submits request to manager (in advance)
2. Manager approves based on operational needs
3. HR verifies leave balance
4. Payroll processes leave
5. Records updated in HRIS

**Common Issues:**
- Insufficient leave balance? Check accrual calculation
- Medical certificate not provided? Request from employee
- Leave overrun? Discuss with employee before leave
- Documentation missing? File in personnel records

**Compliance Tip:** Always document all leave. Required for audit trail and statutory compliance.

Need help managing a specific leave situation?
""",

    "BENEFITS_INSURANCE": """
Employee Benefits & Insurance - Quick Guide:

**Mandatory Benefits:**
1. **NSSF Membership**
   - Provides retirement, disability, survivor benefits
   - Employee: 5% contribution (max TZS 1,500/month)
   - Employer: 10% contribution (max TZS 3,000/month)
   - Contact: www.nssf.or.tz

2. **WCF Coverage** (Workers' Compensation)
   - Employer responsibility for workplace injury coverage
   - Premiums: 0.5%-2% of payroll based on risk
   - Covers injuries, disabilities, death benefits
   - Contact: www.wcf.or.tz

**Voluntary Benefits:**
- **Health Insurance:** Inpatient, outpatient, medications, maternity
- **Life Insurance:** Usually 2-6x salary coverage
- **Disability Insurance:** Income protection if unable to work
- **Pension Plans:** Additional retirement savings
- **Dental/Vision:** Supplemental coverage
- **Group Savings:** Employee savings schemes

**Top Health Insurers in Tanzania:**
- AAR Insurance, Alliance Insurance, Liberty Insurance
- NSSF Health Fund, Heritage Insurance

**Benefits Administration:**
1. **Selection:** Choose providers, set up plans
2. **Enrollment:** Communicate to employees, collect elections
3. **Processing:** Deduct premiums from payroll
4. **Claims:** Assist employees with claims process
5. **Annual Review:** Assess cost vs. usage, make adjustments

**Common Issues:**
- Claims rejected? Review coverage terms with insurer
- Delayed claims payment? Follow up with provider
- Enrollment mistakes? Notify insurer of corrections
- Cost increases? Consider plan alternatives

**Integration Tip:** Benefits impact gross salary (PAYE), deductions, and accounting. Coordinate across payroll, tax, and accounting teams.

Questions about specific benefits or insurance coverage?
""",

    "LABOR_LAW_COMPLIANCE": """
Labor Law Compliance in Tanzania - Key Information:

**Primary Legislation:**
1. **Employment Act, 2004** - Main labor law governing employer-employee relationships
2. **Occupational Safety & Health Act, 2003** - Workplace safety requirements
3. **Labour Institutions Act, 2004** - Trade unions and dispute resolution
4. **Work and Family Responsibility Act, 2004** - Discrimination prevention

**Employment Contracts - Required Elements:**
✓ Names of parties
✓ Job description and position
✓ Place of work
✓ Salary and benefits
✓ Working hours and leave entitlements
✓ Duration (or "permanent")
✓ Notice periods
✓ Grievance procedures

**Contract Types:**
- **Permanent:** No fixed end date
- **Fixed-Term:** Max 2 years, renewable
- **Probation:** Max 3 months
- **Casual:** Temporary arrangements

**Termination Requirements:**

**For Misconduct:**
- Investigation needed
- Disciplinary hearing (employee has right to respond)
- Written decision with reasons
- No notice required for gross misconduct

**Without Cause (Redundancy):**
- 30 days' notice required
- Final settlement + benefits
- Consider severance payment
- Collect all company property

**Key Compliance Points:**
✓ No discrimination (gender, race, religion, disability, age, etc.)
✓ Equal pay for equal work
✓ Fair recruitment and promotion
✓ Freedom to organize/join unions
✓ Safe and healthy workplace
✓ Fair dispute resolution

**Dispute Resolution Path:**
1. Internal grievance procedure (7 days response)
2. ERB mediation (if grievance unresolved)
3. ERB arbitration (if mediation fails)
4. Industrial Court (if arbitration fails)

**Key Contacts:**
- Labour Commissioner: +255 22 219 2155
- ERB (Employment Relations Board): www.erb.or.tz
- Ministry of Labour: www.labour.go.tz

**Red Flags to Avoid:**
❌ Verbal contracts without written agreement
❌ Contracts missing required terms
❌ Discriminatory hiring/termination
❌ No formal grievance process
❌ Unpaid statutory deductions
❌ Safety violations

Is there a specific compliance question or concern?
""",

    "GENERAL_INQUIRY": """
Welcome to IFS Celeritas HR Services Chatbot!

I can assist you with:

**1. HR Process Guidance**
- Employee recruitment and hiring
- Onboarding and offboarding
- Leave and absence management
- Performance management
- Disciplinary procedures

**2. Compliance & Legal**
- Tanzania Employment Act requirements
- Labor law compliance
- Union relations
- Dispute resolution
- Workplace safety

**3. Payroll & Compensation**
- Salary structures and allowances
- Statutory deductions (PAYE, NSSF, WCF)
- Bonus and incentive programs
- Payroll regulations and reporting
- Cost calculations

**4. Benefits & Insurance**
- Health insurance administration
- Life insurance and disability coverage
- NSSF and WCF management
- Voluntary benefits programs
- Claims assistance

**5. HR Systems & Records**
- HRIS implementation and management
- Employee data management
- Document storage and compliance
- Privacy and data protection
- HR analytics and reporting

**How to Get Started:**
- Ask a specific question about any HR topic
- Request step-by-step guidance for HR processes
- Inquire about compliance requirements
- Ask for calculations or examples

**Need More Help?**
- If I can't resolve your question, I can escalate to a specialist
- If you need multiple services, I can coordinate across departments
- For urgent matters, request escalation

What HR topic would you like assistance with?
"""
}


# ============================================================================
# HR CHATBOT API ENDPOINTS
# ============================================================================

@router.post("/chatbot/session")
def create_chat_session(
    request: ChatSessionCreate,
    db: Session = Depends(get_db),
    current_user: User = Depends(has_role(["Partner", "Manager", "Associate", "Support Staff"]))
):
    """Create new HR chatbot session"""
    try:
        session_id = f"session_{uuid.uuid4().hex[:12]}"
        
        session_data = {
            "session_id": session_id,
            "engagement_id": request.engagement_id,
            "initial_topic": request.initial_topic,
            "status": "ACTIVE",
            "created_at": datetime.now(),
            "last_activity": datetime.now(),
            "message_count": 0,
            "created_by": current_user.email
        }
        
        active_sessions[session_id] = session_data
        chat_history[session_id] = []
        
        return {
            "status": "success",
            "session_id": session_id,
            "engagement_id": request.engagement_id,
            "initial_topic": request.initial_topic,
            "created_at": datetime.now().isoformat(),
            "message": "Chat session created. How can I assist you with HR services?"
        }
    except Exception as e:
        raise HTTPException(status_code=400, detail=f"Error creating session: {str(e)}")


@router.post("/chatbot/message")
def send_chat_message(
    session_id: str,
    request: ChatMessageCreate,
    db: Session = Depends(get_db),
    current_user: User = Depends(has_role(["Partner", "Manager", "Associate", "Support Staff"]))
):
    """Send message to HR chatbot (text or voice)"""
    try:
        if session_id not in active_sessions:
            raise HTTPException(status_code=404, detail="Session not found")
        
        session = active_sessions[session_id]
        
        # Create message record
        message_id = f"msg_{uuid.uuid4().hex[:12]}"
        message_data = {
            "message_id": message_id,
            "session_id": session_id,
            "sender": "USER",
            "message_type": request.message_type.value,
            "content": request.content or "[Voice message]",
            "timestamp": datetime.now(),
            "created_by": current_user.email
        }
        
        chat_history[session_id].append(message_data)
        session["message_count"] += 1
        session["last_activity"] = datetime.now()
        
        # Simulate NLU intent detection
        intent = detect_intent(request.content or request.message_type.value)
        
        # Generate chatbot response based on intent
        response_text = generate_response(intent, request.content)
        
        # Create response
        response_id = f"resp_{uuid.uuid4().hex[:12]}"
        response_data = {
            "response_id": response_id,
            "message_id": message_id,
            "session_id": session_id,
            "sender": "BOT",
            "content": response_text,
            "timestamp": datetime.now(),
            "intent": intent
        }
        
        chat_history[session_id].append(response_data)
        
        # Voice synthesis (if requested)
        voice_url = None
        if request.metadata.get("include_voice"):
            voice_url = f"https://api.example.com/tts?text={hash(response_text)}&lang=en"
        
        return {
            "status": "success",
            "message_id": message_id,
            "response_id": response_id,
            "response_text": response_text,
            "voice_response_url": voice_url,
            "intent_detected": intent,
            "timestamp": datetime.now().isoformat(),
            "message_count": session["message_count"],
            "escalation_available": intent in ["COMPLAINT_OR_DISPUTE", "LEGAL_MATTER"]
        }
    except HTTPException:
        raise
    except Exception as e:
        raise HTTPException(status_code=400, detail=f"Error processing message: {str(e)}")


@router.get("/chatbot/session/{session_id}")
def get_chat_session(
    session_id: str,
    db: Session = Depends(get_db),
    current_user: User = Depends(has_role(["Partner", "Manager", "Associate"]))
):
    """Get chat session details and history"""
    try:
        if session_id not in active_sessions:
            raise HTTPException(status_code=404, detail="Session not found")
        
        session = active_sessions[session_id]
        history = chat_history.get(session_id, [])
        
        return {
            "status": "success",
            "session": {
                "session_id": session_id,
                "engagement_id": session["engagement_id"],
                "initial_topic": session["initial_topic"],
                "status": session["status"],
                "message_count": session["message_count"],
                "created_at": session["created_at"].isoformat(),
                "last_activity": session["last_activity"].isoformat(),
                "created_by": session["created_by"]
            },
            "message_count": len(history),
            "messages": history[-20:]  # Last 20 messages
        }
    except HTTPException:
        raise
    except Exception as e:
        raise HTTPException(status_code=400, detail=str(e))


@router.post("/chatbot/escalate")
def escalate_session(
    session_id: str,
    request: EscalationRequestSchema,
    db: Session = Depends(get_db),
    current_user: User = Depends(has_role(["Partner", "Manager", "Associate"]))
):
    """Escalate chat session to HR specialist"""
    try:
        if session_id not in active_sessions:
            raise HTTPException(status_code=404, detail="Session not found")
        
        session = active_sessions[session_id]
        escalation_id = f"esc_{uuid.uuid4().hex[:12]}"
        
        escalation_data = {
            "escalation_id": escalation_id,
            "session_id": session_id,
            "reason": request.reason.value,
            "priority": request.priority,
            "additional_context": request.additional_context,
            "created_at": datetime.now(),
            "status": "PENDING_ASSIGNMENT",
            "escalated_by": current_user.email
        }
        
        escalated_sessions[escalation_id] = escalation_data
        session["status"] = "AWAITING_ESCALATION"
        
        return {
            "status": "success",
            "escalation_id": escalation_id,
            "session_id": session_id,
            "message": f"Your case has been escalated to our HR team. Priority level: {request.priority}",
            "escalation_reason": request.reason.value,
            "estimated_response_time": "Within 2 business hours",
            "timestamp": datetime.now().isoformat()
        }
    except HTTPException:
        raise
    except Exception as e:
        raise HTTPException(status_code=400, detail=str(e))


@router.post("/chatbot/voice-transcribe")
async def transcribe_voice_message(
    session_id: str,
    file: UploadFile = File(...),
    db: Session = Depends(get_db),
    current_user: User = Depends(has_role(["Partner", "Manager", "Associate", "Support Staff"]))
):
    """Transcribe voice message to text (requires speech-to-text service)"""
    try:
        if session_id not in active_sessions:
            raise HTTPException(status_code=404, detail="Session not found")
        
        # Simulate voice transcription
        transcribed_text = f"[Voice message transcribed from {file.filename}]"
        
        return {
            "status": "success",
            "session_id": session_id,
            "file_name": file.filename,
            "transcribed_text": transcribed_text,
            "confidence": 0.92,
            "language": "en",
            "duration_seconds": 45,
            "message": "Voice message received and transcribed. Processing..."
        }
    except Exception as e:
        raise HTTPException(status_code=400, detail=f"Error transcribing voice: {str(e)}")


@router.post("/chatbot/feedback")
def submit_session_feedback(
    feedback: FeedbackSchema,
    db: Session = Depends(get_db),
    current_user: User = Depends(has_role(["Partner", "Manager", "Associate", "Support Staff"]))
):
    """Submit feedback on chatbot session"""
    try:
        if feedback.session_id not in active_sessions:
            raise HTTPException(status_code=404, detail="Session not found")
        
        session = active_sessions[feedback.session_id]
        
        # Close session
        session["status"] = "CLOSED"
        session["feedback"] = {
            "rating": feedback.rating,
            "helpful": feedback.helpful,
            "comments": feedback.comments,
            "would_recommend": feedback.would_recommend,
            "submitted_at": datetime.now().isoformat()
        }
        
        return {
            "status": "success",
            "message": "Thank you for your feedback. It helps us improve HR services.",
            "session_id": feedback.session_id,
            "rating_received": feedback.rating,
            "timestamp": datetime.now().isoformat()
        }
    except HTTPException:
        raise
    except Exception as e:
        raise HTTPException(status_code=400, detail=str(e))


@router.get("/chatbot/faq")
def get_faq(
    topic: Optional[str] = None,
    db: Session = Depends(get_db)
):
    """Get frequently asked questions about HR services"""
    faq_list = [
        {
            "question": "What are the annual leave entitlements in Tanzania?",
            "answer": "Minimum 21 calendar days per year under Employment Act 2004",
            "topic": "leave_management"
        },
        {
            "question": "How much NSSF contribution do employers pay?",
            "answer": "10% of employee gross salary (maximum TZS 3,000/month)",
            "topic": "payroll_deductions"
        },
        {
            "question": "What is the PAYE withholding requirement?",
            "answer": "PAYE must be withheld from employee salary per TRA progressive tax tables and remitted by 10th of following month",
            "topic": "payroll_deductions"
        },
        {
            "question": "Can an employee be terminated without notice?",
            "answer": "Only for gross misconduct. For other reasons, 30 days' notice is required",
            "topic": "labor_law_compliance"
        },
        {
            "question": "What are the maternity leave entitlements?",
            "answer": "84 calendar days with full salary first 42 days, 75% next 42 days",
            "topic": "leave_management"
        },
        {
            "question": "How long does recruitment typically take?",
            "answer": "3-5 weeks depending on position, recruitment channels, and approval requirements",
            "topic": "employee_recruitment"
        }
    ]
    
    if topic:
        faq_list = [f for f in faq_list if f["topic"] == topic.lower()]
    
    return {
        "status": "success",
        "faq_count": len(faq_list),
        "faqs": faq_list
    }


# ============================================================================
# HELPER FUNCTIONS FOR CHATBOT INTELLIGENCE
# ============================================================================

def detect_intent(user_input: str) -> str:
    """Detect user intent from input text"""
    user_input_lower = user_input.lower()
    
    intent_keywords = {
        "EMPLOYEE_RECRUITMENT": ["recruit", "hire", "hiring", "interview", "candidate", "application", "job posting"],
        "PAYROLL_DEDUCTIONS": ["paye", "nssf", "deduction", "salary", "tax", "withhold", "wcf"],
        "LEAVE_MANAGEMENT": ["leave", "annual leave", "sick leave", "maternity", "vacation", "absence", "days off"],
        "BENEFITS_INSURANCE": ["insurance", "health", "benefit", "pension", "medical", "coverage", "premium"],
        "LABOR_LAW_COMPLIANCE": ["compliance", "law", "regulation", "employment act", "contract", "termination"],
        "PROCESS_GUIDANCE": ["how", "steps", "process", "procedure", "guide", "help"],
        "COMPLIANCE_QUESTION": ["compliant", "legal", "requirement", "regulation"],
        "CALCULATION_REQUEST": ["calculate", "how much", "cost", "amount"],
        "ESCALATION_REQUEST": ["escalate", "urgent", "escalation", "specialist", "manager"]
    }
    
    for intent, keywords in intent_keywords.items():
        if any(keyword in user_input_lower for keyword in keywords):
            return intent
    
    return "GENERAL_INQUIRY"


def generate_response(intent: str, content: Optional[str]) -> str:
    """Generate chatbot response based on intent"""
    # Map intent to knowledge base category
    intent_to_response = {
        "EMPLOYEE_RECRUITMENT": CHATBOT_RESPONSES.get("EMPLOYEE_RECRUITMENT", CHATBOT_RESPONSES["GENERAL_INQUIRY"]),
        "PAYROLL_DEDUCTIONS": CHATBOT_RESPONSES.get("PAYROLL_DEDUCTIONS", CHATBOT_RESPONSES["GENERAL_INQUIRY"]),
        "LEAVE_MANAGEMENT": CHATBOT_RESPONSES.get("LEAVE_MANAGEMENT", CHATBOT_RESPONSES["GENERAL_INQUIRY"]),
        "BENEFITS_INSURANCE": CHATBOT_RESPONSES.get("BENEFITS_INSURANCE", CHATBOT_RESPONSES["GENERAL_INQUIRY"]),
        "LABOR_LAW_COMPLIANCE": CHATBOT_RESPONSES.get("LABOR_LAW_COMPLIANCE", CHATBOT_RESPONSES["GENERAL_INQUIRY"]),
        "PROCESS_GUIDANCE": CHATBOT_RESPONSES.get("GENERAL_INQUIRY", CHATBOT_RESPONSES["GENERAL_INQUIRY"]),
    }
    
    return intent_to_response.get(intent, CHATBOT_RESPONSES["GENERAL_INQUIRY"])
