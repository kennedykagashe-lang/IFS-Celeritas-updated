# api/inventory.py - Inventory Management & Year-End Count Module
"""
Inventory Management Module for IFS Celeritas
Handles:
- Client inventory applicability tracking
- Year-end inventory count reports (Excel, CSV, PDF, Scanned PDF, Word, Images)
- Inventory valuation methods (FIFO, LIFO, Weighted Average, Specific ID)
- Stock count verification and reconciliation
- Inventory audit procedures support
- OCR for scanned documents and images
- Multi-format document processing
"""

from datetime import datetime, date
from typing import List, Optional, Dict, Any
from fastapi import APIRouter, Depends, HTTPException, status, Query, UploadFile, File, Form
from sqlalchemy.orm import Session, relationship
from sqlalchemy import Column, Integer, String, Float, Boolean, DateTime, Date, Text, ForeignKey, Enum as SQLEnum
from pydantic import BaseModel, Field
from enum import Enum
import uuid
import os

# Absolute imports
from database import get_db, Base
from models import Client, Engagement
from security import User, has_role
from config import settings

# Document processing utilities
from document_processing_utils import (
    detect_document_type, extract_document_data, assess_data_quality,
    clean_extracted_data, CleaningIntensity, DocumentType, DataQuality,
    get_supported_formats
)

router = APIRouter()


# =============================================================================
# ENUMS
# =============================================================================

class InventoryValuationMethod(str, Enum):
    """Inventory valuation methods per IAS 2"""
    FIFO = "FIFO"  # First In, First Out
    WEIGHTED_AVERAGE = "WEIGHTED_AVERAGE"  # Weighted Average Cost
    SPECIFIC_IDENTIFICATION = "SPECIFIC_IDENTIFICATION"  # For unique items
    STANDARD_COST = "STANDARD_COST"  # Manufacturing
    RETAIL_METHOD = "RETAIL_METHOD"  # Retail inventory


class InventoryCategory(str, Enum):
    """Types of inventory"""
    RAW_MATERIALS = "RAW_MATERIALS"
    WORK_IN_PROGRESS = "WORK_IN_PROGRESS"
    FINISHED_GOODS = "FINISHED_GOODS"
    MERCHANDISE = "MERCHANDISE"
    CONSUMABLES = "CONSUMABLES"
    SPARE_PARTS = "SPARE_PARTS"
    PACKAGING_MATERIALS = "PACKAGING_MATERIALS"
    GOODS_IN_TRANSIT = "GOODS_IN_TRANSIT"
    CONSIGNMENT_STOCK = "CONSIGNMENT_STOCK"
    OTHER = "OTHER"


class ReportFileType(str, Enum):
    """Supported file types for inventory reports"""
    EXCEL = "EXCEL"  # .xlsx, .xls
    CSV = "CSV"  # .csv
    PDF = "PDF"  # .pdf
    SCANNED_PDF = "SCANNED_PDF"  # Scanned documents


class CountStatus(str, Enum):
    """Status of inventory count"""
    PENDING = "PENDING"
    IN_PROGRESS = "IN_PROGRESS"
    COMPLETED = "COMPLETED"
    VERIFIED = "VERIFIED"
    RECONCILED = "RECONCILED"
    APPROVED = "APPROVED"


# =============================================================================
# DATABASE MODELS
# =============================================================================

class ClientInventorySettings(Base):
    """Tracks whether inventory is applicable to a client and settings"""
    __tablename__ = "client_inventory_settings"
    
    id = Column(Integer, primary_key=True, index=True)
    client_id = Column(Integer, ForeignKey("clients.id"), unique=True, nullable=False)
    
    # Applicability
    inventory_applicable = Column(Boolean, default=False)
    inventory_material = Column(Boolean, default=False)  # Is inventory material to FS?
    
    # Valuation settings
    valuation_method = Column(String(50), default="WEIGHTED_AVERAGE")
    costing_system = Column(String(50))  # Perpetual, Periodic
    
    # Categories applicable to this client
    applicable_categories = Column(Text)  # JSON list of applicable categories
    
    # Locations
    warehouse_count = Column(Integer, default=1)
    warehouse_locations = Column(Text)  # JSON list of locations
    
    # Year-end count settings
    count_frequency = Column(String(50), default="ANNUAL")  # Annual, Semi-Annual, Quarterly
    last_count_date = Column(Date)
    next_count_date = Column(Date)
    
    # Audit considerations
    requires_specialist = Column(Boolean, default=False)
    specialist_type = Column(String(100))  # e.g., "Quantity Surveyor", "Valuation Expert"
    high_obsolescence_risk = Column(Boolean, default=False)
    
    # Metadata
    notes = Column(Text)
    created_at = Column(DateTime, default=datetime.utcnow)
    updated_at = Column(DateTime, default=datetime.utcnow, onupdate=datetime.utcnow)
    created_by = Column(Integer)
    updated_by = Column(Integer)


class InventoryCountReport(Base):
    """Year-end inventory count reports uploaded to the system"""
    __tablename__ = "inventory_count_reports"
    
    id = Column(Integer, primary_key=True, index=True)
    report_id = Column(String(50), unique=True, nullable=False)  # INV-YYYY-XXXX
    client_id = Column(Integer, ForeignKey("clients.id"), nullable=False)
    engagement_id = Column(String(50))
    
    # Report details
    report_title = Column(String(255), nullable=False)
    count_date = Column(Date, nullable=False)  # Date of physical count
    fiscal_year_end = Column(Date, nullable=False)
    
    # File information
    file_type = Column(String(20), nullable=False)  # EXCEL, CSV, PDF, SCANNED_PDF
    file_name = Column(String(255), nullable=False)
    file_path = Column(String(500), nullable=False)
    file_size = Column(Integer)  # in bytes
    
    # Summary values
    total_inventory_value = Column(Float)
    total_items_counted = Column(Integer)
    total_sku_count = Column(Integer)
    
    # Breakdown by category (JSON)
    category_breakdown = Column(Text)  # {"RAW_MATERIALS": 1000000, "FINISHED_GOODS": 2000000}
    
    # Status
    status = Column(String(50), default="PENDING")
    verification_status = Column(String(50))
    verified_by = Column(Integer)
    verified_at = Column(DateTime)
    
    # Reconciliation
    book_value = Column(Float)  # Value per accounting records
    count_variance = Column(Float)  # Difference between count and book
    variance_explanation = Column(Text)
    
    # Audit trail
    notes = Column(Text)
    uploaded_at = Column(DateTime, default=datetime.utcnow)
    uploaded_by = Column(Integer)
    updated_at = Column(DateTime, default=datetime.utcnow, onupdate=datetime.utcnow)


