# api/chatbot.py - AI-Powered Knowledge Base Chatbot Module
"""
Intelligent Chatbot for IFS Celeritas Knowledge Base
Provides conversational access to audit guidance, standards, and procedures.
"""

from datetime import datetime
from typing import List, Optional, Dict, Any
from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy.orm import Session
from sqlalchemy import func
from pydantic import BaseModel, Field
import re
import json

# Absolute imports
from database import get_db
from security import User, has_role
from config import settings

router = APIRouter()


# =============================================================================
# CHATBOT SCHEMAS
# =============================================================================

class ChatMessage(BaseModel):
    """Schema for chat messages"""
    message: str = Field(..., min_length=1, max_length=2000)
    context: Optional[str] = None  # e.g., "engagement_id", "section_id"
    session_id: Optional[str] = None


class ChatResponse(BaseModel):
    """Schema for chatbot responses"""
    response: str
    confidence: float
    sources: List[Dict[str, Any]]
    suggested_actions: List[Dict[str, str]]
    related_topics: List[str]
    session_id: str


# =============================================================================
# KNOWLEDGE BASE DATA (Imported from docs.py)
# =============================================================================

# Import knowledge base from docs module
try:
    from docs import KNOWLEDGE_BASE, STANDARDS_REFERENCES, PERMANENT_FILE_CATEGORIES, ACCEPTANCE_CHECKLIST_ITEMS
except ImportError:
    KNOWLEDGE_BASE = {}
    STANDARDS_REFERENCES = {}
    PERMANENT_FILE_CATEGORIES = {}
    ACCEPTANCE_CHECKLIST_ITEMS = {}


# =============================================================================
# INTENT CLASSIFICATION
# =============================================================================

INTENT_PATTERNS = {
    "audit_planning": {
        "patterns": [
            r"plan(ning)?", r"audit strategy", r"engagement letter", r"materiality",
            r"preliminary", r"start(ing)? (an |the )?audit", r"isa 300", r"isa 315"
        ],
        "section": "PLANNING",
        "description": "Questions about audit planning phase"
    },
    "risk_assessment": {
        "patterns": [
            r"risk assess", r"identify risk", r"significant risk", r"fraud risk",
            r"inherent risk", r"control risk", r"rmm", r"material misstatement",
            r"isa 315", r"isa 240"
        ],
        "section": "RISK_ASSESSMENT",
        "description": "Questions about risk assessment"
    },
    "internal_controls": {
        "patterns": [
            r"internal control", r"control test", r"walkthrough", r"coso",
            r"segregation", r"authorization", r"itgc", r"it control",
            r"control deficien", r"isa 265", r"isa 330"
        ],
        "section": "INTERNAL_CONTROLS",
        "description": "Questions about internal control testing"
    },
    "substantive_testing": {
        "patterns": [
            r"substantive", r"test of detail", r"confirmation", r"sampling",
            r"analytical procedure", r"audit evidence", r"vouching", r"tracing",
            r"isa 500", r"isa 505", r"isa 530"
        ],
        "section": "SUBSTANTIVE_TESTING",
        "description": "Questions about substantive procedures"
    },
    "completion": {
        "patterns": [
            r"complet(e|ion)", r"subsequent event", r"going concern", r"representation letter",
            r"audit report", r"opinion", r"isa 560", r"isa 570", r"isa 580", r"isa 700"
        ],
        "section": "COMPLETION",
        "description": "Questions about audit completion"
    },
    "independence": {
        "patterns": [
            r"independen", r"conflict of interest", r"ethics", r"self.?review",
            r"self.?interest", r"familiarity", r"intimidation", r"iesba"
        ],
        "section": "AC_INDEPENDENCE",
        "description": "Questions about independence requirements"
    },
    "kyc_aml": {
        "patterns": [
            r"kyc", r"know your c", r"aml", r"anti.?money", r"cdd", r"due diligence",
            r"pep", r"politically exposed", r"sanction", r"beneficial owner", r"ubo"
        ],
        "section": "PF_CDD_KYC",
        "description": "Questions about KYC/AML requirements"
    },
    "related_parties": {
        "patterns": [
            r"related part", r"ias 24", r"isa 550", r"arm.?s length",
            r"transfer pricing", r"intercompany"
        ],
        "section": "PF_RELATED_PARTIES",
        "description": "Questions about related parties"
    },
    "accounting_standards": {
        "patterns": [
            r"ifrs", r"ias", r"accounting standard", r"gaap", r"ipsas",
            r"financial reporting", r"recognition", r"measurement"
        ],
        "section": "PF_ACCOUNTING_STANDARDS",
        "description": "Questions about accounting standards"
    },
    "tax_matters": {
        "patterns": [
            r"tax", r"tra", r"vat", r"withholding", r"paye", r"tin",
            r"transfer pricing", r"deferred tax", r"ias 12"
        ],
        "section": "PF_TAX_MATTERS",
        "description": "Questions about tax matters"
    },
    "documentation": {
        "patterns": [
            r"document", r"workpaper", r"working paper", r"permanent file",
            r"audit file", r"evidence", r"retention"
        ],
        "section": "PF_COMPANY_DETAILS",
        "description": "Questions about documentation"
    },
    "regulatory": {
        "patterns": [
            r"brela", r"nbaa", r"regulator", r"compliance", r"registr",
            r"licen[sc]e", r"filing"
        ],
        "section": None,
        "description": "Questions about regulatory requirements"
    },
    "general_help": {
        "patterns": [
            r"help", r"how (do|can|to)", r"what (is|are|should)", r"explain",
            r"guide", r"procedure", r"process", r"step"
        ],
        "section": None,
        "description": "General help requests"
    }
}


