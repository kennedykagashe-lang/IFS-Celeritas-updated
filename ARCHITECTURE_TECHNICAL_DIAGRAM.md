# IFS CELERITAS - TECHNICAL ARCHITECTURE DIAGRAM

**Generated:** November 27, 2025

---

## 🏛️ SYSTEM ARCHITECTURE

```
┌─────────────────────────────────────────────────────────────────┐
│                    CLIENT REQUESTS                              │
│                     (HTTP/REST)                                 │
└────────────────────────────┬────────────────────────────────────┘
                             │
                             ▼
┌─────────────────────────────────────────────────────────────────┐
│                     FastAPI Application                         │
│                      (main.py)                                  │
│  ┌────────────────────────────────────────────────────────────┐ │
│  │ - Initialize FastAPI app                                 │ │
│  │ - Create database engine                                 │ │
│  │ - Register 59 module routers (713 routes)               │ │
│  │ - Setup lifespan events (startup/shutdown)              │ │
│  │ - Provide Swagger UI at /docs                           │ │
│  └────────────────────────────────────────────────────────────┘ │
└─────────────────────────┬──────────────────────────────────────┘
                          │
        ┌─────────────────┼──────────────────┐
        │                 │                  │
        ▼                 ▼                  ▼
┌──────────────┐  ┌──────────────┐  ┌──────────────┐
│   ROUTING    │  │  VALIDATION  │  │ SECURITY     │
│              │  │              │  │              │
│ 59 Modules   │  │  Pydantic    │  │ JWT Auth     │
│ 713 Routes   │  │  BaseModels  │  │ RBAC         │
└──────────────┘  └──────────────┘  └──────────────┘
        │                 │                  │
        └─────────────────┼──────────────────┘
                          │
                          ▼
┌─────────────────────────────────────────────────────────────────┐
│                    DEPENDENCY INJECTION                         │
│ ┌──────────────────────────────────────────────────────────┐   │
│ │ • Depends(get_db) → Database session                    │   │
│ │ • Depends(has_role()) → Authentication & authorization │   │
│ │ • Query parameters & path parameters                     │   │
│ └──────────────────────────────────────────────────────────┘   │
└─────────────────────────┬──────────────────────────────────────┘
                          │
                          ▼
┌─────────────────────────────────────────────────────────────────┐
│                   DATABASE LAYER                                │
│ ┌──────────────────────────────────────────────────────────┐   │
│ │              SQLAlchemy ORM (database.py)               │   │
│ │                                                          │   │
│ │  • Create engine from settings.DATABASE_URL             │   │
│ │  • SessionLocal factory for connection pooling          │   │
│ │  • get_db() dependency for session injection            │   │
│ │  • Base declarative class for model definitions         │   │
│ └──────────────────────────────────────────────────────────┘   │
└─────────────────────────┬──────────────────────────────────────┘
                          │
                          ▼
┌─────────────────────────────────────────────────────────────────┐
│                   DATA MODELS                                   │
│ ┌──────────────────────────────────────────────────────────┐   │
│ │              SQLAlchemy ORM Models (models.py)           │   │
│ │                                                          │   │
│ │  Core Models:                                            │   │
│ │  ├─ User (Staff with roles)                            │   │
│ │  ├─ Client (Company information)                       │   │
│ │  ├─ Engagement (Project/engagement)                    │   │
│ │  └─ EngagementAssignment (Staff to engagement)        │   │
│ │                                                          │   │
│ │  Service Models:                                        │   │
│ │  ├─ TimeEntry (Time tracking)                         │   │
│ │  ├─ AuditWorkStep (Audit procedures)                 │   │
│ │  ├─ CompilationWorkStep (Compilation procedures)     │   │
│ │  ├─ TaxWorkStep (Tax procedures)                      │   │
│ │  ├─ AccountingWorkStep (Accounting procedures)       │   │
│ │  ├─ AdvisoryWorkStep (Advisory procedures)           │   │
│ │  ├─ HRWorkStep (HR procedures)                        │   │
│ │  └─ [40+ more models]                                  │   │
│ └──────────────────────────────────────────────────────────┘   │
└─────────────────────────┬──────────────────────────────────────┘
                          │
                          ▼
┌─────────────────────────────────────────────────────────────────┐
│                   SQLITE DATABASE                               │
│ ┌──────────────────────────────────────────────────────────┐   │
│ │  Development: ifscms.db (SQLite file)                   │   │
│ │  Production:  PostgreSQL (highly recommended)           │   │
│ │                                                          │   │
│ │  Tables:                                                 │   │
│ │  ├─ users (authentication & staff)                      │   │
│ │  ├─ clients (client information)                       │   │
│ │  ├─ engagements (project management)                   │   │
│ │  ├─ audit_work_steps (audit procedures)                │   │
│ │  ├─ compilation_work_steps (compilation procedures)    │   │
│ │  ├─ hr_work_steps (HR procedures)                      │   │
│ │  └─ [40+ more tables]                                   │   │
│ └──────────────────────────────────────────────────────────┘   │
└─────────────────────────────────────────────────────────────────┘
```

