# api/file_cloning.py - File Cloning & Roll Forward Module
"""
File Cloning & Roll Forward for IFS Celeritas
Save time by rolling forward last year notes, permanent file, prior year adjusted figures
or clone from another client in a similar industry.
"""

from datetime import datetime, date
from typing import List, Optional, Dict, Any
from fastapi import APIRouter, Depends, HTTPException, status, Query
from sqlalchemy.orm import Session
from sqlalchemy import func, and_, or_, desc
from pydantic import BaseModel, Field
from enum import Enum
import json
import copy

from database import get_db
from models import (
    User, Client, Engagement, Document, 
    AuditProcedure, TrialBalance, LeadSchedule,
    ReviewPoint, AuditClosureChecklist, AuditChecklistItem
)
from security import User as CurrentUser, has_role
from config import settings

router = APIRouter()


# =============================================================================
# ENUMS AND CONSTANTS
# =============================================================================

class CloneType(str, Enum):
    """Types of cloning operations"""
    ROLL_FORWARD = "ROLL_FORWARD"  # Same client, new year
    CLIENT_CLONE = "CLIENT_CLONE"   # From another client
    TEMPLATE = "TEMPLATE"           # From template library


class FileCategory(str, Enum):
    """Categories of files to clone"""
    PERMANENT_FILE = "PERMANENT_FILE"
    CURRENT_FILE = "CURRENT_FILE"
    WORKING_PAPERS = "WORKING_PAPERS"
    TRIAL_BALANCE = "TRIAL_BALANCE"
    LEAD_SCHEDULES = "LEAD_SCHEDULES"
    AUDIT_PROCEDURES = "AUDIT_PROCEDURES"
    NOTES = "NOTES"
    CHECKLISTS = "CHECKLISTS"
    ALL = "ALL"


class RollForwardStatus(str, Enum):
    """Status of roll forward operation"""
    PENDING = "PENDING"
    IN_PROGRESS = "IN_PROGRESS"
    COMPLETED = "COMPLETED"
    FAILED = "FAILED"
    PARTIAL = "PARTIAL"


# =============================================================================
# PYDANTIC SCHEMAS
# =============================================================================

class RollForwardRequest(BaseModel):
    """Request for rolling forward from prior year"""
    source_engagement_id: str
    target_engagement_id: str
    categories: List[FileCategory] = [FileCategory.ALL]
    include_notes: bool = True
    include_permanent_file: bool = True
    include_prior_year_figures: bool = True
    include_working_papers: bool = False
    include_audit_procedures: bool = True
    include_checklists: bool = True
    clear_current_year_values: bool = True
    notes: Optional[str] = None


class ClientCloneRequest(BaseModel):
    """Request for cloning from another client"""
    source_client_id: str
    source_engagement_id: str
    target_engagement_id: str
    categories: List[FileCategory] = [FileCategory.PERMANENT_FILE, FileCategory.AUDIT_PROCEDURES]
    include_industry_templates: bool = True
    anonymize_data: bool = True
    notes: Optional[str] = None


class TemplateCloneRequest(BaseModel):
    """Request for cloning from template library"""
    template_id: str
    target_engagement_id: str
    customize_for_client: bool = True


class RollForwardResult(BaseModel):
    """Result of roll forward operation"""
    success: bool
    items_processed: int
    items_failed: int
    details: Dict[str, Any]


# =============================================================================
# ROLL FORWARD ENDPOINTS
# =============================================================================

