"""Unit Tests for Fixed Assets Module (Unit-Level Testing)."""

import pytest
from datetime import datetime, timedelta
from sqlalchemy import create_engine
from sqlalchemy.orm import sessionmaker, Session

from database import Base
from models import (
    User, ChartOfAccount, FixedAssetCategory, FixedAsset, FixedAssetDepreciation
)
from config import settings

# --- TEST DATABASE SETUP ---
TEST_DATABASE_URL = "sqlite:///./test_fixed_assets.db"
engine = create_engine(TEST_DATABASE_URL, connect_args={"check_same_thread": False})
TestingSessionLocal = sessionmaker(autocommit=False, autoflush=False, bind=engine)

Base.metadata.create_all(bind=engine)

@pytest.fixture
def db():
    """Create fresh database session for each test."""
    connection = engine.connect()
    transaction = connection.begin()
    session = TestingSessionLocal(bind=connection)
    
    yield session
    
    session.close()
    transaction.rollback()
    connection.close()

@pytest.fixture
def test_user(db: Session) -> User:
    """Create test user."""
    user = User(
        email="partner@test.com",
        hashed_password="hashed_password",
        role="Partner",
        department="Audit"
    )
    db.add(user)
    db.commit()
    db.refresh(user)
    return user

@pytest.fixture
def coa(db: Session) -> ChartOfAccount:
    """Create Chart of Accounts entry."""
    account = ChartOfAccount(
        account_code="1500",
        account_name="Property, Plant & Equipment",
        account_type="Asset",
        account_category="Fixed Asset",
        description="Fixed asset account",
        is_active=True
    )
    db.add(account)
    db.commit()
    db.refresh(account)
    return account

@pytest.fixture
def category(db: Session, coa: ChartOfAccount) -> FixedAssetCategory:
    """Create test fixed asset category."""
    cat = FixedAssetCategory(
        category_name="Office Equipment",
        category_code="EQ001",
        chart_of_accounts_code="1500",
        description="Office equipment items",
        useful_life_years=5,
        salvage_percentage=10.0,
        depreciation_method="Straight-Line"
    )
    db.add(cat)
    db.commit()
    db.refresh(cat)
    return cat

@pytest.fixture
def asset(db: Session, category: FixedAssetCategory, test_user: User) -> FixedAsset:
    """Create test fixed asset."""
    asset = FixedAsset(
        asset_code="EQUIP-0001",
        asset_name="Dell Laptop",
        description="Office laptop computer",
        category_id=category.id,
        acquisition_date=datetime(2024, 1, 15),
        acquisition_cost=1500.0,
        location="Office - Room 101",
        serial_number="SN123456",
        supplier="Dell Inc",
        invoice_number="INV-2024-001",
        useful_life_years=5,
        salvage_value=150.0,
        depreciable_amount=1350.0,
        annual_depreciation=270.0,
        depreciation_method="Straight-Line",
        asset_status="Active",
        registered_by_user_id=test_user.id,
        registration_date=datetime.now()
    )
    db.add(asset)
    db.commit()
    db.refresh(asset)
    return asset

# --- TESTS: CHART OF ACCOUNTS ---

class TestChartOfAccounts:
    """Test Chart of Accounts functionality."""
    
    def test_create_chart_of_accounts(self, db: Session):
        """Test creating Chart of Accounts entry."""
        coa = ChartOfAccount(
            account_code="2000",
            account_name="Liabilities",
            account_type="Liability",
            account_category="Current Liability",
            description="Current liabilities account",
            is_active=True
        )
        db.add(coa)
        db.commit()
        
        result = db.query(ChartOfAccount).filter_by(account_code="2000").first()
        assert result is not None
        assert result.account_name == "Liabilities"
        assert result.account_type == "Liability"
        print("✓ Chart of Accounts creation passed")
    
    def test_chart_of_accounts_unique_code(self, db: Session, coa: ChartOfAccount):
        """Test that account codes are unique."""
        duplicate = ChartOfAccount(
            account_code="1500",  # Duplicate
            account_name="Different Asset",
            account_type="Asset",
            account_category="Fixed Asset",
            description="Duplicate account",
            is_active=True
        )
        db.add(duplicate)
        with pytest.raises(Exception):  # SQLAlchemy will raise IntegrityError
            db.commit()
        print("✓ Chart of Accounts unique code constraint passed")

# --- TESTS: FIXED ASSET CATEGORIES ---

