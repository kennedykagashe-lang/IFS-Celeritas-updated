# schemas.py - Pydantic Models for Data Validation and Serialization
from pydantic import BaseModel, EmailStr, Field
from typing import List, Optional, Literal, Dict, Any
from datetime import datetime, date

# --- 1. AUTH & USER SCHEMAS ---
class Token(BaseModel):
    access_token: str
    token_type: str = "bearer"
    expires_in: int 

class TokenData(BaseModel):
    email: Optional[str] = None

class UserBase(BaseModel):
    email: EmailStr
    role: str = Field(..., description="User role (Admin, Partner, Manager, etc.)")
    department: str = Field(..., description="Department (Audit, Tax, Accounting, Advisory)")

class UserCreate(UserBase):
    password: str

class UserOut(UserBase):
    id: int
    is_active: bool = True
    
    class Config:
        from_attributes = True
        
class UserUpdate(BaseModel): 
    email: Optional[EmailStr] = None
    role: Optional[str] = None
    department: Optional[str] = None
    is_active: Optional[bool] = None

# --- 2. CLIENT SCHEMAS ---
class ClientBase(BaseModel):
    name: str
    industry: str
    tax_id: str = Field(..., min_length=5, description="Client Tax ID/EIN")

class ClientCreate(ClientBase):
    registration_number: Optional[str] = None
    risk_assessment_score: float = 0.0

class ClientOut(ClientCreate):
    id: int
    unique_client_code: str
    compliance_status: str
    is_deleted: bool
    
    class Config:
        from_attributes = True
        
# --- 3. CORE ENGAGEMENT SCHEMAS ---
class EngagementBase(BaseModel):
    client_id: int
    service_type: str
    status: str = "Planning"
    
class EngagementOut(EngagementBase): 
    id: str = Field(..., description="Internal Unique ID")
    unique_engagement_code: str
    start_date: datetime
    end_date: Optional[datetime] = None
    
    class Config:
        from_attributes = True

class EngagementCreate(EngagementBase):
    start_date: datetime
    end_date: Optional[datetime] = None
    partner_user_id: Optional[int] = None

class EngagementUpdate(BaseModel):
    status: Optional[str] = None
    end_date: Optional[datetime] = None

# --- 4. DEPARTMENT-SPECIFIC ENGAGEMENT SCHEMAS ---

# 4a. Audit
class AuditEngagementCreate(EngagementBase):
    service_type: Literal["Audit"] = Field("Audit")
    materiality_benchmark: Optional[str] = None
    risk_assessment_summary: Optional[str] = None

# 4b. Tax 🛠️ Added Tax Schemas
class TaxEngagementCreate(EngagementBase):
    service_type: Literal["Tax"] = Field("Tax")
    tax_year: int = Field(..., description="The tax year being prepared.")
    filing_type: str = Field(..., description="e.g., Corporate, Partnership, Individual.")

class TaxComplianceUpdate(BaseModel):
    status: str
    due_date: Optional[datetime] = None
    extension_filed: bool = False

# 4c. Accounting 🛠️ Added Accounting Schemas
class AccountingEngagementCreate(EngagementBase):
    service_type: Literal["Accounting/Bookkeeping"] = Field("Accounting/Bookkeeping")
    billing_cycle: str = Field("Monthly", description="Monthly or Quarterly service cycle.")

class AccountingPeriodClose(BaseModel):
    period: str = Field(..., description="Period being closed (e.g., '2025-12').")
    is_reconciled: bool = Field(False, description="Confirmation of balance sheet reconciliation.")

# 4d. Advisory 🛠️ Added Advisory Schemas
class AdvisoryEngagementCreate(EngagementBase):
    service_type: Literal["Advisory/Consulting"] = Field("Advisory/Consulting")
    scope_of_work: str = Field(..., description="Detailed scope and objectives for the project.")
    fixed_fee_agreed: Optional[float] = None
    value_based_billing: bool = False

class AdvisoryMilestone(BaseModel):
    milestone_name: str
    completion_date: datetime = Field(default_factory=datetime.now)
    progress_invoice_amount: Optional[float] = None


# --- 5. TIME & BILLING SCHEMAS ---
class TimeEntryCreate(BaseModel):
    engagement_id: str
    date: datetime = Field(default_factory=datetime.now)
    hours: float = Field(..., gt=0, lt=24, description="Hours must be > 0 and < 24")
    description: str

class TimeEntryOut(TimeEntryCreate):
    id: int
    user_id: int
    is_approved: bool
    screen_time_session_id: Optional[int] = None
    
    class Config:
        from_attributes = True


# --- 5a. SCREEN TIME CAPTURE SCHEMAS ---
class ScreenTimeSessionCreate(BaseModel):
    engagement_id: str
    task_description: Optional[str] = Field(None, description="Description of work being performed")
    
    class Config:
        from_attributes = True


class ScreenTimeSessionOut(BaseModel):
    id: int
    user_id: int
    engagement_id: str
    start_time: datetime
    end_time: Optional[datetime] = None
    elapsed_minutes: Optional[int] = None
    elapsed_hours: Optional[float] = None
    task_description: Optional[str] = None
    is_active: bool
    time_entry_logged: bool
    created_at: datetime
    
    class Config:
        from_attributes = True


class DailyTimeReport(BaseModel):
    date: date
    engagement_id: str
    engagement_name: str
    total_hours: float
    total_minutes: int
    entry_count: int
    entries: List[Dict[str, Any]] = []


class WeeklyTimeReport(BaseModel):
    week_start_date: date
    week_end_date: date
    engagement_id: str
    engagement_name: str
    total_hours: float
    total_minutes: int
    monday_hours: float = 0.0
    tuesday_hours: float = 0.0
    wednesday_hours: float = 0.0
    thursday_hours: float = 0.0
    friday_hours: float = 0.0
    saturday_hours: float = 0.0
    sunday_hours: float = 0.0

# --- 5b. ATTENDANCE REPORTING SCHEMAS ---

class StaffAttendanceSession(BaseModel):
    """Individual attendance session details"""
    login_time: datetime
    logout_time: Optional[datetime]
    duration_hours: Optional[float]
    duration_minutes: Optional[int]
    device_type: Optional[str]
    
class DailyStaffAttendanceReport(BaseModel):
    """Daily attendance report for a single staff member"""
    staff_id: int
    staff_name: str
    staff_email: str
    attendance_date: date
    arrival_time: Optional[datetime]
    departure_time: Optional[datetime]
    total_hours_worked: float
    total_sessions: int
    is_present: bool
    is_half_day: bool
    is_on_leave: bool
    leave_reason: Optional[str]
    
    # Engagement tracking
    primary_engagement_id: Optional[str]
    primary_engagement_name: Optional[str]
    engagement_hours: Optional[float]
    
    # Efficiency metrics
    sessions_count: int
    avg_session_duration_minutes: Optional[float]
    most_productive_hour: Optional[str]  # Hour range when most work was done
    
    class Config:
        from_attributes = True

class StaffDailyMetrics(BaseModel):
    """Individual staff member's daily metrics"""
    staff_id: int
    staff_name: str
    staff_role: str
    attendance_date: date
    
    # Attendance metrics
    arrival_time: Optional[datetime]
    departure_time: Optional[datetime]
    total_hours: float
    total_sessions: int
    
    # Engagement details
    engagements: List[dict]  # {engagement_id, engagement_name, hours_logged, hours_tracked}
    
    # Efficiency metrics
    efficiency_score: float  # % of time tracked on engagements vs idle
    avg_session_duration_minutes: Optional[float]
    longest_session_minutes: Optional[int]
    
    # Daily summary
    is_present: bool
    notes: Optional[str]
    
    class Config:
        from_attributes = True

class TeamAttendanceReport(BaseModel):
    """Team attendance report for a specific date"""
    report_date: date
    department: Optional[str]
    total_staff_count: int
    present_count: int
    absent_count: int
    on_leave_count: int
    half_day_count: int
    attendance_percentage: float
    
    # Engagement summary
    total_engagement_hours: float
    avg_hours_per_staff: float
    
    # Team efficiency
    avg_efficiency_score: float
    
    staff_details: List[StaffDailyMetrics]

class DetailedAttendanceReport(BaseModel):
    """Comprehensive attendance report with all details"""
    staff_id: int
    staff_name: str
    staff_email: str
    staff_role: str
    attendance_date: date
    
    # Attendance details
    arrival_time: Optional[datetime]
    departure_time: Optional[datetime]
    total_hours_worked: float
    total_sessions: int
    
    # Session breakdown
    sessions: List[StaffAttendanceSession]
    
    # Engagement tracking
    engagements_worked_on: List[dict]  # {engagement_id, name, hours, start_time, end_time}
    
    # Time tracking
    screen_time_tracked_hours: float
    time_entries_logged_hours: float
    
    # Efficiency analysis
    efficiency_metrics: dict  # {efficiency_score, productive_hours, idle_time, context_switches}
    
    # Notes and status
    is_present: bool
    is_on_leave: bool
    leave_reason: Optional[str]
    admin_notes: Optional[str]

class AttendanceFilterRequest(BaseModel):
    """Filter parameters for attendance reports"""
    start_date: date
    end_date: date
    staff_ids: Optional[List[int]] = None  # None = all staff
    departments: Optional[List[str]] = None  # None = all departments
    include_leaves: bool = True
    min_hours_worked: Optional[float] = None
    
# --- 6. FINANCIAL TRACKING SCHEMAS (Costs & Invoices) ---

# 6a. Engagement Cost Schemas
class EngagementCostBase(BaseModel):
    cost_type: str
    amount: float = Field(..., gt=0)
    is_reimbursable: bool = False
    
class EngagementCostCreate(EngagementCostBase):
    engagement_id: str
    
class EngagementCostOut(EngagementCostCreate):
    id: int
    incurred_date: datetime
    
    class Config:
        from_attributes = True

# 6b. Invoice Schemas
class InvoiceBase(BaseModel):
    total_billed_amount: float = Field(..., gt=0, description="Total amount billed to the client.")
    status: str = "Draft" # e.g., Draft, Sent, Paid, Overdue

class InvoiceCreate(InvoiceBase):
    engagement_id: str

class InvoiceOut(InvoiceBase):
    id: int
    engagement_id: str
    invoice_date: datetime
    
    class Config:
        from_attributes = True

# 6c. Margin Reporting Schema
class InvoiceMarginReport(BaseModel):
    invoice_id: int
    engagement_id: str
    total_billed: float
    total_cost_labor: float
    total_cost_non_labor: float
    total_cost: float
    gross_margin: float
    margin_percentage: float = Field(..., description="Gross Margin / Total Billed Amount.")

    # --- 7. RESOURCE AND CAPACITY PLANNING SCHEMAS ---

# 7a. Skill Management
class SkillBase(BaseModel):
    skill_name: str
    proficiency: str # e.g., Beginner, Intermediate, Expert

class SkillCreate(SkillBase):
    user_id: int

class SkillOut(SkillCreate):
    id: int
    
    class Config:
        from_attributes = True

# 7b. Time Off Management
class TimeOffBase(BaseModel):
    start_date: datetime
    end_date: datetime
    type: str # e.g., Annual Leave, Training

class TimeOffCreate(TimeOffBase):
    user_id: int

class TimeOffOut(TimeOffCreate):
    id: int
    is_approved: bool
    
    class Config:
        from_attributes = True

# 7c. Engagement Assignment
class AssignmentCreate(BaseModel):
    engagement_code: str = Field(..., description="The unique engagement code (e.g., IFS-NOVA-001-AUD25-A7B4).")
    user_id: int
    budgeted_hours: float
    start_date: datetime
    end_date: datetime
    role_on_engagement: str

class AssignmentOut(AssignmentCreate):
    id: int
    
    class Config:
        from_attributes = True
        
# 7d. Capacity Reporting
class UserCapacityReport(BaseModel):
    user_id: int
    user_email: EmailStr
    total_standard_capacity: float = Field(..., description="Total hours a staff member is expected to work in a period.")
    time_off_booked: float = Field(..., description="Hours booked for leave/training.")
    budgeted_demand: float = Field(..., description="Sum of budgeted hours across all active assignments.")
    net_available_capacity: float = Field(..., description="Standard - Time Off - Demand.")
    utilization_percentage: float = Field(..., description="Demand / (Standard - Time Off).")

    # --- 8. HUMAN RESOURCES (HR) & PERFORMANCE SCHEMAS ---

# 8a. Cost Rate Update
class UserCostRateUpdate(BaseModel):
    internal_cost_rate: float = Field(..., gt=0, description="Confidential internal hourly cost rate for margin calculation.")

# 8b. Performance Review
class ReviewCreate(BaseModel):
    user_id: int
    review_year: int
    overall_rating: str
    development_goals: str
    
class ReviewOut(ReviewCreate):
    id: int
    reviewer_user_id: int
    review_date: datetime
    
    class Config:
        from_attributes = True

# 8c. Training/CPD Tracking
class TrainingCreate(BaseModel):
    user_id: int
    course_name: str
    hours_cpd: float = Field(..., gt=0)
    completion_date: datetime

class TrainingOut(TrainingCreate):
    id: int
    
    class Config:
        from_attributes = True

# --- 9. BUSINESS DEVELOPMENT & CRM SCHEMAS ---

# 9a. Lead Management
class LeadCreate(BaseModel):
    lead_name: str
    source: str
    estimated_fee: float = Field(..., gt=0)
    conversion_partner_id: int

class LeadUpdate(BaseModel):
    current_stage: str
    estimated_fee: Optional[float] = None

class LeadOut(LeadCreate):
    id: int
    current_stage: str
    date_created: datetime
    
    class Config:
        from_attributes = True

# 9b. Communication Log
class CommunicationLogCreate(BaseModel):
    target_id: int
    target_type: str = Field(..., pattern="^(Client|Lead)$")
    communication_type: str # e.g., Meeting, Phone Call
    summary: str

# 9c. Proposal Management
class ProposalCreate(BaseModel):
    service_scope: str
    proposed_fee: float = Field(..., gt=0)
    lead_id: Optional[int] = None
    client_id: Optional[int] = None

class ProposalOut(ProposalCreate):
    id: int
    proposal_date: datetime
    status: str
    submitted_by_user_id: int
    
    class Config:
        from_attributes = True

