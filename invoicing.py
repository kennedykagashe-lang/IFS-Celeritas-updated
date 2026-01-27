"""
Invoicing & Quotation Management Module - API Router
Comprehensive invoice and quotation management with approval workflow,
CRM integration (Xero, Zoho), and payment tracking.

Module #43: Invoicing & Quotation Management
Features:
- Quotation creation and management
- Invoice generation and tracking
- Approval workflow (Submitted → Reviewed → Approved)
- Payment tracking with reminders
- CRM integration (Xero, Zoho)
- Document attachment and file management
- Overdue invoice reminders
- Invoice templates
- Financial reporting and analytics
"""

from fastapi import APIRouter, Depends, HTTPException, Query, UploadFile, File, BackgroundTasks
from sqlalchemy.orm import Session
from sqlalchemy import and_, or_, desc, func, extract
from datetime import datetime, date, timedelta
from typing import List, Optional
import json
import uuid
from decimal import Decimal

from database import get_db
from models import (
    User, Client, Engagement, Quotation, QuotationLineItem, QuotationAttachment,
    Invoice, InvoiceLineItem, InvoicePayment, InvoiceAttachment, InvoiceReminder,
    InvoiceTemplate, QuotationSequence, InvoiceSequence, CRMIntegration
)
from schemas import (
    QuotationCreate, QuotationUpdate, QuotationApprovalRequest, QuotationOut, QuotationDetailOut,
    InvoiceCreate, InvoiceUpdate, InvoiceApprovalRequest, InvoiceOut, InvoiceDetailOut,
    InvoicePaymentCreate, InvoicePaymentOut, InvoiceReminderCreate, InvoiceReminderOut,
    InvoiceAttachmentCreate, InvoiceAttachmentOut, QuotationAttachmentCreate, QuotationAttachmentOut,
    InvoiceTemplateCreate, InvoiceTemplateUpdate, InvoiceTemplateOut,
    CRMIntegrationCreate, CRMIntegrationUpdate, CRMIntegrationOut,
    InvoiceStatsOut, ClientRevenueOut, QuotationAcceptanceRateOut, InvoiceAgeingReportOut
)
from security import has_role
from config import settings

router = APIRouter(prefix="/api/v1/invoicing", tags=["Invoicing & Quotation Management"])


# ===== HELPER FUNCTIONS =====

def generate_quotation_number(db: Session, year: int = None) -> str:
    """Generate next sequential quotation number"""
    if year is None:
        year = datetime.now().year
    
    seq = db.query(QuotationSequence).filter(QuotationSequence.year == year).first()
    if not seq:
        seq = QuotationSequence(year=year, last_number=0, prefix="QT")
        db.add(seq)
        db.flush()
    
    seq.last_number += 1
    db.commit()
    
    return f"{seq.prefix}-{year}-{str(seq.last_number).zfill(4)}"


def generate_invoice_number(db: Session, year: int = None) -> str:
    """Generate next sequential invoice number"""
    if year is None:
        year = datetime.now().year
    
    seq = db.query(InvoiceSequence).filter(InvoiceSequence.year == year).first()
    if not seq:
        seq = InvoiceSequence(year=year, last_number=0, prefix="INV")
        db.add(seq)
        db.flush()
    
    seq.last_number += 1
    db.commit()
    
    return f"{seq.prefix}-{year}-{str(seq.last_number).zfill(4)}"


def calculate_line_totals(line_items: List[dict]) -> tuple:
    """Calculate subtotal, tax, discount, and total"""
    subtotal = sum(item['quantity'] * item['unit_price'] for item in line_items)
    return subtotal


def update_invoice_totals(invoice: Invoice, db: Session) -> Invoice:
    """Recalculate invoice totals based on line items"""
    line_items = db.query(InvoiceLineItem).filter(InvoiceLineItem.invoice_id == invoice.id).all()
    
    subtotal = sum(item.line_total for item in line_items)
    tax_amount = subtotal * (invoice.tax_percentage / 100)
    discount_amount = subtotal * (invoice.discount_percentage / 100)
    total_amount = subtotal + tax_amount - discount_amount
    
    invoice.subtotal = subtotal
    invoice.tax_amount = tax_amount
    invoice.discount_amount = discount_amount
    invoice.total_amount = total_amount
    invoice.amount_due = total_amount - invoice.amount_paid
    
    db.commit()
    return invoice


def update_quotation_totals(quotation: Quotation, db: Session) -> Quotation:
    """Recalculate quotation totals based on line items"""
    line_items = db.query(QuotationLineItem).filter(QuotationLineItem.quotation_id == quotation.id).all()
    
    subtotal = sum(item.line_total for item in line_items)
    tax_amount = subtotal * (quotation.tax_percentage / 100)
    discount_amount = subtotal * (quotation.discount_percentage / 100)
    total_amount = subtotal + tax_amount - discount_amount
    
    quotation.subtotal = subtotal
    quotation.tax_amount = tax_amount
    quotation.discount_amount = discount_amount
    quotation.total_amount = total_amount
    
    db.commit()
    return quotation


