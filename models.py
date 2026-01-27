# models.py - Database Schema Definition
from sqlalchemy import Column, Integer, String, Boolean, DateTime, Date, ForeignKey, Text, Float, JSON, UniqueConstraint
from sqlalchemy.orm import relationship
from sqlalchemy.sql import func
from datetime import datetime
from database import Base

# --- CORE TABLES ---

class User(Base):
    __tablename__ = "users"
    
    id = Column(Integer, primary_key=True, index=True)
    email = Column(String, unique=True, index=True)
    hashed_password = Column(String)
    is_active = Column(Boolean, default=True)
    role = Column(String, index=True) # Role-based access control (RBAC)
    department = Column(String)
    
    # Bolt integration fields
    name = Column(String)  # Full name for Bolt profile matching
    phone = Column(String)  # Phone number from Bolt profile
    bolt_user_id = Column(String)  # Bolt Business user ID
    
    # Relationships
    time_entries = relationship("TimeEntry", back_populates="user")
    engagements_assigned = relationship("EngagementAssignment", back_populates="user")
    screen_time_sessions = relationship("ScreenTimeSession", back_populates="user")

class Client(Base):
    __tablename__ = "clients"
    
    # Basic Information
    id = Column(Integer, primary_key=True, index=True)
    name = Column(String, index=True)
    industry = Column(String)
    registration_number = Column(String)
    tax_id = Column(String, unique=True)
    unique_client_code = Column(String, unique=True, index=True)
    
    # Risk, Classification, Compliance
    risk_assessment_score = Column(Float, default=0.0)
    classification = Column(String) # e.g., public/private
    compliance_status = Column(String, default="Active")
    is_deleted = Column(Boolean, default=False) # Soft delete client
    
    # Relationships
    engagements = relationship("Engagement", back_populates="client")
    client_account = relationship("ClientAccount", back_populates="client", uselist=False)

class Engagement(Base):
    __tablename__ = "engagements"
    
    id = Column(String, primary_key=True, index=True) # Unique Engagement ID (e.g., E2025-001)
    client_id = Column(Integer, ForeignKey("clients.id"))
    service_type = Column(String, index=True) # Audit, Tax, Accounting, Advisory
    status = Column(String, default="Planning")
    start_date = Column(DateTime, default=func.now())
    end_date = Column(DateTime)
    unique_engagement_code = Column(String, unique=True, index=True)
    
    # Relationships - Only direct core relationships
    # Use explicit query joins for module-specific data (tax, audit, compilation, etc.)
    client = relationship("Client", back_populates="engagements")
    assignments = relationship("EngagementAssignment", back_populates="engagement")
    time_entries = relationship("TimeEntry", back_populates="engagement")
    costs = relationship("EngagementCost", back_populates="engagement")
    invoices = relationship("Invoice", back_populates="engagement")

class EngagementCost(Base):
    __tablename__ = "engagement_costs"
    
    id = Column(Integer, primary_key=True, index=True)
    engagement_id = Column(String, ForeignKey("engagements.id"))
    cost_type = Column(String) # e.g., Travel, Software License, Subcontractor
    amount = Column(Float)
    incurred_date = Column(DateTime, default=func.now())
    is_reimbursable = Column(Boolean, default=False)
    
    engagement = relationship("Engagement", back_populates="costs")

class EngagementAssignment(Base):
    __tablename__ = "engagement_assignments"
    
    user_id = Column(Integer, ForeignKey("users.id"), primary_key=True)
    engagement_id = Column(String, ForeignKey("engagements.id"), primary_key=True)
    role_on_engagement = Column(String) # e.g., "In-Charge Senior", "EQR Partner"
    
    user = relationship("User", back_populates="engagements_assigned")
    engagement = relationship("Engagement", back_populates="assignments")

class TimeEntry(Base):
    __tablename__ = "time_entries"
    
    id = Column(Integer, primary_key=True, index=True)
    user_id = Column(Integer, ForeignKey("users.id"))
    engagement_id = Column(String, ForeignKey("engagements.id"))
    date = Column(DateTime, default=func.now())
    hours = Column(Float)
    description = Column(Text)
    is_approved = Column(Boolean, default=False)
    screen_time_session_id = Column(Integer, ForeignKey("screen_time_sessions.id"), nullable=True)
    
    user = relationship("User", back_populates="time_entries")
    engagement = relationship("Engagement", back_populates="time_entries")
    screen_time_session = relationship("ScreenTimeSession", back_populates="time_entries")


class ScreenTimeSession(Base):
    """
    Represents a continuous time tracking session for a specific engagement.
    User starts session when working on an engagement, ends when finished.
    Automatically calculates elapsed time and tracks whether an entry was logged.
    """
    __tablename__ = "screen_time_sessions"
    
    id = Column(Integer, primary_key=True, index=True)
    user_id = Column(Integer, ForeignKey("users.id"), nullable=False, index=True)
    engagement_id = Column(String, ForeignKey("engagements.id"), nullable=False, index=True)
    
    # Session timing
    start_time = Column(DateTime, default=func.now(), nullable=False)
    end_time = Column(DateTime, nullable=True)  # NULL while active
    
    # Elapsed time (calculated when ended)
    elapsed_minutes = Column(Integer, nullable=True)  # Total minutes elapsed
    elapsed_hours = Column(Float, nullable=True)  # Total hours (for easy conversion)
    
    # Session details
    task_description = Column(Text, nullable=True)  # What was user working on
    is_active = Column(Boolean, default=True, index=True)  # Track if session is still running
    
    # Logging status
    time_entry_logged = Column(Boolean, default=False)  # True if converted to formal TimeEntry
    
    # Relationships
    user = relationship("User", back_populates="screen_time_sessions")
    # engagement relationship removed to avoid circular dependency - use engagement_id for queries
    time_entries = relationship("TimeEntry", back_populates="screen_time_session")
    
    # Metadata
    created_at = Column(DateTime, default=func.now())


# Add screen_time_sessions relationship to User and Engagement models
User.screen_time_sessions = relationship("ScreenTimeSession", back_populates="user")

class AuditSection(Base):
    __tablename__ = "audit_sections"
    
    id = Column(Integer, primary_key=True, index=True)
    name = Column(String, unique=True, index=True)  # e.g., "Planning", "Risk Assessment", "Fieldwork", "Quality Control", "Reporting"
    description = Column(String, nullable=True)
    display_order = Column(Integer, default=0)  # For ordering in UI
    
    # Relationships
    document_sections = relationship("DocumentSection", back_populates="section")

class Document(Base):
    __tablename__ = "documents"

    id = Column(Integer, primary_key=True, index=True)
    filename = Column(String)
    engagement_id = Column(String, ForeignKey("engagements.id"), nullable=True)
    uploaded_by_id = Column(Integer, ForeignKey("users.id"))
    file_path = Column(String, nullable=True)
    file_mime_type = Column(String, nullable=True)
    version = Column(Integer, default=1)
    is_locked = Column(Boolean, default=False)
    is_superseded = Column(Boolean, default=False, comment="True if a newer version of this document exists")
    reference_code = Column(String, nullable=True, unique=True, index=True, comment="Auto-generated unique reference code (e.g., A2025-ABC1-PLAN-001)")
    upload_date = Column(DateTime, default=func.now())
    
    # --- Document Metadata ---
    title = Column(String, nullable=True)
    description = Column(Text, nullable=True)
    category = Column(String, nullable=True)  # PERMANENT_FILE, NOTES, AUDIT_NOTES, etc.
    file_type = Column(String, nullable=True)
    content = Column(Text, nullable=True)
    uploaded_by = Column(Integer, nullable=True)

    # --- Offline Sync Fields ---
    file_version_hash = Column(String, nullable=True, comment="SHA-256 hash of the file content for version control.")
    last_mobile_sync = Column(DateTime, nullable=True)
    has_offline_annotations = Column(Boolean, default=False)
    is_read = Column(Boolean, default=False)
    
    # --- Roll Forward & Cloning Fields ---
    is_rolled_forward = Column(Boolean, default=False, comment="Document was rolled forward from prior year")
    source_engagement_id = Column(String, nullable=True, comment="Source engagement for roll forward")
    roll_forward_date = Column(DateTime, nullable=True)
    is_cloned = Column(Boolean, default=False, comment="Document was cloned from another client")
    source_client_id = Column(String, nullable=True, comment="Source client for cloning")
    clone_date = Column(DateTime, nullable=True)

    # Relationships
    engagement = relationship("Engagement")
    uploader = relationship("User", foreign_keys=[uploaded_by_id])
    sections = relationship("DocumentSection", back_populates="document", cascade="all, delete-orphan")

class DocumentSection(Base):
    __tablename__ = "document_sections"
    
    id = Column(Integer, primary_key=True, index=True)
    document_id = Column(Integer, ForeignKey("documents.id"), index=True)
    section_id = Column(Integer, ForeignKey("audit_sections.id"), index=True)
    added_date = Column(DateTime, default=func.now())
    
    # Composite unique constraint: Each document linked to section only once
    __table_args__ = (UniqueConstraint('document_id', 'section_id', name='uq_doc_section'),)
    
    # Relationships
    document = relationship("Document", back_populates="sections")
    section = relationship("AuditSection", back_populates="document_sections")

# Update the User model to include the confidential internal cost rate
# NOTE: This should be protected by GRC/HR roles only
User.internal_cost_rate = Column(Float, default=50.0) # Used in firm_finance margin calc

# Audit review tracking
class ReviewLog(Base):
    __tablename__ = "review_logs"
    
    id = Column(Integer, primary_key=True, index=True)
    engagement_id = Column(Integer, ForeignKey("engagements.id"))
    reviewer_user_id = Column(Integer, ForeignKey("users.id"))
    review_date = Column(DateTime, default=func.now())
    findings = Column(Text, nullable=True)
    
    engagement = relationship("Engagement")
    reviewer = relationship("User")

# Represents a mandatory step/procedure from the Audit Performance Handbook
class AuditProcedure(Base):
    __tablename__ = "audit_procedures"
    
    id = Column(Integer, primary_key=True, index=True)
    engagement_id = Column(Integer, ForeignKey("engagements.id"))
    procedure_code = Column(String, index=True) # e.g., 'P01', 'S13', 'C07'
    procedure_name = Column(String)
    description = Column(Text, nullable=True)
    area = Column(String, nullable=True)  # INVENTORY, REVENUE, PPE, etc.
    assertion = Column(String, nullable=True)  # Completeness, Accuracy, etc.
    risk_level = Column(String, default="MEDIUM")  # LOW, MEDIUM, HIGH
    status = Column(String, default="NOT_STARTED")  # NOT_STARTED, IN_PROGRESS, COMPLETED
    assigned_to = Column(Integer, ForeignKey("users.id"), nullable=True)
    completed_date = Column(DateTime, nullable=True)
    
    # Tracking
    is_completed = Column(Boolean, default=False)
    responsible_user_id = Column(Integer, ForeignKey("users.id"), nullable=True)
    completion_date = Column(DateTime, nullable=True)
    reviewer_user_id = Column(Integer, ForeignKey("users.id"), nullable=True)
    review_date = Column(DateTime, nullable=True)
    
    # --- Roll Forward & Cloning Fields ---
    is_rolled_forward = Column(Boolean, default=False, comment="Procedure rolled forward from prior year")
    prior_year_reference = Column(String, nullable=True, comment="Source engagement for roll forward")
    is_cloned = Column(Boolean, default=False, comment="Procedure cloned from another client")
    source_client_industry = Column(String, nullable=True)
    is_from_template = Column(Boolean, default=False, comment="Procedure from template library")
    template_id = Column(String, nullable=True)
    
    # Relationships
    engagement = relationship("Engagement")
    responsible_user = relationship("User", foreign_keys=[responsible_user_id])
    reviewer = relationship("User", foreign_keys=[reviewer_user_id])
    assignee = relationship("User", foreign_keys=[assigned_to])

# Tracks formal performance appraisal data
class PerformanceReview(Base):
    __tablename__ = "performance_reviews"
    
    id = Column(Integer, primary_key=True, index=True)
    user_id = Column(Integer, ForeignKey("users.id"))
    reviewer_user_id = Column(Integer, ForeignKey("users.id"))
    review_year = Column(Integer)
    overall_rating = Column(String) # e.g., Exceeds, Meets, Needs Improvement
    development_goals = Column(String)
    review_date = Column(DateTime, default=func.now())
    
    # Relationships
    user = relationship("User", foreign_keys=[user_id])
    reviewer = relationship("User", foreign_keys=[reviewer_user_id])

# Tracks professional training and CPD completion
class TrainingRecord(Base):
    __tablename__ = "training_records"
    
    id = Column(Integer, primary_key=True, index=True)
    user_id = Column(Integer, ForeignKey("users.id"))
    course_name = Column(String)
    hours_cpd = Column(Float)
    completion_date = Column(DateTime)

# Tracks staff skills and proficiency
class Skill(Base):
    __tablename__ = "skills"
    
    id = Column(Integer, primary_key=True, index=True)
    user_id = Column(Integer, ForeignKey("users.id"))
    skill_name = Column(String, index=True) # e.g., IFRS, M&A Tax, Python, Data Analytics
    proficiency = Column(String) # e.g., Beginner, Intermediate, Expert
    
    user = relationship("User", back_populates="skills")
    
# Link for User to Skill relationship (update User model to include this relationship)
User.skills = relationship("Skill", back_populates="user")


# Tracks pre-booked time against capacity (time off, training)
class TimeOff(Base):
    __tablename__ = "time_off"
    
    id = Column(Integer, primary_key=True, index=True)
    user_id = Column(Integer, ForeignKey("users.id"))
    start_date = Column(DateTime)
    end_date = Column(DateTime)
    type = Column(String) # e.g., Annual Leave, Sick Leave, Training
    is_approved = Column(Boolean, default=False)
    
    user = relationship("User", back_populates="time_off")

# Link for User to TimeOff relationship (update User model to include this relationship)
User.time_off = relationship("TimeOff", back_populates="user")


# --- LEAVE MANAGEMENT MODELS ---

class LeaveBalance(Base):
    """Tracks annual leave entitlements and balances for each staff member"""
    __tablename__ = "leave_balances"
    
    id = Column(Integer, primary_key=True, index=True)
    user_id = Column(Integer, ForeignKey("users.id"), nullable=False)
    year = Column(Integer, nullable=False)  # Leave year
    
    # Entitlements
    annual_entitlement = Column(Float, default=28.0)  # Days per year
    
    # Balances by leave type
    annual_balance = Column(Float, default=28.0)
    sick_balance = Column(Float, default=14.0)  # Sick leave allowance
    study_balance = Column(Float, default=5.0)
    maternity_balance = Column(Float, default=84.0)  # 12 weeks
    paternity_balance = Column(Float, default=3.0)
    compassionate_balance = Column(Float, default=3.0)
    
    # Carry over from previous year
    carried_over = Column(Float, default=0.0)
    
    # Metadata
    created_at = Column(DateTime, default=datetime.utcnow)
    updated_at = Column(DateTime, default=datetime.utcnow, onupdate=datetime.utcnow)
    
    user = relationship("User", back_populates="leave_balances")


class LeaveApplication(Base):
    """Individual leave applications submitted by staff"""
    __tablename__ = "leave_applications"
    
    id = Column(Integer, primary_key=True, index=True)
    application_id = Column(String(50), unique=True, nullable=False)  # LV-YYYY-XXXX
    user_id = Column(Integer, ForeignKey("users.id"), nullable=False)
    
    # Leave details
    leave_type = Column(String(50), nullable=False)  # ANNUAL, SICK, STUDY, MATERNITY, PATERNITY, COMPASSIONATE, LEAVE_WITHOUT_PAY
    start_date = Column(Date, nullable=False)
    end_date = Column(Date, nullable=False)
    total_days = Column(Float, nullable=False)
    
    # Supporting information
    reason = Column(Text)
    supporting_documents = Column(Text)  # JSON array of file paths
    handover_notes = Column(Text)
    emergency_contact = Column(String(200))
    
    # Approval workflow
    status = Column(String(50), default="PENDING")  # PENDING, APPROVED, REJECTED, CANCELLED
    submitted_at = Column(DateTime, default=datetime.utcnow)
    approved_by = Column(Integer, ForeignKey("users.id"))
    approved_at = Column(DateTime)
    rejection_reason = Column(Text)
    
    # Deduction tracking
    deducted = Column(Boolean, default=False)
    deduction_date = Column(DateTime)
    
    # Metadata
    created_at = Column(DateTime, default=datetime.utcnow)
    updated_at = Column(DateTime, default=datetime.utcnow, onupdate=datetime.utcnow)
    
    user = relationship("User", foreign_keys=[user_id], back_populates="leave_applications")
    approver = relationship("User", foreign_keys=[approved_by])


class LeaveCarryOver(Base):
    """Tracks leave carry-over between years (max 10 days)"""
    __tablename__ = "leave_carry_overs"
    
    id = Column(Integer, primary_key=True, index=True)
    user_id = Column(Integer, ForeignKey("users.id"), nullable=False)
    from_year = Column(Integer, nullable=False)
    to_year = Column(Integer, nullable=False)
    
    # Carry over details
    unused_days = Column(Float, nullable=False)
    carried_over_days = Column(Float, nullable=False)  # Max 10 days
    forfeited_days = Column(Float, default=0.0)  # Days exceeding 10
    
    # Expiry tracking
    expiry_date = Column(Date)  # Carried over days expire by this date
    expired = Column(Boolean, default=False)
    
    # Metadata
    processed_at = Column(DateTime, default=datetime.utcnow)
    processed_by = Column(Integer, ForeignKey("users.id"))
    notes = Column(Text)
    
    user = relationship("User", foreign_keys=[user_id])


# Link relationships to User model
User.leave_balances = relationship("LeaveBalance", back_populates="user")
User.leave_applications = relationship("LeaveApplication", foreign_keys="LeaveApplication.user_id", back_populates="user")
User.field_visits = relationship("FieldVisit", foreign_keys="FieldVisit.user_id", back_populates="user")


# --- BOLT RIDE INTEGRATION MODELS ---

class BoltRideIntegration(Base):
    """Tracks Bolt business rides linked to staff and engagement codes"""
    __tablename__ = "bolt_ride_integrations"
    
    id = Column(Integer, primary_key=True, index=True)
    
    # Staff information
    user_id = Column(Integer, ForeignKey("users.id"), nullable=False)
    staff_name = Column(String(255), nullable=False)
    staff_email = Column(String(255), nullable=False)
    staff_phone = Column(String(50))
    
    # Bolt ride details
    bolt_order_id = Column(String(100), unique=True, index=True)
    bolt_company_url = Column(String(500), default="https://business.bolt.eu/company/316195/rides/orders")
    ride_date = Column(Date, nullable=False)
    pickup_location = Column(String(500))
    dropoff_location = Column(String(500))
    ride_cost = Column(Float)
    ride_distance_km = Column(Float)
    ride_duration_minutes = Column(Integer)
    
    # Engagement linkage
    field_visit_id = Column(Integer, ForeignKey("field_visits.id"))
    engagement_code = Column(String(50))
    engagement_id = Column(String(50), ForeignKey("engagements.id"))
    client_id = Column(Integer, ForeignKey("clients.id"))
    client_name = Column(String(255))
    
    # Monthly tracking
    ride_month = Column(Integer, nullable=False)  # 1-12
    ride_year = Column(Integer, nullable=False)
    billing_period = Column(String(20))  # Format: YYYY-MM
    
    # Integration status
    integration_status = Column(String(50), default="PENDING")  # PENDING, LINKED, VERIFIED, BILLED, FAILED
    linked_at = Column(DateTime)
    verified_by = Column(Integer, ForeignKey("users.id"))
    verified_at = Column(DateTime)
    
    # Cost allocation
    allocated_to_client = Column(Boolean, default=True)
    reimbursable = Column(Boolean, default=True)
    billable_amount = Column(Float)  # May differ from ride_cost
    
    # Notes
    ride_purpose = Column(Text)
    verification_notes = Column(Text)
    
    # Metadata
    created_at = Column(DateTime, default=datetime.utcnow)
    updated_at = Column(DateTime, default=datetime.utcnow, onupdate=datetime.utcnow)
    
    # Relationships
    user = relationship("User", foreign_keys=[user_id], backref="bolt_rides")
    verifier = relationship("User", foreign_keys=[verified_by])
    field_visit = relationship("FieldVisit", backref="bolt_rides")
    engagement = relationship("Engagement")
    client = relationship("Client")


class BoltMonthlyReport(Base):
    """Monthly summary of Bolt rides by staff and engagement"""
    __tablename__ = "bolt_monthly_reports"
    
    id = Column(Integer, primary_key=True, index=True)
    
    # Reporting period
    report_month = Column(Integer, nullable=False)
    report_year = Column(Integer, nullable=False)
    billing_period = Column(String(20), unique=True, index=True)  # YYYY-MM
    
    # Staff summary
    user_id = Column(Integer, ForeignKey("users.id"))
    staff_name = Column(String(255))
    total_rides = Column(Integer, default=0)
    total_cost = Column(Float, default=0.0)
    total_distance_km = Column(Float, default=0.0)
    
    # Engagement summary (JSON format)
    engagement_breakdown = Column(Text)  # JSON: {"engagement_code": {"rides": X, "cost": Y}}
    client_breakdown = Column(Text)  # JSON: {"client_name": {"rides": X, "cost": Y}}
    
    # Billing status
    report_status = Column(String(50), default="DRAFT")  # DRAFT, SUBMITTED, APPROVED, BILLED
    generated_at = Column(DateTime, default=datetime.utcnow)
    submitted_at = Column(DateTime)
    approved_by = Column(Integer, ForeignKey("users.id"))
    approved_at = Column(DateTime)
    
    # Totals
    billable_amount = Column(Float, default=0.0)
    reimbursable_amount = Column(Float, default=0.0)
    
    # Relationships
    user = relationship("User", foreign_keys=[user_id])
    approver = relationship("User", foreign_keys=[approved_by])


# --- FIELD VISIT / OUT OF OFFICE TRACKING MODELS ---

class FieldVisit(Base):
    """Tracks staff field visits and out-of-office activities"""
    __tablename__ = "field_visits"
    
    id = Column(Integer, primary_key=True, index=True)
    visit_id = Column(String(50), unique=True, nullable=False)  # FV-YYYY-XXXX
    user_id = Column(Integer, ForeignKey("users.id"), nullable=False)
    
    # Visit details
    visit_date = Column(Date, nullable=False)
    departure_time = Column(String(10))  # e.g., "09:00"
    expected_return_time = Column(String(10))  # e.g., "17:00"
    
    # Destination and purpose
    destination = Column(String(500), nullable=False)
    visit_purpose = Column(Text, nullable=False)
    
    # Client/Engagement linkage
    client_id = Column(Integer, ForeignKey("clients.id"))
    client_name = Column(String(255))
    engagement_id = Column(String(50), ForeignKey("engagements.id"))
    engagement_code = Column(String(50))
    
    # Transport and costs
    transport_required = Column(Boolean, default=False)
    transport_mode = Column(String(100))  # Company car, Personal car, Public transport, Taxi/Uber
    transport_allowance_requested = Column(Float, default=0.0)
    mileage_km = Column(Float)
    fuel_advance_requested = Column(Float, default=0.0)
    
    # Bolt ride integration
    bolt_ride_used = Column(Boolean, default=False)
    bolt_ride_id = Column(String(100))  # Bolt order ID
    bolt_ride_cost = Column(Float)
    bolt_integration_status = Column(String(50))  # PENDING, LINKED, VERIFIED, FAILED
    
    # Other expenses
    other_expenses_estimated = Column(Float, default=0.0)
    expense_description = Column(Text)
    
    # Actual costs (filled after visit)
    actual_transport_cost = Column(Float)
    actual_other_expenses = Column(Float)
    total_actual_cost = Column(Float)
    expense_receipt_uploaded = Column(Boolean, default=False)
    
    # Time tracking
    actual_hours_spent = Column(Float)
    billable_hours = Column(Float)
    
    # Approval workflow
    status = Column(String(50), default="PENDING")  # PENDING, APPROVED, REJECTED, COMPLETED, CANCELLED
    submitted_at = Column(DateTime, default=datetime.utcnow)
    approved_by = Column(Integer, ForeignKey("users.id"))
    approved_at = Column(DateTime)
    rejection_reason = Column(Text)
    
    # Completion details
    completed_at = Column(DateTime)
    visit_notes = Column(Text)  # Notes after completing visit
    follow_up_required = Column(Boolean, default=False)
    follow_up_notes = Column(Text)
    
    # Metadata
    created_at = Column(DateTime, default=datetime.utcnow)
    updated_at = Column(DateTime, default=datetime.utcnow, onupdate=datetime.utcnow)
    
    # Relationships
    user = relationship("User", foreign_keys=[user_id], back_populates="field_visits")
    approver = relationship("User", foreign_keys=[approved_by])
    client = relationship("Client")
    engagement = relationship("Engagement")


# --- NEW: Business Development & CRM Models ---

# Tracks prospective clients through the sales pipeline
class Lead(Base):
    __tablename__ = "leads"
    
    id = Column(Integer, primary_key=True, index=True)
    lead_name = Column(String, index=True)
    source = Column(String) # e.g., Referral, Website, Marketing Campaign
    current_stage = Column(String, default="Inquiry") # e.g., Inquiry, Opportunity, Proposal, Won, Lost
    estimated_fee = Column(Float)
    conversion_partner_id = Column(Integer, ForeignKey("users.id"))
    date_created = Column(DateTime, default=func.now())
    
    conversion_partner = relationship("User")

# Tracks key client contacts and communication history
class ClientContact(Base):
    __tablename__ = "client_contacts"
    
    id = Column(Integer, primary_key=True, index=True)
    client_id = Column(Integer, ForeignKey("clients.id"))
    contact_name = Column(String)
    title = Column(String)
    email = Column(String)
    phone = Column(String, nullable=True)
    
    client = relationship("Client")
    
# Logs specific interactions/communications with clients or leads
class CommunicationLog(Base):
    __tablename__ = "communication_logs"
    
    id = Column(Integer, primary_key=True, index=True)
    target_id = Column(Integer) # Can link to client_id or lead_id
    target_type = Column(String) # 'Client' or 'Lead'
    log_date = Column(DateTime, default=func.now())
    logged_by_user_id = Column(Integer, ForeignKey("users.id"))
    communication_type = Column(String) # e.g., Meeting, Phone Call, Email
    summary = Column(String)
    
    logged_by = relationship("User")

# Tracks formal service proposals
class ServiceProposal(Base):
    __tablename__ = "service_proposals"
    
    id = Column(Integer, primary_key=True, index=True)
    lead_id = Column(Integer, ForeignKey("leads.id"), nullable=True)
    client_id = Column(Integer, ForeignKey("clients.id"), nullable=True)
    proposal_date = Column(DateTime, default=func.now())
    service_scope = Column(String)
    proposed_fee = Column(Float)
    status = Column(String, default="Draft") # e.g., Draft, Sent, Accepted, Rejected
    submitted_by_user_id = Column(Integer, ForeignKey("users.id"))
    
    submitted_by = relationship("User")

# Tracks structured client feedback for quality improvement
class ClientFeedback(Base):
    __tablename__ = "client_feedback"
    
    id = Column(Integer, primary_key=True, index=True)
    engagement_code = Column(String, ForeignKey("engagements.unique_engagement_code"))
    rating_service_quality = Column(Integer) # Score 1-5
    rating_staff_professionalism = Column(Integer) # Score 1-5
    comments = Column(String, nullable=True)
    date_submitted = Column(DateTime, default=func.now())

# --- NEW: External Systems Integration & Security Models ---

# Securely stores credentials for third-party systems
class IntegrationCredential(Base):
    __tablename__ = "integration_credentials"
    
    id = Column(Integer, primary_key=True, index=True)
    system_name = Column(String, unique=True) # e.g., 'Quickbooks API', 'External Payroll'
    encrypted_key = Column(String) # Placeholder for an encrypted API key/token
    last_used = Column(DateTime, nullable=True)
    status = Column(String, default="Active")
    
# Tracks security events for critical actions
class SecurityAuditLog(Base):
    __tablename__ = "security_audit_logs"
    
    id = Column(Integer, primary_key=True, index=True)
    timestamp = Column(DateTime, default=func.now())
    user_id = Column(Integer, ForeignKey("users.id"), nullable=True) # Null if external/system
    event_type = Column(String) # e.g., 'Failed Login', 'Credential Accessed', 'External Sync'
    details = Column(String)

# --- NEW: System Administration Models ---

# Stores firm-wide configurable settings
class SystemSetting(Base):
    __tablename__ = "system_settings"
    
    key = Column(String, primary_key=True, index=True) # e.g., 'STANDARD_WORK_WEEKS', 'FINANCIAL_YEAR_START'
    value = Column(String)
    data_type = Column(String) # e.g., 'float', 'integer', 'string'
    description = Column(String, nullable=True)

# Tracks internal notifications for users
class UserNotification(Base):
    __tablename__ = "user_notifications"
    
    id = Column(Integer, primary_key=True, index=True)
    user_id = Column(Integer, ForeignKey("users.id"))
    message = Column(String)
    is_read = Column(Boolean, default=False)
    created_at = Column(DateTime, default=func.now())



# --- NEW: GRC (Governance, Risk, and Compliance) Models ---

