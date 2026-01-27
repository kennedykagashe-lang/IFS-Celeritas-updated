# api/engagement_scoping.py - Engagement Scoping & Audit Framework Module
"""
Engagement Scoping Module for IFS Celeritas
Determines the extent of audit work based on:
- Reporting Framework (IPSAS, IFRS, IFRS for SMEs)
- Engagement Type (Group Audit, Standalone, Less Complex Entity)
- Entity Classification (PIE, Large, Medium, Small)
- Industry/Sector considerations
"""

from datetime import datetime, date
from typing import List, Optional, Dict, Any
from fastapi import APIRouter, Depends, HTTPException, status, Query
from sqlalchemy.orm import Session
from sqlalchemy import func, and_, or_
from pydantic import BaseModel, Field
from enum import Enum

# Absolute imports
from database import get_db
from models import Engagement, Client
from security import User, has_role
from config import settings

router = APIRouter()


# =============================================================================
# ENUMS AND CONSTANTS
# =============================================================================

class ReportingFramework(str, Enum):
    """Applicable Financial Reporting Frameworks"""
    IFRS_FULL = "IFRS_FULL"
    IFRS_SME = "IFRS_SME"
    IPSAS_ACCRUAL = "IPSAS_ACCRUAL"
    IPSAS_CASH = "IPSAS_CASH"
    LOCAL_GAAP = "LOCAL_GAAP"


class EngagementType(str, Enum):
    """Types of Audit Engagements"""
    GROUP_AUDIT = "GROUP_AUDIT"
    STANDALONE_PIE = "STANDALONE_PIE"  # Public Interest Entity
    STANDALONE_LARGE = "STANDALONE_LARGE"
    STANDALONE_MEDIUM = "STANDALONE_MEDIUM"
    LESS_COMPLEX_ENTITY = "LESS_COMPLEX_ENTITY"
    SPECIAL_PURPOSE = "SPECIAL_PURPOSE"


class EntityClassification(str, Enum):
    """Entity Size/Complexity Classification"""
    PIE = "PIE"  # Public Interest Entity (Listed, Banks, Insurance)
    LARGE = "LARGE"
    MEDIUM = "MEDIUM"
    SMALL = "SMALL"
    MICRO = "MICRO"


class IndustrySector(str, Enum):
    """Industry Sectors with specific audit considerations"""
    FINANCIAL_SERVICES = "FINANCIAL_SERVICES"
    INSURANCE = "INSURANCE"
    MANUFACTURING = "MANUFACTURING"
    RETAIL_TRADE = "RETAIL_TRADE"
    CONSTRUCTION = "CONSTRUCTION"
    REAL_ESTATE = "REAL_ESTATE"
    AGRICULTURE = "AGRICULTURE"
    MINING = "MINING"
    TECHNOLOGY = "TECHNOLOGY"
    HEALTHCARE = "HEALTHCARE"
    EDUCATION = "EDUCATION"
    NGO_NPO = "NGO_NPO"
    GOVERNMENT = "GOVERNMENT"
    UTILITIES = "UTILITIES"
    HOSPITALITY = "HOSPITALITY"
    TRANSPORTATION = "TRANSPORTATION"
    PROFESSIONAL_SERVICES = "PROFESSIONAL_SERVICES"
    OTHER = "OTHER"


class ServiceType(str, Enum):
    """Types of Professional Services"""
    AUDIT = "AUDIT"
    COMPILATION = "COMPILATION"
    TAX = "TAX"
    ADVISORY = "ADVISORY"
    ACCOUNTING = "ACCOUNTING"
    MANAGEMENT_SERVICES = "MANAGEMENT_SERVICES"
    OTHER = "OTHER"


# =============================================================================
# SERVICE TYPE REQUIREMENTS
# =============================================================================

