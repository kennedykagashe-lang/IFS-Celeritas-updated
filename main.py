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

# --- LOGGING & MONITORING ---
from logging_config import LoggingSetup, get_logger
from monitoring import PerformanceMonitor, HealthCheck, EventLogger

# Setup structured logging
LoggingSetup.setup()
logger = get_logger(__name__)

# --- API ROUTERS (Absolute Imports) ---
from auth import router as auth_router
from clients import router as clients_router
from audit import router as audit_router
from time_billing import router as time_billing_router
from tax import router as tax_router
from accounting import router as accounting_router
from advisory import router as advisory_router
from firm_finance import router as firm_finance_router
from capacity import router as capacity_router
from grc import router as grc_router
from docs import router as docs_router
from hr import router as hr_router
from crm import router as crm_router
from reporting import router as reporting_router
from integration import router as integration_router
from admin import router as admin_router
from bank_reconciliation import router as bank_reconciliation_router
from overdue_reporting import router as overdue_reporting_router
from fixed_assets import router as fixed_assets_router
from isqm import router as isqm_router
from expenses import router as expenses_router
from chatbot import router as chatbot_router
from engagement_scoping import router as engagement_scoping_router
from inventory import router as inventory_router
from field_visits import router as field_visits_router
from cash_management import router as cash_management_router
from journal_entries import router as journal_entries_router
from audit_checklist import router as audit_checklist_router
from review_points import router as review_points_router
from file_cloning import router as file_cloning_router
from tax_knowledge import router as tax_knowledge_router
from advisory_knowledge import router as advisory_knowledge_router
from report_writing import router as report_writing_router
from tax_ai_assistant import router as tax_ai_assistant_router
from client_portal import router as client_portal_router
from guest_portal import router as guest_portal_router
from client_review_portal import router as client_review_portal_router
from tender_management import router as tender_management_router
from document_dispatch import router as document_dispatch_router
from dispatch_tracking_mobile import router as dispatch_tracking_mobile_router
from office_management import router as office_management_router
from chat_calling import router as chat_calling_router
from invoicing import router as invoicing_router
from attendance import router as attendance_router
from audit_knowledge_chatbot import router as audit_knowledge_router
from accounting_knowledge import router as accounting_knowledge_router
from compilation_knowledge import router as compilation_knowledge_router
from engagement_referencing import router as engagement_referencing_router
from audit_work_steps_signoff import router as audit_work_steps_signoff_router
from compilation_work_steps_signoff import router as compilation_work_steps_signoff_router
from accounting_work_steps_signoff import router as accounting_work_steps_signoff_router
from accounting_compliance_tax_filing import router as accounting_compliance_tax_filing_router
from advisory_work_steps_signoff import router as advisory_work_steps_signoff_router
from tax_work_steps_signoff import router as tax_work_steps_signoff_router
from secretarial_services import router as secretarial_services_router
from secretarial_knowledge_base import router as secretarial_knowledge_base_router
from secretarial_work_steps import router as secretarial_work_steps_router
from hr_work_steps_signoff import router as hr_work_steps_signoff_router
from hr_knowledge_base import router as hr_knowledge_base_router
from hr_chatbot import router as hr_chatbot_router
# from client_accounting import router as client_accounting_router  # Disabled: import issues
# from company import router as company_router  # Disabled: import issues
# from analytics_reporting import router as analytics_reporting_router  # Disabled: import issues


# NOTE: ai.py and workflow.py routers are not yet created; commented out for now
# from ai import router as ai_router
# from workflow import router as workflow_router

# Database engine initialization (Moved from database.py for main context)
engine = create_engine(settings.DATABASE_URL, connect_args={"check_same_thread": False})
SessionLocal = sessionmaker(autocommit=False, autoflush=False, bind=engine)

async def cleanup_rate_limiter():
    """Periodic cleanup of rate limiter every 5 minutes"""
    while True:
        await asyncio.sleep(300)  # 5 minutes
        global_rate_limiter.cleanup()
        logger.debug("Rate limiter cleanup completed")

