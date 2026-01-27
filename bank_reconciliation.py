# api/bank_reconciliation.py - Bank Reconciliation Module for Invoice Matching
from datetime import datetime
from typing import List, Optional
from fastapi import APIRouter, Depends, HTTPException, status, UploadFile, File
from sqlalchemy.orm import Session
from sqlalchemy import func

# Absolute imports
from database import get_db
from models import BankReconciliation, BankStatement, InvoiceReconciliation, Invoice, Engagement
from schemas import (
    BankReconciliationCreate, BankReconciliationOut, BankReconciliationUpdate,
    BankReconciliationSummary, InvoiceReconciliationOut, BankStatementOut
)
from security import User, has_role
from config import settings
from pydantic import BaseModel

# Document processing utilities
from document_processing_utils import (
    detect_document_type, extract_document_data, assess_data_quality,
    clean_extracted_data, CleaningIntensity, DocumentType, DataQuality,
    get_supported_formats
)

# Request body schema for invoice matching
class InvoiceMatchRequest(BaseModel):
    invoice_id: int
    engagement_id: str
    matched_amount: Optional[float] = None
    notes: Optional[str] = None

router = APIRouter()

# --- 1. BANK RECONCILIATION MANAGEMENT ---

@router.post("/reconciliation", response_model=BankReconciliationOut, status_code=status.HTTP_201_CREATED)
def create_bank_reconciliation(
    recon_data: BankReconciliationCreate,
    db: Session = Depends(get_db),
    current_user: User = Depends(has_role(["Partner", "Manager", "Support Staff"]))
):
    """
    POST /api/v1/bank/reconciliation - Create a new bank reconciliation record.
    Requires bank statement details and file type (EXCEL, CSV, PDF, or SCANNED_PDF).
    """
    
    # Calculate total invoiced amount for period
    total_invoiced = db.query(func.sum(Invoice.total_billed_amount)).filter(
        Invoice.invoice_date >= recon_data.reconciliation_period_start,
        Invoice.invoice_date <= recon_data.reconciliation_period_end
    ).scalar() or 0.0
    
    # Calculate discrepancy
    discrepancy = recon_data.total_bank_balance - total_invoiced
    status_value = "RECONCILED" if abs(discrepancy) < 0.01 else "DISCREPANCY"
    
    recon = BankReconciliation(
        reconciliation_period_start=recon_data.reconciliation_period_start,
        reconciliation_period_end=recon_data.reconciliation_period_end,
        bank_statement_file_type=recon_data.bank_statement_file_type,
        total_bank_balance=recon_data.total_bank_balance,
        total_invoiced_amount=total_invoiced,
        reconciliation_status=status_value,
        discrepancy_amount=discrepancy,
        notes=recon_data.notes,
        created_by_user_id=current_user.id
    )
    
    db.add(recon)
    db.commit()
    db.refresh(recon)
    return recon

@router.get("/reconciliation/{recon_id}", response_model=BankReconciliationOut)
def get_bank_reconciliation(
    recon_id: int,
    db: Session = Depends(get_db),
    current_user: User = Depends(has_role(settings.ROLES))
):
    """
    GET /api/v1/bank/reconciliation/{recon_id} - Retrieve a specific bank reconciliation.
    """
    recon = db.query(BankReconciliation).filter(BankReconciliation.id == recon_id).first()
    if not recon:
        raise HTTPException(status_code=404, detail=f"Reconciliation {recon_id} not found.")
    return recon

@router.get("/reconciliation", response_model=List[BankReconciliationOut])
def list_bank_reconciliations(
    skip: int = 0,
    limit: int = 100,
    status_filter: Optional[str] = None,
    db: Session = Depends(get_db),
    current_user: User = Depends(has_role(settings.ROLES))
):
    """
    GET /api/v1/bank/reconciliation - List all bank reconciliations with optional filtering.
    Query parameters:
      - status_filter: PENDING, RECONCILED, DISCREPANCY
    """
    query = db.query(BankReconciliation)
    
    if status_filter:
        query = query.filter(BankReconciliation.reconciliation_status == status_filter)
    
    return query.order_by(BankReconciliation.reconciliation_date.desc()).offset(skip).limit(limit).all()

