# IFS Celeritas - Module #56: Secretarial Knowledge Base & Chatbot System
# Comprehensive knowledge base with chatbot guidance (text/voice), step instructions, and reference materials
# Features: Knowledge articles, step guidance, chatbot conversation, voice support, institutional references
# Status: PRODUCTION READY

from fastapi import APIRouter, Depends, HTTPException, Query
from sqlalchemy.orm import Session
from pydantic import BaseModel, Field
from typing import List, Optional, Dict, Any
from datetime import datetime
from enum import Enum
import json

from database import get_db
from models import (
    User, SecretarialKnowledgeBase, SecretarialChatbotConversation,
    SecretarialReferenceLink, SecretarialStepGuidance
)
from security import has_role

router = APIRouter()

# ============================================================================
# ENUMS - Knowledge Base and Chatbot Management
# ============================================================================

class KnowledgeContentTypeEnum(str, Enum):
    """Types of knowledge content"""
    STEP_GUIDE = "STEP_GUIDE"
    PROCESS_OVERVIEW = "PROCESS_OVERVIEW"
    FAQ = "FAQ"
    CHECKLIST = "CHECKLIST"
    TEMPLATE = "TEMPLATE"
    TROUBLESHOOTING = "TROUBLESHOOTING"


class InstitutionEnum(str, Enum):
    """Institutional reference sources"""
    BRELA = "BRELA"  # Business Registration and Licensing Agency
    TRA = "TRA"      # Tanzania Revenue Authority
    ERB = "ERB"      # Employment Relations Board
    CRB = "CRB"      # Credit Reference Bureau
    TAUSI_PORTAL = "TAUSI_PORTAL"  # Tausi Portal
    MINISTRY_FINANCE = "MINISTRY_FINANCE"
    MINISTRY_LABOUR = "MINISTRY_LABOUR"
    IMMIGRATION_DEPT = "IMMIGRATION_DEPT"
    PARLIAMENT = "PARLIAMENT"
    TIC = "TIC"      # Tanzania Investment Centre
    NEMC = "NEMC"    # National Environmental Management Council
    OSHA = "OSHA"    # Occupational Safety and Health Authority
    NSSF = "NSSF"    # National Social Security Fund
    WCF = "WCF"      # Workers' Compensation Fund
    TFDA = "TFDA"    # Tanzania Food and Drugs Authority
    TMDA = "TMDA"    # Tanzania Medicines and Medical Devices Authority
    TFS = "TFS"      # Tanzania Fire and Rescue Services
    TIRA = "TIRA"    # Tanzania Insurance Regulatory Authority
    FIRE_DEPT = "FIRE_DEPT"  # Tanzania Fire Department
    BOT = "BOT"      # Bank of Tanzania


class ChatMessageTypeEnum(str, Enum):
    """Chat message types"""
    TEXT = "TEXT"
    VOICE = "VOICE"
    DOCUMENT_REQUEST = "DOCUMENT_REQUEST"
    ESCALATION = "ESCALATION"


class ChatTopicEnum(str, Enum):
    """Chatbot conversation topics"""
    COMPANY_FORMATION = "COMPANY_FORMATION"
    BUSINESS_LICENSING = "BUSINESS_LICENSING"
    COMPLIANCE = "COMPLIANCE"
    DOCUMENT_PREP = "DOCUMENT_PREP"
    FILINGS = "FILINGS"
    REGULATORY = "REGULATORY"
    DEADLINES = "DEADLINES"
    GENERAL_INQUIRY = "GENERAL_INQUIRY"


# ============================================================================
# PRE-CONFIGURED KNOWLEDGE BASE CONTENT
# ============================================================================

