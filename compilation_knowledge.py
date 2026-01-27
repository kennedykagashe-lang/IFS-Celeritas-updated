# compilation_knowledge.py - Compilation Knowledge Module with Chatbot Functionality
"""
Compilation Knowledge Module for IFS Celeritas
Provides step-by-step guidance through chatbot (text & voice)
Integrates with Tax Knowledge, Advisory Knowledge, and Audit Knowledge bases
"""

from datetime import datetime
from typing import List, Optional, Dict, Any
from fastapi import APIRouter, Depends, HTTPException, status, Query, WebSocket, WebSocketDisconnect
from sqlalchemy.orm import Session
from sqlalchemy import Column, String, Text, Integer, Boolean, DateTime, Float, JSON
from sqlalchemy.ext.declarative import declarative_base
from pydantic import BaseModel, Field
from enum import Enum
import json
import uuid

from database import Base, get_db
from models import User
from security import has_role

router = APIRouter()

# ==================== ENUMS ====================

class CompilationPhase(str, Enum):
    """Compilation process phases"""
    INITIAL_REVIEW = "initial_review"
    DATA_GATHERING = "data_gathering"
    ACCOUNTING_REVIEW = "accounting_review"
    COMPILATION_PROCEDURES = "compilation_procedures"
    QUALITY_CONTROL = "quality_control"
    DOCUMENTATION = "documentation"
    CLIENT_REVIEW = "client_review"
    FINAL_DELIVERY = "final_delivery"

class CompilationStep(str, Enum):
    """Detailed compilation steps"""
    # Initial Review
    INIT_ENGAGEMENT_REVIEW = "init_engagement_review"
    INIT_PRELIMINARY_ASSESSMENT = "init_preliminary_assessment"
    INIT_PROCEDURES_PLANNING = "init_procedures_planning"
    
    # Data Gathering
    DATA_SOURCE_IDENTIFICATION = "data_source_identification"
    DATA_COLLECTION = "data_collection"
    DATA_RECONCILIATION = "data_reconciliation"
    DATA_VALIDATION = "data_validation"
    
    # Accounting Review
    ACC_POLICY_REVIEW = "acc_policy_review"
    ACC_ESTIMATE_REVIEW = "acc_estimate_review"
    ACC_DISCLOSURE_REVIEW = "acc_disclosure_review"
    ACC_ADJUSTMENT_REVIEW = "acc_adjustment_review"
    
    # Compilation Procedures
    COMP_TRIAL_BALANCE = "comp_trial_balance"
    COMP_ADJUSTMENTS = "comp_adjustments"
    COMP_CONSOLIDATION = "comp_consolidation"
    COMP_STATEMENT_PREP = "comp_statement_prep"
    COMP_DISCLOSURE_PREP = "comp_disclosure_prep"
    
    # Quality Control
    QC_REVIEW = "qc_review"
    QC_COMPLIANCE = "qc_compliance"
    QC_STANDARDS = "qc_standards"
    
    # Documentation
    DOC_WORKPAPERS = "doc_workpapers"
    DOC_PROCEDURES = "doc_procedures"
    DOC_CONCLUSIONS = "doc_conclusions"
    
    # Client Review & Delivery
    CLIENT_PRESENTATION = "client_presentation"
    DELIVERY_CHECKLIST = "delivery_checklist"
    POST_DELIVERY = "post_delivery"

class CompilationCategory(str, Enum):
    """Categories of compilation knowledge"""
    PLANNING = "planning"
    DATA_MANAGEMENT = "data_management"
    ACCOUNTING_STANDARDS = "accounting_standards"
    COMPILATION_STANDARDS = "compilation_standards"
    QUALITY_ASSURANCE = "quality_assurance"
    DOCUMENTATION = "documentation"
    CLIENT_SERVICE = "client_service"

class InputMode(str, Enum):
    """Chat input mode"""
    TEXT = "text"
    VOICE = "voice"

# ==================== DATABASE MODELS ====================

class CompilationKnowledgeBase(Base):
    """Store compilation knowledge and procedures"""
    __tablename__ = "compilation_knowledge_base"
    
    knowledge_id = Column(String(50), primary_key=True, index=True)
    compilation_phase = Column(String(50), nullable=False)
    compilation_step = Column(String(100), nullable=False, index=True)
    title = Column(String(255), nullable=False)
    description = Column(Text, nullable=False)
    detailed_guidance = Column(Text)
    key_points = Column(JSON)
    common_pitfalls = Column(JSON)
    related_standards = Column(JSON)
    required_documentation = Column(JSON)
    estimated_hours = Column(Float)
    difficulty_level = Column(String(20))
    is_active = Column(Boolean, default=True)
    created_date = Column(DateTime, default=datetime.utcnow)
    updated_date = Column(DateTime, default=datetime.utcnow, onupdate=datetime.utcnow)

class CompilationChatMessage(Base):
    """Store chatbot conversations"""
    __tablename__ = "compilation_chat_messages"
    
    message_id = Column(String(50), primary_key=True, index=True)
    user_id = Column(Integer, nullable=False, index=True)
    engagement_id = Column(String(50), nullable=False, index=True)
    current_phase = Column(String(50), nullable=False)
    current_step = Column(String(100), nullable=False)
    user_message = Column(Text, nullable=False)
    input_type = Column(String(20))
    intent_detected = Column(String(50))
    chatbot_response = Column(Text, nullable=False)
    response_type = Column(String(50))
    is_helpful = Column(Boolean)
    created_date = Column(DateTime, default=datetime.utcnow)

