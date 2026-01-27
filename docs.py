# api/docs.py - Document Management and Knowledge Base Module
from datetime import datetime, date
from typing import List, Optional, Dict, Any
from fastapi import APIRouter, Depends, HTTPException, status, Query
from sqlalchemy.orm import Session 
from sqlalchemy import func, and_, or_

# Absolute imports
from database import get_db
from models import (
    Document, ChecklistItem, AuditSection, DocumentSection,
    PermanentAuditFile, PermanentFileDocument, ClientAcceptanceContinuance,
    AcceptanceContinuanceChecklist, Client
)
from schemas import DocumentUpload, DocumentOut, ChecklistUpdate, DocumentDownloadOut, AuditSectionCreate, AuditSectionOut, DocumentWithSections
from security import User, has_role
from config import settings

# Document processing utilities
from document_processing_utils import get_supported_formats

router = APIRouter()


# =============================================================================
# PROFESSIONAL STANDARDS & REGULATORY REFERENCES
# =============================================================================

STANDARDS_REFERENCES = {
    # International Auditing Standards
    "ISA": {
        "name": "International Standards on Auditing",
        "organization": "IAASB (International Auditing and Assurance Standards Board)",
        "base_url": "https://www.iaasb.org/publications",
        "description": "Standards for auditing financial statements"
    },
    "ISQM": {
        "name": "International Standards on Quality Management",
        "organization": "IAASB",
        "base_url": "https://www.iaasb.org/publications",
        "description": "Standards for quality management within audit firms"
    },
    "ISRE": {
        "name": "International Standards on Review Engagements",
        "organization": "IAASB",
        "base_url": "https://www.iaasb.org/publications",
        "description": "Standards for review engagements"
    },
    "ISAE": {
        "name": "International Standards on Assurance Engagements",
        "organization": "IAASB",
        "base_url": "https://www.iaasb.org/publications",
        "description": "Standards for assurance engagements other than audits"
    },
    "ISRS": {
        "name": "International Standards on Related Services",
        "organization": "IAASB",
        "base_url": "https://www.iaasb.org/publications",
        "description": "Standards for agreed-upon procedures and compilation engagements"
    },
    
    # Financial Reporting Standards
    "IFRS": {
        "name": "International Financial Reporting Standards",
        "organization": "IASB (International Accounting Standards Board)",
        "base_url": "https://www.ifrs.org/issued-standards/list-of-standards/",
        "description": "Accounting standards for private sector entities"
    },
    "IPSAS": {
        "name": "International Public Sector Accounting Standards",
        "organization": "IPSASB",
        "base_url": "https://www.ipsasb.org/publications",
        "description": "Accounting standards for public sector entities"
    },
    "IAS": {
        "name": "International Accounting Standards",
        "organization": "IASB",
        "base_url": "https://www.ifrs.org/issued-standards/list-of-standards/",
        "description": "Legacy accounting standards (now part of IFRS)"
    },
    
    # Ethics and Professional Standards
    "IESBA": {
        "name": "International Ethics Standards Board for Accountants",
        "organization": "IFAC",
        "base_url": "https://www.ethicsboard.org/international-code-ethics-professional-accountants",
        "description": "Code of Ethics for Professional Accountants"
    },
    "IFAC": {
        "name": "International Federation of Accountants",
        "organization": "IFAC",
        "base_url": "https://www.ifac.org/knowledge-gateway",
        "description": "Global organization for the accountancy profession"
    },
    
    # Tanzania Regulatory Bodies
    "TRA": {
        "name": "Tanzania Revenue Authority",
        "organization": "Government of Tanzania",
        "base_url": "https://www.tra.go.tz",
        "description": "Tax administration and compliance in Tanzania"
    },
    "BRELA": {
        "name": "Business Registrations and Licensing Agency",
        "organization": "Government of Tanzania",
        "base_url": "https://www.brela.go.tz",
        "description": "Business registration, licensing, and intellectual property in Tanzania"
    },
    "NBAA": {
        "name": "National Board of Accountants and Auditors",
        "organization": "Government of Tanzania",
        "base_url": "https://www.nbaa.go.tz",
        "description": "Regulatory body for accountants and auditors in Tanzania"
    },
    "BOT": {
        "name": "Bank of Tanzania",
        "organization": "Government of Tanzania",
        "base_url": "https://www.bot.go.tz",
        "description": "Central bank and banking regulations"
    },
    "CMSA": {
        "name": "Capital Markets and Securities Authority",
        "organization": "Government of Tanzania",
        "base_url": "https://www.cmsa.go.tz",
        "description": "Capital markets regulation"
    },
    "TIRA": {
        "name": "Tanzania Insurance Regulatory Authority",
        "organization": "Government of Tanzania",
        "base_url": "https://www.tira.go.tz",
        "description": "Insurance sector regulation"
    },
    
    # Anti-Money Laundering
    "FIU": {
        "name": "Financial Intelligence Unit",
        "organization": "Government of Tanzania",
        "base_url": "https://www.fiu.go.tz",
        "description": "Anti-money laundering and counter-terrorism financing"
    },
    "FATF": {
        "name": "Financial Action Task Force",
        "organization": "FATF",
        "base_url": "https://www.fatf-gafi.org",
        "description": "International AML/CFT standards"
    }
}


# =============================================================================
# KNOWLEDGE BASE - SECTION GUIDANCE
# =============================================================================