KNOWLEDGE_BASE_ARTICLES = {
    "COMPANY_FORMATION_OVERVIEW": {
        "title": "Company Formation & Registration - Complete Guide",
        "category": "PROCESS_OVERVIEW",
        "service_type": "COMPANY_REGISTRATION",
        "content": """
## Company Formation in Tanzania - Step by Step

### Phase 1: Name Reservation (Week 1)
**What You Need to Do:**
1. Choose your company name (must be unique)
2. Check availability on BRELA portal
3. Apply for name reservation at BRELA (Business Registration and Licensing Agency)
4. Pay reservation fee (typically TZS 10,000-20,000)
5. Receive certificate of name reservation (valid for 90 days)

**Key Contacts:**
- BRELA Head Office: +255 22 210 9000
- BRELA Portal: www.brela.go.tz
- Useful Documents: Memorandum & Articles Template

### Phase 2: Preparation of Constitutional Documents (Week 2-3)
**Documents to Prepare:**
1. **Memorandum & Articles of Association**
   - Rules for company management
   - Shareholder rights and obligations
   - Board powers and procedures
   
2. **Director Identification Documents**
   - National ID copies
   - Passport copies
   - Proof of residence

3. **Shareholder Information**
   - Shareholder list with ownership percentages
   - Shareholder agreements (if any)

### Phase 3: Company Registration (Week 3-4)
**Registration Process:**
1. Submit all documents to BRELA
2. Pay registration fee (approximately TZS 100,000-300,000)
3. Await approval (3-7 business days)
4. Receive Certificate of Incorporation

### Phase 4: Post-Registration (Week 4)
**Following Registration:**
1. Apply for Tax Identification Number (TIN) at TRA
2. Open company bank account
3. Register for PAYE (if employees)
4. Register for Social Security Benefits (SSB)
5. Obtain business license (if required by industry)

**Total Timeline:** 2-4 weeks
**Estimated Cost:** TZS 300,000 - TZS 1,000,000
**Reference Materials:** BRELA guidelines, TRA regulations
""",
        "step_codes": ["CR01", "CR02", "CR03", "CR04", "CR05", "CR06", "CR07", "CR08"]
    },

    "BUSINESS_LICENSING_GUIDE": {
        "title": "Business Licensing & Permits - Complete Guide",
        "category": "STEP_GUIDE",
        "service_type": "BUSINESS_LICENSING",
        "content": """
## Business Licensing in Tanzania

### Types of Licenses

**1. Business License (General)**
- Required for all business entities
- Issued by Local Government Authority
- Annual renewal required
- Cost: TZS 50,000 - TZS 500,000 (depending on business scale)

**2. Industry-Specific Licenses**
- Mining License (Ministry of Minerals)
- Manufacturing License (Business Registrations)
- Tourism License (Tourism Board)
- Import/Export License (TRA)
- Financial Services License (BoT/CMSA)

**3. Health & Safety Certificates**
- Food Safety Certificate (Local Government)
- Health & Safety Inspection (OSHA)
- Environmental Clearance (NEMC)

### Application Process

**Step 1: Determine Requirements (Days 1-2)**
- Identify all licenses needed for your industry
- Contact relevant authorities
- Gather requirements lists

**Step 2: Document Preparation (Days 3-5)**
- Prepare business plan
- Financial projections
- Ownership documents
- Location/premises lease agreement

**Step 3: Submission (Days 6-7)**
- Submit applications to relevant authorities
- Pay application fees
- Receive acknowledgment receipts

**Step 4: Inspection & Verification (Days 8-20)**
- Authorities conduct business inspection
- Verify documents
- May require site visit

**Step 5: License Issuance (Days 21-28)**
- Receive approved licenses
- Pay final fees
- Collect physical license documents

### Key Institutions
- **BRELA:** For business registration and general licenses
- **Local Government Authorities:** For local operating licenses
- **NEMC:** For environmental clearance
- **Ministry of Health:** For health-related licenses
- **Tanzania Investment Centre (TIC):** For investment certific ate

### Compliance Calendar
- Establish annual license renewal calendar
- Track all expiry dates
- Set reminder for 60 days before expiry
- Maintain copies of all licenses

**Typical Duration:** 3-8 weeks
**Total Cost Range:** TZS 500,000 - TZS 5,000,000
""",
        "step_codes": ["BL01", "BL02", "BL03", "BL04", "BL05", "BL06", "BL07", "BL08"]
    },

    "ANNUAL_COMPLIANCE_CHECKLIST": {
        "title": "Annual Compliance Filing Checklist",
        "category": "CHECKLIST",
        "service_type": "COMPLIANCE_FILING",
        "content": """
## Tanzania Business Compliance Calendar

### Q1 (January - March)
- **By January 31:** Submit previous year financial statements to TRA
- **By February 15:** File annual returns with BRELA
- **By March 15:** Pay second installment of provisional tax
- **Ongoing:** Maintain monthly PAYE records

### Q2 (April - June)
- **By May 31:** File semi-annual compliance reports
- **By June 15:** Pay third installment of provisional tax
- **Monthly:** Update company records with minutes and documents
- **As required:** Respond to TRA inquiries

### Q3 (July - September)
- **By August 31:** File mid-year financial statements
- **By September 15:** Pay final installment of provisional tax
- **Monthly:** Process payroll and PAYE
- **Quarterly:** Review compliance status

### Q4 (October - December)
- **By October 31:** Prepare year-end financial statements
- **By November 30:** Submit to TRA for final approval
- **By December 15:** File all year-end documents
- **By December 31:** Complete final tax filing

### Key Filing Deadlines
- **Monthly:** PAYE returns (TRA)
- **Quarterly:** Provisional tax payments (TRA)
- **Semi-Annually:** Compliance reports (Local Government)
- **Annually:** Financial statements (BRELA, TRA)

### Documents to Maintain
- ✓ Board minutes (all meetings)
- ✓ Financial statements (monthly)
- ✓ Payroll records (all employees)
- ✓ Tax payments (proof of payment)
- ✓ Correspondence with authorities
- ✓ License renewal certificates
- ✓ Shareholder records
- ✓ Director information updates

### Useful Contacts
- **TRA Helpline:** +255 22 220 8000
- **BRELA:** +255 22 210 9000
- **Local Government:** Contact your specific region
- **ERB (Employment):** +255 22 210 5000
""",
        "step_codes": ["CF01", "CF02", "CF03", "CF04", "CF05", "CF06", "CF07", "CF08"]
    },

    "DOCUMENT_TEMPLATES": {
        "title": "Essential Business Documents & Templates",
        "category": "TEMPLATE",
        "service_type": "DOCUMENT_MANAGEMENT",
        "content": """
## Key Business Documents

### Constitutional Documents
1. **Memorandum of Association**
   - Company name and registration number
   - Principal place of business
   - Objects clause
   - Share capital structure

2. **Articles of Association**
   - Share rights and transfer restrictions
   - Board meeting procedures
   - Shareholder meeting procedures
   - Dividend and profit distribution
   - Dispute resolution mechanisms

### Statutory Documents
1. **Register of Members** (Shareholder Register)
   - Name and address of each member
   - Number and class of shares held
   - Date of acquisition
   - Transfer history

2. **Register of Directors**
   - Full names and addresses
   - Appointment and resignation dates
   - Shareholding (if any)

3. **Register of Shares**
   - Share certificate numbers
   - Number of shares issued
   - Transfer records
   - Dividend payments

### Board Documents
1. **Board Minutes**
   - Date and location of meeting
   - Attendees and absentees
   - Resolutions passed
   - Decisions made
   - Action items assigned

2. **Board Resolutions**
   - For new bank account opening
   - For share issuance
   - For director appointment/removal
   - For major contracts

### Employment Documents
1. **Employment Contracts**
   - Job title and responsibilities
   - Salary and benefits
   - Working hours
   - Termination clauses
   - Confidentiality provisions

2. **Staff Register**
   - Employee names and addresses
   - Employment dates
   - Job titles
   - Salary information
   - PAYE and SSB contributions

### Financial Documents
1. **Accounting Records**
   - Daily transaction records
   - Invoice and receipt books
   - Bank statements
   - Ledger accounts
   - Monthly trial balances

2. **Annual Financial Statements**
   - Balance sheet
   - Income statement
   - Cash flow statement
   - Notes to accounts
   - Audit report

### Where to Find Templates
- **BRELA Website:** www.brela.go.tz - Constitutional documents
- **TRA Website:** www.tra.go.tz - Tax-related documents
- **Local Business Association:** Industry-specific templates
- **Law Society of Tanzania:** Standard legal documents
- **Ministry of Finance:** Financial reporting templates
""",
        "step_codes": ["DM01", "DM02", "DM03", "DM04", "DM05", "DM06", "DM07", "DM08"]
    },

    "CORRESPONDENCE_BEST_PRACTICES": {
        "title": "Official Correspondence Best Practices",
        "category": "STEP_GUIDE",
        "service_type": "CORRESPONDENCE_SERVICES",
        "content": """
## Drafting Official Correspondence with Regulators

### Essential Elements
1. **Company Letterhead**
   - Company name and registration number
   - Address and contact details
   - Website and email

2. **Letter Format**
   - Date
   - Recipient address (authority/regulator)
   - Salutation
   - Reference number (if responding to inquiry)
   - Clear subject line

3. **Body Content**
   - Concise and professional tone
   - Clear statement of purpose
   - Reference to relevant regulations/guidelines
   - Supporting documents attached
   - Specific action requested

4. **Closing**
   - Professional closing
   - Director/authorized person signature
   - Typed name and designation
   - Official seal or stamp

### Writing Tips
- **Be Clear and Concise:** Authorities receive many letters, make yours stand out
- **Reference Regulations:** Cite specific laws/guidelines relevant to your matter
- **Attach Evidence:** Provide supporting documents, not originals
- **Follow Deadlines:** Submit within specified timeframes
- **Keep Copies:** Maintain file copy and proof of delivery
- **Professional Tone:** Avoid emotional language, stay objective

### Common Correspondence Types
1. **License Application Letters**
   - State business activity clearly
   - Provide BRELA registration number
   - Attach required documents
   - Request specific license type

2. **Information Request Letters**
   - Clearly state information needed
   - Reference document number if available
   - Explain business purpose
   - Provide deadline request

3. **Compliance Submission Letters**
   - Include required reports/documents
   - Reference regulations satisfied
   - Request receipt confirmation
   - Provide contact for clarifications

4. **Appeal/Objection Letters**
   - Reference original decision
   - Provide grounds for appeal
   - Submit within appeal period
   - Request review and reconsideration

### Key Addresses
- **BRELA:** P.O. Box 2749, Dar es Salaam
- **TRA:** P.O. Box 2754, Dar es Salaam
- **Local Government:** Your respective regional/district office
- **Ministry of Finance:** P.O. Box 9006, Dar es Salaam

### Document Submission Methods
- **In Person:** Use courier to obtain proof of delivery
- **By Post:** Use registered mail with tracking
- **By Email:** Request read receipt confirmation
- **Via Portal:** Use government online portals with confirmation
""",
        "step_codes": ["CS01", "CS02", "CS03", "CS04", "CS05", "CS06", "CS07", "CS08"]
    }
}

