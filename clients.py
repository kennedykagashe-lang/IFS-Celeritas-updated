# api/clients.py - Client Management Module
from fastapi import APIRouter, Depends, HTTPException, status, Query
from sqlalchemy.orm import Session
from typing import List
import logging
import uuid

from database import get_db
from models import Client, Engagement, User
from schemas import ClientCreate, ClientOut
from security import has_role
from config import settings
from error_handling import (
    NotFoundError,
    AuthorizationError,
    ConflictError,
    DatabaseError,
    FieldValidator,
    ValidationError
)
from input_validation import (
    InputSanitizer,
    QueryParamValidator,
    RequestValidator
)

logger = logging.getLogger(__name__)

router = APIRouter()

@router.post("/", response_model=ClientOut, status_code=status.HTTP_201_CREATED)
def create_new_client(
    client: ClientCreate,
    db: Session = Depends(get_db),
    current_user: User = Depends(has_role(["Admin", "Partner", "Manager"]))
):
    """
    POST /api/v1/clients - Create new client with validation and error handling.
    RBAC: Requires Admin, Partner, or Manager role.
    """
    try:
        # Convert to dict for validation
        data = client.model_dump()
        
        # Validate required fields
        data = RequestValidator.validate_required_fields(
            data,
            required_fields=["name", "email"]
        )
        
        # Validate email format
        if data.get("email"):
            email = FieldValidator.validate_email(data["email"])
            data["email"] = email.lower()
        
        # Sanitize string inputs
        data["name"] = InputSanitizer.sanitize_string(data["name"])
        
        # Validate name length
        name = FieldValidator.validate_length(data["name"], "name", min_len=2, max_len=100)
        data["name"] = name
        
        # Check for duplicate email
        existing = db.query(Client).filter(
            Client.email == data["email"],
            Client.is_deleted == False
        ).first()
        
        if existing:
            raise ConflictError(
                f"Client with email '{data['email']}' already exists",
                {"field": "email", "value": data["email"]}
            )
        
        # Create client
        db_client = Client(
            **data,
            classification="Private",
            compliance_status="Pending Onboarding",
            unique_client_code=f"CLI-{str(uuid.uuid4())[:8].upper()}",
            created_by=current_user.id
        )
        db.add(db_client)
        db.commit()
        db.refresh(db_client)
        
        logger.info(f"Client created: {db_client.id} by {current_user.email}")
        return db_client
        
    except (ValidationError, ConflictError):
        raise
    except Exception as e:
        db.rollback()
        logger.error(f"Error creating client: {str(e)}", exc_info=True)
        raise DatabaseError("create", str(e), "Client")

@router.get("/", response_model=List[ClientOut])
def list_all_clients(
    skip: int = Query(0, ge=0),
    limit: int = Query(100, ge=1, le=1000),
    sort: str = Query("name"),
    search: str = None,
    db: Session = Depends(get_db),
    current_user: User = Depends(has_role(["Partner", "Manager", "Senior Associate"]))
):
    """
    GET /api/v1/clients - List all clients with pagination and sorting.
    """
    # Validate pagination
    skip, limit = QueryParamValidator.validate_pagination(skip, limit)
    
    # Validate sort
    field, direction = QueryParamValidator.validate_sort(
        sort,
        allowed_fields=["name", "email", "created_at", "id"]
    )
    
    # Build query
    query = db.query(Client).filter(Client.is_deleted == False)
    
    # Apply search filter if provided
    if search:
        search = InputSanitizer.sanitize_string(search)
        query = query.filter(Client.name.ilike(f"%{search}%"))
    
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
    """
    GET /api/v1/clients/{client_id} - Get specific client.
    """
    client = db.query(Client).filter(
        Client.id == client_id,
        Client.is_deleted == False
    ).first()
    
    if not client:
        raise NotFoundError("Client", client_id)
    
    return client

@router.get("/{client_id}/engagements", description="Get all engagements for a client.")
def get_client_engagements(
    client_id: int,
    db: Session = Depends(get_db),
    current_user: User = Depends(has_role(settings.ROLES))
):
    """
    GET /api/v1/clients/{client_id}/engagements - Get all engagements for a client.
    """
    # Verify client exists
    client = db.query(Client).filter(Client.id == client_id).first()
    if not client:
        raise NotFoundError("Client", client_id)
    
    try:
        engagements = db.query(Engagement).filter(Engagement.client_id == client_id).all()
        return engagements
    except Exception as e:
        logger.error(f"Error fetching engagements: {str(e)}", exc_info=True)
        raise DatabaseError("read", str(e), "Engagement")

@router.delete("/{client_id}")
def delete_client(
    client_id: int,
    db: Session = Depends(get_db),
    current_user: User = Depends(has_role(["Partner"]))
):
    """
    DELETE /api/v1/clients/{client_id} - Soft delete a client. Only Partners can delete.
    """
    if current_user.role != "Partner":
        raise AuthorizationError("Only Partners can delete clients")
    
    client = db.query(Client).filter(Client.id == client_id).first()
    
    if not client:
        raise NotFoundError("Client", client_id)
    
    try:
        client.is_deleted = True
        db.commit()
        logger.info(f"Client deleted: {client_id} by {current_user.email}")
        return {"message": f"Client {client_id} deleted successfully"}
    except Exception as e:
        db.rollback()
        logger.error(f"Error deleting client: {str(e)}", exc_info=True)
        raise DatabaseError("delete", str(e), "Client")