class CompilationStepProgress(Base):
    """Track user progress through compilation steps"""
    __tablename__ = "compilation_step_progress"
    
    user_id = Column(Integer, primary_key=True)
    engagement_id = Column(String(50), primary_key=True)
    compilation_phase = Column(String(50), nullable=False, index=True)
    current_step = Column(String(100), nullable=False)
    steps_completed = Column(JSON)
    progress_percentage = Column(Integer, default=0)
    is_phase_complete = Column(Boolean, default=False)
    time_spent_minutes = Column(Integer, default=0)
    chat_interactions = Column(Integer, default=0)
    last_accessed = Column(DateTime)
    phase_started = Column(DateTime, default=datetime.utcnow)
    phase_completed = Column(DateTime)

class CompilationChatSession(Base):
    """Store chat session information"""
    __tablename__ = "compilation_chat_sessions"
    
    session_id = Column(String(100), primary_key=True, index=True)
    user_id = Column(Integer, nullable=False, index=True)
    engagement_id = Column(String(50), nullable=False, index=True)
    compilation_phase = Column(String(50), nullable=False)
    started_date = Column(DateTime, default=datetime.utcnow)
    last_activity = Column(DateTime, default=datetime.utcnow, onupdate=datetime.utcnow)
    message_count = Column(Integer, default=0)
    session_duration_minutes = Column(Integer, default=0)
    conversation_log = Column(JSON)
    session_status = Column(String(20))
    satisfaction_rating = Column(Integer)

# ==================== PYDANTIC MODELS ====================

class ChatMessageRequest(BaseModel):
    """Request model for chat messages"""
    engagement_id: str
    current_phase: CompilationPhase
    current_step: CompilationStep
    message: str = Field(..., min_length=1, max_length=2000)
    input_type: InputMode = InputMode.TEXT
    context: Optional[Dict[str, Any]] = None

class ChatMessageResponse(BaseModel):
    """Response model for chat messages"""
    message_id: str
    response: str
    response_type: str
    related_standards: Optional[List[str]] = None
    next_steps: Optional[List[str]] = None
    references: Optional[List[Dict[str, str]]] = None
    timestamp: datetime

class CompilationStepGuidanceRequest(BaseModel):
    """Request for guidance on compilation step"""
    engagement_id: str
    compilation_phase: CompilationPhase
    compilation_step: CompilationStep
    user_question: str = Field(..., min_length=5)

class CompilationStepGuidanceResponse(BaseModel):
    """Response with compilation step guidance"""
    step_id: str
    title: str
    description: str
    detailed_guidance: str
    key_points: List[str]
    common_pitfalls: List[str]
    required_documentation: List[str]
    related_standards: List[str]
    estimated_hours: float

# ==================== IFAC REFERENCE DOCUMENTATION ====================

IFAC_REFERENCES = {
    "compilation_guide": {
        "title": "IFAC SMP Guide to Compilation Engagements",
        "file": "IFAC-SMPC-Guide-to-Compilation-Engagements-UL.pdf",
        "path": r"App building\IFAC-SMPC-Guide-to-Compilation-Engagements-UL.pdf",
        "description": "Comprehensive guide for compilation engagement standards and procedures",
        "sections": [
            {
                "section": "1. Nature and Objectives",
                "content": "Defines compilation services and engagement objectives",
                "procedures": ["init_engagement_review", "init_preliminary_assessment"]
            },
            {
                "section": "2. Compilation Process",
                "content": "Details step-by-step compilation procedures",
                "procedures": ["data_collection", "data_reconciliation", "data_validation", 
                             "comp_trial_balance", "comp_adjustments", "comp_statement_prep"]
            },
            {
                "section": "3. Quality Control",
                "content": "Quality assurance and control requirements",
                "procedures": ["qc_review", "qc_compliance", "qc_standards"]
            },
            {
                "section": "4. Documentation",
                "content": "Documentation and workpaper requirements",
                "procedures": ["doc_workpapers", "doc_procedures", "doc_conclusions"]
            },
            {
                "section": "5. Professional Standards",
                "content": "Alignment with SSCS and other standards",
                "procedures": ["acc_policy_review", "acc_estimate_review", "acc_disclosure_review"]
            }
        ]
    },
    "review_guide": {
        "title": "IFAC SMP Guide to Review Engagements",
        "file": "IFAC-SMP-Guide-to-Review-Engagements_0.pdf",
        "path": r"App building\IFAC-SMP-Guide-to-Review-Engagements_0.pdf",
        "description": "Guide to review engagements (related to compilation quality control)",
        "sections": [
            {
                "section": "1. Review vs Compilation",
                "content": "Distinction between review and compilation services",
                "procedures": ["init_engagement_review", "init_preliminary_assessment"]
            },
            {
                "section": "2. Review Procedures",
                "content": "Analytical and inquiry procedures for review",
                "procedures": ["data_validation", "acc_policy_review", "acc_estimate_review"]
            },
            {
                "section": "3. Quality Indicators",
                "content": "Quality assurance indicators and metrics",
                "procedures": ["qc_review", "qc_compliance", "qc_standards"]
            },
            {
                "section": "4. Reporting",
                "content": "Review engagement reporting requirements",
                "procedures": ["client_presentation", "delivery_checklist", "post_delivery"]
            }
        ]
    }
}

# ==================== KNOWLEDGE BASE ====================

