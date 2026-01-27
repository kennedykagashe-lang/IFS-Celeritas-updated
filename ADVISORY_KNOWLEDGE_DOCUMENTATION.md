# Advisory Knowledge Module Documentation

## Overview
The Advisory Knowledge Module provides **step-by-step guidance** through an **AI-powered chatbot** that supports both **text and voice input**. It covers all advisory service lines with comprehensive procedures, frameworks, and reference materials from Tanzania, East Africa, Africa, and global sources.

---

## Features

### 1. **Interactive Chatbot** (Text & Voice)
- Natural language processing for advisory queries
- Context-aware responses with relevant procedures
- Intelligent suggestions based on query intent
- Voice input support (ready for TTS integration)

### 2. **Comprehensive Advisory Procedures**
Five complete step-by-step guides:
- **Due Diligence Process** (7 steps)
- **Business Valuation** (6 steps)
- **Feasibility Study** (7 steps)
- **Strategic Planning** (7 steps)
- **Market Entry Strategy** (7 steps)

### 3. **Knowledge Base**
- **Tanzania & East Africa**: BDO, KPMG, PwC, Deloitte, EY, Africa Insight Advisors, In On Africa, Agile Africa
- **Africa Resources**: Development finance institutions, consulting platforms
- **Global Resources**: Learning platforms, research databases, management consulting insights
- **Professional Bodies**: IFAC, IMC, CIMA

---

## API Endpoints

### 1. POST `/api/v1/advisory-knowledge/chat`
**Interactive Chatbot for Advisory Queries**

**Request Body:**
```json
{
  "message": "How do I conduct due diligence?",
  "input_mode": "TEXT",
  "context": "M&A transaction for manufacturing client",
  "session_id": "optional-session-id"
}
```

**Response:**
```json
{
  "input_mode": "TEXT",
  "query": "How do I conduct due diligence?",
  "response": "**Financial Due Diligence**\n\nDue diligence is a comprehensive investigation...",
  "suggestions": [
    "Show due diligence process steps",
    "What financial ratios should I analyze?",
    "How to identify red flags?"
  ],
  "references": [
    {"name": "BDO East Africa Advisory", "url": "https://www.bdo.co.tz"}
  ],
  "procedure_steps": {
    "title": "Financial Due Diligence Process",
    "category": "DUE_DILIGENCE",
    "steps": [...]
  },
  "timestamp": "2025-01-23T10:30:00"
}
```

**Query Examples:**
- "How to conduct due diligence?"
- "Business valuation methods"
- "Strategic planning process"
- "Feasibility study for new project"
- "Market entry strategy for Tanzania"
- "M&A advisory services"
- "Market research methodologies"
- "Advisory firms in East Africa"
- "Learning resources for strategy consulting"

---

### 2. GET `/api/v1/advisory-knowledge/procedures`
**List All Advisory Procedures**

**Parameters:**
- `category` (optional): Filter by `STRATEGY`, `FINANCIAL_ADVISORY`, `M_AND_A`, `DUE_DILIGENCE`, `VALUATION`, etc.

**Response:**
```json
{
  "category": "DUE_DILIGENCE",
  "procedures": [
    {
      "id": "due_diligence",
      "title": "Financial Due Diligence Process",
      "category": "DUE_DILIGENCE",
      "steps_count": 7
    }
  ],
  "total": 1
}
```

---

### 3. GET `/api/v1/advisory-knowledge/procedures/{procedure_id}`
**Get Detailed Step-by-Step Guide**

**Example:** `/api/v1/advisory-knowledge/procedures/due_diligence`

**Response:**
```json
{
  "title": "Financial Due Diligence Process",
  "category": "DUE_DILIGENCE",
  "steps": [
    {
      "step": 1,
      "title": "Engagement Setup & Planning",
      "description": "Define scope, timeline, and assemble team.",
      "checklist": [
        "Sign engagement letter",
        "Define scope",
        "Assemble team",
        "Prepare information request list"
      ],
      "tips": "Clear scope prevents scope creep.",
      "deliverable": "Due diligence plan"
    }
  ]
}
```

**Available Procedure IDs:**
- `due_diligence` - Financial Due Diligence (7 steps)
- `business_valuation` - Business Valuation (6 steps)
- `feasibility_study` - Project Feasibility Study (7 steps)
- `strategic_planning` - Strategic Planning (7 steps)
- `market_entry` - Market Entry Strategy (7 steps)

---

### 4. GET `/api/v1/advisory-knowledge/resources`
**Get Advisory Resources by Region**

**Parameters:**
- `region`: `TANZANIA`, `EAST_AFRICA`, `AFRICA`, `GLOBAL`, or `ALL` (default: `ALL`)
- `resource_type` (optional): Filter by type

