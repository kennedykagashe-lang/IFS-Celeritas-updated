"""
Module #54: Tax Work Steps Sign-Off & Approval

Comprehensive tax engagement work steps management system with:
- 50+ pre-configured tax work steps across 7 tax service categories
- Client needs-based section enablement (selective step initialization)
- 3-level sign-off approval workflow (Preparer → Manager → Partner)
- Evidence tracking with files, findings, risks, and professional opinions
- Automated reminder system with escalation for pending approvals
- Complete audit trail for compliance and accountability
- Role-based access control (Associate, Manager, Partner)
- Real-time dashboards for engagement completion tracking

Service Categories:
1. Tax Audit Support (8 steps) - Audit coordination, issue analysis, response
2. Tax Defense Services (8 steps) - Appeal preparation, negotiation, defense
3. Transfer Pricing Documentation (9 steps) - TP analysis, documentation, compliance
4. Income Tax Computation (8 steps) - Computation, adjustments, validation
5. Deferred Tax Computation (7 steps) - DTA/DTL analysis, valuation, reconciliation
6. Tax Planning & Strategy (8 steps) - Planning, optimization, implementation
7. Tax Compliance & Filing (7 steps) - Compliance prep, filing, follow-up

Database Tables:
- TaxWorkStep: Work step definitions per engagement
- TaxSignOff: 3-level approval tracking with evidence
- TaxReminder: Automated reminders with escalation
- TaxAuditTrail: Complete action history

Author: IFS Celeritas Platform
Version: 1.0
Date: November 27, 2025
"""

from fastapi import APIRouter, Depends, HTTPException, Query
from sqlalchemy.orm import Session
from sqlalchemy import desc
from datetime import datetime, timedelta
from typing import List, Optional
from enum import Enum
from pydantic import BaseModel, Field, EmailStr
import json

from database import get_db
from models import (
    User, Engagement, TaxWorkStep, TaxSignOff, TaxReminder, TaxAuditTrail
)
from security import has_role

router = APIRouter()

# ============================================================================
# ENUMS - Tax Service Types, Phases, Statuses, Reminder Types
# ============================================================================

class TaxServiceTypeEnum(str, Enum):
    """7 Tax service categories"""
    TAX_AUDIT_SUPPORT = "TAX_AUDIT_SUPPORT"
    TAX_DEFENSE_SERVICES = "TAX_DEFENSE_SERVICES"
    TRANSFER_PRICING = "TRANSFER_PRICING"
    INCOME_TAX_COMPUTATION = "INCOME_TAX_COMPUTATION"
    DEFERRED_TAX_COMPUTATION = "DEFERRED_TAX_COMPUTATION"
    TAX_PLANNING_STRATEGY = "TAX_PLANNING_STRATEGY"
    TAX_COMPLIANCE_FILING = "TAX_COMPLIANCE_FILING"


class TaxWorkStepPhaseEnum(str, Enum):
    """5 Work step phases"""
    PLANNING = "PLANNING"
    EXECUTION = "EXECUTION"
    ANALYSIS = "ANALYSIS"
    REVIEW = "REVIEW"
    COMPLETION = "COMPLETION"


class TaxSignOffStatusEnum(str, Enum):
    """8 Status states in approval workflow"""
    NOT_STARTED = "NOT_STARTED"
    IN_PROGRESS = "IN_PROGRESS"
    PENDING_MANAGER_REVIEW = "PENDING_MANAGER_REVIEW"
    MANAGER_REVIEWING = "MANAGER_REVIEWING"
    PENDING_PARTNER_APPROVAL = "PENDING_PARTNER_APPROVAL"
    PARTNER_REVIEWING = "PARTNER_REVIEWING"
    SIGNED_OFF = "SIGNED_OFF"
    REJECTED = "REJECTED"
    NEEDS_REVISION = "NEEDS_REVISION"


class TaxReminderTypeEnum(str, Enum):
    """6 Reminder types"""
    SUBMISSION_DUE = "SUBMISSION_DUE"
    MANAGER_REVIEW_AWAITING = "MANAGER_REVIEW_AWAITING"
    MANAGER_REVIEW_OVERDUE = "MANAGER_REVIEW_OVERDUE"
    PARTNER_APPROVAL_AWAITING = "PARTNER_APPROVAL_AWAITING"
    PARTNER_APPROVAL_OVERDUE = "PARTNER_APPROVAL_OVERDUE"
    REVISION_REQUIRED = "REVISION_REQUIRED"


# ============================================================================
# TAX WORK STEPS CATALOG - 50+ Pre-Configured Steps Across 7 Services
# ============================================================================

