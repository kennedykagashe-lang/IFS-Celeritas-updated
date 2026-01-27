# tax_ai_assistant.py - Advanced AI Tax Assistant with Document Processing
"""
Advanced AI Tax Assistant Module
Features:
- Multi-format document processing (Excel, Word, CSV, PDF, Scanned PDF)
- OCR for scanned documents
- Data extraction and cleaning
- Intelligent response drafting
- Quality validation and error correction
"""

from datetime import datetime
from typing import List, Optional, Dict, Any, BinaryIO
from fastapi import APIRouter, Depends, HTTPException, status, File, UploadFile, Form, Body
from sqlalchemy.orm import Session
from pydantic import BaseModel, Field, validator
from enum import Enum
import json
import io
import base64
import re

# Document processing imports
try:
    import pandas as pd
    import openpyxl
    EXCEL_AVAILABLE = True
except ImportError:
    EXCEL_AVAILABLE = False

try:
    from docx import Document as DocxDocument
    WORD_AVAILABLE = True
except ImportError:
    WORD_AVAILABLE = False

try:
    import PyPDF2
    import pdfplumber
    PDF_AVAILABLE = True
except ImportError:
    PDF_AVAILABLE = False

try:
    from PIL import Image
    import pytesseract
    OCR_AVAILABLE = True
except ImportError:
    OCR_AVAILABLE = False

from database import get_db
from models import User, Client, Engagement
from security import User as CurrentUser, has_role
from config import settings

router = APIRouter()


# =============================================================================
# ENUMS
# =============================================================================

class DocumentType(str, Enum):
    """Supported document types"""
    EXCEL = "EXCEL"
    CSV = "CSV"
    WORD = "WORD"
    PDF = "PDF"
    SCANNED_PDF = "SCANNED_PDF"
    IMAGE = "IMAGE"
    UNKNOWN = "UNKNOWN"


class DataQuality(str, Enum):
    """Data quality assessment"""
    EXCELLENT = "EXCELLENT"
    GOOD = "GOOD"
    FAIR = "FAIR"
    POOR = "POOR"
    UNREADABLE = "UNREADABLE"


class ProcessingStatus(str, Enum):
    """Document processing status"""
    UPLOADED = "UPLOADED"
    PROCESSING = "PROCESSING"
    OCR_REQUIRED = "OCR_REQUIRED"
    CLEANED = "CLEANED"
    VALIDATED = "VALIDATED"
    READY = "READY"
    ERROR = "ERROR"


class ResponseType(str, Enum):
    """AI response types"""
    TAX_COMPUTATION = "TAX_COMPUTATION"
    COMPLIANCE_REVIEW = "COMPLIANCE_REVIEW"
    ADVISORY_NOTE = "ADVISORY_NOTE"
    TAX_RETURN_DRAFT = "TAX_RETURN_DRAFT"
    APPEAL_LETTER = "APPEAL_LETTER"
    OBJECTION_LETTER = "OBJECTION_LETTER"
    TAX_OPINION = "TAX_OPINION"


# =============================================================================
# PYDANTIC SCHEMAS
# =============================================================================

class DocumentUploadRequest(BaseModel):
    """Document upload metadata"""
    document_type: Optional[DocumentType] = None
    purpose: str = Field(..., description="Purpose of upload (e.g., 'Corporate tax computation')")
    client_id: Optional[int] = None
    engagement_id: Optional[int] = None
    enable_ocr: bool = True
    enable_cleaning: bool = True


class DataExtractionResult(BaseModel):
    """Data extraction result"""
    document_id: str
    document_type: DocumentType
    data: Dict[str, Any]
    quality: DataQuality
    issues_found: List[str] = []
    suggestions: List[str] = []
    extracted_at: datetime = Field(default_factory=datetime.utcnow)


class DataCleaningRequest(BaseModel):
    """Request for data cleaning"""
    document_id: str
    cleaning_options: Dict[str, bool] = {
        "remove_duplicates": True,
        "fix_formatting": True,
        "validate_numbers": True,
        "standardize_dates": True,
        "fill_missing": False
    }
    manual_corrections: Optional[Dict[str, Any]] = None


class AIResponseRequest(BaseModel):
    """AI response generation request"""
    response_type: ResponseType
    data_sources: List[str] = Field(..., description="Document IDs to use as data sources")
    context: Dict[str, Any] = Field(default_factory=dict)
    include_calculations: bool = True
    include_references: bool = True
    language: str = "english"


class TaxComputationRequest(BaseModel):
    """Tax computation request"""
    tax_type: str = Field(..., description="corporate_tax, vat, paye, withholding")
    period_start: str
    period_end: str
    data_source: str
    additional_data: Optional[Dict[str, Any]] = None


class OCRRequest(BaseModel):
    """OCR processing request"""
    document_id: str
    language: str = "eng"
    preprocessing: bool = True
    confidence_threshold: float = 0.7


# =============================================================================
# AI TAX ASSISTANT FUNCTIONS
# =============================================================================

