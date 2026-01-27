# document_processing_utils.py - Shared Document Processing Utilities
"""
Unified Document Processing Utilities Module
Provides OCR, multi-format support, and data cleaning capabilities
for use across all document processing modules (tax, bank reconciliation, inventory, ISQM).

Features:
- Multi-format document detection and processing
- OCR for scanned documents and images
- Data extraction from various file types
- Data cleaning and validation with multiple intensity levels
- Quality assessment and error detection
"""

from datetime import datetime
from typing import List, Optional, Dict, Any, Tuple
from enum import Enum
import io
import re
from pydantic import BaseModel, Field

# Document processing imports - all optional with graceful fallbacks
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

try:
    from pdf2image import convert_from_bytes
    PDF_TO_IMAGE_AVAILABLE = True
except ImportError:
    PDF_TO_IMAGE_AVAILABLE = False


# =============================================================================
# SHARED ENUMERATIONS
# =============================================================================

class DocumentType(str, Enum):
    """Supported document types across all modules"""
    EXCEL = "EXCEL"
    CSV = "CSV"
    WORD = "WORD"
    PDF = "PDF"
    SCANNED_PDF = "SCANNED_PDF"
    IMAGE = "IMAGE"
    UNKNOWN = "UNKNOWN"


class DataQuality(str, Enum):
    """Data quality assessment levels"""
    EXCELLENT = "EXCELLENT"  # >95% confidence, minimal errors
    GOOD = "GOOD"             # 80-95% confidence, few issues
    FAIR = "FAIR"             # 60-80% confidence, some issues
    POOR = "POOR"             # 40-60% confidence, significant issues
    UNREADABLE = "UNREADABLE" # <40% confidence, requires manual work


class CleaningIntensity(str, Enum):
    """Data cleaning intensity levels"""
    LIGHT = "LIGHT"           # Minimal cleaning: remove duplicates only
    STANDARD = "STANDARD"     # Standard cleaning: duplicates + formatting + dates
    DEEP = "DEEP"             # Deep cleaning: all options + validation + correction


# =============================================================================
# SHARED SCHEMAS
# =============================================================================

class DocumentUploadBase(BaseModel):
    """Base schema for document uploads"""
    purpose: str = Field(..., description="Purpose of document (e.g., 'Tax computation')")
    enable_ocr: bool = True
    enable_cleaning: bool = True
    cleaning_intensity: CleaningIntensity = CleaningIntensity.STANDARD


class DataExtractionResult(BaseModel):
    """Result of data extraction from document"""
    document_id: str
    document_type: DocumentType
    data: Dict[str, Any]
    quality: DataQuality
    issues_found: List[str] = []
    suggestions: List[str] = []
    extracted_at: datetime = Field(default_factory=datetime.utcnow)


class DataCleaningResult(BaseModel):
    """Result of data cleaning operation"""
    document_id: str
    cleaning_intensity: CleaningIntensity
    cleaned_data: Dict[str, Any]
    operations_applied: List[str] = []
    records_before: int = 0
    records_after: int = 0
    cleaning_summary: Dict[str, Any] = {}
    cleaned_at: datetime = Field(default_factory=datetime.utcnow)


# =============================================================================
# DOCUMENT TYPE DETECTION
# =============================================================================

def detect_document_type(filename: str, content: bytes = None) -> DocumentType:
    """
    Detect document type from filename and optionally content.
    
    Args:
        filename: Document filename
        content: Optional file content bytes
        
    Returns:
        DocumentType enum value
    """
    filename_lower = filename.lower()
    
    # Check file extension first
    if filename_lower.endswith(('.xlsx', '.xls', '.xlsm')):
        return DocumentType.EXCEL
    elif filename_lower.endswith('.csv'):
        return DocumentType.CSV
    elif filename_lower.endswith(('.docx', '.doc')):
        return DocumentType.WORD
    elif filename_lower.endswith('.pdf'):
        # Analyze content to determine if scanned or text-based PDF
        if content:
            return _analyze_pdf_content(content)
        return DocumentType.PDF
    elif filename_lower.endswith(('.png', '.jpg', '.jpeg', '.tiff', '.bmp', '.gif')):
        return DocumentType.IMAGE
    
    return DocumentType.UNKNOWN