TAX_WORK_STEPS_CATALOG = {
    "TAX_AUDIT_SUPPORT": {
        "service_type": "TAX_AUDIT_SUPPORT",
        "service_name": "Tax Audit Support Services",
        "description": "Comprehensive support for tax audits, issues management, and regulatory responses",
        "steps": [
            {
                "code": "TAS01",
                "phase": "PLANNING",
                "section": "Audit Preparation",
                "name": "Audit Notification & Planning",
                "description": "Receive audit notice, assess scope, plan response timeline",
                "estimated_hours": 6.0,
                "deliverables": ["Audit scope summary", "Timeline plan", "Issue log"],
                "client_dependencies": ["Audit notice", "Prior year workpapers"]
            },
            {
                "code": "TAS02",
                "phase": "PLANNING",
                "section": "Audit Preparation",
                "name": "Data & Document Organization",
                "description": "Organize books, records, and supporting documentation",
                "estimated_hours": 8.0,
                "deliverables": ["Document index", "Data package", "Reference guide"],
                "client_dependencies": ["Accounting records", "General ledger"]
            },
            {
                "code": "TAS03",
                "phase": "EXECUTION",
                "section": "Issue Analysis",
                "name": "Issue Identification & Assessment",
                "description": "Identify potential audit issues, assess risk and exposure",
                "estimated_hours": 10.0,
                "deliverables": ["Issue summary", "Risk assessment", "Exposure analysis"],
                "client_dependencies": ["Tax returns", "Prior audit files"]
            },
            {
                "code": "TAS04",
                "phase": "EXECUTION",
                "section": "Issue Analysis",
                "name": "Position Documentation & Support",
                "description": "Document tax position, compile supporting authority",
                "estimated_hours": 12.0,
                "deliverables": ["Position memo", "Authority list", "Support documentation"],
                "client_dependencies": ["Tax workpapers", "Authority research"]
            },
            {
                "code": "TAS05",
                "phase": "EXECUTION",
                "section": "Audit Response",
                "name": "Response Preparation & Drafting",
                "description": "Draft responses to audit inquiries and requests",
                "estimated_hours": 14.0,
                "deliverables": ["Draft responses", "Supporting schedules", "Authority citations"],
                "client_dependencies": ["Audit inquiry details", "Company information"]
            },
            {
                "code": "TAS06",
                "phase": "REVIEW",
                "section": "Audit Response",
                "name": "Response Review & Submission",
                "description": "Review draft responses, coordinate submission to auditors",
                "estimated_hours": 8.0,
                "deliverables": ["Final responses", "Submission letter", "Audit file summary"],
                "client_dependencies": ["Draft responses", "Submission approval"]
            },
            {
                "code": "TAS07",
                "phase": "EXECUTION",
                "section": "Settlement Negotiation",
                "name": "Settlement Discussion & Negotiation",
                "description": "Participate in settlement discussions with tax authorities",
                "estimated_hours": 16.0,
                "deliverables": ["Negotiation notes", "Settlement proposal", "Analysis memo"],
                "client_dependencies": ["Auditor communication", "Settlement authority"]
            },
            {
                "code": "TAS08",
                "phase": "COMPLETION",
                "section": "Audit Closure",
                "name": "Audit Closure & Follow-up",
                "description": "Finalize audit, handle follow-up items, document closure",
                "estimated_hours": 6.0,
                "deliverables": ["Closure memo", "Follow-up checklist", "File index"],
                "client_dependencies": ["Final audit report", "Settlement agreement"]
            }
        ]
    },
    
    "TAX_DEFENSE_SERVICES": {
        "service_type": "TAX_DEFENSE_SERVICES",
        "service_name": "Tax Defense & Appeal Services",
        "description": "Tax appeal preparation, defense strategy, administrative and judicial remedies",
        "steps": [
            {
                "code": "TDS01",
                "phase": "PLANNING",
                "section": "Appeal Assessment",
                "name": "Notice of Deficiency & Appeal Rights Analysis",
                "description": "Analyze deficiency notice, assess appeal options and timeline",
                "estimated_hours": 8.0,
                "deliverables": ["Rights analysis memo", "Timeline summary", "Option evaluation"],
                "client_dependencies": ["Notice of deficiency", "Tax assessment details"]
            },
            {
                "code": "TDS02",
                "phase": "PLANNING",
                "section": "Appeal Strategy",
                "name": "Defense Strategy & Forum Selection",
                "description": "Develop defense strategy, recommend appropriate forum",
                "estimated_hours": 10.0,
                "deliverables": ["Strategy memo", "Forum recommendation", "Cost-benefit analysis"],
                "client_dependencies": ["Case facts", "Company preferences"]
            },
            {
                "code": "TDS03",
                "phase": "EXECUTION",
                "section": "Appeal Documentation",
                "name": "Protest/Petition Preparation",
                "description": "Prepare protest or petition for appeal filing",
                "estimated_hours": 14.0,
                "deliverables": ["Protest/petition draft", "Supporting documentation", "Exhibits"],
                "client_dependencies": ["Case analysis", "Authority research"]
            },
            {
                "code": "TDS04",
                "phase": "EXECUTION",
                "section": "Evidence Compilation",
                "name": "Evidence & Authority Compilation",
                "description": "Compile evidence and legal authority supporting position",
                "estimated_hours": 12.0,
                "deliverables": ["Evidence matrix", "Authority compilation", "Case citations"],
                "client_dependencies": ["Taxpayer records", "Legal research"]
            },
            {
                "code": "TDS05",
                "phase": "EXECUTION",
                "section": "Expert Support",
                "name": "Expert Report & Analysis",
                "description": "Coordinate expert reports if needed for technical issues",
                "estimated_hours": 10.0,
                "deliverables": ["Expert coordination", "Report review", "Analysis integration"],
                "client_dependencies": ["Expert engagement", "Technical issues"]
            },
            {
                "code": "TDS06",
                "phase": "REVIEW",
                "section": "Appeal Submission",
                "name": "Appeal Submission & Follow-up",
                "description": "File appeal, manage submissions with appeal authority",
                "estimated_hours": 8.0,
                "deliverables": ["Filing confirmation", "Submission log", "Follow-up plan"],
                "client_dependencies": ["Appeal filing", "Authority requirements"]
            },
            {
                "code": "TDS07",
                "phase": "EXECUTION",
                "section": "Appeal Hearing",
                "name": "Hearing Preparation & Representation",
                "description": "Prepare for and attend appeal hearing/conference",
                "estimated_hours": 12.0,
                "deliverables": ["Hearing brief", "Presentation materials", "Hearing notes"],
                "client_dependencies": ["Hearing notice", "Representation authority"]
            },
            {
                "code": "TDS08",
                "phase": "COMPLETION",
                "section": "Appeal Resolution",
                "name": "Resolution & Implementation",
                "description": "Address appeal resolution, implement settlement or appeal decision",
                "estimated_hours": 8.0,
                "deliverables": ["Resolution summary", "Implementation plan", "Documentation"],
                "client_dependencies": ["Appeal decision", "Settlement terms"]
            }
        ]
    },
    
    "TRANSFER_PRICING": {
        "service_type": "TRANSFER_PRICING",
        "service_name": "Transfer Pricing Documentation & Compliance",
        "description": "Transfer pricing analysis, documentation, and compliance with arm's length principle",
        "steps": [
            {
                "code": "TPC01",
                "phase": "PLANNING",
                "section": "TP Assessment",
                "name": "Transfer Pricing Analysis Planning",
                "description": "Assess intercompany transactions, identify TP issues",
                "estimated_hours": 8.0,
                "deliverables": ["TP issue summary", "Transaction analysis", "Scope definition"],
                "client_dependencies": ["Intercompany agreements", "Transaction details"]
            },
            {
                "code": "TPC02",
                "phase": "PLANNING",
                "section": "TP Assessment",
                "name": "Comparable Analysis & Benchmarking",
                "description": "Identify comparable transactions and benchmark pricing",
                "estimated_hours": 12.0,
                "deliverables": ["Comparable search", "Benchmark study", "Selection rationale"],
                "client_dependencies": ["Company data", "Industry information"]
            },
            {
                "code": "TPC03",
                "phase": "EXECUTION",
                "section": "TP Methodology",
                "name": "Transfer Pricing Methodology Selection",
                "description": "Select appropriate TP method (TNMM, CUP, Profit Split, etc.)",
                "estimated_hours": 10.0,
                "deliverables": ["Method selection memo", "Regulatory guidance", "Justification"],
                "client_dependencies": ["Transaction facts", "Authority guidance"]
            },
            {
                "code": "TPC04",
                "phase": "EXECUTION",
                "section": "TP Computation",
                "name": "Transfer Pricing Computation",
                "description": "Calculate arm's length pricing using selected method",
                "estimated_hours": 14.0,
                "deliverables": ["TP computation model", "Sensitivity analysis", "Result summary"],
                "client_dependencies": ["Financial data", "Comparable data"]
            },
            {
                "code": "TPC05",
                "phase": "EXECUTION",
                "section": "Documentation",
                "name": "Transfer Pricing Documentation",
                "description": "Prepare TP documentation per regulatory requirements",
                "estimated_hours": 16.0,
                "deliverables": ["Master file", "Local file", "Country-by-country report"],
                "client_dependencies": ["TP analysis", "Regulatory requirements"]
            },
            {
                "code": "TPC06",
                "phase": "REVIEW",
                "section": "Documentation Review",
                "name": "Documentation Review & Adjustment",
                "description": "Review documentation, adjust pricing if needed",
                "estimated_hours": 10.0,
                "deliverables": ["Review memo", "Adjustment analysis", "Final pricing"],
                "client_dependencies": ["Documentation", "Review findings"]
            },
            {
                "code": "TPC07",
                "phase": "EXECUTION",
                "section": "Compliance Filing",
                "name": "Transfer Pricing Compliance Filing",
                "description": "File TP documentation with tax authorities",
                "estimated_hours": 8.0,
                "deliverables": ["Filing confirmation", "Submission receipt", "File index"],
                "client_dependencies": ["Final documentation", "Filing deadlines"]
            },
            {
                "code": "TPC08",
                "phase": "COMPLETION",
                "section": "Dispute Management",
                "name": "Transfer Pricing Dispute Management",
                "description": "Manage TP disputes or audits by tax authorities",
                "estimated_hours": 12.0,
                "deliverables": ["Dispute response", "Defense memo", "Support documentation"],
                "client_dependencies": ["Audit notice", "Authority requests"]
            },
            {
                "code": "TPC09",
                "phase": "COMPLETION",
                "section": "TP Compliance",
                "name": "Transfer Pricing Compliance Monitoring",
                "description": "Monitor ongoing TP compliance and audit developments",
                "estimated_hours": 6.0,
                "deliverables": ["Monitoring report", "Compliance checklist", "Update memo"],
                "client_dependencies": ["Authority actions", "Regulatory changes"]
            }
        ]
    },
    
    "INCOME_TAX_COMPUTATION": {
        "service_type": "INCOME_TAX_COMPUTATION",
        "service_name": "Income Tax Computation & Adjustment",
        "description": "Comprehensive income tax computation, adjustments, and reconciliation",
        "steps": [
            {
                "code": "ITC01",
                "phase": "PLANNING",
                "section": "Tax Computation Setup",
                "name": "Income Tax Computation Planning",
                "description": "Plan computation approach, identify adjustment areas",
                "estimated_hours": 6.0,
                "deliverables": ["Computation plan", "Adjustment summary", "Timeline"],
                "client_dependencies": ["Financial statements", "Prior year tax return"]
            },
            {
                "code": "ITC02",
                "phase": "EXECUTION",
                "section": "Income Analysis",
                "name": "Taxable Income Determination",
                "description": "Determine taxable income from financial statements",
                "estimated_hours": 10.0,
                "deliverables": ["Income reconciliation", "Taxable income schedule", "Adjustment log"],
                "client_dependencies": ["Financial statements", "Income analysis"]
            },
            {
                "code": "ITC03",
                "phase": "EXECUTION",
                "section": "Deduction Analysis",
                "name": "Deduction & Expense Review",
                "description": "Analyze deductible expenses, identify disallowed items",
                "estimated_hours": 12.0,
                "deliverables": ["Expense analysis", "Deduction schedule", "Disallowance memo"],
                "client_dependencies": ["Expense records", "Tax law analysis"]
            },
            {
                "code": "ITC04",
                "phase": "EXECUTION",
                "section": "Tax Computation",
                "name": "Tax Liability Computation",
                "description": "Calculate tax liability including surtaxes and levies",
                "estimated_hours": 8.0,
                "deliverables": ["Tax computation model", "Tax liability summary", "Validation"],
                "client_dependencies": ["Taxable income", "Tax rates and slabs"]
            },
            {
                "code": "ITC05",
                "phase": "EXECUTION",
                "section": "Credit & Relief",
                "name": "Tax Credits & Relief Analysis",
                "description": "Identify and compute available credits and reliefs",
                "estimated_hours": 10.0,
                "deliverables": ["Credit analysis", "Relief computation", "Supporting documentation"],
                "client_dependencies": ["Creditable payments", "Relief conditions"]
            },
            {
                "code": "ITC06",
                "phase": "REVIEW",
                "section": "Computation Review",
                "name": "Computation Review & Validation",
                "description": "Review computation for accuracy and compliance",
                "estimated_hours": 8.0,
                "deliverables": ["Review memo", "Validation report", "Adjustment summary"],
                "client_dependencies": ["Computation draft", "Review findings"]
            },
            {
                "code": "ITC07",
                "phase": "COMPLETION",
                "section": "Tax Return Filing",
                "name": "Tax Return Preparation & Filing",
                "description": "Prepare and file income tax return",
                "estimated_hours": 6.0,
                "deliverables": ["Tax return", "Filing confirmation", "Duplicate copy"],
                "client_dependencies": ["Final computation", "Filing deadline"]
            },
            {
                "code": "ITC08",
                "phase": "COMPLETION",
                "section": "Payment & Documentation",
                "name": "Tax Payment & Documentation",
                "description": "Process tax payment and maintain documentation",
                "estimated_hours": 4.0,
                "deliverables": ["Payment receipt", "Payment plan", "File documentation"],
                "client_dependencies": ["Tax liability", "Payment due date"]
            }
        ]
    },
    
    "DEFERRED_TAX_COMPUTATION": {
        "service_type": "DEFERRED_TAX_COMPUTATION",
        "service_name": "Deferred Tax Asset/Liability Computation",
        "description": "Deferred tax analysis, DTA valuation, DTL computation, and reconciliation",
        "steps": [
            {
                "code": "DTC01",
                "phase": "PLANNING",
                "section": "DTA/DTL Assessment",
                "name": "Deferred Tax Assessment Planning",
                "description": "Identify temporary differences, plan DTA/DTL analysis",
                "estimated_hours": 8.0,
                "deliverables": ["Difference identification", "Analysis plan", "Scope definition"],
                "client_dependencies": ["Financial statements", "Tax positions"]
            },
            {
                "code": "DTC02",
                "phase": "EXECUTION",
                "section": "Temporary Differences",
                "name": "Temporary Difference Analysis",
                "description": "Analyze book-tax differences, categorize timing differences",
                "estimated_hours": 12.0,
                "deliverables": ["Difference schedule", "Classification analysis", "Reconciliation"],
                "client_dependencies": ["GL accounts", "Tax workpapers"]
            },
            {
                "code": "DTC03",
                "phase": "EXECUTION",
                "section": "DTA Computation",
                "name": "Deferred Tax Asset Computation",
                "description": "Compute DTA using enacted tax rates",
                "estimated_hours": 10.0,
                "deliverables": ["DTA schedule", "Computation model", "Rate analysis"],
                "client_dependencies": ["Temporary differences", "Tax rates"]
            },
            {
                "code": "DTC04",
                "phase": "EXECUTION",
                "section": "DTA Valuation",
                "name": "DTA Valuation Allowance Assessment",
                "description": "Assess need for DTA valuation allowance",
                "estimated_hours": 10.0,
                "deliverables": ["Valuation allowance analysis", "Realization assessment", "Memo"],
                "client_dependencies": ["DTA computation", "Future income forecast"]
            },
            {
                "code": "DTC05",
                "phase": "EXECUTION",
                "section": "DTL Computation",
                "name": "Deferred Tax Liability Computation",
                "description": "Compute DTL using enacted tax rates",
                "estimated_hours": 8.0,
                "deliverables": ["DTL schedule", "Computation model", "Offset analysis"],
                "client_dependencies": ["Temporary differences", "Tax rates"]
            },
            {
                "code": "DTC06",
                "phase": "REVIEW",
                "section": "DTA/DTL Review",
                "name": "DTA/DTL Review & Reconciliation",
                "description": "Review DTA/DTL, reconcile to financial statements",
                "estimated_hours": 8.0,
                "deliverables": ["Review memo", "Reconciliation schedule", "Adjustment log"],
                "client_dependencies": ["DTA/DTL schedules", "Financial statement"]
            },
            {
                "code": "DTC07",
                "phase": "COMPLETION",
                "section": "Financial Statement",
                "name": "Deferred Tax Disclosure & Reporting",
                "description": "Prepare DTA/DTL disclosures for financial statements",
                "estimated_hours": 6.0,
                "deliverables": ["Disclosure memo", "Note draft", "Presentation guide"],
                "client_dependencies": ["DTA/DTL analysis", "Disclosure requirements"]
            }
        ]
    },
    
    "TAX_PLANNING_STRATEGY": {
        "service_type": "TAX_PLANNING_STRATEGY",
        "service_name": "Tax Planning & Strategy Services",
        "description": "Tax planning analysis, optimization opportunities, and strategic recommendations",
        "steps": [
            {
                "code": "TPS01",
                "phase": "PLANNING",
                "section": "Planning Assessment",
                "name": "Tax Planning Opportunity Assessment",
                "description": "Identify tax planning opportunities and optimization areas",
                "estimated_hours": 8.0,
                "deliverables": ["Opportunity summary", "Issue list", "Priority ranking"],
                "client_dependencies": ["Company financials", "Tax history"]
            },
            {
                "code": "TPS02",
                "phase": "EXECUTION",
                "section": "Scenario Analysis",
                "name": "Tax Scenario Analysis",
                "description": "Analyze multiple tax planning scenarios",
                "estimated_hours": 12.0,
                "deliverables": ["Scenario models", "Comparative analysis", "Risk assessment"],
                "client_dependencies": ["Planning assumptions", "Company goals"]
            },
            {
                "code": "TPS03",
                "phase": "EXECUTION",
                "section": "Strategy Development",
                "name": "Tax Strategy Development",
                "description": "Develop recommended tax strategies",
                "estimated_hours": 10.0,
                "deliverables": ["Strategy memo", "Implementation plan", "Cost-benefit analysis"],
                "client_dependencies": ["Scenario analysis", "Company preferences"]
            },
            {
                "code": "TPS04",
                "phase": "EXECUTION",
                "section": "Implementation",
                "name": "Strategy Implementation Support",
                "description": "Support implementation of selected tax strategies",
                "estimated_hours": 12.0,
                "deliverables": ["Implementation guide", "Timeline", "Compliance checklist"],
                "client_dependencies": ["Approved strategy", "Implementation team"]
            },
            {
                "code": "TPS05",
                "phase": "EXECUTION",
                "section": "Documentation",
                "name": "Tax Strategy Documentation",
                "description": "Document tax planning rationale and authority",
                "estimated_hours": 8.0,
                "deliverables": ["Documentation memo", "Authority support", "Risk analysis"],
                "client_dependencies": ["Strategy details", "Tax law research"]
            },
            {
                "code": "TPS06",
                "phase": "REVIEW",
                "section": "Review & Refinement",
                "name": "Strategy Review & Refinement",
                "description": "Review strategy with tax authorities developments",
                "estimated_hours": 6.0,
                "deliverables": ["Review memo", "Refinement notes", "Update analysis"],
                "client_dependencies": ["Regulatory changes", "Case law updates"]
            },
            {
                "code": "TPS07",
                "phase": "COMPLETION",
                "section": "Monitoring",
                "name": "Strategy Monitoring & Optimization",
                "description": "Monitor strategy effectiveness and optimize as needed",
                "estimated_hours": 6.0,
                "deliverables": ["Monitoring report", "Optimization analysis", "Status update"],
                "client_dependencies": ["Implementation results", "Performance data"]
            },
            {
                "code": "TPS08",
                "phase": "COMPLETION",
                "section": "Compliance",
                "name": "Tax Planning Compliance Assurance",
                "description": "Ensure strategy remains compliant with evolving tax law",
                "estimated_hours": 6.0,
                "deliverables": ["Compliance report", "Risk assessment", "Action items"],
                "client_dependencies": ["Law changes", "Compliance requirements"]
            }
        ]
    },
    
    "TAX_COMPLIANCE_FILING": {
        "service_type": "TAX_COMPLIANCE_FILING",
        "service_name": "Tax Compliance & Filing Services",
        "description": "Tax compliance assessment, filing preparation, and follow-up management",
        "steps": [
            {
                "code": "TCF01",
                "phase": "PLANNING",
                "section": "Compliance Planning",
                "name": "Tax Compliance & Filing Planning",
                "description": "Assess filing requirements, plan compliance strategy",
                "estimated_hours": 6.0,
                "deliverables": ["Compliance checklist", "Filing calendar", "Requirement summary"],
                "client_dependencies": ["Tax registrations", "Authority requirements"]
            },
            {
                "code": "TCF02",
                "phase": "EXECUTION",
                "section": "Requirements Review",
                "name": "Tax Requirement Assessment",
                "description": "Identify all applicable tax compliance requirements",
                "estimated_hours": 8.0,
                "deliverables": ["Requirement analysis", "Compliance matrix", "Timeline"],
                "client_dependencies": ["Company information", "Jurisdiction list"]
            },
            {
                "code": "TCF03",
                "phase": "EXECUTION",
                "section": "Documentation",
                "name": "Filing Documentation Preparation",
                "description": "Prepare all required filing documentation",
                "estimated_hours": 10.0,
                "deliverables": ["Document package", "Schedule summary", "Index"],
                "client_dependencies": ["Supporting records", "GL accounts"]
            },
            {
                "code": "TCF04",
                "phase": "EXECUTION",
                "section": "Filing Submission",
                "name": "Tax Return Filing Submission",
                "description": "File tax returns with appropriate authorities",
                "estimated_hours": 8.0,
                "deliverables": ["Filing receipt", "Submission log", "Confirmation summary"],
                "client_dependencies": ["Completed returns", "Filing deadline"]
            },
            {
                "code": "TCF05",
                "phase": "EXECUTION",
                "section": "Payment Management",
                "name": "Tax Payment Processing",
                "description": "Process required tax payments to authorities",
                "estimated_hours": 4.0,
                "deliverables": ["Payment receipt", "Payment log", "Bank confirmation"],
                "client_dependencies": ["Tax liability", "Payment due date"]
            },
            {
                "code": "TCF06",
                "phase": "REVIEW",
                "section": "Compliance Verification",
                "name": "Compliance Verification & Monitoring",
                "description": "Verify all filings completed and requirements met",
                "estimated_hours": 6.0,
                "deliverables": ["Verification memo", "Filing summary", "Exception list"],
                "client_dependencies": ["Filing confirmations", "Authority receipts"]
            },
            {
                "code": "TCF07",
                "phase": "COMPLETION",
                "section": "Follow-up & Records",
                "name": "Filing Follow-up & Record Retention",
                "description": "Handle follow-up with authorities, maintain filing records",
                "estimated_hours": 4.0,
                "deliverables": ["Follow-up log", "Records checklist", "Retention guide"],
                "client_dependencies": ["Authority communications", "File documentation"]
            }
        ]
    }
}

