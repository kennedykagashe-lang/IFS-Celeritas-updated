"""
Module 53: Advisory Work Steps Sign-Off
========================================

Comprehensive advisory engagement management system with:
- Advisory service-specific work steps (9 main categories)
- Client needs-based step selection & enablement
- 3-Level Sign-Off: Preparer → Manager → Partner
- Automated approval reminders with escalation
- Complete audit trail & evidence tracking
- Section-based workpaper organization
- Approval matrix with role-based permissions

Advisory Categories Covered:
1. STRATEGY & PLANNING
2. FINANCIAL ADVISORY
3. M&A ADVISORY (Mergers & Acquisitions)
4. DUE DILIGENCE
5. VALUATION & APPRAISALS
6. RESTRUCTURING ADVISORY
7. BUSINESS PLANNING
8. RISK MANAGEMENT
9. FEASIBILITY STUDIES & MARKET RESEARCH

Created: November 27, 2025
Module: 53
Prefix: /api/v1/advisory-work-steps
"""

from fastapi import APIRouter, Depends, HTTPException, Query, status
from sqlalchemy.orm import Session
from sqlalchemy import and_, or_, desc
from datetime import datetime, timedelta
from enum import Enum
from typing import Optional, List, Dict, Any
from pydantic import BaseModel, Field
from database import get_db
from models import (
    User, Engagement, Base, Column, Integer, String, 
    DateTime, Boolean, ForeignKey, Text, JSON
)
from sqlalchemy.ext.declarative import declarative_base
from security import has_role

router = APIRouter()

# ==================== ENUMS ====================

class AdvisoryServiceTypeEnum(str, Enum):
    """Advisory service types"""
    STRATEGY = "STRATEGY"
    FINANCIAL_ADVISORY = "FINANCIAL_ADVISORY"
    M_AND_A = "M_AND_A"
    DUE_DILIGENCE = "DUE_DILIGENCE"
    VALUATION = "VALUATION"
    RESTRUCTURING = "RESTRUCTURING"
    BUSINESS_PLANNING = "BUSINESS_PLANNING"
    RISK_MANAGEMENT = "RISK_MANAGEMENT"
    FEASIBILITY_STUDIES = "FEASIBILITY_STUDIES"


class AdvisoryWorkStepPhaseEnum(str, Enum):
    """Advisory engagement phases"""
    PLANNING = "PLANNING"
    EXECUTION = "EXECUTION"
    ANALYSIS = "ANALYSIS"
    REPORTING = "REPORTING"
    CLOSURE = "CLOSURE"


class AdvisorySignOffStatusEnum(str, Enum):
    """Work step sign-off status"""
    NOT_STARTED = "NOT_STARTED"
    IN_PROGRESS = "IN_PROGRESS"
    PENDING_MANAGER_REVIEW = "PENDING_MANAGER_REVIEW"
    MANAGER_REVIEWING = "MANAGER_REVIEWING"
    PENDING_PARTNER_APPROVAL = "PENDING_PARTNER_APPROVAL"
    PARTNER_REVIEWING = "PARTNER_REVIEWING"
    SIGNED_OFF = "SIGNED_OFF"
    NEEDS_REVISION = "NEEDS_REVISION"
    REJECTED = "REJECTED"


class AdvisoryReminderTypeEnum(str, Enum):
    """Reminder types for approval tracking"""
    SUBMISSION_DUE = "SUBMISSION_DUE"
    MANAGER_REVIEW_AWAITING = "MANAGER_REVIEW_AWAITING"
    MANAGER_REVIEW_OVERDUE = "MANAGER_REVIEW_OVERDUE"
    PARTNER_APPROVAL_AWAITING = "PARTNER_APPROVAL_AWAITING"
    PARTNER_APPROVAL_OVERDUE = "PARTNER_APPROVAL_OVERDUE"
    REVISION_REQUIRED = "REVISION_REQUIRED"


# ==================== CONSTANTS ====================