class InventoryCountItem(Base):
    """Individual items from inventory count (if parsed from Excel/CSV)"""
    __tablename__ = "inventory_count_items"
    
    id = Column(Integer, primary_key=True, index=True)
    report_id = Column(String(50), ForeignKey("inventory_count_reports.report_id"), nullable=False)
    
    # Item details
    item_code = Column(String(100))
    item_description = Column(String(500))
    category = Column(String(50))
    location = Column(String(100))
    
    # Count details
    quantity_counted = Column(Float)
    unit_of_measure = Column(String(50))
    unit_cost = Column(Float)
    total_value = Column(Float)
    
    # Book comparison
    book_quantity = Column(Float)
    book_value = Column(Float)
    quantity_variance = Column(Float)
    value_variance = Column(Float)
    
    # Status
    variance_investigated = Column(Boolean, default=False)
    variance_explanation = Column(Text)
    
    # Metadata
    created_at = Column(DateTime, default=datetime.utcnow)


class InventoryObservation(Base):
    """Auditor observations during inventory count"""
    __tablename__ = "inventory_observations"
    
    id = Column(Integer, primary_key=True, index=True)
    observation_id = Column(String(50), unique=True, nullable=False)
    client_id = Column(Integer, ForeignKey("clients.id"), nullable=False)
    engagement_id = Column(String(50))
    count_report_id = Column(String(50))
    
    # Observation details
    observation_date = Column(Date, nullable=False)
    location = Column(String(200))
    observer_name = Column(String(100))
    
    # Procedures performed
    procedures_performed = Column(Text)  # JSON list
    test_counts_performed = Column(Integer)
    test_counts_passed = Column(Integer)
    
    # Findings
    findings = Column(Text)
    control_observations = Column(Text)
    recommendations = Column(Text)
    
    # Conclusion
    conclusion = Column(Text)  # Satisfactory, Issues Noted, Significant Deficiency
    
    # Attachments
    photos_attached = Column(Boolean, default=False)
    photos_path = Column(String(500))
    
    # Metadata
    created_at = Column(DateTime, default=datetime.utcnow)
    created_by = Column(Integer)


# =============================================================================
# PYDANTIC SCHEMAS
# =============================================================================

class InventorySettingsCreate(BaseModel):
    """Schema for creating/updating client inventory settings"""
    client_id: int
    inventory_applicable: bool = True
    inventory_material: bool = True
    valuation_method: InventoryValuationMethod = InventoryValuationMethod.WEIGHTED_AVERAGE
    costing_system: Optional[str] = "Perpetual"
    applicable_categories: Optional[List[str]] = None
    warehouse_count: int = 1
    warehouse_locations: Optional[List[str]] = None
    count_frequency: str = "ANNUAL"
    next_count_date: Optional[date] = None
    requires_specialist: bool = False
    specialist_type: Optional[str] = None
    high_obsolescence_risk: bool = False
    notes: Optional[str] = None


class InventorySettingsResponse(BaseModel):
    id: int
    client_id: int
    inventory_applicable: bool
    inventory_material: bool
    valuation_method: str
    costing_system: Optional[str]
    applicable_categories: Optional[List[str]]
    warehouse_count: int
    warehouse_locations: Optional[List[str]]
    count_frequency: str
    last_count_date: Optional[date]
    next_count_date: Optional[date]
    requires_specialist: bool
    specialist_type: Optional[str]
    high_obsolescence_risk: bool
    notes: Optional[str]
    
    class Config:
        from_attributes = True


class InventoryReportUpload(BaseModel):
    """Schema for inventory report metadata"""
    report_title: str = Field(..., min_length=5, max_length=255)
    count_date: date
    fiscal_year_end: date
    total_inventory_value: Optional[float] = None
    total_items_counted: Optional[int] = None
    total_sku_count: Optional[int] = None
    category_breakdown: Optional[Dict[str, float]] = None
    book_value: Optional[float] = None
    notes: Optional[str] = None


class InventoryReportResponse(BaseModel):
    report_id: str
    client_id: int
    report_title: str
    count_date: date
    fiscal_year_end: date
    file_type: str
    file_name: str
    total_inventory_value: Optional[float]
    total_items_counted: Optional[int]
    status: str
    book_value: Optional[float]
    count_variance: Optional[float]
    uploaded_at: datetime
    
    class Config:
        from_attributes = True


class InventoryObservationCreate(BaseModel):
    """Schema for creating inventory observation"""
    engagement_id: Optional[str] = None
    count_report_id: Optional[str] = None
    observation_date: date
    location: str
    observer_name: str
    procedures_performed: List[str]
    test_counts_performed: int
    test_counts_passed: int
    findings: Optional[str] = None
    control_observations: Optional[str] = None
    recommendations: Optional[str] = None
    conclusion: str


# =============================================================================
# CONSTANTS - INVENTORY AUDIT GUIDANCE
# =============================================================================