COMPILATION_KNOWLEDGE = {
    # Initial Review Phase
    "init_engagement_review": {
        "phase": CompilationPhase.INITIAL_REVIEW,
        "title": "Initial Engagement Review",
        "description": "Review engagement terms and assess compilation requirements",
        "objective": "Understand scope and requirements for compilation engagement",
        "procedures": [
            "Review engagement letter with client",
            "Identify financial reporting framework (IFRS, GAAP, etc.)",
            "Determine materiality threshold",
            "Understand client industry and operations",
            "Identify known accounting matters",
            "Assess preliminary risk factors",
            "Document engagement scope"
        ],
        "documentation": [
            "Engagement letter",
            "Client background memo",
            "Industry analysis summary",
            "Risk assessment worksheet"
        ],
        "standards": ["AS 1210", "SSCS 1"],
        "difficulty": "beginner",
        "hours": 3.0,
        "ifac_references": {
            "compilation_guide": ["1. Nature and Objectives"],
            "review_guide": ["1. Review vs Compilation"],
            "guidance": "IFAC SMP Guide establishes foundation for engagement understanding and planning"
        }
    },
    
    "init_preliminary_assessment": {
        "phase": CompilationPhase.INITIAL_REVIEW,
        "title": "Preliminary Assessment",
        "description": "Assess entity's accounting environment and controls",
        "objective": "Understand client's accounting systems and capabilities",
        "procedures": [
            "Meet with client management",
            "Understand entity structure",
            "Review accounting policies",
            "Assess IT systems used",
            "Identify key personnel",
            "Evaluate internal controls",
            "Document system limitations"
        ],
        "documentation": [
            "Management meeting notes",
            "Entity structure diagram",
            "System documentation",
            "Controls assessment"
        ],
        "standards": ["AS 1210", "SSCS 1"],
        "difficulty": "beginner",
        "hours": 4.0
    },
    
    "init_procedures_planning": {
        "phase": CompilationPhase.INITIAL_REVIEW,
        "title": "Compilation Procedures Planning",
        "description": "Develop compilation procedures plan and timeline",
        "objective": "Plan appropriate compilation procedures",
        "procedures": [
            "Identify required procedures",
            "Develop compilation program",
            "Create work schedule",
            "Assign responsibilities",
            "Set deadlines",
            "Plan quality control",
            "Brief engagement team"
        ],
        "documentation": [
            "Compilation program",
            "Work schedule",
            "Procedure assignment matrix",
            "Team brief notes"
        ],
        "standards": ["AS 1210", "SSCS 1"],
        "difficulty": "intermediate",
        "hours": 5.0
    },
    
    # Data Gathering Phase
    "data_source_identification": {
        "phase": CompilationPhase.DATA_GATHERING,
        "title": "Data Source Identification",
        "description": "Identify and document all required data sources",
        "objective": "Ensure all necessary data sources are identified",
        "procedures": [
            "List all required financial information",
            "Identify source systems",
            "Locate supporting documents",
            "Determine data collection methods",
            "Create data request list",
            "Schedule data delivery",
            "Document source locations"
        ],
        "documentation": [
            "Data request checklist",
            "Source documentation map",
            "System flow diagram",
            "Data collection schedule"
        ],
        "standards": ["SSCS 1", "SSCS 4"],
        "difficulty": "beginner",
        "hours": 3.0
    },
    
    "data_collection": {
        "phase": CompilationPhase.DATA_GATHERING,
        "title": "Data Collection",
        "description": "Collect and organize financial data from client",
        "objective": "Obtain all necessary financial information",
        "procedures": [
            "Request data from client",
            "Extract trial balances",
            "Collect general ledger detail",
            "Obtain subsidiary schedules",
            "Gather supporting documentation",
            "Verify data completeness",
            "Organize for analysis"
        ],
        "documentation": [
            "Data receipt log",
            "Trial balance",
            "GL detail schedules",
            "Supporting documents"
        ],
        "standards": ["SSCS 1", "SSCS 4"],
        "difficulty": "beginner",
        "hours": 4.0
    },
    
    "data_reconciliation": {
        "phase": CompilationPhase.DATA_GATHERING,
        "title": "Data Reconciliation",
        "description": "Reconcile data from different sources",
        "objective": "Ensure data consistency across sources",
        "procedures": [
            "Compare GL to trial balance",
            "Reconcile subledgers to GL",
            "Verify bank reconciliations",
            "Check cutoff transactions",
            "Investigate discrepancies",
            "Document reconciliations",
            "Obtain explanations"
        ],
        "documentation": [
            "Reconciliation schedules",
            "Variance analysis",
            "Exception reports",
            "Management explanations"
        ],
        "standards": ["SSCS 4"],
        "difficulty": "intermediate",
        "hours": 6.0
    },
    
    "data_validation": {
        "phase": CompilationPhase.DATA_GATHERING,
        "title": "Data Validation",
        "description": "Validate accuracy and completeness of data",
        "objective": "Ensure data quality for compilation",
        "procedures": [
            "Perform analytical procedures",
            "Test for reasonableness",
            "Verify calculations",
            "Check for completeness",
            "Validate format consistency",
            "Document data validation",
            "Flag anomalies for review"
        ],
        "documentation": [
            "Analytical procedure results",
            "Validation test results",
            "Exception log",
            "Data quality report"
        ],
        "standards": ["SSCS 4"],
        "difficulty": "intermediate",
        "hours": 5.0
    },
    
    # Accounting Review Phase
    "acc_policy_review": {
        "phase": CompilationPhase.ACCOUNTING_REVIEW,
        "title": "Accounting Policy Review",
        "description": "Review and assess accounting policies",
        "objective": "Ensure policies comply with applicable standards",
        "procedures": [
            "Identify all accounting policies",
            "Review policy documentation",
            "Compare to accounting standards",
            "Assess appropriateness",
            "Identify policy changes",
            "Document non-compliance",
            "Discuss with management"
        ],
        "documentation": [
            "Policy summary",
            "Compliance checklist",
            "Policy comparison matrix",
            "Policy review memo"
        ],
        "standards": ["IFRS", "GAAP", "SSCS 2"],
        "difficulty": "intermediate",
        "hours": 5.0
    },
    
    "acc_estimate_review": {
        "phase": CompilationPhase.ACCOUNTING_REVIEW,
        "title": "Accounting Estimate Review",
        "description": "Review and evaluate accounting estimates",
        "objective": "Assess reasonableness of estimates",
        "procedures": [
            "Identify estimates used",
            "Understand estimation process",
            "Review management assumptions",
            "Test data used",
            "Develop independent estimates",
            "Compare results",
            "Document findings"
        ],
        "documentation": [
            "Estimate summary",
            "Assumption documentation",
            "Test results",
            "Estimate evaluation memo"
        ],
        "standards": ["IFRS 21", "GAAP ASC 235"],
        "difficulty": "advanced",
        "hours": 8.0
    },
    
    "acc_disclosure_review": {
        "phase": CompilationPhase.ACCOUNTING_REVIEW,
        "title": "Disclosure Review",
        "description": "Review completeness of financial statement disclosures",
        "objective": "Ensure all required disclosures are present",
        "procedures": [
            "Review disclosure checklist",
            "Identify required disclosures",
            "Verify disclosure completeness",
            "Assess disclosure adequacy",
            "Check for consistency",
            "Review for clarity",
            "Identify missing disclosures"
        ],
        "documentation": [
            "Disclosure checklist",
            "Disclosure summary",
            "Exception report",
            "Review conclusions"
        ],
        "standards": ["IFRS", "GAAP", "SSCS 2"],
        "difficulty": "intermediate",
        "hours": 6.0
    },
    
    "acc_adjustment_review": {
        "phase": CompilationPhase.ACCOUNTING_REVIEW,
        "title": "Adjustments Review",
        "description": "Review and assess proposed adjustments",
        "objective": "Ensure adjustments are appropriate and necessary",
        "procedures": [
            "List proposed adjustments",
            "Assess appropriateness",
            "Review supporting documentation",
            "Evaluate impact",
            "Discuss with management",
            "Obtain approval",
            "Document rationale"
        ],
        "documentation": [
            "Adjustment summary",
            "Adjustment support",
            "Impact analysis",
            "Approval memo"
        ],
        "standards": ["IFRS", "GAAP"],
        "difficulty": "intermediate",
        "hours": 4.0
    },
    
    # Compilation Procedures Phase
    "comp_trial_balance": {
        "phase": CompilationPhase.COMPILATION_PROCEDURES,
        "title": "Trial Balance Preparation",
        "description": "Prepare and verify trial balance for compilation",
        "objective": "Ensure trial balance accuracy",
        "procedures": [
            "Extract GL balances",
            "Prepare trial balance",
            "Verify debits = credits",
            "Compare to GL reports",
            "Reconcile discrepancies",
            "Document any adjustments",
            "Obtain approval"
        ],
        "documentation": [
            "Trial balance workpaper",
            "GL reconciliation",
            "Variance analysis",
            "Review sign-off"
        ],
        "standards": ["SSCS 4"],
        "difficulty": "beginner",
        "hours": 3.0
    },
    
    "comp_adjustments": {
        "phase": CompilationPhase.COMPILATION_PROCEDURES,
        "title": "Recording Adjustments",
        "description": "Record necessary adjustments to financial information",
        "objective": "Adjust data to appropriate reporting basis",
        "procedures": [
            "Identify required adjustments",
            "Calculate adjustment amounts",
            "Prepare adjustment entries",
            "Verify mathematical accuracy",
            "Document adjustment rationale",
            "Obtain management approval",
            "Post adjustments to trial balance"
        ],
        "documentation": [
            "Adjustment schedule",
            "Adjustment entries",
            "Supporting calculations",
            "Approval documentation"
        ],
        "standards": ["SSCS 4"],
        "difficulty": "intermediate",
        "hours": 5.0
    },
    
    "comp_consolidation": {
        "phase": CompilationPhase.COMPILATION_PROCEDURES,
        "title": "Consolidation (if applicable)",
        "description": "Prepare consolidation adjustments for group compilation",
        "objective": "Consolidate group financial information",
        "procedures": [
            "Identify consolidation scope",
            "Eliminate intercompany items",
            "Consolidate subsidiaries",
            "Record goodwill",
            "Allocate non-controlling interests",
            "Verify consolidation",
            "Document conclusion"
        ],
        "documentation": [
            "Consolidation schedule",
            "Elimination entries",
            "Consolidation memo",
            "Review evidence"
        ],
        "standards": ["IFRS 10", "GAAP ASC 810", "SSCS 2"],
        "difficulty": "advanced",
        "hours": 10.0
    },
    
    "comp_statement_prep": {
        "phase": CompilationPhase.COMPILATION_PROCEDURES,
        "title": "Financial Statement Preparation",
        "description": "Prepare compiled financial statements",
        "objective": "Present financial position in compiled statements",
        "procedures": [
            "Prepare balance sheet",
            "Prepare income statement",
            "Prepare cash flow statement",
            "Prepare statement of equity",
            "Format statements",
            "Review for accuracy",
            "Verify cross-references"
        ],
        "documentation": [
            "Draft statements",
            "Formatting checklist",
            "Review workpaper",
            "Final statements"
        ],
        "standards": ["IFRS", "GAAP", "SSCS 4"],
        "difficulty": "intermediate",
        "hours": 6.0
    },
    
    "comp_disclosure_prep": {
        "phase": CompilationPhase.COMPILATION_PROCEDURES,
        "title": "Disclosure Preparation",
        "description": "Prepare notes to financial statements",
        "objective": "Provide complete note disclosures",
        "procedures": [
            "Prepare accounting policy notes",
            "Prepare detailed account notes",
            "Prepare segment disclosures",
            "Prepare related party notes",
            "Add statutory disclosures",
            "Review completeness",
            "Format disclosures"
        ],
        "documentation": [
            "Disclosure drafts",
            "Disclosure checklist",
            "Note cross-references",
            "Final disclosures"
        ],
        "standards": ["IFRS", "GAAP", "SSCS 2"],
        "difficulty": "intermediate",
        "hours": 7.0
    },
    
    # Quality Control Phase
    "qc_review": {
        "phase": CompilationPhase.QUALITY_CONTROL,
        "title": "Quality Control Review",
        "description": "Perform comprehensive quality control review",
        "objective": "Ensure compilation quality and completeness",
        "procedures": [
            "Review compilation program",
            "Check workpaper completion",
            "Verify evidence adequacy",
            "Review conclusions",
            "Test calculations",
            "Review compliance",
            "Document review findings"
        ],
        "documentation": [
            "QC review checklist",
            "Review findings memo",
            "Exception list",
            "Final approval"
        ],
        "standards": ["ISQM 1", "SSCS 1"],
        "difficulty": "advanced",
        "hours": 8.0
    },
    
    "qc_compliance": {
        "phase": CompilationPhase.QUALITY_CONTROL,
        "title": "Compliance Review",
        "description": "Verify compliance with applicable standards",
        "objective": "Ensure standards compliance",
        "procedures": [
            "Review applicable standards",
            "Check compliance checklist",
            "Verify independence",
            "Review ethical compliance",
            "Verify documentation",
            "Confirm compliance",
            "Document conclusion"
        ],
        "documentation": [
            "Compliance checklist",
            "Independence memo",
            "Standards verification",
            "Compliance conclusion"
        ],
        "standards": ["SSCS 1", "ISQM 1", "Code of Ethics"],
        "difficulty": "intermediate",
        "hours": 4.0
    },
    
    "qc_standards": {
        "phase": CompilationPhase.QUALITY_CONTROL,
        "title": "Standards Review",
        "description": "Verify financial statements comply with standards",
        "objective": "Ensure standard compliance",
        "procedures": [
            "Review accounting standards",
            "Check presentation compliance",
            "Verify classification",
            "Review disclosures",
            "Test calculations",
            "Verify cross-references",
            "Document findings"
        ],
        "documentation": [
            "Standards compliance checklist",
            "Review findings",
            "Corrections log",
            "Final verification"
        ],
        "standards": ["IFRS", "GAAP", "SSCS 2"],
        "difficulty": "advanced",
        "hours": 6.0
    },
    
    # Documentation Phase
    "doc_workpapers": {
        "phase": CompilationPhase.DOCUMENTATION,
        "title": "Workpaper Documentation",
        "description": "Ensure workpapers are complete and organized",
        "objective": "Maintain complete documentation trail",
        "procedures": [
            "Index all workpapers",
            "Document references",
            "Organize by phase",
            "Ensure sign-offs",
            "Review completeness",
            "Verify cross-references",
            "File appropriately"
        ],
        "documentation": [
            "Workpaper index",
            "Documentation checklist",
            "Cross-reference matrix",
            "Final file review"
        ],
        "standards": ["SSCS 1", "ISQM 1"],
        "difficulty": "beginner",
        "hours": 3.0
    },
    
    "doc_procedures": {
        "phase": CompilationPhase.DOCUMENTATION,
        "title": "Procedures Documentation",
        "description": "Document compilation procedures performed",
        "objective": "Record procedures and findings",
        "procedures": [
            "Document procedures performed",
            "Record findings",
            "Document evidence obtained",
            "Explain conclusions",
            "Note exceptions",
            "Record resolution",
            "Prepare summary"
        ],
        "documentation": [
            "Procedure memos",
            "Finding summaries",
            "Evidence documentation",
            "Conclusion summaries"
        ],
        "standards": ["SSCS 1", "ISQM 1"],
        "difficulty": "intermediate",
        "hours": 4.0
    },
    
    "doc_conclusions": {
        "phase": CompilationPhase.DOCUMENTATION,
        "title": "Compilation Conclusions",
        "description": "Document overall compilation conclusions",
        "objective": "Record final conclusions",
        "procedures": [
            "Summarize key findings",
            "Document conclusions",
            "Note any restrictions",
            "Explain any qualifications",
            "Prepare summary memo",
            "Obtain partner approval",
            "File conclusion"
        ],
        "documentation": [
            "Conclusion memo",
            "Summary of findings",
            "Any qualifications noted",
            "Approval sign-off"
        ],
        "standards": ["SSCS 1"],
        "difficulty": "intermediate",
        "hours": 3.0
    },
    
    # Client Review & Delivery Phase
    "client_presentation": {
        "phase": CompilationPhase.CLIENT_REVIEW,
        "title": "Client Presentation",
        "description": "Present compiled statements to client",
        "objective": "Obtain client approval of compiled statements",
        "procedures": [
            "Prepare presentation materials",
            "Schedule client meeting",
            "Present compiled statements",
            "Explain findings and adjustments",
            "Discuss any significant matters",
            "Obtain client approval",
            "Document client feedback"
        ],
        "documentation": [
            "Presentation materials",
            "Meeting attendance list",
            "Client approval memo",
            "Feedback documentation"
        ],
        "standards": ["SSCS 4"],
        "difficulty": "intermediate",
        "hours": 3.0
    },
    
    "delivery_checklist": {
        "phase": CompilationPhase.FINAL_DELIVERY,
        "title": "Delivery Checklist",
        "description": "Complete final delivery checklist",
        "objective": "Ensure all deliverables ready",
        "procedures": [
            "Complete delivery checklist",
            "Verify all documents ready",
            "Check statement formatting",
            "Verify signatures",
            "Package deliverables",
            "Prepare transmittal letter",
            "Plan delivery"
        ],
        "documentation": [
            "Delivery checklist",
            "Transmittal letter",
            "Statement copies",
            "Delivery log"
        ],
        "standards": ["SSCS 4"],
        "difficulty": "beginner",
        "hours": 2.0
    },
    
    "post_delivery": {
        "phase": CompilationPhase.FINAL_DELIVERY,
        "title": "Post-Delivery Follow-up",
        "description": "Follow up after delivery of compiled statements",
        "objective": "Ensure client satisfaction",
        "procedures": [
            "Confirm receipt",
            "Address any questions",
            "Provide clarifications",
            "Document changes made",
            "Close engagement file",
            "Gather client feedback",
            "Plan next engagement"
        ],
        "documentation": [
            "Follow-up memo",
            "Change log",
            "Client feedback",
            "File closure memo"
        ],
        "standards": ["SSCS 4"],
        "difficulty": "beginner",
        "hours": 2.0
    },
}