def send_invoice_reminder(invoice: Invoice, reminder: InvoiceReminder, db: Session):
    """Send invoice reminder email (background task)"""
    # TODO: Implement email sending via SMTP
    # This would integrate with your email service
    reminder.sent_date = datetime.utcnow()
    reminder.is_sent = True
    reminder.delivery_status = "SENT"
    db.commit()


async def sync_with_crm(invoice_or_quotation, crm_type: str, db: Session):
    """Sync invoice/quotation with CRM system (Xero, Zoho, etc.)"""
    integration = db.query(CRMIntegration).filter(
        and_(CRMIntegration.provider == crm_type, CRMIntegration.is_active == True)
    ).first()
    
    if not integration:
        return None
    
    # TODO: Implement actual CRM API calls
    # This would call Xero API, Zoho API, etc.
    
    integration.last_sync_date = datetime.utcnow()
    integration.last_sync_status = "SUCCESS"
    db.commit()
    
    return integration


# ===== QUOTATION ENDPOINTS (6 ENDPOINTS) =====

@router.post("/quotations", response_model=QuotationOut)
def create_quotation(
    quotation_data: QuotationCreate,
    db: Session = Depends(get_db),
    current_user: User = Depends(has_role(["Partner", "Manager", "Senior Associate", "Associate"]))
):
    """Create a new quotation"""
    # Verify engagement and client exist
    engagement = db.query(Engagement).filter(Engagement.id == quotation_data.engagement_id).first()
    if not engagement:
        raise HTTPException(status_code=404, detail="Engagement not found")
    
    client = db.query(Client).filter(Client.id == quotation_data.client_id).first()
    if not client:
        raise HTTPException(status_code=404, detail="Client not found")
    
    quotation_number = generate_quotation_number(db)
    
    quotation = Quotation(
        quotation_number=quotation_number,
        engagement_id=quotation_data.engagement_id,
        client_id=quotation_data.client_id,
        created_by_user_id=current_user.id,
        description=quotation_data.description,
        terms_and_conditions=quotation_data.terms_and_conditions,
        notes=quotation_data.notes,
        currency=quotation_data.currency,
        payment_terms=quotation_data.payment_terms,
        tax_percentage=quotation_data.tax_percentage,
        discount_percentage=quotation_data.discount_percentage,
        expiry_date=quotation_data.expiry_date,
        status="DRAFT"
    )
    db.add(quotation)
    db.flush()
    
    # Add line items
    for line_item in quotation_data.line_items:
        item = QuotationLineItem(
            quotation_id=quotation.id,
            description=line_item.description,
            quantity=line_item.quantity,
            unit=line_item.unit,
            unit_price=line_item.unit_price,
            line_total=line_item.quantity * line_item.unit_price,
            taxable=line_item.taxable,
            notes=line_item.notes
        )
        db.add(item)
    
    db.commit()
    quotation = update_quotation_totals(quotation, db)
    db.refresh(quotation)
    
    return quotation


@router.get("/quotations", response_model=List[QuotationOut])
def list_quotations(
    skip: int = Query(0, ge=0),
    limit: int = Query(10, ge=1, le=100),
    status: Optional[str] = None,
    client_id: Optional[int] = None,
    engagement_id: Optional[int] = None,
    db: Session = Depends(get_db),
    current_user: User = Depends(has_role(["Partner", "Manager", "Senior Associate", "Associate", "Support Staff"]))
):
    """List quotations with filtering"""
    query = db.query(Quotation)
    
    if status:
        query = query.filter(Quotation.status == status)
    if client_id:
        query = query.filter(Quotation.client_id == client_id)
    if engagement_id:
        query = query.filter(Quotation.engagement_id == engagement_id)
    
    quotations = query.order_by(desc(Quotation.created_at)).offset(skip).limit(limit).all()
    return quotations


@router.get("/quotations/{quotation_id}", response_model=QuotationDetailOut)
def get_quotation(
    quotation_id: int,
    db: Session = Depends(get_db),
    current_user: User = Depends(has_role(["Partner", "Manager", "Senior Associate", "Associate", "Support Staff"]))
):
    """Get quotation details"""
    quotation = db.query(Quotation).filter(Quotation.id == quotation_id).first()
    if not quotation:
        raise HTTPException(status_code=404, detail="Quotation not found")
    
    return quotation


