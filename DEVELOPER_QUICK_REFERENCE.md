# Mobile Evidence Enhanced - Developer Quick Reference

**Quick lookup for implementation**

---

## 🗂️ FILE ORGANIZATION

```
IFS Celeritas py/
├── models.py (add: ExtractionTemplate, ExtractedData, ExportedFile)
├── schemas.py (add: 35+ schemas from MOBILE_EVIDENCE_SCHEMAS.md)
├── mobile_evidence_enhanced.py (NEW - main implementation file)
├── main.py (register new router)
└── Documentation/
    ├── MOBILE_EVIDENCE_EXTRACTION_EXPORT_GUIDE.md
    ├── MOBILE_EVIDENCE_API_SPECIFICATIONS.md
    ├── MOBILE_EVIDENCE_SCHEMAS.md
    ├── MOBILE_EVIDENCE_IMPLEMENTATION_ROADMAP.md
    └── MOBILE_EVIDENCE_PROJECT_SUMMARY.md (this file)
```

---

## 🔑 KEY CONCEPTS

### Dual Sorting
- **document_date**: When document was created
- **created_at**: When uploaded to system
- API supports both sorts individually and combined

### Data Extraction
- **full_text**: Complete OCR
- **key_fields**: Structured fields (invoice #, date, amount)
- **tables**: Tabular data
- **form_data**: Form fields
- **metadata**: Document info
- **custom**: User-defined fields

### Export Formats
- **Excel**: Data, Summary, Metadata, Audit Trail sheets
- **Word**: Professional report with tables, signatures
- Both include: formatting, confidence scores, audit trail

### Approval Workflow
```
EXTRACTED → PENDING_REVIEW → APPROVED (or) REJECTED → (if rejected) CORRECTED → APPROVED
```

### Attachment
- Extract → Review → Approve → Export → **ATTACH** → Visible in audit section

---

## 📊 DATABASE MODELS (Copy to models.py)

### ExtractionTemplate
```python
id: int (primary)
template_name: str (unique)
category: str (invoice, bank, contract, etc.)
extraction_type: str (key_fields, tables, etc.)
field_definitions: JSON
created_by_user_id: int (FK)
usage_count: int (default=0)
is_active: bool (default=True)
```

### ExtractedData
```python
id: int (primary)
evidence_id: int (FK) ← Links to DocumentEvidence
template_id: int (FK)
extraction_type: str
extracted_by_user_id: int (FK)
field_name: str (if key_fields type)
field_value: str
confidence_score: float (0-1)
extraction_status: str (extracted, approved, corrected)
reviewed_by_user_id: int (FK)
corrected_value: str
extraction_timestamp: datetime
```

### ExportedFile
```python
id: int (primary)
evidence_id: int (FK)
extraction_id: int (FK)
export_format: str (excel, word)
file_path: str
file_size_mb: float
status: str (created, failed)
attached_to_section: str (audit_findings, evidence, etc.)
attached_to_record_id: str (F2025-001)
created_by_user_id: int (FK)
```

---

## 🛣️ API ENDPOINTS (22 Total)

### Sorting (4)
```
GET /evidence/sorted/by-document-date
GET /evidence/sorted/by-upload-date
GET /evidence/sorted/advanced
GET /evidence/sorted/dual-view
```

### Extraction (6)
```
POST /evidence/{id}/extract
POST /evidence/{id}/extract-with-template
GET /extraction/{id}/review
POST /extraction/{id}/approve
POST /extraction/{id}/reject
POST /extraction/{id}/correct
```

### Export (4)
```
POST /extraction/{id}/export
GET /extraction/{id}/export/{export_id}
GET /extraction/{id}/export-preview
GET /extraction/{id}/export/{export_id}/download
```

### Attachment (3)
```
POST /extraction/{id}/attach
POST /service-section/{type}/{id}/add-extracted-data
GET /service-section/{type}/{id}/attachments
```

### Templates (3)
```
POST /extraction-templates (create)
GET /extraction-templates (list)
GET /extraction/{id}/extraction-templates (available)
```

### Batch (2)
```
POST /evidence/batch-extract
GET /batch-extract/{id}/status
```

---

## 🔐 PERMISSIONS MATRIX

| Operation | Associate | Senior Assoc | Manager | Partner | Admin |
|-----------|-----------|--------------|---------|---------|-------|
| Extract | ✅ | ✅ | ✅ | ✅ | ✅ |
| Review Own | ✅ | ✅ | ✅ | ✅ | ✅ |
| Approve | ❌ | ❌ | ✅ | ✅ | ✅ |
| Export | ✅* | ✅* | ✅ | ✅ | ✅ |
| Attach | ❌ | ❌ | ✅ | ✅ | ✅ |
| Create Template | ❌ | ❌ | ✅ | ✅ | ✅ |

*Own records only

---

## 📦 DEPENDENCIES

```bash
pip install openpyxl python-docx pandas pytesseract pillow
```

### In requirements.txt
```
openpyxl>=3.10.0         # Excel
python-docx>=0.8.11      # Word
pandas>=2.0.0            # Data manipulation
pytesseract>=0.3.10      # OCR
pdf2image>=1.16.0        # PDF processing
pillow>=10.0.0           # Images
```

---

## 🧪 TESTING QUICK CHECKLIST

### Unit Tests (46)
- [ ] Sorting: 5 tests
- [ ] Extraction: 8 tests
- [ ] Approval: 4 tests
- [ ] Excel export: 4 tests
- [ ] Word export: 4 tests
- [ ] Attachment: 4 tests
- [ ] Batch ops: 4 tests
- [ ] Error handling: 10 tests

### Integration Tests (10)
- [ ] Full workflow: extract → review → approve → export → attach
- [ ] Batch workflow
- [ ] Sorting comparison
- [ ] Permission checks
- [ ] Large files (100+ pages)
- [ ] Concurrent operations
- [ ] Complex formulas
- [ ] Multiple attachments
- [ ] Error recovery
- [ ] Rollback scenarios

### Performance Tests (5)
- [ ] Extract < 5 sec (10-page PDF)
- [ ] Export < 3 sec (Excel)
- [ ] Export < 5 sec (Word)
- [ ] Batch extract < 2 min (50 docs)
- [ ] Query sort < 1 sec (1000 items)

---

## 📝 SCHEMA GROUPS (from schemas.py)

### Extraction Schemas (5)
```
ExtractionCreate
ExtractionOut
ExtractionField
ExtractionReviewResponse
ExtractionApprove, ExtractionReject, ExtractionCorrection
```

### Export Schemas (4)
```
ExportRequest
ExportResponse
ExcelExportDetails, WordExportDetails
ExportPreview
```

### Attachment Schemas (3)
```
AttachmentRequest
AttachmentResponse
BulkAttachmentRequest, BulkAttachmentResponse
```

### Template Schemas (2)
```
ExtractionTemplateCreate
ExtractionTemplateOut
```

### Batch Schemas (4)
```
BatchExtractionCreate
BatchExtractionResponse
BatchExtractionStatus
BatchExportRequest
```

### Sorting Schemas (3)
```
SortOptions
AdvancedSortOptions
DualViewResponse
```

---

## 💾 SAMPLE DATA STRUCTURES

### Extract Request
```json
{
    "extraction_type": "key_fields",
    "template_name": "bank_statement",
    "confidence_threshold": 0.75,
    "include_source_info": true
}
```

### Extract Response
```json
{
    "extraction_id": 456,
    "evidence_id": 150,
    "status": "extracted",
    "confidence_score": 0.94,
    "key_fields": [
        {
            "field_name": "bank_name",
            "field_value": "ABC Bank",
            "confidence": 0.99
        }
    ]
}
```

### Approval Request
```json
{
    "approval_notes": "Verified amounts match bank"
}
```

### Export Request
```json
{
    "export_format": "excel",
    "include_metadata": true,
    "include_source_evidence": true
}
```

### Attachment Request
```json
{
    "export_id": 789,
    "attach_to_section": "audit_findings",
    "attach_to_record_id": "F2025-001",
    "attachment_notes": "Supporting evidence"
}
```

---

## 🔗 SUPPORTED ATTACHMENT SECTIONS (37 Total)

### Audit Services (7)
- `audit_findings` - Link to specific audit finding
- `audit_evidence` - Add to audit evidence library
- `audit_workpapers` - Add to audit working papers
- `audit_communication` - Include in audit client letters
- `audit_management_letter` - Items for management letter
- `audit_risk_assessment` - Risk assessment documentation
- `audit_quality_control` - Quality control review files

### Tax Services (6)
- `tax_return` - Attach to tax return preparation
- `tax_workpapers` - Tax working papers and calculations
- `tax_compliance` - Tax compliance documentation
- `tax_planning` - Tax planning and strategy memos
- `tax_accruals` - Tax accrual workpapers
- `tax_intercompany` - Intercompany transaction documentation

### Accounting Services (6)
- `accounting_gl` - General ledger reconciliations
- `accounting_accounts_payable` - AP aging and support
- `accounting_accounts_receivable` - AR aging and analysis
- `accounting_bank_reconciliation` - Bank reconciliation details
- `accounting_journal_entries` - Journal entry support
- `accounting_accruals` - Accrual calculation workpapers

### Advisory Services (5)
- `advisory_strategy` - Strategic planning documentation
- `advisory_operations` - Operational analysis workpapers
- `advisory_financial_analysis` - Financial analysis support
- `advisory_valuations` - Valuation documentation
- `advisory_special_projects` - Special project files

### HR Services (6)
- `hr_payroll` - Payroll analysis and reconciliation
- `hr_benefits` - Benefits documentation
- `hr_compliance` - HR compliance files
- `hr_policies` - Policy and procedure documentation
- `hr_training` - Training records and materials
- `hr_performance` - Performance evaluation support

### Compilation Services (5)
- `compilation_financial_statements` - FS preparation workpapers
- `compilation_notes` - Note to financial statements
- `compilation_disclosures` - Required disclosures support
- `compilation_schedules` - Supporting schedules
- `compilation_analysis` - Analytical procedures

### Other Services (6)
- `legal_matters` - Legal matter documentation
- `compliance_documentation` - Regulatory compliance files
- `internal_controls` - Internal control testing
- `fraud_investigation` - Fraud investigation files
- `correspondence` - Client/internal correspondence
- `other_services` - Miscellaneous service files

---

## 🚀 IMPLEMENTATION ORDER

**Day 1: Foundation**
1. Add 3 models to models.py
2. Add 35+ schemas to schemas.py
3. Create mobile_evidence_enhanced.py skeleton

**Day 2: Sorting & Extraction**
1. Implement sorting endpoints (4)
2. Implement DataExtractionEngine class
3. Implement extraction endpoints (6)
4. Implement approval workflow endpoints

**Day 3: Export**
1. Implement ExcelExporter class
2. Implement WordExporter class
3. Implement export endpoints (4)

**Day 4: Advanced**
1. Implement attachment endpoints (3)
2. Implement batch extraction (2)
3. Implement template management (3)

**Days 5-6: Testing & Fixes**
1. Run all 46 unit tests
2. Run all 10 integration tests
3. Performance testing
4. Fix any issues

**Days 7-8: Documentation & Deployment**
1. Create user guide
2. Create admin guide
3. Deploy to production
4. Monitor and support

---

## 🔍 DEBUGGING TIPS

### Low OCR Confidence
```python
# Check quality metrics
if extraction.confidence_score < 0.75:
    # Prompt user to correct or re-scan
    # Mark for manual review
```

### Export File Size
```python
# Reduce file size options
{
    "include_source_evidence": False,  # Skip image embedding
    "include_metadata": False          # Skip doc info
}
```

### Batch Operation Timeout
```python
# Process in smaller batches
# Max recommended: 50 documents per batch
# If > 50 docs, use background_process: True
```

### Permission Denied
```python
# Check user role
required_roles = ["Manager", "Partner"]
# Verify current_user.role in required_roles
```

---

## 📊 KEY METRICS

| Metric | Target | Acceptable | Red Flag |
|--------|--------|-----------|----------|
| Extract Time | < 5 sec | < 10 sec | > 15 sec |
| Excel Export | < 3 sec | < 5 sec | > 10 sec |
| Word Export | < 5 sec | < 8 sec | > 15 sec |
| Batch Extract | < 2 min | < 3 min | > 5 min |
| Sort Query | < 1 sec | < 2 sec | > 5 sec |
| OCR Confidence | > 90% | > 75% | < 50% |

---

## 🔗 RELATIONSHIP DIAGRAM

```
User (existing)
├─ extracted_data (many)
├─ extracted_templates (created)
├─ extracted_approvals (reviewed)
└─ exported_files (created)

DocumentEvidence (existing) ← **LINKS TO**
├─ extracted_data (many) ✨ NEW
├─ exported_files (many) ✨ NEW
└─ comments (existing)

ExtractedData (new) ✨
├─ extraction_template (1)
├─ extracted_by (User)
├─ reviewed_by (User)
└─ corrections (history)

ExportedFile (new) ✨
├─ evidence (1)
├─ extraction (1)
├─ created_by (User)
├─ reviewed_by (User)
└─ attachments (tracking)

ExtractionTemplate (new) ✨
└─ created_by (User)
```

---

## 🎓 LEARNING RESOURCES

**Before Implementation, Review:**
1. MOBILE_EVIDENCE_EXTRACTION_EXPORT_GUIDE.md (Feature overview)
2. MOBILE_EVIDENCE_API_SPECIFICATIONS.md (Endpoint specs)
3. MOBILE_EVIDENCE_SCHEMAS.md (Data structures)
4. MOBILE_EVIDENCE_IMPLEMENTATION_ROADMAP.md (Timeline)

**During Implementation:**
- Reference this quick guide frequently
- Keep API specs open during coding
- Run tests after each feature
- Monitor performance metrics

**After Deployment:**
- Monitor error logs
- Gather user feedback
- Track extraction accuracy
- Plan optimizations

---

## ✅ BEFORE YOU START

- [ ] All 4 documentation files reviewed
- [ ] Development team assigned
- [ ] Timeline approved
- [ ] Database backup plan ready
- [ ] Testing environment prepared
- [ ] Dependencies installed
- [ ] Code review process defined
- [ ] Deployment plan documented

---

## 📞 HELP & REFERENCES

**For API Details:** MOBILE_EVIDENCE_API_SPECIFICATIONS.md  
**For Data Models:** MOBILE_EVIDENCE_SCHEMAS.md  
**For Workflows:** MOBILE_EVIDENCE_EXTRACTION_EXPORT_GUIDE.md  
**For Timeline:** MOBILE_EVIDENCE_IMPLEMENTATION_ROADMAP.md  
**For Overview:** MOBILE_EVIDENCE_PROJECT_SUMMARY.md  

---

**Ready to code? Start with models.py and schemas.py!** 🚀

