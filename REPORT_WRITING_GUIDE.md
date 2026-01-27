# Report Writing Module - User Guide

## Overview

The **Report Writing Module** is an AI-powered system that helps auditors, accountants, and consultants prepare professional financial reports efficiently. It provides:

- **Comprehensive templates** for audit reports, compilation reports, and management letters
- **Disclosure note templates** covering all IFRS requirements
- **AI chatbot assistance** for real-time guidance
- **Knowledge bank integration** across audit, tax, accounting, and advisory domains
- **Automated suggestions** based on client context
- **Voice and text input** support

## Key Features

### 1. AI-Powered Assistant
Ask questions in natural language and get instant guidance:
- "How do I write an audit report?"
- "What should I include in going concern disclosure?"
- "Related party transaction format?"
- "Tax disclosure requirements?"

### 2. Professional Templates

#### Audit Reports
- **Unmodified Opinion** - Clean audit opinion (ISA 700)
- **Modified Opinion** - Qualified, adverse, or disclaimer opinions (ISA 705)
- **Key Audit Matters** - For listed entities
- **Emphasis of Matter** - ISA 706 paragraphs

#### Compilation Reports
- No assurance engagements
- Cost-effective for small entities
- Clear responsibility statements

#### Management Letters
- Internal control findings
- Risk severity ratings (High/Medium/Low)
- Actionable recommendations
- Management response tracking

### 3. Disclosure Note Templates

Complete IFRS-compliant disclosure notes:
- **Accounting Policies** (basis of preparation, revenue, PPE)
- **Property, Plant & Equipment** (movements, depreciation)
- **Related Party Transactions** (IAS 24 compliant)
- **Going Concern** (ISA 570 aligned)
- **Revenue Recognition** (IFRS 15)
- **Taxation** (IAS 12)
- **Contingencies** (IAS 37)
- **Events After Reporting Period**

### 4. Knowledge Bank Integration

Access authoritative guidance from:
- **Audit**: ISA 700, 705, 706, 570, 701 (Key Audit Matters)
- **Tax**: IAS 12, Tanzania tax regulations
- **Accounting**: IFRS, IFRS for SMEs, IAS standards
- **Advisory**: Financial analysis, best practices

## API Endpoints

### AI Assistant

```http
POST /api/v1/reports/ai-assistant
```

**Request:**
```json
{
  "query": "How to write audit report for going concern issues?",
  "report_type": "AUDIT_REPORT",
  "knowledge_sources": ["AUDIT", "ACCOUNTING"]
}
```

**Response:**
```json
{
  "query": "How to write audit report for going concern issues?",
  "response": "Detailed guidance on going concern reporting...",
  "suggestions": [
    "Show me going concern disclosure template",
    "ISA 570 requirements",
    "Material uncertainty wording"
  ],
  "templates": ["going_concern"],
  "references": [
    {"standard": "ISA 570 (Revised 2024)", "title": "Going Concern"}
  ]
}
```

### List Templates

```http
GET /api/v1/reports/templates?report_type=AUDIT_REPORT
```

Returns all available report templates.

### Get Specific Template

```http
GET /api/v1/reports/templates/unmodified_opinion
```

Returns complete template with all sections.

### Disclosure Templates

```http
GET /api/v1/reports/disclosure-templates
GET /api/v1/reports/disclosure-templates/GOING_CONCERN
```

Access disclosure note templates by category.

### Generate Draft Report

```http
POST /api/v1/reports/generate-draft
```

**Request:**
```json
{
  "engagement_id": 123,
  "report_type": "AUDIT_REPORT",
  "report_title": "Independent Auditor's Report",
  "year_end_date": "2024-12-31",
  "applicable_framework": "IFRS"
}
```

Automatically populates template with client information.

### AI Content Suggestions

```http
POST /api/v1/reports/suggest-content
```

**Request:**
```json
{
  "report_id": 123,
  "section": "key_audit_matters",
  "client_info": {
    "industry": "Manufacturing",
    "materiality": 5000000
  }
}
```

Get AI-powered suggestions for specific sections.

### Save Disclosure Notes

```http
POST /api/v1/reports/save-disclosure
```

**Request:**
```json
{
  "report_id": 123,
  "category": "PROPERTY_PLANT_EQUIPMENT",
  "note_number": "3",
  "title": "Property, Plant and Equipment",
  "content": "Items of property, plant and equipment...",
  "references": ["IAS 16"]
}
```

Save disclosure notes during audit to speed up finalization.

### Knowledge Bank Access

```http
GET /api/v1/reports/knowledge-bank?source=AUDIT&topic=isa_700
```

Access integrated knowledge from all service lines.

### Standards Reference

```http
GET /api/v1/reports/standards-reference?standard=ISA570
```

Quick reference to specific standards.

## Usage Workflows

### Workflow 1: Preparing Audit Report

1. **Start Engagement**: Link to engagement ID
2. **Prepare Disclosure Notes**: Save notes during fieldwork
   ```http
   POST /api/v1/reports/save-disclosure
   ```