class ClientRiskReview(Base):
    __tablename__ = "client_risk_reviews"
    
    id = Column(Integer, primary_key=True, index=True)
    client_id = Column(Integer, ForeignKey("clients.id"))
    reviewer_user_id = Column(Integer, ForeignKey("users.id"))
    risk_score = Column(Float) # e.g., 1.0-5.0 scale
    review_notes = Column(Text, nullable=True)
    review_date = Column(DateTime, default=func.now())
    
    client = relationship("Client")
    reviewer = relationship("User")


class QualityIncident(Base):
    __tablename__ = "quality_incidents"
    
    id = Column(Integer, primary_key=True, index=True)
    engagement_id = Column(String, ForeignKey("engagements.id"))
    reported_by_user_id = Column(Integer, ForeignKey("users.id"))
    issue_description = Column(Text)
    status = Column(String, default="Open") # e.g., Open, In Progress, Closed/Remediated
    remediation_plan = Column(Text, nullable=True)
    reported_date = Column(DateTime, default=func.now())
    
    engagement = relationship("Engagement")
    reported_by = relationship("User")


class IndependenceCheck(Base):
    __tablename__ = "independence_checks"
    
    id = Column(Integer, primary_key=True, index=True)
    client_id = Column(Integer, ForeignKey("clients.id"))
    checked_by_user_id = Column(Integer, ForeignKey("users.id"))
    has_conflicts = Column(Boolean, default=False)
    conflict_description = Column(Text, nullable=True)
    check_date = Column(DateTime, default=func.now())
    approval_status = Column(String, default="Pending")  # Pending, Approved, Rejected
    
    client = relationship("Client")
    checked_by = relationship("User")


class ChecklistItem(Base):
    __tablename__ = "checklist_items"
    
    id = Column(Integer, primary_key=True, index=True)
    engagement_id = Column(String, ForeignKey("engagements.id"))
    item_description = Column(Text)
    is_completed = Column(Boolean, default=False)
    completed_date = Column(DateTime, nullable=True)
    assigned_to_user_id = Column(Integer, ForeignKey("users.id"), nullable=True)
    
    engagement = relationship("Engagement")
    assigned_to = relationship("User")

    # models.py - Models for AI and Workflow Automation

# --- WORKFLOW AUTOMATION MODEL (Suggestion 3) ---
class WorkflowRule(Base):
    __tablename__ = "workflow_rules"
    
    id = Column(Integer, primary_key=True, index=True)
    name = Column(String)
    is_active = Column(Boolean, default=True)
    
    # Defines the event that starts the rule (e.g., 'TIME_ENTRY_CREATED', 'PROCEDURE_COMPLETED')
    trigger_event = Column(String) 
    
    # JSON field defining the IF logic (e.g., {"field": "hours", "operator": ">", "value": 8})
    condition_json = Column(JSON) 
    
    # JSON field defining the THEN action (e.g., {"action": "NOTIFY_USER", "recipient": "Manager"})
    action_json = Column(JSON)      
    created_by_user_id = Column(Integer, ForeignKey("users.id"))
    created_at = Column(DateTime, default=func.now())

    # Client Accounting module models

class ClientAccount(Base):
    """
    Represents the main ledger/account for an external Client.
    One Client can have one ClientAccount.
    """
    __tablename__ = "client_accounts"
    
    id = Column(Integer, primary_key=True, index=True)
    client_id = Column(Integer, ForeignKey("clients.id"), unique=True, index=True) # Links to the main Client entity
    name = Column(String) # e.g., "ACME Corp General Ledger"
    is_active = Column(Boolean, default=True)
    
    # Relationships
    client = relationship("Client", back_populates="client_account")
    transactions = relationship("ClientTransaction", back_populates="account")
    chart_of_accounts = relationship("ChartOfAccount", back_populates="account")

class ClientTransaction(Base):
    """
    Represents a single financial transaction (like a journal entry, invoice, or expense)
    for a specific ClientAccount. This ensures data separation.
    """
    __tablename__ = "client_transactions"
    
    id = Column(Integer, primary_key=True, index=True)
    account_id = Column(Integer, ForeignKey("client_accounts.id"), index=True) # CRUCIAL: Scopes the transaction to one client's books
    
    transaction_date = Column(DateTime)
    description = Column(String)
    amount = Column(Float)
    transaction_type = Column(String) # e.g., 'INVOICE', 'EXPENSE', 'JOURNAL_ENTRY'
    
    recorded_by_user_id = Column(Integer, ForeignKey("users.id"))
    recorded_at = Column(DateTime, default=func.now())
    
    # Relationships
    account = relationship("ClientAccount", back_populates="transactions")
    recorded_by = relationship("User", foreign_keys=[recorded_by_user_id])

    # models.py - Updates for Audit Integration and Trial Balance

# --- NEW: CHART OF ACCOUNTS ---
class ChartOfAccount(Base):
    """Defines the structure of the client's general ledger accounts."""
    __tablename__ = "chart_of_accounts"
    
    id = Column(Integer, primary_key=True, index=True)
    client_account_id = Column(Integer, ForeignKey("client_accounts.id"), index=True, nullable=True)
    account_number = Column(String, nullable=True)
    account_code = Column(String, unique=True, index=True, nullable=True)  # For fixed assets
    account_name = Column(String)
    account_type = Column(String) # e.g., 'REVENUE', 'ASSET', 'LIABILITY', 'Fixed Asset'
    account_category = Column(String, nullable=True)  # For fixed assets
    normal_balance = Column(String, nullable=True) # 'DEBIT' or 'CREDIT'
    description = Column(Text, nullable=True)  # For fixed assets
    is_active = Column(Boolean, default=True)
    created_date = Column(DateTime, default=func.now())
    
    account = relationship("ClientAccount", back_populates="chart_of_accounts")

# --- NEW: BANK RECONCILIATION MODULE ---

class BankReconciliation(Base):
    """Main bank reconciliation record for tracking invoice reconciliation status"""
    __tablename__ = "bank_reconciliations"
    
    id = Column(Integer, primary_key=True, index=True)
    reconciliation_date = Column(DateTime, default=func.now())
    reconciliation_period_start = Column(DateTime)  # e.g., 2025-01-01
    reconciliation_period_end = Column(DateTime)    # e.g., 2025-01-31
    bank_statement_file_type = Column(String)  # 'EXCEL', 'CSV', 'PDF', 'SCANNED_PDF'
    bank_statement_file_path = Column(String)  # Path to uploaded file
    bank_statement_filename = Column(String)
    total_bank_balance = Column(Float)  # Total from bank statement
    total_invoiced_amount = Column(Float)  # Sum of all invoices in period
    reconciliation_status = Column(String, default="PENDING")  # PENDING, RECONCILED, DISCREPANCY
    discrepancy_amount = Column(Float, nullable=True)  # Difference between bank and invoices
    notes = Column(Text, nullable=True)  # Reconciliation notes
    
    # Metadata
    created_by_user_id = Column(Integer, ForeignKey("users.id"))
    last_reviewed_by_user_id = Column(Integer, ForeignKey("users.id"), nullable=True)
    last_reviewed_date = Column(DateTime, nullable=True)
    
    # Relationships
    created_by = relationship("User", foreign_keys=[created_by_user_id])
    last_reviewed_by = relationship("User", foreign_keys=[last_reviewed_by_user_id])
    invoice_reconciliations = relationship("InvoiceReconciliation", back_populates="bank_reconciliation", cascade="all, delete-orphan")

class BankStatement(Base):
    """Stores parsed bank statement data"""
    __tablename__ = "bank_statements"
    
    id = Column(Integer, primary_key=True, index=True)
    reconciliation_id = Column(Integer, ForeignKey("bank_reconciliations.id"), index=True)
    transaction_date = Column(DateTime)
    description = Column(String)
    debit_amount = Column(Float, nullable=True)  # Money out
    credit_amount = Column(Float, nullable=True)  # Money in
    running_balance = Column(Float)
    bank_reference = Column(String, nullable=True)  # Check number, reference ID, etc.
    
    # Relationships
    reconciliation = relationship("BankReconciliation")

class InvoiceReconciliation(Base):
    """Links invoices to bank reconciliation records for matching"""
    __tablename__ = "invoice_reconciliations"
    
    id = Column(Integer, primary_key=True, index=True)
    bank_reconciliation_id = Column(Integer, ForeignKey("bank_reconciliations.id"), index=True)
    invoice_id = Column(Integer, ForeignKey("invoices.id"), index=True)
    engagement_id = Column(String, ForeignKey("engagements.id"))
    match_status = Column(String, default="UNMATCHED")  # MATCHED, UNMATCHED, PARTIAL
    matched_date = Column(DateTime, nullable=True)
    matched_amount = Column(Float, nullable=True)  # Amount that was matched
    notes = Column(Text, nullable=True)
    
    # Relationships
    bank_reconciliation = relationship("BankReconciliation", back_populates="invoice_reconciliations")
    invoice = relationship("Invoice")
    engagement = relationship("Engagement")

class FixedAssetCategory(Base):
    """Fixed Asset Categories linked to Chart of Accounts"""
    __tablename__ = "fixed_asset_categories"
    
    id = Column(Integer, primary_key=True, index=True)
    category_name = Column(String, unique=True, index=True)
    category_code = Column(String, unique=True, index=True)
    chart_of_accounts_code = Column(String, ForeignKey("chart_of_accounts.account_code"))
    description = Column(Text, nullable=True)
    useful_life_years = Column(Integer, default=5)
    salvage_percentage = Column(Float, default=10.0)  # Percentage of acquisition cost
    depreciation_method = Column(String, default="Straight-Line")  # Straight-Line, Declining-Balance, Units-of-Production
    created_date = Column(DateTime, default=func.now())
    
    # Relationships
    assets = relationship("FixedAsset", back_populates="category")
    chart_of_accounts = relationship("ChartOfAccount", foreign_keys=[chart_of_accounts_code], primaryjoin="FixedAssetCategory.chart_of_accounts_code==ChartOfAccount.account_code")

class FixedAsset(Base):
    """Fixed Asset Register"""
    __tablename__ = "fixed_assets"
    
    id = Column(Integer, primary_key=True, index=True)
    asset_code = Column(String, unique=True, index=True)  # e.g., EQUIP-0001
    asset_name = Column(String, index=True)
    description = Column(Text, nullable=True)
    category_id = Column(Integer, ForeignKey("fixed_asset_categories.id"))
    acquisition_date = Column(DateTime, index=True)
    acquisition_cost = Column(Float)
    location = Column(String, nullable=True)
    serial_number = Column(String, nullable=True, unique=True)
    supplier = Column(String, nullable=True)
    invoice_number = Column(String, nullable=True)
    useful_life_years = Column(Integer)
    salvage_value = Column(Float)
    depreciable_amount = Column(Float)
    annual_depreciation = Column(Float)
    depreciation_method = Column(String)
    asset_status = Column(String, default="Active")  # Active, Disposed, Inactive
    disposal_date = Column(DateTime, nullable=True)
    disposal_value = Column(Float, nullable=True)
    disposal_notes = Column(Text, nullable=True)
    notes = Column(Text, nullable=True)
    registered_by_user_id = Column(Integer, ForeignKey("users.id"))
    registration_date = Column(DateTime, default=func.now())
    last_updated_by_user_id = Column(Integer, nullable=True)
    last_updated_date = Column(DateTime, nullable=True)
    
    # Relationships
    category = relationship("FixedAssetCategory", back_populates="assets")
    depreciation_records = relationship("FixedAssetDepreciation", back_populates="asset")

class FixedAssetDepreciation(Base):
    """Fixed Asset Depreciation Records"""
    __tablename__ = "fixed_asset_depreciation"
    
    id = Column(Integer, primary_key=True, index=True)
    asset_id = Column(Integer, ForeignKey("fixed_assets.id"))
    period_year = Column(Integer)
    period_month = Column(Integer)
    depreciation_amount = Column(Float)
    accumulated_depreciation = Column(Float)
    book_value = Column(Float)
    recorded_date = Column(DateTime, default=func.now())
    recorded_by_user_id = Column(Integer, ForeignKey("users.id"))
    
    # Relationships
    asset = relationship("FixedAsset", back_populates="depreciation_records")


# =============================================================================
# ISQM 1 & ISQM 2 - QUALITY MANAGEMENT COMPLIANCE MODELS
# =============================================================================

class ISQMFirmProfile(Base):
    """Firm-level ISQM profile and compliance tracking"""
    __tablename__ = "isqm_firm_profiles"
    
    id = Column(Integer, primary_key=True, index=True)
    firm_name = Column(String, index=True)
    registration_number = Column(String, unique=True)
    regulatory_body = Column(String)  # e.g., PCAOB, FRC, IRBA
    isqm1_effective_date = Column(DateTime)
    isqm2_effective_date = Column(DateTime)
    quality_management_partner_id = Column(Integer, ForeignKey("users.id"))
    ethics_partner_id = Column(Integer, ForeignKey("users.id"))
    last_annual_review_date = Column(DateTime, nullable=True)
    next_annual_review_date = Column(DateTime, nullable=True)
    last_review_conclusion = Column(String, nullable=True)
    created_date = Column(DateTime, default=func.now())
    created_by_user_id = Column(Integer, ForeignKey("users.id"))
    
    # Relationships
    components = relationship("ISQMComponent", back_populates="firm_profile")
    deficiencies = relationship("ISQMDeficiency", back_populates="firm_profile")
    monitoring_activities = relationship("ISQMMonitoringActivity", back_populates="firm_profile")
    documents = relationship("ISQMDocument", back_populates="firm_profile")


class ISQMComponent(Base):
    """ISQM 1 Components (8 components as per the standard)"""
    __tablename__ = "isqm_components"
    
    id = Column(Integer, primary_key=True, index=True)
    firm_profile_id = Column(Integer, ForeignKey("isqm_firm_profiles.id"))
    component_code = Column(String, index=True)  # GOV, ETH, CAR, ENG, RES, INF, MON, NET
    component_name = Column(String)
    description = Column(Text)
    objectives = Column(JSON)  # List of quality objectives
    status = Column(String, default="Not Started")  # Not Started, In Progress, Completed, Needs Review
    responsible_partner_id = Column(Integer, ForeignKey("users.id"), nullable=True)
    notes = Column(Text, nullable=True)
    last_reviewed_date = Column(DateTime, nullable=True)
    last_reviewed_by_user_id = Column(Integer, ForeignKey("users.id"), nullable=True)
    created_date = Column(DateTime, default=func.now())
    created_by_user_id = Column(Integer, ForeignKey("users.id"))
    
    # Relationships
    firm_profile = relationship("ISQMFirmProfile", back_populates="components")
    risk_assessments = relationship("ISQMRiskAssessment", back_populates="component")
    policies = relationship("ISQMPolicy", back_populates="component")


class ISQMRiskAssessment(Base):
    """Quality risk assessments linked to ISQM components"""
    __tablename__ = "isqm_risk_assessments"
    
    id = Column(Integer, primary_key=True, index=True)
    component_id = Column(Integer, ForeignKey("isqm_components.id"))
    risk_description = Column(Text)
    risk_category = Column(String)  # e.g., Independence, Competence, Resources
    likelihood = Column(String)  # Low, Medium, High
    impact = Column(String)  # Low, Medium, High
    inherent_risk_rating = Column(String)  # Low, Medium, High, Critical
    response_description = Column(Text)  # How the firm addresses this risk
    residual_risk_rating = Column(String)  # Low, Medium, High
    assessed_by_user_id = Column(Integer, ForeignKey("users.id"))
    assessment_date = Column(DateTime, default=func.now())
    next_review_date = Column(DateTime, nullable=True)
    
    # Relationships
    component = relationship("ISQMComponent", back_populates="risk_assessments")


class ISQMPolicy(Base):
    """Quality management policies and procedures"""
    __tablename__ = "isqm_policies"
    
    id = Column(Integer, primary_key=True, index=True)
    component_id = Column(Integer, ForeignKey("isqm_components.id"))
    policy_code = Column(String, unique=True, index=True)
    policy_name = Column(String)
    policy_description = Column(Text)
    policy_type = Column(String)  # Policy, Procedure, Guideline, Template
    version = Column(String, default="1.0")
    effective_date = Column(DateTime)
    next_review_date = Column(DateTime, nullable=True)
    review_frequency_months = Column(Integer, default=12)
    status = Column(String, default="Active")  # Draft, Active, Approved, Superseded, Archived
    created_date = Column(DateTime, default=func.now())
    created_by_user_id = Column(Integer, ForeignKey("users.id"))
    approved_by_user_id = Column(Integer, ForeignKey("users.id"), nullable=True)
    approved_date = Column(DateTime, nullable=True)
    
    # Relationships
    component = relationship("ISQMComponent", back_populates="policies")


class ISQMMonitoringActivity(Base):
    """Monitoring activities (inspections, reviews, etc.)"""
    __tablename__ = "isqm_monitoring_activities"
    
    id = Column(Integer, primary_key=True, index=True)
    firm_profile_id = Column(Integer, ForeignKey("isqm_firm_profiles.id"))
    activity_type = Column(String)  # File Inspection, Root Cause Analysis, Thematic Review, etc.
    description = Column(Text)
    component_ids = Column(JSON)  # List of component IDs being monitored
    planned_date = Column(DateTime)
    completion_date = Column(DateTime, nullable=True)
    scope = Column(Text)
    status = Column(String, default="Planned")  # Planned, In Progress, Completed, Cancelled
    findings_summary = Column(Text, nullable=True)
    deficiencies_identified = Column(Integer, default=0)
    recommendations = Column(Text, nullable=True)
    created_by_user_id = Column(Integer, ForeignKey("users.id"))
    completed_by_user_id = Column(Integer, ForeignKey("users.id"), nullable=True)
    created_date = Column(DateTime, default=func.now())
    
    # Relationships
    firm_profile = relationship("ISQMFirmProfile", back_populates="monitoring_activities")


class ISQMDeficiency(Base):
    """Deficiencies identified through monitoring"""
    __tablename__ = "isqm_deficiencies"
    
    id = Column(Integer, primary_key=True, index=True)
    firm_profile_id = Column(Integer, ForeignKey("isqm_firm_profiles.id"))
    component_id = Column(Integer, ForeignKey("isqm_components.id"))
    monitoring_activity_id = Column(Integer, ForeignKey("isqm_monitoring_activities.id"), nullable=True)
    deficiency_description = Column(Text)
    severity = Column(String)  # Minor, Moderate, Major, Critical
    root_cause = Column(Text)
    remediation_plan = Column(Text)
    target_remediation_date = Column(DateTime)
    actual_remediation_date = Column(DateTime, nullable=True)
    responsible_partner_id = Column(Integer, ForeignKey("users.id"))
    status = Column(String, default="Open")  # Open, In Progress, Remediated, Closed
    remediation_notes = Column(Text, nullable=True)
    identified_date = Column(DateTime, default=func.now())
    identified_by_user_id = Column(Integer, ForeignKey("users.id"))
    remediated_by_user_id = Column(Integer, ForeignKey("users.id"), nullable=True)
    
    # Relationships
    firm_profile = relationship("ISQMFirmProfile", back_populates="deficiencies")


class ISQMEngagementQualityReview(Base):
    """ISQM 2 - Engagement Quality Reviews"""
    __tablename__ = "isqm_engagement_quality_reviews"
    
    id = Column(Integer, primary_key=True, index=True)
    engagement_id = Column(String, ForeignKey("engagements.id"))
    eqr_trigger = Column(String)  # Listed entity, PIE, High-risk, Regulatory, etc.
    eqr_reviewer_id = Column(Integer, ForeignKey("users.id"))  # Must be a Partner
    planned_review_date = Column(DateTime)
    key_audit_matters = Column(Text, nullable=True)
    significant_judgments = Column(Text, nullable=True)
    status = Column(String, default="Initiated")  # Initiated, In Progress, Completed
    completion_date = Column(DateTime, nullable=True)
    conclusion = Column(String, nullable=True)  # Approved, Approved with Matters, Not Approved
    matters_requiring_resolution = Column(Text, nullable=True)
    resolution_notes = Column(Text, nullable=True)
    initiated_date = Column(DateTime, default=func.now())
    initiated_by_user_id = Column(Integer, ForeignKey("users.id"))
    
    # Relationships
    engagement = relationship("Engagement")


class ISQMDocument(Base):
    """Documents supporting ISQM compliance"""
    __tablename__ = "isqm_documents"
    
    id = Column(Integer, primary_key=True, index=True)
    firm_profile_id = Column(Integer, ForeignKey("isqm_firm_profiles.id"))
    document_type = Column(String)  # Policy, Procedure, Template, Evidence, Report
    document_name = Column(String)
    description = Column(Text, nullable=True)
    component_id = Column(Integer, ForeignKey("isqm_components.id"), nullable=True)
    policy_id = Column(Integer, ForeignKey("isqm_policies.id"), nullable=True)
    file_path = Column(String, nullable=True)
    version = Column(String, default="1.0")
    upload_date = Column(DateTime, default=func.now())
    uploaded_by_user_id = Column(Integer, ForeignKey("users.id"))
    
    # Relationships
    firm_profile = relationship("ISQMFirmProfile", back_populates="documents")


# =============================================================================
# EXPENSE MANAGEMENT - PER DIEM & TRANSPORT ALLOWANCES
# =============================================================================

class ExpenseType(Base):
    """Expense types/categories for allowances"""
    __tablename__ = "expense_types"
    
    id = Column(Integer, primary_key=True, index=True)
    type_code = Column(String, unique=True, index=True)  # e.g., PD_LOCAL, TR_MILEAGE
    type_name = Column(String)
    category = Column(String)  # PER_DIEM, TRANSPORT, OTHER
    description = Column(Text, nullable=True)
    default_rate = Column(Float)  # Default rate amount
    requires_receipt = Column(Boolean, default=True)
    max_daily_limit = Column(Float, nullable=True)
    is_billable_to_client = Column(Boolean, default=False)
    is_active = Column(Boolean, default=True)
    created_date = Column(DateTime, default=func.now())
    created_by_user_id = Column(Integer, ForeignKey("users.id"))
    last_updated_date = Column(DateTime, nullable=True)
    last_updated_by_user_id = Column(Integer, ForeignKey("users.id"), nullable=True)
    
    # Relationships
    expense_requests = relationship("ExpenseRequest", back_populates="expense_type")


class ExpenseRequest(Base):
    """Staff expense requests (per diem, transport allowances)"""
    __tablename__ = "expense_requests"
    
    id = Column(Integer, primary_key=True, index=True)
    request_reference = Column(String, unique=True, index=True)
    user_id = Column(Integer, ForeignKey("users.id"), index=True)
    engagement_id = Column(String, ForeignKey("engagements.id"), index=True)
    expense_type_id = Column(Integer, ForeignKey("expense_types.id"))
    expense_date = Column(DateTime, index=True)
    amount = Column(Float)
    quantity = Column(Float, default=1.0)
    total_amount = Column(Float)
    distance_km = Column(Float, nullable=True)  # For transport/mileage
    origin_location = Column(String, nullable=True)
    destination_location = Column(String, nullable=True)
    description = Column(Text)
    receipt_reference = Column(String, nullable=True)
    notes = Column(Text, nullable=True)
    status = Column(String, default="Pending")  # Pending, Approved, Rejected
    submitted_date = Column(DateTime, default=func.now())
    approved_date = Column(DateTime, nullable=True)
    approved_by_user_id = Column(Integer, ForeignKey("users.id"), nullable=True)
    approval_notes = Column(Text, nullable=True)
    rejection_reason = Column(Text, nullable=True)
    charged_to_engagement = Column(Boolean, default=False)
    
    # Relationships
    user = relationship("User", foreign_keys=[user_id])
    expense_type = relationship("ExpenseType", back_populates="expense_requests")
    engagement = relationship("Engagement")
    approvals = relationship("ExpenseApproval", back_populates="expense_request")


class ExpenseApproval(Base):
    """Expense approval history/audit trail"""
    __tablename__ = "expense_approvals"
    
    id = Column(Integer, primary_key=True, index=True)
    expense_request_id = Column(Integer, ForeignKey("expense_requests.id"))
    approver_user_id = Column(Integer, ForeignKey("users.id"))
    approval_action = Column(String)  # Approved, Rejected
    approval_date = Column(DateTime, default=func.now())
    notes = Column(Text, nullable=True)
    
    # Relationships
    expense_request = relationship("ExpenseRequest", back_populates="approvals")


class EngagementExpense(Base):
    """Expenses charged to engagements for margin tracking"""
    __tablename__ = "engagement_expenses"
    
    id = Column(Integer, primary_key=True, index=True)
    engagement_id = Column(String, ForeignKey("engagements.id"), index=True)
    expense_request_id = Column(Integer, ForeignKey("expense_requests.id"), nullable=True)
    expense_category = Column(String)  # PER_DIEM, TRANSPORT, OTHER
    expense_type = Column(String)
    amount = Column(Float)
    expense_date = Column(DateTime)
    description = Column(Text, nullable=True)
    is_billable = Column(Boolean, default=False)
    vendor_supplier = Column(String, nullable=True)  # For direct costs
    invoice_reference = Column(String, nullable=True)  # Vendor invoice ref
    notes = Column(Text, nullable=True)
    staff_user_id = Column(Integer, ForeignKey("users.id"), nullable=True)
    recorded_date = Column(DateTime, default=func.now())
    recorded_by_user_id = Column(Integer, ForeignKey("users.id"))
    last_updated_date = Column(DateTime, nullable=True)
    last_updated_by_user_id = Column(Integer, ForeignKey("users.id"), nullable=True)
    
    # Relationships
    engagement = relationship("Engagement")


# =============================================================================
# PERMANENT AUDIT FILE MODELS
# =============================================================================

class PermanentAuditFile(Base):
    """
    Master permanent audit file record for each client.
    Contains all permanent information that doesn't change from year to year.
    """
    __tablename__ = "permanent_audit_files"
    
    id = Column(Integer, primary_key=True, index=True)
    client_id = Column(Integer, ForeignKey("clients.id"), unique=True, index=True)
    file_reference = Column(String, unique=True, index=True)  # PAF-{client_code}
    created_date = Column(DateTime, default=func.now())
    created_by_user_id = Column(Integer, ForeignKey("users.id"))
    last_reviewed_date = Column(DateTime, nullable=True)
    last_reviewed_by_user_id = Column(Integer, ForeignKey("users.id"), nullable=True)
    next_review_date = Column(DateTime, nullable=True)
    status = Column(String, default="Active")  # Active, Archived, Under Review
    review_notes = Column(Text, nullable=True)
    notes = Column(Text, nullable=True)
    
    # Relationships
    client = relationship("Client")
    documents = relationship("PermanentFileDocument", back_populates="permanent_file")


class PermanentFileDocument(Base):
    """
    Individual documents stored within a permanent audit file.
    Categorized by document type for easy retrieval.
    """
    __tablename__ = "permanent_file_documents"
    
    id = Column(Integer, primary_key=True, index=True)
    permanent_file_id = Column(Integer, ForeignKey("permanent_audit_files.id"), index=True)
    category = Column(String, index=True)  # ENTITY_INFO, LEGAL_REGULATORY, etc.
    document_name = Column(String)
    document_type = Column(String)  # Certificate of Incorporation, MOA, etc.
    document_description = Column(Text, nullable=True)
    file_path = Column(String, nullable=True)
    file_name = Column(String, nullable=True)
    file_type = Column(String, nullable=True)  # PDF, DOCX, etc.
    file_size = Column(Integer, nullable=True)
    document_date = Column(DateTime, nullable=True)  # Date on the document
    effective_date = Column(DateTime, nullable=True)  # When it became effective
    expiry_date = Column(DateTime, nullable=True)  # For licenses, certificates
    is_current = Column(Boolean, default=True)  # Superseded by newer version?
    superseded_by_id = Column(Integer, ForeignKey("permanent_file_documents.id"), nullable=True)
    superseded_date = Column(DateTime, nullable=True)
    superseded_by_user_id = Column(Integer, ForeignKey("users.id"), nullable=True)
    version = Column(Integer, default=1)
    source = Column(String, nullable=True)  # Client provided, Public record, etc.
    verification_status = Column(String, default="Unverified")  # Verified, Unverified
    verified_by_user_id = Column(Integer, ForeignKey("users.id"), nullable=True)
    verified_date = Column(DateTime, nullable=True)
    upload_date = Column(DateTime, default=func.now())
    uploaded_by_user_id = Column(Integer, ForeignKey("users.id"))
    last_updated_date = Column(DateTime, nullable=True)
    notes = Column(Text, nullable=True)
    
    # Relationships
    permanent_file = relationship("PermanentAuditFile", back_populates="documents")


# =============================================================================
# CLIENT ACCEPTANCE & CONTINUANCE MODELS
# =============================================================================

class ClientAcceptanceContinuance(Base):
    """
    Master record for client acceptance (new clients) or continuance (existing clients) assessment.
    Required by professional standards before accepting/continuing engagements.
    """
    __tablename__ = "client_acceptance_continuance"
    
    id = Column(Integer, primary_key=True, index=True)
    client_id = Column(Integer, ForeignKey("clients.id"), index=True)
    assessment_type = Column(String, index=True)  # NEW_CLIENT, CONTINUANCE
    engagement_id = Column(String, ForeignKey("engagements.id"), nullable=True, index=True)
    engagement_period = Column(String, nullable=True)  # e.g., "2025" or "FY2025"
    reference_number = Column(String, unique=True, index=True, nullable=True)
    
    # Status tracking
    status = Column(String, default="In Progress")  # In Progress, Completed
    initiated_date = Column(DateTime, default=func.now())
    initiated_by_user_id = Column(Integer, ForeignKey("users.id"))
    
    # Risk assessment summary
    risk_rating = Column(String, nullable=True)  # Low, Medium, High, Very High
    overall_conclusion = Column(Text, nullable=True)
    
    # Decision
    decision = Column(String, nullable=True)  # Accept, Accept with Conditions, Decline, Discontinue
    decision_notes = Column(Text, nullable=True)
    
    # Approval
    approved_date = Column(DateTime, nullable=True)
    approved_by_user_id = Column(Integer, ForeignKey("users.id"), nullable=True)
    
    # Documentation
    notes = Column(Text, nullable=True)
    
    # Relationships
    client = relationship("Client")
    checklist_items = relationship("AcceptanceContinuanceChecklist", back_populates="assessment")