INVENTORY_VALUATION_GUIDANCE = {
    "FIFO": {
        "name": "First In, First Out",
        "description": "Oldest inventory sold first; ending inventory at most recent costs",
        "applicable_to": ["Perishable goods", "Fashion/seasonal items", "Technology products"],
        "ias2_compliant": True,
        "tax_implications": "Higher taxable income in rising price environment",
        "audit_procedures": [
            "Test cost layer calculations",
            "Verify purchase date tracking",
            "Test allocation to cost of sales",
            "Review for proper FIFO application across locations"
        ]
    },
    "WEIGHTED_AVERAGE": {
        "name": "Weighted Average Cost",
        "description": "Average cost recalculated after each purchase",
        "applicable_to": ["Homogeneous goods", "Commodities", "General merchandise"],
        "ias2_compliant": True,
        "tax_implications": "Moderate; smooths income fluctuations",
        "audit_procedures": [
            "Recalculate weighted average cost",
            "Test cost updates after purchases",
            "Verify system calculates correctly",
            "Test sample items for proper cost assignment"
        ]
    },
    "SPECIFIC_IDENTIFICATION": {
        "name": "Specific Identification",
        "description": "Track actual cost of each specific item",
        "applicable_to": ["High-value items", "Unique goods", "Vehicles", "Jewelry", "Art"],
        "ias2_compliant": True,
        "tax_implications": "Allows some income manipulation through selection",
        "audit_procedures": [
            "Trace specific items to purchase invoices",
            "Verify serial number/identification tracking",
            "Test physical existence of high-value items",
            "Review consistency of method application"
        ]
    },
    "STANDARD_COST": {
        "name": "Standard Cost",
        "description": "Predetermined costs for planning; variances tracked separately",
        "applicable_to": ["Manufacturing", "Production environments"],
        "ias2_compliant": True,
        "note": "Must approximate actual cost; review variance accounts",
        "audit_procedures": [
            "Review standard cost development",
            "Test variance analysis and allocation",
            "Verify standards updated regularly",
            "Assess if standards approximate actual costs"
        ]
    },
    "RETAIL_METHOD": {
        "name": "Retail Method",
        "description": "Inventory valued at retail less markup percentage",
        "applicable_to": ["Retail stores", "Large volume/low value items"],
        "ias2_compliant": True,
        "note": "Acceptable when impractical to use other methods",
        "audit_procedures": [
            "Test markup percentage calculations",
            "Review for markdowns and their treatment",
            "Test inventory stratification",
            "Verify retail prices to price tags/system"
        ]
    }
}

INVENTORY_AUDIT_PROCEDURES = {
    "planning": [
        "Assess inventory significance to financial statements",
        "Understand inventory management system and controls",
        "Identify inventory locations and accessibility",
        "Determine valuation method and assess appropriateness",
        "Identify slow-moving, obsolete, or damaged inventory risks",
        "Plan timing and extent of physical count observation",
        "Consider need for inventory specialist"
    ],
    "physical_count_observation": [
        "Review client's count instructions and procedures",
        "Observe count teams following procedures",
        "Perform test counts (floor to sheet and sheet to floor)",
        "Inspect inventory condition (damage, obsolescence)",
        "Note last receiving and shipping documents for cutoff",
        "Document any inventory held by third parties",
        "Observe proper count tag control"
    ],
    "valuation_testing": [
        "Test cost calculations per valuation method",
        "Verify costs to supplier invoices",
        "Test overhead allocation for manufactured inventory",
        "Compare costs to net realizable value",
        "Review for lower of cost or NRV write-downs",
        "Test standard cost variances if applicable"
    ],
    "cutoff_testing": [
        "Test sales cutoff around year-end",
        "Test purchases cutoff around year-end",
        "Review goods in transit treatment",
        "Verify proper period recording",
        "Test intercompany transfers"
    ],
    "existence_and_completeness": [
        "Observe physical inventory count",
        "Perform test counts",
        "Confirm inventory at third-party locations",
        "Test perpetual records to physical counts",
        "Review subsequent receipts for unrecorded liabilities"
    ],
    "presentation_and_disclosure": [
        "Verify proper classification on balance sheet",
        "Review inventory policy disclosures",
        "Check for pledged inventory disclosure",
        "Verify write-down disclosures",
        "Review related party inventory transactions"
    ]
}

INVENTORY_CATEGORIES_DETAILS = {
    "RAW_MATERIALS": {
        "name": "Raw Materials",
        "description": "Materials purchased for use in production",
        "typical_businesses": ["Manufacturing", "Construction", "Food processing"],
        "key_risks": ["Obsolescence", "Quality issues", "Price fluctuation"],
        "audit_focus": ["Existence", "Valuation", "Cutoff"]
    },
    "WORK_IN_PROGRESS": {
        "name": "Work in Progress (WIP)",
        "description": "Partially completed goods in production",
        "typical_businesses": ["Manufacturing", "Construction", "Software development"],
        "key_risks": ["Overhead allocation", "Stage of completion", "Scrap/rework"],
        "audit_focus": ["Valuation", "Overhead allocation", "Percentage complete"]
    },
    "FINISHED_GOODS": {
        "name": "Finished Goods",
        "description": "Completed goods ready for sale",
        "typical_businesses": ["Manufacturing", "Wholesale", "Retail"],
        "key_risks": ["Obsolescence", "NRV below cost", "Slow-moving"],
        "audit_focus": ["Existence", "NRV testing", "Slow-moving analysis"]
    },
    "MERCHANDISE": {
        "name": "Merchandise",
        "description": "Goods purchased for resale without modification",
        "typical_businesses": ["Retail", "Wholesale", "Distribution"],
        "key_risks": ["Obsolescence", "Theft/shrinkage", "Pricing errors"],
        "audit_focus": ["Existence", "Valuation", "Shrinkage analysis"]
    },
    "CONSUMABLES": {
        "name": "Consumables & Supplies",
        "description": "Items consumed in operations, not for sale",
        "typical_businesses": ["All industries"],
        "key_risks": ["Misclassification as inventory", "Overstatement"],
        "audit_focus": ["Proper classification", "Materiality"]
    },
    "SPARE_PARTS": {
        "name": "Spare Parts & Maintenance Items",
        "description": "Parts held for equipment maintenance",
        "typical_businesses": ["Manufacturing", "Mining", "Utilities", "Transportation"],
        "key_risks": ["Obsolescence", "Classification (inventory vs PPE)", "Slow-moving"],
        "audit_focus": ["Existence", "Obsolescence", "Classification"]
    },
    "GOODS_IN_TRANSIT": {
        "name": "Goods in Transit",
        "description": "Inventory being shipped between locations or from suppliers",
        "typical_businesses": ["Import/export", "Distribution", "Manufacturing"],
        "key_risks": ["Cutoff errors", "Ownership uncertainty", "Valuation"],
        "audit_focus": ["Cutoff", "Ownership terms (FOB)", "Existence"]
    },
    "CONSIGNMENT_STOCK": {
        "name": "Consignment Stock",
        "description": "Goods held but owned by another party, or held by third party",
        "typical_businesses": ["Retail", "Automotive", "Publishing"],
        "key_risks": ["Improper recognition", "Disclosure", "Control"],
        "audit_focus": ["Ownership verification", "Proper disclosure", "Confirmation"]
    }
}