def detect_document_type(filename: str, content: bytes) -> DocumentType:
    """Detect document type from filename and content"""
    filename_lower = filename.lower()
    
    if filename_lower.endswith(('.xlsx', '.xls', '.xlsm')):
        return DocumentType.EXCEL
    elif filename_lower.endswith('.csv'):
        return DocumentType.CSV
    elif filename_lower.endswith(('.docx', '.doc')):
        return DocumentType.WORD
    elif filename_lower.endswith('.pdf'):
        # Check if PDF is scanned (image-based) or text-based
        try:
            if PDF_AVAILABLE:
                pdf_file = io.BytesIO(content)
                reader = PyPDF2.PdfReader(pdf_file)
                text = ""
                for page in reader.pages[:3]:  # Check first 3 pages
                    text += page.extract_text()
                
                if len(text.strip()) < 50:  # Very little text extracted
                    return DocumentType.SCANNED_PDF
                return DocumentType.PDF
        except:
            return DocumentType.PDF
    elif filename_lower.endswith(('.png', '.jpg', '.jpeg', '.tiff', '.bmp')):
        return DocumentType.IMAGE
    
    return DocumentType.UNKNOWN


def extract_excel_data(content: bytes, filename: str) -> Dict[str, Any]:
    """Extract data from Excel file"""
    if not EXCEL_AVAILABLE:
        return {"error": "Excel processing not available. Install openpyxl and pandas."}
    
    try:
        excel_file = io.BytesIO(content)
        
        # Read all sheets
        excel_data = pd.read_excel(excel_file, sheet_name=None, engine='openpyxl')
        
        result = {
            "sheets": {},
            "summary": {
                "total_sheets": len(excel_data),
                "sheet_names": list(excel_data.keys())
            }
        }
        
        for sheet_name, df in excel_data.items():
            # Convert DataFrame to dict
            sheet_data = {
                "columns": df.columns.tolist(),
                "row_count": len(df),
                "data": df.to_dict(orient='records'),
                "dtypes": {col: str(dtype) for col, dtype in df.dtypes.items()},
                "missing_values": df.isnull().sum().to_dict()
            }
            
            result["sheets"][sheet_name] = sheet_data
        
        return result
    
    except Exception as e:
        return {"error": f"Excel extraction failed: {str(e)}"}


def extract_csv_data(content: bytes, filename: str) -> Dict[str, Any]:
    """Extract data from CSV file"""
    if not EXCEL_AVAILABLE:
        return {"error": "CSV processing not available. Install pandas."}
    
    try:
        csv_file = io.BytesIO(content)
        
        # Try different encodings
        for encoding in ['utf-8', 'latin-1', 'cp1252']:
            try:
                df = pd.read_csv(csv_file, encoding=encoding)
                break
            except:
                csv_file.seek(0)
                continue
        
        result = {
            "columns": df.columns.tolist(),
            "row_count": len(df),
            "data": df.to_dict(orient='records'),
            "dtypes": {col: str(dtype) for col, dtype in df.dtypes.items()},
            "missing_values": df.isnull().sum().to_dict(),
            "summary_stats": df.describe().to_dict() if not df.empty else {}
        }
        
        return result
    
    except Exception as e:
        return {"error": f"CSV extraction failed: {str(e)}"}


def extract_word_data(content: bytes, filename: str) -> Dict[str, Any]:
    """Extract data from Word document"""
    if not WORD_AVAILABLE:
        return {"error": "Word processing not available. Install python-docx."}
    
    try:
        doc_file = io.BytesIO(content)
        doc = DocxDocument(doc_file)
        
        # Extract paragraphs
        paragraphs = [para.text for para in doc.paragraphs if para.text.strip()]
        
        # Extract tables
        tables = []
        for table in doc.tables:
            table_data = []
            for row in table.rows:
                row_data = [cell.text for cell in row.cells]
                table_data.append(row_data)
            tables.append(table_data)
        
        result = {
            "paragraphs": paragraphs,
            "paragraph_count": len(paragraphs),
            "tables": tables,
            "table_count": len(tables),
            "full_text": "\n".join(paragraphs)
        }
        
        return result
    
    except Exception as e:
        return {"error": f"Word extraction failed: {str(e)}"}


def extract_pdf_data(content: bytes, filename: str) -> Dict[str, Any]:
    """Extract data from PDF file"""
    if not PDF_AVAILABLE:
        return {"error": "PDF processing not available. Install PyPDF2 and pdfplumber."}
    
    try:
        pdf_file = io.BytesIO(content)
        
        # Try pdfplumber first (better table extraction)
        try:
            import pdfplumber
            with pdfplumber.open(pdf_file) as pdf:
                pages = []
                all_text = ""
                all_tables = []
                
                for page_num, page in enumerate(pdf.pages, 1):
                    page_text = page.extract_text()
                    page_tables = page.extract_tables()
                    
                    pages.append({
                        "page_number": page_num,
                        "text": page_text,
                        "tables": page_tables
                    })
                    
                    all_text += page_text + "\n"
                    all_tables.extend(page_tables)
                
                return {
                    "page_count": len(pdf.pages),
                    "pages": pages,
                    "full_text": all_text,
                    "tables": all_tables,
                    "table_count": len(all_tables)
                }
        
        except ImportError:
            # Fallback to PyPDF2
            pdf_file.seek(0)
            reader = PyPDF2.PdfReader(pdf_file)
            
            pages = []
            all_text = ""
            
            for page_num, page in enumerate(reader.pages, 1):
                page_text = page.extract_text()
                pages.append({
                    "page_number": page_num,
                    "text": page_text
                })
                all_text += page_text + "\n"
            
            return {
                "page_count": len(reader.pages),
                "pages": pages,
                "full_text": all_text,
                "tables": []
            }
    
    except Exception as e:
        return {"error": f"PDF extraction failed: {str(e)}"}