@router.post("/roll-forward", status_code=status.HTTP_201_CREATED)
def roll_forward_engagement(
    request: RollForwardRequest,
    db: Session = Depends(get_db),
    current_user: CurrentUser = Depends(has_role(["Partner", "Manager", "Senior Associate"]))
):
    """
    POST /api/v1/file-cloning/roll-forward
    Roll forward prior year engagement files to current year.
    Includes notes, permanent file, prior year adjusted figures.
    """
    # Validate source engagement
    source_engagement = db.query(Engagement).filter(
        Engagement.id == request.source_engagement_id
    ).first()
    
    if not source_engagement:
        raise HTTPException(status_code=404, detail="Source engagement not found")
    
    # Validate target engagement
    target_engagement = db.query(Engagement).filter(
        Engagement.id == request.target_engagement_id
    ).first()
    
    if not target_engagement:
        raise HTTPException(status_code=404, detail="Target engagement not found")
    
    # Ensure same client for roll forward
    if source_engagement.client_id != target_engagement.client_id:
        raise HTTPException(
            status_code=400,
            detail="Roll forward must be between engagements of the same client. Use client clone for different clients."
        )
    
    results = {
        "permanent_file": {"processed": 0, "failed": 0},
        "notes": {"processed": 0, "failed": 0},
        "trial_balance": {"processed": 0, "failed": 0},
        "lead_schedules": {"processed": 0, "failed": 0},
        "audit_procedures": {"processed": 0, "failed": 0},
        "checklists": {"processed": 0, "failed": 0},
        "working_papers": {"processed": 0, "failed": 0}
    }
    
    total_processed = 0
    total_failed = 0
    
    try:
        # 1. Roll Forward Permanent File Documents
        if request.include_permanent_file or FileCategory.PERMANENT_FILE in request.categories or FileCategory.ALL in request.categories:
            perm_docs = db.query(Document).filter(
                Document.engagement_id == request.source_engagement_id,
                Document.category == "PERMANENT_FILE"
            ).all()
            
            for doc in perm_docs:
                try:
                    new_doc = Document(
                        engagement_id=request.target_engagement_id,
                        title=doc.title,
                        description=doc.description,
                        category="PERMANENT_FILE",
                        file_path=doc.file_path,  # Reference same file
                        file_type=doc.file_type,
                        uploaded_by=current_user.id,
                        is_rolled_forward=True,
                        source_engagement_id=request.source_engagement_id,
                        roll_forward_date=datetime.utcnow()
                    )
                    db.add(new_doc)
                    results["permanent_file"]["processed"] += 1
                    total_processed += 1
                except Exception:
                    results["permanent_file"]["failed"] += 1
                    total_failed += 1
        
        # 2. Roll Forward Notes
        if request.include_notes or FileCategory.NOTES in request.categories or FileCategory.ALL in request.categories:
            notes_docs = db.query(Document).filter(
                Document.engagement_id == request.source_engagement_id,
                or_(
                    Document.category == "NOTES",
                    Document.category == "AUDIT_NOTES",
                    Document.category == "PLANNING_NOTES"
                )
            ).all()
            
            for doc in notes_docs:
                try:
                    new_doc = Document(
                        engagement_id=request.target_engagement_id,
                        title=f"[RF] {doc.title}",
                        description=f"Rolled forward from prior year: {doc.description or ''}",
                        category=doc.category,
                        content=doc.content if hasattr(doc, 'content') else None,
                        uploaded_by=current_user.id,
                        is_rolled_forward=True,
                        source_engagement_id=request.source_engagement_id,
                        roll_forward_date=datetime.utcnow()
                    )
                    db.add(new_doc)
                    results["notes"]["processed"] += 1
                    total_processed += 1
                except Exception:
                    results["notes"]["failed"] += 1
                    total_failed += 1
        
        # 3. Roll Forward Trial Balance (Prior Year becomes Opening Balance)
        if request.include_prior_year_figures or FileCategory.TRIAL_BALANCE in request.categories or FileCategory.ALL in request.categories:
            tb_items = db.query(TrialBalance).filter(
                TrialBalance.engagement_id == request.source_engagement_id
            ).all()
            
            for item in tb_items:
                try:
                    # Get final balance from source (closing debit - closing credit)
                    prior_closing = (item.closing_balance_debit or 0) - (item.closing_balance_credit or 0)
                    
                    new_item = TrialBalance(
                        engagement_id=request.target_engagement_id,
                        client_id=item.client_id,
                        period_end_date=item.period_end_date,
                        account_code=item.account_code,
                        account_name=item.account_name,
                        account_type=item.account_type,
                        account_category=item.account_category,
                        # Prior year closing becomes current year opening
                        opening_balance_debit=item.closing_balance_debit if prior_closing >= 0 else 0.0,
                        opening_balance_credit=item.closing_balance_credit if prior_closing < 0 else 0.0,
                        # Clear current year values if requested
                        period_debits=0.0 if request.clear_current_year_values else None,
                        period_credits=0.0 if request.clear_current_year_values else None,
                        adjustment_debits=0.0,
                        adjustment_credits=0.0,
                        closing_balance_debit=item.closing_balance_debit if prior_closing >= 0 else 0.0,
                        closing_balance_credit=item.closing_balance_credit if prior_closing < 0 else 0.0,
                        lead_schedule_code=item.lead_schedule_code,
                        financial_statement_line=item.financial_statement_line
                    )
                    db.add(new_item)
                    results["trial_balance"]["processed"] += 1
                    total_processed += 1
                except Exception:
                    results["trial_balance"]["failed"] += 1
                    total_failed += 1
        
        # 4. Roll Forward Lead Schedules
        if FileCategory.LEAD_SCHEDULES in request.categories or FileCategory.ALL in request.categories:
            lead_items = db.query(LeadSchedule).filter(
                LeadSchedule.engagement_id == request.source_engagement_id
            ).all()
            
            for item in lead_items:
                try:
                    new_item = LeadSchedule(
                        engagement_id=request.target_engagement_id,
                        client_id=item.client_id,
                        period_end_date=item.period_end_date,
                        lead_schedule_code=item.lead_schedule_code,
                        lead_schedule_name=item.lead_schedule_name,
                        financial_statement=item.financial_statement,
                        major_group=item.major_group,
                        sub_group=item.sub_group,
                        # Prior year adjusted becomes unadjusted for new year
                        unadjusted_balance=item.adjusted_balance or 0.0,
                        adjustments_debit=0.0 if request.clear_current_year_values else None,
                        adjustments_credit=0.0 if request.clear_current_year_values else None,
                        adjusted_balance=item.adjusted_balance or 0.0,
                        financial_statement_order=item.financial_statement_order,
                        is_subtotal=item.is_subtotal,
                        parent_schedule_code=item.parent_schedule_code
                    )
                    db.add(new_item)
                    results["lead_schedules"]["processed"] += 1
                    total_processed += 1
                except Exception:
                    results["lead_schedules"]["failed"] += 1
                    total_failed += 1
        
        # 5. Roll Forward Audit Procedures
        if request.include_audit_procedures or FileCategory.AUDIT_PROCEDURES in request.categories or FileCategory.ALL in request.categories:
            procedures = db.query(AuditProcedure).filter(
                AuditProcedure.engagement_id == request.source_engagement_id
            ).all()
            
            for proc in procedures:
                try:
                    new_proc = AuditProcedure(
                        engagement_id=request.target_engagement_id,
                        procedure_name=proc.procedure_name,
                        description=proc.description,
                        area=proc.area,
                        assertion=proc.assertion if hasattr(proc, 'assertion') else None,
                        risk_level=proc.risk_level if hasattr(proc, 'risk_level') else "MEDIUM",
                        # Reset status for new year
                        status="NOT_STARTED",
                        assigned_to=None,
                        completed_date=None,
                        is_rolled_forward=True,
                        prior_year_reference=request.source_engagement_id
                    )
                    db.add(new_proc)
                    results["audit_procedures"]["processed"] += 1
                    total_processed += 1
                except Exception:
                    results["audit_procedures"]["failed"] += 1
                    total_failed += 1
        
        # 6. Roll Forward Checklists
        if request.include_checklists or FileCategory.CHECKLISTS in request.categories or FileCategory.ALL in request.categories:
            checklists = db.query(AuditClosureChecklist).filter(
                AuditClosureChecklist.engagement_id == request.source_engagement_id
            ).all()
            
            for checklist in checklists:
                try:
                    # Create new checklist
                    new_checklist = AuditClosureChecklist(
                        checklist_id=f"CL-{datetime.now().year}-{db.query(AuditClosureChecklist).count() + 1:04d}",
                        engagement_id=request.target_engagement_id,
                        checklist_type=checklist.checklist_type,
                        title=checklist.title,
                        description=checklist.description,
                        status="NOT_STARTED",
                        created_by=current_user.id,
                        is_rolled_forward=True,
                        source_checklist_id=checklist.checklist_id
                    )
                    db.add(new_checklist)
                    db.flush()
                    
                    # Clone checklist items
                    items = db.query(AuditChecklistItem).filter(
                        AuditChecklistItem.checklist_id == checklist.id
                    ).all()
                    
                    for item in items:
                        new_item = AuditChecklistItem(
                            checklist_id=new_checklist.id,
                            item_code=item.item_code,
                            description=item.description,
                            category=item.category,
                            is_required=item.is_required,
                            ifrs_reference=item.ifrs_reference if hasattr(item, 'ifrs_reference') else None,
                            # Reset completion status
                            is_completed=False,
                            completed_by=None,
                            completed_date=None,
                            notes=None
                        )
                        db.add(new_item)
                    
                    results["checklists"]["processed"] += 1
                    total_processed += 1
                except Exception:
                    results["checklists"]["failed"] += 1
                    total_failed += 1
        
        db.commit()
        
        return {
            "message": "Roll forward completed successfully",
            "clone_type": "ROLL_FORWARD",
            "source_engagement_id": request.source_engagement_id,
            "target_engagement_id": request.target_engagement_id,
            "performed_by": current_user.name,
            "performed_at": datetime.utcnow().isoformat(),
            "summary": {
                "total_processed": total_processed,
                "total_failed": total_failed,
                "status": "COMPLETED" if total_failed == 0 else "PARTIAL"
            },
            "details": results,
            "notes": request.notes
        }
        
    except Exception as e:
        db.rollback()
        raise HTTPException(status_code=500, detail=f"Roll forward failed: {str(e)}")