# =============================================================================
# QUICK ANSWERS DATABASE
# =============================================================================

QUICK_ANSWERS = {
    "materiality": {
        "question_patterns": [r"what is materiality", r"how to calculate materiality", r"materiality threshold"],
        "answer": """**Materiality in Auditing (ISA 320)**

Materiality is the magnitude of misstatements that could influence the economic decisions of users.

**Key Concepts:**
1. **Overall Materiality**: Set at planning stage based on benchmark
2. **Performance Materiality**: Lower amount to reduce aggregation risk (typically 50-75% of overall)
3. **Trivial Threshold**: Below which misstatements need not be accumulated (typically 3-5% of overall)

**Common Benchmarks:**
- Profit-making entities: 5-10% of Profit Before Tax
- Revenue-based: 0.5-1% of Revenue
- Asset-based: 1-2% of Total Assets
- Equity-based: 1-2% of Net Assets

**Reference**: ISA 320 - Materiality in Planning and Performing an Audit""",
        "sources": [{"standard": "ISA", "number": "320", "url": "https://www.iaasb.org/publications/isa-320"}]
    },
    
    "going_concern": {
        "question_patterns": [r"going concern", r"isa 570", r"business continuity"],
        "answer": """**Going Concern Assessment (ISA 570)**

The auditor must evaluate management's assessment of the entity's ability to continue as a going concern.

**Key Procedures:**
1. Evaluate management's assessment (minimum 12 months from balance sheet date)
2. Inquire about events/conditions beyond management's assessment period
3. Review cash flow forecasts and assumptions
4. Identify indicators of going concern doubt

**Warning Signs:**
- Net liability/current liability position
- Negative operating cash flows
- Loan defaults or covenant breaches
- Loss of major customer/supplier
- Legal claims that could be fatal

**Reporting Implications:**
- Material uncertainty exists → Emphasis of Matter or Key Audit Matter
- Management's assessment inadequate → Qualified or Adverse opinion
- Financial statements not prepared on going concern basis → Consider appropriateness

**Reference**: ISA 570 (Revised) - Going Concern""",
        "sources": [{"standard": "ISA", "number": "570", "url": "https://www.iaasb.org/publications/isa-570-revised-going-concern"}]
    },
    
    "fraud_risk": {
        "question_patterns": [r"fraud risk", r"isa 240", r"management override", r"fraudulent"],
        "answer": """**Fraud Risk Assessment (ISA 240)**

Fraud is an intentional act involving deception to obtain an unjust advantage.

**Presumed Fraud Risks (must always be addressed):**
1. **Revenue Recognition**: Presumed risk of fraud in revenue recognition
2. **Management Override of Controls**: Presumed risk that management can override controls

**Fraud Risk Factors (The Fraud Triangle):**
1. **Incentive/Pressure**: Financial targets, compensation tied to results
2. **Opportunity**: Weak controls, complex transactions
3. **Rationalization**: Management attitude, ethical culture

**Required Procedures for Management Override:**
- Test appropriateness of journal entries
- Review accounting estimates for bias
- Evaluate business rationale for unusual transactions

**Team Discussion Requirements:**
- How and where fraud might occur
- Maintain professional skepticism throughout

**Reference**: ISA 240 - The Auditor's Responsibilities Relating to Fraud""",
        "sources": [{"standard": "ISA", "number": "240", "url": "https://www.iaasb.org/publications/isa-240"}]
    },
    
    "bank_confirmation": {
        "question_patterns": [r"bank confirmation", r"confirm.*bank", r"isa 505"],
        "answer": """**Bank Confirmation Procedures (ISA 505)**

External confirmations from banks provide reliable audit evidence for cash and borrowings.

**What to Confirm:**
1. Account balances (all accounts including dormant/closed)
2. Facilities and limits (overdrafts, loans, LCs)
3. Interest rates and terms
4. Securities/collateral held
5. Authorized signatories
6. Guarantees given/received

**Procedure:**
1. Obtain client's list of ALL bank accounts
2. Prepare confirmation letters (use standard format)
3. Maintain control over mailing (send directly to bank)
4. Follow up on non-responses (consider alternative procedures)
5. Investigate discrepancies

**Key Considerations:**
- Send to closed accounts to detect unreported accounts
- Confirm balances at year-end AND during the year if significant
- Consider electronic confirmation services for efficiency

**Reference**: ISA 505 - External Confirmations""",
        "sources": [{"standard": "ISA", "number": "505", "url": "https://www.iaasb.org/publications/isa-505"}]
    },
    
    "sampling": {
        "question_patterns": [r"audit sampling", r"sample size", r"isa 530", r"how many to test"],
        "answer": """**Audit Sampling (ISA 530)**

Sampling involves testing less than 100% of a population to draw conclusions.

**Types of Sampling:**
1. **Statistical Sampling**: Uses probability theory, allows quantification of sampling risk
2. **Non-Statistical Sampling**: Uses auditor judgment, cannot measure sampling risk

**Sample Size Factors:**
- Higher risk → Larger sample
- Higher tolerable misstatement → Smaller sample
- Higher expected error → Larger sample
- Greater population size → Larger sample (but not proportionally)

**Typical Sample Sizes (Attribute Testing):**
| Risk | Expected Errors | Sample Size |
|------|-----------------|-------------|
| Low  | 0%              | 20-30       |
| Medium | 0%            | 30-40       |
| High | 0%              | 40-60       |

**Selection Methods:**
- Random selection
- Systematic selection
- Haphazard selection
- Block selection (less preferred)

**Evaluating Results:**
- Project errors to population
- Consider nature and cause of errors
- Reassess risk if errors exceed expectations

**Reference**: ISA 530 - Audit Sampling""",
        "sources": [{"standard": "ISA", "number": "530", "url": "https://www.iaasb.org/publications/isa-530"}]
    },
    
    "representation_letter": {
        "question_patterns": [r"representation letter", r"management representation", r"isa 580", r"written representation"],
        "answer": """**Management Representations (ISA 580)**

Written representations are audit evidence obtained from management confirming certain matters.

**Required Representations:**
1. Responsibility for financial statements preparation
2. All transactions have been recorded
3. All information has been provided to auditors
4. Related party relationships and transactions disclosed
5. Subsequent events have been disclosed
6. Fraud known to management has been disclosed
7. Non-compliance with laws known to management has been disclosed

**Format Requirements:**
- In writing (letter format)
- Addressed to the auditor
- Dated same day as audit report
- Signed by appropriate management (CEO, CFO)

**If Representations Are Refused:**
- Discuss with management
- Re-evaluate integrity of management
- Consider impact on audit opinion (may need to disclaim)

**Timing:**
- Obtain as near as practicable to audit report date
- Must be dated same day as audit report

**Reference**: ISA 580 - Written Representations""",
        "sources": [{"standard": "ISA", "number": "580", "url": "https://www.iaasb.org/publications/isa-580"}]
    },
    
    "tra_requirements": {
        "question_patterns": [r"tra", r"tanzania revenue", r"tax registration", r"tin", r"vat registration"],
        "answer": """**Tanzania Revenue Authority (TRA) Requirements**

All businesses operating in Tanzania must comply with TRA regulations.

**Key Registrations:**
1. **TIN (Tax Identification Number)**: Required for all entities
2. **VAT Registration**: Required if turnover exceeds TZS 200 million per year
3. **PAYE Registration**: Required if employing staff
4. **SDL Registration**: Skills Development Levy (4.5% of gross emoluments)
5. **WCF Registration**: Workers Compensation Fund (0.5%)

**Filing Deadlines:**
- Corporate Tax: Within 6 months of year-end
- VAT Returns: 20th of following month
- PAYE Returns: 7th of following month
- Provisional Tax: 4 installments during the year

**Audit Documentation Required:**
- TIN Certificate
- VAT Certificate (if applicable)
- Tax clearance certificates
- Filed returns (last 3-5 years)
- Assessment notices
- Correspondence with TRA

**Reference**: TRA Website - https://www.tra.go.tz""",
        "sources": [{"body": "TRA", "url": "https://www.tra.go.tz"}]
    },
    
    "brela_requirements": {
        "question_patterns": [r"brela", r"company registration", r"business registration"],
        "answer": """**BRELA (Business Registrations and Licensing Agency) Requirements**

BRELA is responsible for company registration and business licensing in Tanzania.

**Key Services:**
1. **Company Registration**: Formation of companies under Companies Act
2. **Business Names**: Registration of business names
3. **Industrial Licenses**: For manufacturing entities
4. **Trade/Service Marks**: Intellectual property registration
5. **Patents**: Patent registration and protection

**Documentation for Audit File:**
- Certificate of Incorporation
- Memorandum & Articles of Association
- Annual Returns filed with BRELA
- Any amendments to constitution
- Director appointment/resignation notices
- Share transfer documents

**Verification:**
- Verify company status online: https://ors.brela.go.tz
- Confirm directors match BRELA records
- Check for any charges registered

**Compliance Requirements:**
- Annual Returns: Within 28 days of anniversary of incorporation
- Notify changes: Directors, registered office, share capital

**Reference**: BRELA Website - https://www.brela.go.tz""",
        "sources": [{"body": "BRELA", "url": "https://www.brela.go.tz"}]
    },
    
    "nbaa_requirements": {
        "question_patterns": [r"nbaa", r"national board of accountant", r"cpa tanzania", r"auditor registration"],
        "answer": """**NBAA (National Board of Accountants and Auditors) Requirements**

NBAA is the regulatory body for accountants and auditors in Tanzania.

**Key Functions:**
1. Registration of accountants and auditors
2. Setting of professional standards
3. Regulation of the profession
4. Quality assurance reviews
5. Disciplinary matters

**Registration Requirements:**
- CPA(T) qualification for practicing accountants
- Audit practicing certificate for signing audits
- Firm registration for audit practices
- Annual renewal of practicing certificates

**Professional Standards:**
- NBAA has adopted ISAs for auditing
- IFRS/IFRS for SMEs for financial reporting
- IESBA Code of Ethics

**Audit File Requirements:**
- Practicing certificate of signing partner
- Firm registration certificate
- Quality control documentation
- Engagement letters complying with NBAA format

**CPD Requirements:**
- Minimum 40 hours per year
- At least 20 hours verifiable
- Ethics included in CPD

**Reference**: NBAA Website - https://www.nbaa.go.tz""",
        "sources": [{"body": "NBAA", "url": "https://www.nbaa.go.tz"}]
    },
    
    "ifrs_overview": {
        "question_patterns": [r"ifrs.*what", r"what.*ifrs", r"ifrs standard", r"list.*ifrs"],
        "answer": """**IFRS (International Financial Reporting Standards) Overview**

IFRS are accounting standards issued by the IASB (International Accounting Standards Board).

**Key Standards Frequently Encountered:**

| Standard | Topic | Key Considerations |
|----------|-------|-------------------|
| IFRS 9 | Financial Instruments | Classification, impairment (ECL) |
| IFRS 15 | Revenue | 5-step model for revenue recognition |
| IFRS 16 | Leases | Lessee accounting (on balance sheet) |
| IAS 1 | Presentation | Financial statement presentation |
| IAS 2 | Inventories | Lower of cost and NRV |
| IAS 12 | Income Taxes | Current and deferred tax |
| IAS 16 | PPE | Recognition, measurement, depreciation |
| IAS 19 | Employee Benefits | Pensions, leave provisions |
| IAS 24 | Related Parties | Disclosure requirements |
| IAS 36 | Impairment | Impairment testing |
| IAS 37 | Provisions | Recognition criteria |
| IAS 38 | Intangibles | Recognition and amortization |

**IFRS for SMEs:**
- Simplified version for non-publicly accountable entities
- Widely used in Tanzania for medium-sized companies

**Reference**: IFRS Website - https://www.ifrs.org/issued-standards/""",
        "sources": [{"standard": "IFRS", "url": "https://www.ifrs.org/issued-standards/"}]
    }
}