KNOWLEDGE_BASE = {
    # ==== AUDIT ENGAGEMENT PHASES ====
    "PLANNING": {
        "section_name": "Audit Planning",
        "icon": "📋",
        "summary": "Establish the overall audit strategy and develop a detailed audit plan",
        "detailed_guidance": """
**AUDIT PLANNING PHASE**

This phase establishes the foundation for an effective and efficient audit. The engagement team must:

1. **Understand the Entity and Its Environment (ISA 315)**
   - Nature of the entity (ownership, governance, operations)
   - Industry and regulatory factors
   - Applicable financial reporting framework
   - Entity's internal control system

2. **Preliminary Engagement Activities (ISA 300)**
   - Perform client acceptance/continuance procedures
   - Establish terms of engagement (engagement letter)
   - Assign engagement team with appropriate competence

3. **Develop Audit Strategy**
   - Determine materiality levels (overall and performance)
   - Identify areas of significant risk
   - Plan the nature, timing, and extent of procedures

4. **Risk Assessment**
   - Identify and assess risks of material misstatement
   - Design responses to assessed risks
   - Document the risk assessment process

**Key Deliverables:**
- Signed engagement letter
- Audit planning memorandum
- Risk assessment documentation
- Materiality calculation workpaper
- Audit timeline and budget
        """,
        "what_to_do": [
            "Obtain and review prior year audit files",
            "Meet with client management to understand changes",
            "Perform preliminary analytical procedures",
            "Calculate planning materiality",
            "Identify significant accounts and disclosures",
            "Assess fraud risk factors",
            "Document understanding of internal controls",
            "Prepare audit timeline and team assignments"
        ],
        "standards_references": [
            {"standard": "ISA", "number": "300", "title": "Planning an Audit of Financial Statements", "url": "https://www.iaasb.org/publications/isa-300-revised-planning-audit-financial-statements"},
            {"standard": "ISA", "number": "315", "title": "Identifying and Assessing Risks of Material Misstatement", "url": "https://www.iaasb.org/publications/isa-315-revised-2019-identifying-and-assessing-risks-material-misstatement"},
            {"standard": "ISA", "number": "320", "title": "Materiality in Planning and Performing an Audit", "url": "https://www.iaasb.org/publications/isa-320-materiality-planning-and-performing-audit"},
            {"standard": "ISA", "number": "330", "title": "The Auditor's Responses to Assessed Risks", "url": "https://www.iaasb.org/publications/isa-330-auditors-responses-assessed-risks"}
        ],
        "regulatory_references": [
            {"body": "NBAA", "description": "NBAA Practice Standards and Guidelines", "url": "https://www.nbaa.go.tz"},
            {"body": "IFAC", "description": "Guide to Quality Control for Small and Medium Practices", "url": "https://www.ifac.org/knowledge-gateway/supporting-international-standards/publications/guide-quality-control-small-and-medium-practices"}
        ],
        "best_practices": [
            "Hold a formal planning meeting with the entire engagement team",
            "Involve the engagement partner early in the planning process",
            "Consider using data analytics for preliminary risk assessment",
            "Document all significant planning decisions and rationale"
        ],
        "common_pitfalls": [
            "Insufficient understanding of client's business changes",
            "Using prior year materiality without reassessment",
            "Inadequate fraud risk assessment",
            "Not updating the audit plan for identified risks"
        ]
    },
    
    "RISK_ASSESSMENT": {
        "section_name": "Risk Assessment",
        "icon": "⚠️",
        "summary": "Identify and assess risks of material misstatement at financial statement and assertion levels",
        "detailed_guidance": """
**RISK ASSESSMENT PHASE**

Risk assessment is the foundation of a risk-based audit approach. The auditor must identify and assess risks of material misstatement (RMM) to design appropriate audit responses.

1. **Risk Identification Process**
   - Inherent risk factors at entity and assertion level
   - Control risk assessment
   - Significant risks requiring special audit consideration
   - Fraud risk assessment (presumed risks)

2. **Sources of Risk Information**
   - Inquiries of management and others
   - Analytical procedures
   - Observation and inspection
   - Prior period knowledge

3. **Significant Risks**
   - Revenue recognition (presumed fraud risk)
   - Management override of controls (presumed fraud risk)
   - Related party transactions
   - Complex accounting estimates
   - Unusual or non-routine transactions

4. **Documentation Requirements**
   - Risk assessment methodology
   - Identified risks and their assessment
   - Linkage between risks and audit procedures
   - Significant judgments made

**Risk Assessment Matrix:**
Combine likelihood and magnitude to assess overall risk level (High, Medium, Low)
        """,
        "what_to_do": [
            "Document understanding of entity's internal control components",
            "Perform walkthrough of significant transaction cycles",
            "Identify potential sources of material misstatement",
            "Assess inherent risk at assertion level for each significant account",
            "Evaluate design and implementation of relevant controls",
            "Identify significant risks requiring special consideration",
            "Document fraud risk assessment including management override",
            "Link assessed risks to planned audit procedures"
        ],
        "standards_references": [
            {"standard": "ISA", "number": "315", "title": "Identifying and Assessing Risks of Material Misstatement", "url": "https://www.iaasb.org/publications/isa-315-revised-2019"},
            {"standard": "ISA", "number": "240", "title": "The Auditor's Responsibilities Relating to Fraud", "url": "https://www.iaasb.org/publications/isa-240-auditors-responsibilities-relating-fraud"},
            {"standard": "ISA", "number": "550", "title": "Related Parties", "url": "https://www.iaasb.org/publications/isa-550-related-parties"},
            {"standard": "ISA", "number": "540", "title": "Auditing Accounting Estimates and Related Disclosures", "url": "https://www.iaasb.org/publications/isa-540-revised-auditing-accounting-estimates-and-related-disclosures"}
        ],
        "regulatory_references": [
            {"body": "NBAA", "description": "Risk-Based Audit Approach Guidelines", "url": "https://www.nbaa.go.tz"},
            {"body": "IFAC", "description": "Staff Audit Practice Alert on Fraud", "url": "https://www.ifac.org/knowledge-gateway"}
        ],
        "best_practices": [
            "Use a structured risk assessment framework consistently",
            "Consider industry-specific risks",
            "Involve experienced team members in risk discussions",
            "Update risk assessment throughout the audit"
        ],
        "common_pitfalls": [
            "Performing risk assessment as a 'tick-box' exercise",
            "Not considering fraud risks adequately",
            "Failing to link risks to specific audit procedures",
            "Insufficient documentation of risk assessment rationale"
        ]
    },
    
    "INTERNAL_CONTROLS": {
        "section_name": "Internal Control Testing",
        "icon": "🔒",
        "summary": "Evaluate design and operating effectiveness of internal controls",
        "detailed_guidance": """
**INTERNAL CONTROL EVALUATION**

Understanding and testing internal controls is essential for determining the nature, timing, and extent of substantive procedures.

1. **Components of Internal Control (COSO Framework)**
   - Control Environment
   - Risk Assessment Process
   - Information System and Communication
   - Control Activities
   - Monitoring of Controls

2. **Types of Controls**
   - Preventive vs. Detective controls
   - Manual vs. Automated controls
   - Entity-level vs. Transaction-level controls
   - IT General Controls (ITGCs)

3. **Testing Approaches**
   - Inquiry alone is NOT sufficient
   - Observation of control performance
   - Inspection of documents
   - Re-performance of controls
   - Sample size based on frequency of control

4. **Documentation Requirements**
   - Narrative descriptions or flowcharts
   - Walkthrough documentation
   - Control testing workpapers
   - Deficiency evaluation and communication

**Control Reliance Decision:**
If controls are effective → Reduced substantive testing
If controls are not effective → Extended substantive testing
        """,
        "what_to_do": [
            "Document the five components of internal control",
            "Identify key controls for each significant process",
            "Perform walkthroughs to confirm understanding",
            "Test design effectiveness of key controls",
            "Test operating effectiveness if relying on controls",
            "Evaluate IT General Controls (access, change management, operations)",
            "Identify and evaluate control deficiencies",
            "Communicate significant deficiencies to management"
        ],
        "standards_references": [
            {"standard": "ISA", "number": "315", "title": "Understanding the Entity and Its Environment", "url": "https://www.iaasb.org/publications/isa-315-revised-2019"},
            {"standard": "ISA", "number": "330", "title": "The Auditor's Responses to Assessed Risks", "url": "https://www.iaasb.org/publications/isa-330"},
            {"standard": "ISA", "number": "265", "title": "Communicating Deficiencies in Internal Control", "url": "https://www.iaasb.org/publications/isa-265"},
            {"standard": "ISA", "number": "402", "title": "Audit Considerations for Service Organizations", "url": "https://www.iaasb.org/publications/isa-402"}
        ],
        "regulatory_references": [
            {"body": "COSO", "description": "Internal Control - Integrated Framework", "url": "https://www.coso.org/guidance-on-ic"},
            {"body": "ISACA", "description": "COBIT Framework for IT Governance", "url": "https://www.isaca.org/resources/cobit"}
        ],
        "best_practices": [
            "Focus on controls that address significant risks",
            "Test controls throughout the period, not just at year-end",
            "Consider using data analytics for 100% testing of automated controls",
            "Maintain a controls library for recurring engagements"
        ],
        "common_pitfalls": [
            "Testing controls that don't address significant risks",
            "Insufficient sample sizes for manual controls",
            "Not testing IT controls when relying on automated controls",
            "Failing to update control documentation for changes"
        ]
    },
    
    "SUBSTANTIVE_TESTING": {
        "section_name": "Substantive Testing",
        "icon": "🔍",
        "summary": "Perform substantive procedures to detect material misstatements",
        "detailed_guidance": """
**SUBSTANTIVE TESTING PHASE**

Substantive procedures are designed to detect material misstatements at the assertion level. They include tests of details and substantive analytical procedures.

1. **Types of Substantive Procedures**
   - Tests of Details (transactions, balances, disclosures)
   - Substantive Analytical Procedures
   - Combination approach

2. **Financial Statement Assertions**
   - **Transactions**: Occurrence, Completeness, Accuracy, Cut-off, Classification
   - **Balances**: Existence, Rights & Obligations, Completeness, Valuation & Allocation
   - **Disclosures**: Occurrence/Rights, Completeness, Classification, Accuracy & Valuation

3. **Audit Evidence Considerations**
   - Relevance (relates to assertion being tested)
   - Reliability (source, nature, circumstances)
   - Sufficiency (quantity of evidence)

4. **Sampling Considerations**
   - Statistical vs. non-statistical sampling
   - Sample size determination
   - Evaluation of sample results
   - Projecting misstatements

**Key Substantive Areas:**
- Cash and bank confirmations
- Receivables confirmations and subsequent receipts
- Inventory observation and pricing
- Fixed assets verification
- Payables and accruals completeness
- Revenue cut-off testing
        """,
        "what_to_do": [
            "Design substantive procedures responsive to assessed risks",
            "Perform substantive analytical procedures where appropriate",
            "Select samples for tests of details",
            "Obtain external confirmations (banks, receivables, legal)",
            "Attend physical inventory count",
            "Test cut-off at period end",
            "Verify mathematical accuracy of schedules",
            "Evaluate sufficiency of evidence obtained"
        ],
        "standards_references": [
            {"standard": "ISA", "number": "330", "title": "The Auditor's Responses to Assessed Risks", "url": "https://www.iaasb.org/publications/isa-330"},
            {"standard": "ISA", "number": "500", "title": "Audit Evidence", "url": "https://www.iaasb.org/publications/isa-500-audit-evidence"},
            {"standard": "ISA", "number": "505", "title": "External Confirmations", "url": "https://www.iaasb.org/publications/isa-505"},
            {"standard": "ISA", "number": "520", "title": "Analytical Procedures", "url": "https://www.iaasb.org/publications/isa-520"},
            {"standard": "ISA", "number": "530", "title": "Audit Sampling", "url": "https://www.iaasb.org/publications/isa-530"}
        ],
        "regulatory_references": [
            {"body": "IFAC", "description": "Guide to Using ISAs in Audits of SMEs", "url": "https://www.ifac.org/knowledge-gateway/supporting-international-standards/publications/guide-using-isas-audits-small-and-medium-sized-entities"}
        ],
        "best_practices": [
            "Tailor procedures to the specific risks identified",
            "Use data analytics to test entire populations where possible",
            "Maintain professional skepticism throughout",
            "Document the rationale for sample sizes and selection methods"
        ],
        "common_pitfalls": [
            "Performing standardized procedures regardless of risk",
            "Insufficient testing of higher-risk areas",
            "Not following up on exceptions identified",
            "Poor documentation of audit evidence"
        ]
    },
    
    "COMPLETION": {
        "section_name": "Audit Completion",
        "icon": "✅",
        "summary": "Complete the audit, form conclusions, and issue the audit report",
        "detailed_guidance": """
**AUDIT COMPLETION PHASE**

The completion phase involves evaluating all evidence obtained, forming conclusions, and issuing the auditor's report.

1. **Completion Procedures**
   - Subsequent events review (ISA 560)
   - Going concern assessment (ISA 570)
   - Management representations (ISA 580)
   - Related party transactions review (ISA 550)
   - Analytical review of financial statements

2. **Evaluation of Misstatements**
   - Accumulate identified misstatements
   - Request management to correct material misstatements
   - Evaluate uncorrected misstatements
   - Communicate with those charged with governance

3. **Documentation Review**
   - Engagement quality control review (for listed entities)
   - Second partner review
   - Hot review procedures
   - Assembly of final audit file

4. **Reporting**
   - Form audit opinion
   - Draft auditor's report
   - Key Audit Matters (for listed entities)
   - Other reporting responsibilities

**File Assembly:**
Complete within 60 days of audit report date (ISQM 1)
        """,
        "what_to_do": [
            "Perform subsequent events procedures",
            "Evaluate going concern indicators",
            "Obtain signed management representation letter",
            "Accumulate and evaluate audit differences",
            "Perform overall analytical review",
            "Review financial statement disclosures",
            "Complete engagement quality control review",
            "Issue audit report and management letter"
        ],
        "standards_references": [
            {"standard": "ISA", "number": "560", "title": "Subsequent Events", "url": "https://www.iaasb.org/publications/isa-560"},
            {"standard": "ISA", "number": "570", "title": "Going Concern", "url": "https://www.iaasb.org/publications/isa-570-revised-going-concern"},
            {"standard": "ISA", "number": "580", "title": "Written Representations", "url": "https://www.iaasb.org/publications/isa-580"},
            {"standard": "ISA", "number": "700", "title": "Forming an Opinion and Reporting", "url": "https://www.iaasb.org/publications/isa-700-revised"},
            {"standard": "ISA", "number": "701", "title": "Key Audit Matters", "url": "https://www.iaasb.org/publications/isa-701"},
            {"standard": "ISQM", "number": "1", "title": "Quality Management for Firms", "url": "https://www.iaasb.org/publications/international-standard-quality-management-isqm-1"}
        ],
        "regulatory_references": [
            {"body": "NBAA", "description": "Audit Report Signing Requirements", "url": "https://www.nbaa.go.tz"},
            {"body": "BRELA", "description": "Companies Act Filing Requirements", "url": "https://www.brela.go.tz"}
        ],
        "best_practices": [
            "Use a comprehensive completion checklist",
            "Ensure all significant matters are resolved before signing",
            "Allow adequate time for quality review",
            "Maintain clear communication with client on timeline"
        ],
        "common_pitfalls": [
            "Rushing completion to meet deadlines",
            "Inadequate subsequent events procedures",
            "Not obtaining all required representations",
            "Incomplete or late file assembly"
        ]
    },
    
    # ==== PERMANENT FILE SECTIONS ====
    "PF_COMPANY_DETAILS": {
        "section_name": "Company Details (Permanent File)",
        "icon": "🏢",
        "summary": "Maintain comprehensive company profile and registration information",
        "detailed_guidance": """
**COMPANY DETAILS - PERMANENT FILE**

This section contains fundamental information about the client entity that remains relatively stable over time.

**Purpose:**
- Provide quick reference to key entity information
- Support understanding of the entity's legal structure
- Facilitate regulatory compliance verification
- Enable proper identification in all communications

**Key Information to Maintain:**
1. Legal name and trading names
2. Registration numbers (Company, Tax, VAT)
3. Registered and business addresses
4. Date of incorporation
5. Nature of business activities
6. Industry classification codes
7. Group structure (if applicable)

**Verification Requirements:**
- Verify registration details annually with BRELA
- Confirm tax registrations with TRA
- Update for any structural changes
        """,
        "what_to_do": [
            "Obtain certified copy of Certificate of Incorporation",
            "Collect current MOA and AOA (check for amendments)",
            "Verify company registration with BRELA online portal",
            "Document all trading names and business locations",
            "Prepare/update group structure diagram",
            "Verify TIN and VAT registration with TRA",
            "Obtain current business license",
            "Document industry classification (ISIC/TZ codes)"
        ],
        "standards_references": [
            {"standard": "ISA", "number": "315", "title": "Understanding the Entity", "url": "https://www.iaasb.org/publications/isa-315-revised-2019"}
        ],
        "regulatory_references": [
            {"body": "BRELA", "description": "Company Registration and Verification", "url": "https://www.brela.go.tz/company-registration"},
            {"body": "TRA", "description": "TIN and VAT Registration", "url": "https://www.tra.go.tz/index.php/tax-identification-number-tin"}
        ],
        "best_practices": [
            "Update company details at the start of each audit",
            "Cross-reference with public registry information",
            "Document any changes from prior year",
            "Maintain chronological record of amendments"
        ],
        "common_pitfalls": [
            "Using outdated registration documents",
            "Not verifying against official registries",
            "Missing recent amendments to MOA/AOA"
        ]
    },
    
    "PF_CDD_KYC": {
        "section_name": "Customer Due Diligence & KYC",
        "icon": "🔐",
        "summary": "Anti-money laundering and know your customer documentation",
        "detailed_guidance": """
**CDD/KYC REQUIREMENTS**

Customer Due Diligence (CDD) and Know Your Customer (KYC) procedures are mandatory requirements under the Anti-Money Laundering Act and NBAA regulations.

**Regulatory Framework:**
- Anti-Money Laundering Act, 2006 (as amended)
- Financial Intelligence Unit Regulations
- NBAA Professional Standards on Client Acceptance
- FATF Recommendations

**Risk-Based Approach:**
1. **Low Risk Clients**: Simplified due diligence
2. **Medium Risk Clients**: Standard due diligence
3. **High Risk Clients**: Enhanced due diligence (EDD)

**Key CDD Elements:**
1. **Identification**: Verify identity of client and beneficial owners
2. **Verification**: Use reliable, independent sources
3. **Understanding**: Purpose of business relationship
4. **Ongoing Monitoring**: Transactions and updated information

**Red Flags to Watch:**
- Unusual transaction patterns
- Reluctance to provide information
- Complex ownership structures
- PEP connections
- High-risk jurisdictions
        """,
        "what_to_do": [
            "Complete KYC questionnaire for all clients",
            "Identify and verify Ultimate Beneficial Owners (UBOs)",
            "Screen against PEP databases",
            "Screen against sanctions lists (UN, OFAC, EU)",
            "Conduct adverse media searches",
            "Determine client risk classification",
            "Perform Enhanced Due Diligence for high-risk clients",
            "Document source of funds/wealth for high-risk clients",
            "Set up ongoing monitoring procedures",
            "Schedule periodic review (annually at minimum)"
        ],
        "standards_references": [
            {"standard": "IESBA", "number": "Code", "title": "Code of Ethics - Section 320 Professional Appointment", "url": "https://www.ethicsboard.org/international-code-ethics-professional-accountants"},
            {"standard": "ISQM", "number": "1", "title": "Acceptance and Continuance of Client Relationships", "url": "https://www.iaasb.org/publications/international-standard-quality-management-isqm-1"}
        ],
        "regulatory_references": [
            {"body": "FIU", "description": "AML/CFT Guidelines for DNFBPs", "url": "https://www.fiu.go.tz/guidelines"},
            {"body": "FATF", "description": "FATF Recommendations", "url": "https://www.fatf-gafi.org/recommendations.html"},
            {"body": "NBAA", "description": "AML Requirements for Practitioners", "url": "https://www.nbaa.go.tz"},
            {"body": "TRA", "description": "Tax Compliance Verification", "url": "https://www.tra.go.tz"}
        ],
        "best_practices": [
            "Use automated screening tools for PEP and sanctions",
            "Maintain documented rationale for risk classification",
            "Update CDD when triggered by events or annually",
            "Train staff on red flag identification"
        ],
        "common_pitfalls": [
            "Incomplete UBO identification",
            "Outdated screening information",
            "Not documenting risk assessment rationale",
            "Missing ongoing monitoring"
        ]
    },
    
    "PF_RELATED_PARTIES": {
        "section_name": "Related Parties",
        "icon": "🔗",
        "summary": "Related party identification and transaction documentation",
        "detailed_guidance": """
**RELATED PARTY DOCUMENTATION**

Related party relationships and transactions require special audit attention due to the heightened risk of material misstatement and fraud.

**Definition (IAS 24 / ISA 550):**
A related party is a person or entity related to the reporting entity through:
- Control or joint control
- Significant influence
- Key management personnel
- Close family members of above
- Entities controlled by above

**Audit Requirements:**
1. **Identification**: Obtain complete list from management
2. **Verification**: Confirm relationships exist
3. **Testing**: Test transactions are at arm's length
4. **Disclosure**: Ensure proper disclosure in financial statements

**Higher Risk Transactions:**
- Transactions outside normal business operations
- Unusual terms or conditions
- Transactions with no apparent business rationale
- Complex arrangements with SPEs
        """,
        "what_to_do": [
            "Obtain management's list of related parties",
            "Obtain director/management conflict of interest declarations",
            "Verify relationships through registry searches and confirmations",
            "Document related party relationship diagram",
            "Identify all related party transactions",
            "Test significant transactions for arm's length terms",
            "Review transfer pricing documentation",
            "Confirm related party balances",
            "Evaluate completeness of disclosures",
            "Obtain specific representations on related parties"
        ],
        "standards_references": [
            {"standard": "ISA", "number": "550", "title": "Related Parties", "url": "https://www.iaasb.org/publications/isa-550"},
            {"standard": "IFRS", "number": "IAS 24", "title": "Related Party Disclosures", "url": "https://www.ifrs.org/issued-standards/list-of-standards/ias-24-related-party-disclosures/"},
            {"standard": "ISA", "number": "240", "title": "Fraud Risk Considerations", "url": "https://www.iaasb.org/publications/isa-240"}
        ],
        "regulatory_references": [
            {"body": "TRA", "description": "Transfer Pricing Regulations", "url": "https://www.tra.go.tz/index.php/transfer-pricing"},
            {"body": "BRELA", "description": "Director Interest Disclosure Requirements", "url": "https://www.brela.go.tz"}
        ],
        "best_practices": [
            "Maintain a related party register updated each audit",
            "Search public records to identify undisclosed relationships",
            "Review unusual journal entries for related party involvement",
            "Consider using data analytics to identify related party transactions"
        ],
        "common_pitfalls": [
            "Relying solely on management representations",
            "Missing related parties through complex structures",
            "Inadequate testing of transaction terms",
            "Incomplete disclosure review"
        ]
    },
    
    "PF_ACCOUNTING_STANDARDS": {
        "section_name": "Applicable Accounting Standards",
        "icon": "📚",
        "summary": "Accounting framework and standards applicable to the client",
        "detailed_guidance": """
**ACCOUNTING FRAMEWORK DOCUMENTATION**

Understanding the applicable financial reporting framework is fundamental to the audit.

**Frameworks Applicable in Tanzania:**
1. **IFRS** - International Financial Reporting Standards
   - Required for listed companies
   - Adopted by large entities

2. **IFRS for SMEs** - Simplified IFRS
   - Suitable for non-publicly accountable entities
   - Widely used by medium-sized companies

3. **IPSAS** - International Public Sector Accounting Standards
   - Required for government entities
   - Applicable to public sector audits

4. **Local GAAP** - Tanzania Accounting Standards
   - May be used by smaller entities
   - Being phased out in favor of IFRS

**Documentation Requirements:**
- Identify the framework used
- Document any first-time adoption considerations
- Track new standards effective in current period
- Assess impact of upcoming standards
        """,
        "what_to_do": [
            "Confirm applicable accounting framework with management",
            "Document rationale for framework selection",
            "Review first-time adoption documentation (if applicable)",
            "Identify new standards effective in current period",
            "Assess impact of new standards on financial statements",
            "Review significant accounting policies for compliance",
            "Document accounting policy elections",
            "Consider disclosure requirements of the framework",
            "Assess consistency with prior periods"
        ],
        "standards_references": [
            {"standard": "IFRS", "number": "Framework", "title": "Conceptual Framework for Financial Reporting", "url": "https://www.ifrs.org/issued-standards/list-of-standards/conceptual-framework/"},
            {"standard": "IFRS", "number": "1", "title": "First-time Adoption of IFRS", "url": "https://www.ifrs.org/issued-standards/list-of-standards/ifrs-1-first-time-adoption-of-ifrs/"},
            {"standard": "ISA", "number": "200", "title": "Overall Objectives and Conduct of Audit", "url": "https://www.iaasb.org/publications/isa-200"}
        ],
        "regulatory_references": [
            {"body": "NBAA", "description": "Financial Reporting Standards Adoption", "url": "https://www.nbaa.go.tz"},
            {"body": "CMSA", "description": "Listed Company Reporting Requirements", "url": "https://www.cmsa.go.tz"},
            {"body": "IASB", "description": "IFRS Standards", "url": "https://www.ifrs.org/issued-standards/list-of-standards/"}
        ],
        "best_practices": [
            "Maintain a standards tracker for upcoming changes",
            "Discuss new standard impacts with management early",
            "Document management's accounting policy judgments",
            "Consider framework-specific disclosure checklists"
        ],
        "common_pitfalls": [
            "Not identifying the correct framework",
            "Missing new standards effective in the period",
            "Insufficient documentation of policy choices",
            "Not assessing upcoming standard impacts"
        ]
    },
    
    "PF_TAX_MATTERS": {
        "section_name": "Tax Matters",
        "icon": "💰",
        "summary": "Tax registrations and compliance documentation",
        "detailed_guidance": """
**TAX MATTERS DOCUMENTATION**

Comprehensive tax documentation is essential for understanding tax risks and compliance status.

**Key Tanzania Taxes:**
1. **Corporate Income Tax** - 30% standard rate
2. **VAT** - 18% standard rate
3. **Withholding Taxes** - Various rates (5%-15%)
4. **PAYE** - Progressive rates up to 30%
5. **Skills & Development Levy (SDL)** - 4.5%
6. **Workers Compensation Fund** - 0.5%

**Transfer Pricing:**
- Master File required for MNEs
- Local File for intercompany transactions
- Arm's length principle applies
- Documentation must be contemporaneous

**Tax Risk Areas:**
- Transfer pricing adjustments
- Permanent establishment issues
- WHT on cross-border payments
- Capital gains on property transfers
- VAT input claims
        """,
        "what_to_do": [
            "Obtain and verify TIN registration",
            "Obtain and verify VAT registration",
            "Document all tax registrations (PAYE, SDL, WCF)",
            "Collect tax assessments for last 5 years",
            "Document open tax audits or disputes",
            "Obtain transfer pricing documentation",
            "Review tax provision calculations",
            "Assess deferred tax positions",
            "Evaluate uncertain tax positions",
            "Document tax incentives/exemptions"
        ],
        "standards_references": [
            {"standard": "IFRS", "number": "IAS 12", "title": "Income Taxes", "url": "https://www.ifrs.org/issued-standards/list-of-standards/ias-12-income-taxes/"},
            {"standard": "IFRS", "number": "IFRIC 23", "title": "Uncertainty over Income Tax Treatments", "url": "https://www.ifrs.org/issued-standards/list-of-standards/ifric-23-uncertainty-over-income-tax-treatments/"}
        ],
        "regulatory_references": [
            {"body": "TRA", "description": "Income Tax Act and Regulations", "url": "https://www.tra.go.tz/index.php/income-tax"},
            {"body": "TRA", "description": "VAT Act and Regulations", "url": "https://www.tra.go.tz/index.php/value-added-tax"},
            {"body": "TRA", "description": "Transfer Pricing Guidelines", "url": "https://www.tra.go.tz/index.php/transfer-pricing"},
            {"body": "TRA", "description": "Tax Procedures Act", "url": "https://www.tra.go.tz"}
        ],
        "best_practices": [
            "Maintain chronological file of tax correspondence",
            "Track open assessments and payment status",
            "Document management's tax positions",
            "Consider involving tax specialists for complex matters"
        ],
        "common_pitfalls": [
            "Incomplete transfer pricing documentation",
            "Missing withholding tax on foreign payments",
            "Not identifying uncertain tax positions",
            "Outdated tax registrations"
        ]
    },
    
    "PF_BANK_ACCOUNTS": {
        "section_name": "Bank Accounts",
        "icon": "🏦",
        "summary": "Banking relationships and account information",
        "detailed_guidance": """
**BANK ACCOUNTS DOCUMENTATION**

Complete documentation of all banking relationships is essential for cash audit and understanding the entity's treasury function.

**Information Required:**
1. **Account Details**
   - Bank name and branch
   - Account number and type
   - Currency
   - Authorized signatories

2. **Facilities**
   - Overdraft limits
   - Letters of credit
   - Bank guarantees
   - Other credit facilities

3. **Security Arrangements**
   - Pledged assets
   - Personal guarantees
   - Fixed and floating charges

**Audit Considerations:**
- Send bank confirmation requests
- Verify signatory authorizations
- Test bank reconciliations
- Review facility covenants
        """,
        "what_to_do": [
            "Obtain list of all bank accounts (active and dormant)",
            "Collect bank mandates/signatory cards",
            "Document authorized signatories and limits",
            "List all banking facilities and limits",
            "Identify any security/collateral arrangements",
            "Prepare bank confirmation letters",
            "Review bank reconciliation procedures",
            "Document internet banking controls",
            "Identify foreign currency accounts",
            "Review cash pooling arrangements"
        ],
        "standards_references": [
            {"standard": "ISA", "number": "505", "title": "External Confirmations", "url": "https://www.iaasb.org/publications/isa-505"},
            {"standard": "ISA", "number": "500", "title": "Audit Evidence", "url": "https://www.iaasb.org/publications/isa-500"}
        ],
        "regulatory_references": [
            {"body": "BOT", "description": "Banking and Financial Institutions Act", "url": "https://www.bot.go.tz/Publications/Acts"},
            {"body": "BOT", "description": "Foreign Exchange Regulations", "url": "https://www.bot.go.tz/forex"}
        ],
        "best_practices": [
            "Send confirmation requests to all banks",
            "Include closed accounts in confirmation scope",
            "Verify signatories against board resolutions",
            "Document any unusual banking arrangements"
        ],
        "common_pitfalls": [
            "Missing dormant or closed accounts",
            "Not confirming all facilities",
            "Incomplete signatory documentation",
            "Not identifying security arrangements"
        ]
    },
    
    "PF_LOAN_AGREEMENTS": {
        "section_name": "Loan Agreements & Borrowings",
        "icon": "📄",
        "summary": "All borrowing arrangements and debt instruments",
        "detailed_guidance": """
**LOAN AGREEMENTS DOCUMENTATION**

Comprehensive documentation of all borrowing arrangements is critical for liability completeness and covenant compliance assessment.

**Types of Borrowings:**
1. **Bank Loans**
   - Term loans
   - Overdrafts
   - Working capital facilities
   - Revolving credit facilities

2. **Other Borrowings**
   - Bonds/Debentures
   - Shareholder loans
   - Intercompany loans
   - Finance leases (IFRS 16)

3. **Key Terms to Document**
   - Principal amount
   - Interest rate (fixed/floating)
   - Repayment schedule
   - Covenants
   - Security/Collateral

**Audit Focus:**
- Covenant compliance testing
- Classification (current/non-current)
- Interest expense recalculation
- Fair value considerations
        """,
        "what_to_do": [
            "Obtain copies of all loan agreements",
            "Prepare borrowings summary schedule",
            "Document key terms (rate, tenor, repayment)",
            "List all covenants and compliance status",
            "Identify security/collateral arrangements",
            "Document guarantee arrangements given",
            "Calculate effective interest rates",
            "Assess current/non-current classification",
            "Review IFRS 16 lease liability calculations",
            "Confirm balances with lenders"
        ],
        "standards_references": [
            {"standard": "IFRS", "number": "9", "title": "Financial Instruments", "url": "https://www.ifrs.org/issued-standards/list-of-standards/ifrs-9-financial-instruments/"},
            {"standard": "IFRS", "number": "16", "title": "Leases", "url": "https://www.ifrs.org/issued-standards/list-of-standards/ifrs-16-leases/"},
            {"standard": "IFRS", "number": "7", "title": "Financial Instruments: Disclosures", "url": "https://www.ifrs.org/issued-standards/list-of-standards/ifrs-7-financial-instruments-disclosures/"}
        ],
        "regulatory_references": [
            {"body": "BOT", "description": "Lending Regulations", "url": "https://www.bot.go.tz"},
            {"body": "BRELA", "description": "Charge Registration", "url": "https://www.brela.go.tz"}
        ],
        "best_practices": [
            "Maintain copies of all executed agreements",
            "Create a covenant compliance tracking schedule",
            "Document any waivers obtained",
            "Track amendment history"
        ],
        "common_pitfalls": [
            "Missing covenant compliance testing",
            "Incorrect current/non-current classification",
            "Incomplete disclosure of terms",
            "Not identifying breach consequences"
        ]
    },
    
    # ==== ACCEPTANCE/CONTINUANCE ====
    "AC_INDEPENDENCE": {
        "section_name": "Independence Assessment",
        "icon": "⚖️",
        "summary": "Ensure independence from the client in fact and appearance",
        "detailed_guidance": """
**INDEPENDENCE REQUIREMENTS**

Independence is fundamental to the auditor's role and must be maintained throughout the engagement.

**Two Dimensions:**
1. **Independence of Mind**: Mental attitude for objective judgment
2. **Independence in Appearance**: Avoiding facts that would cause a reasonable person to question independence

**Key Threat Categories:**
1. **Self-interest**: Financial interest in client
2. **Self-review**: Auditing own work
3. **Advocacy**: Promoting client's position
4. **Familiarity**: Close relationships
5. **Intimidation**: Pressure to act inappropriately

**Safeguards:**
- Firm policies and procedures
- Engagement-specific safeguards
- Regulatory safeguards
        """,
        "what_to_do": [
            "Complete firm independence checklist",
            "Search for financial interests in client",
            "Identify business relationships with client",
            "Check for recent employment relationships",
            "Assess family relationships of engagement team",
            "Evaluate fee dependency (>15% of firm revenue)",
            "Review non-audit services provided",
            "Document identified threats and safeguards",
            "Obtain engagement team independence confirmations",
            "Consider partner rotation requirements"
        ],
        "standards_references": [
            {"standard": "IESBA", "number": "Code Part 4A", "title": "Independence for Audit and Review Engagements", "url": "https://www.ethicsboard.org/international-code-ethics-professional-accountants"},
            {"standard": "ISQM", "number": "1", "title": "Relevant Ethical Requirements", "url": "https://www.iaasb.org/publications/international-standard-quality-management-isqm-1"}
        ],
        "regulatory_references": [
            {"body": "NBAA", "description": "Code of Ethics for Professional Accountants", "url": "https://www.nbaa.go.tz"},
            {"body": "IFAC", "description": "IESBA Code of Ethics", "url": "https://www.ethicsboard.org"}
        ],
        "best_practices": [
            "Use automated conflict checking systems",
            "Perform independence check before acceptance",
            "Document all identified threats and safeguards",
            "Monitor independence throughout engagement"
        ],
        "common_pitfalls": [
            "Incomplete team independence confirmations",
            "Not identifying prohibited non-audit services",
            "Missing related entity relationships",
            "Inadequate documentation of safeguards"
        ]
    },
    
    "AC_RISK_ASSESSMENT": {
        "section_name": "Engagement Risk Assessment",
        "icon": "📊",
        "summary": "Assess risks associated with accepting/continuing the engagement",
        "detailed_guidance": """
**ENGAGEMENT RISK ASSESSMENT**

Before accepting or continuing an engagement, the firm must assess the risks involved.

**Risk Categories:**

1. **Client Integrity Risk**
   - Management character and reputation
   - History of regulatory issues
   - Reasons for auditor changes

2. **Business Risk**
   - Financial condition (going concern)
   - Litigation exposure
   - Industry challenges

3. **Engagement Risk**
   - Complexity of operations
   - Aggressive accounting policies
   - Related party structures

4. **Firm Risk**
   - Fee pressure and collection
   - Reputation risk
   - Resource constraints

**Risk Classification:**
- Low Risk: Standard procedures
- Medium Risk: Enhanced procedures
- High Risk: Partner approval required
- Very High Risk: Consider declining
        """,
        "what_to_do": [
            "Complete engagement risk assessment form",
            "Evaluate management integrity indicators",
            "Assess financial condition and going concern",
            "Review litigation and regulatory history",
            "Evaluate complexity of accounting issues",
            "Consider industry-specific risks",
            "Assess related party structure risks",
            "Determine overall risk classification",
            "Document risk factors and mitigating actions",
            "Obtain appropriate level of approval"
        ],
        "standards_references": [
            {"standard": "ISQM", "number": "1", "title": "Acceptance and Continuance", "url": "https://www.iaasb.org/publications/international-standard-quality-management-isqm-1"},
            {"standard": "ISA", "number": "220", "title": "Quality Management for an Audit", "url": "https://www.iaasb.org/publications/isa-220-revised"}
        ],
        "regulatory_references": [
            {"body": "NBAA", "description": "Practice Standards", "url": "https://www.nbaa.go.tz"},
            {"body": "IFAC", "description": "Guide to Quality Control for Small and Medium Practices", "url": "https://www.ifac.org"}
        ],
        "best_practices": [
            "Use a standardized risk assessment framework",
            "Involve senior personnel in high-risk assessments",
            "Consider declining very high-risk engagements",
            "Document the basis for risk classification"
        ],
        "common_pitfalls": [
            "Underestimating client integrity risks",
            "Not reassessing risk for continuance",
            "Fee pressure overriding risk assessment",
            "Inadequate documentation"
        ]
    }
}


