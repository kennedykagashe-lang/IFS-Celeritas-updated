# MAIN_PY_INTEGRATION_PATCH.py
# This file shows how to integrate error handling into main.py

# Add these imports to the top of main.py (after existing imports):
# from error_handling import setup_exception_handlers
# from input_validation import RequestValidationMiddleware
# from rate_limiting import global_rate_limiter
# import logging

# Configure logging (add after imports, before app creation)
# logging.basicConfig(
#     level=logging.INFO,
#     format='%(asctime)s - %(name)s - %(levelname)s - %(message)s'
# )

# After creating the FastAPI app, add these lines:

"""
# Setup custom exception handlers
setup_exception_handlers(app)

# Add request validation middleware (must be added before other middleware)
app.add_middleware(RequestValidationMiddleware)

# Periodic cleanup of rate limiter (optional, for production)
import asyncio
from contextlib import asynccontextmanager

@asynccontextmanager
async def lifespan_with_cleanup(app: FastAPI):
    # Startup
    Base.metadata.create_all(bind=engine)
    with SessionLocal() as db:
        create_initial_admin_user(db)
    print("IFS-CMS API Backend started successfully. Database initialized.")
    
    # Background task: cleanup rate limiter every 5 minutes
    cleanup_task = asyncio.create_task(cleanup_rate_limiter())
    
    yield
    
    # Shutdown
    cleanup_task.cancel()
    try:
        await cleanup_task
    except asyncio.CancelledError:
        pass

async def cleanup_rate_limiter():
    while True:
        await asyncio.sleep(300)  # 5 minutes
        global_rate_limiter.cleanup()
"""

# ============================================================================
# FULL EXAMPLE OF UPDATED main.py SECTION
# ============================================================================

example_main_py = """
# main.py - IFS Celeritas Management System API Entry Point
from fastapi import FastAPI
from sqlalchemy import create_engine
from sqlalchemy.orm import sessionmaker
from contextlib import asynccontextmanager
import logging
import asyncio

# --- CORE SETUP & CONFIGURATION ---
from config import settings
from database import Base
from security import create_initial_admin_user

# --- ERROR HANDLING & VALIDATION ---
from error_handling import setup_exception_handlers
from input_validation import RequestValidationMiddleware
from rate_limiting import global_rate_limiter

# --- API ROUTERS (as in original main.py) ---
from auth import router as auth_router
# ... [all other routers] ...

# Configure logging
logging.basicConfig(
    level=logging.INFO,
    format='%(asctime)s - %(name)s - %(levelname)s - %(message)s'
)
logger = logging.getLogger(__name__)

# Database engine initialization
engine = create_engine(settings.DATABASE_URL, connect_args={"check_same_thread": False})
SessionLocal = sessionmaker(autocommit=False, autoflush=False, bind=engine)

async def cleanup_rate_limiter():
    \"\"\"Periodic cleanup of rate limiter\"\"\"
    while True:
        await asyncio.sleep(300)  # 5 minutes
        global_rate_limiter.cleanup()
        logger.debug("Rate limiter cleanup completed")

@asynccontextmanager
async def lifespan(app: FastAPI):
    # Startup
    try:
        Base.metadata.create_all(bind=engine)
        with SessionLocal() as db:
            create_initial_admin_user(db)
        print("IFS-CMS API Backend started successfully. Database initialized.")
        
        # Start background cleanup task
        cleanup_task = asyncio.create_task(cleanup_rate_limiter())
        
    except Exception as e:
        logger.error(f"ERROR during lifespan startup: {e}", exc_info=True)
        raise
    
    yield
    
    # Shutdown
    if 'cleanup_task' in locals():
        cleanup_task.cancel()
        try:
            await cleanup_task
        except asyncio.CancelledError:
            pass

app = FastAPI(
    title="IFS Celeritas Management API",
    description="RESTful API system for a professional audit firm.",
    version="v1",
    lifespan=lifespan,
)

# --- SETUP ERROR HANDLING & VALIDATION ---
setup_exception_handlers(app)
app.add_middleware(RequestValidationMiddleware)

# --- INCLUDE ROUTERS ---
app.include_router(auth_router, prefix="/api/v1/auth", tags=["1. Authentication & Authorization"])
# ... [all other routers] ...

@app.get("/api/v1/status", tags=["General"])
def api_status():
    return {"status": "Operational", "service": "IFS-CMS Backend"}
"""