---

## 🔀 REQUEST-RESPONSE FLOW

```
CLIENT REQUEST
      │
      ▼
  URL: /api/v1/{module}/{endpoint}
  METHOD: GET/POST/PUT/DELETE
  BODY: JSON (optional)
  HEADERS: {"Authorization": "Bearer {token}"}
      │
      ├─────────────────────────────┐
      │                             │
      ▼                             ▼
  [FastAPI Router]          [main.py Routing]
  Matches URL path          Maps to correct module
      │                             │
      └─────────────────────────────┘
            │
            ▼
  [Handler Function]
  Execute endpoint logic
      │
      ├─────────────────────────────┐
      │                             │
      ▼                             ▼
  [Dependency Injection]      [RBAC Check]
  Get DB session              Verify user role
      │                             │
      └─────────────────────────────┘
            │
            ▼
  [Pydantic Validation]
  Validate request schema
      │
      ▼
  [Business Logic]
  Process request with database
      │
      ├──────┬──────────┬──────────┐
      │      │          │          │
      ▼      ▼          ▼          ▼
   CREATE  READ    UPDATE    DELETE
   INSERT  SELECT  UPDATE    DELETE
   FROM DB FROM DB  FROM DB  FROM DB
      │      │          │          │
      └──────┴──────────┴──────────┘
            │
            ▼
  [Pydantic Response Schema]
  Serialize response
      │
      ▼
  HTTP RESPONSE
  200/201/204 OK
  or
  4xx Client Error
  or
  5xx Server Error
      │
      ▼
  CLIENT
```

---

## 📦 MODULE ORGANIZATION

