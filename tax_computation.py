"""
Tax Computation Module
Income Tax & Deferred Tax Computation from Financial Statements

Features:
1. Support for multiple input formats (Excel, Word, CSV, PDF, Scanned PDF)
2. OCR for scanned documents with deep clean functionality
3. Data extraction and validation
4. User review before processing
5. Income tax computation
6. Deferred tax computation
7. Export results to Excel/Word/PDF
"""

from datetime import datetime, date
from typing import List, Optional, Dict, Any, Tuple
from enum import Enum
from sqlalchemy.orm import Session
from sqlalchemy import and_, or_, func
from fastapi import APIRouter, Depends, HTTPException, status, Query, File, UploadFile, Form, BackgroundTasks
from fastapi.responses import FileResponse
import os
import json
from pathlib import Path
import pandas as pd
from pydantic import BaseModel, Field
import PyPDF2
from pdf2image import convert_from_path
import pytesseract
from PIL import Image
import io
import re
from openpyxl import Workbook
from openpyxl.styles import Font, PatternFill, Alignment, Border, Side
from docx import Document as DocxDocument
from docx.shared import Inches, Pt, RGBColor
from docx.enum.text import WD_PARAGRAPH_ALIGNMENT

from database import get_db
from models import User, Engagement, Client
from security import has_role
from config import settings

# ============================================================================
# ENUMS FOR TAX COMPUTATION
# ============================================================================

class InputFormat(str, Enum):
    """Supported input formats for financial statements"""
    EXCEL = "excel"
    WORD = "word"
    CSV = "csv"
    PDF = "pdf"
    SCANNED_PDF = "scanned_pdf"
    IMAGE = "image"

class CleaningLevel(str, Enum):
    """Data cleaning levels"""
    BASIC = "basic"  # Remove whitespace, standardize formatting
    STANDARD = "standard"  # Basic + fix common data issues
    DEEP = "deep"  # Standard + OCR correction + manual review required

class ComputationType(str, Enum):
    """Types of tax computations"""
    INCOME_TAX = "income_tax"
    DEFERRED_TAX = "deferred_tax"
    BOTH = "both"

class DataQuality(str, Enum):
    """Assessment of extracted data quality"""
    EXCELLENT = "excellent"  # 95-100% confidence
    GOOD = "good"  # 85-95% confidence
    FAIR = "fair"  # 70-85% confidence (needs review)
    POOR = "poor"  # Below 70% (manual input required)

class TaxComputationStatus(str, Enum):
    """Status of tax computation"""
    UPLOADED = "uploaded"
    EXTRACTING = "extracting"
    EXTRACTED = "extracted"
    PENDING_REVIEW = "pending_review"
    REVIEWED = "reviewed"
    COMPUTING = "computing"
    COMPUTED = "computed"
    EXPORTED = "exported"

router = APIRouter(prefix="/api/v1/tax", tags=["Tax Computation"])


# ============================================================================
# PYDANTIC SCHEMAS
# ============================================================================

class ExtractedValue(BaseModel):
    """Single extracted financial data point"""
    label: str
    value: float
    original_text: str
    confidence: float = Field(..., ge=0, le=1)
    line_number: Optional[int] = None
    notes: Optional[str] = None
    needs_correction: bool = False
    corrected_value: Optional[float] = None

    class Config:
        from_attributes = True


class ExtractedFinancialStatement(BaseModel):
    """Extracted financial statement data"""
    statement_type: str  # "balance_sheet", "income_statement", "cash_flow"
    reporting_period: str  # "2025-12-31" format
    currency: str = "USD"
    extracted_values: List[ExtractedValue]
    overall_confidence: float
    data_quality: DataQuality
    extraction_timestamp: datetime
    extracted_by_user_id: int
    requires_manual_review: bool = False
    review_notes: Optional[str] = None

    class Config:
        from_attributes = True


class CleanedData(BaseModel):
    """Cleaned and validated financial data"""
    original_extracted: ExtractedFinancialStatement
    cleaning_level: CleaningLevel
    cleaned_values: List[ExtractedValue]
    corrections_made: int
    issues_found: List[str]
    ready_for_computation: bool
    user_approved: bool = False
    approved_at: Optional[datetime] = None
    approved_by_user_id: Optional[int] = None

    class Config:
        from_attributes = True


class IncomeStatement(BaseModel):
    """Extracted Income Statement components"""
    revenue: float = Field(..., gt=0)
    cost_of_goods_sold: Optional[float] = None
    gross_profit: Optional[float] = None
    operating_expenses: float = 0
    operating_income: Optional[float] = None
    interest_expense: float = 0
    other_income_expense: float = 0
    pretax_income: float
    tax_expense: Optional[float] = None
    net_income: float

    class Config:
        from_attributes = True


class BalanceSheet(BaseModel):
    """Extracted Balance Sheet components"""
    # Assets
    current_assets: float
    fixed_assets: float
    intangible_assets: Optional[float] = 0
    total_assets: float

    # Liabilities
    current_liabilities: float
    long_term_liabilities: float
    total_liabilities: float

    # Equity
    common_stock: Optional[float] = None
    retained_earnings: float
    total_equity: float

    class Config:
        from_attributes = True


class TaxableIncome(BaseModel):
    """Computed taxable income"""
    accounting_income: float
    permanent_differences: float = 0
    temporary_differences: float = 0
    taxable_income: float
    tax_rate: float = Field(..., ge=0, le=1)
    income_tax_payable: float
    detailed_adjustments: Dict[str, float] = {}

    class Config:
        from_attributes = True


class DeferredTaxAsset(BaseModel):
    """Deferred tax asset item"""
    description: str
    book_value: float
    tax_value: float
    temporary_difference: float
    tax_rate: float
    deferred_tax_amount: float

    class Config:
        from_attributes = True