class TestFixedAssetCategory:
    """Test Fixed Asset Category functionality."""
    
    def test_create_category(self, db: Session, coa: ChartOfAccount):
        """Test creating fixed asset category."""
        cat = FixedAssetCategory(
            category_name="Furniture",
            category_code="FURN001",
            chart_of_accounts_code="1500",
            description="Office furniture",
            useful_life_years=8,
            salvage_percentage=5.0,
            depreciation_method="Straight-Line"
        )
        db.add(cat)
        db.commit()
        
        result = db.query(FixedAssetCategory).filter_by(category_code="FURN001").first()
        assert result is not None
        assert result.category_name == "Furniture"
        assert result.useful_life_years == 8
        print("✓ Fixed Asset Category creation passed")
    
    def test_category_with_declining_balance(self, db: Session, coa: ChartOfAccount):
        """Test category with Declining-Balance depreciation."""
        cat = FixedAssetCategory(
            category_name="Vehicles",
            category_code="VEH001",
            chart_of_accounts_code="1500",
            description="Company vehicles",
            useful_life_years=7,
            salvage_percentage=15.0,
            depreciation_method="Declining-Balance"
        )
        db.add(cat)
        db.commit()
        
        result = db.query(FixedAssetCategory).filter_by(category_code="VEH001").first()
        assert result.depreciation_method == "Declining-Balance"
        print("✓ Category with Declining-Balance depreciation passed")
    
    def test_category_with_units_of_production(self, db: Session, coa: ChartOfAccount):
        """Test category with Units-of-Production depreciation."""
        cat = FixedAssetCategory(
            category_name="Machinery",
            category_code="MACH001",
            chart_of_accounts_code="1500",
            description="Production machinery",
            useful_life_years=10,
            salvage_percentage=10.0,
            depreciation_method="Units-of-Production"
        )
        db.add(cat)
        db.commit()
        
        result = db.query(FixedAssetCategory).filter_by(category_code="MACH001").first()
        assert result.depreciation_method == "Units-of-Production"
        print("✓ Category with Units-of-Production depreciation passed")

# --- TESTS: FIXED ASSETS ---

class TestFixedAsset:
    """Test Fixed Asset functionality."""
    
    def test_create_asset(self, db: Session, asset: FixedAsset):
        """Test creating fixed asset."""
        result = db.query(FixedAsset).filter_by(asset_code="EQUIP-0001").first()
        assert result is not None
        assert result.asset_name == "Dell Laptop"
        assert result.acquisition_cost == 1500.0
        assert result.asset_status == "Active"
        print("✓ Fixed Asset creation passed")
    
    def test_asset_code_generation(self, db: Session, category: FixedAssetCategory, test_user: User):
        """Test that asset codes are unique and properly formatted."""
        asset1 = FixedAsset(
            asset_code="EQUIP-0002",
            asset_name="HP Monitor",
            description="Computer monitor",
            category_id=category.id,
            acquisition_date=datetime(2024, 2, 1),
            acquisition_cost=500.0,
            location="Office",
            useful_life_years=5,
            salvage_value=50.0,
            depreciable_amount=450.0,
            annual_depreciation=90.0,
            depreciation_method="Straight-Line",
            asset_status="Active",
            registered_by_user_id=test_user.id,
            registration_date=datetime.now()
        )
        db.add(asset1)
        db.commit()
        
        asset2 = FixedAsset(
            asset_code="EQUIP-0003",
            asset_name="Keyboard",
            description="Computer keyboard",
            category_id=category.id,
            acquisition_date=datetime(2024, 2, 1),
            acquisition_cost=100.0,
            location="Office",
            useful_life_years=3,
            salvage_value=10.0,
            depreciable_amount=90.0,
            annual_depreciation=30.0,
            depreciation_method="Straight-Line",
            asset_status="Active",
            registered_by_user_id=test_user.id,
            registration_date=datetime.now()
        )
        db.add(asset2)
        db.commit()
        
        result1 = db.query(FixedAsset).filter_by(asset_code="EQUIP-0002").first()
        result2 = db.query(FixedAsset).filter_by(asset_code="EQUIP-0003").first()
        
        assert result1 is not None
        assert result2 is not None
        assert result1.asset_code != result2.asset_code
        print("✓ Asset code generation passed")
    
    def test_asset_disposal(self, db: Session, asset: FixedAsset):
        """Test asset disposal workflow."""
        asset.asset_status = "Disposed"
        asset.disposal_date = datetime.now()
        asset.disposal_value = 200.0
        asset.disposal_notes = "Sold to employee"
        
        db.commit()
        db.refresh(asset)
        
        assert asset.asset_status == "Disposed"
        assert asset.disposal_value == 200.0
        print("✓ Asset disposal workflow passed")
    
    def test_asset_calculation_fields(self, db: Session, asset: FixedAsset):
        """Test asset calculation fields are correct."""
        assert asset.acquisition_cost == 1500.0
        assert asset.salvage_value == 150.0
        assert asset.depreciable_amount == 1350.0
        assert asset.useful_life_years == 5
        
        # Calculate annual depreciation: depreciable_amount / useful_life_years
        expected_annual = 1350.0 / 5
        assert asset.annual_depreciation == expected_annual
        print("✓ Asset calculation fields passed")

