# api/advisory_knowledge.py - Advisory Knowledge Module with Chatbot Functionality
"""
Advisory Knowledge Module for IFS Celeritas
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

from database import get_db
from models import User, Client, Engagement
from security import User as CurrentUser, has_role
from config import settings

router = APIRouter()


# =============================================================================
# ENUMS AND CONSTANTS
# =============================================================================

class AdvisoryCategory(str, Enum):
    """Advisory service categories"""
    STRATEGY = "STRATEGY"
    FINANCIAL_ADVISORY = "FINANCIAL_ADVISORY"
    M_AND_A = "M_AND_A"
    DUE_DILIGENCE = "DUE_DILIGENCE"
    VALUATION = "VALUATION"
    RESTRUCTURING = "RESTRUCTURING"
    BUSINESS_PLANNING = "BUSINESS_PLANNING"
    RISK_MANAGEMENT = "RISK_MANAGEMENT"
    FEASIBILITY_STUDIES = "FEASIBILITY_STUDIES"
    MARKET_RESEARCH = "MARKET_RESEARCH"


class InputMode(str, Enum):
    """Chat input mode"""
    TEXT = "TEXT"
    VOICE = "VOICE"


# =============================================================================
# ADVISORY KNOWLEDGE BASE
# =============================================================================

ADVISORY_KNOWLEDGE_BASE = {
    # ==========================================================================
    # TANZANIA & EAST AFRICA ADVISORY RESOURCES
    # ==========================================================================
    "TANZANIA_EAST_AFRICA": {
        "professional_firms": [
            {
                "name": "BDO East Africa",
                "website": "https://www.bdo.co.tz",
                "services": ["Audit", "Tax", "Advisory", "M&A"],
                "coverage": "Kenya, Uganda, Tanzania, Rwanda, Ethiopia, Burundi, DR Congo",
                "staff": "400+ professional staff"
            },
            {
                "name": "KPMG Tanzania",
                "website": "https://home.kpmg/tz",
                "services": ["Audit", "Tax", "Financial Advisory", "International Development Advisory"],
                "staff": "175+ professional staff",
                "established": "1996"
            },
            {
                "name": "PwC Tanzania",
                "website": "https://www.pwc.com/tz",
                "services": ["Audit", "Tax", "Advisory"],
                "description": "Comprehensive advisory services"
            },
            {
                "name": "Deloitte Tanzania",
                "website": "https://www2.deloitte.com/tz",
                "services": ["Audit", "Consulting", "Financial Advisory", "Risk Advisory", "Tax"]
            },
            {
                "name": "EY Tanzania",
                "website": "https://www.ey.com/en_tz",
                "services": ["Assurance", "Consulting", "Strategy", "Transactions", "Tax"]
            }
        ],
        "research_advisory": [
            {
                "name": "Africa Insight Advisors",
                "website": "https://www.africainsightadvisors.com",
                "founded": "2015",
                "offices": ["Dar es Salaam", "Nairobi"],
                "specialization": ["M&A", "Capital Raising", "Strategic Advisory"]
            },
            {
                "name": "In On Africa (IOA)",
                "website": "https://www.inonafrica.com",
                "description": "Leading research and intelligence firm",
                "coverage": "All 54 African countries",
                "services": ["Comprehensive market research", "Business intelligence"]
            },
            {
                "name": "Agile Africa",
                "website": "https://www.agileafrica.co",
                "established": "2009",
                "team": "Pan-African team from East and Southern Africa",
                "type": "Multidisciplinary consulting firm"
            }
        ]
    },
    
    # ==========================================================================
    # AFRICA-WIDE ADVISORY RESOURCES
    # ==========================================================================
    "AFRICA": {
        "consulting_platforms": [
            {
                "name": "Consultancy Africa",
                "website": "https://www.consultancy.africa",
                "description": "Africa consulting industry platform tracking news, trends, and top consulting firms across the continent"
            },
            {
                "name": "Africa International Advisors",
                "website": "https://www.africainternationaladvisors.com",
                "services": ["Public service reform", "Energy transition", "Infrastructure"],
                "established": "2002"
            }
        ],
        "development_finance": [
            {
                "name": "African Development Bank",
                "website": "https://www.afdb.org",
                "knowledge_portal": "https://www.afdb.org/en/knowledge",
                "resources": ["Research", "Data", "Knowledge on African development"]
            }
        ]
    },
    
    # ==========================================================================
    # GLOBAL ADVISORY RESOURCES
    # ==========================================================================
    "GLOBAL": {
        "learning_platforms": {
            "professional_development": [
                {"name": "LinkedIn Learning", "website": "https://www.linkedin.com/learning", "courses": "16,000+", "integration": "LinkedIn profiles"},
                {"name": "Coursera", "website": "https://www.coursera.org", "partners": "200+ universities and companies", "offerings": ["Courses", "MicroMasters", "Professional certificates"]},
                {"name": "edX", "website": "https://www.edx.org", "founders": "Harvard and MIT", "offerings": ["Courses", "MicroMaster", "Professional certificates"]},
                {"name": "Udemy", "website": "https://www.udemy.com", "courses": "155,000+", "topics": "13 categories including business, technology, health"},
                {"name": "Udacity", "website": "https://www.udacity.com", "focus": "Tech education through Nanodegree programs", "areas": ["Data science", "AI", "Cloud computing"]},
                {"name": "Skillshare", "website": "https://www.skillshare.com", "focus": "Creative online learning", "areas": ["Design", "Photography", "Creative skills"]},
                {"name": "Khan Academy", "website": "https://www.khanacademy.org", "type": "Free, world-class education"}
            ],
            "business_learning": [
                {"name": "Harvard Business Review", "website": "https://hbr.org", "type": "Business thought leadership"},
                {"name": "MIT OpenCourseWare", "website": "https://ocw.mit.edu", "type": "Free MIT course materials"},
                {"name": "Stanford Online", "website": "https://online.stanford.edu", "type": "Stanford courses"}
            ]
        },
        "financial_institutions": {
            "world_bank": {
                "main": "https://www.worldbank.org",
                "open_data": "https://data.worldbank.org",
                "databank": "https://databank.worldbank.org",
                "knowledge_repo": "https://openknowledge.worldbank.org",
                "documents": "https://documents.worldbank.org",
                "data_indicators": "2,000+ indicators for 200+ countries",
                "history": "50 years of data",
                "languages": ["English", "Spanish", "French", "Arabic"]
            },
            "imf": {
                "main": "https://www.imf.org",
                "data": "https://data.imf.org",
                "publications": "https://www.imf.org/en/Publications",
                "resources": ["Economic data", "Research", "Country reports"]
            },
            "others": [
                {"name": "United Nations Data", "website": "https://data.un.org"},
                {"name": "OECD iLibrary", "website": "https://www.oecd-ilibrary.org"},
                {"name": "UNCTAD", "website": "https://unctad.org"}
            ]
        },
        "research_databases": {
            "business_intelligence": [
                {"name": "Factiva (Dow Jones)", "website": "https://www.dowjones.com/professional/factiva", "sources": "33,000+ authoritative sources"},
                {"name": "Bloomberg", "website": "https://www.bloomberg.com", "type": "Global business and finance"},
                {"name": "Reuters", "website": "https://www.reuters.com", "type": "Global news"},
                {"name": "Financial Times", "website": "https://www.ft.com", "type": "Financial news and analysis"}
            ],
            "academic_research": [
                {"name": "Google Scholar", "website": "https://scholar.google.com"},
                {"name": "JSTOR", "website": "https://www.jstor.org"},
                {"name": "ResearchGate", "website": "https://www.researchgate.net"},
                {"name": "SSRN", "website": "https://www.ssrn.com", "full_name": "Social Science Research Network"}
            ]
        },
        "consulting_insights": {
            "mbb": [
                {"name": "McKinsey & Company", "insights": "https://www.mckinsey.com/featured-insights", "focus": "Strategy consulting"},
                {"name": "Boston Consulting Group (BCG)", "insights": "https://www.bcg.com/publications", "focus": "Management consulting"},
                {"name": "Bain & Company", "insights": "https://www.bain.com/insights", "focus": "Business consulting"}
            ]
        },
        "professional_bodies": [
            {"name": "IFAC", "full_name": "International Federation of Accountants", "website": "https://www.ifac.org"},
            {"name": "IMC", "full_name": "Institute of Management Consultants", "website": "https://www.imcusa.org"},
            {"name": "CIMA", "full_name": "Chartered Institute of Management Accountants", "website": "https://www.cimaglobal.com"}
        ],
        "free_resources": [
            {"name": "MIT Sloan Management Review", "website": "https://sloanreview.mit.edu"},
            {"name": "Project Gutenberg", "website": "https://www.gutenberg.org"},
            {"name": "Internet Archive", "website": "https://archive.org"},
            {"name": "Open Library", "website": "https://openlibrary.org"}
        ]
    }
}


# =============================================================================
# ADVISORY PROCEDURES STEP-BY-STEP GUIDES
# =============================================================================

ADVISORY_PROCEDURES = {
    "due_diligence": {
        "title": "Financial Due Diligence Process",
        "category": "DUE_DILIGENCE",
        "steps": [
            {
                "step": 1,
                "title": "Engagement Setup & Planning",
                "description": "Define scope, timeline, and assemble the due diligence team.",
                "checklist": [
                    "Sign engagement letter",
                    "Define scope (financial, tax, legal, operational)",
                    "Assemble team with relevant expertise",
                    "Prepare information request list",
                    "Set up virtual data room access"
                ],
                "tips": "Clear scope definition prevents scope creep and manages client expectations.",
                "deliverable": "Due diligence plan and information request list"
            },
            {
                "step": 2,
                "title": "Information Gathering",
                "description": "Collect and organize target company information.",
                "checklist": [
                    "Financial statements (3-5 years)",
                    "Management accounts",
                    "Tax returns and assessments",
                    "Contracts (customers, suppliers, employees)",
                    "Legal documents (incorporation, licenses, permits)",
                    "Operational data (KPIs, systems)",
                    "Debt agreements and guarantees"
                ],
                "tips": "Use data room management software to track document requests and receipts.",
                "deliverable": "Organized data room with indexed documents"
            },
            {
                "step": 3,
                "title": "Financial Analysis",
                "description": "Analyze historical financial performance and quality of earnings.",
                "checklist": [
                    "Normalize EBITDA (remove non-recurring items)",
                    "Trend analysis (revenue, costs, margins)",
                    "Working capital analysis",
                    "Cash flow analysis",
                    "Revenue quality assessment",
                    "Cost structure review",
                    "Identify off-balance sheet items"
                ],
                "tips": "Focus on cash generation ability, not just reported profits.",
                "deliverable": "Financial analysis workbook with normalized figures"
            },
            {
                "step": 4,
                "title": "Risk Identification",
                "description": "Identify and assess financial, operational, and compliance risks.",
                "checklist": [
                    "Customer concentration risk",
                    "Supplier dependency",
                    "Regulatory compliance issues",
                    "Pending litigation",
                    "Tax exposures",
                    "Related party transactions",
                    "Key person dependency"
                ],
                "tips": "Quantify risks where possible to aid buyer's decision-making.",
                "deliverable": "Risk register with impact assessment"
            },
            {
                "step": 5,
                "title": "Management Interviews",
                "description": "Conduct interviews with key management to clarify findings.",
                "checklist": [
                    "CFO/Finance team",
                    "CEO/COO",
                    "Sales/Commercial director",
                    "Operations manager",
                    "HR manager",
                    "IT manager"
                ],
                "tips": "Prepare specific questions based on document review findings.",
                "deliverable": "Interview notes and management responses"
            },
            {
                "step": 6,
                "title": "Report Drafting",
                "description": "Compile findings into comprehensive due diligence report.",
                "checklist": [
                    "Executive summary",
                    "Company overview",
                    "Financial analysis",
                    "Risk assessment",
                    "Key findings and red flags",
                    "Recommendations",
                    "Appendices with supporting data"
                ],
                "tips": "Use clear, concise language. Highlight deal-breakers prominently.",
                "deliverable": "Draft due diligence report"
            },
            {
                "step": 7,
                "title": "Client Presentation & Finalization",
                "description": "Present findings to client and finalize report.",
                "checklist": [
                    "Prepare presentation slides",
                    "Present key findings",
                    "Address client questions",
                    "Incorporate client feedback",
                    "Finalize and issue report"
                ],
                "tips": "Be prepared to defend findings with supporting evidence.",
                "deliverable": "Final due diligence report"
            }
        ]
    },
    
    "business_valuation": {
        "title": "Business Valuation Process",
        "category": "VALUATION",
        "steps": [
            {
                "step": 1,
                "title": "Define Valuation Purpose & Standard",
                "description": "Clarify why valuation is needed and applicable standards.",
                "checklist": [
                    "Purpose: M&A, fundraising, tax, litigation, divorce",
                    "Standard of value: Fair market value, fair value, investment value",
                    "Applicable regulations (IFRS 13, IVS, local requirements)",
                    "Valuation date",
                    "Level of assurance required"
                ],
                "tips": "Purpose drives methodology and assumptions.",
                "deliverable": "Engagement letter with clear purpose and scope"
            },
            {
                "step": 2,
                "title": "Gather Business Information",
                "description": "Collect comprehensive business and financial data.",
                "checklist": [
                    "Historical financials (3-5 years)",
                    "Business plan and forecasts",
                    "Industry and market data",
                    "Competitive landscape",
                    "Customer and supplier information",
                    "Asset register",
                    "Management structure"
                ],
                "tips": "Quality of information directly impacts valuation accuracy.",
                "deliverable": "Information memorandum"
            },
            {
                "step": 3,
                "title": "Select Valuation Approach",
                "description": "Choose appropriate valuation methodology.",
                "checklist": [
                    "Income approach (DCF, capitalization of earnings)",
                    "Market approach (comparable companies, transactions)",
                    "Asset approach (NAV, liquidation value)",
                    "Consider using multiple methods for triangulation"
                ],
                "tips": "Use multiple approaches to cross-validate results.",
                "deliverable": "Valuation methodology note"
            },
            {
                "step": 4,
                "title": "Perform Valuation Calculations",
                "description": "Execute chosen valuation methodologies.",
                "checklist": [
                    "Normalize earnings",
                    "Prepare financial projections",
                    "Determine discount rate (WACC)",
                    "Calculate terminal value",
                    "Apply marketability/minority discounts if applicable",
                    "Sensitivity analysis"
                ],
                "tips": "Document all assumptions clearly for transparency.",
                "deliverable": "Valuation model"
            },
            {
                "step": 5,
                "title": "Reconcile & Conclude",
                "description": "Reconcile different approaches and determine final value.",
                "checklist": [
                    "Compare results from different methods",
                    "Weight methodologies based on reliability",
                    "Consider qualitative factors",
                    "Determine value range or point estimate",
                    "Perform sanity checks (EV/EBITDA multiples, etc.)"
                ],
                "tips": "Final value should be supportable and within market norms.",
                "deliverable": "Value conclusion"
            },
            {
                "step": 6,
                "title": "Prepare Valuation Report",
                "description": "Document valuation in formal report.",
                "checklist": [
                    "Executive summary with value conclusion",
                    "Company overview",
                    "Industry and market analysis",
                    "Financial analysis",
                    "Valuation approaches and methods",
                    "Assumptions and limitations",
                    "Conclusion and professional opinion"
                ],
                "tips": "Report must comply with applicable valuation standards.",
                "deliverable": "Valuation report"
            }
        ]
    },
    
    "feasibility_study": {
        "title": "Project Feasibility Study",
        "category": "FEASIBILITY_STUDIES",
        "steps": [
            {
                "step": 1,
                "title": "Project Description & Objectives",
                "description": "Define project scope, objectives, and desired outcomes.",
                "checklist": [
                    "Project background and rationale",
                    "Project scope and boundaries",
                    "Specific objectives and KPIs",
                    "Expected deliverables",
                    "Success criteria"
                ],
                "tips": "Clear objectives guide the entire feasibility analysis.",
                "deliverable": "Project brief"
            },
            {
                "step": 2,
                "title": "Market Analysis",
                "description": "Assess market size, growth, and competitive landscape.",
                "checklist": [
                    "Market size and growth projections",
                    "Target customer segments",
                    "Competitor analysis",
                    "Market trends and drivers",
                    "Regulatory environment",
                    "SWOT analysis"
                ],
                "tips": "Use primary and secondary research for robust analysis.",
                "deliverable": "Market analysis report"
            },
            {
                "step": 3,
                "title": "Technical Feasibility",
                "description": "Evaluate technical requirements and implementation approach.",
                "checklist": [
                    "Technology requirements",
                    "Infrastructure needs",
                    "Technical skills required",
                    "Implementation timeline",
                    "Technology risks",
                    "Alternative technical solutions"
                ],
                "tips": "Engage technical experts for specialized projects.",
                "deliverable": "Technical feasibility report"
            },
            {
                "step": 4,
                "title": "Financial Projections",
                "description": "Prepare detailed financial forecasts and investment analysis.",
                "checklist": [
                    "Capital expenditure (CAPEX) estimates",
                    "Operating expenditure (OPEX) projections",
                    "Revenue forecasts",
                    "Cash flow projections (10 years typical)",
                    "Funding requirements and sources",
                    "Break-even analysis"
                ],
                "tips": "Conservative assumptions reduce risk of over-optimism.",
                "deliverable": "Financial model"
            },
            {
                "step": 5,
                "title": "Investment Appraisal",
                "description": "Calculate investment returns and viability metrics.",
                "checklist": [
                    "NPV (Net Present Value)",
                    "IRR (Internal Rate of Return)",
                    "Payback period",
                    "ROI (Return on Investment)",
                    "Sensitivity analysis",
                    "Scenario analysis (base, optimistic, pessimistic)"
                ],
                "tips": "Test multiple scenarios to understand project risks.",
                "deliverable": "Investment appraisal summary"
            },
            {
                "step": 6,
                "title": "Risk Assessment",
                "description": "Identify and evaluate project risks and mitigation strategies.",
                "checklist": [
                    "Market risks",
                    "Technical risks",
                    "Financial risks",
                    "Regulatory risks",
                    "Environmental and social risks",
                    "Mitigation strategies for each risk"
                ],
                "tips": "Quantify risks where possible to inform decision-making.",
                "deliverable": "Risk register"
            },
            {
                "step": 7,
                "title": "Recommendations & Report",
                "description": "Compile findings and make go/no-go recommendation.",
                "checklist": [
                    "Executive summary",
                    "All analysis sections",
                    "Clear recommendation (proceed/don't proceed/modify)",
                    "Implementation roadmap if feasible",
                    "Critical success factors",
                    "Next steps"
                ],
                "tips": "Recommendation should be evidence-based and actionable.",
                "deliverable": "Feasibility study report"
            }
        ]
    },
    
    "strategic_planning": {
        "title": "Strategic Planning Process",
        "category": "STRATEGY",
        "steps": [
            {
                "step": 1,
                "title": "Situation Analysis",
                "description": "Assess current state of the organization.",
                "checklist": [
                    "Review mission, vision, values",
                    "Analyze financial performance",
                    "Assess operational capabilities",
                    "Review organizational structure",
                    "Evaluate market position",
                    "Stakeholder analysis"
                ],
                "tips": "Involve key stakeholders for comprehensive perspective.",
                "deliverable": "Situation analysis report"
            },
            {
                "step": 2,
                "title": "Environmental Scan",
                "description": "Analyze external environment and internal capabilities.",
                "checklist": [
                    "PESTEL analysis (Political, Economic, Social, Technological, Environmental, Legal)",
                    "Industry analysis (Porter's Five Forces)",
                    "SWOT analysis",
                    "Competitor benchmarking",
                    "Trend analysis"
                ],
                "tips": "Look 3-5 years ahead to anticipate changes.",
                "deliverable": "Environmental scan report"
            },
            {
                "step": 3,
                "title": "Strategic Options Development",
                "description": "Generate and evaluate strategic alternatives.",
                "checklist": [
                    "Brainstorm strategic options",
                    "Growth strategies (market penetration, development, diversification)",
                    "Competitive strategies (cost leadership, differentiation, focus)",
                    "Innovation and transformation options",
                    "Evaluate each option against criteria"
                ],
                "tips": "Consider bold options alongside incremental improvements.",
                "deliverable": "Strategic options paper"
            },
            {
                "step": 4,
                "title": "Strategic Choice",
                "description": "Select and prioritize strategic initiatives.",
                "checklist": [
                    "Evaluate options against strategic criteria",
                    "Assess feasibility and resource requirements",
                    "Consider risk and return",
                    "Select preferred strategy",
                    "Define strategic priorities"
                ],
                "tips": "Ensure chosen strategy aligns with organizational capabilities.",
                "deliverable": "Strategic direction document"
            },
            {
                "step": 5,
                "title": "Implementation Planning",
                "description": "Develop detailed implementation roadmap.",
                "checklist": [
                    "Define strategic objectives and KPIs",
                    "Break down into strategic initiatives/projects",
                    "Assign ownership and accountability",
                    "Resource allocation",
                    "Timeline and milestones",
                    "Budget requirements"
                ],
                "tips": "Clear accountability drives execution success.",
                "deliverable": "Strategic implementation plan"
            },
            {
                "step": 6,
                "title": "Communication & Alignment",
                "description": "Communicate strategy and align organization.",
                "checklist": [
                    "Develop communication plan",
                    "Cascade strategy through organization",
                    "Align individual objectives to strategy",
                    "Engage and motivate stakeholders",
                    "Address concerns and resistance"
                ],
                "tips": "Strategy execution depends on organizational buy-in.",
                "deliverable": "Communication materials and plan"
            },
            {
                "step": 7,
                "title": "Monitoring & Review",
                "description": "Establish performance monitoring and review mechanisms.",
                "checklist": [
                    "Set up balanced scorecard or dashboard",
                    "Define review frequency (quarterly, annually)",
                    "Establish reporting mechanisms",
                    "Create feedback loops",
                    "Plan for strategy refresh cycles"
                ],
                "tips": "Strategy is dynamic; regular review ensures relevance.",
                "deliverable": "Performance monitoring framework"
            }
        ]
    },
    
    "market_entry": {
        "title": "Market Entry Strategy",
        "category": "STRATEGY",
        "steps": [
            {
                "step": 1,
                "title": "Market Selection",
                "description": "Identify and evaluate target markets.",
                "checklist": [
                    "Define selection criteria (size, growth, accessibility)",
                    "Screen potential markets",
                    "Detailed assessment of shortlisted markets",
                    "Select priority market(s)",
                    "Country risk assessment"
                ],
                "tips": "Balance market attractiveness with company fit.",
                "deliverable": "Market selection report"
            },
            {
                "step": 2,
                "title": "Market Research",
                "description": "Conduct in-depth research on target market.",
                "checklist": [
                    "Market size and growth",
                    "Customer needs and preferences",
                    "Distribution channels",
                    "Competitive landscape",
                    "Regulatory requirements",
                    "Cultural considerations"
                ],
                "tips": "On-ground research often reveals insights desk research misses.",
                "deliverable": "Market research report"
            },
            {
                "step": 3,
                "title": "Entry Mode Selection",
                "description": "Choose optimal market entry approach.",
                "checklist": [
                    "Export (direct/indirect)",
                    "Licensing/Franchising",
                    "Joint venture",
                    "Strategic alliance",
                    "Wholly-owned subsidiary (greenfield/acquisition)",
                    "Evaluate each mode against criteria"
                ],
                "tips": "Entry mode affects control, risk, resource commitment, and returns.",
                "deliverable": "Entry mode analysis"
            },
            {
                "step": 4,
                "title": "Go-to-Market Strategy",
                "description": "Define product/service positioning and marketing approach.",
                "checklist": [
                    "Product/service adaptation",
                    "Pricing strategy",
                    "Distribution strategy",
                    "Promotion and branding",
                    "Customer acquisition plan",
                    "Sales strategy"
                ],
                "tips": "Balance standardization with local adaptation.",
                "deliverable": "Go-to-market plan"
            },
            {
                "step": 5,
                "title": "Operations Planning",
                "description": "Plan operational setup and resource requirements.",
                "checklist": [
                    "Legal entity setup",
                    "Location and facilities",
                    "Staffing and organization",
                    "Supply chain and logistics",
                    "Technology and systems",
                    "Compliance and regulatory"
                ],
                "tips": "Early regulatory compliance prevents costly delays.",
                "deliverable": "Operations plan"
            },
            {
                "step": 6,
                "title": "Financial Planning",
                "description": "Prepare financial projections and funding requirements.",
                "checklist": [
                    "Investment requirements",
                    "Revenue projections",
                    "Cost structure",
                    "Cash flow forecast",
                    "Break-even analysis",
                    "ROI projections"
                ],
                "tips": "Include contingency for unforeseen challenges.",
                "deliverable": "Financial plan"
            },
            {
                "step": 7,
                "title": "Implementation Roadmap",
                "description": "Create detailed implementation timeline and milestones.",
                "checklist": [
                    "Phase-wise implementation plan",
                    "Critical milestones",
                    "Resource allocation",
                    "Risk management plan",
                    "Performance metrics",
                    "Review and adjustment mechanisms"
                ],
                "tips": "Phased approach reduces risk and allows for learning.",
                "deliverable": "Market entry implementation plan"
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


class VoiceInput(BaseModel):
    """Voice input data"""
    audio_data: str  # Base64 encoded audio
    language: str = "en-TZ"


# =============================================================================
# CHATBOT LOGIC
# =============================================================================

def process_advisory_query(message: str, context: Optional[str] = None) -> Dict[str, Any]:
    """Process natural language advisory query and return relevant information."""
    
    message_lower = message.lower()
    response = {
        "response": "",
        "suggestions": [],
        "references": [],
        "procedure_steps": None
    }
    
    # Detect intent and topic
    if any(word in message_lower for word in ["due diligence", "dd", "buyer", "acquisition"]):
        response["response"] = """**Financial Due Diligence**

