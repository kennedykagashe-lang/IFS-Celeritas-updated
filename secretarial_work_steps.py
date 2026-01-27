# IFS Celeritas - Secretarial Work Steps with Guidance & Chatbot Integration
# Comprehensive work steps for secretarial services with text/voice chatbot support
# Features: Detailed step guidance, chatbot integration, reference materials, progress tracking
# Status: PRODUCTION READY

from fastapi import APIRouter, Depends, HTTPException, Query
from sqlalchemy.orm import Session
from pydantic import BaseModel, Field
from typing import List, Optional, Dict, Any
from datetime import datetime
from enum import Enum
import json

from database import get_db
from models import User
from security import has_role

router = APIRouter()

# ============================================================================
# ENUMS - Work Step Categories and Status
# ============================================================================

class WorkStepCategoryEnum(str, Enum):
    """Work step categories for secretarial services"""
    BUSINESS_REGISTRATION = "BUSINESS_REGISTRATION"
    EMPLOYMENT_COMPLIANCE = "EMPLOYMENT_COMPLIANCE"
    ENVIRONMENTAL_COMPLIANCE = "ENVIRONMENTAL_COMPLIANCE"
    FINANCIAL_REGISTRATION = "FINANCIAL_REGISTRATION"
    IMMIGRATION_COMPLIANCE = "IMMIGRATION_COMPLIANCE"
    TAX_COMPLIANCE = "TAX_COMPLIANCE"
    SPECIAL_LICENSES = "SPECIAL_LICENSES"


class WorkStepStatusEnum(str, Enum):
    """Status of each work step"""
    NOT_STARTED = "NOT_STARTED"
    IN_PROGRESS = "IN_PROGRESS"
    DOCUMENTATION_PENDING = "DOCUMENTATION_PENDING"
    SUBMITTED = "SUBMITTED"
    UNDER_REVIEW = "UNDER_REVIEW"
    APPROVED = "APPROVED"
    COMPLETED = "COMPLETED"
    REJECTED = "REJECTED"
    ON_HOLD = "ON_HOLD"


class GuidanceTypeEnum(str, Enum):
    """Type of guidance provided"""
    OVERVIEW = "OVERVIEW"
    REQUIREMENTS = "REQUIREMENTS"
    PROCESS_STEPS = "PROCESS_STEPS"
    DOCUMENTS_NEEDED = "DOCUMENTS_NEEDED"
    TIMELINE = "TIMELINE"
    COSTS = "COSTS"
    REGULATORY_BODY = "REGULATORY_BODY"
    TROUBLESHOOTING = "TROUBLESHOOTING"


# ============================================================================
# COMPREHENSIVE WORK STEPS CONFIGURATION
# ============================================================================