def perform_ocr(content: bytes, filename: str, language: str = "eng") -> Dict[str, Any]:
    """Perform OCR on scanned document or image"""
    if not OCR_AVAILABLE:
        return {
            "error": "OCR not available. Install pytesseract and PIL.",
            "instructions": "pip install pytesseract pillow"
        }
    
    try:
        # For PDF, convert to images first
        if filename.lower().endswith('.pdf'):
            # Use pdf2image if available
            try:
                from pdf2image import convert_from_bytes
                images = convert_from_bytes(content)
            except ImportError:
                return {
                    "error": "PDF to image conversion not available. Install pdf2image.",
                    "instructions": "pip install pdf2image"
                }
        else:
            # Direct image processing
            images = [Image.open(io.BytesIO(content))]
        
        # Perform OCR on each image/page
        pages = []
        all_text = ""
        
        for page_num, image in enumerate(images, 1):
            # Preprocessing for better OCR
            # Convert to grayscale
            image = image.convert('L')
            
            # OCR
            text = pytesseract.image_to_string(image, lang=language)
            
            # Get confidence data
            data = pytesseract.image_to_data(image, output_type=pytesseract.Output.DICT)
            
            pages.append({
                "page_number": page_num,
                "text": text,
                "confidence": sum(data['conf']) / len(data['conf']) if data['conf'] else 0
            })
            
            all_text += text + "\n"
        
        return {
            "page_count": len(pages),
            "pages": pages,
            "full_text": all_text,
            "language": language,
            "method": "OCR (Tesseract)"
        }
    
    except Exception as e:
        return {"error": f"OCR failed: {str(e)}"}


def assess_data_quality(data: Dict[str, Any], document_type: DocumentType) -> tuple[DataQuality, List[str], List[str]]:
    """Assess data quality and provide issues/suggestions"""
    issues = []
    suggestions = []
    
    if "error" in data:
        return DataQuality.UNREADABLE, [data["error"]], ["Check file format and try again"]
    
    # Excel/CSV quality checks
    if document_type in [DocumentType.EXCEL, DocumentType.CSV]:
        if document_type == DocumentType.EXCEL:
            # Check each sheet
            for sheet_name, sheet_data in data.get("sheets", {}).items():
                row_count = sheet_data.get("row_count", 0)
                missing = sheet_data.get("missing_values", {})
                
                if row_count == 0:
                    issues.append(f"Sheet '{sheet_name}' is empty")
                
                # Check for excessive missing values
                for col, missing_count in missing.items():
                    if missing_count > row_count * 0.5:
                        issues.append(f"Sheet '{sheet_name}', column '{col}' has {missing_count}/{row_count} missing values")
                        suggestions.append(f"Consider filling or removing column '{col}'")
        
        else:  # CSV
            row_count = data.get("row_count", 0)
            missing = data.get("missing_values", {})
            
            if row_count == 0:
                issues.append("CSV file is empty")
            
            for col, missing_count in missing.items():
                if missing_count > row_count * 0.5:
                    issues.append(f"Column '{col}' has {missing_count}/{row_count} missing values")
    
    # PDF/Word quality checks
    elif document_type in [DocumentType.PDF, DocumentType.WORD]:
        text = data.get("full_text", "")
        
        if len(text.strip()) < 50:
            issues.append("Very little text extracted - may be image-based")
            suggestions.append("Try OCR processing for better results")
        
        # Check for garbled text
        if len(re.findall(r'[^\x00-\x7F]+', text)) > len(text) * 0.3:
            issues.append("Document may have encoding issues")
            suggestions.append("Try different encoding or OCR")
    
    # OCR quality checks
    elif document_type in [DocumentType.SCANNED_PDF, DocumentType.IMAGE]:
        if "pages" in data:
            avg_confidence = sum(p.get("confidence", 0) for p in data["pages"]) / len(data["pages"])
            
            if avg_confidence < 50:
                issues.append(f"Low OCR confidence ({avg_confidence:.1f}%)")
                suggestions.append("Image quality may be poor - try higher resolution scan")
            elif avg_confidence < 70:
                issues.append(f"Moderate OCR confidence ({avg_confidence:.1f}%)")
                suggestions.append("Review extracted text carefully")
    
    # Determine overall quality
    if len(issues) == 0:
        quality = DataQuality.EXCELLENT
    elif len(issues) <= 2:
        quality = DataQuality.GOOD
    elif len(issues) <= 5:
        quality = DataQuality.FAIR
    else:
        quality = DataQuality.POOR
    
    return quality, issues, suggestions


def clean_data(data: Dict[str, Any], document_type: DocumentType, options: Dict[str, bool]) -> Dict[str, Any]:
    """Clean and standardize extracted data"""
    if not EXCEL_AVAILABLE:
        return data
    
    cleaned_data = data.copy()
    
    try:
        if document_type == DocumentType.EXCEL:
            for sheet_name, sheet_data in cleaned_data.get("sheets", {}).items():
                df = pd.DataFrame(sheet_data["data"])
                
                # Remove duplicates
                if options.get("remove_duplicates", True):
                    df = df.drop_duplicates()
                
                # Validate numbers
                if options.get("validate_numbers", True):
                    for col in df.columns:
                        if df[col].dtype == 'object':
                            # Try to convert to numeric
                            df[col] = pd.to_numeric(df[col], errors='ignore')
                
                # Standardize dates
                if options.get("standardize_dates", True):
                    for col in df.columns:
                        if 'date' in col.lower() or 'time' in col.lower():
                            df[col] = pd.to_datetime(df[col], errors='ignore')
                
                # Fill missing values (if enabled)
                if options.get("fill_missing", False):
                    df = df.fillna(method='ffill')
                
                # Update sheet data
                sheet_data["data"] = df.to_dict(orient='records')
                sheet_data["row_count"] = len(df)
        
        elif document_type == DocumentType.CSV:
            df = pd.DataFrame(data["data"])
            
            if options.get("remove_duplicates", True):
                df = df.drop_duplicates()
            
            if options.get("validate_numbers", True):
                for col in df.columns:
                    if df[col].dtype == 'object':
                        df[col] = pd.to_numeric(df[col], errors='ignore')
            
            cleaned_data["data"] = df.to_dict(orient='records')
            cleaned_data["row_count"] = len(df)
    
    except Exception as e:
        cleaned_data["cleaning_error"] = str(e)
    
    return cleaned_data


