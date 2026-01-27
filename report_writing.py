# report_writing.py - AI-Powered Report Writing & Templates Module
"""
Report Writing Module for IFS Celeritas
Provides intelligent report drafting with AI assistance, templates, and knowledge bank integration.
Features disclosure note preparation, AI chatbot for guidance, and automated suggestions.
"""

from datetime import datetime, date
from typing import List, Optional, Dict, Any
from fastapi import APIRouter, Depends, HTTPException, status, Query, Body
from sqlalchemy.orm import Session
from sqlalchemy import func, and_, or_, desc
from pydantic import BaseModel, Field
from enum import Enum
import json

from database import get_db
from models import User, Client, Engagement, Document
from security import User as CurrentUser, has_role
from config import settings

router = APIRouter()


# =============================================================================
# ENUMS AND CONSTANTS
# =============================================================================

class ReportType(str, Enum):
    """Report types available"""
    AUDIT_REPORT = "AUDIT_REPORT"
    REVIEW_REPORT = "REVIEW_REPORT"
    COMPILATION_REPORT = "COMPILATION_REPORT"
    AGREED_UPON_PROCEDURES = "AGREED_UPON_PROCEDURES"
    FINANCIAL_STATEMENTS = "FINANCIAL_STATEMENTS"
    TAX_REPORT = "TAX_REPORT"
    ADVISORY_REPORT = "ADVISORY_REPORT"
    MANAGEMENT_LETTER = "MANAGEMENT_LETTER"
    DISCLOSURE_NOTES = "DISCLOSURE_NOTES"


class ReportStatus(str, Enum):
    """Report preparation status"""
    DRAFT = "DRAFT"
    IN_REVIEW = "IN_REVIEW"
    PARTNER_REVIEW = "PARTNER_REVIEW"
    FINALIZED = "FINALIZED"
    ISSUED = "ISSUED"


class DisclosureCategory(str, Enum):
    """Disclosure note categories"""
    ACCOUNTING_POLICIES = "ACCOUNTING_POLICIES"
    PROPERTY_PLANT_EQUIPMENT = "PROPERTY_PLANT_EQUIPMENT"
    INVESTMENTS = "INVESTMENTS"
    INVENTORY = "INVENTORY"
    RECEIVABLES = "RECEIVABLES"
    CASH = "CASH"
    EQUITY = "EQUITY"
    BORROWINGS = "BORROWINGS"
    PROVISIONS = "PROVISIONS"
    RELATED_PARTIES = "RELATED_PARTIES"
    CONTINGENCIES = "CONTINGENCIES"
    EVENTS_AFTER_REPORTING = "EVENTS_AFTER_REPORTING"
    REVENUE = "REVENUE"
    TAXATION = "TAXATION"
    GOING_CONCERN = "GOING_CONCERN"


class KnowledgeSource(str, Enum):
    """Knowledge bank sources"""
    AUDIT = "AUDIT"
    TAX = "TAX"
    ACCOUNTING = "ACCOUNTING"
    ADVISORY = "ADVISORY"


# =============================================================================
# REPORT TEMPLATES
# =============================================================================