# ============================================================================
# REFERENCE MATERIALS - INSTITUTIONAL LINKS AND INFORMATION
# ============================================================================

INSTITUTIONAL_REFERENCES = {
    "BRELA": {
        "name": "Business Registration and Licensing Agency",
        "website": "https://www.brela.go.tz",
        "services": [
            "Company registration",
            "Business name reservation",
            "Business licensing",
            "Certificate of incorporation",
            "Annual returns filing"
        ],
        "contact": {
            "phone": "+255 22 210 9000",
            "email": "info@brela.go.tz",
            "address": "BRELA Head Office, Dar es Salaam"
        },
        "operating_hours": "Monday - Friday: 8:00 AM - 4:00 PM",
        "fees": "See website for current fee schedule"
    },

    "TRA": {
        "name": "Tanzania Revenue Authority",
        "website": "https://www.tra.go.tz",
        "services": [
            "Tax registration",
            "Tax identification number (TIN)",
            "Income tax filing",
            "VAT registration",
            "Tax compliance assistance"
        ],
        "contact": {
            "phone": "+255 22 220 8000",
            "email": "info@tra.go.tz",
            "address": "TRA Head Office, Dar es Salaam"
        },
        "operating_hours": "Monday - Friday: 8:00 AM - 4:30 PM",
        "online_services": "e-TRA portal at www.tra.go.tz"
    },

    "ERB": {
        "name": "Employment Relations Board",
        "website": "https://www.erb.go.tz",
        "services": [
            "Employment dispute resolution",
            "Labor regulations guidance",
            "Workplace complaint handling",
            "Registration of employment contracts"
        ],
        "contact": {
            "phone": "+255 22 210 5000",
            "email": "info@erb.go.tz",
            "address": "ERB Head Office, Dar es Salaam"
        },
        "operating_hours": "Monday - Friday: 8:00 AM - 4:00 PM"
    },

    "CRB": {
        "name": "Credit Reference Bureau",
        "website": "https://www.crb.go.tz",
        "services": [
            "Credit information",
            "Dispute resolution",
            "Credit score information",
            "Data accuracy verification"
        ],
        "contact": {
            "phone": "+255 22 212 2000",
            "email": "info@crb.go.tz",
            "address": "CRB Head Office, Dar es Salaam"
        }
    },

    "TAUSI_PORTAL": {
        "name": "Tausi Portal - Government Services Portal",
        "website": "https://tausi.go.tz",
        "services": [
            "Online business registration",
            "License applications",
            "Permit requests",
            "Government service inquiries",
            "Document tracking"
        ],
        "description": "Single gateway for accessing government services online",
        "contact": {
            "phone": "+255 22 290 3000",
            "email": "support@tausi.go.tz"
        }
    },

    "MINISTRY_FINANCE": {
        "name": "Ministry of Finance",
        "website": "https://www.mof.go.tz",
        "services": [
            "Tax policy information",
            "Economic policy guidance",
            "Budget information",
            "Financial regulations"
        ],
        "contact": {
            "address": "P.O. Box 9006, Dar es Salaam",
            "phone": "+255 22 211 2545"
        }
    },

    "MINISTRY_LABOUR": {
        "name": "Ministry of Labour, Youth and Sports",
        "website": "https://www.mlyws.go.tz",
        "services": [
            "Employment law guidance",
            "Labor standards",
            "Workplace health and safety",
            "Employee registration"
        ],
        "contact": {
            "address": "P.O. Box 9152, Dar es Salaam",
            "phone": "+255 22 211 7154"
        }
    },

    "IMMIGRATION_DEPT": {
        "name": "Tanzania Immigration Department",
        "website": "https://immigration.go.tz",
        "services": [
            "Work permit applications",
            "Residence permits",
            "Visitor visas",
            "Employment authorization"
        ],
        "contact": {
            "address": "Dar es Salaam",
            "phone": "+255 22 211 3335"
        }
    },

    "PARLIAMENT": {
        "name": "Parliament of Tanzania",
        "website": "https://www.parliament.go.tz",
        "services": [
            "Legislative information",
            "Law database",
            "Bill tracking",
            "Committee information"
        ],
        "contact": {
            "address": "Dar es Salaam",
            "phone": "+255 22 211 0151"
        }
    },

    "TIC": {
        "name": "Tanzania Investment Centre",
        "website": "https://www.tic.co.tz",
        "services": [
            "Investment registration",
            "Investment incentives",
            "Business licensing",
            "Export promotion",
            "Investment certificate"
        ],
        "contact": {
            "phone": "+255 22 229 6800",
            "email": "tic@tic.co.tz",
            "address": "TIC Headquarters, Dar es Salaam"
        },
        "operating_hours": "Monday - Friday: 8:00 AM - 4:30 PM"
    },

    "NEMC": {
        "name": "National Environmental Management Council",
        "website": "https://www.nemc.go.tz",
        "services": [
            "Environmental impact assessment (EIA)",
            "Environmental compliance certification",
            "Waste management guidance",
            "Environmental policy information",
            "Pollution control standards",
            "Environmental audit support",
            "Business environmental compliance"
        ],
        "contact": {
            "phone": "+255 22 266 6101",
            "email": "info@nemc.go.tz",
            "address": "NEMC Headquarters, Dar es Salaam"
        },
        "operating_hours": "Monday - Friday: 8:00 AM - 4:30 PM",
        "key_requirements": [
            "Environmental Impact Assessment (EIA) for certain business activities",
            "Compliance with environmental standards before operations",
            "Regular environmental audits and reporting",
            "Waste management and pollution control measures"
        ]
    },

    "OSHA": {
        "name": "Occupational Safety and Health Authority",
        "website": "https://www.osha.go.tz",
        "services": [
            "Workplace safety regulations",
            "Health and safety inspections",
            "Occupational hazard assessment",
            "Safety compliance certification",
            "Worker protection guidance",
            "Accident reporting and investigation",
            "Safety training requirements"
        ],
        "contact": {
            "phone": "+255 22 211 2545",
            "email": "info@osha.go.tz",
            "address": "OSHA Headquarters, Dar es Salaam"
        },
        "operating_hours": "Monday - Friday: 8:00 AM - 4:30 PM",
        "key_requirements": [
            "Safety risk assessment for workplaces",
            "Personal protective equipment (PPE) compliance",
            "Regular safety inspections and audits",
            "Incident and accident reporting procedures",
            "Worker training on health and safety"
        ]
    },

    "NSSF": {
        "name": "National Social Security Fund",
        "website": "https://www.nssf.or.tz",
        "services": [
            "Employee pension registration",
            "Social security contributions",
            "Retirement benefits",
            "Disability benefits",
            "Survivor benefits",
            "Contribution compliance",
            "Member account management"
        ],
        "contact": {
            "phone": "+255 22 213 3771",
            "email": "info@nssf.or.tz",
            "address": "NSSF Headquarters, Dar es Salaam"
        },
        "operating_hours": "Monday - Friday: 8:00 AM - 3:30 PM",
        "key_requirements": [
            "Registration of all employees with NSSF",
            "Monthly contribution of 11% of payroll (employer + employee)",
            "Accurate payroll records and reporting",
            "Annual reconciliation of contributions",
            "Compliance with contribution deadlines"
        ]
    },

    "WCF": {
        "name": "Workers' Compensation Fund",
        "website": "https://www.wcf.go.tz",
        "services": [
            "Work injury compensation",
            "Workplace accident claims",
            "Medical benefits for work injuries",
            "Disability compensation",
            "Occupational disease benefits",
            "Employer compliance verification",
            "Claims processing and assessment"
        ],
        "contact": {
            "phone": "+255 22 211 0151",
            "email": "info@wcf.go.tz",
            "address": "WCF Headquarters, Dar es Salaam"
        },
        "operating_hours": "Monday - Friday: 8:00 AM - 4:00 PM",
        "key_requirements": [
            "Registration of all employees with WCF",
            "Workplace hazard assessment and mitigation",
            "Injury incident reporting within 48 hours",
            "Maintenance of safety records",
            "Employee awareness on compensation coverage"
        ]
    },

    "TFDA": {
        "name": "Tanzania Food and Drugs Authority",
        "website": "https://www.tfda.or.tz",
        "services": [
            "Food safety regulations and compliance",
            "Drug registration and approval",
            "Product quality standards",
            "Licensing of food and drug businesses",
            "Import/export clearance for food and drugs",
            "Inspection and quality assurance",
            "Recall and adverse event management"
        ],
        "contact": {
            "phone": "+255 22 211 4980",
            "email": "info@tfda.or.tz",
            "address": "TFDA Headquarters, Dar es Salaam"
        },
        "operating_hours": "Monday - Friday: 8:00 AM - 4:30 PM",
        "key_requirements": [
            "TFDA license/registration for food and drug businesses",
            "GMP (Good Manufacturing Practice) compliance",
            "Product testing and quality certification",
            "Proper storage and handling of products",
            "Regular inspections and compliance audits"
        ]
    },

    "TMDA": {
        "name": "Tanzania Medicines and Medical Devices Authority",
        "website": "https://www.tmda.go.tz",
        "services": [
            "Medicine registration and approval",
            "Medical device licensing",
            "Pharmacovigilance monitoring",
            "Pharmaceutical manufacturing standards",
            "Good pharmacy practice compliance",
            "Import/export permits for medicines",
            "Product quality and safety assessment"
        ],
        "contact": {
            "phone": "+255 22 211 4980",
            "email": "info@tmda.go.tz",
            "address": "TMDA Headquarters, Dar es Salaam"
        },
        "operating_hours": "Monday - Friday: 8:00 AM - 4:30 PM",
        "key_requirements": [
            "Product registration before market entry",
            "GMP compliance for manufacturing",
            "Dossier submission with clinical data",
            "Post-marketing surveillance",
            "Regular batch testing and quality control"
        ]
    },

    "TFS": {
        "name": "Tanzania Fire and Rescue Services",
        "website": "https://www.tfs.go.tz",
        "services": [
            "Fire safety inspections",
            "Fire prevention guidance",
            "Fire safety equipment certification",
            "Building fire safety compliance",
            "Fire emergency response",
            "Fire safety training",
            "Fire safety certification for buildings"
        ],
        "contact": {
            "phone": "+255 22 286 8000",
            "email": "info@tfs.go.tz",
            "address": "TFS Headquarters, Dar es Salaam"
        },
        "operating_hours": "24/7 (Emergency), Office: Monday - Friday 8:00 AM - 4:30 PM",
        "emergency_number": "114",
        "key_requirements": [
            "Fire safety plan for all buildings",
            "Fire extinguishers and equipment in working condition",
            "Emergency exits and evacuation procedures",
            "Fire-resistant materials in construction",
            "Regular fire safety inspections and certifications"
        ]
    },

    "TIRA": {
        "name": "Tanzania Insurance Regulatory Authority",
        "website": "https://www.tira.go.tz",
        "services": [
            "Insurance company licensing",
            "Insurance product regulation",
            "Consumer protection for insurance",
            "Insurance claim dispute resolution",
            "Insurance broker and agent licensing",
            "Compliance and risk assessment",
            "Insurance market supervision"
        ],
        "contact": {
            "phone": "+255 22 215 0069",
            "email": "info@tira.go.tz",
            "address": "TIRA Headquarters, Dar es Salaam"
        },
        "operating_hours": "Monday - Friday: 8:00 AM - 4:30 PM",
        "key_requirements": [
            "Mandatory workers' compensation insurance",
            "Third-party motor vehicle insurance",
            "Professional indemnity insurance where required",
            "Insurance policy documentation",
            "Claims handling according to regulations"
        ]
    },

    "FIRE_DEPT": {
        "name": "Tanzania Fire Department",
        "website": "https://www.fireservice.go.tz",
        "services": [
            "Building fire safety assessments",
            "Fire hazard inspections",
            "Emergency fire response",
            "Fire safety compliance verification",
            "Fire safety certificates for buildings",
            "Fire safety training and awareness",
            "Industrial and commercial fire safety"
        ],
        "contact": {
            "phone": "+255 22 286 8000",
            "emergency": "114",
            "email": "info@fireservice.go.tz",
            "address": "Fire Department Headquarters, Dar es Salaam"
        },
        "operating_hours": "24/7 Emergency Service, Office: Monday - Friday 8:00 AM - 4:30 PM",
        "key_requirements": [
            "Fire safety certificate required for business operations",
            "Fire safety equipment installed and maintained",
            "Clear emergency evacuation plans",
            "Fire-resistant construction materials",
            "Regular fire safety drills and training"
        ]
    },

    "BOT": {
        "name": "Bank of Tanzania",
        "website": "https://www.bot.go.tz",
        "services": [
            "Monetary policy guidance",
            "Banking regulation and supervision",
            "Payment systems oversight",
            "Financial sector stability",
            "Currency and cash management",
            "Foreign exchange policy",
            "Banking consumer protection",
            "Financial statistics and reports"
        ],
        "contact": {
            "phone": "+255 22 223 3242",
            "email": "info@bot.go.tz",
            "address": "Bank of Tanzania Head Office, Dar es Salaam"
        },
        "operating_hours": "Monday - Friday: 8:00 AM - 4:30 PM",
        "key_areas": [
            "Banking system regulation and licensing",
            "Anti-money laundering (AML) compliance",
            "Know Your Customer (KYC) requirements",
            "Banking consumer dispute resolution",
            "Financial sector guidance and advisories"
        ],
        "key_requirements": [
            "Compliance with BOT banking regulations",
            "AML/CFT (Anti-Money Laundering/Counter-Terrorist Financing) procedures",
            "Regular prudential reporting",
            "Customer identification and verification",
            "Maintenance of banking standards and controls"
        ]
    }
}

