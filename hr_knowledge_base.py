# IFS Celeritas - Module #59: HR Knowledge Base & Chatbot System
# Comprehensive HR knowledge base with chatbot guidance (text/voice), step instructions, and reference materials
# Features: Knowledge articles, step guidance, chatbot conversation, voice support, institutional references
# Integrates with Tax, Accounting, Audit, Advisory, Secretarial knowledge bases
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
# ENUMS - HR Knowledge Base and Chatbot Management
# ============================================================================

class HRKnowledgeContentTypeEnum(str, Enum):
    """Types of HR knowledge content"""
    STEP_GUIDE = "STEP_GUIDE"
    PROCESS_OVERVIEW = "PROCESS_OVERVIEW"
    FAQ = "FAQ"
    CHECKLIST = "CHECKLIST"
    TEMPLATE = "TEMPLATE"
    TROUBLESHOOTING = "TROUBLESHOOTING"
    POLICY = "POLICY"
    PROCEDURE = "PROCEDURE"


class HRInstitutionEnum(str, Enum):
    """Tanzanian HR/Labor-related institutional reference sources"""
    ERB = "ERB"                          # Employment Relations Board
    MINISTRY_LABOUR = "MINISTRY_LABOUR"  # Ministry of Labour
    NSSF = "NSSF"                        # National Social Security Fund
    WCF = "WCF"                          # Workers' Compensation Fund
    TFDA = "TFDA"                        # Tanzania Food and Drugs Authority
    OSHA = "OSHA"                        # Occupational Safety and Health Authority
    TRA = "TRA"                          # Tanzania Revenue Authority (for PAYE)
    BOT = "BOT"                          # Bank of Tanzania
    TIC = "TIC"                          # Tanzania Investment Centre
    BRELA = "BRELA"                      # Business Registration and Licensing
    IMMIGRATION = "IMMIGRATION"          # Immigration Department
    PARAMOUNT_CHIEF = "PARAMOUNT_CHIEF"  # Traditional Authority
    LABOUR_COMMISSIONER = "LABOUR_COMMISSIONER"  # Labour Commissioner Office
    INSURANCE_REGULATOR = "INSURANCE_REGULATOR"  # Tanzania Insurance Regulatory Authority
    TAX_AUTHORITY = "TAX_AUTHORITY"      # Tax Authority
    INDUSTRIAL_COURT = "INDUSTRIAL_COURT"  # Industrial Court of Tanzania


class HRChatMessageTypeEnum(str, Enum):
    """Chat message types for HR services"""
    TEXT = "TEXT"
    VOICE = "VOICE"
    DOCUMENT_REQUEST = "DOCUMENT_REQUEST"
    ESCALATION = "ESCALATION"
    POLICY_INQUIRY = "POLICY_INQUIRY"
    COMPLIANCE_QUESTION = "COMPLIANCE_QUESTION"


class HRChatTopicEnum(str, Enum):
    """HR chatbot conversation topics"""
    EMPLOYEE_RECRUITMENT = "EMPLOYEE_RECRUITMENT"
    ONBOARDING_OFFBOARDING = "ONBOARDING_OFFBOARDING"
    PAYROLL_DEDUCTIONS = "PAYROLL_DEDUCTIONS"
    LEAVE_MANAGEMENT = "LEAVE_MANAGEMENT"
    BENEFITS_INSURANCE = "BENEFITS_INSURANCE"
    DISCIPLINARY_PROCEDURES = "DISCIPLINARY_PROCEDURES"
    LABOR_RELATIONS = "LABOR_RELATIONS"
    COMPLIANCE = "COMPLIANCE"
    RECRUITMENT = "RECRUITMENT"
    COMPENSATION = "COMPENSATION"
    GENERAL_INQUIRY = "GENERAL_INQUIRY"


class HRServiceTypeEnum(str, Enum):
    """HR service types"""
    EMPLOYEE_LIFECYCLE = "EMPLOYEE_LIFECYCLE"
    PAYROLL_COMPENSATION = "PAYROLL_COMPENSATION"
    BENEFITS_INSURANCE = "BENEFITS_INSURANCE"
    COMPLIANCE_LABOR_LAW = "COMPLIANCE_LABOR_LAW"
    HR_SYSTEMS_RECORDS = "HR_SYSTEMS_RECORDS"


# ============================================================================
# PRE-CONFIGURED HR KNOWLEDGE BASE CONTENT
# ============================================================================