@router.put("/quotations/{quotation_id}", response_model=QuotationOut)
def update_quotation(
    quotation_id: int,
    quotation_data: QuotationUpdate,
    db: Session = Depends(get_db),
    current_user: User = Depends(has_role(["Partner", "Manager", "Senior Associate", "Associate"]))
):
    """Update quotation (only in DRAFT status)"""
    quotation = db.query(Quotation).filter(Quotation.id == quotation_id).first()
    if not quotation:
        raise HTTPException(status_code=404, detail="Quotation not found")
    
    if quotation.status != "DRAFT":
        raise HTTPException(status_code=400, detail="Can only edit quotations in DRAFT status")
    
    if current_user.id != quotation.created_by_user_id and current_user.role != "Admin":
        raise HTTPException(status_code=403, detail="Can only edit your own quotations")
    
    # Update fields
    if quotation_data.description is not None:
        quotation.description = quotation_data.description
    if quotation_data.terms_and_conditions is not None:
        quotation.terms_and_conditions = quotation_data.terms_and_conditions
    if quotation_data.notes is not None:
        quotation.notes = quotation_data.notes
    if quotation_data.currency:
        quotation.currency = quotation_data.currency
    if quotation_data.payment_terms:
        quotation.payment_terms = quotation_data.payment_terms
    if quotation_data.tax_percentage is not None:
        quotation.tax_percentage = quotation_data.tax_percentage
    if quotation_data.discount_percentage is not None:
        quotation.discount_percentage = quotation_data.discount_percentage
    if quotation_data.expiry_date:
        quotation.expiry_date = quotation_data.expiry_date
    
    # Update line items if provided
    if quotation_data.line_items:
        db.query(QuotationLineItem).filter(QuotationLineItem.quotation_id == quotation.id).delete()
        for line_item in quotation_data.line_items:
            item = QuotationLineItem(
                quotation_id=quotation.id,
                description=line_item.description,
                quantity=line_item.quantity,
                unit=line_item.unit,
                unit_price=line_item.unit_price,
                line_total=line_item.quantity * line_item.unit_price,
                taxable=line_item.taxable,
                notes=line_item.notes
            )
            db.add(item)
    
    db.commit()
    quotation = update_quotation_totals(quotation, db)
    db.refresh(quotation)
    
    return quotation


@router.post("/quotations/{quotation_id}/actions")
def quotation_action(
    quotation_id: int,
    action_data: QuotationApprovalRequest,
    db: Session = Depends(get_db),
    current_user: User = Depends(has_role(["Partner", "Manager", "Senior Associate", "Associate", "Admin"]))
):
    """Quotation workflow actions: submit, review, approve, send, convert to invoice"""
    quotation = db.query(Quotation).filter(Quotation.id == quotation_id).first()
    if not quotation:
        raise HTTPException(status_code=404, detail="Quotation not found")
    
    action = action_data.action
    
    if action == "submit":
        if quotation.status != "DRAFT":
            raise HTTPException(status_code=400, detail="Can only submit draft quotations")
        if current_user.id != quotation.created_by_user_id and current_user.role != "Admin":
            raise HTTPException(status_code=403, detail="Only creator can submit")
        
        quotation.status = "SUBMITTED"
        quotation.submission_date = datetime.utcnow()
    
    elif action == "review":
        if quotation.status != "SUBMITTED":
            raise HTTPException(status_code=400, detail="Quotation must be submitted for review")
        if current_user.role not in ["Admin", "Manager"]:
            raise HTTPException(status_code=403, detail="Only Admin/Manager can review")
        
        quotation.status = "REVIEWED"
        quotation.reviewed_by_user_id = current_user.id
        quotation.review_date = datetime.utcnow()
    
    elif action == "approve":
        if quotation.status != "REVIEWED":
            raise HTTPException(status_code=400, detail="Quotation must be reviewed before approval")
        if current_user.role != "Partner":
            raise HTTPException(status_code=403, detail="Only Partner can approve quotations")
        
        quotation.status = "APPROVED"
        quotation.approved_by_user_id = current_user.id
        quotation.approval_date = datetime.utcnow()
    
    elif action == "reject":
        if quotation.status not in ["SUBMITTED", "REVIEWED"]:
            raise HTTPException(status_code=400, detail="Cannot reject at current status")
        if current_user.role not in ["Admin", "Manager", "Partner"]:
            raise HTTPException(status_code=403, detail="Insufficient permissions to reject")
        
        quotation.status = "REJECTED"
    
    elif action == "send":
        if quotation.status != "APPROVED":
            raise HTTPException(status_code=400, detail="Only approved quotations can be sent")
        if current_user.role not in ["Partner", "Manager", "Admin"]:
            raise HTTPException(status_code=403, detail="Insufficient permissions to send")
        
        quotation.status = "SENT"
        quotation.sent_date = datetime.utcnow()
    
    elif action == "convert_to_invoice":
        if quotation.status != "APPROVED":
            raise HTTPException(status_code=400, detail="Only approved quotations can be converted")
        
        # Create invoice from quotation
        invoice_number = generate_invoice_number(db)
        invoice = Invoice(
            invoice_number=invoice_number,
            engagement_id=quotation.engagement_id,
            client_id=quotation.client_id,
            quotation_id=quotation.id,
            created_by_user_id=current_user.id,
            description=quotation.description,
            terms_and_conditions=quotation.terms_and_conditions,
            notes=quotation.notes,
            currency=quotation.currency,
            payment_terms=quotation.payment_terms,
            tax_percentage=quotation.tax_percentage,
            discount_percentage=quotation.discount_percentage,
            invoice_date=date.today(),
            status="DRAFT"
        )
        db.add(invoice)
        db.flush()
        
        # Copy line items
        quote_items = db.query(QuotationLineItem).filter(QuotationLineItem.quotation_id == quotation.id).all()
        for quote_item in quote_items:
            inv_item = InvoiceLineItem(
                invoice_id=invoice.id,
                description=quote_item.description,
                quantity=quote_item.quantity,
                unit=quote_item.unit,
                unit_price=quote_item.unit_price,
                line_total=quote_item.line_total,
                taxable=quote_item.taxable
            )
            db.add(inv_item)
        
        db.commit()
        quotation.status = "CONVERTED_TO_INVOICE"
        quotation.converted_to_invoice_id = invoice.id
    
    else:
        raise HTTPException(status_code=400, detail="Invalid action")
    
    db.commit()
    db.refresh(quotation)
    
    return {
        "message": f"Quotation action '{action}' completed",
        "quotation_id": quotation.id,
        "new_status": quotation.status
    }