SERVICE_TYPE_REQUIREMENTS = {
    "AUDIT": {
        "name": "Audit & Assurance Services",
        "description": "Independent examination of financial statements to express an opinion",
        "service_categories": [
            {"code": "STATUTORY_AUDIT", "name": "Statutory Audit", "standards": ["ISA 200-810"]},
            {"code": "GROUP_AUDIT", "name": "Group Audit", "standards": ["ISA 600"]},
            {"code": "IPSAS_AUDIT", "name": "Public Sector Audit (IPSAS)", "standards": ["ISSAI", "IPSAS"]},
            {"code": "SPECIAL_PURPOSE", "name": "Special Purpose Audit", "standards": ["ISA 800", "ISA 805"]},
            {"code": "COMPONENT_AUDIT", "name": "Component Audit", "standards": ["ISA 600"]}
        ],
        "applicable_standards": [
            "International Standards on Auditing (ISA)",
            "International Standards on Quality Management (ISQM 1 & 2)",
            "International Standard on Review Engagements (ISRE)",
            "IESBA Code of Ethics"
        ],
        "deliverables": [
            "Auditor's Report",
            "Management Letter",
            "Audit Findings Report",
            "Internal Control Recommendations"
        ],
        "typical_procedures": [
            "Risk assessment procedures",
            "Tests of controls",
            "Substantive procedures",
            "Analytical procedures",
            "Inquiry and observation",
            "External confirmations",
            "Physical inspection"
        ],
        "team_requirements": {
            "engagement_partner": True,
            "eqcr": "Required for PIEs",
            "manager": True,
            "senior": True,
            "staff": "As needed"
        },
        "independence_required": True,
        "regulatory_filings": ["CAG (if public sector)", "CMSA (if listed)", "BOT (if bank)"],
        "effort_level": "High",
        "complexity_factors": [
            "Entity size and complexity",
            "Industry regulations",
            "Group structure",
            "IT environment complexity",
            "Related party transactions"
        ]
    },
    
    "COMPILATION": {
        "name": "Compilation Engagements",
        "description": "Assisting management in presenting financial information without assurance",
        "service_categories": [
            {"code": "ANNUAL_COMPILATION", "name": "Annual Financial Statement Compilation", "standards": ["ISRS 4410"]},
            {"code": "INTERIM_COMPILATION", "name": "Interim Financial Compilation", "standards": ["ISRS 4410"]},
            {"code": "SPECIAL_PURPOSE_COMPILATION", "name": "Special Purpose Compilation", "standards": ["ISRS 4410"]},
            {"code": "PROSPECTIVE_COMPILATION", "name": "Prospective Financial Information", "standards": ["ISAE 3400"]}
        ],
        "applicable_standards": [
            "International Standard on Related Services (ISRS 4410)",
            "IESBA Code of Ethics"
        ],
        "deliverables": [
            "Compilation Report",
            "Compiled Financial Statements",
            "Notes to Financial Statements"
        ],
        "typical_procedures": [
            "Understanding the entity's accounting framework",
            "Compiling financial information provided",
            "Reading compiled statements for obvious misstatements",
            "Ensuring proper classification and presentation"
        ],
        "team_requirements": {
            "engagement_partner": True,
            "eqcr": False,
            "manager": "Optional",
            "senior": True,
            "staff": "As needed"
        },
        "independence_required": False,
        "regulatory_filings": [],
        "effort_level": "Low to Medium",
        "complexity_factors": [
            "Volume of transactions",
            "Complexity of accounting framework",
            "Quality of client records"
        ],
        "key_disclaimers": [
            "No assurance provided",
            "Management responsibility for accuracy",
            "No audit or review performed"
        ]
    },
    
    "TAX": {
        "name": "Tax Services",
        "description": "Tax compliance, planning, and advisory services",
        "service_categories": [
            {"code": "TAX_COMPLIANCE", "name": "Tax Compliance & Filing", "standards": []},
            {"code": "TAX_PLANNING", "name": "Tax Planning & Optimization", "standards": []},
            {"code": "TAX_ADVISORY", "name": "Tax Advisory", "standards": []},
            {"code": "TRANSFER_PRICING", "name": "Transfer Pricing", "standards": ["OECD Guidelines"]},
            {"code": "TAX_DISPUTE", "name": "Tax Dispute Resolution", "standards": []},
            {"code": "VAT_SERVICES", "name": "VAT/GST Services", "standards": []},
            {"code": "INTERNATIONAL_TAX", "name": "International Tax", "standards": []}
        ],
        "applicable_standards": [
            "Tanzania Income Tax Act",
            "Tanzania VAT Act",
            "East African Customs Management Act",
            "Tax Administration Act",
            "OECD Transfer Pricing Guidelines"
        ],
        "deliverables": [
            "Tax Returns (Corporate, VAT, PAYE, WHT)",
            "Tax Computation Schedules",
            "Tax Planning Memoranda",
            "Transfer Pricing Documentation",
            "Tax Health Check Reports",
            "Tax Opinion Letters"
        ],
        "typical_procedures": [
            "Review of financial statements for tax implications",
            "Tax computation and reconciliation",
            "Review of tax compliance obligations",
            "Analysis of tax incentives and reliefs",
            "Transfer pricing analysis",
            "Tax risk assessment"
        ],
        "team_requirements": {
            "engagement_partner": True,
            "tax_manager": True,
            "tax_consultant": True,
            "staff": "As needed"
        },
        "independence_required": False,
        "regulatory_filings": ["TRA filings"],
        "effort_level": "Medium",
        "complexity_factors": [
            "Transaction complexity",
            "Cross-border operations",
            "Industry-specific tax rules",
            "Tax dispute history"
        ],
        "key_tax_types": [
            {"type": "Corporate Income Tax", "rate": "30%", "due_date": "6 months after year end"},
            {"type": "VAT", "rate": "18%", "due_date": "20th of following month"},
            {"type": "PAYE", "rate": "Progressive up to 30%", "due_date": "7th of following month"},
            {"type": "Withholding Tax", "rate": "Various", "due_date": "7th of following month"},
            {"type": "Skills Development Levy", "rate": "4.5%", "due_date": "7th of following month"}
        ]
    },
    
    "ADVISORY": {
        "name": "Advisory & Consulting Services",
        "description": "Business advisory, consulting, and specialized professional services",
        "service_categories": [
            {"code": "BUSINESS_ADVISORY", "name": "Business Advisory", "standards": []},
            {"code": "TRANSACTION_ADVISORY", "name": "Transaction Advisory (M&A)", "standards": []},
            {"code": "DUE_DILIGENCE", "name": "Due Diligence", "standards": []},
            {"code": "VALUATION", "name": "Business Valuation", "standards": ["IVS"]},
            {"code": "FORENSIC", "name": "Forensic & Investigation", "standards": []},
            {"code": "RISK_ADVISORY", "name": "Risk Advisory", "standards": ["COSO ERM"]},
            {"code": "IT_ADVISORY", "name": "IT & Digital Advisory", "standards": ["COBIT"]},
            {"code": "RESTRUCTURING", "name": "Restructuring & Turnaround", "standards": []},
            {"code": "INTERNAL_AUDIT", "name": "Internal Audit Outsourcing", "standards": ["IIA Standards"]}
        ],
        "applicable_standards": [
            "International Valuation Standards (IVS)",
            "COSO Enterprise Risk Management Framework",
            "IIA International Standards for Professional Practice",
            "COBIT Framework"
        ],
        "deliverables": [
            "Advisory Reports",
            "Due Diligence Reports",
            "Valuation Reports",
            "Forensic Investigation Reports",
            "Risk Assessment Reports",
            "Process Improvement Recommendations",
            "Strategic Plans"
        ],
        "typical_procedures": [
            "Stakeholder interviews",
            "Document review and analysis",
            "Industry benchmarking",
            "Financial analysis",
            "Process mapping",
            "Risk identification and assessment",
            "Recommendation development"
        ],
        "team_requirements": {
            "engagement_partner": True,
            "subject_matter_expert": True,
            "manager": True,
            "analysts": "As needed"
        },
        "independence_required": "Depends on engagement",
        "regulatory_filings": [],
        "effort_level": "Variable",
        "complexity_factors": [
            "Scope of engagement",
            "Industry complexity",
            "Stakeholder expectations",
            "Timeline constraints"
        ]
    },
    
    "ACCOUNTING": {
        "name": "Accounting & Bookkeeping Services",
        "description": "Outsourced accounting, bookkeeping, and financial reporting services",
        "service_categories": [
            {"code": "BOOKKEEPING", "name": "Bookkeeping Services", "standards": []},
            {"code": "PAYROLL", "name": "Payroll Processing", "standards": []},
            {"code": "FINANCIAL_REPORTING", "name": "Financial Reporting", "standards": ["IFRS", "IPSAS"]},
            {"code": "MANAGEMENT_ACCOUNTS", "name": "Management Accounts Preparation", "standards": []},
            {"code": "ACCOUNTS_RECEIVABLE", "name": "Accounts Receivable Management", "standards": []},
            {"code": "ACCOUNTS_PAYABLE", "name": "Accounts Payable Management", "standards": []},
            {"code": "BANK_RECONCILIATION", "name": "Bank Reconciliation Services", "standards": []},
            {"code": "CFO_SERVICES", "name": "Outsourced CFO Services", "standards": []}
        ],
        "applicable_standards": [
            "IFRS / IFRS for SMEs",
            "IPSAS (for public sector)",
            "Local GAAP",
            "Employment and Labour Laws (Payroll)"
        ],
        "deliverables": [
            "Monthly/Quarterly Financial Statements",
            "Management Reports",
            "Bank Reconciliation Reports",
            "Payroll Reports",
            "Aged Receivables/Payables Reports",
            "Cash Flow Statements",
            "Budget vs Actual Reports"
        ],
        "typical_procedures": [
            "Transaction recording and classification",
            "Bank reconciliation",
            "Accounts reconciliation",
            "Journal entries preparation",
            "Financial statement preparation",
            "Payroll processing",
            "Statutory returns preparation"
        ],
        "team_requirements": {
            "engagement_partner": True,
            "manager": True,
            "accountants": True,
            "bookkeepers": True
        },
        "independence_required": False,
        "regulatory_filings": ["Statutory filings as required"],
        "effort_level": "Ongoing/Recurring",
        "complexity_factors": [
            "Transaction volume",
            "Number of entities",
            "Multi-currency operations",
            "Complexity of chart of accounts"
        ],
        "software_commonly_used": [
            "QuickBooks",
            "Sage",
            "Tally",
            "SAP Business One",
            "Microsoft Dynamics"
        ]
    },
    
    "MANAGEMENT_SERVICES": {
        "name": "Management Consulting Services",
        "description": "Strategic management consulting and organizational development services",
        "service_categories": [
            {"code": "STRATEGY", "name": "Strategic Planning", "standards": []},
            {"code": "OPERATIONS", "name": "Operations Improvement", "standards": ["Lean", "Six Sigma"]},
            {"code": "HR_CONSULTING", "name": "HR & Organization Development", "standards": []},
            {"code": "CHANGE_MANAGEMENT", "name": "Change Management", "standards": []},
            {"code": "PROJECT_MANAGEMENT", "name": "Project Management", "standards": ["PMBOK", "PRINCE2"]},
            {"code": "GOVERNANCE", "name": "Corporate Governance", "standards": ["King IV", "OECD Principles"]},
            {"code": "COMPLIANCE", "name": "Regulatory Compliance", "standards": []},
            {"code": "SUSTAINABILITY", "name": "Sustainability & ESG", "standards": ["GRI", "SASB"]}
        ],
        "applicable_standards": [
            "PMBOK Guide",
            "PRINCE2 Methodology",
            "Lean/Six Sigma",
            "GRI Sustainability Reporting Standards",
            "King IV Report on Corporate Governance"
        ],
        "deliverables": [
            "Strategic Plans",
            "Business Plans",
            "Process Improvement Reports",
            "Organizational Structure Recommendations",
            "Policy and Procedure Manuals",
            "Training Materials",
            "Implementation Roadmaps",
            "Sustainability Reports"
        ],
        "typical_procedures": [
            "Current state assessment",
            "Stakeholder engagement",
            "Gap analysis",
            "Best practice benchmarking",
            "Solution design",
            "Implementation planning",
            "Change management support",
            "Performance monitoring"
        ],
        "team_requirements": {
            "engagement_partner": True,
            "senior_consultant": True,
            "consultants": True,
            "subject_matter_experts": "As needed"
        },
        "independence_required": False,
        "regulatory_filings": [],
        "effort_level": "Variable (Project-based)",
        "complexity_factors": [
            "Organizational size",
            "Scope of transformation",
            "Stakeholder dynamics",
            "Industry regulations"
        ]
    },
    
    "OTHER": {
        "name": "Other Professional Services",
        "description": "Specialized and miscellaneous professional services",
        "service_categories": [
            {"code": "SECRETARIAL", "name": "Company Secretarial Services", "standards": ["Companies Act"]},
            {"code": "REGISTRATION", "name": "Business Registration & Licensing", "standards": []},
            {"code": "IMMIGRATION", "name": "Work Permit & Immigration", "standards": []},
            {"code": "TRAINING", "name": "Professional Training", "standards": []},
            {"code": "INSOLVENCY", "name": "Insolvency & Liquidation", "standards": ["Insolvency Act"]},
            {"code": "RECEIVERSHIP", "name": "Receivership Services", "standards": []},
            {"code": "EXPERT_WITNESS", "name": "Expert Witness Services", "standards": []},
            {"code": "AGREED_PROCEDURES", "name": "Agreed-Upon Procedures", "standards": ["ISRS 4400"]}
        ],
        "applicable_standards": [
            "Companies Act (Cap 212)",
            "Business Laws (Miscellaneous Amendments)",
            "ISRS 4400 (Agreed-Upon Procedures)",
            "Insolvency Act"
        ],
        "deliverables": [
            "Engagement-specific reports",
            "Registration certificates",
            "Compliance certificates",
            "Training materials and certificates",
            "Expert witness reports"
        ],
        "typical_procedures": [
            "Engagement-specific procedures",
            "Documentation and filing",
            "Regulatory liaison",
            "Client representation"
        ],
        "team_requirements": {
            "engagement_partner": True,
            "specialists": "As required"
        },
        "independence_required": "Engagement-specific",
        "regulatory_filings": ["BRELA", "Immigration", "Others as applicable"],
        "effort_level": "Variable",
        "complexity_factors": [
            "Regulatory requirements",
            "Engagement complexity",
            "Timeline"
        ]
    }
}


# =============================================================================
# FRAMEWORK-SPECIFIC REQUIREMENTS
# =============================================================================

