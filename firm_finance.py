# api/firm_finance.py - Financial Tracking and Margin Analysis
from fastapi import APIRouter, Depends, HTTPException, status 
from sqlalchemy.orm import Session
from sqlalchemy import func
from typing import List

# Absolute imports
from database import get_db
from models import Engagement, EngagementCost, Invoice, TimeEntry, Client
from schemas import EngagementCostCreate, EngagementCostOut, InvoiceMarginReport, ClientCreate, ClientOut
from security import User, has_role
from utils import generate_client_code, generate_engagement_code # Import utility for codes

router = APIRouter()

# --- Cost Tracking ---

@router.post("/costs", response_model=EngagementCostOut, status_code=status.HTTP_201_CREATED)
def log_engagement_cost(
    cost_data: EngagementCostCreate,
    db: Session = Depends(get_db),
    current_user: User = Depends(has_role(["Admin", "Partner", "Manager"]))
):
    """
    POST /api/v1/finance/costs - Log a direct non-labor cost against an engagement.
    This cost contributes to the engagement's overall cost base.
    """
    engagement = db.query(Engagement).filter(Engagement.id == cost_data.engagement_id).first()
    if not engagement:
        raise HTTPException(status_code=404, detail="Engagement not found.")
        
    db_cost = EngagementCost(**cost_data.model_dump())
    db.add(db_cost)
    db.commit()
    db.refresh(db_cost)
    return db_cost

# --- Margin Calculation and Reporting ---

@router.get("/invoices/{invoice_id}/margin", response_model=InvoiceMarginReport)
def calculate_invoice_margin(
    invoice_id: int,
    db: Session = Depends(get_db),
    current_user: User = Depends(has_role(["Admin", "Partner"]))
):
    """
    GET /api/v1/finance/invoices/{id}/margin - Calculates the gross margin for a specific invoice.
    This provides the basis for tracking realization and profitability.
    """
    # 1. Fetch Invoice
    invoice = db.query(Invoice).filter(Invoice.id == invoice_id).first()
    if not invoice:
        raise HTTPException(status_code=404, detail="Invoice not found.")
        
    engagement_id = invoice.engagement_id
    total_billed = invoice.total_billed_amount
    
    # 2. Calculate Non-Labor Costs (EngagementCost)
    non_labor_costs_sum = db.query(func.sum(EngagementCost.amount)).filter(
        EngagementCost.engagement_id == engagement_id,
        EngagementCost.incurred_date <= invoice.invoice_date
    ).scalar() or 0.0

    # 3. Calculate Labor Costs (TimeEntry)
    # Labor Cost = Sum(TimeEntry.hours * Standard_Hourly_Cost_Rate)
    STANDARD_INTERNAL_COST_RATE = 50.0 # Assumed flat rate for simulation
    
    labor_hours_sum = db.query(func.sum(TimeEntry.hours)).filter(
        TimeEntry.engagement_id == engagement_id,
        TimeEntry.date <= invoice.invoice_date,
        TimeEntry.is_approved == True # Only count approved hours as cost
    ).scalar() or 0.0
    
    total_cost_labor = labor_hours_sum * STANDARD_INTERNAL_COST_RATE
    
    # 4. Final Margin Calculation
    total_cost = total_cost_labor + non_labor_costs_sum
    gross_margin = total_billed - total_cost
    margin_percentage = (gross_margin / total_billed) * 100 if total_billed else 0.0
    
    return InvoiceMarginReport(
        invoice_id=invoice_id,
        engagement_id=engagement_id,
        total_billed=round(total_billed, 2),
        total_cost_labor=round(total_cost_labor, 2),
        total_cost_non_labor=round(non_labor_costs_sum, 2),
        total_cost=round(total_cost, 2),
        gross_margin=round(gross_margin, 2),
        margin_percentage=round(margin_percentage, 2)
    )

# --- Invoice Mocking Endpoint (To allow testing margin calculation) ---
@router.post("/invoices", status_code=status.HTTP_201_CREATED)
def create_invoice_mock(
    engagement_id: str,
    total_billed: float,
    db: Session = Depends(get_db),
    current_user: User = Depends(has_role(["Partner", "Manager"]))
):
    """
    MOCK: Creates a dummy invoice for testing margin calculation.
    """
    engagement = db.query(Engagement).filter(Engagement.id == engagement_id).first()
    if not engagement:
        raise HTTPException(status_code=404, detail="Engagement not found.")
        
    invoice = Invoice(
        engagement_id=engagement_id,
        total_billed_amount=total_billed,
        status="Sent"
    )
    db.add(invoice)
    db.commit()
    db.refresh(invoice)
    return {"message": "Invoice created for testing.", "invoice_id": invoice.id}