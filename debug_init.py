#!/usr/bin/env python3
"""Test app initialization with error output"""
import sys
import traceback

try:
    print("1. Importing FastAPI...")
    from fastapi import FastAPI
    print("   ✓ FastAPI imported")
    
    print("2. Importing config...")
    from config import settings
    print("   ✓ Config imported")
    
    print("3. Importing database...")
    from database import Base
    print("   ✓ Database imported")
    
    print("4. Importing security...")
    from security import create_initial_admin_user
    print("   ✓ Security imported")
    
    print("5. Importing all routers...")
    from auth import router as auth_router
    from clients import router as clients_router
    from audit import router as audit_router
    from tax import router as tax_router
    from accounting import router as accounting_router
    from advisory import router as advisory_router
    from time_billing import router as time_billing_router
    from firm_finance import router as firm_finance_router
    from capacity import router as capacity_router
    from grc import router as grc_router
    from docs import router as docs_router
    from hr import router as hr_router
    from crm import router as crm_router
    from reporting import router as reporting_router
    from integration import router as integration_router
    from admin import router as admin_router
    print("   ✓ All routers imported")
    
    print("6. Creating FastAPI app...")
    from sqlalchemy import create_engine
    from sqlalchemy.orm import sessionmaker
    from contextlib import asynccontextmanager
    
    engine = create_engine(settings.DATABASE_URL, connect_args={"check_same_thread": False})
    SessionLocal = sessionmaker(autocommit=False, autoflush=False, bind=engine)
    
    @asynccontextmanager
    async def lifespan(app: FastAPI):
        print("   [lifespan] Creating tables...")
        Base.metadata.create_all(bind=engine)
        print("   [lifespan] Creating admin user...")
        with SessionLocal() as db:
            create_initial_admin_user(db)
        print("   [lifespan] Startup complete")
        yield
        print("   [lifespan] Shutdown")
    
    app = FastAPI(lifespan=lifespan)
    print("   ✓ FastAPI app created")
    
    print("7. Including routers...")
    routers = [
        (auth_router, "/api/v1/auth", "1. Authentication"),
        (clients_router, "/api/v1/clients", "2. Clients"),
        (audit_router, "/api/v1/audit", "3. Audit"),
        (tax_router, "/api/v1/tax", "4. Tax"),
        (accounting_router, "/api/v1/accounting", "5. Accounting"),
        (advisory_router, "/api/v1/advisory", "6. Advisory"),
        (time_billing_router, "/api/v1/time", "7. Time"),
        (firm_finance_router, "/api/v1/finance", "8. Finance"),
        (capacity_router, "/api/v1/capacity", "9. Capacity"),
        (grc_router, "/api/v1/grc", "10. GRC"),
        (docs_router, "/api/v1/docs", "11. Docs"),
        (hr_router, "/api/v1/hr", "12. HR"),
        (crm_router, "/api/v1/crm", "13. CRM"),
        (reporting_router, "/api/v1/reporting", "14. Reporting"),
        (integration_router, "/api/v1/integration", "15. Integration"),
        (admin_router, "/api/v1/admin", "16. Admin"),
    ]
    
    for router, prefix, tag in routers:
        try:
            app.include_router(router, prefix=prefix, tags=[tag])
            print(f"   ✓ {tag} included ({len(router.routes)} routes)")
        except Exception as e:
            print(f"   ✗ {tag} FAILED: {e}")
            traceback.print_exc()
    
    print("\n8. Final route count:")
    api_routes = [r for r in app.routes if hasattr(r, 'path') and 'api/v1' in str(r.path)]
    print(f"   Total API routes: {len(api_routes)}")
    
    reporting_routes = [r for r in app.routes if hasattr(r, 'path') and 'reporting' in r.path]
    if reporting_routes:
        print(f"   ✓ Reporting routes found: {len(reporting_routes)}")
    else:
        print(f"   ✗ Reporting routes NOT found")
    
    print("\n✓ App initialization successful!")
    
except Exception as e:
    print(f"\n✗ FATAL ERROR: {e}")
    traceback.print_exc()
    sys.exit(1)