# =============================================================================
# API ENDPOINTS - INVENTORY SETTINGS
# =============================================================================

@router.get("/applicability-check")
def check_inventory_applicability(
    client_id: int,
    db: Session = Depends(get_db),
    current_user: User = Depends(has_role(settings.ROLES))
):
    """
    GET /api/v1/inventory/applicability-check
    Check if inventory is applicable and material for a specific client.
    """
    # Check client exists
    client = db.query(Client).filter(Client.id == client_id).first()
    if not client:
        raise HTTPException(status_code=404, detail="Client not found")
    
    # Check for existing settings
    inv_settings = db.query(ClientInventorySettings).filter(
        ClientInventorySettings.client_id == client_id
    ).first()
    
    if inv_settings:
        return {
            "client_id": client_id,
            "client_name": client.name,
            "inventory_applicable": inv_settings.inventory_applicable,
            "inventory_material": inv_settings.inventory_material,
            "settings_configured": True,
            "valuation_method": inv_settings.valuation_method,
            "last_count_date": inv_settings.last_count_date,
            "next_count_date": inv_settings.next_count_date
        }
    
    return {
        "client_id": client_id,
        "client_name": client.name,
        "inventory_applicable": None,
        "inventory_material": None,
        "settings_configured": False,
        "message": "Inventory settings not yet configured for this client. Use POST /settings to configure."
    }


@router.post("/settings", status_code=status.HTTP_201_CREATED)
def create_inventory_settings(
    settings_data: InventorySettingsCreate,
    db: Session = Depends(get_db),
    current_user: User = Depends(has_role(["Admin", "Partner", "Manager"]))
):
    """
    POST /api/v1/inventory/settings
    Configure inventory settings for a client (applicability, valuation method, etc.)
    """
    # Verify client exists
    client = db.query(Client).filter(Client.id == settings_data.client_id).first()
    if not client:
        raise HTTPException(status_code=404, detail="Client not found")
    
    # Check for existing settings
    existing = db.query(ClientInventorySettings).filter(
        ClientInventorySettings.client_id == settings_data.client_id
    ).first()
    
    if existing:
        raise HTTPException(
            status_code=400,
            detail="Inventory settings already exist for this client. Use PUT to update."
        )
    
    import json
    
    new_settings = ClientInventorySettings(
        client_id=settings_data.client_id,
        inventory_applicable=settings_data.inventory_applicable,
        inventory_material=settings_data.inventory_material,
        valuation_method=settings_data.valuation_method.value,
        costing_system=settings_data.costing_system,
        applicable_categories=json.dumps(settings_data.applicable_categories) if settings_data.applicable_categories else None,
        warehouse_count=settings_data.warehouse_count,
        warehouse_locations=json.dumps(settings_data.warehouse_locations) if settings_data.warehouse_locations else None,
        count_frequency=settings_data.count_frequency,
        next_count_date=settings_data.next_count_date,
        requires_specialist=settings_data.requires_specialist,
        specialist_type=settings_data.specialist_type,
        high_obsolescence_risk=settings_data.high_obsolescence_risk,
        notes=settings_data.notes,
        created_by=current_user.id
    )
    
    db.add(new_settings)
    db.commit()
    db.refresh(new_settings)
    
    return {
        "message": "Inventory settings configured successfully",
        "client_id": settings_data.client_id,
        "client_name": client.name,
        "inventory_applicable": settings_data.inventory_applicable,
        "inventory_material": settings_data.inventory_material,
        "valuation_method": settings_data.valuation_method.value,
        "id": new_settings.id
    }


@router.put("/settings/{client_id}")
def update_inventory_settings(
    client_id: int,
    settings_data: InventorySettingsCreate,
    db: Session = Depends(get_db),
    current_user: User = Depends(has_role(["Admin", "Partner", "Manager"]))
):
    """
    PUT /api/v1/inventory/settings/{client_id}
    Update inventory settings for a client.
    """
    import json
    
    existing = db.query(ClientInventorySettings).filter(
        ClientInventorySettings.client_id == client_id
    ).first()
    
    if not existing:
        raise HTTPException(status_code=404, detail="Inventory settings not found for this client")
    
    existing.inventory_applicable = settings_data.inventory_applicable
    existing.inventory_material = settings_data.inventory_material
    existing.valuation_method = settings_data.valuation_method.value
    existing.costing_system = settings_data.costing_system
    existing.applicable_categories = json.dumps(settings_data.applicable_categories) if settings_data.applicable_categories else None
    existing.warehouse_count = settings_data.warehouse_count
    existing.warehouse_locations = json.dumps(settings_data.warehouse_locations) if settings_data.warehouse_locations else None
    existing.count_frequency = settings_data.count_frequency
    existing.next_count_date = settings_data.next_count_date
    existing.requires_specialist = settings_data.requires_specialist
    existing.specialist_type = settings_data.specialist_type
    existing.high_obsolescence_risk = settings_data.high_obsolescence_risk
    existing.notes = settings_data.notes
    existing.updated_by = current_user.id
    existing.updated_at = datetime.utcnow()
    
    db.commit()
    
    return {
        "message": "Inventory settings updated successfully",
        "client_id": client_id
    }


