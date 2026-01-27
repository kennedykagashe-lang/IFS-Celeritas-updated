"""
conftest.py - Pytest configuration and fixtures
"""

import pytest
import sys
import os
from pathlib import Path

# Add parent directory to path
sys.path.insert(0, str(Path(__file__).parent.parent))

from fastapi.testclient import TestClient
from sqlalchemy import create_engine
from sqlalchemy.orm import sessionmaker, Session
from database import Base, get_db
from main import app
from models import User, Client, Engagement, TimeEntry
from security import get_password_hash
from config import settings


# Use in-memory SQLite for testing
SQLALCHEMY_DATABASE_URL = "sqlite:///./test.db"

engine = create_engine(
    SQLALCHEMY_DATABASE_URL,
    connect_args={"check_same_thread": False},
)

TestingSessionLocal = sessionmaker(autocommit=False, autoflush=False, bind=engine)


def override_get_db():
    """Override the get_db dependency for testing"""
    try:
        db = TestingSessionLocal()
        yield db
    finally:
        db.close()


app.dependency_overrides[get_db] = override_get_db


@pytest.fixture(scope="session")
def db_engine():
    """Create test database engine"""
    Base.metadata.create_all(bind=engine)
    yield engine
    Base.metadata.drop_all(bind=engine)


@pytest.fixture
def db(db_engine):
    """Create test database session"""
    connection = db_engine.connect()
    transaction = connection.begin()
    session = TestingSessionLocal(bind=connection)
    
    yield session
    
    session.close()
    transaction.rollback()
    connection.close()


@pytest.fixture
def client():
    """Create test client"""
    Base.metadata.create_all(bind=engine)
    yield TestClient(app)
    Base.metadata.drop_all(bind=engine)


@pytest.fixture
def admin_user(db):
    """Create an admin user for testing"""
    admin = User(
        email="admin@test.com",
        hashed_password=get_password_hash("password123"),
        role="Admin",
        firm_id=1
    )
    db.add(admin)
    db.commit()
    db.refresh(admin)
    return admin


@pytest.fixture
def partner_user(db):
    """Create a partner user for testing"""
    partner = User(
        email="partner@test.com",
        hashed_password=get_password_hash("password123"),
        role="Partner",
        firm_id=1
    )
    db.add(partner)
    db.commit()
    db.refresh(partner)
    return partner


@pytest.fixture
def manager_user(db):
    """Create a manager user for testing"""
    manager = User(
        email="manager@test.com",
        hashed_password=get_password_hash("password123"),
        role="Manager",
        firm_id=1
    )
    db.add(manager)
    db.commit()
    db.refresh(manager)
    return manager


@pytest.fixture
def staff_user(db):
    """Create a staff user for testing"""
    staff = User(
        email="staff@test.com",
        hashed_password=get_password_hash("password123"),
        role="Senior Associate",
        firm_id=1
    )
    db.add(staff)
    db.commit()
    db.refresh(staff)
    return staff


@pytest.fixture
def test_client(db):
    """Create a test client for testing"""
    client = Client(
        name="Test Corporation",
        email="test@corp.com",
        phone="+1234567890",
        created_by=1,
        is_deleted=False
    )
    db.add(client)
    db.commit()
    db.refresh(client)
    return client


@pytest.fixture
def auth_token(client, partner_user):
    """Get authentication token for partner user"""
    response = client.post(
        "/api/v1/auth/token",
        json={
            "email": "partner@test.com",
            "password": "password123"
        }
    )
    return response.json()["access_token"]


@pytest.fixture
def admin_token(client, admin_user):
    """Get authentication token for admin user"""
    response = client.post(
        "/api/v1/auth/token",
        json={
            "email": "admin@test.com",
            "password": "password123"
        }
    )
    return response.json()["access_token"]


@pytest.fixture
def headers(auth_token):
    """Create authorization headers"""
    return {
        "Authorization": f"Bearer {auth_token}",
        "Content-Type": "application/json"
    }


@pytest.fixture
def admin_headers(admin_token):
    """Create admin authorization headers"""
    return {
        "Authorization": f"Bearer {admin_token}",
        "Content-Type": "application/json"
    }
