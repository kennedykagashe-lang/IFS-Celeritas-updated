# Secretarial Work Steps & Guidance System - Complete Documentation

## Overview

The **Secretarial Work Steps System** provides comprehensive, step-by-step guidance for all major secretarial compliance and registration activities required for businesses operating in Tanzania. The system integrates with the chatbot, knowledge base, and reference materials to provide users with complete information needed to navigate complex regulatory requirements.

---

## System Architecture

### 1. Work Step Categories

The system organizes work steps into 7 strategic categories:

```
1. BUSINESS_REGISTRATION
   - Company registration with BRELA
   - Business license acquisition
   - CRB & ERB registration
   
2. EMPLOYMENT_COMPLIANCE
   - WCF & NSSF registration
   - Employee ERB/CRB renewal
   - Employee visa & work permits
   
3. ENVIRONMENTAL_COMPLIANCE
   - NEMC license registration
   - Environmental impact assessments
   
4. FINANCIAL_REGISTRATION
   - Foreign loan registration with BOT
   - Microfinance license acquisition
   
5. IMMIGRATION_COMPLIANCE
   - Employee visas & work permits
   - Student visas
   - Interim passes
   
6. TAX_COMPLIANCE
   - TIN registration (company & employees)
   - Tax clearance certificates
   - Stamp duty assessments
   
7. SPECIAL_LICENSES
   - Mining dealer registration
   - Special mining licenses
```

---

## Complete Work Steps Library

### 1. BRELA Registration (BR01)
- **Category:** Business Registration
- **Name:** Company Registration and Regular Updates in BRELA ORS
- **Duration:** 2-4 weeks
- **Regulatory Body:** BRELA

**Key Components:**
- Overview: Legal business registration process
- Requirements: Documents, information needed
- Process Steps: 6 detailed steps (name reservation → approval)
- Documents Needed: Complete checklist with 8 items
- Timeline: Week-by-week breakdown
- Costs: Detailed fee structure (TZS 10K-2M total)
- Regulatory Body Contact: Phone, email, website
- Troubleshooting: Common issues and solutions

**Chatbot Integration:** 6 suggested prompts for user engagement

---

### 2. WCF & NSSF Registration (BR02)
- **Category:** Employment Compliance
- **Name:** Company WCF and NSSF Registration
- **Duration:** 1-2 weeks
- **Regulatory Body:** WCF/NSSF

**Key Information:**
- WCF: Workers' Compensation Fund (mandatory for all companies with employees)
- NSSF: National Social Security Fund (11% contribution: 5% employer, 6% employee)
- Registration: 2-5 days for each body
- Monthly Obligations: Premium payments due by 15th of following month
- Costs: Premium based on payroll, NSSF 11% of salary

---

### 3. NEMC License Registration (EC01)
- **Category:** Environmental Compliance
- **Name:** NEMC License Registration
- **Duration:** 2-6 weeks
- **Regulatory Body:** NEMC

**Special Features:**
- Environmental Impact Assessment (EIA) may be required
- Consultant engagement for complex projects
- Regulatory approval process with site inspection
- Annual renewal requirement

---

### 4. CRB & ERB Registration (CR01)
- **Category:** Business Registration
- **Name:** Company CRB and ERB License Registration
- **Duration:** 1-2 weeks
- **Regulatory Bodies:** CRB/ERB

**Regulatory Functions:**
- **CRB:** Maintains credit information and borrowing history
- **ERB:** Regulates employment relations and workplace disputes

---

### 5. Employee ERB & CRB Renewal (CR02)
- **Category:** Employment Compliance
- **Name:** Employees ERB and CRB License Renewal
- **Duration:** 1 week

**Focus:** Annual renewal of employee credentials with both bodies

---

### 6. Business License (BL01)
- **Category:** Business Registration
- **Name:** Company Business License Registration
- **Duration:** 2-4 weeks
- **Regulatory Body:** Local Council/BRELA

**Process:** Application → Inspection → Approval → Annual Renewal

---

### 7. Mining License (SL01)
- **Category:** Special Licenses
- **Name:** Mining Dealers and Special Mining License Registration
- **Duration:** 4-8 weeks

**Covers:**
- Mining dealer registration
- Exploration license
- Production license
- Community agreements (where required)

---

### 8. Foreign Loan Registration (FR01)
- **Category:** Financial Registration
- **Name:** Company Registration of Foreign Loans with BOT
- **Duration:** 1-2 weeks
- **Regulatory Body:** Bank of Tanzania