# ==================== CHATBOT CLASS ====================

class CompilationChatbot:
    """Chatbot for compilation guidance"""
    
    @staticmethod
    def get_phase_guidance(phase: CompilationPhase) -> Dict[str, Any]:
        """Get guidance for current phase"""
        phase_info = {
            CompilationPhase.INITIAL_REVIEW: {
                "title": "Initial Review",
                "description": "Review engagement terms and plan procedures",
                "key_tasks": [
                    "Review engagement letter",
                    "Assess accounting environment",
                    "Plan compilation procedures"
                ],
                "duration": "1-2 weeks"
            },
            CompilationPhase.DATA_GATHERING: {
                "title": "Data Gathering",
                "description": "Collect and organize financial data",
                "key_tasks": [
                    "Identify data sources",
                    "Collect financial information",
                    "Reconcile data",
                    "Validate completeness"
                ],
                "duration": "2-3 weeks"
            },
            CompilationPhase.ACCOUNTING_REVIEW: {
                "title": "Accounting Review",
                "description": "Review accounting policies and estimates",
                "key_tasks": [
                    "Review policies",
                    "Evaluate estimates",
                    "Review disclosures",
                    "Review adjustments"
                ],
                "duration": "1-2 weeks"
            },
            CompilationPhase.COMPILATION_PROCEDURES: {
                "title": "Compilation Procedures",
                "description": "Perform compilation and prepare statements",
                "key_tasks": [
                    "Prepare trial balance",
                    "Record adjustments",
                    "Consolidate if needed",
                    "Prepare statements and disclosures"
                ],
                "duration": "2-3 weeks"
            },
            CompilationPhase.QUALITY_CONTROL: {
                "title": "Quality Control",
                "description": "Review and verify compilation quality",
                "key_tasks": [
                    "Perform QC review",
                    "Verify compliance",
                    "Review standards compliance"
                ],
                "duration": "1 week"
            },
            CompilationPhase.DOCUMENTATION: {
                "title": "Documentation",
                "description": "Document procedures and conclusions",
                "key_tasks": [
                    "Document workpapers",
                    "Document procedures",
                    "Record conclusions"
                ],
                "duration": "1 week"
            },
            CompilationPhase.CLIENT_REVIEW: {
                "title": "Client Review",
                "description": "Present statements and obtain approval",
                "key_tasks": [
                    "Present to client",
                    "Address questions",
                    "Obtain approval"
                ],
                "duration": "1 week"
            },
            CompilationPhase.FINAL_DELIVERY: {
                "title": "Final Delivery",
                "description": "Deliver compiled statements and follow up",
                "key_tasks": [
                    "Complete delivery checklist",
                    "Deliver statements",
                    "Provide follow-up"
                ],
                "duration": "1 week"
            },
        }
        return phase_info.get(phase, {})
    
    @staticmethod
    def answer_question(question: str) -> Dict[str, Any]:
        """Answer compilation questions with references"""
        question_lower = question.lower()
        
        responses = {
            "compilation": {
                "response": "Compilation is the preparation of financial statements from financial information provided by an entity, without performing audit or review procedures. The compiled statements are presented according to applicable financial reporting frameworks.",
                "standards": ["SSCS 1", "SSCS 4"],
                "related": ["comp_statement_prep", "comp_disclosure_prep"]
            },
            "data": {
                "response": "Data gathering involves identifying all required financial information sources, collecting data from the client, reconciling data from different sources, and validating data accuracy and completeness before proceeding with compilation.",
                "standards": ["SSCS 1", "SSCS 4"],
                "related": ["data_source_identification", "data_collection", "data_reconciliation"]
            },
            "trial balance": {
                "response": "The trial balance is a key compilation document. Prepare it from the general ledger, verify debits equal credits, reconcile to GL reports, and use it as the basis for adjustments and financial statement preparation.",
                "standards": ["SSCS 4"],
                "related": ["comp_trial_balance"]
            },
            "adjustment": {
                "response": "Adjustments convert financial information from the client's records to the appropriate reporting basis. All adjustments must be supported, documented, and approved by management before posting to the trial balance.",
                "standards": ["SSCS 4"],
                "related": ["comp_adjustments", "acc_adjustment_review"]
            },
            "estimate": {
                "response": "Accounting estimates require special consideration in compilation. Review management's estimation process, test assumptions, develop independent estimates where appropriate, and assess reasonableness of amounts.",
                "standards": ["IFRS 21", "GAAP ASC 235"],
                "related": ["acc_estimate_review"]
            },
            "disclosure": {
                "response": "Disclosures are critical in compilation. Verify completeness against disclosure checklists, assess adequacy of explanations, ensure consistency with statements, and confirm all required disclosures are present.",
                "standards": ["IFRS", "GAAP", "SSCS 2"],
                "related": ["acc_disclosure_review", "comp_disclosure_prep"]
            },
            "quality control": {
                "response": "Quality control review ensures compilation quality and compliance. Perform comprehensive review of workpapers, verify evidence adequacy, test calculations, and confirm standards compliance before finalizing.",
                "standards": ["ISQM 1", "SSCS 1"],
                "related": ["qc_review", "qc_compliance", "qc_standards"]
            },
            "sscs": {
                "response": "SSCS refers to Standards for Standards for Compilation Services. SSCS 1 is the foundation standard. SSCS 2-4 address specific matters. Ensure familiarity with all applicable SSCS standards.",
                "standards": ["SSCS 1", "SSCS 2", "SSCS 4"],
                "related": []
            },
        }
        
        for keyword, response in responses.items():
            if keyword in question_lower:
                return response
        
        return {
            "response": "I can help with compilation procedures, data gathering, accounting reviews, quality control, documentation, and delivery. Please ask a specific compilation question.",
            "standards": [],
            "related": []
        }