3. **Ask AI for Guidance**: Get help with complex areas
   ```http
   POST /api/v1/reports/ai-assistant
   {"query": "going concern material uncertainty wording"}
   ```
4. **Generate Draft**: Create report from template
   ```http
   POST /api/v1/reports/generate-draft
   ```
5. **Review & Finalize**: Partner review and sign-off

### Workflow 2: Disclosure Notes Preparation

**During Audit (Real-time):**
```bash
# As you complete each audit area, save the disclosure note
POST /api/v1/reports/save-disclosure
{
  "category": "REVENUE",
  "note_number": "4",
  "title": "Revenue from Contracts with Customers",
  "content": "..."
}
```

**Benefits:**
- No rushed disclosure writing at report stage
- Quality improves (written fresh with details)
- Faster finalization
- Better compliance

### Workflow 3: Using AI Assistant

**Query Examples:**

```json
// General guidance
{"query": "How to structure an audit report?"}

// Specific technical issue
{"query": "Client has going concern issues, what should I disclose?"}

// Template request
{"query": "Show me related party disclosure format"}

// Standard reference
{"query": "What does ISA 570 require for going concern?"}

// Tax integration
{"query": "Tax disclosure requirements for IAS 12"}
```

### Workflow 4: Compilation Report

For smaller clients not requiring audit:

```http
POST /api/v1/reports/generate-draft
{
  "report_type": "COMPILATION_REPORT",
  "engagement_id": 456,
  "year_end_date": "2024-12-31"
}
```

**Key Points:**
- No assurance provided
- Significantly less work
- Cost-effective
- Each page marked "Unaudited"

### Workflow 5: Management Letter

Communicate findings to client:

```http
GET /api/v1/reports/templates/management_letter
```

**Structure:**
1. Introduction
2. Findings (categorized by severity)
   - High: Significant control weaknesses
   - Medium: Improvements needed
   - Low: Minor suggestions
3. Recommendations
4. Space for management responses

## Report Types

### 1. AUDIT_REPORT
Full statutory audit with opinion on financial statements.

**Opinion Types:**
- **Unmodified**: Clean opinion
- **Qualified**: "Except for..." material but not pervasive
- **Adverse**: Material and pervasive misstatement
- **Disclaimer**: Unable to obtain sufficient evidence

### 2. REVIEW_REPORT
Limited assurance engagement (less work than audit).

### 3. COMPILATION_REPORT
No assurance - accountant compiles from management information.

### 4. AGREED_UPON_PROCEDURES
Factual findings report, no opinion.

### 5. FINANCIAL_STATEMENTS
Primary statements without report.

### 6. TAX_REPORT
Tax compliance and advisory reports.

### 7. ADVISORY_REPORT
Consulting and advisory project reports.

### 8. MANAGEMENT_LETTER
Internal control and improvement recommendations.

### 9. DISCLOSURE_NOTES
Financial statement notes (IFRS compliant).

## Disclosure Categories

| Category | IAS/IFRS | Description |
|----------|----------|-------------|
| ACCOUNTING_POLICIES | IAS 1 | Basis, framework, measurement |
| PROPERTY_PLANT_EQUIPMENT | IAS 16 | Cost, depreciation, movements |
| INVESTMENTS | IAS 28, IFRS 9 | Associates, financial assets |
| INVENTORY | IAS 2 | Valuation, NRV |
| RECEIVABLES | IFRS 9 | Trade receivables, ECL |
| CASH | IAS 7 | Cash and equivalents |
| EQUITY | IAS 1 | Share capital, reserves |
| BORROWINGS | IFRS 9 | Loans, interest, covenants |
| PROVISIONS | IAS 37 | Warranties, restructuring |
| RELATED_PARTIES | IAS 24 | Transactions, KMP |
| CONTINGENCIES | IAS 37 | Legal claims, guarantees |
| EVENTS_AFTER_REPORTING | IAS 10 | Adjusting/non-adjusting |
| REVENUE | IFRS 15 | Five-step model |
| TAXATION | IAS 12 | Current, deferred tax |
| GOING_CONCERN | IAS 1, ISA 570 | Material uncertainties |

## Best Practices

### 1. Prepare Disclosure Notes During Audit
✅ **Do:**
- Write notes immediately after completing each audit area
- Include all required elements while details are fresh
- Save using `POST /api/v1/reports/save-disclosure`

❌ **Don't:**
- Wait until report finalization
- Rush through disclosures at the end

**Result:** Faster finalization, better quality, fewer review points.

### 2. Use AI Assistant Frequently
✅ **Do:**
- Ask questions as they arise
- Request specific templates
- Get standard references

❌ **Don't:**
- Guess on technical requirements
- Skip available guidance

### 3. Customize Templates
✅ **Do:**
- Review and adjust for client circumstances
- Add client-specific details
- Consider industry-specific requirements

❌ **Don't:**
- Use templates unchanged
- Include irrelevant sections

