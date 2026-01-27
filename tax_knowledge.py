# api/tax_knowledge.py - Tax Knowledge Module with Chatbot Functionality
"""
Tax Knowledge Module for IFS Celeritas
Provides step-by-step guidance through chatbot (text & voice).
Reference materials from Tanzania, East Africa, Africa, and Global sources.
"""

from datetime import datetime
from typing import List, Optional, Dict, Any
from fastapi import APIRouter, Depends, HTTPException, status, Query
from sqlalchemy.orm import Session
from sqlalchemy import func, and_, or_, desc
from pydantic import BaseModel, Field
from enum import Enum
import json
import re

from database import get_db
from models import User, Client, Engagement
from security import User as CurrentUser, has_role
from config import settings

router = APIRouter()


# =============================================================================
# ENUMS AND CONSTANTS
# =============================================================================

class TaxCategory(str, Enum):
    """Tax knowledge categories"""
    CORPORATE_TAX = "CORPORATE_TAX"
    VAT = "VAT"
    PAYE = "PAYE"
    WITHHOLDING_TAX = "WITHHOLDING_TAX"
    CUSTOMS_DUTIES = "CUSTOMS_DUTIES"
    TRANSFER_PRICING = "TRANSFER_PRICING"
    TAX_APPEALS = "TAX_APPEALS"
    TAX_COMPLIANCE = "TAX_COMPLIANCE"
    INTERNATIONAL_TAX = "INTERNATIONAL_TAX"
    EAC_TAX = "EAC_TAX"


class TaxJurisdiction(str, Enum):
    """Tax jurisdictions"""
    TANZANIA = "TANZANIA"
    KENYA = "KENYA"
    UGANDA = "UGANDA"
    RWANDA = "RWANDA"
    BURUNDI = "BURUNDI"
    EAC = "EAC"
    AFRICA = "AFRICA"
    GLOBAL = "GLOBAL"


class InputMode(str, Enum):
    """Chat input mode"""
    TEXT = "TEXT"
    VOICE = "VOICE"


# =============================================================================
# TAX KNOWLEDGE BASE - Tanzania & East Africa Specific
# =============================================================================