@router.post("/quotations/{quotation_id}/attachments", response_model=QuotationAttachmentOut)
def add_quotation_attachment(
    quotation_id: int,
    file: UploadFile = File(...),
    description: Optional[str] = None,
    db: Session = Depends(get_db),
    current_user: User = Depends(has_role(["Partner", "Manager", "Senior Associate", "Associate"]))
):
    """Attach file to quotation"""
    quotation = db.query(Quotation).filter(Quotation.id == quotation_id).first()
    if not quotation:
        raise HTTPException(status_code=404, detail="Quotation not found")
    
    # TODO: Implement file storage (local filesystem or cloud)
    file_path = f"/uploads/quotations/{quotation_id}/{file.filename}"
    file_url = f"/api/v1/invoicing/quotations/{quotation_id}/attachments/{file.filename}"
    
    attachment = QuotationAttachment(
        quotation_id=quotation_id,
        file_name=file.filename,
        file_type=file.content_type,
        file_size=len(file.file.read()),
        file_path=file_path,
        file_url=file_url,
        uploaded_by_user_id=current_user.id,
        description=description
    )
    
    db.add(attachment)
    db.commit()
    db.refresh(attachment)
    
    return attachment


# ===== INVOICE ENDPOINTS (12 ENDPOINTS) =====

@router.post("/invoices", response_model=InvoiceOut)
def create_invoice(
    invoice_data: InvoiceCreate,
    db: Session = Depends(get_db),
    current_user: User = Depends(has_role(["Partner", "Manager", "Senior Associate", "Associate"]))
):
    """Create a new invoice"""
    # Verify engagement and client exist
    engagement = db.query(Engagement).filter(Engagement.id == invoice_data.engagement_id).first()
    if not engagement:
        raise HTTPException(status_code=404, detail="Engagement not found")
    
    client = db.query(Client).filter(Client.id == invoice_data.client_id).first()
    if not client:
        raise HTTPException(status_code=404, detail="Client not found")
    
    invoice_number = generate_invoice_number(db)
    
    # Calculate due date if not provided
    due_date = invoice_data.due_date
    if not due_date:
        days_to_add = 30 if invoice_data.payment_terms == "NET30" else 15 if invoice_data.payment_terms == "NET15" else 45
        due_date = invoice_data.invoice_date + timedelta(days=days_to_add)
    
    invoice = Invoice(
        invoice_number=invoice_number,
        engagement_id=invoice_data.engagement_id,
        client_id=invoice_data.client_id,
        quotation_id=invoice_data.quotation_id,
        created_by_user_id=current_user.id,
        invoice_date=invoice_data.invoice_date,
        due_date=due_date,
        description=invoice_data.description,
        terms_and_conditions=invoice_data.terms_and_conditions,
        notes=invoice_data.notes,
        currency=invoice_data.currency,
        payment_terms=invoice_data.payment_terms,
        tax_percentage=invoice_data.tax_percentage,
        discount_percentage=invoice_data.discount_percentage,
        status="DRAFT"
    )
    db.add(invoice)
    db.flush()
    
    # Add line items
    for line_item in invoice_data.line_items:
        item = InvoiceLineItem(
            invoice_id=invoice.id,
            description=line_item.description,
            quantity=line_item.quantity,
            unit=line_item.unit,
            unit_price=line_item.unit_price,
            line_total=line_item.quantity * line_item.unit_price,
            taxable=line_item.taxable,
            engagement_item_id=line_item.engagement_item_id,
            notes=line_item.notes
        )
        db.add(item)
    
    db.commit()
    invoice = update_invoice_totals(invoice, db)
    db.refresh(invoice)
    
    return invoice


@router.get("/invoices", response_model=List[InvoiceOut])
def list_invoices(
    skip: int = Query(0, ge=0),
    limit: int = Query(10, ge=1, le=100),
    status: Optional[str] = None,
    client_id: Optional[int] = None,
    engagement_id: Optional[int] = None,
    db: Session = Depends(get_db),
    current_user: User = Depends(has_role(["Partner", "Manager", "Senior Associate", "Associate", "Support Staff", "Admin"]))
):
    """List invoices with filtering"""
    query = db.query(Invoice)
    
    if status:
        query = query.filter(Invoice.status == status)
    if client_id:
        query = query.filter(Invoice.client_id == client_id)
    if engagement_id:
        query = query.filter(Invoice.engagement_id == engagement_id)
    
    invoices = query.order_by(desc(Invoice.created_at)).offset(skip).limit(limit).all()
    return invoices