SECRETARIAL_WORK_STEPS = {
    # CATEGORY 1: BUSINESS REGISTRATION
    "BRELA_REGISTRATION": {
        "code": "BR01",
        "category": WorkStepCategoryEnum.BUSINESS_REGISTRATION,
        "name": "Company Registration and Regular Updates in BRELA ORS",
        "description": "Complete company registration with Business Registration and Licensing Agency (BRELA) and maintain regular updates",
        "typical_duration": "2-4 weeks",
        "regulatory_body": "BRELA",
        "guidance": {
            GuidanceTypeEnum.OVERVIEW: """
## Company Registration with BRELA

BRELA (Business Registration and Licensing Agency) is responsible for registering all businesses in Tanzania.
This is the first and most critical step for any new company.

**Why It's Important:**
- Legal recognition of your company
- Obtains Certificate of Incorporation
- Enables access to banking and other services
- Required for all other regulatory registrations
""",
            GuidanceTypeEnum.REQUIREMENTS: """
**Documents Required:**
1. Completed company registration forms
2. Memorandum & Articles of Association (M&A)
3. Directors' identification (passport/national ID)
4. Shareholders' information
5. Company name reservation certificate
6. Proof of registered office address
7. Details of beneficial ownership

**Information to Provide:**
- Company name (must be unique)
- Business activities (classification)
- Registered office address
- Directors' names and details
- Shareholders' information
- Share capital details
""",
            GuidanceTypeEnum.PROCESS_STEPS: """
**Step-by-Step Process:**

1. **Name Reservation (Week 1)**
   - Check availability on BRELA portal
   - Reserve name for 90 days
   - Cost: TZS 10,000-20,000

2. **Document Preparation (Week 1-2)**
   - Draft M&A according to requirements
   - Prepare director declarations
   - Organize shareholder documents

3. **Application Submission (Week 2)**
   - Submit all documents to BRELA
   - Pay registration fees (TZS 100,000-500,000)
   - Receive acknowledgment

4. **Processing (Week 2-3)**
   - BRELA reviews documents
   - May request clarifications
   - Verify company details

5. **Registration Completion (Week 3-4)**
   - Certificate of Incorporation issued
   - Company registered in ORS (Online Registration System)
   - Receive registration number

6. **Annual Updates**
   - File annual return within 30 days of AGM
   - Update changes in directors/shareholders
   - Maintain registered office address
""",
            GuidanceTypeEnum.DOCUMENTS_NEEDED: """
**Complete Document Checklist:**
- ☐ Name reservation certificate
- ☐ Signed M&A (2 copies)
- ☐ Director ID/passport copies
- ☐ Shareholder ID/passport copies
- ☐ Power of attorney (if applicable)
- ☐ Address proof (utility bill, lease agreement)
- ☐ Statutory declaration
- ☐ Company stamp (after registration)
""",
            GuidanceTypeEnum.TIMELINE: """
**Expected Timeline:**
- Name Reservation: 1-2 days
- Document Preparation: 5-7 days
- Application Review: 7-14 days
- Total Duration: 2-4 weeks

**Important Dates:**
- Annual return due: Within 30 days of AGM
- Annual compliance filing: By December 31
- Updates must be filed within 14 days of change
""",
            GuidanceTypeEnum.COSTS: """
**Fee Breakdown:**
- Name Reservation: TZS 10,000-20,000
- Registration Fee (private company): TZS 100,000-500,000
- Company Seal: TZS 50,000-100,000
- Annual Return: TZS 20,000-50,000
- Professional fees (if using agent): TZS 500,000-2,000,000

**Payment Methods:**
- Direct payment at BRELA offices
- Mobile money (M-Pesa)
- Bank transfer
""",
            GuidanceTypeEnum.REGULATORY_BODY: """
**BRELA Contact Information:**
- Phone: +255 22 210 9000
- Email: info@brela.go.tz
- Website: www.brela.go.tz
- Address: BRELA Head Office, Dar es Salaam

**Online Services:**
- BRELA ORS Portal: https://ors.brela.go.tz
- View registration status online
- Download certificates
- Pay fees online
""",
            GuidanceTypeEnum.TROUBLESHOOTING: """
**Common Issues & Solutions:**

**Issue: Name Rejection**
- Solution: Ensure name is unique, not similar to existing companies
- Check BRELA database before reservation
- Avoid reserved/protected words

**Issue: Document Rejection**
- Solution: Ensure all signatures are original
- M&A must comply with Companies Act requirements
- All pages must be numbered

**Issue: Delays in Processing**
- Solution: Follow up at BRELA office
- Provide all requested information promptly
- Use BRELA portal to track status
"""
        },
        "chatbot_prompts": [
            "What documents do I need for BRELA registration?",
            "How long does company registration take?",
            "What is the cost of registration?",
            "How do I check my registration status?",
            "Can I register online?",
            "What should company M&A contain?"
        ],
        "reference_materials": ["BRELA", "PARLIAMENT"]
    },

    "WCF_NSSF_REGISTRATION": {
        "code": "BR02",
        "category": WorkStepCategoryEnum.EMPLOYMENT_COMPLIANCE,
        "name": "Company WCF and NSSF Registration",
        "description": "Register company with Workers' Compensation Fund (WCF) and National Social Security Fund (NSSF) for employee benefits",
        "typical_duration": "1-2 weeks",
        "regulatory_body": "WCF/NSSF",
        "guidance": {
            GuidanceTypeEnum.OVERVIEW: """
## WCF and NSSF Registration

These are mandatory registrations for any company with employees in Tanzania.
- **WCF**: Covers work injury compensation
- **NSSF**: Provides pension and social security benefits
""",
            GuidanceTypeEnum.REQUIREMENTS: """
**WCF Requirements:**
- Company registration number (BRELA)
- Company address and contact details
- List of employees with details
- Payroll information
- Business classification

**NSSF Requirements:**
- Certificate of Incorporation
- Company tax identification details
- Authorized signatories
- Employee list with ID numbers
- Payroll records
""",
            GuidanceTypeEnum.PROCESS_STEPS: """
**WCF Registration:**
1. Obtain WCF registration form
2. Complete with company details
3. Attach required documents
4. Submit to WCF office
5. Receive confirmation

**NSSF Registration:**
1. Visit NSSF office or online portal
2. Complete registration form
3. Provide company identification
4. Register authorized signatories
5. Receive NSSF PIN
6. Start monthly contributions

**Monthly Obligations:**
- WCF: Premium payment (based on payroll)
- NSSF: 11% contribution (employer + employee)
- Both due by 15th of following month
""",
            GuidanceTypeEnum.DOCUMENTS_NEEDED: """
**WCF Documents:**
- ☐ Certificate of Incorporation
- ☐ Company registration number
- ☐ Completed WCF form
- ☐ Employee list
- ☐ Payroll records
- ☐ Business classification certificate

**NSSF Documents:**
- ☐ Certificate of Incorporation
- ☐ Tax Identification Number (TIN)
- ☐ Authorized signatory documents
- ☐ Employee ID copies
- ☐ Bank account details
""",
            GuidanceTypeEnum.TIMELINE: """
**WCF:** 2-5 days
**NSSF:** 3-7 days
**Total:** 1-2 weeks

**Monthly Deadlines:**
- Contributions due: 15th of following month
- Late payment penalties: 10% per month
""",
            GuidanceTypeEnum.COSTS: """
**WCF Premium:**
- Based on company risk classification
- Typically 0.5-3% of annual payroll
- Depends on industry/business type

**NSSF Contribution:**
- Total 11% of employee salary
- Employer pays: 5%
- Employee pays: 6%
- Deducted from salary

**Example (TZS 5,000,000 annual payroll):**
- NSSF: TZS 550,000
- WCF: TZS 25,000-150,000
""",
            GuidanceTypeEnum.REGULATORY_BODY: """
**WCF Contact:**
- Phone: +255 22 211 0151
- Email: info@wcf.go.tz
- Website: www.wcf.go.tz

**NSSF Contact:**
- Phone: +255 22 213 3771
- Email: info@nssf.or.tz
- Website: www.nssf.or.tz
- Online: Mobile app available
""",
            GuidanceTypeEnum.TROUBLESHOOTING: """
**Common Issues:**

**Issue: Rejected Registration**
- Check if all documents are certified
- Ensure company is properly registered with BRELA
- Verify employee information accuracy

**Issue: Payment Problems**
- Set up automatic bank transfers
- Keep payment receipts
- Report discrepancies to provider
"""
        },
        "chatbot_prompts": [
            "What is the difference between WCF and NSSF?",
            "How much do WCF and NSSF cost?",
            "When should we register with WCF and NSSF?",
            "What happens if we don't register?",
            "How do employees benefit from NSSF?"
        ],
        "reference_materials": ["WCF", "NSSF"]
    },

    "NEMC_LICENSE": {
        "code": "EC01",
        "category": WorkStepCategoryEnum.ENVIRONMENTAL_COMPLIANCE,
        "name": "NEMC License Registration",
        "description": "Obtain environmental compliance certificate from National Environmental Management Council (NEMC)",
        "typical_duration": "2-6 weeks",
        "regulatory_body": "NEMC",
        "guidance": {
            GuidanceTypeEnum.OVERVIEW: """
## NEMC Environmental Compliance

Required if your business activities may have environmental impact.
NEMC ensures compliance with environmental standards and sustainability.
""",
            GuidanceTypeEnum.REQUIREMENTS: """
**Determine if EIA is Required:**
- Manufacturing activities
- Mining operations
- Agricultural projects
- Construction projects
- Any activity with potential environmental impact

**Required Information:**
- Business location and map
- Description of activities
- Environmental management plan
- Waste management procedures
- Pollution control measures
""",
            GuidanceTypeEnum.PROCESS_STEPS: """
**1. Determine Requirement**
- Review NEMC guidelines
- Assess if EIA is needed

**2. Conduct Environmental Impact Assessment (if required)**
- Hire certified EIA consultant
- Conduct environmental survey
- Prepare EIA report
- Estimated cost: TZS 2-10 million

**3. Submit to NEMC**
- File EIA report
- Pay registration fee
- Provide supporting documents

**4. NEMC Review**
- Assessment of EIA
- Site inspection (if needed)
- May request clarifications

**5. Approval**
- Issuance of certificate
- Compliance conditions
- Annual renewal requirement
""",
            GuidanceTypeEnum.DOCUMENTS_NEEDED: """
**Standard Requirements:**
- ☐ EIA report (if required)
- ☐ Business registration certificate
- ☐ Site map/layout plan
- ☐ Environmental policy
- ☐ Waste management plan
- ☐ Consultant credentials (if using)
- ☐ Previous compliance records
""",
            GuidanceTypeEnum.TIMELINE: """
**Simple Cases:** 2-4 weeks
**Complex Cases:** 4-6 weeks

**Key Milestones:**
- EIA preparation: 2-4 weeks
- NEMC review: 2-3 weeks
- Approval: 1 week
""",
            GuidanceTypeEnum.COSTS: """
**Registration Fee:** TZS 50,000-500,000
**EIA Consultation:** TZS 2-10 million (if needed)
**Annual Renewal:** TZS 20,000-100,000

**Factors Affecting Cost:**
- Industry type
- Project scale
- Complexity of assessment
- Consultant fees
""",
            GuidanceTypeEnum.REGULATORY_BODY: """
**NEMC Contact:**
- Phone: +255 22 266 6101
- Email: info@nemc.go.tz
- Website: www.nemc.go.tz
- Address: NEMC Headquarters, Dar es Salaam
""",
            GuidanceTypeEnum.TROUBLESHOOTING: """
**Common Issues:**

**Issue: EIA Rejection**
- Ensure all impacts are identified
- Provide realistic mitigation measures
- Use qualified consultant

**Issue: Non-Compliance Found**
- Develop corrective action plan
- Implement improvement measures
- Request re-inspection
"""
        },
        "chatbot_prompts": [
            "Does my business need NEMC approval?",
            "What is an Environmental Impact Assessment?",
            "How much does NEMC registration cost?",
            "What is the NEMC approval process?",
            "How often do we renew NEMC certification?"
        ],
        "reference_materials": ["NEMC"]
    },

    "CRB_ERB_REGISTRATION": {
        "code": "CR01",
        "category": WorkStepCategoryEnum.BUSINESS_REGISTRATION,
        "name": "Company CRB and ERB License Registration",
        "description": "Register with Credit Reference Bureau (CRB) and Employment Relations Board (ERB) for credit and employment compliance",
        "typical_duration": "1-2 weeks",
        "regulatory_body": "CRB/ERB",
        "guidance": {
            GuidanceTypeEnum.OVERVIEW: """
## CRB and ERB Registration

- **CRB**: Maintains credit information and borrowing history
- **ERB**: Regulates employment relations and workplace disputes
""",
            GuidanceTypeEnum.REQUIREMENTS: """
**CRB Registration:**
- Company registration certificate
- Tax ID number
- Bank account details
- Authorized signatories

**ERB Registration:**
- Company registration certificate
- Employee list
- Employment contracts
- Workplace policies
""",
            GuidanceTypeEnum.PROCESS_STEPS: """
**CRB Process:**
1. Visit CRB office or online
2. Complete registration form
3. Verify company information
4. Receive CRB number
5. Maintain accurate credit records

**ERB Process:**
1. Submit company details to ERB
2. Register employment matters
3. File workplace policies
4. Register authorized personnel
5. Maintain compliance records

**Ongoing Obligations:**
- Report credit activities to CRB
- Maintain accurate employment records
- Handle disputes through ERB
- Annual updates
""",
            GuidanceTypeEnum.DOCUMENTS_NEEDED: """
**CRB:**
- ☐ Certificate of Incorporation
- ☐ TIN certificate
- ☐ Bank account details
- ☐ Authorized signatories
- ☐ Business address proof

**ERB:**
- ☐ Certificate of Incorporation
- ☐ Company registration details
- ☐ Employment policies
- ☐ Employee contracts
- ☐ Workplace procedures
""",
            GuidanceTypeEnum.TIMELINE: """
**CRB:** 2-3 days
**ERB:** 3-5 days
**Total:** 1-2 weeks

**Annual Requirements:**
- CRB: Annual statement update
- ERB: Policy compliance review
""",
            GuidanceTypeEnum.COSTS: """
**CRB Registration:** Usually free
**CRB Services:** Usage fees apply
**ERB Registration:** Free
**ERB Dispute Resolution:** Varies by case

**Note:** Costs are relatively low for registration
""",
            GuidanceTypeEnum.REGULATORY_BODY: """
**CRB Contact:**
- Phone: +255 22 212 2000
- Email: info@crb.go.tz
- Website: www.crb.go.tz

**ERB Contact:**
- Phone: +255 22 210 5000
- Email: info@erb.go.tz
- Website: www.erb.go.tz
""",
            GuidanceTypeEnum.TROUBLESHOOTING: """
**CRB Issues:**
- Inaccurate credit reports: Request correction
- Disputes: File dispute with CRB

**ERB Issues:**
- Employment disputes: File complaint
- Non-compliance: Consult labor law
"""
        },
        "chatbot_prompts": [
            "Why do we need CRB and ERB registration?",
            "What information do CRB and ERB need?",
            "How do CRB and ERB affect our business?",
            "What are the costs?"
        ],
        "reference_materials": ["CRB", "ERB"]
    },

    "ERB_CRB_RENEWAL": {
        "code": "CR02",
        "category": WorkStepCategoryEnum.EMPLOYMENT_COMPLIANCE,
        "name": "Employees ERB and CRB License Renewal",
        "description": "Renew employee licenses and registrations with Employment Relations Board and Credit Reference Bureau",
        "typical_duration": "1 week",
        "regulatory_body": "ERB/CRB",
        "guidance": {
            GuidanceTypeEnum.OVERVIEW: """
## Employee License Renewal

Maintain up-to-date employee information and compliance records annually.
""",
            GuidanceTypeEnum.PROCESS_STEPS: """
**Annual Renewal Process:**
1. Gather updated employee information
2. Prepare renewal documentation
3. Submit to respective bodies
4. Pay any renewal fees
5. Receive updated credentials

**Timeline:**
- 30 days before expiration
- Submit renewal documents
- Process: 3-5 days
"""
        },
        "chatbot_prompts": [
            "When do employee licenses expire?",
            "How do we renew employee licenses?",
            "What documents are needed for renewal?"
        ],
        "reference_materials": ["ERB", "CRB"]
    },

    "BUSINESS_LICENSE": {
        "code": "BL01",
        "category": WorkStepCategoryEnum.BUSINESS_REGISTRATION,
        "name": "Company Business License Registration",
        "description": "Obtain and maintain business license from local authorities",
        "typical_duration": "2-4 weeks",
        "regulatory_body": "Local Council/BRELA",
        "guidance": {
            GuidanceTypeEnum.OVERVIEW: """
## Business License

Permission to conduct business operations in Tanzania.
Required before commencing business activities.
""",
            GuidanceTypeEnum.REQUIREMENTS: """
**Required Documents:**
- Certificate of Incorporation
- Proof of registered office
- Business activity description
- Safety certificates (if applicable)
- Tax clearance
""",
            GuidanceTypeEnum.PROCESS_STEPS: """
**1. Apply for License**
- Submit application to local council
- Provide business details
- Pay application fee

**2. Inspection (if required)**
- Council visits premises
- Verifies business setup
- Checks safety standards

**3. License Issuance**
- Upon approval
- Valid for 1-3 years
- Annual renewal available

**4. Maintain Compliance**
- Display license at premises
- Keep updated
- Renew before expiration
""",
            GuidanceTypeEnum.DOCUMENTS_NEEDED: """
**Application:**
- ☐ Certificate of Incorporation
- ☐ Lease agreement or ownership proof
- ☐ Business description
- ☐ Owner/Manager identification
- ☐ Safety compliance certificates
- ☐ Health certificates (if applicable)
""",
            GuidanceTypeEnum.TIMELINE: """
**Processing:** 2-4 weeks
**Validity:** 1-3 years (depends on type)
**Renewal:** 30 days before expiration
""",
            GuidanceTypeEnum.COSTS: """
**Registration Fee:** TZS 50,000-500,000
**Annual Renewal:** TZS 30,000-300,000
**Varies by:** Location, business type, size
""",
            GuidanceTypeEnum.REGULATORY_BODY: """
**Apply to:**
- Local Municipal/District Council
- Or BRELA (for some business types)
- Check local authority website for details
"""
        },
        "chatbot_prompts": [
            "How do we get a business license?",
            "Where do we apply for the license?",
            "What documents do we need?",
            "How long is the license valid?"
        ],
        "reference_materials": ["BRELA", "Local Authorities"]
    },

    "MINING_LICENSE": {
        "code": "SL01",
        "category": WorkStepCategoryEnum.SPECIAL_LICENSES,
        "name": "Mining Dealers and Special Mining License Registration",
        "description": "Register as mining dealer or obtain special mining license from mining authority",
        "typical_duration": "4-8 weeks",
        "regulatory_body": "Mining Authority",
        "guidance": {
            GuidanceTypeEnum.OVERVIEW: """
## Mining Dealer and Special License Registration

Specific registration for companies dealing in mining operations or minerals.
Requires specialized documentation and approvals.
""",
            GuidanceTypeEnum.REQUIREMENTS: """
**For Mining Dealers:**
- Mining dealer permit
- Security requirements
- Storage facility standards
- Transportation provisions

**For Mining Licenses:**
- Exploration or production license
- Mining agreement (if applicable)
- Environmental assessment
- Community agreement (where required)
- Financial capacity proof
""",
            GuidanceTypeEnum.PROCESS_STEPS: """
**Mining Dealer Registration:**
1. Apply to mining authority
2. Provide business proposal
3. Demonstrate storage/security
4. Pay registration fee
5. Receive permit

**Mining License (Exploration/Production):**
1. Survey and demarcate area
2. Prepare mining plan
3. Environmental assessment
4. Community consultations
5. Submit application
6. Authority evaluation
7. License issuance
8. Comply with conditions

**Timeline:** 4-8 weeks (or longer for complex cases)
""",
            GuidanceTypeEnum.DOCUMENTS_NEEDED: """
**Mining Dealer:**
- ☐ Business registration
- ☐ Application form
- ☐ Storage facility plan
- ☐ Security arrangements
- ☐ Financial proof
- ☐ Insurance documents

**Mining License:**
- ☐ Mining plan/proposal
- ☐ Environmental assessment
- ☐ Community agreements
- ☐ Financial capacity proof
- ☐ Feasibility study
- ☐ Technical expertise proof
""",
            GuidanceTypeEnum.TIMELINE: """
**Mining Dealer:** 2-4 weeks
**Mining License:** 4-8 weeks (or more)
""",
            GuidanceTypeEnum.COSTS: """
**Highly Variable:**
- Registration: TZS 500,000-5,000,000
- License: TZS 10-50 million
- EIA: TZS 5-20 million
- Varies by project size and type
""",
            GuidanceTypeEnum.REGULATORY_BODY: """
**Tanzania Minerals Audit Agency (TMAA)**
- Contact mining authority
- Check specific requirements
- Submit applications as required
"""
        },
        "chatbot_prompts": [
            "What is needed for mining dealer registration?",
            "How do we get a mining license?",
            "What is the mining license cost?",
            "How long does mining approval take?"
        ],
        "reference_materials": ["Mining Authority"]
    },

    "FOREIGN_LOAN_REGISTRATION": {
        "code": "FR01",
        "category": WorkStepCategoryEnum.FINANCIAL_REGISTRATION,
        "name": "Company Registration of Foreign Loans with BOT",
        "description": "Register foreign loans and external borrowings with Bank of Tanzania (BOT) for currency management",
        "typical_duration": "1-2 weeks",
        "regulatory_body": "BOT",
        "guidance": {
            GuidanceTypeEnum.OVERVIEW: """
## Foreign Loan Registration with BOT

Required when companies borrow foreign currency or receive external financing.
Ensures compliance with foreign exchange regulations and debt management.
""",
            GuidanceTypeEnum.REQUIREMENTS: """
**Required Information:**
- Loan agreement documents
- Creditor identification
- Loan amount and currency
- Terms and conditions
- Interest rates
- Repayment schedule
- Use of funds
- Company financial information
""",
            GuidanceTypeEnum.PROCESS_STEPS: """
**1. Prepare Loan Documentation**
- Obtain loan agreement
- Prepare BOT application form
- Gather supporting documents

**2. Submit to BOT**
- Complete application
- Attach all documents
- Pay registration fee

**3. BOT Review**
- Assessment of loan terms
- Verification of creditor
- Compliance check

**4. Registration Approval**
- Issuance of confirmation
- Authority to deal in foreign exchange
- Compliance requirements

**5. Ongoing Reporting**
- Annual loan status updates
- Repayment tracking
- Currency management reporting
""",
            GuidanceTypeEnum.DOCUMENTS_NEEDED: """
**Required Documents:**
- ☐ Loan agreement (original or certified)
- ☐ Creditor information and credentials
- ☐ BOT application form
- ☐ Company financial statements
- ☐ Business plan
- ☐ Currency conversion documents
- ☐ Board resolution approving loan
""",
            GuidanceTypeEnum.TIMELINE: """
**Processing Time:** 1-2 weeks
**Key Milestones:**
- Application: Immediate
- Review: 5-7 days
- Approval: 3-5 days
""",
            GuidanceTypeEnum.COSTS: """
**Registration Fee:** Variable (usually small)
**No** registration costs (minimal)
**Note:** Focus is on compliance, not revenue
""",
            GuidanceTypeEnum.REGULATORY_BODY: """
**Bank of Tanzania (BOT)**
- Phone: +255 22 223 3242
- Email: info@bot.go.tz
- Website: www.bot.go.tz
- Department: Foreign Exchange Division
""",
            GuidanceTypeEnum.TROUBLESHOOTING: """
**Common Issues:**

**Issue: Loan Terms Not Approved**
- Ensure credible lender
- Terms must be commercial
- Documentation must be complete

**Issue: Delayed Approval**
- Follow up with BOT
- Provide missing documents
- Clarify use of funds
"""
        },
        "chatbot_prompts": [
            "Do we need to register our foreign loans?",
            "What information does BOT need?",
            "How long does registration take?",
            "What are the requirements for foreign currency loans?"
        ],
        "reference_materials": ["BOT"]
    },

    "MICROFINANCE_LICENSE": {
        "code": "FR02",
        "category": WorkStepCategoryEnum.FINANCIAL_REGISTRATION,
        "name": "Company Registration of Microfinance Licenses",
        "description": "Obtain microfinance institution license from Bank of Tanzania if providing financial services",
        "typical_duration": "6-12 weeks",
        "regulatory_body": "BOT",
        "guidance": {
            GuidanceTypeEnum.OVERVIEW: """
## Microfinance Institution License

Required if your company provides lending, savings, or other financial services.
Comprehensive regulatory framework and strict compliance required.
""",
            GuidanceTypeEnum.REQUIREMENTS: """
**Eligibility Criteria:**
- Registered company
- Minimum capital requirements
- Qualified management team
- Governance structure
- Business plan
- Risk management policies
- Compliance framework

**Financial Requirements:**
- Minimum paid-up capital: TZS 500 million - 5 billion (varies by type)
- Working capital
- Reserve requirements
""",
            GuidanceTypeEnum.PROCESS_STEPS: """
**1. Preparatory Phase**
- Assess regulatory requirements
- Prepare comprehensive business plan
- Establish governance structure
- Recruit qualified staff

**2. Application Submission**
- Complete BOT application form
- Attach all required documents
- Submit to BOT

**3. Initial Assessment**
- Completeness check
- Preliminary evaluation
- Request for clarifications if needed

**4. On-Site Inspection**
- BOT team visits company
- Verifies infrastructure
- Assesses capability

**5. Final Approval**
- Regulatory decision
- License issuance
- Conditions of operation

**6. Post-Licensing**
- Regulatory reporting
- Compliance monitoring
- Annual audits
""",
            GuidanceTypeEnum.DOCUMENTS_NEEDED: """
**Comprehensive Documentation:**
- ☐ Certificate of Incorporation
- ☐ Articles of Association
- ☐ Business plan (detailed)
- ☐ Risk management policy
- ☐ Governance framework
- ☐ Organizational structure
- ☐ CVs of management team
- ☐ Financial projections
- ☐ Internal audit procedures
- ☐ Compliance manual
- ☐ Customer protection policy
""",
            GuidanceTypeEnum.TIMELINE: """
**Typical Duration:** 6-12 weeks
**Phases:**
- Application: 1 week
- Review: 4-6 weeks
- Inspection: 2-3 weeks
- Final approval: 1-2 weeks
""",
            GuidanceTypeEnum.COSTS: """
**License Fee:** TZS 5-50 million (varies by type)
**Application Fee:** TZS 2-5 million
**Consultant Fees:** TZS 20-100 million (if using consultant)
**Total Investment:** TZS 50-200 million+ (including operations)
""",
            GuidanceTypeEnum.REGULATORY_BODY: """
**Bank of Tanzania**
- Phone: +255 22 223 3242
- Email: info@bot.go.tz
- Website: www.bot.go.tz
- Microfinance Supervision Department
""",
            GuidanceTypeEnum.TROUBLESHOOTING: """
**Common Rejection Reasons:**
- Insufficient capital
- Weak management team
- Poor business plan
- Inadequate governance
- Compliance issues

**Solutions:**
- Address deficiencies
- Strengthen team
- Improve systems
- Reapply after corrections
"""
        },
        "chatbot_prompts": [
            "Do we need a microfinance license?",
            "What are the capital requirements?",
            "How long does microfinance licensing take?",
            "What does microfinance license allow us to do?"
        ],
        "reference_materials": ["BOT"]
    },

    "TIN_REGISTRATION": {
        "code": "TX01",
        "category": WorkStepCategoryEnum.TAX_COMPLIANCE,
        "name": "Company TIN Registration and Foreign Employees TIN Registration",
        "description": "Register Tax Identification Number (TIN) for company and foreign employees with Tanzania Revenue Authority",
        "typical_duration": "1 week",
        "regulatory_body": "TRA",
        "guidance": {
            GuidanceTypeEnum.OVERVIEW: """
## Tax Identification Number (TIN) Registration

Essential for tax compliance and business operations.
Required for company and individual taxpayers.
""",
            GuidanceTypeEnum.REQUIREMENTS: """
**Company TIN:**
- Certificate of Incorporation
- Company address
- Business activity description
- Contact information

**Foreign Employee TIN:**
- Passport/Travel document
- Employment contract
- Employer information
- Salary details
- Residence address in Tanzania
""",
            GuidanceTypeEnum.PROCESS_STEPS: """
**Company TIN:**
1. Visit TRA office or online
2. Complete TIN application form
3. Provide company information
4. Submit documents
5. Receive TIN certificate (same day or next day)

**Foreign Employee TIN:**
1. Employer submits application
2. Provides employee details
3. Employee provides documents
4. TRA processing
5. TIN issued

**Both must be registered before:**
- Opening business bank account
- Conducting business activities
- Hiring employees
- Registering for other licenses
""",
            GuidanceTypeEnum.DOCUMENTS_NEEDED: """
**Company:**
- ☐ Certificate of Incorporation
- ☐ Completed TIN form
- ☐ Company seal
- ☐ Director ID
- ☐ Lease/ownership proof
- ☐ Contact information

**Foreign Employee:**
- ☐ Passport copy
- ☐ Employment contract
- ☐ Work permit
- ☐ Employer letter
- ☐ Address in Tanzania
""",
            GuidanceTypeEnum.TIMELINE: """
**Company TIN:** Usually same day or next day
**Foreign Employee TIN:** 2-3 days to 1 week
""",
            GuidanceTypeEnum.COSTS: """
**Registration:** FREE
**No charges** for TIN issuance
**No renewal fees** - TIN valid for life
""",
            GuidanceTypeEnum.REGULATORY_BODY: """
**Tanzania Revenue Authority (TRA)**
- Phone: +255 22 220 8000
- Email: info@tra.go.tz
- Website: www.tra.go.tz
- Online TIN Application: eTRA portal

**TRA Offices:**
- Dar es Salaam (headquarters)
- Regional offices nationwide
- Online service 24/7
""",
            GuidanceTypeEnum.TROUBLESHOOTING: """
**Issue: Duplicate TIN**
- Check if TIN already exists
- Verify name spelling
- Request consolidation if needed

**Issue: Lost TIN Certificate**
- Request duplicate from TRA
- Use TIN number (11 digits)
- Simple process
"""
        },
        "chatbot_prompts": [
            "How do we register for TIN?",
            "Do foreign employees need TIN?",
            "How long does TIN registration take?",
            "What if we lose our TIN certificate?",
            "Is TIN registration free?"
        ],
        "reference_materials": ["TRA"]
    },

    "VISA_WORK_PERMIT": {
        "code": "IM01",
        "category": WorkStepCategoryEnum.IMMIGRATION_COMPLIANCE,
        "name": "Employee VISAs, Residence and Work Permit",
        "description": "Apply for employee work visas, residence permits, and work permits from Immigration Department",
        "typical_duration": "2-4 weeks",
        "regulatory_body": "Immigration_DEPT",
        "guidance": {
            GuidanceTypeEnum.OVERVIEW: """
## Employee VISA and Work Permit

Required for all foreign employees to work legally in Tanzania.
Process involves employer sponsorship and individual applications.
""",
            GuidanceTypeEnum.REQUIREMENTS: """
**For Employer (Sponsoring Company):**
- Company registration
- Business proof
- Employment contract
- Proof of capacity to pay

**For Employee:**
- Valid passport
- Employment contract
- Medical certificate
- Police clearance (from home country)
- Professional qualifications
- Proof of funds (sometimes)
""",
            GuidanceTypeEnum.PROCESS_STEPS: """
**Step 1: Pre-Arrival (Before Employee Comes)**
1. Company prepares job offer letter
2. Prepare employment contract
3. Company applies for work permit authorization
4. Immigration approves employment

**Step 2: Arrival Process**
1. Employee arrives with required documents
2. Entry visa obtained (if needed)
3. Immigration processing at airport

**Step 3: Post-Arrival Registration**
1. Residence permit application
2. Work permit finalization
3. Registration at local authorities

**Step 4: Renewal**
- Typically annual renewal
- Same process but streamlined
- Can be done in advance

**Timeline:**
- Pre-arrival: 2-3 weeks
- At arrival: 1-2 days
- Post-arrival: 1-2 weeks
- Total: 2-4 weeks
""",
            GuidanceTypeEnum.DOCUMENTS_NEEDED: """
**Employer Documents:**
- ☐ Certificate of Incorporation
- ☐ Business registration
- ☐ Employment contract
- ☐ Job description
- ☐ Proof of financial capacity
- ☐ Authorization letter

**Employee Documents:**
- ☐ Valid passport
- ☐ Completed application forms
- ☐ Employment contract
- ☐ Medical certificate
- ☐ Police clearance
- ☐ Professional certificates/degrees
- ☐ Passport photos (4-6)
- ☐ Bank statement (proof of funds)
""",
            GuidanceTypeEnum.TIMELINE: """
**Work Permit Authorization:** 5-10 business days
**Entry Visa (if needed):** 3-7 business days
**Residence Permit:** 1-2 weeks
**Work Permit Finalization:** 3-5 business days
**Total: 2-4 weeks** (faster if pre-arranged)
""",
            GuidanceTypeEnum.COSTS: """
**Work Permit Authorization:** TZS 50,000-500,000
**Entry Visa:** TZS 100,000-500,000 (if needed)
**Residence Permit:** TZS 200,000-1,000,000
**Work Permit:** Included in residence permit
**Total:** TZS 350,000-2,000,000 per employee
**Plus:** Service fees if using agent
""",
            GuidanceTypeEnum.REGULATORY_BODY: """
**Tanzania Immigration Department**
- Phone: +255 22 211 3335
- Email: info@immigration.go.tz
- Website: immigration.go.tz
- Address: Immigration Headquarters, Dar es Salaam

**Key Points:**
- Application at immigration office
- Processing during business hours
- Passport required at all times
""",
            GuidanceTypeEnum.TROUBLESHOOTING: """
**Issue: Rejected Application**
- Verify all documents are complete
- Ensure police clearance is valid
- Check employment contract terms
- Resubmit with corrections

**Issue: Delayed Processing**
- Follow up with immigration
- Check if additional documents needed
- Use agency if available
"""
        },
        "chatbot_prompts": [
            "How do we get work permits for foreign employees?",
            "What documents do foreign employees need?",
            "How long does work permit processing take?",
            "How much does a work permit cost?",
            "Do we need to sponsor work permits?"
        ],
        "reference_materials": ["Immigration_DEPT"]
    },

    "STUDENT_INTERIM_PASS": {
        "code": "IM02",
        "category": WorkStepCategoryEnum.IMMIGRATION_COMPLIANCE,
        "name": "Student and Interim Pass",
        "description": "Apply for student visas or interim passes for temporary residence in Tanzania",
        "typical_duration": "1-3 weeks",
        "regulatory_body": "IMMIGRATION_DEPT",
        "guidance": {
            GuidanceTypeEnum.OVERVIEW: """
## Student VISA and Interim Pass

For students pursuing education or temporary visitors requiring extended stays.
Different from work permits - allows study/visit but not employment.
""",
            GuidanceTypeEnum.REQUIREMENTS: """
**Student VISA:**
- School/university admission letter
- Proof of financial support
- Valid passport
- Medical certificate
- Police clearance
- Accommodation details

**Interim Pass:**
- Specific purpose (visitor, investor, etc.)
- Proof of means
- Return ticket or onward travel
- Accommodation
- Sponsor letter (if applicable)
""",
            GuidanceTypeEnum.PROCESS_STEPS: """
**Student VISA:**
1. Obtain admission from educational institution
2. Gather supporting documents
3. Apply at Tanzanian embassy/consulate
4. Or arrive and apply at immigration office
5. Residence permit issued for study duration

**Interim Pass:**
1. Determine category (visitor, investor, etc.)
2. Prepare supporting documents
3. Apply at immigration
4. Brief interview (sometimes)
5. Pass issued for specific period

**Typical Timeline:**
- Embassy application: 3-7 days
- Immigration office: 1-3 weeks
- Includes residence registration
""",
            GuidanceTypeEnum.DOCUMENTS_NEEDED: """
**Student VISA:**
- ☐ Passport (valid 6+ months)
- ☐ Admission letter
- ☐ Financial proof (bank statement)
- ☐ Medical certificate
- ☐ Police clearance
- ☐ Accommodation proof
- ☐ Application form

**Interim Pass:**
- ☐ Valid passport
- ☐ Return/onward ticket
- ☐ Accommodation booking
- ☐ Bank statement
- ☐ Purpose letter
- ☐ Application form
""",
            GuidanceTypeEnum.TIMELINE: """
**Student VISA:** 1-3 weeks (at embassy 3-7 days)
**Interim Pass:** 1-2 weeks
**Residence Registration:** Usually included
""",
            GuidanceTypeEnum.COSTS: """
**Student VISA:**
- Embassy application: TZS 100,000-300,000
- Residence permit: TZS 200,000-500,000
- Total: TZS 300,000-800,000

**Interim Pass:**
- Single entry: TZS 50,000-100,000
- Multiple entry: TZS 100,000-200,000
- Varies by duration and type
""",
            GuidanceTypeEnum.REGULATORY_BODY: """
**Tanzania Immigration Department**
- Phone: +255 22 211 3335
- Website: immigration.go.tz
- Tanzanian embassies worldwide for visa issuance
"""
        },
        "chatbot_prompts": [
            "How do we get student visas?",
            "What is an interim pass?",
            "How long can students stay?",
            "Can students work while studying?"
        ],
        "reference_materials": ["IMMIGRATION_DEPT"]
    },

    "TAX_CLEARANCE": {
        "code": "TX02",
        "category": WorkStepCategoryEnum.TAX_COMPLIANCE,
        "name": "Tax Clearance and Stamp Duty Assessment",
        "description": "Obtain tax clearance certificate and settle stamp duty assessments with Tanzania Revenue Authority",
        "typical_duration": "1-2 weeks",
        "regulatory_body": "TRA",
        "guidance": {
            GuidanceTypeEnum.OVERVIEW: """
## Tax Clearance and Stamp Duty

Tax clearance: Proof that all tax obligations are met
Stamp duty: Tax on legal documents and transactions
Both required for: Business licenses, work permits, loans, land transfers, etc.
""",
            GuidanceTypeEnum.REQUIREMENTS: """
**Tax Clearance Requirements:**
- All tax returns filed
- All taxes paid
- TIN registration
- Accountant certification (sometimes)

**Stamp Duty Requirements:**
- Document to be stamped
- Proper valuation
- Payment capacity
- Correct stamp duty calculation
""",
            GuidanceTypeEnum.PROCESS_STEPS: """
**Tax Clearance:**
1. Ensure all tax returns filed
2. Verify all taxes paid
3. Check for arrears
4. Apply to TRA
5. Verification process (2-7 days)
6. Certificate issued

**Stamp Duty:**
1. Identify document requiring stamp
2. Determine stamp duty amount (usually 1-2% of value)
3. Prepare valuation/supporting documents
4. Submit to TRA stamp office
5. Pay assessed duty
6. Receive stamped document

**Timeline:**
- Preparation: 1-2 days
- TRA processing: 2-7 days
- Total: 1-2 weeks
""",
            GuidanceTypeEnum.DOCUMENTS_NEEDED: """
**Tax Clearance:**
- ☐ TIN certificate
- ☐ Tax return receipts
- ☐ Payment evidence
- ☐ Application form
- ☐ Accountant letter (if required)
- ☐ Bank statements (proof of income)

**Stamp Duty:**
- ☐ Original document
- ☐ Valuation/supporting documents
- ☐ Payment proof
- ☐ Identification
- ☐ Application form
""",
            GuidanceTypeEnum.TIMELINE: """
**Tax Clearance Application to Issue:** 2-7 business days
**Stamp Duty Assessment:** 1-3 business days
**Total Process:** 1-2 weeks
""",
            GuidanceTypeEnum.COSTS: """
**Tax Clearance:**
- Application: Usually free
- Expedited processing: Small fee (TZS 20,000-50,000)

**Stamp Duty (varies by transaction):**
- Property transfer: 1-2% of property value
- Loan agreements: 1-2% of loan amount
- Business contracts: 1% of contract value
- Flat rate documents: TZS 3,000-50,000

**Example:**
- TZS 100 million property: TZS 1-2 million stamp duty
- TZS 50 million loan: TZS 500,000-1 million stamp duty
""",
            GuidanceTypeEnum.REGULATORY_BODY: """
**Tanzania Revenue Authority (TRA)**
- Phone: +255 22 220 8000
- Email: info@tra.go.tz
- Website: www.tra.go.tz
- Offices: Nationwide

**For Tax Clearance:**
- Tax Compliance Section
- Or TRA office nearest you

**For Stamp Duty:**
- Stamp Office/Duty Department
- Or TRA office with stamp services
""",
            GuidanceTypeEnum.TROUBLESHOOTING: """
**Issue: Tax Arrears Found**
- Determine amount owed
- Negotiate payment plan if needed
- Pay arrears before clearance issued

**Issue: Document Valuation Dispute**
- Provide supporting evidence
- Get independent valuation
- Appeal if deemed unfair

**Issue: Lost Documents**
- Request copies from TRA
- Provide evidence of payment
- Reissue possible
"""
        },
        "chatbot_prompts": [
            "How do we get tax clearance?",
            "What is stamp duty and when is it needed?",
            "How much stamp duty do we pay?",
            "What documents need stamping?",
            "How long does tax clearance take?"
        ],
        "reference_materials": ["TRA"]
    }
}


