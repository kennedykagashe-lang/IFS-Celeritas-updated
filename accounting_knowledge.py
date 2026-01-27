# accounting_knowledge.py - Accounting Knowledge Module with Chatbot Functionality
"""
Accounting Knowledge Module for IFS Celeritas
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

class AccountingPhase(str, Enum):
    """Accounting process phases"""
    FINANCIAL_STATEMENT_PREP = "financial_statement_prep"
    REVENUE_RECOGNITION = "revenue_recognition"
    EXPENSE_MANAGEMENT = "expense_management"
    ASSET_MANAGEMENT = "asset_management"
    LIABILITY_MANAGEMENT = "liability_management"
    EQUITY_MANAGEMENT = "equity_management"
    RECONCILIATION = "reconciliation"
    COMPLIANCE = "compliance"
    REPORTING = "reporting"
    AUDIT_PREP = "audit_prep"

class AccountingStep(str, Enum):
    """Detailed accounting steps"""
    # Financial Statement Preparation
    FS_CHART_OF_ACCOUNTS = "fs_chart_of_accounts"
    FS_TRIAL_BALANCE = "fs_trial_balance"
    FS_ADJUSTMENTS = "fs_adjustments"
    FS_CONSOLIDATION = "fs_consolidation"
    FS_STATEMENT_PREP = "fs_statement_prep"
    
    # Revenue Recognition
    REV_IDENTIFY_CONTRACTS = "rev_identify_contracts"
    REV_PERFORMANCE_OBLIGATIONS = "rev_performance_obligations"
    REV_TRANSACTION_PRICE = "rev_transaction_price"
    REV_RECOGNIZE_REVENUE = "rev_recognize_revenue"
    
    # Expense Management
    EXP_CLASSIFY_EXPENSES = "exp_classify_expenses"
    EXP_ACCRUALS = "exp_accruals"
    EXP_PROVISIONS = "exp_provisions"
    EXP_DEPRECIATION = "exp_depreciation"
    
    # Asset Management
    ASSET_CAPITALIZATION = "asset_capitalization"
    ASSET_VALUATION = "asset_valuation"
    ASSET_IMPAIRMENT = "asset_impairment"
    ASSET_DISPOSAL = "asset_disposal"
    
    # Liability & Equity
    LIA_RECOGNITION = "lia_recognition"
    LIA_MEASUREMENT = "lia_measurement"
    EQU_CAPITAL_TRANSACTIONS = "equ_capital_transactions"
    EQU_RETAINED_EARNINGS = "equ_retained_earnings"
    
    # Reconciliation & Compliance
    REC_BANK_RECONCILIATION = "rec_bank_reconciliation"
    REC_ACCOUNT_RECONCILIATION = "rec_account_reconciliation"
    COM_TAX_COMPLIANCE = "com_tax_compliance"
    COM_AUDIT_REQUIREMENTS = "com_audit_requirements"

class AccountingCategory(str, Enum):
    """Categories of accounting knowledge"""
    IFRS = "ifrs"
    GAAP = "gaap"
    LOCAL_STANDARDS = "local_standards"
    INTERNAL_CONTROLS = "internal_controls"
    TAX_ACCOUNTING = "tax_accounting"
    AUDIT_ACCOUNTING = "audit_accounting"
    FINANCIAL_ANALYSIS = "financial_analysis"
    MANAGEMENT_ACCOUNTING = "management_accounting"

class InputMode(str, Enum):
    """Chat input mode"""
    TEXT = "text"
    VOICE = "voice"

# ==================== DATABASE MODELS ====================

class AccountingKnowledgeBase(Base):
    """Store accounting knowledge and procedures"""
    __tablename__ = "accounting_knowledge_base"
    
    knowledge_id = Column(String(50), primary_key=True, index=True)
    accounting_phase = Column(String(50), nullable=False)
    accounting_step = Column(String(100), nullable=False, index=True)
    title = Column(String(255), nullable=False)
    description = Column(Text, nullable=False)
    detailed_guidance = Column(Text)
    key_points = Column(JSON)
    common_mistakes = Column(JSON)
    related_standards = Column(JSON)
    required_documentation = Column(JSON)
    estimated_hours = Column(Float)
    difficulty_level = Column(String(20))
    is_active = Column(Boolean, default=True)
    created_date = Column(DateTime, default=datetime.utcnow)
    updated_date = Column(DateTime, default=datetime.utcnow, onupdate=datetime.utcnow)

class AccountingChatMessage(Base):
    """Store chatbot conversations"""
    __tablename__ = "accounting_chat_messages"
    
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

class AccountingStepProgress(Base):
    """Track user progress through accounting steps"""
    __tablename__ = "accounting_step_progress"
    
    user_id = Column(Integer, primary_key=True)
    engagement_id = Column(String(50), primary_key=True)
    accounting_phase = Column(String(50), nullable=False, index=True)
    current_step = Column(String(100), nullable=False)
    steps_completed = Column(JSON)
    progress_percentage = Column(Integer, default=0)
    is_phase_complete = Column(Boolean, default=False)
    time_spent_minutes = Column(Integer, default=0)
    chat_interactions = Column(Integer, default=0)
    last_accessed = Column(DateTime)
    phase_started = Column(DateTime, default=datetime.utcnow)
    phase_completed = Column(DateTime)

class AccountingChatSession(Base):
    """Store chat session information"""
    __tablename__ = "accounting_chat_sessions"
    
    session_id = Column(String(100), primary_key=True, index=True)
    user_id = Column(Integer, nullable=False, index=True)
    engagement_id = Column(String(50), nullable=False, index=True)
    accounting_phase = Column(String(50), nullable=False)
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
    current_phase: AccountingPhase
    current_step: AccountingStep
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

class AccountingStepGuidanceRequest(BaseModel):
    """Request for guidance on accounting step"""
    engagement_id: str
    accounting_phase: AccountingPhase
    accounting_step: AccountingStep
    user_question: str = Field(..., min_length=5)

class AccountingStepGuidanceResponse(BaseModel):
    """Response with accounting step guidance"""
    step_id: str
    title: str
    description: str
    detailed_guidance: str
    key_points: List[str]
    common_mistakes: List[str]
    required_documentation: List[str]
    related_standards: List[str]
    estimated_hours: float

# ==================== KNOWLEDGE BASE ====================

ACCOUNTING_KNOWLEDGE = {
    # Financial Statement Preparation
    "fs_chart_of_accounts": {
        "phase": AccountingPhase.FINANCIAL_STATEMENT_PREP,
        "title": "Chart of Accounts Setup",
        "description": "Establish and maintain a comprehensive chart of accounts",
        "objective": "Create proper account structure for financial recording",
        "procedures": [
            "Identify account categories (assets, liabilities, equity, revenue, expenses)",
            "Assign account numbers/codes",
            "Define account descriptions and nature",
            "Classify by financial statement line items",
            "Document account usage policies"
        ],
        "documentation": [
            "Chart of Accounts document",
            "Account classification matrix",
            "Account usage guidelines"
        ],
        "standards": ["IFRS", "GAAP", "Local Standards"],
        "difficulty": "beginner",
        "hours": 4.0
    },
    
    "fs_trial_balance": {
        "phase": AccountingPhase.FINANCIAL_STATEMENT_PREP,
        "title": "Trial Balance Preparation",
        "description": "Prepare trial balance to verify account balances",
        "objective": "Ensure general ledger is in balance",
        "procedures": [
            "Extract all account balances from general ledger",
            "List debit and credit balances separately",
            "Total debit and credit columns",
            "Verify total debits equal total credits",
            "Investigate any imbalances",
            "Document reconciliation adjustments"
        ],
        "documentation": [
            "Trial balance workpaper",
            "Reconciliation adjustments",
            "Balance verification"
        ],
        "standards": ["IFRS", "GAAP"],
        "difficulty": "beginner",
        "hours": 3.0
    },
    
    "fs_adjustments": {
        "phase": AccountingPhase.FINANCIAL_STATEMENT_PREP,
        "title": "Recording Adjustment Entries",
        "description": "Record period-end adjustment entries",
        "objective": "Ensure proper revenue and expense recognition",
        "procedures": [
            "Identify accruals and deferrals",
            "Calculate adjustment amounts",
            "Record depreciation and amortization",
            "Accrue expenses and revenues",
            "Reverse prior period accruals if applicable",
            "Prepare adjustment entry journal"
        ],
        "documentation": [
            "Adjustment entry sheet",
            "Accrual calculations",
            "Supporting schedules"
        ],
        "standards": ["IFRS 18", "GAAP"],
        "difficulty": "intermediate",
        "hours": 8.0
    },
    
    "fs_consolidation": {
        "phase": AccountingPhase.FINANCIAL_STATEMENT_PREP,
        "title": "Consolidation of Financial Statements",
        "description": "Consolidate subsidiary and parent company statements",
        "objective": "Present group financial position",
        "procedures": [
            "Identify consolidation scope",
            "Adjust for intercompany transactions",
            "Eliminate intercompany balances",
            "Recognize goodwill and fair value adjustments",
            "Allocate non-controlling interests",
            "Prepare consolidated statements"
        ],
        "documentation": [
            "Consolidation workpapers",
            "Intercompany transaction schedule",
            "Goodwill reconciliation"
        ],
        "standards": ["IFRS 10", "GAAP ASC 810"],
        "difficulty": "advanced",
        "hours": 16.0
    },
    
    "fs_statement_prep": {
        "phase": AccountingPhase.FINANCIAL_STATEMENT_PREP,
        "title": "Financial Statement Preparation",
        "description": "Prepare complete financial statements",
        "objective": "Present financial position, performance, and cash flows",
        "procedures": [
            "Prepare balance sheet",
            "Prepare income statement",
            "Prepare statement of cash flows",
            "Prepare statement of changes in equity",
            "Prepare note disclosures",
            "Review for completeness and accuracy"
        ],
        "documentation": [
            "Balance sheet",
            "Income statement",
            "Cash flow statement",
            "Statement of equity changes",
            "Notes to financial statements"
        ],
        "standards": ["IFRS", "GAAP"],
        "difficulty": "advanced",
        "hours": 20.0
    },
    
    # Revenue Recognition
    "rev_identify_contracts": {
        "phase": AccountingPhase.REVENUE_RECOGNITION,
        "title": "Identifying Revenue Contracts",
        "description": "Identify and document revenue contracts",
        "objective": "Properly classify contracts subject to revenue standards",
        "procedures": [
            "Identify all revenue-generating transactions",
            "Determine contract scope",
            "Review contract terms and conditions",
            "Identify modifications and amendments",
            "Document contract nature and value",
            "Assess contract accounting treatment"
        ],
        "documentation": [
            "Revenue contract register",
            "Contract terms summary",
            "Accounting treatment memo"
        ],
        "standards": ["IFRS 15", "GAAP ASC 606"],
        "difficulty": "intermediate",
        "hours": 6.0
    },
    
    "rev_performance_obligations": {
        "phase": AccountingPhase.REVENUE_RECOGNITION,
        "title": "Identifying Performance Obligations",
        "description": "Identify distinct performance obligations in contracts",
        "objective": "Determine revenue recognition timing",
        "procedures": [
            "Identify promised goods or services",
            "Determine if services are distinct",
            "Evaluate whether customer can benefit separately",
            "Consider practical ability to separate",
            "Document performance obligation analysis",
            "Set up revenue recognition schedule"
        ],
        "documentation": [
            "Performance obligation analysis",
            "Distinctiveness assessment",
            "Revenue recognition schedule"
        ],
        "standards": ["IFRS 15", "GAAP ASC 606"],
        "difficulty": "advanced",
        "hours": 10.0
    },
    
    "rev_transaction_price": {
        "phase": AccountingPhase.REVENUE_RECOGNITION,
        "title": "Determining Transaction Price",
        "description": "Calculate transaction price including variable consideration",
        "objective": "Establish correct revenue amount",
        "procedures": [
            "Identify fixed consideration",
            "Evaluate variable consideration (discounts, rebates, refunds)",
            "Apply constraint to variable consideration",
            "Adjust for time value of money if applicable",
            "Consider non-cash consideration",
            "Document transaction price calculation"
        ],
        "documentation": [
            "Transaction price calculation",
            "Variable consideration analysis",
            "Supporting schedules"
        ],
        "standards": ["IFRS 15", "GAAP ASC 606"],
        "difficulty": "advanced",
        "hours": 8.0
    },
    
    "rev_recognize_revenue": {
        "phase": AccountingPhase.REVENUE_RECOGNITION,
        "title": "Recognizing Revenue",
        "description": "Record revenue as performance obligations are satisfied",
        "objective": "Properly time revenue recognition",
        "procedures": [
            "Determine when performance obligations are satisfied",
            "Evaluate control transfer for goods",
            "Assess contract completion for services",
            "Record revenue when satisfied",
            "Update contract assets/liabilities",
            "Prepare revenue schedule"
        ],
        "documentation": [
            "Revenue recognition entries",
            "Contract asset/liability schedule",
            "Revenue by contract listing"
        ],
        "standards": ["IFRS 15", "GAAP ASC 606"],
        "difficulty": "advanced",
        "hours": 12.0
    },
    
    # Expense Management
    "exp_classify_expenses": {
        "phase": AccountingPhase.EXPENSE_MANAGEMENT,
        "title": "Expense Classification",
        "description": "Properly classify expenses to categories",
        "objective": "Ensure correct expense reporting",
        "procedures": [
            "Review transaction nature",
            "Assign to correct expense category",
            "Consider capitalization vs. expense",
            "Classify by department if applicable",
            "Review for proper authorization",
            "Update expense records"
        ],
        "documentation": [
            "Expense classification matrix",
            "Transaction review notes",
            "Classification summary"
        ],
        "standards": ["IFRS", "GAAP"],
        "difficulty": "beginner",
        "hours": 3.0
    },
    
    "exp_accruals": {
        "phase": AccountingPhase.EXPENSE_MANAGEMENT,
        "title": "Recording Expense Accruals",
        "description": "Accrue expenses not yet invoiced",
        "objective": "Ensure complete period expense recognition",
        "procedures": [
            "Identify accrual candidates",
            "Estimate accrual amounts",
            "Obtain supporting documentation",
            "Calculate accruals",
            "Record accrual entries",
            "Reverse in following period"
        ],
        "documentation": [
            "Accrual schedule",
            "Accrual calculations",
            "Estimate support"
        ],
        "standards": ["IFRS 18", "GAAP"],
        "difficulty": "intermediate",
        "hours": 6.0
    },
    
    "exp_provisions": {
        "phase": AccountingPhase.EXPENSE_MANAGEMENT,
        "title": "Recording Provisions",
        "description": "Record provisions for uncertain liabilities",
        "objective": "Recognize probable future obligations",
        "procedures": [
            "Identify probable obligations",
            "Estimate liability amount",
            "Assess measurement certainty",
            "Determine timing of outflow",
            "Record provision entry",
            "Disclose in notes"
        ],
        "documentation": [
            "Provision analysis memo",
            "Liability estimate",
            "Support for estimates"
        ],
        "standards": ["IFRS 37", "GAAP ASC 450"],
        "difficulty": "advanced",
        "hours": 8.0
    },
    
    "exp_depreciation": {
        "phase": AccountingPhase.EXPENSE_MANAGEMENT,
        "title": "Recording Depreciation and Amortization",
        "description": "Calculate and record depreciation/amortization",
        "objective": "Properly allocate asset costs",
        "procedures": [
            "Identify depreciable assets",
            "Review useful life estimates",
            "Select depreciation method",
            "Calculate depreciation",
            "Record depreciation entry",
            "Update accumulated depreciation"
        ],
        "documentation": [
            "Depreciation schedule",
            "Asset register",
            "Depreciation policy"
        ],
        "standards": ["IFRS 16", "GAAP"],
        "difficulty": "intermediate",
        "hours": 5.0
    },
    
    # Asset Management
    "asset_capitalization": {
        "phase": AccountingPhase.ASSET_MANAGEMENT,
        "title": "Asset Capitalization Decision",
        "description": "Determine whether to capitalize or expense",
        "objective": "Correct balance sheet asset recording",
        "procedures": [
            "Review purchase details",
            "Apply capitalization threshold",
            "Assess asset characteristics",
            "Review company policy",
            "Document decision",
            "Record appropriately"
        ],
        "documentation": [
            "Capitalization analysis",
            "Policy documentation",
            "Decision memo"
        ],
        "standards": ["IFRS 16", "GAAP ASC 360"],
        "difficulty": "intermediate",
        "hours": 4.0
    },
    
    "asset_valuation": {
        "phase": AccountingPhase.ASSET_MANAGEMENT,
        "title": "Asset Valuation Methods",
        "description": "Value assets at acquisition and subsequent measurement",
        "objective": "Establish proper asset values",
        "procedures": [
            "Identify valuation approach",
            "Determine acquisition cost",
            "Consider fair value measurements",
            "Apply cost vs. revaluation model",
            "Document valuation",
            "Record in asset register"
        ],
        "documentation": [
            "Valuation analysis",
            "Acquisition cost support",
            "Valuation summary"
        ],
        "standards": ["IFRS 13", "GAAP ASC 820"],
        "difficulty": "advanced",
        "hours": 10.0
    },
    
    "asset_impairment": {
        "phase": AccountingPhase.ASSET_MANAGEMENT,
        "title": "Asset Impairment Testing",
        "description": "Test assets for impairment",
        "objective": "Ensure asset values are recoverable",
        "procedures": [
            "Identify impairment indicators",
            "Perform impairment test",
            "Calculate recoverable amount",
            "Compare to carrying amount",
            "Record impairment loss if needed",
            "Disclose in notes"
        ],
        "documentation": [
            "Impairment test workpaper",
            "Recoverable amount calculation",
            "Indicator analysis"
        ],
        "standards": ["IFRS 36", "GAAP ASC 360"],
        "difficulty": "advanced",
        "hours": 12.0
    },
    
    "asset_disposal": {
        "phase": AccountingPhase.ASSET_MANAGEMENT,
        "title": "Asset Disposal",
        "description": "Record asset disposal or retirement",
        "objective": "Remove disposed assets from records",
        "procedures": [
            "Identify disposed asset",
            "Calculate carrying amount",
            "Determine sale price or salvage value",
            "Calculate gain/loss",
            "Remove from asset register",
            "Record disposal entry"
        ],
        "documentation": [
            "Disposal notice",
            "Gain/loss calculation",
            "Asset removal documentation"
        ],
        "standards": ["IFRS 16", "GAAP ASC 360"],
        "difficulty": "intermediate",
        "hours": 3.0
    },
    
    # Reconciliation
    "rec_bank_reconciliation": {
        "phase": AccountingPhase.RECONCILIATION,
        "title": "Bank Reconciliation",
        "description": "Reconcile bank account to general ledger",
        "objective": "Identify and resolve reconciling items",
        "procedures": [
            "Obtain bank statement",
            "List outstanding checks",
            "Identify deposits in transit",
            "Account for bank charges and credits",
            "Adjust GL for reconciling items",
            "Verify reconciliation"
        ],
        "documentation": [
            "Bank reconciliation schedule",
            "Outstanding check list",
            "Adjustment summary"
        ],
        "standards": ["IFRS", "GAAP"],
        "difficulty": "beginner",
        "hours": 2.0
    },
    
    "rec_account_reconciliation": {
        "phase": AccountingPhase.RECONCILIATION,
        "title": "Account Reconciliation",
        "description": "Reconcile general ledger accounts to supporting schedules",
        "objective": "Ensure account balances are accurate",
        "procedures": [
            "Select account to reconcile",
            "Obtain subledger or supporting schedule",
            "Compare amounts",
            "Investigate differences",
            "Record reconciling adjustments",
            "Document reconciliation"
        ],
        "documentation": [
            "Account reconciliation schedule",
            "Exception log",
            "Reconciliation memo"
        ],
        "standards": ["IFRS", "GAAP"],
        "difficulty": "intermediate",
        "hours": 3.0
    },
    
    # Compliance
    "com_tax_compliance": {
        "phase": AccountingPhase.COMPLIANCE,
        "title": "Tax Compliance Accounting",
        "description": "Ensure accounting supports tax compliance",
        "objective": "Prepare for tax filing and audit",
        "procedures": [
            "Review tax accounting policies",
            "Identify book-tax differences",
            "Document permanent differences",
            "Calculate deferred tax",
            "Prepare tax reconciliation",
            "Disclose in notes"
        ],
        "documentation": [
            "Tax accounting memo",
            "Book-tax difference schedule",
            "Deferred tax calculation"
        ],
        "standards": ["IFRS 12", "GAAP ASC 740"],
        "difficulty": "advanced",
        "hours": 8.0
    },
    
    "com_audit_requirements": {
        "phase": AccountingPhase.COMPLIANCE,
        "title": "Audit Requirement Compliance",
        "description": "Ensure accounting records meet audit requirements",
        "objective": "Facilitate smooth audit process",
        "procedures": [
            "Review audit requirements",
            "Ensure proper documentation",
            "Organize workpapers",
            "Maintain audit trail",
            "Prepare schedules and analyses",
            "Respond to audit requests"
        ],
        "documentation": [
            "Audit preparation checklist",
            "Supporting schedules",
            "Reconciliation workpapers"
        ],
        "standards": ["ISA", "GAAS"],
        "difficulty": "intermediate",
        "hours": 6.0
    },
}

# ==================== CHATBOT CLASS ====================

class AccountingChatbot:
    """Chatbot for accounting guidance"""
    
    @staticmethod
    def get_phase_guidance(phase: AccountingPhase) -> Dict[str, Any]:
        """Get guidance for current phase"""
        phase_info = {
            AccountingPhase.FINANCIAL_STATEMENT_PREP: {
                "title": "Financial Statement Preparation",
                "description": "Prepare complete and accurate financial statements",
                "key_tasks": [
                    "Establish chart of accounts",
                    "Prepare trial balance",
                    "Record adjustments",
                    "Consolidate if needed",
                    "Prepare statements"
                ],
                "duration": "2-3 weeks"
            },
            AccountingPhase.REVENUE_RECOGNITION: {
                "title": "Revenue Recognition",
                "description": "Properly recognize revenue per IFRS 15 / ASC 606",
                "key_tasks": [
                    "Identify revenue contracts",
                    "Determine performance obligations",
                    "Calculate transaction prices",
                    "Recognize revenue appropriately"
                ],
                "duration": "1-2 weeks"
            },
            AccountingPhase.EXPENSE_MANAGEMENT: {
                "title": "Expense Management",
                "description": "Classify and record all period expenses",
                "key_tasks": [
                    "Classify expenses properly",
                    "Record accruals",
                    "Set up provisions",
                    "Calculate depreciation"
                ],
                "duration": "1 week"
            },
            AccountingPhase.ASSET_MANAGEMENT: {
                "title": "Asset Management",
                "description": "Manage asset acquisition, valuation, and disposal",
                "key_tasks": [
                    "Make capitalization decisions",
                    "Value assets properly",
                    "Test for impairment",
                    "Record disposals"
                ],
                "duration": "1-2 weeks"
            },
            AccountingPhase.LIABILITY_MANAGEMENT: {
                "title": "Liability Management",
                "description": "Record and measure liabilities",
                "key_tasks": [
                    "Recognize liabilities",
                    "Measure accurately",
                    "Update provisions",
                    "Disclose properly"
                ],
                "duration": "1 week"
            },
            AccountingPhase.RECONCILIATION: {
                "title": "Reconciliation",
                "description": "Reconcile accounts and resolve differences",
                "key_tasks": [
                    "Reconcile bank accounts",
                    "Reconcile GL accounts",
                    "Investigate differences",
                    "Document resolutions"
                ],
                "duration": "1 week"
            },
            AccountingPhase.COMPLIANCE: {
                "title": "Compliance",
                "description": "Ensure accounting meets regulatory requirements",
                "key_tasks": [
                    "Verify tax compliance",
                    "Meet audit requirements",
                    "Document standards",
                    "Prepare disclosures"
                ],
                "duration": "1 week"
            },
        }
        return phase_info.get(phase, {})
    
    @staticmethod
    def answer_question(question: str) -> Dict[str, Any]:
        """Answer accounting questions with references"""
        question_lower = question.lower()
        
        responses = {
            "revenue": {
                "response": "Revenue should be recognized when control of goods/services transfers to customer. Under IFRS 15 and ASC 606, use the 5-step model: identify contracts, performance obligations, transaction price, allocation, and recognition.",
                "standards": ["IFRS 15", "ASC 606"],
                "related": ["rev_identify_contracts", "rev_performance_obligations", "rev_transaction_price"]
            },
            "expense": {
                "response": "Expenses should be recognized when they are incurred. Record accruals for expenses not yet invoiced to ensure proper period matching.",
                "standards": ["IFRS 18", "ASC 905"],
                "related": ["exp_classify_expenses", "exp_accruals"]
            },
            "depreciation": {
                "response": "Depreciation allocates asset cost over useful life. Consider cost, salvage value, useful life, and depreciation method (straight-line, declining balance, units of production).",
                "standards": ["IFRS 16", "ASC 360"],
                "related": ["exp_depreciation", "asset_valuation"]
            },
            "asset": {
                "response": "Capitalize as asset if: probable future benefits, reliable measurement, likely to generate economic benefits. Otherwise, expense immediately.",
                "standards": ["IFRS 16", "ASC 360"],
                "related": ["asset_capitalization", "asset_valuation", "asset_impairment"]
            },
            "journal entry": {
                "response": "Journal entries record transactions with debits and credits. Use double-entry bookkeeping: debits on left, credits on right. Debits = Credits.",
                "standards": ["Accounting Fundamentals"],
                "related": ["fs_adjustments"]
            },
            "ifrs": {
                "response": "IFRS (International Financial Reporting Standards) are globally applied. Key standards: IFRS 15 (Revenue), IFRS 16 (Leases), IFRS 9 (Instruments), IFRS 13 (Fair Value).",
                "standards": ["IFRS"],
                "related": []
            },
            "gaap": {
                "response": "GAAP (US Generally Accepted Accounting Principles) are used in US financial reporting. Covers similar areas to IFRS with some differences in classification and measurement.",
                "standards": ["US GAAP"],
                "related": []
            },
        }
        
        for keyword, response in responses.items():
            if keyword in question_lower:
                return response
        
        return {
            "response": "I can help with revenue recognition, expense management, asset accounting, depreciation, journal entries, IFRS/GAAP standards, and more. Please ask a specific accounting question.",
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
    """Send message to accounting knowledge chatbot"""
    try:
        # Get chatbot response
        qa_response = AccountingChatbot.answer_question(request.message)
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
    request: AccountingStepGuidanceRequest,
    db: Session = Depends(get_db),
    current_user: User = Depends(has_role(["Admin", "Manager", "Partner", "Senior Associate"]))
):
    """Get detailed guidance for specific accounting step"""
    step_key = request.accounting_step.value
    
    if step_key not in ACCOUNTING_KNOWLEDGE:
        raise HTTPException(status_code=404, detail=f"Step not found: {step_key}")
    
    knowledge = ACCOUNTING_KNOWLEDGE[step_key]
    
    return {
        "step_id": step_key,
        "title": knowledge.get("title", ""),
        "description": knowledge.get("description", ""),
        "detailed_guidance": "\n".join(knowledge.get("procedures", [])),
        "key_points": knowledge.get("procedures", []),
        "common_mistakes": knowledge.get("common_mistakes", []),
        "required_documentation": knowledge.get("documentation", []),
        "related_standards": knowledge.get("standards", []),
        "estimated_hours": knowledge.get("hours", 0)
    }

@router.get("/all-procedures")
def list_all_procedures(
    phase: Optional[AccountingPhase] = None,
    db: Session = Depends(get_db),
    current_user: User = Depends(has_role(["Admin", "Manager", "Partner", "Senior Associate", "Associate"]))
):
    """List all accounting procedures"""
    procedures = {}
    
    for key, proc in ACCOUNTING_KNOWLEDGE.items():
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

@router.get("/accounting-phases")
def list_accounting_phases(
    db: Session = Depends(get_db),
    current_user: User = Depends(has_role(["Admin", "Manager", "Partner", "Senior Associate", "Associate"]))
):
    """Get all accounting phases with guidance"""
    phases = {}
    for phase in AccountingPhase:
        guidance = AccountingChatbot.get_phase_guidance(phase)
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
    """Search accounting knowledge base"""
    results = []
    
    for key, proc in ACCOUNTING_KNOWLEDGE.items():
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
    accounting_phase: AccountingPhase,
    db: Session = Depends(get_db),
    current_user: User = Depends(has_role(["Admin", "Manager", "Partner", "Senior Associate", "Associate"]))
):
    """Start a new accounting chat session"""
    session_id = f"ACC-{uuid.uuid4().hex[:16].upper()}"
    
    return {
        "session_id": session_id,
        "engagement_id": engagement_id,
        "accounting_phase": accounting_phase.value,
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
def get_accounting_progress(
    engagement_id: str,
    db: Session = Depends(get_db),
    current_user: User = Depends(has_role(["Admin", "Manager", "Partner", "Senior Associate"]))
):
    """Get user's progress through accounting phases"""
    return {
        "engagement_id": engagement_id,
        "accounting_phase": "financial_statement_prep",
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
    """Get references to Tax, Advisory, and Audit knowledge bases"""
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
        "timestamp": datetime.utcnow()
    }

# ==================== WEBSOCKET ENDPOINT ====================

@router.websocket("/ws/{session_id}")
async def websocket_accounting_chat(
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
            
            # Get response
            qa_response = AccountingChatbot.answer_question(question)
            
            await websocket.send_json({
                "response": qa_response.get("response", ""),
                "standards": qa_response.get("standards", []),
                "related_steps": qa_response.get("related", []),
                "timestamp": datetime.utcnow().isoformat()
            })
            
    except WebSocketDisconnect:
        print(f"Client disconnected from accounting chat: {session_id}")
    except Exception as e:
        print(f"WebSocket error: {str(e)}")
        await websocket.close(code=1000)

print("[OK] Accounting Knowledge Module loaded successfully")
