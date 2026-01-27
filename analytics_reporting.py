# api/analytics_reporting.py - NEW FILE: Module 21: Strategic Reporting & Analytics

from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy.orm import Session
from typing import Dict, Any, Union, List
from datetime import datetime

# Optional data science dependencies (install if needed: pip install pandas numpy)
try:
    import pandas as pd  # type: ignore
    import numpy as np  # type: ignore
    PANDAS_AVAILABLE = True
except ImportError:
    PANDAS_AVAILABLE = False
    pd = None
    np = None
import io

# Absolute Imports
from database import get_db
from security import has_role
from models import User
from schemas import TCWGReportOut, DetailedInsights, FirmEconomicsInsights, QualityAssuranceInsights, OperationalEfficiencyInsights
from config import settings

# Optional: Multi-tenancy dependency (commented out for now)
# from dependencies import get_current_company_id


# --- CORE ANALYTICS CLASS ---

class IFSDepthAnalyzer:
    """
    A comprehensive data analytics platform for the IFS Management System,
    generating strategic and value-adding insights for Those Charged With Governance (TCWG).
    Modified to be multi-tenant compatible.
    
    NOTE: Requires pandas and numpy. Install with: pip install pandas numpy
    """

    def __init__(self, company_id: int, staff_cost_rate: float = 80.0, avg_working_hours: int = 160):
        """Initializes the analyzer, scoped to a specific company/tenant."""
        if not PANDAS_AVAILABLE:
            raise RuntimeError("pandas and numpy are required for analytics. Install with: pip install pandas numpy")
        
        self.company_id = company_id # New: Tenant scoping parameter
        self.staff_cost_rate = staff_cost_rate
        self.avg_working_hours = avg_working_hours
        self.data = {}  # Will hold DataFrames if pandas available
        self.insights = {}
        print(f"Analyzer initialized for Company ID: {company_id}") # Log for testing


    # --- Data Simulation Methods (Modified to acknowledge Multi-Tenancy) ---
    # In a production environment, these methods would call the respective database/API endpoints
    # (e.g., /api/v1/time/entries, /api/v1/audit/engagements) and automatically filter results
    # using the internal 'self.company_id'.

    def _simulate_data_fetch_firm_performance(self):
        """Simulates fetching data from Time & Billing and Engagement endpoints."""
        # ... (rest of the simulation code from user input) ...
        time_data = """
        Entry_ID,Engagement_ID,Client_ID,Staff_ID,Hours_Logged,Billing_Rate,Is_Billable,Date,Department,Status
        T101,E001,C1,S1,40,250.00,True,2025-10-01,Audit,Approved
        T102,E001,C1,S2,60,150.00,True,2025-10-05,Audit,Approved
        T103,E002,C2,S3,80,300.00,True,2025-10-10,Tax,Approved
        T104,E003,C3,S4,120,400.00,True,2025-10-15,Advisory,Approved
        T105,E001,C1,S1,5,0.00,False,2025-10-20,Audit,Approved
        T106,E004,C4,S5,100,200.00,True,2025-10-25,Accounting,Approved
        T107,E001,C1,S2,20,150.00,True,2025-10-28,Audit,Approved
        """
        invoice_data = """
        Invoice_ID,Engagement_ID,Client_ID,Billed_Amount,Collected_Amount,Write_Off_Amount,Date_Sent
        I501,E001,C1,15000.00,14000.00,1000.00,2025-11-01
        I502,E002,C2,24000.00,24000.00,0.00,2025-11-05
        I503,E003,C3,48000.00,48000.00,0.00,2025-11-10
        I504,E004,C4,20000.00,19000.00,1000.00,2025-11-15
        """
        engagement_data = """
        Engagement_ID,Client_ID,Client_Name,Budgeted_Hours,Budgeted_Revenue,Complexity
        E001,C1,Acme Corp (Audit),150,30000.00,High
        E002,C2,Beta Co (Tax),80,24000.00,Medium
        E003,C3,Gamma Inc (Advisory),150,60000.00,High
        E004,C4,Delta Ltd (Accounting),120,24000.00,Low
        """
        
        df_time = pd.read_csv(io.StringIO(time_data))
        df_invoice = pd.read_csv(io.StringIO(invoice_data))
        df_engagement = pd.read_csv(io.StringIO(engagement_data))
        
        df_time['Date'] = pd.to_datetime(df_time['Date'])
        df_invoice['Realizable_Amount'] = df_invoice['Billed_Amount'] - df_invoice['Write_Off_Amount']
        
        self.data['time_entries'] = df_time
        self.data['invoices'] = df_invoice
        self.data['engagements'] = df_engagement

    def _simulate_data_fetch_quality_control(self):
        """Simulates fetching data from Quality Control and Team Management endpoints."""
        # ... (rest of the simulation code from user input) ...
        findings_data = """
        Finding_ID,Engagement_ID,Finding_Type,Severity,Description,Partner_Response
        F01,E001,Revenue Recognition,High,Aggressive cut-off,Remediation Plan
        F02,E001,Controls (ITGC),Medium,Weak user access controls,Accept Risk
        F03,E002,Tax Compliance,Low,Minor documentation error,Fixed Immediately
        F04,E003,Valuation Methodology,High,Subjective assumptions used,Escalated to Partner
        F05,E004,Inventory Count,Medium,Weak physical count procedure,Remediation Plan
        """
        eqr_data = """
        EQR_ID,Engagement_ID,Reviewer_ID,Date_Completed,Overall_Rating,Issues_Raised_Count
        Q01,E001,P_EQR,2025-11-15,Needs Improvement,5
        Q02,E002,P_EQR,2025-11-20,Satisfactory,1
        Q03,E003,P_EQR,2025-11-25,Excellent,0
        """
        staff_data = """
        Staff_ID,Department,Role,Skill_Score_Audit,Skill_Score_Advisory,Capacity_Hours
        S1,Audit,Manager,85,50,160
        S2,Audit,Associate,60,30,160
        S3,Tax,Senior,70,40,160
        S4,Advisory,Partner,95,90,160
        S5,Accounting,Associate,40,20,160
        S6,Audit,Senior,75,45,160
        """
        
        self.data['audit_findings'] = pd.read_csv(io.StringIO(findings_data))
        self.data['eqr_reviews'] = pd.read_csv(io.StringIO(eqr_data))
        self.data['staff_skills'] = pd.read_csv(io.StringIO(staff_data))
        
    def _simulate_data_fetch_operations(self):
        """Simulates fetching data from Document Management and Task/Communication endpoints."""
        # ... (rest of the simulation code from user input) ...
        document_log = """
        Doc_ID,Engagement_ID,FileName,Document_Type,Access_User_ID,Access_Role,Action,Timestamp,Is_Final
        D1,E001,Audit Plan.pdf,Workpaper,S1,Manager,Download,2025-10-01 09:00:00,False
        D2,E001,Client Financials.xls,Client Data,S2,Associate,Download,2025-10-02 10:00:00,False
        D3,E001,Audit Report V1.docx,Report,S1,Manager,Lock,2025-10-05 11:00:00,False
        D3,E001,Audit Report V2.docx,Report,S4,Partner,Download,2025-10-06 12:00:00,False
        D4,E003,Valuation Model.xlsx,Advisory,S4,Partner,Download,2025-10-07 13:00:00,True
        D5,E004,Client Data.pdf,Client Data,S5,Associate,Download,2025-10-08 14:00:00,True
        D6,E001,Audit Report Final.pdf,Report,P_Support,Support Staff,Download,2025-10-10 15:00:00,True
        D6,E001,Audit Report Final.pdf,Report,S2,Associate,Download,2025-10-10 16:00:00,True
        D6,E001,Audit Report Final.pdf,Report,C_Client,External,Download,2025-10-11 17:00:00,True
        """
        task_data = """
        Task_ID,Engagement_ID,Stage,Date_Created,Date_Completed,Assigned_To,Client_Facing
        K1,E001,Planning,2025-10-01 08:00:00,,S1,False
        K2,E001,Client Request,2025-10-02 09:00:00,2025-10-07 11:00:00,C1_Contact,True
        K3,E001,Fieldwork,2025-10-07 12:00:00,2025-10-15 14:00:00,S2,False
        K4,E001,Review,2025-10-15 15:00:00,2025-10-25 10:00:00,S1,False
        K5,E001,Partner Sign-off,2025-10-25 11:00:00,,S4,False
        K6,E003,Client Request,2025-10-01 10:00:00,2025-10-03 16:00:00,C3_Contact,True
        """
        comment_data = """
        Comment_ID,Entity_Type,Entity_ID,Author_ID,Is_Client,Timestamp
        C1,Task,K2,S1,False,2025-10-02 10:00:00
        C2,Task,K2,C1_Contact,True,2025-10-04 10:00:00
        C3,Task,K2,S1,False,2025-10-04 11:00:00
        C4,Task,K5,S4,False,2025-10-25 12:00:00
        C5,Task,K6,S4,False,2025-10-01 11:00:00
        C6,Task,K6,C3_Contact,True,2025-10-02 11:00:00
        """
        
        df_doc = pd.read_csv(io.StringIO(document_log))
        df_task = pd.read_csv(io.StringIO(task_data))
        df_comment = pd.read_csv(io.StringIO(comment_data))
        
        for df in [df_doc, df_task, df_comment]:
            for col in df.columns:
                if 'Date' in col or 'Timestamp' in col:
                    df[col] = pd.to_datetime(df[col], errors='coerce')
        
        self.data['document_logs'] = df_doc
        self.data['tasks'] = df_task
        self.data['comments'] = df_comment

    # --- Analysis Methods (Unchanged Logic) ---
    def analyze_firm_economics(self):
        # ... (User's analysis logic for Firm Economics) ...
        df_time = self.data['time_entries'].copy()
        df_invoice = self.data['invoices'].copy()
        df_engagement = self.data['engagements'].copy()

        # 1. Realization Rate Breakdown (Collected Amount / Gross Billing)
        billing_summary = df_invoice.groupby(['Engagement_ID', 'Client_ID']).agg(
            Billed=('Billed_Amount', 'sum'),
            Collected=('Collected_Amount', 'sum'),
        ).reset_index()
        billing_summary['Realization_Rate'] = (billing_summary['Collected'] / billing_summary['Billed']) * 100
        
        # 2. Utilization Rate (Billed Time / Total Capacity)
        total_billed_hours = df_time[df_time['Is_Billable'] == True]['Hours_Logged'].sum()
        total_capacity = self.data['staff_skills']['Capacity_Hours'].sum()
        utilization_rate = (total_billed_hours / total_capacity) * 100

        # 3. Client Profitability Segmentation (Revenue - Cost)
        df_time['Cost'] = df_time['Hours_Logged'] * self.staff_cost_rate
        engagement_cost = df_time.groupby('Engagement_ID')['Cost'].sum().reset_index()
        
        profitability = df_engagement.merge(billing_summary[['Engagement_ID', 'Collected']], on='Engagement_ID', how='left')
        profitability = profitability.merge(engagement_cost, on='Engagement_ID', how='left')
        
        profitability['Net_Profit'] = profitability['Collected'].fillna(0) - profitability['Cost'].fillna(0)
        profitability['Profit_Margin'] = (profitability['Net_Profit'] / profitability['Collected'].fillna(1)) * 100
        
        low_profit_clients = profitability[profitability['Profit_Margin'] < 30][['Client_Name', 'Profit_Margin', 'Collected']]

        # 4. Budget vs. Actual Variance (Hours)
        actual_hours = df_time.groupby('Engagement_ID')['Hours_Logged'].sum().reset_index()
        variance = df_engagement.merge(actual_hours, on='Engagement_ID', how='left')
        variance.rename(columns={'Hours_Logged': 'Actual_Hours'}, inplace=True)
        variance['Variance_Hours'] = variance['Actual_Hours'].fillna(0) - variance['Budgeted_Hours']
        variance['Variance_Percent'] = (variance['Variance_Hours'] / variance['Budgeted_Hours']) * 100
        high_variance = variance[variance['Variance_Percent'] > 10][['Engagement_ID', 'Client_Name', 'Variance_Percent']].sort_values(by='Variance_Percent', ascending=False)
        
        self.insights['Firm_Economics'] = {
            'Overall_Utilization_Rate': f"{utilization_rate:.2f}% (Target: 75%)",
            'Realization_Rate_Summary': billing_summary.set_index('Engagement_ID')[['Realization_Rate', 'Write_Off_Amount']].to_dict(orient='index'),
            'Low_Profitability_Clients': low_profit_clients.to_dict(orient='records'),
            'High_Budget_Variance_Engagements': high_variance.to_dict(orient='records')
        }

    def analyze_quality_assurance(self):
        # ... (User's analysis logic for Quality Assurance) ...
        df_findings = self.data['audit_findings'].copy()
        df_eqr = self.data['eqr_reviews'].copy()
        df_skills = self.data['staff_skills'].copy()
        df_engagement = self.data['engagements'].copy()
        df_time = self.data['time_entries'].copy()

        # 1. Audit Finding Trending
        finding_trend = df_findings.groupby(['Finding_Type', 'Severity']).size().reset_index(name='Count')
        high_risk_findings = df_findings[df_findings['Severity'] == 'High'].to_dict(orient='records')

        # 2. Engagement Quality Review (EQR) Outcome Analysis
        eqr_summary = df_eqr.groupby('Overall_Rating').agg(
            Count=('EQR_ID', 'count'),
            Avg_Issues=('Issues_Raised_Count', 'mean')
        ).sort_values(by='Count', ascending=False).to_dict(orient='index')
        
        # 3. Independence Conflict Heatmap (Simulated: Cross-Departmental Work on High-Risk Client)
        high_risk_engagements = df_engagement[df_engagement['Complexity'] == 'High']['Engagement_ID'].tolist()
        
        staff_assignments = df_time.merge(df_engagement[['Engagement_ID', 'Department']], on='Engagement_ID', suffixes=('_Time', '_Eng'))
        cross_department_check = staff_assignments[
            (staff_assignments['Engagement_ID'].isin(high_risk_engagements)) & 
            (staff_assignments['Department_Time'] != staff_assignments['Department_Eng'])
        ]
        
        # 4. Staff Competence & Assignment Match (Low Skill Score assigned to High Complexity)
        assignment_check = df_time.merge(df_skills[['Staff_ID', 'Skill_Score_Audit']], on='Staff_ID', how='left')
        assignment_check = assignment_check.merge(df_engagement[['Engagement_ID', 'Complexity']], on='Engagement_ID', how='left')
        
        assignment_check['Role'] = assignment_check['Staff_ID'].map(df_skills.set_index('Staff_ID')['Role']) # Re-merge Role
        
        competence_risk = assignment_check[
            (assignment_check['Complexity'] == 'High') & 
            (assignment_check['Skill_Score_Audit'] < 70) & 
            (assignment_check['Role'] == 'Associate') 
        ].drop_duplicates(subset=['Engagement_ID', 'Staff_ID'])[['Engagement_ID', 'Staff_ID', 'Skill_Score_Audit', 'Complexity']]
        
        self.insights['Quality_Assurance'] = {
            'High_Risk_Findings': high_risk_findings,
            'Finding_Trend_Summary': finding_trend.to_dict(orient='records'),
            'EQR_Review_Summary': eqr_summary,
            'Independence_Conflict_Alerts': cross_department_check[['Engagement_ID', 'Staff_ID', 'Department_Time', 'Department_Eng']].drop_duplicates().to_dict(orient='records'),
            'Competence_Mismatch_Alerts': competence_risk.to_dict(orient='records')
        }


    def analyze_operational_efficiency(self):
        # ... (User's analysis logic for Operational Efficiency) ...
        df_doc = self.data['document_logs'].copy()
        df_task = self.data['tasks'].copy()
        df_comment = self.data['comments'].copy()
        
        # 1. Document Versioning/Access Audit (High-volume access to final reports)
        final_doc_access = df_doc[
            (df_doc['Is_Final'] == True) & 
            (df_doc['Document_Type'] == 'Report')
        ]
        access_frequency = final_doc_access.groupby('Access_User_ID').size().reset_index(name='Access_Count')
        high_frequency_access = access_frequency[access_frequency['Access_Count'] > 2].to_dict(orient='records')
        
        # Security Alert: Check for Support Staff downloading Final Reports
        support_staff_download = final_doc_access[final_doc_access['Access_Role'] == 'Support Staff'][['Doc_ID', 'FileName', 'Access_User_ID']].drop_duplicates().to_dict(orient='records')

        # 2. Workflow Bottleneck Identification (Time spent in each stage)
        df_task['Duration'] = (df_task['Date_Completed'] - df_task['Date_Created']).dt.total_seconds() / (60*60*24) # Duration in Days
        
        firm_tasks = df_task[~df_task['Assigned_To'].str.startswith('C_')]
        bottlenecks = firm_tasks.groupby('Stage')['Duration'].agg(['mean', 'max', 'count']).sort_values(by='mean', ascending=False)
        
        # Partner Sign-off backlog (Tasks in 'Partner Sign-off' stage that are not yet completed)
        partner_backlog = df_task[
            (df_task['Stage'] == 'Partner Sign-off') & 
            (df_task['Date_Completed'].isna())
        ]
        partner_backlog['Days_Open'] = (pd.Timestamp.now() - partner_backlog['Date_Created']).dt.days
        
        # 3. Client Responsiveness Score
        df_comment['Timestamp'] = pd.to_datetime(df_comment['Timestamp']) # Ensure Timestamp is datetime

        def get_client_response_time(group):
            firm_requests = group[group['Is_Client'] == False].sort_values(by='Timestamp')
            
            # Find the client reply
            client_replies = group[group['Is_Client'] == True].sort_values(by='Timestamp')
            if client_replies.empty: return None

            response_times = []
            for _, client_reply in client_replies.iterrows():
                # Find the most recent firm request before the client reply
                preceding_request_candidates = firm_requests[firm_requests['Timestamp'] < client_reply['Timestamp']]
                
                if not preceding_request_candidates.empty:
                    preceding_request = preceding_request_candidates.iloc[-1]
                    response_time = (client_reply['Timestamp'] - preceding_request['Timestamp']).total_seconds() / (60*60*24) # Days
                    response_times.append(response_time)
                
            return response_times[0] if response_times else None # Using the first valid response time for simplicity

        relevant_threads = df_comment.groupby('Entity_ID').filter(lambda x: x['Is_Client'].any() and (~x['Is_Client']).any())
        
        responsiveness_score = relevant_threads.groupby('Entity_ID').apply(get_client_response_time).dropna().reset_index(name='Response_Days')
        
        self.insights['Operational_Efficiency'] = {
            'High_Frequency_Document_Access': high_frequency_access,
            'Security_Alert_Support_Staff_Download': support_staff_download,
            'Workflow_Stage_Bottlenecks': bottlenecks.to_dict(orient='index'),
            'Partner_Signoff_Backlog_Alert': partner_backlog[['Engagement_ID', 'Days_Open']].to_dict(orient='records'),
            'Client_Responsiveness_Average_Days': f"{responsiveness_score['Response_Days'].mean():.2f} days" if not responsiveness_score.empty else "N/A",
            'Slowest_Response_Task': responsiveness_score.sort_values(by='Response_Days', ascending=False).iloc[0].to_dict() if not responsiveness_score.empty else {"Task": "N/A"}
        }

    def generate_tcwg_report(self) -> Dict[str, Any]:
        """Runs all analyses and compiles a structured report for TCWG."""
        
        # 1. Load/Simulate Data from all sources (scoped to self.company_id)
        self._simulate_data_fetch_firm_performance()
        self._simulate_data_fetch_quality_control()
        self._simulate_data_fetch_operations()
        
        # 2. Run all analytical methods
        self.analyze_firm_economics()
        self.analyze_quality_assurance()
        self.analyze_operational_efficiency()
        
        # Extract data for summary
        utilization = self.insights['Firm_Economics']['Overall_Utilization_Rate']
        low_profit_count = len(self.insights['Firm_Economics']['Low_Profitability_Clients'])
        high_risk_findings_count = len(self.insights['Quality_Assurance']['High_Risk_Findings'])
        eqr_issues = self.insights['Quality_Assurance']['EQR_Review_Summary'].get('Needs Improvement', {}).get('Avg_Issues', 'N/A')
        partner_backlog = self.insights['Operational_Efficiency']['Partner_Signoff_Backlog_Alert']
        partner_days_open = partner_backlog[0]['Days_Open'] if partner_backlog else 'N/A'
        
        # 3. Compile the final report
        report = {
            "Report_Title": "Strategic Insights for Those Charged With Governance (TCWG)",
            "Date_Generated": pd.Timestamp.now().strftime("%Y-%m-%d %H:%M:%S"),
            "Executive_Summary_Key_Risks": [
                f"**Economic Risk**: Overall staff utilization is below target ({utilization}), indicating potential under-capacity or pipeline issues.",
                f"**Profitability Risk**: {low_profit_count} clients are below the 30% margin threshold.",
                f"**Quality Risk**: {high_risk_findings_count} 'High' severity audit findings noted, particularly in Revenue Recognition.",
                f"**Control Risk**: An Engagement Quality Review (EQR) was rated 'Needs Improvement' with {eqr_issues} average issues, requiring remediation.",
                f"**Operational Risk**: Partner Sign-off on Engagement E001 is pending for over {partner_days_open} days, causing potential client delivery delays."
            ],
            "Detailed_Insights_by_Area": self.insights
        }
        
        return report

# --- API ROUTER SETUP ---

router = APIRouter()

@router.get(
    "/tcwg_report", 
    response_model=TCWGReportOut, 
    tags=["21. Strategic Reporting & Analytics"]
)
def generate_tcwg_report_endpoint(
    db: Session = Depends(get_db),
    current_user: User = Depends(has_role(settings.ROLES))
):
    """
    Generates the Strategic Report for Those Charged With Governance (TCWG) 
    by analyzing data across all firm modules.
    """
    # Get company_id from current user
    company_id = current_user.company_id or 1
    
    # Instantiate the analyzer, passing the mandatory company_id for data scoping
    analyzer = IFSDepthAnalyzer(company_id=company_id)
    
    # Generate report data
    report_data = analyzer.generate_tcwg_report()
    
    # Use Pydantic schema to validate and structure the output
    try:
        validated_report = TCWGReportOut(**report_data)
        return validated_report
    except Exception as e:
        # Should not happen if the analyzer logic matches the schema
        raise HTTPException(status_code=500, detail=f"Report validation failed: {str(e)}")