**Purpose:** Currency management and compliance with foreign exchange regulations

---

### 9. Microfinance License (FR02)
- **Category:** Financial Registration
- **Name:** Company Registration of Microfinance Licenses
- **Duration:** 6-12 weeks
- **Regulatory Body:** Bank of Tanzania

**Complex Process:**
- Minimum capital requirements (TZS 500M - 5B)
- On-site inspections
- Annual regulatory reporting
- Compliance monitoring

---

### 10. TIN Registration (TX01)
- **Category:** Tax Compliance
- **Name:** Company TIN Registration and Foreign Employees TIN Registration
- **Duration:** 1 week
- **Regulatory Body:** Tanzania Revenue Authority (TRA)

**Key Points:**
- TIN: Tax Identification Number (11 digits)
- Free registration, valid for life
- Required before business operations
- Separate TIN for foreign employees

---

### 11. Employee Visas & Work Permits (IM01)
- **Category:** Immigration Compliance
- **Name:** Employee VISAs, Residence and Work Permit
- **Duration:** 2-4 weeks
- **Regulatory Body:** Immigration Department

**Process Phases:**
1. Pre-arrival (company authorization)
2. Arrival (entry visa)
3. Post-arrival (residence/work permit)
4. Annual renewal

---

### 12. Student & Interim Passes (IM02)
- **Category:** Immigration Compliance
- **Name:** Student and Interim Pass
- **Duration:** 1-3 weeks
- **Regulatory Body:** Immigration Department

**Covers:**
- Student visas for education
- Interim passes for temporary visitors
- Not employment-related

---

### 13. Tax Clearance & Stamp Duty (TX02)
- **Category:** Tax Compliance
- **Name:** Tax Clearance and Stamp Duty Assessment
- **Duration:** 1-2 weeks
- **Regulatory Body:** Tanzania Revenue Authority (TRA)

**Two Main Components:**
1. **Tax Clearance:** Proof all tax obligations met
2. **Stamp Duty:** Tax on legal documents (1-2% of transaction value)

---

## API Endpoints

### 1. List All Work Steps
```
GET /api/v1/secretarial-steps/work-steps/all
Query Parameters: category (optional)
Returns: Complete list with filtering capability
```

### 2. Get Work Step Details
```
GET /api/v1/secretarial-steps/work-steps/{step_code}
Example: /api/v1/secretarial-steps/work-steps/BR01
Returns: Full details including all guidance, chatbot prompts, references
```

### 3. Get Specific Guidance
```
GET /api/v1/secretarial-steps/work-steps/{step_code}/guidance
Query Parameters: guidance_type (OVERVIEW, REQUIREMENTS, PROCESS_STEPS, DOCUMENTS_NEEDED, TIMELINE, COSTS, REGULATORY_BODY, TROUBLESHOOTING)
Example: /api/v1/secretarial-steps/work-steps/BR01/guidance?guidance_type=REQUIREMENTS
```

### 4. Get Chatbot Prompts
```
GET /api/v1/secretarial-steps/work-steps/{step_code}/chatbot-prompts
Returns: Suggested conversation topics for the chatbot
```

### 5. Get Steps by Category
```
GET /api/v1/secretarial-steps/work-steps/category/{category}
Categories: BUSINESS_REGISTRATION, EMPLOYMENT_COMPLIANCE, ENVIRONMENTAL_COMPLIANCE, 
            FINANCIAL_REGISTRATION, IMMIGRATION_COMPLIANCE, TAX_COMPLIANCE, SPECIAL_LICENSES
```

### 6. Engage Chatbot for Step
```
POST /api/v1/secretarial-steps/work-steps/{step_code}/chatbot-engage
Query Parameters: 
  - communication_type: "text" or "voice"
  - user_query: optional user question
Returns: Chatbot context with relevant topics
```

### 7. Get Reference Materials
```
GET /api/v1/secretarial-steps/work-steps/references/{step_code}
Returns: Linked regulatory bodies and knowledge base articles
```

### 8. Search Work Steps
```
GET /api/v1/secretarial-steps/work-steps/search
Query Parameters: query (search string)
Returns: Matching work steps with relevance ranking
```

---

## Guidance Types Available

Each work step provides detailed guidance in 8 categories:

### 1. OVERVIEW
- Big picture understanding of the work step
- Why it's important
- What it accomplishes