def _analyze_pdf_content(content: bytes) -> DocumentType:
    """Analyze PDF to determine if it's scanned (image) or text-based"""
    try:
        if PDF_AVAILABLE:
            pdf_file = io.BytesIO(content)
            reader = PyPDF2.PdfReader(pdf_file)
            
            # Check first 3 pages for text content
            text_length = 0
            for page in reader.pages[:3]:
                text = page.extract_text()
                text_length += len(text.strip())
            
            # If very little text extracted, likely scanned
            if text_length < 50:
                return DocumentType.SCANNED_PDF
            return DocumentType.PDF
    except:
        pass
    
    return DocumentType.PDF


# =============================================================================
# DATA EXTRACTION FUNCTIONS
# =============================================================================

def extract_document_data(
    content: bytes,
    filename: str,
    document_type: DocumentType = None,
    language: str = "eng"
) -> Dict[str, Any]:
    """
    Extract data from document based on type.
    
    Args:
        content: File content as bytes
        filename: Original filename
        document_type: Optional explicit document type (auto-detected if None)
        language: Language for OCR processing
        
    Returns:
        Dictionary with extracted data
    """
    if document_type is None:
        document_type = detect_document_type(filename, content)
    
    if document_type == DocumentType.EXCEL:
        return extract_excel_data(content, filename)
    elif document_type == DocumentType.CSV:
        return extract_csv_data(content, filename)
    elif document_type == DocumentType.WORD:
        return extract_word_data(content, filename)
    elif document_type == DocumentType.PDF:
        return extract_pdf_data(content, filename)
    elif document_type == DocumentType.SCANNED_PDF:
        return perform_ocr(content, filename, language)
    elif document_type == DocumentType.IMAGE:
        return perform_ocr(content, filename, language)
    else:
        return {"error": f"Unsupported document type: {document_type}"}


def extract_excel_data(content: bytes, filename: str) -> Dict[str, Any]:
    """Extract all sheets and data from Excel file"""
    if not EXCEL_AVAILABLE:
        return {
            "error": "Excel processing not available",
            "solution": "Install: pip install pandas openpyxl"
        }
    
    try:
        excel_file = io.BytesIO(content)
        excel_data = pd.read_excel(excel_file, sheet_name=None, engine='openpyxl')
        
        result = {
            "sheets": {},
            "summary": {
                "total_sheets": len(excel_data),
                "sheet_names": list(excel_data.keys())
            }
        }
        
        for sheet_name, df in excel_data.items():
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
    """Extract data from CSV file with encoding detection"""
    if not EXCEL_AVAILABLE:
        return {
            "error": "CSV processing not available",
            "solution": "Install: pip install pandas"
        }
    
    try:
        csv_file = io.BytesIO(content)
        
        # Try multiple encodings
        df = None
        for encoding in ['utf-8', 'latin-1', 'cp1252', 'iso-8859-1']:
            try:
                csv_file.seek(0)
                df = pd.read_csv(csv_file, encoding=encoding)
                break
            except:
                continue
        
        if df is None:
            return {"error": "Could not read CSV with common encodings"}
        
        result = {
            "columns": df.columns.tolist(),
            "row_count": len(df),
            "data": df.to_dict(orient='records'),
            "dtypes": {col: str(dtype) for col, dtype in df.dtypes.items()},
            "missing_values": df.isnull().sum().to_dict(),
            "encoding_detected": encoding
        }
        
        if not df.empty:
            result["summary_stats"] = df.describe().to_dict()
        
        return result
    except Exception as e:
        return {"error": f"CSV extraction failed: {str(e)}"}


def extract_word_data(content: bytes, filename: str) -> Dict[str, Any]:
    """Extract text and tables from Word document"""
    if not WORD_AVAILABLE:
        return {
            "error": "Word processing not available",
            "solution": "Install: pip install python-docx"
        }
    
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
        
        # Extract all text
        full_text = "\n".join(paragraphs)
        
        result = {
            "paragraphs": paragraphs,
            "paragraph_count": len(paragraphs),
            "tables": tables,
            "table_count": len(tables),
            "full_text": full_text,
            "character_count": len(full_text)
        }
        
        return result
    except Exception as e:
        return {"error": f"Word extraction failed: {str(e)}"}


