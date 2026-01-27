# Tax Computation Module - Developer Quick Reference

**File:** `tax_computation.py` (1,041 lines)  
**Status:** ✅ Production Ready  
**Last Updated:** 2025-11-27  

---

## 🚀 QUICK START

### Import Module
```python
from tax_computation import (
    FileExtractor,
    DataCleaner,
    TaxComputationEngine,
    TaxComputationExporter,
    InputFormat,
    CleaningLevel,
    ComputationType
)
```

### Basic Workflow
```python
# 1. Extract financial data
extractor = FileExtractor()
text = extractor.extract_from_excel("statement.xlsx")

# 2. Clean the data
cleaner = DataCleaner()
cleaned, issues, corrections = cleaner.deep_clean(text)

# 3. Compute taxes
engine = TaxComputationEngine()
income_tax = engine.compute_income_tax(
    income_statement=income_stmt,
    tax_rate=0.21
)

# 4. Export results
exporter = TaxComputationExporter()
exporter.export_to_excel(computation, "output.xlsx")
```

---

## 📦 CLASS REFERENCE

### FileExtractor

**Methods:**

| Method | Input | Output |
|--------|-------|--------|
| `extract_from_excel(path)` | File path | Extracted text |
| `extract_from_csv(path)` | File path | Extracted text |
| `extract_from_pdf(path)` | File path | Extracted text |
| `extract_from_scanned_pdf(path)` | File path | Extracted text |
| `extract_from_word(path)` | File path | Extracted text |
| `extract_from_image(path)` | File path | Extracted text |

**Usage:**
```python
extractor = FileExtractor()

# Excel
text = extractor.extract_from_excel("balance_sheet.xlsx")

# PDF with OCR
text = extractor.extract_from_scanned_pdf("scanned_document.pdf")

# Image
text = extractor.extract_from_image("statement.png")
```

---

### DataCleaner

**Methods:**

| Method | Input | Output |
|--------|-------|--------|
| `basic_clean(text)` | Raw text | Cleaned text |
| `standard_clean(text, threshold)` | Raw text | (cleaned_text, issues_list) |
| `deep_clean(text, use_llm)` | Raw text | (cleaned_text, issues_list, corrections) |

**Cleaning Levels:**
- **basic:** Whitespace removal, formatting normalization
- **standard:** Basic + OCR error detection
- **deep:** Standard + extensive validation + manual review

**Usage:**
```python
cleaner = DataCleaner()

# Basic cleaning
cleaned = cleaner.basic_clean(text)

# Standard cleaning with confidence threshold
cleaned, issues = cleaner.standard_clean(text, confidence_threshold=0.8)

# Deep cleaning with LLM (if available)
cleaned, issues, corrections = cleaner.deep_clean(text, use_llm=False)
```

---

### TaxComputationEngine

**Methods:**

| Method | Input | Output |
|--------|-------|--------|
| `compute_income_tax(income_stmt, tax_rate, adjustments)` | IncomeStatement + rate | IncomeTaxComputation |
| `compute_deferred_tax(balance_sheet, tax_rate)` | BalanceSheet + rate | DeferredTaxComputation |

**Usage:**
```python
engine = TaxComputationEngine()

# Income tax computation
income_tax = engine.compute_income_tax(
    income_statement=IncomeStatement(
        revenue=500000,
        operating_expenses=100000,
        interest_expense=5000,
        other_income=10000
    ),
    tax_rate=0.21,
    adjustments={
        "permanent_differences": 5000,
        "temporary_differences": -10000
    }
)

# Deferred tax computation
deferred_tax = engine.compute_deferred_tax(
    balance_sheet=BalanceSheet(...),
    tax_rate=0.21
)
```

---

### TaxComputationExporter

**Methods:**

| Method | Input | Output |
|--------|-------|--------|
| `export_to_excel(computation, output_path)` | Computation object | Excel file |
| `export_to_word(computation, output_path)` | Computation object | Word file |

**Usage:**
```python
exporter = TaxComputationExporter()

# Export to Excel
exporter.export_to_excel(
    computation=tax_result,
    output_path="tax_report.xlsx"
)

# Export to Word
exporter.export_to_word(
    computation=tax_result,
    output_path="tax_report.docx"
)
```

---

## 🔌 API ENDPOINTS

### Upload Financial Statement
```http
POST /api/v1/tax/upload-financial-statement
Content-Type: multipart/form-data

file: <binary>
engagement_id: E2025-001
file_type: excel
cleaning_level: standard
use_ocr: true
auto_validate: true
```

**Response:**
```json
{
    "success": true,
    "extraction_id": 12345,
    "data_quality": "good",
    "confidence_score": 0.87,
    "requires_manual_review": false,
    "issues_found": []
}
```

### Review Extracted Data
```http
POST /api/v1/tax/review-extracted-data

{
    "extraction_id": 12345,
    "corrections": {
        "Revenue": 500000.00
    },
    "approved": true
}
```