ADVISORY_WORK_STEPS_CATALOG = {
    # ========================================================================
    # STRATEGY & PLANNING ADVISORY
    # ========================================================================
    "STRATEGY": {
        "service_type": "STRATEGY",
        "service_name": "Strategy & Planning Advisory",
        "description": "Strategic planning and business strategy development",
        "steps": [
            {
                "code": "STR01",
                "phase": "PLANNING",
                "section": "Strategic Assessment",
                "name": "Strategic Position & Environment Analysis",
                "description": "Assess current market position, competitive landscape, and strategic environment",
                "estimated_hours": 12.0,
                "deliverables": ["Market position assessment", "Competitive analysis report", "SWOT analysis"],
                "client_dependencies": ["Market data", "Financial reports", "Competitor information"]
            },
            {
                "code": "STR02",
                "phase": "ANALYSIS",
                "section": "Strategic Assessment",
                "name": "Stakeholder Analysis & Engagement Planning",
                "description": "Identify key stakeholders and develop engagement strategy",
                "estimated_hours": 8.0,
                "deliverables": ["Stakeholder map", "Engagement plan", "Communication strategy"],
                "client_dependencies": ["Organizational structure", "Stakeholder list"]
            },
            {
                "code": "STR03",
                "phase": "EXECUTION",
                "section": "Strategy Development",
                "name": "Strategic Options Development & Evaluation",
                "description": "Develop and evaluate multiple strategic scenarios",
                "estimated_hours": 16.0,
                "deliverables": ["Strategic options", "Scenario analysis", "Recommendations"],
                "client_dependencies": ["Strategic direction", "Constraints & parameters"]
            },
            {
                "code": "STR04",
                "phase": "EXECUTION",
                "section": "Strategy Development",
                "name": "Implementation Roadmap & Action Plan",
                "description": "Create detailed implementation plan with milestones and KPIs",
                "estimated_hours": 10.0,
                "deliverables": ["Implementation roadmap", "Action plan", "KPI framework"],
                "client_dependencies": ["Resource availability", "Timeline"]
            },
            {
                "code": "STR05",
                "phase": "REPORTING",
                "section": "Reporting & Recommendations",
                "name": "Executive Summary & Final Recommendations",
                "description": "Compile comprehensive strategy report with recommendations",
                "estimated_hours": 8.0,
                "deliverables": ["Strategy report", "Executive summary", "Presentation deck"],
                "client_dependencies": ["Final feedback & approvals"]
            }
        ]
    },

    # ========================================================================
    # FINANCIAL ADVISORY
    # ========================================================================
    "FINANCIAL_ADVISORY": {
        "service_type": "FINANCIAL_ADVISORY",
        "service_name": "Financial Advisory Services",
        "description": "Financial advisory including capital raising, fundraising, financial optimization",
        "steps": [
            {
                "code": "FIN01",
                "phase": "PLANNING",
                "section": "Financial Planning & Analysis",
                "name": "Financial Assessment & Baseline",
                "description": "Assess current financial position and identify improvement opportunities",
                "estimated_hours": 10.0,
                "deliverables": ["Financial assessment report", "Baseline metrics", "Improvement opportunities"],
                "client_dependencies": ["Financial statements", "Banking relationships", "Historical data"]
            },
            {
                "code": "FIN02",
                "phase": "EXECUTION",
                "section": "Financial Planning & Analysis",
                "name": "Capital Structure Optimization",
                "description": "Develop optimal capital structure recommendations",
                "estimated_hours": 14.0,
                "deliverables": ["Capital structure analysis", "Financing options", "Debt/equity recommendations"],
                "client_dependencies": ["Financial projections", "Market conditions", "Lender requirements"]
            },
            {
                "code": "FIN03",
                "phase": "EXECUTION",
                "section": "Capital Raising",
                "name": "Fundraising Strategy & Investor Targeting",
                "description": "Develop fundraising strategy and identify potential investors",
                "estimated_hours": 12.0,
                "deliverables": ["Fundraising strategy", "Investor dataroom", "Pitch deck"],
                "client_dependencies": ["Business plan", "Financial projections", "Investment criteria"]
            },
            {
                "code": "FIN04",
                "phase": "ANALYSIS",
                "section": "Capital Raising",
                "name": "Term Sheet Negotiation & Documentation",
                "description": "Support term sheet negotiation and documentation",
                "estimated_hours": 8.0,
                "deliverables": ["Term sheet summary", "Key terms analysis", "Legal documentation"],
                "client_dependencies": ["Investor proposals", "Legal support", "Board approval"]
            },
            {
                "code": "FIN05",
                "phase": "REPORTING",
                "section": "Financial Optimization",
                "name": "Financial Optimization Recommendations",
                "description": "Provide optimization recommendations for cash flow and profitability",
                "estimated_hours": 6.0,
                "deliverables": ["Optimization report", "Cost reduction plan", "Cash management strategy"],
                "client_dependencies": ["Financial data", "Operational insights"]
            }
        ]
    },

    # ========================================================================
    # M&A ADVISORY (MERGERS & ACQUISITIONS)
    # ========================================================================
    "M_AND_A": {
        "service_type": "M_AND_A",
        "service_name": "M&A Advisory Services",
        "description": "Mergers, acquisitions, and transaction advisory",
        "steps": [
            {
                "code": "MAA01",
                "phase": "PLANNING",
                "section": "M&A Strategy",
                "name": "M&A Strategy & Target Identification",
                "description": "Develop M&A strategy and identify acquisition targets",
                "estimated_hours": 10.0,
                "deliverables": ["M&A strategy document", "Target list", "Initial screening criteria"],
                "client_dependencies": ["Strategic objectives", "Acquisition criteria", "Budget constraints"]
            },
            {
                "code": "MAA02",
                "phase": "EXECUTION",
                "section": "M&A Strategy",
                "name": "Preliminary Target Evaluation & Valuation",
                "description": "Conduct preliminary evaluation and valuation of targets",
                "estimated_hours": 8.0,
                "deliverables": ["Valuation analysis", "Target assessment report", "Investment recommendation"],
                "client_dependencies": ["Target financial data", "Market data", "Comparable transactions"]
            },
            {
                "code": "MAA03",
                "phase": "ANALYSIS",
                "section": "Transaction Support",
                "name": "Offer Development & Negotiation Support",
                "description": "Support offer development and negotiation process",
                "estimated_hours": 12.0,
                "deliverables": ["Offer summary", "Negotiation framework", "Deal structure recommendations"],
                "client_dependencies": ["Target data", "Board decisions", "Legal input"]
            },
            {
                "code": "MAA04",
                "phase": "ANALYSIS",
                "section": "Transaction Support",
                "name": "Deal Documentation & Closing Support",
                "description": "Support transaction documentation and deal closure",
                "estimated_hours": 6.0,
                "deliverables": ["Deal documentation summary", "Closing checklist", "Post-closing items"],
                "client_dependencies": ["Legal documentation", "Regulatory approvals", "Financing commitment"]
            },
            {
                "code": "MAA05",
                "phase": "CLOSURE",
                "section": "Post-Deal Integration",
                "name": "Integration Planning & Post-Close Support",
                "description": "Develop integration plan and provide post-close support",
                "estimated_hours": 8.0,
                "deliverables": ["Integration plan", "Integration roadmap", "100-day plan"],
                "client_dependencies": ["Synergy identification", "Resource planning", "Timeline"]
            }
        ]
    },

    # ========================================================================
    # DUE DILIGENCE
    # ========================================================================
    "DUE_DILIGENCE": {
        "service_type": "DUE_DILIGENCE",
        "service_name": "Due Diligence Services",
        "description": "Financial, operational, and legal due diligence",
        "steps": [
            {
                "code": "DD01",
                "phase": "PLANNING",
                "section": "Due Diligence Planning",
                "name": "Engagement Setup & Scope Definition",
                "description": "Define due diligence scope, timeline, and team",
                "estimated_hours": 6.0,
                "deliverables": ["Engagement letter", "DD plan", "Information request list"],
                "client_dependencies": ["Deal scope", "Timeline", "Access requirements"]
            },
            {
                "code": "DD02",
                "phase": "EXECUTION",
                "section": "Financial Analysis",
                "name": "Financial Information Gathering & Organization",
                "description": "Gather and organize target financial information",
                "estimated_hours": 8.0,
                "deliverables": ["Data room organization", "Document index", "Information checklist"],
                "client_dependencies": ["Target cooperation", "Document access", "System information"]
            },
            {
                "code": "DD03",
                "phase": "EXECUTION",
                "section": "Financial Analysis",
                "name": "Financial Performance Analysis & Normalization",
                "description": "Analyze historical financials and normalize earnings",
                "estimated_hours": 12.0,
                "deliverables": ["Normalized EBITDA analysis", "Trend analysis", "Working capital analysis"],
                "client_dependencies": ["Complete financial data", "Management accounts", "Historical records"]
            },
            {
                "code": "DD04",
                "phase": "ANALYSIS",
                "section": "Risk Assessment",
                "name": "Risk Identification & Assessment",
                "description": "Identify and assess financial, operational, and compliance risks",
                "estimated_hours": 10.0,
                "deliverables": ["Risk register", "Risk matrix", "Impact assessment"],
                "client_dependencies": ["Operational data", "Compliance information", "Management interviews"]
            },
            {
                "code": "DD05",
                "phase": "ANALYSIS",
                "section": "Specialist Reviews",
                "name": "Tax, Legal & Operational Reviews (Specialist Input)",
                "description": "Coordinate specialist reviews for tax, legal, and operational areas",
                "estimated_hours": 14.0,
                "deliverables": ["Tax summary", "Legal review summary", "Operational findings"],
                "client_dependencies": ["Tax records", "Legal documents", "Operational processes"]
            },
            {
                "code": "DD06",
                "phase": "REPORTING",
                "section": "Reporting & Presentation",
                "name": "Due Diligence Report Compilation & Presentation",
                "description": "Compile comprehensive DD report and present findings",
                "estimated_hours": 8.0,
                "deliverables": ["DD report", "Presentation", "Executive summary"],
                "client_dependencies": ["Final feedback", "Clarifications", "Approvals"]
            }
        ]
    },

    # ========================================================================
    # VALUATION & APPRAISALS
    # ========================================================================
    "VALUATION": {
        "service_type": "VALUATION",
        "service_name": "Valuation & Appraisal Services",
        "description": "Business valuation, asset appraisals, and fairness opinions",
        "steps": [
            {
                "code": "VAL01",
                "phase": "PLANNING",
                "section": "Valuation Planning",
                "name": "Valuation Purpose & Methodology Definition",
                "description": "Define valuation purpose, standard of value, and applicable methodologies",
                "estimated_hours": 6.0,
                "deliverables": ["Valuation engagement letter", "Methodology note", "Standards reference"],
                "client_dependencies": ["Valuation purpose", "Standard of value", "Scope definition"]
            },
            {
                "code": "VAL02",
                "phase": "EXECUTION",
                "section": "Information Gathering",
                "name": "Financial & Business Information Gathering",
                "description": "Gather comprehensive business and financial data",
                "estimated_hours": 8.0,
                "deliverables": ["Information memorandum", "Data compilation", "Interview notes"],
                "client_dependencies": ["Financial statements", "Business plan", "Market data"]
            },
            {
                "code": "VAL03",
                "phase": "ANALYSIS",
                "section": "Valuation Analysis",
                "name": "Income Approach & DCF Valuation",
                "description": "Perform income approach valuation using DCF methodology",
                "estimated_hours": 10.0,
                "deliverables": ["DCF model", "Discount rate analysis", "Sensitivity analysis"],
                "client_dependencies": ["Financial projections", "Market assumptions", "Risk assessment"]
            },
            {
                "code": "VAL04",
                "phase": "ANALYSIS",
                "section": "Valuation Analysis",
                "name": "Market & Asset Approach Valuation",
                "description": "Perform market and asset approach valuations",
                "estimated_hours": 8.0,
                "deliverables": ["Comparable analysis", "Market multiples", "Asset valuation"],
                "client_dependencies": ["Comparable companies", "Transaction data", "Asset register"]
            },
            {
                "code": "VAL05",
                "phase": "ANALYSIS",
                "section": "Valuation Analysis",
                "name": "Valuation Reconciliation & Conclusion",
                "description": "Reconcile multiple approaches and determine final valuation",
                "estimated_hours": 6.0,
                "deliverables": ["Valuation summary", "Conclusion of value", "Supporting schedules"],
                "client_dependencies": ["Multiple approach results", "Discounts/adjustments"]
            },
            {
                "code": "VAL06",
                "phase": "REPORTING",
                "section": "Reporting",
                "name": "Valuation Report & Documentation",
                "description": "Prepare comprehensive valuation report and documentation",
                "estimated_hours": 6.0,
                "deliverables": ["Valuation report", "Working papers", "Expert opinion letter"],
                "client_dependencies": ["Final adjustments", "Report formatting", "Legal review"]
            }
        ]
    },

    # ========================================================================
    # RESTRUCTURING ADVISORY
    # ========================================================================
    "RESTRUCTURING": {
        "service_type": "RESTRUCTURING",
        "service_name": "Restructuring & Turnaround Advisory",
        "description": "Operational and financial restructuring, turnaround planning",
        "steps": [
            {
                "code": "RES01",
                "phase": "PLANNING",
                "section": "Restructuring Assessment",
                "name": "Financial & Operational Distress Assessment",
                "description": "Assess financial health and identify restructuring needs",
                "estimated_hours": 10.0,
                "deliverables": ["Distress assessment", "Cash flow analysis", "Restructuring options"],
                "client_dependencies": ["Financial data", "Operational metrics", "Stakeholder input"]
            },
            {
                "code": "RES02",
                "phase": "EXECUTION",
                "section": "Restructuring Planning",
                "name": "Operational Restructuring Plan Development",
                "description": "Develop detailed operational improvement plan",
                "estimated_hours": 12.0,
                "deliverables": ["Restructuring plan", "Process improvements", "Cost reduction plan"],
                "client_dependencies": ["Process documentation", "Operational data", "Management input"]
            },
            {
                "code": "RES03",
                "phase": "EXECUTION",
                "section": "Restructuring Planning",
                "name": "Financial Restructuring & Refinancing",
                "description": "Develop financial restructuring and refinancing strategy",
                "estimated_hours": 10.0,
                "deliverables": ["Refinancing proposal", "Debt restructuring plan", "Liquidity plan"],
                "client_dependencies": ["Debt schedule", "Banking relationships", "Financial projections"]
            },
            {
                "code": "RES04",
                "phase": "ANALYSIS",
                "section": "Implementation Support",
                "name": "Restructuring Implementation & Monitoring",
                "description": "Support restructuring implementation and track progress",
                "estimated_hours": 16.0,
                "deliverables": ["Implementation progress reports", "KPI dashboard", "Adjustment recommendations"],
                "client_dependencies": ["Management cooperation", "Stakeholder buy-in", "Funding commitment"]
            },
            {
                "code": "RES05",
                "phase": "REPORTING",
                "section": "Reporting",
                "name": "Restructuring Results & Lessons Learned",
                "description": "Document restructuring results and lessons learned",
                "estimated_hours": 4.0,
                "deliverables": ["Results report", "Lessons learned", "Recommendations"],
                "client_dependencies": ["Final data", "Stakeholder feedback"]
            }
        ]
    },

    # ========================================================================
    # BUSINESS PLANNING
    # ========================================================================
    "BUSINESS_PLANNING": {
        "service_type": "BUSINESS_PLANNING",
        "service_name": "Business Planning & Development",
        "description": "Business plan development, strategic planning, expansion planning",
        "steps": [
            {
                "code": "BPL01",
                "phase": "PLANNING",
                "section": "Planning Preparation",
                "name": "Business Plan Scope & Framework Definition",
                "description": "Define business plan scope, format, and planning framework",
                "estimated_hours": 6.0,
                "deliverables": ["Planning framework", "Template", "Timeline"],
                "client_dependencies": ["Business context", "Plan purpose", "Audience"]
            },
            {
                "code": "BPL02",
                "phase": "EXECUTION",
                "section": "Plan Development",
                "name": "Executive Summary & Company Overview",
                "description": "Develop executive summary and company overview",
                "estimated_hours": 8.0,
                "deliverables": ["Executive summary", "Company overview", "Management team profiles"],
                "client_dependencies": ["Company information", "Strategic direction"]
            },
            {
                "code": "BPL03",
                "phase": "EXECUTION",
                "section": "Plan Development",
                "name": "Market Analysis & Go-to-Market Strategy",
                "description": "Conduct market analysis and develop go-to-market strategy",
                "estimated_hours": 12.0,
                "deliverables": ["Market analysis", "Customer segments", "Marketing strategy"],
                "client_dependencies": ["Market data", "Customer insights", "Competitive info"]
            },
            {
                "code": "BPL04",
                "phase": "ANALYSIS",
                "section": "Financial Projections",
                "name": "Financial Projections & Unit Economics",
                "description": "Develop financial projections and unit economics analysis",
                "estimated_hours": 10.0,
                "deliverables": ["3-5 year financials", "Unit economics", "Key assumptions"],
                "client_dependencies": ["Historical data", "Assumptions", "Market insights"]
            },
            {
                "code": "BPL05",
                "phase": "ANALYSIS",
                "section": "Risk & Implementation",
                "name": "Risk Analysis & Mitigation Strategy",
                "description": "Identify risks and develop mitigation strategies",
                "estimated_hours": 6.0,
                "deliverables": ["Risk register", "Mitigation plan", "Contingencies"],
                "client_dependencies": ["Risk identification", "Mitigation options"]
            },
            {
                "code": "BPL06",
                "phase": "REPORTING",
                "section": "Documentation & Approval",
                "name": "Business Plan Finalization & Board Approval",
                "description": "Finalize business plan and obtain board approval",
                "estimated_hours": 4.0,
                "deliverables": ["Final business plan", "Presentation", "Board approval"],
                "client_dependencies": ["Stakeholder feedback", "Final approvals"]
            }
        ]
    },

    # ========================================================================
    # RISK MANAGEMENT
    # ========================================================================
    "RISK_MANAGEMENT": {
        "service_type": "RISK_MANAGEMENT",
        "service_name": "Risk Management Advisory",
        "description": "Risk assessment, management, and governance advisory",
        "steps": [
            {
                "code": "RIS01",
                "phase": "PLANNING",
                "section": "Risk Assessment",
                "name": "Risk Universe Definition & Mapping",
                "description": "Define risk universe and map organizational risks",
                "estimated_hours": 8.0,
                "deliverables": ["Risk universe", "Risk map", "Risk categories"],
                "client_dependencies": ["Organization structure", "Strategic objectives", "Key processes"]
            },
            {
                "code": "RIS02",
                "phase": "EXECUTION",
                "section": "Risk Assessment",
                "name": "Risk Assessment & Scoring",
                "description": "Conduct risk assessment and develop risk scoring",
                "estimated_hours": 10.0,
                "deliverables": ["Risk assessment results", "Risk heatmap", "Risk scoring framework"],
                "client_dependencies": ["Stakeholder interviews", "Data access", "Historical incidents"]
            },
            {
                "code": "RIS03",
                "phase": "ANALYSIS",
                "section": "Risk Management Framework",
                "name": "Risk Management Framework & Policies",
                "description": "Develop risk management framework and governance policies",
                "estimated_hours": 12.0,
                "deliverables": ["Risk framework", "Risk policies", "Governance structure"],
                "client_dependencies": ["Best practices", "Regulatory requirements", "Organization culture"]
            },
            {
                "code": "RIS04",
                "phase": "ANALYSIS",
                "section": "Controls & Monitoring",
                "name": "Risk Controls & Monitoring System Design",
                "description": "Design risk controls and monitoring systems",
                "estimated_hours": 10.0,
                "deliverables": ["Control design", "Monitoring dashboard", "KRI definitions"],
                "client_dependencies": ["System capabilities", "Process flows", "Resource availability"]
            },
            {
                "code": "RIS05",
                "phase": "REPORTING",
                "section": "Documentation & Training",
                "name": "Documentation & Training Program",
                "description": "Develop documentation and training program",
                "estimated_hours": 6.0,
                "deliverables": ["Documented framework", "Training materials", "Implementation guide"],
                "client_dependencies": ["Feedback", "Training schedule", "Rollout plan"]
            }
        ]
    },

    # ========================================================================
    # FEASIBILITY STUDIES & MARKET RESEARCH
    # ========================================================================
    "FEASIBILITY_STUDIES": {
        "service_type": "FEASIBILITY_STUDIES",
        "service_name": "Feasibility Studies & Market Research",
        "description": "Project feasibility analysis, market research, opportunity assessment",
        "steps": [
            {
                "code": "FEA01",
                "phase": "PLANNING",
                "section": "Project Definition",
                "name": "Project Scope & Feasibility Study Framework",
                "description": "Define project scope and feasibility study approach",
                "estimated_hours": 6.0,
                "deliverables": ["Feasibility framework", "Study plan", "Success criteria"],
                "client_dependencies": ["Project description", "Success definition", "Constraints"]
            },
            {
                "code": "FEA02",
                "phase": "EXECUTION",
                "section": "Market Research",
                "name": "Market Research & Demand Analysis",
                "description": "Conduct market research and analyze demand potential",
                "estimated_hours": 10.0,
                "deliverables": ["Market research report", "Demand analysis", "Market opportunity size"],
                "client_dependencies": ["Market data", "Customer interviews", "Competitor analysis"]
            },
            {
                "code": "FEA03",
                "phase": "EXECUTION",
                "section": "Technical Analysis",
                "name": "Technical & Operational Feasibility",
                "description": "Assess technical and operational feasibility",
                "estimated_hours": 8.0,
                "deliverables": ["Technical assessment", "Operational plan", "Resource requirements"],
                "client_dependencies": ["Technical specifications", "Process expertise", "Resource data"]
            },
            {
                "code": "FEA04",
                "phase": "ANALYSIS",
                "section": "Financial & Risk Analysis",
                "name": "Financial Analysis & Risk Assessment",
                "description": "Analyze financial viability and assess risks",
                "estimated_hours": 10.0,
                "deliverables": ["Financial model", "ROI analysis", "Risk assessment"],
                "client_dependencies": ["Cost estimates", "Revenue assumptions", "Risk factors"]
            },
            {
                "code": "FEA05",
                "phase": "REPORTING",
                "section": "Recommendations",
                "name": "Feasibility Conclusion & Recommendations",
                "description": "Provide feasibility conclusion and recommendations",
                "estimated_hours": 4.0,
                "deliverables": ["Feasibility conclusion", "Recommendations", "Next steps"],
                "client_dependencies": ["Stakeholder input", "Decision criteria"]
            }
        ]
    }
}


