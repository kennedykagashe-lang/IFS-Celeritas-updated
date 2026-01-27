"""
Tender Application Management - FastAPI Router
Tracks tender applications, costs, documents, and links with cash payment system
"""

from fastapi import APIRouter, Depends, HTTPException, Query, Body
from sqlalchemy.orm import Session
from sqlalchemy import and_, or_, func
from datetime import datetime, date
from typing import List, Optional

from database import get_db
from models import (
    User, Client, TenderApplication, TenderCost, TenderDocument, 
    TenderTeamMember, Engagement, PettyCashPayment, CashReceipt
)
from schemas import (
    TenderApplicationCreate, TenderApplicationUpdate, TenderApplicationOut,
    TenderCostCreate, TenderCostUpdate, TenderCostOut,
    TenderDocumentCreate, TenderDocumentOut,
    TenderApplicationSummaryOut
)
from security import has_role

router = APIRouter()


# ============================================================================
# TENDER APPLICATION MANAGEMENT
# ============================================================================

@router.post("/tender-applications", response_model=TenderApplicationOut, tags=["Tender Management"])
def create_tender_application(
    tender_data: TenderApplicationCreate = Body(...),
    db: Session = Depends(get_db),
    current_user: User = Depends(has_role(["Partner", "Manager", "Senior Associate"]))
):
    """
    Create a new tender application record.
    Records tender details before documents are dispatched.
    
    Parameters:
    - tender_name: Name of the tender/RFP
    - tender_category: AUDIT, TAX, HR_SERVICES, ACCOUNTING, ADVISORY, OTHER
    - tender_deadline: Submission deadline date
    - prepared_by_user_id: User who is preparing the tender
    - submission_date: When tender will be/was submitted
    
    Returns:
    - Created TenderApplication with auto-generated tender_code
    """
    # Generate tender code: T2025-001, T2025-002, etc.
    current_year = datetime.now().year
    last_tender = db.query(TenderApplication).filter(
        TenderApplication.tender_code.contains(f"T{current_year}")
    ).order_by(TenderApplication.id.desc()).first()
    
    if last_tender:
        # Extract number and increment
        last_number = int(last_tender.tender_code.split("-")[1])
        new_number = last_number + 1
    else:
        new_number = 1
    
    tender_code = f"T{current_year}-{str(new_number).zfill(3)}"
    
    # Create tender application
    tender = TenderApplication(
        tender_code=tender_code,
        tender_name=tender_data.tender_name,
        client_id=tender_data.client_id,
        tender_description=tender_data.tender_description,
        tender_category=tender_data.tender_category,
        tender_source=tender_data.tender_source,
        tender_issued_date=tender_data.tender_issued_date,
        tender_deadline=tender_data.tender_deadline,
        prepared_by_user_id=tender_data.prepared_by_user_id,
        submission_date=tender_data.submission_date,
        status="DRAFT",
        created_by_user_id=current_user.id
    )
    
    db.add(tender)
    db.commit()
    db.refresh(tender)
    
    return tender


@router.get("/tender-applications/{tender_id}", response_model=TenderApplicationOut, tags=["Tender Management"])
def get_tender_application(
    tender_id: int,
    db: Session = Depends(get_db),
    current_user: User = Depends(has_role(["Admin", "Partner", "Manager", "Senior Associate"]))
):
    """
    Get details of a specific tender application including costs and documents.
    """
    tender = db.query(TenderApplication).filter(TenderApplication.id == tender_id).first()
    
    if not tender:
        raise HTTPException(status_code=404, detail="Tender application not found")
    
    return tender


@router.get("/tender-applications", response_model=List[TenderApplicationOut], tags=["Tender Management"])
def list_tender_applications(
    status: Optional[str] = Query(None, description="Filter by status: DRAFT, SUBMITTED, CLOSED"),
    outcome: Optional[str] = Query(None, description="Filter by outcome: PENDING, WON, LOST, WITHDRAWN"),
    category: Optional[str] = Query(None, description="Filter by category: AUDIT, TAX, HR_SERVICES, ACCOUNTING, ADVISORY"),
    skip: int = Query(0, ge=0),
    limit: int = Query(10, ge=1, le=100),
    db: Session = Depends(get_db),
    current_user: User = Depends(has_role(["Admin", "Partner", "Manager", "Senior Associate"]))
):
    """
    List all tender applications with optional filtering.
    """
    query = db.query(TenderApplication)
    
    if status:
        query = query.filter(TenderApplication.status == status)
    
    if outcome:
        query = query.filter(TenderApplication.outcome == outcome)
    
    if category:
        query = query.filter(TenderApplication.tender_category == category)
    
    tenders = query.order_by(TenderApplication.created_at.desc()).offset(skip).limit(limit).all()
    
    return tenders