@router.patch("/reconciliation/{recon_id}", response_model=BankReconciliationOut)
def update_bank_reconciliation(
    recon_id: int,
    update_data: BankReconciliationUpdate,
    db: Session = Depends(get_db),
    current_user: User = Depends(has_role(["Partner", "Manager"]))
):
    """
    PATCH /api/v1/bank/reconciliation/{recon_id} - Update reconciliation status and notes.
    """
    recon = db.query(BankReconciliation).filter(BankReconciliation.id == recon_id).first()
    if not recon:
        raise HTTPException(status_code=404, detail=f"Reconciliation {recon_id} not found.")
    
    if update_data.reconciliation_status:
        recon.reconciliation_status = update_data.reconciliation_status
    
    if update_data.notes:
        recon.notes = update_data.notes
    
    if update_data.discrepancy_amount is not None:
        recon.discrepancy_amount = update_data.discrepancy_amount
    
    # Mark as reviewed
    recon.last_reviewed_by_user_id = current_user.id
    recon.last_reviewed_date = datetime.now()
    
    db.commit()
    db.refresh(recon)
    return recon

# --- 2. BANK STATEMENT UPLOAD & PARSING ---

@router.post("/reconciliation/{recon_id}/upload-statement")
async def upload_bank_statement(
    recon_id: int,
    file: UploadFile = File(...),
    enable_ocr: bool = True,
    enable_cleaning: bool = True,
    cleaning_intensity: str = "STANDARD",
    db: Session = Depends(get_db),
    current_user: User = Depends(has_role(["Partner", "Manager", "Support Staff"]))
):
    """
    POST /api/v1/bank/reconciliation/{recon_id}/upload-statement
    Upload and process bank statement file with OCR and data cleaning.
    
    Supported formats:
    - Excel (.xlsx, .xls, .xlsm)
    - CSV (.csv)
    - Word (.docx, .doc)
    - PDF (.pdf - text-based)
    - Scanned PDF (.pdf - image-based with OCR)
    - Images (.png, .jpg, .jpeg, .tiff)
    
    Features:
    - Automatic document type detection
    - Multi-format support
    - OCR for scanned documents
    - Data extraction and quality assessment
    - Data cleaning with configurable intensity (LIGHT, STANDARD, DEEP)
    """
    # Verify reconciliation exists
    recon = db.query(BankReconciliation).filter(BankReconciliation.id == recon_id).first()
    if not recon:
        raise HTTPException(status_code=404, detail=f"Reconciliation {recon_id} not found.")
    
    try:
        # Read file content
        content = await file.read()
        
        # Detect document type
        doc_type = detect_document_type(file.filename, content)
        
        if doc_type == DocumentType.UNKNOWN:
            raise HTTPException(
                status_code=400,
                detail=f"Unsupported file type. Supported: {', '.join(['.xlsx', '.csv', '.docx', '.pdf', '.png', '.jpg'])}"
            )
        
        # Extract data from document
        extracted_data = extract_document_data(content, file.filename, doc_type)
        
        if "error" in extracted_data:
            raise HTTPException(
                status_code=400,
                detail=f"Failed to extract data: {extracted_data['error']}"
            )
        
        # Assess data quality
        quality, issues, suggestions = assess_data_quality(extracted_data, doc_type)
        
        # Clean data if enabled and quality is acceptable
        cleaned_data = extracted_data
        cleaning_info = {"applied": False}
        
        if enable_cleaning and quality != DataQuality.UNREADABLE:
            try:
                intensity_enum = CleaningIntensity[cleaning_intensity.upper()]
            except (KeyError, AttributeError):
                intensity_enum = CleaningIntensity.STANDARD
            
            clean_result = clean_extracted_data(extracted_data, doc_type, intensity_enum)
            cleaned_data = clean_result.get("data", extracted_data)
            cleaning_info = {
                "applied": True,
                "intensity": cleaning_intensity,
                "operations": clean_result.get("operations_applied", []),
                "records_before": clean_result.get("records_before", 0),
                "records_after": clean_result.get("records_after", 0)
            }
        
        # Store file metadata and processing results
        doc_id = f"STMT-{recon_id}-{datetime.utcnow().strftime('%Y%m%d%H%M%S')}"
        
        recon.bank_statement_filename = file.filename
        recon.bank_statement_file_path = f"/uploads/bank_statements/{recon_id}/{file.filename}"
        recon.bank_statement_file_type = doc_type.value
        
        db.commit()
        db.refresh(recon)
        
        return {
            "message": "Bank statement uploaded and processed successfully",
            "document_id": doc_id,
            "filename": file.filename,
            "reconciliation_id": recon_id,
            "document_type": doc_type.value,
            "file_size": len(content),
            "data_quality": quality.value,
            "quality_issues": issues,
            "quality_suggestions": suggestions,
            "extracted_data": cleaned_data,
            "cleaning_applied": cleaning_info,
            "ocr_enabled": enable_ocr and doc_type in [DocumentType.SCANNED_PDF, DocumentType.IMAGE],
            "processing_timestamp": datetime.utcnow().isoformat(),
            "processed_by": current_user.email
        }
    
    except HTTPException:
        raise
    except Exception as e:
        raise HTTPException(
            status_code=500,
            detail=f"Bank statement processing failed: {str(e)}"
        )