class AcceptanceContinuanceChecklist(Base):
    """
    Individual checklist items for acceptance/continuance evaluation.
    Each item represents a specific consideration or risk factor.
    """
    __tablename__ = "acceptance_continuance_checklist_items"
    
    id = Column(Integer, primary_key=True, index=True)
    assessment_id = Column(Integer, ForeignKey("client_acceptance_continuance.id"), index=True)
    item_code = Column(String)  # AC01, CC01, etc.
    item_description = Column(Text)  # Full description of the consideration
    risk_area = Column(String, index=True)  # Integrity, Independence, Competence, etc.
    is_required = Column(Boolean, default=True)
    
    # Completion status
    is_completed = Column(Boolean, default=False)
    completed_by_user_id = Column(Integer, ForeignKey("users.id"), nullable=True)
    completion_date = Column(DateTime, nullable=True)
    
    # Findings and evidence
    finding = Column(Text, nullable=True)
    evidence_reference = Column(String, nullable=True)
    exception_noted = Column(Boolean, default=False)
    exception_explanation = Column(Text, nullable=True)
    
    # Metadata
    created_date = Column(DateTime, default=func.now())
    updated_date = Column(DateTime, nullable=True)
    
    # Relationships
    assessment = relationship("ClientAcceptanceContinuance", back_populates="checklist_items")


# --- CASH MANAGEMENT MODELS ---

class CashReceipt(Base):
    """
    Tracks all cash receipts received either on hand or via MPESA.
    Links receipts to clients and engagements for proper accounting.
    """
    __tablename__ = "cash_receipts"
    
    id = Column(Integer, primary_key=True, index=True)
    receipt_number = Column(String(50), unique=True, nullable=False, index=True)  # CR-YYYY-XXXX
    
    # Receipt details
    date_received = Column(Date, nullable=False, index=True)
    receipt_method = Column(String(50), nullable=False)  # CASH, MPESA
    
    # Client and engagement linkage
    client_code = Column(String(50), nullable=False, index=True)
    client_id = Column(Integer, ForeignKey("clients.id"), nullable=False, index=True)
    client_name = Column(String(255), nullable=False)
    engagement_code = Column(String(50), ForeignKey("engagements.id"), index=True)
    engagement_id = Column(String(50))
    
    # Payment details
    amount = Column(Float, nullable=False)
    currency = Column(String(10), default="TZS")
    
    # MPESA specific fields
    mpesa_reference = Column(String(100))  # MPESA transaction code
    mpesa_phone = Column(String(20))  # Sender phone number
    
    # Receipt tracking
    received_by_user_id = Column(Integer, ForeignKey("users.id"), nullable=False)
    received_by_name = Column(String(255))
    
    # Additional information
    description = Column(Text)
    notes = Column(Text)
    
    # Banking
    banked = Column(Boolean, default=False)
    bank_date = Column(Date)
    bank_reference = Column(String(100))
    
    # Reconciliation
    reconciled = Column(Boolean, default=False)
    reconciliation_date = Column(Date)
    reconciled_by_user_id = Column(Integer, ForeignKey("users.id"))
    
    # Metadata
    created_at = Column(DateTime, default=datetime.utcnow)
    updated_at = Column(DateTime, default=datetime.utcnow, onupdate=datetime.utcnow)
    created_by_user_id = Column(Integer, ForeignKey("users.id"))
    
    # Relationships
    client = relationship("Client")
    engagement = relationship("Engagement")
    received_by = relationship("User", foreign_keys=[received_by_user_id])


# Note: ChartOfAccounts is defined earlier as ChartOfAccount - use that class instead


class PettyCashPayment(Base):
    """
    Petty cash book entries for all cash payments.
    Links to chart of accounts for proper expense categorization.
    """
    __tablename__ = "petty_cash_payments"
    
    id = Column(Integer, primary_key=True, index=True)
    pv_number = Column(String(50), unique=True, nullable=False, index=True)  # Payment Voucher Number: PV-YYYY-XXXX
    
    # Payment details
    date_of_payment = Column(Date, nullable=False, index=True)
    payee = Column(String(255), nullable=False)
    payee_phone = Column(String(20))
    payee_id_number = Column(String(50))  # National ID or other identification
    
    # Amount
    amount = Column(Float, nullable=False)
    currency = Column(String(10), default="TZS")
    
    # Purpose and categorization
    reason = Column(Text, nullable=False)
    payment_category = Column(String(100))  # Transport, Supplies, Meals, etc.
    
    # Chart of accounts linkage
    account_code = Column(String(50), ForeignKey("chart_of_accounts.account_code"), index=True)
    account_name = Column(String(255))
    
    # Approval workflow
    requested_by_user_id = Column(Integer, ForeignKey("users.id"))
    requested_by_name = Column(String(255))
    approved_by_user_id = Column(Integer, ForeignKey("users.id"))
    approved_by_name = Column(String(255))
    approval_date = Column(Date)
    approval_status = Column(String(50), default="PENDING")  # PENDING, APPROVED, REJECTED
    
    # Payment execution
    paid_by_user_id = Column(Integer, ForeignKey("users.id"))
    paid_by_name = Column(String(255))
    payment_status = Column(String(50), default="UNPAID")  # UNPAID, PAID, CANCELLED
    
    # Supporting documentation
    receipt_attached = Column(Boolean, default=False)
    receipt_number = Column(String(100))
    supporting_documents = Column(Text)  # JSON array of document references
    
    # Project/engagement allocation (optional)
    engagement_code = Column(String(50), ForeignKey("engagements.id"))
    client_code = Column(String(50))
    billable_to_client = Column(Boolean, default=False)
    
    # Additional notes
    notes = Column(Text)
    
    # Reconciliation
    reconciled = Column(Boolean, default=False)
    reconciliation_date = Column(Date)
    
    # Metadata
    created_at = Column(DateTime, default=datetime.utcnow)
    updated_at = Column(DateTime, default=datetime.utcnow, onupdate=datetime.utcnow)
    
    # Relationships
    account = relationship("ChartOfAccount")
    engagement = relationship("Engagement")
    requested_by = relationship("User", foreign_keys=[requested_by_user_id])
    approved_by = relationship("User", foreign_keys=[approved_by_user_id])
    paid_by = relationship("User", foreign_keys=[paid_by_user_id])


class PettyCashBalance(Base):
    """
    Tracks petty cash balance and replenishments.
    Maintains running balance for cash on hand.
    """
    __tablename__ = "petty_cash_balance"
    
    id = Column(Integer, primary_key=True, index=True)
    transaction_date = Column(Date, nullable=False, index=True)
    transaction_type = Column(String(50), nullable=False)  # REPLENISHMENT, PAYMENT, RECEIPT, ADJUSTMENT
    reference_number = Column(String(50))  # PV number or receipt number
    
    # Transaction details
    debit_amount = Column(Float, default=0.0)  # Money added to petty cash
    credit_amount = Column(Float, default=0.0)  # Money paid out from petty cash
    balance = Column(Float, nullable=False)  # Running balance
    
    # Description
    description = Column(Text)
    
    # Reconciliation
    reconciled = Column(Boolean, default=False)
    
    # Metadata
    created_at = Column(DateTime, default=datetime.utcnow)
    created_by_user_id = Column(Integer, ForeignKey("users.id"))


# --- ADJUSTMENT JOURNAL ENTRIES & FINANCIAL STATEMENTS ---

class JournalEntry(Base):
    """
    Main journal entry header for all adjustment entries.
    Updates trial balance, lead schedules and financial statements.
    """
    __tablename__ = "journal_entries"
    
    id = Column(Integer, primary_key=True, index=True)
    journal_number = Column(String(50), unique=True, nullable=False, index=True)  # JE-2025-001
    client_id = Column(Integer, ForeignKey("clients.id"), nullable=False, index=True)
    engagement_id = Column(String(50), ForeignKey("engagements.id"), nullable=False, index=True)
    
    # Journal details
    journal_date = Column(Date, nullable=False, index=True)
    reference = Column(String(100))  # External reference
    description = Column(Text, nullable=False)
    
    # Journal type and processing
    journal_type = Column(String(50), default="ADJUSTMENT")  # ADJUSTMENT, RECLASSIFICATION, ACCRUAL, REVERSAL
    period_end_date = Column(Date, nullable=False)  # Financial period being adjusted
    
    # Processing flags
    is_adjusted = Column(Boolean, default=True)  # False for memorandum entries
    is_posted = Column(Boolean, default=False)  # Posted to trial balance
    is_reversed = Column(Boolean, default=False)  # Reversal entry
    original_journal_id = Column(Integer, ForeignKey("journal_entries.id"))  # For reversals
    
    # Amounts
    total_debits = Column(Float, default=0.0)
    total_credits = Column(Float, default=0.0)
    
    # Approval workflow
    status = Column(String(50), default="DRAFT")  # DRAFT, SUBMITTED, APPROVED, REJECTED, POSTED
    prepared_by_user_id = Column(Integer, ForeignKey("users.id"), nullable=False)
    reviewed_by_user_id = Column(Integer, ForeignKey("users.id"))
    approved_by_user_id = Column(Integer, ForeignKey("users.id"))
    
    prepared_date = Column(DateTime, default=datetime.utcnow)
    reviewed_date = Column(DateTime)
    approved_date = Column(DateTime)
    posted_date = Column(DateTime)
    
    # Work file integration
    lead_schedule_code = Column(String(20))  # FS code (e.g., A1, B1, C1)
    work_file_reference = Column(String(100))  # Reference to work file
    
    # Financial statement impact
    affects_income_statement = Column(Boolean, default=False)
    affects_balance_sheet = Column(Boolean, default=False)
    affects_cash_flow = Column(Boolean, default=False)
    
    # Notes and comments
    review_notes = Column(Text)
    approval_notes = Column(Text)
    
    # Metadata
    created_at = Column(DateTime, default=datetime.utcnow)
    updated_at = Column(DateTime, default=datetime.utcnow, onupdate=datetime.utcnow)
    
    # Relationships
    client = relationship("Client")
    engagement = relationship("Engagement")
    journal_lines = relationship("JournalEntryLine", back_populates="journal_entry", cascade="all, delete-orphan")
    prepared_by = relationship("User", foreign_keys=[prepared_by_user_id])
    reviewed_by = relationship("User", foreign_keys=[reviewed_by_user_id])
    approved_by = relationship("User", foreign_keys=[approved_by_user_id])


class JournalEntryLine(Base):
    """
    Individual line items for journal entries.
    Links to chart of accounts and updates trial balance.
    """
    __tablename__ = "journal_entry_lines"
    
    id = Column(Integer, primary_key=True, index=True)
    journal_entry_id = Column(Integer, ForeignKey("journal_entries.id"), nullable=False, index=True)
    line_number = Column(Integer, nullable=False)  # Sequential line number
    
    # Account details
    account_code = Column(String(20), ForeignKey("chart_of_accounts.account_code"), nullable=False, index=True)
    account_name = Column(String(200))  # Denormalized for performance
    
    # Amounts
    debit_amount = Column(Float, default=0.0)
    credit_amount = Column(Float, default=0.0)
    
    # Line description
    description = Column(Text, nullable=False)
    
    # Analysis codes
    cost_center = Column(String(50))
    project_code = Column(String(50))
    department = Column(String(50))
    
    # Lead schedule mapping
    lead_schedule_code = Column(String(20))  # Maps to financial statement line
    trial_balance_code = Column(String(20))  # Maps to trial balance account
    
    # Metadata
    created_at = Column(DateTime, default=datetime.utcnow)
    
    # Relationships
    journal_entry = relationship("JournalEntry", back_populates="journal_lines")
    account = relationship("ChartOfAccount", foreign_keys=[account_code])


class TrialBalance(Base):
    """
    Trial balance maintained automatically from journal entries.
    Updated in real-time as journal entries are posted.
    """
    __tablename__ = "trial_balance"
    
    id = Column(Integer, primary_key=True, index=True)
    client_id = Column(Integer, ForeignKey("clients.id"), nullable=False, index=True)
    engagement_id = Column(String(50), ForeignKey("engagements.id"), nullable=False, index=True)
    period_end_date = Column(Date, nullable=False, index=True)
    
    # Account details
    account_code = Column(String(20), ForeignKey("chart_of_accounts.account_code"), nullable=False, index=True)
    account_name = Column(String(200))
    account_type = Column(String(50))  # ASSET, LIABILITY, EQUITY, REVENUE, EXPENSE
    account_category = Column(String(100))
    
    # Balances
    opening_balance_debit = Column(Float, default=0.0)
    opening_balance_credit = Column(Float, default=0.0)
    
    period_debits = Column(Float, default=0.0)  # From client books
    period_credits = Column(Float, default=0.0)  # From client books
    
    adjustment_debits = Column(Float, default=0.0)  # From our adjustments
    adjustment_credits = Column(Float, default=0.0)  # From our adjustments
    
    closing_balance_debit = Column(Float, default=0.0)  # Final adjusted balance
    closing_balance_credit = Column(Float, default=0.0)  # Final adjusted balance
    
    # Financial statement mapping
    lead_schedule_code = Column(String(20))  # FS section (A1, B1, etc.)
    financial_statement_line = Column(String(200))  # Specific FS line item
    
    # Status
    is_final = Column(Boolean, default=False)
    last_updated = Column(DateTime, default=datetime.utcnow, onupdate=datetime.utcnow)
    
    # Metadata
    created_at = Column(DateTime, default=datetime.utcnow)
    
    # Relationships
    client = relationship("Client")
    engagement = relationship("Engagement")
    account = relationship("ChartOfAccount", foreign_keys=[account_code])


class LeadSchedule(Base):
    """
    Lead schedules linking trial balance to financial statements.
    Automatically updated when journal entries are posted.
    """
    __tablename__ = "lead_schedules"
    
    id = Column(Integer, primary_key=True, index=True)
    client_id = Column(Integer, ForeignKey("clients.id"), nullable=False, index=True)
    engagement_id = Column(String(50), ForeignKey("engagements.id"), nullable=False, index=True)
    period_end_date = Column(Date, nullable=False, index=True)
    
    # Lead schedule identification
    lead_schedule_code = Column(String(20), nullable=False, index=True)  # A1, B1, C1, etc.
    lead_schedule_name = Column(String(200), nullable=False)  # "Current Assets", "Fixed Assets", etc.
    financial_statement = Column(String(50), nullable=False)  # BALANCE_SHEET, INCOME_STATEMENT, CASH_FLOW
    
    # Grouping
    major_group = Column(String(100))  # Assets, Liabilities, Equity, Revenue, Expenses
    sub_group = Column(String(100))  # Current Assets, Fixed Assets, etc.
    
    # Amounts
    unadjusted_balance = Column(Float, default=0.0)  # From client TB
    adjustments_debit = Column(Float, default=0.0)  # Our adjustments
    adjustments_credit = Column(Float, default=0.0)  # Our adjustments
    adjusted_balance = Column(Float, default=0.0)  # Final balance
    
    # Financial statement presentation
    financial_statement_order = Column(Integer, default=0)  # Display order
    is_subtotal = Column(Boolean, default=False)
    parent_schedule_code = Column(String(20))  # For grouping/nesting
    
    # Work file references
    work_file_reference = Column(String(100))
    supporting_schedules = Column(Text)  # JSON list of supporting schedule codes
    
    # Review and sign-off
    reviewed = Column(Boolean, default=False)
    reviewed_by_user_id = Column(Integer, ForeignKey("users.id"))
    reviewed_date = Column(DateTime)
    
    # Metadata
    created_at = Column(DateTime, default=datetime.utcnow)
    updated_at = Column(DateTime, default=datetime.utcnow, onupdate=datetime.utcnow)
    
    # Relationships
    client = relationship("Client")
    engagement = relationship("Engagement")
    reviewed_by = relationship("User", foreign_keys=[reviewed_by_user_id])


class FinancialStatement(Base):
    """
    Generated financial statements updated automatically from lead schedules.
    Represents the final audited financial statements.
    """
    __tablename__ = "financial_statements"
    
    id = Column(Integer, primary_key=True, index=True)
    client_id = Column(Integer, ForeignKey("clients.id"), nullable=False, index=True)
    engagement_id = Column(String(50), ForeignKey("engagements.id"), nullable=False, index=True)
    period_end_date = Column(Date, nullable=False, index=True)
    
    # Statement details
    statement_type = Column(String(50), nullable=False, index=True)  # BALANCE_SHEET, INCOME_STATEMENT, CASH_FLOW, EQUITY
    statement_name = Column(String(200), nullable=False)
    
    # Line item details
    line_number = Column(String(10))  # For ordering (1, 1.1, 1.1.1, etc.)
    line_description = Column(String(300), nullable=False)
    line_type = Column(String(50))  # ACCOUNT, SUBTOTAL, TOTAL, HEADER
    
    # Amounts
    current_year_amount = Column(Float, default=0.0)
    prior_year_amount = Column(Float, default=0.0)
    
    # Lead schedule linkage
    lead_schedule_code = Column(String(20))
    
    # Presentation
    display_order = Column(Integer, default=0)
    indent_level = Column(Integer, default=0)  # For formatting
    is_bold = Column(Boolean, default=False)
    is_total_line = Column(Boolean, default=False)
    
    # Notes reference
    note_number = Column(String(10))  # Links to financial statement notes
    
    # Status
    is_final = Column(Boolean, default=False)
    
    # Metadata
    created_at = Column(DateTime, default=datetime.utcnow)
    updated_at = Column(DateTime, default=datetime.utcnow, onupdate=datetime.utcnow)
    
    # Relationships
    client = relationship("Client")
    engagement = relationship("Engagement")


class WorkFile(Base):
    """
    Work file documentation and cross-references.
    Links adjustments to audit work performed.
    """
    __tablename__ = "work_files"
    
    id = Column(Integer, primary_key=True, index=True)
    client_id = Column(Integer, ForeignKey("clients.id"), nullable=False, index=True)
    engagement_id = Column(String(50), ForeignKey("engagements.id"), nullable=False, index=True)
    
    # Work file identification
    work_file_code = Column(String(20), nullable=False, index=True)  # A1.1, B2.3, etc.
    work_file_name = Column(String(200), nullable=False)
    audit_area = Column(String(100))  # Cash, Receivables, Inventory, etc.
    
    # Content
    description = Column(Text)
    procedures_performed = Column(Text)
    conclusions = Column(Text)
    
    # Lead schedule linkage
    lead_schedule_code = Column(String(20))
    
    # Work performed
    preparer_user_id = Column(Integer, ForeignKey("users.id"))
    reviewer_user_id = Column(Integer, ForeignKey("users.id"))
    
    preparation_date = Column(DateTime)
    review_date = Column(DateTime)
    
    # Status
    status = Column(String(50), default="IN_PROGRESS")  # IN_PROGRESS, COMPLETED, REVIEWED
    
    # File attachments
    supporting_documents = Column(Text)  # JSON list of document paths
    
    # Metadata
    created_at = Column(DateTime, default=datetime.utcnow)
    updated_at = Column(DateTime, default=datetime.utcnow, onupdate=datetime.utcnow)
    
    # Relationships
    client = relationship("Client")
    engagement = relationship("Engagement")
    preparer = relationship("User", foreign_keys=[preparer_user_id])
    reviewer = relationship("User", foreign_keys=[reviewer_user_id])


# --- AI-POWERED AUDIT & IFRS CLOSURE CHECKLIST ---

class AuditClosureChecklist(Base):
    """
    Master audit closure checklist template with AI-powered recommendations.
    Covers IFRS compliance and audit finalization procedures.
    """
    __tablename__ = "audit_closure_checklists"
    
    id = Column(Integer, primary_key=True, index=True)
    checklist_id = Column(String(50), unique=True, nullable=False)  # ACL-2025-001
    engagement_id = Column(String(50), ForeignKey("engagements.id"), nullable=False)
    
    # Checklist details
    checklist_type = Column(String(100), nullable=False)  # IFRS_COMPLIANCE, AUDIT_CLOSURE, COMBINED
    reporting_framework = Column(String(50))  # IFRS_FULL, IFRS_SME, LOCAL_GAAP
    year_end_date = Column(Date, nullable=False)
    
    # AI analysis
    ai_risk_assessment = Column(Text)  # AI-generated risk analysis
    ai_recommendations = Column(Text)  # AI recommendations
    complexity_score = Column(Float, default=0.0)  # 0-10 complexity rating
    estimated_hours = Column(Float)  # AI-estimated completion time
    
    # Status tracking
    status = Column(String(50), default="IN_PROGRESS")  # IN_PROGRESS, REVIEW, COMPLETED
    completion_percentage = Column(Float, default=0.0)
    
    # Quality control
    reviewed_by = Column(Integer, ForeignKey("users.id"))
    reviewed_at = Column(DateTime)
    partner_approved = Column(Boolean, default=False)
    partner_approval_date = Column(DateTime)
    
    # Metadata
    created_at = Column(DateTime, default=datetime.utcnow)
    created_by = Column(Integer, ForeignKey("users.id"))
    last_updated = Column(DateTime, default=datetime.utcnow, onupdate=datetime.utcnow)
    
    # Relationships
    engagement = relationship("Engagement")
    checklist_items = relationship("AuditChecklistItem", back_populates="checklist")


class AuditChecklistItem(Base):
    """
    Individual checklist items with AI-powered guidance and automation.
    Covers specific IFRS standards and audit procedures.
    """
    __tablename__ = "audit_checklist_items"
    
    id = Column(Integer, primary_key=True, index=True)
    checklist_id = Column(Integer, ForeignKey("audit_closure_checklists.id"), nullable=False)
    item_code = Column(String(20), nullable=False)  # IFRS15.1, ISA240.1, etc.
    
    # Item details
    category = Column(String(100), nullable=False)  # REVENUE, LEASES, FINANCIAL_INSTRUMENTS, etc.
    ifrs_standard = Column(String(50))  # IFRS 15, IFRS 16, IAS 39, etc.
    isa_reference = Column(String(50))  # ISA 240, ISA 540, etc.
    description = Column(Text, nullable=False)
    
    # AI-powered features
    ai_guidance = Column(Text)  # AI-generated procedural guidance
    ai_risk_indicators = Column(Text)  # AI-identified risk factors
    suggested_procedures = Column(Text)  # AI-suggested audit procedures
    automation_available = Column(Boolean, default=False)
    
    # Completion tracking
    is_required = Column(Boolean, default=True)
    is_applicable = Column(Boolean, default=True)  # AI determines applicability
    is_completed = Column(Boolean, default=False)
    completion_date = Column(DateTime)
    completed_by = Column(Integer, ForeignKey("users.id"))
    
    # Work performed
    procedures_performed = Column(Text)
    findings = Column(Text)
    conclusion = Column(String(100))  # SATISFACTORY, EXCEPTION_NOTED, NOT_APPLICABLE
    
    # Review and approval
    reviewed = Column(Boolean, default=False)
    reviewed_by = Column(Integer, ForeignKey("users.id"))
    reviewed_at = Column(DateTime)
    
    # Priority and effort
    priority = Column(String(20), default="MEDIUM")  # HIGH, MEDIUM, LOW
    estimated_hours = Column(Float, default=0.0)
    actual_hours = Column(Float, default=0.0)
    
    # Documentation
    working_paper_reference = Column(String(100))
    supporting_documents = Column(Text)  # JSON array of document references
    
    # Metadata
    created_at = Column(DateTime, default=datetime.utcnow)
    updated_at = Column(DateTime, default=datetime.utcnow, onupdate=datetime.utcnow)
    
    # Relationships
    checklist = relationship("AuditClosureChecklist", back_populates="checklist_items")


class AIAuditInsight(Base):
    """
    AI-generated insights and recommendations for audit procedures.
    Powered by analysis of engagement data and industry trends.
    """
    __tablename__ = "ai_audit_insights"
    
    id = Column(Integer, primary_key=True, index=True)
    insight_id = Column(String(50), unique=True, nullable=False)  # AI-2025-001
    engagement_id = Column(String(50), ForeignKey("engagements.id"), nullable=False)
    
    # Insight details
    insight_type = Column(String(100), nullable=False)  # RISK_ALERT, PROCEDURE_SUGGESTION, COMPLIANCE_CHECK
    category = Column(String(100))  # FRAUD_RISK, GOING_CONCERN, IFRS_COMPLIANCE, etc.
    severity = Column(String(20), default="MEDIUM")  # HIGH, MEDIUM, LOW, INFO
    
    # AI analysis
    title = Column(String(200), nullable=False)
    description = Column(Text, nullable=False)
    ai_confidence = Column(Float, default=0.0)  # 0-1 confidence score
    data_sources = Column(Text)  # Sources used for analysis
    
    # Recommendations
    recommended_actions = Column(Text)
    suggested_procedures = Column(Text)
    additional_testing = Column(Text)
    
    # Status
    status = Column(String(50), default="ACTIVE")  # ACTIVE, ADDRESSED, DISMISSED
    addressed_by = Column(Integer, ForeignKey("users.id"))
    addressed_at = Column(DateTime)
    resolution_notes = Column(Text)
    
    # Metadata
    generated_at = Column(DateTime, default=datetime.utcnow)
    expires_at = Column(DateTime)  # Auto-expire old insights
    
    # Relationships
    engagement = relationship("Engagement")


class IFRSComplianceMatrix(Base):
    """
    IFRS compliance tracking matrix with automated checks.
    Maps client transactions to applicable IFRS standards.
    """
    __tablename__ = "ifrs_compliance_matrix"
    
    id = Column(Integer, primary_key=True, index=True)
    engagement_id = Column(String(50), ForeignKey("engagements.id"), nullable=False)
    
    # IFRS Standard details
    ifrs_standard = Column(String(50), nullable=False)  # IFRS 15, IFRS 16, IAS 39
    standard_title = Column(String(200), nullable=False)
    effective_date = Column(Date)
    
    # Applicability assessment
    is_applicable = Column(Boolean, default=False)
    applicability_reason = Column(Text)
    ai_applicability_assessment = Column(Text)
    
    # Implementation status
    implementation_status = Column(String(50), default="NOT_STARTED")  # NOT_STARTED, IN_PROGRESS, COMPLETED
    compliance_level = Column(String(50))  # FULL_COMPLIANCE, PARTIAL, NON_COMPLIANT, NOT_APPLICABLE
    
    # Key requirements tracking
    key_requirements = Column(Text)  # JSON array of key requirements
    requirements_met = Column(Text)  # JSON array of met requirements
    outstanding_items = Column(Text)  # JSON array of outstanding items
    
    # AI analysis
    ai_compliance_score = Column(Float, default=0.0)  # 0-100 compliance score
    ai_risk_rating = Column(String(20))  # HIGH, MEDIUM, LOW
    ai_recommendations = Column(Text)
    
    # Testing and validation
    testing_procedures = Column(Text)
    test_results = Column(Text)
    exceptions_noted = Column(Text)
    
    # Review
    reviewed_by = Column(Integer, ForeignKey("users.id"))
    reviewed_at = Column(DateTime)
    partner_reviewed = Column(Boolean, default=False)
    
    # Metadata
    created_at = Column(DateTime, default=datetime.utcnow)
    updated_at = Column(DateTime, default=datetime.utcnow, onupdate=datetime.utcnow)
    
    # Relationships
    engagement = relationship("Engagement")


# Link relationships
User.audit_checklists_created = relationship("AuditClosureChecklist", foreign_keys="AuditClosureChecklist.created_by")
User.checklist_items_completed = relationship("AuditChecklistItem", foreign_keys="AuditChecklistItem.completed_by")
User.insights_addressed = relationship("AIAuditInsight", foreign_keys="AIAuditInsight.addressed_by")


# --- REVIEW POINTS MANAGEMENT ---

