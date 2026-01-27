# fixed_assets.py - Fixed Asset Register Module with Chart of Accounts Integration
from datetime import datetime, timedelta
from typing import List, Optional
from fastapi import APIRouter, Depends, HTTPException, status, Query
from sqlalchemy.orm import Session
from sqlalchemy import func, and_

from database import get_db
from models import FixedAsset, FixedAssetDepreciation, FixedAssetCategory, ChartOfAccount
from schemas import (
    FixedAssetCreate, FixedAssetOut, FixedAssetUpdate,
    FixedAssetDepreciationOut, FixedAssetCategoryOut,
    FixedAssetRegisterSummary, FixedAssetSummaryByCategory
)
from security import User, has_role
from config import settings

router = APIRouter()

# --- 1. FIXED ASSET CATEGORY MANAGEMENT ---

@router.post("/categories", response_model=FixedAssetCategoryOut, status_code=status.HTTP_201_CREATED)
def create_asset_category(
    category_data: dict,
    db: Session = Depends(get_db),
    current_user: User = Depends(has_role(["Partner", "Manager"]))
):
    """
    POST /api/v1/accounting/categories - Create fixed asset category.
    Must link to valid Chart of Accounts code.
    """
    # Verify Chart of Accounts code exists
    coa_record = db.query(ChartOfAccount).filter(
        ChartOfAccount.account_code == category_data.get("chart_of_accounts_code")
    ).first()
    
    if not coa_record:
        raise HTTPException(
            status_code=400,
            detail=f"Chart of Accounts code {category_data.get('chart_of_accounts_code')} not found"
        )
    
    if coa_record.account_type != "Fixed Asset":
        raise HTTPException(
            status_code=400,
            detail="Chart of Accounts code must be of type 'Fixed Asset'"
        )
    
    existing = db.query(FixedAssetCategory).filter(
        FixedAssetCategory.category_name == category_data.get("category_name")
    ).first()
    
    if existing:
        raise HTTPException(status_code=400, detail="Category already exists")
    
    category = FixedAssetCategory(
        category_name=category_data.get("category_name"),
        category_code=category_data.get("category_code"),
        chart_of_accounts_code=category_data.get("chart_of_accounts_code"),
        description=category_data.get("description"),
        useful_life_years=category_data.get("useful_life_years", 5),
        salvage_percentage=category_data.get("salvage_percentage", 10.0),
        depreciation_method=category_data.get("depreciation_method", "Straight-Line")
    )
    
    db.add(category)
    db.commit()
    db.refresh(category)
    return category

@router.get("/categories", response_model=List[FixedAssetCategoryOut])
def list_asset_categories(
    db: Session = Depends(get_db),
    current_user: User = Depends(has_role(settings.ROLES))
):
    """
    GET /api/v1/accounting/categories - List all fixed asset categories.
    """
    return db.query(FixedAssetCategory).all()

@router.get("/categories/{category_id}", response_model=FixedAssetCategoryOut)
def get_asset_category(
    category_id: int,
    db: Session = Depends(get_db),
    current_user: User = Depends(has_role(settings.ROLES))
):
    """
    GET /api/v1/accounting/categories/{category_id} - Get category details.
    """
    category = db.query(FixedAssetCategory).filter(FixedAssetCategory.id == category_id).first()
    if not category:
        raise HTTPException(status_code=404, detail="Category not found")
    return category

# --- 2. FIXED ASSET REGISTER MANAGEMENT ---