# --- 3. INVOICE MATCHING ---

@router.post("/reconciliation/{recon_id}/match-invoice", response_model=InvoiceReconciliationOut)
def match_invoice_to_reconciliation(
    recon_id: int,
    match_request: InvoiceMatchRequest,
    db: Session = Depends(get_db),
    current_user: User = Depends(has_role(["Partner", "Manager", "Support Staff"]))
):
    """
    POST /api/v1/bank/reconciliation/{recon_id}/match-invoice
    Match an invoice to the bank reconciliation record.
    """
    recon = db.query(BankReconciliation).filter(BankReconciliation.id == recon_id).first()
    if not recon:
        raise HTTPException(status_code=404, detail=f"Reconciliation {recon_id} not found.")
    
    invoice = db.query(Invoice).filter(Invoice.id == match_request.invoice_id).first()
    if not invoice:
        raise HTTPException(status_code=404, detail=f"Invoice {match_request.invoice_id} not found.")
    
    # Check if already matched
    existing = db.query(InvoiceReconciliation).filter(
        InvoiceReconciliation.bank_reconciliation_id == recon_id,
        InvoiceReconciliation.invoice_id == match_request.invoice_id
    ).first()
    
    if existing:
        raise HTTPException(status_code=400, detail="Invoice already matched to this reconciliation.")
    
    # Determine match status
    matched_amount = match_request.matched_amount if match_request.matched_amount else invoice.total_billed_amount
    
    if abs(matched_amount - invoice.total_billed_amount) < 0.01:
        match_status = "MATCHED"
    else:
        match_status = "PARTIAL"
    
    invoice_recon = InvoiceReconciliation(
        bank_reconciliation_id=recon_id,
        invoice_id=match_request.invoice_id,
        engagement_id=match_request.engagement_id,
        match_status=match_status,
        matched_date=datetime.now(),
        matched_amount=matched_amount,
        notes=match_request.notes
    )
    
    db.add(invoice_recon)
    db.commit()
    db.refresh(invoice_recon)
    return invoice_recon

@router.get("/reconciliation/{recon_id}/matched-invoices", response_model=List[InvoiceReconciliationOut])
def get_matched_invoices(
    recon_id: int,
    status_filter: Optional[str] = None,
    db: Session = Depends(get_db),
    current_user: User = Depends(has_role(settings.ROLES))
):
    """
    GET /api/v1/bank/reconciliation/{recon_id}/matched-invoices
    Retrieve all invoices matched to a reconciliation record.
    """
    recon = db.query(BankReconciliation).filter(BankReconciliation.id == recon_id).first()
    if not recon:
        raise HTTPException(status_code=404, detail=f"Reconciliation {recon_id} not found.")
    
    query = db.query(InvoiceReconciliation).filter(
        InvoiceReconciliation.bank_reconciliation_id == recon_id
    )
    
    if status_filter:
        query = query.filter(InvoiceReconciliation.match_status == status_filter)
    
    return query.all()

# --- 4. RECONCILIATION SUMMARY & REPORTING ---