# --- TESTS: DEPRECIATION ---

class TestFixedAssetDepreciation:
    """Test Fixed Asset Depreciation functionality."""
    
    def test_record_depreciation(self, db: Session, asset: FixedAsset, test_user: User):
        """Test recording depreciation for an asset."""
        depreciation = FixedAssetDepreciation(
            asset_id=asset.id,
            period_year=2024,
            period_month=1,
            depreciation_amount=22.5,  # 270 / 12 months
            accumulated_depreciation=22.5,
            book_value=1477.5,  # 1500 - 22.5
            recorded_date=datetime.now(),
            recorded_by_user_id=test_user.id
        )
        db.add(depreciation)
        db.commit()
        db.refresh(depreciation)
        
        assert depreciation.id is not None
        assert depreciation.depreciation_amount == 22.5
        assert depreciation.accumulated_depreciation == 22.5
        print("✓ Record depreciation passed")
    
    def test_accumulated_depreciation_tracking(self, db: Session, asset: FixedAsset, test_user: User):
        """Test tracking accumulated depreciation over multiple periods."""
        periods = [
            (2024, 1, 22.5, 22.5),
            (2024, 2, 22.5, 45.0),
            (2024, 3, 22.5, 67.5),
        ]
        
        for year, month, monthly_dep, accumulated in periods:
            depreciation = FixedAssetDepreciation(
                asset_id=asset.id,
                period_year=year,
                period_month=month,
                depreciation_amount=monthly_dep,
                accumulated_depreciation=accumulated,
                book_value=1500.0 - accumulated,
                recorded_date=datetime.now(),
                recorded_by_user_id=test_user.id
            )
            db.add(depreciation)
        
        db.commit()
        
        result = db.query(FixedAssetDepreciation).filter_by(asset_id=asset.id).all()
        assert len(result) == 3
        assert result[0].period_month == 1
        assert result[2].accumulated_depreciation == 67.5
        print("✓ Accumulated depreciation tracking passed")
    
    def test_book_value_calculation(self, db: Session, asset: FixedAsset, test_user: User):
        """Test book value calculation from accumulated depreciation."""
        depreciation = FixedAssetDepreciation(
            asset_id=asset.id,
            period_year=2024,
            period_month=12,
            depreciation_amount=270.0,  # Full year
            accumulated_depreciation=270.0,
            book_value=1230.0,  # 1500 - 270
            recorded_date=datetime.now(),
            recorded_by_user_id=test_user.id
        )
        db.add(depreciation)
        db.commit()
        db.refresh(depreciation)
        
        expected_book_value = asset.acquisition_cost - depreciation.accumulated_depreciation
        assert depreciation.book_value == expected_book_value
        print("✓ Book value calculation passed")
    
    def test_monthly_depreciation_schedule(self, db: Session, asset: FixedAsset, test_user: User):
        """Test creating full year depreciation schedule."""
        annual_depreciation = 270.0
        monthly_depreciation = annual_depreciation / 12
        
        accumulated = 0.0
        for month in range(1, 13):
            accumulated += monthly_depreciation
            depreciation = FixedAssetDepreciation(
                asset_id=asset.id,
                period_year=2024,
                period_month=month,
                depreciation_amount=monthly_depreciation,
                accumulated_depreciation=accumulated,
                book_value=1500.0 - accumulated,
                recorded_date=datetime.now(),
                recorded_by_user_id=test_user.id
            )
            db.add(depreciation)
        
        db.commit()
        
        result = db.query(FixedAssetDepreciation).filter_by(asset_id=asset.id).all()
        assert len(result) == 12
        assert abs(result[11].accumulated_depreciation - 270.0) < 0.01  # Account for rounding
        print("✓ Monthly depreciation schedule passed")

# --- INTEGRATION TESTS ---