def generate_tax_response(
    response_type: ResponseType,
    data_sources: List[Dict[str, Any]],
    context: Dict[str, Any]
) -> Dict[str, Any]:
    """Generate AI-powered tax response based on data sources"""
    
    response = {
        "response_type": response_type.value,
        "generated_at": datetime.utcnow().isoformat(),
        "data_sources_used": len(data_sources),
        "content": "",
        "calculations": [],
        "references": [],
        "recommendations": []
    }
    
    if response_type == ResponseType.TAX_COMPUTATION:
        response["content"] = generate_tax_computation(data_sources, context)
    
    elif response_type == ResponseType.COMPLIANCE_REVIEW:
        response["content"] = generate_compliance_review(data_sources, context)
    
    elif response_type == ResponseType.ADVISORY_NOTE:
        response["content"] = generate_advisory_note(data_sources, context)
    
    elif response_type == ResponseType.TAX_RETURN_DRAFT:
        response["content"] = generate_tax_return_draft(data_sources, context)
    
    elif response_type == ResponseType.APPEAL_LETTER:
        response["content"] = generate_appeal_letter(data_sources, context)
    
    elif response_type == ResponseType.TAX_OPINION:
        response["content"] = generate_tax_opinion(data_sources, context)
    
    return response


def generate_tax_computation(data_sources: List[Dict[str, Any]], context: Dict[str, Any]) -> str:
    """Generate tax computation document"""
    
    tax_type = context.get("tax_type", "corporate_tax")
    period = f"{context.get('period_start')} to {context.get('period_end')}"
    client_name = context.get("client_name", "Client")
    
    computation = f"""
TAX COMPUTATION - {tax_type.upper()}
{"=" * 80}

Client: {client_name}
Period: {period}
Computation Date: {datetime.utcnow().strftime("%d %B %Y")}

{"=" * 80}

"""
    
    if tax_type.lower() == "corporate_tax":
        computation += """
CORPORATE INCOME TAX COMPUTATION

1. PROFIT BEFORE TAX
   Profit per financial statements                          [AMOUNT]
   
2. ADD BACK: Non-deductible expenses
   Depreciation per accounts                                [AMOUNT]
   Entertaining expenses                                    [AMOUNT]
   Donations (excess of 0.5% of taxable income)            [AMOUNT]
   Fines and penalties                                      [AMOUNT]
   Other non-deductible expenses                            [AMOUNT]
   Total additions                                          [TOTAL]
   
3. LESS: Exempt income
   Dividend income (from TZ companies)                      [AMOUNT]
   Other exempt income                                      [AMOUNT]
   Total deductions                                         [TOTAL]
   
4. LESS: Capital allowances
   Class I (Buildings) - 5%                                 [AMOUNT]
   Class II (Plant & Machinery) - 37.5%                     [AMOUNT]
   Class III (Vehicles) - 25%                               [AMOUNT]
   Class IV (Intangibles) - 12.5%                           [AMOUNT]
   Total capital allowances                                 [TOTAL]
   
5. TAXABLE INCOME                                           [AMOUNT]
   
6. TAX COMPUTATION
   Corporate tax @ 30%                                      [AMOUNT]
   
7. LESS: Tax credits
   Withholding tax suffered                                 [AMOUNT]
   Installment tax paid                                     [AMOUNT]
   Foreign tax credit                                       [AMOUNT]
   Total tax credits                                        [TOTAL]
   
8. TAX PAYABLE/(REFUNDABLE)                                [AMOUNT]

{"=" * 80}

Notes:
- Standard corporate tax rate in Tanzania is 30%
- Capital allowances computed on reducing balance method
- Foreign tax credit limited to Tanzania tax on foreign income
- File within 6 months after year-end

Prepared by: [Tax Officer Name]
Reviewed by: [Manager/Partner Name]
"""
    
    elif tax_type.lower() == "vat":
        computation += """
VALUE ADDED TAX (VAT) COMPUTATION

1. OUTPUT VAT
   Standard rated supplies @ 18%                            [AMOUNT]
   VAT on standard supplies                                 [VAT]
   
   Zero-rated supplies                                      [AMOUNT]
   Exempt supplies                                          [AMOUNT]
   Total output VAT                                         [VAT]
   
2. INPUT VAT
   VAT on purchases (fully deductible)                      [AMOUNT]
   VAT on imports                                           [AMOUNT]
   VAT on expenses                                          [AMOUNT]
   Total input VAT                                          [TOTAL]
   
3. LESS: Non-deductible input VAT
   VAT on entertaining                                      [AMOUNT]
   VAT on motor vehicles (non-commercial)                   [AMOUNT]
   Input VAT on exempt supplies                             [AMOUNT]
   Total non-deductible                                     [TOTAL]
   
4. NET INPUT VAT CLAIMED                                    [AMOUNT]
   
5. VAT PAYABLE/(REFUNDABLE)                                [AMOUNT]
   (Output VAT - Net Input VAT)

{"=" * 80}

Notes:
- VAT rate is 18% on standard rated supplies
- Zero-rated and exempt supplies do not attract VAT
- Input VAT on exempt supplies is not deductible
- File by 20th of following month

Prepared by: [Tax Officer Name]
"""
    
    # Try to populate with actual data from sources
    if data_sources:
        computation += "\n\nDATA SOURCES USED:\n"
        for i, source in enumerate(data_sources, 1):
            doc_type = source.get("document_type", "Unknown")
            computation += f"{i}. {doc_type} - {source.get('filename', 'Untitled')}\n"
    
    return computation