# 9d. Client Feedback
class FeedbackCreate(BaseModel):
    engagement_code: str
    rating_service_quality: int = Field(..., ge=1, le=5)
    rating_staff_professionalism: int = Field(..., ge=1, le=5)
    comments: Optional[str] = None

# --- 10. GRC SCHEMAS (Governance, Risk, Compliance) ---

class RiskReviewCreate(BaseModel):
    client_id: int
    risk_score: float = Field(..., ge=0, le=5)
    review_notes: Optional[str] = None

class RiskReviewOut(RiskReviewCreate):
    id: int
    review_date: datetime
    reviewer_user_id: int
    
    class Config:
        from_attributes = True

class IndependenceCheckCreate(BaseModel):
    client_id: int
    has_conflicts: bool = False
    conflict_description: Optional[str] = None

class IndependenceCheckOut(IndependenceCheckCreate):
    id: int
    check_date: datetime
    checked_by_user_id: int
    approval_status: str = "Pending"
    
    class Config:
        from_attributes = True

class IncidentCreate(BaseModel):
    engagement_id: str
    issue_description: str = Field(..., max_length=1000)
    remediation_plan: Optional[str] = None

class IncidentUpdate(BaseModel):
    status: Optional[str] = None
    remediation_plan: Optional[str] = None

class IncidentOut(IncidentCreate):
    id: int
    reported_by_user_id: int
    reported_date: datetime
    status: str = "Open"
    
    class Config:
        from_attributes = True

# --- 10b. DOCUMENT MANAGEMENT SCHEMAS ---

class DocumentUpload(BaseModel):
    filename: str
    engagement_id: Optional[str] = None
    document_type: Optional[str] = None
    section_ids: Optional[List[int]] = None  # Optional: Link to sections on upload

class DocumentOut(DocumentUpload):
    id: int
    uploaded_by_id: int
    upload_date: datetime
    version: int
    is_locked: bool = False
    is_superseded: bool = False
    reference_code: Optional[str] = None
    
    class Config:
        from_attributes = True

class AuditSectionBase(BaseModel):
    name: str
    description: Optional[str] = None
    display_order: int = 0

class AuditSectionCreate(AuditSectionBase):
    pass

class AuditSectionOut(AuditSectionBase):
    id: int
    
    class Config:
        from_attributes = True

class DocumentSectionLink(BaseModel):
    document_id: int
    section_id: int
    added_date: datetime
    
    class Config:
        from_attributes = True

class DocumentWithSections(DocumentOut):
    sections: List[AuditSectionOut] = []
    
    class Config:
        from_attributes = True

class ChecklistUpdate(BaseModel):
    item_description: Optional[str] = None
    is_completed: Optional[bool] = None

# --- 11. INTEGRATION & SECURITY SCHEMAS ---

class CredentialCreate(BaseModel):
    system_name: str
    encrypted_key: str = Field(..., description="The key should be encrypted before transmission to the API.")

class CredentialOut(BaseModel):
    id: int
    system_name: str
    status: str
    last_used: Optional[datetime] = None
    
    class Config:
        from_attributes = True
        
class ExternalTimeEntrySync(BaseModel):
    user_email: EmailStr
    engagement_code: str
    hours: float
    work_date: date
    description: str = Field(..., max_length=500)

# --- 12. DETAILED AUDIT TRACKING SCHEMAS ---

class ReviewLogCreate(BaseModel):
    engagement_id: int
    reviewer_user_id: int
    findings: Optional[str] = None

class ReviewLogOut(ReviewLogCreate):
    id: int
    review_date: datetime
    
    class Config:
        from_attributes = True

class ProcedureCreate(BaseModel):
    engagement_id: int
    procedure_code: str
    procedure_name: str
    responsible_user_id: int # Who is assigned this step

class ProcedureUpdate(BaseModel):
    # Used by the user assigned the procedure
    is_completed: bool = False
    completion_comment: Optional[str] = None # Optional, since completion data is handled by the model

class ProcedureOut(BaseModel):
    id: int
    engagement_id: int
    procedure_code: str
    procedure_name: str
    is_completed: bool
    responsible_user_id: Optional[int] = None
    completion_date: Optional[datetime] = None
    
    class Config:
        from_attributes = True
    
class ProcedureReview(BaseModel):
    # Used by the reviewer (Manager/Partner)
    is_approved: bool # True for approval, False for rejection/query
    review_comment: Optional[str] = None

class ProcedureOut(BaseModel):
    id: int
    engagement_id: int
    procedure_code: str
    procedure_name: str
    is_completed: bool
    completion_date: Optional[datetime]
    review_date: Optional[datetime]
    
    class Config:
        from_attributes = True

# --- 12. SYSTEM ADMINISTRATION SCHEMAS ---

# 12a. System Configuration
class SettingUpdate(BaseModel):
    value: str

class SettingOut(BaseModel):
    key: str
    value: str
    data_type: str
    description: Optional[str] = None
    
    class Config:
        from_attributes = True

# 12b. Notifications
class NotificationOut(BaseModel):
    id: int
    user_id: int
    message: str
    is_read: bool
    created_at: datetime
    
    class Config:
        from_attributes = True
        
class NotificationReadUpdate(BaseModel):
    notification_ids: List[int]

# schemas.py - New Document Offline Sync Schemas

class DocumentSyncMetadata(BaseModel):
    """Data structure for metadata updates sent from the mobile client to the server."""
    document_id: int
    client_timestamp: datetime # When the action occurred on the client
    is_read: bool # Example of a status update
    client_annotation: Optional[str] = None # Example of local note
    
class DocumentSyncOut(BaseModel):
    """Response structure for a single synced document."""
    document_id: int
    server_timestamp: datetime
    message: str
    
class DocumentDownloadOut(BaseModel):
    """Data returned when fetching a document's current version metadata."""
    document_id: int
    file_version_hash: str
    file_name: str
    mime_type: str
    
    class Config:
        from_attributes = True

# schemas.py - Schemas for AI and Workflow Automation

# --- 1. AI PREDICTIVE ANALYTICS SCHEMAS ---
class BudgetPredictionIn(BaseModel):
    engagement_code: str
    current_hours: float
    budget_remaining: float

class BudgetPredictionOut(BaseModel):
    engagement_code: str
    likelihood_score: float
    prediction_status: str # HIGH_RISK, MEDIUM_RISK, LOW_RISK
    projected_variance: float
    run_date: date

class BurnoutPredictionIn(BaseModel):
    user_id: int

class BurnoutPredictionOut(BaseModel):
    user_id: int
    risk_score: float
    risk_level: str # HIGH, MEDIUM, LOW
    run_date: date

# --- 2. WORKFLOW AUTOMATION SCHEMAS ---
class WorkflowRuleCreate(BaseModel):
    name: str
    trigger_event: str
    condition_json: Dict[str, Any]
    action_json: Dict[str, Any]

class WorkflowRuleOut(BaseModel):
    id: int
    name: str
    is_active: bool
    trigger_event: str
    created_at: datetime
    
    class Config:
        from_attributes = True

class WorkflowTriggerIn(BaseModel):
    """Used by API modules to trigger the workflow engine."""
    event_type: str
    payload: Dict[str, Any] # The data associated with the event (e.g., new time entry data)

    # schemas.py - Schemas for Client Accounting

# --- CLIENT ACCOUNTING SCHEMAS ---

class ClientAccountCreate(BaseModel):
    client_id: int
    name: str

class ClientAccountOut(BaseModel):
    id: int
    client_id: int
    name: str
    is_active: bool
    
    class Config:
        from_attributes = True

class ClientTransactionCreate(BaseModel):
    transaction_date: datetime
    description: str
    amount: float
    transaction_type: str

class ClientTransactionOut(BaseModel):
    id: int
    account_id: int
    transaction_date: datetime
    description: str
    amount: float
    transaction_type: str
    recorded_at: datetime
    
    class Config:
        from_attributes = True

# schemas.py - Schemas for Trial Balance and Audit Linkage

# --- 1. CHART OF ACCOUNTS SCHEMAS ---
class COAEntryCreate(BaseModel):
    client_account_id: int
    account_number: str
    account_name: str
    account_type: str
    normal_balance: str

class COAEntryOut(BaseModel):
    id: int
    account_number: str
    account_name: str
    account_type: str
    normal_balance: str
    
    class Config:
        from_attributes = True

# --- 2. TRIAL BALANCE SCHEMAS ---
class TrialBalanceLine(BaseModel):
    account_number: str
    account_name: str
    account_type: str
    normal_balance: str
    debit_balance: float
    credit_balance: float

class TrialBalanceOut(BaseModel):
    client_id: int
    as_of_date: date
    lines: List[TrialBalanceLine]
    total_debits: float
    total_credits: float

# schemas.py - New Schemas for Strategic Reporting (Module 21)

from pydantic import BaseModel, Field
from typing import Dict, Any, List, Union
from datetime import datetime

# --- SUB-SCHEMAS FOR ANALYTICS REPORTING ---

class RealizationSummary(BaseModel):
    Realization_Rate: float
    Write_Off_Amount: float

class LowProfitClient(BaseModel):
    Client_Name: str
    Profit_Margin: float
    Collected: float

class HighVarianceEngagement(BaseModel):
    Engagement_ID: str
    Client_Name: str
    Variance_Percent: float

class FindingTrend(BaseModel):
    Finding_Type: str
    Severity: str
    Count: int

class CompetenceMismatchAlert(BaseModel):
    Engagement_ID: str
    Staff_ID: str
    Skill_Score_Audit: int
    Complexity: str

class WorkflowBottleneck(BaseModel):
    mean: float
    max: float
    count: int

class OperationalEfficiencyInsights(BaseModel):
    High_Frequency_Document_Access: List[Dict[str, Any]]
    Security_Alert_Support_Staff_Download: List[Dict[str, Any]]
    Workflow_Stage_Bottlenecks: Dict[str, WorkflowBottleneck]
    Partner_Signoff_Backlog_Alert: List[Dict[str, Union[str, int]]]
    Client_Responsiveness_Average_Days: str
    Slowest_Response_Task: Dict[str, Any]

class QualityAssuranceInsights(BaseModel):
    High_Risk_Findings: List[Dict[str, Any]]
    Finding_Trend_Summary: List[FindingTrend]
    EQR_Review_Summary: Dict[str, Dict[str, Union[int, float]]]
    Independence_Conflict_Alerts: List[Dict[str, Any]]
    Competence_Mismatch_Alerts: List[CompetenceMismatchAlert]

class FirmEconomicsInsights(BaseModel):
    Overall_Utilization_Rate: str
    Realization_Rate_Summary: Dict[str, RealizationSummary]
    Low_Profitability_Clients: List[LowProfitClient]
    High_Budget_Variance_Engagements: List[HighVarianceEngagement]

class DetailedInsights(BaseModel):
    Firm_Economics: FirmEconomicsInsights
    Quality_Assurance: QualityAssuranceInsights
    Operational_Efficiency: OperationalEfficiencyInsights


# --- MAIN REPORT SCHEMA ---
class TCWGReportOut(BaseModel):
    Report_Title: str
    Date_Generated: str
    Executive_Summary_Key_Risks: List[str]
    Detailed_Insights_by_Area: DetailedInsights

# --- 1. CORE MODELS ---

class BaseResponse(BaseModel):
    """Base model for all successful API responses."""
    id: str = Field(..., description="Unique identifier for the resource.")
    created_at: datetime = Field(datetime.now(), description="Creation timestamp.")
    updated_at: datetime = Field(datetime.now(), description="Last updated timestamp.")

# --- 2. AUTHENTICATION & TEAM MODELS ---

class User(BaseResponse):
    """Model for a Staff Member/User."""
    username: str
    email: str
    role: str = Field(..., description="User role (e.g., Admin, Partner, Manager).")
    department: str = Field(..., description="Department (Audit, Tax, Accounting, Advisory, Support).")
    is_active: bool = True
    
class Token(BaseModel):
    """Model for JWT token response."""
    access_token: str
    refresh_token: str
    token_type: str = "bearer"

# --- 3. CLIENT MANAGEMENT MODULE ---

class ContactDetails(BaseModel):
    """Sub-model for contact information."""
    primary_contact_name: str
    phone: str
    email: str
    address: str

class ClientCreate(BaseModel):
    """Input model for POST /api/clients."""
    name: str = Field(..., max_length=150)
    industry: str
    registration_number: Optional[str] = None
    tax_id: str = Field(..., alias="tax_id")
    risk_assessment_score: float = Field(default=0.0, ge=0.0, le=1.0)
    primary_contact: ContactDetails

class Client(ClientCreate, BaseResponse):
    """Full Client Data Structure."""
    corporate_structure: Dict[str, Any] = Field(default={})
    classification: str = Field(default="Private", description="Public/Private, Size, Complexity.")
    compliance_status: str = Field(default="Unknown")
    document_repository_link: Optional[str] = None
    
# --- 4. ENGAGEMENT MODELS (Generic Base) ---

class EngagementCreate(BaseModel):
    """Input model for creating any type of engagement."""
    client_id: str
    department: str
    title: str
    start_date: date
    end_date: date
    status: str = "Planning"
    budget_hours: int = Field(default=0, ge=0)
    
class Engagement(EngagementCreate, BaseResponse):
    """Base model for all Engagements."""
    team_members: List[str] = Field(default_factory=list, description="List of User IDs.")
    
# --- 5. AUDIT SPECIFIC MODELS ---

class AuditFinding(BaseModel):
    """Model for a documented audit finding."""
    title: str
    severity: str = Field(..., description="Low, Medium, High, Significant.")
    description: str
    reference: str = Field(..., description="Reference to workpaper or area.")
    
class AuditEngagement(Engagement):
    """Full Audit Engagement Model."""
    risk_assessment_summary: str
    materiality_calculation: float
    findings: List[AuditFinding] = Field(default_factory=list)
    compliance_tracker: Dict[str, bool] = Field(default={}) # For ISA/GAAS compliance
    
# --- 6. TIME & BILLING MODELS ---

class TimeEntryCreate(BaseModel):
    """Input model for POST /api/time/entries."""
    user_id: str
    engagement_id: str
    date: date
    hours: float = Field(..., gt=0.0, le=24.0)
    description: str
    is_billable: bool = True
    
class TimeEntry(TimeEntryCreate, BaseResponse):
    """Full Time Entry Model."""
    status: str = "Pending Approval"

# --- FIXED ASSETS SCHEMAS ---