TAX_KNOWLEDGE_BASE = {
    # ==========================================================================
    # TANZANIA TAX RESOURCES
    # ==========================================================================
    "TANZANIA": {
        "authority": {
            "name": "Tanzania Revenue Authority (TRA)",
            "website": "https://www.tra.go.tz",
            "portal": "https://taxpayerportal.tra.go.tz",
            "description": "Primary tax authority in Tanzania"
        },
        "appeals": {
            "tribunal": {
                "name": "Tax Revenue Appeals Tribunal (TRAT)",
                "website": "https://www.trat.go.tz"
            },
            "board": {
                "name": "Tax Revenue Appeals Board (TRAB)",
                "website": "https://www.trab.go.tz"
            }
        },
        "legislation": [
            {"name": "Tanzania Revenue Authority Act", "cap": "CAP. 399"},
            {"name": "Income Tax Act", "cap": "CAP. 332"},
            {"name": "Value Added Tax Act", "cap": "CAP. 148"},
            {"name": "Tax Administration Act", "cap": "TAA 2015"}
        ],
        "tax_types": {
            "corporate_tax": {
                "rate": "30%",
                "description": "Standard corporate income tax rate",
                "filing_deadline": "Within 6 months after end of accounting period"
            },
            "vat": {
                "rate": "18%",
                "threshold": "TZS 200 million annual turnover",
                "filing": "Monthly by 20th of following month"
            },
            "paye": {
                "rates": "Progressive rates from 0% to 30%",
                "filing": "Monthly by 7th of following month"
            },
            "withholding_tax": {
                "dividends": "10%",
                "interest": "10%",
                "royalties": "15%",
                "management_fees": "15%",
                "technical_services": "15%"
            }
        }
    },
    
    # ==========================================================================
    # EAST AFRICAN TAX RESOURCES
    # ==========================================================================
    "EAST_AFRICA": {
        "revenue_authorities": [
            {"country": "Kenya", "name": "Kenya Revenue Authority (KRA)", "website": "https://www.kra.go.ke"},
            {"country": "Uganda", "name": "Uganda Revenue Authority (URA)", "website": "https://www.ura.go.ug"},
            {"country": "Rwanda", "name": "Rwanda Revenue Authority (RRA)", "website": "https://www.rra.gov.rw"},
            {"country": "Burundi", "name": "Burundi Revenue Office", "website": "https://www.obr.bi"},
            {"country": "South Africa", "name": "South African Revenue Service (SARS)", "website": "https://www.sars.gov.za"}
        ],
        "networks": {
            "eatgn": {
                "name": "East African Tax and Governance Network (EATGN)",
                "website": "https://www.eataxgovernance.net",
                "description": "Founded in 2011, champions tax justice through advocacy, research and capacity building"
            },
            "eac": {
                "name": "East African Community (EAC) Secretariat",
                "website": "https://www.eac.int",
                "resources": ["EAC Tax Policy Resources", "EAC Customs Management Act"]
            }
        }
    },
    
    # ==========================================================================
    # AFRICAN TAX RESOURCES
    # ==========================================================================
    "AFRICA": {
        "organizations": {
            "ataf": {
                "name": "African Tax Administration Forum (ATAF)",
                "website": "https://ataftax.org",
                "description": "African network improving tax systems through exchanges, knowledge dissemination and capacity development",
                "resources": ["ATAF Databank", "African Tax Outlook (ATO) Publications"]
            },
            "wataf": {
                "name": "West African Tax Administration Forum (WATAF)",
                "website": "https://www.wataf.org"
            }
        },
        "professional_firms": [
            {"name": "KPMG Africa", "website": "https://home.kpmg/africa"},
            {"name": "PwC Africa", "website": "https://www.pwc.com/africa"},
            {"name": "Deloitte Africa", "website": "https://www2.deloitte.com/africa"},
            {"name": "EY Africa", "website": "https://www.ey.com/en_za"},
            {"name": "BDO Africa", "website": "https://www.bdo.global/en-gb/microsites/africa"}
        ]
    },
    
    # ==========================================================================
    # GLOBAL TAX RESOURCES
    # ==========================================================================
    "GLOBAL": {
        "organizations": {
            "ibfd": {
                "name": "International Bureau of Fiscal Documentation (IBFD)",
                "website": "https://www.ibfd.org",
                "research": "https://research.ibfd.org",
                "description": "World's largest collection of international tax publications with over 14,000 treaty documents"
            },
            "oecd": {
                "name": "Organisation for Economic Co-operation and Development (OECD)",
                "website": "https://www.oecd.org/tax",
                "resources": {
                    "tax_database": "https://www.oecd.org/ctp/tax-policy/tax-database.htm",
                    "beps": "https://www.oecd.org/tax/beps",
                    "transfer_pricing": "OECD Transfer Pricing Guidelines"
                }
            },
            "un": {
                "name": "United Nations Tax Committee",
                "website": "https://www.un.org/development/desa/financing/what-we-do/un-tax-committee",
                "resources": ["UN Transfer Pricing Manual"]
            },
            "imf": {
                "name": "International Monetary Fund (IMF)",
                "website": "https://www.imf.org/en/Topics/tax-policy"
            }
        },
        "news_analysis": [
            {"name": "Tax Notes International", "website": "https://www.taxnotes.com", "description": "Weekly magazine with expert commentary"},
            {"name": "Bloomberg Tax", "website": "https://www.bloombergtax.com"},
            {"name": "Thomson Reuters Tax & Accounting", "website": "https://tax.thomsonreuters.com"}
        ],
        "journals": [
            "Bulletin for International Taxation",
            "World Tax Journal",
            "International VAT Monitor",
            "International Transfer Pricing Journal",
            "European Taxation",
            "Asia-Pacific Tax Bulletin",
            "International Tax Studies",
            "Intertax (Kluwer Law)",
            "Journal of International Taxation",
            "Tax Management International Journal (Bloomberg)",
            "EC Tax Review (Kluwer)",
            "British Tax Review"
        ]
    },
    
    # ==========================================================================
    # PROFESSIONAL CERTIFICATIONS
    # ==========================================================================
    "CERTIFICATIONS": {
        "international": [
            {
                "name": "Chartered Tax Advisor (CTA)",
                "organization": "Chartered Institute of Taxation (CIOT)",
                "website": "https://www.tax.org.uk",
                "description": "Prestigious credential signifying high expertise in tax law"
            },
            {
                "name": "ACCA",
                "organization": "Association of Chartered Certified Accountants",
                "website": "https://www.accaglobal.com"
            },
            {
                "name": "AICPA & CIMA",
                "website": "https://www.aicpa-cima.com",
                "description": "Global voice of accounting profession, offering Tax Staff Essentials series"
            },
            {
                "name": "CIMA",
                "organization": "Chartered Institute of Management Accountants",
                "website": "https://www.cimaglobal.com"
            },
            {
                "name": "ICAEW",
                "organization": "Institute of Chartered Accountants in England and Wales",
                "website": "https://www.icaew.com"
            },
            {
                "name": "ADIT",
                "full_name": "Advanced Diploma in International Taxation",
                "website": "https://www.tax.org.uk/adit"
            }
        ],
        "african": [
            {
                "name": "NBAA",
                "organization": "National Board of Accountants and Auditors Tanzania",
                "website": "https://www.nbaa.go.tz"
            },
            {
                "name": "ICPAR",
                "organization": "Institute of Certified Public Accountants of Rwanda",
                "website": "https://icparwanda.com"
            },
            {
                "name": "ICPAK",
                "organization": "Institute of Certified Public Accountants of Kenya",
                "website": "https://www.icpak.com"
            }
        ],
        "cpd": [
            {"name": "IBFD Training & Certification", "website": "https://www.ibfd.org/Training"},
            {"name": "AICPA Tax Staff Essentials", "website": "https://www.aicpa-cima.com/campaigns/tax-staff-essentials"},
            {"name": "Learnsignal (ACCA, CIMA, AAT)", "website": "https://www.learnsignal.com"},
            {"name": "BPP Professional Education", "website": "https://www.bpp.com"}
        ]
    },
    
    # ==========================================================================
    # TRANSFER PRICING & SPECIAL TOPICS
    # ==========================================================================
    "SPECIAL_TOPICS": {
        "transfer_pricing": {
            "guidelines": [
                "OECD Transfer Pricing Guidelines",
                "UN Transfer Pricing Manual",
                "ATAF Suggested Approach to Drafting Transfer Pricing Legislation"
            ],
            "documentation": "Master file, Local file, Country-by-Country Report (CbCR)"
        },
        "digital_economy": {
            "beps": ["OECD Pillar One Resources", "OECD Pillar Two Resources"],
            "dmtt": "ATAF Suggested Approaches to Drafting Domestic Minimum Top-up Tax (DMTT) Legislation",
            "transparency": "https://www.oecd.org/tax/transparency"
        }
    },
    
    # ==========================================================================
    # LEARNING PLATFORMS
    # ==========================================================================
    "LEARNING": {
        "platforms": [
            {"name": "Coursera", "website": "https://www.coursera.org", "tax_courses": True},
            {"name": "edX", "website": "https://www.edx.org", "tax_courses": True},
            {"name": "LinkedIn Learning", "website": "https://www.linkedin.com/learning", "tax_courses": True},
            {"name": "IBFD Online Courses & Webinars", "provider": "IBFD"},
            {"name": "Tax Academy", "note": "Various jurisdictions"}
        ],
        "research_tools": [
            {"name": "IBFD Tax Research Platform", "website": "https://research.ibfd.org", "description": "Comprehensive"},
            {"name": "Practical Law Tax", "provider": "Thomson Reuters"},
            {"name": "CCH Tax Research", "provider": "Wolters Kluwer"},
            {"name": "RIA Checkpoint", "provider": "Thomson Reuters"}
        ]
    }
}