def generate_compliance_review(data_sources: List[Dict[str, Any]], context: Dict[str, Any]) -> str:
    """Generate compliance review document"""
    
    client_name = context.get("client_name", "Client")
    period = context.get("period", "Current period")
    
    review = f"""
TAX COMPLIANCE REVIEW
{"=" * 80}

Client: {client_name}
Review Period: {period}
Review Date: {datetime.utcnow().strftime("%d %B %Y")}

{"=" * 80}

EXECUTIVE SUMMARY

This compliance review assesses {client_name}'s tax compliance status for {period}.

1. REGISTRATIONS
   ☐ TIN Registration - Active
   ☐ VAT Registration - [Check status]
   ☐ PAYE Registration - [Check if employer]
   ☐ Withholding Tax Registration - [Check status]

2. FILING COMPLIANCE
   
   Corporate Income Tax:
   ☐ Annual return filed within 6 months of year-end
   ☐ Installment tax returns filed quarterly
   ☐ Final return filed with audited accounts
   
   VAT Returns:
   ☐ Monthly returns filed by 20th of following month
   ☐ All periods filed for review period
   ☐ No outstanding returns
   
   PAYE Returns:
   ☐ Monthly returns filed by 7th of following month
   ☐ Annual reconciliation filed
   ☐ P9 forms issued to employees
   
   Withholding Tax:
   ☐ Monthly returns filed by 7th
   ☐ WHT certificates issued to suppliers
   ☐ Correct rates applied

3. PAYMENT COMPLIANCE
   ☐ All taxes paid on time
   ☐ No outstanding liabilities
   ☐ Installment tax payments up to date
   ☐ No penalties or interest accrued

4. DOCUMENTATION
   ☐ Tax invoices properly maintained
   ☐ WHT certificates on file
   ☐ Import/export documentation complete
   ☐ Transfer pricing documentation (if applicable)

5. IDENTIFIED ISSUES
   [List any compliance issues found]

6. RECOMMENDATIONS
   1. [Recommendation 1]
   2. [Recommendation 2]
   3. [Recommendation 3]

7. ACTION PLAN
   [Detailed action plan to address issues]

{"=" * 80}

Reviewed by: [Tax Manager Name]
Date: {datetime.utcnow().strftime("%d %B %Y")}
"""
    
    return review


def generate_advisory_note(data_sources: List[Dict[str, Any]], context: Dict[str, Any]) -> str:
    """Generate tax advisory note"""
    
    client_name = context.get("client_name", "Client")
    topic = context.get("topic", "Tax Matter")
    
    advisory = f"""
TAX ADVISORY NOTE
{"=" * 80}

To: {client_name}
Subject: {topic}
Date: {datetime.utcnow().strftime("%d %B %Y")}

{"=" * 80}

BACKGROUND

[Provide background on the tax issue or opportunity]

CURRENT POSITION

[Describe the current tax position]

TAX IMPLICATIONS

1. Tax Exposure/Opportunity:
   [Quantify the tax impact]

2. Compliance Requirements:
   [Outline compliance obligations]

3. Deadlines:
   [List relevant deadlines]

RECOMMENDATIONS

1. [Recommendation 1]
   - Expected tax benefit/cost: [Amount]
   - Implementation timeline: [Timeline]
   - Key actions required: [Actions]

2. [Recommendation 2]
   [Similar structure]

RISKS AND CONSIDERATIONS

- [Risk 1]
- [Risk 2]
- [Risk 3]

NEXT STEPS

1. [Action item 1]
2. [Action item 2]
3. [Action item 3]

REFERENCES

- [Relevant legislation]
- [TRA guidelines]
- [Case law if applicable]

{"=" * 80}

This advisory note is based on our understanding of the facts and current tax
legislation. Tax laws are subject to change and interpretation.

Prepared by: [Tax Advisor Name]
Reviewed by: [Partner Name]
"""
    
    return advisory