**Response:**
```json
{
  "region": "TANZANIA",
  "resources": {
    "tanzania_east_africa": {
      "professional_firms": [
        {
          "name": "BDO East Africa",
          "website": "https://www.bdo.co.tz",
          "services": ["Audit", "Tax", "Advisory", "M&A"],
          "coverage": "Kenya, Uganda, Tanzania, Rwanda, Ethiopia, Burundi, DR Congo",
          "staff": "400+ professional staff"
        }
      ],
      "research_advisory": [...]
    }
  }
}
```

---

### 5. GET `/api/v1/advisory-knowledge/firms`
**Get Advisory Firms List**

**Parameters:**
- `region`: `TANZANIA` or `EAST_AFRICA` (default: `TANZANIA`)

**Response:**
```json
{
  "region": "TANZANIA",
  "firms": [
    {
      "name": "BDO East Africa",
      "website": "https://www.bdo.co.tz",
      "services": ["Audit", "Tax", "Advisory", "M&A"],
      "staff": "400+"
    },
    {
      "name": "KPMG Tanzania",
      "website": "https://home.kpmg/tz",
      "services": ["Audit", "Tax", "Financial Advisory"],
      "staff": "175+",
      "established": "1996"
    }
  ]
}
```

---

### 6. GET `/api/v1/advisory-knowledge/learning-resources`
**Get Learning Platforms and Courses**

**Response:**
```json
{
  "professional_development": [
    {
      "name": "LinkedIn Learning",
      "website": "https://www.linkedin.com/learning",
      "courses": "16,000+",
      "integration": "LinkedIn profiles"
    },
    {
      "name": "Coursera",
      "website": "https://www.coursera.org",
      "partners": "200+ universities",
      "offerings": ["Courses", "MicroMasters", "Professional certificates"]
    }
  ],
  "business_learning": [
    {
      "name": "Harvard Business Review",
      "website": "https://hbr.org",
      "type": "Business thought leadership"
    }
  ]
}
```

---

### 7. GET `/api/v1/advisory-knowledge/search`
**Search Knowledge Base**

**Parameters:**
- `query`: Search term (min 2 characters)

**Example:** `/api/v1/advisory-knowledge/search?query=valuation`

**Response:**
```json
{
  "query": "valuation",
  "results": [
    {
      "type": "PROCEDURE",
      "id": "business_valuation",
      "title": "Business Valuation Process",
      "category": "VALUATION",
      "match": "title"
    },
    {
      "type": "KNOWLEDGE",
      "path": "GLOBAL.financial_institutions",
      "content": "Valuation resources and methodologies..."
    }
  ],
  "total_found": 15
}
```

---

### 8. POST `/api/v1/advisory-knowledge/voice-query`
**Process Voice Input**

**Request Body:**
```json
{
  "audio_data": "base64_encoded_audio_data",
  "language": "en-TZ"
}
```

**Supported Languages:**
- `en-TZ` - English (Tanzania)
- `sw-TZ` - Swahili (Tanzania)
- `en-KE` - English (Kenya)
- `en-UG` - English (Uganda)

**Response:**
```json
{
  "message": "Voice processing ready",
  "supported_languages": ["en-TZ", "sw-TZ", "en-KE", "en-UG"],
  "note": "Integration with speech-to-text service required for production"
}
```

**Production Integration Options:**
- Google Cloud Speech-to-Text
- Azure Speech Services
- AWS Transcribe
- AssemblyAI

---

### 9. GET `/api/v1/advisory-knowledge/quick-reference`
**Get Quick Reference Card**

**Response:**
```json
{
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
  }
}
```

---

## Advisory Procedures Detail

### 1. Due Diligence Process (7 Steps)

#### Step 1: Engagement Setup & Planning
- Sign engagement letter
- Define scope (financial, tax, legal, operational)
- Assemble due diligence team
- Prepare information request list
- Set up virtual data room access

#### Step 2: Information Gathering
- Financial statements (3-5 years)
- Management accounts
- Tax returns and assessments
- Contracts (customers, suppliers, employees)
- Legal documents
- Operational data

#### Step 3: Financial Analysis
- Normalize EBITDA
- Trend analysis (revenue, costs, margins)
- Working capital analysis
- Cash flow analysis
- Revenue quality assessment

#### Step 4: Risk Identification
- Customer concentration risk
- Supplier dependency
- Regulatory compliance
- Pending litigation
- Tax exposures
- Related party transactions

#### Step 5: Management Interviews
- Interview key management
- Clarify findings
- Address inconsistencies

#### Step 6: Report Drafting
- Executive summary
- Company overview
- Financial analysis
- Risk assessment
- Key findings and red flags
- Recommendations

#### Step 7: Client Presentation & Finalization
- Present findings
- Address questions
- Finalize report

---

### 2. Business Valuation (6 Steps)