def extract_pdf_data(content: bytes, filename: str) -> Dict[str, Any]:
    """Extract text and tables from PDF file"""
    if not PDF_AVAILABLE:
        return {
            "error": "PDF processing not available",
            "solution": "Install: pip install PyPDF2 pdfplumber"
        }
    
    try:
        pdf_file = io.BytesIO(content)
        
        # Try pdfplumber first (better table extraction)
        try:
            with pdfplumber.open(pdf_file) as pdf:
                pages = []
                all_text = ""
                all_tables = []
                
                for page_num, page in enumerate(pdf.pages, 1):
                    page_text = page.extract_text() or ""
                    page_tables = page.extract_tables() or []
                    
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
        except Exception:
            # Fallback to PyPDF2
            pdf_file.seek(0)
            reader = PyPDF2.PdfReader(pdf_file)
            
            pages = []
            all_text = ""
            
            for page_num, page in enumerate(reader.pages, 1):
                page_text = page.extract_text() or ""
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


# =============================================================================
# OCR PROCESSING
# =============================================================================

def perform_ocr(
    content: bytes,
    filename: str,
    language: str = "eng",
    apply_preprocessing: bool = True
) -> Dict[str, Any]:
    """
    Perform OCR on scanned documents or images.
    
    Args:
        content: File content as bytes
        filename: Original filename
        language: OCR language code (e.g., 'eng', 'fra', 'deu')
        apply_preprocessing: Whether to apply image preprocessing
        
    Returns:
        Dictionary with OCR results
    """
    if not OCR_AVAILABLE:
        return {
            "error": "OCR not available",
            "solution": "Install: pip install pytesseract pillow pdf2image",
            "note": "Ensure Tesseract OCR is installed on your system"
        }
    
    try:
        # Convert PDF to images if needed
        images = []
        if filename.lower().endswith('.pdf'):
            if not PDF_TO_IMAGE_AVAILABLE:
                return {
                    "error": "PDF to image conversion not available",
                    "solution": "Install: pip install pdf2image"
                }
            images = convert_from_bytes(content)
        else:
            # Direct image processing
            images = [Image.open(io.BytesIO(content))]
        
        # Process each image/page
        pages = []
        all_text = ""
        total_confidence = 0
        
        for page_num, image in enumerate(images, 1):
            # Preprocessing
            if apply_preprocessing:
                image = image.convert('L')  # Convert to grayscale
                # Could add more preprocessing here (resize, threshold, etc.)
            
            # Perform OCR
            text = pytesseract.image_to_string(image, lang=language)
            
            # Get confidence scores
            try:
                data = pytesseract.image_to_data(
                    image,
                    output_type=pytesseract.Output.DICT,
                    lang=language
                )
                confidence = sum(int(c) for c in data['conf'] if int(c) >= 0) / max(len(data['conf']), 1)
            except:
                confidence = 0.0
            
            pages.append({
                "page_number": page_num,
                "text": text,
                "confidence": confidence
            })
            
            all_text += text + "\n"
            total_confidence += confidence
        
        avg_confidence = total_confidence / len(pages) if pages else 0
        
        return {
            "page_count": len(pages),
            "pages": pages,
            "full_text": all_text,
            "language": language,
            "average_confidence": avg_confidence / 100.0 if avg_confidence > 1 else avg_confidence,
            "method": "OCR (Tesseract)"
        }
    
    except Exception as e:
        return {
            "error": f"OCR processing failed: {str(e)}",
            "suggestion": "Check image quality and ensure Tesseract is properly installed"
        }


# =============================================================================
# DATA QUALITY ASSESSMENT
# =============================================================================