# Total: 50 work steps across 7 tax services

# ============================================================================
# PYDANTIC SCHEMAS - Input/Output Validation
# ============================================================================

class TaxWorkStepCreate(BaseModel):
    """Initialize tax engagement with client needs-based section selection"""
    service_type: TaxServiceTypeEnum
    selected_steps: List[str] = Field(..., description="List of step codes to enable (e.g., ['TAS01', 'TAS02'])")
    start_date: datetime = Field(..., description="Engagement start date")
    
    class Config:
        json_schema_extra = {
            "example": {
                "service_type": "TAX_AUDIT_SUPPORT",
                "selected_steps": ["TAS01", "TAS02", "TAS03"],
                "start_date": "2025-11-27T00:00:00Z"
            }
        }


class TaxWorkStepOut(BaseModel):
    """Tax work step output"""
    id: int
    engagement_id: int
    service_type: str
    code: str
    section: str
    name: str
    description: str
    phase: str
    status: str
    estimated_hours: float
    deliverables: list
    preparer_id: Optional[int]
    manager_id: Optional[int]
    partner_id: Optional[int]
    created_at: datetime
    updated_at: datetime
    
    class Config:
        from_attributes = True


class TaxSignOffSubmit(BaseModel):
    """Preparer submits work with evidence"""
    step_id: int
    preparer_notes: str = Field(..., min_length=10, description="Notes on work performed")
    evidence_files: Optional[str] = Field(None, description="List of evidence files")
    hours_spent: float = Field(..., gt=0, lt=24, description="Hours spent on step")
    key_findings: Optional[str] = Field(None, description="Key findings from work")
    risks_identified: Optional[str] = Field(None, description="Risks or issues identified")
    professional_opinion: Optional[str] = Field(None, description="Professional opinion/conclusion")
    
    class Config:
        json_schema_extra = {
            "example": {
                "step_id": 1,
                "preparer_notes": "Audit notice analyzed. Issues identified include revenue timing and deduction substantiation.",
                "evidence_files": "audit_notice.pdf, issue_summary.xlsx",
                "hours_spent": 6.5,
                "key_findings": "3 potential issues totaling $50K exposure",
                "risks_identified": "Documentation gaps on deductions",
                "professional_opinion": "Issues are defensible with proper documentation"
            }
        }