@router.put("/tender-applications/{tender_id}", response_model=TenderApplicationOut, tags=["Tender Management"])
def update_tender_application(
    tender_id: int,
    tender_update: TenderApplicationUpdate = Body(...),
    db: Session = Depends(get_db),
    current_user: User = Depends(has_role(["Partner", "Manager", "Senior Associate"]))
):
    """
    Update tender application details.
    Can only update before tender is submitted.
    """
    tender = db.query(TenderApplication).filter(TenderApplication.id == tender_id).first()
    
    if not tender:
        raise HTTPException(status_code=404, detail="Tender application not found")
    
    # Can only edit if in DRAFT status
    if tender.status != "DRAFT":
        raise HTTPException(status_code=400, detail="Cannot edit tender after submission")
    
    # Update fields
    if tender_update.tender_name:
        tender.tender_name = tender_update.tender_name
    
    if tender_update.tender_description:
        tender.tender_description = tender_update.tender_description
    
    if tender_update.tender_deadline:
        tender.tender_deadline = tender_update.tender_deadline
    
    if tender_update.submission_date:
        tender.submission_date = tender_update.submission_date
    
    tender.updated_at = datetime.utcnow()
    tender.updated_by_user_id = current_user.id
    
    db.commit()
    db.refresh(tender)
    
    return tender


@router.post("/tender-applications/{tender_id}/submit", response_model=TenderApplicationOut, tags=["Tender Management"])
def submit_tender_application(
    tender_id: int,
    submitted_by_user_id: int = Body(...),
    db: Session = Depends(get_db),
    current_user: User = Depends(has_role(["Partner", "Manager"]))
):
    """
    Mark tender as SUBMITTED.
    Records the submission date and person who submitted.
    """
    tender = db.query(TenderApplication).filter(TenderApplication.id == tender_id).first()
    
    if not tender:
        raise HTTPException(status_code=404, detail="Tender application not found")
    
    if tender.status != "DRAFT":
        raise HTTPException(status_code=400, detail="Tender can only be submitted from DRAFT status")
    
    tender.status = "SUBMITTED"
    tender.submission_date = date.today()
    tender.submitted_by_user_id = submitted_by_user_id
    tender.updated_at = datetime.utcnow()
    tender.updated_by_user_id = current_user.id
    
    db.commit()
    db.refresh(tender)
    
    return tender


@router.post("/tender-applications/{tender_id}/record-outcome", response_model=TenderApplicationOut, tags=["Tender Management"])
def record_tender_outcome(
    tender_id: int,
    outcome: str = Body(..., description="WON, LOST, WITHDRAWN, REJECTED, SHORTLISTED"),
    outcome_date: date = Body(...),
    outcome_notes: Optional[str] = Body(None),
    engagement_id: Optional[str] = Body(None, description="If tender WON, link to created engagement"),
    db: Session = Depends(get_db),
    current_user: User = Depends(has_role(["Partner", "Manager"]))
):
    """
    Record tender outcome (Won/Lost/Withdrawn/etc).
    If tender won, can link to the engagement created from this tender.
    """
    tender = db.query(TenderApplication).filter(TenderApplication.id == tender_id).first()
    
    if not tender:
        raise HTTPException(status_code=404, detail="Tender application not found")
    
    # Validate outcome
    valid_outcomes = ["PENDING", "WON", "LOST", "WITHDRAWN", "REJECTED", "SHORTLISTED"]
    if outcome not in valid_outcomes:
        raise HTTPException(status_code=400, detail=f"Invalid outcome. Must be one of: {valid_outcomes}")
    
    # If WON, verify engagement exists
    if outcome == "WON" and engagement_id:
        engagement = db.query(Engagement).filter(Engagement.id == engagement_id).first()
        if not engagement:
            raise HTTPException(status_code=404, detail="Engagement not found")
        tender.engagement_id = engagement_id
    
    tender.outcome = outcome
    tender.outcome_date = outcome_date
    tender.outcome_notes = outcome_notes
    tender.updated_at = datetime.utcnow()
    tender.updated_by_user_id = current_user.id
    
    db.commit()
    db.refresh(tender)
    
    return tender