@router.get("/invoices/{invoice_id}", response_model=InvoiceDetailOut)
def get_invoice(
    invoice_id: int,
    db: Session = Depends(get_db),
    current_user: User = Depends(has_role(["Partner", "Manager", "Senior Associate", "Associate", "Support Staff", "Admin"]))
):
    """Get invoice details"""
    invoice = db.query(Invoice).filter(Invoice.id == invoice_id).first()
    if not invoice:
        raise HTTPException(status_code=404, detail="Invoice not found")
    
    return invoice


@router.put("/invoices/{invoice_id}", response_model=InvoiceOut)
def update_invoice(
    invoice_id: int,
    invoice_data: InvoiceUpdate,
    db: Session = Depends(get_db),
    current_user: User = Depends(has_role(["Partner", "Manager", "Senior Associate", "Associate"]))
):
    """Update invoice (only in DRAFT status)"""
    invoice = db.query(Invoice).filter(Invoice.id == invoice_id).first()
    if not invoice:
        raise HTTPException(status_code=404, detail="Invoice not found")
    
    if invoice.status != "DRAFT":
        raise HTTPException(status_code=400, detail="Can only edit invoices in DRAFT status")
    
    if current_user.id != invoice.created_by_user_id and current_user.role != "Admin":
        raise HTTPException(status_code=403, detail="Can only edit your own invoices")
    
    # Update fields
    if invoice_data.description is not None:
        invoice.description = invoice_data.description
    if invoice_data.terms_and_conditions is not None:
        invoice.terms_and_conditions = invoice_data.terms_and_conditions
    if invoice_data.notes is not None:
        invoice.notes = invoice_data.notes
    if invoice_data.currency:
        invoice.currency = invoice_data.currency
    if invoice_data.payment_terms:
        invoice.payment_terms = invoice_data.payment_terms
    if invoice_data.due_date:
        invoice.due_date = invoice_data.due_date
    if invoice_data.tax_percentage is not None:
        invoice.tax_percentage = invoice_data.tax_percentage
    if invoice_data.discount_percentage is not None:
        invoice.discount_percentage = invoice_data.discount_percentage
    
    # Update line items if provided
    if invoice_data.line_items:
        db.query(InvoiceLineItem).filter(InvoiceLineItem.invoice_id == invoice.id).delete()
        for line_item in invoice_data.line_items:
            item = InvoiceLineItem(
                invoice_id=invoice.id,
                description=line_item.description,
                quantity=line_item.quantity,
                unit=line_item.unit,
                unit_price=line_item.unit_price,
                line_total=line_item.quantity * line_item.unit_price,
                taxable=line_item.taxable,
                engagement_item_id=line_item.engagement_item_id,
                notes=line_item.notes
            )
            db.add(item)
    
    db.commit()
    invoice = update_invoice_totals(invoice, db)
    db.refresh(invoice)
    
    return invoice


@router.post("/invoices/{invoice_id}/actions")
def invoice_action(
    invoice_id: int,
    action_data: InvoiceApprovalRequest,
    db: Session = Depends(get_db),
    current_user: User = Depends(has_role(["Partner", "Manager", "Senior Associate", "Associate", "Admin"]))
):
    """Invoice workflow actions: submit, review, approve, send"""
    invoice = db.query(Invoice).filter(Invoice.id == invoice_id).first()
    if not invoice:
        raise HTTPException(status_code=404, detail="Invoice not found")
    
    action = action_data.action
    
    if action == "submit":
        if invoice.status != "DRAFT":
            raise HTTPException(status_code=400, detail="Can only submit draft invoices")
        if current_user.id != invoice.created_by_user_id and current_user.role != "Admin":
            raise HTTPException(status_code=403, detail="Only creator can submit")
        
        invoice.status = "SUBMITTED"
        invoice.submission_date = datetime.utcnow()
    
    elif action == "review":
        if invoice.status != "SUBMITTED":
            raise HTTPException(status_code=400, detail="Invoice must be submitted for review")
        if current_user.role not in ["Admin", "Manager"]:
            raise HTTPException(status_code=403, detail="Only Admin/Manager can review")
        
        invoice.status = "REVIEWED"
        invoice.reviewed_by_user_id = current_user.id
        invoice.review_date = datetime.utcnow()
    
    elif action == "approve":
        if invoice.status != "REVIEWED":
            raise HTTPException(status_code=400, detail="Invoice must be reviewed before approval")
        if current_user.role != "Partner":
            raise HTTPException(status_code=403, detail="Only Partner can approve invoices")
        
        invoice.status = "APPROVED"
        invoice.approved_by_user_id = current_user.id
        invoice.approval_date = datetime.utcnow()
    
    elif action == "reject":
        if invoice.status not in ["SUBMITTED", "REVIEWED"]:
            raise HTTPException(status_code=400, detail="Cannot reject at current status")
        if current_user.role not in ["Admin", "Manager", "Partner"]:
            raise HTTPException(status_code=403, detail="Insufficient permissions to reject")
        
        invoice.status = "DRAFT"  # Return to draft for editing
    
    elif action == "send":
        if invoice.status != "APPROVED":
            raise HTTPException(status_code=400, detail="Only approved invoices can be sent")
        if current_user.role not in ["Partner", "Manager", "Admin"]:
            raise HTTPException(status_code=403, detail="Insufficient permissions to send")
        
        invoice.status = "SENT"
        invoice.sent_date = datetime.utcnow()
    
    else:
        raise HTTPException(status_code=400, detail="Invalid action")
    
    db.commit()
    db.refresh(invoice)
    
    return {
        "message": f"Invoice action '{action}' completed",
        "invoice_id": invoice.id,
        "new_status": invoice.status
    }