@asynccontextmanager
async def lifespan(app: FastAPI):
    # Startup: Create tables and ensure initial data (e.g., Admin user) exists
    try:
        Base.metadata.create_all(bind=engine)
        with SessionLocal() as db:
            create_initial_admin_user(db)
        print("IFS-CMS API Backend started successfully. Database initialized.")
        
        # Start background rate limiter cleanup task
        cleanup_task = asyncio.create_task(cleanup_rate_limiter())
        
    except Exception as e:
        logger.error(f"ERROR during lifespan startup: {e}", exc_info=True)
        print(f"ERROR during lifespan startup: {e}")
        import traceback
        traceback.print_exc()
    
    yield
    
    # Shutdown: Cancel cleanup task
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
app.include_router(clients_router, prefix="/api/v1/clients", tags=["2. Client Management"])
app.include_router(audit_router, prefix="/api/v1/audit", tags=["3. Audit Department"])
app.include_router(tax_router, prefix="/api/v1/tax", tags=["4. Tax Compliance Center"])     
app.include_router(accounting_router, prefix="/api/v1/accounting", tags=["5. Accounting Services"]) 
app.include_router(advisory_router, prefix="/api/v1/advisory", tags=["6. Advisory Projects"])    
app.include_router(time_billing_router, prefix="/api/v1/time", tags=["7. Time Tracking & Billing"])
app.include_router(firm_finance_router, prefix="/api/v1/finance", tags=["8. Financial Tracking & Margin"])
app.include_router(capacity_router, prefix="/api/v1/capacity", tags=["9. Resource & Capacity Planning"])
app.include_router(grc_router, prefix="/api/v1/grc", tags=["10. Governance, Risk, & Compliance"])  
app.include_router(docs_router, prefix="/api/v1/docs", tags=["11. Document & Knowledge Management"])
app.include_router(hr_router, prefix="/api/v1/hr", tags=["12. Human Resources & Performance"])
app.include_router(crm_router, prefix="/api/v1/crm", tags=["13. Business Development & CRM"])
app.include_router(reporting_router, prefix="/api/v1/reporting", tags=["14. Data Analytics & Strategic Reporting"])
app.include_router(integration_router, prefix="/api/v1/integration", tags=["15. Integration & Data Security"])
app.include_router(admin_router, prefix="/api/v1/admin", tags=["16. System Administration & Configuration"])
app.include_router(bank_reconciliation_router, prefix="/api/v1/bank", tags=["17. Bank Reconciliation & Invoice Matching"])
app.include_router(overdue_reporting_router, prefix="/api/v1/reporting", tags=["18. Overdue Invoices & Weekly Reports"])
app.include_router(fixed_assets_router, prefix="/api/v1/accounting", tags=["19. Fixed Asset Register & Depreciation"])
app.include_router(isqm_router, prefix="/api/v1/isqm", tags=["20. ISQM 1 & ISQM 2 Quality Management"])
app.include_router(expenses_router, prefix="/api/v1/expenses", tags=["21. Per Diem & Transport Allowances"])
app.include_router(chatbot_router, prefix="/api/v1/chatbot", tags=["22. AI Knowledge Assistant"])
app.include_router(engagement_scoping_router, prefix="/api/v1/scoping", tags=["23. Engagement Scoping & Framework"])
app.include_router(inventory_router, prefix="/api/v1/inventory", tags=["24. Inventory Management & Year-End Count"])
app.include_router(field_visits_router, prefix="/api/v1/field-visits", tags=["25. Field Visits & Out of Office"])
app.include_router(cash_management_router, prefix="/api/v1/cash", tags=["26. Cash Receipts & Petty Cash"])
app.include_router(journal_entries_router, prefix="/api/v1/journal", tags=["27. Adjustment Journal Entries"])
app.include_router(audit_checklist_router, prefix="/api/v1/audit-checklists", tags=["28. AI-Powered Audit & IFRS Checklists"])
app.include_router(review_points_router, prefix="/api/v1/review-points", tags=["29. Review Points Management"])
app.include_router(file_cloning_router, prefix="/api/v1/file-cloning", tags=["30. File Cloning & Roll Forward"])
app.include_router(tax_knowledge_router, prefix="/api/v1/tax-knowledge", tags=["31. Tax Knowledge & Chatbot"])
app.include_router(advisory_knowledge_router, prefix="/api/v1/advisory-knowledge", tags=["32. Advisory Knowledge & Chatbot"])
app.include_router(report_writing_router, prefix="/api/v1/reports", tags=["33. Report Writing & AI Templates"])
app.include_router(tax_ai_assistant_router, prefix="/api/v1/tax-ai", tags=["34. Tax AI Assistant - Document Processing & Drafting"])
app.include_router(client_portal_router, prefix="/api/v1/portal", tags=["35. Client Portal & Correspondence"])
app.include_router(guest_portal_router, prefix="/api/v1/guest", tags=["36. Guest Portal - External Access"])
app.include_router(client_review_portal_router, prefix="/api/v1/reviews", tags=["37. Client Review Portal - Work Review & Feedback"])
app.include_router(tender_management_router, prefix="/api/v1/tenders", tags=["38. Tender Application Management"])
app.include_router(document_dispatch_router, prefix="/api/v1/documents", tags=["39. Document Dispatch & Receipt Management"])
app.include_router(dispatch_tracking_mobile_router, prefix="/api/v1/tracking", tags=["40. Dispatch Tracking Mobile - Confirmation & Delivery Updates"])
app.include_router(office_management_router, prefix="/api/v1/office-management", tags=["41. Office Management - Document Scanning & Daily Operations"])
app.include_router(chat_calling_router, prefix="/api/v1/chat", tags=["42. Chat & Calling - Team Communication & Document Sharing"])
app.include_router(invoicing_router, tags=["43. Invoicing & Quotation Management"])
app.include_router(attendance_router, prefix="/api/v1/attendance", tags=["44. Staff Attendance & Daily Check-In"])
app.include_router(audit_knowledge_router, prefix="/api/v1/audit-knowledge", tags=["45. Audit Knowledge Chatbot & Guidance"])
app.include_router(accounting_knowledge_router, prefix="/api/v1/accounting-knowledge", tags=["46. Accounting Knowledge Chatbot & Guidance"])
app.include_router(compilation_knowledge_router, prefix="/api/v1/compilation-knowledge", tags=["47. Compilation Knowledge Chatbot & Guidance"])
app.include_router(engagement_referencing_router, prefix="/api/v1/engagement-referencing", tags=["48. Engagement Letter Referencing & Tracking"])
app.include_router(audit_work_steps_signoff_router, prefix="/api/v1/audit-work-signoff", tags=["49. Audit Work Steps Sign-Off & Approval"])
app.include_router(compilation_work_steps_signoff_router, prefix="/api/v1/compilation-work-signoff", tags=["50. Compilation Work Steps Sign-Off & Approval"])
app.include_router(accounting_work_steps_signoff_router, prefix="/api/v1/accounting-work-signoff", tags=["51. Accounting Work Steps Sign-Off & Approval"])
app.include_router(accounting_compliance_tax_filing_router, prefix="/api/v1/accounting-compliance-tax", tags=["52. Accounting Compliance & Tax Filing"])
app.include_router(advisory_work_steps_signoff_router, prefix="/api/v1/advisory-work-signoff", tags=["53. Advisory Work Steps Sign-Off & Approval"])
app.include_router(tax_work_steps_signoff_router, prefix="/api/v1/tax-work-signoff", tags=["54. Tax Work Steps Sign-Off & Approval"])
app.include_router(secretarial_services_router, prefix="/api/v1/secretarial", tags=["55. Secretarial Services Management"])
app.include_router(secretarial_knowledge_base_router, prefix="/api/v1/secretarial-kb", tags=["56. Secretarial Knowledge Base & Chatbot"])
app.include_router(secretarial_work_steps_router, prefix="/api/v1/secretarial-steps", tags=["57. Secretarial Work Steps & Guidance"])
app.include_router(hr_work_steps_signoff_router, prefix="/api/v1/hr-work-signoff", tags=["58. HR Work Steps Sign-Off & Approval"])
app.include_router(hr_knowledge_base_router, prefix="/api/v1/hr-knowledge", tags=["59. HR Knowledge Base & Guidance"])
app.include_router(hr_chatbot_router, prefix="/api/v1/hr-chatbot", tags=["60. HR Chatbot & Conversation"])
# app.include_router(client_accounting_router, prefix="/api/v1/client_books", tags=["23. Client Accounting (Multi-Tenant)"])
# app.include_router(company_router, prefix="/api/v1/company", tags=["20. Company & Tenancy Management"])  # Disabled: import issues
# app.include_router(analytics_reporting_router, prefix="/api/v1/analytics", tags=["21. Strategic Reporting & Analytics"])  # Disabled: import issues

@app.get("/api/v1/status", tags=["General"])
def api_status():
    return {"status": "Operational", "service": "IFS-CMS Backend"}
  # if __name__ == "__main__":
#     uvicorn.run("main:app", host="0.0.0.0", port=8000, reload=True)