@router.post("/tender-applications/{tender_id}/close", response_model=TenderApplicationOut, tags=["Tender Management"])
def close_tender_application(
    tender_id: int,
    closure_notes: Optional[str] = Body(None),
    db: Session = Depends(get_db),
    current_user: User = Depends(has_role(["Partner", "Manager"]))
):
    """
    Close a tender application.
    Cannot be reopened after closure.
    """
    tender = db.query(TenderApplication).filter(TenderApplication.id == tender_id).first()
    
    if not tender:
        raise HTTPException(status_code=404, detail="Tender application not found")
    
    if tender.status == "CLOSED":
        raise HTTPException(status_code=400, detail="Tender is already closed")
    
    tender.status = "CLOSED"
    tender.closure_date = datetime.utcnow()
    tender.closure_notes = closure_notes
    tender.updated_at = datetime.utcnow()
    tender.updated_by_user_id = current_user.id
    
    db.commit()
    db.refresh(tender)
    
    return tender


# ============================================================================
# TENDER COSTS - RECORD COSTS & LINK WITH PAYMENT VOUCHERS
# ============================================================================

@router.post("/tender-applications/{tender_id}/costs", response_model=TenderCostOut, tags=["Tender Costs"])
def add_tender_cost(
    tender_id: int,
    cost_data: TenderCostCreate = Body(...),
    db: Session = Depends(get_db),
    current_user: User = Depends(has_role(["Partner", "Manager", "Senior Associate"]))
):
    """
    Record a cost associated with tender solicitation/facilitation.
    Links cost with payment voucher, cash receipt, or petty cash payment.
    
    Parameters:
    - cost_description: What the cost is for (e.g., "Travel for site visit")
    - cost_category: TRAVEL, PRINTING, CONSULTATION, ADVERTISING, SOFTWARE, LEGAL, OTHER
    - amount: Cost amount
    - payment_voucher_number: Link to payment voucher (if paid by PV)
    - cash_receipt_number: Link to cash receipt (if received payment)
    - petty_cash_pv_number: Link to petty cash (if paid from petty cash)
    - supplier_name: Supplier/vendor name if applicable
    - cost_date: When cost was incurred
    """
    tender = db.query(TenderApplication).filter(TenderApplication.id == tender_id).first()
    
    if not tender:
        raise HTTPException(status_code=404, detail="Tender application not found")
    
    # Validate payment linking - at least one should be provided
    if not any([cost_data.payment_voucher_number, cost_data.cash_receipt_number, cost_data.petty_cash_pv_number]):
        # Payment can be recorded later, so this is optional
        pass
    
    # Create cost record
    cost = TenderCost(
        tender_id=tender_id,
        cost_description=cost_data.cost_description,
        cost_category=cost_data.cost_category,
        amount=cost_data.amount,
        currency=cost_data.currency,
        payment_voucher_number=cost_data.payment_voucher_number,
        cash_receipt_number=cost_data.cash_receipt_number,
        petty_cash_pv_number=cost_data.petty_cash_pv_number,
        supplier_name=cost_data.supplier_name,
        vendor_invoice_number=cost_data.vendor_invoice_number,
        cost_date=cost_data.cost_date,
        recorded_by_user_id=current_user.id
    )
    
    db.add(cost)
    
    # Update tender's total costs
    tender.total_tender_costs = db.query(func.sum(TenderCost.amount)).filter(
        TenderCost.tender_id == tender_id
    ).scalar() or 0
    tender.total_tender_costs += cost_data.amount
    
    db.commit()
    db.refresh(cost)
    
    return cost