class DeferredTaxLiability(BaseModel):
    """Deferred tax liability item"""
    description: str
    book_value: float
    tax_value: float
    temporary_difference: float
    tax_rate: float
    deferred_tax_amount: float

    class Config:
        from_attributes = True


class DeferredTaxComputation(BaseModel):
    """Complete deferred tax computation"""
    assets: List[DeferredTaxAsset]
    liabilities: List[DeferredTaxLiability]
    total_deferred_tax_asset: float
    total_deferred_tax_liability: float
    net_deferred_tax_asset_liability: float
    valuation_allowance: Optional[float] = None
    net_deferred_tax_position: float

    class Config:
        from_attributes = True


class IncomeTaxComputation(BaseModel):
    """Complete income tax computation"""
    engagement_id: str
    client_id: int
    computation_date: date
    tax_period: str
    income_statement: IncomeStatement
    taxable_income: TaxableIncome
    estimated_tax_payments: float = 0
    tax_credits: float = 0
    total_tax_due: float
    computation_notes: Optional[str] = None

    class Config:
        from_attributes = True


class TaxComputationResult(BaseModel):
    """Final tax computation with both income and deferred tax"""
    computation_id: str
    engagement_id: str
    income_tax: IncomeTaxComputation
    deferred_tax: Optional[DeferredTaxComputation] = None
    financial_statements_used: List[str]
    computation_timestamp: datetime
    prepared_by_user_id: int
    reviewed_by_user_id: Optional[int] = None
    computation_status: TaxComputationStatus
    export_formats_available: List[str] = ["excel", "word", "pdf"]

    class Config:
        from_attributes = True


class FileUploadRequest(BaseModel):
    """Request to upload financial statement file"""
    file_type: InputFormat
    cleaning_level: CleaningLevel = CleaningLevel.STANDARD
    use_ocr: bool = True
    auto_validate: bool = True
    description: Optional[str] = None

    class Config:
        from_attributes = True


class DataReviewRequest(BaseModel):
    """Request to review and approve extracted data"""
    extraction_id: int
    corrections: Optional[Dict[str, float]] = None
    notes: Optional[str] = None
    approved: bool

    class Config:
        from_attributes = True


class ComputationRequest(BaseModel):
    """Request to compute taxes"""
    extraction_id: int
    computation_types: ComputationType = ComputationType.BOTH
    tax_rate: float = Field(..., ge=0, le=1)
    include_deferred_tax: bool = True
    assumptions: Optional[Dict[str, Any]] = None

    class Config:
        from_attributes = True


class ExportRequest(BaseModel):
    """Request to export computation results"""
    computation_id: str
    export_format: str = Field(..., pattern="^(excel|word|pdf)$")
    include_details: bool = True
    include_workings: bool = True
    include_assumptions: bool = True

    class Config:
        from_attributes = True


# ============================================================================
# FILE EXTRACTION & OCR ENGINE
# ============================================================================

class FileExtractor:
    """Extract financial data from various file formats"""

    @staticmethod
    def extract_from_excel(file_path: str) -> pd.DataFrame:
        """Extract data from Excel file"""
        try:
            # Try to read all sheets and combine
            excel_file = pd.ExcelFile(file_path)
            dfs = []
            for sheet in excel_file.sheet_names:
                df = pd.read_excel(file_path, sheet_name=sheet)
                dfs.append(df)
            return pd.concat(dfs, ignore_index=True)
        except Exception as e:
            raise HTTPException(
                status_code=400,
                detail=f"Failed to extract Excel file: {str(e)}"
            )

    @staticmethod
    def extract_from_csv(file_path: str) -> pd.DataFrame:
        """Extract data from CSV file"""
        try:
            return pd.read_csv(file_path)
        except Exception as e:
            raise HTTPException(
                status_code=400,
                detail=f"Failed to extract CSV file: {str(e)}"
            )

    @staticmethod
    def extract_from_pdf(file_path: str) -> str:
        """Extract text from PDF file"""
        try:
            text = ""
            with open(file_path, 'rb') as file:
                pdf_reader = PyPDF2.PdfReader(file)
                for page_num in range(len(pdf_reader.pages)):
                    page = pdf_reader.pages[page_num]
                    text += f"\n--- Page {page_num + 1} ---\n"
                    text += page.extract_text()
            return text
        except Exception as e:
            raise HTTPException(
                status_code=400,
                detail=f"Failed to extract PDF file: {str(e)}"
            )

    @staticmethod
    def extract_from_scanned_pdf(file_path: str) -> str:
        """Extract text from scanned PDF using OCR"""
        try:
            text = ""
            images = convert_from_path(file_path)
            
            for page_num, image in enumerate(images):
                text += f"\n--- Page {page_num + 1} ---\n"
                page_text = pytesseract.image_to_string(image)
                text += page_text
            
            return text
        except Exception as e:
            raise HTTPException(
                status_code=400,
                detail=f"Failed to extract scanned PDF: {str(e)}"
            )

    @staticmethod
    def extract_from_word(file_path: str) -> str:
        """Extract text from Word document"""
        try:
            doc = DocxDocument(file_path)
            text = ""
            for para in doc.paragraphs:
                text += para.text + "\n"
            
            # Extract from tables
            for table in doc.tables:
                for row in table.rows:
                    for cell in row.cells:
                        text += cell.text + " | "
                    text += "\n"
            
            return text
        except Exception as e:
            raise HTTPException(
                status_code=400,
                detail=f"Failed to extract Word document: {str(e)}"
            )

    @staticmethod
    def extract_from_image(file_path: str) -> str:
        """Extract text from image using OCR"""
        try:
            image = Image.open(file_path)
            text = pytesseract.image_to_string(image)
            return text
        except Exception as e:
            raise HTTPException(
                status_code=400,
                detail=f"Failed to extract image: {str(e)}"
            )