# =============================================================================
# CHATBOT SESSION MANAGEMENT
# =============================================================================

# In-memory session storage (in production, use Redis or database)
chat_sessions: Dict[str, Dict] = {}


def get_or_create_session(session_id: Optional[str], user_id: int) -> Dict:
    """Get existing session or create new one"""
    import uuid
    
    if session_id and session_id in chat_sessions:
        session = chat_sessions[session_id]
        session["last_activity"] = datetime.now()
        return session
    
    new_session_id = session_id or str(uuid.uuid4())
    chat_sessions[new_session_id] = {
        "session_id": new_session_id,
        "user_id": user_id,
        "created_at": datetime.now(),
        "last_activity": datetime.now(),
        "conversation_history": [],
        "context": {}
    }
    
    return chat_sessions[new_session_id]


# =============================================================================
# INTENT CLASSIFICATION & RESPONSE GENERATION
# =============================================================================

def classify_intent(message: str) -> tuple:
    """Classify the user's intent based on message content"""
    message_lower = message.lower()
    best_match = None
    best_score = 0
    
    for intent_name, intent_data in INTENT_PATTERNS.items():
        score = 0
        for pattern in intent_data["patterns"]:
            if re.search(pattern, message_lower):
                score += 1
        
        if score > best_score:
            best_score = score
            best_match = intent_name
    
    return best_match, best_score