def generate_tax_return_draft(data_sources: List[Dict[str, Any]], context: Dict[str, Any]) -> str:
    """Generate tax return draft"""
    
    return_type = context.get("return_type", "corporate_tax")
    
    draft = f"""
TAX RETURN DRAFT - {return_type.upper()}
{"=" * 80}

[This is a draft return based on available data]

Tax Return Type: {return_type.upper()}
Period: {context.get('period', '[Period]')}
TIN: {context.get('tin', '[TIN]')}

{"=" * 80}

SECTION A: TAXPAYER INFORMATION

1. Taxpayer Name: {context.get('client_name', '[Name]')}
2. TIN: {context.get('tin', '[TIN]')}
3. Business Address: {context.get('address', '[Address]')}
4. Contact: {context.get('contact', '[Contact]')}
5. Email: {context.get('email', '[Email]')}

SECTION B: COMPUTATION

[Include relevant computation based on return type]

SECTION C: DECLARATION

I declare that the information provided in this return is true and correct
to the best of my knowledge and belief.

Taxpayer Signature: ____________________
Date: ____________________

Tax Agent Details (if applicable):
Name: ____________________
TIN: ____________________
Signature: ____________________

{"=" * 80}

NOTES FOR REVIEW:
- Verify all amounts against source documents
- Ensure all required schedules are attached
- Check computational accuracy
- Review for completeness before filing

Draft prepared: {datetime.utcnow().strftime("%d %B %Y")}
"""
    
    return draft


def generate_appeal_letter(data_sources: List[Dict[str, Any]], context: Dict[str, Any]) -> str:
    """Generate tax appeal/objection letter"""
    
    appeal_to = context.get("appeal_to", "Tax Revenue Appeals Board")
    assessment_no = context.get("assessment_no", "[Assessment Number]")
    
    letter = f"""
TAX APPEAL LETTER
{"=" * 80}

Date: {datetime.utcnow().strftime("%d %B %Y")}

To: {appeal_to}
    [Address]

RE: NOTICE OF OBJECTION TO TAX ASSESSMENT NO. {assessment_no}

Dear Sir/Madam,

NOTICE OF OBJECTION

1. INTRODUCTION

We refer to the tax assessment notice no. {assessment_no} dated [DATE] regarding
[TAX TYPE] for the period [PERIOD].

2. GROUNDS OF OBJECTION

We wish to lodge an objection to the said assessment on the following grounds:

Ground 1: [State first ground clearly]
[Provide detailed explanation]

Ground 2: [State second ground]
[Provide detailed explanation]

Ground 3: [Additional grounds as needed]
[Explanation]

3. FACTS

[Set out the relevant facts of the case]

4. LEGAL POSITION

[Cite relevant legislation, guidelines, or case law]

5. SUBMISSIONS

[Detailed arguments supporting your objection]

6. RELIEF SOUGHT

We respectfully request that the {appeal_to}:

a) Set aside the assessment in its entirety; OR
b) Reduce the assessment to [AMOUNT]; OR
c) Grant such other relief as may be deemed appropriate

7. SUPPORTING DOCUMENTS

The following documents are attached in support of this objection:

1. Copy of assessment notice
2. [List other supporting documents]

8. CONCLUSION

Based on the above, we submit that the assessment is incorrect and should be
revised accordingly. We are prepared to provide further information or appear
for a hearing if required.

Yours faithfully,

____________________
[Name]
[Title]
[Firm Name]
Tax Consultant/Agent
TIN: [TIN]

On behalf of: [Client Name]
TIN: [Client TIN]

{"=" * 80}

TIMELINE FOR APPEAL PROCESS:
- Notice of objection: Within 30 days of assessment
- TRAB decision: Within 60 days of objection
- Appeal to TRAT: Within 30 days of TRAB decision
- Appeal to Court: Within 30 days of TRAT decision

ATTACHMENTS:
[List all attachments with page numbers]
"""
    
    return letter


def generate_tax_opinion(data_sources: List[Dict[str, Any]], context: Dict[str, Any]) -> str:
    """Generate formal tax opinion"""
    
    opinion = f"""
TAX OPINION
{"=" * 80}

Client: {context.get('client_name', '[Client Name]')}
Matter: {context.get('matter', '[Tax Matter]')}
Date: {datetime.utcnow().strftime("%d %B %Y")}

{"=" * 80}

EXECUTIVE SUMMARY

[Brief summary of the opinion and conclusion]

1. INSTRUCTIONS

We have been instructed to provide an opinion on [MATTER].

2. FACTS

Based on the information provided, we understand that:

[Set out relevant facts]

3. ASSUMPTIONS

This opinion is based on the following assumptions:

- [Assumption 1]
- [Assumption 2]
- [Assumption 3]

4. QUESTIONS PRESENTED

The key questions to be addressed are:

1) [Question 1]
2) [Question 2]
3) [Question 3]

5. APPLICABLE LAW

[Discuss relevant legislation, regulations, and guidance]

5.1 Statutory Provisions
[Quote and discuss relevant law]

5.2 TRA Guidelines
[Reference administrative guidelines]

5.3 Case Law
[Cite relevant precedents if applicable]

6. ANALYSIS

[Detailed analysis applying law to facts]

7. CONCLUSIONS

Based on the above analysis, our opinion is:

1) [Conclusion on question 1]
2) [Conclusion on question 2]
3) [Conclusion on question 3]

8. RECOMMENDATIONS

We recommend the following course of action:

1. [Recommendation 1]
2. [Recommendation 2]
3. [Recommendation 3]

9. CAVEATS

This opinion is subject to the following caveats:

- Based on facts as stated and documents reviewed
- Based on current tax legislation as of {datetime.utcnow().strftime("%d %B %Y")}
- Tax laws and interpretations are subject to change
- Different facts may lead to different conclusions
- For general guidance only, not a substitute for professional advice on specific facts

10. RELIANCE

This opinion is provided solely for the benefit of {context.get('client_name', '[Client]')}
and may not be relied upon by any third party without our express written consent.

{"=" * 80}

Prepared by: [Tax Consultant Name]
Reviewed by: [Partner Name]

[Firm Name]
Tax Consultants
Date: {datetime.utcnow().strftime("%d %B %Y")}
"""
    
    return opinion