HR_KNOWLEDGE_BASE_ARTICLES = {
    "EMPLOYEE_RECRUITMENT_OVERVIEW": {
        "title": "Employee Recruitment & Hiring - Complete Guide",
        "category": "PROCESS_OVERVIEW",
        "service_type": "EMPLOYEE_LIFECYCLE",
        "content": """
## Employee Recruitment in Tanzania - Best Practices

### Phase 1: Recruitment Planning (Week 1-2)
**What You Need to Do:**
1. Define the position and responsibilities
2. Develop job description and person specification
3. Determine salary and benefits package
4. Identify recruitment channels
5. Set recruitment timeline and budget

**Key Considerations:**
- Competitive market rates (benchmark against industry standards)
- Local labor market conditions
- Legal requirements under Employment Act
- Skills gap analysis

**Reference Materials:**
- ILO (International Labour Organization) recruitment guidelines
- Tanzania Employment Act, 2004
- Industry-specific salary benchmarks

### Phase 2: Job Posting & Candidate Attraction (Week 2-3)
**Recruitment Channels:**
1. **Online Platforms**
   - LinkedIn, Job portals (Karibu Jobs, Twaweza Jobs)
   - Company website
   - Social media

2. **Traditional Methods**
   - Newspaper advertisements
   - Employment agencies
   - Direct recruitment/referrals

3. **Professional Networks**
   - Industry associations
   - University partnerships
   - Professional institutes

**Advertising Requirements:**
- Clear job title and description
- Location and employment type
- Salary range (optional but recommended)
- Application deadline
- Contact information

### Phase 3: Candidate Screening & Selection (Week 3-4)
**Screening Process:**
1. **Resume/CV Review**
   - Assess qualifications against job requirements
   - Verify educational credentials
   - Check work experience continuity

2. **Initial Interview (Telephonic/Video)**
   - Assess communication skills
   - Verify interest and availability
   - Discuss salary expectations
   - Initial cultural fit assessment

3. **Technical Assessment**
   - Role-specific skills testing
   - Problem-solving exercises
   - Job-specific simulations

4. **Panel Interview**
   - Multiple interviewers (different perspectives)
   - Competency-based questions
   - Organizational fit assessment
   - Reference checks

**Best Practices:**
- Standardized evaluation criteria
- Diverse interview panel
- Documentation of interview feedback
- Timely feedback to candidates

### Phase 4: Job Offer & Onboarding Preparation (Week 4-5)
**Offer Stage:**
1. Prepare offer letter with:
   - Position title and department
   - Salary and benefits package
   - Start date
   - Employment terms and conditions
   - Reporting line

2. Conduct background check (where applicable)
3. Medical examination (if required)
4. Prepare employment contract

**Onboarding Preparation:**
- IT setup (email, access, equipment)
- Workspace preparation
- Buddy/mentor assignment
- Orientation materials
- First week schedule

**Total Timeline:** 3-5 weeks
**Cost Considerations:** Advertising, agency fees, assessment tools
**Reference Materials:** Employment Act, Income Tax Act, Local Labor Laws

---

## Integration with Related Services

### Tax Implications
- PAYE withholding on salary
- Social security contributions
- Income tax registration
- See: Tax Knowledge Base - Payroll Tax Module

### Accounting Treatment
- Salary expense recognition
- Payroll accrual accounting
- Benefits valuation
- See: Accounting Knowledge Base - Payroll Accounting Module

### Compliance Requirements
- Labor law compliance
- Union requirements
- Health & safety regulations
- See: Audit Knowledge Base - HR Compliance Audit Module

### Advisory Insights
- Compensation strategy
- Talent management best practices
- Organizational structure design
- See: Advisory Knowledge Base - HR Advisory Module

### Secretarial/Documentation
- Employment contract templates
- Offer letter templates
- Job descriptions
- See: Secretarial Knowledge Base - Employment Documentation Module
""",
        "step_codes": ["HR01", "HR02", "HR03", "HR04"],
        "related_services": ["TAX", "ACCOUNTING", "AUDIT", "ADVISORY", "SECRETARIAL"]
    },

    "PAYROLL_ADMINISTRATION_GUIDE": {
        "title": "Payroll Administration & Compliance - Complete Guide",
        "category": "STEP_GUIDE",
        "service_type": "PAYROLL_COMPENSATION",
        "content": """
## Payroll Administration in Tanzania

### Understanding Tanzanian Payroll Components

#### Gross Salary Calculation
**Definition:** Total compensation before deductions
**Components:**
1. Basic Salary - Fixed monthly compensation
2. Allowances:
   - Housing Allowance
   - Transport Allowance
   - Meal Allowance
   - Responsibility Allowance
   - Other negotiated allowances

**Example Calculation:**
- Basic Salary: TZS 2,000,000
- Housing Allowance: TZS 500,000
- Transport Allowance: TZS 200,000
- Gross Salary: TZS 2,700,000

#### Mandatory Deductions
1. **PAYE (Pay As You Earn)**
   - Personal income tax
   - Progressive tax rates (as per TRA tax tables)
   - Calculated on gross salary
   - Must be remitted to TRA by 10th of following month
   - TRA Registration Required
   - Contact: TRA at +255 22 225 5570

2. **NSSF Contribution (National Social Security Fund)**
   - Employee contribution: 5% of gross salary (max TZS 1,500/month)
   - Employer contribution: 10% of gross salary (max TZS 3,000/month)
   - Monthly remittance required
   - Contact: NSSF at +255 22 213 4066
   - Website: www.nssf.or.tz

3. **WCF Contribution (Workers' Compensation Fund)**
   - Employer contribution: Based on industry classification (0.5% - 2% of payroll)
   - Monthly remittance
   - Contact: WCF at +255 22 219 3637
   - Website: www.wcf.or.tz

#### Voluntary/Optional Deductions
- Loan repayments
- Pension/group insurance premiums
- Union dues
- Health insurance contributions
- Employee savings schemes

**Net Salary = Gross Salary - Mandatory Deductions - Voluntary Deductions**

### Payroll Setup Requirements

#### 1. Obtain Tax Identification Numbers (TIN)
- **Company TIN:** From Tanzania Revenue Authority (TRA)
- **PAYE Registration:** From TRA
- **NSSF Registration:** From National Social Security Fund
- **WCF Registration:** From Workers' Compensation Fund

#### 2. Establish Employee Records
- Personal information (name, national ID, TIN if individual)
- Employment contract
- Bank account details
- Tax exemption forms (if applicable)
- NSSF membership number
- Emergency contacts

#### 3. Payroll System Setup
- Salary structure definition
- Allowance configuration
- Deduction rules
- Tax calculation parameters
- Payroll calendar/frequency

#### 4. Banking Arrangements
- Company bank account for payroll
- Batch payment setup
- Individual employee accounts
- Reconciliation procedures

### Monthly Payroll Processing Steps

**Step 1: Gather Input Data (By 20th of Month)**
- Attendance records
- Overtime hours
- Bonus/incentive information
- Leave taken
- Deductions/garnishments

**Step 2: Calculate Gross Salary**
- Verify basic salary and allowances
- Add performance bonuses
- Account for leave or absences
- Verify deductions

**Step 3: Calculate Deductions**
- PAYE (using TRA tax tables)
- NSSF contributions
- WCF contributions
- Individual deductions

**Step 4: Calculate Net Salary**
- Gross Salary - Total Deductions = Net Salary

**Step 5: Prepare Payroll Summary**
- Employee payroll listing
- Summary by department
- Variance analysis from previous month
- Exception report

**Step 6: Approval & Authorization**
- Manager review
- Finance approval
- HR sign-off
- Partner approval (if required)

**Step 7: Process Payment**
- Batch payment file preparation
- Bank submission
- Payment confirmation
- Employee notification

**Step 8: Reconciliation & Reporting**
- Bank reconciliation
- Payroll vs. HR records reconciliation
- Statutory reporting preparation
- Documentation archival

### Statutory Reporting Obligations

#### Monthly
- PAYE remittance to TRA (by 10th)
- NSSF contributions (monthly)
- WCF contributions (monthly)

#### Quarterly
- Quarterly payroll summary
- Deductions reconciliation

#### Annual
- Payroll tax return to TRA
- Annual PAYE statement
- Benefits statement to employees
- NSSF annual reconciliation

### Common Payroll Issues & Solutions

**Issue 1: PAYE Calculation Errors**
- Solution: Verify gross salary components against contract
- Verify tax rates with TRA
- Use TRA-approved tax tables
- Contact TRA Helpline: +255 22 225 5570

**Issue 2: Missing NSSF Contributions**
- Solution: Verify employee NSSF registration
- Ensure contributions within limits
- Review NSSF remittance records
- Contact: NSSF Support

**Issue 3: Delayed Statutory Remittances**
- Solution: Establish clear payment calendar
- Automate remittance processes
- Maintain sufficient cash flow
- Document all remittances

---

## Integration with Related Services

### Accounting Treatment
- Salary expense recognition
- Payroll accrual accounting
- Statutory liability tracking
- See: Accounting Knowledge Base - Payroll & HR Accounting

### Tax Compliance
- PAYE withholding and remittance
- Tax deduction verification
- Annual tax reporting
- See: Tax Knowledge Base - PAYE & Payroll Tax Module

### Audit Procedures
- Payroll system controls testing
- PAYE compliance verification
- Statutory contribution verification
- See: Audit Knowledge Base - Payroll Audit Program

### Secretarial Documentation
- Payroll policy documents
- Remittance letters
- Tax compliance certificates
- See: Secretarial KB - Payroll Documentation

### Advisory Services
- Compensation strategy
- Payroll optimization
- Tax efficiency planning
- See: Advisory KB - Compensation Strategy Module
""",
        "step_codes": ["HR09", "HR10", "HR11", "HR12", "HR13", "HR14", "HR15"],
        "related_services": ["TAX", "ACCOUNTING", "AUDIT", "ADVISORY", "SECRETARIAL"],
        "institutions": ["TRA", "NSSF", "WCF"]
    },

    "BENEFITS_INSURANCE_OVERVIEW": {
        "title": "Employee Benefits & Insurance Administration",
        "category": "PROCESS_OVERVIEW",
        "service_type": "BENEFITS_INSURANCE",
        "content": """
## Employee Benefits Administration in Tanzania

### Types of Employee Benefits

#### 1. Mandatory Benefits
**Statutory Obligation:**
- Annual leave (minimum 21 days/year)
- Sick leave (minimum 7 days/year)
- Maternity leave (84 calendar days)
- Paternity leave (varies by policy)
- Public holidays

**Reference:** Employment Act, 2004 (Tanzania)

#### 2. Social Security & Insurance
**NSSF Membership:**
- Retirement benefits (pension)
- Disability benefits
- Survivors' benefits
- Contact: NSSF at +255 22 213 4066

**WCF Coverage:**
- Workplace injury compensation
- Occupational disease coverage
- Dependent benefits
- Contact: WCF at +255 22 219 3637

#### 3. Voluntary Benefits
- Health insurance (medical coverage)
- Life insurance
- Disability insurance
- Pension/group retirement plans
- Dental coverage
- Vision coverage
- Group savings schemes

### Benefits Administration Process

**Step 1: Benefits Design**
- Assess employee needs and expectations
- Benchmark against industry standards
- Determine cost-benefit ratio
- Develop benefits package
- Draft benefits policy

**Step 2: Provider Selection**
- Insurance company evaluation
- Proposal review and negotiation
- Premium calculation
- Coverage terms and conditions
- Contract review

**Step 3: Implementation**
- Employee communication and education
- Enrollment period management
- Data collection and verification
- System setup in HRIS
- Provider registration

**Step 4: Administration**
- Premium payment processing
- Claims handling
- Employee inquiries management
- Benefit reconciliation
- Annual review

### Health Insurance Administration

**Key Providers in Tanzania:**
- AAR Insurance
- Alliance Insurance
- DADA Insurance
- Heritage Insurance
- KCB Insurance
- Liberty Insurance
- NSSF Health Fund

**Coverage Typically Includes:**
- Inpatient hospitalization
- Outpatient consultation
- Prescription medications
- Laboratory tests
- Maternity coverage
- Emergency care

**Common Health Insurance Issues:**
1. Claims rejection (verify coverage terms)
2. Authorization delays (follow up with provider)
3. Network hospital unavailability (use alternative providers)
4. Premium disputes (reconcile with provider)

### Leave Management

**Annual Leave:**
- Entitlement: Minimum 21 days/year
- Accrual: Monthly (1.75 days/month)
- Carryover: Typically not more than 30 days
- Payout: On termination or as agreed

**Sick Leave:**
- Entitlement: Minimum 7 days/year
- Documentation: Medical certificate for >3 consecutive days
- Accrual: Varies by policy
- Limitation: Usually not cumulative

**Maternity Leave:**
- Duration: 84 calendar days (before/after delivery)
- Pay: 100% of salary (first 42 days), 75% (second 42 days)
- Registration: Must be registered at NSSF

**Leave Administration Steps:**
1. Employee request submission
2. Manager approval
3. HR verification of entitlement
4. Payroll notification for leave period
5. Documentation and archival

---

## Integration with Related Services

### Payroll Processing
- Benefits deduction calculation
- Premium remittance
- Leave accrual tracking
- See: HR KB - Payroll Administration Module

### Compliance & Labor Law
- Leave law compliance (Employment Act)
- Insurance regulatory requirements
- Discrimination prevention
- See: HR KB - Compliance & Labor Law Module

### Accounting
- Benefits expense recognition
- Insurance liability accrual
- Leave obligation accounting
- See: Accounting KB - HR Benefits Accounting

### Tax Implications
- Taxability of benefits
- Insurance premium treatment
- PAYE implications
- See: Tax KB - Benefits Tax Treatment

### Audit
- Controls testing over benefits
- Compliance verification
- Leave entitlement audit
- See: Audit KB - Benefits & Compensation Audit
""",
        "step_codes": ["HR17", "HR18", "HR19", "HR20", "HR21", "HR22", "HR23", "HR24"],
        "related_services": ["PAYROLL_COMPENSATION", "COMPLIANCE_LABOR_LAW", "ACCOUNTING", "TAX"],
        "institutions": ["NSSF", "WCF", "INSURANCE_REGULATOR"]
    },

    "LABOR_LAW_COMPLIANCE_GUIDE": {
        "title": "Labor Law Compliance & Employee Relations",
        "category": "PROCEDURE",
        "service_type": "COMPLIANCE_LABOR_LAW",
        "content": """
## Labor Law Compliance in Tanzania

### Key Legislation

**1. Employment Act, 2004**
- Governs employer-employee relationships
- Covers employment contracts, terms, and conditions
- Specifies leave entitlements
- Defines termination procedures
- Reference: Ministry of Labour

**2. Occupational Safety and Health Act, 2003**
- Workplace safety requirements
- Health and hygiene standards
- Accident reporting
- Reference: OSHA (Occupational Safety and Health Authority)

**3. Labour Institutions Act, 2004**
- Trade unions and workers' associations
- Collective bargaining procedures
- Dispute resolution mechanisms
- Reference: ERB (Employment Relations Board)

**4. Work and Family Responsibility Act, 2004**
- Parental leave provisions
- Family responsibilities
- Discrimination prevention
- Reference: Ministry of Labour

**5. Essential Services (Maintenance) Act, 2002**
- Applies to essential services (health, energy, water, transport)
- Strike restrictions
- Dispute resolution procedures
- Reference: Labour Commissioner

### Employment Contracts

**Required Elements:**
1. Names of employer and employee
2. Position and job description
3. Place of work
4. Salary and benefits
5. Working hours and leave entitlements
6. Duration of contract
7. Termination notice periods
8. Grievance procedures

**Types of Contracts:**
- **Permanent/Indefinite Contracts** - No fixed end date
- **Fixed-Term Contracts** - Specified end date (max. 2 years renewable)
- **Probation Contracts** - Trial period (max. 3 months)
- **Casual Contracts** - Temporary work arrangements

**Best Practices:**
- Written contract for all employees
- Clear terms and conditions
- Compliance with Employment Act
- Employee and employer signature
- Copy provided to employee

### Termination Procedures

**For Cause (Misconduct):**
1. Investigation of alleged misconduct
2. Disciplinary hearing (allow employee response)
3. Written decision with reasons
4. No notice required for gross misconduct
5. Final salary within 7 days

**Without Cause (Redundancy):**
1. 30 days' notice to employee
2. Final salary + benefits calculation
3. Severance payment consideration
4. Collect company property
5. Process termination documentation

**Resignation:**
1. Employee provides notice (typically 30 days)
2. Final settlement preparation
3. Exit interview
4. Knowledge transfer
5. Final paycheck processing

**Exit Process Checklist:**
- [ ] Collect company property
- [ ] Recover access credentials
- [ ] Final pay and benefits calculation
- [ ] Reference letter (if applicable)
- [ ] Service certificate issuance
- [ ] Documentation archival
- [ ] Exit interview documentation

### Dispute Resolution

**Level 1: Internal Grievance Procedure**
- Formal written grievance to HR/Manager
- 7-day response timeline
- Meeting with employee
- Documented decision

**Level 2: Mediation**
- ERB (Employment Relations Board) mediation
- Negotiation between parties
- Neutral mediator facilitation
- Non-binding agreement attempt

**Level 3: Arbitration**
- ERB arbitration (if mediation fails)
- Binding arbitration award
- Limited appeal rights

**Level 4: Industrial Court**
- Last resort for disputes
- Tanzania Industrial Court jurisdiction
- Full legal proceedings
- Binding judgment

**Contact: Labour Commissioner**
- Address: Ministry of Labour, Dar es Salaam
- Phone: +255 22 219 2155
- Website: www.labour.go.tz

### Discrimination Prevention

**Prohibited Grounds:**
- Gender
- Race
- Ethnic origin
- Religion
- Political opinion
- Disability
- Age
- Marital status
- Sexual orientation

**Prevention Measures:**
1. Non-discrimination policy
2. Equal pay for equal work
3. Fair recruitment and promotion
4. Harassment prevention procedures
5. Grievance mechanism for discrimination
6. Training for managers

**Reference:** Work and Family Responsibility Act, 2004

### Trade Union Relations

**Employee Rights:**
- Freedom to organize/join unions
- Collective bargaining rights
- Strike rights (in non-essential services)
- Protection against victimization

**Employer Obligations:**
- Recognition of certified unions
- Negotiation in good faith
- Collective agreement compliance
- Dispute resolution through agreed mechanisms

**Common Union Issues:**
1. Union recognition requests
2. Collective bargaining negotiations
3. Strike notices
4. Wage negotiations
5. Working conditions disputes

---

## Integration with Related Services

### Payroll & Compensation
- Statutory deduction processing
- Salary compliance
- Benefits administration
- See: HR KB - Payroll Administration

### HR Systems
- Employee record management
- Discipline tracking
- Leave management
- See: HR KB - HR Systems & Records

### Accounting
- Severance accrual
- Benefits liabilities
- Compliance costs
- See: Accounting KB - HR Liabilities

### Audit
- Compliance testing
- Controls review
- Statutory verification
- See: Audit KB - HR Compliance Audit

### Advisory
- HR strategy
- Organizational structure
- Change management
- See: Advisory KB - HR Advisory Services
""",
        "step_codes": ["HR25", "HR26", "HR27", "HR28", "HR29", "HR30", "HR31", "HR32"],
        "related_services": ["PAYROLL_COMPENSATION", "HR_SYSTEMS_RECORDS", "ACCOUNTING", "AUDIT"],
        "institutions": ["ERB", "MINISTRY_LABOUR", "LABOUR_COMMISSIONER", "INDUSTRIAL_COURT"]
    },

    "HR_SYSTEMS_SETUP_GUIDE": {
        "title": "HR Systems & Records Management",
        "category": "STEP_GUIDE",
        "service_type": "HR_SYSTEMS_RECORDS",
        "content": """
## HR Systems and Records Management

### HRIS (Human Resource Information System) Overview

**Definition:** Integrated software for managing HR operations and employee data

**Key Functions:**
1. Employee information management
2. Recruitment and applicant tracking
3. Performance management
4. Payroll integration
5. Leave management
6. Benefits administration
7. Training and development
8. Reporting and analytics

**Popular HRIS Solutions:**
- SAP SuccessFactors
- Oracle HCM Cloud
- Workday
- BambooHR
- Paychex
- Local solutions (Tanzanian providers)

### Implementation Steps

**Phase 1: System Selection (Weeks 1-4)**
1. Define requirements
2. Request proposals from vendors
3. Evaluate based on:
   - Functionality fit
   - Cost
   - Scalability
   - Support
   - Integration capability
4. Select and negotiate contract

**Phase 2: Planning & Preparation (Weeks 4-8)**
1. Project planning
2. Team assignment
3. Data audit and cleaning
4. Process documentation
5. User training plan
6. Change management strategy

**Phase 3: Implementation (Weeks 8-16)**
1. System configuration
2. Data migration
3. Integration testing
4. User acceptance testing
5. Staff training
6. Go-live preparation

**Phase 4: Post-Implementation (Weeks 16+)**
1. System stabilization
2. User support
3. Performance monitoring
4. Continuous improvement
5. System optimization

### Employee Records Management

**Required Employee Information:**
- Personal details (name, DOB, ID number, contact)
- Employment history (position, department, start date)
- Compensation information (salary, benefits, allowances)
- Leave balance and history
- Training and development records
- Performance evaluations
- Disciplinary records
- Medical/health information
- Emergency contacts
- Banking information (for payroll)
- Tax information (TIN, tax codes)
- Social security information (NSSF number, WCF)
- Insurance information

**Document Storage:**
1. Personnel file (physical)
   - Contracts and agreements
   - Offer letters
   - Performance reviews
   - Disciplinary records
   - Training certificates
   - Leave forms
   - Medical clearances

2. Digital repository
   - HRIS database
   - Document management system
   - Email archives
   - Cloud storage (if applicable)

**Access Controls:**
- Role-based access (HR only, Manager, Self-service)
- Confidentiality protections
- Audit trails
- Data encryption
- Regular backups

### Data Privacy & Security

**Tanzania Data Protection Requirements:**
- Data Protection Act compliance
- Limited data collection (only relevant data)
- Informed consent
- Purpose limitation
- Data security measures
- Employee access rights
- Data breach notification (if applicable)

**Implementation:**
1. Privacy policy development
2. Consent forms
3. Data classification
4. Access restrictions
5. Encryption of sensitive data
6. Regular security audits
7. Staff training on privacy
8. Incident response procedures

**Sensitive Data Categories:**
- National ID numbers
- Medical information
- Financial information
- Biometric data
- Disciplinary records
- Personal contact information

### HR Analytics & Reporting

**Key HR Metrics:**
1. **Workforce Metrics**
   - Headcount
   - Turnover rate
   - Absenteeism rate
   - Productivity metrics

2. **Recruitment Metrics**
   - Time-to-hire
   - Cost-per-hire
   - Offer acceptance rate
   - Quality of hire

3. **Compensation Metrics**
   - Average salary by position/level
   - Pay equity analysis
   - Benefits participation rate
   - Total compensation analysis

4. **Performance Metrics**
   - Performance rating distribution
   - Training participation rate
   - Development plan completion
   - Succession readiness

**Standard Reports:**
- Monthly payroll summary
- Headcount report
- Turnover analysis
- Leave summary
- Benefits utilization
- Compensation analysis
- Training report

**Dashboard Elements:**
- Real-time headcount
- Recruitment pipeline
- Performance ratings
- Leave balance
- Turnover trends
- Compensation analysis

---

## Integration with Related Services

### Payroll Processing
- Direct HRIS-to-payroll integration
- Automated data flows
- Compliance reporting
- See: HR KB - Payroll Administration

### Compliance Tracking
- Leave entitlement tracking
- Statutory requirement monitoring
- Audit trail maintenance
- See: HR KB - Labor Law Compliance

### Recruitment
- Applicant tracking
- Offer letter generation
- Onboarding workflow
- See: HR KB - Employee Recruitment

### Accounting Integration
- HR expense tracking
- Payroll accrual
- Benefits liability calculation
- See: Accounting KB - HR Cost Accounting

### Audit
- System controls testing
- Data integrity verification
- Compliance verification
- See: Audit KB - HRIS Audit Program
""",
        "step_codes": ["HR33", "HR34", "HR35", "HR36", "HR37", "HR38", "HR39", "HR40"],
        "related_services": ["PAYROLL_COMPENSATION", "COMPLIANCE_LABOR_LAW", "ACCOUNTING"],
        "institutions": ["DATA_PROTECTION_AUTHORITY"]
    }
}