class ReviewPoint(Base):
    """
    Comprehensive review points tracking for audit engagements.
    Partners, Managers and Staff can create, assign and manage review points.
    """
    __tablename__ = "review_points"
    
    id = Column(Integer, primary_key=True, index=True)
    review_point_id = Column(String(50), unique=True, nullable=False, index=True)  # RP-2025-0001
    engagement_id = Column(String(50), ForeignKey("engagements.id"), nullable=False, index=True)
    
    # Review point details
    title = Column(String(500), nullable=False)
    description = Column(Text, nullable=False)
    work_paper_reference = Column(String(200))  # Link to specific work paper
    financial_statement_area = Column(String(200))  # Which FS line item affected
    account_code = Column(String(50))  # Chart of accounts reference
    
    # Classification
    category = Column(String(100), nullable=False)  # ADJUSTMENT, DISCLOSURE, PRESENTATION, COMPLIANCE, OTHER
    severity = Column(String(50), default="MEDIUM")  # LOW, MEDIUM, HIGH, CRITICAL
    issue_type = Column(String(100))  # ACCOUNTING_ERROR, DISCLOSURE_GAP, IFRS_COMPLIANCE, AUDIT_EVIDENCE, etc.
    
    # Assignment
    raised_by = Column(Integer, ForeignKey("users.id"), nullable=False)
    raised_date = Column(DateTime, default=datetime.utcnow, nullable=False)
    assigned_to = Column(Integer, ForeignKey("users.id"))
    assigned_date = Column(DateTime)
    
    # Status tracking
    status = Column(String(50), default="OPEN")  # OPEN, IN_PROGRESS, RESOLVED, CLEARED, DEFERRED
    priority = Column(String(50), default="NORMAL")  # LOW, NORMAL, HIGH, URGENT
    due_date = Column(Date)
    
    # Resolution
    resolution_notes = Column(Text)
    resolution_date = Column(DateTime)
    resolved_by = Column(Integer, ForeignKey("users.id"))
    
    # Clearance (Partner/Manager approval)
    cleared_by = Column(Integer, ForeignKey("users.id"))
    cleared_date = Column(DateTime)
    clearance_notes = Column(Text)
    
    # Financial impact
    has_financial_impact = Column(Boolean, default=False)
    estimated_adjustment_amount = Column(Float, default=0.0)
    journal_entry_reference = Column(String(50))  # Link to JE if adjustment made
    
    # Follow-up
    requires_follow_up = Column(Boolean, default=False)
    follow_up_notes = Column(Text)
    follow_up_due_date = Column(Date)
    
    # Client communication
    communicated_to_client = Column(Boolean, default=False)
    client_response = Column(Text)
    client_response_date = Column(DateTime)
    
    # Metadata
    created_at = Column(DateTime, default=datetime.utcnow)
    updated_at = Column(DateTime, default=datetime.utcnow, onupdate=datetime.utcnow)
    
    # Relationships
    engagement = relationship("Engagement")
    raised_by_user = relationship("User", foreign_keys=[raised_by])
    assigned_to_user = relationship("User", foreign_keys=[assigned_to])
    resolved_by_user = relationship("User", foreign_keys=[resolved_by])
    cleared_by_user = relationship("User", foreign_keys=[cleared_by])
    comments = relationship("ReviewPointComment", back_populates="review_point")
    attachments = relationship("ReviewPointAttachment", back_populates="review_point")


class ReviewPointComment(Base):
    """
    Comments and discussion thread for review points.
    Allows team collaboration on resolving issues.
    """
    __tablename__ = "review_point_comments"
    
    id = Column(Integer, primary_key=True, index=True)
    review_point_id = Column(Integer, ForeignKey("review_points.id"), nullable=False)
    
    # Comment details
    comment_text = Column(Text, nullable=False)
    comment_type = Column(String(50), default="NOTE")  # NOTE, QUESTION, RESPONSE, RESOLUTION
    
    # User tracking
    posted_by = Column(Integer, ForeignKey("users.id"), nullable=False)
    posted_at = Column(DateTime, default=datetime.utcnow)
    
    # Metadata
    is_internal = Column(Boolean, default=True)  # Internal vs client-visible
    
    # Relationships
    review_point = relationship("ReviewPoint", back_populates="comments")
    user = relationship("User")


class ReviewPointAttachment(Base):
    """
    Document attachments for review points (evidence, client responses, etc.).
    """
    __tablename__ = "review_point_attachments"
    
    id = Column(Integer, primary_key=True, index=True)
    review_point_id = Column(Integer, ForeignKey("review_points.id"), nullable=False)
    
    # File details
    file_name = Column(String(500), nullable=False)
    file_path = Column(String(1000), nullable=False)
    file_type = Column(String(100))  # PDF, EXCEL, WORD, IMAGE
    file_size_kb = Column(Integer)
    
    # Metadata
    uploaded_by = Column(Integer, ForeignKey("users.id"), nullable=False)
    uploaded_at = Column(DateTime, default=datetime.utcnow)
    description = Column(Text)
    
    # Relationships
    review_point = relationship("ReviewPoint", back_populates="attachments")
    user = relationship("User")


# Link relationships
User.review_points_raised = relationship("ReviewPoint", foreign_keys="ReviewPoint.raised_by")
User.review_points_assigned = relationship("ReviewPoint", foreign_keys="ReviewPoint.assigned_to")
User.review_point_comments = relationship("ReviewPointComment", back_populates="user")


# =============================================================================
# CLIENT PORTAL & CORRESPONDENCE MANAGEMENT MODELS
# =============================================================================

class ClientPortalUser(Base):
    """
    Portal users - client contacts with access to engagement correspondence and feedback portal.
    Tracks all client users invited to access the portal platform.
    """
    __tablename__ = "client_portal_users"
    
    id = Column(Integer, primary_key=True, index=True)
    client_id = Column(Integer, ForeignKey("clients.id"), nullable=False, index=True)
    email = Column(String, unique=True, index=True, nullable=False)
    contact_name = Column(String, nullable=False)
    contact_title = Column(String, nullable=True)
    phone_number = Column(String, nullable=True)
    
    # Portal access
    access_level = Column(String, default="VIEWER")  # VIEWER or EDITOR
    portal_login_token = Column(String, unique=True, nullable=False)  # Unique token for login
    date_invited = Column(DateTime, default=func.now(), nullable=False)
    date_accepted = Column(DateTime, nullable=True)
    date_first_login = Column(DateTime, nullable=True)
    is_active = Column(Boolean, default=True)
    date_deactivated = Column(DateTime, nullable=True)
    
    # Metadata
    invited_by_user_id = Column(Integer, ForeignKey("users.id"), nullable=False)
    last_login = Column(DateTime, nullable=True)
    login_count = Column(Integer, default=0)
    
    # Relationships
    client = relationship("Client")
    invited_by = relationship("User")


class PortalCorrespondence(Base):
    """
    Tracks all correspondence (emails, meetings, documents, queries) related to engagements.
    Creates comprehensive audit trail from planning to conclusion.
    Visible to both team members and client portal users.
    """
    __tablename__ = "portal_correspondence"
    
    id = Column(Integer, primary_key=True, index=True)
    engagement_id = Column(String, ForeignKey("engagements.id"), nullable=False, index=True)
    client_id = Column(Integer, ForeignKey("clients.id"), nullable=False, index=True)
    
    # Correspondence details
    correspondence_type = Column(String, index=True)  # EMAIL, MEETING, DOCUMENT_EXCHANGE, QUERY, UPDATE
    subject = Column(String, nullable=False)
    message = Column(Text, nullable=False)
    attachments = Column(JSON, nullable=True)  # Array of file references
    
    # Direction of correspondence
    from_party = Column(String, default="TEAM")  # CLIENT or TEAM
    is_visible_to_client = Column(Boolean, default=True)  # Can client see this in portal?
    
    # Tracking
    logged_at = Column(DateTime, default=func.now(), nullable=False, index=True)
    logged_by_user_id = Column(Integer, ForeignKey("users.id"), nullable=False)
    
    # Response tracking
    requires_response = Column(Boolean, default=False)
    response_deadline = Column(DateTime, nullable=True)
    has_response = Column(Boolean, default=False)
    response_logged_at = Column(DateTime, nullable=True)
    
    # Metadata
    engagement_phase = Column(String)  # PLANNING, FIELDWORK, REVIEW, REPORTING, CLOSURE
    priority = Column(String, default="NORMAL")  # LOW, NORMAL, HIGH, URGENT
    
    # Relationships
    engagement = relationship("Engagement")
    client = relationship("Client")
    logged_by = relationship("User")


class ClientFeedbackPortal(Base):
    """
    Client feedback submitted through the portal at engagement completion.
    Used for quality assessment and team performance evaluation.
    Covers satisfaction, professionalism, and value delivered.
    """
    __tablename__ = "client_feedback_portal"
    
    id = Column(Integer, primary_key=True, index=True)
    engagement_id = Column(String, ForeignKey("engagements.id"), nullable=False, index=True)
    client_id = Column(Integer, ForeignKey("clients.id"), nullable=False, index=True)
    
    # Overall satisfaction
    overall_rating = Column(Integer, nullable=False)  # 1-5 scale
    would_recommend = Column(Boolean, default=True)
    
    # Detailed ratings
    service_quality_rating = Column(Integer, nullable=False)  # Quality of service delivered
    staff_professionalism_rating = Column(Integer, nullable=False)  # Professionalism of team
    delivery_timeliness_rating = Column(Integer, nullable=False)  # Timely completion
    communication_rating = Column(Integer, nullable=False)  # Quality of communication
    value_for_money_rating = Column(Integer, nullable=False)  # Value received
    
    # Qualitative feedback
    comment = Column(Text, nullable=True)  # Detailed comment from client
    positive_aspects = Column(Text, nullable=True)  # What went well
    improvement_suggestions = Column(Text, nullable=True)  # Areas to improve
    
    # Submission details
    submitted_by_user_id = Column(Integer, ForeignKey("users.id"), nullable=False)
    submitted_at = Column(DateTime, default=func.now(), nullable=False, index=True)
    submission_method = Column(String, default="PORTAL")  # PORTAL, EMAIL, PHONE, IN_PERSON
    
    # Follow-up
    requires_follow_up = Column(Boolean, default=False)
    follow_up_completed = Column(Boolean, default=False)
    follow_up_notes = Column(Text, nullable=True)
    
    # Relationships
    engagement = relationship("Engagement")
    client = relationship("Client")
    submitted_by = relationship("User")


class EngagementTeamAssessment(Base):
    """
    Internal assessment of engagement team performance based on client feedback and engagement metrics.
    Used for performance reviews, staff development, and team planning.
    Managers assess team based on client satisfaction and correspondence quality.
    """
    __tablename__ = "engagement_team_assessments"
    
    id = Column(Integer, primary_key=True, index=True)
    engagement_id = Column(String, ForeignKey("engagements.id"), nullable=False, index=True)
    client_id = Column(Integer, ForeignKey("clients.id"), nullable=False, index=True)
    
    # Assessment timing
    assessment_date = Column(DateTime, default=func.now(), nullable=False, index=True)
    assessed_by_user_id = Column(Integer, ForeignKey("users.id"), nullable=False)
    
    # Performance metrics from client feedback
    client_feedback_rating = Column(Integer, nullable=True)  # Overall rating from feedback
    service_quality_score = Column(Integer, nullable=True)  # Service quality score
    professionalism_score = Column(Integer, nullable=True)  # Professionalism score
    communication_score = Column(Integer, nullable=True)  # Communication score
    
    # Correspondence metrics
    total_correspondence_count = Column(Integer, default=0)  # Total interactions
    correspondence_timeliness = Column(String, nullable=True)  # EXCELLENT, GOOD, FAIR, POOR
    
    # Qualitative assessment
    team_collaboration_notes = Column(Text, nullable=True)  # Team working effectiveness
    strengths = Column(Text, nullable=True)  # What the team did well
    improvement_areas = Column(Text, nullable=True)  # Areas for improvement
    overall_assessment = Column(Text, nullable=True)  # Overall summary
    
    # Future recommendations
    recommendation_for_future_engagement = Column(String, nullable=True)  # HIGHLY_RECOMMENDED, RECOMMENDED, NEUTRAL, NEEDS_IMPROVEMENT
    
    # Report generation
    assessment_report_generated = Column(Boolean, default=False)
    report_generated_at = Column(DateTime, nullable=True)
    report_file_path = Column(String, nullable=True)
    
    # Relationships
    engagement = relationship("Engagement")
    client = relationship("Client")


# ==================================================================================
# GUEST PORTAL MODELS - External Access Management
# ==================================================================================

class GuestPortalAccess(Base):
    """
    Manages guest (external consultants, partners, specialists) access to engagements.
    Guests have view-only access to procedures and documents.
    Guests CANNOT download documents - only web-based viewing allowed.
    """
    __tablename__ = "guest_portal_access"
    
    id = Column(Integer, primary_key=True, index=True)
    engagement_id = Column(String, ForeignKey("engagements.id"), nullable=False, index=True)
    
    # Guest identity
    guest_email = Column(String, nullable=False, index=True)
    guest_name = Column(String, nullable=False)
    guest_title = Column(String, nullable=True)  # External auditor, consultant, etc.
    
    # Access control
    access_token = Column(String, unique=True, nullable=False)  # Unique secure token for guest login
    reason_for_access = Column(Text, nullable=True)  # Why guest needs access
    expiration_date = Column(DateTime, nullable=False, index=True)  # When access expires
    is_active = Column(Boolean, default=True, index=True)  # Whether access is currently valid
    
    # Access tracking
    date_added = Column(DateTime, default=func.now(), nullable=False)
    date_revoked = Column(DateTime, nullable=True)  # When access was revoked
    last_updated = Column(DateTime, nullable=True)
    
    # Audit trail
    added_by_user_id = Column(Integer, ForeignKey("users.id"), nullable=False)
    revoked_by_user_id = Column(Integer, ForeignKey("users.id"), nullable=True)
    updated_by_user_id = Column(Integer, ForeignKey("users.id"), nullable=True)
    
    # Relationships
    engagement = relationship("Engagement")
    added_by = relationship("User", foreign_keys=[added_by_user_id])
    revoked_by = relationship("User", foreign_keys=[revoked_by_user_id])
    updated_by = relationship("User", foreign_keys=[updated_by_user_id])
    
    # Unique constraint: one active access per guest per engagement
    __table_args__ = (
        UniqueConstraint('engagement_id', 'guest_email', name='uq_guest_per_engagement'),
    )


class GuestDocumentView(Base):
    """
    Logs every document view by a guest.
    Used for audit trail, security monitoring, and compliance.
    """
    __tablename__ = "guest_document_views"
    
    id = Column(Integer, primary_key=True, index=True)
    guest_access_id = Column(Integer, ForeignKey("guest_portal_access.id"), nullable=False, index=True)
    document_id = Column(Integer, nullable=False, index=True)
    document_name = Column(String, nullable=False)  # Snapshot of document name at view time
    
    # View tracking
    view_timestamp = Column(DateTime, default=func.now(), nullable=False, index=True)
    view_duration_seconds = Column(Integer, nullable=True)  # How long document was viewed
    
    # Relationships
    guest_access = relationship("GuestPortalAccess")


class GuestAccessAudit(Base):
    """
    Complete audit trail of all guest portal access activities.
    Logs login, document views, procedure access, and access attempts.
    Used for security monitoring and compliance reporting.
    """
    __tablename__ = "guest_access_audits"
    
    id = Column(Integer, primary_key=True, index=True)
    guest_access_id = Column(Integer, ForeignKey("guest_portal_access.id"), nullable=False, index=True)
    
    # Action details
    action = Column(String, nullable=False, index=True)  # VERIFY_TOKEN, VIEW_PROCEDURES, VIEW_PROCEDURE_DETAIL, VIEW_DOCUMENT_LIST, VIEW_DOCUMENT, ATTEMPT_DOWNLOAD, etc.
    resource_type = Column(String, nullable=True)  # ACCESS_TOKEN, PROCEDURES, PROCEDURE, DOCUMENTS, DOCUMENT
    resource_id = Column(String, nullable=True)  # ID of accessed resource
    
    # Timing and security
    access_timestamp = Column(DateTime, default=func.now(), nullable=False, index=True)
    ip_address = Column(String, nullable=True)  # IP address of access
    
    # Relationships
    guest_access = relationship("GuestPortalAccess")


# ============================================================================
# CLIENT REVIEW PORTAL MODELS
# ============================================================================

class ClientReview(Base):
    """
    Represents a client review session for an engagement.
    Allows clients to review work done and provide feedback, especially for
    HR services, accounting, tax, and advisory engagements.
    """
    __tablename__ = "client_reviews"
    
    id = Column(Integer, primary_key=True, index=True)
    engagement_id = Column(String, ForeignKey("engagements.id"), nullable=False, index=True)
    client_id = Column(Integer, ForeignKey("clients.id"), nullable=False, index=True)
    
    # Review details
    review_code = Column(String, unique=True, index=True, nullable=False)  # e.g., E2025-001-REV1
    service_type = Column(String, nullable=False, index=True)  # Accounting, HR Services, Tax, Advisory
    scope_of_review = Column(Text, nullable=False)  # Detailed scope of review
    
    # Timeline
    initiated_at = Column(DateTime, default=func.now(), nullable=False, index=True)
    review_deadline = Column(DateTime, nullable=False)
    last_modified_at = Column(DateTime, nullable=True)
    
    # Status and tracking
    status = Column(String, default="Active", index=True)  # Active, Pending Response, Completed, Cancelled
    total_comments = Column(Integer, default=0)
    total_responses = Column(Integer, default=0)
    
    # User tracking
    initiated_by_user_id = Column(Integer, ForeignKey("users.id"), nullable=False)
    last_modified_by_user_id = Column(Integer, ForeignKey("users.id"), nullable=True)
    
    # Relationships
    engagement = relationship("Engagement")
    client = relationship("Client")
    initiated_by = relationship("User", foreign_keys=[initiated_by_user_id])
    modified_by = relationship("User", foreign_keys=[last_modified_by_user_id])


class ReviewComment(Base):
    """
    A client comment or suggestion on the work done.
    Can be feedback, suggestions for improvement, issues, or clarifications.
    Addressed to specific team members/roles.
    """
    __tablename__ = "review_comments"
    
    id = Column(Integer, primary_key=True, index=True)
    review_id = Column(Integer, ForeignKey("client_reviews.id"), nullable=False, index=True)
    engagement_id = Column(String, ForeignKey("engagements.id"), nullable=False, index=True)
    client_id = Column(Integer, ForeignKey("clients.id"), nullable=False, index=True)
    
    # Comment details
    comment_type = Column(String, nullable=False, index=True)  # Feedback, Suggestion, Issue, Clarification
    comment_text = Column(Text, nullable=False)
    work_area = Column(String, nullable=False)  # Specific area being commented on
    
    # Who it's addressed to
    addressed_to_role = Column(String, nullable=False)  # Job title/role (e.g., "Accounting Manager", "HR Specialist")
    addressed_to_user_id = Column(Integer, ForeignKey("users.id"), nullable=True)  # Optional - specific user if known
    
    # Priority and status
    priority = Column(String, default="Medium", index=True)  # Low, Medium, High, Critical
    status = Column(String, default="Pending Review", index=True)  # Pending Review, Responded, Acknowledged
    
    # Submission tracking
    submitted_at = Column(DateTime, default=func.now(), nullable=False, index=True)
    submitted_by_user_id = Column(Integer, ForeignKey("users.id"), nullable=False)
    
    # Relationships
    review = relationship("ClientReview")
    engagement = relationship("Engagement")
    client = relationship("Client")
    addressed_to_user = relationship("User", foreign_keys=[addressed_to_user_id])
    submitted_by = relationship("User", foreign_keys=[submitted_by_user_id])


class ReviewResponse(Base):
    """
    Team's response to a client comment.
    Documents what action was taken, modifications made, or clarifications provided.
    """
    __tablename__ = "review_responses"
    
    id = Column(Integer, primary_key=True, index=True)
    comment_id = Column(Integer, ForeignKey("review_comments.id"), nullable=False, index=True, unique=True)
    review_id = Column(Integer, ForeignKey("client_reviews.id"), nullable=False, index=True)
    engagement_id = Column(String, ForeignKey("engagements.id"), nullable=False, index=True)
    client_id = Column(Integer, ForeignKey("clients.id"), nullable=False, index=True)
    
    # Response details
    response_text = Column(Text, nullable=False)
    action_taken = Column(String, nullable=False, index=True)  # Accepted, Declined, Clarified, Modified, Need More Info
    modifications_made = Column(Text, nullable=True)  # Description of what was changed
    
    # Submission tracking
    responded_at = Column(DateTime, default=func.now(), nullable=False, index=True)
    responded_by_user_id = Column(Integer, ForeignKey("users.id"), nullable=False)
    
    # Modification tracking
    last_modified_at = Column(DateTime, nullable=True)
    last_modified_by_user_id = Column(Integer, ForeignKey("users.id"), nullable=True)
    
    # Client acknowledgement
    response_status = Column(String, default="Submitted", index=True)  # Submitted, Acknowledged
    acknowledged_at = Column(DateTime, nullable=True)
    acknowledged_by_user_id = Column(Integer, ForeignKey("users.id"), nullable=True)
    
    # Relationships
    comment = relationship("ReviewComment")
    review = relationship("ClientReview")
    engagement = relationship("Engagement")
    client = relationship("Client")
    responded_by = relationship("User", foreign_keys=[responded_by_user_id])
    modified_by = relationship("User", foreign_keys=[last_modified_by_user_id])
    acknowledged_by = relationship("User", foreign_keys=[acknowledged_by_user_id])


# ============================================================================
# CLIENT WORK REVIEW MODELS - Comprehensive Work Review & Feedback System
# ============================================================================

class ClientWorkReview(Base):
    """
    Represents a comprehensive work review for a specific service category in an engagement.
    Allows clients to review work, provide feedback, and rate performance.
    Can be created during engagement setup and edited until engagement closure.
    Covers: Accounting, HR Services, Tax, Audit, Advisory.
    """
    __tablename__ = "client_work_reviews"
    
    id = Column(Integer, primary_key=True, index=True)
    engagement_id = Column(String, ForeignKey("engagements.id"), nullable=False, index=True)
    client_id = Column(Integer, ForeignKey("clients.id"), nullable=False, index=True)
    
    # Review identification
    review_code = Column(String, unique=True, index=True, nullable=False)  # e.g., ENG-2025-001-ACCT-REV
    service_category = Column(String, nullable=False, index=True)  # ACCOUNTING, HR_SERVICES, TAX, AUDIT, ADVISORY
    
    # Review scope and timeline
    review_period_start = Column(Date, nullable=False)  # Start date of work being reviewed
    review_period_end = Column(Date, nullable=False)  # End date of work being reviewed
    
    # Overall satisfaction
    overall_satisfaction = Column(Integer, nullable=True)  # 1-5 rating scale
    
    # Qualitative feedback
    general_comments = Column(Text, nullable=True)  # General comments on work done
    strengths = Column(Text, nullable=True)  # What was done well
    areas_for_improvement = Column(Text, nullable=True)  # Areas needing improvement
    
    # Issues and concerns
    has_concerns = Column(Boolean, default=False, index=True)
    concerns_description = Column(Text, nullable=True)  # Detailed concerns if any
    
    # Review status
    review_status = Column(String, default="OPEN", index=True)  # OPEN, UNDER_REVIEW, SUBMITTED, CLOSED
    submitted_at = Column(DateTime, nullable=True)
    submitted_by_user_id = Column(Integer, ForeignKey("users.id"), nullable=True)
    closed_at = Column(DateTime, nullable=True)
    
    # Metadata
    created_at = Column(DateTime, default=func.now(), nullable=False, index=True)
    created_by_user_id = Column(Integer, ForeignKey("users.id"), nullable=False)
    updated_at = Column(DateTime, nullable=True)
    updated_by_user_id = Column(Integer, ForeignKey("users.id"), nullable=True)
    
    # Tracking
    comment_count = Column(Integer, default=0)
    response_count = Column(Integer, default=0)
    
    # Relationships
    engagement = relationship("Engagement")
    client = relationship("Client")
    created_by = relationship("User", foreign_keys=[created_by_user_id])
    submitted_by = relationship("User", foreign_keys=[submitted_by_user_id])
    updated_by = relationship("User", foreign_keys=[updated_by_user_id])


class ClientReviewComment(Base):
    """
    A specific comment or suggestion from the client on work done.
    Comments can be addressed to specific roles or team members.
    Allows detailed feedback on particular work items or processes.
    """
    __tablename__ = "client_review_comments"
    
    id = Column(Integer, primary_key=True, index=True)
    review_id = Column(Integer, ForeignKey("client_work_reviews.id"), nullable=False, index=True)
    engagement_id = Column(String, ForeignKey("engagements.id"), nullable=False, index=True)
    client_id = Column(Integer, ForeignKey("clients.id"), nullable=False, index=True)
    
    # Comment details
    service_category = Column(String, nullable=False, index=True)  # ACCOUNTING, HR_SERVICES, etc.
    work_item_description = Column(String, nullable=False)  # What work item is being commented on
    comment_text = Column(Text, nullable=False)  # The actual comment
    
    # Addressing
    addressed_to = Column(String, nullable=True)  # Role, team member name, or department
    addressed_to_user_id = Column(Integer, ForeignKey("users.id"), nullable=True)  # If specific person known
    
    # Priority and tracking
    priority = Column(String, default="NORMAL", index=True)  # LOW, NORMAL, HIGH, CRITICAL
    status = Column(String, default="PENDING", index=True)  # PENDING, ACKNOWLEDGED, IN_PROGRESS, RESOLVED, REJECTED
    
    # Attachments
    attachment_url = Column(String, nullable=True)  # If comment includes attachment
    
    # Submission
    created_at = Column(DateTime, default=func.now(), nullable=False, index=True)
    reviewed_by_user_id = Column(Integer, ForeignKey("users.id"), nullable=False)
    updated_at = Column(DateTime, nullable=True)
    
    # Relationships
    review = relationship("ClientWorkReview")
    engagement = relationship("Engagement")
    client = relationship("Client")
    addressed_to_user = relationship("User", foreign_keys=[addressed_to_user_id])
    reviewed_by = relationship("User", foreign_keys=[reviewed_by_user_id])


class ClientReviewCommentResponse(Base):
    """
    Team's response to a client review comment.
    Documents actions taken, clarifications provided, or modifications made.
    """
    __tablename__ = "client_review_comment_responses"
    
    id = Column(Integer, primary_key=True, index=True)
    comment_id = Column(Integer, ForeignKey("client_review_comments.id"), nullable=False, index=True)
    review_id = Column(Integer, ForeignKey("client_work_reviews.id"), nullable=False, index=True)
    engagement_id = Column(String, ForeignKey("engagements.id"), nullable=False, index=True)
    client_id = Column(Integer, ForeignKey("clients.id"), nullable=False, index=True)
    
    # Response details
    response_text = Column(Text, nullable=False)  # Team's response
    action_taken = Column(String, nullable=False, index=True)  # ACCEPTED, CLARIFIED, MODIFIED, DECLINED, NEEDS_DISCUSSION
    modifications_made = Column(Text, nullable=True)  # Description of changes made
    
    # Requires follow-up
    requires_follow_up = Column(Boolean, default=False, index=True)
    follow_up_date = Column(DateTime, nullable=True)  # Scheduled follow-up date
    follow_up_completed = Column(Boolean, default=False)
    follow_up_notes = Column(Text, nullable=True)
    
    # Submission
    created_at = Column(DateTime, default=func.now(), nullable=False, index=True)
    responded_by_user_id = Column(Integer, ForeignKey("users.id"), nullable=False)
    updated_at = Column(DateTime, nullable=True)
    updated_by_user_id = Column(Integer, ForeignKey("users.id"), nullable=True)
    
    # Relationships
    comment = relationship("ClientReviewComment")
    review = relationship("ClientWorkReview")
    engagement = relationship("Engagement")
    client = relationship("Client")
    responded_by = relationship("User", foreign_keys=[responded_by_user_id])
    updated_by = relationship("User", foreign_keys=[updated_by_user_id])


# ==================================================================================
# TENDER APPLICATION MODULE - Tender Tracking & Cost Management
# ==================================================================================

class TenderApplication(Base):
    """
    Main tender application record.
    Tracks all tenders submitted by the firm with outcomes and costs.
    """
    __tablename__ = "tender_applications"
    
    id = Column(Integer, primary_key=True, index=True)
    tender_code = Column(String, unique=True, index=True, nullable=False)  # Auto-generated: T2025-001, T2025-002, etc.
    tender_name = Column(String, nullable=False, index=True)  # Name of the tender/RFP
    client_id = Column(Integer, ForeignKey("clients.id"), nullable=True)  # If tender is for existing client
    
    # Tender Details
    tender_description = Column(Text, nullable=True)  # Brief description of what's being tendered
    tender_category = Column(String, nullable=False, index=True)  # AUDIT, TAX, HR_SERVICES, ACCOUNTING, ADVISORY, OTHER
    tender_source = Column(String, nullable=True)  # e.g., Government, Private Company, Tender Portal
    tender_issued_date = Column(Date, nullable=True)  # Date tender was issued/published
    tender_deadline = Column(Date, nullable=False)  # Submission deadline
    
    # Preparation & Submission
    prepared_by_user_id = Column(Integer, ForeignKey("users.id"), nullable=False)  # Who prepared the tender
    submission_date = Column(Date, nullable=False)  # Date tender was submitted
    submitted_by_user_id = Column(Integer, ForeignKey("users.id"), nullable=True)  # Who submitted
    
    # Outcome
    outcome = Column(String, default="PENDING", index=True)  # PENDING, WON, LOST, WITHDRAWN, REJECTED, SHORTLISTED
    outcome_date = Column(Date, nullable=True)  # Date outcome was known
    outcome_notes = Column(Text, nullable=True)  # Notes about the outcome
    engagement_id = Column(String, ForeignKey("engagements.id"), nullable=True)  # If tender won, link to engagement created
    
    # Status tracking
    status = Column(String, default="DRAFT", index=True)  # DRAFT, SUBMITTED, CLOSED
    closure_date = Column(DateTime, nullable=True)  # When tender was closed
    closure_notes = Column(Text, nullable=True)  # Closure notes
    
    # Timestamps
    created_at = Column(DateTime, default=func.now(), nullable=False, index=True)
    created_by_user_id = Column(Integer, ForeignKey("users.id"), nullable=False)
    updated_at = Column(DateTime, nullable=True)
    updated_by_user_id = Column(Integer, ForeignKey("users.id"), nullable=True)
    
    # Total tracked costs (denormalized for quick access)
    total_tender_costs = Column(Float, default=0.0)  # Sum of all costs
    
    # Relationships
    client = relationship("Client")
    prepared_by = relationship("User", foreign_keys=[prepared_by_user_id])
    submitted_by = relationship("User", foreign_keys=[submitted_by_user_id])
    created_by = relationship("User", foreign_keys=[created_by_user_id])
    updated_by = relationship("User", foreign_keys=[updated_by_user_id])
    engagement = relationship("Engagement")
    costs = relationship("TenderCost", back_populates="tender", cascade="all, delete-orphan")
    documents = relationship("TenderDocument", back_populates="tender", cascade="all, delete-orphan")
    team_members = relationship("TenderTeamMember", back_populates="tender", cascade="all, delete-orphan")