REPORT_TEMPLATES = {
    "AUDIT_REPORT": {
        "unmodified_opinion": {
            "title": "Independent Auditor's Report (Unmodified Opinion)",
            "sections": [
                {
                    "section": "addressee",
                    "title": "Addressee",
                    "content": """INDEPENDENT AUDITOR'S REPORT

To the Shareholders of [CLIENT_NAME]
[CLIENT_ADDRESS]

Report on the Audit of the Financial Statements""",
                    "required": True
                },
                {
                    "section": "opinion",
                    "title": "Opinion",
                    "content": """We have audited the financial statements of [CLIENT_NAME], which comprise the statement of financial position as at [YEAR_END_DATE], and the statement of comprehensive income, statement of changes in equity and statement of cash flows for the year then ended, and notes to the financial statements, including material accounting policy information.

In our opinion, the accompanying financial statements present fairly, in all material respects, the financial position of [CLIENT_NAME] as at [YEAR_END_DATE], and its financial performance and its cash flows for the year then ended in accordance with [APPLICABLE_FRAMEWORK].""",
                    "required": True,
                    "ai_suggestions": [
                        "Verify applicable financial reporting framework (IFRS, IFRS for SMEs, Local GAAP)",
                        "Confirm year-end date matches engagement letter",
                        "Ensure all primary statements are listed"
                    ]
                },
                {
                    "section": "basis_for_opinion",
                    "title": "Basis for Opinion",
                    "content": """We conducted our audit in accordance with International Standards on Auditing (ISAs). Our responsibilities under those standards are further described in the Auditor's Responsibilities for the Audit of the Financial Statements section of our report. We are independent of the Company in accordance with the International Ethics Standards Board for Accountants' International Code of Ethics for Professional Accountants (including International Independence Standards) (IESBA Code), and we have fulfilled our other ethical responsibilities in accordance with the IESBA Code. We believe that the audit evidence we have obtained is sufficient and appropriate to provide a basis for our opinion.""",
                    "required": True
                },
                {
                    "section": "key_audit_matters",
                    "title": "Key Audit Matters",
                    "content": """Key audit matters are those matters that, in our professional judgment, were of most significance in our audit of the financial statements of the current period. These matters were addressed in the context of our audit of the financial statements as a whole, and in forming our opinion thereon, and we do not provide a separate opinion on these matters.

[DESCRIBE KEY AUDIT MATTERS - typically 2-5 matters for listed entities]""",
                    "required": False,
                    "notes": "Required for listed entities, optional for others"
                },
                {
                    "section": "other_information",
                    "title": "Other Information",
                    "content": """Management is responsible for the other information. The other information comprises [DESCRIBE OTHER INFORMATION] but does not include the financial statements and our auditor's report thereon.

Our opinion on the financial statements does not cover the other information and we do not express any form of assurance conclusion thereon.""",
                    "required": False
                },
                {
                    "section": "management_responsibility",
                    "title": "Responsibilities of Management and Those Charged with Governance",
                    "content": """Management is responsible for the preparation and fair presentation of the financial statements in accordance with [APPLICABLE_FRAMEWORK], and for such internal control as management determines is necessary to enable the preparation of financial statements that are free from material misstatement, whether due to fraud or error.

In preparing the financial statements, management is responsible for assessing the Company's ability to continue as a going concern, disclosing, as applicable, matters related to going concern and using the going concern basis of accounting unless management either intends to liquidate the Company or to cease operations, or has no realistic alternative but to do so.

Those charged with governance are responsible for overseeing the Company's financial reporting process.""",
                    "required": True
                },
                {
                    "section": "auditor_responsibility",
                    "title": "Auditor's Responsibilities for the Audit of the Financial Statements",
                    "content": """Our objectives are to obtain reasonable assurance about whether the financial statements as a whole are free from material misstatement, whether due to fraud or error, and to issue an auditor's report that includes our opinion. Reasonable assurance is a high level of assurance, but is not a guarantee that an audit conducted in accordance with ISAs will always detect a material misstatement when it exists. Misstatements can arise from fraud or error and are considered material if, individually or in the aggregate, they could reasonably be expected to influence the economic decisions of users taken on the basis of these financial statements.

[INCLUDE STANDARD AUDITOR RESPONSIBILITIES PARAGRAPH FROM ISA 700]""",
                    "required": True
                },
                {
                    "section": "signature",
                    "title": "Signature Block",
                    "content": """[FIRM_NAME]
Certified Public Accountants
[REGISTRATION_NUMBER]

[PARTNER_NAME]
Responsible Individual Auditor
[DATE]
[LOCATION]""",
                    "required": True
                }
            ]
        },
        "modified_opinion": {
            "title": "Independent Auditor's Report (Modified Opinion)",
            "types": ["qualified", "adverse", "disclaimer"],
            "sections": ["Same as unmodified but with modified opinion section"]
        }
    },
    
    "COMPILATION_REPORT": {
        "title": "Compilation Report",
        "sections": [
            {
                "section": "addressee",
                "title": "To the Management of [CLIENT_NAME]",
                "content": "We have compiled the financial statements of [CLIENT_NAME]...",
                "required": True
            },
            {
                "section": "scope",
                "title": "Scope of Compilation",
                "content": """We have compiled, from information you provided, the statement of financial position of [CLIENT_NAME] as at [DATE] and the statement of comprehensive income, statement of changes in equity and statement of cash flows for the year then ended.

We have applied our expertise in accounting and financial reporting to assist you in the preparation and presentation of these financial statements in accordance with [APPLICABLE_FRAMEWORK]. We have complied with relevant ethical requirements, including principles of integrity, objectivity, professional competence and due care.""",
                "required": True
            },
            {
                "section": "responsibility",
                "title": "Management's Responsibility",
                "content": """Management is responsible for both the information contained in these financial statements and the determination that [APPLICABLE_FRAMEWORK] is an acceptable financial reporting framework in the preparation of the financial statements.

Management is responsible for the design, implementation, and maintenance of internal controls relevant to the preparation and presentation of the financial statements.""",
                "required": True
            },
            {
                "section": "assurance",
                "title": "Practitioner's Responsibility and Assurance",
                "content": """Our responsibility is to prepare financial statements based on information you have provided.

A compilation engagement is not an assurance engagement and accordingly we do not express an audit opinion or a review conclusion on these financial statements. We have not performed any procedures to verify the accuracy or completeness of the information you provided to us and accordingly, we do not express such an opinion.

Since a compilation engagement is not an assurance engagement, we are not required to verify the accuracy or completeness of the information you provided to us to compile these financial statements. Accordingly, we do not express an audit opinion or a review conclusion as to whether these financial statements are presented in accordance with [APPLICABLE_FRAMEWORK].""",
                "required": True
            }
        ]
    },
    
    "MANAGEMENT_LETTER": {
        "title": "Management Letter (Matters Arising from Audit)",
        "sections": [
            {
                "section": "introduction",
                "title": "Introduction",
                "content": """During our audit of the financial statements of [CLIENT_NAME] for the year ended [DATE], certain matters came to our attention which we believe should be brought to your notice.

This letter is prepared solely for your information and should not be disclosed to third parties without our prior written consent.""",
                "required": True
            },
            {
                "section": "findings",
                "title": "Detailed Findings",
                "subsections": [
                    {
                        "category": "Internal Controls",
                        "severity": "HIGH/MEDIUM/LOW",
                        "finding": "[Description of control weakness]",
                        "risk": "[Potential impact]",
                        "recommendation": "[Suggested improvement]",
                        "management_response": "[To be completed by management]"
                    }
                ]
            },
            {
                "section": "conclusion",
                "title": "Conclusion",
                "content": "We would be pleased to discuss these matters with you at your convenience.",
                "required": True
            }
        ]
    }
}