# ==================== PYDANTIC SCHEMAS ====================

class AdvisoryWorkStepCreate(BaseModel):
    """Create advisory work step selection"""
    engagement_id: int
    service_type: AdvisoryServiceTypeEnum
    selected_steps: List[str] = Field(..., description="List of step codes to enable (e.g., ['STR01', 'STR02'])")
    start_date: datetime = Field(default_factory=datetime.now)
    
    class Config:
        from_attributes = True


class AdvisoryWorkStepOut(BaseModel):
    """Advisory work step output"""
    id: int
    engagement_id: int
    service_type: str
    code: str
    section: str
    name: str
    phase: str
    status: str
    estimated_hours: float
    preparer_id: Optional[int]
    manager_id: Optional[int]
    partner_id: Optional[int]
    created_at: datetime
    updated_at: datetime
    
    class Config:
        from_attributes = True


class AdvisorySignOffSubmit(BaseModel):
    """Submit advisory work step for review"""
    step_id: int
    preparer_notes: str = Field(..., description="Work summary and key findings")
    evidence_files: str = Field(..., description="File references/paths")
    hours_spent: float = Field(..., gt=0, le=50, description="Hours actually spent")
    key_findings: Optional[str] = None
    risks_identified: Optional[str] = None
    client_feedback: Optional[str] = None