@router.post("/clone-from-client", status_code=status.HTTP_201_CREATED)
def clone_from_client(
    request: ClientCloneRequest,
    db: Session = Depends(get_db),
    current_user: CurrentUser = Depends(has_role(["Partner", "Manager"]))
):
    """
    POST /api/v1/file-cloning/clone-from-client
    Clone files from another client in a similar industry.
    Useful for new clients where a similar engagement template exists.
    """
    # Validate source client
    source_client = db.query(Client).filter(
        Client.id == request.source_client_id,
        Client.is_deleted == False
    ).first()
    
    if not source_client:
        raise HTTPException(status_code=404, detail="Source client not found")
    
    # Validate source engagement
    source_engagement = db.query(Engagement).filter(
        Engagement.id == request.source_engagement_id
    ).first()
    
    if not source_engagement:
        raise HTTPException(status_code=404, detail="Source engagement not found")
    
    # Validate target engagement
    target_engagement = db.query(Engagement).filter(
        Engagement.id == request.target_engagement_id
    ).first()
    
    if not target_engagement:
        raise HTTPException(status_code=404, detail="Target engagement not found")
    
    # Get target client for customization
    target_client = db.query(Client).filter(Client.id == target_engagement.client_id).first()
    
    results = {
        "permanent_file": {"processed": 0, "failed": 0},
        "audit_procedures": {"processed": 0, "failed": 0},
        "working_papers": {"processed": 0, "failed": 0},
        "checklists": {"processed": 0, "failed": 0}
    }
    
    total_processed = 0
    total_failed = 0
    
    try:
        # 1. Clone Permanent File Structure (anonymized)
        if FileCategory.PERMANENT_FILE in request.categories or FileCategory.ALL in request.categories:
            perm_docs = db.query(Document).filter(
                Document.engagement_id == request.source_engagement_id,
                Document.category == "PERMANENT_FILE"
            ).all()
            
            for doc in perm_docs:
                try:
                    title = doc.title
                    description = doc.description or ""
                    
                    # Anonymize if requested
                    if request.anonymize_data:
                        title = title.replace(source_client.name, "[CLIENT NAME]")
                        description = description.replace(source_client.name, "[CLIENT NAME]")
                        if target_client:
                            title = title.replace("[CLIENT NAME]", target_client.name)
                            description = description.replace("[CLIENT NAME]", target_client.name)
                    
                    new_doc = Document(
                        engagement_id=request.target_engagement_id,
                        title=f"[CLONED] {title}",
                        description=f"Cloned from similar client: {description}",
                        category="PERMANENT_FILE",
                        file_type=doc.file_type,
                        uploaded_by=current_user.id,
                        is_cloned=True,
                        source_client_id=request.source_client_id,
                        clone_date=datetime.utcnow()
                    )
                    db.add(new_doc)
                    results["permanent_file"]["processed"] += 1
                    total_processed += 1
                except Exception:
                    results["permanent_file"]["failed"] += 1
                    total_failed += 1
        
        # 2. Clone Audit Procedures (Industry Template)
        if FileCategory.AUDIT_PROCEDURES in request.categories or FileCategory.ALL in request.categories:
            procedures = db.query(AuditProcedure).filter(
                AuditProcedure.engagement_id == request.source_engagement_id
            ).all()
            
            for proc in procedures:
                try:
                    new_proc = AuditProcedure(
                        engagement_id=request.target_engagement_id,
                        procedure_name=proc.procedure_name,
                        description=proc.description,
                        area=proc.area,
                        assertion=proc.assertion if hasattr(proc, 'assertion') else None,
                        risk_level=proc.risk_level if hasattr(proc, 'risk_level') else "MEDIUM",
                        status="NOT_STARTED",
                        assigned_to=None,
                        is_cloned=True,
                        source_client_industry=source_client.industry if hasattr(source_client, 'industry') else None
                    )
                    db.add(new_proc)
                    results["audit_procedures"]["processed"] += 1
                    total_processed += 1
                except Exception:
                    results["audit_procedures"]["failed"] += 1
                    total_failed += 1
        
        # 3. Clone Checklists
        if FileCategory.CHECKLISTS in request.categories or FileCategory.ALL in request.categories:
            checklists = db.query(AuditClosureChecklist).filter(
                AuditClosureChecklist.engagement_id == request.source_engagement_id
            ).all()
            
            for checklist in checklists:
                try:
                    new_checklist = AuditClosureChecklist(
                        checklist_id=f"CL-{datetime.now().year}-{db.query(AuditClosureChecklist).count() + 1:04d}",
                        engagement_id=request.target_engagement_id,
                        checklist_type=checklist.checklist_type,
                        title=checklist.title,
                        description=f"Cloned from similar industry: {checklist.description or ''}",
                        status="NOT_STARTED",
                        created_by=current_user.id,
                        is_cloned=True
                    )
                    db.add(new_checklist)
                    db.flush()
                    
                    # Clone items
                    items = db.query(AuditChecklistItem).filter(
                        AuditChecklistItem.checklist_id == checklist.id
                    ).all()
                    
                    for item in items:
                        new_item = AuditChecklistItem(
                            checklist_id=new_checklist.id,
                            item_code=item.item_code,
                            description=item.description,
                            category=item.category,
                            is_required=item.is_required,
                            ifrs_reference=item.ifrs_reference if hasattr(item, 'ifrs_reference') else None,
                            is_completed=False
                        )
                        db.add(new_item)
                    
                    results["checklists"]["processed"] += 1
                    total_processed += 1
                except Exception:
                    results["checklists"]["failed"] += 1
                    total_failed += 1
        
        db.commit()
        
        return {
            "message": "Client clone completed successfully",
            "clone_type": "CLIENT_CLONE",
            "source_client_id": request.source_client_id,
            "source_client_name": source_client.name,
            "source_engagement_id": request.source_engagement_id,
            "target_engagement_id": request.target_engagement_id,
            "performed_by": current_user.name,
            "performed_at": datetime.utcnow().isoformat(),
            "anonymized": request.anonymize_data,
            "summary": {
                "total_processed": total_processed,
                "total_failed": total_failed,
                "status": "COMPLETED" if total_failed == 0 else "PARTIAL"
            },
            "details": results
        }
        
    except Exception as e:
        db.rollback()
        raise HTTPException(status_code=500, detail=f"Client clone failed: {str(e)}")