# ==================== API ENDPOINTS ====================

@router.post("/chat/message", response_model=ChatMessageResponse)
def send_chat_message(
    request: ChatMessageRequest,
    db: Session = Depends(get_db),
    current_user: User = Depends(has_role(["Admin", "Manager", "Partner", "Senior Associate", "Associate"]))
):
    """Send message to compilation knowledge chatbot"""
    try:
        qa_response = CompilationChatbot.answer_question(request.message)
        response_text = qa_response.get("response", "")
        
        return ChatMessageResponse(
            message_id=f"msg_{uuid.uuid4().hex[:12].upper()}",
            response=response_text,
            response_type="guidance",
            related_standards=qa_response.get("standards", []),
            next_steps=qa_response.get("related", []),
            timestamp=datetime.utcnow()
        )
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"Error: {str(e)}")

@router.post("/step-guidance")
def get_step_guidance(
    request: CompilationStepGuidanceRequest,
    db: Session = Depends(get_db),
    current_user: User = Depends(has_role(["Admin", "Manager", "Partner", "Senior Associate"]))
):
    """Get detailed guidance for specific compilation step"""
    step_key = request.compilation_step.value
    
    if step_key not in COMPILATION_KNOWLEDGE:
        raise HTTPException(status_code=404, detail=f"Step not found: {step_key}")
    
    knowledge = COMPILATION_KNOWLEDGE[step_key]
    
    return {
        "step_id": step_key,
        "title": knowledge.get("title", ""),
        "description": knowledge.get("description", ""),
        "detailed_guidance": "\n".join(knowledge.get("procedures", [])),
        "key_points": knowledge.get("procedures", []),
        "common_pitfalls": knowledge.get("common_pitfalls", []),
        "required_documentation": knowledge.get("documentation", []),
        "related_standards": knowledge.get("standards", []),
        "estimated_hours": knowledge.get("hours", 0)
    }