def find_quick_answer(message: str) -> Optional[Dict]:
    """Find a matching quick answer for the query"""
    message_lower = message.lower()
    
    for answer_key, answer_data in QUICK_ANSWERS.items():
        for pattern in answer_data["question_patterns"]:
            if re.search(pattern, message_lower):
                return answer_data
    
    return None


def search_knowledge_base(query: str) -> List[Dict]:
    """Search the knowledge base for relevant content"""
    query_lower = query.lower()
    results = []
    
    for section_id, section in KNOWLEDGE_BASE.items():
        score = 0
        
        # Check section name
        if query_lower in section["section_name"].lower():
            score += 10
        
        # Check summary
        if query_lower in section["summary"].lower():
            score += 5
        
        # Check detailed guidance
        if query_lower in section.get("detailed_guidance", "").lower():
            score += 3
        
        # Check what_to_do items
        for item in section.get("what_to_do", []):
            if query_lower in item.lower():
                score += 2
        
        # Check standards references
        for ref in section.get("standards_references", []):
            if query_lower in ref.get("title", "").lower():
                score += 4
            if query_lower in ref.get("standard", "").lower():
                score += 3
        
        if score > 0:
            results.append({
                "section_id": section_id,
                "section_name": section["section_name"],
                "summary": section["summary"],
                "score": score
            })
    
    # Sort by score
    results.sort(key=lambda x: x["score"], reverse=True)
    return results[:5]  # Return top 5