### 2. REQUIREMENTS
- Documents needed
- Information to provide
- Eligibility criteria

### 3. PROCESS_STEPS
- Step-by-step detailed process
- Typical timelines within process
- Sequential phases

### 4. DOCUMENTS_NEEDED
- Complete checklist format
- Organized by category
- With checkboxes for tracking

### 5. TIMELINE
- Expected duration
- Important dates/deadlines
- Milestone expectations

### 6. COSTS
- Detailed fee breakdown
- Payment methods
- Total investment estimate

### 7. REGULATORY_BODY
- Contact information (phone, email, website)
- Office locations
- Online services available

### 8. TROUBLESHOOTING
- Common issues and solutions
- Rejection reasons and resolutions
- Follow-up procedures

---

## Integration with Chatbot

### How Users Engage

**Option 1: Text-based Chatbot**
- User asks about a work step
- Chatbot identifies relevant step
- Provides suggested topics
- Links to detailed guidance
- References knowledge base materials

**Option 2: Voice-enabled Chatbot**
- User speaks their question
- Speech-to-text processing
- Chatbot responds with suggested help
- Can provide information via voice
- Can escalate to text for complex details

### Chatbot Features

Each work step includes 6-10 pre-configured chatbot prompts that users can ask:

**Example (BRELA Registration):**
- "What documents do I need for BRELA registration?"
- "How long does company registration take?"
- "What is the cost of registration?"
- "How do I check my registration status?"
- "Can I register online?"
- "What should company M&A contain?"

### Chatbot Response Flow

1. **Recognition Phase**
   - Chatbot identifies work step from user query
   - Matches against available topics

2. **Guidance Phase**
   - Provides overview of step
   - Lists available information types
   - Offers suggested topics

3. **Navigation Phase**
   - Direct user to specific guidance
   - Link to knowledge base articles
   - Connect with regulatory body info

4. **Escalation Phase**
   - Complex questions → senior staff
   - Technical issues → specialists
   - Additional support → human agent

---

## Reference Materials Integration

### Knowledge Base Links

Each work step connects to:
1. **Regulatory Institution Data** (from secretarial_knowledge_base.py)
2. **Detailed Articles** (KB search)
3. **Contact Information** (direct links)
4. **Compliance Requirements** (specific to institution)

### Example Reference Path

**Work Step:** BRELA Registration (BR01)
- **Regulatory Body:** BRELA
- **KB Link:** /api/v1/secretarial-kb/references/institution/BRELA
- **Details Available:**
  - BRELA services
  - Contact: +255 22 210 9000
  - Website: www.brela.go.tz
  - Operating hours
  - Key requirements

---

## User Journey Examples

### Example 1: New Company Registration
**User Question:** "We're a new company. What do we need to do first?"

**Chatbot Flow:**
1. Identifies: Multiple related steps
2. Recommends sequence:
   - Step 1: TIN Registration (TX01) - 1 week
   - Step 2: BRELA Registration (BR01) - 2-4 weeks
   - Step 3: Business License (BL01) - 2-4 weeks
   - Step 4: Employment Setup (WCF/NSSF - BR02)

3. Provides guidance on each step
4. Links to relevant knowledge base articles
5. Offers help with documentation

### Example 2: Hiring Foreign Employees
**User Question:** "We want to hire staff from outside Tanzania. What's required?"

**Chatbot Flow:**
1. Identifies: Immigration & Employment compliance
2. Recommends sequence:
   - Step 1: TIN Registration (TX01) - for foreign employee
   - Step 2: Work Permit (IM01) - 2-4 weeks
   - Step 3: Employment Setup - ensure WCF/NSSF ready

3. Provides guidance on visa types
4. Explains sponsorship process
5. Links to immigration contact details

### Example 3: Environmental Compliance
**User Question:** "Our manufacturing facility needs environmental approval. How do we proceed?"

**Chatbot Flow:**
1. Identifies: Environmental compliance step
2. Recommends:
   - Step: NEMC License (EC01) - 2-6 weeks
   - May require: Environmental Impact Assessment
   - Optional: Consultant engagement

3. Provides detailed process steps
4. Lists documents needed
5. Links to NEMC contact and services

---

## Implementation Features

### 1. Role-Based Access
- **Access Required:** Associate level or higher
- **Permissions:** Associate, Senior Associate, Manager, Partner, Admin