@router.post("/invoices/{invoice_id}/payments", response_model=InvoicePaymentOut)
def record_payment(
    invoice_id: int,
    payment_data: InvoicePaymentCreate,
    db: Session = Depends(get_db),
    current_user: User = Depends(has_role(["Partner", "Manager", "Admin"]))
):
    """Record payment against invoice"""
    invoice = db.query(Invoice).filter(Invoice.id == invoice_id).first()
    if not invoice:
        raise HTTPException(status_code=404, detail="Invoice not found")
    
    if payment_data.amount > invoice.amount_due:
        raise HTTPException(status_code=400, detail="Payment exceeds amount due")
    
    payment = InvoicePayment(
        invoice_id=invoice_id,
        amount=payment_data.amount,
        payment_date=payment_data.payment_date,
        payment_method=payment_data.payment_method,
        reference=payment_data.reference,
        notes=payment_data.notes,
        recorded_by_user_id=current_user.id
    )
    db.add(payment)
    
    # Update invoice payment tracking
    invoice.amount_paid += payment_data.amount
    invoice.amount_due = invoice.total_amount - invoice.amount_paid
    
    if invoice.first_payment_date is None:
        invoice.first_payment_date = payment_data.payment_date
    invoice.last_payment_date = payment_data.payment_date
    
    if invoice.amount_due <= 0:
        invoice.status = "PAID"
    elif invoice.amount_paid > 0:
        invoice.status = "PARTIALLY_PAID"
    
    db.commit()
    db.refresh(payment)
    
    return payment


@router.get("/invoices/{invoice_id}/payments", response_model=List[InvoicePaymentOut])
def get_invoice_payments(
    invoice_id: int,
    db: Session = Depends(get_db),
    current_user: User = Depends(has_role(["Partner", "Manager", "Senior Associate", "Associate", "Support Staff", "Admin"]))
):
    """Get all payments for invoice"""
    invoice = db.query(Invoice).filter(Invoice.id == invoice_id).first()
    if not invoice:
        raise HTTPException(status_code=404, detail="Invoice not found")
    
    payments = db.query(InvoicePayment).filter(InvoicePayment.invoice_id == invoice_id).all()
    return payments


@router.post("/invoices/{invoice_id}/reminders", response_model=InvoiceReminderOut)
def create_invoice_reminder(
    invoice_id: int,
    reminder_data: InvoiceReminderCreate,
    background_tasks: BackgroundTasks,
    db: Session = Depends(get_db),
    current_user: User = Depends(has_role(["Partner", "Manager", "Admin"]))
):
    """Create payment reminder for overdue invoice"""
    invoice = db.query(Invoice).filter(Invoice.id == invoice_id).first()
    if not invoice:
        raise HTTPException(status_code=404, detail="Invoice not found")
    
    # Get existing reminders to determine reminder number
    existing_reminders = db.query(InvoiceReminder).filter(
        InvoiceReminder.invoice_id == invoice_id
    ).count()
    
    reminder = InvoiceReminder(
        invoice_id=invoice_id,
        reminder_number=existing_reminders + 1,
        reminder_type=reminder_data.reminder_type,
        scheduled_date=reminder_data.scheduled_date,
        subject=reminder_data.subject,
        message=reminder_data.message,
        sent_to_emails=reminder_data.sent_to_emails,
        notes=reminder_data.notes
    )
    db.add(reminder)
    db.commit()
    db.refresh(reminder)
    
    # Schedule email send in background
    background_tasks.add_task(send_invoice_reminder, invoice, reminder, db)
    
    return reminder


@router.get("/invoices/{invoice_id}/reminders", response_model=List[InvoiceReminderOut])
def get_invoice_reminders(
    invoice_id: int,
    db: Session = Depends(get_db),
    current_user: User = Depends(has_role(["Partner", "Manager", "Senior Associate", "Associate", "Admin"]))
):
    """Get all reminders for invoice"""
    invoice = db.query(Invoice).filter(Invoice.id == invoice_id).first()
    if not invoice:
        raise HTTPException(status_code=404, detail="Invoice not found")
    
    reminders = db.query(InvoiceReminder).filter(InvoiceReminder.invoice_id == invoice_id).all()
    return reminders