### Compute Income Tax
```http
POST /api/v1/tax/compute-income-tax

{
    "extraction_id": 12345,
    "tax_rate": 0.21,
    "assumptions": {
        "permanent_differences": 5000
    }
}
```

### Compute Deferred Tax
```http
POST /api/v1/tax/compute-deferred-tax

{
    "extraction_id": 12345,
    "tax_rate": 0.21,
    "include_balance_sheet": true
}
```

### Compute Full Tax
```http
POST /api/v1/tax/compute-full-tax

{
    "engagement_id": "E2025-001",
    "extraction_id": 12345,
    "tax_rate": 0.21,
    "computation_types": "both"
}
```

### Export Computation
```http
POST /api/v1/tax/export-computation

{
    "computation_id": "TAX-E2025-001-1234567890",
    "export_format": "excel",
    "include_details": true
}
```

### Download File
```http
GET /api/v1/tax/download/{file_name}
```

### Get Computation History
```http
GET /api/v1/tax/computation-history/{engagement_id}
```

---

## 📊 ENUMS

### InputFormat
```python
InputFormat.EXCEL = "excel"
InputFormat.WORD = "word"
InputFormat.CSV = "csv"
InputFormat.PDF = "pdf"
InputFormat.SCANNED_PDF = "scanned_pdf"
InputFormat.IMAGE = "image"
```

### CleaningLevel
```python
CleaningLevel.BASIC = "basic"
CleaningLevel.STANDARD = "standard"
CleaningLevel.DEEP = "deep"
```

### ComputationType
```python
ComputationType.INCOME_TAX = "income_tax"
ComputationType.DEFERRED_TAX = "deferred_tax"
ComputationType.BOTH = "both"
```

### DataQuality
```python
DataQuality.EXCELLENT = "excellent"    # 95-100%
DataQuality.GOOD = "good"              # 85-95%
DataQuality.FAIR = "fair"              # 70-85%
DataQuality.POOR = "poor"              # <70%
```

### TaxComputationStatus
```python
TaxComputationStatus.UPLOADED = "uploaded"
TaxComputationStatus.EXTRACTING = "extracting"
TaxComputationStatus.EXTRACTED = "extracted"
TaxComputationStatus.PENDING_REVIEW = "pending_review"
TaxComputationStatus.REVIEWED = "reviewed"
TaxComputationStatus.COMPUTING = "computing"
TaxComputationStatus.COMPUTED = "computed"
TaxComputationStatus.EXPORTED = "exported"
```

---

## 🔧 COMMON PATTERNS

### Pattern 1: File Upload & Extraction
```python
async def upload_and_extract(file: UploadFile, cleaning_level: str):
    # Save file
    file_path = f"temp/{file.filename}"
    with open(file_path, "wb") as f:
        f.write(await file.read())
    
    # Extract based on format
    extractor = FileExtractor()
    if file.filename.endswith('.xlsx'):
        text = extractor.extract_from_excel(file_path)
    elif file.filename.endswith('.pdf'):
        text = extractor.extract_from_scanned_pdf(file_path)
    else:
        text = extractor.extract_from_word(file_path)
    
    # Clean
    cleaner = DataCleaner()
    if cleaning_level == "deep":
        cleaned, issues, corrections = cleaner.deep_clean(text)
    elif cleaning_level == "standard":
        cleaned, issues = cleaner.standard_clean(text)
    else:
        cleaned = cleaner.basic_clean(text)
    
    return cleaned, issues
```

### Pattern 2: Multi-Step Tax Computation
```python
def compute_complete_tax(extraction_id: int, tax_rate: float):
    # Retrieve extracted data
    extraction = db.query(TaxExtractedData).filter_by(
        extraction_id=extraction_id
    ).first()
    
    # Parse financial statement
    income_stmt = parse_income_statement(extraction.cleaned_text)
    balance_sheet = parse_balance_sheet(extraction.cleaned_text)
    
    # Compute taxes
    engine = TaxComputationEngine()
    income_tax = engine.compute_income_tax(income_stmt, tax_rate)
    deferred_tax = engine.compute_deferred_tax(balance_sheet, tax_rate)
    
    # Create computation record
    computation = TaxComputationResult(
        income_tax=income_tax,
        deferred_tax=deferred_tax,
        status="computed"
    )
    
    return computation
```

### Pattern 3: Export with Multiple Formats
```python
def export_all_formats(computation_id: str):
    computation = db.query(TaxComputation).filter_by(
        computation_id=computation_id
    ).first()
    
    exporter = TaxComputationExporter()
    
    # Export Excel
    excel_path = f"exports/{computation_id}.xlsx"
    exporter.export_to_excel(computation, excel_path)
    
    # Export Word
    word_path = f"exports/{computation_id}.docx"
    exporter.export_to_word(computation, word_path)
    
    return [excel_path, word_path]
```

---

