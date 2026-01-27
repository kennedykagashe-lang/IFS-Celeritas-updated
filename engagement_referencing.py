# engagement_referencing.py - Engagement Letter Reference Management System
"""
Engagement Referencing Module for IFS Celeritas Management System

Features:
- Automatic sequential engagement code generation
- Engagement letter reference formatting: IFS/Client Initials/EL/Department/Code/Folio/Period
- Engagement letter reference listing and tracking
- Department-wise reference management
- Annual folio number reset with validation

Reference Format: IFS/TPL/EL/AUD/2026100/01/26
Components:
1. IFS - Company identifier
2. TPL - Client initials (extracted from client name)
3. EL - Engagement Letter type indicator
4. AUD - Department/Service type (AUD, TAX, ACC, ADV)
5. 20261000 - Year + Sequential engagement code (7 digits)
6. 001 - Folio number (001-999, resets annually)
7. 26 - Accounting period (year)

Role-Based Access:
- Admin: Full access to all departments
- Partner: Access to assigned departments
- Manager: Access to assigned departments
- Senior Associate: View assigned engagements
- Associate: View assigned engagements
- Support Staff: Limited view access
"""

from fastapi import APIRouter, Depends, HTTPException, Query
from sqlalchemy.orm import Session
from sqlalchemy import and_, or_, func, UniqueConstraint
from pydantic import BaseModel, Field
from datetime import datetime, date
from typing import List, Optional, Dict
from database import get_db
from models import User, Client, Engagement, EngagementAssignment, EngagementReference, EngagementReferenceCount
from security import has_role

router = APIRouter()


# ============================================
# PYDANTIC SCHEMAS
# ============================================

class EngagementReferenceCreate(BaseModel):
    """Schema for creating engagement reference"""
    engagement_id: str
    client_id: int
    department: str  # AUD, TAX, ACC, ADV
    manager_id: Optional[int] = None
    partner_id: Optional[int] = None
    prepared_by_id: int
    engagement_start_date: datetime
    engagement_end_date: Optional[datetime] = None
    accounting_period: int = Field(..., ge=2020, le=2100)
    notes: Optional[str] = None
    
    class Config:
        from_attributes = True


class EngagementReferenceUpdate(BaseModel):
    """Schema for updating engagement reference"""
    manager_id: Optional[int] = None
    partner_id: Optional[int] = None
    is_signed: Optional[bool] = None
    engagement_end_date: Optional[datetime] = None
    notes: Optional[str] = None
    
    class Config:
        from_attributes = True


class EngagementReferenceOut(BaseModel):
    """Schema for retrieving engagement reference"""
    id: int
    reference_number: str
    engagement_id: str
    client_id: int
    engagement_code: int
    folio_number: int
    accounting_period: int
    department: str
    client_initials: str
    manager_id: Optional[int] = None
    partner_id: Optional[int] = None
    prepared_by_id: int
    created_date: datetime
    engagement_start_date: datetime
    engagement_end_date: Optional[datetime] = None
    is_active: bool
    is_signed: bool
    updated_date: datetime
    notes: Optional[str] = None
    
    class Config:
        from_attributes = True


class EngagementReferenceListing(BaseModel):
    """Schema for reference listing (staff access)"""
    reference_number: str
    created_date: date
    client_name: str
    engagement_code: int
    engagement_id: str
    manager_name: Optional[str] = None
    partner_name: Optional[str] = None
    prepared_by: str
    department: str
    is_signed: bool
    
    class Config:
        from_attributes = True


class EngagementReferenceStats(BaseModel):
    """Schema for reference statistics"""
    total_references: int
    by_department: Dict[str, int]
    by_year: Dict[int, int]
    signed_references: int
    pending_signature: int
    current_year_count: int


# ============================================
# HELPER FUNCTIONS
# ============================================

def extract_client_initials(client_name: str) -> str:
    """
    Extract initials from client name.
    Example: "Tech Pro Limited" -> "TPL"
    """
    words = client_name.strip().split()
    initials = ''.join([word[0].upper() for word in words if word])
    return initials[:3]  # Limit to 3 characters