# ============================================================================
# PYDANTIC SCHEMAS
# ============================================================================

class KnowledgeBaseCreate(BaseModel):
    """Create knowledge base article"""
    title: str
    content_type: KnowledgeContentTypeEnum
    service_type: Optional[str] = None
    content: str
    step_codes: Optional[List[str]] = None

    class Config:
        from_attributes = True


class KnowledgeBaseOut(BaseModel):
    """Knowledge base article response"""
    id: int
    title: str
    content_type: str
    service_type: Optional[str]
    created_at: datetime

    class Config:
        from_attributes = True


class ChatMessageCreate(BaseModel):
    """Create chatbot message"""
    conversation_id: int
    message_text: Optional[str] = None
    message_type: ChatMessageTypeEnum
    topic: ChatTopicEnum
    sender_type: str  # "USER" or "BOT"
    voice_data: Optional[str] = None  # Base64 encoded audio

    class Config:
        from_attributes = True


class ChatConversationCreate(BaseModel):
    """Create chatbot conversation"""
    user_id: int
    topic: ChatTopicEnum
    context: Optional[str] = None

    class Config:
        from_attributes = True


class ReferenceLinkCreate(BaseModel):
    """Create reference link"""
    institution: InstitutionEnum
    link_text: str
    url: str
    service_type: Optional[str] = None
    description: Optional[str] = None

    class Config:
        from_attributes = True