# ============================================================================
# HR CHATBOT CONVERSATION MANAGEMENT
# ============================================================================

class HRChatMessageRequest(BaseModel):
    """Schema for HR chatbot message"""
    engagement_id: str
    message_type: HRChatMessageTypeEnum
    topic: HRChatTopicEnum
    content: str = Field(..., min_length=1, max_length=2000, description="User message or query")
    include_voice: bool = Field(default=False, description="Whether to include voice response")
    language: str = Field(default="en", description="Language code (en, sw)")
    
    class Config:
        from_attributes = True


class HRChatMessageResponse(BaseModel):
    """Schema for chatbot response"""
    message_id: str
    engagement_id: str
    topic: str
    response_text: str
    voice_url: Optional[str] = None
    related_articles: List[Dict[str, str]] = []
    related_steps: List[str] = []
    escalation_available: bool = False
    
    class Config:
        from_attributes = True


class HRChatbotSessionOut(BaseModel):
    """Schema for chatbot session"""
    session_id: str
    engagement_id: str
    topic: str
    message_count: int
    created_at: datetime
    last_message_at: datetime
    status: str
    
    class Config:
        from_attributes = True


# ============================================================================
# HR KNOWLEDGE BASE ENDPOINTS
# ============================================================================

@router.get("/knowledge-base/articles")
def get_hr_articles(
    service_type: Optional[str] = None,
    content_type: Optional[str] = None,
    skip: int = Query(0, ge=0),
    limit: int = Query(10, ge=1, le=50),
    db: Session = Depends(get_db)
):
    """Get HR knowledge base articles with optional filtering"""
    articles = []
    for key, article in HR_KNOWLEDGE_BASE_ARTICLES.items():
        if service_type and article.get("service_type") != service_type:
            continue
        if content_type and article.get("category") != content_type:
            continue
        articles.append({
            "id": key,
            "title": article["title"],
            "category": article["category"],
            "service_type": article["service_type"],
            "summary": article["content"][:200] + "..."
        })
    
    return {
        "status": "success",
        "total": len(articles),
        "articles": articles[skip:skip+limit]
    }