# =============================================================================
# PERMANENT AUDIT FILE DOCUMENT CATEGORIES
# =============================================================================

PERMANENT_FILE_CATEGORIES = {
    "COMPANY_DETAILS": {
        "name": "Company Details",
        "description": "Comprehensive company profile and registration information",
        "documents": [
            "Company Profile Summary",
            "Certificate of Incorporation",
            "Memorandum of Association (MOA)",
            "Articles of Association (AOA)",
            "Certificate of Good Standing",
            "Business Registration Certificate",
            "Trade License",
            "Company Seal Specimen",
            "Registered Office Address",
            "Principal Place of Business",
            "Branch Office Details",
            "Business Nature Description",
            "Industry Classification (ISIC/SIC Code)"
        ]
    },
    "ACCOUNTING_STANDARDS": {
        "name": "Applicable Accounting Standards",
        "description": "Accounting framework and standards applicable to the client",
        "documents": [
            "Applicable Accounting Framework (IFRS/GAAP/Local)",
            "First-Time Adoption Documentation",
            "Accounting Standards Applicability Checklist",
            "Significant Accounting Policies Manual",
            "Revenue Recognition Policy (IFRS 15)",
            "Lease Accounting Policy (IFRS 16)",
            "Financial Instruments Policy (IFRS 9)",
            "Impairment Policy",
            "Depreciation and Amortization Policy",
            "Inventory Valuation Policy",
            "Foreign Currency Policy",
            "Consolidation Policy",
            "Segment Reporting Policy",
            "Chart of Accounts",
            "Accounting Manual"
        ]
    },
    "CLIENT_CONTACTS": {
        "name": "Client Contacts",
        "description": "Key contact persons and communication details",
        "documents": [
            "Primary Contact Person Details",
            "CFO/Finance Director Contact",
            "CEO/Managing Director Contact",
            "Company Secretary Contact",
            "Internal Audit Head Contact",
            "IT Manager Contact",
            "HR Manager Contact",
            "Operations Manager Contact",
            "Legal Counsel Contact",
            "External Advisors Contact List",
            "Board of Directors Contact List",
            "Audit Committee Contact",
            "Communication Protocol Document",
            "Authorized Signatories List"
        ]
    },
    "CDD_KYC": {
        "name": "Customer Due Diligence & KYC",
        "description": "Anti-money laundering and know your customer documentation",
        "documents": [
            "KYC Questionnaire (Completed)",
            "Ultimate Beneficial Owner (UBO) Declaration",
            "UBO Identification Documents",
            "Source of Funds Declaration",
            "Source of Wealth Documentation",
            "PEP (Politically Exposed Persons) Screening",
            "Sanctions Screening Results",
            "Adverse Media Screening",
            "Risk Classification Assessment",
            "Enhanced Due Diligence (if High Risk)",
            "AML Compliance Declaration",
            "Tax Residency Self-Certification (CRS/FATCA)",
            "Business Relationship Purpose Statement",
            "Ongoing Monitoring Notes",
            "Periodic Review Documentation"
        ]
    },
    "SHAREHOLDERS": {
        "name": "Shareholders",
        "description": "Ownership structure and shareholder information",
        "documents": [
            "Share Register",
            "Shareholding Structure Chart",
            "Share Certificates (Copies)",
            "Shareholder Agreements",
            "Voting Rights Summary",
            "Dividend Policy",
            "Historical Dividend Payments",
            "Share Transfer History",
            "Share Capital Changes History",
            "Beneficial Ownership Declaration",
            "Group Structure Diagram",
            "Subsidiary and Associate List",
            "Joint Venture Agreements",
            "Preference Share Terms",
            "Share Option Schemes"
        ]
    },
    "DIRECTORS_EXECUTIVES": {
        "name": "Directors and Executives",
        "description": "Board of directors and executive management information",
        "documents": [
            "Director Register",
            "Director Appointment Letters",
            "Director Identification Documents",
            "Director Disclosure of Interests",
            "Board Composition Summary",
            "Independent Director Declarations",
            "Executive Management Profiles",
            "Employment Contracts (Key Executives)",
            "Remuneration Policy",
            "Board Committee Charters",
            "Audit Committee Terms of Reference",
            "Board Meeting Minutes (Significant)",
            "AGM Minutes",
            "Director Rotation Schedule",
            "Succession Planning Documents"
        ]
    },
    "KEY_SUPPLIERS": {
        "name": "Key Suppliers",
        "description": "Major suppliers and vendor relationships",
        "documents": [
            "Key Supplier List",
            "Major Supply Agreements",
            "Supplier Master Data",
            "Credit Terms with Suppliers",
            "Supplier Concentration Analysis",
            "Single Source Supplier List",
            "Supplier Evaluation Records",
            "Long-term Supply Contracts",
            "Consignment Agreements",
            "Service Level Agreements (SLA)",
            "Vendor Due Diligence Records",
            "Related Party Supplier Agreements",
            "Import Licenses/Permits",
            "Customs Registration"
        ]
    },
    "KEY_RECEIVABLES": {
        "name": "Key Receivables/Customers",
        "description": "Major customers and receivable relationships",
        "documents": [
            "Key Customer List",
            "Major Sales Agreements",
            "Customer Master Data",
            "Credit Terms with Customers",
            "Customer Concentration Analysis",
            "Customer Credit Limits",
            "Credit Insurance Policies",
            "Factoring/Invoice Discounting Agreements",
            "Long-term Sales Contracts",
            "Distribution Agreements",
            "Franchise Agreements",
            "Agency Agreements",
            "Export Licenses/Permits",
            "Customer Due Diligence (for significant customers)"
        ]
    },
    "BANK_ACCOUNTS": {
        "name": "Bank Accounts",
        "description": "Banking relationships and account information",
        "documents": [
            "Bank Account List (All Accounts)",
            "Bank Mandate/Signatory Cards",
            "Account Opening Documents",
            "Bank Facility Letters",
            "Bank Confirmation Templates",
            "Internet Banking Authorization",
            "Bank Reconciliation Procedures",
            "Dormant Account List",
            "Foreign Currency Account Details",
            "Escrow Account Agreements",
            "Cash Pooling Arrangements",
            "Bank Guarantee Documents",
            "Letter of Credit Facilities",
            "Merchant Account Agreements"
        ]
    },
    "LOAN_AGREEMENTS": {
        "name": "Loan Agreements & Borrowings",
        "description": "All borrowing arrangements and debt instruments",
        "documents": [
            "Term Loan Agreements",
            "Overdraft Facility Letters",
            "Working Capital Facility Agreements",
            "Revolving Credit Facility Agreements",
            "Syndicated Loan Agreements",
            "Bond/Debenture Indentures",
            "Subordinated Loan Agreements",
            "Intercompany Loan Agreements",
            "Shareholder Loan Agreements",
            "Security/Collateral Documents",
            "Mortgage Deeds",
            "Pledge Agreements",
            "Guarantee Documents (Given)",
            "Covenant Compliance Summary",
            "Debt Maturity Schedule",
            "Interest Rate Swap Agreements",
            "Finance Lease Agreements"
        ]
    },
    "RELATED_PARTIES": {
        "name": "Related Parties",
        "description": "Related party identification and transaction documentation",
        "documents": [
            "Related Party List",
            "Related Party Relationship Diagram",
            "Management Declaration of Related Parties",
            "Director Conflict of Interest Register",
            "Related Party Transaction Policy",
            "Related Party Transaction Register",
            "Transfer Pricing Documentation",
            "Intercompany Agreements",
            "Management Service Agreements",
            "Royalty/License Agreements (Related)",
            "Loan Agreements (Related)",
            "Lease Agreements (Related)",
            "Arm's Length Assessment Documentation",
            "Related Party Balances Confirmation",
            "Board Approval for RP Transactions"
        ]
    },
    "LEGAL_DOCUMENTS": {
        "name": "Legal Documents",
        "description": "Important legal agreements and documentation",
        "documents": [
            "Operating Licenses",
            "Regulatory Permits",
            "Environmental Permits",
            "Employment Contracts (Standard Template)",
            "Collective Bargaining Agreements",
            "Non-Disclosure Agreements (NDA)",
            "Non-Compete Agreements",
            "Intellectual Property Registrations",
            "Trademark Certificates",
            "Patent Documents",
            "Copyright Registrations",
            "Litigation Register",
            "Pending Claims Summary",
            "Legal Opinions (Significant)",
            "Settlement Agreements",
            "Regulatory Correspondence",
            "Power of Attorney Documents"
        ]
    },
    "CONTRACTS_AGREEMENTS": {
        "name": "Significant Contracts & Agreements",
        "description": "Major contractual arrangements",
        "documents": [
            "Lease Agreements (Property)",
            "Equipment Lease Agreements",
            "Vehicle Lease/Fleet Agreements",
            "IT/Software License Agreements",
            "Outsourcing Agreements",
            "Maintenance Contracts",
            "Construction Contracts",
            "Joint Venture Agreements",
            "Partnership Agreements",
            "Management Agreements",
            "Consultancy Agreements",
            "Insurance Policies (All Types)",
            "Warranty Agreements",
            "Performance Guarantees",
            "Bid Bonds/Tender Guarantees"
        ]
    },
    "TAX_MATTERS": {
        "name": "Tax Matters",
        "description": "Tax registrations and compliance documents",
        "documents": [
            "Tax Identification Number (TIN)",
            "VAT/GST Registration",
            "PAYE/Payroll Tax Registration",
            "Withholding Tax Registration",
            "Tax Clearance Certificates",
            "Tax Assessments (Last 5 Years)",
            "Tax Returns Filed (Summary)",
            "Tax Audit Reports",
            "Tax Disputes/Appeals",
            "Transfer Pricing Master File",
            "Transfer Pricing Local File",
            "Country-by-Country Report (if applicable)",
            "Tax Rulings/Advance Pricing Agreements",
            "Tax Incentive/Exemption Letters",
            "Capital Gains Tax Calculations"
        ]
    },
    "INTERNAL_CONTROLS": {
        "name": "Internal Controls",
        "description": "Documentation of internal control environment",
        "documents": [
            "Internal Control Manual",
            "Internal Control Flowcharts",
            "Segregation of Duties Matrix",
            "Authorization Limits Matrix",
            "IT General Controls Documentation",
            "Access Control Policy",
            "Password Policy",
            "Data Backup Procedures",
            "Business Continuity Plan",
            "Disaster Recovery Plan",
            "Fraud Prevention Policy",
            "Whistleblower Policy",
            "Risk Assessment Matrix",
            "Internal Audit Reports",
            "Control Deficiency Tracking"
        ]
    },
    "PRIOR_AUDITS": {
        "name": "Prior Audit Information",
        "description": "Historical audit information",
        "documents": [
            "Prior Year Audit Reports (Last 5 Years)",
            "Prior Year Financial Statements",
            "Management Letters (Last 5 Years)",
            "Audit Adjustments History",
            "Unadjusted Differences Summary",
            "Prior Year Working Papers Summary",
            "Significant Estimates (Prior Years)",
            "Opening Balance Documentation",
            "Predecessor Auditor Communications",
            "Audit Findings Remediation Status"
        ]
    },
    "GOVERNANCE": {
        "name": "Corporate Governance",
        "description": "Governance structure and policies",
        "documents": [
            "Corporate Governance Policy",
            "Code of Conduct/Ethics",
            "Board Charter",
            "Audit Committee Charter",
            "Risk Committee Charter",
            "Remuneration Committee Charter",
            "Nomination Committee Charter",
            "Related Party Transaction Policy",
            "Insider Trading Policy",
            "Dividend Policy",
            "Stakeholder Communication Policy",
            "Annual Report (Last 3 Years)",
            "Corporate Social Responsibility Policy",
            "Sustainability/ESG Reports"
        ]
    }
}