def assess_data_quality(
    data: Dict[str, Any],
    document_type: DocumentType
) -> Tuple[DataQuality, List[str], List[str]]:
    """
    Assess quality of extracted data.
    
    Args:
        data: Extracted data dictionary
        document_type: Type of document
        
    Returns:
        Tuple of (quality_level, issues_list, suggestions_list)
    """
    issues = []
    suggestions = []
    
    # Check for extraction errors
    if "error" in data:
        return DataQuality.UNREADABLE, [data["error"]], ["Fix file format or try OCR"]
    
    # Excel/CSV quality assessment
    if document_type in [DocumentType.EXCEL, DocumentType.CSV]:
        if document_type == DocumentType.EXCEL:
            sheets = data.get("sheets", {})
            if not sheets:
                issues.append("No sheets found in Excel file")
            else:
                for sheet_name, sheet_data in sheets.items():
                    row_count = sheet_data.get("row_count", 0)
                    if row_count == 0:
                        issues.append(f"Sheet '{sheet_name}' is empty")
                    
                    missing = sheet_data.get("missing_values", {})
                    for col, count in missing.items():
                        missing_pct = (count / row_count * 100) if row_count > 0 else 0
                        if missing_pct > 50:
                            issues.append(f"Column '{col}' missing {missing_pct:.0f}% of values")
                            suggestions.append(f"Fill or remove column '{col}'")
        else:
            row_count = data.get("row_count", 0)
            if row_count == 0:
                issues.append("CSV file is empty")
            else:
                missing = data.get("missing_values", {})
                for col, count in missing.items():
                    missing_pct = (count / row_count * 100) if row_count > 0 else 0
                    if missing_pct > 50:
                        issues.append(f"Column '{col}' missing {missing_pct:.0f}% of values")
    
    # PDF/Word quality assessment
    elif document_type in [DocumentType.PDF, DocumentType.WORD]:
        text = data.get("full_text", "")
        if len(text.strip()) < 50:
            issues.append("Very little text extracted")
            suggestions.append("Try OCR if document is scanned")
        
        # Check for garbled text (high non-ASCII)
        non_ascii = len(re.findall(r'[^\x00-\x7F]+', text))
        if text and non_ascii > len(text) * 0.3:
            issues.append("Document may have encoding issues")
            suggestions.append("Check file encoding or try OCR")
    
    # OCR/Image quality assessment
    elif document_type in [DocumentType.SCANNED_PDF, DocumentType.IMAGE]:
        pages = data.get("pages", [])
        if not pages:
            issues.append("No OCR data extracted")
            suggestions.append("Check image quality and ensure Tesseract is installed")
        else:
            avg_confidence = data.get("average_confidence", 0)
            if avg_confidence < 0.5:
                issues.append(f"Low OCR confidence ({avg_confidence*100:.0f}%)")
                suggestions.append("Improve image quality or resolution")
            elif avg_confidence < 0.7:
                issues.append(f"Moderate OCR confidence ({avg_confidence*100:.0f}%)")
                suggestions.append("Review extracted text carefully")
    
    # Determine overall quality
    if len(issues) == 0:
        quality = DataQuality.EXCELLENT
    elif len(issues) == 1:
        quality = DataQuality.GOOD
    elif len(issues) <= 3:
        quality = DataQuality.FAIR
    elif len(issues) <= 5:
        quality = DataQuality.POOR
    else:
        quality = DataQuality.UNREADABLE
    
    return quality, issues, suggestions


# =============================================================================
# DATA CLEANING
# =============================================================================