@router.get("/similar-clients/{client_id}")
def find_similar_clients(
    client_id: str,
    db: Session = Depends(get_db),
    current_user: CurrentUser = Depends(has_role(["Partner", "Manager", "Senior Associate"]))
):
    """
    GET /api/v1/file-cloning/similar-clients/{client_id}
    Find clients in similar industry for cloning purposes.
    """
    # Get target client
    client = db.query(Client).filter(
        Client.id == client_id,
        Client.is_deleted == False
    ).first()
    
    if not client:
        raise HTTPException(status_code=404, detail="Client not found")
    
    # Find clients in same industry
    similar_clients = db.query(Client).filter(
        Client.id != client_id,
        Client.is_deleted == False,
        Client.industry == client.industry if hasattr(client, 'industry') else True
    ).limit(20).all()
    
    result = []
    for c in similar_clients:
        # Get engagement count and most recent
        engagements = db.query(Engagement).filter(
            Engagement.client_id == c.id
        ).order_by(desc(Engagement.created_at)).limit(3).all()
        
        result.append({
            "client_id": c.id,
            "client_name": c.name,
            "industry": c.industry if hasattr(c, 'industry') else None,
            "engagement_count": len(engagements),
            "recent_engagements": [
                {
                    "engagement_id": e.id,
                    "service_type": e.service_type,
                    "year_end": e.year_end.isoformat() if hasattr(e, 'year_end') and e.year_end else None,
                    "status": e.status
                }
                for e in engagements
            ]
        })
    
    return {
        "target_client": {
            "id": client.id,
            "name": client.name,
            "industry": client.industry if hasattr(client, 'industry') else None
        },
        "similar_clients": result,
        "total_found": len(result)
    }