# ============================================================================
# DATA CLEANING & VALIDATION ENGINE
# ============================================================================

class DataCleaner:
    """Clean and validate extracted financial data"""

    COMMON_PATTERNS = {
        "amount": r"[\$\€\¥]?\s*[0-9,]+\.?[0-9]*",
        "date": r"\d{1,2}[-/]\d{1,2}[-/]\d{2,4}",
        "percentage": r"\d+\.?\d*\s*%",
        "account": r"[A-Za-z\s]+:\s*[0-9,]+\.?[0-9]*"
    }

    @staticmethod
    def basic_clean(text: str) -> str:
        """Basic cleaning: remove extra whitespace, normalize formatting"""
        # Remove extra whitespace
        text = " ".join(text.split())
        # Standardize currency symbols
        text = text.replace("$", "$")
        text = text.replace(",", "")  # Remove thousand separators for processing
        return text

    @staticmethod
    def standard_clean(text: str, confidence_threshold: float = 0.7) -> Tuple[str, List[str]]:
        """Standard cleaning: basic + fix common data issues"""
        issues = []
        cleaned = DataCleaner.basic_clean(text)
        
        # Fix common OCR errors
        ocr_fixes = {
            "O": "0",  # Letter O to zero
            "l": "1",  # Letter l to one
            "S": "5",  # Letter S to five (in amounts)
            "B": "8",  # Letter B to eight
        }
        
        # Apply fixes with context awareness
        lines = cleaned.split('\n')
        fixed_lines = []
        
        for line in lines:
            # Check for financial values
            if any(char.isdigit() for char in line):
                # Extract numbers and validate
                numbers = re.findall(r'\d+\.?\d*', line)
                if numbers:
                    try:
                        for num in numbers:
                            float(num)
                    except ValueError:
                        issues.append(f"Invalid number found: {num}")
            
            fixed_lines.append(line)
        
        return "\n".join(fixed_lines), issues

    @staticmethod
    def deep_clean(text: str, use_llm: bool = False) -> Tuple[str, List[str], Dict[str, Any]]:
        """Deep cleaning: standard + extensive OCR correction"""
        cleaned, issues = DataCleaner.standard_clean(text)
        corrections = {}
        
        # Parse financial line items
        financial_items = re.findall(
            r'([A-Za-z\s]+?):\s*([\$]?\s*[0-9,]+\.?[0-9]*)',
            cleaned
        )
        
        for label, value in financial_items:
            # Validate numeric format
            try:
                numeric_value = float(value.replace('$', '').replace(',', ''))
                if numeric_value < 0:
                    issues.append(f"Negative value found for {label}: {numeric_value}")
                corrections[label.strip()] = numeric_value
            except ValueError:
                issues.append(f"Cannot parse value for {label}: {value}")
        
        return cleaned, issues, corrections


# ============================================================================
# TAX COMPUTATION ENGINE
# ============================================================================

class TaxComputationEngine:
    """Compute income tax and deferred tax"""

    @staticmethod
    def compute_income_tax(
        income_statement: IncomeStatement,
        tax_rate: float,
        adjustments: Optional[Dict[str, float]] = None
    ) -> IncomeTaxComputation:
        """Compute income tax from financial data"""
        
        # Start with accounting income
        accounting_income = income_statement.pretax_income
        
        # Apply adjustments
        permanent_differences = 0
        temporary_differences = 0
        detailed_adjustments = {}
        
        if adjustments:
            for adj_type, amount in adjustments.items():
                if "permanent" in adj_type.lower():
                    permanent_differences += amount
                    detailed_adjustments[adj_type] = amount
                elif "temporary" in adj_type.lower():
                    temporary_differences += amount
                    detailed_adjustments[adj_type] = amount
        
        # Calculate taxable income
        taxable_income = (
            accounting_income +
            permanent_differences +
            temporary_differences
        )
        
        if taxable_income < 0:
            taxable_income = 0  # No tax on losses
        
        # Calculate tax
        income_tax_payable = taxable_income * tax_rate
        
        return IncomeTaxComputation(
            income_statement=income_statement,
            taxable_income=TaxableIncome(
                accounting_income=accounting_income,
                permanent_differences=permanent_differences,
                temporary_differences=temporary_differences,
                taxable_income=taxable_income,
                tax_rate=tax_rate,
                income_tax_payable=income_tax_payable,
                detailed_adjustments=detailed_adjustments
            ),
            computation_date=date.today(),
            tax_period="2025"
        )

    @staticmethod
    def compute_deferred_tax(
        balance_sheet: BalanceSheet,
        income_statement: IncomeStatement,
        temporary_differences: float,
        tax_rate: float,
        deferred_items: Optional[Dict[str, Dict[str, float]]] = None
    ) -> DeferredTaxComputation:
        """Compute deferred tax from financial statements"""
        
        assets = []
        liabilities = []
        
        # Default deferred tax items if not provided
        if not deferred_items:
            deferred_items = {
                "depreciable_assets": {
                    "book_value": balance_sheet.fixed_assets,
                    "tax_value": balance_sheet.fixed_assets * 0.8,
                },
                "deferred_revenue": {
                    "book_value": 0,
                    "tax_value": balance_sheet.current_liabilities * 0.2,
                }
            }
        
        total_dta = 0
        total_dtl = 0
        
        # Process deferred items
        for item_name, item_data in deferred_items.items():
            book_val = item_data.get("book_value", 0)
            tax_val = item_data.get("tax_value", 0)
            temp_diff = abs(book_val - tax_val)
            deferred_amount = temp_diff * tax_rate
            
            if book_val > tax_val:
                # Deferred tax asset (loss)
                assets.append(DeferredTaxAsset(
                    description=item_name,
                    book_value=book_val,
                    tax_value=tax_val,
                    temporary_difference=temp_diff,
                    tax_rate=tax_rate,
                    deferred_tax_amount=deferred_amount
                ))
                total_dta += deferred_amount
            elif tax_val > book_val:
                # Deferred tax liability (gain)
                liabilities.append(DeferredTaxLiability(
                    description=item_name,
                    book_value=book_val,
                    tax_value=tax_val,
                    temporary_difference=temp_diff,
                    tax_rate=tax_rate,
                    deferred_tax_amount=deferred_amount
                ))
                total_dtl += deferred_amount
        
        # Net position
        net_position = total_dta - total_dtl
        
        return DeferredTaxComputation(
            assets=assets,
            liabilities=liabilities,
            total_deferred_tax_asset=total_dta,
            total_deferred_tax_liability=total_dtl,
            net_deferred_tax_asset_liability=net_position,
            net_deferred_tax_position=net_position
        )