class FixedAssetCategoryOut(BaseModel):
    """Fixed Asset Category Response Schema."""
    id: int
    category_name: str
    category_code: str
    chart_of_accounts_code: str
    description: Optional[str] = None
    useful_life_years: int
    salvage_percentage: float
    depreciation_method: str
    
    class Config:
        from_attributes = True

class FixedAssetCreate(BaseModel):
    """Create Fixed Asset Request Schema."""
    asset_name: str
    description: Optional[str] = None
    category_id: int
    acquisition_date: datetime
    acquisition_cost: float = Field(..., gt=0)
    location: Optional[str] = None
    serial_number: Optional[str] = None
    supplier: Optional[str] = None
    invoice_number: Optional[str] = None

class FixedAssetUpdate(BaseModel):
    """Update Fixed Asset Request Schema."""
    location: Optional[str] = None
    asset_status: Optional[str] = None
    notes: Optional[str] = None

class FixedAssetOut(BaseModel):
    """Fixed Asset Response Schema."""
    id: int
    asset_code: str
    asset_name: str
    description: Optional[str] = None
    category_id: int
    acquisition_date: datetime
    acquisition_cost: float
    location: Optional[str] = None
    serial_number: Optional[str] = None
    supplier: Optional[str] = None
    invoice_number: Optional[str] = None
    useful_life_years: int
    salvage_value: float
    depreciable_amount: float
    annual_depreciation: float
    depreciation_method: str
    asset_status: str
    disposal_date: Optional[datetime] = None
    disposal_value: Optional[float] = None
    disposal_notes: Optional[str] = None
    notes: Optional[str] = None
    registration_date: datetime
    last_updated_date: Optional[datetime] = None
    
    class Config:
        from_attributes = True

class FixedAssetDepreciationOut(BaseModel):
    """Fixed Asset Depreciation Response Schema."""
    id: int
    asset_id: int
    period_year: int
    period_month: int
    depreciation_amount: float
    accumulated_depreciation: float
    book_value: float
    recorded_date: datetime
    
    class Config:
        from_attributes = True

class FixedAssetRegisterSummary(BaseModel):
    """Fixed Asset Register Summary."""
    total_assets: int
    active_assets: int
    total_acquisition_cost: float
    total_accumulated_depreciation: float
    total_book_value: float

class FixedAssetSummaryByCategory(BaseModel):
    """Fixed Assets Summary by Category."""
    category_id: int
    category_name: str
    category_code: str
    chart_of_accounts_code: str
    number_of_assets: int
    total_acquisition_cost: float
    total_accumulated_depreciation: float
    total_book_value: float
    depreciation_method: str
    useful_life_years: int
# --- BANK RECONCILIATION SCHEMAS ---

class BankStatementCreate(BaseModel):
    transaction_date: datetime
    description: str
    debit_amount: Optional[float] = None
    credit_amount: Optional[float] = None
    running_balance: float
    bank_reference: Optional[str] = None

class BankStatementOut(BankStatementCreate):
    id: int
    reconciliation_id: int
    
    class Config:
        from_attributes = True

class InvoiceReconciliationCreate(BaseModel):
    invoice_id: int
    engagement_id: str
    match_status: str = "UNMATCHED"
    matched_amount: Optional[float] = None
    notes: Optional[str] = None

class InvoiceReconciliationOut(InvoiceReconciliationCreate):
    id: int
    bank_reconciliation_id: int
    matched_date: Optional[datetime] = None
    
    class Config:
        from_attributes = True

class BankReconciliationCreate(BaseModel):
    reconciliation_period_start: datetime
    reconciliation_period_end: datetime
    bank_statement_file_type: str = Field(..., description="EXCEL, CSV, PDF, or SCANNED_PDF")
    total_bank_balance: float
    notes: Optional[str] = None

class BankReconciliationOut(BankReconciliationCreate):
    id: int
    reconciliation_date: datetime
    bank_statement_filename: Optional[str] = None
    bank_statement_file_path: Optional[str] = None
    total_invoiced_amount: float
    reconciliation_status: str
    discrepancy_amount: Optional[float] = None
    created_by_user_id: int
    last_reviewed_by_user_id: Optional[int] = None
    last_reviewed_date: Optional[datetime] = None
    invoice_reconciliations: List[InvoiceReconciliationOut] = []
    
    class Config:
        from_attributes = True

class BankReconciliationUpdate(BaseModel):
    reconciliation_status: Optional[str] = None
    notes: Optional[str] = None
    discrepancy_amount: Optional[float] = None

class BankReconciliationSummary(BaseModel):
    """Summary view of reconciliation results"""
    reconciliation_id: int
    period: str
    total_bank_balance: float
    total_invoiced_amount: float
    matched_invoices: int
    unmatched_invoices: int
    partial_matches: int
    reconciliation_status: str
    discrepancy_amount: Optional[float] = None
    discrepancy_percentage: Optional[float] = None


# --- FIELD VISIT / OUT OF OFFICE SCHEMAS ---

class FieldVisitBase(BaseModel):
    """Base schema for field visit requests"""
    visit_date: date
    departure_time: str = Field(..., pattern=r"^\d{2}:\d{2}$", example="09:00")
    expected_return_time: str = Field(..., pattern=r"^\d{2}:\d{2}$", example="17:00")
    destination: str = Field(..., min_length=5, max_length=500)
    visit_purpose: str = Field(..., min_length=10, max_length=2000)
    client_id: Optional[int] = None
    client_name: Optional[str] = None
    engagement_id: Optional[str] = None
    engagement_code: Optional[str] = None
    transport_required: bool = False
    transport_mode: Optional[str] = None
    mileage_km: Optional[float] = None

class FieldVisitCreate(FieldVisitBase):
    """Schema for creating a field visit request"""
    transport_allowance_requested: Optional[float] = 0.0
    fuel_advance_requested: Optional[float] = 0.0
    other_expenses_estimated: Optional[float] = 0.0
    expense_description: Optional[str] = None

class FieldVisitUpdate(BaseModel):
    """Schema for updating field visit after completion"""
    actual_transport_cost: Optional[float] = None
    actual_other_expenses: Optional[float] = None
    actual_hours_spent: Optional[float] = None
    billable_hours: Optional[float] = None
    visit_notes: Optional[str] = None
    follow_up_required: bool = False
    follow_up_notes: Optional[str] = None

class FieldVisitOut(FieldVisitBase):
    """Schema for field visit response"""
    id: int
    visit_id: str
    user_id: int
    transport_allowance_requested: float
    fuel_advance_requested: float
    other_expenses_estimated: float
    status: str
    submitted_at: datetime
    approved_by: Optional[int] = None
    approved_at: Optional[datetime] = None
    rejection_reason: Optional[str] = None
    actual_transport_cost: Optional[float] = None
    actual_other_expenses: Optional[float] = None
    total_actual_cost: Optional[float] = None
    actual_hours_spent: Optional[float] = None
    billable_hours: Optional[float] = None
    completed_at: Optional[datetime] = None
    bolt_ride_used: Optional[bool] = False
    bolt_ride_id: Optional[str] = None
    bolt_ride_cost: Optional[float] = None
    bolt_integration_status: Optional[str] = None
    
    class Config:
        from_attributes = True

class FieldVisitSummary(BaseModel):
    """Summary of field visit for reports"""
    visit_id: str
    visit_date: date
    staff_name: str
    destination: str
    client_name: Optional[str]
    engagement_code: Optional[str]
    transport_cost: float
    other_expenses: float
    total_cost: float
    hours_spent: Optional[float]
    status: str


# --- BOLT RIDE INTEGRATION SCHEMAS ---

class BoltRideBase(BaseModel):
    """Base schema for Bolt ride integration"""
    bolt_order_id: str
    ride_date: date
    pickup_location: str
    dropoff_location: str
    ride_cost: float
    ride_distance_km: Optional[float] = None
    ride_duration_minutes: Optional[int] = None

class BoltRideCreate(BoltRideBase):
    """Schema for linking Bolt ride"""
    field_visit_id: Optional[int] = None
    engagement_code: Optional[str] = None
    ride_purpose: Optional[str] = None

class BoltRideOut(BoltRideBase):
    """Schema for Bolt ride response"""
    id: int
    user_id: int
    staff_name: str
    staff_email: str
    staff_phone: Optional[str]
    bolt_company_url: str
    engagement_code: Optional[str]
    engagement_id: Optional[str]
    client_id: Optional[int]
    client_name: Optional[str]
    ride_month: int
    ride_year: int
    billing_period: str
    integration_status: str
    linked_at: Optional[datetime]
    verified_at: Optional[datetime]
    allocated_to_client: bool
    billable_amount: Optional[float]
    
    class Config:
        from_attributes = True

class BoltMonthlyReportOut(BaseModel):
    """Schema for Bolt monthly report"""
    id: int
    report_month: int
    report_year: int
    billing_period: str
    user_id: Optional[int]
    staff_name: Optional[str]
    total_rides: int
    total_cost: float
    total_distance_km: float
    engagement_breakdown: Optional[str]
    client_breakdown: Optional[str]
    report_status: str
    billable_amount: float
    generated_at: datetime
    
    class Config:
        from_attributes = True


# --- CASH MANAGEMENT SCHEMAS ---

class CashReceiptBase(BaseModel):
    """Base schema for cash receipts"""
    date_received: date
    client_code: str = Field(..., min_length=1, max_length=50)
    amount: float = Field(..., gt=0, description="Amount received")
    payment_method: str = Field(..., description="CASH or MPESA")
    mpesa_reference: Optional[str] = None
    notes: Optional[str] = None

class CashReceiptCreate(CashReceiptBase):
    """Schema for creating cash receipt"""
    pass

class CashReceiptOut(CashReceiptBase):
    """Schema for cash receipt response"""
    id: int
    receipt_number: str
    client_id: Optional[int]
    client_name: str
    engagement_code: str
    received_by: int
    received_by_name: str
    created_at: datetime
    
    class Config:
        from_attributes = True

class ChartOfAccountBase(BaseModel):
    """Base schema for chart of accounts"""
    account_code: str = Field(..., min_length=3, max_length=20)
    account_name: str = Field(..., min_length=1, max_length=200)
    account_type: str = Field(..., description="ASSET, LIABILITY, EQUITY, REVENUE, EXPENSE")
    account_category: str = Field(..., description="Specific category within type")
    parent_account_code: Optional[str] = None

class ChartOfAccountCreate(ChartOfAccountBase):
    """Schema for creating chart of account"""
    pass

class ChartOfAccountOut(ChartOfAccountBase):
    """Schema for chart of account response"""
    id: int
    is_active: bool
    created_at: datetime
    
    class Config:
        from_attributes = True

class PettyCashPaymentBase(BaseModel):
    """Base schema for petty cash payments"""
    date_of_payment: date
    payee: str = Field(..., min_length=1, max_length=200)
    pv_number: str = Field(..., min_length=1, max_length=50, description="Payment Voucher Number")
    amount: float = Field(..., gt=0, description="Payment amount")
    reason: str = Field(..., min_length=5, max_length=500, description="Reason for payment")
    account_code: Optional[str] = Field(None, description="Chart of account code")

class PettyCashPaymentCreate(PettyCashPaymentBase):
    """Schema for creating petty cash payment"""
    pass

class PettyCashPaymentOut(PettyCashPaymentBase):
    """Schema for petty cash payment response"""
    id: int
    payment_number: str
    account_name: Optional[str] = None
    paid_by: int
    paid_by_name: str
    created_at: datetime
    
    class Config:
        from_attributes = True

class CashReceiptSummary(BaseModel):
    """Summary schema for cash receipts"""
    total_receipts: int
    total_amount: float
    cash_amount: float
    mpesa_amount: float
    period: str

class PettyCashSummary(BaseModel):
    """Summary schema for petty cash payments"""
    total_payments: int
    total_amount: float
    period: str
    account_breakdown: List[dict]


# =============================================================================
# CLIENT PORTAL & CORRESPONDENCE SCHEMAS
# =============================================================================

class ClientPortalUserBase(BaseModel):
    """Base schema for client portal users"""
    client_id: int
    email: str = Field(..., description="Client contact email")
    contact_name: str = Field(..., description="Name of client contact")
    contact_title: Optional[str] = None
    phone_number: Optional[str] = None
    access_level: str = Field("VIEWER", description="VIEWER or EDITOR")

class ClientPortalUserCreate(ClientPortalUserBase):
    """Schema for creating portal user"""
    pass

class ClientPortalUserOut(ClientPortalUserBase):
    """Schema for portal user response"""
    id: int
    portal_login_token: str
    date_invited: datetime
    date_accepted: Optional[datetime] = None
    is_active: bool
    date_deactivated: Optional[datetime] = None
    
    class Config:
        from_attributes = True


class PortalCorrespondenceBase(BaseModel):
    """Base schema for correspondence tracking"""
    engagement_id: str
    correspondence_type: str = Field(..., description="EMAIL, MEETING, DOCUMENT_EXCHANGE, QUERY, UPDATE")
    subject: str
    message: str
    from_party: str = Field("TEAM", description="CLIENT or TEAM")
    attachments: Optional[List[str]] = None
    is_visible_to_client: bool = True

class PortalCorrespondenceCreate(PortalCorrespondenceBase):
    """Schema for creating correspondence record"""
    pass

class PortalCorrespondenceOut(PortalCorrespondenceBase):
    """Schema for correspondence response"""
    id: int
    client_id: int
    logged_at: datetime
    logged_by_user_id: int
    
    class Config:
        from_attributes = True


class ClientFeedbackBase(BaseModel):
    """Base schema for client feedback"""
    engagement_id: str
    overall_rating: int = Field(..., ge=1, le=5, description="Overall rating 1-5")
    service_quality_rating: int = Field(..., ge=1, le=5)
    staff_professionalism_rating: int = Field(..., ge=1, le=5)
    delivery_timeliness_rating: int = Field(..., ge=1, le=5)
    communication_rating: int = Field(..., ge=1, le=5)
    value_for_money_rating: int = Field(..., ge=1, le=5)
    comment: Optional[str] = None
    would_recommend: bool = True
    submission_method: str = Field("PORTAL", description="PORTAL, EMAIL, PHONE, IN_PERSON")

class ClientFeedbackCreate(ClientFeedbackBase):
    """Schema for submitting feedback"""
    pass