# =============================================================================
# CLIENT ACCEPTANCE & CONTINUANCE CHECKLIST ITEMS
# =============================================================================

ACCEPTANCE_CHECKLIST_ITEMS = {
    "NEW_CLIENT": [
        {"code": "AC01", "description": "Background check on client and key management completed", "risk_area": "Integrity", "required": True},
        {"code": "AC02", "description": "Independence assessment completed - no conflicts identified", "risk_area": "Independence", "required": True},
        {"code": "AC03", "description": "Anti-money laundering (AML) checks completed", "risk_area": "Compliance", "required": True},
        {"code": "AC04", "description": "Communication with predecessor auditor (if applicable)", "risk_area": "Professional", "required": True},
        {"code": "AC05", "description": "Evaluation of management integrity and competence", "risk_area": "Integrity", "required": True},
        {"code": "AC06", "description": "Assessment of firm's competence for this engagement", "risk_area": "Competence", "required": True},
        {"code": "AC07", "description": "Resources available to perform the engagement", "risk_area": "Resources", "required": True},
        {"code": "AC08", "description": "Engagement risk assessment completed", "risk_area": "Risk", "required": True},
        {"code": "AC09", "description": "Fee estimation and budgeting completed", "risk_area": "Commercial", "required": True},
        {"code": "AC10", "description": "Engagement letter terms agreed", "risk_area": "Professional", "required": True},
        {"code": "AC11", "description": "Know Your Client (KYC) documentation obtained", "risk_area": "Compliance", "required": True},
        {"code": "AC12", "description": "Politically Exposed Persons (PEP) screening completed", "risk_area": "Compliance", "required": True},
        {"code": "AC13", "description": "Sanctions screening completed", "risk_area": "Compliance", "required": True},
        {"code": "AC14", "description": "Industry-specific competence confirmed", "risk_area": "Competence", "required": True},
        {"code": "AC15", "description": "Partner approval obtained", "risk_area": "Approval", "required": True}
    ],
    "CONTINUANCE": [
        {"code": "CC01", "description": "Review of prior year issues and resolution status", "risk_area": "Quality", "required": True},
        {"code": "CC02", "description": "Independence re-confirmed for new period", "risk_area": "Independence", "required": True},
        {"code": "CC03", "description": "Changes in client circumstances evaluated", "risk_area": "Risk", "required": True},
        {"code": "CC04", "description": "Changes in management/ownership evaluated", "risk_area": "Integrity", "required": True},
        {"code": "CC05", "description": "Fee adequacy and collection history reviewed", "risk_area": "Commercial", "required": True},
        {"code": "CC06", "description": "Quality of client relationship assessed", "risk_area": "Relationship", "required": True},
        {"code": "CC07", "description": "Any litigation or disputes with client reviewed", "risk_area": "Risk", "required": True},
        {"code": "CC08", "description": "Significant matters from prior audit considered", "risk_area": "Quality", "required": True},
        {"code": "CC09", "description": "Partner rotation requirements checked", "risk_area": "Independence", "required": True},
        {"code": "CC10", "description": "Continuing competence and resources confirmed", "risk_area": "Resources", "required": True},
        {"code": "CC11", "description": "Updated risk assessment completed", "risk_area": "Risk", "required": True},
        {"code": "CC12", "description": "AML/KYC documentation still valid or updated", "risk_area": "Compliance", "required": True},
        {"code": "CC13", "description": "Engagement terms reviewed and updated if needed", "risk_area": "Professional", "required": True},
        {"code": "CC14", "description": "Manager/Partner approval for continuance", "risk_area": "Approval", "required": True}
    ]
}