@router.get("/tender-applications/{tender_id}/costs", response_model=List[TenderCostOut], tags=["Tender Costs"])
def list_tender_costs(
    tender_id: int,
    category: Optional[str] = Query(None),
    db: Session = Depends(get_db),
    current_user: User = Depends(has_role(["Admin", "Partner", "Manager", "Senior Associate"]))
):
    """
    List all costs for a tender application.
    Can filter by cost category.
    """
    tender = db.query(TenderApplication).filter(TenderApplication.id == tender_id).first()
    
    if not tender:
        raise HTTPException(status_code=404, detail="Tender application not found")
    
    query = db.query(TenderCost).filter(TenderCost.tender_id == tender_id)
    
    if category:
        query = query.filter(TenderCost.cost_category == category)
    
    costs = query.order_by(TenderCost.cost_date.desc()).all()
    
    return costs


@router.put("/tender-costs/{cost_id}", response_model=TenderCostOut, tags=["Tender Costs"])
def update_tender_cost(
    cost_id: int,
    cost_update: TenderCostUpdate = Body(...),
    db: Session = Depends(get_db),
    current_user: User = Depends(has_role(["Partner", "Manager", "Senior Associate"]))
):
    """
    Update a tender cost record.
    Can update payment voucher link, payment status, and other details.
    """
    cost = db.query(TenderCost).filter(TenderCost.id == cost_id).first()
    
    if not cost:
        raise HTTPException(status_code=404, detail="Tender cost not found")
    
    # Update fields
    if cost_update.payment_voucher_number:
        cost.payment_voucher_number = cost_update.payment_voucher_number
    
    if cost_update.is_paid is not None:
        cost.is_paid = cost_update.is_paid
    
    if cost_update.payment_date:
        cost.payment_date = cost_update.payment_date
    
    if cost_update.payment_method:
        cost.payment_method = cost_update.payment_method
    
    if cost_update.notes:
        cost.notes = cost_update.notes
    
    db.commit()
    db.refresh(cost)
    
    return cost


@router.delete("/tender-costs/{cost_id}", tags=["Tender Costs"])
def delete_tender_cost(
    cost_id: int,
    db: Session = Depends(get_db),
    current_user: User = Depends(has_role(["Partner", "Manager"]))
):
    """
    Delete a tender cost record.
    Updates the tender's total cost accordingly.
    """
    cost = db.query(TenderCost).filter(TenderCost.id == cost_id).first()
    
    if not cost:
        raise HTTPException(status_code=404, detail="Tender cost not found")
    
    tender_id = cost.tender_id
    cost_amount = cost.amount
    
    db.delete(cost)
    
    # Recalculate tender's total costs
    tender = db.query(TenderApplication).filter(TenderApplication.id == tender_id).first()
    if tender:
        tender.total_tender_costs = db.query(func.sum(TenderCost.amount)).filter(
            TenderCost.tender_id == tender_id
        ).scalar() or 0
    
    db.commit()
    
    return {"message": "Tender cost deleted successfully"}


@router.post("/tender-costs/{cost_id}/link-payment-voucher", response_model=TenderCostOut, tags=["Tender Costs"])
def link_payment_voucher(
    cost_id: int,
    payment_voucher_number: str = Body(...),
    payment_method: Optional[str] = Body(None),
    payment_date: Optional[date] = Body(None),
    db: Session = Depends(get_db),
    current_user: User = Depends(has_role(["Partner", "Manager", "Senior Associate"]))
):
    """
    Link a tender cost with a payment voucher.
    Records that the cost has been paid.
    """
    cost = db.query(TenderCost).filter(TenderCost.id == cost_id).first()
    
    if not cost:
        raise HTTPException(status_code=404, detail="Tender cost not found")
    
    cost.payment_voucher_number = payment_voucher_number
    cost.is_paid = True
    if payment_method:
        cost.payment_method = payment_method
    if payment_date:
        cost.payment_date = payment_date
    else:
        cost.payment_date = date.today()
    
    db.commit()
    db.refresh(cost)
    
    return cost


@router.post("/tender-costs/{cost_id}/link-petty-cash", response_model=TenderCostOut, tags=["Tender Costs"])
def link_petty_cash(
    cost_id: int,
    pv_number: str = Body(...),
    db: Session = Depends(get_db),
    current_user: User = Depends(has_role(["Partner", "Manager", "Senior Associate"]))
):
    """
    Link a tender cost with a petty cash payment.
    """
    cost = db.query(TenderCost).filter(TenderCost.id == cost_id).first()
    
    if not cost:
        raise HTTPException(status_code=404, detail="Tender cost not found")
    
    cost.petty_cash_pv_number = pv_number
    cost.is_paid = True
    cost.payment_method = "PETTY_CASH"
    cost.payment_date = date.today()
    
    db.commit()
    db.refresh(cost)
    
    return cost