@router.post("/invoices/{invoice_id}/attachments", response_model=InvoiceAttachmentOut)
def add_invoice_attachment(
    invoice_id: int,
    file: UploadFile = File(...),
    description: Optional[str] = None,
    db: Session = Depends(get_db),
    current_user: User = Depends(has_role(["Partner", "Manager", "Senior Associate", "Associate", "Admin"]))
):
    """Attach file to invoice"""
    invoice = db.query(Invoice).filter(Invoice.id == invoice_id).first()
    if not invoice:
        raise HTTPException(status_code=404, detail="Invoice not found")
    
    file_path = f"/uploads/invoices/{invoice_id}/{file.filename}"
    file_url = f"/api/v1/invoicing/invoices/{invoice_id}/attachments/{file.filename}"
    
    attachment = InvoiceAttachment(
        invoice_id=invoice_id,
        file_name=file.filename,
        file_type=file.content_type,
        file_size=len(file.file.read()),
        file_path=file_path,
        file_url=file_url,
        uploaded_by_user_id=current_user.id,
        description=description
    )
    
    db.add(attachment)
    db.commit()
    db.refresh(attachment)
    
    return attachment


# ===== INVOICE TEMPLATES (3 ENDPOINTS) =====

@router.post("/templates", response_model=InvoiceTemplateOut)
def create_invoice_template(
    template_data: InvoiceTemplateCreate,
    db: Session = Depends(get_db),
    current_user: User = Depends(has_role(["Partner", "Manager", "Admin"]))
):
    """Create invoice template"""
    template = InvoiceTemplate(
        name=template_data.name,
        description=template_data.description,
        is_default=template_data.is_default,
        header_html=template_data.header_html,
        footer_html=template_data.footer_html,
        terms_and_conditions=template_data.terms_and_conditions,
        payment_instructions=template_data.payment_instructions,
        currency=template_data.currency,
        tax_percentage=template_data.tax_percentage,
        created_by_user_id=current_user.id
    )
    
    if template_data.is_default:
        # Unset any existing default
        db.query(InvoiceTemplate).update({InvoiceTemplate.is_default: False})
    
    db.add(template)
    db.commit()
    db.refresh(template)
    
    return template


@router.get("/templates", response_model=List[InvoiceTemplateOut])
def list_invoice_templates(
    db: Session = Depends(get_db),
    current_user: User = Depends(has_role(["Partner", "Manager", "Senior Associate", "Associate", "Admin"]))
):
    """List invoice templates"""
    templates = db.query(InvoiceTemplate).order_by(InvoiceTemplate.created_at).all()
    return templates


@router.get("/templates/{template_id}", response_model=InvoiceTemplateOut)
def get_invoice_template(
    template_id: int,
    db: Session = Depends(get_db),
    current_user: User = Depends(has_role(["Partner", "Manager", "Senior Associate", "Associate", "Admin"]))
):
    """Get invoice template"""
    template = db.query(InvoiceTemplate).filter(InvoiceTemplate.id == template_id).first()
    if not template:
        raise HTTPException(status_code=404, detail="Template not found")
    
    return template


# ===== CRM INTEGRATION (4 ENDPOINTS) =====

@router.post("/crm/integrations", response_model=CRMIntegrationOut)
def create_crm_integration(
    integration_data: CRMIntegrationCreate,
    db: Session = Depends(get_db),
    current_user: User = Depends(has_role(["Admin"]))
):
    """Configure CRM integration (Xero, Zoho, etc.)"""
    integration = CRMIntegration(
        provider=integration_data.provider,
        api_key=integration_data.api_key,
        api_secret=integration_data.api_secret,
        oauth_token=integration_data.oauth_token,
        oauth_refresh_token=integration_data.oauth_refresh_token,
        is_active=integration_data.is_active,
        auto_sync=integration_data.auto_sync,
        sync_invoices=integration_data.sync_invoices,
        sync_payments=integration_data.sync_payments,
        sync_customers=integration_data.sync_customers,
        created_by_user_id=current_user.id
    )
    db.add(integration)
    db.commit()
    db.refresh(integration)
    
    return integration


@router.get("/crm/integrations", response_model=List[CRMIntegrationOut])
def list_crm_integrations(
    db: Session = Depends(get_db),
    current_user: User = Depends(has_role(["Admin", "Partner", "Manager"]))
):
    """List CRM integrations"""
    integrations = db.query(CRMIntegration).all()
    return integrations


@router.put("/crm/integrations/{integration_id}", response_model=CRMIntegrationOut)
def update_crm_integration(
    integration_id: int,
    integration_data: CRMIntegrationUpdate,
    db: Session = Depends(get_db),
    current_user: User = Depends(has_role(["Admin"]))
):
    """Update CRM integration settings"""
    integration = db.query(CRMIntegration).filter(CRMIntegration.id == integration_id).first()
    if not integration:
        raise HTTPException(status_code=404, detail="Integration not found")
    
    if integration_data.is_active is not None:
        integration.is_active = integration_data.is_active
    if integration_data.auto_sync is not None:
        integration.auto_sync = integration_data.auto_sync
    if integration_data.sync_invoices is not None:
        integration.sync_invoices = integration_data.sync_invoices
    if integration_data.sync_payments is not None:
        integration.sync_payments = integration_data.sync_payments
    if integration_data.sync_customers is not None:
        integration.sync_customers = integration_data.sync_customers
    if integration_data.api_key:
        integration.api_key = integration_data.api_key
    if integration_data.api_secret:
        integration.api_secret = integration_data.api_secret
    
    db.commit()
    db.refresh(integration)
    
    return integration


# ===== REPORTING & ANALYTICS (4 ENDPOINTS) =====