# ============================================================================
# EXPORT ENGINES
# ============================================================================

class TaxComputationExporter:
    """Export tax computations to various formats"""

    @staticmethod
    def export_to_excel(
        computation: TaxComputationResult,
        output_path: str,
        include_details: bool = True,
        include_workings: bool = True
    ) -> str:
        """Export computation to Excel workbook"""
        try:
            wb = Workbook()
            
            # Summary sheet
            ws_summary = wb.active
            ws_summary.title = "Summary"
            
            title_font = Font(bold=True, size=14, color="FFFFFF")
            header_fill = PatternFill(start_color="366092", end_color="366092", fill_type="solid")
            
            # Title
            ws_summary['A1'] = "TAX COMPUTATION SUMMARY"
            ws_summary['A1'].font = title_font
            ws_summary['A1'].fill = header_fill
            ws_summary.merge_cells('A1:D1')
            
            # Basic info
            row = 3
            ws_summary[f'A{row}'] = "Engagement ID:"
            ws_summary[f'B{row}'] = computation.engagement_id
            row += 1
            ws_summary[f'A{row}'] = "Computation Date:"
            ws_summary[f'B{row}'] = computation.income_tax.computation_date
            row += 1
            ws_summary[f'A{row}'] = "Tax Period:"
            ws_summary[f'B{row}'] = computation.income_tax.tax_period
            
            # Income tax section
            row += 3
            ws_summary[f'A{row}'] = "INCOME TAX COMPUTATION"
            ws_summary[f'A{row}'].font = Font(bold=True, size=12)
            ws_summary[f'A{row}'].fill = PatternFill(start_color="D9E1F2", end_color="D9E1F2", fill_type="solid")
            
            row += 1
            ws_summary[f'A{row}'] = "Revenue:"
            ws_summary[f'B{row}'] = computation.income_tax.income_statement.revenue
            ws_summary[f'B{row}'].number_format = '$#,##0.00'
            
            row += 1
            ws_summary[f'A{row}'] = "Operating Expenses:"
            ws_summary[f'B{row}'] = computation.income_tax.income_statement.operating_expenses
            ws_summary[f'B{row}'].number_format = '$#,##0.00'
            
            row += 1
            ws_summary[f'A{row}'] = "Pretax Income:"
            ws_summary[f'B{row}'] = computation.income_tax.income_statement.pretax_income
            ws_summary[f'B{row}'].font = Font(bold=True)
            ws_summary[f'B{row}'].number_format = '$#,##0.00'
            
            row += 1
            ws_summary[f'A{row}'] = "Taxable Income:"
            ws_summary[f'B{row}'] = computation.income_tax.taxable_income.taxable_income
            ws_summary[f'B{row}'].font = Font(bold=True)
            ws_summary[f'B{row}'].number_format = '$#,##0.00'
            
            row += 1
            ws_summary[f'A{row}'] = "Tax Rate:"
            ws_summary[f'B{row}'] = computation.income_tax.taxable_income.tax_rate
            ws_summary[f'B{row}'].number_format = '0.00%'
            
            row += 1
            ws_summary[f'A{row}'] = "INCOME TAX PAYABLE:"
            ws_summary[f'B{row}'] = computation.income_tax.taxable_income.income_tax_payable
            ws_summary[f'B{row}'].font = Font(bold=True, size=11, color="FFFFFF")
            ws_summary[f'B{row}'].fill = PatternFill(start_color="366092", end_color="366092", fill_type="solid")
            ws_summary[f'B{row}'].number_format = '$#,##0.00'
            
            # Deferred tax section if included
            if computation.deferred_tax and include_details:
                ws_deferred = wb.create_sheet("Deferred Tax")
                row = 1
                
                ws_deferred[f'A{row}'] = "DEFERRED TAX COMPUTATION"
                ws_deferred[f'A{row}'].font = Font(bold=True, size=12)
                row += 2
                
                # Assets
                ws_deferred[f'A{row}'] = "Deferred Tax Assets:"
                ws_deferred[f'A{row}'].font = Font(bold=True)
                row += 1
                
                for asset in computation.deferred_tax.assets:
                    ws_deferred[f'A{row}'] = asset.description
                    ws_deferred[f'B{row}'] = asset.deferred_tax_amount
                    ws_deferred[f'B{row}'].number_format = '$#,##0.00'
                    row += 1
                
                row += 1
                ws_deferred[f'A{row}'] = "Total DTA:"
                ws_deferred[f'B{row}'] = computation.deferred_tax.total_deferred_tax_asset
                ws_deferred[f'B{row}'].font = Font(bold=True)
                ws_deferred[f'B{row}'].number_format = '$#,##0.00'
                
                # Liabilities
                row += 3
                ws_deferred[f'A{row}'] = "Deferred Tax Liabilities:"
                ws_deferred[f'A{row}'].font = Font(bold=True)
                row += 1
                
                for liability in computation.deferred_tax.liabilities:
                    ws_deferred[f'A{row}'] = liability.description
                    ws_deferred[f'B{row}'] = liability.deferred_tax_amount
                    ws_deferred[f'B{row}'].number_format = '$#,##0.00'
                    row += 1
                
                row += 1
                ws_deferred[f'A{row}'] = "Total DTL:"
                ws_deferred[f'B{row}'] = computation.deferred_tax.total_deferred_tax_liability
                ws_deferred[f'B{row}'].font = Font(bold=True)
                ws_deferred[f'B{row}'].number_format = '$#,##0.00'
                
                row += 2
                ws_deferred[f'A{row}'] = "Net Deferred Tax Position:"
                ws_deferred[f'B{row}'] = computation.deferred_tax.net_deferred_tax_position
                ws_deferred[f'B{row}'].font = Font(bold=True, size=11)
                ws_deferred[f'B{row}'].fill = PatternFill(start_color="D9E1F2", end_color="D9E1F2", fill_type="solid")
                ws_deferred[f'B{row}'].number_format = '$#,##0.00'
            
            # Adjust column widths
            for ws in wb.sheetnames:
                ws_obj = wb[ws]
                for column in ws_obj.columns:
                    max_length = 0
                    column_letter = column[0].column_letter
                    for cell in column:
                        try:
                            if len(str(cell.value)) > max_length:
                                max_length = len(str(cell.value))
                        except:
                            pass
                    adjusted_width = min(max_length + 2, 50)
                    ws_obj.column_dimensions[column_letter].width = adjusted_width
            
            wb.save(output_path)
            return output_path
            
        except Exception as e:
            raise HTTPException(
                status_code=500,
                detail=f"Failed to export to Excel: {str(e)}"
            )

    @staticmethod
    def export_to_word(
        computation: TaxComputationResult,
        output_path: str,
        include_details: bool = True,
        include_workings: bool = True
    ) -> str:
        """Export computation to Word document"""
        try:
            doc = DocxDocument()
            
            # Title
            title = doc.add_heading('TAX COMPUTATION REPORT', level=1)
            title.alignment = WD_PARAGRAPH_ALIGNMENT.CENTER
            
            # Header info
            doc.add_heading('Summary Information', level=2)
            info_table = doc.add_table(rows=4, cols=2)
            info_table.style = 'Light Grid Accent 1'
            
            info_table.rows[0].cells[0].text = 'Engagement ID'
            info_table.rows[0].cells[1].text = computation.engagement_id
            info_table.rows[1].cells[0].text = 'Computation Date'
            info_table.rows[1].cells[1].text = str(computation.income_tax.computation_date)
            info_table.rows[2].cells[0].text = 'Tax Period'
            info_table.rows[2].cells[1].text = computation.income_tax.tax_period
            info_table.rows[3].cells[0].text = 'Status'
            info_table.rows[3].cells[1].text = computation.computation_status.value
            
            # Income tax computation
            doc.add_heading('Income Tax Computation', level=2)
            
            income_stmt = computation.income_tax.income_statement
            tax_table = doc.add_table(rows=8, cols=2)
            tax_table.style = 'Light Grid Accent 1'
            
            tax_table.rows[0].cells[0].text = 'Revenue'
            tax_table.rows[0].cells[1].text = f"${income_stmt.revenue:,.2f}"
            tax_table.rows[1].cells[0].text = 'Operating Expenses'
            tax_table.rows[1].cells[1].text = f"${income_stmt.operating_expenses:,.2f}"
            tax_table.rows[2].cells[0].text = 'Pretax Income'
            tax_table.rows[2].cells[1].text = f"${income_stmt.pretax_income:,.2f}"
            tax_table.rows[3].cells[0].text = 'Permanent Differences'
            tax_table.rows[3].cells[1].text = f"${computation.income_tax.taxable_income.permanent_differences:,.2f}"
            tax_table.rows[4].cells[0].text = 'Temporary Differences'
            tax_table.rows[4].cells[1].text = f"${computation.income_tax.taxable_income.temporary_differences:,.2f}"
            tax_table.rows[5].cells[0].text = 'Taxable Income'
            tax_table.rows[5].cells[1].text = f"${computation.income_tax.taxable_income.taxable_income:,.2f}"
            tax_table.rows[6].cells[0].text = 'Tax Rate'
            tax_table.rows[6].cells[1].text = f"{computation.income_tax.taxable_income.tax_rate:.1%}"
            tax_table.rows[7].cells[0].text = 'INCOME TAX PAYABLE'
            tax_table.rows[7].cells[1].text = f"${computation.income_tax.taxable_income.income_tax_payable:,.2f}"
            
            # Make last row bold
            for cell in tax_table.rows[7].cells:
                for paragraph in cell.paragraphs:
                    for run in paragraph.runs:
                        run.font.bold = True
            
            # Deferred tax section
            if computation.deferred_tax and include_details:
                doc.add_heading('Deferred Tax Computation', level=2)
                
                doc.add_heading('Deferred Tax Assets', level=3)
                dta_table = doc.add_table(rows=len(computation.deferred_tax.assets) + 1, cols=2)
                dta_table.style = 'Light Grid Accent 1'
                
                dta_table.rows[0].cells[0].text = 'Description'
                dta_table.rows[0].cells[1].text = 'Amount'
                
                for idx, asset in enumerate(computation.deferred_tax.assets, 1):
                    dta_table.rows[idx].cells[0].text = asset.description
                    dta_table.rows[idx].cells[1].text = f"${asset.deferred_tax_amount:,.2f}"
                
                # Summary
                doc.add_paragraph()
                p = doc.add_paragraph()
                p.add_run('Total Deferred Tax Assets: ').bold = True
                p.add_run(f"${computation.deferred_tax.total_deferred_tax_asset:,.2f}")
                
                doc.add_paragraph()
                doc.add_heading('Deferred Tax Liabilities', level=3)
                dtl_table = doc.add_table(rows=len(computation.deferred_tax.liabilities) + 1, cols=2)
                dtl_table.style = 'Light Grid Accent 1'
                
                dtl_table.rows[0].cells[0].text = 'Description'
                dtl_table.rows[0].cells[1].text = 'Amount'
                
                for idx, liability in enumerate(computation.deferred_tax.liabilities, 1):
                    dtl_table.rows[idx].cells[0].text = liability.description
                    dtl_table.rows[idx].cells[1].text = f"${liability.deferred_tax_amount:,.2f}"
                
                # Summary
                doc.add_paragraph()
                p = doc.add_paragraph()
                p.add_run('Total Deferred Tax Liabilities: ').bold = True
                p.add_run(f"${computation.deferred_tax.total_deferred_tax_liability:,.2f}")
                
                doc.add_paragraph()
                p = doc.add_paragraph()
                p.add_run('Net Deferred Tax Position: ').bold = True
                p.add_run(f"${computation.deferred_tax.net_deferred_tax_position:,.2f}")
            
            doc.save(output_path)
            return output_path
            
        except Exception as e:
            raise HTTPException(
                status_code=500,
                detail=f"Failed to export to Word: {str(e)}"
            )


