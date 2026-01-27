# api/audit_checklist.py - AI-Powered Audit & IFRS Closure Checklist Module
"""
Comprehensive AI-powered checklist system for audit closure and IFRS compliance.
Features automated risk assessment, procedural guidance, and intelligent recommendations.
"""

from datetime import datetime, date, timedelta
from typing import List, Optional, Dict, Any
from fastapi import APIRouter, Depends, HTTPException, status, Query
from sqlalchemy.orm import Session
from sqlalchemy import func, and_, or_
from pydantic import BaseModel, Field
from enum import Enum
import uuid
import json

# Absolute imports
from database import get_db
from models import (
    User, Client, Engagement, 
    AuditClosureChecklist, AuditChecklistItem, 
    AIAuditInsight, IFRSComplianceMatrix
)
from security import User as CurrentUser, has_role
from config import settings

router = APIRouter()


# =============================================================================
# ENUMS AND CONSTANTS
# =============================================================================

class ChecklistType(str, Enum):
    """Types of audit checklists"""
    IFRS_COMPLIANCE = "IFRS_COMPLIANCE"
    AUDIT_CLOSURE = "AUDIT_CLOSURE"
    COMBINED = "COMBINED"
    YEAR_END = "YEAR_END"
    INTERIM = "INTERIM"

class ReportingFramework(str, Enum):
    """Reporting frameworks"""
    IFRS_FULL = "IFRS_FULL"
    IFRS_SME = "IFRS_SME"
    LOCAL_GAAP = "LOCAL_GAAP"
    US_GAAP = "US_GAAP"

class ChecklistStatus(str, Enum):
    """Checklist completion status"""
    IN_PROGRESS = "IN_PROGRESS"
    REVIEW = "REVIEW"
    COMPLETED = "COMPLETED"
    APPROVED = "APPROVED"

class Priority(str, Enum):
    """Priority levels"""
    HIGH = "HIGH"
    MEDIUM = "MEDIUM"
    LOW = "LOW"

# AI-powered checklist templates
IFRS_CHECKLIST_ITEMS = [
    # Revenue Recognition (IFRS 15)
    {
        "item_code": "IFRS15.1",
        "category": "REVENUE",
        "ifrs_standard": "IFRS 15",
        "description": "Identify performance obligations in customer contracts",
        "ai_guidance": "AI analyzes contract terms to identify distinct goods/services. Review customer contracts for multiple element arrangements.",
        "priority": "HIGH",
        "estimated_hours": 8.0
    },
    {
        "item_code": "IFRS15.2", 
        "category": "REVENUE",
        "ifrs_standard": "IFRS 15",
        "description": "Determine transaction price and variable consideration",
        "ai_guidance": "AI reviews pricing terms, discounts, rebates, and incentives to calculate transaction price. Consider constraints on variable consideration.",
        "priority": "HIGH",
        "estimated_hours": 6.0
    },
    
    # Leases (IFRS 16)
    {
        "item_code": "IFRS16.1",
        "category": "LEASES",
        "ifrs_standard": "IFRS 16", 
        "description": "Identify lease arrangements and right-of-use assets",
        "ai_guidance": "AI scans agreements to identify lease vs service contracts. Calculate initial measurement of lease liability and ROU asset.",
        "priority": "HIGH",
        "estimated_hours": 10.0
    },
    
    # Financial Instruments (IFRS 9)
    {
        "item_code": "IFRS9.1",
        "category": "FINANCIAL_INSTRUMENTS",
        "ifrs_standard": "IFRS 9",
        "description": "Classify financial assets and apply appropriate measurement",
        "ai_guidance": "AI evaluates business model and contractual cash flow characteristics to determine classification (amortized cost, FVOCI, FVTPL).",
        "priority": "HIGH", 
        "estimated_hours": 12.0
    },
    {
        "item_code": "IFRS9.2",
        "category": "FINANCIAL_INSTRUMENTS", 
        "ifrs_standard": "IFRS 9",
        "description": "Calculate expected credit losses (ECL) for financial assets",
        "ai_guidance": "AI applies ECL model based on credit risk assessment. Consider forward-looking information and macroeconomic factors.",
        "priority": "HIGH",
        "estimated_hours": 15.0
    },
    
    # Provisions and Contingencies (IAS 37)
    {
        "item_code": "IAS37.1",
        "category": "PROVISIONS",
        "ifrs_standard": "IAS 37",
        "description": "Identify and measure provisions for contingent liabilities",
        "ai_guidance": "AI analyzes legal cases, warranties, and commitments to identify probable outflows. Apply best estimate measurement.",
        "priority": "MEDIUM",
        "estimated_hours": 5.0
    },
    
    # Going Concern (IAS 1)
    {
        "item_code": "IAS1.1",
        "category": "GOING_CONCERN",
        "ifrs_standard": "IAS 1",
        "description": "Assess going concern assumption and disclosure requirements",
        "ai_guidance": "AI evaluates financial ratios, cash flows, and market conditions to identify going concern indicators.",
        "priority": "HIGH",
        "estimated_hours": 8.0
    }
]