class TaxManagerReview(BaseModel):
    """Manager reviews and approves"""
    signoff_id: int
    manager_notes: str = Field(..., min_length=10, description="Review comments")
    technical_assessment: Optional[str] = Field(None, description="Technical assessment")
    manager_status: TaxSignOffStatusEnum = Field(..., description="APPROVED or NEEDS_REVISION")
    requires_partner_review: bool = Field(default=False, description="Flag for partner review")
    
    class Config:
        json_schema_extra = {
            "example": {
                "signoff_id": 1,
                "manager_notes": "Analysis is thorough and well-supported. Documentation is complete.",
                "technical_assessment": "Excellent technical analysis. Good issue identification.",
                "manager_status": "APPROVED",
                "requires_partner_review": True
            }
        }


class TaxPartnerApproval(BaseModel):
    """Partner provides final approval"""
    signoff_id: int
    partner_notes: str = Field(..., min_length=10, description="Approval comments")
    partner_status: TaxSignOffStatusEnum = Field(..., description="SIGNED_OFF or REJECTED")
    recommendations: Optional[str] = Field(None, description="Strategic recommendations")
    
    class Config:
        json_schema_extra = {
            "example": {
                "signoff_id": 1,
                "partner_notes": "Approved. Analysis is solid and defensible.",
                "partner_status": "SIGNED_OFF",
                "recommendations": "Consider TP documentation for next year"
            }
        }