#### Step 1: Define Purpose & Standard
- M&A, fundraising, tax, litigation
- Fair market value, fair value, investment value
- Applicable standards (IFRS 13, IVS)

#### Step 2: Gather Business Information
- Historical financials (3-5 years)
- Business plan and forecasts
- Industry and market data
- Competitive landscape

#### Step 3: Select Valuation Approach
- **Income approach**: DCF, capitalization of earnings
- **Market approach**: Comparable companies, transactions
- **Asset approach**: NAV, liquidation value

#### Step 4: Perform Valuation Calculations
- Normalize earnings
- Financial projections
- Determine discount rate (WACC)
- Calculate terminal value
- Apply discounts

#### Step 5: Reconcile & Conclude
- Compare results from different methods
- Weight methodologies
- Determine value range/point estimate

#### Step 6: Prepare Valuation Report
- Executive summary with value conclusion
- Company overview
- Industry analysis
- Valuation approaches
- Assumptions and limitations

---

### 3. Feasibility Study (7 Steps)

#### Step 1: Project Description & Objectives
- Project background
- Scope and boundaries
- Specific objectives and KPIs

#### Step 2: Market Analysis
- Market size and growth
- Target customer segments
- Competitor analysis
- SWOT analysis

#### Step 3: Technical Feasibility
- Technology requirements
- Infrastructure needs
- Implementation timeline
- Alternative solutions

#### Step 4: Financial Projections
- CAPEX estimates
- OPEX projections
- Revenue forecasts
- Cash flow projections (10 years)

#### Step 5: Investment Appraisal
- NPV (Net Present Value)
- IRR (Internal Rate of Return)
- Payback period
- ROI
- Sensitivity and scenario analysis

#### Step 6: Risk Assessment
- Market, technical, financial risks
- Regulatory and environmental risks
- Mitigation strategies

#### Step 7: Recommendations & Report
- Go/no-go recommendation
- Implementation roadmap
- Critical success factors

---

### 4. Strategic Planning (7 Steps)

#### Step 1: Situation Analysis
- Review mission, vision, values
- Financial performance
- Operational capabilities
- Market position

