# api/reporting.py - Data Analytics and Strategic Reporting Module
from datetime import datetime, timedelta
from typing import List, Dict, Any
from fastapi import APIRouter, Depends, HTTPException, status, Query
from sqlalchemy.orm import Session 
from sqlalchemy import func, cast, Date

# Absolute imports
from database import get_db
from models import Engagement, TimeEntry, Invoice, Lead, User, ClientRiskReview, QualityIncident
from security import User as CurrentUser, has_role
from config import settings

router = APIRouter()

# --- 1. FIRM FINANCIAL DASHBOARD (Gross Revenue Analysis, Module 3) ---

@router.get("/financial_summary")
def get_firm_financial_summary(
    db: Session = Depends(get_db),
    current_user: CurrentUser = Depends(has_role(["Admin", "Partner"]))
) -> Dict[str, Any]:
    """
    GET /api/v1/reporting/financial_summary - Provides a high-level summary of firm financial health.
    """
    # Sum of all billed amounts (Realized Revenue)
    total_billed = db.query(func.sum(Invoice.total_billed_amount)).scalar() or 0.0
    
    # Total recorded labor cost (Budgeted Cost Rate * Time Entries)
    # This requires joining TimeEntry with User to get the cost rate.
    total_labor_cost_query = db.query(func.sum(TimeEntry.hours * User.internal_cost_rate)).join(User, User.id == TimeEntry.user_id).scalar()
    total_labor_cost = total_labor_cost_query or 0.0
    
    # Total billed hours (Volume)
    total_hours = db.query(func.sum(TimeEntry.hours)).scalar() or 0.0
    
    gross_margin = total_billed - total_labor_cost
    
    return {
        "report_date": datetime.now().isoformat(),
        "total_revenue_billed": round(total_billed, 2),
        "total_labor_cost": round(total_labor_cost, 2),
        "gross_margin": round(gross_margin, 2),
        "gross_margin_percentage": round((gross_margin / total_billed) * 100, 2) if total_billed else 0.0,
        "average_realized_rate": round(total_billed / total_hours, 2) if total_hours else 0.0
    }

# --- 2. QUALITY & RISK KPI (ISQM 1: Monitoring) ---

@router.get("/quality_risk_kpi")
def get_quality_risk_kpi(
    db: Session = Depends(get_db),
    current_user: CurrentUser = Depends(has_role(["Admin", "Partner"]))
) -> Dict[str, Any]:
    """
    GET /api/v1/reporting/quality_risk_kpi - Tracks key quality and compliance metrics.
    """
    # Count of High-Risk Clients (Risk score > 4.0, assuming a 5-point scale)
    high_risk_clients = db.query(func.count(func.distinct(ClientRiskReview.client_id))).filter(
        ClientRiskReview.risk_score >= 4.0
    ).scalar() or 0
    
    # Count of Open Quality Incidents
    open_incidents = db.query(func.count(QualityIncident.id)).filter(
        QualityIncident.status != "Closed/Remediated"
    ).scalar()
    
    # Count of Overdue Engagements (Simulated logic)
    overdue_engagements = db.query(func.count(Engagement.id)).filter(
        Engagement.status.notin_(["Completed", "E-Filed/Complete", "Closed - *"]),
        Engagement.end_date < datetime.now()
    ).scalar() or 0
    
    return {
        "high_risk_clients_count": high_risk_clients,
        "open_quality_incidents": open_incidents,
        "overdue_engagements_count": overdue_engagements,
        "last_updated": datetime.now().isoformat()
    }

# --- 3. SALES CONVERSION FUNNEL (Marketing and Selling Plan) ---

@router.get("/sales_conversion_funnel")
def get_sales_conversion_funnel(
    db: Session = Depends(get_db),
    current_user: CurrentUser = Depends(has_role(["Admin", "Partner", "Manager"]))
) -> Dict[str, Any]:
    """
    GET /api/v1/reporting/sales_conversion_funnel - Analyzes leads by stage to monitor pipeline health.
    """
    # Group leads by their current stage
    funnel_data = db.query(
        Lead.current_stage,
        func.count(Lead.id).label('count'),
        func.sum(Lead.estimated_fee).label('value')
    ).group_by(Lead.current_stage).all()
    
    # Format the results
    result = {
        "stages": {},
        "total_leads": sum(d.count for d in funnel_data),
        "total_pipeline_value": round(sum(d.value for d in funnel_data if d.value is not None), 2)
    }
    
    for stage, count, value in funnel_data:
        result["stages"][stage] = {
            "count": count,
            "value": round(value, 2) if value else 0.0
        }
        
    # Calculate key conversion metrics
    won_count = result["stages"].get("Won", {}).get("count", 0)
    proposal_count = result["stages"].get("Proposal", {}).get("count", 0)
    
    result["proposal_to_win_rate"] = round((won_count / proposal_count) * 100, 2) if proposal_count > 0 else 0.0
    
    return result