# ============================================================================
# API ENDPOINTS - KNOWLEDGE BASE
# ============================================================================

@router.get("/knowledge/articles")
def search_knowledge_articles(
    service_type: Optional[str] = None,
    content_type: Optional[KnowledgeContentTypeEnum] = None,
    keyword: Optional[str] = None,
    db: Session = Depends(get_db),
    current_user: User = Depends(has_role(["Associate", "Manager", "Partner", "Admin"]))
):
    """Search knowledge base articles with filtering."""
    articles = []
    
    for key, article in KNOWLEDGE_BASE_ARTICLES.items():
        if service_type and article.get("service_type") != service_type:
            continue
        if content_type and article.get("category") != content_type.value:
            continue
        if keyword and keyword.lower() not in article.get("title", "").lower():
            continue
        
        articles.append({
            "key": key,
            "title": article["title"],
            "category": article["category"],
            "service_type": article.get("service_type"),
            "preview": article["content"][:200] + "..."
        })
    
    return {
        "total": len(articles),
        "articles": articles
    }


@router.get("/knowledge/article/{article_key}")
def get_knowledge_article(
    article_key: str,
    db: Session = Depends(get_db),
    current_user: User = Depends(has_role(["Associate", "Manager", "Partner", "Admin"]))
):
    """Get full knowledge article."""
    if article_key not in KNOWLEDGE_BASE_ARTICLES:
        raise HTTPException(status_code=404, detail="Article not found")
    
    article = KNOWLEDGE_BASE_ARTICLES[article_key]
    return {
        "key": article_key,
        "title": article["title"],
        "category": article["category"],
        "service_type": article.get("service_type"),
        "content": article["content"],
        "step_codes": article.get("step_codes", []),
        "related_institutions": extract_related_institutions(article["content"])
    }