@router.post("/assets", response_model=FixedAssetOut, status_code=status.HTTP_201_CREATED)
def register_fixed_asset(
    asset_data: FixedAssetCreate,
    db: Session = Depends(get_db),
    current_user: User = Depends(has_role(["Partner", "Manager", "Support Staff"]))
):
    """
    POST /api/v1/accounting/assets - Register a new fixed asset.
    Requires asset category and acquisition details.
    """
    # Verify category exists
    category = db.query(FixedAssetCategory).filter(
        FixedAssetCategory.id == asset_data.category_id
    ).first()
    
    if not category:
        raise HTTPException(status_code=404, detail="Asset category not found")
    
    # Verify acquisition date is not in future
    if asset_data.acquisition_date > datetime.now():
        raise HTTPException(status_code=400, detail="Acquisition date cannot be in future")
    
    # Generate asset code
    last_asset = db.query(FixedAsset).filter(
        FixedAsset.category_id == asset_data.category_id
    ).order_by(FixedAsset.id.desc()).first()
    
    asset_sequence = (last_asset.asset_code.split("-")[-1] if last_asset else "0")
    try:
        next_sequence = int(asset_sequence) + 1
    except:
        next_sequence = 1
    
    asset_code = f"{category.category_code}-{next_sequence:04d}"
    
    # Calculate depreciation details
    useful_life = category.useful_life_years
    salvage_rate = category.salvage_percentage / 100
    salvage_value = asset_data.acquisition_cost * salvage_rate
    depreciable_amount = asset_data.acquisition_cost - salvage_value
    
    if useful_life > 0:
        annual_depreciation = depreciable_amount / useful_life
    else:
        annual_depreciation = 0
    
    asset = FixedAsset(
        asset_code=asset_code,
        asset_name=asset_data.asset_name,
        description=asset_data.description,
        category_id=asset_data.category_id,
        acquisition_date=asset_data.acquisition_date,
        acquisition_cost=asset_data.acquisition_cost,
        location=asset_data.location,
        serial_number=asset_data.serial_number,
        supplier=asset_data.supplier,
        invoice_number=asset_data.invoice_number,
        useful_life_years=useful_life,
        salvage_value=salvage_value,
        depreciable_amount=depreciable_amount,
        annual_depreciation=annual_depreciation,
        depreciation_method=category.depreciation_method,
        asset_status="Active",
        registered_by_user_id=current_user.id,
        registration_date=datetime.now()
    )
    
    db.add(asset)
    db.commit()
    db.refresh(asset)
    return asset

@router.get("/assets", response_model=List[FixedAssetOut])
def list_fixed_assets(
    skip: int = 0,
    limit: int = 100,
    category_id: Optional[int] = Query(None),
    status_filter: Optional[str] = Query(None),
    db: Session = Depends(get_db),
    current_user: User = Depends(has_role(settings.ROLES))
):
    """
    GET /api/v1/accounting/assets - List all fixed assets with filtering.
    Query parameters:
      - category_id: Filter by category
      - status_filter: Filter by status (Active, Disposed, Inactive)
    """
    query = db.query(FixedAsset)
    
    if category_id:
        query = query.filter(FixedAsset.category_id == category_id)
    
    if status_filter:
        query = query.filter(FixedAsset.asset_status == status_filter)
    
    return query.offset(skip).limit(limit).all()

@router.get("/assets/{asset_id}", response_model=FixedAssetOut)
def get_fixed_asset(
    asset_id: int,
    db: Session = Depends(get_db),
    current_user: User = Depends(has_role(settings.ROLES))
):
    """
    GET /api/v1/accounting/assets/{asset_id} - Get fixed asset details.
    """
    asset = db.query(FixedAsset).filter(FixedAsset.id == asset_id).first()
    if not asset:
        raise HTTPException(status_code=404, detail="Asset not found")
    return asset

@router.patch("/assets/{asset_id}", response_model=FixedAssetOut)
def update_fixed_asset(
    asset_id: int,
    update_data: FixedAssetUpdate,
    db: Session = Depends(get_db),
    current_user: User = Depends(has_role(["Partner", "Manager"]))
):
    """
    PATCH /api/v1/accounting/assets/{asset_id} - Update asset details.
    Can update location, status, notes.
    """
    asset = db.query(FixedAsset).filter(FixedAsset.id == asset_id).first()
    if not asset:
        raise HTTPException(status_code=404, detail="Asset not found")
    
    if update_data.location:
        asset.location = update_data.location
    
    if update_data.asset_status:
        asset.asset_status = update_data.asset_status
    
    if update_data.notes:
        asset.notes = update_data.notes
    
    asset.last_updated_date = datetime.now()
    asset.last_updated_by_user_id = current_user.id
    
    db.commit()
    db.refresh(asset)
    return asset

# --- 3. DEPRECIATION MANAGEMENT ---