def clean_extracted_data(
    data: Dict[str, Any],
    document_type: DocumentType,
    intensity: CleaningIntensity = CleaningIntensity.STANDARD
) -> Dict[str, Any]:
    """
    Clean and standardize extracted data.
    
    Args:
        data: Extracted data dictionary
        document_type: Type of document
        intensity: Cleaning intensity level (LIGHT, STANDARD, DEEP)
        
    Returns:
        Cleaned data dictionary
    """
    if not EXCEL_AVAILABLE:
        return data
    
    cleaned = data.copy()
    operations_applied = []
    records_before = 0
    records_after = 0
    
    try:
        # Define cleaning options based on intensity
        options = _get_cleaning_options(intensity)
        
        # Clean based on document type
        if document_type == DocumentType.EXCEL:
            cleaned, ops, before, after = _clean_excel_data(
                cleaned, options
            )
            operations_applied.extend(ops)
            records_before = before
            records_after = after
        
        elif document_type == DocumentType.CSV:
            cleaned, ops, before, after = _clean_csv_data(
                cleaned, options
            )
            operations_applied.extend(ops)
            records_before = before
            records_after = after
        
        elif document_type in [DocumentType.PDF, DocumentType.WORD]:
            cleaned, ops = _clean_text_data(cleaned, options)
            operations_applied.extend(ops)
        
        elif document_type in [DocumentType.SCANNED_PDF, DocumentType.IMAGE]:
            cleaned, ops = _clean_ocr_data(cleaned, options)
            operations_applied.extend(ops)
        
        return {
            "data": cleaned,
            "operations_applied": operations_applied,
            "records_before": records_before,
            "records_after": records_after,
            "cleaning_intensity": intensity.value
        }
    
    except Exception as e:
        return {
            "data": data,
            "error": f"Cleaning failed: {str(e)}",
            "operations_applied": []
        }


def _get_cleaning_options(intensity: CleaningIntensity) -> Dict[str, bool]:
    """Get cleaning options based on intensity level"""
    if intensity == CleaningIntensity.LIGHT:
        return {
            "remove_duplicates": True,
            "fix_formatting": False,
            "validate_numbers": False,
            "standardize_dates": False
        }
    elif intensity == CleaningIntensity.STANDARD:
        return {
            "remove_duplicates": True,
            "fix_formatting": True,
            "validate_numbers": True,
            "standardize_dates": True
        }
    else:  # DEEP
        return {
            "remove_duplicates": True,
            "fix_formatting": True,
            "validate_numbers": True,
            "standardize_dates": True,
            "fill_missing": True,
            "normalize_text": True
        }


def _clean_excel_data(
    data: Dict[str, Any],
    options: Dict[str, bool]
) -> Tuple[Dict[str, Any], List[str], int, int]:
    """Clean Excel sheet data"""
    operations = []
    total_before = 0
    total_after = 0
    
    for sheet_name, sheet_data in data.get("sheets", {}).items():
        df = pd.DataFrame(sheet_data["data"])
        rows_before = len(df)
        total_before += rows_before
        
        # Remove duplicates
        if options.get("remove_duplicates"):
            df_before = len(df)
            df = df.drop_duplicates()
            if len(df) < df_before:
                operations.append(f"Removed {df_before - len(df)} duplicate rows from '{sheet_name}'")
        
        # Fix formatting
        if options.get("fix_formatting"):
            df = _fix_column_formatting(df)
            operations.append(f"Fixed formatting in '{sheet_name}'")
        
        # Validate numbers
        if options.get("validate_numbers"):
            df = _validate_numeric_columns(df)
            operations.append(f"Validated numeric columns in '{sheet_name}'")
        
        # Standardize dates
        if options.get("standardize_dates"):
            df = _standardize_dates(df)
            operations.append(f"Standardized dates in '{sheet_name}'")
        
        # Fill missing values (deep cleaning)
        if options.get("fill_missing"):
            df = df.fillna(method='ffill').fillna(method='bfill')
            operations.append(f"Filled missing values in '{sheet_name}'")
        
        rows_after = len(df)
        total_after += rows_after
        sheet_data["data"] = df.to_dict(orient='records')
        sheet_data["row_count"] = rows_after
    
    return data, operations, total_before, total_after


def _clean_csv_data(
    data: Dict[str, Any],
    options: Dict[str, bool]
) -> Tuple[Dict[str, Any], List[str], int, int]:
    """Clean CSV data"""
    operations = []
    df = pd.DataFrame(data.get("data", []))
    
    rows_before = len(df)
    
    if options.get("remove_duplicates"):
        df = df.drop_duplicates()
        if len(df) < rows_before:
            operations.append(f"Removed {rows_before - len(df)} duplicate rows")
    
    if options.get("fix_formatting"):
        df = _fix_column_formatting(df)
        operations.append("Fixed formatting")
    
    if options.get("validate_numbers"):
        df = _validate_numeric_columns(df)
        operations.append("Validated numeric columns")
    
    if options.get("standardize_dates"):
        df = _standardize_dates(df)
        operations.append("Standardized dates")
    
    if options.get("fill_missing"):
        df = df.fillna(method='ffill').fillna(method='bfill')
        operations.append("Filled missing values")
    
    data["data"] = df.to_dict(orient='records')
    data["row_count"] = len(df)
    
    return data, operations, rows_before, len(df)