class TenderCost(Base):
    """
    Record all costs associated with tender solicitation and facilitation.
    Linked with cash payments and payment vouchers.
    """
    __tablename__ = "tender_costs"
    
    id = Column(Integer, primary_key=True, index=True)
    tender_id = Column(Integer, ForeignKey("tender_applications.id"), nullable=False, index=True)
    
    # Cost Details
    cost_description = Column(String, nullable=False)  # e.g., "Travel costs", "Printing", "Consultancy fees"
    cost_category = Column(String, nullable=False, index=True)  # TRAVEL, PRINTING, CONSULTATION, ADVERTISING, SOFTWARE, LEGAL, OTHER
    amount = Column(Float, nullable=False)  # Cost amount
    currency = Column(String, default="KES")  # Currency code
    
    # Linked to Payment System
    payment_voucher_number = Column(String, nullable=True, index=True)  # Link to PV number (can be partial - split across multiple PVs)
    cash_receipt_number = Column(String, nullable=True, index=True)  # If paid by receipt
    petty_cash_pv_number = Column(String, nullable=True, index=True)  # If paid from petty cash
    
    # Payment Status
    is_paid = Column(Boolean, default=False, index=True)  # Whether cost has been paid
    payment_date = Column(Date, nullable=True)  # Date cost was paid
    payment_method = Column(String, nullable=True)  # BANK_TRANSFER, CASH, CHEQUE, MPESA, etc.
    
    # Supplier/Vendor
    supplier_name = Column(String, nullable=True)  # If applicable
    vendor_invoice_number = Column(String, nullable=True)  # Vendor's invoice number
    
    # Documentation
    receipt_file_path = Column(String, nullable=True)  # Path to receipt/invoice document
    notes = Column(Text, nullable=True)
    
    # Timestamps
    cost_date = Column(Date, nullable=False)  # When cost was incurred
    recorded_date = Column(DateTime, default=func.now(), nullable=False)
    recorded_by_user_id = Column(Integer, ForeignKey("users.id"), nullable=False)
    
    # Relationships
    tender = relationship("TenderApplication", back_populates="costs")
    recorded_by = relationship("User", foreign_keys=[recorded_by_user_id])


class TenderDocument(Base):
    """
    Documents associated with tender applications (RFP, proposal, submission, etc.)
    """
    __tablename__ = "tender_documents"
    
    id = Column(Integer, primary_key=True, index=True)
    tender_id = Column(Integer, ForeignKey("tender_applications.id"), nullable=False, index=True)
    
    # Document details
    document_name = Column(String, nullable=False)  # e.g., "RFP Document", "Our Proposal", "Technical Submission"
    document_type = Column(String, nullable=False, index=True)  # RFP, PROPOSAL, SUBMISSION, CREDENTIALS, FINANCIAL, OTHER
    file_path = Column(String, nullable=False)  # Path to document
    file_size = Column(Integer, nullable=True)  # File size in bytes
    
    # Document status
    is_required = Column(Boolean, default=False)  # Whether document is required by tender
    submission_status = Column(String, nullable=True)  # UPLOADED, SUBMITTED, REJECTED, ACCEPTED
    
    # Timestamps
    uploaded_date = Column(DateTime, default=func.now(), nullable=False)
    uploaded_by_user_id = Column(Integer, ForeignKey("users.id"), nullable=False)
    submitted_date = Column(DateTime, nullable=True)
    
    # Relationships
    tender = relationship("TenderApplication", back_populates="documents")
    uploaded_by = relationship("User", foreign_keys=[uploaded_by_user_id])


class TenderTeamMember(Base):
    """
    Team members assigned to work on tender preparation and submission.
    """
    __tablename__ = "tender_team_members"
    
    id = Column(Integer, primary_key=True, index=True)
    tender_id = Column(Integer, ForeignKey("tender_applications.id"), nullable=False, index=True)
    user_id = Column(Integer, ForeignKey("users.id"), nullable=False, index=True)
    
    # Role and Responsibilities
    role = Column(String, nullable=False, index=True)  # LEAD, PROPOSAL_WRITER, TECHNICAL, FINANCIAL, REVIEWER, OTHER
    responsibilities = Column(Text, nullable=True)  # What they're responsible for
    
    # Assignment dates
    assigned_date = Column(DateTime, default=func.now(), nullable=False)
    assigned_by_user_id = Column(Integer, ForeignKey("users.id"), nullable=False)
    
    # Timestamps
    created_at = Column(DateTime, default=func.now(), nullable=False)
    
    # Relationships
    tender = relationship("TenderApplication", back_populates="team_members")
    user = relationship("User", foreign_keys=[user_id])
    assigned_by = relationship("User", foreign_keys=[assigned_by_user_id])


class DocumentDispatch(Base):
    """
    Records all documents dispatched outside the office.
    Tracks date, destination, and who prepared/received the documents.
    """
    __tablename__ = "document_dispatches"
    
    id = Column(Integer, primary_key=True, index=True)
    client_id = Column(Integer, ForeignKey("clients.id"), nullable=False, index=True)
    engagement_id = Column(String, ForeignKey("engagements.id"), nullable=True, index=True)
    
    # Dispatch Details
    dispatch_date = Column(DateTime, default=func.now(), nullable=False, index=True)
    document_name = Column(String, nullable=False)  # Name/description of document
    document_type = Column(String, nullable=False, index=True)  # TENDER, REPORT, PROPOSAL, CONTRACT, COMPLIANCE, SUPPORT, OTHER
    
    # Dispatch Information
    dispatch_destination = Column(String, nullable=False)  # Where document is going (client office, ministry, etc.)
    dispatch_method = Column(String, nullable=False, index=True)  # HAND_DELIVERY, COURIER, EMAIL, EMAIL_WITH_RECEIPT, POSTAL, OTHER
    tracking_number = Column(String, nullable=True)  # For courier/postal tracking
    
    # People Involved
    prepared_by_user_id = Column(Integer, ForeignKey("users.id"), nullable=False, index=True)
    dispatched_by_user_id = Column(Integer, ForeignKey("users.id"), nullable=False, index=True)
    recipient_name = Column(String, nullable=True)  # Name of person receiving (if known at dispatch time)
    recipient_contact = Column(String, nullable=True)  # Email/phone of recipient
    
    # Status Tracking
    status = Column(String, default="DISPATCHED", index=True)  # DISPATCHED, IN_TRANSIT, RECEIVED, RETURNED, LOST
    expected_receipt_date = Column(DateTime, nullable=True)
    actual_receipt_date = Column(DateTime, nullable=True)  # Recorded when receipt is confirmed
    
    # Receipt Confirmation
    received_by_user_id = Column(Integer, ForeignKey("users.id"), nullable=True, index=True)  # Officer in charge who received it
    receipt_confirmation_date = Column(DateTime, nullable=True)
    receipt_notes = Column(Text, nullable=True)  # Notes on receipt condition, any issues, etc.
    
    # Document Details
    document_description = Column(Text, nullable=True)  # Detailed description of what's in the document
    reference_number = Column(String, nullable=True, index=True)  # Document reference number
    quantity = Column(Integer, default=1)  # How many copies dispatched
    
    # Timestamps
    created_at = Column(DateTime, default=func.now(), nullable=False)
    updated_at = Column(DateTime, nullable=True)
    updated_by_user_id = Column(Integer, ForeignKey("users.id"), nullable=True)
    
    # Relationships
    client = relationship("Client")
    engagement = relationship("Engagement")
    prepared_by = relationship("User", foreign_keys=[prepared_by_user_id])
    dispatched_by = relationship("User", foreign_keys=[dispatched_by_user_id])
    received_by = relationship("User", foreign_keys=[received_by_user_id])
    updated_by = relationship("User", foreign_keys=[updated_by_user_id])


class DocumentReceipt(Base):
    """
    Records all documents received by officers in charge.
    Tracks receipt details and links to dispatch records.
    """
    __tablename__ = "document_receipts"
    
    id = Column(Integer, primary_key=True, index=True)
    client_id = Column(Integer, ForeignKey("clients.id"), nullable=False, index=True)
    engagement_id = Column(String, ForeignKey("engagements.id"), nullable=True, index=True)
    dispatch_id = Column(Integer, ForeignKey("document_dispatches.id"), nullable=True, index=True)
    
    # Receipt Details
    receipt_date = Column(DateTime, default=func.now(), nullable=False, index=True)
    document_name = Column(String, nullable=False)  # Name/description of document received
    document_type = Column(String, nullable=False, index=True)  # TENDER, REPORT, PROPOSAL, CONTRACT, COMPLIANCE, SUPPORT, OTHER
    
    # Receipt Information
    received_from = Column(String, nullable=False)  # Where document came from (client, external party, office, etc.)
    receipt_method = Column(String, nullable=False, index=True)  # HAND_DELIVERY, COURIER, EMAIL, POSTAL, OTHER
    tracking_number = Column(String, nullable=True)  # Courier/postal tracking if applicable
    
    # People Involved
    received_by_user_id = Column(Integer, ForeignKey("users.id"), nullable=False, index=True)  # Officer in charge
    sender_name = Column(String, nullable=False)  # Name of person who sent the document
    sender_contact = Column(String, nullable=True)  # Email/phone of sender
    
    # Document Details
    document_description = Column(Text, nullable=True)  # Detailed description of received document
    reference_number = Column(String, nullable=True, index=True)  # Document reference number
    quantity_received = Column(Integer, default=1)  # How many copies/items received
    document_condition = Column(String, nullable=True)  # EXCELLENT, GOOD, FAIR, DAMAGED, INCOMPLETE
    
    # Receipt Status & Notes
    receipt_status = Column(String, default="RECEIVED", index=True)  # RECEIVED, FILED, PROCESSED, ARCHIVED
    receipt_notes = Column(Text, nullable=True)  # Notes on receipt (any missing items, damages, special handling)
    action_required = Column(Boolean, default=False)  # Whether action is required on this document
    action_notes = Column(Text, nullable=True)  # What action needs to be taken
    
    # Filing Information
    filing_location = Column(String, nullable=True)  # Where document is filed
    archived_date = Column(DateTime, nullable=True)  # When archived
    
    # Timestamps
    created_at = Column(DateTime, default=func.now(), nullable=False)
    updated_at = Column(DateTime, nullable=True)
    updated_by_user_id = Column(Integer, ForeignKey("users.id"), nullable=True)
    
    # Relationships
    client = relationship("Client")
    engagement = relationship("Engagement")
    dispatch = relationship("DocumentDispatch")
    received_by = relationship("User", foreign_keys=[received_by_user_id])
    updated_by = relationship("User", foreign_keys=[updated_by_user_id])


class DispatchTracking(Base):
    """
    Mobile app tracking for staff confirming secure dispatch of documents.
    Allows staff to click "Securely Dispatched" and track document status.
    """
    __tablename__ = "dispatch_tracking"
    
    id = Column(Integer, primary_key=True, index=True)
    dispatch_id = Column(Integer, ForeignKey("document_dispatches.id"), nullable=False, index=True)
    client_id = Column(Integer, ForeignKey("clients.id"), nullable=False, index=True)
    
    # Tracking Status
    status = Column(String, default="PENDING_CONFIRMATION", index=True)  # PENDING_CONFIRMATION, SECURELY_DISPATCHED, IN_TRANSIT, DELIVERY_CONFIRMED, FAILED
    
    # Staff Confirmation
    staff_user_id = Column(Integer, ForeignKey("users.id"), nullable=False, index=True)  # Staff member confirming dispatch
    confirmation_date = Column(DateTime, nullable=True)  # When staff confirmed secure dispatch
    confirmation_notes = Column(Text, nullable=True)  # Any special handling notes
    
    # Device Information
    device_location = Column(String, nullable=True)  # GPS location where dispatch was confirmed
    device_timestamp = Column(DateTime, nullable=True)  # Mobile device timestamp
    
    # Expected Delivery
    expected_delivery_date = Column(DateTime, nullable=True)
    expected_delivery_time_window = Column(String, nullable=True)  # e.g., "9:00 AM - 5:00 PM"
    
    # Tracking Status Updates (auto-posted from delivery partners)
    last_update = Column(DateTime, nullable=True)  # Last status update from delivery partner
    last_update_message = Column(Text, nullable=True)  # Latest message from delivery partner
    
    # Timestamps
    created_at = Column(DateTime, default=func.now(), nullable=False)
    updated_at = Column(DateTime, nullable=True)
    
    # Relationships
    dispatch = relationship("DocumentDispatch")
    client = relationship("Client")
    staff_user = relationship("User", foreign_keys=[staff_user_id])


class DeliveryReceipt(Base):
    """
    Automatic delivery receipts from delivery partners.
    Posted automatically to the tracking system with delivery status updates.
    """
    __tablename__ = "delivery_receipts"
    
    id = Column(Integer, primary_key=True, index=True)
    dispatch_id = Column(Integer, ForeignKey("document_dispatches.id"), nullable=False, index=True)
    tracking_id = Column(Integer, ForeignKey("dispatch_tracking.id"), nullable=False, index=True)
    client_id = Column(Integer, ForeignKey("clients.id"), nullable=False, index=True)
    
    # Receipt Information
    receipt_type = Column(String, nullable=False, index=True)  # PICKUP, IN_TRANSIT, OUT_FOR_DELIVERY, DELIVERED, FAILED, EXCEPTION
    receipt_timestamp = Column(DateTime, default=func.now(), nullable=False, index=True)
    
    # Status Details
    location = Column(String, nullable=True)  # Current location/hub
    message = Column(Text, nullable=False)  # Status message (e.g., "Package picked up", "Out for delivery")
    recipient_name = Column(String, nullable=True)  # Who received it
    signature_required = Column(Boolean, default=False)
    signed_by = Column(String, nullable=True)  # Who signed for delivery
    
    # Exception/Issue Tracking
    is_exception = Column(Boolean, default=False)  # Whether this is an exception/problem
    exception_reason = Column(String, nullable=True)  # Why exception occurred
    exception_details = Column(Text, nullable=True)  # Detailed information about the exception
    
    # Photo/Evidence (if available)
    photo_url = Column(String, nullable=True)  # Photo of delivery/exception
    evidence_notes = Column(Text, nullable=True)  # Additional evidence/details
    
    # Timestamps
    created_at = Column(DateTime, default=func.now(), nullable=False)
    
    # Relationships
    dispatch = relationship("DocumentDispatch")
    tracking = relationship("DispatchTracking")
    client = relationship("Client")


class DispatchComment(Base):
    """
    Follow-up comments and department notifications.
    Allows teams to post updates, expectations, and requirements for document handling.
    """
    __tablename__ = "dispatch_comments"
    
    id = Column(Integer, primary_key=True, index=True)
    dispatch_id = Column(Integer, ForeignKey("document_dispatches.id"), nullable=False, index=True)
    tracking_id = Column(Integer, ForeignKey("dispatch_tracking.id"), nullable=False, index=True)
    client_id = Column(Integer, ForeignKey("clients.id"), nullable=False, index=True)
    
    # Comment Content
    comment_type = Column(String, index=True)  # EXPECTATION, REQUIREMENT, UPDATE, ALERT, INSTRUCTION, STATUS
    comment_text = Column(Text, nullable=False)  # The actual comment
    
    # People Involved
    posted_by_user_id = Column(Integer, ForeignKey("users.id"), nullable=False, index=True)  # Who posted the comment
    addressed_to_department = Column(String, nullable=True)  # Department this is addressed to (e.g., "Receiving Department")
    addressed_to_user_id = Column(Integer, ForeignKey("users.id"), nullable=True)  # Specific user if applicable
    
    # Visibility & Status
    visibility = Column(String, default="INTERNAL")  # INTERNAL, EXTERNAL (visible to recipient), PUBLIC
    priority = Column(String, default="NORMAL")  # LOW, NORMAL, HIGH, URGENT
    is_action_item = Column(Boolean, default=False)  # Whether this requires action
    action_due_date = Column(DateTime, nullable=True)  # When action should be completed
    
    # Acknowledgement
    acknowledged_by_user_id = Column(Integer, ForeignKey("users.id"), nullable=True)  # Who acknowledged
    acknowledged_date = Column(DateTime, nullable=True)  # When acknowledged
    acknowledgement_notes = Column(Text, nullable=True)  # Response/acknowledgement notes
    
    # Attachment Support
    attachment_url = Column(String, nullable=True)  # URL to attached file/image
    attachment_type = Column(String, nullable=True)  # Type of attachment (DOCUMENT, IMAGE, INSTRUCTION)
    
    # Timestamps
    created_at = Column(DateTime, default=func.now(), nullable=False)
    updated_at = Column(DateTime, nullable=True)
    resolved_date = Column(DateTime, nullable=True)  # When action item was resolved
    
    # Relationships
    dispatch = relationship("DocumentDispatch")
    tracking = relationship("DispatchTracking")
    client = relationship("Client")
    posted_by = relationship("User", foreign_keys=[posted_by_user_id])
    addressed_to_user = relationship("User", foreign_keys=[addressed_to_user_id])
    acknowledged_by = relationship("User", foreign_keys=[acknowledged_by_user_id])


class DocumentScan(Base):
    """
    Records scanned documents from office receipt.
    Each received document is scanned and shared with team members.
    Initiates office management tracking.
    """
    __tablename__ = "document_scans"
    
    id = Column(Integer, primary_key=True, index=True)
    receipt_id = Column(Integer, ForeignKey("document_receipts.id"), nullable=False, index=True)
    client_id = Column(Integer, ForeignKey("clients.id"), nullable=False, index=True)
    engagement_id = Column(String, ForeignKey("engagements.id"), nullable=True, index=True)
    
    # Scan Information
    scan_date = Column(DateTime, default=func.now(), nullable=False, index=True)
    scanned_by_user_id = Column(Integer, ForeignKey("users.id"), nullable=False, index=True)  # Who scanned the document
    
    # Document Details (from receipt)
    document_name = Column(String, nullable=False)
    document_type = Column(String, nullable=False, index=True)
    document_description = Column(Text, nullable=True)
    
    # Scan Details
    scan_quality = Column(String, default="GOOD")  # EXCELLENT, GOOD, FAIR, POOR
    page_count = Column(Integer, default=1)  # Number of pages scanned
    file_size_mb = Column(Float, nullable=True)  # Size in MB
    scan_file_url = Column(String, nullable=True)  # URL/path to scanned file
    thumbnail_url = Column(String, nullable=True)  # Thumbnail for preview
    
    # Metadata
    ocr_enabled = Column(Boolean, default=False)  # Whether OCR was applied
    metadata_extracted = Column(Boolean, default=False)  # Whether metadata extracted
    extracted_text = Column(Text, nullable=True)  # Extracted text from OCR
    
    # Office Management
    status = Column(String, default="SCANNED")  # SCANNED, SHARED, ACKNOWLEDGED, IN_PROGRESS, COMPLETED
    scanning_notes = Column(Text, nullable=True)  # Notes during scanning
    
    # Timestamps
    created_at = Column(DateTime, default=func.now(), nullable=False)
    updated_at = Column(DateTime, nullable=True)
    
    # Relationships
    receipt = relationship("DocumentReceipt")
    client = relationship("Client")
    engagement = relationship("Engagement")
    scanned_by = relationship("User", foreign_keys=[scanned_by_user_id])


class DocumentShare(Base):
    """
    Sharing of scanned documents with team members.
    Tracks who document was shared with and expected response time.
    Starting point for office management module.
    """
    __tablename__ = "document_shares"
    
    id = Column(Integer, primary_key=True, index=True)
    scan_id = Column(Integer, ForeignKey("document_scans.id"), nullable=False, index=True)
    receipt_id = Column(Integer, ForeignKey("document_receipts.id"), nullable=False, index=True)
    client_id = Column(Integer, ForeignKey("clients.id"), nullable=False, index=True)
    engagement_id = Column(String, ForeignKey("engagements.id"), nullable=True, index=True)
    
    # Sharing Information
    shared_date = Column(DateTime, default=func.now(), nullable=False, index=True)
    shared_by_user_id = Column(Integer, ForeignKey("users.id"), nullable=False, index=True)  # Who shared it
    shared_with_user_id = Column(Integer, ForeignKey("users.id"), nullable=False, index=True)  # Team member receiving it
    
    # Document Details
    document_name = Column(String, nullable=False)
    document_type = Column(String, nullable=False, index=True)
    client_name = Column(String, nullable=False)  # Client name for quick reference
    engagement_code = Column(String, nullable=True, index=True)  # Engagement code for tracking
    
    # Response Expectations
    expected_response_date = Column(DateTime, nullable=True)  # When response expected
    expected_response_time_hours = Column(Integer, nullable=True)  # Hours until response due
    task_description = Column(Text, nullable=True)  # What needs to be done with document
    task_priority = Column(String, default="NORMAL")  # LOW, NORMAL, HIGH, URGENT
    task_category = Column(String, nullable=True)  # REVIEW, APPROVAL, ACTION, INFORMATION, OTHER
    
    # Office Management Status
    status = Column(String, default="SHARED")  # SHARED, ACKNOWLEDGED, IN_PROGRESS, COMPLETED, OVERDUE, ESCALATED
    acknowledgement_date = Column(DateTime, nullable=True)  # When recipient acknowledged
    acknowledgement_notes = Column(Text, nullable=True)  # Recipient's acknowledgement message
    
    # Response Tracking
    response_date = Column(DateTime, nullable=True)  # When response received
    response_status = Column(String, nullable=True)  # PENDING, RECEIVED, LATE, NOT_REQUIRED
    response_notes = Column(Text, nullable=True)  # Response details
    
    # AI Tracking & Reminders
    ai_reminder_count = Column(Integer, default=0)  # Number of reminders sent
    last_reminder_date = Column(DateTime, nullable=True)  # Last reminder sent
    ai_escalation_triggered = Column(Boolean, default=False)  # Whether escalation triggered
    ai_escalation_date = Column(DateTime, nullable=True)  # When escalation triggered
    ai_notes = Column(Text, nullable=True)  # AI analysis and notes
    
    # Completion
    completion_date = Column(DateTime, nullable=True)  # When marked complete
    completion_notes = Column(Text, nullable=True)  # Completion details
    time_to_response_hours = Column(Float, nullable=True)  # Actual hours taken
    response_was_late = Column(Boolean, default=False)  # Whether response was late
    
    # Timestamps
    created_at = Column(DateTime, default=func.now(), nullable=False)
    updated_at = Column(DateTime, nullable=True)
    updated_by_user_id = Column(Integer, ForeignKey("users.id"), nullable=True)
    
    # Relationships
    scan = relationship("DocumentScan")
    receipt = relationship("DocumentReceipt")
    client = relationship("Client")
    engagement = relationship("Engagement")
    shared_by = relationship("User", foreign_keys=[shared_by_user_id])
    shared_with = relationship("User", foreign_keys=[shared_with_user_id])
    updated_by = relationship("User", foreign_keys=[updated_by_user_id])


class OfficeManagementTask(Base):
    """
    Office management tasks tracking all daily operations.
    AI-powered tracking of task completion and reminders.
    Foundation for office management module.
    """
    __tablename__ = "office_management_tasks"
    
    id = Column(Integer, primary_key=True, index=True)
    share_id = Column(Integer, ForeignKey("document_shares.id"), nullable=True, index=True)  # Links to document share
    client_id = Column(Integer, ForeignKey("clients.id"), nullable=True, index=True)
    engagement_id = Column(String, ForeignKey("engagements.id"), nullable=True, index=True)
    
    # Task Information
    task_date = Column(DateTime, default=func.now(), nullable=False, index=True)
    task_code = Column(String, unique=True, index=True)  # Unique task code (e.g., TASK-2025-00001)
    task_type = Column(String, nullable=False, index=True)  # DOCUMENT_REVIEW, DOCUMENT_APPROVAL, DOCUMENT_ACTION, FOLLOW_UP, OTHER
    task_title = Column(String, nullable=False)  # Brief description
    task_description = Column(Text, nullable=True)  # Detailed description
    
    # Assignment
    assigned_to_user_id = Column(Integer, ForeignKey("users.id"), nullable=False, index=True)
    assigned_by_user_id = Column(Integer, ForeignKey("users.id"), nullable=False, index=True)
    assignment_date = Column(DateTime, default=func.now(), nullable=False)
    
    # Schedule
    start_date = Column(DateTime, nullable=True)
    due_date = Column(DateTime, nullable=True)  # Task deadline
    estimated_hours = Column(Float, nullable=True)  # Estimated time to complete
    
    # Priority & Urgency
    priority = Column(String, default="NORMAL")  # LOW, NORMAL, HIGH, URGENT, CRITICAL
    is_urgent = Column(Boolean, default=False)
    urgency_reason = Column(Text, nullable=True)
    
    # Status Tracking
    status = Column(String, default="ASSIGNED")  # ASSIGNED, ACKNOWLEDGED, IN_PROGRESS, COMPLETED, OVERDUE, ESCALATED, CANCELLED
    status_last_changed = Column(DateTime, nullable=True)
    
    # Progress Tracking
    progress_percentage = Column(Integer, default=0)  # 0-100%
    progress_notes = Column(Text, nullable=True)
    
    # AI Tracking
    ai_status_check_count = Column(Integer, default=0)  # How many times AI checked status
    last_ai_check = Column(DateTime, nullable=True)  # Last time AI checked
    ai_prediction_late = Column(Boolean, default=False)  # AI predicts late completion
    ai_recommendation = Column(Text, nullable=True)  # AI recommendations
    
    # Reminders & Escalation
    reminder_count = Column(Integer, default=0)
    last_reminder_date = Column(DateTime, nullable=True)
    escalation_triggered = Column(Boolean, default=False)
    escalation_level = Column(Integer, default=0)  # 0=none, 1=reminder, 2=manager alert, 3=escalation
    escalated_to_user_id = Column(Integer, ForeignKey("users.id"), nullable=True)  # Who escalated to
    escalation_date = Column(DateTime, nullable=True)
    escalation_notes = Column(Text, nullable=True)
    
    # Completion
    completion_date = Column(DateTime, nullable=True)
    completion_notes = Column(Text, nullable=True)
    actual_hours = Column(Float, nullable=True)  # Actual time spent
    completion_status = Column(String, nullable=True)  # COMPLETED, COMPLETED_LATE, NOT_COMPLETED, REASSIGNED
    
    # Tags & Categories
    tags = Column(String, nullable=True)  # Comma-separated tags for filtering
    department = Column(String, nullable=True)  # Department responsible
    
    # Timestamps
    created_at = Column(DateTime, default=func.now(), nullable=False)
    updated_at = Column(DateTime, nullable=True)
    
    # Relationships
    share = relationship("DocumentShare")
    client = relationship("Client")
    engagement = relationship("Engagement")
    assigned_to = relationship("User", foreign_keys=[assigned_to_user_id])
    assigned_by = relationship("User", foreign_keys=[assigned_by_user_id])
    escalated_to = relationship("User", foreign_keys=[escalated_to_user_id])


class AIReminder(Base):
    """
    AI-generated reminders for late or pending tasks.
    Tracks reminders sent and escalation actions.
    """
    __tablename__ = "ai_reminders"
    
    id = Column(Integer, primary_key=True, index=True)
    task_id = Column(Integer, ForeignKey("office_management_tasks.id"), nullable=False, index=True)
    share_id = Column(Integer, ForeignKey("document_shares.id"), nullable=True, index=True)
    
    # Reminder Details
    reminder_date = Column(DateTime, default=func.now(), nullable=False, index=True)
    reminder_type = Column(String, nullable=False)  # FIRST_REMINDER, SECOND_REMINDER, ESCALATION, URGENT_ALERT
    reminder_message = Column(Text, nullable=False)  # Message sent to user
    
    # Target
    sent_to_user_id = Column(Integer, ForeignKey("users.id"), nullable=False, index=True)
    sent_by_ai = Column(Boolean, default=True)  # Generated by AI?
    
    # Escalation Info
    is_escalation = Column(Boolean, default=False)
    escalation_reason = Column(Text, nullable=True)
    escalated_to_user_id = Column(Integer, ForeignKey("users.id"), nullable=True)  # Manager escalated to
    
    # Response
    acknowledged = Column(Boolean, default=False)
    acknowledgement_date = Column(DateTime, nullable=True)
    acknowledgement_notes = Column(Text, nullable=True)
    
    # Impact
    action_taken = Column(Boolean, default=False)  # Did reminder lead to action?
    action_date = Column(DateTime, nullable=True)  # When action taken
    action_notes = Column(Text, nullable=True)
    
    # Timestamps
    created_at = Column(DateTime, default=func.now(), nullable=False)
    
    # Relationships
    task = relationship("OfficeManagementTask")
    share = relationship("DocumentShare")
    sent_to = relationship("User", foreign_keys=[sent_to_user_id])
    escalated_to = relationship("User", foreign_keys=[escalated_to_user_id])