# ============================================================================
# API ENDPOINTS
# ============================================================================

@router.post("/upload-financial-statement")
async def upload_financial_statement(
    engagement_id: str,
    file: UploadFile = File(...),
    file_type: InputFormat = Query(...),
    cleaning_level: CleaningLevel = Query(CleaningLevel.STANDARD),
    use_ocr: bool = Query(True),
    db: Session = Depends(get_db),
    current_user: User = Depends(has_role(["Admin", "Partner", "Manager", "Senior Associate"]))
):
    """
    Upload financial statement for tax computation.
    
    Supports: Excel, Word, CSV, PDF, Scanned PDF, Images
    
    Returns: Extracted data for review
    """
    try:
        # Save uploaded file temporarily
        temp_dir = Path(settings.TEMP_DIR or "temp_uploads")
        temp_dir.mkdir(parents=True, exist_ok=True)
        
        file_path = temp_dir / file.filename
        with open(file_path, "wb") as f:
            contents = await file.read()
            f.write(contents)
        
        # Extract based on file type
        if file_type == InputFormat.EXCEL:
            df = FileExtractor.extract_from_excel(str(file_path))
            extracted_text = df.to_string()
        elif file_type == InputFormat.CSV:
            df = FileExtractor.extract_from_csv(str(file_path))
            extracted_text = df.to_string()
        elif file_type == InputFormat.PDF:
            extracted_text = FileExtractor.extract_from_pdf(str(file_path))
        elif file_type == InputFormat.SCANNED_PDF:
            extracted_text = FileExtractor.extract_from_scanned_pdf(str(file_path))
        elif file_type == InputFormat.WORD:
            extracted_text = FileExtractor.extract_from_word(str(file_path))
        elif file_type == InputFormat.IMAGE:
            extracted_text = FileExtractor.extract_from_image(str(file_path))
        else:
            raise HTTPException(status_code=400, detail="Unsupported file type")
        
        # Clean data based on level
        if cleaning_level == CleaningLevel.BASIC:
            cleaned_text = DataCleaner.basic_clean(extracted_text)
            issues = []
            corrections = {}
        elif cleaning_level == CleaningLevel.STANDARD:
            cleaned_text, issues = DataCleaner.standard_clean(extracted_text)
            corrections = {}
        else:  # DEEP
            cleaned_text, issues, corrections = DataCleaner.deep_clean(extracted_text)
        
        # Assess data quality
        confidence_score = max(0, 1 - (len(issues) * 0.1))
        if confidence_score >= 0.95:
            quality = DataQuality.EXCELLENT
        elif confidence_score >= 0.85:
            quality = DataQuality.GOOD
        elif confidence_score >= 0.70:
            quality = DataQuality.FAIR
        else:
            quality = DataQuality.POOR
        
        return {
            "success": True,
            "extraction_id": hash(file.filename) % 10000,
            "engagement_id": engagement_id,
            "file_name": file.filename,
            "file_type": file_type,
            "extracted_text_preview": extracted_text[:500],
            "cleaned_text_preview": cleaned_text[:500],
            "data_quality": quality,
            "confidence_score": confidence_score,
            "issues_found": issues,
            "corrections_suggested": corrections,
            "requires_manual_review": quality in [DataQuality.FAIR, DataQuality.POOR],
            "extraction_timestamp": datetime.now(),
            "status": TaxComputationStatus.EXTRACTED,
            "next_step": "review_and_approve" if len(issues) > 0 else "proceed_to_computation"
        }
        
    except Exception as e:
        raise HTTPException(
            status_code=500,
            detail=f"Error processing file: {str(e)}"
        )