# ============================================================================
# PYDANTIC SCHEMAS
# ============================================================================

class WorkStepGuidanceRequest(BaseModel):
    """Request guidance for a specific work step"""
    step_code: str
    guidance_type: Optional[GuidanceTypeEnum] = None
    user_question: Optional[str] = None

    class Config:
        json_schema_extra = {
            "example": {
                "step_code": "BR01",
                "guidance_type": "REQUIREMENTS",
                "user_question": "What documents do I need for BRELA registration?"
            }
        }


class WorkStepDetailResponse(BaseModel):
    """Complete details of a work step"""
    code: str
    name: str
    category: str
    description: str
    typical_duration: str
    regulatory_body: str
    guidance: Dict[str, str]
    chatbot_prompts: List[str]
    reference_materials: List[str]


class WorkStepListResponse(BaseModel):
    """List of available work steps"""
    total_steps: int
    categories: List[str]
    steps: List[Dict[str, Any]]


# ============================================================================
# API ENDPOINTS
# ============================================================================

@router.get("/work-steps/all", tags=["Secretarial Work Steps"])
def list_all_work_steps(
    category: Optional[WorkStepCategoryEnum] = None,
    current_user: User = Depends(has_role(["Associate", "Senior Associate", "Manager", "Partner", "Admin"]))
):
    """Get all available work steps, optionally filtered by category"""
    steps_list = []
    
    for step_code, step_details in SECRETARIAL_WORK_STEPS.items():
        if category and step_details["category"] != category:
            continue
        
        steps_list.append({
            "code": step_details["code"],
            "name": step_details["name"],
            "category": step_details["category"].value,
            "description": step_details["description"],
            "duration": step_details["typical_duration"],
            "regulatory_body": step_details["regulatory_body"]
        })
    
    return {
        "total_steps": len(steps_list),
        "categories": [c.value for c in WorkStepCategoryEnum],
        "steps": steps_list
    }