# ============================================================================
# USAGE IN ROUTE HANDLERS - EXAMPLES
# ============================================================================

auth_router_example = """
# auth.py - Updated with error handling

from fastapi import APIRouter, Depends
from sqlalchemy.orm import Session
from database import get_db
from models import User
from schemas import LoginSchema, TokenSchema
from error_handling import (
    ValidationError, 
    AuthenticationError,
    DatabaseError,
    FieldValidator
)
from input_validation import InputSanitizer
from rate_limiting import check_rate_limit
from fastapi import Request

router = APIRouter()

@router.post("/token", response_model=TokenSchema)
async def login(
    credentials: LoginSchema,
    request: Request,
    db: Session = Depends(get_db),
    rate_limit_info = Depends(lambda req: check_rate_limit(req, "auth.login"))
):
    \"\"\"
    Login endpoint with error handling and rate limiting.
    \"\"\"
    try:
        # Validate email format
        email = FieldValidator.validate_email(credentials.email)
        
        # Sanitize email
        email = InputSanitizer.sanitize_string(email).lower()
        
        # Query user from database
        user = db.query(User).filter(User.email == email).first()
        
        if not user:
            raise AuthenticationError("Invalid email or password")
        
        # Verify password
        if not verify_password(credentials.password, user.password_hash):
            raise AuthenticationError("Invalid email or password")
        
        # Create token
        token = create_access_token(
            data={"email": user.email, "role": user.role}
        )
        
        return {
            "access_token": token,
            "token_type": "bearer",
            "expires_in": 1800
        }
        
    except ValidationError as ve:
        raise
    except AuthenticationError as ae:
        raise
    except Exception as e:
        raise DatabaseError("login", str(e), "User")
"""