### 2. Search Capability
- **Search Fields:** Name, description, regulatory body, code
- **Results:** Ranked by relevance
- **Categories:** Available as filter

### 3. Status Tracking
Work steps define status progression:
- NOT_STARTED
- IN_PROGRESS
- DOCUMENTATION_PENDING
- SUBMITTED
- UNDER_REVIEW
- APPROVED
- COMPLETED
- REJECTED
- ON_HOLD

### 4. Mobile Optimization
- Chatbot supports text and voice
- Responsive guidance layouts
- Easy document tracking
- Progress indication

### 5. Integration Points
- **Secretarial Services Module:** Links to service offerings
- **Knowledge Base:** References institutional details
- **Client Portal:** Clients can request secretarial support
- **Document Dispatch:** Can attach required documents

---

## Configuration & Customization

### Enabling/Disabling Steps

Work steps can be easily enabled or disabled based on:
- Business needs
- Regulatory requirements changes
- Service offering updates

**Implementation:** Modify `SECRETARIAL_WORK_STEPS` dictionary

### Adding New Steps

To add a new work step:

1. **Define the step code** (e.g., "CR03")
2. **Create enum values** (if adding new category)
3. **Add to SECRETARIAL_WORK_STEPS dictionary:**
   ```python
   "STEP_KEY": {
       "code": "XX##",
       "category": WorkStepCategoryEnum.CATEGORY,
       "name": "Display Name",
       "description": "Brief description",
       "typical_duration": "Duration",
       "regulatory_body": "Body Name",
       "guidance": {
           GuidanceTypeEnum.OVERVIEW: "...",
           GuidanceTypeEnum.REQUIREMENTS: "...",
           # ... etc for all 8 types
       },
       "chatbot_prompts": ["Prompt 1", "Prompt 2", ...],
       "reference_materials": ["Body1", "Body2", ...]
   }
   ```

4. **Update main.py** router registration (already done)
5. **Test endpoints** and chatbot integration

---

## Data Consistency

### Regulatory Body Names
All references to regulatory bodies use standardized names from `secretarial_knowledge_base.py`:
- BRELA
- TRA
- ERB
- CRB
- TAUSI_PORTAL
- MINISTRY_FINANCE
- MINISTRY_LABOUR
- IMMIGRATION_DEPT
- PARLIAMENT
- TIC
- NEMC
- OSHA
- NSSF
- WCF
- TFDA
- TMDA
- TFS
- TIRA
- FIRE_DEPT
- BOT

### Document Lists
All document requirements formatted consistently:
- Checkboxes for tracking
- Clear descriptions
- Organized by category

---

## Future Enhancements

### Planned Features
1. **Progress Tracking Database**
   - Track completion status of each step per client
   - Deadline reminders
   - Historical records

2. **Document Upload Integration**
   - Direct upload of required documents
   - Status tracking: Pending, Received, Verified
   - Automatic compliance verification

3. **Timeline Estimation**
   - Machine learning predictions based on historical data
   - Bottleneck identification
   - Accelerated process options

4. **Automated Checklist Generation**
   - Client-specific checklists
   - Personalized based on business type
   - Integrated with document management

5. **Notification System**
   - Deadline reminders
   - Status updates from regulatory bodies
   - Renewal notifications (annual, etc.)

6. **Integration with Document Dispatch**
   - Auto-route documents to regulatory bodies
   - Track submissions
   - Maintain submission evidence

7. **Multi-language Support**
   - Swahili translations
   - Regional customization
   - Local language chatbot support

---

## Support & Maintenance

### System Maintenance
- Regular updates for regulatory changes
- New work steps added as requirements evolve
- Contact information validation quarterly
- Guidance accuracy reviews annually

### User Support
- Chatbot help available 24/7
- Escalation to human staff for complex questions
- Knowledge base search for self-service
- Direct links to regulatory bodies for official info

---

## Summary

The Secretarial Work Steps & Guidance System provides:

✅ **13 Complete Work Steps** covering all major secretarial compliance areas
✅ **8 Guidance Types** per step with comprehensive information
✅ **Chatbot Integration** with text and voice support
✅ **Knowledge Base Links** to institutional references
✅ **Mobile-Friendly Design** for on-the-go access
✅ **Search Capability** for easy navigation
✅ **Role-Based Access Control** for security
✅ **Extensible Architecture** for future enhancements

This system empowers users to independently navigate complex regulatory requirements while having expert guidance and support available through multiple channels.