#### Step 2: Environmental Scan
- PESTEL analysis
- Industry analysis (Porter's Five Forces)
- SWOT analysis
- Competitor benchmarking

#### Step 3: Strategic Options Development
- Growth strategies
- Competitive strategies
- Innovation options

#### Step 4: Strategic Choice
- Evaluate options
- Assess feasibility
- Select preferred strategy

#### Step 5: Implementation Planning
- Define objectives and KPIs
- Strategic initiatives/projects
- Resource allocation
- Timeline and milestones

#### Step 6: Communication & Alignment
- Develop communication plan
- Cascade strategy
- Align individual objectives

#### Step 7: Monitoring & Review
- Balanced scorecard/dashboard
- Review frequency
- Feedback loops

---

### 5. Market Entry Strategy (7 Steps)

#### Step 1: Market Selection
- Define selection criteria
- Screen potential markets
- Country risk assessment

#### Step 2: Market Research
- Market size and growth
- Customer needs
- Distribution channels
- Competitive landscape

#### Step 3: Entry Mode Selection
- Export (direct/indirect)
- Licensing/Franchising
- Joint venture
- Wholly-owned subsidiary

#### Step 4: Go-to-Market Strategy
- Product/service adaptation
- Pricing strategy
- Distribution strategy
- Promotion and branding

#### Step 5: Operations Planning
- Legal entity setup
- Location and facilities
- Staffing and organization
- Supply chain

#### Step 6: Financial Planning
- Investment requirements
- Revenue projections
- Cash flow forecast
- ROI projections

#### Step 7: Implementation Roadmap
- Phase-wise plan
- Critical milestones
- Risk management

---

## Reference Resources

### Tanzania & East Africa

#### Professional Firms
1. **BDO East Africa** - https://www.bdo.co.tz
   - 400+ staff across 7 countries
   - Services: Audit, Tax, Advisory, M&A

2. **KPMG Tanzania** - https://home.kpmg/tz
   - 175+ staff, established 1996
   - Services: Audit, Tax, Financial Advisory

3. **PwC Tanzania** - https://www.pwc.com/tz
4. **Deloitte Tanzania** - https://www2.deloitte.com/tz
5. **EY Tanzania** - https://www.ey.com/en_tz

#### Research & Advisory Specialists
1. **Africa Insight Advisors** - https://www.africainsightadvisors.com
   - M&A specialists
   - Offices: Dar es Salaam, Nairobi

2. **In On Africa (IOA)** - https://www.inonafrica.com
   - Coverage: All 54 African countries
   - Leading research and intelligence firm

3. **Agile Africa** - https://www.agileafrica.co
   - Pan-African team
   - Multidisciplinary consulting

### Global Resources

#### Learning Platforms
- **LinkedIn Learning** - 16,000+ courses
- **Coursera** - 200+ university partnerships
- **edX** - Harvard & MIT courses
- **Udemy** - 155,000+ courses
- **Harvard Business Review** - Thought leadership

#### Research Databases
- **World Bank Open Data** - https://data.worldbank.org
- **IMF Data** - https://data.imf.org
- **Google Scholar** - Academic research
- **JSTOR** - Academic journals
- **Bloomberg** - Business intelligence
- **Factiva** - 33,000+ sources

#### Management Consulting Insights
- **McKinsey Insights** - https://www.mckinsey.com/featured-insights
- **BCG Publications** - https://www.bcg.com/publications
- **Bain Insights** - https://www.bain.com/insights

---

## Usage Examples

### Example 1: Due Diligence Guidance
```python
# Chat request
POST /api/v1/advisory-knowledge/chat
{
  "message": "I need to conduct due diligence for a manufacturing company acquisition. Where do I start?",
  "input_mode": "TEXT"
}

# Response includes:
# - Overview of due diligence process
# - 7-step procedure with checklists
# - Tips for manufacturing sector
# - References to BDO, KPMG advisory services
# - Suggestions for next questions
```

### Example 2: Business Valuation
```python
# Get detailed procedure
GET /api/v1/advisory-knowledge/procedures/business_valuation

# Returns complete 6-step process with:
# - Purpose definition
# - Information gathering
# - Valuation approaches (DCF, Market, Asset)
# - Calculation methodologies
# - Report preparation
```

### Example 3: Learning Resources
```python
# Get professional development platforms
GET /api/v1/advisory-knowledge/learning-resources

# Returns:
# - LinkedIn Learning (16,000+ courses)
# - Coursera (200+ universities)
# - Harvard Business Review
# - MIT OpenCourseWare
# - And more...
```

---

## Integration Notes

### Voice Support
The module is ready for voice integration. To enable:
1. Choose TTS provider (Google, Azure, AWS, AssemblyAI)
2. Implement audio encoding/decoding
3. Add language detection
4. Update `process_voice_query()` endpoint

### Chatbot Enhancement
The chatbot can be enhanced with:
- Session management for conversation history
- User preference learning
- Multi-turn dialogue support
- Engagement-specific context loading

### Knowledge Base Expansion
Add new procedures by extending `ADVISORY_PROCEDURES`:
```python
ADVISORY_PROCEDURES["new_procedure"] = {
    "title": "Procedure Name",
    "category": "CATEGORY",
    "steps": [...]
}
```

---

## Authorization
All endpoints require authentication via JWT token and role-based access:
- Accessible to all authenticated users (all roles)
- Token passed in Authorization header: `Bearer <token>`

---

## Error Responses

### 404 Not Found
```json
{
  "detail": "Procedure not found"
}
```

### 401 Unauthorized
```json
{
  "detail": "Not authenticated"
}
```

### 422 Validation Error
```json
{
  "detail": [
    {
      "loc": ["body", "message"],
      "msg": "field required",
      "type": "value_error.missing"
    }
  ]
}
```

---

## Testing the Module

### Using FastAPI Swagger UI
1. Start the API: `uvicorn main:app --reload`
2. Navigate to: http://localhost:8000/docs
3. Look for **"32. Advisory Knowledge & Chatbot"** section
4. Authenticate using `/api/v1/auth/token`
5. Test endpoints interactively

### Example cURL Commands

**Chat Query:**
```bash
curl -X POST "http://localhost:8000/api/v1/advisory-knowledge/chat" \
  -H "Authorization: Bearer YOUR_TOKEN" \
  -H "Content-Type: application/json" \
  -d '{
    "message": "How to conduct due diligence?",
    "input_mode": "TEXT"
  }'
```

**Get Procedures:**
```bash
curl -X GET "http://localhost:8000/api/v1/advisory-knowledge/procedures" \
  -H "Authorization: Bearer YOUR_TOKEN"
```

**Get Firms:**
```bash
curl -X GET "http://localhost:8000/api/v1/advisory-knowledge/firms?region=TANZANIA" \
  -H "Authorization: Bearer YOUR_TOKEN"
```

---

## Next Steps

1. **Test all endpoints** through Swagger UI
2. **Train staff** on chatbot usage
3. **Integrate voice services** for hands-free operation
4. **Customize procedures** based on firm methodology
5. **Add firm-specific templates** and checklists
6. **Expand knowledge base** with case studies

---

## Support

For issues or enhancements:
- Review API logs for detailed error messages
- Check authentication tokens are valid
- Verify database connectivity
- Consult FastAPI documentation: https://fastapi.tiangolo.com

---

**Last Updated:** January 2025  
**Module Version:** 1.0  
**Module File:** `advisory_knowledge.py`