AUDIT_CLOSURE_ITEMS = [
    # Audit Evidence and Documentation
    {
        "item_code": "ISA230.1",
        "category": "DOCUMENTATION",
        "isa_reference": "ISA 230",
        "description": "Review audit documentation for completeness and adequacy",
        "ai_guidance": "AI validates working paper cross-references and ensures all audit evidence is properly documented.",
        "priority": "HIGH",
        "estimated_hours": 4.0
    },
    
    # Management Representations
    {
        "item_code": "ISA580.1",
        "category": "REPRESENTATIONS",
        "isa_reference": "ISA 580", 
        "description": "Obtain written management representations",
        "ai_guidance": "AI generates representation letter based on engagement risks and significant estimates.",
        "priority": "HIGH",
        "estimated_hours": 2.0
    },
    
    # Subsequent Events
    {
        "item_code": "ISA560.1",
        "category": "SUBSEQUENT_EVENTS",
        "isa_reference": "ISA 560",
        "description": "Review subsequent events through audit report date",
        "ai_guidance": "AI monitors news feeds and regulatory filings for events affecting the client post year-end.",
        "priority": "HIGH",
        "estimated_hours": 3.0
    },
    
    # Going Concern Assessment
    {
        "item_code": "ISA570.1",
        "category": "GOING_CONCERN",
        "isa_reference": "ISA 570",
        "description": "Evaluate management's going concern assessment",
        "ai_guidance": "AI analyzes cash flow projections, covenant compliance, and market conditions for going concern indicators.",
        "priority": "HIGH",
        "estimated_hours": 6.0
    },
    
    # Related Party Transactions
    {
        "item_code": "ISA550.1",
        "category": "RELATED_PARTIES",
        "isa_reference": "ISA 550",
        "description": "Identify and test related party transactions",
        "ai_guidance": "AI cross-references entity relationships and transaction patterns to identify undisclosed related parties.",
        "priority": "MEDIUM",
        "estimated_hours": 5.0
    }
]


# =============================================================================
# PYDANTIC SCHEMAS
# =============================================================================

class ChecklistCreate(BaseModel):
    """Schema for creating audit checklist"""
    engagement_id: str
    checklist_type: ChecklistType
    reporting_framework: ReportingFramework
    year_end_date: date
    include_ai_analysis: bool = True

class ChecklistItemUpdate(BaseModel):
    """Schema for updating checklist item"""
    procedures_performed: Optional[str] = None
    findings: Optional[str] = None
    conclusion: Optional[str] = None
    working_paper_reference: Optional[str] = None
    actual_hours: Optional[float] = None

class AIInsightCreate(BaseModel):
    """Schema for creating AI insight"""
    engagement_id: str
    insight_type: str
    category: str
    title: str
    description: str
    recommended_actions: str


# =============================================================================
# AI ANALYSIS FUNCTIONS
# =============================================================================

def generate_ai_risk_assessment(engagement_id: str, db: Session) -> Dict[str, Any]:
    """
    Generate AI-powered risk assessment for the engagement.
    """
    engagement = db.query(Engagement).filter(Engagement.id == engagement_id).first()
    if not engagement:
        return {"error": "Engagement not found"}
    
    # Simulate AI analysis (in production, this would use ML models)
    risk_factors = {
        "financial_risk": "Medium - Stable financial position with minor liquidity concerns",
        "fraud_risk": "Low - Strong internal controls and no red flags identified", 
        "going_concern": "Low - Adequate cash flows and profitable operations",
        "ifrs_complexity": "High - Multiple IFRS standards applicable (IFRS 15, 16, 9)",
        "audit_risk": "Medium - First year audit with some estimation uncertainties"
    }
    
    recommendations = [
        "Focus additional testing on revenue recognition under IFRS 15",
        "Perform detailed lease accounting review for IFRS 16 compliance",
        "Enhanced testing of financial instruments and ECL calculations",
        "Consider using audit data analytics for transaction testing",
        "Increase partner involvement in significant judgment areas"
    ]
    
    return {
        "risk_assessment": risk_factors,
        "recommendations": recommendations,
        "complexity_score": 7.2,
        "estimated_hours": 180.0
    }