FRAMEWORK_REQUIREMENTS = {
    "IFRS_FULL": {
        "name": "Full IFRS Standards",
        "description": "International Financial Reporting Standards - Full Version",
        "applicable_to": [
            "Listed companies",
            "Public Interest Entities",
            "Large private entities",
            "Financial institutions"
        ],
        "key_standards": [
            {"standard": "IFRS 9", "title": "Financial Instruments", "complexity": "High"},
            {"standard": "IFRS 15", "title": "Revenue from Contracts with Customers", "complexity": "High"},
            {"standard": "IFRS 16", "title": "Leases", "complexity": "High"},
            {"standard": "IAS 36", "title": "Impairment of Assets", "complexity": "High"},
            {"standard": "IAS 19", "title": "Employee Benefits", "complexity": "High"},
            {"standard": "IFRS 13", "title": "Fair Value Measurement", "complexity": "High"},
            {"standard": "IFRS 3", "title": "Business Combinations", "complexity": "High"},
            {"standard": "IAS 12", "title": "Income Taxes", "complexity": "Medium"},
            {"standard": "IAS 37", "title": "Provisions, Contingent Liabilities", "complexity": "Medium"},
            {"standard": "IFRS 7", "title": "Financial Instruments: Disclosures", "complexity": "High"}
        ],
        "disclosure_requirements": "Extensive",
        "audit_effort_multiplier": 1.0,
        "required_procedures": [
            "Full risk assessment procedures per ISA 315",
            "Detailed testing of all significant accounts",
            "Comprehensive disclosure checklist",
            "Fair value audit procedures where applicable",
            "Complex estimates evaluation (ISA 540)",
            "Related party procedures (ISA 550)",
            "Going concern assessment (ISA 570)"
        ],
        "specialists_typically_required": [
            "IT Audit Specialist (for complex systems)",
            "Valuation Specialist (for fair values)",
            "Tax Specialist",
            "Actuarial Specialist (if applicable)"
        ]
    },
    
    "IFRS_SME": {
        "name": "IFRS for SMEs",
        "description": "Simplified IFRS for Small and Medium-sized Entities",
        "applicable_to": [
            "Non-publicly accountable entities",
            "Medium-sized private companies",
            "Entities without public accountability"
        ],
        "key_standards": [
            {"standard": "Section 11", "title": "Basic Financial Instruments", "complexity": "Low"},
            {"standard": "Section 12", "title": "Other Financial Instruments", "complexity": "Medium"},
            {"standard": "Section 23", "title": "Revenue", "complexity": "Medium"},
            {"standard": "Section 20", "title": "Leases", "complexity": "Low"},
            {"standard": "Section 27", "title": "Impairment of Assets", "complexity": "Low"},
            {"standard": "Section 28", "title": "Employee Benefits", "complexity": "Low"},
            {"standard": "Section 29", "title": "Income Tax", "complexity": "Medium"}
        ],
        "disclosure_requirements": "Simplified",
        "audit_effort_multiplier": 0.7,
        "required_procedures": [
            "Streamlined risk assessment",
            "Focused testing on material accounts",
            "Simplified disclosure checklist",
            "Basic estimates evaluation",
            "Standard related party procedures",
            "Going concern assessment"
        ],
        "specialists_typically_required": [
            "Tax Specialist (if complex tax matters)"
        ]
    },
    
    "IPSAS_ACCRUAL": {
        "name": "IPSAS Accrual Basis",
        "description": "International Public Sector Accounting Standards - Accrual Basis",
        "applicable_to": [
            "Government ministries and departments",
            "Local government authorities",
            "Public sector agencies",
            "State-owned enterprises"
        ],
        "key_standards": [
            {"standard": "IPSAS 1", "title": "Presentation of Financial Statements", "complexity": "Medium"},
            {"standard": "IPSAS 23", "title": "Revenue from Non-Exchange Transactions", "complexity": "High"},
            {"standard": "IPSAS 9", "title": "Revenue from Exchange Transactions", "complexity": "Medium"},
            {"standard": "IPSAS 17", "title": "Property, Plant and Equipment", "complexity": "Medium"},
            {"standard": "IPSAS 21", "title": "Impairment of Non-Cash-Generating Assets", "complexity": "Medium"},
            {"standard": "IPSAS 19", "title": "Provisions, Contingent Liabilities", "complexity": "Medium"},
            {"standard": "IPSAS 20", "title": "Related Party Disclosures", "complexity": "High"},
            {"standard": "IPSAS 35", "title": "Consolidated Financial Statements", "complexity": "High"},
            {"standard": "IPSAS 39", "title": "Employee Benefits", "complexity": "High"},
            {"standard": "IPSAS 41", "title": "Financial Instruments", "complexity": "High"}
        ],
        "disclosure_requirements": "Extensive (Public Accountability Focus)",
        "audit_effort_multiplier": 1.1,
        "required_procedures": [
            "Budget vs Actual analysis (critical for public sector)",
            "Compliance with appropriations testing",
            "Grant revenue recognition testing",
            "Service performance information audit (if applicable)",
            "Related party transactions (heightened scrutiny)",
            "Asset existence verification (infrastructure assets)",
            "Procurement compliance testing",
            "Cash management and treasury procedures"
        ],
        "specialists_typically_required": [
            "Public Sector Audit Specialist",
            "IT Audit Specialist",
            "Valuation Specialist (for infrastructure assets)",
            "Actuarial Specialist (for pension obligations)"
        ],
        "regulatory_considerations": [
            "Controller and Auditor General requirements",
            "Public Procurement Act compliance",
            "Public Finance Act requirements",
            "Parliamentary oversight requirements"
        ]
    },
    
    "IPSAS_CASH": {
        "name": "IPSAS Cash Basis",
        "description": "International Public Sector Accounting Standards - Cash Basis",
        "applicable_to": [
            "Smaller government entities",
            "Local authorities transitioning to accrual",
            "Entities with limited accounting capacity"
        ],
        "key_standards": [
            {"standard": "IPSAS Cash Basis", "title": "Financial Reporting Under Cash Basis", "complexity": "Low"}
        ],
        "disclosure_requirements": "Basic",
        "audit_effort_multiplier": 0.6,
        "required_procedures": [
            "Cash receipts and payments verification",
            "Bank reconciliation testing",
            "Budget compliance testing",
            "Procurement compliance testing",
            "Third-party confirmations for significant items"
        ],
        "specialists_typically_required": [],
        "regulatory_considerations": [
            "Controller and Auditor General requirements",
            "Public Procurement Act compliance"
        ]
    },
    
    "LOCAL_GAAP": {
        "name": "Local GAAP (Tanzania)",
        "description": "Tanzania National Accounting Standards (being phased out)",
        "applicable_to": [
            "Small entities not adopting IFRS for SMEs",
            "Entities in transition"
        ],
        "key_standards": [
            {"standard": "TAS", "title": "Tanzania Accounting Standards", "complexity": "Low"}
        ],
        "disclosure_requirements": "Basic",
        "audit_effort_multiplier": 0.6,
        "required_procedures": [
            "Basic substantive procedures",
            "Limited disclosure testing",
            "Standard audit procedures"
        ],
        "specialists_typically_required": []
    }
}


# =============================================================================
# ENGAGEMENT TYPE REQUIREMENTS
# =============================================================================