class OfficeOperationMetrics(Base):
    """
    Daily metrics for office operations tracking.
    AI-powered analytics for office efficiency.
    """
    __tablename__ = "office_operation_metrics"
    
    id = Column(Integer, primary_key=True, index=True)
    metric_date = Column(DateTime, default=func.now(), nullable=False, unique=True, index=True)
    
    # Daily Counts
    documents_received_count = Column(Integer, default=0)  # Total documents received
    documents_scanned_count = Column(Integer, default=0)  # Total documents scanned
    documents_shared_count = Column(Integer, default=0)  # Total documents shared
    tasks_created_count = Column(Integer, default=0)  # Tasks created
    tasks_completed_count = Column(Integer, default=0)  # Tasks completed on time
    tasks_overdue_count = Column(Integer, default=0)  # Tasks overdue
    
    # Response Metrics
    avg_response_time_hours = Column(Float, nullable=True)  # Average response time
    on_time_response_percentage = Column(Float, default=0)  # % of on-time responses
    late_response_count = Column(Integer, default=0)  # Number of late responses
    
    # Reminders & Escalations
    reminders_sent_count = Column(Integer, default=0)  # Reminders sent
    escalations_triggered_count = Column(Integer, default=0)  # Escalations
    
    # AI Insights
    ai_insights = Column(Text, nullable=True)  # AI analysis of the day
    bottleneck_areas = Column(Text, nullable=True)  # Areas needing improvement
    high_performers = Column(Text, nullable=True)  # Staff performing well (JSON list)
    needs_attention = Column(Text, nullable=True)  # Items needing attention
    
    # Timestamps
    created_at = Column(DateTime, default=func.now(), nullable=False)
    updated_at = Column(DateTime, nullable=True)


class UserPresence(Base):
    """
    Track user online/away/busy/offline status in real-time.
    Used for chat and calling functionality.
    """
    __tablename__ = "user_presence"
    
    id = Column(Integer, primary_key=True, index=True)
    user_id = Column(Integer, ForeignKey("users.id"), unique=True, nullable=False, index=True)
    
    # Status
    status = Column(String, default="OFFLINE")  # ONLINE, AWAY, BUSY, OFFLINE, DO_NOT_DISTURB
    status_message = Column(String, nullable=True)  # Custom status message
    
    # Timing
    last_activity = Column(DateTime, default=func.now(), nullable=False, index=True)
    last_seen = Column(DateTime, nullable=True)
    came_online_at = Column(DateTime, nullable=True)
    went_offline_at = Column(DateTime, nullable=True)
    
    # Detailed Status
    is_in_call = Column(Boolean, default=False)  # Currently in a call
    is_in_meeting = Column(Boolean, default=False)  # In a meeting
    is_away_reason = Column(String, nullable=True)  # Why away (lunch, meeting, etc.)
    estimated_return = Column(DateTime, nullable=True)  # When expected to return
    
    # Session Info
    session_id = Column(String, nullable=True, index=True)  # Current session ID
    device_type = Column(String, nullable=True)  # desktop, mobile, tablet, web
    ip_address = Column(String, nullable=True)  # Last known IP
    
    # Timestamps
    created_at = Column(DateTime, default=func.now(), nullable=False)
    updated_at = Column(DateTime, default=func.now(), nullable=False)
    
    # Relationships
    user = relationship("User")


class ChatRoom(Base):
    """
    Chat rooms for team conversations.
    Can be group chats or team channels.
    """
    __tablename__ = "chat_rooms"
    
    id = Column(Integer, primary_key=True, index=True)
    room_code = Column(String, unique=True, index=True)  # Unique room identifier (e.g., ROOM-2025-00001)
    
    # Room Info
    room_name = Column(String, nullable=False)  # Room display name
    description = Column(Text, nullable=True)  # Room description/topic
    room_type = Column(String, default="GROUP")  # GROUP, TEAM, DIRECT, PUBLIC, PRIVATE
    is_archived = Column(Boolean, default=False)  # Whether room is archived
    
    # Metadata
    created_by_user_id = Column(Integer, ForeignKey("users.id"), nullable=False, index=True)
    created_date = Column(DateTime, default=func.now(), nullable=False)
    last_message_date = Column(DateTime, nullable=True)  # When last message was sent
    
    # Settings
    allow_document_sharing = Column(Boolean, default=True)
    allow_voice_calls = Column(Boolean, default=True)
    allow_video_calls = Column(Boolean, default=True)
    is_read_only = Column(Boolean, default=False)
    notification_level = Column(String, default="ALL")  # ALL, MENTIONS, NONE
    
    # Access Control
    is_public = Column(Boolean, default=False)
    requires_approval = Column(Boolean, default=False)
    
    # Timestamps
    updated_at = Column(DateTime, default=func.now(), nullable=False)
    deleted_at = Column(DateTime, nullable=True)  # Soft delete
    
    # Relationships
    created_by = relationship("User", foreign_keys=[created_by_user_id])
    messages = relationship("ChatMessage", back_populates="room")
    members = relationship("ChatRoomMember", back_populates="room")


class ChatRoomMember(Base):
    """
    Membership of users in chat rooms.
    Tracks who is in what room and their role.
    """
    __tablename__ = "chat_room_members"
    
    id = Column(Integer, primary_key=True, index=True)
    room_id = Column(Integer, ForeignKey("chat_rooms.id"), nullable=False, index=True)
    user_id = Column(Integer, ForeignKey("users.id"), nullable=False, index=True)
    
    # Role in Room
    member_role = Column(String, default="MEMBER")  # OWNER, ADMIN, MODERATOR, MEMBER
    
    # Membership Status
    joined_date = Column(DateTime, default=func.now(), nullable=False)
    left_date = Column(DateTime, nullable=True)  # When user left
    is_active_member = Column(Boolean, default=True)
    
    # Notifications
    notifications_enabled = Column(Boolean, default=True)
    muted = Column(Boolean, default=False)  # Muted room notifications
    muted_until = Column(DateTime, nullable=True)  # When mute expires
    
    # Read Status
    last_read_message_id = Column(Integer, nullable=True)  # Last message read by member
    last_read_date = Column(DateTime, nullable=True)  # When last read
    unread_count = Column(Integer, default=0)  # Unread message count
    
    # Timestamps
    created_at = Column(DateTime, default=func.now(), nullable=False)
    
    # Relationships
    room = relationship("ChatRoom", back_populates="members")
    user = relationship("User")


class ChatMessage(Base):
    """
    Individual chat messages in rooms.
    Messages are permanent unless explicitly deleted by user.
    """
    __tablename__ = "chat_messages"
    
    id = Column(Integer, primary_key=True, index=True)
    room_id = Column(Integer, ForeignKey("chat_rooms.id"), nullable=False, index=True)
    sent_by_user_id = Column(Integer, ForeignKey("users.id"), nullable=False, index=True)
    
    # Message Content
    message_text = Column(Text, nullable=False)  # Message content
    message_type = Column(String, default="TEXT")  # TEXT, FILE, LINK, MENTION, EMOJI, CODE
    
    # Reactions & Engagement
    reaction_count = Column(Integer, default=0)  # Number of reactions
    reply_count = Column(Integer, default=0)  # Number of replies
    
    # Threading & Replies
    parent_message_id = Column(Integer, ForeignKey("chat_messages.id"), nullable=True)  # Reply to this message
    is_pinned = Column(Boolean, default=False)  # Pinned message in room
    is_forwarded = Column(Boolean, default=False)  # Forwarded message
    
    # Editing
    is_edited = Column(Boolean, default=False)
    edited_date = Column(DateTime, nullable=True)
    edited_count = Column(Integer, default=0)  # Number of times edited
    original_text = Column(Text, nullable=True)  # Original text before edit
    
    # Deletion
    is_deleted = Column(Boolean, default=False)  # Soft delete by user
    deleted_by_user_id = Column(Integer, ForeignKey("users.id"), nullable=True)
    deleted_date = Column(DateTime, nullable=True)
    deletion_reason = Column(String, nullable=True)  # Why deleted
    
    # Attachments
    has_attachments = Column(Boolean, default=False)
    attachment_count = Column(Integer, default=0)
    
    # Mentions & Tags
    mentioned_user_ids = Column(String, nullable=True)  # Comma-separated user IDs mentioned
    mentioned_users_count = Column(Integer, default=0)
    
    # Timestamps
    sent_date = Column(DateTime, default=func.now(), nullable=False, index=True)
    created_at = Column(DateTime, default=func.now(), nullable=False)
    updated_at = Column(DateTime, nullable=True)
    
    # Relationships
    room = relationship("ChatRoom", back_populates="messages")
    sent_by = relationship("User", foreign_keys=[sent_by_user_id])
    deleted_by = relationship("User", foreign_keys=[deleted_by_user_id])
    parent_message = relationship("ChatMessage", foreign_keys=[parent_message_id])


class ChatAttachment(Base):
    """
    Files and documents attached to chat messages.
    Supports all file types for document sharing.
    """
    __tablename__ = "chat_attachments"
    
    id = Column(Integer, primary_key=True, index=True)
    message_id = Column(Integer, ForeignKey("chat_messages.id"), nullable=False, index=True)
    uploaded_by_user_id = Column(Integer, ForeignKey("users.id"), nullable=False, index=True)
    
    # File Information
    file_name = Column(String, nullable=False)
    file_size_mb = Column(Float, nullable=False)
    file_type = Column(String, nullable=False)  # pdf, docx, xlsx, jpg, png, etc.
    file_extension = Column(String, nullable=False)
    mime_type = Column(String, nullable=False)  # application/pdf, image/jpeg, etc.
    
    # File Storage
    file_url = Column(String, nullable=False)  # URL/path to file
    file_hash = Column(String, nullable=True)  # For deduplication
    storage_location = Column(String, nullable=True)  # local, s3, azure, etc.
    
    # Document Classification
    document_type = Column(String, nullable=True)  # Invoice, Contract, Report, etc.
    is_sensitive = Column(Boolean, default=False)  # Contains sensitive data
    
    # Access & Sharing
    download_count = Column(Integer, default=0)
    last_downloaded_by_user_id = Column(Integer, ForeignKey("users.id"), nullable=True)
    last_downloaded_date = Column(DateTime, nullable=True)
    
    # Metadata
    uploaded_date = Column(DateTime, default=func.now(), nullable=False, index=True)
    created_at = Column(DateTime, default=func.now(), nullable=False)
    
    # Relationships
    message = relationship("ChatMessage")
    uploaded_by = relationship("User", foreign_keys=[uploaded_by_user_id])
    last_downloaded_by = relationship("User", foreign_keys=[last_downloaded_by_user_id])


class DirectMessage(Base):
    """
    One-on-one direct messages between users.
    Separate from group chat rooms.
    """
    __tablename__ = "direct_messages"
    
    id = Column(Integer, primary_key=True, index=True)
    from_user_id = Column(Integer, ForeignKey("users.id"), nullable=False, index=True)
    to_user_id = Column(Integer, ForeignKey("users.id"), nullable=False, index=True)
    
    # Message Content
    message_text = Column(Text, nullable=False)
    message_type = Column(String, default="TEXT")  # TEXT, FILE, LINK, EMOJI
    
    # Status
    is_read = Column(Boolean, default=False)
    read_date = Column(DateTime, nullable=True)
    is_deleted_by_sender = Column(Boolean, default=False)
    is_deleted_by_recipient = Column(Boolean, default=False)
    
    # Editing
    is_edited = Column(Boolean, default=False)
    edited_date = Column(DateTime, nullable=True)
    
    # Timestamps
    sent_date = Column(DateTime, default=func.now(), nullable=False, index=True)
    created_at = Column(DateTime, default=func.now(), nullable=False)
    
    # Relationships
    from_user = relationship("User", foreign_keys=[from_user_id])
    to_user = relationship("User", foreign_keys=[to_user_id])


class CallLog(Base):
    """
    Records of all voice and video calls made within the platform.
    Tracks call duration, participants, quality metrics.
    """
    __tablename__ = "call_logs"
    
    id = Column(Integer, primary_key=True, index=True)
    call_code = Column(String, unique=True, index=True)  # Unique call identifier (CALL-2025-00001)
    
    # Call Type
    call_type = Column(String, nullable=False)  # VOICE, VIDEO, CONFERENCE, SCREEN_SHARE
    call_direction = Column(String, nullable=False)  # OUTGOING, INCOMING, INTERNAL
    
    # Participants
    initiated_by_user_id = Column(Integer, ForeignKey("users.id"), nullable=False, index=True)
    initiated_with_user_id = Column(Integer, ForeignKey("users.id"), nullable=False, index=True)  # Who they called
    room_id = Column(Integer, ForeignKey("chat_rooms.id"), nullable=True)  # If group call
    
    # Call Status
    status = Column(String, default="INITIATED")  # INITIATED, RINGING, CONNECTED, COMPLETED, MISSED, REJECTED, FAILED
    
    # Timing
    initiated_date = Column(DateTime, default=func.now(), nullable=False, index=True)
    answered_date = Column(DateTime, nullable=True)  # When call was answered
    ended_date = Column(DateTime, nullable=True)  # When call ended
    duration_seconds = Column(Integer, nullable=True)  # Call duration in seconds
    
    # Quality Metrics
    audio_quality = Column(String, nullable=True)  # EXCELLENT, GOOD, FAIR, POOR, NO_AUDIO
    video_quality = Column(String, nullable=True)  # EXCELLENT, GOOD, FAIR, POOR, NO_VIDEO
    latency_ms = Column(Integer, nullable=True)  # Network latency in milliseconds
    packet_loss_percentage = Column(Float, nullable=True)  # Packet loss %
    
    # Additional Info
    call_notes = Column(Text, nullable=True)
    is_recorded = Column(Boolean, default=False)
    recording_url = Column(String, nullable=True)
    
    # Participants Data (for group/conference)
    participant_count = Column(Integer, default=2)
    participant_ids = Column(String, nullable=True)  # Comma-separated for group calls
    
    # Timestamps
    created_at = Column(DateTime, default=func.now(), nullable=False)
    
    # Relationships
    initiated_by = relationship("User", foreign_keys=[initiated_by_user_id])
    initiated_with = relationship("User", foreign_keys=[initiated_with_user_id])
    room = relationship("ChatRoom")


class ChatReaction(Base):
    """
    Emoji and other reactions to chat messages.
    Track what users reacted to a message.
    """
    __tablename__ = "chat_reactions"
    
    id = Column(Integer, primary_key=True, index=True)
    message_id = Column(Integer, ForeignKey("chat_messages.id"), nullable=False, index=True)
    user_id = Column(Integer, ForeignKey("users.id"), nullable=False, index=True)
    
    # Reaction
    reaction_emoji = Column(String, nullable=False)  # 👍, ❤️, 😂, etc.
    reaction_type = Column(String, default="EMOJI")  # EMOJI, CUSTOM, THUMBS_UP, HEART, etc.
    
    # Timestamps
    created_date = Column(DateTime, default=func.now(), nullable=False, index=True)
    
    # Relationships
    message = relationship("ChatMessage")
    user = relationship("User")


# ===== INVOICE & QUOTATION MODELS =====

class QuotationSequence(Base):
    """
    Tracks quotation number sequence for automatic generation.
    Ensures sequential and unique quotation numbering.
    """
    __tablename__ = "quotation_sequences"
    
    id = Column(Integer, primary_key=True, index=True)
    year = Column(Integer, nullable=False, unique=True)  # Year of quotations
    last_number = Column(Integer, default=0)  # Last sequential number used
    prefix = Column(String, default="QT")  # Quotation prefix (e.g., QT-2025-001)
    
    created_at = Column(DateTime, default=func.now(), nullable=False)
    updated_at = Column(DateTime, default=func.now(), onupdate=func.now(), nullable=False)


class InvoiceSequence(Base):
    """
    Tracks invoice number sequence for automatic generation.
    Ensures sequential and unique invoice numbering.
    """
    __tablename__ = "invoice_sequences"
    
    id = Column(Integer, primary_key=True, index=True)
    year = Column(Integer, nullable=False, unique=True)  # Year of invoices
    last_number = Column(Integer, default=0)  # Last sequential number used
    prefix = Column(String, default="INV")  # Invoice prefix (e.g., INV-2025-001)
    
    created_at = Column(DateTime, default=func.now(), nullable=False)
    updated_at = Column(DateTime, default=func.now(), onupdate=func.now(), nullable=False)


class Quotation(Base):
    """
    Quotation/Quote for services or products.
    Can be converted to invoice, follows approval workflow.
    """
    __tablename__ = "quotations"
    
    # Identification
    id = Column(Integer, primary_key=True, index=True)
    quotation_number = Column(String, unique=True, index=True)  # QT-2025-001
    engagement_id = Column(Integer, ForeignKey("engagements.id"), nullable=False, index=True)
    client_id = Column(Integer, ForeignKey("clients.id"), nullable=False, index=True)
    
    # Creator & Approvals
    created_by_user_id = Column(Integer, ForeignKey("users.id"), nullable=False)
    reviewed_by_user_id = Column(Integer, ForeignKey("users.id"), nullable=True)  # Admin review
    approved_by_user_id = Column(Integer, ForeignKey("users.id"), nullable=True)  # Partner approval
    
    # Amount Details
    subtotal = Column(Float, default=0.0)  # Sum of all line items
    tax_percentage = Column(Float, default=0.0)  # Tax rate (e.g., 15% VAT)
    tax_amount = Column(Float, default=0.0)  # Calculated tax
    discount_percentage = Column(Float, default=0.0)  # Discount percentage
    discount_amount = Column(Float, default=0.0)  # Discount amount
    total_amount = Column(Float, default=0.0)  # Final amount due
    
    # Currency & Terms
    currency = Column(String, default="USD")
    payment_terms = Column(String, default="NET30")  # NET15, NET30, NET45, DUE_ON_RECEIPT
    due_date = Column(Date, nullable=True)
    
    # Description & Notes
    description = Column(Text, nullable=True)  # Service/product description
    terms_and_conditions = Column(Text, nullable=True)
    notes = Column(Text, nullable=True)
    
    # Status & Workflow
    status = Column(String, default="DRAFT")  # DRAFT, SUBMITTED, REVIEWED, APPROVED, SENT, ACCEPTED, REJECTED, CONVERTED_TO_INVOICE, EXPIRED
    submission_date = Column(DateTime, nullable=True)
    review_date = Column(DateTime, nullable=True)
    approval_date = Column(DateTime, nullable=True)
    sent_date = Column(DateTime, nullable=True)
    expiry_date = Column(Date, nullable=True)
    
    # Conversion
    converted_to_invoice_id = Column(Integer, ForeignKey("invoices.id"), nullable=True)
    
    # Timestamps
    created_at = Column(DateTime, default=func.now(), nullable=False, index=True)
    updated_at = Column(DateTime, default=func.now(), onupdate=func.now(), nullable=False)
    
    # Relationships
    engagement = relationship("Engagement", foreign_keys=[engagement_id])
    client = relationship("Client", foreign_keys=[client_id])
    created_by = relationship("User", foreign_keys=[created_by_user_id])
    reviewed_by = relationship("User", foreign_keys=[reviewed_by_user_id])
    approved_by = relationship("User", foreign_keys=[approved_by_user_id])
    line_items = relationship("QuotationLineItem", back_populates="quotation", cascade="all, delete-orphan")
    attachments = relationship("QuotationAttachment", back_populates="quotation", cascade="all, delete-orphan")


class QuotationLineItem(Base):
    """
    Individual line items on a quotation.
    Each item represents a service or product being quoted.
    """
    __tablename__ = "quotation_line_items"
    
    id = Column(Integer, primary_key=True, index=True)
    quotation_id = Column(Integer, ForeignKey("quotations.id"), nullable=False, index=True)
    
    # Item Details
    description = Column(String, nullable=False)  # Service/product name
    quantity = Column(Float, default=1.0)
    unit = Column(String, default="hrs")  # hours, days, units, etc.
    unit_price = Column(Float, nullable=False)  # Price per unit
    line_total = Column(Float, nullable=False)  # quantity * unit_price
    
    # Optional tax treatment
    taxable = Column(Boolean, default=True)
    tax_code = Column(String, nullable=True)  # For complex tax scenarios
    
    # Line item notes
    notes = Column(Text, nullable=True)
    
    # Timestamps
    created_at = Column(DateTime, default=func.now(), nullable=False)
    updated_at = Column(DateTime, default=func.now(), onupdate=func.now(), nullable=False)
    
    # Relationships
    quotation = relationship("Quotation", back_populates="line_items")


class QuotationAttachment(Base):
    """
    Files attached to quotations (e.g., scope documents, technical specs).
    """
    __tablename__ = "quotation_attachments"
    
    id = Column(Integer, primary_key=True, index=True)
    quotation_id = Column(Integer, ForeignKey("quotations.id"), nullable=False, index=True)
    
    # File details
    file_name = Column(String, nullable=False)
    file_type = Column(String)  # MIME type
    file_size = Column(Integer)  # In bytes
    file_path = Column(String)
    file_url = Column(String)
    
    # Metadata
    uploaded_by_user_id = Column(Integer, ForeignKey("users.id"), nullable=False)
    upload_date = Column(DateTime, default=func.now(), nullable=False)
    description = Column(String, nullable=True)
    
    # Relationships
    quotation = relationship("Quotation", back_populates="attachments")
    uploaded_by = relationship("User")


class Invoice(Base):
    """
    Invoice for payment.
    Can be created standalone or from a quotation.
    Follows approval and payment workflow.
    """
    __tablename__ = "invoices"
    
    # Identification
    id = Column(Integer, primary_key=True, index=True)
    invoice_number = Column(String, unique=True, index=True)  # INV-2025-001
    engagement_id = Column(Integer, ForeignKey("engagements.id"), nullable=False, index=True)
    client_id = Column(Integer, ForeignKey("clients.id"), nullable=False, index=True)
    quotation_id = Column(Integer, ForeignKey("quotations.id"), nullable=True)  # If converted from quotation
    
    # Creator & Approvals
    created_by_user_id = Column(Integer, ForeignKey("users.id"), nullable=False)
    reviewed_by_user_id = Column(Integer, ForeignKey("users.id"), nullable=True)  # Admin review
    approved_by_user_id = Column(Integer, ForeignKey("users.id"), nullable=True)  # Partner approval
    
    # Amount Details
    subtotal = Column(Float, default=0.0)
    tax_percentage = Column(Float, default=0.0)
    tax_amount = Column(Float, default=0.0)
    discount_percentage = Column(Float, default=0.0)
    discount_amount = Column(Float, default=0.0)
    total_amount = Column(Float, default=0.0)
    
    # Payment Details
    amount_paid = Column(Float, default=0.0)
    amount_due = Column(Float, default=0.0)
    currency = Column(String, default="USD")
    
    # Invoice Dates
    invoice_date = Column(Date, nullable=False)
    due_date = Column(Date, nullable=True)
    payment_terms = Column(String, default="NET30")
    
    # Description & Notes
    description = Column(Text, nullable=True)
    terms_and_conditions = Column(Text, nullable=True)
    notes = Column(Text, nullable=True)
    
    # Status & Workflow
    status = Column(String, default="DRAFT")  # DRAFT, SUBMITTED, REVIEWED, APPROVED, SENT, PARTIALLY_PAID, PAID, OVERDUE, CANCELLED, WRITTEN_OFF
    submission_date = Column(DateTime, nullable=True)
    review_date = Column(DateTime, nullable=True)
    approval_date = Column(DateTime, nullable=True)
    sent_date = Column(DateTime, nullable=True)
    
    # Payment Tracking
    first_payment_date = Column(Date, nullable=True)
    last_payment_date = Column(Date, nullable=True)
    
    # Compliance & Audit
    xero_invoice_id = Column(String, nullable=True)  # For Xero integration
    zoho_invoice_id = Column(String, nullable=True)  # For Zoho integration
    accounting_reference = Column(String, nullable=True)
    
    # Timestamps
    created_at = Column(DateTime, default=func.now(), nullable=False, index=True)
    updated_at = Column(DateTime, default=func.now(), onupdate=func.now(), nullable=False)
    
    # Relationships
    engagement = relationship("Engagement", foreign_keys=[engagement_id])
    client = relationship("Client", foreign_keys=[client_id])
    quotation = relationship("Quotation", foreign_keys=[quotation_id])
    created_by = relationship("User", foreign_keys=[created_by_user_id])
    reviewed_by = relationship("User", foreign_keys=[reviewed_by_user_id])
    approved_by = relationship("User", foreign_keys=[approved_by_user_id])
    line_items = relationship("InvoiceLineItem", back_populates="invoice", cascade="all, delete-orphan")
    payments = relationship("InvoicePayment", back_populates="invoice", cascade="all, delete-orphan")
    attachments = relationship("InvoiceAttachment", back_populates="invoice", cascade="all, delete-orphan")
    reminders = relationship("InvoiceReminder", back_populates="invoice", cascade="all, delete-orphan")


class InvoiceLineItem(Base):
    """
    Individual line items on an invoice.
    Each item represents a service or product being invoiced.
    """
    __tablename__ = "invoice_line_items"
    
    id = Column(Integer, primary_key=True, index=True)
    invoice_id = Column(Integer, ForeignKey("invoices.id"), nullable=False, index=True)
    
    # Item Details
    description = Column(String, nullable=False)
    quantity = Column(Float, default=1.0)
    unit = Column(String, default="hrs")
    unit_price = Column(Float, nullable=False)
    line_total = Column(Float, nullable=False)
    
    # Optional tax treatment
    taxable = Column(Boolean, default=True)
    tax_code = Column(String, nullable=True)
    
    # Reference to engagement line items (if applicable)
    engagement_item_id = Column(Integer, nullable=True)
    
    # Line item notes
    notes = Column(Text, nullable=True)
    
    # Timestamps
    created_at = Column(DateTime, default=func.now(), nullable=False)
    updated_at = Column(DateTime, default=func.now(), onupdate=func.now(), nullable=False)
    
    # Relationships
    invoice = relationship("Invoice", back_populates="line_items")


class InvoicePayment(Base):
    """
    Payment records for invoices.
    Tracks partial and full payments with dates and methods.
    """
    __tablename__ = "invoice_payments"
    
    id = Column(Integer, primary_key=True, index=True)
    invoice_id = Column(Integer, ForeignKey("invoices.id"), nullable=False, index=True)
    
    # Payment Details
    amount = Column(Float, nullable=False)
    payment_date = Column(Date, nullable=False)
    payment_method = Column(String, default="BANK_TRANSFER")  # BANK_TRANSFER, CHEQUE, CASH, CREDIT_CARD, ONLINE
    reference = Column(String, nullable=True)  # Payment reference/cheque number
    
    # Recorded by
    recorded_by_user_id = Column(Integer, ForeignKey("users.id"), nullable=False)
    
    # Notes
    notes = Column(Text, nullable=True)
    
    # External references
    xero_payment_id = Column(String, nullable=True)
    zoho_payment_id = Column(String, nullable=True)
    
    # Timestamps
    created_at = Column(DateTime, default=func.now(), nullable=False)
    recorded_date = Column(DateTime, default=func.now(), nullable=False)
    
    # Relationships
    invoice = relationship("Invoice", back_populates="payments")
    recorded_by = relationship("User")


class InvoiceAttachment(Base):
    """
    Files attached to invoices (e.g., receipts, supporting documents).
    """
    __tablename__ = "invoice_attachments"
    
    id = Column(Integer, primary_key=True, index=True)
    invoice_id = Column(Integer, ForeignKey("invoices.id"), nullable=False, index=True)
    
    # File details
    file_name = Column(String, nullable=False)
    file_type = Column(String)  # MIME type
    file_size = Column(Integer)
    file_path = Column(String)
    file_url = Column(String)
    
    # Metadata
    uploaded_by_user_id = Column(Integer, ForeignKey("users.id"), nullable=False)
    upload_date = Column(DateTime, default=func.now(), nullable=False)
    description = Column(String, nullable=True)
    
    # Relationships
    invoice = relationship("Invoice", back_populates="attachments")
    uploaded_by = relationship("User")


class InvoiceReminder(Base):
    """
    Payment reminders for overdue invoices.
    Tracks reminder history and sends automated reminders.
    """
    __tablename__ = "invoice_reminders"
    
    id = Column(Integer, primary_key=True, index=True)
    invoice_id = Column(Integer, ForeignKey("invoices.id"), nullable=False, index=True)
    
    # Reminder Details
    reminder_number = Column(Integer, default=1)  # 1st, 2nd, 3rd reminder
    reminder_type = Column(String, default="OVERDUE")  # OVERDUE, DUE_SOON, CUSTOM
    scheduled_date = Column(Date, nullable=False)
    sent_date = Column(DateTime, nullable=True)
    is_sent = Column(Boolean, default=False)
    
    # Reminder Content
    subject = Column(String)
    message = Column(Text)
    
    # Recipients
    sent_to_emails = Column(String)  # Comma-separated emails
    
    # Tracking
    sent_by_user_id = Column(Integer, ForeignKey("users.id"), nullable=True)
    delivery_status = Column(String, default="PENDING")  # PENDING, SENT, FAILED, BOUNCED
    
    # Notes
    notes = Column(Text, nullable=True)
    
    # Timestamps
    created_at = Column(DateTime, default=func.now(), nullable=False)
    
    # Relationships
    invoice = relationship("Invoice", back_populates="reminders")
    sent_by = relationship("User")