def generate_ai_guidance(item_code: str, engagement_data: Dict) -> str:
    """
    Generate AI-powered procedural guidance for specific checklist items.
    """
    guidance_map = {
        "IFRS15.1": "Based on the client's revenue streams, focus on subscription services and multi-element arrangements. Review contract modifications and performance obligation identification.",
        "IFRS16.1": "Client has significant operating leases. Ensure proper identification of lease vs service components. Review discount rate determination and lease term assessment.",
        "IFRS9.1": "Client holds various financial instruments. Assess business model and SPPI test for classification. Consider COVID-19 impact on credit risk assessment.",
        "ISA570.1": "Review client's cash flow projections for next 12 months. Assess debt covenant compliance and going concern disclosures."
    }
    
    return guidance_map.get(item_code, "AI guidance will be generated based on engagement-specific factors.")


# =============================================================================
# API ENDPOINTS - CHECKLIST MANAGEMENT
# =============================================================================

@router.post("/create", status_code=status.HTTP_201_CREATED)
def create_audit_checklist(
    checklist: ChecklistCreate,
    db: Session = Depends(get_db),
    current_user: CurrentUser = Depends(has_role(["Partner", "Manager", "Senior Associate"]))
):
    """
    POST /api/v1/audit-checklist/create
    Create comprehensive AI-powered audit closure and IFRS compliance checklist.
    """
    # Generate checklist ID
    checklist_count = db.query(AuditClosureChecklist).count()
    checklist_id = f"ACL-{datetime.now().year}-{checklist_count + 1:03d}"
    
    # Generate AI risk assessment if requested
    ai_analysis = {}
    if checklist.include_ai_analysis:
        ai_analysis = generate_ai_risk_assessment(checklist.engagement_id, db)
    
    # Create master checklist
    new_checklist = AuditClosureChecklist(
        checklist_id=checklist_id,
        engagement_id=checklist.engagement_id,
        checklist_type=checklist.checklist_type.value,
        reporting_framework=checklist.reporting_framework.value,
        year_end_date=checklist.year_end_date,
        ai_risk_assessment=json.dumps(ai_analysis.get("risk_assessment", {})),
        ai_recommendations=json.dumps(ai_analysis.get("recommendations", [])),
        complexity_score=ai_analysis.get("complexity_score", 5.0),
        estimated_hours=ai_analysis.get("estimated_hours", 120.0),
        created_by=current_user.id
    )
    
    db.add(new_checklist)
    db.flush()
    
    # Add checklist items based on type
    items_to_add = []
    if checklist.checklist_type in [ChecklistType.IFRS_COMPLIANCE, ChecklistType.COMBINED]:
        items_to_add.extend(IFRS_CHECKLIST_ITEMS)
    
    if checklist.checklist_type in [ChecklistType.AUDIT_CLOSURE, ChecklistType.COMBINED]:
        items_to_add.extend(AUDIT_CLOSURE_ITEMS)
    
    for item_template in items_to_add:
        checklist_item = AuditChecklistItem(
            checklist_id=new_checklist.id,
            item_code=item_template["item_code"],
            category=item_template["category"],
            ifrs_standard=item_template.get("ifrs_standard"),
            isa_reference=item_template.get("isa_reference"),
            description=item_template["description"],
            ai_guidance=item_template.get("ai_guidance", ""),
            priority=item_template["priority"],
            estimated_hours=item_template["estimated_hours"]
        )
        db.add(checklist_item)
    
    db.commit()
    
    return {
        "message": "Audit closure checklist created successfully",
        "checklist_id": checklist_id,
        "type": checklist.checklist_type.value,
        "framework": checklist.reporting_framework.value,
        "items_created": len(items_to_add),
        "ai_analysis_included": checklist.include_ai_analysis,
        "estimated_total_hours": sum(item["estimated_hours"] for item in items_to_add),
        "complexity_score": ai_analysis.get("complexity_score", 5.0)
    }