class ClientFeedbackOut(ClientFeedbackBase):
    """Schema for feedback response"""
    id: int
    client_id: int
    submitted_by_user_id: int
    submitted_at: datetime
    
    class Config:
        from_attributes = True


class EngagementTeamAssessmentBase(BaseModel):
    """Base schema for team assessment"""
    engagement_id: str
    client_feedback_rating: Optional[int] = None
    service_quality_score: Optional[int] = None
    professionalism_score: Optional[int] = None
    communication_score: Optional[int] = None
    correspondence_timeliness: Optional[str] = None
    total_correspondence_count: int = 0
    team_collaboration_notes: Optional[str] = None
    strengths: Optional[str] = None
    improvement_areas: Optional[str] = None
    overall_assessment: Optional[str] = None
    recommendation_for_future_engagement: Optional[str] = None

class EngagementTeamAssessmentOut(EngagementTeamAssessmentBase):
    """Schema for assessment response"""
    id: int
    client_id: int
    assessment_date: datetime
    assessed_by_user_id: int
    
    class Config:
        from_attributes = True


# =============================================================================
# JOURNAL ENTRY & ACCOUNTING SCHEMAS
# =============================================================================

class JournalEntryLineCreate(BaseModel):
    """Schema for creating journal entry lines"""
    line_number: int
    account_code: str
    account_name: str
    debit_amount: float = 0.0
    credit_amount: float = 0.0
    description: str
    cost_center: Optional[str] = None
    project_code: Optional[str] = None
    department: Optional[str] = None

class JournalEntryLineOut(JournalEntryLineCreate):
    """Schema for journal entry line response"""
    id: int
    journal_entry_id: int
    
    class Config:
        from_attributes = True

class JournalEntryCreate(BaseModel):
    """Schema for creating journal entries"""
    client_id: int
    engagement_id: str
    journal_date: date
    reference: Optional[str] = None
    description: str
    journal_type: str = "ADJUSTMENT"
    period_end_date: date
    lines: List[JournalEntryLineCreate]

class JournalEntryOut(BaseModel):
    """Schema for journal entry response"""
    id: int
    journal_number: str
    client_id: int
    engagement_id: str
    journal_date: datetime
    reference: Optional[str] = None
    description: str
    journal_type: str
    period_end_date: date
    total_debits: float
    total_credits: float
    status: str
    prepared_by_user_id: int
    prepared_date: datetime
    lines: List[JournalEntryLineOut] = []
    
    class Config:
        from_attributes = True


# ==================================================================================
# GUEST PORTAL SCHEMAS - External Access Management
# ==================================================================================

class GuestPortalAccessBase(BaseModel):
    """Base schema for guest portal access"""
    guest_email: EmailStr
    guest_name: str = Field(..., min_length=1, description="Guest's full name")
    guest_title: Optional[str] = Field(None, description="Guest's title (e.g., External Auditor)")
    reason: str = Field(..., min_length=5, description="Reason for access (e.g., ISO compliance review)")


class GuestPortalAccessCreate(GuestPortalAccessBase):
    """Schema for creating guest portal access"""
    engagement_id: str = Field(..., description="Engagement ID (e.g., A2025-ABC123)")
    expiration_date: datetime = Field(..., description="When guest access expires")


class GuestPortalAccessOut(GuestPortalAccessBase):
    """Schema for guest portal access response"""
    id: int
    engagement_id: str
    access_token: str
    expiration_date: datetime
    is_active: bool
    date_added: datetime
    date_revoked: Optional[datetime] = None
    
    class Config:
        from_attributes = True


class GuestDocumentViewOut(BaseModel):
    """Schema for guest document view audit log"""
    id: int
    guest_access_id: int
    document_id: int
    document_name: str
    view_timestamp: datetime
    view_duration_seconds: Optional[int] = None
    
    class Config:
        from_attributes = True


class GuestAccessAuditOut(BaseModel):
    """Schema for guest access audit trail"""
    id: int
    guest_access_id: int
    action: str
    resource_type: Optional[str] = None
    resource_id: Optional[str] = None
    access_timestamp: datetime
    ip_address: Optional[str] = None
    
    class Config:
        from_attributes = True


# ==================================================================================
# CLIENT REVIEW PORTAL SCHEMAS - Work Review & Feedback
# ==================================================================================

class ClientReviewCommentBase(BaseModel):
    """Base schema for client review comments"""
    review_id: int = Field(..., description="Review ID this comment belongs to")
    service_category: str = Field(..., description="HR_SERVICES, ACCOUNTING, AUDIT, TAX, ADVISORY")
    work_item_description: str = Field(..., min_length=10, description="What work item is being reviewed")
    comment_text: str = Field(..., min_length=10, description="The review comment or suggestion")
    addressed_to: Optional[str] = Field(None, description="Who this comment is addressed to (role or person name)")
    priority: str = Field("NORMAL", description="LOW, NORMAL, HIGH, CRITICAL")
    attachment_url: Optional[str] = Field(None, description="URL to attachment if any")
    is_internal_note: bool = Field(False, description="If true, only team can see")


class ClientReviewCommentCreate(ClientReviewCommentBase):
    """Schema for creating client review comment"""
    pass


class ClientReviewCommentOut(ClientReviewCommentBase):
    """Schema for client review comment response"""
    id: int
    reviewed_by_user_id: int
    reviewed_by_name: str
    created_at: datetime
    updated_at: Optional[datetime] = None
    status: str = Field("PENDING", description="PENDING, ACKNOWLEDGED, IN_PROGRESS, RESOLVED, REJECTED")
    
    class Config:
        from_attributes = True


class ClientWorkReviewBase(BaseModel):
    """Base schema for client work review"""
    engagement_id: str = Field(..., description="Engagement ID")
    service_category: str = Field(..., description="HR_SERVICES, ACCOUNTING, AUDIT, TAX, ADVISORY")
    review_period_start: date = Field(..., description="Start date of work being reviewed")
    review_period_end: date = Field(..., description="End date of work being reviewed")
    overall_satisfaction: Optional[int] = Field(None, ge=1, le=5, description="Overall satisfaction 1-5")
    general_comments: Optional[str] = Field(None, description="General comments on the work")
    strengths: Optional[str] = Field(None, description="What was done well")
    areas_for_improvement: Optional[str] = Field(None, description="Areas that can be improved")
    has_concerns: bool = Field(False, description="Does client have concerns?")
    concerns_description: Optional[str] = Field(None, description="Description of concerns if any")


class ClientWorkReviewCreate(ClientWorkReviewBase):
    """Schema for creating client work review"""
    pass


class ClientWorkReviewUpdate(BaseModel):
    """Schema for updating client work review"""
    overall_satisfaction: Optional[int] = None
    general_comments: Optional[str] = None
    strengths: Optional[str] = None
    areas_for_improvement: Optional[str] = None
    has_concerns: Optional[bool] = None
    concerns_description: Optional[str] = None


class ClientWorkReviewOut(ClientWorkReviewBase):
    """Schema for client work review response"""
    id: int
    client_id: int
    engagement_id: str
    review_status: str = Field("OPEN", description="OPEN, UNDER_REVIEW, SUBMITTED, CLOSED")
    submitted_date: Optional[datetime] = None
    submitted_by_user_id: Optional[int] = None
    created_at: datetime
    updated_at: Optional[datetime] = None
    comments: List[ClientReviewCommentOut] = []
    total_comments: int = 0
    pending_comments: int = 0
    resolved_comments: int = 0
    
    class Config:
        from_attributes = True


class ClientReviewResponseBase(BaseModel):
    """Base schema for team response to client review"""
    comment_id: int = Field(..., description="Comment ID being responded to")
    response_text: str = Field(..., min_length=10, description="Team's response")
    action_taken: Optional[str] = Field(None, description="Action taken in response")
    requires_follow_up: bool = Field(False, description="Does this require follow-up?")
    follow_up_date: Optional[datetime] = Field(None, description="When follow-up is scheduled")


class ClientReviewResponseCreate(ClientReviewResponseBase):
    """Schema for creating team response"""
    pass


class ClientReviewResponseOut(ClientReviewResponseBase):
    """Schema for team response output"""
    id: int
    responded_by_user_id: int
    responded_by_name: str
    response_date: datetime
    
    class Config:
        from_attributes = True


class ClientReviewSummaryOut(BaseModel):
    """Schema for client review summary report"""
    engagement_id: str
    client_id: int
    total_reviews: int
    open_reviews: int
    submitted_reviews: int
    closed_reviews: int
    total_comments: int
    pending_comments: int
    resolved_comments: int
    by_category: dict = {}
    average_satisfaction: Optional[float] = None
    last_review_date: Optional[datetime] = None
    next_review_date: Optional[datetime] = None


# ==================================================================================
# ADDITIONAL CLIENT REVIEW SCHEMAS - Used by client_review_portal.py router
# ==================================================================================

class ClientReviewCreate(BaseModel):
    """Schema for creating a new client review"""
    engagement_id: str = Field(..., description="Engagement ID")
    service_type: str = Field(..., description="Service type being reviewed (Accounting, HR Services, Tax, etc.)")
    scope_of_review: str = Field(..., description="Detailed scope of what will be reviewed")
    review_deadline: datetime = Field(..., description="Deadline for client to submit comments")

class ClientReviewUpdate(BaseModel):
    """Schema for updating client review"""
    scope_of_review: Optional[str] = None
    review_deadline: Optional[datetime] = None
    status: Optional[str] = None

class ClientReviewOut(BaseModel):
    """Schema for client review response"""
    id: int
    engagement_id: str
    client_id: int
    service_type: str
    scope_of_review: str
    review_code: str
    review_deadline: datetime
    initiated_by_user_id: int
    initiated_at: datetime
    status: str
    total_comments: int = 0
    total_responses: int = 0
    last_modified_at: Optional[datetime] = None
    last_modified_by_user_id: Optional[int] = None
    
    class Config:
        from_attributes = True

class ReviewCommentCreate(BaseModel):
    """Schema for creating a review comment"""
    comment_type: str = Field(..., description="Type: Feedback, Suggestion, Issue, Clarification")
    comment_text: str = Field(..., min_length=5, description="The comment")
    work_area: str = Field(..., description="Area of work being commented on")
    addressed_to_role: Optional[str] = Field(None, description="Role it's addressed to")
    addressed_to_user_id: Optional[int] = Field(None, description="User it's addressed to")
    priority: str = Field("Medium", description="Priority: Low, Medium, High, Critical")

class ReviewCommentOut(ReviewCommentCreate):
    """Schema for review comment response"""
    id: int
    review_id: int
    engagement_id: str
    client_id: int
    submitted_by_user_id: int
    submitted_at: datetime
    status: str
    
    class Config:
        from_attributes = True

class ReviewResponseCreate(BaseModel):
    """Schema for creating a response to a comment"""
    response_text: str = Field(..., min_length=5, description="The response")
    action_taken: str = Field(..., description="Action taken: Accepted, Declined, Clarified, Modified")
    modifications_made: Optional[str] = Field(None, description="Description of modifications")

class ReviewResponseOut(ReviewResponseCreate):
    """Schema for response output"""
    id: int
    comment_id: int
    review_id: int
    engagement_id: str
    client_id: int
    responded_by_user_id: int
    responded_at: datetime
    response_status: str
    last_modified_at: Optional[datetime] = None
    last_modified_by_user_id: Optional[int] = None
    acknowledged_at: Optional[datetime] = None
    acknowledged_by_user_id: Optional[int] = None
    
    class Config:
        from_attributes = True

class ReviewSummaryOut(BaseModel):
    """Schema for review summary"""
    review_id: int
    review_code: str
    engagement_id: str
    service_type: str
    status: str
    total_comments: int = 0
    total_responses: int = 0
    comments_by_type: dict = {}
    comments_by_priority: dict = {}
    comments_by_status: dict = {}
    responses_by_action: dict = {}
    critical_issues_count: int = 0
    critical_issues: List[dict] = []
    initiated_at: datetime
    review_deadline: datetime
    completion_percentage: int = 0


# ==================================================================================
# TENDER APPLICATION SCHEMAS
# ==================================================================================

class TenderApplicationBase(BaseModel):
    """Base schema for tender applications"""
    tender_name: str = Field(..., min_length=5, max_length=500, description="Name/Title of tender")
    tender_description: Optional[str] = Field(None, description="Detailed description of tender")
    tender_date: date = Field(..., description="Date tender was announced/issued")
    submission_date: date = Field(..., description="Deadline for tender submission")
    prepared_by_user_id: int = Field(..., description="User ID who prepared the application")
    estimated_value: float = Field(..., gt=0, description="Estimated tender value in currency units")
    tender_category: str = Field(..., description="Category: Audit, Tax, Advisory, Accounting, HR Services, Other")

class TenderApplicationCreate(TenderApplicationBase):
    """Schema for creating tender application"""
    pass

class TenderApplicationUpdate(BaseModel):
    """Schema for updating tender application"""
    tender_name: Optional[str] = None
    tender_description: Optional[str] = None
    submission_date: Optional[date] = None
    estimated_value: Optional[float] = None
    tender_category: Optional[str] = None
    notes: Optional[str] = None

class TenderApplicationOut(TenderApplicationBase):
    """Schema for tender application response"""
    id: int
    tender_code: str = Field(..., description="Auto-generated tender code (e.g., TND-2025-001)")
    application_status: str = Field(..., description="Status: Draft, Submitted, Won, Lost, Withdrawn, Cancelled")
    outcome: Optional[str] = Field(None, description="Win or Lost")
    outcome_date: Optional[datetime] = None
    outcome_notes: Optional[str] = None
    created_at: datetime
    updated_at: Optional[datetime] = None
    total_cost: float = 0.0
    payment_voucher_links: int = 0
    
    class Config:
        from_attributes = True

class TenderCostBase(BaseModel):
    """Base schema for tender costs"""
    tender_application_id: int = Field(..., description="Tender application ID")
    cost_type: str = Field(..., description="Type: Solicitation, Facilitation, Personnel, Travel, Materials, Other")
    amount: float = Field(..., gt=0, description="Cost amount")
    description: str = Field(..., min_length=5, max_length=500, description="Detailed description of cost")
    incurred_date: date = Field(..., description="Date cost was incurred")

class TenderCostCreate(TenderCostBase):
    """Schema for creating tender cost"""
    payment_voucher_id: Optional[int] = Field(None, description="Link to payment voucher if paid")