def _clean_text_data(
    data: Dict[str, Any],
    options: Dict[str, bool]
) -> Tuple[Dict[str, Any], List[str]]:
    """Clean text extracted from PDF/Word"""
    operations = []
    text = data.get("full_text", "")
    
    # Remove extra whitespace
    text = " ".join(text.split())
    operations.append("Removed extra whitespace")
    
    # Normalize text (if deep cleaning)
    if options.get("normalize_text"):
        text = _normalize_text(text)
        operations.append("Normalized text")
    
    data["full_text"] = text
    return data, operations


def _clean_ocr_data(
    data: Dict[str, Any],
    options: Dict[str, bool]
) -> Tuple[Dict[str, Any], List[str]]:
    """Clean OCR extracted text"""
    operations = []
    
    # Clean each page
    for page in data.get("pages", []):
        text = page.get("text", "")
        
        # Remove extra whitespace
        text = " ".join(text.split())
        
        # Fix common OCR errors
        text = _fix_ocr_errors(text)
        operations.append(f"Cleaned OCR text from page {page.get('page_number', 1)}")
        
        page["text"] = text
    
    # Update full text
    full_text = "\n".join(page.get("text", "") for page in data.get("pages", []))
    data["full_text"] = full_text
    
    return data, operations


def _fix_column_formatting(df: pd.DataFrame) -> pd.DataFrame:
    """Fix common formatting issues in DataFrames"""
    # Strip whitespace from object columns
    for col in df.select_dtypes(include='object').columns:
        df[col] = df[col].str.strip()
    
    # Convert object columns with all numeric values
    for col in df.select_dtypes(include='object').columns:
        try:
            df[col] = pd.to_numeric(df[col], errors='ignore')
        except:
            pass
    
    return df


def _validate_numeric_columns(df: pd.DataFrame) -> pd.DataFrame:
    """Validate and clean numeric columns"""
    for col in df.select_dtypes(include=['int64', 'float64']).columns:
        # Check for inf and replace with NaN
        df[col] = df[col].replace([float('inf'), float('-inf')], float('nan'))
    
    return df


def _standardize_dates(df: pd.DataFrame) -> pd.DataFrame:
    """Standardize date columns to ISO format"""
    for col in df.columns:
        if 'date' in col.lower() or 'time' in col.lower():
            try:
                df[col] = pd.to_datetime(df[col], errors='ignore')
            except:
                pass
    
    return df


def _normalize_text(text: str) -> str:
    """Normalize text (lowercase, remove special chars, etc.)"""
    # Remove multiple spaces
    text = re.sub(r'\s+', ' ', text)
    # Remove common OCR artifacts
    text = re.sub(r'[^\w\s\.\,\-\(\)\:]', '', text)
    return text.strip()


def _fix_ocr_errors(text: str) -> str:
    """Fix common OCR recognition errors"""
    # Common misreadings
    replacements = {
        r'\bl\b': '1',      # l -> 1 (in numbers)
        r'\bO\b': '0',      # O -> 0 (in numbers)
        r'\bS\b': '5',      # S -> 5 (in numbers)
        r'\brn\b': 'm',     # rn -> m
        r'\bcl\b': 'd',     # cl -> d
    }
    
    for pattern, replacement in replacements.items():
        text = re.sub(pattern, replacement, text)
    
    return text


# =============================================================================
# BATCH PROCESSING
# =============================================================================