# ============================================================================
# TENDER DOCUMENTS
# ============================================================================

@router.post("/tender-applications/{tender_id}/documents", response_model=TenderDocumentOut, tags=["Tender Documents"])
def upload_tender_document(
    tender_id: int,
    document_data: TenderDocumentCreate = Body(...),
    db: Session = Depends(get_db),
    current_user: User = Depends(has_role(["Partner", "Manager", "Senior Associate"]))
):
    """
    Upload/record a tender document (RFP, proposal, submission, etc).
    """
    tender = db.query(TenderApplication).filter(TenderApplication.id == tender_id).first()
    
    if not tender:
        raise HTTPException(status_code=404, detail="Tender application not found")
    
    document = TenderDocument(
        tender_id=tender_id,
        document_name=document_data.document_name,
        document_type=document_data.document_type,
        file_path=document_data.file_path,
        is_required=document_data.is_required,
        uploaded_by_user_id=current_user.id
    )
    
    db.add(document)
    db.commit()
    db.refresh(document)
    
    return document


@router.get("/tender-applications/{tender_id}/documents", response_model=List[TenderDocumentOut], tags=["Tender Documents"])
def list_tender_documents(
    tender_id: int,
    document_type: Optional[str] = Query(None),
    db: Session = Depends(get_db),
    current_user: User = Depends(has_role(["Admin", "Partner", "Manager", "Senior Associate"]))
):
    """
    List all documents for a tender application.
    """
    tender = db.query(TenderApplication).filter(TenderApplication.id == tender_id).first()
    
    if not tender:
        raise HTTPException(status_code=404, detail="Tender application not found")
    
    query = db.query(TenderDocument).filter(TenderDocument.tender_id == tender_id)
    
    if document_type:
        query = query.filter(TenderDocument.document_type == document_type)
    
    documents = query.order_by(TenderDocument.uploaded_date.desc()).all()
    
    return documents


@router.post("/tender-documents/{document_id}/mark-submitted", response_model=TenderDocumentOut, tags=["Tender Documents"])
def mark_document_submitted(
    document_id: int,
    db: Session = Depends(get_db),
    current_user: User = Depends(has_role(["Partner", "Manager", "Senior Associate"]))
):
    """
    Mark a tender document as submitted with the tender.
    """
    document = db.query(TenderDocument).filter(TenderDocument.id == document_id).first()
    
    if not document:
        raise HTTPException(status_code=404, detail="Document not found")
    
    document.submission_status = "SUBMITTED"
    document.submitted_date = datetime.utcnow()
    
    db.commit()
    db.refresh(document)
    
    return document


# ============================================================================
# TENDER ANALYTICS & REPORTING
# ============================================================================

@router.get("/tender-applications/{tender_id}/summary", response_model=TenderApplicationSummaryOut, tags=["Tender Analytics"])
def get_tender_summary(
    tender_id: int,
    db: Session = Depends(get_db),
    current_user: User = Depends(has_role(["Admin", "Partner", "Manager", "Senior Associate"]))
):
    """
    Get comprehensive summary of a tender including:
    - Basic details and status
    - Total costs and cost breakdown
    - Document status
    - Outcome information
    """
    tender = db.query(TenderApplication).filter(TenderApplication.id == tender_id).first()
    
    if not tender:
        raise HTTPException(status_code=404, detail="Tender application not found")
    
    # Get costs
    costs = db.query(TenderCost).filter(TenderCost.tender_id == tender_id).all()
    total_costs = sum(c.amount for c in costs)
    
    # Cost breakdown by category
    cost_breakdown = {}
    for cost in costs:
        if cost.cost_category not in cost_breakdown:
            cost_breakdown[cost.cost_category] = 0
        cost_breakdown[cost.cost_category] += cost.amount
    
    # Get documents
    documents = db.query(TenderDocument).filter(TenderDocument.tender_id == tender_id).all()
    
    # Get team members
    team_members = db.query(TenderTeamMember).filter(TenderTeamMember.tender_id == tender_id).all()
    
    return {
        "tender_id": tender.id,
        "tender_code": tender.tender_code,
        "tender_name": tender.tender_name,
        "status": tender.status,
        "outcome": tender.outcome,
        "tender_deadline": tender.tender_deadline,
        "submission_date": tender.submission_date,
        "prepared_by": tender.prepared_by.email if tender.prepared_by else None,
        "total_costs": total_costs,
        "total_costs_paid": sum(c.amount for c in costs if c.is_paid),
        "cost_breakdown": cost_breakdown,
        "document_count": len(documents),
        "team_members_count": len(team_members),
        "outcome_date": tender.outcome_date,
        "outcome_notes": tender.outcome_notes,
        "created_at": tender.created_at
    }