class InvoiceTemplate(Base):
    """
    Invoice templates for consistent invoicing.
    Can include company branding, standard terms, etc.
    """
    __tablename__ = "invoice_templates"
    
    id = Column(Integer, primary_key=True, index=True)
    
    # Template Info
    name = Column(String, unique=True)
    description = Column(Text, nullable=True)
    is_default = Column(Boolean, default=False)
    
    # Template Content
    header_html = Column(Text)  # HTML header with company logo, address
    footer_html = Column(Text)  # HTML footer with terms, contact info
    terms_and_conditions = Column(Text)  # Default T&Cs
    payment_instructions = Column(Text)  # Bank account details, payment methods
    
    # Formatting
    currency = Column(String, default="USD")
    tax_percentage = Column(Float, default=0.0)  # Default tax rate
    
    # Created & Updated by
    created_by_user_id = Column(Integer, ForeignKey("users.id"), nullable=False)
    
    # Timestamps
    created_at = Column(DateTime, default=func.now(), nullable=False)
    updated_at = Column(DateTime, default=func.now(), onupdate=func.now(), nullable=False)
    
    # Relationships
    created_by = relationship("User")


class CRMIntegration(Base):
    """
    Integration settings for CRM systems (Xero, Zoho, etc.).
    Stores API credentials and sync configuration.
    """
    __tablename__ = "crm_integrations"
    
    id = Column(Integer, primary_key=True, index=True)
    
    # Integration Type
    provider = Column(String, nullable=False)  # XERO, ZOHO, QUICKBOOKS, CUSTOM
    
    # Credentials (encrypted in production)
    api_key = Column(String, nullable=True)
    api_secret = Column(String, nullable=True)
    oauth_token = Column(String, nullable=True)
    oauth_refresh_token = Column(String, nullable=True)
    
    # Configuration
    is_active = Column(Boolean, default=True)
    auto_sync = Column(Boolean, default=True)  # Auto-sync invoices
    sync_invoices = Column(Boolean, default=True)
    sync_payments = Column(Boolean, default=True)
    sync_customers = Column(Boolean, default=False)
    
    # Last Sync Info
    last_sync_date = Column(DateTime, nullable=True)
    last_sync_status = Column(String, default="PENDING")  # PENDING, SUCCESS, FAILED
    
    # Created & Updated by
    created_by_user_id = Column(Integer, ForeignKey("users.id"), nullable=False)
    
    # Timestamps
    created_at = Column(DateTime, default=func.now(), nullable=False)
    updated_at = Column(DateTime, default=func.now(), onupdate=func.now(), nullable=False)
    
    # Relationships
    created_by = relationship("User")


# --- STAFF ATTENDANCE TRACKING ---

class AttendanceSession(Base):
    """
    Tracks individual staff login/logout sessions.
    When a staff member switches on their laptop or starts using the mobile app,
    a session is created. When they logout/close the app, the session ends.
    """
    __tablename__ = "attendance_sessions"
    
    id = Column(Integer, primary_key=True, index=True)
    user_id = Column(Integer, ForeignKey("users.id"), nullable=False, index=True)
    
    # Session timing
    login_time = Column(DateTime, default=func.now(), nullable=False, index=True)
    logout_time = Column(DateTime, nullable=True, index=True)
    
    # Duration calculation
    duration_minutes = Column(Integer, nullable=True)  # Total session duration in minutes
    duration_hours = Column(Float, nullable=True)  # Total session duration in hours
    
    # Session status
    is_active = Column(Boolean, default=True, index=True)  # Whether session is still ongoing
    
    # Device information
    device_type = Column(String, nullable=True)  # 'laptop', 'mobile', 'tablet', 'web'
    device_info = Column(String, nullable=True)  # User agent or device identifier
    ip_address = Column(String, nullable=True)  # IP address for audit trail
    
    # Session notes
    notes = Column(Text, nullable=True)  # Optional reason for logout/early exit
    
    # Metadata
    created_at = Column(DateTime, default=func.now(), nullable=False)
    updated_at = Column(DateTime, default=func.now(), onupdate=func.now(), nullable=False)
    
    # Relationships
    user = relationship("User", back_populates="attendance_sessions")


class StaffAttendance(Base):
    """
    Daily attendance summary for each staff member.
    Auto-generated from AttendanceSession data.
    """
    __tablename__ = "staff_attendance"
    
    id = Column(Integer, primary_key=True, index=True)
    user_id = Column(Integer, ForeignKey("users.id"), nullable=False, index=True)
    attendance_date = Column(Date, nullable=False, index=True)
    
    # Daily metrics
    total_sessions = Column(Integer, default=0)  # Number of login/logout sessions
    total_hours = Column(Float, default=0)  # Total hours worked
    total_minutes = Column(Integer, default=0)  # Total minutes worked
    
    # First login and last logout of the day
    first_login_time = Column(DateTime, nullable=True)
    last_logout_time = Column(DateTime, nullable=True)
    
    # Attendance status
    is_present = Column(Boolean, default=True)  # Whether staff was marked present
    is_half_day = Column(Boolean, default=False)  # Half-day working
    is_on_leave = Column(Boolean, default=False)  # On leave (sick, annual, etc.)
    leave_reason = Column(String, nullable=True)  # Reason for absence
    
    # Notes
    notes = Column(Text, nullable=True)
    
    # Unique constraint to prevent duplicate daily records
    __table_args__ = (
        UniqueConstraint('user_id', 'attendance_date', name='unique_user_daily_attendance'),
    )
    
    # Metadata
    created_at = Column(DateTime, default=func.now(), nullable=False)
    updated_at = Column(DateTime, default=func.now(), onupdate=func.now(), nullable=False)
    
    # Relationships
    user = relationship("User", back_populates="daily_attendance")


class MonthlyAttendanceReport(Base):
    """
    Monthly attendance summary report for staff.
    Auto-generated on the 1st of each month or on-demand.
    Aggregates daily attendance data for the previous month.
    """
    __tablename__ = "monthly_attendance_reports"
    
    id = Column(Integer, primary_key=True, index=True)
    user_id = Column(Integer, ForeignKey("users.id"), nullable=False, index=True)
    
    # Report period
    month = Column(Integer, nullable=False)  # Month (1-12)
    year = Column(Integer, nullable=False)  # Year
    report_date = Column(DateTime, default=func.now(), nullable=False)  # When report was generated
    
    # Monthly metrics
    total_working_days = Column(Integer, default=0)  # Days in month
    days_present = Column(Integer, default=0)  # Days present
    days_absent = Column(Integer, default=0)  # Days absent
    days_on_leave = Column(Integer, default=0)  # Days on leave
    days_half_day = Column(Integer, default=0)  # Half-days
    
    # Time metrics
    total_hours_worked = Column(Float, default=0)  # Total hours for the month
    total_minutes_worked = Column(Integer, default=0)  # Total minutes for the month
    average_daily_hours = Column(Float, default=0)  # Average hours per working day
    
    # Attendance percentage
    attendance_percentage = Column(Float, default=0)  # (Days present / Total working days) * 100
    
    # JSON field for detailed daily breakdown
    daily_breakdown = Column(JSON, nullable=True)  # {date: {hours, sessions, status}}
    
    # Report status
    is_sent = Column(Boolean, default=False)  # Whether email was sent
    sent_at = Column(DateTime, nullable=True)  # Timestamp of email sending
    sent_to = Column(String, nullable=True)  # Email addresses sent to (comma-separated)
    
    # Unique constraint
    __table_args__ = (
        UniqueConstraint('user_id', 'month', 'year', name='unique_user_monthly_report'),
    )
    
    # Metadata
    created_at = Column(DateTime, default=func.now(), nullable=False)
    updated_at = Column(DateTime, default=func.now(), onupdate=func.now(), nullable=False)
    
    # Relationships
    user = relationship("User", back_populates="monthly_attendance_reports")


# ============================================
# ENGAGEMENT REFERENCING MODELS (Module #48)
# ============================================

class EngagementReference(Base):
    """
    Stores engagement letter reference information with complete audit trail.
    Linked to engagement, client, and users involved.
    
    Reference Format: IFS/TPL/EL/AUD/2026100/01/26
    Components:
    - IFS: Company identifier
    - TPL: Client initials
    - EL: Engagement Letter indicator
    - AUD: Department (AUD, TAX, ACC, ADV)
    - 2026100: Year + sequential code (6 digits)
    - 01: Folio number (01-99, resets annually)
    - 26: Accounting period (YY)
    """
    __tablename__ = "engagement_references"
    
    id = Column(Integer, primary_key=True, index=True)
    
    # Core Reference Info
    engagement_id = Column(String, ForeignKey("engagements.id"), unique=True, index=True)
    client_id = Column(Integer, ForeignKey("clients.id"), index=True)
    
    # Reference Components
    reference_number = Column(String, unique=True, index=True)  # Full reference: IFS/TPL/EL/AUD/2026100/01/26
    engagement_code = Column(Integer, index=True)  # Sequential: 0001, 0002, etc.
    folio_number = Column(Integer)  # Annual folio: 01-99
    accounting_period = Column(Integer)  # Year: 2024, 2025, 2026
    
    # Department/Service Info
    department = Column(String, index=True)  # AUD, TAX, ACC, ADV
    client_initials = Column(String)  # Extracted from client name
    
    # User Info (Roles)
    manager_id = Column(Integer, ForeignKey("users.id"), nullable=True)
    partner_id = Column(Integer, ForeignKey("users.id"), nullable=True)
    prepared_by_id = Column(Integer, ForeignKey("users.id"))
    
    # Dates
    created_date = Column(DateTime, default=func.now())
    engagement_start_date = Column(DateTime)
    engagement_end_date = Column(DateTime, nullable=True)
    
    # Status
    is_active = Column(Boolean, default=True)
    is_signed = Column(Boolean, default=False)
    
    # Audit Trail
    updated_date = Column(DateTime, default=func.now(), onupdate=func.now())
    notes = Column(String, nullable=True)
    
    # Relationships
    engagement = relationship("Engagement", foreign_keys=[engagement_id])
    client = relationship("Client", foreign_keys=[client_id])
    manager = relationship("User", foreign_keys=[manager_id])
    partner = relationship("User", foreign_keys=[partner_id])
    prepared_by = relationship("User", foreign_keys=[prepared_by_id])


class EngagementReferenceCount(Base):
    """
    Tracks sequential engagement code counts per department per year.
    Ensures sequential numbering (2026001, 2026002, etc.)
    
    Example row:
    - year: 2025
    - department: AUD
    - last_engagement_code: 0042
    """
    __tablename__ = "engagement_reference_counts"
    
    id = Column(Integer, primary_key=True, index=True)
    year = Column(Integer, index=True)
    department = Column(String, index=True)  # AUD, TAX, ACC, ADV
    last_engagement_code = Column(Integer, default=0)  # Last used: 0001, 0002, etc.
    created_date = Column(DateTime, default=func.now())
    
    # Composite unique constraint
    __table_args__ = (
        UniqueConstraint('year', 'department', name='uq_year_department'),
    )


# Update User model relationships
User.attendance_sessions = relationship("AttendanceSession", back_populates="user")
User.daily_attendance = relationship("StaffAttendance", back_populates="user")
User.monthly_attendance_reports = relationship("MonthlyAttendanceReport", back_populates="user")


# ============================================
# AUDIT WORK STEPS SIGN-OFF MODELS (Module #49)
# ============================================

class AuditWorkStep(Base):
    """
    Audit work steps for each phase from Planning to Conclusion.
    
    Phases & Steps:
    - PLANNING: P01-P04 (Understanding, Materiality, Strategy, Team)
    - RISK_ASSESSMENT: R01-R04 (Risk ID, Controls, Fraud, Going Concern)
    - FIELDWORK: F01-F06 (Revenue, Expenses, Inventory, Cash, Debt/Equity, Entries)
    - QUALITY_CONTROL: Q01-Q04 (Disclosures, Exceptions, Estimates, Final Review)
    - REPORTING: E01-E04 (Draft, Mgmt Letter, Review, Delivery)
    - CONCLUSION: C01-C03 (File Completion, EQR, Project Close)
    """
    __tablename__ = "audit_work_steps"
    
    id = Column(Integer, primary_key=True, index=True)
    engagement_id = Column(String(50), ForeignKey("engagements.id"), nullable=False, index=True)
    step_code = Column(String(10), nullable=False, index=True)  # P01, R01, F01, etc.
    audit_phase = Column(String(50), nullable=False, index=True)  # PLANNING, RISK_ASSESSMENT, etc.
    step_name = Column(String(255), nullable=False)
    description = Column(Text, nullable=False)
    expected_outcomes = Column(JSON)  # List of deliverables
    time_budget_hours = Column(Integer, default=0)
    requires_eqr = Column(Boolean, default=False)  # Whether EQR approval needed
    
    # Tracking
    status = Column(String(50), default="NOT_STARTED")
    created_date = Column(DateTime, default=func.now())
    updated_date = Column(DateTime, default=func.now(), onupdate=func.now())
    
    # Relationships
    engagement = relationship("Engagement", foreign_keys=[engagement_id])
    signoffs = relationship("WorkStepSignOff", back_populates="work_step")


class WorkStepSignOff(Base):
    """
    Sign-off records for work steps with multi-level approval hierarchy.
    
    Sign-Off Hierarchy:
    1. PREPARER - Junior/Senior Associate or Manager prepares work step
    2. REVIEWER - Manager or Senior Manager reviews and comments
    3. APPROVER - Partner or Senior Partner approves
    4. EQR_APPROVER - EQR Partner approves (if required for complex engagements)
    
    Status Flow:
    NOT_STARTED → PREPARED → SUBMITTED_FOR_REVIEW → UNDER_REVIEW → 
    APPROVED_BY_REVIEWER → SUBMITTED_FOR_APPROVAL → UNDER_APPROVAL → 
    [EQR_REQUIRED → EQR_IN_PROGRESS →] APPROVED
    """
    __tablename__ = "work_step_signoffs"
    
    id = Column(Integer, primary_key=True, index=True)
    work_step_id = Column(Integer, ForeignKey("audit_work_steps.id"), nullable=False, index=True)
    engagement_id = Column(String(50), nullable=False, index=True)
    step_code = Column(String(10), nullable=False, index=True)
    
    # Sign-off hierarchy
    signoff_level = Column(String(50), nullable=False)  # PREPARER, REVIEWER, APPROVER, EQR_APPROVER
    assigned_to_user_id = Column(Integer, ForeignKey("users.id"), nullable=False)
    assigned_date = Column(DateTime, default=func.now())
    
    # Preparer Information (Level 1)
    prepared_by_user_id = Column(Integer, ForeignKey("users.id"), nullable=True)
    prepared_date = Column(DateTime, nullable=True)
    preparation_notes = Column(Text, nullable=True)
    evidence_submitted = Column(JSON, nullable=True)  # List of evidence files/references
    
    # Reviewer Information (Level 2)
    reviewed_by_user_id = Column(Integer, ForeignKey("users.id"), nullable=True)
    reviewed_date = Column(DateTime, nullable=True)
    reviewer_comments = Column(Text, nullable=True)
    reviewer_status = Column(String(50), nullable=True)  # APPROVED, NEEDS_REVISION, REJECTED
    
    # Approver Information (Level 3)
    approved_by_user_id = Column(Integer, ForeignKey("users.id"), nullable=True)
    approval_date = Column(DateTime, nullable=True)
    approver_comments = Column(Text, nullable=True)
    approver_status = Column(String(50), nullable=True)  # APPROVED, REJECTED
    
    # EQR Information (Level 4 - if required)
    eqr_required = Column(Boolean, default=False)
    eqr_reviewed_by_user_id = Column(Integer, ForeignKey("users.id"), nullable=True)
    eqr_review_date = Column(DateTime, nullable=True)
    eqr_comments = Column(Text, nullable=True)
    eqr_status = Column(String(50), nullable=True)  # APPROVED, REJECTED
    
    # Overall status
    overall_status = Column(String(50), default="NOT_STARTED", index=True)
    is_final = Column(Boolean, default=False)
    
    # Audit trail
    created_date = Column(DateTime, default=func.now())
    updated_date = Column(DateTime, default=func.now(), onupdate=func.now())
    
    # Relationships
    work_step = relationship("AuditWorkStep", back_populates="signoffs")
    assigned_to = relationship("User", foreign_keys=[assigned_to_user_id])
    prepared_by = relationship("User", foreign_keys=[prepared_by_user_id])
    reviewed_by = relationship("User", foreign_keys=[reviewed_by_user_id])
    approved_by = relationship("User", foreign_keys=[approved_by_user_id])
    eqr_reviewed_by = relationship("User", foreign_keys=[eqr_reviewed_by_user_id])


class ApprovalReminder(Base):
    """
    Automated reminders for pending approvals.
    Notifies managers/partners when junior staff submits work for review.
    Notifies approvers when reviewers approve.
    Escalates if pending beyond threshold.
    
    Reminder Types:
    - PREPARER_SUBMITTED: Junior staff submitted, waiting for manager review
    - REVIEWER_PENDING: Manager review pending from assigned manager
    - APPROVER_PENDING: Partner approval pending from assigned partner
    - EQR_PENDING: EQR Partner approval pending
    - REVISION_REQUIRED: Preparer needs to revise based on reviewer feedback
    """
    __tablename__ = "approval_reminders"
    
    id = Column(Integer, primary_key=True, index=True)
    signoff_id = Column(Integer, ForeignKey("work_step_signoffs.id"), nullable=False, index=True)
    engagement_id = Column(String(50), nullable=False, index=True)
    step_code = Column(String(10), nullable=False, index=True)
    
    reminder_type = Column(String(50), nullable=False)  # PREPARER_SUBMITTED, REVIEWER_PENDING, APPROVER_PENDING, EQR_PENDING
    assigned_to_user_id = Column(Integer, ForeignKey("users.id"), nullable=False)
    reminder_level = Column(String(50), nullable=False)  # REVIEWER, APPROVER, EQR_APPROVER
    
    reminder_status = Column(String(50), default="PENDING")  # PENDING, SENT, ACKNOWLEDGED, COMPLETED
    first_reminder_sent = Column(DateTime, nullable=True)
    last_reminder_sent = Column(DateTime, nullable=True)
    reminder_count = Column(Integer, default=0)
    acknowledged_date = Column(DateTime, nullable=True)
    
    created_date = Column(DateTime, default=func.now())
    updated_date = Column(DateTime, default=func.now(), onupdate=func.now())


class SignOffAuditTrail(Base):
    """
    Complete audit trail for all sign-off actions.
    Tracks every action: preparation, submission, review, approval, comments.
    Provides complete history for compliance and quality control.
    """
    __tablename__ = "signoff_audit_trail"
    
    id = Column(Integer, primary_key=True, index=True)
    signoff_id = Column(Integer, ForeignKey("work_step_signoffs.id"), nullable=False)
    engagement_id = Column(String(50), nullable=False, index=True)
    step_code = Column(String(10), nullable=False, index=True)
    
    action = Column(String(255), nullable=False)  # What action was performed
    performed_by_user_id = Column(Integer, ForeignKey("users.id"), nullable=False)
    action_date = Column(DateTime, default=func.now())
    previous_status = Column(String(50), nullable=True)
    new_status = Column(String(50), nullable=True)
    comments = Column(Text, nullable=True)
    
    created_date = Column(DateTime, default=func.now())
    
    # Relationships
    performed_by = relationship("User", foreign_keys=[performed_by_user_id])


# ==================== COMPILATION WORK STEPS (Module #50) ====================

class CompilationWorkStep(Base):
    """Compilation work step definitions and tracking"""
    __tablename__ = "compilation_work_steps"
    
    id = Column(Integer, primary_key=True, index=True)
    step_id = Column(String(50), unique=True, index=True)
    engagement_id = Column(String, ForeignKey("engagements.id"), nullable=False, index=True)
    phase = Column(String(50), nullable=False, index=True)
    step_code = Column(String(10), nullable=False)
    step_name = Column(String(200), nullable=False)
    description = Column(Text)
    outcomes = Column(JSON)
    requires_eqr = Column(Boolean, default=False)
    estimated_hours = Column(Float, default=0)
    responsible_role = Column(String(50))
    current_status = Column(String(50), default="NOT_STARTED")
    progress_percentage = Column(Integer, default=0)
    created_date = Column(DateTime, default=func.now())
    updated_date = Column(DateTime, default=func.now(), onupdate=func.now())

class CompilationStepSignOff(Base):
    """Multi-level sign-off records for compilation work steps"""
    __tablename__ = "compilation_step_signoffs"
    
    id = Column(Integer, primary_key=True, index=True)
    signoff_id = Column(String(50), unique=True, index=True)
    step_id = Column(String(50), ForeignKey("compilation_work_steps.step_id"), nullable=False, index=True)
    engagement_id = Column(String, ForeignKey("engagements.id"), nullable=False, index=True)
    
    # Preparer Level
    prepared_by_user_id = Column(Integer, ForeignKey("users.id"), nullable=True, index=True)
    prepared_date = Column(DateTime, nullable=True)
    preparation_notes = Column(Text)
    evidence_submitted = Column(JSON)
    preparer_status = Column(String(50), default="NOT_STARTED")
    
    # Reviewer Level (Manager)
    reviewed_by_user_id = Column(Integer, ForeignKey("users.id"), nullable=True, index=True)
    reviewed_date = Column(DateTime, nullable=True)
    reviewer_comments = Column(Text)
    reviewer_status = Column(String(50), default="NOT_STARTED")
    review_hours = Column(Float, default=0)
    
    # Approver Level (Partner)
    approved_by_user_id = Column(Integer, ForeignKey("users.id"), nullable=True, index=True)
    approval_date = Column(DateTime, nullable=True)
    approver_comments = Column(Text)
    approver_status = Column(String(50), default="NOT_STARTED")
    approval_hours = Column(Float, default=0)
    
    # QC Approver Level (EQR Partner)
    qc_reviewed_by_user_id = Column(Integer, ForeignKey("users.id"), nullable=True, index=True)
    qc_review_date = Column(DateTime, nullable=True)
    qc_comments = Column(Text)
    qc_status = Column(String(50), default="NOT_STARTED")
    qc_hours = Column(Float, default=0)
    
    # Overall status
    overall_status = Column(String(50), default="NOT_STARTED")
    final_approval_date = Column(DateTime, nullable=True)
    
    created_date = Column(DateTime, default=func.now())
    updated_date = Column(DateTime, default=func.now(), onupdate=func.now())

class CompilationApprovalReminder(Base):
    """Automated reminder system for pending approvals"""
    __tablename__ = "compilation_approval_reminders"
    
    id = Column(Integer, primary_key=True, index=True)
    reminder_id = Column(String(50), unique=True, index=True)
    signoff_id = Column(String(50), ForeignKey("compilation_step_signoffs.signoff_id"), nullable=False, index=True)
    engagement_id = Column(String, ForeignKey("engagements.id"), nullable=False, index=True)
    assigned_to_user_id = Column(Integer, ForeignKey("users.id"), nullable=False, index=True)
    
    reminder_type = Column(String(50), nullable=False)
    due_date = Column(DateTime, nullable=False)
    escalation_count = Column(Integer, default=0)
    max_escalations = Column(Integer, default=4)
    
    status = Column(String(50), default="PENDING")
    acknowledged_date = Column(DateTime, nullable=True)
    acknowledged_by_user_id = Column(Integer, ForeignKey("users.id"), nullable=True)
    
    created_date = Column(DateTime, default=func.now())
    updated_date = Column(DateTime, default=func.now(), onupdate=func.now())

class CompilationSignOffAuditTrail(Base):
    """Audit trail for all sign-off actions"""
    __tablename__ = "compilation_signoff_audit_trail"
    
    id = Column(Integer, primary_key=True, index=True)
    trail_id = Column(String(50), unique=True, index=True)
    signoff_id = Column(String(50), ForeignKey("compilation_step_signoffs.signoff_id"), nullable=False, index=True)
    engagement_id = Column(String, ForeignKey("engagements.id"), nullable=False, index=True)
    
    action = Column(String(100), nullable=False)
    action_by_user_id = Column(Integer, ForeignKey("users.id"), nullable=False)
    action_date = Column(DateTime, default=func.now())
    
    status_before = Column(String(50))
    status_after = Column(String(50))
    level = Column(String(50))
    
    comments = Column(Text)
    hours_spent = Column(Float, default=0)
    
    created_at = Column(DateTime, default=func.now())


# ==================== ACCOUNTING WORK STEPS (Module #51) ====================

class AccountingWorkStep(Base):
    """Accounting monthly work step definitions and tracking"""
    __tablename__ = "accounting_work_steps"
    
    id = Column(Integer, primary_key=True, index=True)
    engagement_id = Column(Integer, ForeignKey("engagements.id"), nullable=False, index=True)
    code = Column(String(10), nullable=False)
    name = Column(String(200), nullable=False)
    phase = Column(String(50), nullable=False, index=True)
    description = Column(Text)
    estimated_hours = Column(Float, default=0)
    requires_partner_approval = Column(Boolean, default=False)
    accounting_month = Column(Integer, nullable=False)  # 1-12
    accounting_year = Column(Integer, nullable=False)
    status = Column(String(50), default="PENDING", index=True)
    created_at = Column(DateTime, default=func.now())
    updated_at = Column(DateTime, default=func.now(), onupdate=func.now())


class AccountingWorkStepSignOff(Base):
    """Multi-level sign-off records for accounting work steps"""
    __tablename__ = "accounting_work_step_signoffs"
    
    id = Column(Integer, primary_key=True, index=True)
    work_step_id = Column(Integer, ForeignKey("accounting_work_steps.id"), nullable=False, index=True)
    engagement_id = Column(Integer, ForeignKey("engagements.id"), nullable=False, index=True)
    
    # Preparer Level (Associate/Senior Associate)
    prepared_by_user_id = Column(Integer, ForeignKey("users.id"), nullable=True)
    prepared_date = Column(DateTime, nullable=True)
    preparation_notes = Column(Text)
    evidence_submitted = Column(Text)
    hours_spent = Column(Float, default=0)
    preparer_status = Column(String(50), default="PENDING")
    
    # Reviewer Level (Manager)
    reviewed_by_user_id = Column(Integer, ForeignKey("users.id"), nullable=True)
    reviewed_date = Column(DateTime, nullable=True)
    reviewer_comments = Column(Text)
    reviewer_status = Column(String(50), default="PENDING")
    
    # Approver Level (Partner)
    approved_by_user_id = Column(Integer, ForeignKey("users.id"), nullable=True)
    approval_date = Column(DateTime, nullable=True)
    approver_comments = Column(Text)
    approver_status = Column(String(50), default="PENDING")
    
    created_at = Column(DateTime, default=func.now())
    updated_at = Column(DateTime, default=func.now(), onupdate=func.now())


class AccountingApprovalReminder(Base):
    """Automated reminder system for pending approvals with escalation"""
    __tablename__ = "accounting_approval_reminders"
    
    id = Column(Integer, primary_key=True, index=True)
    engagement_id = Column(Integer, ForeignKey("engagements.id"), nullable=False, index=True)
    user_id = Column(Integer, ForeignKey("users.id"), nullable=False, index=True)
    reminder_type = Column(String(50), nullable=False)
    status = Column(String(50), default="PENDING")
    escalation_count = Column(Integer, default=0)
    created_at = Column(DateTime, default=func.now())
    updated_at = Column(DateTime, default=func.now(), onupdate=func.now())


class AccountingSignOffAuditTrail(Base):
    """Complete audit trail for accounting work steps"""
    __tablename__ = "accounting_signoff_audit_trail"
    
    id = Column(Integer, primary_key=True, index=True)
    engagement_id = Column(Integer, ForeignKey("engagements.id"), nullable=False, index=True)
    action = Column(String(100), nullable=False)
    user_id = Column(Integer, ForeignKey("users.id"), nullable=False)
    status_change = Column(String(200))
    comments = Column(Text)
    created_at = Column(DateTime, default=func.now())


# ==================== COMPLIANCE & TAX FILING (Module #52) ====================

class ComplianceStep(Base):
    """Compliance and tax filing step definitions"""
    __tablename__ = "compliance_steps"
    
    id = Column(Integer, primary_key=True, index=True)
    engagement_id = Column(Integer, ForeignKey("engagements.id"), nullable=False, index=True)
    code = Column(String(10), nullable=False)
    name = Column(String(200), nullable=False)
    phase = Column(String(50), nullable=False, index=True)  # MONTHLY, QUARTERLY, ANNUAL
    compliance_type = Column(String(50), nullable=False)  # SDL, PAYE, VAT, etc.
    description = Column(Text)
    estimated_hours = Column(Float, default=0)
    requires_tax_manager_approval = Column(Boolean, default=False)
    requires_partner_approval = Column(Boolean, default=False)
    due_date = Column(DateTime, nullable=False, index=True)
    period_type = Column(String(20), nullable=False)  # MONTHLY, QUARTERLY, ANNUAL
    period_identifier = Column(String(50), nullable=False)  # e.g., "11/2024", "Q3/2024", "2024"
    status = Column(String(50), default="PENDING", index=True)
    created_at = Column(DateTime, default=func.now())
    updated_at = Column(DateTime, default=func.now(), onupdate=func.now())