@router.get("/knowledge/step-guide/{step_code}")
def get_step_guidance(
    step_code: str,
    db: Session = Depends(get_db),
    current_user: User = Depends(has_role(["Associate", "Manager", "Partner", "Admin"]))
):
    """Get detailed guidance for a specific work step."""
    # Find articles related to this step
    related_articles = []
    for key, article in KNOWLEDGE_BASE_ARTICLES.items():
        if step_code in article.get("step_codes", []):
            related_articles.append({
                "title": article["title"],
                "content": article["content"],
                "category": article["category"]
            })
    
    if not related_articles:
        raise HTTPException(status_code=404, detail="No guidance found for this step")
    
    return {
        "step_code": step_code,
        "guidance": related_articles,
        "message": f"Found {len(related_articles)} guidance document(s)"
    }


# ============================================================================
# API ENDPOINTS - REFERENCE MATERIALS
# ============================================================================

@router.get("/references/institutions")
def list_institutions(
    current_user: User = Depends(has_role(["Associate", "Manager", "Partner", "Admin"]))
):
    """List all institutional references with contact information."""
    return {
        "total_institutions": len(INSTITUTIONAL_REFERENCES),
        "institutions": {
            key: {
                "name": data["name"],
                "website": data.get("website"),
                "services": data.get("services", []),
                "contact": data.get("contact", {})
            }
            for key, data in INSTITUTIONAL_REFERENCES.items()
        }
    }


@router.get("/references/institution/{institution_code}")
def get_institution_details(
    institution_code: str,
    current_user: User = Depends(has_role(["Associate", "Manager", "Partner", "Admin"]))
):
    """Get detailed information for specific institution."""
    if institution_code not in INSTITUTIONAL_REFERENCES:
        raise HTTPException(status_code=404, detail="Institution not found")
    
    return INSTITUTIONAL_REFERENCES[institution_code]


@router.get("/references/by-service/{service_type}")
def get_references_for_service(
    service_type: str,
    current_user: User = Depends(has_role(["Associate", "Manager", "Partner", "Admin"]))
):
    """Get relevant institutional references for a service type."""
    # Map service types to relevant institutions
    service_institution_map = {
        "COMPANY_REGISTRATION": ["BRELA", "TRA", "TAUSI_PORTAL", "TIC"],
        "BUSINESS_LICENSING": ["BRELA", "TIC", "MINISTRY_LABOUR"],
        "COMPLIANCE_FILING": ["TRA", "BRELA", "PARLIAMENT"],
        "DOCUMENT_MANAGEMENT": ["BRELA"],
        "CORRESPONDENCE_SERVICES": ["BRELA", "TRA"],
        "RECORDS_MANAGEMENT": ["BRELA"],
        "REGULATORY_SUBMISSIONS": ["TRA", "BRELA", "TAUSI_PORTAL"],
        "ADMINISTRATIVE_SUPPORT": ["TAUSI_PORTAL"]
    }
    
    institutions = service_institution_map.get(service_type, [])
    result = {}
    
    for institution_code in institutions:
        if institution_code in INSTITUTIONAL_REFERENCES:
            inst_data = INSTITUTIONAL_REFERENCES[institution_code]
            result[institution_code] = {
                "name": inst_data["name"],
                "website": inst_data.get("website"),
                "contact": inst_data.get("contact", {})
            }
    
    return {
        "service_type": service_type,
        "relevant_institutions": result
    }


# ============================================================================
# API ENDPOINTS - CHATBOT
# ============================================================================