@router.get("/tender-applications/category/{category}/analytics", tags=["Tender Analytics"])
def get_category_analytics(
    category: str,
    db: Session = Depends(get_db),
    current_user: User = Depends(has_role(["Admin", "Partner", "Manager"]))
):
    """
    Get analytics for tenders by category.
    Shows win rate, total costs, and other metrics.
    """
    tenders = db.query(TenderApplication).filter(
        TenderApplication.tender_category == category
    ).all()
    
    if not tenders:
        return {
            "category": category,
            "total_tenders": 0,
            "won_count": 0,
            "lost_count": 0,
            "win_rate": 0.0,
            "total_costs": 0.0
        }
    
    won_count = len([t for t in tenders if t.outcome == "WON"])
    lost_count = len([t for t in tenders if t.outcome == "LOST"])
    total_count = len(tenders)
    win_rate = (won_count / total_count * 100) if total_count > 0 else 0
    
    # Get total costs
    total_costs = db.query(func.sum(TenderCost.amount)).join(
        TenderApplication, TenderCost.tender_id == TenderApplication.id
    ).filter(TenderApplication.tender_category == category).scalar() or 0
    
    return {
        "category": category,
        "total_tenders": total_count,
        "won_count": won_count,
        "lost_count": lost_count,
        "pending_count": len([t for t in tenders if t.outcome == "PENDING"]),
        "win_rate": round(win_rate, 2),
        "total_costs": total_costs,
        "average_cost_per_tender": round(total_costs / total_count, 2) if total_count > 0 else 0
    }


@router.get("/tender-applications/overall-analytics", tags=["Tender Analytics"])
def get_overall_analytics(
    db: Session = Depends(get_db),
    current_user: User = Depends(has_role(["Admin", "Partner", "Manager"]))
):
    """
    Get overall tender analytics across all categories.
    """
    tenders = db.query(TenderApplication).all()
    
    if not tenders:
        return {
            "total_tenders": 0,
            "by_status": {},
            "by_outcome": {},
            "total_costs": 0.0,
            "win_rate": 0.0
        }
    
    # Status breakdown
    status_breakdown = {}
    for tender in tenders:
        if tender.status not in status_breakdown:
            status_breakdown[tender.status] = 0
        status_breakdown[tender.status] += 1
    
    # Outcome breakdown
    outcome_breakdown = {}
    for tender in tenders:
        if tender.outcome not in outcome_breakdown:
            outcome_breakdown[tender.outcome] = 0
        outcome_breakdown[tender.outcome] += 1
    
    # Win rate
    won_count = len([t for t in tenders if t.outcome == "WON"])
    decided_count = len([t for t in tenders if t.outcome in ["WON", "LOST", "REJECTED"]])
    win_rate = (won_count / decided_count * 100) if decided_count > 0 else 0
    
    # Total costs
    total_costs = db.query(func.sum(TenderCost.amount)).scalar() or 0
    
    return {
        "total_tenders": len(tenders),
        "by_status": status_breakdown,
        "by_outcome": outcome_breakdown,
        "total_costs": total_costs,
        "average_cost_per_tender": round(total_costs / len(tenders), 2) if tenders else 0,
        "win_rate": round(win_rate, 2),
        "pending_tenders": len([t for t in tenders if t.outcome == "PENDING"]),
        "won_tenders": won_count
    }