@router.get("/prior-year-engagements/{client_id}")
def get_prior_year_engagements(
    client_id: str,
    db: Session = Depends(get_db),
    current_user: CurrentUser = Depends(has_role(settings.ROLES))
):
    """
    GET /api/v1/file-cloning/prior-year-engagements/{client_id}
    Get list of prior year engagements available for roll forward.
    """
    engagements = db.query(Engagement).filter(
        Engagement.client_id == client_id
    ).order_by(desc(Engagement.created_at)).all()
    
    result = []
    for e in engagements:
        # Count available items for roll forward
        doc_count = db.query(Document).filter(
            Document.engagement_id == e.id
        ).count()
        
        tb_count = db.query(TrialBalance).filter(
            TrialBalance.engagement_id == e.id
        ).count()
        
        proc_count = db.query(AuditProcedure).filter(
            AuditProcedure.engagement_id == e.id
        ).count()
        
        result.append({
            "engagement_id": e.id,
            "service_type": e.service_type,
            "year_end": e.year_end.isoformat() if hasattr(e, 'year_end') and e.year_end else None,
            "status": e.status,
            "created_at": e.created_at.isoformat() if e.created_at else None,
            "available_for_rollforward": {
                "documents": doc_count,
                "trial_balance_items": tb_count,
                "audit_procedures": proc_count
            }
        })
    
    return {
        "client_id": client_id,
        "engagements": result,
        "total_engagements": len(result)
    }