class TenderCostUpdate(BaseModel):
    """Schema for updating tender cost"""
    amount: Optional[float] = None
    description: Optional[str] = None
    cost_type: Optional[str] = None
    payment_voucher_id: Optional[int] = None

class TenderCostOut(TenderCostBase):
    """Schema for tender cost response"""
    id: int
    tender_application_id: int
    payment_voucher_id: Optional[int] = None
    payment_voucher_number: Optional[str] = None
    created_at: datetime
    updated_at: Optional[datetime] = None
    
    class Config:
        from_attributes = True

class TenderPaymentLinkBase(BaseModel):
    """Base schema for linking tender to payment"""
    tender_application_id: int = Field(..., description="Tender application ID")
    payment_voucher_id: int = Field(..., description="Payment voucher ID")
    cost_amount: float = Field(..., gt=0, description="Cost amount being linked")
    payment_reference: str = Field(..., min_length=5, description="Payment reference or memo")
    link_date: datetime = Field(..., description="Date payment was recorded")

class TenderPaymentLinkCreate(TenderPaymentLinkBase):
    """Schema for creating tender payment link"""
    pass

class TenderPaymentLinkOut(TenderPaymentLinkBase):
    """Schema for tender payment link response"""
    id: int
    linked_by_user_id: int
    payment_voucher_number: Optional[str] = None
    cash_receipt_number: Optional[str] = None
    
    class Config:
        from_attributes = True

class TenderDocumentBase(BaseModel):
    """Base schema for tender documents"""
    tender_application_id: int = Field(..., description="Tender application ID")
    document_type: str = Field(..., description="Type: Tender Documents, Proposal, Quote, Invoice, Response, Other")
    document_name: str = Field(..., min_length=5, max_length=300, description="Document name/title")
    document_path: str = Field(..., description="File path or document reference")
    uploaded_date: datetime = Field(..., description="When document was uploaded")

class TenderDocumentCreate(TenderDocumentBase):
    """Schema for creating tender document record"""
    pass

class TenderDocumentOut(TenderDocumentBase):
    """Schema for tender document response"""
    id: int
    uploaded_by_user_id: int
    file_size: Optional[int] = None
    
    class Config:
        from_attributes = True

class TenderApplicationSummaryOut(BaseModel):
    """Schema for tender application summary"""
    id: int
    tender_code: str
    tender_name: str
    tender_category: str
    submission_date: date
    application_status: str
    outcome: Optional[str] = None
    outcome_date: Optional[datetime] = None
    estimated_value: float
    total_cost: float
    profit_loss: float
    prepared_by: str
    total_costs_linked: int
    total_payment_vouchers: int
    created_at: datetime

class TenderAnalyticsOut(BaseModel):
    """Schema for tender analytics"""
    total_applications: int
    total_won: int
    total_lost: int
    win_rate: float
    total_value: float
    total_costs: float
    average_cost_per_tender: float
    by_category: dict = {}
    by_status: dict = {}

# Alias for backward compatibility
TenderSummaryOut = TenderApplicationSummaryOut


# ==================================================================================
# DOCUMENT DISPATCH & RECEIPT SCHEMAS
# ==================================================================================

class DocumentDispatchBase(BaseModel):
    """Base schema for document dispatch"""
    client_id: int = Field(..., description="Client ID")
    engagement_id: Optional[str] = Field(None, description="Engagement ID if applicable")
    document_name: str = Field(..., min_length=3, description="Document name/description")
    document_type: str = Field(..., description="TENDER, REPORT, PROPOSAL, CONTRACT, COMPLIANCE, SUPPORT, OTHER")
    dispatch_destination: str = Field(..., description="Where document is being sent")
    dispatch_method: str = Field(..., description="HAND_DELIVERY, COURIER, EMAIL, EMAIL_WITH_RECEIPT, POSTAL, OTHER")
    recipient_name: Optional[str] = Field(None, description="Name of recipient")
    recipient_contact: Optional[str] = Field(None, description="Email/phone of recipient")
    expected_receipt_date: Optional[datetime] = Field(None)
    quantity: int = Field(1, ge=1, description="Number of copies")
    document_description: Optional[str] = None
    reference_number: Optional[str] = None

class DocumentDispatchCreate(DocumentDispatchBase):
    """Schema for creating document dispatch"""
    prepared_by_user_id: int = Field(..., description="User who prepared document")
    dispatched_by_user_id: int = Field(..., description="User who dispatched document")
    tracking_number: Optional[str] = None

class DocumentDispatchUpdate(BaseModel):
    """Schema for updating document dispatch"""
    document_name: Optional[str] = None
    dispatch_destination: Optional[str] = None
    recipient_name: Optional[str] = None
    expected_receipt_date: Optional[datetime] = None
    tracking_number: Optional[str] = None

class DocumentDispatchReceiveUpdate(BaseModel):
    """Schema for recording receipt of dispatched document"""
    received_by_user_id: int = Field(..., description="Officer who received document")
    receipt_notes: Optional[str] = Field(None, max_length=1000)

class DocumentDispatchOut(DocumentDispatchBase):
    """Schema for document dispatch response"""
    id: int
    dispatch_date: datetime
    prepared_by_user_id: int
    dispatched_by_user_id: int
    status: str
    actual_receipt_date: Optional[datetime] = None
    received_by_user_id: Optional[int] = None
    receipt_confirmation_date: Optional[datetime] = None
    tracking_number: Optional[str] = None
    created_at: datetime
    updated_at: Optional[datetime] = None
    
    class Config:
        from_attributes = True


class DocumentReceiptBase(BaseModel):
    """Base schema for document receipt"""
    client_id: int = Field(..., description="Client ID")
    engagement_id: Optional[str] = Field(None, description="Engagement ID if applicable")
    document_name: str = Field(..., min_length=3, description="Document name/description")
    document_type: str = Field(..., description="TENDER, REPORT, PROPOSAL, CONTRACT, COMPLIANCE, SUPPORT, OTHER")
    received_from: str = Field(..., description="Where document came from")
    receipt_method: str = Field(..., description="HAND_DELIVERY, COURIER, EMAIL, POSTAL, OTHER")
    sender_name: str = Field(..., description="Name of person who sent document")
    sender_contact: Optional[str] = Field(None, description="Email/phone of sender")
    quantity_received: int = Field(1, ge=1, description="Number of items received")
    document_condition: Optional[str] = Field(None, description="EXCELLENT, GOOD, FAIR, DAMAGED, INCOMPLETE")
    document_description: Optional[str] = None
    reference_number: Optional[str] = None
    receipt_notes: Optional[str] = None
    action_required: bool = Field(False, description="Whether action is required")
    action_notes: Optional[str] = None

class DocumentReceiptCreate(DocumentReceiptBase):
    """Schema for creating document receipt"""
    received_by_user_id: int = Field(..., description="Officer in charge who received")
    dispatch_id: Optional[int] = Field(None, description="Link to dispatch record if applicable")
    tracking_number: Optional[str] = None

class DocumentReceiptUpdate(BaseModel):
    """Schema for updating document receipt"""
    document_condition: Optional[str] = None
    receipt_status: Optional[str] = None
    filing_location: Optional[str] = None
    action_required: Optional[bool] = None
    action_notes: Optional[str] = None
    receipt_notes: Optional[str] = None

class DocumentReceiptFileUpdate(BaseModel):
    """Schema for archiving document receipt"""
    filing_location: str = Field(..., description="Where document is filed")
    archived_notes: Optional[str] = None

class DocumentReceiptOut(DocumentReceiptBase):
    """Schema for document receipt response"""
    id: int
    receipt_date: datetime
    received_by_user_id: int
    receipt_status: str
    filing_location: Optional[str] = None
    archived_date: Optional[datetime] = None
    tracking_number: Optional[str] = None
    created_at: datetime
    updated_at: Optional[datetime] = None
    
    class Config:
        from_attributes = True


class DocumentMovementSummaryOut(BaseModel):
    """Schema for document movement summary"""
    client_id: int
    client_name: str
    total_dispatched: int
    total_received: int
    pending_receipt: int
    received_documents: int
    document_types: dict = {}
    by_dispatch_method: dict = {}
    by_receipt_method: dict = {}
    by_status: dict = {}
    last_dispatch_date: Optional[datetime] = None
    last_receipt_date: Optional[datetime] = None

class DocumentTrackingOut(BaseModel):
    """Schema for document tracking"""
    dispatch_id: int
    client_id: int
    client_name: str
    document_name: str
    document_type: str
    dispatch_date: datetime
    dispatch_method: str
    expected_receipt_date: Optional[datetime] = None
    actual_receipt_date: Optional[datetime] = None
    status: str
    prepared_by: str
    dispatched_by: str
    received_by: Optional[str] = None
    tracking_number: Optional[str] = None
    days_in_transit: Optional[int] = None


# --- 22. DISPATCH TRACKING SCHEMAS (Mobile App) ---

class DispatchTrackingBase(BaseModel):
    """Base schema for dispatch tracking"""
    dispatch_id: int = Field(..., description="ID of document dispatch")
    confirmation_notes: Optional[str] = Field(None, max_length=500, description="Special handling notes")
    expected_delivery_date: Optional[datetime] = Field(None, description="When delivery is expected")
    expected_delivery_time_window: Optional[str] = Field(None, description="Expected time window (e.g., 9:00 AM - 5:00 PM)")

class DispatchTrackingCreate(DispatchTrackingBase):
    """Schema for creating dispatch tracking"""
    staff_user_id: int = Field(..., description="Staff member ID confirming dispatch")
    device_location: Optional[str] = Field(None, description="GPS location where confirmed")

class DispatchTrackingUpdate(BaseModel):
    """Schema for updating dispatch tracking"""
    status: Optional[str] = Field(None, description="PENDING_CONFIRMATION, SECURELY_DISPATCHED, IN_TRANSIT, DELIVERY_CONFIRMED, FAILED")
    confirmation_date: Optional[datetime] = Field(None)
    confirmation_notes: Optional[str] = None
    expected_delivery_date: Optional[datetime] = None
    expected_delivery_time_window: Optional[str] = None

class DispatchTrackingConfirmation(BaseModel):
    """Schema for staff confirming secure dispatch via mobile app"""
    staff_user_id: int = Field(..., description="Staff member confirming")
    confirmation_notes: Optional[str] = Field(None, max_length=500, description="Notes about dispatch (special handling, etc.)")
    device_location: Optional[str] = Field(None, description="GPS location where dispatch confirmed")
    expected_delivery_date: Optional[datetime] = Field(None)
    expected_delivery_time_window: Optional[str] = Field(None, description="e.g., '9:00 AM - 5:00 PM'")

class DispatchTrackingOut(DispatchTrackingBase):
    """Schema for dispatch tracking response"""
    id: int
    client_id: int
    status: str
    staff_user_id: int
    confirmation_date: Optional[datetime] = None
    device_location: Optional[str] = None
    device_timestamp: Optional[datetime] = None
    last_update: Optional[datetime] = None
    last_update_message: Optional[str] = None
    created_at: datetime
    updated_at: Optional[datetime] = None
    
    class Config:
        from_attributes = True


class DeliveryReceiptBase(BaseModel):
    """Base schema for delivery receipt"""
    dispatch_id: int = Field(..., description="Dispatch ID")
    receipt_type: str = Field(..., description="PICKUP, IN_TRANSIT, OUT_FOR_DELIVERY, DELIVERED, FAILED, EXCEPTION")
    location: Optional[str] = Field(None, description="Current location/hub")
    message: str = Field(..., description="Status message")

class DeliveryReceiptCreate(DeliveryReceiptBase):
    """Schema for creating delivery receipt (from delivery partners)"""
    recipient_name: Optional[str] = Field(None, description="Who received")
    signed_by: Optional[str] = Field(None, description="Signature from recipient")
    is_exception: bool = Field(False, description="Whether this is an exception/problem")
    exception_reason: Optional[str] = Field(None, description="Reason for exception")
    exception_details: Optional[str] = Field(None, description="Details about the exception")
    photo_url: Optional[str] = Field(None, description="Photo of delivery/exception")
    evidence_notes: Optional[str] = Field(None, description="Additional evidence notes")

class DeliveryReceiptOut(DeliveryReceiptBase):
    """Schema for delivery receipt response"""
    id: int
    tracking_id: int
    client_id: int
    receipt_timestamp: datetime
    recipient_name: Optional[str] = None
    signed_by: Optional[str] = None
    is_exception: bool = False
    exception_reason: Optional[str] = None
    photo_url: Optional[str] = None
    created_at: datetime
    
    class Config:
        from_attributes = True


class DispatchCommentBase(BaseModel):
    """Base schema for dispatch comments"""
    dispatch_id: int = Field(..., description="Dispatch ID")
    comment_type: str = Field(..., description="EXPECTATION, REQUIREMENT, UPDATE, ALERT, INSTRUCTION, STATUS")
    comment_text: str = Field(..., min_length=5, max_length=2000, description="The comment")

class DispatchCommentCreate(DispatchCommentBase):
    """Schema for creating dispatch comment"""
    posted_by_user_id: int = Field(..., description="User posting the comment")
    addressed_to_department: Optional[str] = Field(None, description="Department (e.g., 'Receiving Department')")
    addressed_to_user_id: Optional[int] = Field(None, description="Specific user if applicable")
    visibility: str = Field("INTERNAL", description="INTERNAL, EXTERNAL, PUBLIC")
    priority: str = Field("NORMAL", description="LOW, NORMAL, HIGH, URGENT")
    is_action_item: bool = Field(False, description="Whether this requires action")
    action_due_date: Optional[datetime] = Field(None, description="When action should be completed")
    attachment_url: Optional[str] = Field(None, description="URL to attached file/image")
    attachment_type: Optional[str] = Field(None, description="DOCUMENT, IMAGE, INSTRUCTION")

class DispatchCommentUpdate(BaseModel):
    """Schema for updating dispatch comment"""
    comment_text: Optional[str] = Field(None, max_length=2000)
    priority: Optional[str] = None
    action_due_date: Optional[datetime] = None
    is_action_item: Optional[bool] = None

class DispatchCommentAcknowledge(BaseModel):
    """Schema for acknowledging a comment/action item"""
    acknowledged_by_user_id: int = Field(..., description="User acknowledging")
    acknowledgement_notes: Optional[str] = Field(None, max_length=500, description="Response/notes")