ENGAGEMENT_TYPE_REQUIREMENTS = {
    "GROUP_AUDIT": {
        "name": "Group Audit",
        "description": "Audit of consolidated financial statements",
        "applicable_standards": ["ISA 600"],
        "key_considerations": [
            "Identify all components (subsidiaries, associates, JVs)",
            "Determine component materiality",
            "Assess component auditor competence and independence",
            "Design group audit instructions",
            "Review component auditor work",
            "Consolidation procedures",
            "Elimination entries testing",
            "Goodwill and fair value adjustments",
            "Intercompany transactions and balances"
        ],
        "additional_procedures": [
            "Component auditor communications (ISA 600)",
            "Group-wide controls testing",
            "Consolidation journal entries testing",
            "Segment reporting verification",
            "Translation of foreign operations"
        ],
        "complexity_factors": [
            "Number of components",
            "Geographic dispersion",
            "Different reporting frameworks",
            "Intercompany transaction complexity",
            "Shared service centers"
        ],
        "effort_multiplier": 1.5,
        "team_requirements": {
            "minimum_partner_involvement": "High",
            "group_engagement_manager": True,
            "component_audit_coordination": True
        }
    },
    
    "STANDALONE_PIE": {
        "name": "Standalone - Public Interest Entity",
        "description": "Audit of listed company or regulated entity",
        "applicable_standards": ["Full ISAs", "ISQM 1", "ISA 701 (KAM)"],
        "key_considerations": [
            "Enhanced independence requirements",
            "Partner rotation requirements",
            "Key Audit Matters (KAM) reporting",
            "Audit Committee communication",
            "Regulatory reporting requirements",
            "Enhanced quality control",
            "Extended audit report format"
        ],
        "additional_procedures": [
            "Engagement Quality Control Review (EQCR) - mandatory",
            "Enhanced fraud risk assessment",
            "Detailed going concern analysis",
            "Significant accounting estimates review",
            "Enhanced documentation"
        ],
        "regulatory_requirements": [
            "CMSA (Capital Markets) requirements",
            "BOT requirements (if bank)",
            "TIRA requirements (if insurance)",
            "Stock exchange listing rules"
        ],
        "effort_multiplier": 1.3,
        "team_requirements": {
            "minimum_partner_involvement": "Very High",
            "eqcr_required": True,
            "specialist_involvement": "Typically Required"
        }
    },
    
    "STANDALONE_LARGE": {
        "name": "Standalone - Large Entity",
        "description": "Audit of large private entity",
        "applicable_standards": ["Full ISAs"],
        "key_considerations": [
            "Comprehensive risk assessment",
            "Controls testing typically performed",
            "Specialist involvement likely",
            "Multiple locations possible"
        ],
        "additional_procedures": [
            "Internal control testing",
            "IT general controls review",
            "Data analytics application"
        ],
        "effort_multiplier": 1.0,
        "team_requirements": {
            "minimum_partner_involvement": "Moderate to High",
            "eqcr_required": "Consider based on risk",
            "specialist_involvement": "As needed"
        }
    },
    
    "STANDALONE_MEDIUM": {
        "name": "Standalone - Medium Entity",
        "description": "Audit of medium-sized entity",
        "applicable_standards": ["ISAs with scalability"],
        "key_considerations": [
            "Scaled risk assessment",
            "Substantive-focused approach typical",
            "Limited control reliance"
        ],
        "additional_procedures": [
            "Focused analytical procedures",
            "Key controls walkthrough"
        ],
        "effort_multiplier": 0.8,
        "team_requirements": {
            "minimum_partner_involvement": "Moderate",
            "eqcr_required": False,
            "specialist_involvement": "Rarely"
        }
    },
    
    "LESS_COMPLEX_ENTITY": {
        "name": "Less Complex Entity (LCE)",
        "description": "Audit of smaller, less complex entity using ISA for LCE",
        "applicable_standards": ["ISA for LCE (Proposed)", "Scaled ISAs"],
        "key_considerations": [
            "Simplified documentation",
            "Owner-manager involvement",
            "Limited or no internal audit",
            "Straightforward transactions",
            "Limited or no related parties",
            "Simple organizational structure"
        ],
        "qualifying_criteria": [
            "No public accountability",
            "Simple business model",
            "Few locations",
            "Straightforward accounting",
            "Limited IT environment",
            "Owner-managed",
            "Few employees"
        ],
        "prohibited_characteristics": [
            "Listed entity",
            "Holding company",
            "Entity with complex IT",
            "Entity with complex transactions",
            "Entity using fair value extensively",
            "Entity with complex group structure"
        ],
        "simplified_procedures": [
            "Combined risk assessment and response",
            "Reduced documentation requirements",
            "Streamlined planning",
            "Direct substantive procedures",
            "Simplified analytical procedures"
        ],
        "effort_multiplier": 0.5,
        "team_requirements": {
            "minimum_partner_involvement": "Low to Moderate",
            "eqcr_required": False,
            "specialist_involvement": "Rarely"
        }
    },
    
    "SPECIAL_PURPOSE": {
        "name": "Special Purpose Audit",
        "description": "Audit of special purpose financial statements or elements",
        "applicable_standards": ["ISA 800", "ISA 805"],
        "key_considerations": [
            "Understand special purpose framework",
            "Determine acceptability of framework",
            "Identify specific reporting requirements",
            "Modify audit procedures accordingly"
        ],
        "effort_multiplier": 0.7,
        "team_requirements": {
            "minimum_partner_involvement": "Moderate",
            "eqcr_required": False,
            "specialist_involvement": "As needed"
        }
    }
}


# =============================================================================
# INDUSTRY-SPECIFIC CONSIDERATIONS
# =============================================================================

INDUSTRY_CONSIDERATIONS = {
    "FINANCIAL_SERVICES": {
        "name": "Financial Services (Banks, MFIs)",
        "high_risk_areas": [
            "Loan loss provisions / ECL (IFRS 9)",
            "Interest income recognition",
            "Fair value of financial instruments",
            "Regulatory capital adequacy",
            "Related party lending",
            "Off-balance sheet items"
        ],
        "regulatory_bodies": ["BOT (Bank of Tanzania)"],
        "additional_procedures": [
            "Loan portfolio testing",
            "ECL model validation",
            "Regulatory returns reconciliation",
            "Capital adequacy verification",
            "Liquidity ratio testing"
        ],
        "specialists_required": ["Banking Specialist", "IT Specialist", "Valuation Specialist"],
        "complexity": "High"
    },
    
    "INSURANCE": {
        "name": "Insurance Companies",
        "high_risk_areas": [
            "Insurance contract liabilities (IFRS 17)",
            "Premium revenue recognition",
            "Claims provisions",
            "Reinsurance arrangements",
            "Investment portfolio valuation",
            "Solvency margins"
        ],
        "regulatory_bodies": ["TIRA (Tanzania Insurance Regulatory Authority)"],
        "additional_procedures": [
            "Actuarial review of reserves",
            "Claims testing",
            "Reinsurance confirmation",
            "Investment testing",
            "Solvency calculation verification"
        ],
        "specialists_required": ["Actuarial Specialist", "Insurance Specialist", "IT Specialist"],
        "complexity": "Very High"
    },
    
    "MANUFACTURING": {
        "name": "Manufacturing",
        "high_risk_areas": [
            "Inventory valuation and existence",
            "Revenue recognition (IFRS 15)",
            "Fixed asset impairment",
            "Cost allocation",
            "Work in progress valuation"
        ],
        "regulatory_bodies": ["TBS (Tanzania Bureau of Standards)", "NEMC"],
        "additional_procedures": [
            "Inventory observation",
            "Standard cost variance analysis",
            "Cut-off testing (goods in transit)",
            "Capacity utilization analysis"
        ],
        "specialists_required": ["IT Specialist (if complex ERP)"],
        "complexity": "Medium"
    },
    
    "CONSTRUCTION": {
        "name": "Construction & Contracting",
        "high_risk_areas": [
            "Revenue recognition over time (IFRS 15)",
            "Contract cost estimation",
            "Work in progress valuation",
            "Retention receivables",
            "Joint venture accounting",
            "Provisions for defects"
        ],
        "regulatory_bodies": ["CRB (Contractors Registration Board)", "NCC"],
        "additional_procedures": [
            "Contract review and profitability analysis",
            "Percentage of completion verification",
            "Site visits for major projects",
            "Subcontractor confirmation",
            "Retention testing"
        ],
        "specialists_required": ["Construction Industry Specialist"],
        "complexity": "High"
    },
    
    "NGO_NPO": {
        "name": "Non-Governmental Organizations / NPOs",
        "high_risk_areas": [
            "Grant revenue recognition",
            "Donor restrictions compliance",
            "Project cost allocation",
            "Related party transactions",
            "Going concern (funding dependent)"
        ],
        "regulatory_bodies": ["Registrar of NGOs", "Donor requirements"],
        "additional_procedures": [
            "Grant agreement review",
            "Donor compliance testing",
            "Restriction testing",
            "Project expenditure verification",
            "In-kind contribution valuation"
        ],
        "specialists_required": [],
        "complexity": "Medium"
    },
    
    "GOVERNMENT": {
        "name": "Government / Public Sector",
        "high_risk_areas": [
            "Budget compliance",
            "Procurement compliance",
            "Revenue collection completeness",
            "Fixed asset existence (infrastructure)",
            "Payroll (ghost workers)",
            "Grant expenditure"
        ],
        "regulatory_bodies": ["CAG (Controller and Auditor General)", "PPRA"],
        "additional_procedures": [
            "Budget vs actual analysis",
            "Procurement testing",
            "Asset verification",
            "Payroll existence testing",
            "Treasury management review"
        ],
        "specialists_required": ["Public Sector Specialist", "IT Specialist"],
        "complexity": "High"
    },
    
    "MINING": {
        "name": "Mining & Extractive Industries",
        "high_risk_areas": [
            "Reserve estimates",
            "Exploration and evaluation assets",
            "Decommissioning provisions",
            "Revenue (pricing, quantities)",
            "Royalty calculations",
            "Environmental provisions"
        ],
        "regulatory_bodies": ["Mining Commission", "NEMC", "TRA"],
        "additional_procedures": [
            "Expert review of reserves",
            "Production reconciliation",
            "Royalty recalculation",
            "Environmental provision assessment",
            "Stockpile verification"
        ],
        "specialists_required": ["Mining Specialist", "Valuation Specialist", "Environmental Specialist"],
        "complexity": "Very High"
    },
    
    "AGRICULTURE": {
        "name": "Agriculture & Agribusiness",
        "high_risk_areas": [
            "Biological asset valuation (IAS 41)",
            "Inventory (harvested produce)",
            "Revenue timing",
            "Weather/crop risk provisions",
            "Government grants"
        ],
        "regulatory_bodies": ["Ministry of Agriculture"],
        "additional_procedures": [
            "Biological asset count",
            "Fair value determination",
            "Harvest yield verification",
            "Grant compliance testing"
        ],
        "specialists_required": ["Agriculture Valuation Specialist"],
        "complexity": "Medium"
    },
    
    "REAL_ESTATE": {
        "name": "Real Estate & Property",
        "high_risk_areas": [
            "Investment property valuation",
            "Revenue recognition (property sales)",
            "Development cost capitalization",
            "Impairment assessment",
            "Related party transactions"
        ],
        "regulatory_bodies": ["Ministry of Lands", "NSSF/PPF (if pension fund property)"],
        "additional_procedures": [
            "Property valuation review",
            "Title deed verification",
            "Rental income completeness",
            "Development cost testing"
        ],
        "specialists_required": ["Property Valuation Specialist"],
        "complexity": "Medium to High"
    }
}


# =============================================================================
# AUDIT SCOPE DETERMINATION LOGIC
# =============================================================================