# --- 0. AUDIT SECTION MANAGEMENT ---

@router.post("/section", response_model=AuditSectionOut, status_code=status.HTTP_201_CREATED)
def create_audit_section(
    section_data: AuditSectionCreate,
    db: Session = Depends(get_db),
    current_user: User = Depends(has_role(["Partner", "Manager"]))
):
    """
    POST /api/v1/docs/section - Create a new audit section (e.g., Planning, Risk Assessment).
    """
    # Check if section already exists
    existing = db.query(AuditSection).filter(AuditSection.name == section_data.name).first()
    if existing:
        raise HTTPException(status_code=400, detail=f"Section '{section_data.name}' already exists.")
    
    section = AuditSection(**section_data.model_dump())
    db.add(section)
    db.commit()
    db.refresh(section)
    return section

@router.get("/section", response_model=List[AuditSectionOut])
def list_audit_sections(
    db: Session = Depends(get_db),
    current_user: User = Depends(has_role(settings.ROLES))
):
    """
    GET /api/v1/docs/section - Retrieve all audit sections, ordered by display order.
    """
    sections = db.query(AuditSection).order_by(AuditSection.display_order).all()
    return sections

# --- 1. ENGAGEMENT DOCUMENTATION (ISQM 1: Information and Communication) ---

@router.post("/document/upload", response_model=DocumentOut, status_code=status.HTTP_201_CREATED)
def upload_engagement_document(
    doc_data: DocumentUpload,
    db: Session = Depends(get_db),
    current_user: User = Depends(has_role(settings.ROLES))
):
    """
    POST /api/v1/docs/document/upload - Registers an external document (e.g., workpaper, report) to an engagement code.
    If a document with the same filename already exists in the engagement, the old version is marked as superseded.
    Automatically generates a unique reference code: {ENGAGEMENT_ID}-{SEQUENCE}
    The document itself is assumed to be stored in an external system (e.g., S3, Google Drive) referenced by `document_path`.
    """
    # Filter the incoming model dict to only include Document model fields
    doc_dict = doc_data.model_dump()
    doc_dict.pop('document_type', None)
    
    engagement_id = doc_dict.get('engagement_id')
    filename = doc_dict.get('filename')
    
    # Check if a document with the same filename exists in this engagement
    if engagement_id and filename:
        existing_doc = db.query(Document).filter(
            Document.engagement_id == engagement_id,
            Document.filename == filename,
            Document.is_superseded == False
        ).order_by(Document.version.desc()).first()
        
        if existing_doc:
            # Mark the old document as superseded
            existing_doc.is_superseded = True
            db.commit()
            new_version = existing_doc.version + 1
        else:
            new_version = 1
    else:
        new_version = 1
    
    # Create the new document
    db_doc = Document(
        filename=filename,
        engagement_id=engagement_id,
        uploaded_by_id=current_user.id,
        version=new_version
    )
    db.add(db_doc)
    db.flush()  # Flush to get the document ID without committing
    
    # Generate reference code: {ENGAGEMENT_ID}-{DOCUMENT_ID:03d}
    if engagement_id:
        reference_code = f"{engagement_id}-DOC{db_doc.id:03d}"
        db_doc.reference_code = reference_code
    
    db.commit()
    db.refresh(db_doc)
    return db_doc

@router.get("/document/engagement/{code}", response_model=List[DocumentOut])
def get_engagement_documents(
    code: str,
    db: Session = Depends(get_db),
    current_user: User = Depends(has_role(settings.ROLES)),
    include_superseded: bool = False
):
    """
    GET /api/v1/docs/document/engagement/{code} - Retrieves all registered documents for a specific engagement.
    By default, only active (non-superseded) documents are returned.
    Set include_superseded=true to include historical versions.
    """
    query = db.query(Document).filter(Document.engagement_id == code)
    
    if not include_superseded:
        query = query.filter(Document.is_superseded == False)
    
    docs = query.order_by(Document.filename, Document.version.desc()).all()
    return docs

@router.get("/document/{filename}/versions/{engagement_id}", response_model=List[DocumentOut])
def get_document_versions(
    filename: str,
    engagement_id: str,
    db: Session = Depends(get_db),
    current_user: User = Depends(has_role(settings.ROLES))
):
    """
    GET /api/v1/docs/document/{filename}/versions/{engagement_id} - Retrieves all versions of a specific document (including superseded versions).
    Returns versions ordered from newest to oldest.
    """
    docs = db.query(Document).filter(
        Document.filename == filename,
        Document.engagement_id == engagement_id
    ).order_by(Document.version.desc()).all()
    
    if not docs:
        raise HTTPException(status_code=404, detail=f"Document '{filename}' not found in engagement '{engagement_id}'.")
    
    return docs

# --- 1B. DOCUMENT-SECTION LINKING ---

@router.post("/document/{doc_id}/section/{section_id}", status_code=status.HTTP_201_CREATED)
def link_document_to_section(
    doc_id: int,
    section_id: int,
    db: Session = Depends(get_db),
    current_user: User = Depends(has_role(settings.ROLES))
):
    """
    POST /api/v1/docs/document/{doc_id}/section/{section_id} - Link a document to an audit section.
    Allows one document to be referenced in multiple audit sections within the same engagement.
    """
    # Verify document exists
    doc = db.query(Document).filter(Document.id == doc_id).first()
    if not doc:
        raise HTTPException(status_code=404, detail=f"Document {doc_id} not found.")
    
    # Verify section exists
    section = db.query(AuditSection).filter(AuditSection.id == section_id).first()
    if not section:
        raise HTTPException(status_code=404, detail=f"Section {section_id} not found.")
    
    # Check if link already exists
    existing = db.query(DocumentSection).filter(
        DocumentSection.document_id == doc_id,
        DocumentSection.section_id == section_id
    ).first()
    if existing:
        raise HTTPException(status_code=400, detail=f"Document {doc_id} already linked to section {section_id}.")
    
    # Create link
    link = DocumentSection(document_id=doc_id, section_id=section_id)
    db.add(link)
    db.commit()
    db.refresh(link)
    
    return {"message": f"Document '{doc.filename}' linked to section '{section.name}'.", "link_id": link.id}

@router.delete("/document/{doc_id}/section/{section_id}", status_code=status.HTTP_200_OK)
def unlink_document_from_section(
    doc_id: int,
    section_id: int,
    db: Session = Depends(get_db),
    current_user: User = Depends(has_role(settings.ROLES))
):
    """
    DELETE /api/v1/docs/document/{doc_id}/section/{section_id} - Remove document from a section.
    """
    link = db.query(DocumentSection).filter(
        DocumentSection.document_id == doc_id,
        DocumentSection.section_id == section_id
    ).first()
    
    if not link:
        raise HTTPException(status_code=404, detail=f"Document {doc_id} is not linked to section {section_id}.")
    
    doc = db.query(Document).filter(Document.id == doc_id).first()
    section = db.query(AuditSection).filter(AuditSection.id == section_id).first()
    
    db.delete(link)
    db.commit()
    
    return {"message": f"Document '{doc.filename}' unlinked from section '{section.name}'."}

@router.get("/document/{doc_id}/sections", response_model=DocumentWithSections)
def get_document_with_sections(
    doc_id: int,
    db: Session = Depends(get_db),
    current_user: User = Depends(has_role(settings.ROLES))
):
    """
    GET /api/v1/docs/document/{doc_id}/sections - Retrieve a document with all linked sections.
    """
    doc = db.query(Document).filter(Document.id == doc_id).first()
    if not doc:
        raise HTTPException(status_code=404, detail=f"Document {doc_id} not found.")
    
    return doc

@router.get("/section/{section_id}/documents", response_model=List[DocumentWithSections])
def get_documents_by_section(
    section_id: int,
    engagement_id: Optional[str] = None,
    db: Session = Depends(get_db),
    current_user: User = Depends(has_role(settings.ROLES))
):
    """
    GET /api/v1/docs/section/{section_id}/documents - Retrieve all documents linked to a specific section.
    Optionally filter by engagement_id.
    Returns documents with their reference codes for easy identification and cross-referencing.
    """
    section = db.query(AuditSection).filter(AuditSection.id == section_id).first()
    if not section:
        raise HTTPException(status_code=404, detail=f"Section {section_id} not found.")
    
    query = db.query(Document).join(
        DocumentSection, Document.id == DocumentSection.document_id
    ).filter(
        DocumentSection.section_id == section_id,
        Document.is_superseded == False
    )
    
    if engagement_id:
        query = query.filter(Document.engagement_id == engagement_id)
    
    docs = query.order_by(Document.filename).all()
    return docs