@router.get("/reports/invoice-stats", response_model=InvoiceStatsOut)
def get_invoice_statistics(
    db: Session = Depends(get_db),
    current_user: User = Depends(has_role(["Partner", "Manager", "Admin"]))
):
    """Get overall invoice statistics"""
    invoices = db.query(Invoice).all()
    
    total_invoices = len(invoices)
    total_revenue = sum(inv.total_amount for inv in invoices)
    
    paid = [inv for inv in invoices if inv.status == "PAID"]
    pending = [inv for inv in invoices if inv.status in ["DRAFT", "SUBMITTED", "REVIEWED", "APPROVED"]]
    overdue = [inv for inv in invoices if inv.status == "OVERDUE"]
    
    paid_amount = sum(inv.amount_paid for inv in paid)
    pending_amount = sum(inv.total_amount for inv in pending)
    overdue_amount = sum(inv.total_amount for inv in overdue)
    
    # Calculate average days to payment
    paid_invoices_with_dates = [inv for inv in paid if inv.first_payment_date]
    avg_days = 0
    if paid_invoices_with_dates:
        total_days = sum((inv.first_payment_date - inv.invoice_date).days for inv in paid_invoices_with_dates)
        avg_days = total_days / len(paid_invoices_with_dates)
    
    quotations = db.query(Quotation).all()
    accepted_quotations = len([q for q in quotations if q.status == "CONVERTED_TO_INVOICE"])
    acceptance_rate = (accepted_quotations / len(quotations) * 100) if quotations else 0
    
    return InvoiceStatsOut(
        total_invoices=total_invoices,
        total_revenue=total_revenue,
        paid_invoices=len(paid),
        paid_amount=paid_amount,
        pending_invoices=len(pending),
        pending_amount=pending_amount,
        overdue_invoices=len(overdue),
        overdue_amount=overdue_amount,
        average_days_to_payment=avg_days,
        invoice_acceptance_rate=acceptance_rate
    )


@router.get("/reports/client-revenue", response_model=List[ClientRevenueOut])
def get_client_revenue_report(
    db: Session = Depends(get_db),
    current_user: User = Depends(has_role(["Partner", "Manager", "Admin"]))
):
    """Get revenue breakdown by client"""
    clients = db.query(Client).all()
    report = []
    
    for client in clients:
        invoices = db.query(Invoice).filter(Invoice.client_id == client.id).all()
        
        if invoices:
            total_revenue = sum(inv.total_amount for inv in invoices)
            avg_invoice = total_revenue / len(invoices)
            last_invoice = max(invoices, key=lambda x: x.invoice_date).invoice_date
            
            report.append(ClientRevenueOut(
                client_id=client.id,
                client_name=client.name,
                total_invoices=len(invoices),
                total_revenue=total_revenue,
                average_invoice_value=avg_invoice,
                last_invoice_date=last_invoice
            ))
    
    return sorted(report, key=lambda x: x.total_revenue, reverse=True)


@router.get("/reports/quotation-acceptance", response_model=QuotationAcceptanceRateOut)
def get_quotation_acceptance_rate(
    db: Session = Depends(get_db),
    current_user: User = Depends(has_role(["Partner", "Manager", "Admin"]))
):
    """Get quotation acceptance statistics"""
    quotations = db.query(Quotation).all()
    
    total = len(quotations)
    accepted = len([q for q in quotations if q.status == "CONVERTED_TO_INVOICE"])
    rejected = len([q for q in quotations if q.status == "REJECTED"])
    acceptance_rate = (accepted / total * 100) if total > 0 else 0
    
    return QuotationAcceptanceRateOut(
        total_quotations=total,
        accepted_quotations=accepted,
        rejected_quotations=rejected,
        acceptance_rate=acceptance_rate,
        average_time_to_decision=None  # TODO: Calculate
    )


@router.get("/reports/invoice-ageing", response_model=InvoiceAgeingReportOut)
def get_invoice_ageing_report(
    db: Session = Depends(get_db),
    current_user: User = Depends(has_role(["Partner", "Manager", "Admin"]))
):
    """Get invoice ageing analysis (aged debt report)"""
    invoices = db.query(Invoice).filter(Invoice.amount_due > 0).all()
    
    today = date.today()
    current = 0.0  # 0-30 days
    thirty_to_sixty = 0.0  # 31-60 days
    sixty_to_ninety = 0.0  # 61-90 days
    over_ninety = 0.0  # 90+ days
    
    for invoice in invoices:
        days_outstanding = (today - invoice.invoice_date).days
        
        if days_outstanding <= 30:
            current += invoice.amount_due
        elif days_outstanding <= 60:
            thirty_to_sixty += invoice.amount_due
        elif days_outstanding <= 90:
            sixty_to_ninety += invoice.amount_due
        else:
            over_ninety += invoice.amount_due
    
    total_outstanding = current + thirty_to_sixty + sixty_to_ninety + over_ninety
    
    return InvoiceAgeingReportOut(
        current=current,
        thirty_to_sixty=thirty_to_sixty,
        sixty_to_ninety=sixty_to_ninety,
        over_ninety=over_ninety,
        total_outstanding=total_outstanding
    )