Due diligence is a comprehensive investigation of a target company before acquisition or investment.

**Key Areas:**
- Financial analysis and quality of earnings
- Risk identification
- Legal and compliance review
- Operational assessment
- Management interviews

**Typical Timeline:** 4-8 weeks depending on complexity

**Deliverable:** Due diligence report with findings and recommendations

Would you like me to guide you through the due diligence process step by step?"""
        
        response["suggestions"] = [
            "Show due diligence process steps",
            "What financial ratios should I analyze?",
            "How to identify red flags?",
            "Sample due diligence checklist"
        ]
        response["references"] = [
            {"name": "BDO East Africa Advisory", "url": "https://www.bdo.co.tz"},
            {"name": "KPMG Transaction Services", "url": "https://home.kpmg/tz"}
        ]
        response["procedure_steps"] = ADVISORY_PROCEDURES.get("due_diligence")
    
    elif any(word in message_lower for word in ["valuation", "value", "dcf", "fair value"]):
        response["response"] = """**Business Valuation**

Business valuation determines the economic value of a company or business unit.

**Common Purposes:**
- M&A transactions
- Fundraising and investment
- Tax and regulatory compliance
- Litigation and dispute resolution
- Financial reporting (IFRS 13)

**Valuation Approaches:**
1. **Income Approach** - DCF, capitalization of earnings
2. **Market Approach** - Comparable companies/transactions
3. **Asset Approach** - Net asset value