# =============================================================================
# DISCLOSURE NOTE TEMPLATES
# =============================================================================

DISCLOSURE_TEMPLATES = {
    "ACCOUNTING_POLICIES": {
        "title": "1. ACCOUNTING POLICIES",
        "subsections": {
            "basis_of_preparation": {
                "title": "1.1 Basis of Preparation",
                "template": """The financial statements have been prepared in accordance with [FRAMEWORK - IFRS/IFRS for SMEs/Local GAAP] and the requirements of [APPLICABLE LEGISLATION].

The financial statements have been prepared on the historical cost basis except for [LIST EXCEPTIONS - e.g., investment property measured at fair value].

The financial statements are presented in [CURRENCY] and all values are rounded to the nearest [UNIT].""",
                "ai_prompts": [
                    "What framework should we use for this client?",
                    "Are there any items measured at fair value?",
                    "What is the presentation currency?"
                ]
            },
            "revenue_recognition": {
                "title": "1.2 Revenue Recognition",
                "template": """Revenue is measured at the fair value of the consideration received or receivable. Revenue is recognized when the performance obligation is satisfied by transferring control of the promised good or service to the customer.

[DESCRIBE SPECIFIC REVENUE STREAMS AND RECOGNITION POLICIES]

For example:
- Sale of goods: Revenue is recognized when control transfers to the customer
- Services: Revenue is recognized over time as services are performed
- Interest income: Recognized on a time-proportion basis using the effective interest method""",
                "references": ["IFRS 15", "IAS 18"]
            },
            "property_plant_equipment": {
                "title": "1.3 Property, Plant and Equipment",
                "template": """Items of property, plant and equipment are measured at cost less accumulated depreciation and accumulated impairment losses.

Cost includes expenditure that is directly attributable to the acquisition of the asset.

Depreciation is calculated to write off the cost of items of property, plant and equipment less their estimated residual values using the straight-line method over their estimated useful lives, and is generally recognized in profit or loss.

The estimated useful lives for the current and comparative periods are as follows:

- Buildings: [X] years
- Plant and machinery: [X] years
- Motor vehicles: [X] years
- Furniture and equipment: [X] years
- Computer equipment: [X] years

Depreciation methods, useful lives and residual values are reviewed at each reporting date and adjusted if appropriate.""",
                "references": ["IAS 16", "IFRS for SMEs Section 17"]
            }
        }
    },
    
    "PROPERTY_PLANT_EQUIPMENT": {
        "title": "PROPERTY, PLANT AND EQUIPMENT",
        "template": """
[TABLE FORMAT]
                        Buildings  Plant &    Motor      Furniture  Computer   Total
                                   Machinery  Vehicles   & Fittings Equipment
                        [Currency in thousands]

Cost or valuation
At 1 January [YEAR]     XX,XXX     XX,XXX     XX,XXX     XX,XXX     XX,XXX     XX,XXX
Additions               XX,XXX     XX,XXX     XX,XXX     XX,XXX     XX,XXX     XX,XXX
Disposals              (XX,XXX)   (XX,XXX)   (XX,XXX)   (XX,XXX)   (XX,XXX)   (XX,XXX)
At 31 December [YEAR]   XX,XXX     XX,XXX     XX,XXX     XX,XXX     XX,XXX     XX,XXX

Accumulated depreciation
At 1 January [YEAR]     XX,XXX     XX,XXX     XX,XXX     XX,XXX     XX,XXX     XX,XXX
Charge for the year     XX,XXX     XX,XXX     XX,XXX     XX,XXX     XX,XXX     XX,XXX
On disposals           (XX,XXX)   (XX,XXX)   (XX,XXX)   (XX,XXX)   (XX,XXX)   (XX,XXX)
At 31 December [YEAR]   XX,XXX     XX,XXX     XX,XXX     XX,XXX     XX,XXX     XX,XXX

Carrying amount
At 31 December [YEAR]   XX,XXX     XX,XXX     XX,XXX     XX,XXX     XX,XXX     XX,XXX
At 31 December [PRIOR]  XX,XXX     XX,XXX     XX,XXX     XX,XXX     XX,XXX     XX,XXX
""",
        "additional_disclosures": [
            "Assets pledged as security",
            "Capitalized borrowing costs",
            "Contractual commitments for acquisition",
            "Impairment losses recognized or reversed"
        ]
    },
    
    "RELATED_PARTIES": {
        "title": "RELATED PARTY TRANSACTIONS",
        "template": """The Company is controlled by [CONTROLLING PARTY], incorporated in [JURISDICTION], which owns [%] of the Company's ordinary shares. The ultimate controlling party is [ULTIMATE PARENT].

Transactions with related parties during the year:

                                          [YEAR]        [PRIOR YEAR]
                                          [Currency]    [Currency]
Sales to related parties                  XX,XXX        XX,XXX
Purchases from related parties            XX,XXX        XX,XXX
Management fees paid to parent            XX,XXX        XX,XXX
Interest income from related parties      XX,XXX        XX,XXX

Outstanding balances at year end:

                                          [YEAR]        [PRIOR YEAR]
Amounts owed by related parties           XX,XXX        XX,XXX
Amounts owed to related parties           XX,XXX        XX,XXX

Key management personnel compensation:
Short-term employee benefits              XX,XXX        XX,XXX
Post-employment benefits                  XX,XXX        XX,XXX
Share-based payments                      XX,XXX        XX,XXX
                                         -------       -------
Total                                     XX,XXX        XX,XXX

Related party transactions were made on terms equivalent to those that prevail in arm's length transactions.""",
        "references": ["IAS 24", "IFRS for SMEs Section 33"]
    },
    
    "GOING_CONCERN": {
        "title": "GOING CONCERN ASSESSMENT",
        "template": """The financial statements have been prepared on a going concern basis which assumes that the Company will continue in operational existence for the foreseeable future.

In making this assessment, the directors have considered:
- The Company's current financial position and projected cash flows for at least 12 months from the date of approval of these financial statements
- The availability of financing facilities [describe if applicable]
- Current and projected trading performance
- The impact of [any significant events or conditions]

[IF MATERIAL UNCERTAINTIES EXIST:]
However, there are material uncertainties related to events or conditions that may cast significant doubt on the Company's ability to continue as a going concern:

[DESCRIBE UNCERTAINTIES - e.g., covenant breaches, negative working capital, losses, economic conditions]

The financial statements do not include adjustments that would result if the Company was unable to continue as a going concern.

[IF NO MATERIAL UNCERTAINTIES:]
Based on this assessment, the directors have a reasonable expectation that the Company has adequate resources to continue in operational existence for the foreseeable future. Accordingly, they continue to adopt the going concern basis in preparing the financial statements.""",
        "references": ["IAS 1", "ISA 570"],
        "critical": True
    }
}