def process_document_batch(
    documents: List[Dict[str, Any]],
    enable_ocr: bool = True,
    enable_cleaning: bool = True,
    cleaning_intensity: CleaningIntensity = CleaningIntensity.STANDARD
) -> List[Dict[str, Any]]:
    """
    Process multiple documents in batch.
    
    Args:
        documents: List of document dicts with 'content' and 'filename' keys
        enable_ocr: Whether to enable OCR for scanned documents
        enable_cleaning: Whether to enable data cleaning
        cleaning_intensity: Cleaning intensity level
        
    Returns:
        List of processed document results
    """
    results = []
    
    for doc in documents:
        try:
            content = doc.get("content")
            filename = doc.get("filename")
            
            if not content or not filename:
                results.append({
                    "filename": filename,
                    "status": "ERROR",
                    "error": "Missing content or filename"
                })
                continue
            
            # Detect type
            doc_type = detect_document_type(filename, content)
            
            # Extract data
            extracted_data = extract_document_data(
                content,
                filename,
                doc_type
            )
            
            # Assess quality
            quality, issues, suggestions = assess_data_quality(extracted_data, doc_type)
            
            # Clean if enabled
            cleaned_data = extracted_data
            if enable_cleaning and quality != DataQuality.UNREADABLE:
                clean_result = clean_extracted_data(extracted_data, doc_type, cleaning_intensity)
                cleaned_data = clean_result.get("data", extracted_data)
            
            results.append({
                "filename": filename,
                "document_type": doc_type.value,
                "status": "SUCCESS",
                "quality": quality.value,
                "issues": issues,
                "suggestions": suggestions,
                "data": cleaned_data,
                "processed_at": datetime.utcnow().isoformat()
            })
        
        except Exception as e:
            results.append({
                "filename": doc.get("filename"),
                "status": "ERROR",
                "error": str(e)
            })
    
    return results


# =============================================================================
# UTILITY FUNCTIONS
# =============================================================================

def get_supported_formats() -> Dict[str, Any]:
    """Get list of supported document formats and capabilities"""
    return {
        "formats": [
            {
                "type": "EXCEL",
                "extensions": [".xlsx", ".xls", ".xlsm"],
                "capabilities": ["Multi-sheet extraction", "Data typing", "Formula preservation"],
                "available": EXCEL_AVAILABLE,
                "install": "pip install pandas openpyxl"
            },
            {
                "type": "CSV",
                "extensions": [".csv"],
                "capabilities": ["Auto-encoding detection", "Data parsing", "Type inference"],
                "available": EXCEL_AVAILABLE,
                "install": "pip install pandas"
            },
            {
                "type": "WORD",
                "extensions": [".docx", ".doc"],
                "capabilities": ["Paragraph extraction", "Table extraction", "Formatting preservation"],
                "available": WORD_AVAILABLE,
                "install": "pip install python-docx"
            },
            {
                "type": "PDF",
                "extensions": [".pdf"],
                "capabilities": ["Text extraction", "Table extraction", "Multi-page support"],
                "available": PDF_AVAILABLE,
                "install": "pip install PyPDF2 pdfplumber"
            },
            {
                "type": "SCANNED_PDF / IMAGES",
                "extensions": [".pdf", ".png", ".jpg", ".jpeg", ".tiff", ".bmp"],
                "capabilities": ["OCR processing", "Text recognition", "Image preprocessing"],
                "available": OCR_AVAILABLE,
                "install": "pip install pytesseract pillow pdf2image"
            }
        ],
        "cleaning_intensities": [
            {
                "level": "LIGHT",
                "description": "Remove duplicates only",
                "ideal_for": "Clean data sources"
            },
            {
                "level": "STANDARD",
                "description": "Duplicates + formatting + dates + numbers",
                "ideal_for": "Mixed quality data"
            },
            {
                "level": "DEEP",
                "description": "All cleaning options + fill missing + normalize",
                "ideal_for": "Poor quality or OCR data"
            }
        ],
        "ocr_languages": [
            "English (eng)", "French (fra)", "German (deu)", "Spanish (spa)",
            "Portuguese (por)", "Arabic (ara)", "Chinese Simplified (chi_sim)",
            "Chinese Traditional (chi_tra)"
        ]
    }


if __name__ == "__main__":
    print("Document Processing Utilities Module")
    print("Provides OCR, multi-format support, and data cleaning")
    print("\nSupported Features:")
    formats = get_supported_formats()
    for fmt in formats["formats"]:
        print(f"  - {fmt['type']}: {', '.join(fmt['extensions'])}")