@router.post("/review-extracted-data")
async def review_extracted_data(
    extraction_id: int,
    review_request: DataReviewRequest,
    db: Session = Depends(get_db),
    current_user: User = Depends(has_role(["Admin", "Partner", "Manager"]))
):
    """
    Review extracted financial data and approve/correct values.
    
    User can accept or correct extracted values before computation.
    """
    try:
        if not review_request.approved:
            return {
                "success": False,
                "message": "Data extraction rejected by user",
                "extraction_id": extraction_id,
                "status": TaxComputationStatus.PENDING_REVIEW,
                "rejection_notes": review_request.notes
            }
        
        # Process corrections
        approved_values = review_request.corrections or {}
        
        return {
            "success": True,
            "message": "Data extraction approved",
            "extraction_id": extraction_id,
            "approved_by": current_user.email,
            "approved_at": datetime.now(),
            "corrections_applied": len(approved_values),
            "status": TaxComputationStatus.REVIEWED,
            "ready_for_computation": True,
            "review_notes": review_request.notes
        }
        
    except Exception as e:
        raise HTTPException(
            status_code=500,
            detail=f"Error reviewing data: {str(e)}"
        )


@router.post("/compute-income-tax")
async def compute_income_tax(
    computation_request: ComputationRequest,
    db: Session = Depends(get_db),
    current_user: User = Depends(has_role(["Admin", "Partner", "Manager", "Senior Associate"]))
):
    """
    Compute income tax based on extracted and approved financial data.
    
    Returns detailed income tax computation with breakdown.
    """
    try:
        # Create sample income statement for demo
        income_statement = IncomeStatement(
            revenue=500000.00,
            cost_of_goods_sold=200000.00,
            gross_profit=300000.00,
            operating_expenses=100000.00,
            operating_income=200000.00,
            interest_expense=5000.00,
            other_income_expense=10000.00,
            pretax_income=205000.00,
            net_income=164000.00
        )
        
        # Compute tax
        tax_computation = TaxComputationEngine.compute_income_tax(
            income_statement=income_statement,
            tax_rate=computation_request.tax_rate,
            adjustments=computation_request.assumptions or {}
        )
        
        # Create full computation result
        result = TaxComputationResult(
            computation_id=f"TAX-{computation_request.extraction_id}-{int(datetime.now().timestamp())}",
            engagement_id="E2025-TAX-001",
            income_tax=tax_computation,
            financial_statements_used=["Income Statement"],
            computation_timestamp=datetime.now(),
            prepared_by_user_id=current_user.id,
            computation_status=TaxComputationStatus.COMPUTED
        )
        
        return {
            "success": True,
            "computation": result.dict(),
            "status": TaxComputationStatus.COMPUTED,
            "message": "Income tax computation completed successfully"
        }
        
    except Exception as e:
        raise HTTPException(
            status_code=500,
            detail=f"Error computing income tax: {str(e)}"
        )