def calculate_audit_scope(
    framework: str,
    engagement_type: str,
    industry: str,
    entity_classification: str,
    additional_factors: Dict[str, Any] = None
) -> Dict[str, Any]:
    """
    Calculate the recommended audit scope based on inputs
    """
    
    # Get base requirements
    framework_req = FRAMEWORK_REQUIREMENTS.get(framework, FRAMEWORK_REQUIREMENTS["IFRS_FULL"])
    engagement_req = ENGAGEMENT_TYPE_REQUIREMENTS.get(engagement_type, ENGAGEMENT_TYPE_REQUIREMENTS["STANDALONE_MEDIUM"])
    industry_req = INDUSTRY_CONSIDERATIONS.get(industry, {"complexity": "Medium", "high_risk_areas": [], "specialists_required": []})
    
    # Calculate effort multiplier
    base_multiplier = framework_req.get("audit_effort_multiplier", 1.0)
    type_multiplier = engagement_req.get("effort_multiplier", 1.0)
    
    # Industry complexity adjustment
    industry_complexity = industry_req.get("complexity", "Medium")
    industry_multiplier = {
        "Low": 0.8,
        "Medium": 1.0,
        "High": 1.2,
        "Very High": 1.4
    }.get(industry_complexity, 1.0)
    
    # Entity size adjustment
    size_multiplier = {
        "PIE": 1.3,
        "LARGE": 1.0,
        "MEDIUM": 0.8,
        "SMALL": 0.6,
        "MICRO": 0.4
    }.get(entity_classification, 1.0)
    
    total_multiplier = base_multiplier * type_multiplier * industry_multiplier * size_multiplier
    
    # Determine materiality benchmark
    materiality_guidance = {
        "PIE": "0.5-1% of Revenue or 3-5% of PBT (lower end)",
        "LARGE": "0.5-1% of Revenue or 5% of PBT",
        "MEDIUM": "1-2% of Revenue or 5-7% of PBT",
        "SMALL": "2-3% of Revenue or 7-10% of PBT",
        "MICRO": "3-5% of Revenue or 10% of PBT"
    }
    
    # Combine specialists needed
    specialists = set(framework_req.get("specialists_typically_required", []))
    specialists.update(industry_req.get("specialists_required", []))
    
    # Combine high risk areas
    high_risk_areas = industry_req.get("high_risk_areas", [])
    
    # Determine documentation level
    if engagement_type == "LESS_COMPLEX_ENTITY":
        documentation_level = "Simplified"
    elif entity_classification in ["PIE", "LARGE"] or engagement_type == "GROUP_AUDIT":
        documentation_level = "Comprehensive"
    else:
        documentation_level = "Standard"
    
    # Build required procedures list
    required_procedures = list(framework_req.get("required_procedures", []))
    required_procedures.extend(engagement_req.get("additional_procedures", []))
    required_procedures.extend(industry_req.get("additional_procedures", []))
    
    return {
        "framework": {
            "code": framework,
            "name": framework_req.get("name"),
            "disclosure_requirements": framework_req.get("disclosure_requirements"),
            "key_standards": framework_req.get("key_standards", [])
        },
        "engagement_type": {
            "code": engagement_type,
            "name": engagement_req.get("name"),
            "key_considerations": engagement_req.get("key_considerations", [])
        },
        "industry": {
            "code": industry,
            "name": industry_req.get("name", industry),
            "high_risk_areas": high_risk_areas,
            "regulatory_bodies": industry_req.get("regulatory_bodies", [])
        },
        "entity_classification": entity_classification,
        "scope_determination": {
            "effort_multiplier": round(total_multiplier, 2),
            "effort_level": "High" if total_multiplier >= 1.2 else "Medium" if total_multiplier >= 0.8 else "Low",
            "materiality_guidance": materiality_guidance.get(entity_classification),
            "documentation_level": documentation_level,
            "eqcr_required": engagement_req.get("team_requirements", {}).get("eqcr_required", False),
            "specialists_required": list(specialists),
            "partner_involvement": engagement_req.get("team_requirements", {}).get("minimum_partner_involvement", "Moderate")
        },
        "required_procedures": list(set(required_procedures)),
        "regulatory_considerations": industry_req.get("regulatory_bodies", []) + framework_req.get("regulatory_considerations", [])
    }


# =============================================================================
# PYDANTIC SCHEMAS
# =============================================================================

class EngagementScopeRequest(BaseModel):
    """Request schema for engagement scoping"""
    client_id: int
    engagement_id: Optional[str] = None
    service_type: ServiceType  # NEW: Select service type first
    reporting_framework: Optional[ReportingFramework] = None  # Required for Audit/Compilation
    engagement_type: Optional[EngagementType] = None  # Required for Audit
    entity_classification: EntityClassification
    industry_sector: IndustrySector
    fiscal_year_end: date
    first_year_engagement: bool = False
    special_considerations: Optional[List[str]] = None
    notes: Optional[str] = None


class ServiceSelectionRequest(BaseModel):
    """Request schema for initial service type selection"""
    client_id: int
    service_type: ServiceType
    service_category: Optional[str] = None  # Sub-category within service type
    engagement_description: Optional[str] = None


class EngagementScopeResponse(BaseModel):
    """Response schema for engagement scoping"""
    scope_id: str
    client_id: int
    engagement_id: Optional[str]
    service_type: str
    scope_summary: Dict[str, Any]
    created_at: datetime
    created_by: int


# =============================================================================
# API ENDPOINTS
# =============================================================================

@router.get("/service-types")
def get_service_types(
    current_user: User = Depends(has_role(settings.ROLES))
):
    """
    GET /api/v1/scoping/service-types
    Get all available service types (Audit, Compilation, Tax, Advisory, Accounting, Management Services, Other).
    This should be the FIRST selection when creating a new engagement.
    """
    service_types = []
    for code, data in SERVICE_TYPE_REQUIREMENTS.items():
        service_types.append({
            "code": code,
            "name": data["name"],
            "description": data["description"],
            "categories": [cat["name"] for cat in data.get("service_categories", [])],
            "independence_required": data.get("independence_required", False),
            "effort_level": data.get("effort_level", "Variable"),
            "applicable_standards": data.get("applicable_standards", [])
        })
    
    return {
        "service_types": service_types,
        "total": len(service_types),
        "selection_guidance": "Select the primary service type for this engagement. This determines available procedures, standards, and deliverables."
    }


@router.get("/service-types/{service_code}")
def get_service_type_details(
    service_code: str,
    current_user: User = Depends(has_role(settings.ROLES))
):
    """
    GET /api/v1/scoping/service-types/{service_code}
    Get detailed requirements for a specific service type.
    """
    service_upper = service_code.upper()
    
    if service_upper not in SERVICE_TYPE_REQUIREMENTS:
        raise HTTPException(
            status_code=404,
            detail=f"Service type '{service_code}' not found. Available: {list(SERVICE_TYPE_REQUIREMENTS.keys())}"
        )
    
    service_data = SERVICE_TYPE_REQUIREMENTS[service_upper]
    
    # Add conditional fields based on service type
    response = {
        "code": service_upper,
        **service_data
    }
    
    # For Audit service, include audit-specific guidance
    if service_upper == "AUDIT":
        response["next_steps"] = [
            "Select Reporting Framework (IFRS, IPSAS, etc.)",
            "Select Engagement Type (Group Audit, Standalone, LCE, etc.)",
            "Select Entity Classification",
            "Define Industry Sector"
        ]
        response["requires_framework_selection"] = True
        response["requires_engagement_type"] = True
    elif service_upper == "COMPILATION":
        response["next_steps"] = [
            "Select Reporting Framework",
            "Define scope of compilation",
            "Identify any special requirements"
        ]
        response["requires_framework_selection"] = True
        response["requires_engagement_type"] = False
    else:
        response["next_steps"] = [
            "Define engagement scope",
            "Identify deliverables",
            "Determine team requirements"
        ]
        response["requires_framework_selection"] = False
        response["requires_engagement_type"] = False
    
    return response


@router.get("/service-types/{service_code}/categories")
def get_service_categories(
    service_code: str,
    current_user: User = Depends(has_role(settings.ROLES))
):
    """
    GET /api/v1/scoping/service-types/{service_code}/categories
    Get available sub-categories for a specific service type.
    """
    service_upper = service_code.upper()
    
    if service_upper not in SERVICE_TYPE_REQUIREMENTS:
        raise HTTPException(
            status_code=404,
            detail=f"Service type '{service_code}' not found"
        )
    
    categories = SERVICE_TYPE_REQUIREMENTS[service_upper].get("service_categories", [])
    
    return {
        "service_type": service_upper,
        "service_name": SERVICE_TYPE_REQUIREMENTS[service_upper]["name"],
        "categories": categories,
        "total": len(categories)
    }