def generate_response(message: str, user: User, session: Dict) -> Dict:
    """Generate a response to the user's message"""
    
    # Add message to conversation history
    session["conversation_history"].append({
        "role": "user",
        "message": message,
        "timestamp": datetime.now().isoformat()
    })
    
    response_data = {
        "response": "",
        "confidence": 0.0,
        "sources": [],
        "suggested_actions": [],
        "related_topics": []
    }
    
    # Check for quick answers first
    quick_answer = find_quick_answer(message)
    if quick_answer:
        response_data["response"] = quick_answer["answer"]
        response_data["confidence"] = 0.95
        response_data["sources"] = quick_answer.get("sources", [])
        response_data["suggested_actions"] = [
            {"action": "view_full_guidance", "label": "View Full Guidance"},
            {"action": "ask_followup", "label": "Ask Follow-up Question"}
        ]
        
        # Add response to history
        session["conversation_history"].append({
            "role": "assistant",
            "message": response_data["response"],
            "timestamp": datetime.now().isoformat()
        })
        
        return response_data
    
    # Classify intent
    intent, intent_score = classify_intent(message)
    
    if intent and intent_score > 0:
        intent_data = INTENT_PATTERNS[intent]
        section_id = intent_data.get("section")
        
        if section_id and section_id in KNOWLEDGE_BASE:
            section = KNOWLEDGE_BASE[section_id]
            
            # Build response from knowledge base section
            response_parts = [
                f"**{section['section_name']}** {section['icon']}",
                "",
                section["summary"],
                "",
                "**Key Steps:**"
            ]
            
            # Add first 5 what-to-do items
            for i, item in enumerate(section.get("what_to_do", [])[:5], 1):
                response_parts.append(f"{i}. {item}")
            
            # Add standards references
            if section.get("standards_references"):
                response_parts.append("")
                response_parts.append("**Relevant Standards:**")
                for ref in section["standards_references"][:3]:
                    response_parts.append(f"- {ref['standard']} {ref['number']}: {ref['title']}")
                    response_data["sources"].append(ref)
            
            response_data["response"] = "\n".join(response_parts)
            response_data["confidence"] = min(0.7 + (intent_score * 0.1), 0.95)
            response_data["suggested_actions"] = [
                {"action": f"view_section:{section_id}", "label": f"View Full {section['section_name']} Guidance"},
                {"action": "list_best_practices", "label": "Show Best Practices"},
                {"action": "list_pitfalls", "label": "Show Common Pitfalls"}
            ]
            
            # Find related topics
            for other_id, other_section in KNOWLEDGE_BASE.items():
                if other_id != section_id:
                    response_data["related_topics"].append(other_section["section_name"])
            response_data["related_topics"] = response_data["related_topics"][:5]
    
    # If no intent match, search knowledge base
    if not response_data["response"]:
        kb_results = search_knowledge_base(message)
        
        if kb_results:
            response_parts = [
                "I found the following relevant information:",
                ""
            ]
            
            for result in kb_results[:3]:
                response_parts.append(f"**{result['section_name']}**")
                response_parts.append(f"_{result['summary']}_")
                response_parts.append("")
                
                response_data["suggested_actions"].append({
                    "action": f"view_section:{result['section_id']}",
                    "label": f"Learn more about {result['section_name']}"
                })
            
            response_data["response"] = "\n".join(response_parts)
            response_data["confidence"] = 0.6
        else:
            # Fallback response
            response_data["response"] = """I'm not sure I understood your question completely. Here are some topics I can help you with:

**Audit Phases:**
- Audit Planning and Strategy
- Risk Assessment Procedures
- Internal Control Testing
- Substantive Testing
- Audit Completion and Reporting

**Compliance Topics:**
- Independence Requirements
- KYC/AML Procedures
- Related Party Transactions
- NBAA/BRELA/TRA Requirements

**Technical Standards:**
- ISAs (International Standards on Auditing)
- IFRS (International Financial Reporting Standards)
- IESBA Code of Ethics

Please try rephrasing your question or select one of these topics."""
            response_data["confidence"] = 0.3
            response_data["suggested_actions"] = [
                {"action": "list_all_topics", "label": "Show All Available Topics"},
                {"action": "help", "label": "How to Use This Assistant"}
            ]
    
    # Add response to history
    session["conversation_history"].append({
        "role": "assistant",
        "message": response_data["response"],
        "timestamp": datetime.now().isoformat()
    })
    
    return response_data