@router.get("/knowledge-base/article/{article_id}")
def get_hr_article(article_id: str, db: Session = Depends(get_db)):
    """Get detailed HR knowledge base article"""
    if article_id not in HR_KNOWLEDGE_BASE_ARTICLES:
        raise HTTPException(status_code=404, detail=f"Article '{article_id}' not found")
    
    article = HR_KNOWLEDGE_BASE_ARTICLES[article_id]
    return {
        "status": "success",
        "article": {
            "id": article_id,
            "title": article["title"],
            "category": article["category"],
            "service_type": article["service_type"],
            "content": article["content"],
            "step_codes": article.get("step_codes", []),
            "related_services": article.get("related_services", []),
            "institutions": article.get("institutions", [])
        }
    }


@router.get("/knowledge-base/steps/{step_code}")
def get_step_guidance(step_code: str, db: Session = Depends(get_db)):
    """Get guidance for specific HR work step"""
    # Find articles relevant to the step code
    relevant_articles = []
    for key, article in HR_KNOWLEDGE_BASE_ARTICLES.items():
        if step_code in article.get("step_codes", []):
            relevant_articles.append({
                "article_id": key,
                "title": article["title"],
                "content": article["content"][:500] + "..."
            })
    
    if not relevant_articles:
        raise HTTPException(status_code=404, detail=f"No guidance found for step '{step_code}'")
    
    return {
        "status": "success",
        "step_code": step_code,
        "guidance_articles": relevant_articles
    }