@router.get("/engagement/{engagement_id}/documents/with-references")
def get_engagement_documents_with_references(
    engagement_id: str,
    db: Session = Depends(get_db),
    current_user: User = Depends(has_role(settings.ROLES))
):
    """
    GET /api/v1/docs/engagement/{engagement_id}/documents/with-references
    Retrieve all documents for an engagement organized by sections with reference codes.
    Shows the complete document reference structure for cross-referencing and audit trail purposes.
    """
    # Get all sections
    sections = db.query(AuditSection).order_by(AuditSection.display_order).all()
    
    result = {
        "engagement_id": engagement_id,
        "sections": []
    }
    
    for section in sections:
        # Get documents for this section in this engagement
        docs = db.query(Document).join(
            DocumentSection, Document.id == DocumentSection.document_id
        ).filter(
            DocumentSection.section_id == section.id,
            Document.engagement_id == engagement_id,
            Document.is_superseded == False
        ).order_by(Document.filename).all()
        
        section_entry = {
            "section_id": section.id,
            "section_name": section.name,
            "section_description": section.description,
            "document_count": len(docs),
            "documents": [
                {
                    "id": doc.id,
                    "filename": doc.filename,
                    "reference_code": doc.reference_code,
                    "version": doc.version,
                    "upload_date": doc.upload_date.isoformat() if doc.upload_date else None,
                    "uploaded_by_id": doc.uploaded_by_id
                }
                for doc in docs
            ]
        }
        result["sections"].append(section_entry)
    
    return result

# --- 2. QUALITY CHECKLISTS (Audit Performance Handbook: P01, P02, P07, etc.) ---

@router.put("/checklist/complete/{code}")
def complete_checklist_item(
    code: str,
    checklist_update: ChecklistUpdate,
    db: Session = Depends(get_db),
    current_user: User = Depends(has_role(settings.ROLES))
):
    """
    PUT /api/v1/docs/checklist/complete/{code} - Marks a mandatory quality checklist item as complete.
    """
    # In a real system, the checklist item would be fetched/created first.
    # We simulate an update for a known item here.
    item = db.query(ChecklistItem).filter(
        ChecklistItem.engagement_code == code,
        ChecklistItem.item_name == checklist_update.item_name
    ).first()

    if not item:
        # If not found, create it (assuming it's a new item or a predefined template is missing)
        item = ChecklistItem(
            engagement_code=code,
            item_name=checklist_update.item_name
        )
        db.add(item)

    item.is_completed = checklist_update.is_completed
    item.completed_by_user_id = current_user.id
    item.completion_date = datetime.now()
    
    db.commit()
    return {"message": f"Checklist item '{checklist_update.item_name}' for {code} marked as complete by User {current_user.id}."}

# --- 3. KNOWLEDGE BASE SEARCH (Simulated) ---

@router.get("/knowledge/search", response_model=List[str])
def search_knowledge_base(
    query: str,
    db: Session = Depends(get_db),
    current_user: User = Depends(has_role(settings.ROLES))
):
    """
    GET /api/v1/docs/knowledge/search - Simulates a search through the firm's central knowledge repository.
    """
    # Mock return for key topics:
    results = [
        f"Technical Policy: Found 2 results for '{query}' in IFRS 15 Revenue Recognition Guide.",
        f"Template: Found 1 result for '{query}' in FY2025 Audit Strategy Memorandum Template.",
        f"Firm Policy: See 'Tone at the Top' policy for '{query}' guidance."
    ]
    
    return [r for r in results if query.lower() in r.lower() or query.lower() in ["ifrs", "template", "policy"]]


# =============================================================================
# KNOWLEDGE BASE - SECTION GUIDANCE ENDPOINTS
# =============================================================================

@router.get("/knowledge/sections")
def get_all_knowledge_sections(
    current_user: User = Depends(has_role(settings.ROLES))
):
    """
    GET /api/v1/docs/knowledge/sections
    Get list of all available knowledge base sections with summary info.
    This is used to populate navigation and section selectors.
    """
    sections = []
    for section_id, section_data in KNOWLEDGE_BASE.items():
        sections.append({
            "section_id": section_id,
            "section_name": section_data["section_name"],
            "icon": section_data["icon"],
            "summary": section_data["summary"],
            "has_standards_references": len(section_data.get("standards_references", [])) > 0,
            "has_regulatory_references": len(section_data.get("regulatory_references", [])) > 0
        })
    
    return {
        "total_sections": len(sections),
        "sections": sections
    }


@router.get("/knowledge/section/{section_id}")
def get_knowledge_section_guidance(
    section_id: str,
    current_user: User = Depends(has_role(settings.ROLES))
):
    """
    GET /api/v1/docs/knowledge/section/{section_id}
    Get detailed guidance for a specific section.
    Returns comprehensive information including what to do, standards references, and best practices.
    
    This is triggered when clicking the information icon (ℹ️) on any section.
    """
    if section_id not in KNOWLEDGE_BASE:
        raise HTTPException(
            status_code=404,
            detail=f"Knowledge section '{section_id}' not found. Available sections: {list(KNOWLEDGE_BASE.keys())}"
        )
    
    section = KNOWLEDGE_BASE[section_id]
    
    return {
        "section_id": section_id,
        "section_name": section["section_name"],
        "icon": section["icon"],
        "summary": section["summary"],
        "detailed_guidance": section["detailed_guidance"],
        "what_to_do": section["what_to_do"],
        "standards_references": section.get("standards_references", []),
        "regulatory_references": section.get("regulatory_references", []),
        "best_practices": section.get("best_practices", []),
        "common_pitfalls": section.get("common_pitfalls", [])
    }


@router.get("/knowledge/section/{section_id}/quick-info")
def get_section_quick_info(
    section_id: str,
    current_user: User = Depends(has_role(settings.ROLES))
):
    """
    GET /api/v1/docs/knowledge/section/{section_id}/quick-info
    Get quick tooltip information for a section (shown on hover over info icon).
    Returns only essential information for quick reference.
    """
    if section_id not in KNOWLEDGE_BASE:
        raise HTTPException(
            status_code=404,
            detail=f"Knowledge section '{section_id}' not found"
        )
    
    section = KNOWLEDGE_BASE[section_id]
    
    # Extract first 3 what-to-do items for quick view
    quick_tasks = section["what_to_do"][:3] if section.get("what_to_do") else []
    
    # Extract key standards
    key_standards = []
    for ref in section.get("standards_references", [])[:3]:
        key_standards.append(f"{ref['standard']} {ref['number']}: {ref['title']}")
    
    return {
        "section_id": section_id,
        "section_name": section["section_name"],
        "icon": section["icon"],
        "summary": section["summary"],
        "quick_tasks": quick_tasks,
        "key_standards": key_standards,
        "click_for_more": True
    }


@router.get("/knowledge/standards")
def get_all_standards_references(
    current_user: User = Depends(has_role(settings.ROLES))
):
    """
    GET /api/v1/docs/knowledge/standards
    Get all professional standards and regulatory body references.
    """
    return {
        "standards_bodies": STANDARDS_REFERENCES,
        "categories": {
            "auditing_standards": ["ISA", "ISQM", "ISRE", "ISAE", "ISRS"],
            "accounting_standards": ["IFRS", "IPSAS", "IAS"],
            "ethics_standards": ["IESBA", "IFAC"],
            "tanzania_regulators": ["TRA", "BRELA", "NBAA", "BOT", "CMSA", "TIRA"],
            "aml_cft": ["FIU", "FATF"]
        }
    }


@router.get("/knowledge/standards/{standard_code}")
def get_standard_details(
    standard_code: str,
    current_user: User = Depends(has_role(settings.ROLES))
):
    """
    GET /api/v1/docs/knowledge/standards/{standard_code}
    Get detailed information about a specific standard or regulatory body.
    """
    standard_code_upper = standard_code.upper()
    
    if standard_code_upper not in STANDARDS_REFERENCES:
        raise HTTPException(
            status_code=404,
            detail=f"Standard '{standard_code}' not found. Available: {list(STANDARDS_REFERENCES.keys())}"
        )
    
    standard = STANDARDS_REFERENCES[standard_code_upper]
    
    # Find all sections that reference this standard
    related_sections = []
    for section_id, section_data in KNOWLEDGE_BASE.items():
        for ref in section_data.get("standards_references", []):
            if ref["standard"].upper() == standard_code_upper:
                related_sections.append({
                    "section_id": section_id,
                    "section_name": section_data["section_name"],
                    "reference": f"{ref['standard']} {ref['number']}: {ref['title']}"
                })
        for ref in section_data.get("regulatory_references", []):
            if ref["body"].upper() == standard_code_upper:
                related_sections.append({
                    "section_id": section_id,
                    "section_name": section_data["section_name"],
                    "reference": ref["description"]
                })
    
    return {
        "code": standard_code_upper,
        "name": standard["name"],
        "organization": standard["organization"],
        "description": standard["description"],
        "base_url": standard["base_url"],
        "related_sections": related_sections
    }


@router.get("/knowledge/permanent-file/{category_code}")
def get_permanent_file_category_guidance(
    category_code: str,
    current_user: User = Depends(has_role(settings.ROLES))
):
    """
    GET /api/v1/docs/knowledge/permanent-file/{category_code}
    Get guidance for a specific permanent file category.
    Maps permanent file categories to relevant knowledge base sections.
    """
    category_code_upper = category_code.upper()
    
    if category_code_upper not in PERMANENT_FILE_CATEGORIES:
        raise HTTPException(
            status_code=404,
            detail=f"Category '{category_code}' not found. Available: {list(PERMANENT_FILE_CATEGORIES.keys())}"
        )
    
    category = PERMANENT_FILE_CATEGORIES[category_code_upper]
    
    # Map categories to knowledge base sections
    category_to_kb_mapping = {
        "COMPANY_DETAILS": "PF_COMPANY_DETAILS",
        "CDD_KYC": "PF_CDD_KYC",
        "RELATED_PARTIES": "PF_RELATED_PARTIES",
        "ACCOUNTING_STANDARDS": "PF_ACCOUNTING_STANDARDS",
        "TAX_MATTERS": "PF_TAX_MATTERS",
        "BANK_ACCOUNTS": "PF_BANK_ACCOUNTS",
        "LOAN_AGREEMENTS": "PF_LOAN_AGREEMENTS",
        "INTERNAL_CONTROLS": "INTERNAL_CONTROLS"
    }
    
    kb_section_id = category_to_kb_mapping.get(category_code_upper)
    kb_guidance = None
    
    if kb_section_id and kb_section_id in KNOWLEDGE_BASE:
        kb_section = KNOWLEDGE_BASE[kb_section_id]
        kb_guidance = {
            "section_id": kb_section_id,
            "section_name": kb_section["section_name"],
            "detailed_guidance": kb_section["detailed_guidance"],
            "what_to_do": kb_section["what_to_do"],
            "standards_references": kb_section.get("standards_references", []),
            "regulatory_references": kb_section.get("regulatory_references", []),
            "best_practices": kb_section.get("best_practices", []),
            "common_pitfalls": kb_section.get("common_pitfalls", [])
        }
    
    return {
        "category_code": category_code_upper,
        "category_name": category["name"],
        "category_description": category["description"],
        "expected_documents": category["documents"],
        "document_count": len(category["documents"]),
        "knowledge_guidance": kb_guidance
    }


@router.get("/knowledge/audit-phase/{phase}")
def get_audit_phase_guidance(
    phase: str,
    current_user: User = Depends(has_role(settings.ROLES))
):
    """
    GET /api/v1/docs/knowledge/audit-phase/{phase}
    Get comprehensive guidance for a specific audit phase.
    
    Available phases: PLANNING, RISK_ASSESSMENT, INTERNAL_CONTROLS, SUBSTANTIVE_TESTING, COMPLETION
    """
    phase_upper = phase.upper()
    
    if phase_upper not in KNOWLEDGE_BASE:
        available_phases = [k for k in KNOWLEDGE_BASE.keys() if not k.startswith("PF_") and not k.startswith("AC_")]
        raise HTTPException(
            status_code=404,
            detail=f"Audit phase '{phase}' not found. Available phases: {available_phases}"
        )
    
    section = KNOWLEDGE_BASE[phase_upper]
    
    return {
        "phase": phase_upper,
        "phase_name": section["section_name"],
        "icon": section["icon"],
        "summary": section["summary"],
        "detailed_guidance": section["detailed_guidance"],
        "what_to_do": section["what_to_do"],
        "standards_references": section.get("standards_references", []),
        "regulatory_references": section.get("regulatory_references", []),
        "best_practices": section.get("best_practices", []),
        "common_pitfalls": section.get("common_pitfalls", [])
    }


@router.get("/knowledge/acceptance/{check_type}")
def get_acceptance_check_guidance(
    check_type: str,
    current_user: User = Depends(has_role(settings.ROLES))
):
    """
    GET /api/v1/docs/knowledge/acceptance/{check_type}
    Get guidance for acceptance/continuance checks.
    
    Available types: INDEPENDENCE, RISK_ASSESSMENT
    """
    section_id = f"AC_{check_type.upper()}"
    
    if section_id not in KNOWLEDGE_BASE:
        available = [k.replace("AC_", "") for k in KNOWLEDGE_BASE.keys() if k.startswith("AC_")]
        raise HTTPException(
            status_code=404,
            detail=f"Acceptance check type '{check_type}' not found. Available: {available}"
        )
    
    section = KNOWLEDGE_BASE[section_id]
    
    return {
        "check_type": check_type.upper(),
        "check_name": section["section_name"],
        "icon": section["icon"],
        "summary": section["summary"],
        "detailed_guidance": section["detailed_guidance"],
        "what_to_do": section["what_to_do"],
        "standards_references": section.get("standards_references", []),
        "regulatory_references": section.get("regulatory_references", []),
        "best_practices": section.get("best_practices", []),
        "common_pitfalls": section.get("common_pitfalls", [])
    }