@router.get("/all-procedures")
def list_all_procedures(
    phase: Optional[CompilationPhase] = None,
    db: Session = Depends(get_db),
    current_user: User = Depends(has_role(["Admin", "Manager", "Partner", "Senior Associate", "Associate"]))
):
    """List all compilation procedures"""
    procedures = {}
    
    for key, proc in COMPILATION_KNOWLEDGE.items():
        if phase is None or proc.get("phase") == phase:
            procedures[key] = {
                "title": proc.get("title", ""),
                "description": proc.get("description", ""),
                "difficulty": proc.get("difficulty", ""),
                "hours": proc.get("hours", 0),
                "phase": str(proc.get("phase", ""))
            }
    
    return {
        "count": len(procedures),
        "procedures": procedures,
        "timestamp": datetime.utcnow()
    }

@router.get("/compilation-phases")
def list_compilation_phases(
    db: Session = Depends(get_db),
    current_user: User = Depends(has_role(["Admin", "Manager", "Partner", "Senior Associate", "Associate"]))
):
    """Get all compilation phases with guidance"""
    phases = {}
    for phase in CompilationPhase:
        guidance = CompilationChatbot.get_phase_guidance(phase)
        phases[phase.value] = guidance
    
    return {
        "count": len(phases),
        "phases": phases,
        "timestamp": datetime.utcnow()
    }