class AdvisoryManagerReview(BaseModel):
    """Manager review of submitted work step"""
    signoff_id: int
    manager_notes: str = Field(..., description="Review comments and findings")
    quality_assessment: str = Field(..., description="Quality rating")
    manager_status: str = Field(..., description="APPROVED or NEEDS_REVISION")
    requires_partner_review: bool = Field(default=False)


class AdvisoryPartnerApproval(BaseModel):
    """Partner final approval of work step"""
    signoff_id: int
    partner_notes: str = Field(..., description="Approval comments")
    partner_status: str = Field(..., description="APPROVED or REJECTED")
    recommendations: Optional[str] = None


class AdvisoryReminder(BaseModel):
    """Reminder for pending review/approval"""
    id: int
    engagement_id: int
    step_code: str
    reminder_type: str
    assigned_to_user_id: int
    assigned_to_name: str
    days_overdue: int
    created_at: datetime
    status: str
    
    class Config:
        from_attributes = True


class AdvisorySignOffMatrix(BaseModel):
    """Advisory work steps completion matrix"""
    engagement_id: int
    service_type: str
    total_steps: int
    completed_steps: int
    pending_review_steps: int
    completion_percentage: float
    total_estimated_hours: float
    total_actual_hours: float
    steps_by_phase: Dict[str, int]
    overdue_items: List[Dict[str, Any]]
    next_due_items: List[Dict[str, Any]]