@router.get("/roll-forward-preview")
def preview_roll_forward(
    source_engagement_id: str,
    target_engagement_id: str,
    db: Session = Depends(get_db),
    current_user: CurrentUser = Depends(has_role(["Partner", "Manager", "Senior Associate"]))
):
    """
    GET /api/v1/file-cloning/roll-forward-preview
    Preview what will be rolled forward before executing.
    """
    source = db.query(Engagement).filter(Engagement.id == source_engagement_id).first()
    target = db.query(Engagement).filter(Engagement.id == target_engagement_id).first()
    
    if not source or not target:
        raise HTTPException(status_code=404, detail="Engagement not found")
    
    preview = {
        "permanent_file": {
            "count": db.query(Document).filter(
                Document.engagement_id == source_engagement_id,
                Document.category == "PERMANENT_FILE"
            ).count(),
            "items": []
        },
        "notes": {
            "count": db.query(Document).filter(
                Document.engagement_id == source_engagement_id,
                or_(
                    Document.category == "NOTES",
                    Document.category == "AUDIT_NOTES"
                )
            ).count(),
            "items": []
        },
        "trial_balance": {
            "count": db.query(TrialBalance).filter(
                TrialBalance.engagement_id == source_engagement_id
            ).count(),
            "items": []
        },
        "lead_schedules": {
            "count": db.query(LeadSchedule).filter(
                LeadSchedule.engagement_id == source_engagement_id
            ).count(),
            "items": []
        },
        "audit_procedures": {
            "count": db.query(AuditProcedure).filter(
                AuditProcedure.engagement_id == source_engagement_id
            ).count(),
            "items": []
        },
        "checklists": {
            "count": db.query(AuditClosureChecklist).filter(
                AuditClosureChecklist.engagement_id == source_engagement_id
            ).count(),
            "items": []
        }
    }
    
    # Get sample items for preview
    perm_docs = db.query(Document).filter(
        Document.engagement_id == source_engagement_id,
        Document.category == "PERMANENT_FILE"
    ).limit(5).all()
    preview["permanent_file"]["items"] = [{"title": d.title, "category": d.category} for d in perm_docs]
    
    procedures = db.query(AuditProcedure).filter(
        AuditProcedure.engagement_id == source_engagement_id
    ).limit(10).all()
    preview["audit_procedures"]["items"] = [
        {"name": p.procedure_name, "area": p.area}
        for p in procedures
    ]
    
    total_items = sum([preview[k]["count"] for k in preview])
    
    return {
        "source_engagement": {
            "id": source.id,
            "service_type": source.service_type,
            "status": source.status
        },
        "target_engagement": {
            "id": target.id,
            "service_type": target.service_type,
            "status": target.status
        },
        "preview": preview,
        "total_items_to_rollforward": total_items,
        "recommendation": "Review items before proceeding with roll forward"
    }


# =============================================================================
# TEMPLATE LIBRARY ENDPOINTS
# =============================================================================