class ComplianceStepSignOff(Base):
    """Multi-level sign-off for compliance steps"""
    __tablename__ = "compliance_step_signoffs"
    
    id = Column(Integer, primary_key=True, index=True)
    step_id = Column(Integer, ForeignKey("compliance_steps.id"), nullable=False, index=True)
    engagement_id = Column(Integer, ForeignKey("engagements.id"), nullable=False, index=True)
    
    # Preparer Level
    submitted_by_user_id = Column(Integer, ForeignKey("users.id"), nullable=True)
    submitted_date = Column(DateTime, nullable=True)
    submission_notes = Column(Text)
    evidence_files = Column(Text)
    hours_spent = Column(Float, default=0)
    filing_reference = Column(String(100))
    preparer_status = Column(String(50), default="PENDING")
    
    # Tax Manager Review Level
    reviewed_by_user_id = Column(Integer, ForeignKey("users.id"), nullable=True)
    reviewed_date = Column(DateTime, nullable=True)
    reviewer_comments = Column(Text)
    reviewer_status = Column(String(50), default="PENDING")
    
    # Partner Approval Level
    approved_by_user_id = Column(Integer, ForeignKey("users.id"), nullable=True)
    approval_date = Column(DateTime, nullable=True)
    approver_comments = Column(Text)
    approver_status = Column(String(50), default="PENDING")
    
    # Filing Confirmation
    filing_date = Column(DateTime, nullable=True)
    filing_reference = Column(String(100))
    filing_status = Column(String(50), default="PENDING")  # FILED, ACCEPTED, PROCESSING, REJECTED
    filing_comments = Column(Text)
    
    created_at = Column(DateTime, default=func.now())
    updated_at = Column(DateTime, default=func.now(), onupdate=func.now())


class ComplianceReminder(Base):
    """Compliance reminder system with escalation"""
    __tablename__ = "compliance_reminders"
    
    id = Column(Integer, primary_key=True, index=True)
    engagement_id = Column(Integer, ForeignKey("engagements.id"), nullable=False, index=True)
    user_id = Column(Integer, ForeignKey("users.id"), nullable=False, index=True)
    compliance_code = Column(String(10), nullable=False)
    reminder_type = Column(String(50), nullable=False)
    status = Column(String(50), default="PENDING")
    escalation_count = Column(Integer, default=0)
    created_at = Column(DateTime, default=func.now())
    updated_at = Column(DateTime, default=func.now(), onupdate=func.now())


class ComplianceAuditTrail(Base):
    """Complete audit trail for compliance actions"""
    __tablename__ = "compliance_audit_trail"
    
    id = Column(Integer, primary_key=True, index=True)
    engagement_id = Column(Integer, ForeignKey("engagements.id"), nullable=False, index=True)
    action = Column(String(100), nullable=False)
    user_id = Column(Integer, ForeignKey("users.id"), nullable=False)
    compliance_code = Column(String(10), nullable=False)
    status_change = Column(String(200))
    filing_reference = Column(String(100))
    comments = Column(Text)
    created_at = Column(DateTime, default=func.now())


# ================================================================================
# MODULE #53: ADVISORY WORK STEPS SIGN-OFF
# ================================================================================

class AdvisoryWorkStep(Base):
    """Advisory service work step definitions by client needs"""
    __tablename__ = "advisory_work_steps"
    
    id = Column(Integer, primary_key=True, index=True)
    engagement_id = Column(Integer, ForeignKey("engagements.id"), nullable=False, index=True)
    service_type = Column(String(50), nullable=False)  # STRATEGY, M_AND_A, VALUATION, etc.
    code = Column(String(10), nullable=False)  # STR01, VAL02, etc.
    section = Column(String(100), nullable=False)  # Section name (e.g., "Strategic Assessment")
    name = Column(String(200), nullable=False)  # Step name
    description = Column(Text)  # Detailed description
    phase = Column(String(50))  # PLANNING, EXECUTION, ANALYSIS, REPORTING, CLOSURE
    status = Column(String(50), default="NOT_STARTED")  # Approval status
    estimated_hours = Column(Float, default=0.0)
    deliverables = Column(JSON)  # List of deliverables
    client_dependencies = Column(JSON)  # Client dependencies
    
    # Assignment tracking
    preparer_id = Column(Integer, ForeignKey("users.id"), nullable=True)
    manager_id = Column(Integer, ForeignKey("users.id"), nullable=True)
    partner_id = Column(Integer, ForeignKey("users.id"), nullable=True)
    created_by_user_id = Column(Integer, ForeignKey("users.id"), nullable=True)
    
    created_at = Column(DateTime, default=func.now())
    updated_at = Column(DateTime, default=func.now(), onupdate=func.now())
    
    # Relationships
    signoffs = relationship("AdvisorySignOff", back_populates="step")


class AdvisorySignOff(Base):
    """3-level sign-off approval tracking: Preparer -> Manager -> Partner"""
    __tablename__ = "advisory_signoffs"
    
    id = Column(Integer, primary_key=True, index=True)
    step_id = Column(Integer, ForeignKey("advisory_work_steps.id"), nullable=False, index=True)
    engagement_id = Column(Integer, ForeignKey("engagements.id"), nullable=False, index=True)
    
    # LEVEL 1: PREPARER (Associate/Senior Associate)
    preparer_id = Column(Integer, ForeignKey("users.id"), nullable=True)
    preparer_submission_date = Column(DateTime, nullable=True)
    preparer_notes = Column(Text)  # Work summary and findings
    preparer_evidence_files = Column(String(500))  # File references
    preparer_hours_spent = Column(Float)  # Actual hours spent
    preparer_key_findings = Column(Text)  # Key findings from work
    preparer_risks_identified = Column(Text)  # Risks or issues
    preparer_client_feedback = Column(Text)  # Client feedback received
    preparer_status = Column(String(50), default="PENDING")
    
    # LEVEL 2: MANAGER REVIEW
    manager_id = Column(Integer, ForeignKey("users.id"), nullable=True)
    manager_review_date = Column(DateTime, nullable=True)
    manager_notes = Column(Text)  # Review comments and findings
    quality_assessment = Column(String(50))  # Quality rating
    manager_status = Column(String(50), default="PENDING")  # APPROVED, NEEDS_REVISION, REJECTED
    manager_recommendation = Column(Text)
    
    # LEVEL 3: PARTNER APPROVAL
    partner_id = Column(Integer, ForeignKey("users.id"), nullable=True)
    partner_approval_date = Column(DateTime, nullable=True)
    partner_notes = Column(Text)  # Approval comments
    partner_status = Column(String(50), default="PENDING")  # APPROVED, REJECTED
    recommendations = Column(Text)  # Final recommendations
    
    created_at = Column(DateTime, default=func.now())
    updated_at = Column(DateTime, default=func.now(), onupdate=func.now())
    
    # Relationships
    step = relationship("AdvisoryWorkStep", back_populates="signoffs")
    preparer = relationship("User", foreign_keys=[preparer_id])
    manager = relationship("User", foreign_keys=[manager_id])
    partner = relationship("User", foreign_keys=[partner_id])


class AdvisoryReminder(Base):
    """Automated reminders for pending reviews and approvals with escalation"""
    __tablename__ = "advisory_reminders"
    
    id = Column(Integer, primary_key=True, index=True)
    engagement_id = Column(Integer, ForeignKey("engagements.id"), nullable=False, index=True)
    step_code = Column(String(10), nullable=False)
    reminder_type = Column(String(50), nullable=False)  # Type of reminder
    assigned_to_user_id = Column(Integer, ForeignKey("users.id"), nullable=True)
    assigned_to_role = Column(String(50), nullable=True)  # If assigned to role not individual
    status = Column(String(50), default="PENDING")  # PENDING, ACKNOWLEDGED, FILED, OVERDUE
    escalation_count = Column(Integer, default=0)
    acknowledged_by_user_id = Column(Integer, ForeignKey("users.id"), nullable=True)
    acknowledged_at = Column(DateTime, nullable=True)
    created_at = Column(DateTime, default=func.now())
    updated_at = Column(DateTime, default=func.now(), onupdate=func.now())


class AdvisoryAuditTrail(Base):
    """Complete action history for advisory work steps"""
    __tablename__ = "advisory_audit_trail"
    
    id = Column(Integer, primary_key=True, index=True)
    engagement_id = Column(Integer, ForeignKey("engagements.id"), nullable=False, index=True)
    action = Column(String(100), nullable=False)  # SUBMITTED, REVIEWED, APPROVED, REVISED, etc.
    user_id = Column(Integer, ForeignKey("users.id"), nullable=False)
    step_code = Column(String(10), nullable=False)
    step_id = Column(Integer, ForeignKey("advisory_work_steps.id"), nullable=True)
    status_change = Column(String(200))  # Description of status change
    comments = Column(Text)
    hours_recorded = Column(Float, nullable=True)
    created_at = Column(DateTime, default=func.now())


# ============================================================================
# MODULE #54: TAX WORK STEPS SIGN-OFF & APPROVAL
# ============================================================================

class TaxWorkStep(Base):
    """
    Tax work step definitions for tax engagements.
    Stores individual steps within a tax engagement.
    """
    __tablename__ = "tax_work_steps"

    id = Column(Integer, primary_key=True, index=True)
    engagement_id = Column(Integer, ForeignKey("engagements.id"), nullable=False)
    service_type = Column(String(50), nullable=False)  # TAX_AUDIT_SUPPORT, TRANSFER_PRICING, etc.
    code = Column(String(10), nullable=False)  # TAS01, TPC05, etc.
    section = Column(String(100), nullable=False)  # Audit Preparation, Issue Analysis, etc.
    name = Column(String(200), nullable=False)  # Step name
    description = Column(Text)  # Detailed description
    phase = Column(String(50), nullable=False)  # PLANNING, EXECUTION, ANALYSIS, REVIEW, COMPLETION
    status = Column(String(50), nullable=False, default="NOT_STARTED")  # Approval status
    estimated_hours = Column(Float, nullable=False)  # Estimated hours for step
    deliverables = Column(Text)  # JSON array of deliverables
    client_dependencies = Column(Text)  # JSON array of required client inputs
    
    # Assignment tracking
    preparer_id = Column(Integer, ForeignKey("users.id"), nullable=True)
    manager_id = Column(Integer, ForeignKey("users.id"), nullable=True)
    partner_id = Column(Integer, ForeignKey("users.id"), nullable=True)
    created_by_user_id = Column(Integer, ForeignKey("users.id"), nullable=False)
    
    # Timestamps
    created_at = Column(DateTime, default=func.now())
    updated_at = Column(DateTime, default=func.now(), onupdate=func.now())

    # Relationships
    signoffs = relationship("TaxSignOff", back_populates="step")
    # engagement relationship removed to avoid circular dependency - use engagement_id for queries


class TaxSignOff(Base):
    """
    Tax sign-off tracking with 3-level approval (Preparer → Manager → Partner).
    Each step completion goes through this 3-level workflow.
    """
    __tablename__ = "tax_signoffs"

    id = Column(Integer, primary_key=True, index=True)
    step_id = Column(Integer, ForeignKey("tax_work_steps.id"), nullable=False)
    engagement_id = Column(Integer, ForeignKey("engagements.id"), nullable=False)
    
    # LEVEL 1: PREPARER (Associate/Senior Associate)
    preparer_id = Column(Integer, ForeignKey("users.id"), nullable=True)
    preparer_submission_date = Column(DateTime, nullable=True)
    preparer_notes = Column(Text)
    preparer_evidence_files = Column(Text)  # JSON array of file paths
    preparer_hours_spent = Column(Float, nullable=True)
    preparer_key_findings = Column(Text)
    preparer_risks_identified = Column(Text)
    preparer_professional_opinion = Column(Text)  # Professional opinion/conclusion
    preparer_status = Column(String(50), default="NOT_STARTED")
    
    # LEVEL 2: MANAGER (Manager/Senior Manager)
    manager_id = Column(Integer, ForeignKey("users.id"), nullable=True)
    manager_review_date = Column(DateTime, nullable=True)
    manager_notes = Column(Text)
    technical_assessment = Column(Text)  # Quality assessment notes
    manager_status = Column(String(50), nullable=True)
    manager_recommendation = Column(Text)
    revision_reason = Column(Text)  # If revision requested
    
    # LEVEL 3: PARTNER (Partner)
    partner_id = Column(Integer, ForeignKey("users.id"), nullable=True)
    partner_approval_date = Column(DateTime, nullable=True)
    partner_notes = Column(Text)
    partner_recommendations = Column(Text)  # Strategic recommendations
    partner_status = Column(String(50), nullable=True)
    
    # Timestamps
    created_at = Column(DateTime, default=func.now())
    updated_at = Column(DateTime, default=func.now(), onupdate=func.now())

    # Relationships
    step = relationship("TaxWorkStep", back_populates="signoffs")
    preparer = relationship("User", foreign_keys=[preparer_id])
    manager = relationship("User", foreign_keys=[manager_id])
    partner = relationship("User", foreign_keys=[partner_id])
    # engagement relationship removed - use engagement_id for queries


class TaxReminder(Base):
    """
    Automated reminders for pending approvals with escalation tracking.
    Created when work is submitted, escalated if overdue.
    """
    __tablename__ = "tax_reminders"

    id = Column(Integer, primary_key=True, index=True)
    engagement_id = Column(Integer, ForeignKey("engagements.id"), nullable=False)
    step_code = Column(String(10), nullable=False)
    reminder_type = Column(String(50), nullable=False)  # MANAGER_REVIEW_AWAITING, PARTNER_APPROVAL_AWAITING, etc.
    assigned_to_user_id = Column(Integer, ForeignKey("users.id"), nullable=False)
    assigned_to_role = Column(String(50), nullable=True)  # If role-based assignment
    
    status = Column(String(50), nullable=False, default="PENDING")  # PENDING, ACKNOWLEDGED, OVERDUE, FILED
    escalation_count = Column(Integer, default=0)  # Number of times escalated
    
    acknowledged_by_user_id = Column(Integer, ForeignKey("users.id"), nullable=True)
    acknowledged_at = Column(DateTime, nullable=True)
    
    # Timestamps
    created_at = Column(DateTime, default=func.now())
    updated_at = Column(DateTime, default=func.now(), onupdate=func.now())

    # Relationships - engagement relationship removed - use engagement_id for queries


class TaxAuditTrail(Base):
    """
    Complete audit trail for tax work steps.
    Records all actions, status changes, and approvals.
    """
    __tablename__ = "tax_audit_trail"

    id = Column(Integer, primary_key=True, index=True)
    engagement_id = Column(Integer, ForeignKey("engagements.id"), nullable=False)
    action = Column(String(50), nullable=False)  # SUBMITTED, REVIEWED, APPROVED, REVISED, REJECTED
    user_id = Column(Integer, ForeignKey("users.id"), nullable=False)
    
    step_code = Column(String(10), nullable=False)
    step_id = Column(Integer, ForeignKey("tax_work_steps.id"), nullable=True)
    status_change = Column(String(200))  # Description of status change
    comments = Column(Text)
    hours_recorded = Column(Float, nullable=True)
    
    created_at = Column(DateTime, default=func.now())

    # Relationships - engagement relationship removed - use engagement_id for queries


# --- MODULE #55: SECRETARIAL KNOWLEDGE BASE & CHATBOT ---

class SecretarialKnowledgeBase(Base):
    """
    Knowledge base articles for secretarial services guidance.
    Provides step-by-step instructions, best practices, templates, and checklists.
    """
    __tablename__ = "secretarial_knowledge_base"

    id = Column(Integer, primary_key=True, index=True)
    title = Column(String(255), nullable=False, index=True)
    content_type = Column(String(50), nullable=False)  # STEP_GUIDE, PROCESS_OVERVIEW, FAQ, CHECKLIST, TEMPLATE, TROUBLESHOOTING
    service_type = Column(String(50), nullable=True, index=True)  # COMPANY_REGISTRATION, BUSINESS_LICENSING, etc.
    content = Column(Text, nullable=False)  # Full article content
    step_codes = Column(JSON, nullable=True)  # Related work step codes
    
    # Tracking
    created_by_user_id = Column(Integer, ForeignKey("users.id"), nullable=True)
    created_at = Column(DateTime, default=func.now())
    updated_at = Column(DateTime, default=func.now(), onupdate=func.now())
    is_active = Column(Boolean, default=True)
    
    # Relationships
    created_by = relationship("User", foreign_keys=[created_by_user_id])


class SecretarialChatbotConversation(Base):
    """
    Chatbot conversations with users for guidance and support.
    Tracks conversation history, topics, and escalations.
    """
    __tablename__ = "secretarial_chatbot_conversations"

    id = Column(Integer, primary_key=True, index=True)
    user_id = Column(Integer, ForeignKey("users.id"), nullable=False, index=True)
    topic = Column(String(50), nullable=False)  # COMPANY_FORMATION, BUSINESS_LICENSING, COMPLIANCE, etc.
    context = Column(Text, nullable=True)  # Background context for conversation
    
    status = Column(String(50), default="ACTIVE", nullable=False)  # ACTIVE, RESOLVED, ESCALATED, CLOSED
    escalation_reason = Column(Text, nullable=True)
    escalated_at = Column(DateTime, nullable=True)
    escalated_to_user_id = Column(Integer, ForeignKey("users.id"), nullable=True)
    
    # Voice support
    supports_voice = Column(Boolean, default=True)
    voice_enabled = Column(Boolean, default=False)
    
    # Timestamps
    created_at = Column(DateTime, default=func.now())
    updated_at = Column(DateTime, default=func.now(), onupdate=func.now())
    closed_at = Column(DateTime, nullable=True)
    
    # Relationships
    user = relationship("User", foreign_keys=[user_id])
    escalated_to = relationship("User", foreign_keys=[escalated_to_user_id])
    messages = relationship("SecretarialChatbotMessage", back_populates="conversation")


class SecretarialChatbotMessage(Base):
    """
    Individual messages within chatbot conversations.
    Supports both text and voice messages.
    """
    __tablename__ = "secretarial_chatbot_messages"

    id = Column(Integer, primary_key=True, index=True)
    conversation_id = Column(Integer, ForeignKey("secretarial_chatbot_conversations.id"), nullable=False, index=True)
    
    # Message content
    message_text = Column(Text, nullable=True)
    message_type = Column(String(50), nullable=False)  # TEXT, VOICE, DOCUMENT_REQUEST, ESCALATION
    voice_data = Column(Text, nullable=True)  # Base64 encoded audio file
    
    # Sender information
    sender_type = Column(String(20), nullable=False)  # USER or BOT
    sender_user_id = Column(Integer, ForeignKey("users.id"), nullable=True)
    
    # Topic and classification
    topic = Column(String(50), nullable=False)
    intent = Column(String(100), nullable=True)  # For NLP-based intent recognition
    
    # Engagement with knowledge base
    referenced_article_ids = Column(JSON, nullable=True)  # IDs of referenced KB articles
    referenced_institutions = Column(JSON, nullable=True)  # Referenced institutions
    
    # Tracking
    created_at = Column(DateTime, default=func.now())
    is_helpful = Column(Boolean, nullable=True)  # User feedback on bot response
    
    # Relationships
    conversation = relationship("SecretarialChatbotConversation", back_populates="messages")
    sender = relationship("User", foreign_keys=[sender_user_id])


class SecretarialReferenceLink(Base):
    """
    Institutional reference links and external resources.
    Provides links to government agencies, resources, and guidelines.
    """
    __tablename__ = "secretarial_reference_links"

    id = Column(Integer, primary_key=True, index=True)
    institution = Column(String(50), nullable=False, index=True)  # BRELA, TRA, ERB, CRB, etc.
    link_text = Column(String(255), nullable=False)  # Display text
    url = Column(String(500), nullable=False)  # Actual URL
    service_type = Column(String(50), nullable=True, index=True)  # Service it relates to
    category = Column(String(100), nullable=True)  # Link category (e.g., "Forms", "Guidelines", "Services")
    description = Column(Text, nullable=True)  # What the link contains
    
    # Status tracking
    is_active = Column(Boolean, default=True)
    verified_at = Column(DateTime, nullable=True)  # When link was last verified as working
    
    # Timestamps
    created_at = Column(DateTime, default=func.now())
    updated_at = Column(DateTime, default=func.now(), onupdate=func.now())


class SecretarialStepGuidance(Base):
    """
    Detailed guidance for individual secretarial work steps.
    One-to-one mapping with work steps in secretarial_services.py
    """
    __tablename__ = "secretarial_step_guidance"

    id = Column(Integer, primary_key=True, index=True)
    step_code = Column(String(10), unique=True, nullable=False, index=True)  # CR01, BL02, etc.
    service_type = Column(String(50), nullable=False)  # Service category
    step_title = Column(String(255), nullable=False)
    
    # Detailed guidance
    overview = Column(Text, nullable=False)  # Brief description
    detailed_instructions = Column(Text, nullable=False)  # Step-by-step instructions
    best_practices = Column(Text, nullable=False)  # Best practices and tips
    common_pitfalls = Column(Text, nullable=False)  # Common mistakes to avoid
    
    # Resources and references
    required_documents = Column(JSON, nullable=True)  # List of required documents
    reference_links = Column(JSON, nullable=True)  # IDs of related reference links
    related_kb_articles = Column(JSON, nullable=True)  # IDs of related KB articles
    relevant_institutions = Column(JSON, nullable=True)  # Institution codes relevant to this step
    
    # Timing information
    estimated_hours = Column(Float, nullable=False)
    typical_duration_days = Column(Integer, nullable=False)
    
    # Tracking
    created_at = Column(DateTime, default=func.now())
    updated_at = Column(DateTime, default=func.now(), onupdate=func.now())
    created_by_user_id = Column(Integer, ForeignKey("users.id"), nullable=True)
    
    # Relationships
    created_by = relationship("User", foreign_keys=[created_by_user_id])


class SecretarialChatbotIntent(Base):
    """
    Recognized intents from chatbot conversations.
    Used for routing user messages to appropriate responses.
    """
    __tablename__ = "secretarial_chatbot_intents"

    id = Column(Integer, primary_key=True, index=True)
    intent_name = Column(String(100), unique=True, nullable=False, index=True)  # e.g., "GET_TIMELINE", "PRICING_INQUIRY"
    description = Column(Text, nullable=True)
    
    # Response configuration
    response_type = Column(String(50), nullable=False)  # DIRECT_ANSWER, KNOWLEDGE_LOOKUP, ESCALATION, HYBRID
    response_template = Column(Text, nullable=True)  # Template for direct answers
    related_knowledge_articles = Column(JSON, nullable=True)  # KB article IDs
    
    # Routing configuration
    requires_escalation = Column(Boolean, default=False)
    escalation_role = Column(String(50), nullable=True)  # Role to escalate to
    
    # Tracking
    is_active = Column(Boolean, default=True)
    created_at = Column(DateTime, default=func.now())


class SecretarialUserGuidancePreference(Base):
    """
    User preferences for chatbot and knowledge base interactions.
    Tracks preferred learning style, communication method, etc.
    """
    __tablename__ = "secretarial_user_guidance_preferences"

    id = Column(Integer, primary_key=True, index=True)
    user_id = Column(Integer, ForeignKey("users.id"), unique=True, nullable=False)
    
    # Communication preferences
    preferred_communication = Column(String(50), default="TEXT")  # TEXT, VOICE, MIXED
    preferred_language = Column(String(20), default="EN")  # Language code
    
    # Learning preferences
    preferred_guidance_style = Column(String(50), default="STEP_BY_STEP")  # STEP_BY_STEP, OVERVIEW_FIRST, QUICK_CHECKLIST
    detail_level = Column(String(50), default="MEDIUM")  # BRIEF, MEDIUM, DETAILED
    
    # Content preferences
    include_best_practices = Column(Boolean, default=True)
    include_common_pitfalls = Column(Boolean, default=True)
    include_reference_links = Column(Boolean, default=True)
    
    # Voice preferences
    voice_enabled = Column(Boolean, default=False)
    voice_speed = Column(String(20), default="NORMAL")  # SLOW, NORMAL, FAST
    voice_language = Column(String(20), default="EN")
    
    # Notification preferences
    receive_reminders = Column(Boolean, default=True)
    reminder_frequency = Column(String(50), default="DAILY")  # DAILY, WEEKLY, AS_NEEDED
    
    # Timestamps
    created_at = Column(DateTime, default=func.now())
    updated_at = Column(DateTime, default=func.now(), onupdate=func.now())
    
    # Relationships
    user = relationship("User", foreign_keys=[user_id])


# ============================================================================
# HR SERVICES MODELS - WORK STEPS SIGNOFF WORKFLOW
# ============================================================================

class HRWorkStep(Base):
    """HR work step definition for outsourced HR services"""
    __tablename__ = "hr_work_steps"
    
    id = Column(Integer, primary_key=True, index=True)
    engagement_id = Column(String, ForeignKey("engagements.id"), index=True)
    step_code = Column(String, index=True)  # e.g., "HR01", "HR02"
    service_type = Column(String)  # EMPLOYEE_LIFECYCLE, PAYROLL_COMPENSATION, etc.
    description = Column(Text)
    phase = Column(String)  # PLANNING, IN_PROGRESS, REVIEW, COMPLETED
    status = Column(String, default="NOT_STARTED")  # NOT_STARTED, IN_PROGRESS, PENDING_REVIEW, COMPLETED
    
    # Work step details
    assigned_to = Column(String)  # Preparer name
    assigned_date = Column(DateTime, default=func.now())
    due_date = Column(DateTime)
    completion_date = Column(DateTime)
    
    # Evidence and documentation
    evidence_provided = Column(Boolean, default=False)
    evidence_file_url = Column(String)
    notes = Column(Text)
    
    # Timestamps
    created_at = Column(DateTime, default=func.now())
    updated_at = Column(DateTime, default=func.now(), onupdate=func.now())


class HRSignOff(Base):
    """HR work step sign-off (approval workflow)"""
    __tablename__ = "hr_sign_offs"
    
    id = Column(Integer, primary_key=True, index=True)
    engagement_id = Column(String, ForeignKey("engagements.id"), index=True)
    work_step_id = Column(Integer, ForeignKey("hr_work_steps.id"))
    
    # Preparer level
    preparer_name = Column(String)
    preparer_date = Column(DateTime)
    preparer_comments = Column(Text)
    preparer_status = Column(String, default="PENDING")  # PENDING, SUBMITTED, APPROVED, REJECTED
    
    # Manager review level
    manager_name = Column(String)
    manager_date = Column(DateTime)
    manager_comments = Column(Text)
    manager_status = Column(String, default="PENDING")  # PENDING, APPROVED, REJECTED
    
    # Partner approval level
    partner_name = Column(String)
    partner_date = Column(DateTime)
    partner_comments = Column(Text)
    partner_status = Column(String, default="PENDING")  # PENDING, APPROVED, REJECTED
    
    # Overall status
    overall_status = Column(String, default="NOT_SUBMITTED")  # NOT_SUBMITTED, SUBMITTED, MANAGER_APPROVED, PARTNER_APPROVED, REJECTED
    
    # Timestamps
    created_at = Column(DateTime, default=func.now())
    updated_at = Column(DateTime, default=func.now(), onupdate=func.now())


class HRReminder(Base):
    """HR work step reminders and notifications"""
    __tablename__ = "hr_reminders"
    
    id = Column(Integer, primary_key=True, index=True)
    engagement_id = Column(String, ForeignKey("engagements.id"), index=True)
    work_step_id = Column(Integer, ForeignKey("hr_work_steps.id"))
    
    reminder_type = Column(String)  # DEADLINE_APPROACHING, OVERDUE, REVIEW_REQUIRED, FOLLOW_UP
    description = Column(Text)
    recipient = Column(String)  # Email or user ID
    
    # Reminder status
    is_sent = Column(Boolean, default=False)
    sent_date = Column(DateTime)
    is_acknowledged = Column(Boolean, default=False)
    acknowledged_date = Column(DateTime)
    
    # Timestamps
    created_at = Column(DateTime, default=func.now())
    due_date = Column(DateTime)


class HRAuditTrail(Base):
    """HR work step audit trail for compliance and change tracking"""
    __tablename__ = "hr_audit_trail"
    
    id = Column(Integer, primary_key=True, index=True)
    engagement_id = Column(String, ForeignKey("engagements.id"), index=True)
    work_step_id = Column(Integer, ForeignKey("hr_work_steps.id"))
    sign_off_id = Column(Integer, ForeignKey("hr_sign_offs.id"))
    
    # Change tracking
    action = Column(String)  # CREATED, UPDATED, SUBMITTED, APPROVED, REJECTED, COMMENTED
    changed_by = Column(String)  # User email
    change_date = Column(DateTime, default=func.now())
    
    # Change details
    field_name = Column(String)  # Name of changed field
    old_value = Column(Text)
    new_value = Column(Text)
    change_reason = Column(Text)
    
    # References
    related_comment = Column(Text)
    
    # Timestamps
    recorded_at = Column(DateTime, default=func.now())


class HRChatbotSession(Base):
    """HR chatbot conversation sessions"""
    __tablename__ = "hr_chatbot_sessions"
    
    id = Column(Integer, primary_key=True, index=True)
    session_id = Column(String, unique=True, index=True)
    engagement_id = Column(String, ForeignKey("engagements.id"), index=True)
    
    # Session details
    initial_topic = Column(String)
    status = Column(String, default="ACTIVE")  # ACTIVE, AWAITING_ESCALATION, ESCALATED, RESOLVED, CLOSED
    
    # Conversation tracking
    message_count = Column(Integer, default=0)
    first_message_at = Column(DateTime)
    last_message_at = Column(DateTime)
    
    # User tracking
    created_by = Column(String)  # User email
    assigned_specialist = Column(String)  # HR specialist assigned
    
    # Escalation tracking
    escalation_reason = Column(String)
    escalation_priority = Column(String)  # LOW, MEDIUM, HIGH, CRITICAL
    escalated_at = Column(DateTime)
    
    # Feedback
    user_rating = Column(Integer)  # 1-5 star rating
    user_helpful = Column(Boolean)
    feedback_comments = Column(Text)
    
    # Timestamps
    created_at = Column(DateTime, default=func.now())
    closed_at = Column(DateTime)