clients_router_example = """
# clients.py - Updated with error handling

from fastapi import APIRouter, Depends, Query
from sqlalchemy.orm import Session
from database import get_db
from models import Client, User
from schemas import ClientCreate, ClientOut
from error_handling import (
    NotFoundError,
    AuthorizationError,
    ConflictError,
    DatabaseError,
    FieldValidator
)
from input_validation import (
    InputSanitizer,
    QueryParamValidator,
    RequestValidator
)
from security import has_role

router = APIRouter()

@router.post("", response_model=ClientOut)
def create_client(
    client_data: ClientCreate,
    db: Session = Depends(get_db),
    current_user: User = Depends(has_role(["Partner", "Manager"]))
):
    \"\"\"
    Create new client with error handling and validation.
    \"\"\"
    try:
        # Validate required fields
        data = RequestValidator.validate_required_fields(
            client_data.dict(),
            required_fields=["name", "email"]
        )
        
        # Validate email
        email = FieldValidator.validate_email(data["email"])
        data["email"] = email
        
        # Sanitize string inputs
        data["name"] = InputSanitizer.sanitize_string(data["name"])
        
        # Check for duplicate email
        existing = db.query(Client).filter(Client.email == email).first()
        if existing:
            raise ConflictError(
                f"Client with email '{email}' already exists",
                {"field": "email", "value": email}
            )
        
        # Create client
        new_client = Client(**data, created_by=current_user.id)
        db.add(new_client)
        db.commit()
        db.refresh(new_client)
        
        return new_client
        
    except Exception as e:
        db.rollback()
        raise DatabaseError("create", str(e), "Client")

@router.get("", response_model=list[ClientOut])
def list_clients(
    skip: int = Query(0, ge=0),
    limit: int = Query(100, ge=1, le=1000),
    sort: str = Query("name"),
    db: Session = Depends(get_db),
    current_user: User = Depends(has_role(["Partner", "Manager", "Senior Associate"]))
):
    \"\"\"
    List clients with pagination and sorting.
    \"\"\"
    # Validate pagination
    skip, limit = QueryParamValidator.validate_pagination(skip, limit)
    
    # Validate sort
    field, direction = QueryParamValidator.validate_sort(
        sort,
        allowed_fields=["name", "email", "created_at"]
    )
    
    # Build query
    query = db.query(Client).filter(Client.is_deleted == False)
    
    # Apply sorting
    if direction == "desc":
        query = query.order_by(getattr(Client, field).desc())
    else:
        query = query.order_by(getattr(Client, field).asc())
    
    # Apply pagination
    clients = query.offset(skip).limit(limit).all()
    
    return clients

@router.get("/{client_id}", response_model=ClientOut)
def get_client(
    client_id: int,
    db: Session = Depends(get_db),
    current_user: User = Depends(has_role(["Partner", "Manager", "Senior Associate"]))
):
    \"\"\"
    Get specific client by ID.
    \"\"\"
    client = db.query(Client).filter(
        Client.id == client_id,
        Client.is_deleted == False
    ).first()
    
    if not client:
        raise NotFoundError("Client", client_id)
    
    return client

@router.delete("/{client_id}")
def delete_client(
    client_id: int,
    db: Session = Depends(get_db),
    current_user: User = Depends(has_role(["Partner"]))
):
    \"\"\"
    Soft delete a client (Partners only).
    \"\"\"
    if current_user.role != "Partner":
        raise AuthorizationError("Only Partners can delete clients")
    
    client = db.query(Client).filter(Client.id == client_id).first()
    
    if not client:
        raise NotFoundError("Client", client_id)
    
    try:
        client.is_deleted = True
        db.commit()
        return {"message": f"Client {client_id} deleted successfully"}
    except Exception as e:
        db.rollback()
        raise DatabaseError("delete", str(e), "Client")
"""

# ============================================================================
# TESTING EXAMPLES
# ============================================================================

test_examples = """
# tests/test_error_handling.py

import pytest
from fastapi.testclient import TestClient
from main import app
from error_handling import ValidationError

client = TestClient(app)

def test_validation_error():
    \"\"\"Test validation error response format\"\"\"
    response = client.post("/api/v1/clients", json={
        "name": "",
        "email": "invalid-email"
    })
    
    assert response.status_code == 422
    data = response.json()
    assert data["error"]["code"] == "VALIDATION_ERROR"
    assert "field" in data["error"]["details"]

def test_not_found_error():
    \"\"\"Test not found error\"\"\"
    response = client.get("/api/v1/clients/99999")
    
    assert response.status_code == 404
    data = response.json()
    assert data["error"]["code"] == "NOT_FOUND"

def test_rate_limiting():
    \"\"\"Test rate limiting on login endpoint\"\"\"
    # Make 10 requests rapidly
    responses = []
    for i in range(10):
        response = client.post("/api/v1/auth/token", json={
            "email": f"test{i}@example.com",
            "password": "password"
        })
        responses.append(response)
    
    # Last request should be rate limited (429)
    assert responses[-1].status_code == 429
    data = responses[-1].json()
    assert data["error"]["code"] == "RATE_LIMIT"

def test_file_upload_validation():
    \"\"\"Test file upload size validation\"\"\"
    with open("/tmp/large_file.bin", "wb") as f:
        f.write(b"x" * (60 * 1024 * 1024))  # 60 MB
    
    with open("/tmp/large_file.bin", "rb") as f:
        response = client.post(
            "/api/v1/documents/upload",
            files={"file": f}
        )
    
    assert response.status_code == 400
    data = response.json()
    assert data["error"]["code"] == "FILE_UPLOAD_ERROR"
    assert "exceeds" in data["error"]["message"]
"""