Would you like the detailed valuation process?"""
        
        response["suggestions"] = [
            "Show valuation process steps",
            "How to calculate WACC?",
            "Market vs income approach?",
            "Valuation adjustments and discounts"
        ]
        response["references"] = [
            {"name": "International Valuation Standards (IVS)", "url": "https://www.ivsc.org"},
            {"name": "PwC Valuations", "url": "https://www.pwc.com/tz"}
        ]
        response["procedure_steps"] = ADVISORY_PROCEDURES.get("business_valuation")
    
    elif any(word in message_lower for word in ["feasibility", "project evaluation", "viability", "bankable"]):
        response["response"] = """**Project Feasibility Study**

A feasibility study evaluates the viability of a proposed project or business venture.

**Key Components:**
- Market analysis
- Technical feasibility
- Financial projections (10-year typical)
- Investment appraisal (NPV, IRR, payback)
- Risk assessment
- Recommendation

**Common Uses:**
- New business ventures
- Infrastructure projects
- Expansion projects
- Fundraising (bankable feasibility studies)

Would you like the complete feasibility study methodology?"""
        
        response["suggestions"] = [
            "Show feasibility study steps",
            "How to calculate NPV and IRR?",
            "Market analysis techniques",
            "Sensitivity and scenario analysis"
        ]
        response["references"] = [
            {"name": "African Development Bank Resources", "url": "https://www.afdb.org/en/knowledge"},
            {"name": "World Bank Project Appraisal", "url": "https://documents.worldbank.org"}
        ]
        response["procedure_steps"] = ADVISORY_PROCEDURES.get("feasibility_study")
    
    elif any(word in message_lower for word in ["strategy", "strategic planning", "swot", "growth strategy"]):
        response["response"] = """**Strategic Planning**