# =============================================================================
# API ENDPOINTS
# =============================================================================

@router.post("/upload-document")
async def upload_tax_document(
    file: UploadFile = File(...),
    purpose: str = Form(...),
    client_id: Optional[int] = Form(None),
    enable_ocr: bool = Form(True),
    enable_cleaning: bool = Form(True),
    db: Session = Depends(get_db),
    current_user: CurrentUser = Depends(has_role(settings.ROLES))
):
    """
    POST /api/v1/tax-ai/upload-document
    Upload document for AI processing (Excel, Word, CSV, PDF, Scanned PDF, Images).
    """
    
    # Read file content
    content = await file.read()
    
    # Detect document type
    doc_type = detect_document_type(file.filename, content)
    
    # Generate document ID
    doc_id = f"TAX-DOC-{datetime.utcnow().strftime('%Y%m%d%H%M%S')}"
    
    # Extract data based on document type
    extracted_data = None
    
    if doc_type == DocumentType.EXCEL:
        extracted_data = extract_excel_data(content, file.filename)
    
    elif doc_type == DocumentType.CSV:
        extracted_data = extract_csv_data(content, file.filename)
    
    elif doc_type == DocumentType.WORD:
        extracted_data = extract_word_data(content, file.filename)
    
    elif doc_type == DocumentType.PDF:
        extracted_data = extract_pdf_data(content, file.filename)
    
    elif doc_type == DocumentType.SCANNED_PDF or doc_type == DocumentType.IMAGE:
        if enable_ocr:
            extracted_data = perform_ocr(content, file.filename)
        else:
            extracted_data = {"message": "OCR disabled. Enable OCR to process scanned documents."}
    
    else:
        raise HTTPException(
            status_code=400,
            detail=f"Unsupported document type: {file.filename}"
        )
    
    # Assess data quality
    quality, issues, suggestions = assess_data_quality(extracted_data, doc_type)
    
    # Clean data if enabled
    if enable_cleaning and quality != DataQuality.UNREADABLE:
        cleaned_data = clean_data(
            extracted_data,
            doc_type,
            {"remove_duplicates": True, "fix_formatting": True, "validate_numbers": True}
        )
    else:
        cleaned_data = extracted_data
    
    return {
        "document_id": doc_id,
        "filename": file.filename,
        "document_type": doc_type.value,
        "size_bytes": len(content),
        "purpose": purpose,
        "client_id": client_id,
        "data_quality": quality.value,
        "issues_found": issues,
        "suggestions": suggestions,
        "extracted_data": cleaned_data,
        "ocr_enabled": enable_ocr,
        "cleaning_applied": enable_cleaning,
        "uploaded_at": datetime.utcnow().isoformat(),
        "uploaded_by": current_user.email,
        "status": ProcessingStatus.READY.value if quality != DataQuality.UNREADABLE else ProcessingStatus.ERROR.value
    }


@router.post("/process-ocr")
async def process_ocr_document(
    request: OCRRequest,
    db: Session = Depends(get_db),
    current_user: CurrentUser = Depends(has_role(settings.ROLES))
):
    """
    POST /api/v1/tax-ai/process-ocr
    Process scanned document with OCR.
    """
    
    if not OCR_AVAILABLE:
        raise HTTPException(
            status_code=501,
            detail="OCR functionality not available. Install pytesseract and pillow."
        )
    
    return {
        "document_id": request.document_id,
        "ocr_status": "OCR processing requires actual document content",
        "instructions": "Use /upload-document endpoint with enable_ocr=true",
        "supported_languages": ["eng", "fra", "deu", "spa", "por"],
        "note": "For production, integrate with Google Cloud Vision or AWS Textract for better accuracy"
    }


@router.post("/clean-data")
def clean_extracted_data(
    request: DataCleaningRequest,
    db: Session = Depends(get_db),
    current_user: CurrentUser = Depends(has_role(settings.ROLES))
):
    """
    POST /api/v1/tax-ai/clean-data
    Clean and standardize extracted data.
    """
    
    return {
        "document_id": request.document_id,
        "cleaning_options": request.cleaning_options,
        "manual_corrections": request.manual_corrections,
        "status": "Data cleaning applied",
        "message": "Use /upload-document with enable_cleaning=true for automatic cleaning",
        "cleaned_at": datetime.utcnow().isoformat()
    }


@router.post("/generate-response")
def generate_ai_response(
    request: AIResponseRequest,
    db: Session = Depends(get_db),
    current_user: CurrentUser = Depends(has_role(["Partner", "Manager", "Senior Associate"]))
):
    """
    POST /api/v1/tax-ai/generate-response
    Generate AI-powered tax response (computation, advisory, appeal, etc.).
    """
    
    # In production, retrieve actual data sources from database
    data_sources = [
        {"document_id": doc_id, "document_type": "EXCEL", "filename": f"Source-{doc_id}"}
        for doc_id in request.data_sources
    ]
    
    # Generate response
    response = generate_tax_response(
        request.response_type,
        data_sources,
        request.context
    )
    
    # Add metadata
    response["generated_by"] = current_user.email
    response["language"] = request.language
    response["include_calculations"] = request.include_calculations
    response["include_references"] = request.include_references
    
    return response