# =============================================================================
# CHATBOT API ENDPOINTS
# =============================================================================

@router.post("/chat", response_model=ChatResponse)
def chat_with_assistant(
    chat_message: ChatMessage,
    db: Session = Depends(get_db),
    current_user: User = Depends(has_role(settings.ROLES))
):
    """
    POST /api/v1/chatbot/chat
    Send a message to the AI assistant and receive a response.
    
    The assistant can help with:
    - Audit procedures and methodology
    - Professional standards (ISAs, IFRS, IESBA)
    - Regulatory requirements (TRA, BRELA, NBAA)
    - Best practices and common pitfalls
    - Documentation requirements
    """
    session = get_or_create_session(chat_message.session_id, current_user.id)
    
    # Store context if provided
    if chat_message.context:
        session["context"]["current_context"] = chat_message.context
    
    # Generate response
    response_data = generate_response(chat_message.message, current_user, session)
    
    return ChatResponse(
        response=response_data["response"],
        confidence=response_data["confidence"],
        sources=response_data["sources"],
        suggested_actions=response_data["suggested_actions"],
        related_topics=response_data["related_topics"],
        session_id=session["session_id"]
    )


@router.get("/chat/history/{session_id}")
def get_chat_history(
    session_id: str,
    current_user: User = Depends(has_role(settings.ROLES))
):
    """
    GET /api/v1/chatbot/chat/history/{session_id}
    Retrieve conversation history for a session.
    """
    if session_id not in chat_sessions:
        raise HTTPException(status_code=404, detail="Session not found")
    
    session = chat_sessions[session_id]
    
    # Verify user owns this session
    if session["user_id"] != current_user.id:
        raise HTTPException(status_code=403, detail="Not authorized to view this session")
    
    return {
        "session_id": session_id,
        "created_at": session["created_at"].isoformat(),
        "last_activity": session["last_activity"].isoformat(),
        "message_count": len(session["conversation_history"]),
        "messages": session["conversation_history"]
    }