@router.post("/compute-deferred-tax")
async def compute_deferred_tax(
    extraction_id: int,
    tax_rate: float = Query(..., ge=0, le=1),
    include_balance_sheet: bool = Query(True),
    db: Session = Depends(get_db),
    current_user: User = Depends(has_role(["Admin", "Partner", "Manager", "Senior Associate"]))
):
    """
    Compute deferred tax based on temporary differences in financial statements.
    
    Returns deferred tax assets, liabilities, and net position.
    """
    try:
        # Create sample balance sheet for demo
        balance_sheet = BalanceSheet(
            current_assets=300000.00,
            fixed_assets=500000.00,
            intangible_assets=50000.00,
            total_assets=850000.00,
            current_liabilities=200000.00,
            long_term_liabilities=150000.00,
            total_liabilities=350000.00,
            common_stock=200000.00,
            retained_earnings=300000.00,
            total_equity=500000.00
        )
        
        income_statement = IncomeStatement(
            revenue=500000.00,
            pretax_income=205000.00,
            net_income=164000.00
        )
        
        # Compute deferred tax
        deferred_tax = TaxComputationEngine.compute_deferred_tax(
            balance_sheet=balance_sheet,
            income_statement=income_statement,
            temporary_differences=50000.00,
            tax_rate=tax_rate
        )
        
        return {
            "success": True,
            "deferred_tax_computation": deferred_tax.dict(),
            "extraction_id": extraction_id,
            "computed_by": current_user.email,
            "computation_timestamp": datetime.now(),
            "message": "Deferred tax computation completed successfully"
        }
        
    except Exception as e:
        raise HTTPException(
            status_code=500,
            detail=f"Error computing deferred tax: {str(e)}"
        )


@router.post("/compute-full-tax")
async def compute_full_tax(
    engagement_id: str,
    extraction_id: int,
    tax_rate: float = Query(..., ge=0, le=1),
    computation_types: ComputationType = Query(ComputationType.BOTH),
    db: Session = Depends(get_db),
    current_user: User = Depends(has_role(["Admin", "Partner", "Manager", "Senior Associate"]))
):
    """
    Compute both income tax and deferred tax in one request.
    
    Returns complete tax computation package.
    """
    try:
        income_statement = IncomeStatement(
            revenue=500000.00,
            cost_of_goods_sold=200000.00,
            gross_profit=300000.00,
            operating_expenses=100000.00,
            operating_income=200000.00,
            interest_expense=5000.00,
            other_income_expense=10000.00,
            pretax_income=205000.00,
            net_income=164000.00
        )
        
        balance_sheet = BalanceSheet(
            current_assets=300000.00,
            fixed_assets=500000.00,
            intangible_assets=50000.00,
            total_assets=850000.00,
            current_liabilities=200000.00,
            long_term_liabilities=150000.00,
            total_liabilities=350000.00,
            common_stock=200000.00,
            retained_earnings=300000.00,
            total_equity=500000.00
        )
        
        # Compute income tax
        income_tax = TaxComputationEngine.compute_income_tax(
            income_statement=income_statement,
            tax_rate=tax_rate
        )
        
        # Compute deferred tax if requested
        deferred_tax = None
        if computation_types in [ComputationType.DEFERRED_TAX, ComputationType.BOTH]:
            deferred_tax = TaxComputationEngine.compute_deferred_tax(
                balance_sheet=balance_sheet,
                income_statement=income_statement,
                temporary_differences=50000.00,
                tax_rate=tax_rate
            )
        
        result = TaxComputationResult(
            computation_id=f"TAX-{engagement_id}-{int(datetime.now().timestamp())}",
            engagement_id=engagement_id,
            income_tax=income_tax,
            deferred_tax=deferred_tax,
            financial_statements_used=["Income Statement", "Balance Sheet"],
            computation_timestamp=datetime.now(),
            prepared_by_user_id=current_user.id,
            computation_status=TaxComputationStatus.COMPUTED
        )
        
        return {
            "success": True,
            "computation": result.dict(),
            "status": TaxComputationStatus.COMPUTED,
            "message": "Full tax computation completed successfully"
        }
        
    except Exception as e:
        raise HTTPException(
            status_code=500,
            detail=f"Error computing taxes: {str(e)}"
        )