## ⚠️ ERROR HANDLING

### Common Errors

**File Upload Errors:**
```python
# Check file size
if file.size > 50 * 1024 * 1024:
    raise HTTPException(400, "File too large")

# Check file type
allowed_types = {'xlsx', 'docx', 'csv', 'pdf', 'png', 'jpg'}
if file.filename.split('.')[-1].lower() not in allowed_types:
    raise HTTPException(400, "Invalid file type")
```

**Data Quality Errors:**
```python
# Check data quality
if data_quality == "poor":
    # Flag for manual review
    return {
        "status": "review_required",
        "message": "Data quality too low, manual review required"
    }
```

**Computation Errors:**
```python
try:
    income_tax = engine.compute_income_tax(...)
except ValueError as e:
    logger.error(f"Computation error: {e}")
    raise HTTPException(500, f"Tax computation failed: {str(e)}")
```

---

## 📈 PERFORMANCE TIPS

1. **Large File Processing:**
   - Use `standard_clean()` for faster processing
   - Set appropriate confidence thresholds
   - Consider batch processing for multiple files

2. **OCR Optimization:**
   - Enable OCR only when needed
   - Use `deep_clean()` with `use_llm=False` for speed
   - Pre-process images (rotate, crop) before OCR

3. **Database Queries:**
   - Use indexed fields (extraction_id, computation_id)
   - Paginate history queries
   - Cache frequently accessed computations

---

## 🔐 SECURITY CHECKLIST

- [x] Input validation (file size, type)
- [x] Authentication on all endpoints
- [x] Role-based access control
- [x] Temporary file cleanup
- [x] SQL injection prevention (using ORM)
- [x] CORS configuration
- [x] Rate limiting (implement if needed)

---

## 🧪 TESTING QUICK COMMANDS

```bash
# Run all tests
pytest test_tax_computation.py -v

# Run specific test
pytest test_tax_computation.py::TestTaxComputation::test_income_tax_computation -v

# Run with coverage
pytest test_tax_computation.py --cov=tax_computation

# Test API endpoint
curl -X POST http://localhost:8000/api/v1/tax/upload-financial-statement \
  -F "file=@test.xlsx" \
  -F "engagement_id=E2025-001" \
  -H "Authorization: Bearer YOUR_TOKEN"
```

---

## 📚 KEY FILES

| File | Purpose |
|------|---------|
| `tax_computation.py` | Main module (1,041 lines) |
| `models.py` | Database models (TaxComputation, TaxExtractedData, etc.) |
| `schemas.py` | Pydantic schemas (request/response models) |
| `main.py` | FastAPI app registration |
| `config.py` | Configuration settings |

---

## 🎯 WORKFLOW OVERVIEW

```
Upload File
    ↓
Extract Data (6 formats supported)
    ↓
Clean Data (3 levels available)
    ↓
Data Quality Assessment
    ↓
User Review & Approval
    ↓
Income Tax Computation
    ↓
Deferred Tax Computation
    ↓
Export (Excel/Word)
    ↓
Download File
```

---

## 📞 TROUBLESHOOTING

### Issue: OCR Not Working
- Verify Tesseract installation: `where tesseract`
- Update pytesseract path in config.py
- Check PDF quality (try scanned_pdf format instead of pdf)

### Issue: Low Confidence Scores
- Use `deep_clean()` instead of `standard_clean()`
- Check document quality (orientation, resolution)
- Enable manual review for fair/poor quality

### Issue: Excel Export Formatting
- Verify openpyxl installation: `pip show openpyxl`
- Check export path is writable
- Ensure sufficient disk space

### Issue: File Too Large
- Check max file size in config (default 50MB)
- Try splitting large documents
- Increase TAX_MAX_FILE_SIZE_MB if needed

---

## 📊 EXAMPLE DATA STRUCTURES

### Income Statement
```python
IncomeStatement(
    revenue=500000.00,
    cost_of_goods_sold=200000.00,
    gross_profit=300000.00,
    operating_expenses=100000.00,
    operating_income=200000.00,
    interest_expense=5000.00,
    other_income=10000.00,
    pretax_income=205000.00
)
```

### Tax Computation Result
```python
TaxComputationResult(
    computation_id="TAX-E2025-001-1234567890",
    engagement_id="E2025-001",
    income_tax=IncomeTaxComputation(
        accounting_income=205000.00,
        permanent_differences=5000.00,
        temporary_differences=-10000.00,
        taxable_income=200000.00,
        tax_rate=0.21,
        income_tax_payable=42000.00
    ),
    deferred_tax=DeferredTaxComputation(
        total_deferred_tax_asset=5000.00,
        total_deferred_tax_liability=3000.00,
        net_deferred_tax_position=2000.00
    ),
    status="computed"
)
```

---

**Last Updated:** 2025-11-27  
**Module Status:** ✅ Production Ready  
**Code Quality:** ✅ Fully Documented  