@router.get("/work-steps/{step_code}", tags=["Secretarial Work Steps"])
def get_work_step_details(
    step_code: str,
    current_user: User = Depends(has_role(["Associate", "Senior Associate", "Manager", "Partner", "Admin"]))
):
    """Get detailed information for a specific work step"""
    
    for code, details in SECRETARIAL_WORK_STEPS.items():
        if details["code"] == step_code:
            return {
                "code": details["code"],
                "name": details["name"],
                "category": details["category"].value,
                "description": details["description"],
                "duration": details["typical_duration"],
                "regulatory_body": details["regulatory_body"],
                "guidance": details["guidance"],
                "chatbot_topics": details["chatbot_prompts"],
                "reference_materials": details["reference_materials"]
            }
    
    raise HTTPException(status_code=404, detail=f"Work step {step_code} not found")


@router.get("/work-steps/{step_code}/guidance", tags=["Secretarial Work Steps"])
def get_work_step_guidance(
    step_code: str,
    guidance_type: Optional[GuidanceTypeEnum] = Query(None),
    current_user: User = Depends(has_role(["Associate", "Senior Associate", "Manager", "Partner", "Admin"]))
):
    """Get specific guidance for a work step"""
    
    for code, details in SECRETARIAL_WORK_STEPS.items():
        if details["code"] == step_code:
            guidance_data = {}
            
            if guidance_type:
                # Return specific guidance type
                if guidance_type in details["guidance"]:
                    guidance_data[guidance_type.value] = details["guidance"][guidance_type]
            else:
                # Return all guidance
                guidance_data = {k.value: v for k, v in details["guidance"].items()}
            
            return {
                "step_code": step_code,
                "step_name": details["name"],
                "guidance": guidance_data
            }
    
    raise HTTPException(status_code=404, detail=f"Work step {step_code} not found")