@router.get("/engagement/{engagement_id}")
def get_engagement_checklists(
    engagement_id: str,
    db: Session = Depends(get_db),
    current_user: CurrentUser = Depends(has_role(settings.ROLES))
):
    """
    GET /api/v1/audit-checklist/engagement/{engagement_id}
    Get all checklists for an engagement with completion status.
    """
    checklists = db.query(AuditClosureChecklist).filter(
        AuditClosureChecklist.engagement_id == engagement_id
    ).all()
    
    result = []
    for checklist in checklists:
        # Get completion statistics
        items = db.query(AuditChecklistItem).filter(
            AuditChecklistItem.checklist_id == checklist.id
        ).all()
        
        total_items = len(items)
        completed_items = len([item for item in items if item.is_completed])
        completion_percentage = (completed_items / total_items * 100) if total_items > 0 else 0
        
        result.append({
            "checklist_id": checklist.checklist_id,
            "type": checklist.checklist_type,
            "framework": checklist.reporting_framework,
            "year_end_date": checklist.year_end_date,
            "status": checklist.status,
            "completion_percentage": round(completion_percentage, 1),
            "total_items": total_items,
            "completed_items": completed_items,
            "estimated_hours": checklist.estimated_hours,
            "complexity_score": checklist.complexity_score,
            "partner_approved": checklist.partner_approved
        })
    
    return {
        "engagement_id": engagement_id,
        "checklists": result,
        "total_checklists": len(result)
    }


@router.get("/checklist/{checklist_id}/items")
def get_checklist_items(
    checklist_id: str,
    category: Optional[str] = None,
    priority: Optional[str] = None,
    status: Optional[str] = None,
    db: Session = Depends(get_db),
    current_user: CurrentUser = Depends(has_role(settings.ROLES))
):
    """
    GET /api/v1/audit-checklist/checklist/{checklist_id}/items
    Get detailed checklist items with AI guidance and completion status.
    """
    checklist = db.query(AuditClosureChecklist).filter(
        AuditClosureChecklist.checklist_id == checklist_id
    ).first()
    
    if not checklist:
        raise HTTPException(status_code=404, detail="Checklist not found")
    
    # Build query with filters
    query = db.query(AuditChecklistItem).filter(
        AuditChecklistItem.checklist_id == checklist.id
    )
    
    if category:
        query = query.filter(AuditChecklistItem.category == category.upper())
    if priority:
        query = query.filter(AuditChecklistItem.priority == priority.upper())
    if status == "completed":
        query = query.filter(AuditChecklistItem.is_completed == True)
    elif status == "pending":
        query = query.filter(AuditChecklistItem.is_completed == False)
    
    items = query.order_by(AuditChecklistItem.priority.desc(), AuditChecklistItem.item_code).all()
    
    return {
        "checklist_id": checklist_id,
        "framework": checklist.reporting_framework,
        "items": [
            {
                "id": item.id,
                "item_code": item.item_code,
                "category": item.category,
                "ifrs_standard": item.ifrs_standard,
                "isa_reference": item.isa_reference,
                "description": item.description,
                "ai_guidance": item.ai_guidance,
                "priority": item.priority,
                "is_completed": item.is_completed,
                "completion_date": item.completion_date,
                "procedures_performed": item.procedures_performed,
                "findings": item.findings,
                "conclusion": item.conclusion,
                "estimated_hours": item.estimated_hours,
                "actual_hours": item.actual_hours,
                "working_paper_reference": item.working_paper_reference
            }
            for item in items
        ],
        "total_items": len(items),
        "filters_applied": {
            "category": category,
            "priority": priority,
            "status": status
        }
    }