@router.get("/settings/{client_id}")
def get_inventory_settings(
    client_id: int,
    db: Session = Depends(get_db),
    current_user: User = Depends(has_role(settings.ROLES))
):
    """
    GET /api/v1/inventory/settings/{client_id}
    Get inventory settings for a client.
    """
    import json
    
    inv_settings = db.query(ClientInventorySettings).filter(
        ClientInventorySettings.client_id == client_id
    ).first()
    
    if not inv_settings:
        raise HTTPException(status_code=404, detail="Inventory settings not found for this client")
    
    # Get client name
    client = db.query(Client).filter(Client.id == client_id).first()
    
    return {
        "id": inv_settings.id,
        "client_id": client_id,
        "client_name": client.name if client else None,
        "inventory_applicable": inv_settings.inventory_applicable,
        "inventory_material": inv_settings.inventory_material,
        "valuation_method": inv_settings.valuation_method,
        "valuation_guidance": INVENTORY_VALUATION_GUIDANCE.get(inv_settings.valuation_method, {}),
        "costing_system": inv_settings.costing_system,
        "applicable_categories": json.loads(inv_settings.applicable_categories) if inv_settings.applicable_categories else [],
        "warehouse_count": inv_settings.warehouse_count,
        "warehouse_locations": json.loads(inv_settings.warehouse_locations) if inv_settings.warehouse_locations else [],
        "count_frequency": inv_settings.count_frequency,
        "last_count_date": inv_settings.last_count_date,
        "next_count_date": inv_settings.next_count_date,
        "requires_specialist": inv_settings.requires_specialist,
        "specialist_type": inv_settings.specialist_type,
        "high_obsolescence_risk": inv_settings.high_obsolescence_risk,
        "notes": inv_settings.notes,
        "created_at": inv_settings.created_at,
        "updated_at": inv_settings.updated_at
    }


# =============================================================================
# API ENDPOINTS - YEAR-END INVENTORY REPORTS
# =============================================================================