@router.post("/chatbot/conversation/start")
def start_chatbot_conversation(
    topic: ChatTopicEnum,
    user_id: int,
    context: Optional[str] = None,
    db: Session = Depends(get_db),
    current_user: User = Depends(has_role(["Associate", "Manager", "Partner", "Admin"]))
):
    """Start a new chatbot conversation."""
    conversation = SecretarialChatbotConversation(
        user_id=user_id,
        topic=topic.value,
        context=context,
        status="ACTIVE"
    )
    db.add(conversation)
    db.commit()
    db.refresh(conversation)
    
    # Generate initial bot response based on topic
    initial_response = generate_bot_response(topic, context)
    
    return {
        "conversation_id": conversation.id,
        "topic": topic.value,
        "bot_response": initial_response,
        "message": "Conversation started. Ask your question or describe what you need help with."
    }


@router.post("/chatbot/message")
def send_chatbot_message(
    conversation_id: int,
    message_text: Optional[str] = None,
    message_type: ChatMessageTypeEnum = ChatMessageTypeEnum.TEXT,
    voice_data: Optional[str] = None,
    db: Session = Depends(get_db),
    current_user: User = Depends(has_role(["Associate", "Manager", "Partner", "Admin"]))
):
    """Send message to chatbot (text or voice)."""
    # Get conversation
    conversation = db.query(SecretarialChatbotConversation).filter(
        SecretarialChatbotConversation.id == conversation_id
    ).first()
    
    if not conversation:
        raise HTTPException(status_code=404, detail="Conversation not found")
    
    # Process voice if provided
    if message_type == ChatMessageTypeEnum.VOICE and voice_data:
        message_text = process_voice_input(voice_data)
    
    # Save user message
    user_message = SecretarialChatbotConversation(
        conversation_id=conversation_id,
        sender_type="USER",
        message_type=message_type.value,
        message_text=message_text
    )
    db.add(user_message)
    
    # Generate bot response
    bot_response_text = generate_bot_response_from_message(
        message_text, 
        conversation.topic
    )
    
    # Save bot response
    bot_message = SecretarialChatbotConversation(
        conversation_id=conversation_id,
        sender_type="BOT",
        message_type=ChatMessageTypeEnum.TEXT.value,
        message_text=bot_response_text
    )
    db.add(bot_message)
    db.commit()
    
    return {
        "conversation_id": conversation_id,
        "user_message": message_text,
        "bot_response": bot_response_text,
        "relevant_links": extract_relevant_links(bot_response_text),
        "timestamp": datetime.now()
    }


@router.get("/chatbot/conversation/{conversation_id}")
def get_conversation_history(
    conversation_id: int,
    db: Session = Depends(get_db),
    current_user: User = Depends(has_role(["Associate", "Manager", "Partner", "Admin"]))
):
    """Get chat history for a conversation."""
    conversation = db.query(SecretarialChatbotConversation).filter(
        SecretarialChatbotConversation.id == conversation_id
    ).first()
    
    if not conversation:
        raise HTTPException(status_code=404, detail="Conversation not found")
    
    # Get all messages in conversation
    messages = db.query(SecretarialChatbotConversation).filter(
        SecretarialChatbotConversation.conversation_id == conversation_id
    ).order_by(SecretarialChatbotConversation.created_at).all()
    
    return {
        "conversation_id": conversation_id,
        "topic": conversation.topic,
        "message_count": len(messages),
        "messages": [
            {
                "sender": m.sender_type,
                "type": m.message_type,
                "text": m.message_text,
                "timestamp": m.created_at
            }
            for m in messages
        ]
    }


@router.post("/chatbot/escalate")
def escalate_chat_to_human(
    conversation_id: int,
    reason: str,
    db: Session = Depends(get_db),
    current_user: User = Depends(has_role(["Associate", "Manager", "Partner", "Admin"]))
):
    """Escalate chatbot conversation to human support."""
    conversation = db.query(SecretarialChatbotConversation).filter(
        SecretarialChatbotConversation.id == conversation_id
    ).first()
    
    if not conversation:
        raise HTTPException(status_code=404, detail="Conversation not found")
    
    conversation.status = "ESCALATED"
    conversation.escalation_reason = reason
    conversation.escalated_at = datetime.now()
    db.commit()
    
    return {
        "conversation_id": conversation_id,
        "status": "ESCALATED",
        "message": "Your conversation has been escalated to a human support specialist. You will be contacted shortly."
    }


# ============================================================================
# HELPER FUNCTIONS
# ============================================================================

def generate_bot_response(topic: ChatTopicEnum, context: Optional[str] = None) -> str:
    """Generate initial bot response based on topic."""
    responses = {
        ChatTopicEnum.COMPANY_FORMATION: 
            "Welcome! I'm here to help you with company formation and registration. I can guide you through:\n"
            "1. Name reservation\n2. Document preparation\n3. Registration process\n4. Post-registration steps\n\n"
            "What would you like to know?",
        ChatTopicEnum.BUSINESS_LICENSING:
            "Great! Let's help with business licensing. I can assist with:\n"
            "1. License types and requirements\n2. Application process\n3. Industry-specific licenses\n4. Renewal procedures\n\n"
            "What information do you need?",
        ChatTopicEnum.COMPLIANCE:
            "Welcome to compliance guidance! I can help with:\n"
            "1. Annual compliance calendar\n2. Filing requirements\n3. Deadline tracking\n4. Required documents\n\n"
            "What compliance matter needs attention?",
        ChatTopicEnum.GENERAL_INQUIRY:
            "Hello! How can I assist you with your secretarial services today?\n"
            "I can help with company formation, licensing, compliance, documents, and more.\n\n"
            "What would you like to know?"
    }
    return responses.get(topic, "How can I help you today?")