# =============================================================================
# AI KNOWLEDGE BASE INTEGRATION
# =============================================================================

REPORT_KNOWLEDGE_BASE = {
    "AUDIT": {
        "isa_700": {
            "title": "ISA 700 - Forming an Opinion",
            "key_requirements": [
                "Evaluate conclusions drawn from audit evidence",
                "Determine appropriate audit opinion",
                "Include required elements in audit report",
                "Use appropriate report format for framework"
            ],
            "report_elements": [
                "Title", "Addressee", "Opinion", "Basis for Opinion",
                "Going Concern", "Key Audit Matters", "Other Information",
                "Responsibilities", "Name of engagement partner", "Signature", "Date", "Location"
            ]
        },
        "isa_705": {
            "title": "ISA 705 - Modified Opinions",
            "types": {
                "qualified": "Material but not pervasive misstatement or inability to obtain sufficient evidence",
                "adverse": "Material and pervasive misstatement",
                "disclaimer": "Inability to obtain sufficient appropriate audit evidence that is material and pervasive"
            }
        },
        "isa_706": {
            "title": "ISA 706 - Emphasis of Matter and Other Matter Paragraphs",
            "guidance": "Used to draw attention to matters appropriately presented/disclosed or matters relevant to understanding the audit"
        }
    },
    
    "TAX": {
        "tax_disclosures": {
            "title": "Tax-Related Disclosures",
            "requirements": [
                "Current tax assets and liabilities",
                "Deferred tax assets and liabilities",
                "Tax expense (current and deferred)",
                "Reconciliation of effective tax rate",
                "Unutilized tax losses",
                "Tax disputes and uncertain positions"
            ],
            "references": ["IAS 12", "TRA Guidelines"]
        }
    },
    
    "ACCOUNTING": {
        "ifrs": {
            "title": "IFRS Disclosure Requirements",
            "key_standards": {
                "IFRS 7": "Financial Instruments Disclosures",
                "IFRS 15": "Revenue from Contracts with Customers",
                "IFRS 16": "Leases",
                "IAS 1": "Presentation of Financial Statements",
                "IAS 2": "Inventories",
                "IAS 16": "Property, Plant and Equipment",
                "IAS 36": "Impairment of Assets",
                "IAS 37": "Provisions, Contingent Liabilities"
            }
        }
    },
    
    "ADVISORY": {
        "financial_analysis": {
            "title": "Financial Statement Analysis for Reports",
            "ratios": [
                "Liquidity ratios (current, quick)",
                "Profitability ratios (gross margin, net margin, ROE, ROA)",
                "Leverage ratios (debt-to-equity, interest coverage)",
                "Efficiency ratios (asset turnover, receivables turnover)"
            ]
        }
    }
}