def get_next_engagement_code(db: Session, year: int, department: str) -> int:
    """
    Get the next sequential engagement code for the year/department.
    Example: If last_engagement_code is 0001, returns 0002
    """
    counter = db.query(EngagementReferenceCount).filter(
        and_(
            EngagementReferenceCount.year == year,
            EngagementReferenceCount.department == department
        )
    ).first()
    
    if not counter:
        # Create new counter for this year/department
        counter = EngagementReferenceCount(
            year=year,
            department=department,
            last_engagement_code=0
        )
        db.add(counter)
        db.commit()
    
    # Increment and return
    next_code = counter.last_engagement_code + 1
    counter.last_engagement_code = next_code
    db.commit()
    
    return next_code


def format_engagement_code(year: int, code: int) -> str:
    """
    Format engagement code with year prefix.
    Example: year=2026, code=1 -> "2026001"
    """
    return f"{year}{code:06d}"


def get_next_folio_number(db: Session, year: int, department: str) -> int:
    """
    Get the next folio number for the year/department.
    Folio numbers reset annually and are 001-999.
    """
    max_folio = db.query(func.max(EngagementReference.folio_number)).filter(
        and_(
            EngagementReference.accounting_period == year,
            EngagementReference.department == department
        )
    ).scalar()
    
    if max_folio is None:
        return 1
    
    if max_folio >= 999:
        raise HTTPException(
            status_code=400,
            detail=f"Maximum folio numbers (999) reached for {department} in year {year}"
        )
    
    return max_folio + 1


def generate_reference_number(
    client_initials: str,
    department: str,
    engagement_code: str,
    folio_number: int
) -> str:
    """
    Generate complete engagement letter reference.
    Format: IFS/TPL/EL/AUD/20261000/01/26
    
    Components:
    1. IFS - Company identifier
    2. Client initials (3 chars)
    3. EL - Engagement Letter indicator
    4. Department (AUD, TAX, ACC, ADV)
    5. Engagement code (YYYY###)
    6. Folio number (001-999)
    7. Accounting period (YY)
    """
    year = int(str(engagement_code)[:4])
    period_yy = year % 100  # Last 2 digits of year
    
    folio_str = f"{folio_number:03d}"
    
    reference = f"IFS/{client_initials}/EL/{department}/{engagement_code}/{folio_str}/{period_yy}"
    return reference


# ============================================
# API ENDPOINTS
# ============================================

@router.post("/create-reference")
def create_engagement_reference(
    ref_data: EngagementReferenceCreate,
    db: Session = Depends(get_db),
    current_user: User = Depends(has_role(["Admin", "Partner", "Manager"]))
) -> dict:
    """
    Create new engagement letter reference.
    Auto-generates sequential engagement code and folio number.
    
    Reference Format: IFS/TPL/EL/AUD/20261000/01/26
    
    Required Roles: Admin, Partner, Manager
    
    Returns: Created reference with all components
    
    Example:
    ```
    POST /api/v1/engagement-referencing/create-reference
    {
      "engagement_id": "A2025-ABC1",
      "client_id": 1,
      "department": "AUD",
      "manager_id": 5,
      "partner_id": 3,
      "prepared_by_id": 2,
      "engagement_start_date": "2025-11-27T00:00:00",
      "engagement_end_date": "2026-03-31T00:00:00",
      "accounting_period": 2025,
      "notes": "Annual audit engagement"
    }
    ```
    """
    # Validate client exists
    client = db.query(Client).filter(Client.id == ref_data.client_id).first()
    if not client:
        raise HTTPException(status_code=404, detail="Client not found")
    
    # Validate engagement exists
    engagement = db.query(Engagement).filter(Engagement.id == ref_data.engagement_id).first()
    if not engagement:
        raise HTTPException(status_code=404, detail="Engagement not found")
    
    # Check if reference already exists for this engagement
    existing_ref = db.query(EngagementReference).filter(
        EngagementReference.engagement_id == ref_data.engagement_id
    ).first()
    if existing_ref:
        raise HTTPException(
            status_code=400,
            detail=f"Reference already exists for this engagement: {existing_ref.reference_number}"
        )
    
    # Validate department
    valid_departments = ["AUD", "TAX", "ACC", "ADV"]
    if ref_data.department not in valid_departments:
        raise HTTPException(
            status_code=400,
            detail=f"Invalid department. Must be one of: {', '.join(valid_departments)}"
        )
    
    # Extract client initials
    client_initials = extract_client_initials(client.name)
    
    # Get next engagement code
    year = ref_data.accounting_period
    next_code = get_next_engagement_code(db, year, ref_data.department)
    engagement_code = format_engagement_code(year, next_code)
    
    # Get next folio number
    folio_number = get_next_folio_number(db, year, ref_data.department)
    
    # Generate full reference number
    reference_number = generate_reference_number(
        client_initials,
        ref_data.department,
        engagement_code,
        folio_number
    )
    
    # Create reference record
    db_reference = EngagementReference(
        engagement_id=ref_data.engagement_id,
        client_id=ref_data.client_id,
        reference_number=reference_number,
        engagement_code=next_code,
        folio_number=folio_number,
        accounting_period=year,
        department=ref_data.department,
        client_initials=client_initials,
        manager_id=ref_data.manager_id,
        partner_id=ref_data.partner_id,
        prepared_by_id=ref_data.prepared_by_id,
        engagement_start_date=ref_data.engagement_start_date,
        engagement_end_date=ref_data.engagement_end_date,
        notes=ref_data.notes
    )
    
    db.add(db_reference)
    db.commit()
    db.refresh(db_reference)
    
    return {
        "status": "success",
        "message": "Engagement reference created successfully",
        "reference": EngagementReferenceOut.from_orm(db_reference),
        "reference_number": reference_number,
        "breakdown": {
            "company_id": "IFS",
            "client_initials": client_initials,
            "engagement_letter_indicator": "EL",
            "department": ref_data.department,
            "engagement_code": engagement_code,
            "folio_number": f"{folio_number:02d}",
            "accounting_period": f"{year % 100:02d}"
        }
    }