# =============================================================================
# TAX PROCEDURES STEP-BY-STEP GUIDES
# =============================================================================

TAX_PROCEDURES = {
    "corporate_tax_return": {
        "title": "Corporate Tax Return Filing",
        "category": "CORPORATE_TAX",
        "jurisdiction": "TANZANIA",
        "steps": [
            {
                "step": 1,
                "title": "Gather Financial Records",
                "description": "Collect all financial statements, trial balance, and supporting documents for the tax period.",
                "checklist": [
                    "Audited financial statements",
                    "Trial balance",
                    "Bank statements",
                    "Sales and purchase invoices",
                    "Fixed asset register"
                ],
                "tips": "Ensure all records are reconciled before proceeding.",
                "reference": "Income Tax Act (CAP. 332)"
            },
            {
                "step": 2,
                "title": "Calculate Taxable Income",
                "description": "Adjust accounting profit for tax purposes by adding back disallowable expenses and deducting allowable deductions.",
                "checklist": [
                    "Identify non-deductible expenses",
                    "Calculate capital allowances",
                    "Apply loss carry-forward rules",
                    "Check thin capitalization limits"
                ],
                "tips": "Refer to TRA guidelines for current allowable deductions.",
                "reference": "Income Tax Act Section 11-27"
            },
            {
                "step": 3,
                "title": "Compute Tax Liability",
                "description": "Apply the corporate tax rate (30%) to taxable income and calculate any tax credits.",
                "checklist": [
                    "Apply correct tax rate (30% standard)",
                    "Calculate installment tax credits",
                    "Deduct withholding tax suffered",
                    "Apply any tax incentives"
                ],
                "tips": "Check for applicable tax incentives under Investment Act.",
                "reference": "Income Tax Act Section 4"
            },
            {
                "step": 4,
                "title": "Prepare Return Form",
                "description": "Complete the corporate tax return form with all required schedules.",
                "checklist": [
                    "Complete main return form",
                    "Attach computation schedules",
                    "Include capital allowance schedule",
                    "Add related party disclosure"
                ],
                "tips": "Use TRA Taxpayer Portal for electronic filing.",
                "reference": "Tax Administration Act"
            },
            {
                "step": 5,
                "title": "Submit and Pay",
                "description": "File the return electronically and pay any tax due.",
                "checklist": [
                    "Submit via TRA Taxpayer Portal",
                    "Obtain acknowledgment receipt",
                    "Pay tax via approved channels",
                    "Keep proof of payment"
                ],
                "tips": "File within 6 months of year-end to avoid penalties.",
                "reference": "TAA Section 32"
            }
        ]
    },
    
    "vat_return": {
        "title": "VAT Return Filing",
        "category": "VAT",
        "jurisdiction": "TANZANIA",
        "steps": [
            {
                "step": 1,
                "title": "Compile VAT Records",
                "description": "Gather all sales and purchase invoices for the VAT period.",
                "checklist": [
                    "Sales invoices (output VAT)",
                    "Purchase invoices (input VAT)",
                    "Import documents",
                    "Credit/debit notes"
                ],
                "tips": "Ensure all invoices meet TRA tax invoice requirements.",
                "reference": "VAT Act (CAP. 148) Section 20"
            },
            {
                "step": 2,
                "title": "Calculate Output VAT",
                "description": "Sum all VAT charged on taxable supplies made during the period.",
                "checklist": [
                    "Standard rated supplies (18%)",
                    "Zero-rated supplies",
                    "Exempt supplies (no VAT)",
                    "Deemed supplies"
                ],
                "tips": "Correctly classify supplies to avoid errors.",
                "reference": "VAT Act First Schedule"
            },
            {
                "step": 3,
                "title": "Calculate Input VAT",
                "description": "Sum all VAT paid on purchases that qualify for input credit.",
                "checklist": [
                    "Business purchases only",
                    "Valid tax invoices",
                    "Apportionment for mixed use",
                    "Blocked input items"
                ],
                "tips": "Entertainment and motor vehicle expenses may have restricted input.",
                "reference": "VAT Act Section 14"
            },
            {
                "step": 4,
                "title": "Complete VAT Return",
                "description": "Fill in the VAT return form with output and input totals.",
                "checklist": [
                    "Enter output VAT",
                    "Enter input VAT",
                    "Calculate net VAT payable/refundable",
                    "Include any adjustments"
                ],
                "tips": "Double-check calculations before submission.",
                "reference": "VAT Regulations"
            },
            {
                "step": 5,
                "title": "Submit by Deadline",
                "description": "File and pay VAT by the 20th of the following month.",
                "checklist": [
                    "Submit online via TRA Portal",
                    "Pay via bank or mobile money",
                    "Keep confirmation receipt",
                    "Maintain records for 5 years"
                ],
                "tips": "Late filing attracts penalties and interest.",
                "reference": "TAA Section 67"
            }
        ]
    },
    
    "paye_return": {
        "title": "PAYE Monthly Filing",
        "category": "PAYE",
        "jurisdiction": "TANZANIA",
        "steps": [
            {
                "step": 1,
                "title": "Calculate Gross Emoluments",
                "description": "Sum all taxable benefits for each employee.",
                "checklist": [
                    "Basic salary",
                    "Allowances (housing, transport, etc.)",
                    "Benefits in kind",
                    "Bonuses and commissions"
                ],
                "tips": "Some benefits have prescribed values for tax purposes.",
                "reference": "Income Tax Act Second Schedule"
            },
            {
                "step": 2,
                "title": "Apply PAYE Rates",
                "description": "Calculate PAYE using progressive tax rates.",
                "checklist": [
                    "0% up to TZS 270,000",
                    "8% on TZS 270,001 - 520,000",
                    "20% on TZS 520,001 - 760,000",
                    "25% on TZS 760,001 - 1,000,000",
                    "30% above TZS 1,000,000"
                ],
                "tips": "Use TRA PAYE calculator for accuracy.",
                "reference": "Income Tax Act Third Schedule"
            },
            {
                "step": 3,
                "title": "Prepare PAYE Schedule",
                "description": "Compile employee-by-employee PAYE breakdown.",
                "checklist": [
                    "Employee TIN",
                    "Gross pay per employee",
                    "Deductions",
                    "Net PAYE per employee"
                ],
                "tips": "Ensure all employees have valid TINs.",
                "reference": "TAA"
            },
            {
                "step": 4,
                "title": "File and Remit",
                "description": "Submit PAYE return and remit tax by 7th of following month.",
                "checklist": [
                    "File via TRA Portal",
                    "Pay via approved channels",
                    "Keep payment receipts",
                    "Issue payslips to employees"
                ],
                "tips": "Penalties apply for late remittance.",
                "reference": "TAA Section 44"
            }
        ]
    },
    
    "withholding_tax": {
        "title": "Withholding Tax Compliance",
        "category": "WITHHOLDING_TAX",
        "jurisdiction": "TANZANIA",
        "steps": [
            {
                "step": 1,
                "title": "Identify Withholding Obligations",
                "description": "Determine which payments require withholding tax.",
                "checklist": [
                    "Dividends (10%)",
                    "Interest (10%)",
                    "Royalties (15%)",
                    "Management/technical fees (15%)",
                    "Rent (10%)",
                    "Contract payments (2%)"
                ],
                "tips": "Check for treaty relief for non-resident payees.",
                "reference": "Income Tax Act Section 82-86"
            },
            {
                "step": 2,
                "title": "Calculate and Withhold",
                "description": "Apply correct withholding rate and deduct from payment.",
                "checklist": [
                    "Apply correct rate",
                    "Obtain payee TIN",
                    "Issue withholding certificate",
                    "Maintain records"
                ],
                "tips": "Gross-up if paying net of tax.",
                "reference": "Income Tax Act Section 84"
            },
            {
                "step": 3,
                "title": "Remit to TRA",
                "description": "Pay withheld taxes to TRA by the 7th of following month.",
                "checklist": [
                    "File withholding return",
                    "Pay via approved channels",
                    "Issue certificates to payees",
                    "Keep copies"
                ],
                "tips": "Late remittance attracts significant penalties.",
                "reference": "TAA Section 44"
            }
        ]
    },
    
    "tax_appeal": {
        "title": "Tax Appeal Process",
        "category": "TAX_DISPUTE",
        "jurisdiction": "TANZANIA",
        "steps": [
            {
                "step": 1,
                "title": "Object to Assessment",
                "description": "File objection with TRA within 30 days of assessment.",
                "checklist": [
                    "Write formal objection letter",
                    "State grounds for objection",
                    "Attach supporting documents",
                    "Pay undisputed tax"
                ],
                "tips": "Objection is mandatory before appeal.",
                "reference": "TAA Section 51"
            },
            {
                "step": 2,
                "title": "TRA Review",
                "description": "TRA reviews objection and issues decision.",
                "checklist": [
                    "Attend TRA meetings if requested",
                    "Provide additional information",
                    "Await TRA decision",
                    "Review decision carefully"
                ],
                "tips": "TRA has 90 days to respond.",
                "reference": "TAA Section 52"
            },
            {
                "step": 3,
                "title": "Appeal to TRAB",
                "description": "If unsatisfied, appeal to Tax Revenue Appeals Board within 30 days.",
                "checklist": [
                    "File appeal with TRAB",
                    "Pay filing fees",
                    "Submit grounds of appeal",
                    "Prepare for hearing"
                ],
                "tips": "TRAB: https://www.trab.go.tz",
                "reference": "Tax Revenue Appeals Act"
            },
            {
                "step": 4,
                "title": "Appeal to TRAT",
                "description": "Further appeal to Tax Revenue Appeals Tribunal on points of law.",
                "checklist": [
                    "File within 30 days of TRAB decision",
                    "Engage tax litigation specialist",
                    "Prepare legal arguments",
                    "Attend tribunal hearing"
                ],
                "tips": "TRAT: https://www.trat.go.tz",
                "reference": "Tax Revenue Appeals Act"
            },
            {
                "step": 5,
                "title": "Court of Appeal",
                "description": "Final appeal to Court of Appeal on points of law only.",
                "checklist": [
                    "File within 30 days",
                    "Engage advocate",
                    "Prepare legal brief",
                    "Await judgment"
                ],
                "tips": "Consider costs vs. potential recovery.",
                "reference": "Court of Appeal Rules"
            }
        ]
    },
    
    "transfer_pricing": {
        "title": "Transfer Pricing Compliance",
        "category": "TRANSFER_PRICING",
        "jurisdiction": "TANZANIA",
        "steps": [
            {
                "step": 1,
                "title": "Identify Related Party Transactions",
                "description": "Identify all transactions with associated enterprises.",
                "checklist": [
                    "Parent-subsidiary transactions",
                    "Intercompany loans",
                    "Management fees",
                    "IP royalties",
                    "Goods and services"
                ],
                "tips": "25% ownership threshold for associated enterprise.",
                "reference": "Income Tax Act Section 33"
            },
            {
                "step": 2,
                "title": "Determine Arm's Length Price",
                "description": "Apply appropriate transfer pricing method.",
                "checklist": [
                    "Comparable Uncontrolled Price (CUP)",
                    "Resale Price Method",
                    "Cost Plus Method",
                    "Transactional Net Margin Method (TNMM)",
                    "Profit Split Method"
                ],
                "tips": "CUP is preferred method where comparables exist.",
                "reference": "OECD TP Guidelines"
            },
            {
                "step": 3,
                "title": "Prepare Documentation",
                "description": "Maintain contemporaneous TP documentation.",
                "checklist": [
                    "Master file",
                    "Local file",
                    "Country-by-Country Report (if applicable)",
                    "Benchmarking analysis"
                ],
                "tips": "Documentation must be ready at filing time.",
                "reference": "TRA TP Rules"
            },
            {
                "step": 4,
                "title": "File TP Disclosure",
                "description": "Submit TP disclosure with annual tax return.",
                "checklist": [
                    "Complete TP disclosure form",
                    "Attach summary of transactions",
                    "Declare methods used",
                    "Keep full documentation available"
                ],
                "tips": "Penalties for non-compliance are significant.",
                "reference": "TAA"
            }
        ]
    }
}