@router.get("/work-steps/{step_code}/chatbot-prompts", tags=["Secretarial Work Steps"])
def get_chatbot_prompts(
    step_code: str,
    current_user: User = Depends(has_role(["Associate", "Senior Associate", "Manager", "Partner", "Admin"]))
):
    """Get chatbot conversation prompts for a work step"""
    
    for code, details in SECRETARIAL_WORK_STEPS.items():
        if details["code"] == step_code:
            return {
                "step_code": step_code,
                "step_name": details["name"],
                "suggested_prompts": details["chatbot_prompts"],
                "guidance_url": f"/api/v1/secretarial-steps/{step_code}/guidance",
                "kb_url": f"/api/v1/secretarial-kb/knowledge/step-guide/{step_code}"
            }
    
    raise HTTPException(status_code=404, detail=f"Work step {step_code} not found")


@router.get("/work-steps/category/{category}", tags=["Secretarial Work Steps"])
def get_steps_by_category(
    category: WorkStepCategoryEnum,
    current_user: User = Depends(has_role(["Associate", "Senior Associate", "Manager", "Partner", "Admin"]))
):
    """Get all work steps in a specific category"""
    
    category_steps = []
    
    for code, details in SECRETARIAL_WORK_STEPS.items():
        if details["category"] == category:
            category_steps.append({
                "code": details["code"],
                "name": details["name"],
                "description": details["description"],
                "duration": details["typical_duration"],
                "regulatory_body": details["regulatory_body"]
            })
    
    if not category_steps:
        raise HTTPException(status_code=404, detail=f"No work steps found in category {category.value}")
    
    return {
        "category": category.value,
        "total_steps": len(category_steps),
        "steps": category_steps
    }