@router.post("/reports/{client_id}/upload", status_code=status.HTTP_201_CREATED)
async def upload_inventory_report(
    client_id: int,
    report_title: str = Form(...),
    count_date: date = Form(...),
    fiscal_year_end: date = Form(...),
    total_inventory_value: Optional[float] = Form(None),
    total_items_counted: Optional[int] = Form(None),
    book_value: Optional[float] = Form(None),
    notes: Optional[str] = Form(None),
    enable_ocr: bool = Form(True),
    enable_cleaning: bool = Form(True),
    cleaning_intensity: str = Form("STANDARD"),
    file: UploadFile = File(...),
    db: Session = Depends(get_db),
    current_user: User = Depends(has_role(["Admin", "Partner", "Manager", "Senior Associate"]))
):
    """
    POST /api/v1/inventory/reports/{client_id}/upload
    Upload a year-end inventory count report with OCR and data cleaning.
    
    Supported file types:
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
    try:
        # Verify client exists
        client = db.query(Client).filter(Client.id == client_id).first()
        if not client:
            raise HTTPException(status_code=404, detail="Client not found")
        
        # Read file content
        content = await file.read()
        
        # Detect document type
        doc_type = detect_document_type(file.filename, content)
        
        if doc_type == DocumentType.UNKNOWN:
            raise HTTPException(
                status_code=400,
                detail=f"Unsupported file type. Supported: Excel, CSV, Word, PDF, Images"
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
        
        # Create upload directory
        upload_dir = os.path.join("uploads", "inventory", str(client_id))
        os.makedirs(upload_dir, exist_ok=True)
        
        # Generate unique filename
        timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")
        safe_filename = f"{timestamp}_{file.filename.replace(' ', '_')}"
        file_path = os.path.join(upload_dir, safe_filename)
        
        # Save file
        with open(file_path, 'wb') as f:
            f.write(content)
        
        file_size = len(content)
        
        # Generate report ID
        report_id = f"INV-{fiscal_year_end.year}-{str(uuid.uuid4())[:8].upper()}"
        
        # Calculate variance if both values provided
        count_variance = None
        if total_inventory_value is not None and book_value is not None:
            count_variance = total_inventory_value - book_value
        
        # Create report record
        new_report = InventoryCountReport(
            report_id=report_id,
            client_id=client_id,
            report_title=report_title,
            count_date=count_date,
            fiscal_year_end=fiscal_year_end,
            file_type=doc_type.value,
            file_name=file.filename,
            file_path=file_path,
            file_size=file_size,
            total_inventory_value=total_inventory_value,
            total_items_counted=total_items_counted,
            book_value=book_value,
            count_variance=count_variance,
            status="PENDING",
            notes=notes,
            uploaded_by=current_user.id
        )
        
        db.add(new_report)
        db.commit()
        db.refresh(new_report)
        
        return {
            "message": "Inventory report uploaded and processed successfully",
            "report_id": report_id,
            "client_id": client_id,
            "filename": file.filename,
            "document_type": doc_type.value,
            "file_size": file_size,
            "data_quality": quality.value,
            "quality_issues": issues,
            "quality_suggestions": suggestions,
            "extracted_data": cleaned_data,
            "cleaning_applied": cleaning_info,
            "count_date": count_date.isoformat(),
            "fiscal_year_end": fiscal_year_end.isoformat(),
            "total_inventory_value": total_inventory_value,
            "total_items_counted": total_items_counted,
            "book_value": book_value,
            "count_variance": count_variance,
            "ocr_enabled": enable_ocr and doc_type in [DocumentType.SCANNED_PDF, DocumentType.IMAGE],
            "processing_timestamp": datetime.utcnow().isoformat(),
            "processed_by": current_user.email
        }
    
    except HTTPException:
        raise
    except Exception as e:
        raise HTTPException(
            status_code=500,
            detail=f"Inventory report processing failed: {str(e)}"
        )


@router.get("/reports/{client_id}")
def get_client_inventory_reports(
    client_id: int,
    fiscal_year: Optional[int] = None,
    status: Optional[str] = None,
    db: Session = Depends(get_db),
    current_user: User = Depends(has_role(settings.ROLES))
):
    """
    GET /api/v1/inventory/reports/{client_id}
    Get all inventory reports for a client.
    """
    query = db.query(InventoryCountReport).filter(
        InventoryCountReport.client_id == client_id
    )
    
    if fiscal_year:
        from sqlalchemy import extract
        query = query.filter(extract('year', InventoryCountReport.fiscal_year_end) == fiscal_year)
    
    if status:
        query = query.filter(InventoryCountReport.status == status.upper())
    
    reports = query.order_by(InventoryCountReport.uploaded_at.desc()).all()
    
    # Get client name
    client = db.query(Client).filter(Client.id == client_id).first()
    
    return {
        "client_id": client_id,
        "client_name": client.name if client else None,
        "reports": [
            {
                "report_id": r.report_id,
                "report_title": r.report_title,
                "count_date": r.count_date,
                "fiscal_year_end": r.fiscal_year_end,
                "file_type": r.file_type,
                "file_name": r.file_name,
                "total_inventory_value": r.total_inventory_value,
                "book_value": r.book_value,
                "count_variance": r.count_variance,
                "status": r.status,
                "uploaded_at": r.uploaded_at
            }
            for r in reports
        ],
        "total": len(reports)
    }


@router.get("/reports/detail/{report_id}")
def get_inventory_report_detail(
    report_id: str,
    db: Session = Depends(get_db),
    current_user: User = Depends(has_role(settings.ROLES))
):
    """
    GET /api/v1/inventory/reports/detail/{report_id}
    Get detailed information about a specific inventory report.
    """
    import json
    
    report = db.query(InventoryCountReport).filter(
        InventoryCountReport.report_id == report_id
    ).first()
    
    if not report:
        raise HTTPException(status_code=404, detail="Inventory report not found")
    
    # Get client name
    client = db.query(Client).filter(Client.id == report.client_id).first()
    
    return {
        "report_id": report.report_id,
        "client_id": report.client_id,
        "client_name": client.name if client else None,
        "engagement_id": report.engagement_id,
        "report_title": report.report_title,
        "count_date": report.count_date,
        "fiscal_year_end": report.fiscal_year_end,
        "file_info": {
            "file_type": report.file_type,
            "file_name": report.file_name,
            "file_path": report.file_path,
            "file_size_kb": round(report.file_size / 1024, 2) if report.file_size else None
        },
        "summary": {
            "total_inventory_value": report.total_inventory_value,
            "total_items_counted": report.total_items_counted,
            "total_sku_count": report.total_sku_count,
            "category_breakdown": json.loads(report.category_breakdown) if report.category_breakdown else None
        },
        "reconciliation": {
            "book_value": report.book_value,
            "count_value": report.total_inventory_value,
            "variance": report.count_variance,
            "variance_percentage": round((report.count_variance / report.book_value * 100), 2) if report.book_value and report.count_variance else None,
            "variance_explanation": report.variance_explanation
        },
        "status": report.status,
        "verification": {
            "verification_status": report.verification_status,
            "verified_by": report.verified_by,
            "verified_at": report.verified_at
        },
        "notes": report.notes,
        "audit_trail": {
            "uploaded_at": report.uploaded_at,
            "uploaded_by": report.uploaded_by,
            "updated_at": report.updated_at
        }
    }


@router.put("/reports/{report_id}/verify")
def verify_inventory_report(
    report_id: str,
    verification_status: str = Query(..., description="VERIFIED, ISSUES_FOUND, REJECTED"),
    variance_explanation: Optional[str] = None,
    notes: Optional[str] = None,
    db: Session = Depends(get_db),
    current_user: User = Depends(has_role(["Admin", "Partner", "Manager"]))
):
    """
    PUT /api/v1/inventory/reports/{report_id}/verify
    Verify an inventory count report.
    """
    report = db.query(InventoryCountReport).filter(
        InventoryCountReport.report_id == report_id
    ).first()
    
    if not report:
        raise HTTPException(status_code=404, detail="Inventory report not found")
    
    valid_statuses = ["VERIFIED", "ISSUES_FOUND", "REJECTED"]
    if verification_status.upper() not in valid_statuses:
        raise HTTPException(
            status_code=400,
            detail=f"Invalid status. Must be one of: {valid_statuses}"
        )
    
    report.verification_status = verification_status.upper()
    report.verified_by = current_user.id
    report.verified_at = datetime.utcnow()
    
    if verification_status.upper() == "VERIFIED":
        report.status = "VERIFIED"
    elif verification_status.upper() == "ISSUES_FOUND":
        report.status = "PENDING_RESOLUTION"
    else:
        report.status = "REJECTED"
    
    if variance_explanation:
        report.variance_explanation = variance_explanation
    
    if notes:
        report.notes = (report.notes or "") + f"\n[{datetime.now().isoformat()}] {notes}"
    
    report.updated_at = datetime.utcnow()
    db.commit()
    
    return {
        "message": f"Report {verification_status.lower()}",
        "report_id": report_id,
        "status": report.status,
        "verification_status": report.verification_status,
        "verified_by": current_user.id,
        "verified_at": report.verified_at.isoformat()
    }


@router.put("/reports/{report_id}/reconcile")
def reconcile_inventory_report(
    report_id: str,
    book_value: float = Query(..., description="Book value from accounting records"),
    adjustment_required: bool = Query(False),
    adjustment_amount: Optional[float] = None,
    adjustment_reason: Optional[str] = None,
    db: Session = Depends(get_db),
    current_user: User = Depends(has_role(["Admin", "Partner", "Manager"]))
):
    """
    PUT /api/v1/inventory/reports/{report_id}/reconcile
    Reconcile inventory count with book value.
    """
    report = db.query(InventoryCountReport).filter(
        InventoryCountReport.report_id == report_id
    ).first()
    
    if not report:
        raise HTTPException(status_code=404, detail="Inventory report not found")
    
    report.book_value = book_value
    
    if report.total_inventory_value:
        report.count_variance = report.total_inventory_value - book_value
    
    if adjustment_required and adjustment_reason:
        report.variance_explanation = adjustment_reason
        report.status = "RECONCILED"
        report.notes = (report.notes or "") + f"\n[{datetime.now().isoformat()}] Adjustment: {adjustment_amount} - {adjustment_reason}"
    else:
        report.status = "RECONCILED"
    
    report.updated_at = datetime.utcnow()
    db.commit()
    
    return {
        "message": "Inventory reconciled successfully",
        "report_id": report_id,
        "count_value": report.total_inventory_value,
        "book_value": book_value,
        "variance": report.count_variance,
        "variance_percentage": round((report.count_variance / book_value * 100), 2) if book_value else None,
        "adjustment_required": adjustment_required,
        "adjustment_amount": adjustment_amount,
        "status": report.status
    }


# =============================================================================
# API ENDPOINTS - AUDIT OBSERVATION
# =============================================================================

@router.post("/observations/{client_id}", status_code=status.HTTP_201_CREATED)
def create_inventory_observation(
    client_id: int,
    observation: InventoryObservationCreate,
    db: Session = Depends(get_db),
    current_user: User = Depends(has_role(["Admin", "Partner", "Manager", "Senior Associate"]))
):
    """
    POST /api/v1/inventory/observations/{client_id}
    Record auditor's observation during physical inventory count.
    """
    import json
    
    # Verify client exists
    client = db.query(Client).filter(Client.id == client_id).first()
    if not client:
        raise HTTPException(status_code=404, detail="Client not found")
    
    observation_id = f"OBS-{datetime.now().strftime('%Y%m%d')}-{str(uuid.uuid4())[:8].upper()}"
    
    new_observation = InventoryObservation(
        observation_id=observation_id,
        client_id=client_id,
        engagement_id=observation.engagement_id,
        count_report_id=observation.count_report_id,
        observation_date=observation.observation_date,
        location=observation.location,
        observer_name=observation.observer_name,
        procedures_performed=json.dumps(observation.procedures_performed),
        test_counts_performed=observation.test_counts_performed,
        test_counts_passed=observation.test_counts_passed,
        findings=observation.findings,
        control_observations=observation.control_observations,
        recommendations=observation.recommendations,
        conclusion=observation.conclusion,
        created_by=current_user.id
    )
    
    db.add(new_observation)
    db.commit()
    db.refresh(new_observation)
    
    # Calculate test count pass rate
    pass_rate = (observation.test_counts_passed / observation.test_counts_performed * 100) if observation.test_counts_performed > 0 else 0
    
    return {
        "message": "Inventory observation recorded successfully",
        "observation_id": observation_id,
        "client_id": client_id,
        "client_name": client.name,
        "observation_date": observation.observation_date.isoformat(),
        "location": observation.location,
        "test_counts": {
            "performed": observation.test_counts_performed,
            "passed": observation.test_counts_passed,
            "pass_rate": f"{pass_rate:.1f}%"
        },
        "conclusion": observation.conclusion
    }


@router.get("/observations/{client_id}")
def get_client_observations(
    client_id: int,
    engagement_id: Optional[str] = None,
    db: Session = Depends(get_db),
    current_user: User = Depends(has_role(settings.ROLES))
):
    """
    GET /api/v1/inventory/observations/{client_id}
    Get all inventory observations for a client.
    """
    import json
    
    query = db.query(InventoryObservation).filter(
        InventoryObservation.client_id == client_id
    )
    
    if engagement_id:
        query = query.filter(InventoryObservation.engagement_id == engagement_id)
    
    observations = query.order_by(InventoryObservation.observation_date.desc()).all()
    
    return {
        "client_id": client_id,
        "observations": [
            {
                "observation_id": o.observation_id,
                "observation_date": o.observation_date,
                "location": o.location,
                "observer_name": o.observer_name,
                "procedures_performed": json.loads(o.procedures_performed) if o.procedures_performed else [],
                "test_counts_performed": o.test_counts_performed,
                "test_counts_passed": o.test_counts_passed,
                "pass_rate": f"{(o.test_counts_passed / o.test_counts_performed * 100):.1f}%" if o.test_counts_performed else "N/A",
                "conclusion": o.conclusion,
                "created_at": o.created_at
            }
            for o in observations
        ],
        "total": len(observations)
    }


# =============================================================================
# API ENDPOINTS - REFERENCE DATA
# =============================================================================

@router.get("/valuation-methods")
def get_valuation_methods(
    current_user: User = Depends(has_role(settings.ROLES))
):
    """
    GET /api/v1/inventory/valuation-methods
    Get all inventory valuation methods with guidance (per IAS 2).
    """
    return {
        "valuation_methods": [
            {
                "code": code,
                **data
            }
            for code, data in INVENTORY_VALUATION_GUIDANCE.items()
        ],
        "total": len(INVENTORY_VALUATION_GUIDANCE),
        "standard_reference": "IAS 2 - Inventories"
    }


@router.get("/categories")
def get_inventory_categories(
    current_user: User = Depends(has_role(settings.ROLES))
):
    """
    GET /api/v1/inventory/categories
    Get all inventory categories with details.
    """
    return {
        "categories": [
            {
                "code": code,
                **data
            }
            for code, data in INVENTORY_CATEGORIES_DETAILS.items()
        ],
        "total": len(INVENTORY_CATEGORIES_DETAILS)
    }


@router.get("/audit-procedures")
def get_inventory_audit_procedures(
    phase: Optional[str] = Query(None, description="planning, physical_count_observation, valuation_testing, cutoff_testing, existence_and_completeness, presentation_and_disclosure"),
    current_user: User = Depends(has_role(settings.ROLES))
):
    """
    GET /api/v1/inventory/audit-procedures
    Get inventory audit procedures by phase.
    """
    if phase:
        phase_lower = phase.lower()
        if phase_lower not in INVENTORY_AUDIT_PROCEDURES:
            raise HTTPException(
                status_code=404,
                detail=f"Phase '{phase}' not found. Available: {list(INVENTORY_AUDIT_PROCEDURES.keys())}"
            )
        return {
            "phase": phase_lower,
            "procedures": INVENTORY_AUDIT_PROCEDURES[phase_lower]
        }
    
    return {
        "phases": [
            {
                "phase": phase,
                "procedures": procedures
            }
            for phase, procedures in INVENTORY_AUDIT_PROCEDURES.items()
        ],
        "total_phases": len(INVENTORY_AUDIT_PROCEDURES)
    }


@router.get("/supported-file-types")
def get_supported_file_types(
    current_user: User = Depends(has_role(settings.ROLES))
):
    """
    GET /api/v1/inventory/supported-file-types
    Get list of supported file types for inventory report uploads.
    """
    return {
        "supported_file_types": [
            {
                "type": "EXCEL",
                "extensions": [".xlsx", ".xls"],
                "description": "Microsoft Excel spreadsheets with inventory count data",
                "recommended_for": "Structured data with multiple columns (item code, description, quantity, value)"
            },
            {
                "type": "CSV",
                "extensions": [".csv"],
                "description": "Comma-separated values file",
                "recommended_for": "Simple tabular data, system exports"
            },
            {
                "type": "PDF",
                "extensions": [".pdf"],
                "description": "PDF document with inventory count report",
                "recommended_for": "Formatted reports, signed documents"
            },
            {
                "type": "SCANNED_PDF",
                "extensions": [".pdf"],
                "description": "Scanned physical inventory count sheets",
                "recommended_for": "Physical count sheets, warehouse count forms",
                "note": "Include 'scan' in filename to auto-detect as scanned"
            }
        ],
        "max_file_size_mb": 50,
        "upload_endpoint": "/api/v1/inventory/reports/{client_id}/upload"
    }


# =============================================================================
# DASHBOARD ENDPOINT
# =============================================================================

@router.get("/dashboard/{client_id}")
def get_inventory_dashboard(
    client_id: int,
    db: Session = Depends(get_db),
    current_user: User = Depends(has_role(settings.ROLES))
):
    """
    GET /api/v1/inventory/dashboard/{client_id}
    Get inventory management dashboard for a client.
    """
    import json
    
    # Verify client exists
    client = db.query(Client).filter(Client.id == client_id).first()
    if not client:
        raise HTTPException(status_code=404, detail="Client not found")
    
    # Get settings
    inv_settings = db.query(ClientInventorySettings).filter(
        ClientInventorySettings.client_id == client_id
    ).first()
    
    # Get reports
    reports = db.query(InventoryCountReport).filter(
        InventoryCountReport.client_id == client_id
    ).order_by(InventoryCountReport.uploaded_at.desc()).limit(5).all()
    
    # Get observations
    observations = db.query(InventoryObservation).filter(
        InventoryObservation.client_id == client_id
    ).order_by(InventoryObservation.observation_date.desc()).limit(5).all()
    
    return {
        "client_id": client_id,
        "client_name": client.name,
        "inventory_status": {
            "applicable": inv_settings.inventory_applicable if inv_settings else None,
            "material": inv_settings.inventory_material if inv_settings else None,
            "configured": inv_settings is not None
        },
        "settings_summary": {
            "valuation_method": inv_settings.valuation_method if inv_settings else None,
            "costing_system": inv_settings.costing_system if inv_settings else None,
            "warehouse_count": inv_settings.warehouse_count if inv_settings else 0,
            "count_frequency": inv_settings.count_frequency if inv_settings else None,
            "next_count_date": inv_settings.next_count_date if inv_settings else None,
            "requires_specialist": inv_settings.requires_specialist if inv_settings else False
        } if inv_settings else None,
        "recent_reports": [
            {
                "report_id": r.report_id,
                "report_title": r.report_title,
                "count_date": r.count_date,
                "total_value": r.total_inventory_value,
                "status": r.status
            }
            for r in reports
        ],
        "recent_observations": [
            {
                "observation_id": o.observation_id,
                "observation_date": o.observation_date,
                "location": o.location,
                "conclusion": o.conclusion
            }
            for o in observations
        ],
        "quick_actions": [
            {"action": "Configure Inventory Settings", "endpoint": "POST /settings", "applicable": not inv_settings},
            {"action": "Upload Count Report", "endpoint": "POST /reports/{client_id}/upload", "applicable": True},
            {"action": "Record Observation", "endpoint": "POST /observations/{client_id}", "applicable": True},
            {"action": "View Audit Procedures", "endpoint": "GET /audit-procedures", "applicable": True}
        ]
    }


# =============================================================================
# DOCUMENT PROCESSING CAPABILITIES
# =============================================================================

@router.get("/reports/supported-formats")
def get_supported_report_formats(
    current_user: User = Depends(has_role(settings.ROLES))
):
    """
    GET /api/v1/inventory/reports/supported-formats
    Get list of supported inventory report file formats and processing capabilities.
    """
    return get_supported_formats()