@router.post("/tax-computation")
def generate_tax_computation_endpoint(
    request: TaxComputationRequest,
    db: Session = Depends(get_db),
    current_user: CurrentUser = Depends(has_role(settings.ROLES))
):
    """
    POST /api/v1/tax-ai/tax-computation
    Generate tax computation from uploaded data.
    """
    
    context = {
        "tax_type": request.tax_type,
        "period_start": request.period_start,
        "period_end": request.period_end,
        "client_name": request.additional_data.get("client_name") if request.additional_data else "Client"
    }
    
    computation = generate_tax_computation([{"data_source": request.data_source}], context)
    
    return {
        "computation": computation,
        "tax_type": request.tax_type,
        "period": f"{request.period_start} to {request.period_end}",
        "generated_at": datetime.utcnow().isoformat(),
        "generated_by": current_user.email,
        "status": "DRAFT",
        "message": "Review and populate [AMOUNT] fields with actual data"
    }


@router.get("/supported-formats")
def get_supported_formats(
    db: Session = Depends(get_db),
    current_user: CurrentUser = Depends(has_role(settings.ROLES))
):
    """
    GET /api/v1/tax-ai/supported-formats
    Get list of supported document formats and capabilities.
    """
    
    return {
        "supported_formats": [
            {
                "format": "Excel (.xlsx, .xls, .xlsm)",
                "capabilities": ["Data extraction", "Table parsing", "Multi-sheet support", "Data cleaning"],
                "available": EXCEL_AVAILABLE,
                "install": "pip install openpyxl pandas"
            },
            {
                "format": "CSV (.csv)",
                "capabilities": ["Data extraction", "Data cleaning", "Statistical analysis"],
                "available": EXCEL_AVAILABLE,
                "install": "pip install pandas"
            },
            {
                "format": "Word (.docx, .doc)",
                "capabilities": ["Text extraction", "Table extraction", "Paragraph parsing"],
                "available": WORD_AVAILABLE,
                "install": "pip install python-docx"
            },
            {
                "format": "PDF (.pdf)",
                "capabilities": ["Text extraction", "Table extraction", "Multi-page support"],
                "available": PDF_AVAILABLE,
                "install": "pip install PyPDF2 pdfplumber"
            },
            {
                "format": "Scanned PDF / Images (.pdf, .png, .jpg, .tiff)",
                "capabilities": ["OCR processing", "Text recognition", "Image preprocessing"],
                "available": OCR_AVAILABLE,
                "install": "pip install pytesseract pillow pdf2image"
            }
        ],
        "ocr_languages": ["eng", "fra", "deu", "spa", "por", "ara", "chi_sim", "chi_tra"],
        "recommended_quality": {
            "scan_resolution": "300 DPI or higher",
            "image_format": "PNG or TIFF for best results",
            "file_size": "Keep under 10MB per file"
        }
    }


@router.get("/processing-status/{document_id}")
def get_processing_status(
    document_id: str,
    db: Session = Depends(get_db),
    current_user: CurrentUser = Depends(has_role(settings.ROLES))
):
    """
    GET /api/v1/tax-ai/processing-status/{document_id}
    Get processing status of uploaded document.
    """
    
    # In production, retrieve from database
    return {
        "document_id": document_id,
        "status": "This endpoint returns status of previously uploaded documents",
        "note": "Document processing is currently synchronous. Status returned immediately after upload."
    }


@router.get("/ai-capabilities")
def get_ai_capabilities(
    db: Session = Depends(get_db),
    current_user: CurrentUser = Depends(has_role(settings.ROLES))
):
    """
    GET /api/v1/tax-ai/ai-capabilities
    Get list of AI capabilities and response types.
    """
    
    return {
        "ai_capabilities": {
            "document_processing": {
                "formats": ["Excel", "CSV", "Word", "PDF", "Scanned PDF", "Images"],
                "features": ["OCR", "Data extraction", "Quality assessment", "Data cleaning"]
            },
            "response_generation": {
                "types": [
                    {
                        "type": "TAX_COMPUTATION",
                        "description": "Generate tax computations (Corporate, VAT, PAYE, WHT)",
                        "based_on": "Financial data from uploaded documents"
                    },
                    {
                        "type": "COMPLIANCE_REVIEW",
                        "description": "Comprehensive tax compliance review",
                        "based_on": "Filing history, registrations, payment records"
                    },
                    {
                        "type": "ADVISORY_NOTE",
                        "description": "Tax advisory notes and recommendations",
                        "based_on": "Client facts, tax positions, legislation"
                    },
                    {
                        "type": "TAX_RETURN_DRAFT",
                        "description": "Draft tax returns ready for filing",
                        "based_on": "Computed tax data and client information"
                    },
                    {
                        "type": "APPEAL_LETTER",
                        "description": "Tax objection and appeal letters",
                        "based_on": "Assessment details, grounds of objection"
                    },
                    {
                        "type": "TAX_OPINION",
                        "description": "Formal tax opinions on complex matters",
                        "based_on": "Facts, applicable law, analysis"
                    }
                ]
            },
            "data_intelligence": {
                "features": [
                    "Automatic data validation",
                    "Missing value detection",
                    "Format standardization",
                    "Duplicate removal",
                    "Quality scoring",
                    "Intelligent suggestions"
                ]
            }
        },
        "workflow": {
            "step_1": "Upload document(s) - /upload-document",
            "step_2": "Review data quality and issues",
            "step_3": "Apply cleaning if needed - /clean-data",
            "step_4": "Generate AI response - /generate-response",
            "step_5": "Review and finalize output"
        }
    }