Strategic planning defines an organization's direction and allocates resources to pursue that direction.

**Process:**
1. Situation analysis
2. Environmental scan (PESTEL, SWOT, Porter's Five Forces)
3. Strategic options development
4. Strategic choice and prioritization
5. Implementation planning
6. Communication and alignment
7. Monitoring and review

**Typical Horizon:** 3-5 years

**Output:** Strategic plan with objectives, initiatives, KPIs, and implementation roadmap

Need help with strategic planning?"""
        
        response["suggestions"] = [
            "Show strategic planning process",
            "How to conduct SWOT analysis?",
            "Porter's Five Forces framework",
            "Strategic implementation best practices"
        ]
        response["references"] = [
            {"name": "McKinsey Strategy Insights", "url": "https://www.mckinsey.com/featured-insights"},
            {"name": "BCG Strategy", "url": "https://www.bcg.com/publications"},
            {"name": "Harvard Business Review", "url": "https://hbr.org"}
        ]
        response["procedure_steps"] = ADVISORY_PROCEDURES.get("strategic_planning")
    
    elif any(word in message_lower for word in ["market entry", "expansion", "new market", "internationalization"]):
        response["response"] = """**Market Entry Strategy**

Market entry strategy defines how a company will enter and compete in a new geographic or product market.

**Entry Modes:**
- Export (direct/indirect)
- Licensing/Franchising
- Joint venture
- Strategic alliance
- Wholly-owned subsidiary (greenfield/acquisition)

**Key Considerations:**
- Market attractiveness
- Competitive landscape
- Entry barriers
- Resource requirements
- Risk and return

Would you like the complete market entry process?"""
        
        response["suggestions"] = [
            "Show market entry process",
            "How to select target markets?",
            "Entry mode comparison",
            "East Africa market entry considerations"
        ]
        response["references"] = [
            {"name": "Africa Insight Advisors", "url": "https://www.africainsightadvisors.com"},
            {"name": "In On Africa Research", "url": "https://www.inonafrica.com"}
        ]
        response["procedure_steps"] = ADVISORY_PROCEDURES.get("market_entry")
    
    elif any(word in message_lower for word in ["m&a", "merger", "acquisition", "transaction"]):
        response["response"] = """**M&A Advisory**

Mergers and acquisitions advisory supports companies through the transaction lifecycle.

**M&A Process:**
1. Strategy development
2. Target identification and screening
3. Preliminary valuation
4. Approach and negotiation
5. Due diligence
6. Valuation and deal structuring
7. Transaction closing
8. Post-merger integration

**Advisory Services:**
- Buy-side advisory
- Sell-side advisory
- Merger support
- Fairness opinions

**East Africa M&A Specialists:**
- Africa Insight Advisors
- BDO East Africa
- KPMG Deal Advisory

What aspect of M&A interests you?"""
        
        response["suggestions"] = [
            "M&A process overview",
            "Buy-side vs sell-side advisory",
            "Deal structuring considerations",
            "Post-merger integration"
        ]
        response["references"] = [
            {"name": "Africa Insight Advisors", "url": "https://www.africainsightadvisors.com"},
            {"name": "KPMG Deal Advisory", "url": "https://home.kpmg/tz"}
        ]
    
    elif any(word in message_lower for word in ["market research", "customer", "competitor", "industry analysis"]):
        response["response"] = """**Market Research**

Market research gathers and analyzes information about markets, customers, and competitors.

**Research Types:**
- **Primary Research:** Surveys, interviews, focus groups
- **Secondary Research:** Industry reports, databases, publications

**Key Areas:**
- Market size and growth
- Customer segmentation and needs
- Competitive landscape
- Distribution channels
- Pricing analysis
- Market trends

**East Africa Research Firms:**
- In On Africa (IOA) - 54 African countries coverage
- Agile Africa - Multidisciplinary consulting

Need help designing market research?"""
        
        response["suggestions"] = [
            "Market research methodologies",
            "How to size a market?",
            "Competitive analysis frameworks",
            "Customer segmentation approaches"
        ]
        response["references"] = [
            {"name": "In On Africa", "url": "https://www.inonafrica.com"},
            {"name": "Agile Africa", "url": "https://www.agileafrica.co"}
        ]
    
    elif any(word in message_lower for word in ["learn", "training", "certification", "course", "skill"]):
        response["response"] = """**Advisory Professional Development**

**Business & Strategy:**
- Harvard Business Review (https://hbr.org)
- MIT Sloan Management Review
- McKinsey, BCG, Bain Insights

**Online Learning:**
- **LinkedIn Learning** - 16,000+ professional courses
- **Coursera** - Strategy, finance, consulting courses
- **edX** - Harvard & MIT business programs
- **Udemy** - Business analysis and consulting

**Professional Bodies:**
- CIMA (Management Accounting)
- IFAC (Accounting Federation)
- IMC (Management Consultants)

**Data & Research:**
- World Bank Open Data
- IMF Publications
- Bloomberg/Reuters

Which area interests you most?"""
        
        response["suggestions"] = [
            "Strategy consulting courses",
            "Financial modeling training",
            "Business analysis certifications",
            "Free learning resources"
        ]
        response["references"] = [
            {"name": "LinkedIn Learning", "url": "https://www.linkedin.com/learning"},
            {"name": "Coursera Business", "url": "https://www.coursera.org"},
            {"name": "Harvard Business Review", "url": "https://hbr.org"}
        ]
    
    elif any(word in message_lower for word in ["tanzania", "east africa", "kenya", "uganda", "rwanda"]):
        response["response"] = """**Tanzania & East Africa Advisory Resources**

**Professional Firms (Tanzania):**
- **BDO East Africa** - 400+ staff across 7 countries
- **KPMG Tanzania** - 175+ staff, established 1996
- **PwC Tanzania** - Comprehensive advisory
- **Deloitte Tanzania** - Full service
- **EY Tanzania** - Assurance to transactions

**Regional Research:**
- **Africa Insight Advisors** - M&A specialists (Dar/Nairobi)
- **In On Africa** - Research across 54 African countries
- **Agile Africa** - Pan-African consultants

**Development Finance:**
- African Development Bank

What specific advisory service do you need?"""
        
        response["suggestions"] = [
            "M&A advisory in East Africa",
            "Market research resources",
            "Feasibility studies",
            "Strategic consulting firms"
        ]
        response["references"] = [
            {"name": "BDO East Africa", "url": "https://www.bdo.co.tz"},
            {"name": "Africa Insight Advisors", "url": "https://www.africainsightadvisors.com"},
            {"name": "In On Africa", "url": "https://www.inonafrica.com"}
        ]
    
    elif any(word in message_lower for word in ["resource", "reference", "database", "research", "data"]):
        response["response"] = """**Advisory Reference Resources**

**Financial Data:**
- World Bank Open Data & DataBank
- IMF Data and Publications
- Bloomberg, Reuters
- Factiva (33,000+ sources)

**Research:**
- Google Scholar
- JSTOR
- SSRN
- ResearchGate

**Consulting Insights:**
- McKinsey Insights
- BCG Publications
- Bain Insights

**Free Resources:**
- MIT Sloan Management Review
- Khan Academy
- MIT OpenCourseWare
- Stanford Online

Which resource type interests you?"""
        
        response["suggestions"] = [
            "How to access World Bank data?",
            "Free business research sources",
            "Industry analysis databases",
            "Academic research platforms"
        ]
        response["references"] = [
            {"name": "World Bank Open Data", "url": "https://data.worldbank.org"},
            {"name": "Google Scholar", "url": "https://scholar.google.com"},
            {"name": "McKinsey Insights", "url": "https://www.mckinsey.com/featured-insights"}
        ]
    
    else:
        # Default response
        response["response"] = """**IFS Celeritas Advisory Knowledge Assistant**

I can help you with:

**Transaction Advisory:**
- Due Diligence
- Business Valuation
- M&A Advisory

**Strategic Advisory:**
- Strategic Planning
- Market Entry Strategy
- Feasibility Studies

**Research & Analysis:**
- Market Research
- Industry Analysis
- Competitive Intelligence

**East Africa Focus:**
- Tanzania advisory firms
- Regional market insights
- Development finance resources

**What would you like to know about?**"""
        
        response["suggestions"] = [
            "Due diligence process",
            "Business valuation methods",
            "Strategic planning framework",
            "Market entry strategies",
            "Feasibility study approach",
            "East Africa advisory resources"
        ]
        response["references"] = [
            {"name": "BDO East Africa", "url": "https://www.bdo.co.tz"},
            {"name": "Africa Insight Advisors", "url": "https://www.africainsightadvisors.com"}
        ]
    
    return response


# =============================================================================
# API ENDPOINTS
# =============================================================================

@router.post("/chat")
def advisory_chatbot(
    chat: ChatMessage,
    db: Session = Depends(get_db),
    current_user: CurrentUser = Depends(has_role(settings.ROLES))
):
    """
    POST /api/v1/advisory-knowledge/chat
    Interactive chatbot for advisory knowledge and guidance.
    Supports text and voice input.
    """
    response = process_advisory_query(chat.message, chat.context)
    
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
def list_advisory_procedures(
    category: Optional[AdvisoryCategory] = None,
    db: Session = Depends(get_db),
    current_user: CurrentUser = Depends(has_role(settings.ROLES))
):
    """
    GET /api/v1/advisory-knowledge/procedures
    List all available advisory procedures with step-by-step guides.
    """
    procedures = []
    for key, proc in ADVISORY_PROCEDURES.items():
        if category is None or proc.get("category") == category.value:
            procedures.append({
                "id": key,
                "title": proc["title"],
                "category": proc["category"],
                "steps_count": len(proc["steps"])
            })
    
    return {
        "category": category.value if category else "ALL",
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
    GET /api/v1/advisory-knowledge/procedures/{procedure_id}
    Get detailed step-by-step guide for a specific advisory procedure.
    """
    procedure = ADVISORY_PROCEDURES.get(procedure_id)
    
    if not procedure:
        raise HTTPException(status_code=404, detail="Procedure not found")
    
    return procedure


@router.get("/resources")
def get_advisory_resources(
    region: Optional[str] = "ALL",
    resource_type: Optional[str] = None,
    db: Session = Depends(get_db),
    current_user: CurrentUser = Depends(has_role(settings.ROLES))
):
    """
    GET /api/v1/advisory-knowledge/resources
    Get advisory reference resources by region and type.
    """
    resources = {}
    
    if region.upper() in ["TANZANIA", "EAST_AFRICA", "ALL"]:
        resources["tanzania_east_africa"] = ADVISORY_KNOWLEDGE_BASE.get("TANZANIA_EAST_AFRICA", {})
    
    if region.upper() in ["AFRICA", "ALL"]:
        resources["africa"] = ADVISORY_KNOWLEDGE_BASE.get("AFRICA", {})
    
    if region.upper() in ["GLOBAL", "ALL"]:
        resources["global"] = ADVISORY_KNOWLEDGE_BASE.get("GLOBAL", {})
    
    return {
        "region": region,
        "resources": resources
    }


@router.get("/firms")
def get_advisory_firms(
    region: str = "TANZANIA",
    db: Session = Depends(get_db),
    current_user: CurrentUser = Depends(has_role(settings.ROLES))
):
    """
    GET /api/v1/advisory-knowledge/firms
    Get list of advisory firms by region.
    """
    if region.upper() in ["TANZANIA", "EAST_AFRICA"]:
        return {
            "region": region,
            "firms": ADVISORY_KNOWLEDGE_BASE["TANZANIA_EAST_AFRICA"]["professional_firms"]
        }
    else:
        return {"message": "Use TANZANIA or EAST_AFRICA for regional firms"}


@router.get("/learning-resources")
def get_learning_resources(
    db: Session = Depends(get_db),
    current_user: CurrentUser = Depends(has_role(settings.ROLES))
):
    """
    GET /api/v1/advisory-knowledge/learning-resources
    Get advisory learning platforms and courses.
    """
    return ADVISORY_KNOWLEDGE_BASE["GLOBAL"]["learning_platforms"]


@router.get("/search")
def search_knowledge_base(
    query: str = Query(..., min_length=2),
    db: Session = Depends(get_db),
    current_user: CurrentUser = Depends(has_role(settings.ROLES))
):
    """
    GET /api/v1/advisory-knowledge/search
    Search the advisory knowledge base.
    """
    query_lower = query.lower()
    results = []
    
    # Search through procedures
    for key, proc in ADVISORY_PROCEDURES.items():
        if query_lower in proc["title"].lower() or query_lower in key.lower():
            results.append({
                "type": "PROCEDURE",
                "id": key,
                "title": proc["title"],
                "category": proc["category"],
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
            elif isinstance(v, list):
                for item in v:
                    if isinstance(item, dict):
                        for ik, iv in item.items():
                            if isinstance(iv, str) and query_lower in iv.lower():
                                results.append({
                                    "type": "RESOURCE",
                                    "path": f"{current_path}.{ik}",
                                    "content": iv[:200] + "..." if len(iv) > 200 else iv
                                })
    
    search_dict(ADVISORY_KNOWLEDGE_BASE)
    
    return {
        "query": query,
        "results": results[:20],  # Limit results
        "total_found": len(results)
    }


@router.post("/voice-query")
def process_voice_query(
    voice_input: VoiceInput,
    db: Session = Depends(get_db),
    current_user: CurrentUser = Depends(has_role(settings.ROLES))
):
    """
    POST /api/v1/advisory-knowledge/voice-query
    Process voice input for advisory queries.
    Note: Requires integration with speech-to-text service.
    """
    return {
        "message": "Voice processing ready",
        "supported_languages": ["en-TZ", "sw-TZ", "en-KE", "en-UG"],
        "instructions": "Submit base64 encoded audio in audio_data field",
        "note": "Integration with speech-to-text service required for production"
    }


@router.get("/quick-reference")
def get_quick_reference(
    db: Session = Depends(get_db),
    current_user: CurrentUser = Depends(has_role(settings.ROLES))
):
    """
    GET /api/v1/advisory-knowledge/quick-reference
    Get quick reference card for common advisory topics.
    """
    return {
        "service_types": {
            "transaction_advisory": ["Due Diligence", "Valuation", "M&A"],
            "strategic_advisory": ["Strategy", "Market Entry", "Feasibility"],
            "operational_advisory": ["Process Improvement", "Restructuring"],
            "financial_advisory": ["Financial Modeling", "Capital Raising"]
        },
        "typical_timelines": {
            "due_diligence": "4-8 weeks",
            "business_valuation": "2-4 weeks",
            "feasibility_study": "6-12 weeks",
            "strategic_planning": "8-16 weeks",
            "market_entry_strategy": "8-12 weeks"
        },
        "key_frameworks": {
            "strategy": ["SWOT", "PESTEL", "Porter's Five Forces", "BCG Matrix"],
            "valuation": ["DCF", "Comparable Companies", "Precedent Transactions", "NAV"],
            "market_research": ["TAM-SAM-SOM", "5Cs Analysis", "Customer Segmentation"]
        },
        "east_africa_firms": [
            "BDO East Africa (https://www.bdo.co.tz)",
            "KPMG Tanzania (https://home.kpmg/tz)",
            "Africa Insight Advisors (https://www.africainsightadvisors.com)"
        ]
    }