@router.get("/reference/{reference_number}")
def get_engagement_reference(
    reference_number: str,
    db: Session = Depends(get_db),
    current_user: User = Depends(has_role(["Admin", "Partner", "Manager", "Senior Associate", "Associate"]))
) -> dict:
    """
    Get engagement reference details by reference number.
    
    Required Roles: Admin, Partner, Manager, Senior Associate, Associate
    
    Example:
    GET /api/v1/engagement-referencing/reference/IFS/TPL/EL/AUD/2026001/01/26
    
    Returns: Full engagement reference with client and personnel details
    """
    ref = db.query(EngagementReference).filter(
        EngagementReference.reference_number == reference_number
    ).first()
    
    if not ref:
        raise HTTPException(status_code=404, detail="Reference not found")
    
    # Get related entities
    client = db.query(Client).filter(Client.id == ref.client_id).first()
    manager = db.query(User).filter(User.id == ref.manager_id).first() if ref.manager_id else None
    partner = db.query(User).filter(User.id == ref.partner_id).first() if ref.partner_id else None
    prepared_by = db.query(User).filter(User.id == ref.prepared_by_id).first()
    
    return {
        "status": "success",
        "reference": EngagementReferenceOut.from_orm(ref),
        "client_name": client.name if client else None,
        "manager_name": manager.name if manager else None,
        "partner_name": partner.name if partner else None,
        "prepared_by_name": prepared_by.name if prepared_by else None
    }


@router.get("/engagement/{engagement_id}/reference")
def get_reference_by_engagement(
    engagement_id: str,
    db: Session = Depends(get_db),
    current_user: User = Depends(has_role(["Admin", "Partner", "Manager", "Senior Associate", "Associate"]))
) -> dict:
    """
    Get engagement reference by engagement ID.
    
    Required Roles: Admin, Partner, Manager, Senior Associate, Associate
    
    Example:
    GET /api/v1/engagement-referencing/engagement/A2025-ABC1/reference
    """
    ref = db.query(EngagementReference).filter(
        EngagementReference.engagement_id == engagement_id
    ).first()
    
    if not ref:
        raise HTTPException(status_code=404, detail="No reference found for this engagement")
    
    return {
        "status": "success",
        "reference": EngagementReferenceOut.from_orm(ref)
    }