@router.get("/templates")
def get_available_templates(
    industry: Optional[str] = None,
    service_type: Optional[str] = None,
    db: Session = Depends(get_db),
    current_user: CurrentUser = Depends(has_role(settings.ROLES))
):
    """
    GET /api/v1/file-cloning/templates
    Get available templates for cloning.
    """
    # Define standard templates
    templates = [
        {
            "template_id": "TPL-AUDIT-MANUFACTURING",
            "name": "Manufacturing Industry Audit Template",
            "industry": "MANUFACTURING",
            "service_type": "AUDIT",
            "description": "Complete audit template for manufacturing companies including inventory procedures",
            "includes": ["Permanent File Structure", "Audit Procedures", "IFRS Checklists", "Risk Assessment"],
            "ifrs_standards": ["IAS 2 Inventories", "IAS 16 PPE", "IFRS 15 Revenue"]
        },
        {
            "template_id": "TPL-AUDIT-FINANCIAL",
            "name": "Financial Services Audit Template",
            "industry": "FINANCIAL_SERVICES",
            "service_type": "AUDIT",
            "description": "Specialized template for banks and financial institutions",
            "includes": ["Permanent File Structure", "Loan Review Procedures", "IFRS 9 Checklists"],
            "ifrs_standards": ["IFRS 9 Financial Instruments", "IFRS 7 Disclosures", "IAS 32"]
        },
        {
            "template_id": "TPL-AUDIT-RETAIL",
            "name": "Retail Industry Audit Template",
            "industry": "RETAIL",
            "service_type": "AUDIT",
            "description": "Template for retail businesses with inventory and revenue focus",
            "includes": ["Inventory Count Procedures", "Revenue Testing", "Lease Accounting"],
            "ifrs_standards": ["IAS 2 Inventories", "IFRS 15 Revenue", "IFRS 16 Leases"]
        },
        {
            "template_id": "TPL-AUDIT-NGO",
            "name": "Non-Profit Organization Audit Template",
            "industry": "NON_PROFIT",
            "service_type": "AUDIT",
            "description": "Template for NGOs and charitable organizations",
            "includes": ["Grant Compliance", "Donor Reporting", "Fund Accounting"],
            "ifrs_standards": ["IPSAS Standards", "Grant Compliance"]
        },
        {
            "template_id": "TPL-COMPILATION-STANDARD",
            "name": "Standard Compilation Template",
            "industry": "ALL",
            "service_type": "COMPILATION",
            "description": "ISRS 4410 compliant compilation engagement template",
            "includes": ["Compilation Procedures", "Management Letter", "Financial Statements"],
            "standards": ["ISRS 4410"]
        },
        {
            "template_id": "TPL-REVIEW-STANDARD",
            "name": "Standard Review Engagement Template",
            "industry": "ALL",
            "service_type": "REVIEW",
            "description": "ISRE 2400 compliant review engagement template",
            "includes": ["Analytical Procedures", "Inquiry Procedures", "Review Report"],
            "standards": ["ISRE 2400"]
        }
    ]
    
    # Filter by industry
    if industry:
        templates = [t for t in templates if t["industry"] == industry.upper() or t["industry"] == "ALL"]
    
    # Filter by service type
    if service_type:
        templates = [t for t in templates if t["service_type"] == service_type.upper()]
    
    return {
        "templates": templates,
        "total": len(templates)
    }