@router.post("/search")
def search_knowledge_base(
    query: str,
    db: Session = Depends(get_db),
    current_user: User = Depends(has_role(["Admin", "Manager", "Partner", "Senior Associate"]))
):
    """Search compilation knowledge base"""
    results = []
    
    for key, proc in COMPILATION_KNOWLEDGE.items():
        if (query.lower() in proc.get("title", "").lower() or
            query.lower() in proc.get("description", "").lower()):
            results.append({
                "id": key,
                "title": proc.get("title", ""),
                "description": proc.get("description", ""),
                "difficulty": proc.get("difficulty", "")
            })
    
    return {
        "query": query,
        "results_count": len(results),
        "results": results,
        "timestamp": datetime.utcnow()
    }

@router.post("/chat/session/start")
def start_chat_session(
    engagement_id: str,
    compilation_phase: CompilationPhase,
    db: Session = Depends(get_db),
    current_user: User = Depends(has_role(["Admin", "Manager", "Partner", "Senior Associate", "Associate"]))
):
    """Start a new compilation chat session"""
    session_id = f"CMP-{uuid.uuid4().hex[:16].upper()}"
    
    return {
        "session_id": session_id,
        "engagement_id": engagement_id,
        "compilation_phase": compilation_phase.value,
        "started_date": datetime.utcnow(),
        "status": "active"
    }

@router.post("/chat/session/{session_id}/end")
def end_chat_session(
    session_id: str,
    satisfaction_rating: Optional[int] = None,
    db: Session = Depends(get_db),
    current_user: User = Depends(has_role(["Admin", "Manager", "Partner", "Senior Associate", "Associate"]))
):
    """End a chat session"""
    return {
        "status": "completed",
        "session_id": session_id,
        "rating": satisfaction_rating
    }

@router.get("/progress/{engagement_id}")
def get_compilation_progress(
    engagement_id: str,
    db: Session = Depends(get_db),
    current_user: User = Depends(has_role(["Admin", "Manager", "Partner", "Senior Associate"]))
):
    """Get user's progress through compilation phases"""
    return {
        "engagement_id": engagement_id,
        "compilation_phase": "initial_review",
        "progress_percentage": 0,
        "timestamp": datetime.utcnow()
    }

@router.post("/chat/feedback")
def submit_feedback(
    message_id: str,
    is_helpful: bool,
    db: Session = Depends(get_db),
    current_user: User = Depends(has_role(["Admin", "Manager", "Partner", "Senior Associate", "Associate"]))
):
    """Submit feedback on chatbot response"""
    return {
        "status": "recorded",
        "message_id": message_id,
        "helpful": is_helpful
    }