class TaxReminder(BaseModel):
    """Reminder output"""
    id: int
    engagement_id: int
    step_code: str
    reminder_type: str
    assigned_to_user_id: int
    status: str
    escalation_count: int
    created_at: datetime
    
    class Config:
        from_attributes = True


class TaxSignOffMatrix(BaseModel):
    """Completion dashboard"""
    total_steps: int
    completed_steps: int
    completion_percentage: float
    pending_items: List[dict]
    overdue_items: List[dict]
    

class TaxAuditTrailOut(BaseModel):
    """Audit trail entry"""
    id: int
    engagement_id: int
    action: str
    user_id: int
    step_code: str
    status_change: str
    comments: Optional[str]
    hours_recorded: float
    created_at: datetime
    
    class Config:
        from_attributes = True


# ============================================================================
# API ENDPOINTS - 11 Complete Tax Work Step Management Endpoints
# ============================================================================

@router.post("/initialize/{engagement_id}", summary="Initialize Tax Engagement")
def initialize_tax_engagement(
    engagement_id: int,
    request: TaxWorkStepCreate,
    db: Session = Depends(get_db),
    current_user: User = Depends(has_role(["Partner", "Admin"]))
):
    """
    Initialize tax engagement with client needs-based work step selection.
    Partner can select which work steps to enable (not all 50 required).
    
    Example: Tax Audit Support engagement might enable TAS01-TAS04 initially,
    enabling TAS05-TAS08 in next phase.
    """
    engagement = db.query(Engagement).filter(
        Engagement.id == engagement_id,
        Engagement.is_deleted == False
    ).first()
    
    if not engagement:
        raise HTTPException(status_code=404, detail="Engagement not found")
    
    if engagement.service_type != "TAX":
        raise HTTPException(status_code=400, detail="Engagement must be TAX service type")
    
    # Get service category from catalog
    service_catalog = TAX_WORK_STEPS_CATALOG.get(request.service_type.value)
    if not service_catalog:
        raise HTTPException(status_code=400, detail=f"Service type {request.service_type} not found")
    
    # Create selected work steps
    created_steps = []
    for step_code in request.selected_steps:
        step_def = next((s for s in service_catalog["steps"] if s["code"] == step_code), None)
        if not step_def:
            raise HTTPException(status_code=400, detail=f"Step code {step_code} not found")
        
        new_step = TaxWorkStep(
            engagement_id=engagement_id,
            service_type=request.service_type.value,
            code=step_def["code"],
            section=step_def["section"],
            name=step_def["name"],
            description=step_def["description"],
            phase=step_def["phase"],
            status=TaxSignOffStatusEnum.NOT_STARTED.value,
            estimated_hours=step_def["estimated_hours"],
            deliverables=json.dumps(step_def["deliverables"]),
            client_dependencies=json.dumps(step_def["client_dependencies"]),
            created_by_user_id=current_user.id
        )
        db.add(new_step)
        created_steps.append(new_step)
    
    db.commit()
    return {
        "message": f"Successfully created {len(created_steps)} tax work steps",
        "engagement_id": engagement_id,
        "service_type": request.service_type.value,
        "steps_created": len(created_steps),
        "step_codes": request.selected_steps
    }