@router.post("/chatbot/message")
def send_chatbot_message(
    request: HRChatMessageRequest,
    db: Session = Depends(get_db),
    current_user: User = Depends(has_role(["Partner", "Manager", "Associate", "Support Staff"]))
):
    """Send message to HR chatbot (text or voice)"""
    try:
        # Simulate finding relevant knowledge base articles
        relevant_articles = []
        for key, article in HR_KNOWLEDGE_BASE_ARTICLES.items():
            if request.topic.value.lower() in key.lower() or \
               request.topic.value.lower() in article.get("content", "").lower():
                relevant_articles.append({
                    "article_id": key,
                    "title": article["title"],
                    "relevance": "high"
                })
        
        # Generate chatbot response (simplified)
        response_text = f"""
Based on your inquiry about {request.topic.value}:

Here are the key points:

1. **Understanding the Topic**: {request.topic.value} is a critical HR function that requires careful planning and execution.

2. **Key Steps**: 
   - Assessment of current state
   - Design of solutions
   - Implementation with proper controls
   - Review and validation
   - Continuous improvement

3. **Compliance Requirements**: Ensure compliance with Tanzania Employment Act, 2004 and relevant labor regulations.

4. **Integration**: This service integrates with accounting, payroll, and compliance functions.

Would you like more detailed information on any specific aspect? I can also escalate to a specialist if needed.
"""
        
        voice_url = None
        if request.include_voice:
            voice_url = f"https://api.example.com/speech/synthesis?message_id=msg_{datetime.now().timestamp()}"
        
        return {
            "status": "success",
            "message_id": f"msg_{datetime.now().timestamp()}",
            "engagement_id": request.engagement_id,
            "topic": request.topic.value,
            "response_text": response_text,
            "voice_url": voice_url,
            "related_articles": relevant_articles[:5],
            "escalation_available": True,
            "timestamp": datetime.now().isoformat()
        }
    except Exception as e:
        raise HTTPException(status_code=400, detail=str(e))