# ==================== API ENDPOINTS ====================

@router.post("/initialize/{engagement_id}")
async def initialize_advisory_steps(
    engagement_id: int,
    request: AdvisoryWorkStepCreate,
    db: Session = Depends(get_db),
    current_user: User = Depends(has_role(["Partner", "Manager", "Admin"]))
):
    """
    Initialize advisory work steps based on selected service type and steps.
    Client needs-based selection enables specific sections.
    """
    engagement = db.query(Engagement).filter(Engagement.id == engagement_id).first()
    if not engagement:
        raise HTTPException(status_code=404, detail="Engagement not found")
    
    # Get service catalog
    if request.service_type.value not in ADVISORY_WORK_STEPS_CATALOG:
        raise HTTPException(status_code=400, detail="Invalid service type")
    
    service_steps = ADVISORY_WORK_STEPS_CATALOG[request.service_type.value]
    
    # Create selected steps only
    created_steps = []
    for step in service_steps["steps"]:
        if step["code"] in request.selected_steps:
            from models import AdvisoryWorkStep
            
            new_step = AdvisoryWorkStep(
                engagement_id=engagement_id,
                service_type=request.service_type.value,
                code=step["code"],
                section=step["section"],
                name=step["name"],
                phase=step["phase"],
                description=step["description"],
                estimated_hours=step["estimated_hours"],
                deliverables=step["deliverables"],
                client_dependencies=step["client_dependencies"],
                status=AdvisorySignOffStatusEnum.NOT_STARTED.value,
                created_by_user_id=current_user.id
            )
            db.add(new_step)
            created_steps.append(new_step)
    
    db.commit()
    
    return {
        "message": f"Advisory work steps initialized for {request.service_type.value}",
        "engagement_id": engagement_id,
        "service_type": request.service_type.value,
        "selected_steps": request.selected_steps,
        "total_steps": len(created_steps),
        "total_estimated_hours": sum(s.estimated_hours for s in created_steps)
    }