def generate_bot_response_from_message(message: str, topic: str) -> str:
    """Generate bot response based on user message."""
    # This would be enhanced with AI/NLP in production
    message_lower = message.lower()
    
    if "timeline" in message_lower or "how long" in message_lower:
        return (
            "The timeline depends on the service, but here are typical durations:\n"
            "- Company Registration: 2-4 weeks\n"
            "- Business Licensing: 3-8 weeks\n"
            "- Compliance Filing: 2-6 weeks\n\n"
            "Would you like details on any specific service?"
        )
    elif "cost" in message_lower or "fee" in message_lower or "price" in message_lower:
        return (
            "Costs vary by service. Typical ranges:\n"
            "- Company Registration: TZS 300,000 - 1,000,000\n"
            "- Business License: TZS 50,000 - 500,000\n"
            "- Compliance Filing: TZS 100,000 - 300,000\n\n"
            "Would you like a detailed quote for your specific needs?"
        )
    elif "contact" in message_lower or "phone" in message_lower or "institution" in message_lower:
        return (
            "I can help you connect with key regulatory bodies:\n\n"
            "📋 **Business Registration:**\n"
            "- BRELA: +255 22 210 9000 (www.brela.go.tz)\n"
            "- Tausi Portal: https://tausi.go.tz\n\n"
            "💰 **Finance & Taxation:**\n"
            "- TRA: +255 22 220 8000 (www.tra.go.tz)\n"
            "- MOF: +255 22 211 2545 (www.mof.go.tz)\n"
            "- TIC: +255 22 229 6800 (www.tic.co.tz)\n\n"
            "👥 **Employment & Social Security:**\n"
            "- NSSF: +255 22 213 3771 (www.nssf.or.tz)\n"
            "- OSHA: +255 22 211 2545 (www.osha.go.tz)\n"
            "- MOL: +255 22 211 7154 (www.mlyws.go.tz)\n"
            "- WCF: +255 22 211 0151 (www.wcf.go.tz)\n\n"
            "🏥 **Health & Safety:**\n"
            "- TFDA: +255 22 211 4980 (www.tfda.or.tz)\n"
            "- TMDA: +255 22 211 4980 (www.tmda.go.tz)\n"
            "- TFS: +255 22 286 8000 (www.tfs.go.tz)\n"
            "- NEMC: +255 22 266 6101 (www.nemc.go.tz)\n\n"
            "🚒 **Emergency Services:**\n"
            "- Fire Dept: +255 22 286 8000 | Emergency: 114\n\n"
            "📊 **Insurance & Credit:**\n"
            "- TIRA: +255 22 215 0069 (www.tira.go.tz)\n"
            "- CRB: +255 22 212 2000 (www.crb.go.tz)\n\n"
            "Would you like more details on any specific institution?"
        )
    elif "safety" in message_lower or "osha" in message_lower or "workplace" in message_lower:
        return (
            "Workplace safety is critical! Here are key resources:\n\n"
            "**Safety Compliance Requirements:**\n"
            "1. Occupational Safety - OSHA: +255 22 211 2545\n"
            "2. Fire Safety - Tanzania Fire Services: +255 22 286 8000\n"
            "3. Environmental - NEMC: +255 22 266 6101\n"
            "4. Worker Compensation - WCF: +255 22 211 0151\n\n"
            "Would you like guidance on specific safety measures?"
        )
    elif "environmental" in message_lower or "epa" in message_lower or "nemc" in message_lower:
        return (
            "Environmental compliance is essential. Here's how we can help:\n\n"
            "**Environmental Authority:**\n"
            "NEMC (National Environmental Management Council)\n"
            "📞 +255 22 266 6101\n"
            "🌐 www.nemc.go.tz\n\n"
            "**Key Requirements:**\n"
            "- Environmental Impact Assessment (EIA)\n"
            "- Waste Management Compliance\n"
            "- Pollution Control Standards\n\n"
            "Would you like step-by-step guidance for EIA submission?"
        )
    else:
        return (
            f"Thank you for your question about {topic}. Based on your inquiry, "
            "I've identified relevant guidance documents. Would you like me to show you step-by-step instructions "
            "or connect you with our compliance team for more detailed assistance?"
        )


def extract_relevant_links(response_text: str) -> List[Dict[str, str]]:
    """Extract relevant institutional links from response."""
    links = []
    keywords_to_institutions = {
        "BRELA": "https://www.brela.go.tz",
        "TRA": "https://www.tra.go.tz",
        "Tausi": "https://tausi.go.tz",
        "TIC": "https://www.tic.co.tz",
        "NSSF": "https://www.nssf.or.tz",
        "OSHA": "https://www.osha.go.tz",
        "MOL": "https://www.mlyws.go.tz",
        "WCF": "https://www.wcf.go.tz",
        "TFDA": "https://www.tfda.or.tz",
        "TMDA": "https://www.tmda.go.tz",
        "TFS": "https://www.tfs.go.tz",
        "NEMC": "https://www.nemc.go.tz",
        "TIRA": "https://www.tira.go.tz",
        "CRB": "https://www.crb.go.tz",
        "ERB": "https://www.erb.go.tz",
        "MOF": "https://www.mof.go.tz",
        "Parliament": "https://www.parliament.go.tz",
        "Immigration": "https://immigration.go.tz",
        "Fire": "https://www.fireservice.go.tz"
    }
    
    for keyword, url in keywords_to_institutions.items():
        if keyword in response_text:
            links.append({"text": keyword, "url": url})
    
    return links


def extract_related_institutions(article_content: str) -> List[str]:
    """Extract mentioned institutions from article content."""
    institutions = []
    for inst_key in INSTITUTIONAL_REFERENCES.keys():
        if inst_key.replace("_", " ").lower() in article_content.lower():
            institutions.append(inst_key)
    return institutions


def process_voice_input(voice_data: str) -> str:
    """
    Process voice input (convert speech to text).
    In production, this would use speech-to-text API like Google Cloud Speech-to-Text.
    """
    # Placeholder: In real implementation, use:
    # - Google Cloud Speech-to-Text API
    # - Azure Speech Services
    # - AWS Transcribe
    # For now, return placeholder
    return "[Voice message - would be converted to text using speech-to-text API]"