class DispatchCommentOut(DispatchCommentBase):
    """Schema for dispatch comment response"""
    id: int
    tracking_id: int
    client_id: int
    posted_by_user_id: int
    addressed_to_department: Optional[str] = None
    addressed_to_user_id: Optional[int] = None
    visibility: str
    priority: str
    is_action_item: bool
    action_due_date: Optional[datetime] = None
    acknowledged_by_user_id: Optional[int] = None
    acknowledged_date: Optional[datetime] = None
    acknowledgement_notes: Optional[str] = None
    attachment_url: Optional[str] = None
    attachment_type: Optional[str] = None
    created_at: datetime
    updated_at: Optional[datetime] = None
    resolved_date: Optional[datetime] = None
    
    class Config:
        from_attributes = True


class DispatchTrackingDetailOut(BaseModel):
    """Complete dispatch tracking with all related information"""
    dispatch_id: int
    client_id: int
    client_name: str
    document_name: str
    document_type: str
    dispatch_date: datetime
    
    # Tracking info
    tracking: DispatchTrackingOut
    
    # Recent delivery receipts
    latest_delivery_receipt: Optional[DeliveryReceiptOut] = None
    delivery_receipts: List[DeliveryReceiptOut] = []
    
    # Comments and expectations
    comments: List[DispatchCommentOut] = []
    pending_actions: List[DispatchCommentOut] = []  # Comments with is_action_item=True
    
    class Config:
        from_attributes = True


class DispatchStatusSummaryOut(BaseModel):
    """Summary of dispatch status for staff/department"""
    dispatch_id: int
    client_name: str
    document_name: str
    current_status: str
    last_update: Optional[datetime] = None
    last_update_message: Optional[str] = None
    expected_delivery_date: Optional[datetime] = None
    is_overdue: bool = False
    pending_actions: int = 0  # Count of pending action items
    latest_comment: Optional[str] = None
    priority_alerts: List[str] = []  # High/urgent comments


# --- 10. OFFICE MANAGEMENT MODULE SCHEMAS ---

# DocumentScan Schemas
class DocumentScanBase(BaseModel):
    document_name: str
    document_type: str = Field(..., min_length=2, max_length=50)
    document_description: Optional[str] = None
    page_count: int = Field(default=1, ge=1, le=500)
    scan_quality: str = Field(default="GOOD", description="EXCELLENT, GOOD, FAIR, POOR")
    file_size_mb: Optional[float] = Field(None, gt=0, le=100)
    scan_file_url: Optional[str] = None
    thumbnail_url: Optional[str] = None
    ocr_enabled: bool = False
    metadata_extracted: bool = False
    extracted_text: Optional[str] = None
    scanning_notes: Optional[str] = None

class DocumentScanCreate(DocumentScanBase):
    receipt_id: int
    client_id: int
    engagement_id: Optional[str] = None
    scanned_by_user_id: int

class DocumentScanUpdate(BaseModel):
    document_description: Optional[str] = None
    scan_quality: Optional[str] = None
    ocr_enabled: Optional[bool] = None
    metadata_extracted: Optional[bool] = None
    extracted_text: Optional[str] = None
    scanning_notes: Optional[str] = None
    status: Optional[str] = None

class DocumentScanOut(DocumentScanBase):
    id: int
    receipt_id: int
    client_id: int
    engagement_id: Optional[str] = None
    scanned_by_user_id: int
    scan_date: datetime
    status: str
    created_at: datetime
    updated_at: Optional[datetime] = None
    
    class Config:
        from_attributes = True


# DocumentShare Schemas
class DocumentShareBase(BaseModel):
    document_name: str
    document_type: str = Field(..., min_length=2, max_length=50)
    client_name: str
    engagement_code: Optional[str] = None
    task_description: Optional[str] = None
    task_priority: str = Field(default="NORMAL", description="LOW, NORMAL, HIGH, URGENT")
    task_category: Optional[str] = Field(None, description="REVIEW, APPROVAL, ACTION, INFORMATION, OTHER")
    expected_response_time_hours: Optional[int] = Field(None, ge=1, le=168)
    acknowledgement_notes: Optional[str] = None

class DocumentShareCreate(DocumentShareBase):
    scan_id: int
    receipt_id: int
    client_id: int
    engagement_id: Optional[str] = None
    shared_by_user_id: int
    shared_with_user_id: int
    expected_response_date: Optional[datetime] = None

class DocumentShareUpdate(BaseModel):
    task_description: Optional[str] = None
    task_priority: Optional[str] = None
    expected_response_time_hours: Optional[int] = None
    expected_response_date: Optional[datetime] = None
    status: Optional[str] = None
    response_notes: Optional[str] = None
    acknowledgement_notes: Optional[str] = None

class DocumentShareOut(DocumentShareBase):
    id: int
    scan_id: int
    receipt_id: int
    client_id: int
    engagement_id: Optional[str] = None
    shared_date: datetime
    shared_by_user_id: int
    shared_with_user_id: int
    expected_response_date: Optional[datetime] = None
    status: str
    acknowledgement_date: Optional[datetime] = None
    response_date: Optional[datetime] = None
    response_status: Optional[str] = None
    response_notes: Optional[str] = None
    completion_date: Optional[datetime] = None
    ai_reminder_count: int = 0
    last_reminder_date: Optional[datetime] = None
    ai_escalation_triggered: bool = False
    time_to_response_hours: Optional[float] = None
    response_was_late: bool = False
    created_at: datetime
    updated_at: Optional[datetime] = None
    
    class Config:
        from_attributes = True


# OfficeManagementTask Schemas
class OfficeManagementTaskBase(BaseModel):
    task_type: str = Field(..., description="DOCUMENT_REVIEW, DOCUMENT_APPROVAL, DOCUMENT_ACTION, FOLLOW_UP, OTHER")
    task_title: str = Field(..., min_length=3, max_length=200)
    task_description: Optional[str] = None
    estimated_hours: Optional[float] = Field(None, gt=0, le=40)
    priority: str = Field(default="NORMAL", description="LOW, NORMAL, HIGH, URGENT, CRITICAL")
    is_urgent: bool = False
    urgency_reason: Optional[str] = None
    start_date: Optional[datetime] = None
    due_date: Optional[datetime] = None
    progress_notes: Optional[str] = None
    tags: Optional[str] = None
    department: Optional[str] = None

class OfficeManagementTaskCreate(OfficeManagementTaskBase):
    share_id: Optional[int] = None
    client_id: Optional[int] = None
    engagement_id: Optional[str] = None
    assigned_to_user_id: int
    assigned_by_user_id: int

class OfficeManagementTaskUpdate(BaseModel):
    task_description: Optional[str] = None
    priority: Optional[str] = None
    is_urgent: Optional[bool] = None
    urgency_reason: Optional[str] = None
    due_date: Optional[datetime] = None
    status: Optional[str] = None
    progress_percentage: Optional[int] = Field(None, ge=0, le=100)
    progress_notes: Optional[str] = None
    estimated_hours: Optional[float] = None
    actual_hours: Optional[float] = None
    completion_notes: Optional[str] = None
    completion_status: Optional[str] = None

class OfficeManagementTaskOut(OfficeManagementTaskBase):
    id: int
    task_code: str
    share_id: Optional[int] = None
    client_id: Optional[int] = None
    engagement_id: Optional[str] = None
    assigned_to_user_id: int
    assigned_by_user_id: int
    assignment_date: datetime
    task_date: datetime
    status: str
    status_last_changed: Optional[datetime] = None
    progress_percentage: int = 0
    ai_status_check_count: int = 0
    ai_prediction_late: bool = False
    ai_recommendation: Optional[str] = None
    reminder_count: int = 0
    last_reminder_date: Optional[datetime] = None
    escalation_triggered: bool = False
    escalation_level: int = 0
    escalation_date: Optional[datetime] = None
    escalation_notes: Optional[str] = None
    completion_date: Optional[datetime] = None
    actual_hours: Optional[float] = None
    created_at: datetime
    updated_at: Optional[datetime] = None
    
    class Config:
        from_attributes = True


# AIReminder Schemas
class AIReminderBase(BaseModel):
    reminder_type: str = Field(..., description="FIRST_REMINDER, SECOND_REMINDER, ESCALATION, URGENT_ALERT")
    reminder_message: str = Field(..., min_length=5, max_length=2000)
    escalation_reason: Optional[str] = None
    acknowledgement_notes: Optional[str] = None
    action_notes: Optional[str] = None

class AIReminderCreate(AIReminderBase):
    task_id: int
    share_id: Optional[int] = None
    sent_to_user_id: int
    sent_by_ai: bool = True
    is_escalation: bool = False
    escalated_to_user_id: Optional[int] = None

class AIReminderUpdate(BaseModel):
    acknowledged: Optional[bool] = None
    acknowledgement_notes: Optional[str] = None
    action_taken: Optional[bool] = None
    action_notes: Optional[str] = None

class AIReminderOut(AIReminderBase):
    id: int
    task_id: int
    share_id: Optional[int] = None
    sent_to_user_id: int
    reminder_date: datetime
    sent_by_ai: bool
    is_escalation: bool
    escalated_to_user_id: Optional[int] = None
    acknowledged: bool = False
    acknowledgement_date: Optional[datetime] = None
    action_taken: bool = False
    action_date: Optional[datetime] = None
    created_at: datetime
    
    class Config:
        from_attributes = True


# OfficeOperationMetrics Schemas
class OfficeOperationMetricsBase(BaseModel):
    documents_received_count: int = 0
    documents_scanned_count: int = 0
    documents_shared_count: int = 0
    tasks_created_count: int = 0
    tasks_completed_count: int = 0
    tasks_overdue_count: int = 0
    avg_response_time_hours: Optional[float] = None
    on_time_response_percentage: float = 0
    late_response_count: int = 0
    reminders_sent_count: int = 0
    escalations_triggered_count: int = 0
    ai_insights: Optional[str] = None
    bottleneck_areas: Optional[str] = None
    high_performers: Optional[str] = None
    needs_attention: Optional[str] = None

class OfficeOperationMetricsCreate(OfficeOperationMetricsBase):
    metric_date: datetime

class OfficeOperationMetricsOut(OfficeOperationMetricsBase):
    id: int
    metric_date: datetime
    created_at: datetime
    updated_at: Optional[datetime] = None
    
    class Config:
        from_attributes = True


# Dashboard & Summary Schemas
class DocumentScanListOut(BaseModel):
    """Summary of document scans for dashboard"""
    id: int
    document_name: str
    document_type: str
    client_id: int
    scan_date: datetime
    status: str
    page_count: int
    scanned_by_user_id: int
    scan_quality: str

class TaskSummaryOut(BaseModel):
    """Summary of pending and overdue tasks"""
    total_tasks: int
    pending_tasks: int
    overdue_tasks: int
    in_progress_tasks: int
    completed_today: int
    overdue_by_department: Dict[str, int]  # Department: count
    most_urgent: Optional[OfficeManagementTaskOut] = None
    upcoming_due: List[OfficeManagementTaskOut] = []

class LateResponseAlertOut(BaseModel):
    """Alert for late or pending responses"""
    share_id: int
    document_name: str
    client_name: str
    shared_with_user_id: int
    expected_response_date: datetime
    days_overdue: int
    status: str
    reminder_count: int
    escalation_level: int
    ai_recommendation: Optional[str] = None

class OfficeManagementDashboardOut(BaseModel):
    """Complete office management dashboard"""
    date: datetime
    metrics: OfficeOperationMetricsOut
    pending_tasks: List[OfficeManagementTaskOut] = []
    overdue_tasks: List[OfficeManagementTaskOut] = []
    late_responses: List[LateResponseAlertOut] = []
    recent_scans: List[DocumentScanListOut] = []
    pending_reminders: List[AIReminderOut] = []
    task_summary: TaskSummaryOut
    ai_insights: Optional[str] = None
    critical_alerts: List[str] = []


# --- 11. CHAT & CALLING MODULE SCHEMAS ---

# UserPresence Schemas
class UserPresenceBase(BaseModel):
    status: str = Field(default="OFFLINE", description="ONLINE, AWAY, BUSY, OFFLINE, DO_NOT_DISTURB")
    status_message: Optional[str] = Field(None, max_length=100)
    is_in_call: bool = False
    is_in_meeting: bool = False
    is_away_reason: Optional[str] = None
    estimated_return: Optional[datetime] = None
    device_type: Optional[str] = None

class UserPresenceOut(UserPresenceBase):
    id: int
    user_id: int
    last_activity: datetime
    last_seen: Optional[datetime] = None
    came_online_at: Optional[datetime] = None
    went_offline_at: Optional[datetime] = None
    session_id: Optional[str] = None
    ip_address: Optional[str] = None
    created_at: datetime
    updated_at: datetime
    
    class Config:
        from_attributes = True


# ChatRoom Schemas
class ChatRoomBase(BaseModel):
    room_name: str = Field(..., min_length=1, max_length=100)
    description: Optional[str] = Field(None, max_length=500)
    room_type: str = Field(default="GROUP", description="GROUP, TEAM, DIRECT, PUBLIC, PRIVATE")
    allow_document_sharing: bool = True
    allow_voice_calls: bool = True
    allow_video_calls: bool = True
    is_public: bool = False
    requires_approval: bool = False

class ChatRoomCreate(ChatRoomBase):
    created_by_user_id: int

class ChatRoomUpdate(BaseModel):
    room_name: Optional[str] = None
    description: Optional[str] = None
    allow_document_sharing: Optional[bool] = None
    allow_voice_calls: Optional[bool] = None
    allow_video_calls: Optional[bool] = None
    is_read_only: Optional[bool] = None
    notification_level: Optional[str] = None

class ChatRoomOut(ChatRoomBase):
    id: int
    room_code: str
    created_by_user_id: int
    created_date: datetime
    last_message_date: Optional[datetime] = None
    is_archived: bool = False
    is_read_only: bool = False
    notification_level: str
    member_count: Optional[int] = None
    
    class Config:
        from_attributes = True


# ChatMessage Schemas
class ChatMessageBase(BaseModel):
    message_text: str = Field(..., min_length=1, max_length=5000)
    message_type: str = Field(default="TEXT", description="TEXT, FILE, LINK, MENTION, EMOJI, CODE")
    parent_message_id: Optional[int] = None
    is_pinned: bool = False
    mentioned_user_ids: Optional[str] = None