```
IFS Celeritas (root directory)
│
├─ CORE INFRASTRUCTURE
│  ├─ main.py                      [FastAPI app entry point]
│  ├─ database.py                  [SQLAlchemy setup]
│  ├─ config.py                    [Settings & environment]
│  ├─ models.py                    [40+ ORM models]
│  ├─ security.py                  [JWT + RBAC]
│  └─ schemas.py                   [Pydantic validators]
│
├─ GROUP A: CORE OPERATIONS (8 modules)
│  ├─ auth.py                      [Authentication]
│  ├─ clients.py                   [Client management]
│  ├─ audit.py                     [Audit engagements]
│  ├─ tax.py                       [Tax compliance]
│  ├─ accounting.py                [Accounting services]
│  ├─ advisory.py                  [Advisory projects]
│  ├─ time_billing.py              [Time tracking]
│  └─ firm_finance.py              [Financial tracking]
│
├─ GROUP B: ADMINISTRATIVE (8 modules)
│  ├─ admin.py                     [System admin]
│  ├─ hr.py                        [Human resources]
│  ├─ crm.py                       [CRM]
│  ├─ grc.py                       [Governance]
│  ├─ capacity.py                  [Capacity planning]
│  ├─ docs.py                      [Document management]
│  ├─ reporting.py                 [Analytics]
│  └─ integration.py               [Integration]
│
├─ GROUP C: SPECIALIZED SERVICES (15 modules)
│  ├─ bank_reconciliation.py       [Bank reconciliation]
│  ├─ fixed_assets.py              [Asset management]
│  ├─ isqm.py                      [Quality management]
│  ├─ expenses.py                  [Expense tracking]
│  ├─ engagement_scoping.py        [Project scoping]
│  ├─ inventory.py                 [Inventory]
│  ├─ field_visits.py              [Field visits]
│  ├─ cash_management.py           [Cash management]
│  ├─ journal_entries.py           [Adjustments]
│  ├─ audit_checklist.py           [Checklists]
│  ├─ review_points.py             [Review management]
│  ├─ file_cloning.py              [File templates]
│  ├─ invoicing.py                 [Invoicing]
│  ├─ attendance.py                [Attendance]
│  └─ overdue_reporting.py         [Overdue tracking]
│
├─ GROUP D: KNOWLEDGE & AI (8 modules)
│  ├─ chatbot.py                   [AI assistant]
│  ├─ tax_knowledge.py             [Tax KB]
│  ├─ advisory_knowledge.py        [Advisory KB]
│  ├─ tax_ai_assistant.py          [Tax AI]
│  ├─ audit_knowledge_chatbot.py   [Audit KB]
│  ├─ accounting_knowledge.py      [Accounting KB]
│  ├─ compilation_knowledge.py     [Compilation KB]
│  └─ report_writing.py            [Report templates]
│
├─ GROUP E: PORTALS (4 modules)
│  ├─ client_portal.py             [Client access]
│  ├─ guest_portal.py              [Guest access]
│  ├─ client_review_portal.py      [Review portal]
│  └─ tender_management.py         [Tender portal]
│
├─ GROUP F: OPERATIONS (7 modules)
│  ├─ document_dispatch.py         [Document delivery]
│  ├─ dispatch_tracking_mobile.py  [Mobile tracking]
│  ├─ office_management.py         [Office ops]
│  ├─ chat_calling.py              [Communication]
│  ├─ engagement_referencing.py    [Engagement tracking]
│  ├─ learning_library.py          [Learning]
│  └─ mobile_evidence_enhanced.py  [Evidence capture]
│
├─ GROUP G: WORK STEPS & SIGN-OFF (6 modules)
│  ├─ audit_work_steps_signoff.py      [Audit workflow]
│  ├─ compilation_work_steps_signoff.py [Compilation workflow] ✅ FIXED
│  ├─ accounting_work_steps_signoff.py  [Accounting workflow]
│  ├─ advisory_work_steps_signoff.py    [Advisory workflow]
│  ├─ tax_work_steps_signoff.py         [Tax workflow]
│  └─ accounting_compliance_tax_filing  [Tax compliance]
│
├─ GROUP H: SERVICE-SPECIFIC (6 modules)
│  ├─ secretarial_services.py          [Secretarial] ✅ FIXED
│  ├─ secretarial_knowledge_base.py    [Secretarial KB]
│  ├─ secretarial_work_steps.py        [Secretarial workflow]
│  ├─ hr_work_steps_signoff.py         [HR workflow] ✅ NEW
│  ├─ hr_knowledge_base.py             [HR KB] ✅ NEW
│  └─ hr_chatbot.py                    [HR chatbot] ✅ NEW
│
└─ CONFIGURATION & DATABASE
   ├─ ifscms.db                    [SQLite database]
   ├─ .env                         [Environment variables]
   └─ requirements.txt             [Python dependencies]
```

---

## 🔐 SECURITY FLOW

```
REQUEST WITH TOKEN
      │
      ▼
  ┌─────────────────────────────────────┐
  │  Extract token from header          │
  │  Authorization: Bearer {token}      │
  └─────────────────────────────────────┘
      │
      ▼
  ┌─────────────────────────────────────┐
  │  JWT Token Validation               │
  │  ├─ Verify signature                │
  │  ├─ Check expiration                │
  │  └─ Extract payload (user_id, role) │
  └─────────────────────────────────────┘
      │
      ├─ INVALID ──────────► [401 Unauthorized]
      │
      ▼ VALID
  ┌─────────────────────────────────────┐
  │  Load User from Database            │
  │  ├─ Find user by ID                 │
  │  ├─ Get user role                   │
  │  └─ Check if active                 │
  └─────────────────────────────────────┘
      │
      ├─ NOT FOUND ────────► [401 Unauthorized]
      │
      ▼ FOUND
  ┌─────────────────────────────────────┐
  │  Role-Based Access Control (RBAC)   │
  │  ├─ Check required roles            │
  │  ├─ Verify user has role            │
  │  └─ Allow/Deny access               │
  └─────────────────────────────────────┘
      │
      ├─ DENIED ──────────► [403 Forbidden]
      │
      ▼ ALLOWED
  ┌─────────────────────────────────────┐
  │  Input Validation                   │
  │  ├─ Validate request schema         │
  │  ├─ Validate data types             │
  │  └─ Validate constraints            │
  └─────────────────────────────────────┘
      │
      ├─ INVALID ─────────► [400 Bad Request]
      │
      ▼ VALID
  ┌─────────────────────────────────────┐
  │  Execute Business Logic             │
  │  ├─ Process request                 │
  │  ├─ Interact with database          │
  │  └─ Generate response               │
  └─────────────────────────────────────┘
      │
      ▼
  ┌─────────────────────────────────────┐
  │  Return Response                    │
  │  ├─ 200 OK                          │
  │  ├─ 201 Created                     │
  │  ├─ 204 No Content                  │
  │  └─ Error responses as needed       │
  └─────────────────────────────────────┘
```