@router.get("/department/{department}/references")
def get_department_references(
    department: str,
    year: Optional[int] = None,
    is_signed: Optional[bool] = None,
    db: Session = Depends(get_db),
    current_user: User = Depends(has_role(["Admin", "Partner", "Manager"]))
) -> dict:
    """
    Get all engagement references for a department.
    Can filter by year and signature status.
    
    Required Roles: Admin, Partner, Manager
    
    Query Parameters:
    - department: AUD, TAX, ACC, ADV
    - year: Optional accounting period (e.g., 2025)
    - is_signed: Optional boolean (true/false)
    
    Example:
    GET /api/v1/engagement-referencing/department/AUD/references?year=2025&is_signed=false
    
    Returns: List of references with client details
    """
    valid_departments = ["AUD", "TAX", "ACC", "ADV"]
    if department not in valid_departments:
        raise HTTPException(
            status_code=400,
            detail=f"Invalid department. Must be one of: {', '.join(valid_departments)}"
        )
    
    query = db.query(EngagementReference).filter(
        EngagementReference.department == department
    )
    
    if year:
        query = query.filter(EngagementReference.accounting_period == year)
    
    if is_signed is not None:
        query = query.filter(EngagementReference.is_signed == is_signed)
    
    references = query.order_by(EngagementReference.created_date.desc()).all()
    
    # Enrich with client and user names
    result = []
    for ref in references:
        client = db.query(Client).filter(Client.id == ref.client_id).first()
        manager = db.query(User).filter(User.id == ref.manager_id).first() if ref.manager_id else None
        partner = db.query(User).filter(User.id == ref.partner_id).first() if ref.partner_id else None
        prepared_by = db.query(User).filter(User.id == ref.prepared_by_id).first()
        
        result.append({
            "reference_number": ref.reference_number,
            "created_date": ref.created_date.date(),
            "client_name": client.name if client else None,
            "engagement_code": ref.engagement_code,
            "engagement_id": ref.engagement_id,
            "manager_name": manager.name if manager else None,
            "partner_name": partner.name if partner else None,
            "prepared_by": prepared_by.name if prepared_by else None,
            "department": ref.department,
            "is_signed": ref.is_signed
        })
    
    return {
        "status": "success",
        "count": len(result),
        "department": department,
        "filters": {
            "year": year,
            "is_signed": is_signed
        },
        "references": result
    }


@router.get("/listing")
def get_engagement_reference_listing(
    department: Optional[str] = None,
    year: Optional[int] = None,
    is_signed: Optional[bool] = None,
    manager_id: Optional[int] = None,
    partner_id: Optional[int] = None,
    db: Session = Depends(get_db),
    current_user: User = Depends(has_role(["Admin", "Partner", "Manager", "Senior Associate"]))
) -> dict:
    """
    Get engagement reference listing for all staff access.
    
    Shows: Date, Client Name, Engagement Code, Reference #, Manager, Partner, Prepared By
    
    Required Roles: Admin, Partner, Manager, Senior Associate
    
    Query Parameters (all optional):
    - department: AUD, TAX, ACC, ADV
    - year: Accounting period (e.g., 2025)
    - is_signed: true/false
    - manager_id: Filter by manager
    - partner_id: Filter by partner
    
    Example:
    GET /api/v1/engagement-referencing/listing?department=AUD&year=2025
    
    Returns: Comprehensive listing with all reference details
    """
    query = db.query(EngagementReference)
    
    # Apply filters
    if department:
        query = query.filter(EngagementReference.department == department)
    if year:
        query = query.filter(EngagementReference.accounting_period == year)
    if is_signed is not None:
        query = query.filter(EngagementReference.is_signed == is_signed)
    if manager_id:
        query = query.filter(EngagementReference.manager_id == manager_id)
    if partner_id:
        query = query.filter(EngagementReference.partner_id == partner_id)
    
    # Access control: Non-admin users can only see their own references
    if current_user.role != "Admin":
        query = query.filter(
            or_(
                EngagementReference.manager_id == current_user.id,
                EngagementReference.partner_id == current_user.id,
                EngagementReference.prepared_by_id == current_user.id
            )
        )
    
    references = query.order_by(EngagementReference.created_date.desc()).all()
    
    # Build listing
    listing = []
    for ref in references:
        client = db.query(Client).filter(Client.id == ref.client_id).first()
        manager = db.query(User).filter(User.id == ref.manager_id).first() if ref.manager_id else None
        partner = db.query(User).filter(User.id == ref.partner_id).first() if ref.partner_id else None
        prepared_by = db.query(User).filter(User.id == ref.prepared_by_id).first()
        
        listing.append({
            "date": ref.created_date.date(),
            "client_name": client.name if client else "Unknown",
            "engagement_code": ref.engagement_code,
            "reference_number": ref.reference_number,
            "manager": manager.name if manager else "-",
            "partner": partner.name if partner else "-",
            "prepared_by": prepared_by.name if prepared_by else "-",
            "department": ref.department,
            "is_signed": ref.is_signed,
            "engagement_id": ref.engagement_id
        })
    
    # Generate statistics
    total_count = len(listing)
    signed_count = sum(1 for ref in listing if ref["is_signed"])
    pending_count = total_count - signed_count
    
    by_department = {}
    for ref in listing:
        dept = ref["department"]
        by_department[dept] = by_department.get(dept, 0) + 1
    
    return {
        "status": "success",
        "summary": {
            "total_references": total_count,
            "signed": signed_count,
            "pending_signature": pending_count,
            "by_department": by_department
        },
        "filters_applied": {
            "department": department,
            "year": year,
            "is_signed": is_signed,
            "manager_id": manager_id,
            "partner_id": partner_id
        },
        "listing": listing
    }