@router.post("/assets/{asset_id}/depreciation", response_model=FixedAssetDepreciationOut, status_code=status.HTTP_201_CREATED)
def record_depreciation(
    asset_id: int,
    depreciation_data: dict,
    db: Session = Depends(get_db),
    current_user: User = Depends(has_role(["Partner", "Manager"]))
):
    """
    POST /api/v1/accounting/assets/{asset_id}/depreciation - Record depreciation.
    """
    asset = db.query(FixedAsset).filter(FixedAsset.id == asset_id).first()
    if not asset:
        raise HTTPException(status_code=404, detail="Asset not found")
    
    if asset.asset_status != "Active":
        raise HTTPException(status_code=400, detail="Cannot depreciate inactive asset")
    
    # Check if depreciation already recorded for this period
    period_year = depreciation_data.get("period_year")
    period_month = depreciation_data.get("period_month")
    
    existing = db.query(FixedAssetDepreciation).filter(
        and_(
            FixedAssetDepreciation.asset_id == asset_id,
            FixedAssetDepreciation.period_year == period_year,
            FixedAssetDepreciation.period_month == period_month
        )
    ).first()
    
    if existing:
        raise HTTPException(status_code=400, detail="Depreciation already recorded for this period")
    
    # Calculate depreciation amount
    depreciation_amount = depreciation_data.get("depreciation_amount", asset.annual_depreciation / 12)
    
    # Get accumulated depreciation
    total_depreciation = db.query(func.sum(FixedAssetDepreciation.depreciation_amount)).filter(
        FixedAssetDepreciation.asset_id == asset_id
    ).scalar() or 0
    
    accumulated_depreciation = total_depreciation + depreciation_amount
    book_value = asset.acquisition_cost - accumulated_depreciation
    
    depreciation = FixedAssetDepreciation(
        asset_id=asset_id,
        period_year=period_year,
        period_month=period_month,
        depreciation_amount=depreciation_amount,
        accumulated_depreciation=accumulated_depreciation,
        book_value=book_value,
        recorded_date=datetime.now(),
        recorded_by_user_id=current_user.id
    )
    
    db.add(depreciation)
    db.commit()
    db.refresh(depreciation)
    return depreciation

@router.get("/assets/{asset_id}/depreciation", response_model=List[FixedAssetDepreciationOut])
def get_asset_depreciation_history(
    asset_id: int,
    db: Session = Depends(get_db),
    current_user: User = Depends(has_role(settings.ROLES))
):
    """
    GET /api/v1/accounting/assets/{asset_id}/depreciation - Get depreciation history.
    """
    asset = db.query(FixedAsset).filter(FixedAsset.id == asset_id).first()
    if not asset:
        raise HTTPException(status_code=404, detail="Asset not found")
    
    return db.query(FixedAssetDepreciation).filter(
        FixedAssetDepreciation.asset_id == asset_id
    ).order_by(FixedAssetDepreciation.recorded_date.desc()).all()

# --- 4. FIXED ASSET REGISTER REPORTING ---

@router.get("/register/summary", response_model=FixedAssetRegisterSummary)
def get_fixed_asset_register_summary(
    db: Session = Depends(get_db),
    current_user: User = Depends(has_role(settings.ROLES))
):
    """
    GET /api/v1/accounting/register/summary - Get fixed asset register summary.
    Returns total assets, values, and depreciation status.
    """
    total_assets = db.query(func.count(FixedAsset.id)).scalar()
    active_assets = db.query(func.count(FixedAsset.id)).filter(
        FixedAsset.asset_status == "Active"
    ).scalar()
    
    total_acquisition_cost = db.query(func.sum(FixedAsset.acquisition_cost)).scalar() or 0
    total_depreciation = db.query(func.sum(FixedAssetDepreciation.depreciation_amount)).scalar() or 0
    total_book_value = total_acquisition_cost - total_depreciation
    
    return FixedAssetRegisterSummary(
        total_assets=total_assets,
        active_assets=active_assets,
        total_acquisition_cost=total_acquisition_cost,
        total_accumulated_depreciation=total_depreciation,
        total_book_value=total_book_value
    )

@router.get("/register/by-category", response_model=List[FixedAssetSummaryByCategory])
def get_assets_by_category(
    db: Session = Depends(get_db),
    current_user: User = Depends(has_role(settings.ROLES))
):
    """
    GET /api/v1/accounting/register/by-category - Get fixed assets summary by category.
    """
    categories = db.query(FixedAssetCategory).all()
    
    summaries = []
    for category in categories:
        category_assets = db.query(FixedAsset).filter(
            FixedAsset.category_id == category.id
        ).all()
        
        total_cost = sum(asset.acquisition_cost for asset in category_assets)
        total_depreciation = sum(
            db.query(func.sum(FixedAssetDepreciation.depreciation_amount)).filter(
                FixedAssetDepreciation.asset_id == asset.id
            ).scalar() or 0
            for asset in category_assets
        )
        
        book_value = total_cost - total_depreciation
        
        summaries.append(FixedAssetSummaryByCategory(
            category_id=category.id,
            category_name=category.category_name,
            category_code=category.category_code,
            chart_of_accounts_code=category.chart_of_accounts_code,
            number_of_assets=len(category_assets),
            total_acquisition_cost=total_cost,
            total_accumulated_depreciation=total_depreciation,
            total_book_value=book_value,
            depreciation_method=category.depreciation_method,
            useful_life_years=category.useful_life_years
        ))
    
    return summaries