# =============================================================================
# PYDANTIC SCHEMAS
# =============================================================================

class ChatMessage(BaseModel):
    """Chat message from user"""
    message: str = Field(..., min_length=1)
    input_mode: InputMode = InputMode.TEXT
    context: Optional[str] = None
    session_id: Optional[str] = None


class ChatResponse(BaseModel):
    """Response from chatbot"""
    response: str
    suggestions: List[str] = []
    references: List[Dict[str, str]] = []
    procedure_steps: Optional[Dict] = None
    audio_response: Optional[str] = None


class KnowledgeQuery(BaseModel):
    """Query for knowledge base"""
    topic: str
    jurisdiction: Optional[TaxJurisdiction] = TaxJurisdiction.TANZANIA
    category: Optional[TaxCategory] = None


class VoiceInput(BaseModel):
    """Voice input data"""
    audio_data: str  # Base64 encoded audio
    language: str = "en-TZ"


# =============================================================================
# CHATBOT LOGIC
# =============================================================================

def process_tax_query(message: str, context: Optional[str] = None) -> Dict[str, Any]:
    """Process natural language tax query and return relevant information."""
    
    message_lower = message.lower()
    response = {
        "response": "",
        "suggestions": [],
        "references": [],
        "procedure_steps": None
    }
    
    # Detect intent and topic
    if any(word in message_lower for word in ["corporate", "company tax", "income tax", "cit"]):
        response["response"] = """**Corporate Income Tax (Tanzania)**

The standard corporate tax rate in Tanzania is **30%** on taxable income.

**Key Points:**
- Filing deadline: Within 6 months after end of accounting period
- Installment taxes: Payable quarterly
- Authority: Tanzania Revenue Authority (TRA)

**Filing Process:**
1. Calculate taxable income from accounting profit
2. Apply capital allowances and deductions
3. Compute tax liability at 30%
4. File via TRA Taxpayer Portal
5. Pay any balance due

Would you like me to guide you through the corporate tax return filing process step by step?"""
        
        response["suggestions"] = [
            "Show me the step-by-step filing process",
            "What expenses are non-deductible?",
            "How do I calculate capital allowances?",
            "What are the installment tax rules?"
        ]
        response["references"] = [
            {"name": "TRA Website", "url": "https://www.tra.go.tz"},
            {"name": "Income Tax Act", "reference": "CAP. 332"}
        ]
        response["procedure_steps"] = TAX_PROCEDURES.get("corporate_tax_return")
    
    elif any(word in message_lower for word in ["vat", "value added", "output", "input tax"]):
        response["response"] = """**Value Added Tax (Tanzania)**

The standard VAT rate in Tanzania is **18%**.

**Key Points:**
- Registration threshold: TZS 200 million annual turnover
- Filing: Monthly by 20th of following month
- Authority: Tanzania Revenue Authority (TRA)

**VAT Categories:**
- Standard rated: 18%
- Zero-rated: Exports, certain food items
- Exempt: Financial services, education, health

Would you like me to guide you through the VAT return filing process?"""
        
        response["suggestions"] = [
            "Show VAT return filing steps",
            "What items are zero-rated?",
            "How to claim input VAT?",
            "What are exempt supplies?"
        ]
        response["references"] = [
            {"name": "TRA Portal", "url": "https://taxpayerportal.tra.go.tz"},
            {"name": "VAT Act", "reference": "CAP. 148"}
        ]
        response["procedure_steps"] = TAX_PROCEDURES.get("vat_return")
    
    elif any(word in message_lower for word in ["paye", "payroll", "salary", "employee tax"]):
        response["response"] = """**Pay As You Earn (PAYE) - Tanzania**

PAYE is withheld from employee salaries using progressive rates.

**Current PAYE Rates (Monthly):**
- 0% on first TZS 270,000
- 8% on TZS 270,001 - 520,000
- 20% on TZS 520,001 - 760,000
- 25% on TZS 760,001 - 1,000,000
- 30% above TZS 1,000,000

**Filing:** Monthly by 7th of following month

Would you like the detailed PAYE filing process?"""
        
        response["suggestions"] = [
            "Show PAYE calculation example",
            "What benefits are taxable?",
            "PAYE filing process",
            "Penalties for late payment"
        ]
        response["references"] = [
            {"name": "TRA PAYE Calculator", "url": "https://www.tra.go.tz"},
            {"name": "Income Tax Act", "reference": "Third Schedule"}
        ]
        response["procedure_steps"] = TAX_PROCEDURES.get("paye_return")
    
    elif any(word in message_lower for word in ["withholding", "wht", "dividend", "interest", "royalty"]):
        response["response"] = """**Withholding Tax (Tanzania)**

Withholding tax rates on various payments:

| Payment Type | Resident | Non-Resident |
|-------------|----------|--------------|
| Dividends | 10% | 10% |
| Interest | 10% | 10% |
| Royalties | 15% | 15% |
| Management fees | 15% | 15% |
| Technical services | 15% | 15% |
| Rent | 10% | 10% |
| Contract payments | 2% | 2% |

**Filing:** Remit by 7th of following month

Would you like detailed withholding tax compliance steps?"""
        
        response["suggestions"] = [
            "Show withholding compliance steps",
            "Treaty relief procedures",
            "Withholding certificates",
            "Penalties for non-compliance"
        ]
        response["references"] = [
            {"name": "Income Tax Act", "reference": "Section 82-86"}
        ]
        response["procedure_steps"] = TAX_PROCEDURES.get("withholding_tax")
    
    elif any(word in message_lower for word in ["transfer pricing", "related party", "arm's length", "tp"]):
        response["response"] = """**Transfer Pricing (Tanzania)**

Tanzania follows OECD Transfer Pricing principles.

**Key Requirements:**
- Document transactions with associated enterprises
- Apply arm's length principle
- Maintain contemporaneous documentation
- File TP disclosure with annual return

**Methods:**
1. Comparable Uncontrolled Price (CUP)
2. Resale Price Method
3. Cost Plus Method
4. Transactional Net Margin Method (TNMM)
5. Profit Split Method

Would you like the complete TP compliance guide?"""
        
        response["suggestions"] = [
            "TP documentation requirements",
            "How to select TP method",
            "Benchmarking analysis",
            "TP audit preparation"
        ]
        response["references"] = [
            {"name": "OECD TP Guidelines", "url": "https://www.oecd.org/tax/transfer-pricing"},
            {"name": "Income Tax Act", "reference": "Section 33"}
        ]
        response["procedure_steps"] = TAX_PROCEDURES.get("transfer_pricing")
    
    elif any(word in message_lower for word in ["appeal", "dispute", "objection", "trab", "trat"]):
        response["response"] = """**Tax Appeal Process (Tanzania)**

If you disagree with a TRA assessment, follow this process:

**Appeal Hierarchy:**
1. **Objection to TRA** (within 30 days)
2. **TRAB** - Tax Revenue Appeals Board
3. **TRAT** - Tax Revenue Appeals Tribunal
4. **Court of Appeal** (points of law only)

**Important:**
- Always pay undisputed tax first
- Keep all documentation
- Meet strict deadlines

Would you like the detailed appeal process?"""
        
        response["suggestions"] = [
            "How to write an objection letter",
            "TRAB filing procedures",
            "Timeline for appeals",
            "When to engage a tax advocate"
        ]
        response["references"] = [
            {"name": "TRAB", "url": "https://www.trab.go.tz"},
            {"name": "TRAT", "url": "https://www.trat.go.tz"}
        ]
        response["procedure_steps"] = TAX_PROCEDURES.get("tax_appeal")
    
    elif any(word in message_lower for word in ["learn", "training", "certification", "course", "cpd"]):
        response["response"] = """**Tax Learning & Professional Development**

**International Certifications:**
- CTA (Chartered Tax Advisor) - https://www.tax.org.uk
- ACCA - https://www.accaglobal.com
- AICPA & CIMA - https://www.aicpa-cima.com
- ADIT (International Tax) - https://www.tax.org.uk/adit

**African Bodies:**
- NBAA Tanzania - https://www.nbaa.go.tz
- ICPAK Kenya - https://www.icpak.com
- ICPAR Rwanda - https://icparwanda.com

**Online Platforms:**
- Coursera Tax Courses
- LinkedIn Learning
- IBFD Online Courses

Would you like details on any specific certification?"""
        
        response["suggestions"] = [
            "Tell me about CTA qualification",
            "ACCA tax papers",
            "IBFD training courses",
            "CPD requirements in Tanzania"
        ]
        response["references"] = [
            {"name": "NBAA Tanzania", "url": "https://www.nbaa.go.tz"},
            {"name": "IBFD Training", "url": "https://www.ibfd.org/Training"}
        ]
    
    elif any(word in message_lower for word in ["east africa", "eac", "kenya", "uganda", "rwanda"]):
        response["response"] = """**East African Tax Resources**

**Revenue Authorities:**
- Kenya: KRA - https://www.kra.go.ke
- Uganda: URA - https://www.ura.go.ug
- Rwanda: RRA - https://www.rra.gov.rw
- Burundi: OBR - https://www.obr.bi

**Regional Bodies:**
- EAC Secretariat - https://www.eac.int
- EATGN (Tax Justice) - https://www.eataxgovernance.net

**Harmonization Efforts:**
- EAC Customs Management Act
- Common External Tariff
- Tax policy coordination

What specific EAC tax topic interests you?"""
        
        response["suggestions"] = [
            "EAC customs procedures",
            "Cross-border tax issues",
            "Double taxation treaties",
            "EAC tax harmonization"
        ]
        response["references"] = [
            {"name": "EAC Secretariat", "url": "https://www.eac.int"},
            {"name": "EATGN", "url": "https://www.eataxgovernance.net"}
        ]
    
    elif any(word in message_lower for word in ["resource", "reference", "website", "journal", "publication"]):
        response["response"] = """**Tax Reference Resources**

**Global:**
- IBFD Tax Research: https://research.ibfd.org
- OECD Tax: https://www.oecd.org/tax
- Tax Notes: https://www.taxnotes.com
- Bloomberg Tax: https://www.bloombergtax.com

**Africa:**
- ATAF: https://ataftax.org
- Big 4 Africa practices

**Tanzania:**
- TRA: https://www.tra.go.tz
- TRA Portal: https://taxpayerportal.tra.go.tz

**Journals:**
- Bulletin for International Taxation
- World Tax Journal
- International VAT Monitor

Which resource would you like more details on?"""
        
        response["suggestions"] = [
            "How to access IBFD",
            "Free tax resources",
            "Academic tax research",
            "Professional journals"
        ]
        response["references"] = [
            {"name": "IBFD", "url": "https://www.ibfd.org"},
            {"name": "ATAF", "url": "https://ataftax.org"},
            {"name": "TRA", "url": "https://www.tra.go.tz"}
        ]
    
    else:
        # Default response
        response["response"] = """**IFS Celeritas Tax Knowledge Assistant**

I can help you with:

**Tanzania Tax:**
- Corporate Tax (CIT)
- Value Added Tax (VAT)
- Pay As You Earn (PAYE)
- Withholding Tax
- Transfer Pricing
- Tax Appeals

**East Africa:**
- EAC tax harmonization
- Cross-border issues
- Regional authorities

**Professional Development:**
- Certifications (CTA, ACCA, CIMA)
- Training courses
- CPD resources

**What would you like to know about?**"""
        
        response["suggestions"] = [
            "Corporate tax filing process",
            "VAT return requirements",
            "PAYE calculation",
            "Transfer pricing compliance",
            "Tax appeal procedures",
            "Professional certifications"
        ]
        response["references"] = [
            {"name": "TRA Tanzania", "url": "https://www.tra.go.tz"}
        ]
    
    return response