@router.get("/steps/{engagement_id}", summary="List Tax Work Steps")
def list_tax_steps(
    engagement_id: int,
    service_type: Optional[str] = Query(None),
    phase: Optional[str] = Query(None),
    section: Optional[str] = Query(None),
    status: Optional[str] = Query(None),
    db: Session = Depends(get_db),
    current_user: User = Depends(has_role(["Associate", "Manager", "Partner", "Admin"]))
):
    """
    List tax work steps with optional filtering.
    Returns steps for the engagement with optional filters.
    """
    query = db.query(TaxWorkStep).filter(TaxWorkStep.engagement_id == engagement_id)
    
    if service_type:
        query = query.filter(TaxWorkStep.service_type == service_type)
    if phase:
        query = query.filter(TaxWorkStep.phase == phase)
    if section:
        query = query.filter(TaxWorkStep.section == section)
    if status:
        query = query.filter(TaxWorkStep.status == status)
    
    steps = query.all()
    return [TaxWorkStepOut.from_orm(s) for s in steps]


@router.post("/submit", summary="Preparer Submits Work")
def submit_tax_work(
    request: TaxSignOffSubmit,
    db: Session = Depends(get_db),
    current_user: User = Depends(has_role(["Associate", "Senior Associate", "Manager", "Partner", "Admin"]))
):
    """
    Preparer submits completed work with evidence, findings, and risks.
    Creates initial TaxSignOff record and MANAGER_REVIEW_AWAITING reminder.
    """
    step = db.query(TaxWorkStep).filter(TaxWorkStep.id == request.step_id).first()
    if not step:
        raise HTTPException(status_code=404, detail="Step not found")
    
    # Create sign-off record
    signoff = TaxSignOff(
        step_id=request.step_id,
        engagement_id=step.engagement_id,
        preparer_id=current_user.id,
        preparer_submission_date=datetime.utcnow(),
        preparer_notes=request.preparer_notes,
        preparer_evidence_files=request.evidence_files,
        preparer_hours_spent=request.hours_spent,
        preparer_key_findings=request.key_findings,
        preparer_risks_identified=request.risks_identified,
        preparer_professional_opinion=request.professional_opinion,
        preparer_status=TaxSignOffStatusEnum.PENDING_MANAGER_REVIEW.value
    )
    db.add(signoff)
    db.flush()
    
    # Update step status
    step.status = TaxSignOffStatusEnum.PENDING_MANAGER_REVIEW.value
    step.preparer_id = current_user.id
    
    # Create reminder for manager
    if step.manager_id:
        reminder = TaxReminder(
            engagement_id=step.engagement_id,
            step_code=step.code,
            reminder_type=TaxReminderTypeEnum.MANAGER_REVIEW_AWAITING.value,
            assigned_to_user_id=step.manager_id,
            status="PENDING"
        )
        db.add(reminder)
    
    # Log to audit trail
    audit = TaxAuditTrail(
        engagement_id=step.engagement_id,
        action="SUBMITTED",
        user_id=current_user.id,
        step_code=step.code,
        step_id=step.id,
        status_change=f"NOT_STARTED → PENDING_MANAGER_REVIEW",
        comments=request.preparer_notes,
        hours_recorded=request.hours_spent
    )
    db.add(audit)
    
    db.commit()
    return {
        "message": "Work submitted for manager review",
        "signoff_id": signoff.id,
        "step_code": step.code,
        "status": TaxSignOffStatusEnum.PENDING_MANAGER_REVIEW.value
    }