@router.delete("/chat/session/{session_id}")
def clear_chat_session(
    session_id: str,
    current_user: User = Depends(has_role(settings.ROLES))
):
    """
    DELETE /api/v1/chatbot/chat/session/{session_id}
    Clear a chat session and start fresh.
    """
    if session_id in chat_sessions:
        session = chat_sessions[session_id]
        if session["user_id"] != current_user.id:
            raise HTTPException(status_code=403, detail="Not authorized")
        del chat_sessions[session_id]
    
    return {"message": "Session cleared", "session_id": session_id}


@router.get("/chat/suggestions")
def get_chat_suggestions(
    current_user: User = Depends(has_role(settings.ROLES))
):
    """
    GET /api/v1/chatbot/chat/suggestions
    Get suggested questions to ask the assistant.
    """
    suggestions = [
        {
            "category": "Audit Planning",
            "questions": [
                "How do I calculate materiality?",
                "What should be in an engagement letter?",
                "What are the key planning procedures?",
                "How do I assess fraud risk?"
            ]
        },
        {
            "category": "Risk Assessment",
            "questions": [
                "What are significant risks?",
                "How do I document risk assessment?",
                "What is management override?",
                "How do I assess control risk?"
            ]
        },
        {
            "category": "Testing Procedures",
            "questions": [
                "How many items should I sample?",
                "How do I perform bank confirmations?",
                "What is substantive analytical procedures?",
                "How do I test internal controls?"
            ]
        },
        {
            "category": "Completion & Reporting",
            "questions": [
                "What is going concern assessment?",
                "What should be in the representation letter?",
                "When do I issue a qualified opinion?",
                "What are subsequent events procedures?"
            ]
        },
        {
            "category": "Regulatory Compliance",
            "questions": [
                "What are TRA requirements?",
                "How do I verify BRELA registration?",
                "What are NBAA requirements?",
                "What are KYC/AML requirements?"
            ]
        },
        {
            "category": "Technical Standards",
            "questions": [
                "What is IFRS 15 about?",
                "How do I account for leases under IFRS 16?",
                "What are the key ISA standards?",
                "What is the IESBA Code of Ethics?"
            ]
        }
    ]
    
    return {
        "suggestions": suggestions,
        "total_categories": len(suggestions)
    }


@router.get("/chat/quick-reference")
def get_quick_reference(
    topic: str,
    current_user: User = Depends(has_role(settings.ROLES))
):
    """
    GET /api/v1/chatbot/chat/quick-reference?topic=materiality
    Get quick reference information on a specific topic.
    """
    topic_lower = topic.lower().replace(" ", "_").replace("-", "_")
    
    if topic_lower in QUICK_ANSWERS:
        answer = QUICK_ANSWERS[topic_lower]
        return {
            "topic": topic,
            "content": answer["answer"],
            "sources": answer.get("sources", [])
        }
    
    # Try to find a matching topic
    for key, answer in QUICK_ANSWERS.items():
        for pattern in answer["question_patterns"]:
            if re.search(pattern, topic_lower):
                return {
                    "topic": topic,
                    "content": answer["answer"],
                    "sources": answer.get("sources", [])
                }
    
    raise HTTPException(
        status_code=404,
        detail=f"Topic '{topic}' not found. Available topics: {list(QUICK_ANSWERS.keys())}"
    )


@router.get("/chat/standards/{standard_type}")
def get_standards_reference(
    standard_type: str,
    current_user: User = Depends(has_role(settings.ROLES))
):
    """
    GET /api/v1/chatbot/chat/standards/{standard_type}
    Get quick reference for a specific type of standard (ISA, IFRS, etc.)
    """
    standard_upper = standard_type.upper()
    
    if standard_upper not in STANDARDS_REFERENCES:
        raise HTTPException(
            status_code=404,
            detail=f"Standard type '{standard_type}' not found. Available: {list(STANDARDS_REFERENCES.keys())}"
        )
    
    standard = STANDARDS_REFERENCES[standard_upper]
    
    # Find all knowledge base sections referencing this standard
    related_sections = []
    for section_id, section in KNOWLEDGE_BASE.items():
        for ref in section.get("standards_references", []):
            if ref["standard"].upper() == standard_upper:
                related_sections.append({
                    "section": section["section_name"],
                    "reference": f"{ref['standard']} {ref['number']}: {ref['title']}",
                    "url": ref.get("url")
                })
    
    return {
        "standard_type": standard_upper,
        "name": standard["name"],
        "organization": standard["organization"],
        "description": standard["description"],
        "website": standard["base_url"],
        "related_sections": related_sections
    }