# =============================================================================
# API ENDPOINTS
# =============================================================================

@router.post("/chat", response_model=Dict[str, Any])
def tax_chatbot(
    chat: ChatMessage,
    db: Session = Depends(get_db),
    current_user: CurrentUser = Depends(has_role(settings.ROLES))
):
    """
    POST /api/v1/tax-knowledge/chat
    Interactive chatbot for tax knowledge and guidance.
    Supports text and voice input.
    """
    response = process_tax_query(chat.message, chat.context)
    
    # Add voice response indicator if voice mode
    if chat.input_mode == InputMode.VOICE:
        response["audio_response"] = "AUDIO_READY"  # Placeholder for TTS integration
    
    return {
        "input_mode": chat.input_mode.value,
        "query": chat.message,
        **response,
        "timestamp": datetime.utcnow().isoformat()
    }


@router.get("/procedures")
def list_tax_procedures(
    jurisdiction: Optional[str] = "TANZANIA",
    db: Session = Depends(get_db),
    current_user: CurrentUser = Depends(has_role(settings.ROLES))
):
    """
    GET /api/v1/tax-knowledge/procedures
    List all available tax procedures with step-by-step guides.
    """
    procedures = []
    for key, proc in TAX_PROCEDURES.items():
        if proc.get("jurisdiction", "").upper() == jurisdiction.upper():
            procedures.append({
                "id": key,
                "title": proc["title"],
                "jurisdiction": proc["jurisdiction"],
                "steps_count": len(proc["steps"])
            })
    
    return {
        "jurisdiction": jurisdiction,
        "procedures": procedures,
        "total": len(procedures)
    }