@router.put("/item/{item_id}/complete")
def complete_checklist_item(
    item_id: int,
    update_data: ChecklistItemUpdate,
    db: Session = Depends(get_db),
    current_user: CurrentUser = Depends(has_role(settings.ROLES))
):
    """
    PUT /api/v1/audit-checklist/item/{item_id}/complete
    Mark checklist item as completed with work performed documentation.
    """
    item = db.query(AuditChecklistItem).filter(AuditChecklistItem.id == item_id).first()
    
    if not item:
        raise HTTPException(status_code=404, detail="Checklist item not found")
    
    # Update item with completion details
    item.is_completed = True
    item.completion_date = datetime.utcnow()
    item.completed_by = current_user.id
    item.procedures_performed = update_data.procedures_performed
    item.findings = update_data.findings
    item.conclusion = update_data.conclusion or "SATISFACTORY"
    item.working_paper_reference = update_data.working_paper_reference
    item.actual_hours = update_data.actual_hours or item.estimated_hours
    
    # Update checklist completion percentage
    checklist = db.query(AuditClosureChecklist).filter(
        AuditClosureChecklist.id == item.checklist_id
    ).first()
    
    if checklist:
        all_items = db.query(AuditChecklistItem).filter(
            AuditChecklistItem.checklist_id == checklist.id
        ).all()
        
        completed_count = len([i for i in all_items if i.is_completed])
        checklist.completion_percentage = (completed_count / len(all_items)) * 100
        
        if checklist.completion_percentage == 100:
            checklist.status = "REVIEW"
    
    db.commit()
    
    return {
        "message": "Checklist item completed successfully",
        "item_code": item.item_code,
        "category": item.category,
        "conclusion": item.conclusion,
        "completed_by": current_user.name,
        "completion_date": item.completion_date.isoformat(),
        "checklist_completion": f"{checklist.completion_percentage:.1f}%" if checklist else None
    }


# =============================================================================
# AI-POWERED INSIGHTS AND RECOMMENDATIONS
# =============================================================================

@router.post("/ai-insights/generate")
def generate_ai_insights(
    engagement_id: str,
    db: Session = Depends(get_db),
    current_user: CurrentUser = Depends(has_role(["Partner", "Manager"]))
):
    """
    POST /api/v1/audit-checklist/ai-insights/generate
    Generate AI-powered audit insights and risk alerts for engagement.
    """
    engagement = db.query(Engagement).filter(Engagement.id == engagement_id).first()
    if not engagement:
        raise HTTPException(status_code=404, detail="Engagement not found")
    
    # Simulate AI insight generation (in production, use ML models)
    insights = [
        {
            "insight_type": "RISK_ALERT",
            "category": "REVENUE",
            "title": "Complex Revenue Recognition Detected", 
            "description": "AI identified multiple performance obligations in customer contracts requiring detailed IFRS 15 analysis.",
            "recommended_actions": "Perform enhanced testing of revenue cutoff and performance obligation allocation.",
            "severity": "HIGH",
            "ai_confidence": 0.87
        },
        {
            "insight_type": "PROCEDURE_SUGGESTION",
            "category": "FINANCIAL_INSTRUMENTS",
            "title": "Enhanced ECL Testing Recommended",
            "description": "Client's loan portfolio shows increased credit risk indicators based on industry analysis.",
            "recommended_actions": "Consider forward-looking scenarios in ECL calculation and test management's assumptions.",
            "severity": "MEDIUM", 
            "ai_confidence": 0.73
        },
        {
            "insight_type": "COMPLIANCE_CHECK",
            "category": "DISCLOSURES",
            "title": "IFRS Disclosure Requirements",
            "description": "AI detected potential gaps in fair value disclosures for financial instruments.",
            "recommended_actions": "Review IFRS 7 disclosure requirements and ensure complete fair value hierarchy disclosures.",
            "severity": "MEDIUM",
            "ai_confidence": 0.91
        }
    ]
    
    created_insights = []
    for insight_data in insights:
        insight_count = db.query(AIAuditInsight).count()
        insight_id = f"AI-{datetime.now().year}-{insight_count + 1:03d}"
        
        insight = AIAuditInsight(
            insight_id=insight_id,
            engagement_id=engagement_id,
            insight_type=insight_data["insight_type"],
            category=insight_data["category"],
            title=insight_data["title"],
            description=insight_data["description"],
            recommended_actions=insight_data["recommended_actions"],
            severity=insight_data["severity"],
            ai_confidence=insight_data["ai_confidence"],
            expires_at=datetime.utcnow() + timedelta(days=30)
        )
        
        db.add(insight)
        created_insights.append(insight_id)
    
    db.commit()
    
    return {
        "message": "AI insights generated successfully",
        "engagement_id": engagement_id,
        "insights_created": len(created_insights),
        "insight_ids": created_insights,
        "summary": {
            "high_priority": len([i for i in insights if i["severity"] == "HIGH"]),
            "medium_priority": len([i for i in insights if i["severity"] == "MEDIUM"]),
            "average_confidence": sum(i["ai_confidence"] for i in insights) / len(insights)
        }
    }