@router.get("/reconciliation/{recon_id}/summary", response_model=BankReconciliationSummary)
def get_reconciliation_summary(
    recon_id: int,
    db: Session = Depends(get_db),
    current_user: User = Depends(has_role(settings.ROLES))
):
    """
    GET /api/v1/bank/reconciliation/{recon_id}/summary
    Get a summary of reconciliation results with match statistics.
    """
    recon = db.query(BankReconciliation).filter(BankReconciliation.id == recon_id).first()
    if not recon:
        raise HTTPException(status_code=404, detail=f"Reconciliation {recon_id} not found.")
    
    # Get match statistics
    all_matches = db.query(InvoiceReconciliation).filter(
        InvoiceReconciliation.bank_reconciliation_id == recon_id
    ).all()
    
    matched_count = len([m for m in all_matches if m.match_status == "MATCHED"])
    partial_count = len([m for m in all_matches if m.match_status == "PARTIAL"])
    unmatched_count = len([m for m in all_matches if m.match_status == "UNMATCHED"])
    
    period_str = f"{recon.reconciliation_period_start.strftime('%Y-%m-%d')} to {recon.reconciliation_period_end.strftime('%Y-%m-%d')}"
    
    discrepancy_pct = None
    if recon.total_invoiced_amount > 0:
        discrepancy_pct = (recon.discrepancy_amount / recon.total_invoiced_amount * 100) if recon.discrepancy_amount else 0
    
    return BankReconciliationSummary(
        reconciliation_id=recon_id,
        period=period_str,
        total_bank_balance=recon.total_bank_balance,
        total_invoiced_amount=recon.total_invoiced_amount,
        matched_invoices=matched_count,
        unmatched_invoices=unmatched_count,
        partial_matches=partial_count,
        reconciliation_status=recon.reconciliation_status,
        discrepancy_amount=recon.discrepancy_amount,
        discrepancy_percentage=discrepancy_pct
    )

@router.get("/reconciliation/{recon_id}/unmatched-invoices")
def get_unmatched_invoices(
    recon_id: int,
    db: Session = Depends(get_db),
    current_user: User = Depends(has_role(settings.ROLES))
):
    """
    GET /api/v1/bank/reconciliation/{recon_id}/unmatched-invoices
    Get list of invoices that haven't been matched to the reconciliation.
    """
    recon = db.query(BankReconciliation).filter(BankReconciliation.id == recon_id).first()
    if not recon:
        raise HTTPException(status_code=404, detail=f"Reconciliation {recon_id} not found.")
    
    # Get all matched invoice IDs
    matched_invoice_ids = db.query(InvoiceReconciliation.invoice_id).filter(
        InvoiceReconciliation.bank_reconciliation_id == recon_id
    ).all()
    matched_ids = [m[0] for m in matched_invoice_ids]
    
    # Get invoices in period that aren't matched
    unmatched = db.query(Invoice).filter(
        Invoice.invoice_date >= recon.reconciliation_period_start,
        Invoice.invoice_date <= recon.reconciliation_period_end,
        ~Invoice.id.in_(matched_ids) if matched_ids else True
    ).all()
    
    return [
        {
            "invoice_id": inv.id,
            "engagement_id": inv.engagement_id,
            "invoice_date": inv.invoice_date,
            "amount": inv.total_billed_amount,
            "status": inv.status
        }
        for inv in unmatched
    ]

@router.delete("/reconciliation/{recon_id}/match/{match_id}", status_code=status.HTTP_204_NO_CONTENT)
def remove_invoice_match(
    recon_id: int,
    match_id: int,
    db: Session = Depends(get_db),
    current_user: User = Depends(has_role(["Partner", "Manager"]))
):
    """
    DELETE /api/v1/bank/reconciliation/{recon_id}/match/{match_id}
    Remove a matched invoice from the reconciliation.
    """
    match = db.query(InvoiceReconciliation).filter(
        InvoiceReconciliation.id == match_id,
        InvoiceReconciliation.bank_reconciliation_id == recon_id
    ).first()
    
    if not match:
        raise HTTPException(status_code=404, detail="Invoice match not found.")
    
    db.delete(match)
    db.commit()


# --- DOCUMENT PROCESSING CAPABILITIES ---

@router.get("/upload-statement/supported-formats")
def get_supported_statement_formats(
    current_user: User = Depends(has_role(settings.ROLES))
):
    """
    GET /api/v1/bank/upload-statement/supported-formats
    Get list of supported bank statement file formats and capabilities.
    """
    return get_supported_formats()
    return None