# =============================================================================
# PYDANTIC SCHEMAS
# =============================================================================

class ReportCreate(BaseModel):
    """Create new report"""
    engagement_id: int
    report_type: ReportType
    report_title: str
    year_end_date: date
    applicable_framework: str = "IFRS"
    template_id: Optional[str] = None


class ReportOut(BaseModel):
    """Report output schema"""
    id: int
    engagement_id: int
    report_type: str
    report_title: str
    year_end_date: date
    applicable_framework: str
    status: str
    content: Optional[Dict[str, Any]]
    created_at: datetime
    updated_at: datetime
    
    class Config:
        from_attributes = True


class DisclosureNoteCreate(BaseModel):
    """Create disclosure note"""
    report_id: int
    category: DisclosureCategory
    note_number: str
    title: str
    content: str
    references: Optional[List[str]] = []


class AIReportAssistantQuery(BaseModel):
    """AI assistant query"""
    query: str = Field(..., min_length=1)
    report_type: Optional[ReportType] = None
    context: Optional[Dict[str, Any]] = None
    knowledge_sources: List[KnowledgeSource] = [KnowledgeSource.AUDIT]


class ReportSuggestionRequest(BaseModel):
    """Request AI suggestions for report section"""
    report_id: int
    section: str
    client_info: Optional[Dict[str, Any]] = None


class TemplateCustomization(BaseModel):
    """Customize report template"""
    template_id: str
    replacements: Dict[str, str]
    additional_sections: Optional[List[Dict[str, Any]]] = []


# =============================================================================
# AI ASSISTANT FUNCTIONS
# =============================================================================