@router.put("/reference/{reference_id}")
def update_engagement_reference(
    reference_id: int,
    update_data: EngagementReferenceUpdate,
    db: Session = Depends(get_db),
    current_user: User = Depends(has_role(["Admin", "Partner", "Manager"]))
) -> dict:
    """
    Update engagement reference (sign, update personnel, notes, etc.).
    
    Required Roles: Admin, Partner, Manager
    
    Updateable Fields:
    - manager_id: Change assigned manager
    - partner_id: Change assigned partner
    - is_signed: Mark as signed (true/false)
    - engagement_end_date: Update end date
    - notes: Add/update notes
    
    Example:
    PUT /api/v1/engagement-referencing/reference/1
    {
      "is_signed": true,
      "notes": "Reference signed by partner on 2025-11-27"
    }
    
    Returns: Updated reference with timestamp
    """
    ref = db.query(EngagementReference).filter(EngagementReference.id == reference_id).first()
    if not ref:
        raise HTTPException(status_code=404, detail="Reference not found")
    
    # Update fields
    if update_data.manager_id is not None:
        ref.manager_id = update_data.manager_id
    if update_data.partner_id is not None:
        ref.partner_id = update_data.partner_id
    if update_data.is_signed is not None:
        ref.is_signed = update_data.is_signed
    if update_data.engagement_end_date is not None:
        ref.engagement_end_date = update_data.engagement_end_date
    if update_data.notes is not None:
        ref.notes = update_data.notes
    
    db.commit()
    db.refresh(ref)
    
    return {
        "status": "success",
        "message": "Reference updated successfully",
        "reference": EngagementReferenceOut.from_orm(ref),
        "updated_at": ref.updated_date
    }


@router.get("/statistics")
def get_reference_statistics(
    year: Optional[int] = None,
    db: Session = Depends(get_db),
    current_user: User = Depends(has_role(["Admin", "Partner", "Manager"]))
) -> dict:
    """
    Get engagement reference statistics by department and year.
    
    Required Roles: Admin, Partner, Manager
    
    Query Parameters:
    - year: Optional accounting period
    
    Example:
    GET /api/v1/engagement-referencing/statistics?year=2025
    
    Returns: Statistics including counts by department, signed status, folio usage
    """
    query = db.query(EngagementReference)
    
    if year:
        query = query.filter(EngagementReference.accounting_period == year)
    
    references = query.all()
    
    # Calculate statistics
    total = len(references)
    signed = sum(1 for r in references if r.is_signed)
    pending = total - signed
    
    by_department = {}
    by_year = {}
    signed_by_dept = {}
    
    for ref in references:
        # By department
        dept = ref.department
        by_department[dept] = by_department.get(dept, 0) + 1
        signed_by_dept[dept] = signed_by_dept.get(dept, 0) + (1 if ref.is_signed else 0)
        
        # By year
        yr = ref.accounting_period
        by_year[yr] = by_year.get(yr, 0) + 1
    
    return {
        "status": "success",
        "statistics": {
            "total_references": total,
            "signed_references": signed,
            "pending_signature": pending,
            "signature_rate": f"{(signed/total*100) if total > 0 else 0:.1f}%",
            "by_department": by_department,
            "signed_by_department": signed_by_dept,
            "by_year": by_year,
            "current_year": datetime.now().year
        }
    }