@router.post("/chat/feedback")
def submit_chat_feedback(
    session_id: str,
    message_index: int,
    helpful: bool,
    feedback_text: Optional[str] = None,
    current_user: User = Depends(has_role(settings.ROLES))
):
    """
    POST /api/v1/chatbot/chat/feedback
    Submit feedback on a chatbot response to improve quality.
    """
    if session_id not in chat_sessions:
        raise HTTPException(status_code=404, detail="Session not found")
    
    session = chat_sessions[session_id]
    
    if message_index >= len(session["conversation_history"]):
        raise HTTPException(status_code=404, detail="Message not found")
    
    # Store feedback (in production, save to database)
    feedback = {
        "session_id": session_id,
        "message_index": message_index,
        "helpful": helpful,
        "feedback_text": feedback_text,
        "user_id": current_user.id,
        "timestamp": datetime.now().isoformat()
    }
    
    # Add feedback to session (in production, save to separate table)
    if "feedback" not in session:
        session["feedback"] = []
    session["feedback"].append(feedback)
    
    return {
        "message": "Thank you for your feedback!",
        "feedback_recorded": True
    }


@router.get("/chat/topics")
def get_available_topics(
    current_user: User = Depends(has_role(settings.ROLES))
):
    """
    GET /api/v1/chatbot/chat/topics
    Get all available topics the chatbot can help with.
    """
    topics = {
        "audit_phases": [
            {"id": "PLANNING", "name": "Audit Planning", "icon": "📋"},
            {"id": "RISK_ASSESSMENT", "name": "Risk Assessment", "icon": "⚠️"},
            {"id": "INTERNAL_CONTROLS", "name": "Internal Controls", "icon": "🔒"},
            {"id": "SUBSTANTIVE_TESTING", "name": "Substantive Testing", "icon": "🔍"},
            {"id": "COMPLETION", "name": "Audit Completion", "icon": "✅"}
        ],
        "permanent_file": [
            {"id": "PF_COMPANY_DETAILS", "name": "Company Details", "icon": "🏢"},
            {"id": "PF_CDD_KYC", "name": "KYC/AML", "icon": "🔐"},
            {"id": "PF_RELATED_PARTIES", "name": "Related Parties", "icon": "🔗"},
            {"id": "PF_ACCOUNTING_STANDARDS", "name": "Accounting Standards", "icon": "📚"},
            {"id": "PF_TAX_MATTERS", "name": "Tax Matters", "icon": "💰"},
            {"id": "PF_BANK_ACCOUNTS", "name": "Bank Accounts", "icon": "🏦"},
            {"id": "PF_LOAN_AGREEMENTS", "name": "Loan Agreements", "icon": "📄"}
        ],
        "regulatory_bodies": [
            {"id": "TRA", "name": "Tanzania Revenue Authority", "icon": "🏛️"},
            {"id": "BRELA", "name": "Business Registration (BRELA)", "icon": "📋"},
            {"id": "NBAA", "name": "National Board of Accountants", "icon": "👔"},
            {"id": "BOT", "name": "Bank of Tanzania", "icon": "🏦"}
        ],
        "standards": [
            {"id": "ISA", "name": "International Standards on Auditing", "icon": "📖"},
            {"id": "IFRS", "name": "IFRS Accounting Standards", "icon": "📊"},
            {"id": "IESBA", "name": "Ethics Code", "icon": "⚖️"},
            {"id": "ISQM", "name": "Quality Management", "icon": "✨"}
        ],
        "quick_references": list(QUICK_ANSWERS.keys())
    }
    
    return topics


@router.get("/chat/help")
def get_chatbot_help(
    current_user: User = Depends(has_role(settings.ROLES))
):
    """
    GET /api/v1/chatbot/chat/help
    Get help on how to use the chatbot.
    """
    return {
        "title": "IFS Celeritas Knowledge Assistant",
        "description": "I'm your AI-powered assistant for audit and accounting guidance.",
        "capabilities": [
            "Answer questions about audit procedures and methodology",
            "Explain professional standards (ISAs, IFRS, IESBA Code)",
            "Provide guidance on regulatory requirements (TRA, BRELA, NBAA)",
            "Suggest best practices and warn about common pitfalls",
            "Help with documentation requirements",
            "Provide quick references for technical topics"
        ],
        "example_questions": [
            "How do I calculate materiality?",
            "What are the going concern procedures?",
            "Explain ISA 240 fraud risk",
            "What are TRA requirements?",
            "How do I test internal controls?",
            "What is required in a representation letter?"
        ],
        "tips": [
            "Be specific in your questions for better answers",
            "You can ask follow-up questions in the same session",
            "Use the suggested actions to explore related topics",
            "Rate responses to help improve the assistant",
            "Check the sources provided for authoritative references"
        ]
    }