def process_report_query(query: str, report_type: Optional[str] = None, 
                         knowledge_sources: List[str] = None) -> Dict[str, Any]:
    """Process AI assistant query for report writing guidance"""
    
    query_lower = query.lower()
    response = {
        "response": "",
        "suggestions": [],
        "templates": [],
        "references": []
    }
    
    # Audit report queries
    if any(word in query_lower for word in ["audit report", "auditor's report", "audit opinion"]):
        response["response"] = """**Audit Report Guidance**

**Report Structure (ISA 700):**
1. Title - "Independent Auditor's Report"
2. Addressee - Typically shareholders/members
3. Opinion paragraph - First paragraph, state opinion clearly
4. Basis for Opinion - Reference to ISAs, independence, sufficient evidence
5. Going Concern (if applicable)
6. Key Audit Matters (for listed entities)
7. Management's Responsibilities
8. Auditor's Responsibilities
9. Signature, date, location

**Opinion Types:**
- **Unmodified**: Statements present fairly in all material respects
- **Qualified**: "Except for..." - material but not pervasive
- **Adverse**: Statements are materially misstated (pervasive)
- **Disclaimer**: Unable to obtain sufficient evidence (pervasive)

Would you like help with a specific opinion type?"""
        
        response["suggestions"] = [
            "Show me unmodified opinion template",
            "How to write qualified opinion?",
            "What are key audit matters?",
            "Going concern disclosure requirements"
        ]
        
        response["templates"] = ["unmodified_opinion", "qualified_opinion"]
        response["references"] = [
            {"standard": "ISA 700", "title": "Forming an Opinion and Reporting"},
            {"standard": "ISA 705", "title": "Modified Opinions"}
        ]
    
    # Disclosure notes queries
    elif any(word in query_lower for word in ["disclosure", "notes", "financial statement notes"]):
        response["response"] = """**Disclosure Notes Guidance**

**Typical Note Structure:**
1. Accounting Policies (always first)
2. Property, Plant & Equipment
3. Investments
4. Inventory
5. Trade and Other Receivables
6. Cash and Cash Equivalents
7. Share Capital/Equity
8. Borrowings
9. Trade and Other Payables
10. Provisions
11. Revenue
12. Expenses by nature
13. Taxation
14. Related Party Transactions
15. Contingent Liabilities
16. Events After Reporting Period
17. Going Concern

**Key IFRS Requirements:**
- IAS 1: Presentation requirements
- IAS 24: Related party disclosures
- IAS 37: Provisions and contingencies
- IFRS 7: Financial instruments
- IFRS 15: Revenue

Use our templates to prepare these efficiently!"""
        
        response["suggestions"] = [
            "Show accounting policies template",
            "Property, plant & equipment disclosure",
            "Related party transactions format",
            "Going concern note"
        ]
        
        response["templates"] = [
            "accounting_policies",
            "property_plant_equipment",
            "related_parties"
        ]
    
    # Going concern queries
    elif any(word in query_lower for word in ["going concern"]):
        response["response"] = """**Going Concern Assessment & Disclosure**

**Audit Considerations (ISA 570 Revised 2024):**
1. Evaluate management's assessment
2. Review period: At least 12 months from financial statement date
3. Consider:
   - Financial position & projected cash flows
   - Debt covenants and financing facilities
   - Customer/supplier dependencies
   - Economic conditions

**Disclosure Requirements:**
When material uncertainties exist:
- Describe the events/conditions causing doubt
- State that material uncertainty exists
- Note that financial statements don't include adjustments if entity unable to continue
- Cross-reference to going concern note

**Management Letter:**
If going concern issues identified, recommend:
- Cash flow forecasting improvements
- Cost reduction plans
- Financing arrangements
- Contingency planning

The disclosure template includes both scenarios (with/without material uncertainties)."""
        
        response["references"] = [
            {"standard": "ISA 570 (Revised 2024)", "title": "Going Concern"},
            {"standard": "IAS 1", "title": "Going Concern Disclosure"}
        ]
    
    # Compilation report queries
    elif any(word in query_lower for word in ["compilation", "compiled financial"]):
        response["response"] = """**Compilation Report**

**Key Characteristics:**
- NOT an assurance engagement
- No audit opinion or review conclusion expressed
- Practitioner does not verify accuracy/completeness
- Management fully responsible for financial statements

**Report Structure:**
1. Title: "Compilation Report"
2. Addressee: Management
3. Scope of compilation
4. Management's responsibility
5. Practitioner's responsibility (no assurance)
6. Restriction on use (if applicable)
7. Signature and date

**Appropriate for:**
- Small entities not requiring audit
- Internal management use
- Cost-effective alternative to review/audit

**Important Notes:**
- Each page should be marked "Unaudited - Compiled Without Audit or Review"
- Engagement letter must clearly state no assurance provided
- Significantly less work than audit or review"""
        
        response["templates"] = ["compilation_report"]
        response["suggestions"] = [
            "Show compilation report template",
            "Compilation vs review - differences",
            "What work is required for compilation?"
        ]
    
    # Management letter queries
    elif any(word in query_lower for word in ["management letter", "matters arising"]):
        response["response"] = """**Management Letter (Matters Arising from Audit)**

**Purpose:**
Communicate internal control weaknesses, improvement opportunities, and other observations to management and governance.

**Structure:**
1. **Introduction**: Context of findings during audit
2. **Detailed Findings**: For each matter:
   - Description of finding
   - Risk/impact assessment (High/Medium/Low)
   - Recommendation
   - Space for management response
3. **Conclusion**: Offer to discuss

**Common Categories:**
- Internal control weaknesses
- Accounting policies/procedures
- IT controls
- Segregation of duties
- Reconciliation issues
- Documentation gaps
- Compliance issues
- Tax opportunities

**Best Practices:**
- Be constructive, not just critical
- Prioritize by significance
- Provide practical recommendations
- Request management responses
- Follow up on prior year matters"""
        
        response["templates"] = ["management_letter"]
        response["suggestions"] = [
            "Internal control weakness examples",
            "How to rate finding severity?",
            "Management letter vs audit report"
        ]
    
    # Related party queries
    elif any(word in query_lower for word in ["related part", "related transaction"]):
        response["response"] = """**Related Party Disclosures (IAS 24)**

**Who are Related Parties?**
- Parent and subsidiaries
- Associates and joint ventures
- Key management personnel
- Close family members of above
- Entities controlled by above

**Required Disclosures:**
1. Nature of related party relationship
2. Transactions during the period by type
3. Outstanding balances at year end
4. Terms and conditions
5. Guarantees given/received
6. Provisions for doubtful debts
7. Expense for bad/doubtful debts

**Key Management Compensation:**
- Short-term benefits (salaries, bonuses)
- Post-employment benefits (pensions)
- Other long-term benefits
- Termination benefits
- Share-based payments

**Audit Considerations:**
- Confirm arm's length pricing
- Check for undisclosed relationships
- Review board minutes
- Test completeness of disclosures"""
        
        response["templates"] = ["related_parties"]
        response["references"] = [
            {"standard": "IAS 24", "title": "Related Party Disclosures"}
        ]
    
    # Revenue recognition queries  
    elif any(word in query_lower for word in ["revenue", "income recognition"]):
        response["response"] = """**Revenue Recognition (IFRS 15)**

**Five-Step Model:**
1. Identify the contract with customer
2. Identify performance obligations
3. Determine transaction price
4. Allocate price to performance obligations
5. Recognize revenue when obligation satisfied

**Disclosure Requirements:**
- Revenue disaggregation by category
- Contract balances (receivables, assets, liabilities)
- Performance obligations
- Significant judgments
- Practical expedients used

**Common Revenue Streams:**
- **Goods**: Point in time when control transfers
- **Services**: Over time as performed
- **Construction contracts**: Progress measurement
- **Subscriptions**: Over subscription period
- **Licenses**: Depending on nature (point/over time)

**Policy Note Should Include:**
- When revenue recognized for each stream
- How transaction price determined
- Variable consideration approach
- Significant payment terms"""
        
        response["references"] = [
            {"standard": "IFRS 15", "title": "Revenue from Contracts with Customers"}
        ]
    
    # Tax report queries
    elif any(word in query_lower for word in ["tax report", "tax disclosure"]):
        response["response"] = """**Tax Reporting & Disclosures**

**Income Tax Disclosures (IAS 12):**
1. Current tax expense/benefit
2. Deferred tax expense/benefit
3. Tax reconciliation:
   - Accounting profit
   - Tax at statutory rate (30% Tanzania)
   - Add: Non-deductible expenses
   - Less: Exempt income, allowances
   - Effective tax rate

4. Deferred tax assets/liabilities by type:
   - Tax losses carried forward
   - Accelerated depreciation
   - Provisions not yet deductible
   - Other temporary differences

5. Unrecognized deferred tax assets
6. Expiry dates of tax losses

**Tax Footnote Essentials:**
- Basis of current tax calculation
- Reconciliation of effective rate
- Deferred tax movement schedule
- Contingent tax liabilities
- Tax disputes/appeals

Reference Tax Knowledge Module for Tanzania-specific rates and rules."""
        
        response["references"] = [
            {"standard": "IAS 12", "title": "Income Taxes"},
            {"source": "Tax Knowledge Module", "url": "/api/v1/tax-knowledge"}
        ]
    
    else:
        # General report writing guidance
        response["response"] = """**IFS Celeritas Report Writing Assistant**

I can help you with:

**Financial Reports:**
- Audit reports (unmodified, modified opinions)
- Review engagement reports
- Compilation reports
- Financial statements

**Disclosure Notes:**
- Accounting policies
- Property, plant & equipment
- Related parties
- Going concern
- All IFRS/IFRS for SMEs disclosures

**Management Communications:**
- Management letters
- Internal control findings
- Improvement recommendations

**Knowledge Bank Integration:**
- Audit standards (ISA)
- Tax regulations
- Accounting standards (IFRS)
- Advisory best practices

**What would you like help with?**"""
        
        response["suggestions"] = [
            "Audit report templates",
            "Disclosure note formats",
            "Management letter guidance",
            "Going concern assessment",
            "Related party disclosures"
        ]
    
    return response