@router.post("/select-service")
def select_service_type(
    selection: ServiceSelectionRequest,
    db: Session = Depends(get_db),
    current_user: User = Depends(has_role(settings.ROLES))
):
    """
    POST /api/v1/scoping/select-service
    Initial service type selection for a new engagement.
    Returns the required next steps based on service type.
    """
    # Validate client exists
    client = db.query(Client).filter(Client.id == selection.client_id).first()
    if not client:
        raise HTTPException(status_code=404, detail="Client not found")
    
    service_type = selection.service_type.value
    service_data = SERVICE_TYPE_REQUIREMENTS.get(service_type, SERVICE_TYPE_REQUIREMENTS["OTHER"])
    
    response = {
        "client_id": selection.client_id,
        "client_name": client.name,
        "service_type": service_type,
        "service_name": service_data["name"],
        "service_category": selection.service_category,
        "applicable_standards": service_data.get("applicable_standards", []),
        "typical_deliverables": service_data.get("deliverables", []),
        "typical_procedures": service_data.get("typical_procedures", []),
        "team_requirements": service_data.get("team_requirements", {}),
        "independence_required": service_data.get("independence_required", False),
        "selected_at": datetime.now().isoformat(),
        "selected_by": current_user.id
    }
    
    # Add service-specific next steps
    if service_type == "AUDIT":
        response["next_steps"] = {
            "step_1": "Select Reporting Framework (/scoping/frameworks)",
            "step_2": "Select Engagement Type (/scoping/engagement-types)",
            "step_3": "Determine Entity Classification (/scoping/entity-classifications)",
            "step_4": "Identify Industry Sector (/scoping/industries)",
            "step_5": "Calculate Full Scope (/scoping/calculate-scope)"
        }
        response["requires_reporting_framework"] = True
        response["requires_engagement_type"] = True
    elif service_type == "COMPILATION":
        response["next_steps"] = {
            "step_1": "Select Reporting Framework (/scoping/frameworks)",
            "step_2": "Define Compilation Scope",
            "step_3": "Identify Entity Classification"
        }
        response["requires_reporting_framework"] = True
        response["requires_engagement_type"] = False
    elif service_type == "TAX":
        response["next_steps"] = {
            "step_1": "Identify Tax Services Required",
            "step_2": "Review Compliance Calendar",
            "step_3": "Assess Tax Risk Areas"
        }
        response["tax_compliance_calendar"] = [
            {"tax_type": "Corporate Income Tax", "filing_deadline": "6 months after year end"},
            {"tax_type": "VAT Returns", "filing_deadline": "20th of following month"},
            {"tax_type": "PAYE", "filing_deadline": "7th of following month"},
            {"tax_type": "Withholding Tax", "filing_deadline": "7th of following month"},
            {"tax_type": "SDL", "filing_deadline": "7th of following month"},
            {"tax_type": "Annual Tax Return", "filing_deadline": "30th June"}
        ]
    elif service_type == "ADVISORY":
        response["next_steps"] = {
            "step_1": "Define Advisory Scope & Objectives",
            "step_2": "Identify Subject Matter Experts Required",
            "step_3": "Develop Engagement Timeline"
        }
    elif service_type == "ACCOUNTING":
        response["next_steps"] = {
            "step_1": "Define Accounting Services Scope",
            "step_2": "Assess Client's Current Systems",
            "step_3": "Determine Reporting Frequency"
        }
        response["common_frequencies"] = ["Monthly", "Quarterly", "Annually"]
    elif service_type == "MANAGEMENT_SERVICES":
        response["next_steps"] = {
            "step_1": "Define Consulting Objectives",
            "step_2": "Assess Current State",
            "step_3": "Develop Project Plan"
        }
    else:
        response["next_steps"] = {
            "step_1": "Define Engagement Scope",
            "step_2": "Identify Deliverables",
            "step_3": "Agree on Timeline"
        }
    
    return response


@router.get("/frameworks")
def get_available_frameworks(
    current_user: User = Depends(has_role(settings.ROLES))
):
    """
    GET /api/v1/scoping/frameworks
    Get all available reporting frameworks with their requirements.
    """
    frameworks = []
    for code, data in FRAMEWORK_REQUIREMENTS.items():
        frameworks.append({
            "code": code,
            "name": data["name"],
            "description": data["description"],
            "applicable_to": data["applicable_to"],
            "disclosure_requirements": data["disclosure_requirements"],
            "effort_multiplier": data["audit_effort_multiplier"],
            "key_standards_count": len(data.get("key_standards", []))
        })
    
    return {
        "frameworks": frameworks,
        "total": len(frameworks)
    }


@router.get("/frameworks/{framework_code}")
def get_framework_details(
    framework_code: str,
    current_user: User = Depends(has_role(settings.ROLES))
):
    """
    GET /api/v1/scoping/frameworks/{framework_code}
    Get detailed requirements for a specific reporting framework.
    """
    framework_upper = framework_code.upper()
    
    if framework_upper not in FRAMEWORK_REQUIREMENTS:
        raise HTTPException(
            status_code=404,
            detail=f"Framework '{framework_code}' not found. Available: {list(FRAMEWORK_REQUIREMENTS.keys())}"
        )
    
    return {
        "code": framework_upper,
        **FRAMEWORK_REQUIREMENTS[framework_upper]
    }


@router.get("/engagement-types")
def get_engagement_types(
    current_user: User = Depends(has_role(settings.ROLES))
):
    """
    GET /api/v1/scoping/engagement-types
    Get all available engagement types with their requirements.
    """
    types = []
    for code, data in ENGAGEMENT_TYPE_REQUIREMENTS.items():
        types.append({
            "code": code,
            "name": data["name"],
            "description": data["description"],
            "effort_multiplier": data["effort_multiplier"],
            "applicable_standards": data.get("applicable_standards", []),
            "team_requirements": data.get("team_requirements", {})
        })
    
    return {
        "engagement_types": types,
        "total": len(types)
    }


@router.get("/engagement-types/{type_code}")
def get_engagement_type_details(
    type_code: str,
    current_user: User = Depends(has_role(settings.ROLES))
):
    """
    GET /api/v1/scoping/engagement-types/{type_code}
    Get detailed requirements for a specific engagement type.
    """
    type_upper = type_code.upper()
    
    if type_upper not in ENGAGEMENT_TYPE_REQUIREMENTS:
        raise HTTPException(
            status_code=404,
            detail=f"Engagement type '{type_code}' not found. Available: {list(ENGAGEMENT_TYPE_REQUIREMENTS.keys())}"
        )
    
    return {
        "code": type_upper,
        **ENGAGEMENT_TYPE_REQUIREMENTS[type_upper]
    }


@router.get("/industries")
def get_industry_sectors(
    current_user: User = Depends(has_role(settings.ROLES))
):
    """
    GET /api/v1/scoping/industries
    Get all industry sectors with audit considerations.
    """
    industries = []
    for code, data in INDUSTRY_CONSIDERATIONS.items():
        industries.append({
            "code": code,
            "name": data["name"],
            "complexity": data["complexity"],
            "high_risk_areas_count": len(data.get("high_risk_areas", [])),
            "specialists_required": data.get("specialists_required", []),
            "regulatory_bodies": data.get("regulatory_bodies", [])
        })
    
    # Add basic entry for sectors not detailed
    for sector in IndustrySector:
        if sector.value not in [i["code"] for i in industries]:
            industries.append({
                "code": sector.value,
                "name": sector.value.replace("_", " ").title(),
                "complexity": "Medium",
                "high_risk_areas_count": 0,
                "specialists_required": [],
                "regulatory_bodies": []
            })
    
    return {
        "industries": industries,
        "total": len(industries)
    }


@router.get("/industries/{industry_code}")
def get_industry_details(
    industry_code: str,
    current_user: User = Depends(has_role(settings.ROLES))
):
    """
    GET /api/v1/scoping/industries/{industry_code}
    Get detailed audit considerations for a specific industry.
    """
    industry_upper = industry_code.upper()
    
    if industry_upper not in INDUSTRY_CONSIDERATIONS:
        return {
            "code": industry_upper,
            "name": industry_upper.replace("_", " ").title(),
            "message": "No specific industry guidance available. Standard audit procedures apply.",
            "complexity": "Medium"
        }
    
    return {
        "code": industry_upper,
        **INDUSTRY_CONSIDERATIONS[industry_upper]
    }


@router.get("/entity-classifications")
def get_entity_classifications(
    current_user: User = Depends(has_role(settings.ROLES))
):
    """
    GET /api/v1/scoping/entity-classifications
    Get entity size/complexity classifications with criteria.
    """
    classifications = [
        {
            "code": "PIE",
            "name": "Public Interest Entity",
            "description": "Listed companies, banks, insurance companies, pension funds",
            "criteria": [
                "Securities traded on public market",
                "Holds assets in fiduciary capacity (banks, insurance)",
                "Significant public interest due to size/nature"
            ],
            "audit_implications": [
                "Mandatory EQCR",
                "Key Audit Matters reporting",
                "Extended audit report",
                "Enhanced independence requirements",
                "Partner rotation required"
            ]
        },
        {
            "code": "LARGE",
            "name": "Large Entity",
            "description": "Large private companies meeting size thresholds",
            "criteria": [
                "Total assets > TZS 10 billion",
                "Revenue > TZS 20 billion",
                "Employees > 500",
                "(Meeting 2 of 3 criteria)"
            ],
            "audit_implications": [
                "Full ISA procedures",
                "Controls testing typically required",
                "Specialist involvement likely"
            ]
        },
        {
            "code": "MEDIUM",
            "name": "Medium Entity",
            "description": "Medium-sized companies",
            "criteria": [
                "Total assets TZS 1-10 billion",
                "Revenue TZS 2-20 billion",
                "Employees 50-500"
            ],
            "audit_implications": [
                "Scaled ISA procedures",
                "Substantive-focused approach",
                "Limited control reliance"
            ]
        },
        {
            "code": "SMALL",
            "name": "Small Entity",
            "description": "Small companies",
            "criteria": [
                "Total assets TZS 100M - 1 billion",
                "Revenue TZS 200M - 2 billion",
                "Employees 10-50"
            ],
            "audit_implications": [
                "Simplified procedures possible",
                "Direct substantive testing",
                "Reduced documentation"
            ]
        },
        {
            "code": "MICRO",
            "name": "Micro Entity",
            "description": "Very small entities (potential LCE candidates)",
            "criteria": [
                "Total assets < TZS 100 million",
                "Revenue < TZS 200 million",
                "Employees < 10"
            ],
            "audit_implications": [
                "Consider ISA for LCE approach",
                "Simplified documentation",
                "Owner-manager focus"
            ]
        }
    ]
    
    return {
        "classifications": classifications,
        "total": len(classifications)
    }