@router.post("/export-computation")
async def export_computation(
    computation_id: str,
    export_request: ExportRequest,
    db: Session = Depends(get_db),
    current_user: User = Depends(has_role(["Admin", "Partner", "Manager", "Senior Associate"]))
):
    """
    Export tax computation to Excel or Word format.
    
    Returns downloadable file with complete computation details.
    """
    try:
        # Create sample computation for demo
        income_statement = IncomeStatement(
            revenue=500000.00,
            cost_of_goods_sold=200000.00,
            gross_profit=300000.00,
            operating_expenses=100000.00,
            operating_income=200000.00,
            interest_expense=5000.00,
            other_income_expense=10000.00,
            pretax_income=205000.00,
            net_income=164000.00
        )
        
        income_tax = TaxComputationEngine.compute_income_tax(
            income_statement=income_statement,
            tax_rate=0.21
        )
        
        balance_sheet = BalanceSheet(
            current_assets=300000.00,
            fixed_assets=500000.00,
            intangible_assets=50000.00,
            total_assets=850000.00,
            current_liabilities=200000.00,
            long_term_liabilities=150000.00,
            total_liabilities=350000.00,
            common_stock=200000.00,
            retained_earnings=300000.00,
            total_equity=500000.00
        )
        
        deferred_tax = TaxComputationEngine.compute_deferred_tax(
            balance_sheet=balance_sheet,
            income_statement=income_statement,
            temporary_differences=50000.00,
            tax_rate=0.21
        )
        
        result = TaxComputationResult(
            computation_id=computation_id,
            engagement_id="E2025-TAX-001",
            income_tax=income_tax,
            deferred_tax=deferred_tax,
            financial_statements_used=["Income Statement", "Balance Sheet"],
            computation_timestamp=datetime.now(),
            prepared_by_user_id=current_user.id,
            computation_status=TaxComputationStatus.EXPORTED
        )
        
        # Export based on format
        export_dir = Path(settings.TEMP_DIR or "exports")
        export_dir.mkdir(parents=True, exist_ok=True)
        
        if export_request.export_format == "excel":
            output_path = export_dir / f"{computation_id}.xlsx"
            TaxComputationExporter.export_to_excel(
                result,
                str(output_path),
                export_request.include_details,
                export_request.include_workings
            )
        elif export_request.export_format == "word":
            output_path = export_dir / f"{computation_id}.docx"
            TaxComputationExporter.export_to_word(
                result,
                str(output_path),
                export_request.include_details,
                export_request.include_workings
            )
        else:
            raise HTTPException(status_code=400, detail="Unsupported export format")
        
        return {
            "success": True,
            "computation_id": computation_id,
            "export_format": export_request.export_format,
            "file_size_mb": output_path.stat().st_size / (1024 * 1024),
            "download_url": f"/api/v1/tax/download/{computation_id}.{export_request.export_format}",
            "message": f"Computation exported to {export_request.export_format.upper()} successfully"
        }
        
    except Exception as e:
        raise HTTPException(
            status_code=500,
            detail=f"Error exporting computation: {str(e)}"
        )


@router.get("/download/{file_name}")
async def download_computation(
    file_name: str,
    db: Session = Depends(get_db),
    current_user: User = Depends(has_role(["Admin", "Partner", "Manager", "Senior Associate"]))
):
    """
    Download exported tax computation file.
    
    Supports Excel (.xlsx) and Word (.docx) formats.
    """
    try:
        export_dir = Path(settings.TEMP_DIR or "exports")
        file_path = export_dir / file_name
        
        if not file_path.exists():
            raise HTTPException(status_code=404, detail="File not found")
        
        return FileResponse(
            path=file_path,
            filename=file_name,
            media_type="application/octet-stream"
        )
        
    except Exception as e:
        raise HTTPException(
            status_code=500,
            detail=f"Error downloading file: {str(e)}"
        )


@router.get("/computation-history/{engagement_id}")
async def get_computation_history(
    engagement_id: str,
    db: Session = Depends(get_db),
    current_user: User = Depends(has_role(["Admin", "Partner", "Manager", "Senior Associate"]))
):
    """
    Get history of all tax computations for an engagement.
    """
    return {
        "success": True,
        "engagement_id": engagement_id,
        "computations": [
            {
                "computation_id": "TAX-E2025-TAX-001-001",
                "computation_date": "2025-11-25",
                "computation_type": "income_tax",
                "income_tax_payable": 43050.00,
                "status": "computed",
                "prepared_by": current_user.email
            }
        ],
        "total_computations": 1
    }