### 4. Cross-Reference Standards
Templates include standard references - use them!
- ISA 700: Audit opinion
- ISA 570: Going concern
- IAS 24: Related parties
- IFRS 15: Revenue
- IAS 12: Taxation

### 5. Partner Review Checkpoints
- Draft report generated
- Disclosure notes reviewed
- Key audit matters approved
- Opinion wording confirmed
- Signature block complete

## Knowledge Bank Integration

The module integrates with:

### Audit Knowledge Module
- ISA standards (700, 705, 706, 570, 701)
- Audit report requirements
- Quality management (ISQM)
- Professional standards

### Tax Knowledge Module
- IAS 12 (Income Taxes)
- Tanzania tax regulations
- TRA compliance
- Tax disclosure formats

### Accounting Knowledge Module
- IFRS standards
- IFRS for SMEs
- Measurement bases
- Disclosure requirements

### Advisory Knowledge Module
- Financial analysis
- Report formatting
- Best practices
- Industry insights

## Voice Input Support

Enable voice queries for hands-free assistance:

```json
POST /api/v1/reports/ai-assistant
{
  "query": "[Voice transcribed text]",
  "voice_mode": true
}
```

**Use Cases:**
- During fieldwork when typing is inconvenient
- Quick queries while reviewing working papers
- Accessibility for users with typing limitations

## Standards References

### Audit Standards
- **ISA 700**: Forming an Opinion and Reporting
- **ISA 701**: Key Audit Matters
- **ISA 705**: Modifications to Opinion
- **ISA 706**: Emphasis of Matter
- **ISA 570**: Going Concern (Revised 2024)

### Accounting Standards
- **IAS 1**: Presentation of Financial Statements
- **IAS 16**: Property, Plant and Equipment
- **IAS 24**: Related Party Disclosures
- **IAS 37**: Provisions, Contingent Liabilities
- **IFRS 7**: Financial Instruments Disclosures
- **IFRS 15**: Revenue from Contracts
- **IFRS 16**: Leases

## Troubleshooting

### Issue: Template not displaying
**Solution:** Check report type - use correct endpoint:
```http
GET /api/v1/reports/templates?report_type=AUDIT_REPORT
```

### Issue: AI not understanding query
**Solution:** Be specific:
- ❌ "report stuff"
- ✅ "How to write going concern disclosure with material uncertainty?"

### Issue: Missing disclosure sections
**Solution:** Use disclosure template endpoint:
```http
GET /api/v1/reports/disclosure-templates/ACCOUNTING_POLICIES
```

### Issue: Need standard reference
**Solution:** Use standards endpoint:
```http
GET /api/v1/reports/standards-reference?standard=ISA570
```

## Security & Access Control

**Role-Based Access:**
- **Admin**: Full access
- **Partner**: All report types
- **Manager**: All report types
- **Senior Associate**: Draft preparation
- **Associate**: View templates
- **Support Staff**: View templates

**Partner Sign-off Required:**
- Final audit reports
- Modified opinions
- Management letters (if high-risk findings)

## Performance Tips

1. **Batch Disclosure Saves**: Save multiple notes in succession
2. **Cache Templates**: Templates rarely change
3. **Use Suggestions**: AI suggestions reduce manual work
4. **Template Customization**: Save customized versions for repeat clients

## Integration Points

### With Engagement Module
- Link reports to engagements
- Auto-populate client details
- Track report status

### With Time Tracking
- Record time spent on report preparation
- Budget vs. actual analysis

### With Document Management
- Store final reports
- Version control
- Electronic signatures

### With Quality Control
- Review points tracking
- EQCR sign-off
- File completion checklist

## Future Enhancements

🚀 **Planned Features:**
- AI-powered Key Audit Matters generation
- Automated ratio analysis in management letters
- Multi-language report generation
- Electronic signature integration
- Benchmark disclosure analysis
- Prior year comparison automation

---

## Quick Start Guide

**5 Minutes to Your First Report:**

1. **Choose Template**
   ```http
   GET /api/v1/reports/templates/unmodified_opinion
   ```

2. **Generate Draft**
   ```http
   POST /api/v1/reports/generate-draft
   {
     "engagement_id": 1,
     "report_type": "AUDIT_REPORT",
     "year_end_date": "2024-12-31"
   }
   ```

3. **Add Disclosure Notes**
   ```http
   POST /api/v1/reports/save-disclosure
   {
     "category": "ACCOUNTING_POLICIES",
     "content": "..."
   }
   ```

4. **Get AI Help**
   ```http
   POST /api/v1/reports/ai-assistant
   {"query": "Review my going concern disclosure"}
   ```

5. **Finalize & Issue**
   Partner review → Sign → Issue to client

---

## Support

For technical assistance:
- **AI Assistant**: Use the chatbot for real-time help
- **Knowledge Bank**: Reference integrated standards
- **Templates**: Comprehensive examples provided
- **Documentation**: This guide and API docs

**Remember:** The AI assistant is your co-pilot. Ask questions freely and use templates as starting points, not final versions. Professional judgment is always required!