@router.get("/knowledge/search-all")
def search_knowledge_base_comprehensive(
    query: str,
    current_user: User = Depends(has_role(settings.ROLES))
):
    """
    GET /api/v1/docs/knowledge/search-all
    Comprehensive search across all knowledge base content.
    Searches section names, summaries, guidance text, and standards references.
    """
    query_lower = query.lower()
    results = {
        "sections": [],
        "standards": [],
        "regulatory_bodies": [],
        "what_to_do_items": []
    }
    
    # Search knowledge base sections
    for section_id, section in KNOWLEDGE_BASE.items():
        match_score = 0
        match_locations = []
        
        if query_lower in section["section_name"].lower():
            match_score += 10
            match_locations.append("section_name")
        
        if query_lower in section["summary"].lower():
            match_score += 5
            match_locations.append("summary")
        
        if query_lower in section["detailed_guidance"].lower():
            match_score += 3
            match_locations.append("detailed_guidance")
        
        for item in section.get("what_to_do", []):
            if query_lower in item.lower():
                match_score += 2
                results["what_to_do_items"].append({
                    "section_id": section_id,
                    "section_name": section["section_name"],
                    "item": item
                })
        
        if match_score > 0:
            results["sections"].append({
                "section_id": section_id,
                "section_name": section["section_name"],
                "icon": section["icon"],
                "summary": section["summary"],
                "match_score": match_score,
                "match_locations": match_locations
            })
    
    # Search standards references
    for code, standard in STANDARDS_REFERENCES.items():
        if (query_lower in code.lower() or 
            query_lower in standard["name"].lower() or 
            query_lower in standard["description"].lower()):
            results["standards"].append({
                "code": code,
                "name": standard["name"],
                "organization": standard["organization"],
                "url": standard["base_url"]
            })
    
    # Sort sections by match score
    results["sections"].sort(key=lambda x: x["match_score"], reverse=True)
    
    return {
        "query": query,
        "total_results": (
            len(results["sections"]) + 
            len(results["standards"]) + 
            len(results["what_to_do_items"])
        ),
        "results": results
    }


# api/docs.py - Document & Knowledge Management Module Update

from fastapi.responses import StreamingResponse # Required for serving files
from fastapi import File, UploadFile, Depends, HTTPException, status
# ... (other imports) ...

# ... (Existing router setup and file management endpoints) ...


@router.get("/document/{doc_id}/download_file")
def download_document_file(
    doc_id: int,
    db: Session = Depends(get_db),
    current_user: User = Depends(has_role(settings.ROLES))
):
    """
    GET /api/v1/docs/document/{doc_id}/download_file
    Retrieves the raw file content for mobile client offline caching.
    """
    doc = db.query(Document).filter(Document.id == doc_id).first()
    if not doc:
        raise HTTPException(status_code=404, detail="Document not found.")
    
    # 1. SECURITY CHECK: Ensure user has permission to view this document
    #    (e.g., linked to an engagement they are assigned to)
    # if not check_document_access(current_user, doc):
    #     raise HTTPException(status_code=403, detail="Not authorized to download this file.")
        
    # 2. SIMULATION: In a real system, you would retrieve the file stream from storage (S3/Drive)
    
    # **Simulating File Stream Response:**
    file_content = f"Placeholder content for Document ID: {doc_id}, Version: {doc.file_version_hash}"
    
    return StreamingResponse(
        content=iter([file_content.encode('utf-8')]),
        media_type=doc.file_mime_type, # Use the actual MIME type
        headers={
            "Content-Disposition": f"attachment; filename={doc.filename}",
            # Include the hash for the mobile client to verify the download
            "X-File-Version-Hash": doc.file_version_hash 
        }
    )

@router.get("/document/{doc_id}/version_info", response_model=DocumentDownloadOut)
def get_document_version_info(doc_id: int, db: Session = Depends(get_db)):
    """
    GET /api/v1/docs/document/{doc_id}/version_info
    Allows mobile clients to quickly check the current version hash before downloading.
    """
    doc = db.query(Document).filter(Document.id == doc_id).first()
    if not doc:
        raise HTTPException(status_code=404, detail="Document not found.")
        
    return {
        "document_id": doc.id,
        "file_version_hash": doc.file_version_hash,
        "file_name": doc.filename,
        "mime_type": doc.file_mime_type,
    }

# api/docs.py - New Generative AI Endpoint

# ... (Existing imports and router setup) ...

@router.post("/document/{doc_id}/summarize")
def generate_document_summary(
    doc_id: int,
    db: Session = Depends(get_db),
    current_user: User = Depends(has_role(settings.ROLES))
):
    """
    POST /api/v1/docs/document/{doc_id}/summarize
    Uses Generative AI (LLM) to create an executive summary of the document content.
    (Generative AI for Knowledge and Compliance)
    """
    doc = db.query(Document).filter(Document.id == doc_id).first()
    if not doc:
        raise HTTPException(status_code=404, detail="Document not found.")

    # --- LLM Integration Placeholder ---
    # In a real system: Retrieve file content and send it to an LLM (e.g., Gemini) for summarization.
    # --- Simulation ---
    if doc.file_name.endswith(".pdf"):
        summary_text = (
            f"**Auto-Generated Executive Summary for {doc.file_name}:**\n\n"
            "The system identified the document as the final Audit Report. Key findings include: "
            "Minimal control deficiencies noted. The firm's predictive risk model assigned a **High Risk** "
            "rating to this client for the next cycle. The document is ready for archival (C07)."
        )
    else:
        summary_text = f"**Auto-Generated Summary for {doc.file_name}:** Content appears to be a spreadsheet or checklist. No material items requiring executive synthesis."

    return {
        "document_id": doc_id,
        "summary": summary_text,
        "model_used": "Gemini-Pro-vX.Y",
        "generated_at": datetime.now().isoformat()
    }


# =============================================================================
# PERMANENT AUDIT FILE MANAGEMENT
# =============================================================================

@router.post("/permanent-file/{client_id}", status_code=status.HTTP_201_CREATED)
def create_permanent_audit_file(
    client_id: int,
    db: Session = Depends(get_db),
    current_user: User = Depends(has_role(["Admin", "Partner", "Manager"]))
):
    """
    Create a Permanent Audit File structure for a client.
    This creates the master file with all standard categories.
    """
    # Validate client
    client = db.query(Client).filter(Client.id == client_id).first()
    if not client:
        raise HTTPException(status_code=404, detail="Client not found")
    
    # Check if permanent file already exists
    existing = db.query(PermanentAuditFile).filter(
        PermanentAuditFile.client_id == client_id
    ).first()
    
    if existing:
        raise HTTPException(
            status_code=400,
            detail="Permanent Audit File already exists for this client"
        )
    
    # Create the permanent file
    perm_file = PermanentAuditFile(
        client_id=client_id,
        file_reference=f"PAF-{client.unique_client_code or client_id}",
        created_by_user_id=current_user.id,
        created_date=datetime.now(),
        last_reviewed_date=None,
        next_review_date=datetime.now().replace(year=datetime.now().year + 1),
        status="Active"
    )
    
    db.add(perm_file)
    db.commit()
    db.refresh(perm_file)
    
    return {
        "message": "Permanent Audit File created successfully",
        "permanent_file_id": perm_file.id,
        "file_reference": perm_file.file_reference,
        "client_id": client_id,
        "client_name": client.name,
        "categories_available": list(PERMANENT_FILE_CATEGORIES.keys())
    }


@router.get("/permanent-file/{client_id}")
def get_permanent_audit_file(
    client_id: int,
    db: Session = Depends(get_db),
    current_user: User = Depends(has_role(["Admin", "Partner", "Manager", "Senior Associate", "Associate"]))
):
    """
    Get the Permanent Audit File for a client with all documents organized by category.
    """
    perm_file = db.query(PermanentAuditFile).filter(
        PermanentAuditFile.client_id == client_id
    ).first()
    
    if not perm_file:
        raise HTTPException(
            status_code=404,
            detail="Permanent Audit File not found for this client"
        )
    
    # Get all documents in the permanent file
    documents = db.query(PermanentFileDocument).filter(
        PermanentFileDocument.permanent_file_id == perm_file.id
    ).all()
    
    # Organize by category
    docs_by_category = {cat: [] for cat in PERMANENT_FILE_CATEGORIES.keys()}
    
    for doc in documents:
        if doc.category in docs_by_category:
            docs_by_category[doc.category].append({
                "id": doc.id,
                "document_name": doc.document_name,
                "document_type": doc.document_type,
                "file_path": doc.file_path,
                "upload_date": doc.upload_date,
                "effective_date": doc.effective_date,
                "expiry_date": doc.expiry_date,
                "is_current": doc.is_current,
                "version": doc.version,
                "notes": doc.notes
            })
    
    # Get client info
    client = db.query(Client).filter(Client.id == client_id).first()
    
    return {
        "permanent_file": {
            "id": perm_file.id,
            "file_reference": perm_file.file_reference,
            "client_id": client_id,
            "client_name": client.name if client else "Unknown",
            "status": perm_file.status,
            "created_date": perm_file.created_date,
            "last_reviewed_date": perm_file.last_reviewed_date,
            "next_review_date": perm_file.next_review_date
        },
        "categories": [
            {
                "code": cat_code,
                "name": cat_info["name"],
                "description": cat_info["description"],
                "expected_documents": cat_info["documents"],
                "uploaded_documents": docs_by_category.get(cat_code, []),
                "completeness": f"{len(docs_by_category.get(cat_code, []))}/{len(cat_info['documents'])}"
            }
            for cat_code, cat_info in PERMANENT_FILE_CATEGORIES.items()
        ],
        "summary": {
            "total_documents": len(documents),
            "categories_with_documents": sum(1 for cat in docs_by_category.values() if cat),
            "total_categories": len(PERMANENT_FILE_CATEGORIES)
        }
    }


@router.post("/permanent-file/{client_id}/document", status_code=status.HTTP_201_CREATED)
def add_document_to_permanent_file(
    client_id: int,
    category: str,
    document_name: str,
    document_type: str,
    file_path: Optional[str] = None,
    effective_date: Optional[date] = None,
    expiry_date: Optional[date] = None,
    notes: Optional[str] = None,
    db: Session = Depends(get_db),
    current_user: User = Depends(has_role(["Admin", "Partner", "Manager", "Senior Associate"]))
):
    """
    Add a document to the client's Permanent Audit File.
    """
    # Get permanent file
    perm_file = db.query(PermanentAuditFile).filter(
        PermanentAuditFile.client_id == client_id
    ).first()
    
    if not perm_file:
        raise HTTPException(
            status_code=404,
            detail="Permanent Audit File not found. Create one first."
        )
    
    # Validate category
    if category not in PERMANENT_FILE_CATEGORIES:
        raise HTTPException(
            status_code=400,
            detail=f"Invalid category. Valid categories: {list(PERMANENT_FILE_CATEGORIES.keys())}"
        )
    
    # Check for existing current version of same document type
    existing = db.query(PermanentFileDocument).filter(
        PermanentFileDocument.permanent_file_id == perm_file.id,
        PermanentFileDocument.category == category,
        PermanentFileDocument.document_type == document_type,
        PermanentFileDocument.is_current == True
    ).first()
    
    # Mark existing as superseded if found
    new_version = 1
    if existing:
        existing.is_current = False
        existing.superseded_date = datetime.now()
        existing.superseded_by_user_id = current_user.id
        new_version = (existing.version or 1) + 1
    
    # Create new document entry
    doc = PermanentFileDocument(
        permanent_file_id=perm_file.id,
        category=category,
        document_name=document_name,
        document_type=document_type,
        file_path=file_path,
        effective_date=effective_date,
        expiry_date=expiry_date,
        notes=notes,
        version=new_version,
        is_current=True,
        uploaded_by_user_id=current_user.id,
        upload_date=datetime.now()
    )
    
    db.add(doc)
    db.commit()
    db.refresh(doc)
    
    return {
        "message": "Document added to Permanent Audit File",
        "document_id": doc.id,
        "category": category,
        "document_name": document_name,
        "version": new_version,
        "superseded_previous": existing is not None
    }


@router.get("/permanent-file/categories")
def get_permanent_file_categories(
    current_user: User = Depends(has_role(["Admin", "Partner", "Manager", "Senior Associate", "Associate"]))
):
    """Get all Permanent Audit File categories and expected documents."""
    return {
        "categories": [
            {
                "code": code,
                "name": info["name"],
                "description": info["description"],
                "expected_documents": info["documents"]
            }
            for code, info in PERMANENT_FILE_CATEGORIES.items()
        ]
    }


@router.put("/permanent-file/{client_id}/review")
def mark_permanent_file_reviewed(
    client_id: int,
    review_notes: Optional[str] = None,
    db: Session = Depends(get_db),
    current_user: User = Depends(has_role(["Admin", "Partner", "Manager"]))
):
    """Mark the Permanent Audit File as reviewed (annual review requirement)."""
    perm_file = db.query(PermanentAuditFile).filter(
        PermanentAuditFile.client_id == client_id
    ).first()
    
    if not perm_file:
        raise HTTPException(status_code=404, detail="Permanent Audit File not found")
    
    perm_file.last_reviewed_date = datetime.now()
    perm_file.last_reviewed_by_user_id = current_user.id
    perm_file.next_review_date = datetime.now().replace(year=datetime.now().year + 1)
    perm_file.review_notes = review_notes
    
    db.commit()
    
    return {
        "message": "Permanent Audit File review recorded",
        "client_id": client_id,
        "reviewed_date": perm_file.last_reviewed_date,
        "next_review_date": perm_file.next_review_date
    }


# =============================================================================
# CLIENT ACCEPTANCE & CONTINUANCE MANAGEMENT
# =============================================================================