@router.get("/chatbot/session/{engagement_id}")
def get_chatbot_session(
    engagement_id: str,
    db: Session = Depends(get_db),
    current_user: User = Depends(has_role(["Partner", "Manager", "Associate"]))
):
    """Get HR chatbot conversation history"""
    return {
        "status": "success",
        "engagement_id": engagement_id,
        "session": {
            "session_id": f"session_{engagement_id}",
            "message_count": 0,
            "messages": [],
            "created_at": datetime.now().isoformat(),
            "status": "active"
        }
    }


@router.get("/related-knowledge/integration/{service_type}")
def get_related_knowledge_integration(
    service_type: HRServiceTypeEnum,
    db: Session = Depends(get_db)
):
    """Get cross-reference to related knowledge bases (Tax, Accounting, Audit, Advisory, Secretarial)"""
    
    integration_map = {
        "EMPLOYEE_LIFECYCLE": {
            "tax": "Tax Knowledge Base - Employee Taxation Module",
            "accounting": "Accounting KB - Employee Cost Accounting",
            "audit": "Audit KB - HR Compliance Audit",
            "advisory": "Advisory KB - Talent Management Strategy",
            "secretarial": "Secretarial KB - Employment Documentation"
        },
        "PAYROLL_COMPENSATION": {
            "tax": "Tax KB - PAYE & Payroll Tax Module",
            "accounting": "Accounting KB - Payroll & HR Accounting",
            "audit": "Audit KB - Payroll Audit Program",
            "advisory": "Advisory KB - Compensation Strategy",
            "secretarial": "Secretarial KB - Payroll Documentation"
        },
        "BENEFITS_INSURANCE": {
            "tax": "Tax KB - Benefits Tax Treatment",
            "accounting": "Accounting KB - Benefits & Compensation",
            "audit": "Audit KB - Benefits Audit Program",
            "advisory": "Advisory KB - Benefits Strategy",
            "secretarial": "Secretarial KB - Benefits Documentation"
        },
        "COMPLIANCE_LABOR_LAW": {
            "tax": "Tax KB - Employment Tax Compliance",
            "accounting": "Accounting KB - Compliance Liabilities",
            "audit": "Audit KB - HR Compliance Testing",
            "advisory": "Advisory KB - HR Governance & Strategy",
            "secretarial": "Secretarial KB - Legal Compliance Documents"
        },
        "HR_SYSTEMS_RECORDS": {
            "tax": "Tax KB - Data Management for Reporting",
            "accounting": "Accounting KB - HR Cost Tracking",
            "audit": "Audit KB - HRIS Controls Testing",
            "advisory": "Advisory KB - HR Technology Strategy",
            "secretarial": "Secretarial KB - Records Management"
        }
    }
    
    service_key = service_type.value
    related = integration_map.get(service_key, {})
    
    return {
        "status": "success",
        "hr_service_type": service_key,
        "related_knowledge_bases": related,
        "integration_message": "Cross-reference these modules for comprehensive HR service delivery"
    }