@router.post("/review", summary="Manager Reviews & Approves")
def review_tax_work(
    request: TaxManagerReview,
    db: Session = Depends(get_db),
    current_user: User = Depends(has_role(["Manager", "Partner", "Admin"]))
):
    """
    Manager reviews preparer work and approves or requests revision.
    Can flag for partner review if needed.
    """
    signoff = db.query(TaxSignOff).filter(TaxSignOff.id == request.signoff_id).first()
    if not signoff:
        raise HTTPException(status_code=404, detail="Sign-off not found")
    
    step = db.query(TaxWorkStep).filter(TaxWorkStep.id == signoff.step_id).first()
    
    # Update sign-off record
    signoff.manager_id = current_user.id
    signoff.manager_review_date = datetime.utcnow()
    signoff.manager_notes = request.manager_notes
    signoff.technical_assessment = request.technical_assessment
    signoff.manager_status = request.manager_status.value
    
    if request.manager_status == TaxSignOffStatusEnum.APPROVED:
        if request.requires_partner_review:
            signoff.partner_status = None  # Will be set by partner
            step.status = TaxSignOffStatusEnum.PENDING_PARTNER_APPROVAL.value
            
            # Create reminder for partner
            if step.partner_id:
                reminder = TaxReminder(
                    engagement_id=step.engagement_id,
                    step_code=step.code,
                    reminder_type=TaxReminderTypeEnum.PARTNER_APPROVAL_AWAITING.value,
                    assigned_to_user_id=step.partner_id,
                    status="PENDING"
                )
                db.add(reminder)
        else:
            signoff.partner_status = TaxSignOffStatusEnum.SIGNED_OFF.value
            step.status = TaxSignOffStatusEnum.SIGNED_OFF.value
    
    elif request.manager_status == TaxSignOffStatusEnum.NEEDS_REVISION:
        signoff.revision_reason = request.manager_notes
        step.status = TaxSignOffStatusEnum.IN_PROGRESS.value
        
        # Create reminder for preparer to revise
        reminder = TaxReminder(
            engagement_id=step.engagement_id,
            step_code=step.code,
            reminder_type=TaxReminderTypeEnum.REVISION_REQUIRED.value,
            assigned_to_user_id=signoff.preparer_id,
            status="PENDING"
        )
        db.add(reminder)
    
    step.manager_id = current_user.id
    
    # Log to audit trail
    audit = TaxAuditTrail(
        engagement_id=step.engagement_id,
        action="REVIEWED",
        user_id=current_user.id,
        step_code=step.code,
        step_id=step.id,
        status_change=f"PENDING_MANAGER_REVIEW → {request.manager_status.value}",
        comments=request.manager_notes
    )
    db.add(audit)
    
    db.commit()
    return {
        "message": "Manager review completed",
        "signoff_id": request.signoff_id,
        "status": request.manager_status.value,
        "requires_partner_review": request.requires_partner_review
    }


@router.post("/partner-approve", summary="Partner Final Approval")
def partner_approve_tax_work(
    request: TaxPartnerApproval,
    db: Session = Depends(get_db),
    current_user: User = Depends(has_role(["Partner", "Admin"]))
):
    """
    Partner provides final sign-off and approval.
    """
    signoff = db.query(TaxSignOff).filter(TaxSignOff.id == request.signoff_id).first()
    if not signoff:
        raise HTTPException(status_code=404, detail="Sign-off not found")
    
    step = db.query(TaxWorkStep).filter(TaxWorkStep.id == signoff.step_id).first()
    
    signoff.partner_id = current_user.id
    signoff.partner_approval_date = datetime.utcnow()
    signoff.partner_notes = request.partner_notes
    signoff.partner_recommendations = request.recommendations
    signoff.partner_status = request.partner_status.value
    
    step.status = request.partner_status.value
    step.partner_id = current_user.id
    
    # Log to audit trail
    audit = TaxAuditTrail(
        engagement_id=step.engagement_id,
        action="APPROVED" if request.partner_status == TaxSignOffStatusEnum.SIGNED_OFF else "REJECTED",
        user_id=current_user.id,
        step_code=step.code,
        step_id=step.id,
        status_change=f"PENDING_PARTNER_APPROVAL → {request.partner_status.value}",
        comments=request.partner_notes
    )
    db.add(audit)
    
    db.commit()
    return {
        "message": "Partner approval completed",
        "signoff_id": request.signoff_id,
        "status": request.partner_status.value
    }