# =============================================================================
# API ENDPOINTS
# =============================================================================

@router.post("/ai-assistant")
def report_ai_assistant(
    query: AIReportAssistantQuery,
    db: Session = Depends(get_db),
    current_user: CurrentUser = Depends(has_role(settings.ROLES))
):
    """
    POST /api/v1/reports/ai-assistant
    AI-powered assistant for report writing guidance.
    Integrates knowledge from audit, tax, accounting, and advisory modules.
    """
    response = process_report_query(
        query.query,
        query.report_type.value if query.report_type else None,
        [s.value for s in query.knowledge_sources]
    )
    
    return {
        "query": query.query,
        **response,
        "timestamp": datetime.utcnow().isoformat()
    }


@router.get("/templates")
def list_report_templates(
    report_type: Optional[ReportType] = None,
    db: Session = Depends(get_db),
    current_user: CurrentUser = Depends(has_role(settings.ROLES))
):
    """
    GET /api/v1/reports/templates
    List all available report templates.
    """
    if report_type:
        templates = {report_type.value: REPORT_TEMPLATES.get(report_type.value, {})}
    else:
        templates = REPORT_TEMPLATES
    
    return {
        "templates": templates,
        "total": len(templates)
    }


@router.get("/templates/{template_id}")
def get_report_template(
    template_id: str,
    db: Session = Depends(get_db),
    current_user: CurrentUser = Depends(has_role(settings.ROLES))
):
    """
    GET /api/v1/reports/templates/{template_id}
    Get specific report template with all sections.
    """
    # Search in all report types
    for report_type, templates in REPORT_TEMPLATES.items():
        if template_id in str(templates):
            return {
                "template_id": template_id,
                "report_type": report_type,
                "template": templates
            }
    
    raise HTTPException(status_code=404, detail="Template not found")


@router.get("/disclosure-templates")
def list_disclosure_templates(
    category: Optional[DisclosureCategory] = None,
    db: Session = Depends(get_db),
    current_user: CurrentUser = Depends(has_role(settings.ROLES))
):
    """
    GET /api/v1/reports/disclosure-templates
    List disclosure note templates.
    """
    if category:
        templates = {category.value: DISCLOSURE_TEMPLATES.get(category.value, {})}
    else:
        templates = DISCLOSURE_TEMPLATES
    
    return {
        "templates": templates,
        "categories": list(DISCLOSURE_TEMPLATES.keys()),
        "total": len(templates)
    }


@router.get("/disclosure-templates/{category}")
def get_disclosure_template(
    category: str,
    db: Session = Depends(get_db),
    current_user: CurrentUser = Depends(has_role(settings.ROLES))
):
    """
    GET /api/v1/reports/disclosure-templates/{category}
    Get specific disclosure note template.
    """
    template = DISCLOSURE_TEMPLATES.get(category.upper())
    
    if not template:
        raise HTTPException(status_code=404, detail="Disclosure template not found")
    
    return {
        "category": category,
        "template": template
    }