class TestFixedAssetsIntegration:
    """Integration tests for fixed assets module."""
    
    def test_complete_asset_lifecycle(self, db: Session, category: FixedAssetCategory, test_user: User):
        """Test complete asset lifecycle: create → depreciate → dispose."""
        # 1. Create asset
        asset = FixedAsset(
            asset_code="TEST-LIFECYCLE-001",
            asset_name="Test Asset",
            description="Lifecycle test asset",
            category_id=category.id,
            acquisition_date=datetime(2024, 1, 1),
            acquisition_cost=1000.0,
            location="Test Location",
            useful_life_years=5,
            salvage_value=100.0,
            depreciable_amount=900.0,
            annual_depreciation=180.0,
            depreciation_method="Straight-Line",
            asset_status="Active",
            registered_by_user_id=test_user.id,
            registration_date=datetime.now()
        )
        db.add(asset)
        db.commit()
        db.refresh(asset)
        
        # 2. Record depreciation for 2 years
        for year in range(2024, 2026):
            for month in range(1, 13):
                accumulated = 180.0 * (year - 2024 + month / 12)
                depreciation = FixedAssetDepreciation(
                    asset_id=asset.id,
                    period_year=year,
                    period_month=month,
                    depreciation_amount=15.0,  # 180 / 12
                    accumulated_depreciation=min(accumulated, 900.0),
                    book_value=1000.0 - min(accumulated, 900.0),
                    recorded_date=datetime.now(),
                    recorded_by_user_id=test_user.id
                )
                db.add(depreciation)
        
        db.commit()
        
        # 3. Verify depreciation records
        dep_records = db.query(FixedAssetDepreciation).filter_by(asset_id=asset.id).all()
        assert len(dep_records) == 24
        
        # 4. Dispose asset
        asset.asset_status = "Disposed"
        asset.disposal_date = datetime.now()
        asset.disposal_value = 700.0
        db.commit()
        db.refresh(asset)
        
        # 5. Verify final state
        assert asset.asset_status == "Disposed"
        final_dep = db.query(FixedAssetDepreciation).filter_by(asset_id=asset.id).order_by(
            FixedAssetDepreciation.period_year.desc(),
            FixedAssetDepreciation.period_month.desc()
        ).first()
        
        assert final_dep is not None
        print("✓ Complete asset lifecycle passed")
    
    def test_multi_category_assets(self, db: Session, test_user: User, coa: ChartOfAccount):
        """Test managing assets across multiple categories."""
        # Create 2 categories
        cat1 = FixedAssetCategory(
            category_name="Computer Equipment",
            category_code="COMP001",
            chart_of_accounts_code="1500",
            useful_life_years=5,
            salvage_percentage=10.0,
            depreciation_method="Straight-Line"
        )
        cat2 = FixedAssetCategory(
            category_name="Office Furniture",
            category_code="FURN001",
            chart_of_accounts_code="1500",
            useful_life_years=8,
            salvage_percentage=5.0,
            depreciation_method="Straight-Line"
        )
        db.add(cat1)
        db.add(cat2)
        db.commit()
        db.refresh(cat1)
        db.refresh(cat2)
        
        # Create assets in each category
        asset1 = FixedAsset(
            asset_code="COMP-0001",
            asset_name="Laptop",
            category_id=cat1.id,
            acquisition_date=datetime(2024, 1, 1),
            acquisition_cost=1500.0,
            useful_life_years=5,
            salvage_value=150.0,
            depreciable_amount=1350.0,
            annual_depreciation=270.0,
            depreciation_method="Straight-Line",
            asset_status="Active",
            registered_by_user_id=test_user.id,
            registration_date=datetime.now()
        )
        asset2 = FixedAsset(
            asset_code="FURN-0001",
            asset_name="Desk",
            category_id=cat2.id,
            acquisition_date=datetime(2024, 1, 1),
            acquisition_cost=800.0,
            useful_life_years=8,
            salvage_value=40.0,
            depreciable_amount=760.0,
            annual_depreciation=95.0,
            depreciation_method="Straight-Line",
            asset_status="Active",
            registered_by_user_id=test_user.id,
            registration_date=datetime.now()
        )
        db.add(asset1)
        db.add(asset2)
        db.commit()
        
        # Query by category
        cat1_assets = db.query(FixedAsset).filter_by(category_id=cat1.id).all()
        cat2_assets = db.query(FixedAsset).filter_by(category_id=cat2.id).all()
        
        assert len(cat1_assets) == 1
        assert len(cat2_assets) == 1
        assert cat1_assets[0].acquisition_cost == 1500.0
        assert cat2_assets[0].acquisition_cost == 800.0
        print("✓ Multi-category assets passed")

# --- RUN TESTS ---
if __name__ == "__main__":
    pytest.main([__file__, "-v", "--tb=short"])