@router.get("/matrix/{engagement_id}", summary="Get Completion Matrix")
def get_tax_completion_matrix(
    engagement_id: int,
    db: Session = Depends(get_db),
    current_user: User = Depends(has_role(["Associate", "Manager", "Partner", "Admin"]))
):
    """
    Get completion matrix showing overall engagement progress.
    """
    steps = db.query(TaxWorkStep).filter(
        TaxWorkStep.engagement_id == engagement_id
    ).all()
    
    if not steps:
        raise HTTPException(status_code=404, detail="No steps found for engagement")
    
    total = len(steps)
    completed = len([s for s in steps if s.status == TaxSignOffStatusEnum.SIGNED_OFF.value])
    pending = len([s for s in steps if s.status == TaxSignOffStatusEnum.PENDING_MANAGER_REVIEW.value])
    overdue = len([s for s in steps if s.status == TaxSignOffStatusEnum.PENDING_MANAGER_REVIEW.value 
                   and (datetime.utcnow() - s.created_at).days > 3])
    
    return {
        "engagement_id": engagement_id,
        "total_steps": total,
        "completed_steps": completed,
        "pending_steps": pending,
        "completion_percentage": round(100 * completed / total) if total > 0 else 0,
        "overdue_items": overdue,
        "status_breakdown": {
            "NOT_STARTED": len([s for s in steps if s.status == TaxSignOffStatusEnum.NOT_STARTED.value]),
            "IN_PROGRESS": len([s for s in steps if s.status == TaxSignOffStatusEnum.IN_PROGRESS.value]),
            "PENDING_MANAGER_REVIEW": pending,
            "PENDING_PARTNER_APPROVAL": len([s for s in steps if s.status == TaxSignOffStatusEnum.PENDING_PARTNER_APPROVAL.value]),
            "SIGNED_OFF": completed,
            "REJECTED": len([s for s in steps if s.status == TaxSignOffStatusEnum.REJECTED.value])
        }
    }


@router.get("/dashboard/{engagement_id}", summary="Get Executive Dashboard")
def get_tax_executive_dashboard(
    engagement_id: int,
    db: Session = Depends(get_db),
    current_user: User = Depends(has_role(["Manager", "Partner", "Admin"]))
):
    """
    Executive dashboard with high-level status and next actions.
    """
    steps = db.query(TaxWorkStep).filter(
        TaxWorkStep.engagement_id == engagement_id
    ).all()
    
    if not steps:
        raise HTTPException(status_code=404, detail="No steps found for engagement")
    
    total = len(steps)
    completed = len([s for s in steps if s.status == TaxSignOffStatusEnum.SIGNED_OFF.value])
    
    pending_steps = [s for s in steps if s.status in [
        TaxSignOffStatusEnum.PENDING_MANAGER_REVIEW.value,
        TaxSignOffStatusEnum.PENDING_PARTNER_APPROVAL.value
    ]]
    
    return {
        "engagement_id": engagement_id,
        "overall_status": f"{completed}/{total} Complete ({round(100*completed/total)}%)",
        "service_type": steps[0].service_type if steps else None,
        "sections_enabled": list(set(s.section for s in steps)),
        "pending_approvals": len(pending_steps),
        "next_actions": [
            f"{s.code}: {s.name}" for s in pending_steps[:5]
        ],
        "completion_timeline": f"Est. {(total - completed) * 2} hours remaining"
    }


@router.get("/pending/{user_id}", summary="Get Pending Items")
def get_pending_tax_items(
    user_id: int,
    db: Session = Depends(get_db),
    current_user: User = Depends(has_role(["Associate", "Manager", "Partner", "Admin"]))
):
    """
    Get pending items awaiting user's action.
    """
    pending_reminders = db.query(TaxReminder).filter(
        TaxReminder.assigned_to_user_id == user_id,
        TaxReminder.status == "PENDING"
    ).order_by(desc(TaxReminder.created_at)).all()
    
    return {
        "user_id": user_id,
        "pending_count": len(pending_reminders),
        "reminders": [
            {
                "reminder_id": r.id,
                "engagement_id": r.engagement_id,
                "step_code": r.step_code,
                "reminder_type": r.reminder_type,
                "created_at": r.created_at,
                "escalation_count": r.escalation_count
            }
            for r in pending_reminders
        ]
    }


@router.get("/reminders/{user_id}", summary="Get User Reminders")
def get_tax_reminders(
    user_id: int,
    reminder_type: Optional[str] = Query(None),
    db: Session = Depends(get_db),
    current_user: User = Depends(has_role(["Associate", "Manager", "Partner", "Admin"]))
):
    """
    Get user's reminders with optional filtering.
    """
    query = db.query(TaxReminder).filter(
        TaxReminder.assigned_to_user_id == user_id
    )
    
    if reminder_type:
        query = query.filter(TaxReminder.reminder_type == reminder_type)
    
    reminders = query.order_by(desc(TaxReminder.created_at)).all()
    
    return {
        "user_id": user_id,
        "total_reminders": len(reminders),
        "reminders": [TaxReminder.from_orm(r) for r in reminders]
    }


@router.put("/reminders/{reminder_id}/acknowledge", summary="Acknowledge Reminder")
def acknowledge_tax_reminder(
    reminder_id: int,
    db: Session = Depends(get_db),
    current_user: User = Depends(has_role(["Associate", "Manager", "Partner", "Admin"]))
):
    """
    Acknowledge/dismiss a reminder.
    """
    reminder = db.query(TaxReminder).filter(TaxReminder.id == reminder_id).first()
    if not reminder:
        raise HTTPException(status_code=404, detail="Reminder not found")
    
    reminder.status = "ACKNOWLEDGED"
    reminder.acknowledged_by_user_id = current_user.id
    reminder.acknowledged_at = datetime.utcnow()
    
    db.commit()
    return {
        "message": "Reminder acknowledged",
        "reminder_id": reminder_id,
        "status": "ACKNOWLEDGED"
    }


@router.get("/audit-trail/{engagement_id}", summary="Get Audit Trail")
def get_tax_audit_trail(
    engagement_id: int,
    db: Session = Depends(get_db),
    current_user: User = Depends(has_role(["Manager", "Partner", "Admin"]))
):
    """
    Complete audit trail for engagement showing all actions and changes.
    """
    trail = db.query(TaxAuditTrail).filter(
        TaxAuditTrail.engagement_id == engagement_id
    ).order_by(desc(TaxAuditTrail.created_at)).all()
    
    return {
        "engagement_id": engagement_id,
        "total_actions": len(trail),
        "audit_trail": [TaxAuditTrailOut.from_orm(t) for t in trail]
    }