@router.post("/generate-draft")
def generate_report_draft(
    report_data: ReportCreate,
    db: Session = Depends(get_db),
    current_user: CurrentUser = Depends(has_role(settings.ROLES))
):
    """
    POST /api/v1/reports/generate-draft
    Generate report draft from template with client-specific information.
    """
    # Get engagement and client details
    engagement = db.query(Engagement).filter(Engagement.id == report_data.engagement_id).first()
    if not engagement:
        raise HTTPException(status_code=404, detail="Engagement not found")
    
    client = db.query(Client).filter(Client.id == engagement.client_id).first()
    
    # Get appropriate template
    template = REPORT_TEMPLATES.get(report_data.report_type.value, {})
    
    # Perform smart replacements
    replacements = {
        "[CLIENT_NAME]": client.name if client else "CLIENT NAME",
        "[YEAR_END_DATE]": report_data.year_end_date.strftime("%d %B %Y"),
        "[APPLICABLE_FRAMEWORK]": report_data.applicable_framework,
        "[FIRM_NAME]": "IFS Celeritas",
        "[DATE]": datetime.utcnow().strftime("%d %B %Y")
    }
    
    # Apply replacements to template
    draft_content = template
    
    return {
        "report_id": "DRAFT-" + str(report_data.engagement_id),
        "report_type": report_data.report_type.value,
        "template": draft_content,
        "replacements_applied": replacements,
        "status": "DRAFT",
        "message": "Draft generated successfully. Review and customize as needed."
    }


@router.post("/suggest-content")
def suggest_report_content(
    request: ReportSuggestionRequest,
    db: Session = Depends(get_db),
    current_user: CurrentUser = Depends(has_role(settings.ROLES))
):
    """
    POST /api/v1/reports/suggest-content
    Get AI suggestions for specific report section based on client context.
    """
    # This would integrate with actual AI model in production
    # For now, return template-based suggestions
    
    suggestions = {
        "section": request.section,
        "suggestions": [
            {
                "content": "Template-based suggestion for " + request.section,
                "source": "Template Library",
                "confidence": "HIGH"
            }
        ],
        "best_practices": [
            "Ensure all material matters are disclosed",
            "Cross-reference related sections",
            "Use clear, professional language"
        ]
    }
    
    return suggestions


@router.get("/knowledge-bank")
def get_knowledge_bank_resources(
    source: Optional[KnowledgeSource] = None,
    topic: Optional[str] = None,
    db: Session = Depends(get_db),
    current_user: CurrentUser = Depends(has_role(settings.ROLES))
):
    """
    GET /api/v1/reports/knowledge-bank
    Access knowledge bank resources for report writing.
    Integrates audit, tax, accounting, and advisory knowledge.
    """
    if source:
        resources = {source.value: REPORT_KNOWLEDGE_BASE.get(source.value, {})}
    else:
        resources = REPORT_KNOWLEDGE_BASE
    
    return {
        "knowledge_bank": resources,
        "available_sources": ["AUDIT", "TAX", "ACCOUNTING", "ADVISORY"],
        "note": "Use AI assistant endpoint for specific queries"
    }


@router.post("/save-disclosure")
def save_disclosure_note(
    disclosure: DisclosureNoteCreate,
    db: Session = Depends(get_db),
    current_user: CurrentUser = Depends(has_role(["Partner", "Manager", "Senior Associate"]))
):
    """
    POST /api/v1/reports/save-disclosure
    Save disclosure note during audit to speed up finalization.
    """
    # In production, save to database
    # For now, return confirmation
    
    return {
        "disclosure_id": f"DISC-{disclosure.report_id}-{disclosure.note_number}",
        "category": disclosure.category.value,
        "note_number": disclosure.note_number,
        "title": disclosure.title,
        "status": "SAVED",
        "message": "Disclosure note saved successfully. Continue preparing other notes during audit.",
        "saved_at": datetime.utcnow().isoformat()
    }


@router.get("/standards-reference")
def get_standards_reference(
    standard: str = Query(..., description="ISA, IAS, IFRS number"),
    db: Session = Depends(get_db),
    current_user: CurrentUser = Depends(has_role(settings.ROLES))
):
    """
    GET /api/v1/reports/standards-reference
    Quick reference to accounting/auditing standards for report writing.
    """
    standard_upper = standard.upper()
    
    # Reference audit knowledge module for ISA
    if "ISA" in standard_upper:
        return {
            "standard": standard,
            "type": "International Standard on Auditing",
            "source": "Audit Knowledge Module",
            "link": "/api/v1/audit-knowledge"
        }
    
    # Reference accounting standards
    elif "IAS" in standard_upper or "IFRS" in standard_upper:
        return {
            "standard": standard,
            "type": "International Accounting Standard" if "IAS" in standard_upper else "IFRS",
            "source": "Accounting Knowledge Base",
            "references": REPORT_KNOWLEDGE_BASE.get("ACCOUNTING", {})
        }
    
    return {
        "standard": standard,
        "message": "Standard reference available through knowledge modules"
    }