@router.get("/procedures/{procedure_id}")
def get_procedure_steps(
    procedure_id: str,
    db: Session = Depends(get_db),
    current_user: CurrentUser = Depends(has_role(settings.ROLES))
):
    """
    GET /api/v1/tax-knowledge/procedures/{procedure_id}
    Get detailed step-by-step guide for a specific tax procedure.
    """
    procedure = TAX_PROCEDURES.get(procedure_id)
    
    if not procedure:
        raise HTTPException(status_code=404, detail="Procedure not found")
    
    return procedure


@router.get("/resources")
def get_tax_resources(
    jurisdiction: Optional[TaxJurisdiction] = TaxJurisdiction.TANZANIA,
    category: Optional[str] = None,
    db: Session = Depends(get_db),
    current_user: CurrentUser = Depends(has_role(settings.ROLES))
):
    """
    GET /api/v1/tax-knowledge/resources
    Get tax reference resources by jurisdiction and category.
    """
    resources = {}
    
    if jurisdiction == TaxJurisdiction.TANZANIA:
        resources = TAX_KNOWLEDGE_BASE.get("TANZANIA", {})
    elif jurisdiction == TaxJurisdiction.EAC:
        resources = TAX_KNOWLEDGE_BASE.get("EAST_AFRICA", {})
    elif jurisdiction == TaxJurisdiction.AFRICA:
        resources = TAX_KNOWLEDGE_BASE.get("AFRICA", {})
    elif jurisdiction == TaxJurisdiction.GLOBAL:
        resources = TAX_KNOWLEDGE_BASE.get("GLOBAL", {})
    
    return {
        "jurisdiction": jurisdiction.value,
        "resources": resources
    }