@router.post("/acceptance-continuance/{client_id}", status_code=status.HTTP_201_CREATED)
def create_acceptance_continuance_assessment(
    client_id: int,
    assessment_type: str,
    engagement_period: str,
    db: Session = Depends(get_db),
    current_user: User = Depends(has_role(["Admin", "Partner", "Manager"]))
):
    """
    Initiate a Client Acceptance (new client) or Continuance (existing client) assessment.
    This creates the checklist for the specified assessment type.
    
    assessment_type: "NEW_CLIENT" or "CONTINUANCE"
    engagement_period: e.g., "2025" or "FY2025"
    """
    # Validate client
    client = db.query(Client).filter(Client.id == client_id).first()
    if not client:
        raise HTTPException(status_code=404, detail="Client not found")
    
    # Validate assessment type
    if assessment_type not in ["NEW_CLIENT", "CONTINUANCE"]:
        raise HTTPException(
            status_code=400,
            detail="assessment_type must be 'NEW_CLIENT' or 'CONTINUANCE'"
        )
    
    # Check for existing incomplete assessment for same period
    existing = db.query(ClientAcceptanceContinuance).filter(
        ClientAcceptanceContinuance.client_id == client_id,
        ClientAcceptanceContinuance.engagement_period == engagement_period,
        ClientAcceptanceContinuance.status != "Completed"
    ).first()
    
    if existing:
        raise HTTPException(
            status_code=400,
            detail=f"An incomplete assessment already exists for period {engagement_period}"
        )
    
    # Create assessment record
    assessment = ClientAcceptanceContinuance(
        client_id=client_id,
        assessment_type=assessment_type,
        engagement_period=engagement_period,
        status="In Progress",
        initiated_date=datetime.now(),
        initiated_by_user_id=current_user.id,
        risk_rating=None,
        overall_conclusion=None
    )
    
    db.add(assessment)
    db.commit()
    db.refresh(assessment)
    
    # Create checklist items based on assessment type
    checklist_items = ACCEPTANCE_CHECKLIST_ITEMS.get(assessment_type, [])
    
    for item in checklist_items:
        checklist_entry = AcceptanceContinuanceChecklist(
            assessment_id=assessment.id,
            item_code=item["code"],
            item_description=item["description"],
            risk_area=item["risk_area"],
            is_required=item["required"],
            is_completed=False,
            completed_by_user_id=None,
            completion_date=None,
            finding=None,
            evidence_reference=None
        )
        db.add(checklist_entry)
    
    db.commit()
    
    return {
        "message": f"Client {assessment_type.replace('_', ' ').title()} assessment initiated",
        "assessment_id": assessment.id,
        "client_id": client_id,
        "client_name": client.name,
        "assessment_type": assessment_type,
        "engagement_period": engagement_period,
        "checklist_items_created": len(checklist_items)
    }


@router.get("/acceptance-continuance/{client_id}")
def get_acceptance_continuance_assessments(
    client_id: int,
    include_completed: bool = False,
    db: Session = Depends(get_db),
    current_user: User = Depends(has_role(["Admin", "Partner", "Manager", "Senior Associate"]))
):
    """Get all acceptance/continuance assessments for a client."""
    query = db.query(ClientAcceptanceContinuance).filter(
        ClientAcceptanceContinuance.client_id == client_id
    )
    
    if not include_completed:
        query = query.filter(ClientAcceptanceContinuance.status != "Completed")
    
    assessments = query.order_by(ClientAcceptanceContinuance.initiated_date.desc()).all()
    
    result = []
    for a in assessments:
        # Get checklist completion status
        checklist = db.query(AcceptanceContinuanceChecklist).filter(
            AcceptanceContinuanceChecklist.assessment_id == a.id
        ).all()
        
        completed_count = sum(1 for c in checklist if c.is_completed)
        required_count = sum(1 for c in checklist if c.is_required)
        required_completed = sum(1 for c in checklist if c.is_required and c.is_completed)
        
        result.append({
            "id": a.id,
            "assessment_type": a.assessment_type,
            "engagement_period": a.engagement_period,
            "status": a.status,
            "initiated_date": a.initiated_date,
            "risk_rating": a.risk_rating,
            "overall_conclusion": a.overall_conclusion,
            "checklist_progress": {
                "total_items": len(checklist),
                "completed": completed_count,
                "required_items": required_count,
                "required_completed": required_completed,
                "percentage_complete": round(completed_count / len(checklist) * 100, 1) if checklist else 0
            },
            "approved_date": a.approved_date,
            "approved_by_user_id": a.approved_by_user_id
        })
    
    return result


@router.get("/acceptance-continuance/{assessment_id}/checklist")
def get_acceptance_continuance_checklist(
    assessment_id: int,
    db: Session = Depends(get_db),
    current_user: User = Depends(has_role(["Admin", "Partner", "Manager", "Senior Associate"]))
):
    """Get the detailed checklist for an acceptance/continuance assessment."""
    assessment = db.query(ClientAcceptanceContinuance).filter(
        ClientAcceptanceContinuance.id == assessment_id
    ).first()
    
    if not assessment:
        raise HTTPException(status_code=404, detail="Assessment not found")
    
    checklist = db.query(AcceptanceContinuanceChecklist).filter(
        AcceptanceContinuanceChecklist.assessment_id == assessment_id
    ).order_by(AcceptanceContinuanceChecklist.item_code).all()
    
    # Get client info
    client = db.query(Client).filter(Client.id == assessment.client_id).first()
    
    # Group by risk area
    by_risk_area = {}
    for item in checklist:
        if item.risk_area not in by_risk_area:
            by_risk_area[item.risk_area] = []
        by_risk_area[item.risk_area].append({
            "id": item.id,
            "item_code": item.item_code,
            "description": item.item_description,
            "is_required": item.is_required,
            "is_completed": item.is_completed,
            "completion_date": item.completion_date,
            "finding": item.finding,
            "evidence_reference": item.evidence_reference,
            "exception_noted": item.exception_noted,
            "exception_explanation": item.exception_explanation
        })
    
    return {
        "assessment": {
            "id": assessment.id,
            "client_id": assessment.client_id,
            "client_name": client.name if client else "Unknown",
            "assessment_type": assessment.assessment_type,
            "engagement_period": assessment.engagement_period,
            "status": assessment.status,
            "risk_rating": assessment.risk_rating
        },
        "checklist_by_risk_area": by_risk_area,
        "all_items": [
            {
                "id": item.id,
                "item_code": item.item_code,
                "description": item.item_description,
                "risk_area": item.risk_area,
                "is_required": item.is_required,
                "is_completed": item.is_completed,
                "completion_date": item.completion_date,
                "finding": item.finding,
                "evidence_reference": item.evidence_reference
            }
            for item in checklist
        ]
    }


@router.put("/acceptance-continuance/checklist/{item_id}")
def update_checklist_item(
    item_id: int,
    is_completed: bool,
    finding: Optional[str] = None,
    evidence_reference: Optional[str] = None,
    exception_noted: bool = False,
    exception_explanation: Optional[str] = None,
    db: Session = Depends(get_db),
    current_user: User = Depends(has_role(["Admin", "Partner", "Manager", "Senior Associate"]))
):
    """Update a checklist item with completion status and findings."""
    item = db.query(AcceptanceContinuanceChecklist).filter(
        AcceptanceContinuanceChecklist.id == item_id
    ).first()
    
    if not item:
        raise HTTPException(status_code=404, detail="Checklist item not found")
    
    # Get assessment to check it's not already completed
    assessment = db.query(ClientAcceptanceContinuance).filter(
        ClientAcceptanceContinuance.id == item.assessment_id
    ).first()
    
    if assessment and assessment.status == "Completed":
        raise HTTPException(
            status_code=400,
            detail="Cannot modify checklist - assessment is already completed"
        )
    
    item.is_completed = is_completed
    item.finding = finding
    item.evidence_reference = evidence_reference
    item.exception_noted = exception_noted
    item.exception_explanation = exception_explanation
    
    if is_completed:
        item.completed_by_user_id = current_user.id
        item.completion_date = datetime.now()
    else:
        item.completed_by_user_id = None
        item.completion_date = None
    
    db.commit()
    
    return {
        "message": "Checklist item updated",
        "item_id": item_id,
        "item_code": item.item_code,
        "is_completed": is_completed
    }


@router.put("/acceptance-continuance/{assessment_id}/complete")
def complete_acceptance_continuance(
    assessment_id: int,
    risk_rating: str,
    overall_conclusion: str,
    decision: str,
    decision_notes: Optional[str] = None,
    db: Session = Depends(get_db),
    current_user: User = Depends(has_role(["Partner"]))
):
    """
    Complete and approve a client acceptance/continuance assessment.
    Only Partners can approve.
    
    risk_rating: "Low", "Medium", "High", "Very High"
    decision: "Accept", "Accept with Conditions", "Decline", "Discontinue"
    """
    assessment = db.query(ClientAcceptanceContinuance).filter(
        ClientAcceptanceContinuance.id == assessment_id
    ).first()
    
    if not assessment:
        raise HTTPException(status_code=404, detail="Assessment not found")
    
    if assessment.status == "Completed":
        raise HTTPException(status_code=400, detail="Assessment is already completed")
    
    # Validate risk rating
    if risk_rating not in ["Low", "Medium", "High", "Very High"]:
        raise HTTPException(status_code=400, detail="Invalid risk rating")
    
    # Validate decision
    valid_decisions = ["Accept", "Accept with Conditions", "Decline", "Discontinue"]
    if decision not in valid_decisions:
        raise HTTPException(
            status_code=400,
            detail=f"Invalid decision. Valid options: {valid_decisions}"
        )
    
    # Check all required items are completed
    required_incomplete = db.query(AcceptanceContinuanceChecklist).filter(
        AcceptanceContinuanceChecklist.assessment_id == assessment_id,
        AcceptanceContinuanceChecklist.is_required == True,
        AcceptanceContinuanceChecklist.is_completed == False
    ).count()
    
    if required_incomplete > 0:
        raise HTTPException(
            status_code=400,
            detail=f"{required_incomplete} required checklist items are not completed"
        )
    
    # Update assessment
    assessment.status = "Completed"
    assessment.risk_rating = risk_rating
    assessment.overall_conclusion = overall_conclusion
    assessment.decision = decision
    assessment.decision_notes = decision_notes
    assessment.approved_date = datetime.now()
    assessment.approved_by_user_id = current_user.id
    
    # Update client risk score if applicable
    client = db.query(Client).filter(Client.id == assessment.client_id).first()
    if client:
        risk_scores = {"Low": 1.0, "Medium": 2.0, "High": 3.0, "Very High": 4.0}
        client.risk_assessment_score = risk_scores.get(risk_rating, 2.0)
    
    db.commit()
    
    return {
        "message": "Acceptance/Continuance assessment completed",
        "assessment_id": assessment_id,
        "client_id": assessment.client_id,
        "risk_rating": risk_rating,
        "decision": decision,
        "approved_by": current_user.id,
        "approved_date": assessment.approved_date
    }


@router.get("/acceptance-continuance/checklist-templates")
def get_checklist_templates(
    current_user: User = Depends(has_role(["Admin", "Partner", "Manager", "Senior Associate"]))
):
    """Get the standard checklist templates for new client acceptance and continuance."""
    return {
        "new_client_checklist": [
            {
                "code": item["code"],
                "description": item["description"],
                "risk_area": item["risk_area"],
                "required": item["required"]
            }
            for item in ACCEPTANCE_CHECKLIST_ITEMS["NEW_CLIENT"]
        ],
        "continuance_checklist": [
            {
                "code": item["code"],
                "description": item["description"],
                "risk_area": item["risk_area"],
                "required": item["required"]
            }
            for item in ACCEPTANCE_CHECKLIST_ITEMS["CONTINUANCE"]
        ]
    }


@router.get("/acceptance-continuance/pending-reviews")
def get_pending_acceptance_reviews(
    db: Session = Depends(get_db),
    current_user: User = Depends(has_role(["Admin", "Partner", "Manager"]))
):
    """Get all pending acceptance/continuance assessments requiring attention."""
    pending = db.query(ClientAcceptanceContinuance).filter(
        ClientAcceptanceContinuance.status == "In Progress"
    ).all()
    
    result = []
    for a in pending:
        client = db.query(Client).filter(Client.id == a.client_id).first()
        
        checklist = db.query(AcceptanceContinuanceChecklist).filter(
            AcceptanceContinuanceChecklist.assessment_id == a.id
        ).all()
        
        completed = sum(1 for c in checklist if c.is_completed)
        required_incomplete = sum(1 for c in checklist if c.is_required and not c.is_completed)
        
        result.append({
            "assessment_id": a.id,
            "client_id": a.client_id,
            "client_name": client.name if client else "Unknown",
            "assessment_type": a.assessment_type,
            "engagement_period": a.engagement_period,
            "initiated_date": a.initiated_date,
            "days_open": (datetime.now() - a.initiated_date).days if a.initiated_date else 0,
            "progress": f"{completed}/{len(checklist)}",
            "required_incomplete": required_incomplete,
            "ready_for_approval": required_incomplete == 0
        })
    
    # Sort by days open (oldest first)
    result.sort(key=lambda x: x["days_open"], reverse=True)
    
    return {
        "total_pending": len(result),
        "ready_for_approval": sum(1 for r in result if r["ready_for_approval"]),
        "assessments": result
    }


# =============================================================================
# DOCUMENT PROCESSING CAPABILITIES
# =============================================================================

@router.get("/supported-formats")
def get_document_supported_formats(
    current_user: User = Depends(has_role(settings.ROLES))
):
    """
    GET /api/v1/docs/supported-formats
    Get list of supported document file formats and processing capabilities.
    Includes OCR, multi-format support, and data cleaning options.
    """
    return get_supported_formats()