class ChatMessageCreate(ChatMessageBase):
    room_id: int
    sent_by_user_id: int

class ChatMessageUpdate(BaseModel):
    message_text: Optional[str] = None
    is_pinned: Optional[bool] = None

class ChatMessageOut(ChatMessageBase):
    id: int
    room_id: int
    sent_by_user_id: int
    sent_date: datetime
    is_edited: bool = False
    edited_date: Optional[datetime] = None
    is_deleted: bool = False
    deleted_date: Optional[datetime] = None
    reaction_count: int = 0
    reply_count: int = 0
    attachment_count: int = 0
    has_attachments: bool = False
    created_at: datetime
    updated_at: Optional[datetime] = None
    
    class Config:
        from_attributes = True


# ChatAttachment Schemas
class ChatAttachmentBase(BaseModel):
    file_name: str
    file_type: str
    file_extension: str
    mime_type: str
    file_size_mb: float = Field(..., gt=0, le=100)
    document_type: Optional[str] = None
    is_sensitive: bool = False

class ChatAttachmentCreate(ChatAttachmentBase):
    message_id: int
    uploaded_by_user_id: int
    file_url: str
    storage_location: Optional[str] = None

class ChatAttachmentOut(ChatAttachmentBase):
    id: int
    message_id: int
    uploaded_by_user_id: int
    file_url: str
    file_hash: Optional[str] = None
    storage_location: Optional[str] = None
    download_count: int = 0
    uploaded_date: datetime
    created_at: datetime
    
    class Config:
        from_attributes = True


# DirectMessage Schemas
class DirectMessageBase(BaseModel):
    message_text: str = Field(..., min_length=1, max_length=5000)
    message_type: str = Field(default="TEXT")

class DirectMessageCreate(DirectMessageBase):
    from_user_id: int
    to_user_id: int

class DirectMessageOut(DirectMessageBase):
    id: int
    from_user_id: int
    to_user_id: int
    is_read: bool = False
    read_date: Optional[datetime] = None
    is_edited: bool = False
    edited_date: Optional[datetime] = None
    sent_date: datetime
    created_at: datetime
    
    class Config:
        from_attributes = True


# CallLog Schemas
class CallLogBase(BaseModel):
    call_type: str = Field(..., description="VOICE, VIDEO, CONFERENCE, SCREEN_SHARE")
    call_direction: str = Field(..., description="OUTGOING, INCOMING, INTERNAL")
    call_notes: Optional[str] = None
    is_recorded: bool = False

class CallLogCreate(CallLogBase):
    initiated_by_user_id: int
    initiated_with_user_id: int
    room_id: Optional[int] = None
    status: str = "INITIATED"

class CallLogUpdate(BaseModel):
    status: Optional[str] = None
    answered_date: Optional[datetime] = None
    ended_date: Optional[datetime] = None
    audio_quality: Optional[str] = None
    video_quality: Optional[str] = None
    latency_ms: Optional[int] = None
    packet_loss_percentage: Optional[float] = None

class CallLogOut(CallLogBase):
    id: int
    call_code: str
    call_type: str
    call_direction: str
    initiated_by_user_id: int
    initiated_with_user_id: int
    room_id: Optional[int] = None
    status: str
    initiated_date: datetime
    answered_date: Optional[datetime] = None
    ended_date: Optional[datetime] = None
    duration_seconds: Optional[int] = None
    audio_quality: Optional[str] = None
    video_quality: Optional[str] = None
    latency_ms: Optional[int] = None
    packet_loss_percentage: Optional[float] = None
    is_recorded: bool = False
    recording_url: Optional[str] = None
    participant_count: int = 2
    created_at: datetime
    
    class Config:
        from_attributes = True


# ChatReaction Schemas
class ChatReactionBase(BaseModel):
    reaction_emoji: str = Field(..., min_length=1, max_length=10)
    reaction_type: str = Field(default="EMOJI")

class ChatReactionCreate(ChatReactionBase):
    message_id: int
    user_id: int

class ChatReactionOut(ChatReactionBase):
    id: int
    message_id: int
    user_id: int
    created_date: datetime
    
    class Config:
        from_attributes = True


# Dashboard Schemas for Chat
class ChatRoomMemberOut(BaseModel):
    id: int
    user_id: int
    member_role: str
    joined_date: datetime
    is_active_member: bool
    unread_count: int = 0
    muted: bool = False
    
    class Config:
        from_attributes = True


class ChatRoomDetailOut(BaseModel):
    """Detailed view of chat room with messages and members"""
    id: int
    room_code: str
    room_name: str
    description: Optional[str] = None
    room_type: str
    created_date: datetime
    last_message_date: Optional[datetime] = None
    member_count: int = 0
    members: List[ChatRoomMemberOut] = []
    recent_messages: List[ChatMessageOut] = []
    
    class Config:
        from_attributes = True


class ConversationThreadOut(BaseModel):
    """Thread view for a message and its replies"""
    message: ChatMessageOut
    replies: List[ChatMessageOut] = []
    total_replies: int = 0
    
    class Config:
        from_attributes = True


class ChatDashboardOut(BaseModel):
    """User's chat dashboard"""
    active_rooms: List[ChatRoomOut] = []
    recent_conversations: List[ChatRoomOut] = []
    total_unread_messages: int = 0
    presence_status: UserPresenceOut
    online_contacts: List[UserPresenceOut] = []
    recent_direct_messages: List[DirectMessageOut] = []
    
    class Config:
        from_attributes = True


# --- 11. CHAT & CALLING MODULE SCHEMAS ---

# UserPresence Schemas
class UserPresenceBase(BaseModel):
    user_id: int
    status: str = Field(default="offline", description="online, away, busy, offline, dnd (do not disturb)")
    status_message: Optional[str] = Field(None, max_length=200)
    last_activity: Optional[datetime] = None
    is_active: bool = False

class UserPresenceCreate(UserPresenceBase):
    pass

class UserPresenceUpdate(BaseModel):
    status: Optional[str] = None
    status_message: Optional[str] = Field(None, max_length=200)
    is_active: Optional[bool] = None

class UserPresenceOut(UserPresenceBase):
    id: int
    updated_at: Optional[datetime] = None
    
    class Config:
        from_attributes = True


# ChatRoom Schemas
class ChatRoomBase(BaseModel):
    room_name: str = Field(..., min_length=1, max_length=200)
    description: Optional[str] = Field(None, max_length=1000)
    room_type: str = Field(default="group", description="group, team, channel")
    is_public: bool = False
    is_archived: bool = False

class ChatRoomCreate(ChatRoomBase):
    created_by_user_id: int
    member_user_ids: List[int] = []

class ChatRoomUpdate(BaseModel):
    room_name: Optional[str] = Field(None, min_length=1, max_length=200)
    description: Optional[str] = Field(None, max_length=1000)
    is_public: Optional[bool] = None
    is_archived: Optional[bool] = None

class ChatRoomOut(ChatRoomBase):
    id: int
    room_code: str
    created_by_user_id: int
    member_count: int = 0
    unread_count: int = 0
    last_message: Optional[str] = None
    last_message_time: Optional[datetime] = None
    created_at: datetime
    updated_at: Optional[datetime] = None
    
    class Config:
        from_attributes = True


# ChatMessage Schemas
class ChatMessageBase(BaseModel):
    message_text: str = Field(..., min_length=1, max_length=5000)
    message_type: str = Field(default="text", description="text, image, file, document, notification")
    is_edited: bool = False
    edited_at: Optional[datetime] = None

class ChatMessageCreate(ChatMessageBase):
    room_id: Optional[int] = None
    sender_user_id: int
    recipient_user_id: Optional[int] = None
    mentions: Optional[List[int]] = []

class ChatMessageUpdate(BaseModel):
    message_text: Optional[str] = Field(None, min_length=1, max_length=5000)
    is_edited: Optional[bool] = None

class ChatMessageOut(ChatMessageBase):
    id: int
    room_id: Optional[int] = None
    sender_user_id: int
    recipient_user_id: Optional[int] = None
    sender_name: Optional[str] = None
    created_at: datetime
    read_at: Optional[datetime] = None
    is_deleted: bool = False
    reaction_count: int = 0
    mentions: List[int] = []
    
    class Config:
        from_attributes = True


# ChatAttachment Schemas
class ChatAttachmentBase(BaseModel):
    file_name: str = Field(..., min_length=1, max_length=255)
    file_type: str = Field(..., description="image, pdf, document, video, audio, other")
    file_size_kb: float = Field(..., gt=0, le=102400)  # Max 100MB
    file_url: str

class ChatAttachmentCreate(ChatAttachmentBase):
    message_id: int
    uploaded_by_user_id: int

class ChatAttachmentOut(ChatAttachmentBase):
    id: int
    message_id: int
    uploaded_by_user_id: int
    upload_timestamp: datetime
    downloads_count: int = 0
    
    class Config:
        from_attributes = True


# DirectMessage Schemas
class DirectMessageBase(BaseModel):
    message_text: str = Field(..., min_length=1, max_length=5000)
    message_type: str = Field(default="text", description="text, image, file, document")

class DirectMessageCreate(DirectMessageBase):
    sender_user_id: int
    recipient_user_id: int

class DirectMessageUpdate(BaseModel):
    message_text: Optional[str] = Field(None, min_length=1, max_length=5000)
    is_edited: Optional[bool] = None

class DirectMessageOut(DirectMessageBase):
    id: int
    sender_user_id: int
    recipient_user_id: int
    sender_name: Optional[str] = None
    created_at: datetime
    read_at: Optional[datetime] = None
    is_deleted: bool = False
    
    class Config:
        from_attributes = True


# ChatReaction Schemas
class ChatReactionBase(BaseModel):
    reaction_emoji: str = Field(..., min_length=1, max_length=10)

class ChatReactionCreate(ChatReactionBase):
    message_id: int
    user_id: int

class ChatReactionOut(ChatReactionBase):
    id: int
    message_id: int
    user_id: int
    user_name: Optional[str] = None
    created_at: datetime
    
    class Config:
        from_attributes = True


# CallLog Schemas
class CallLogBase(BaseModel):
    call_type: str = Field(..., description="voice, video, screen_share")
    duration_seconds: int = Field(default=0, ge=0)
    call_status: str = Field(default="completed", description="completed, missed, declined, failed")
    recording_url: Optional[str] = None
    notes: Optional[str] = Field(None, max_length=1000)

class CallLogCreate(CallLogBase):
    initiator_user_id: int
    recipient_user_id: int
    room_id: Optional[int] = None

class CallLogUpdate(BaseModel):
    duration_seconds: Optional[int] = None
    call_status: Optional[str] = None
    recording_url: Optional[str] = None
    notes: Optional[str] = None

class CallLogOut(CallLogBase):
    id: int
    call_code: str
    initiator_user_id: int
    recipient_user_id: int
    initiator_name: Optional[str] = None
    recipient_name: Optional[str] = None
    room_id: Optional[int] = None
    started_at: datetime
    ended_at: Optional[datetime] = None
    
    class Config:
        from_attributes = True


# ChatStatistics Schemas
class UserChatStatsOut(BaseModel):
    user_id: int
    total_messages_sent: int = 0
    total_messages_received: int = 0
    total_rooms_joined: int = 0
    total_calls_made: int = 0
    total_calls_received: int = 0
    average_message_length: float = 0
    most_active_room: Optional[str] = None
    last_message_time: Optional[datetime] = None

class RoomStatsOut(BaseModel):
    room_id: int
    room_name: str
    total_members: int
    total_messages: int = 0
    average_messages_per_day: float = 0
    most_active_member: Optional[str] = None
    created_at: datetime
    last_message_at: Optional[datetime] = None

class CallStatsOut(BaseModel):
    total_calls: int = 0
    total_call_duration_minutes: float = 0
    average_call_duration_seconds: int = 0
    completed_calls: int = 0
    missed_calls: int = 0
    video_calls: int = 0
    voice_calls: int = 0
    most_frequent_contact: Optional[str] = None


# ChatSearchResults
class MessageSearchResultOut(BaseModel):
    message_id: int
    message_text: str
    sender_name: str
    room_name: Optional[str] = None
    created_at: datetime
    relevance_score: float = 0

class ChatSearchOut(BaseModel):
    query: str
    results: List[MessageSearchResultOut] = []
    total_results: int = 0
    search_time_ms: float = 0


# Notification Schemas
class ChatNotificationBase(BaseModel):
    notification_type: str = Field(..., description="message, mention, call, room_invite, status_change")
    title: str = Field(..., max_length=200)
    message: str = Field(..., max_length=1000)
    is_read: bool = False

class ChatNotificationCreate(ChatNotificationBase):
    user_id: int
    related_user_id: Optional[int] = None
    related_message_id: Optional[int] = None
    related_room_id: Optional[int] = None

class ChatNotificationOut(ChatNotificationBase):
    id: int
    user_id: int
    related_user_id: Optional[int] = None
    related_message_id: Optional[int] = None
    related_room_id: Optional[int] = None
    created_at: datetime
    read_at: Optional[datetime] = None
    
    class Config:
        from_attributes = True


# BlockedUser Schemas
class BlockedUserBase(BaseModel):
    reason: Optional[str] = Field(None, max_length=500)

class BlockedUserCreate(BlockedUserBase):
    user_id: int
    blocked_user_id: int

class BlockedUserOut(BlockedUserBase):
    id: int
    user_id: int
    blocked_user_id: int
    blocked_user_name: Optional[str] = None
    created_at: datetime
    
    class Config:
        from_attributes = True


# ChatDashboard Enhanced
class ChatDashboardEnhancedOut(BaseModel):
    """Enhanced chat dashboard with all statistics"""
    user_presence: UserPresenceOut
    active_chats: List[ChatRoomOut] = []
    direct_messages: List[DirectMessageOut] = []
    online_contacts: List[UserPresenceOut] = []
    pending_calls: int = 0
    unread_messages_count: int = 0
    user_stats: UserChatStatsOut
    recent_notifications: List[ChatNotificationOut] = []
    blocked_users: List[BlockedUserOut] = []
    
    class Config:
        from_attributes = True


# WebSocket Event Schemas
class WebSocketMessageOut(BaseModel):
    event_type: str  # message, presence, typing, call, notification
    data: Dict[str, Any]
    timestamp: datetime
    user_id: Optional[int] = None