@router.get("/certifications")
def get_tax_certifications(
    db: Session = Depends(get_db),
    current_user: CurrentUser = Depends(has_role(settings.ROLES))
):
    """
    GET /api/v1/tax-knowledge/certifications
    Get information about professional tax certifications.
    """
    return TAX_KNOWLEDGE_BASE.get("CERTIFICATIONS", {})


@router.get("/learning-platforms")
def get_learning_platforms(
    db: Session = Depends(get_db),
    current_user: CurrentUser = Depends(has_role(settings.ROLES))
):
    """
    GET /api/v1/tax-knowledge/learning-platforms
    Get tax learning platforms and courses.
    """
    return TAX_KNOWLEDGE_BASE.get("LEARNING", {})


@router.get("/rates/{tax_type}")
def get_tax_rates(
    tax_type: str,
    jurisdiction: TaxJurisdiction = TaxJurisdiction.TANZANIA,
    db: Session = Depends(get_db),
    current_user: CurrentUser = Depends(has_role(settings.ROLES))
):
    """
    GET /api/v1/tax-knowledge/rates/{tax_type}
    Get current tax rates for specified tax type.
    """
    if jurisdiction != TaxJurisdiction.TANZANIA:
        raise HTTPException(status_code=400, detail="Currently only Tanzania rates available")
    
    tz_taxes = TAX_KNOWLEDGE_BASE.get("TANZANIA", {}).get("tax_types", {})
    
    if tax_type.lower() not in tz_taxes:
        available = list(tz_taxes.keys())
        raise HTTPException(
            status_code=404, 
            detail=f"Tax type not found. Available: {available}"
        )
    
    return {
        "tax_type": tax_type,
        "jurisdiction": jurisdiction.value,
        **tz_taxes[tax_type.lower()]
    }