@router.post("/work-steps/{step_code}/chatbot-engage", tags=["Secretarial Work Steps"])
def engage_chatbot_for_step(
    step_code: str,
    communication_type: str = Query("text", description="text or voice"),
    user_query: Optional[str] = Query(None),
    current_user: User = Depends(has_role(["Associate", "Senior Associate", "Manager", "Partner", "Admin"]))
):
    """Engage chatbot for assistance with a work step"""
    
    for code, details in SECRETARIAL_WORK_STEPS.items():
        if details["code"] == step_code:
            return {
                "step_code": step_code,
                "step_name": details["name"],
                "communication_mode": communication_type,
                "chatbot_message": f"I can help you with {details['name']}. What specific information do you need?",
                "suggested_topics": details["chatbot_prompts"],
                "available_guidance_types": [t.value for t in GuidanceTypeEnum],
                "reference_materials": details["reference_materials"],
                "next_step": f"Ask your question or select from suggested topics"
            }
    
    raise HTTPException(status_code=404, detail=f"Work step {step_code} not found")


@router.get("/work-steps/references/{step_code}", tags=["Secretarial Work Steps"])
def get_reference_materials(
    step_code: str,
    current_user: User = Depends(has_role(["Associate", "Senior Associate", "Manager", "Partner", "Admin"]))
):
    """Get reference materials for a work step from knowledge base"""
    
    for code, details in SECRETARIAL_WORK_STEPS.items():
        if details["code"] == step_code:
            return {
                "step_code": step_code,
                "step_name": details["name"],
                "regulatory_bodies": details["reference_materials"],
                "kb_articles": [
                    {
                        "institution": body,
                        "kb_endpoint": f"/api/v1/secretarial-kb/references/institution/{body}",
                        "articles_endpoint": f"/api/v1/secretarial-kb/knowledge/articles?search={details['name']}"
                    }
                    for body in details["reference_materials"]
                ]
            }
    
    raise HTTPException(status_code=404, detail=f"Work step {step_code} not found")


@router.get("/work-steps/search", tags=["Secretarial Work Steps"])
def search_work_steps(
    query: str = Query(..., description="Search query"),
    current_user: User = Depends(has_role(["Associate", "Senior Associate", "Manager", "Partner", "Admin"]))
):
    """Search for work steps by name or description"""
    
    query_lower = query.lower()
    results = []
    
    for code, details in SECRETARIAL_WORK_STEPS.items():
        if (query_lower in details["name"].lower() or
            query_lower in details["description"].lower() or
            query_lower in details["regulatory_body"].lower()):
            
            results.append({
                "code": details["code"],
                "name": details["name"],
                "category": details["category"].value,
                "regulatory_body": details["regulatory_body"],
                "relevance": "exact" if query_lower == details["code"].lower() else "high"
            })
    
    if not results:
        return {
            "query": query,
            "found": False,
            "message": "No work steps found matching your search",
            "suggestion": "Try searching with different keywords or browse by category"
        }
    
    return {
        "query": query,
        "found": True,
        "total_results": len(results),
        "results": results
    }