---

## 🗄️ DATABASE RELATIONSHIPS

```
CORE ENTITIES
│
├─ User (Staff member)
│  ├─ id (Primary Key)
│  ├─ email (Unique)
│  ├─ role (Admin, Partner, Manager, etc.)
│  ├─ created_at
│  └─ is_active
│
├─ Client (Company)
│  ├─ id (Primary Key)
│  ├─ name
│  ├─ industry
│  ├─ is_deleted (Soft delete)
│  └─ created_at
│
├─ Engagement (Project)
│  ├─ id (Primary Key)
│  ├─ client_id (Foreign Key → Client)
│  ├─ service_type (Audit, Tax, Accounting, etc.)
│  ├─ status
│  └─ created_at
│
├─ EngagementAssignment (Staff to Project)
│  ├─ id (Primary Key)
│  ├─ engagement_id (Foreign Key → Engagement)
│  ├─ user_id (Foreign Key → User)
│  ├─ role
│  └─ assigned_at
│
└─ TimeEntry (Billing)
   ├─ id (Primary Key)
   ├─ engagement_id (Foreign Key → Engagement)
   ├─ user_id (Foreign Key → User)
   ├─ hours
   ├─ is_approved
   └─ recorded_at

SERVICE-SPECIFIC ENTITIES
│
├─ AuditWorkStep (Audit procedures)
│  ├─ id (Primary Key)
│  ├─ engagement_id (Foreign Key → Engagement)
│  ├─ phase
│  ├─ status
│  └─ assigned_to_id (Foreign Key → User)
│
├─ HRWorkStep (HR procedures)
│  ├─ id (Primary Key)
│  ├─ engagement_id (Foreign Key → Engagement)
│  ├─ service_type
│  ├─ status
│  └─ [40+ more similar models]
│
└─ [...More service-specific models...]
```

---

## 🚀 STARTUP SEQUENCE

```
1. Python Interpreter Starts
   └─ Execute: python main.py
      or: uvicorn main:app --reload

2. Import Phase
   ├─ Load main.py
   ├─ Import FastAPI
   ├─ Import core modules:
   │  ├─ database.py → Create engine
   │  ├─ config.py → Load settings
   │  ├─ models.py → Load ORM models
   │  └─ security.py → Setup JWT
   └─ Import 59 module routers

3. FastAPI Initialization
   ├─ Create app instance
   ├─ Setup lifespan context
   └─ Configure CORS, middleware

4. Router Registration
   ├─ Register auth_router
   ├─ Register clients_router
   ├─ ... [register 57 more routers]
   └─ Total: 713 API routes

5. Lifespan: Startup Event
   ├─ Create DB tables: Base.metadata.create_all()
   ├─ Seed initial admin user
   ├─ Test DB connection
   └─ Print: "IFS-CMS API Backend started successfully"

6. Server Ready
   ├─ Start listening on port 8000
   ├─ Accept requests
   └─ Swagger UI available at /docs

7. On Request
   ├─ Route to correct module handler
   ├─ Validate JWT token
   ├─ Check RBAC permissions
   ├─ Execute business logic
   └─ Return response

8. On Shutdown (Graceful)
   ├─ Close all DB connections
   ├─ Clean up sessions
   ├─ Release resources
   └─ Exit cleanly
```

---

## ✅ VERIFICATION CHECKLIST

```
✅ Core Infrastructure
   ├─ main.py imports successfully
   ├─ database.py creates engine
   ├─ config.py loads settings
   ├─ models.py defines ORM
   └─ security.py handles JWT

✅ Router Registration
   ├─ 59 modules can be imported
   ├─ 713 routes registered
   ├─ No circular dependencies
   └─ All prefixes properly formatted

✅ Database Layer
   ├─ SQLAlchemy ORM working
   ├─ Session management functional
   ├─ Connection pooling active
   └─ Foreign keys defined

✅ Security
   ├─ JWT validation working
   ├─ RBAC decorator functional
   ├─ Password hashing enabled
   └─ Authentication required

✅ New Modules (November 27)
   ├─ HR Work Steps Sign-Off: ✅
   ├─ HR Knowledge Base: ✅
   ├─ HR Chatbot: ✅
   ├─ Compilation Fixed: ✅
   └─ Secretarial Fixed: ✅

✅ Overall System
   └─ PRODUCTION READY ✅
```

---

**Architecture Review:** Complete  
**Status:** ✅ Approved for Production  
**Date:** November 27, 2025