@router.get("/authorities")
def get_tax_authorities(
    jurisdiction: TaxJurisdiction = TaxJurisdiction.TANZANIA,
    db: Session = Depends(get_db),
    current_user: CurrentUser = Depends(has_role(settings.ROLES))
):
    """
    GET /api/v1/tax-knowledge/authorities
    Get tax authority contact information.
    """
    if jurisdiction == TaxJurisdiction.TANZANIA:
        return TAX_KNOWLEDGE_BASE.get("TANZANIA", {})
    elif jurisdiction == TaxJurisdiction.EAC:
        return TAX_KNOWLEDGE_BASE.get("EAST_AFRICA", {}).get("revenue_authorities", [])
    else:
        return {"message": "Use EAC or TANZANIA for specific authorities"}


@router.post("/voice-query")
def process_voice_query(
    voice_input: VoiceInput,
    db: Session = Depends(get_db),
    current_user: CurrentUser = Depends(has_role(settings.ROLES))
):
    """
    POST /api/v1/tax-knowledge/voice-query
    Process voice input for tax queries.
    Note: Requires integration with speech-to-text service.
    """
    # Placeholder for voice processing
    # In production, integrate with:
    # - Google Cloud Speech-to-Text
    # - Azure Speech Services
    # - AWS Transcribe
    
    return {
        "message": "Voice processing ready",
        "supported_languages": ["en-TZ", "sw-TZ", "en-KE", "en-UG"],
        "instructions": "Submit base64 encoded audio in audio_data field",
        "note": "Integration with speech-to-text service required for production"
    }


@router.get("/search")
def search_knowledge_base(
    query: str = Query(..., min_length=2),
    db: Session = Depends(get_db),
    current_user: CurrentUser = Depends(has_role(settings.ROLES))
):
    """
    GET /api/v1/tax-knowledge/search
    Search the tax knowledge base.
    """
    query_lower = query.lower()
    results = []
    
    # Search through procedures
    for key, proc in TAX_PROCEDURES.items():
        if query_lower in proc["title"].lower() or query_lower in key.lower():
            results.append({
                "type": "PROCEDURE",
                "id": key,
                "title": proc["title"],
                "match": "title"
            })
        
        # Search steps
        for step in proc["steps"]:
            if query_lower in step["description"].lower():
                results.append({
                    "type": "PROCEDURE_STEP",
                    "procedure_id": key,
                    "step": step["step"],
                    "title": step["title"],
                    "match": "description"
                })
    
    # Search knowledge base
    def search_dict(d, path=""):
        for k, v in d.items():
            current_path = f"{path}.{k}" if path else k
            if isinstance(v, dict):
                search_dict(v, current_path)
            elif isinstance(v, str) and query_lower in v.lower():
                results.append({
                    "type": "KNOWLEDGE",
                    "path": current_path,
                    "content": v[:200] + "..." if len(v) > 200 else v
                })
    
    search_dict(TAX_KNOWLEDGE_BASE)
    
    return {
        "query": query,
        "results": results[:20],  # Limit results
        "total_found": len(results)
    }


@router.get("/quick-reference")
def get_quick_reference(
    db: Session = Depends(get_db),
    current_user: CurrentUser = Depends(has_role(settings.ROLES))
):
    """
    GET /api/v1/tax-knowledge/quick-reference
    Get quick reference card for common tax information.
    """
    return {
        "tanzania_tax_summary": {
            "corporate_tax": "30%",
            "vat": "18%",
            "paye_max": "30%",
            "withholding_dividends": "10%",
            "withholding_interest": "10%",
            "withholding_royalties": "15%"
        },
        "deadlines": {
            "vat_return": "20th of following month",
            "paye_return": "7th of following month",
            "withholding_remittance": "7th of following month",
            "corporate_tax_return": "6 months after year-end",
            "installment_tax": "Quarterly"
        },
        "key_websites": {
            "tra": "https://www.tra.go.tz",
            "tra_portal": "https://taxpayerportal.tra.go.tz",
            "trab": "https://www.trab.go.tz",
            "trat": "https://www.trat.go.tz"
        },
        "legislation": [
            "Income Tax Act (CAP. 332)",
            "VAT Act (CAP. 148)",
            "Tax Administration Act 2015",
            "Tax Revenue Appeals Act"
        ]
    }
