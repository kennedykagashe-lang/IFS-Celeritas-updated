# IFS Celeritas Management System - AI Coding Agent Instructions

## Project Overview
**IFS Celeritas** is a FastAPI-based RESTful API for professional audit firm management. It tracks clients, audit engagements (with ISA/GAAS compliance), time entries, staff assignments, and generates audit reports. The system enforces firm-specific role-based access control (RBAC) across 6 user roles: Admin, Partner, Manager, Senior Associate, Associate, Support Staff.

## Architecture & Key Components

### 1. **Module Structure** (Single-file organization at root level)
- **main.py**: FastAPI app initialization, lifespan events (DB table creation, admin user seeding), router registration
- **database.py**: SQLAlchemy engine, session factory, `get_db()` dependency for FastAPI routes
- **models.py**: SQLAlchemy ORM models (User, Client, Engagement, EngagementAssignment, TimeEntry, Document)
- **schemas.py**: Pydantic BaseModel validation/serialization schemas grouped by feature (Auth, Client, Engagement, TimeEntry)
- **config.py**: Settings via Pydantic BaseSettings (SECRET_KEY, DATABASE_URL, ROLES list, JWT config)
- **security.py**: JWT token creation/verification, password hashing (passlib), `has_role()` RBAC decorator
- **auth.py**, **clients.py**, **audit.py**, **time_billing.py**: Feature-specific APIRouter modules with dependency injection

### 2. **Critical Data Model Relationships**
```
User (1) ──has many──> TimeEntry (M)
User (1) ──has many──> EngagementAssignment (M)
Client (1) ──has many──> Engagement (M)
Engagement (1) ──has many──> EngagementAssignment (M)
Engagement (1) ──has many──> TimeEntry (M)
```
- **Engagement ID format**: Prefixed by service type (e.g., `A2025-ABC1` for audit) + UUID fragment
- **Soft deletes**: Client uses `is_deleted` boolean; prefer filtering rather than hard delete
- **Audit workflow states**: "Planning" → "Risk Assessment" → "Quality Control Complete" → report generation

### 3. **RBAC Implementation Pattern**
```python
from security import has_role

@router.post("/endpoint")
def handler(db: Session = Depends(get_db), 
            current_user: User = Depends(has_role(["Partner", "Manager"]))):
    # Only accessible by Partner or Manager roles
```
- Role hierarchy is **NOT enforced** (flat model)—explicitly list permitted roles in `has_role()` decorator
- Default roles defined in `config.ROLES` but not auto-hierarchical
- Admin role always has access to admin endpoints; use explicit role lists for other operations

## Development Workflows

### Database & Model Updates
1. Modify SQLAlchemy models in `models.py`
2. Update Pydantic schemas in `schemas.py` (separate Create/Out classes)
3. DB tables auto-created via `Base.metadata.create_all()` in main.py lifespan event
4. **No alembic migrations**—schema changes happen at app startup (dev-only approach)

### Adding New API Routes
1. Create router in new module (e.g., `new_feature.py`) with `router = APIRouter()`
2. Import and register in `main.py`: `app.include_router(new_router, prefix="/api/v1/...", tags=[...])`
3. Use `Depends(get_db)` for database access, `Depends(has_role(...))` for authorization
4. Return Pydantic schemas (from `schemas.py`) for JSON responses

### Authentication Flow
- **Login**: POST `/api/v1/auth/token` → returns `{access_token, token_type, expires_in}`
- **JWT creation**: `create_jwt_token(data={email, role}, expires_delta)` in `security.py`
- **Per-request validation**: `has_role()` decorator validates JWT and role membership
- **Token expiry**: Configurable via `settings.ACCESS_TOKEN_EXPIRE_MINUTES` (default: 30 min)

## Project-Specific Patterns

### 1. **Input Validation & Error Handling**
- Use Pydantic field validators (EmailStr, Field min/max constraints)
- Example: `hours: float = Field(..., gt=0, lt=24)` enforces billing hours bounds
- Return HTTP 404 for missing entities, 401 for auth failures, 400 for business logic violations
- Audit report generation: enforce "Quality Control Complete" status before allowing report generation

### 2. **Engagement Service Types**
Different logic branches by service type (Audit, Tax, Accounting, Advisory):
- **Audit**: Requires materiality benchmark, risk assessment summary; generates formatted ID with prefix `A`
- **Others**: Service type stored in Engagement model but logic not yet in routes (extensible design)

### 3. **Time Entry Approval Workflow**
- Staff log entries with `is_approved=False`
- Managers/Partners approve via POST `/api/v1/time/entries/approve` (bulk operation)
- Approval **not** cascaded—only mark specified entries as approved
- Hours validated: must be `> 0` and `< 24` (no negative or 24+ hour shifts)

### 4. **Client Soft Delete**
- Clients never hard-deleted; mark with `is_deleted=True`
- All client queries filter: `Client.is_deleted == False`
- Maintains audit trail and engagement history for deleted clients

## Integration & Dependencies

### External Libraries
- **FastAPI**: Web framework with automatic OpenAPI/Swagger docs
- **SQLAlchemy**: ORM with session-based transactions
- **Pydantic**: Data validation (v2 requires `from_attributes = True` in Config for ORM mode)
- **python-jose + passlib**: JWT signing and password hashing
- **pydantic-settings**: Environment-based config loading from `.env`

### Database
- **SQLite** by default (`ifscms.db`); production should use PostgreSQL
- Connection pooling: `check_same_thread=False` for SQLite only
- Transactions: auto-commit disabled; manual `db.commit()` required after modifications

## Running & Testing

### Start the API
```bash
uvicorn main:app --host 0.0.0.0 --port 8000 --reload
```
- FastAPI auto-generates docs at `http://localhost:8000/docs` (Swagger UI)

### Seeding Initial Data
- Admin user auto-created on startup via `create_initial_admin_user(db)` in security.py
- Customize admin credentials in that function before first run

## Common Pitfalls & Guidelines

1. **Import paths**: Use relative imports (`from ..database import get_db`) in API modules; root-level files use absolute from `config`, `models`, etc.
2. **Database session**: Always use `Depends(get_db)` to inject session; **never** import SessionLocal directly in routes
3. **Soft deletes**: Remember to filter `is_deleted == False` in all GET/LIST queries; hard delete logic should not exist
4. **Role validation**: Explicitly list required roles; don't assume hierarchy (e.g., Partner ≠ superior to Manager)
5. **Audit compliance**: Risk assessment, materiality, and quality control statuses are business-critical—validate state transitions strictly
6. **Response schemas**: Always return Pydantic schemas (`from schemas import ...`), never raw SQLAlchemy models