@router.post("/calculate-scope")
def calculate_engagement_scope(
    scope_request: EngagementScopeRequest,
    db: Session = Depends(get_db),
    current_user: User = Depends(has_role(["Admin", "Partner", "Manager"]))
):
    """
    POST /api/v1/scoping/calculate-scope
    Calculate the recommended engagement scope based on service type and entity characteristics.
    
    Service Type determines the nature of work:
    - AUDIT: Full audit procedures with ISA compliance
    - COMPILATION: ISRS 4410 compilation procedures
    - TAX: Tax compliance and advisory procedures
    - ADVISORY: Consulting and advisory procedures
    - ACCOUNTING: Bookkeeping and accounting procedures
    - MANAGEMENT_SERVICES: Strategic consulting procedures
    - OTHER: Custom engagement procedures
    """
    import uuid
    
    # Validate client exists
    client = db.query(Client).filter(Client.id == scope_request.client_id).first()
    if not client:
        raise HTTPException(status_code=404, detail="Client not found")
    
    service_type = scope_request.service_type.value
    service_data = SERVICE_TYPE_REQUIREMENTS.get(service_type, SERVICE_TYPE_REQUIREMENTS["OTHER"])
    
    # Base scope information from service type
    scope = {
        "service_type": service_type,
        "service_name": service_data["name"],
        "description": service_data["description"],
        "applicable_standards": service_data.get("applicable_standards", []),
        "typical_deliverables": service_data.get("deliverables", []),
        "typical_procedures": service_data.get("typical_procedures", []),
        "team_requirements": service_data.get("team_requirements", {}),
        "independence_required": service_data.get("independence_required", False)
    }
    
    # For AUDIT and COMPILATION, add framework-specific requirements
    if service_type in ["AUDIT", "COMPILATION"]:
        if not scope_request.reporting_framework:
            raise HTTPException(
                status_code=400, 
                detail=f"Reporting framework is required for {service_type} engagements"
            )
        
        # Calculate audit-specific scope
        if service_type == "AUDIT":
            if not scope_request.engagement_type:
                raise HTTPException(
                    status_code=400,
                    detail="Engagement type is required for AUDIT engagements"
                )
            
            audit_scope = calculate_audit_scope(
                framework=scope_request.reporting_framework.value,
                engagement_type=scope_request.engagement_type.value,
                industry=scope_request.industry_sector.value,
                entity_classification=scope_request.entity_classification.value,
                additional_factors={
                    "first_year_engagement": scope_request.first_year_engagement,
                    "special_considerations": scope_request.special_considerations
                }
            )
            scope["audit_scope"] = audit_scope
            
            # Add first-year audit considerations
            if scope_request.first_year_engagement:
                scope["first_year_considerations"] = [
                    "Opening balances audit (ISA 510)",
                    "Predecessor auditor communication",
                    "Understanding accounting policies",
                    "Prior period comparatives review",
                    "Additional time for entity understanding"
                ]
                if "scope_determination" in audit_scope:
                    audit_scope["scope_determination"]["effort_multiplier"] *= 1.15
        else:
            # Compilation scope
            scope["compilation_scope"] = {
                "framework": scope_request.reporting_framework.value,
                "framework_requirements": FRAMEWORK_REQUIREMENTS.get(
                    scope_request.reporting_framework.value, {}
                ),
                "compilation_procedures": [
                    "Obtain understanding of client's business",
                    "Understand applicable financial reporting framework",
                    "Compile financial information provided by management",
                    "Read compiled financial statements for obvious material misstatements",
                    "Ensure proper classification and presentation",
                    "Prepare compilation report"
                ],
                "key_disclaimers": [
                    "No assurance provided on the financial statements",
                    "Management is responsible for the accuracy of information",
                    "No audit or review procedures performed"
                ]
            }
    
    # For TAX, add tax-specific scope
    elif service_type == "TAX":
        scope["tax_scope"] = {
            "industry_sector": scope_request.industry_sector.value,
            "entity_classification": scope_request.entity_classification.value,
            "tax_types": service_data.get("key_tax_types", []),
            "complexity_factors": service_data.get("complexity_factors", []),
            "tax_compliance_areas": [
                "Corporate Income Tax",
                "Value Added Tax (VAT)",
                "Pay As You Earn (PAYE)",
                "Withholding Tax",
                "Skills Development Levy",
                "Stamp Duty"
            ],
            "regulatory_authority": "Tanzania Revenue Authority (TRA)"
        }
    
    # For ADVISORY, add advisory-specific scope
    elif service_type == "ADVISORY":
        scope["advisory_scope"] = {
            "industry_sector": scope_request.industry_sector.value,
            "entity_classification": scope_request.entity_classification.value,
            "service_categories": service_data.get("service_categories", []),
            "complexity_factors": service_data.get("complexity_factors", [])
        }
    
    # For ACCOUNTING, add accounting-specific scope
    elif service_type == "ACCOUNTING":
        scope["accounting_scope"] = {
            "industry_sector": scope_request.industry_sector.value,
            "entity_classification": scope_request.entity_classification.value,
            "service_categories": service_data.get("service_categories", []),
            "software_options": service_data.get("software_commonly_used", []),
            "complexity_factors": service_data.get("complexity_factors", [])
        }
    
    # For MANAGEMENT_SERVICES, add consulting-specific scope
    elif service_type == "MANAGEMENT_SERVICES":
        scope["consulting_scope"] = {
            "industry_sector": scope_request.industry_sector.value,
            "entity_classification": scope_request.entity_classification.value,
            "service_categories": service_data.get("service_categories", []),
            "methodologies": service_data.get("applicable_standards", []),
            "complexity_factors": service_data.get("complexity_factors", [])
        }
    
    # Add special considerations if provided
    if scope_request.special_considerations:
        scope["special_considerations"] = scope_request.special_considerations
    
    # Add notes if provided
    if scope_request.notes:
        scope["notes"] = scope_request.notes
    
    # Generate scope ID with service type prefix
    service_prefix = {
        "AUDIT": "AUD",
        "COMPILATION": "CMP",
        "TAX": "TAX",
        "ADVISORY": "ADV",
        "ACCOUNTING": "ACC",
        "MANAGEMENT_SERVICES": "MGT",
        "OTHER": "OTH"
    }.get(service_type, "ENG")
    
    scope_id = f"{service_prefix}-{datetime.now().strftime('%Y%m%d')}-{str(uuid.uuid4())[:8].upper()}"
    
    return {
        "scope_id": scope_id,
        "client_id": scope_request.client_id,
        "client_name": client.name,
        "engagement_id": scope_request.engagement_id,
        "service_type": service_type,
        "service_name": service_data["name"],
        "fiscal_year_end": scope_request.fiscal_year_end.isoformat(),
        "scope_summary": scope,
        "created_at": datetime.now().isoformat(),
        "created_by": current_user.id
    }


@router.get("/lce-qualification-check")
def check_lce_qualification(
    total_assets: float = Query(..., description="Total assets in TZS"),
    revenue: float = Query(..., description="Annual revenue in TZS"),
    employees: int = Query(..., description="Number of employees"),
    is_listed: bool = Query(False, description="Is entity listed on stock exchange?"),
    is_financial_institution: bool = Query(False, description="Is entity a bank/insurance/pension fund?"),
    has_complex_transactions: bool = Query(False, description="Does entity have complex transactions?"),
    has_foreign_operations: bool = Query(False, description="Does entity have significant foreign operations?"),
    current_user: User = Depends(has_role(settings.ROLES))
):
    """
    GET /api/v1/scoping/lce-qualification-check
    Check if an entity qualifies for Less Complex Entity (LCE) audit approach.
    """
    disqualifying_factors = []
    qualifying_factors = []
    
    # Check disqualifying factors
    if is_listed:
        disqualifying_factors.append("Entity is listed on stock exchange (public accountability)")
    
    if is_financial_institution:
        disqualifying_factors.append("Entity is a financial institution (bank/insurance/pension fund)")
    
    if has_complex_transactions:
        disqualifying_factors.append("Entity has complex transactions requiring specialized knowledge")
    
    if has_foreign_operations:
        disqualifying_factors.append("Entity has significant foreign operations")
    
    if total_assets > 5_000_000_000:  # 5 billion TZS
        disqualifying_factors.append(f"Total assets ({total_assets:,.0f} TZS) exceed LCE threshold")
    
    if revenue > 10_000_000_000:  # 10 billion TZS
        disqualifying_factors.append(f"Revenue ({revenue:,.0f} TZS) exceeds LCE threshold")
    
    if employees > 100:
        disqualifying_factors.append(f"Employee count ({employees}) exceeds LCE threshold")
    
    # Check qualifying factors
    if total_assets < 1_000_000_000:  # 1 billion TZS
        qualifying_factors.append("Small asset base suitable for LCE")
    
    if revenue < 2_000_000_000:  # 2 billion TZS
        qualifying_factors.append("Revenue level suitable for LCE")
    
    if employees < 50:
        qualifying_factors.append("Small workforce typical of LCE")
    
    if not has_complex_transactions:
        qualifying_factors.append("Straightforward transactions")
    
    if not has_foreign_operations:
        qualifying_factors.append("Simple domestic operations")
    
    # Determine qualification
    qualifies = len(disqualifying_factors) == 0 and len(qualifying_factors) >= 3
    
    return {
        "qualifies_for_lce": qualifies,
        "qualification_status": "QUALIFIED" if qualifies else "NOT QUALIFIED",
        "entity_metrics": {
            "total_assets": total_assets,
            "revenue": revenue,
            "employees": employees
        },
        "disqualifying_factors": disqualifying_factors,
        "qualifying_factors": qualifying_factors,
        "recommendation": (
            "Entity qualifies for ISA for LCE audit approach. Consider simplified procedures and documentation."
            if qualifies else
            "Entity does not qualify for LCE approach. Use standard ISA procedures with appropriate scaling."
        ),
        "lce_benefits": [
            "Simplified documentation requirements",
            "Combined risk assessment and response",
            "Streamlined planning procedures",
            "Reduced audit effort and cost"
        ] if qualifies else []
    }