@router.get("/steps/{engagement_id}")
async def list_advisory_steps(
    engagement_id: int,
    service_type: Optional[str] = None,
    phase: Optional[str] = None,
    section: Optional[str] = None,
    status: Optional[str] = None,
    db: Session = Depends(get_db),
    current_user: User = Depends(has_role(["Partner", "Manager", "Associate", "Admin"]))
):
    """
    List advisory work steps with filtering by phase, section, or status.
    Enables client needs-based view of enabled sections.
    """
    from models import AdvisoryWorkStep
    
    query = db.query(AdvisoryWorkStep).filter(
        AdvisoryWorkStep.engagement_id == engagement_id
    )
    
    if service_type:
        query = query.filter(AdvisoryWorkStep.service_type == service_type)
    if phase:
        query = query.filter(AdvisoryWorkStep.phase == phase)
    if section:
        query = query.filter(AdvisoryWorkStep.section == section)
    if status:
        query = query.filter(AdvisoryWorkStep.status == status)
    
    steps = query.order_by(AdvisoryWorkStep.phase, AdvisoryWorkStep.code).all()
    
    return {
        "engagement_id": engagement_id,
        "total_steps": len(steps),
        "steps": [
            {
                "id": s.id,
                "code": s.code,
                "section": s.section,
                "name": s.name,
                "phase": s.phase,
                "status": s.status,
                "estimated_hours": s.estimated_hours,
                "deliverables": s.deliverables,
                "client_dependencies": s.client_dependencies
            }
            for s in steps
        ]
    }


@router.post("/submit")
async def submit_advisory_work(
    request: AdvisorySignOffSubmit,
    db: Session = Depends(get_db),
    current_user: User = Depends(has_role(["Associate", "Senior Associate", "Admin"]))
):
    """
    Submit advisory work step for manager review.
    Records preparer evidence and findings.
    """
    from models import AdvisoryWorkStep, AdvisorySignOff, AdvisoryReminder
    
    step = db.query(AdvisoryWorkStep).filter(AdvisoryWorkStep.id == request.step_id).first()
    if not step:
        raise HTTPException(status_code=404, detail="Work step not found")
    
    # Create sign-off record
    signoff = AdvisorySignOff(
        step_id=request.step_id,
        engagement_id=step.engagement_id,
        preparer_id=current_user.id,
        preparer_submission_date=datetime.now(),
        preparer_notes=request.preparer_notes,
        preparer_evidence_files=request.evidence_files,
        preparer_hours_spent=request.hours_spent,
        preparer_key_findings=request.key_findings,
        preparer_risks_identified=request.risks_identified,
        preparer_status="SUBMITTED"
    )
    db.add(signoff)
    
    # Update step status
    step.status = AdvisorySignOffStatusEnum.PENDING_MANAGER_REVIEW.value
    step.preparer_id = current_user.id
    
    # Create manager reminder
    manager_reminder = AdvisoryReminder(
        engagement_id=step.engagement_id,
        step_code=step.code,
        reminder_type=AdvisoryReminderTypeEnum.MANAGER_REVIEW_AWAITING.value,
        assigned_to_role="Manager",
        created_at=datetime.now()
    )
    db.add(manager_reminder)
    
    db.commit()
    
    return {
        "message": "Work submitted for manager review",
        "signoff_id": signoff.id,
        "step_code": step.code,
        "status": "PENDING_MANAGER_REVIEW",
        "submitted_by": current_user.email
    }