class TypingIndicatorOut(BaseModel):
    room_id: Optional[int] = None
    user_id: int
    user_name: str
    is_typing: bool

class PresenceUpdateOut(BaseModel):
    user_id: int
    user_name: str
    status: str
    status_message: Optional[str] = None
    timestamp: datetime


# ===== QUOTATION & INVOICE SCHEMAS =====

# --- QUOTATION SCHEMAS ---

class QuotationLineItemBase(BaseModel):
    description: str = Field(..., min_length=1, max_length=500)
    quantity: float = Field(1.0, gt=0)
    unit: str = Field("hrs", max_length=20)
    unit_price: float = Field(..., ge=0)
    taxable: bool = True
    notes: Optional[str] = None

class QuotationLineItemCreate(QuotationLineItemBase):
    pass

class QuotationLineItemOut(QuotationLineItemBase):
    id: int
    line_total: float
    
    class Config:
        from_attributes = True


class QuotationAttachmentBase(BaseModel):
    description: Optional[str] = None

class QuotationAttachmentCreate(QuotationAttachmentBase):
    file_name: str
    file_type: str
    file_size: int
    file_path: str
    file_url: str

class QuotationAttachmentOut(QuotationAttachmentCreate):
    id: int
    uploaded_by_user_id: int
    upload_date: datetime
    
    class Config:
        from_attributes = True


class QuotationBase(BaseModel):
    engagement_id: int = Field(..., description="Engagement ID")
    client_id: int = Field(..., description="Client ID")
    description: Optional[str] = None
    terms_and_conditions: Optional[str] = None
    notes: Optional[str] = None
    currency: str = Field("USD", max_length=3)
    payment_terms: str = Field("NET30", description="NET15, NET30, NET45, DUE_ON_RECEIPT")
    tax_percentage: float = Field(0.0, ge=0, le=100)
    discount_percentage: float = Field(0.0, ge=0, le=100)
    expiry_date: Optional[date] = None

class QuotationCreate(QuotationBase):
    line_items: List[QuotationLineItemCreate] = Field(..., min_items=1, description="At least one line item required")

class QuotationUpdate(BaseModel):
    description: Optional[str] = None
    terms_and_conditions: Optional[str] = None
    notes: Optional[str] = None
    currency: Optional[str] = None
    payment_terms: Optional[str] = None
    tax_percentage: Optional[float] = None
    discount_percentage: Optional[float] = None
    expiry_date: Optional[date] = None
    line_items: Optional[List[QuotationLineItemCreate]] = None

class QuotationApprovalRequest(BaseModel):
    action: Literal["submit", "review", "approve", "reject", "send", "convert_to_invoice"]
    reason: Optional[str] = None  # For rejections
    approval_notes: Optional[str] = None

class QuotationOut(QuotationBase):
    id: int
    quotation_number: str
    created_by_user_id: int
    reviewed_by_user_id: Optional[int] = None
    approved_by_user_id: Optional[int] = None
    subtotal: float
    tax_amount: float
    discount_amount: float
    total_amount: float
    status: str
    line_items: List[QuotationLineItemOut]
    created_at: datetime
    updated_at: datetime
    
    class Config:
        from_attributes = True

class QuotationDetailOut(QuotationOut):
    attachments: List[QuotationAttachmentOut]
    submission_date: Optional[datetime] = None
    review_date: Optional[datetime] = None
    approval_date: Optional[datetime] = None
    sent_date: Optional[datetime] = None


# --- INVOICE SCHEMAS ---

class InvoiceLineItemBase(BaseModel):
    description: str = Field(..., min_length=1, max_length=500)
    quantity: float = Field(1.0, gt=0)
    unit: str = Field("hrs", max_length=20)
    unit_price: float = Field(..., ge=0)
    taxable: bool = True
    notes: Optional[str] = None

class InvoiceLineItemCreate(InvoiceLineItemBase):
    engagement_item_id: Optional[int] = None

class InvoiceLineItemOut(InvoiceLineItemBase):
    id: int
    line_total: float
    
    class Config:
        from_attributes = True


class InvoicePaymentBase(BaseModel):
    amount: float = Field(..., gt=0)
    payment_date: date = Field(..., description="Date of payment")
    payment_method: str = Field("BANK_TRANSFER", description="BANK_TRANSFER, CHEQUE, CASH, CREDIT_CARD, ONLINE")
    reference: Optional[str] = None
    notes: Optional[str] = None

class InvoicePaymentCreate(InvoicePaymentBase):
    pass

class InvoicePaymentOut(InvoicePaymentBase):
    id: int
    recorded_by_user_id: int
    created_at: datetime
    recorded_date: datetime
    
    class Config:
        from_attributes = True


class InvoiceReminderBase(BaseModel):
    reminder_type: str = Field("OVERDUE", description="OVERDUE, DUE_SOON, CUSTOM")
    scheduled_date: date = Field(..., description="When to send reminder")
    subject: Optional[str] = None
    message: Optional[str] = None
    sent_to_emails: Optional[str] = None
    notes: Optional[str] = None

class InvoiceReminderCreate(InvoiceReminderBase):
    pass

class InvoiceReminderOut(InvoiceReminderBase):
    id: int
    invoice_id: int
    reminder_number: int
    is_sent: bool
    sent_date: Optional[datetime] = None
    delivery_status: str
    
    class Config:
        from_attributes = True


class InvoiceAttachmentBase(BaseModel):
    description: Optional[str] = None

class InvoiceAttachmentCreate(InvoiceAttachmentBase):
    file_name: str
    file_type: str
    file_size: int
    file_path: str
    file_url: str

class InvoiceAttachmentOut(InvoiceAttachmentCreate):
    id: int
    uploaded_by_user_id: int
    upload_date: datetime
    
    class Config:
        from_attributes = True


class InvoiceBase(BaseModel):
    engagement_id: int = Field(..., description="Engagement ID")
    client_id: int = Field(..., description="Client ID")
    quotation_id: Optional[int] = None  # If converted from quotation
    invoice_date: date = Field(..., description="Date invoice was issued")
    description: Optional[str] = None
    terms_and_conditions: Optional[str] = None
    notes: Optional[str] = None
    currency: str = Field("USD", max_length=3)
    payment_terms: str = Field("NET30", description="NET15, NET30, NET45, DUE_ON_RECEIPT")
    due_date: Optional[date] = None
    tax_percentage: float = Field(0.0, ge=0, le=100)
    discount_percentage: float = Field(0.0, ge=0, le=100)

class InvoiceCreate(InvoiceBase):
    line_items: List[InvoiceLineItemCreate] = Field(..., min_items=1, description="At least one line item required")

class InvoiceUpdate(BaseModel):
    description: Optional[str] = None
    terms_and_conditions: Optional[str] = None
    notes: Optional[str] = None
    currency: Optional[str] = None
    payment_terms: Optional[str] = None
    due_date: Optional[date] = None
    tax_percentage: Optional[float] = None
    discount_percentage: Optional[float] = None
    line_items: Optional[List[InvoiceLineItemCreate]] = None

class InvoiceApprovalRequest(BaseModel):
    action: Literal["submit", "review", "approve", "reject", "send"]
    reason: Optional[str] = None
    approval_notes: Optional[str] = None

class InvoiceOut(InvoiceBase):
    id: int
    invoice_number: str
    created_by_user_id: int
    reviewed_by_user_id: Optional[int] = None
    approved_by_user_id: Optional[int] = None
    subtotal: float
    tax_amount: float
    discount_amount: float
    total_amount: float
    amount_paid: float
    amount_due: float
    status: str
    line_items: List[InvoiceLineItemOut]
    created_at: datetime
    updated_at: datetime
    
    class Config:
        from_attributes = True

class InvoiceDetailOut(InvoiceOut):
    payments: List[InvoicePaymentOut] = []
    attachments: List[InvoiceAttachmentOut] = []
    reminders: List[InvoiceReminderOut] = []
    submission_date: Optional[datetime] = None
    review_date: Optional[datetime] = None
    approval_date: Optional[datetime] = None
    sent_date: Optional[datetime] = None
    first_payment_date: Optional[date] = None
    last_payment_date: Optional[date] = None
    xero_invoice_id: Optional[str] = None
    zoho_invoice_id: Optional[str] = None


class InvoiceTemplateBase(BaseModel):
    name: str = Field(..., max_length=255)
    description: Optional[str] = None
    is_default: bool = False
    header_html: str = Field(..., description="HTML header with company branding")
    footer_html: str = Field(..., description="HTML footer with contact info")
    terms_and_conditions: str
    payment_instructions: str
    currency: str = Field("USD", max_length=3)
    tax_percentage: float = Field(0.0, ge=0, le=100)

class InvoiceTemplateCreate(InvoiceTemplateBase):
    pass

class InvoiceTemplateUpdate(BaseModel):
    name: Optional[str] = None
    description: Optional[str] = None
    is_default: Optional[bool] = None
    header_html: Optional[str] = None
    footer_html: Optional[str] = None
    terms_and_conditions: Optional[str] = None
    payment_instructions: Optional[str] = None
    tax_percentage: Optional[float] = None

class InvoiceTemplateOut(InvoiceTemplateBase):
    id: int
    created_by_user_id: int
    created_at: datetime
    updated_at: datetime
    
    class Config:
        from_attributes = True


class CRMIntegrationBase(BaseModel):
    provider: str = Field(..., description="XERO, ZOHO, QUICKBOOKS, CUSTOM")
    is_active: bool = True
    auto_sync: bool = True
    sync_invoices: bool = True
    sync_payments: bool = True
    sync_customers: bool = False

class CRMIntegrationCreate(CRMIntegrationBase):
    api_key: Optional[str] = None
    api_secret: Optional[str] = None
    oauth_token: Optional[str] = None
    oauth_refresh_token: Optional[str] = None

class CRMIntegrationUpdate(BaseModel):
    is_active: Optional[bool] = None
    auto_sync: Optional[bool] = None
    sync_invoices: Optional[bool] = None
    sync_payments: Optional[bool] = None
    sync_customers: Optional[bool] = None
    api_key: Optional[str] = None
    api_secret: Optional[str] = None

class CRMIntegrationOut(CRMIntegrationBase):
    id: int
    provider: str
    last_sync_date: Optional[datetime] = None
    last_sync_status: str
    created_by_user_id: int
    created_at: datetime
    updated_at: datetime
    
    class Config:
        from_attributes = True


# --- REPORTING & ANALYTICS ---

class InvoiceStatsOut(BaseModel):
    total_invoices: int
    total_revenue: float
    paid_invoices: int
    paid_amount: float
    pending_invoices: int
    pending_amount: float
    overdue_invoices: int
    overdue_amount: float
    average_days_to_payment: float
    invoice_acceptance_rate: float

class ClientRevenueOut(BaseModel):
    client_id: int
    client_name: str
    total_invoices: int
    total_revenue: float
    average_invoice_value: float
    last_invoice_date: Optional[date] = None

class QuotationAcceptanceRateOut(BaseModel):
    total_quotations: int
    accepted_quotations: int
    rejected_quotations: int
    acceptance_rate: float
    average_time_to_decision: Optional[float] = None

class InvoiceAgeingReportOut(BaseModel):
    current: float  # 0-30 days
    thirty_to_sixty: float  # 31-60 days
    sixty_to_ninety: float  # 61-90 days
    over_ninety: float  # 90+ days
    total_outstanding: float


# --- STAFF ATTENDANCE TRACKING ---

class AttendanceSessionCreate(BaseModel):
    device_type: Optional[str] = "web"  # 'laptop', 'mobile', 'tablet', 'web'
    device_info: Optional[str] = None
    ip_address: Optional[str] = None
    notes: Optional[str] = None

class AttendanceSessionOut(BaseModel):
    id: int
    user_id: int
    login_time: datetime
    logout_time: Optional[datetime] = None
    duration_minutes: Optional[int] = None
    duration_hours: Optional[float] = None
    is_active: bool
    device_type: Optional[str] = None
    device_info: Optional[str] = None
    ip_address: Optional[str] = None
    notes: Optional[str] = None
    created_at: datetime
    updated_at: datetime
    
    class Config:
        from_attributes = True

class AttendanceSessionUpdate(BaseModel):
    logout_time: Optional[datetime] = None
    duration_minutes: Optional[int] = None
    duration_hours: Optional[float] = None
    notes: Optional[str] = None

class StaffAttendanceCreate(BaseModel):
    user_id: int
    attendance_date: date
    is_present: bool = True
    is_half_day: bool = False
    is_on_leave: bool = False
    leave_reason: Optional[str] = None
    notes: Optional[str] = None

class StaffAttendanceOut(BaseModel):
    id: int
    user_id: int
    attendance_date: date
    total_sessions: int
    total_hours: float
    total_minutes: int
    first_login_time: Optional[datetime] = None
    last_logout_time: Optional[datetime] = None
    is_present: bool
    is_half_day: bool
    is_on_leave: bool
    leave_reason: Optional[str] = None
    notes: Optional[str] = None
    created_at: datetime
    updated_at: datetime
    
    class Config:
        from_attributes = True

class StaffAttendanceUpdate(BaseModel):
    is_present: Optional[bool] = None
    is_half_day: Optional[bool] = None
    is_on_leave: Optional[bool] = None
    leave_reason: Optional[str] = None
    notes: Optional[str] = None

class MonthlyAttendanceReportOut(BaseModel):
    id: int
    user_id: int
    month: int
    year: int
    report_date: datetime
    total_working_days: int
    days_present: int
    days_absent: int
    days_on_leave: int
    days_half_day: int
    total_hours_worked: float
    total_minutes_worked: int
    average_daily_hours: float
    attendance_percentage: float
    daily_breakdown: Optional[dict] = None
    is_sent: bool
    sent_at: Optional[datetime] = None
    sent_to: Optional[str] = None
    created_at: datetime
    updated_at: datetime
    
    class Config:
        from_attributes = True

class AttendanceStaffSummaryOut(BaseModel):
    user_id: int
    user_name: str
    user_email: str
    user_role: str
    days_present: int
    days_absent: int
    days_on_leave: int
    days_half_day: int
    total_hours_worked: float
    attendance_percentage: float

class MonthlyAttendanceSummaryOut(BaseModel):
    month: int
    year: int
    report_date: datetime
    total_staff: int
    staff_summaries: List[AttendanceStaffSummaryOut]
    is_sent: bool
    sent_at: Optional[datetime] = None