@router.get("/reference-materials")
def get_reference_materials(
    db: Session = Depends(get_db),
    current_user: User = Depends(has_role(["Admin", "Manager", "Partner", "Senior Associate"]))
):
    """Get references to Tax, Advisory, Audit knowledge bases and IFAC guides"""
    return {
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
        "ifac_guides": {
            "compilation": {
                "title": "IFAC SMP Guide to Compilation Engagements",
                "file": "IFAC-SMPC-Guide-to-Compilation-Engagements-UL.pdf",
                "path": r"App building\IFAC-SMPC-Guide-to-Compilation-Engagements-UL.pdf",
                "description": "Comprehensive guide for compilation engagement standards and procedures",
                "key_sections": [
                    "1. Nature and Objectives - Defines compilation services and engagement objectives",
                    "2. Compilation Process - Details step-by-step compilation procedures",
                    "3. Quality Control - Quality assurance and control requirements",
                    "4. Documentation - Documentation and workpaper requirements",
                    "5. Professional Standards - Alignment with SSCS and other standards"
                ],
                "coverage": "All compilation phases and procedures"
            },
            "review": {
                "title": "IFAC SMP Guide to Review Engagements",
                "file": "IFAC-SMP-Guide-to-Review-Engagements_0.pdf",
                "path": r"App building\IFAC-SMP-Guide-to-Review-Engagements_0.pdf",
                "description": "Guide to review engagements (related to compilation quality control)",
                "key_sections": [
                    "1. Review vs Compilation - Distinction between review and compilation services",
                    "2. Review Procedures - Analytical and inquiry procedures for review",
                    "3. Quality Indicators - Quality assurance indicators and metrics",
                    "4. Reporting - Review engagement reporting requirements"
                ],
                "coverage": "Quality control and analytical procedures"
            }
        },
        "timestamp": datetime.utcnow()
    }

@router.get("/ifac-guides-details")
def get_ifac_guides_details(
    db: Session = Depends(get_db),
    current_user: User = Depends(has_role(["Admin", "Manager", "Partner", "Senior Associate"]))
):
    """Get detailed information about IFAC guides and how to access them"""
    return {
        "ifac_compilation_guide": {
            "title": "IFAC SMP Guide to Compilation Engagements - Revised Guidance",
            "document_id": "IFAC-SMPC-Guide-to-Compilation-Engagements-UL",
            "published_by": "International Federation of Accountants (IFAC)",
            "type": "Small and Medium Practices (SMP) Guide",
            "file_location": r"App building\IFAC-SMPC-Guide-to-Compilation-Engagements-UL.pdf",
            "content_overview": [
                "Definition and objectives of compilation engagements",
                "Acceptance and continuance of engagements",
                "Understanding engagement terms and scope",
                "Planning compilation procedures",
                "Understanding the accounting environment",
                "Identifying required compilation procedures",
                "Data gathering and validation",
                "Accounting reviews and adjustments",
                "Financial statement compilation",
                "Quality control requirements",
                "Documentation and workpaper standards",
                "Engagement reporting and delivery"
            ],
            "applicability": "Essential reference for all 8 compilation phases",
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
        "ifac_review_guide": {
            "title": "IFAC SMP Guide to Review Engagements",
            "document_id": "IFAC-SMP-Guide-to-Review-Engagements",
            "published_by": "International Federation of Accountants (IFAC)",
            "type": "Small and Medium Practices (SMP) Guide",
            "file_location": r"App building\IFAC-SMP-Guide-to-Review-Engagements_0.pdf",
            "content_overview": [
                "Distinction between review and compilation",
                "Engagement acceptance and continuance",
                "Understanding the entity and environment",
                "Risk assessment in review engagements",
                "Analytical procedures and inquiry methods",
                "Evaluating audit evidence",
                "Addressing misstatements",
                "Quality control in review engagements",
                "Documentation requirements",
                "Review engagement reporting"
            ],
            "applicability": "Supplement for quality control and analytical procedures",
            "useful_for": [
                "Understanding review procedures for quality control",
                "Learning analytical procedures for data validation",
                "Establishing review quality indicators",
                "Preparing engagement communications"
            ]
        },
        "standards_alignment": {
            "sscs_standards": ["SSCS 1 (General Principles)", "SSCS 2 (Compilation of FS)", "SSCS 4 (Compilation for Small Entities)"],
            "audit_standards": ["ISA (International Standards on Auditing)", "GAAS (US Auditing Standards)"],
            "framework_standards": ["IFRS (International Standards)", "GAAP (US Standards)"]
        },
        "how_to_use_guides": [
            "1. Consult compilation guide during engagement planning",
            "2. Reference guide sections for each compilation phase",
            "3. Use review guide to enhance quality control procedures",
            "4. Check guide requirements when specific questions arise",
            "5. Document compliance with IFAC guidance in workpapers"
        ],
        "timestamp": datetime.utcnow()
    }

# ==================== WEBSOCKET ENDPOINT ====================

@router.websocket("/ws/{session_id}")
async def websocket_compilation_chat(
    websocket: WebSocket,
    session_id: str,
    db: Session = Depends(get_db)
):
    """Real-time chat via WebSocket"""
    try:
        await websocket.accept()
        
        while True:
            data = await websocket.receive_text()
            message_data = json.loads(data)
            
            question = message_data.get("message", "")
            
            qa_response = CompilationChatbot.answer_question(question)
            
            await websocket.send_json({
                "response": qa_response.get("response", ""),
                "standards": qa_response.get("standards", []),
                "related_steps": qa_response.get("related", []),
                "timestamp": datetime.utcnow().isoformat()
            })
            
    except WebSocketDisconnect:
        print(f"Client disconnected from compilation chat: {session_id}")
    except Exception as e:
        print(f"WebSocket error: {str(e)}")
        await websocket.close(code=1000)

print("[OK] Compilation Knowledge Module loaded successfully")