@router.post("/review")
async def review_advisory_work(
    request: AdvisoryManagerReview,
    db: Session = Depends(get_db),
    current_user: User = Depends(has_role(["Manager", "Partner", "Admin"]))
):
    """
    Manager review of submitted advisory work.
    Can approve or request revision.
    Escalates to partner if needed.
    """
    from models import AdvisorySignOff, AdvisoryWorkStep, AdvisoryReminder
    
    signoff = db.query(AdvisorySignOff).filter(AdvisorySignOff.id == request.signoff_id).first()
    if not signoff:
        raise HTTPException(status_code=404, detail="Sign-off not found")
    
    step = db.query(AdvisoryWorkStep).filter(AdvisoryWorkStep.id == signoff.step_id).first()
    
    # Update sign-off with review
    signoff.manager_id = current_user.id
    signoff.manager_review_date = datetime.now()
    signoff.manager_notes = request.manager_notes
    signoff.quality_assessment = request.quality_assessment
    signoff.manager_status = request.manager_status
    
    if request.manager_status == "APPROVED":
        if request.requires_partner_review:
            step.status = AdvisorySignOffStatusEnum.PENDING_PARTNER_APPROVAL.value
            # Create partner reminder
            partner_reminder = AdvisoryReminder(
                engagement_id=step.engagement_id,
                step_code=step.code,
                reminder_type=AdvisoryReminderTypeEnum.PARTNER_APPROVAL_AWAITING.value,
                assigned_to_role="Partner",
                created_at=datetime.now()
            )
            db.add(partner_reminder)
        else:
            step.status = AdvisorySignOffStatusEnum.SIGNED_OFF.value
            step.manager_id = current_user.id
    else:
        step.status = AdvisorySignOffStatusEnum.NEEDS_REVISION.value
        # Create revision reminder for preparer
        revision_reminder = AdvisoryReminder(
            engagement_id=step.engagement_id,
            step_code=step.code,
            reminder_type=AdvisoryReminderTypeEnum.REVISION_REQUIRED.value,
            assigned_to_user_id=signoff.preparer_id,
            created_at=datetime.now()
        )
        db.add(revision_reminder)
    
    db.commit()
    
    return {
        "message": "Review completed",
        "signoff_id": signoff.id,
        "manager_status": request.manager_status,
        "next_status": step.status,
        "reviewed_by": current_user.email
    }


@router.post("/partner-approve")
async def partner_approval_advisory(
    request: AdvisoryPartnerApproval,
    db: Session = Depends(get_db),
    current_user: User = Depends(has_role(["Partner", "Admin"]))
):
    """
    Partner final approval of advisory work step.
    Completes the sign-off approval chain.
    """
    from models import AdvisorySignOff, AdvisoryWorkStep
    
    signoff = db.query(AdvisorySignOff).filter(AdvisorySignOff.id == request.signoff_id).first()
    if not signoff:
        raise HTTPException(status_code=404, detail="Sign-off not found")
    
    step = db.query(AdvisoryWorkStep).filter(AdvisoryWorkStep.id == signoff.step_id).first()
    
    # Update with partner approval
    signoff.partner_id = current_user.id
    signoff.partner_approval_date = datetime.now()
    signoff.partner_notes = request.partner_notes
    signoff.partner_status = request.partner_status
    signoff.recommendations = request.recommendations
    
    if request.partner_status == "APPROVED":
        step.status = AdvisorySignOffStatusEnum.SIGNED_OFF.value
        step.partner_id = current_user.id
    else:
        step.status = AdvisorySignOffStatusEnum.REJECTED.value
    
    db.commit()
    
    return {
        "message": "Partner approval completed",
        "signoff_id": signoff.id,
        "partner_status": request.partner_status,
        "final_status": step.status,
        "approved_by": current_user.email
    }


@router.get("/matrix/{engagement_id}")
async def advisory_completion_matrix(
    engagement_id: int,
    db: Session = Depends(get_db),
    current_user: User = Depends(has_role(["Partner", "Manager", "Admin"]))
):
    """
    Get advisory work steps completion matrix.
    Shows status, completion %, and overdue items.
    """
    from models import AdvisoryWorkStep
    
    steps = db.query(AdvisoryWorkStep).filter(
        AdvisoryWorkStep.engagement_id == engagement_id
    ).all()
    
    total_steps = len(steps)
    completed = len([s for s in steps if s.status == AdvisorySignOffStatusEnum.SIGNED_OFF.value])
    pending_review = len([s for s in steps if "PENDING" in s.status])
    
    total_estimated_hours = sum(s.estimated_hours for s in steps)
    
    phases = {}
    for step in steps:
        if step.phase not in phases:
            phases[step.phase] = 0
        if step.status == AdvisorySignOffStatusEnum.SIGNED_OFF.value:
            phases[step.phase] += 1
    
    # Find overdue items
    overdue = []
    for step in steps:
        if step.status in [AdvisorySignOffStatusEnum.PENDING_MANAGER_REVIEW.value, 
                           AdvisorySignOffStatusEnum.PENDING_PARTNER_APPROVAL.value]:
            overdue.append({
                "code": step.code,
                "name": step.name,
                "status": step.status,
                "section": step.section
            })
    
    return {
        "engagement_id": engagement_id,
        "total_steps": total_steps,
        "completed_steps": completed,
        "pending_review_steps": pending_review,
        "completion_percentage": round((completed / total_steps * 100) if total_steps > 0 else 0, 1),
        "total_estimated_hours": total_estimated_hours,
        "steps_by_phase": phases,
        "overdue_items": overdue
    }