@router.get("/folio-usage/{department}/{year}")
def get_folio_usage(
    department: str,
    year: int,
    db: Session = Depends(get_db),
    current_user: User = Depends(has_role(["Admin", "Partner", "Manager"]))
) -> dict:
    """
    Get folio number usage for a department in a specific year.
    Shows which folio numbers are in use (01-99).
    
    Required Roles: Admin, Partner, Manager
    
    Parameters:
    - department: AUD, TAX, ACC, ADV
    - year: Accounting period (e.g., 2025)
    
    Example:
    GET /api/v1/engagement-referencing/folio-usage/AUD/2025
    
    Returns: Used and available folio numbers
    """
    valid_departments = ["AUD", "TAX", "ACC", "ADV"]
    if department not in valid_departments:
        raise HTTPException(
            status_code=400,
            detail=f"Invalid department. Must be one of: {', '.join(valid_departments)}"
        )
    
    references = db.query(EngagementReference).filter(
        and_(
            EngagementReference.department == department,
            EngagementReference.accounting_period == year
        )
    ).all()
    
    used_folios = sorted([ref.folio_number for ref in references])
    available_folios = [i for i in range(1, 1000) if i not in used_folios]
    
    return {
        "status": "success",
        "department": department,
        "year": year,
        "total_used": len(used_folios),
        "total_available": len(available_folios),
        "used_folios": used_folios,
        "available_folios": available_folios[:10],  # Show first 10 available
        "next_available_folio": available_folios[0] if available_folios else None
    }


@router.post("/export/department-listing")
def export_department_listing(
    department: str,
    year: Optional[int] = None,
    db: Session = Depends(get_db),
    current_user: User = Depends(has_role(["Admin", "Partner", "Manager"]))
) -> dict:
    """
    Export engagement reference listing for department (for reports/Excel).
    
    Required Roles: Admin, Partner, Manager
    
    Parameters:
    - department: AUD, TAX, ACC, ADV
    - year: Optional accounting period
    
    Example:
    POST /api/v1/engagement-referencing/export/department-listing
    {
      "department": "AUD",
      "year": 2025
    }
    
    Returns: CSV-formatted data ready for export
    """
    valid_departments = ["AUD", "TAX", "ACC", "ADV"]
    if department not in valid_departments:
        raise HTTPException(
            status_code=400,
            detail=f"Invalid department. Must be one of: {', '.join(valid_departments)}"
        )
    
    query = db.query(EngagementReference).filter(
        EngagementReference.department == department
    )
    
    if year:
        query = query.filter(EngagementReference.accounting_period == year)
    
    references = query.order_by(EngagementReference.created_date.asc()).all()
    
    # Build export data
    export_data = []
    for ref in references:
        client = db.query(Client).filter(Client.id == ref.client_id).first()
        manager = db.query(User).filter(User.id == ref.manager_id).first() if ref.manager_id else None
        partner = db.query(User).filter(User.id == ref.partner_id).first() if ref.partner_id else None
        prepared_by = db.query(User).filter(User.id == ref.prepared_by_id).first()
        
        export_data.append({
            "Date": ref.created_date.strftime("%Y-%m-%d"),
            "Client Name": client.name if client else "-",
            "Engagement Code": f"{ref.engagement_code:06d}",
            "Reference Number": ref.reference_number,
            "Manager": manager.name if manager else "-",
            "Partner": partner.name if partner else "-",
            "Prepared By": prepared_by.name if prepared_by else "-",
            "Status": "Signed" if ref.is_signed else "Pending Signature"
        })
    
    return {
        "status": "success",
        "department": department,
        "year": year,
        "count": len(export_data),
        "format": "CSV",
        "headers": ["Date", "Client Name", "Engagement Code", "Reference Number", "Manager", "Partner", "Prepared By", "Status"],
        "data": export_data
    }