@router.get("/scope-comparison")
def compare_scope_options(
    industry: str = Query(..., description="Industry sector code"),
    current_user: User = Depends(has_role(settings.ROLES))
):
    """
    GET /api/v1/scoping/scope-comparison
    Compare audit scope across different frameworks and entity types.
    """
    frameworks = ["IFRS_FULL", "IFRS_SME", "IPSAS_ACCRUAL"]
    entity_types = ["PIE", "LARGE", "MEDIUM", "SMALL"]
    
    comparison = []
    
    for framework in frameworks:
        for entity_type in entity_types:
            scope = calculate_audit_scope(
                framework=framework,
                engagement_type="STANDALONE_LARGE" if entity_type in ["PIE", "LARGE"] else "STANDALONE_MEDIUM",
                industry=industry.upper(),
                entity_classification=entity_type
            )
            
            comparison.append({
                "framework": framework,
                "entity_type": entity_type,
                "effort_multiplier": scope["scope_determination"]["effort_multiplier"],
                "effort_level": scope["scope_determination"]["effort_level"],
                "documentation_level": scope["scope_determination"]["documentation_level"],
                "specialists_count": len(scope["scope_determination"]["specialists_required"]),
                "procedures_count": len(scope["required_procedures"])
            })
    
    return {
        "industry": industry.upper(),
        "comparison": comparison,
        "summary": {
            "highest_effort": max(comparison, key=lambda x: x["effort_multiplier"]),
            "lowest_effort": min(comparison, key=lambda x: x["effort_multiplier"])
        }
    }


@router.get("/audit-procedures/{framework}/{engagement_type}")
def get_audit_procedures_checklist(
    framework: str,
    engagement_type: str,
    industry: Optional[str] = None,
    current_user: User = Depends(has_role(settings.ROLES))
):
    """
    GET /api/v1/scoping/audit-procedures/{framework}/{engagement_type}
    Get a comprehensive checklist of audit procedures for the given scope.
    """
    framework_upper = framework.upper()
    engagement_upper = engagement_type.upper()
    
    if framework_upper not in FRAMEWORK_REQUIREMENTS:
        raise HTTPException(status_code=404, detail=f"Framework not found: {framework}")
    
    if engagement_upper not in ENGAGEMENT_TYPE_REQUIREMENTS:
        raise HTTPException(status_code=404, detail=f"Engagement type not found: {engagement_type}")
    
    framework_req = FRAMEWORK_REQUIREMENTS[framework_upper]
    engagement_req = ENGAGEMENT_TYPE_REQUIREMENTS[engagement_upper]
    
    procedures = {
        "planning_procedures": [
            "Perform client acceptance/continuance procedures",
            "Establish engagement terms (engagement letter)",
            "Develop overall audit strategy",
            "Prepare detailed audit plan",
            "Calculate materiality levels",
            "Assign engagement team"
        ],
        "risk_assessment_procedures": [
            "Obtain understanding of entity and environment",
            "Understand applicable financial reporting framework",
            "Understand internal control system",
            "Identify and assess risks of material misstatement",
            "Identify significant risks",
            "Assess fraud risks"
        ],
        "framework_specific_procedures": framework_req.get("required_procedures", []),
        "engagement_type_procedures": engagement_req.get("additional_procedures", []),
        "substantive_procedures": [
            "Design and perform substantive analytical procedures",
            "Design and perform tests of details",
            "Obtain external confirmations",
            "Perform cut-off testing",
            "Test accounting estimates"
        ],
        "completion_procedures": [
            "Perform subsequent events review",
            "Evaluate going concern",
            "Obtain management representations",
            "Evaluate misstatements",
            "Form audit opinion",
            "Prepare audit report"
        ]
    }
    
    # Add industry-specific procedures
    if industry:
        industry_upper = industry.upper()
        if industry_upper in INDUSTRY_CONSIDERATIONS:
            procedures["industry_specific_procedures"] = INDUSTRY_CONSIDERATIONS[industry_upper].get("additional_procedures", [])
    
    # Add key standards to test
    procedures["key_standards_to_address"] = framework_req.get("key_standards", [])
    
    return {
        "framework": framework_upper,
        "engagement_type": engagement_upper,
        "industry": industry.upper() if industry else None,
        "procedures_checklist": procedures,
        "total_procedures": sum(len(v) if isinstance(v, list) else 0 for v in procedures.values())
    }


@router.get("/materiality-calculator")
def calculate_materiality_guidance(
    benchmark_type: str = Query(..., description="pbt, revenue, assets, equity"),
    benchmark_amount: float = Query(..., description="Benchmark amount in TZS"),
    entity_classification: str = Query(..., description="PIE, LARGE, MEDIUM, SMALL, MICRO"),
    is_first_year: bool = Query(False),
    current_user: User = Depends(has_role(settings.ROLES))
):
    """
    GET /api/v1/scoping/materiality-calculator
    Calculate suggested materiality levels based on entity characteristics.
    """
    benchmark_type_lower = benchmark_type.lower()
    entity_upper = entity_classification.upper()
    
    # Materiality percentages by entity type and benchmark
    percentages = {
        "PIE": {"pbt": (0.03, 0.05), "revenue": (0.005, 0.01), "assets": (0.005, 0.01), "equity": (0.01, 0.02)},
        "LARGE": {"pbt": (0.05, 0.07), "revenue": (0.005, 0.01), "assets": (0.01, 0.02), "equity": (0.01, 0.02)},
        "MEDIUM": {"pbt": (0.05, 0.10), "revenue": (0.01, 0.02), "assets": (0.01, 0.02), "equity": (0.02, 0.03)},
        "SMALL": {"pbt": (0.07, 0.10), "revenue": (0.02, 0.03), "assets": (0.02, 0.03), "equity": (0.02, 0.05)},
        "MICRO": {"pbt": (0.10, 0.15), "revenue": (0.03, 0.05), "assets": (0.03, 0.05), "equity": (0.05, 0.10)}
    }
    
    if entity_upper not in percentages:
        raise HTTPException(status_code=400, detail=f"Invalid entity classification: {entity_classification}")
    
    if benchmark_type_lower not in percentages[entity_upper]:
        raise HTTPException(status_code=400, detail=f"Invalid benchmark type: {benchmark_type}")
    
    pct_range = percentages[entity_upper][benchmark_type_lower]
    
    # Calculate materiality range
    low_materiality = benchmark_amount * pct_range[0]
    high_materiality = benchmark_amount * pct_range[1]
    suggested_materiality = (low_materiality + high_materiality) / 2
    
    # Performance materiality (50-75% of overall)
    pm_low = suggested_materiality * 0.50
    pm_high = suggested_materiality * 0.75
    
    # Trivial threshold (3-5% of overall)
    trivial_low = suggested_materiality * 0.03
    trivial_high = suggested_materiality * 0.05
    
    # Adjust for first year (more conservative)
    if is_first_year:
        suggested_materiality *= 0.85
        pm_high = suggested_materiality * 0.65
    
    return {
        "inputs": {
            "benchmark_type": benchmark_type_lower,
            "benchmark_amount": benchmark_amount,
            "entity_classification": entity_upper,
            "is_first_year": is_first_year
        },
        "overall_materiality": {
            "range_low": round(low_materiality, 0),
            "range_high": round(high_materiality, 0),
            "suggested": round(suggested_materiality, 0),
            "percentage_used": f"{pct_range[0]*100:.1f}% - {pct_range[1]*100:.1f}%"
        },
        "performance_materiality": {
            "range_low": round(pm_low, 0),
            "range_high": round(pm_high, 0),
            "suggested": round((pm_low + pm_high) / 2, 0),
            "percentage_of_overall": "50% - 75%"
        },
        "trivial_threshold": {
            "range_low": round(trivial_low, 0),
            "range_high": round(trivial_high, 0),
            "suggested": round((trivial_low + trivial_high) / 2, 0),
            "percentage_of_overall": "3% - 5%"
        },
        "documentation_note": (
            "Document the rationale for the materiality levels selected, including factors considered "
            "and any adjustments made. Materiality should be reconsidered if circumstances change."
        ),
        "reference": "ISA 320 - Materiality in Planning and Performing an Audit"
    }