@router.get("/pending/{user_id}")
async def pending_advisory_items(
    user_id: int,
    db: Session = Depends(get_db),
    current_user: User = Depends(has_role(["Manager", "Partner", "Admin"]))
):
    """
    Get pending advisory work items assigned to user.
    Shows items awaiting manager/partner review or approval.
    """
    from models import AdvisoryReminder
    
    reminders = db.query(AdvisoryReminder).filter(
        AdvisoryReminder.assigned_to_user_id == user_id,
        AdvisoryReminder.status.in_(["PENDING", "OVERDUE"])
    ).order_by(AdvisoryReminder.created_at).all()
    
    return {
        "user_id": user_id,
        "total_pending": len(reminders),
        "reminders": [
            {
                "reminder_id": r.id,
                "engagement_id": r.engagement_id,
                "step_code": r.step_code,
                "reminder_type": r.reminder_type,
                "created_date": r.created_at,
                "days_pending": (datetime.now() - r.created_at).days
            }
            for r in reminders
        ]
    }


@router.get("/reminders/{user_id}")
async def get_advisory_reminders(
    user_id: int,
    reminder_type: Optional[str] = None,
    db: Session = Depends(get_db),
    current_user: User = Depends(has_role(["Manager", "Partner", "Associate", "Admin"]))
):
    """
    Get all reminders for user including pending reviews/approvals.
    Supports filtering by reminder type.
    """
    from models import AdvisoryReminder
    
    query = db.query(AdvisoryReminder).filter(
        AdvisoryReminder.assigned_to_user_id == user_id
    )
    
    if reminder_type:
        query = query.filter(AdvisoryReminder.reminder_type == reminder_type)
    
    reminders = query.order_by(desc(AdvisoryReminder.created_at)).all()
    
    return {
        "user_id": user_id,
        "total_reminders": len(reminders),
        "reminders": [
            {
                "reminder_id": r.id,
                "engagement_id": r.engagement_id,
                "step_code": r.step_code,
                "reminder_type": r.reminder_type,
                "status": r.status,
                "created_at": r.created_at,
                "days_pending": (datetime.now() - r.created_at).days
            }
            for r in reminders
        ]
    }


@router.put("/reminders/{reminder_id}/acknowledge")
async def acknowledge_advisory_reminder(
    reminder_id: int,
    db: Session = Depends(get_db),
    current_user: User = Depends(has_role(["Manager", "Partner", "Admin"]))
):
    """
    Acknowledge/dismiss a reminder.
    """
    from models import AdvisoryReminder
    
    reminder = db.query(AdvisoryReminder).filter(AdvisoryReminder.id == reminder_id).first()
    if not reminder:
        raise HTTPException(status_code=404, detail="Reminder not found")
    
    reminder.status = "ACKNOWLEDGED"
    reminder.acknowledged_at = datetime.now()
    reminder.acknowledged_by_user_id = current_user.id
    
    db.commit()
    
    return {
        "message": "Reminder acknowledged",
        "reminder_id": reminder_id,
        "acknowledged_by": current_user.email
    }


@router.get("/audit-trail/{engagement_id}")
async def advisory_audit_trail(
    engagement_id: int,
    db: Session = Depends(get_db),
    current_user: User = Depends(has_role(["Partner", "Manager", "Admin"]))
):
    """
    Get complete audit trail of all advisory work step actions.
    Shows who did what and when.
    """
    from models import AdvisorySignOff, AdvisoryAuditTrail
    
    signoffs = db.query(AdvisorySignOff).filter(
        AdvisorySignOff.engagement_id == engagement_id
    ).order_by(desc(AdvisorySignOff.updated_at)).all()
    
    audit_trail = []
    for signoff in signoffs:
        if signoff.preparer_id:
            audit_trail.append({
                "action": "SUBMITTED",
                "step_code": signoff.step.code if signoff.step else "N/A",
                "user_id": signoff.preparer_id,
                "timestamp": signoff.preparer_submission_date,
                "notes": signoff.preparer_notes
            })
        if signoff.manager_id:
            audit_trail.append({
                "action": "MANAGER_REVIEWED",
                "step_code": signoff.step.code if signoff.step else "N/A",
                "user_id": signoff.manager_id,
                "timestamp": signoff.manager_review_date,
                "status": signoff.manager_status,
                "notes": signoff.manager_notes
            })
        if signoff.partner_id:
            audit_trail.append({
                "action": "PARTNER_APPROVED",
                "step_code": signoff.step.code if signoff.step else "N/A",
                "user_id": signoff.partner_id,
                "timestamp": signoff.partner_approval_date,
                "status": signoff.partner_status,
                "notes": signoff.partner_notes
            })
    
    return {
        "engagement_id": engagement_id,
        "total_actions": len(audit_trail),
        "audit_trail": sorted(audit_trail, key=lambda x: x["timestamp"], reverse=True)
    }


@router.get("/dashboard/{engagement_id}")
async def advisory_dashboard(
    engagement_id: int,
    db: Session = Depends(get_db),
    current_user: User = Depends(has_role(["Partner", "Manager", "Admin"]))
):
    """
    Executive dashboard view of advisory engagement.
    High-level status, completion, and pending items.
    """
    from models import AdvisoryWorkStep
    
    steps = db.query(AdvisoryWorkStep).filter(
        AdvisoryWorkStep.engagement_id == engagement_id
    ).all()
    
    statuses = {}
    for step in steps:
        status = step.status
        statuses[status] = statuses.get(status, 0) + 1
    
    return {
        "engagement_id": engagement_id,
        "total_steps": len(steps),
        "status_breakdown": statuses,
        "completion_percentage": round(
            (statuses.get(AdvisorySignOffStatusEnum.SIGNED_OFF.value, 0) / len(steps) * 100) 
            if len(steps) > 0 else 0, 1
        ),
        "total_estimated_hours": sum(s.estimated_hours for s in steps),
        "sections_enabled": list(set(s.section for s in steps)),
        "next_action_required": "Review pending items" if any(s for s in steps if "PENDING" in s.status) else "All items completed"
    }