@router.get("/register/by-location")
def get_assets_by_location(
    db: Session = Depends(get_db),
    current_user: User = Depends(has_role(settings.ROLES))
):
    """
    GET /api/v1/accounting/register/by-location - Get assets summary by location.
    """
    locations = db.query(FixedAsset.location).distinct().all()
    
    summary = []
    for location_tuple in locations:
        location = location_tuple[0]
        if not location:
            continue
        
        assets_in_location = db.query(FixedAsset).filter(
            FixedAsset.location == location
        ).all()
        
        total_cost = sum(asset.acquisition_cost for asset in assets_in_location)
        
        summary.append({
            "location": location,
            "number_of_assets": len(assets_in_location),
            "total_acquisition_cost": total_cost
        })
    
    return summary

@router.get("/register/aged-assets")
def get_aged_assets(
    age_threshold_years: int = Query(5),
    db: Session = Depends(get_db),
    current_user: User = Depends(has_role(settings.ROLES))
):
    """
    GET /api/v1/accounting/register/aged-assets - Get assets older than threshold.
    Query parameter: age_threshold_years (default: 5)
    """
    threshold_date = datetime.now() - timedelta(days=age_threshold_years * 365)
    
    aged_assets = db.query(FixedAsset).filter(
        FixedAsset.acquisition_date < threshold_date,
        FixedAsset.asset_status == "Active"
    ).all()
    
    return [
        {
            "asset_id": asset.id,
            "asset_code": asset.asset_code,
            "asset_name": asset.asset_name,
            "acquisition_date": asset.acquisition_date,
            "age_years": (datetime.now() - asset.acquisition_date).days / 365,
            "acquisition_cost": asset.acquisition_cost,
            "category": asset.category.category_name if asset.category else None
        }
        for asset in aged_assets
    ]

@router.get("/register/low-book-value")
def get_low_book_value_assets(
    percentage_threshold: float = Query(20.0),
    db: Session = Depends(get_db),
    current_user: User = Depends(has_role(settings.ROLES))
):
    """
    GET /api/v1/accounting/register/low-book-value - Get assets with low remaining value.
    Query parameter: percentage_threshold (default: 20% of original cost)
    """
    assets = db.query(FixedAsset).filter(
        FixedAsset.asset_status == "Active"
    ).all()
    
    low_value_assets = []
    for asset in assets:
        total_depreciation = db.query(func.sum(FixedAssetDepreciation.depreciation_amount)).filter(
            FixedAssetDepreciation.asset_id == asset.id
        ).scalar() or 0
        
        book_value = asset.acquisition_cost - total_depreciation
        book_value_percentage = (book_value / asset.acquisition_cost * 100) if asset.acquisition_cost > 0 else 0
        
        if book_value_percentage < percentage_threshold:
            low_value_assets.append({
                "asset_id": asset.id,
                "asset_code": asset.asset_code,
                "asset_name": asset.asset_name,
                "acquisition_cost": asset.acquisition_cost,
                "accumulated_depreciation": total_depreciation,
                "book_value": book_value,
                "book_value_percentage": round(book_value_percentage, 2)
            })
    
    return low_value_assets

@router.delete("/assets/{asset_id}/dispose", status_code=status.HTTP_200_OK)
def dispose_fixed_asset(
    asset_id: int,
    disposal_data: dict,
    db: Session = Depends(get_db),
    current_user: User = Depends(has_role(["Partner", "Manager"]))
):
    """
    DELETE /api/v1/accounting/assets/{asset_id}/dispose - Mark asset as disposed.
    """
    asset = db.query(FixedAsset).filter(FixedAsset.id == asset_id).first()
    if not asset:
        raise HTTPException(status_code=404, detail="Asset not found")
    
    asset.asset_status = "Disposed"
    asset.disposal_date = disposal_data.get("disposal_date", datetime.now())
    asset.disposal_value = disposal_data.get("disposal_value", 0)
    asset.disposal_notes = disposal_data.get("disposal_notes")
    asset.last_updated_date = datetime.now()
    asset.last_updated_by_user_id = current_user.id
    
    db.commit()
    db.refresh(asset)
    
    return {
        "message": "Asset marked as disposed",
        "asset_id": asset_id,
        "asset_code": asset.asset_code,
        "disposal_date": asset.disposal_date,
        "disposal_value": asset.disposal_value
    }