@router.post("/clone-from-template", status_code=status.HTTP_201_CREATED)
def clone_from_template(
    request: TemplateCloneRequest,
    db: Session = Depends(get_db),
    current_user: CurrentUser = Depends(has_role(["Partner", "Manager"]))
):
    """
    POST /api/v1/file-cloning/clone-from-template
    Clone from template library to new engagement.
    """
    # Validate target engagement
    target = db.query(Engagement).filter(Engagement.id == request.target_engagement_id).first()
    
    if not target:
        raise HTTPException(status_code=404, detail="Target engagement not found")
    
    # Get template definition (in real implementation, from database or config)
    template_procedures = {
        "TPL-AUDIT-MANUFACTURING": [
            {"name": "Inventory Physical Count Observation", "area": "INVENTORY", "risk": "HIGH"},
            {"name": "Inventory Valuation Testing", "area": "INVENTORY", "risk": "MEDIUM"},
            {"name": "Raw Materials Cut-off Testing", "area": "INVENTORY", "risk": "MEDIUM"},
            {"name": "Fixed Asset Verification", "area": "PPE", "risk": "MEDIUM"},
            {"name": "Depreciation Recalculation", "area": "PPE", "risk": "LOW"},
            {"name": "Revenue Recognition Testing", "area": "REVENUE", "risk": "HIGH"},
            {"name": "Cost of Sales Analysis", "area": "EXPENSES", "risk": "MEDIUM"},
        ],
        "TPL-AUDIT-FINANCIAL": [
            {"name": "Loan Portfolio Review", "area": "LOANS", "risk": "HIGH"},
            {"name": "ECL Calculation Review", "area": "IMPAIRMENT", "risk": "HIGH"},
            {"name": "Interest Income Testing", "area": "REVENUE", "risk": "MEDIUM"},
            {"name": "Deposit Confirmation", "area": "LIABILITIES", "risk": "MEDIUM"},
            {"name": "Capital Adequacy Review", "area": "REGULATORY", "risk": "HIGH"},
        ],
        "TPL-AUDIT-RETAIL": [
            {"name": "Inventory Count Observation", "area": "INVENTORY", "risk": "HIGH"},
            {"name": "Shrinkage Analysis", "area": "INVENTORY", "risk": "MEDIUM"},
            {"name": "Revenue Cut-off Testing", "area": "REVENUE", "risk": "HIGH"},
            {"name": "Lease Liability Recalculation", "area": "LEASES", "risk": "MEDIUM"},
            {"name": "Accounts Receivable Confirmation", "area": "RECEIVABLES", "risk": "MEDIUM"},
        ]
    }
    
    procedures = template_procedures.get(request.template_id, [])
    
    if not procedures:
        raise HTTPException(status_code=404, detail="Template not found or has no procedures")
    
    created_count = 0
    for proc in procedures:
        try:
            new_proc = AuditProcedure(
                engagement_id=request.target_engagement_id,
                procedure_name=proc["name"],
                description=f"Standard procedure from template {request.template_id}",
                area=proc["area"],
                risk_level=proc["risk"],
                status="NOT_STARTED",
                is_from_template=True,
                template_id=request.template_id
            )
            db.add(new_proc)
            created_count += 1
        except Exception:
            pass
    
    db.commit()
    
    return {
        "message": "Template cloned successfully",
        "template_id": request.template_id,
        "target_engagement_id": request.target_engagement_id,
        "procedures_created": created_count,
        "performed_by": current_user.name,
        "performed_at": datetime.utcnow().isoformat()
    }


# =============================================================================
# ROLL FORWARD HISTORY & TRACKING
# =============================================================================

@router.get("/history/{engagement_id}")
def get_cloning_history(
    engagement_id: str,
    db: Session = Depends(get_db),
    current_user: CurrentUser = Depends(has_role(settings.ROLES))
):
    """
    GET /api/v1/file-cloning/history/{engagement_id}
    Get history of roll forward and cloning operations for an engagement.
    """
    # Get rolled forward documents
    rf_docs = db.query(Document).filter(
        Document.engagement_id == engagement_id,
        Document.is_rolled_forward == True
    ).all()
    
    # Get cloned documents
    cloned_docs = db.query(Document).filter(
        Document.engagement_id == engagement_id,
        Document.is_cloned == True
    ).all()
    
    # Get rolled forward procedures
    rf_procs = db.query(AuditProcedure).filter(
        AuditProcedure.engagement_id == engagement_id,
        AuditProcedure.is_rolled_forward == True
    ).all()
    
    return {
        "engagement_id": engagement_id,
        "rolled_forward": {
            "documents": len(rf_docs),
            "procedures": len(rf_procs),
            "items": [
                {
                    "type": "DOCUMENT",
                    "title": d.title,
                    "source_engagement": d.source_engagement_id,
                    "rolled_forward_date": d.roll_forward_date.isoformat() if d.roll_forward_date else None
                }
                for d in rf_docs[:10]
            ] + [
                {
                    "type": "PROCEDURE",
                    "name": p.procedure_name,
                    "source_engagement": p.prior_year_reference,
                    "area": p.area
                }
                for p in rf_procs[:10]
            ]
        },
        "cloned_from_clients": {
            "documents": len(cloned_docs),
            "items": [
                {
                    "type": "DOCUMENT",
                    "title": d.title,
                    "source_client": d.source_client_id,
                    "clone_date": d.clone_date.isoformat() if d.clone_date else None
                }
                for d in cloned_docs[:10]
            ]
        }
    }