@router.get("/ai-insights/{engagement_id}")
def get_ai_insights(
    engagement_id: str,
    active_only: bool = True,
    db: Session = Depends(get_db),
    current_user: CurrentUser = Depends(has_role(settings.ROLES))
):
    """
    GET /api/v1/audit-checklist/ai-insights/{engagement_id}
    Get AI-generated insights and recommendations for engagement.
    """
    query = db.query(AIAuditInsight).filter(
        AIAuditInsight.engagement_id == engagement_id
    )
    
    if active_only:
        query = query.filter(AIAuditInsight.status == "ACTIVE")
    
    insights = query.order_by(AIAuditInsight.severity.desc(), AIAuditInsight.generated_at.desc()).all()
    
    return {
        "engagement_id": engagement_id,
        "insights": [
            {
                "insight_id": insight.insight_id,
                "insight_type": insight.insight_type,
                "category": insight.category,
                "title": insight.title,
                "description": insight.description,
                "recommended_actions": insight.recommended_actions,
                "severity": insight.severity,
                "ai_confidence": insight.ai_confidence,
                "status": insight.status,
                "generated_at": insight.generated_at
            }
            for insight in insights
        ],
        "total_insights": len(insights),
        "summary": {
            "high_priority": len([i for i in insights if i.severity == "HIGH"]),
            "medium_priority": len([i for i in insights if i.severity == "MEDIUM"]),
            "low_priority": len([i for i in insights if i.severity == "LOW"])
        }
    }


@router.get("/dashboard/{engagement_id}")
def get_checklist_dashboard(
    engagement_id: str,
    db: Session = Depends(get_db),
    current_user: CurrentUser = Depends(has_role(settings.ROLES))
):
    """
    GET /api/v1/audit-checklist/dashboard/{engagement_id}
    Get comprehensive dashboard view of audit closure progress with AI insights.
    """
    # Get all checklists for engagement
    checklists = db.query(AuditClosureChecklist).filter(
        AuditClosureChecklist.engagement_id == engagement_id
    ).all()
    
    if not checklists:
        raise HTTPException(status_code=404, detail="No checklists found for engagement")
    
    # Aggregate statistics
    total_items = 0
    completed_items = 0
    total_estimated_hours = 0
    total_actual_hours = 0
    
    for checklist in checklists:
        items = db.query(AuditChecklistItem).filter(
            AuditChecklistItem.checklist_id == checklist.id
        ).all()
        
        total_items += len(items)
        completed_items += len([item for item in items if item.is_completed])
        total_estimated_hours += sum(item.estimated_hours or 0 for item in items)
        total_actual_hours += sum(item.actual_hours or 0 for item in items)
    
    # Get active AI insights
    insights = db.query(AIAuditInsight).filter(
        AIAuditInsight.engagement_id == engagement_id,
        AIAuditInsight.status == "ACTIVE"
    ).all()
    
    completion_percentage = (completed_items / total_items * 100) if total_items > 0 else 0
    
    return {
        "engagement_id": engagement_id,
        "overall_progress": {
            "completion_percentage": round(completion_percentage, 1),
            "total_items": total_items,
            "completed_items": completed_items,
            "pending_items": total_items - completed_items
        },
        "time_tracking": {
            "estimated_hours": total_estimated_hours,
            "actual_hours": total_actual_hours,
            "variance_hours": total_actual_hours - total_estimated_hours,
            "efficiency_ratio": round(total_estimated_hours / total_actual_hours, 2) if total_actual_hours > 0 else 0
        },
        "checklists_summary": [
            {
                "checklist_id": cl.checklist_id,
                "type": cl.checklist_type,
                "status": cl.status,
                "completion": cl.completion_percentage,
                "partner_approved": cl.partner_approved
            }
            for cl in checklists
        ],
        "ai_insights_summary": {
            "total_active_insights": len(insights),
            "high_priority": len([i for i in insights if i.severity == "HIGH"]),
            "medium_priority": len([i for i in insights if i.severity == "MEDIUM"]),
            "requires_attention": len([i for i in insights if i.severity == "HIGH"])
        },
        "next_actions": [
            f"Complete {total_items - completed_items} remaining checklist items",
            f"Address {len([i for i in insights if i.severity == 'HIGH'])} high-priority AI insights",
            f"Review {len([cl for cl in checklists if cl.status == 'REVIEW'])} checklists pending partner approval"
        ]
    }