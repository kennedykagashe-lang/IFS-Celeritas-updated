# overdue_reporting.py - Weekly Overdue Invoice Reporting Module
from datetime import datetime, timedelta
from typing import List, Optional
from fastapi import APIRouter, Depends, HTTPException, status, BackgroundTasks
from sqlalchemy.orm import Session
from sqlalchemy import func

# Absolute imports
from database import get_db
from models import User, Invoice, Engagement, Client
from schemas import InvoiceOut
from security import User as UserModel, has_role
from config import settings
from pydantic import BaseModel, EmailStr

router = APIRouter()

# --- REQUEST/RESPONSE SCHEMAS ---

class OverdueInvoice(BaseModel):
    invoice_id: int
    invoice_date: datetime
    engagement_id: str
    client_name: str
    amount: float
    days_overdue: int
    status: str
    notes: Optional[str] = None

    class Config:
        from_attributes = True


class OverdueReportRequest(BaseModel):
    days_threshold: int = 30  # invoices overdue more than 30 days
    include_draft: bool = False  # include Draft status invoices
    recipient_roles: List[str] = ["Partner", "Manager", "Admin"]  # who receives emails


class OverdueReportResponse(BaseModel):
    report_date: datetime
    total_overdue_count: int
    total_overdue_amount: float
    overdue_invoices: List[OverdueInvoice]
    report_period_days: int
    generated_by_user_id: int


class EmailReport(BaseModel):
    subject: str
    recipient_email: EmailStr
    recipient_role: str
    total_invoices: int
    total_amount: float
    report_html: str
    sent_date: datetime


# --- UTILITY FUNCTIONS ---

def get_overdue_invoices(
    db: Session,
    days_threshold: int = 30,
    include_draft: bool = False
) -> List[dict]:
    """
    Query all invoices that are overdue by more than days_threshold days.
    Returns list of overdue invoice details with calculated days overdue.
    """
    cutoff_date = datetime.now() - timedelta(days=days_threshold)
    
    # Base query for invoices
    query = db.query(
        Invoice.id,
        Invoice.invoice_date,
        Invoice.engagement_id,
        Invoice.total_billed_amount,
        Invoice.status,
        Client.name.label('client_name')
    ).join(
        Engagement, Invoice.engagement_id == Engagement.id
    ).join(
        Client, Engagement.client_id == Client.id
    ).filter(
        Invoice.invoice_date <= cutoff_date  # Older than threshold
    )
    
    # Exclude Draft unless explicitly requested
    if not include_draft:
        query = query.filter(Invoice.status != "Draft")
    
    # Exclude fully paid invoices
    query = query.filter(Invoice.status != "Paid")
    
    # Order by most overdue first
    query = query.order_by(Invoice.invoice_date.asc())
    
    results = query.all()
    
    # Convert to dict format with calculated days_overdue
    overdue_list = []
    for result in results:
        days_overdue = (datetime.now() - result.invoice_date).days
        overdue_list.append({
            'invoice_id': result.id,
            'invoice_date': result.invoice_date,
            'engagement_id': result.engagement_id,
            'client_name': result.client_name,
            'amount': result.total_billed_amount,
            'days_overdue': days_overdue,
            'status': result.status,
            'notes': None
        })
    
    return overdue_list


def generate_html_report(
    overdue_invoices: List[dict],
    total_amount: float,
    days_threshold: int = 30
) -> str:
    """
    Generate HTML email report for overdue invoices.
    Returns formatted HTML string ready for email.
    """
    report_date = datetime.now().strftime("%B %d, %Y")
    
    # HTML header
    html = f"""
    <!DOCTYPE html>
    <html>
    <head>
        <style>
            body {{
                font-family: Arial, sans-serif;
                color: #333;
                background-color: #f5f5f5;
            }}
            .container {{
                max-width: 900px;
                margin: 0 auto;
                background-color: #ffffff;
                padding: 20px;
                border-radius: 8px;
                box-shadow: 0 2px 4px rgba(0,0,0,0.1);
            }}
            .header {{
                border-bottom: 3px solid #d9534f;
                padding-bottom: 15px;
                margin-bottom: 20px;
            }}
            .header h1 {{
                margin: 0;
                color: #d9534f;
                font-size: 28px;
            }}
            .header p {{
                margin: 5px 0 0 0;
                color: #666;
                font-size: 14px;
            }}
            .summary {{
                background-color: #fff3cd;
                border-left: 4px solid #ffc107;
                padding: 15px;
                margin-bottom: 20px;
                border-radius: 4px;
            }}
            .summary h2 {{
                margin: 0 0 10px 0;
                color: #856404;
                font-size: 18px;
            }}
            .summary-stats {{
                display: grid;
                grid-template-columns: 1fr 1fr;
                gap: 15px;
            }}
            .stat {{
                background-color: #fff;
                padding: 10px;
                border-radius: 4px;
            }}
            .stat-label {{
                font-size: 12px;
                color: #666;
                text-transform: uppercase;
            }}
            .stat-value {{
                font-size: 24px;
                font-weight: bold;
                color: #d9534f;
            }}
            table {{
                width: 100%;
                border-collapse: collapse;
                margin-top: 20px;
            }}
            th {{
                background-color: #f8f9fa;
                padding: 12px;
                text-align: left;
                border-bottom: 2px solid #dee2e6;
                font-weight: bold;
                color: #333;
            }}
            td {{
                padding: 12px;
                border-bottom: 1px solid #dee2e6;
            }}
            tr:hover {{
                background-color: #f8f9fa;
            }}
            .days-overdue {{
                font-weight: bold;
                padding: 4px 8px;
                border-radius: 4px;
            }}
            .days-overdue.critical {{
                background-color: #f8d7da;
                color: #721c24;
            }}
            .days-overdue.warning {{
                background-color: #fff3cd;
                color: #856404;
            }}
            .footer {{
                margin-top: 30px;
                padding-top: 15px;
                border-top: 1px solid #dee2e6;
                font-size: 12px;
                color: #666;
            }}
            .action-required {{
                background-color: #f8d7da;
                border: 1px solid #f5c6cb;
                padding: 15px;
                border-radius: 4px;
                margin-top: 20px;
                color: #721c24;
            }}
        </style>
    </head>
    <body>
        <div class="container">
            <div class="header">
                <h1>⚠️ Weekly Overdue Invoice Report</h1>
                <p>Generated on {report_date}</p>
                <p>Invoices overdue by more than {days_threshold} days</p>
            </div>
    """
    
    # Summary section
    html += f"""
            <div class="summary">
                <h2>Summary</h2>
                <div class="summary-stats">
                    <div class="stat">
                        <div class="stat-label">Total Overdue Invoices</div>
                        <div class="stat-value">{len(overdue_invoices)}</div>
                    </div>
                    <div class="stat">
                        <div class="stat-label">Total Amount Overdue</div>
                        <div class="stat-value">${total_amount:,.2f}</div>
                    </div>
                </div>
            </div>
    """
    
    # Table section
    if overdue_invoices:
        html += """
            <table>
                <thead>
                    <tr>
                        <th>Invoice ID</th>
                        <th>Client Name</th>
                        <th>Invoice Date</th>
                        <th>Days Overdue</th>
                        <th>Amount</th>
                        <th>Status</th>
                    </tr>
                </thead>
                <tbody>
        """
        
        for invoice in overdue_invoices:
            days = invoice['days_overdue']
            class_name = 'critical' if days > 60 else 'warning'
            invoice_date = invoice['invoice_date'].strftime('%Y-%m-%d')
            
            html += f"""
                    <tr>
                        <td>#{invoice['invoice_id']}</td>
                        <td>{invoice['client_name']}</td>
                        <td>{invoice_date}</td>
                        <td><span class="days-overdue {class_name}">{days} days</span></td>
                        <td>${invoice['amount']:,.2f}</td>
                        <td>{invoice['status']}</td>
                    </tr>
            """
        
        html += """
                </tbody>
            </table>
        """
    else:
        html += """
            <div class="action-required">
                <strong>✓ Great News!</strong><br>
                There are no invoices overdue by more than 30 days. All invoices are current!
            </div>
        """
    
    # Action required section (if there are overdue invoices)
    if overdue_invoices:
        html += """
            <div class="action-required">
                <strong>⚠️ Action Required</strong><br>
                Please review the overdue invoices above and take appropriate collection action.
                <ul>
                    <li>Contact clients to follow up on payment</li>
                    <li>Review engagement status and client payment terms</li>
                    <li>Consider escalation for invoices >60 days overdue</li>
                    <li>Update invoice status as payments are received</li>
                </ul>
            </div>
        """
    
    # Footer
    html += """
            <div class="footer">
                <p><strong>IFS Celeritas Management System</strong></p>
                <p>This is an automated weekly report. For questions or to modify report settings, contact your system administrator.</p>
                <p style="font-size: 11px; color: #999; margin-top: 15px;">
                    This report is confidential and intended only for authorized firm personnel.
                </p>
            </div>
        </div>
    </body>
    </html>
    """
    
    return html


def send_email_report(
    recipient_email: str,
    recipient_role: str,
    subject: str,
    html_content: str
) -> bool:
    """
    Send email report to recipient.
    
    Note: In production, integrate with email service (SendGrid, AWS SES, etc.)
    For now, returns True (simulation).
    """
    # TODO: Implement actual email sending
    # import smtplib
    # from email.mime.text import MIMEText
    # from email.mime.multipart import MIMEMultipart
    
    # In production:
    # msg = MIMEMultipart('alternative')
    # msg['Subject'] = subject
    # msg['From'] = settings.EMAIL_FROM
    # msg['To'] = recipient_email
    # msg.attach(MIMEText(html_content, 'html'))
    # 
    # with smtplib.SMTP(settings.SMTP_SERVER, settings.SMTP_PORT) as server:
    #     server.starttls()
    #     server.login(settings.SMTP_USER, settings.SMTP_PASSWORD)
    #     server.sendmail(settings.EMAIL_FROM, [recipient_email], msg.as_string())
    
    print(f"[EMAIL SENT] To: {recipient_email}, Role: {recipient_role}, Subject: {subject}")
    return True


# --- API ENDPOINTS ---

@router.get("/overdue-report", response_model=OverdueReportResponse)
def get_overdue_report(
    days_threshold: int = 30,
    include_draft: bool = False,
    db: Session = Depends(get_db),
    current_user: UserModel = Depends(has_role(["Partner", "Manager", "Admin"]))
):
    """
    GET /api/v1/reporting/overdue-report
    
    Get list of all invoices overdue by more than the specified threshold (default 30 days).
    Only accessible by Partner, Manager, and Admin roles.
    
    Query Parameters:
    - days_threshold: Minimum days overdue (default: 30)
    - include_draft: Include Draft status invoices (default: false)
    """
    
    overdue_invoices = get_overdue_invoices(db, days_threshold, include_draft)
    
    total_amount = sum([inv['amount'] for inv in overdue_invoices])
    
    return OverdueReportResponse(
        report_date=datetime.now(),
        total_overdue_count=len(overdue_invoices),
        total_overdue_amount=total_amount,
        overdue_invoices=overdue_invoices,
        report_period_days=days_threshold,
        generated_by_user_id=current_user.id
    )


@router.post("/send-weekly-report")
def send_weekly_overdue_report(
    background_tasks: BackgroundTasks,
    days_threshold: int = 30,
    db: Session = Depends(get_db),
    current_user: UserModel = Depends(has_role(["Partner", "Manager", "Admin"]))
):
    """
    POST /api/v1/reporting/send-weekly-report
    
    Generate and send weekly overdue invoice report to all Partners, Managers, and Admins.
    This runs the report generation and email sending in the background.
    
    Query Parameters:
    - days_threshold: Minimum days overdue (default: 30)
    
    Returns confirmation of email send initiation.
    """
    
    # Get all overdue invoices
    overdue_invoices = get_overdue_invoices(db, days_threshold, include_draft=False)
    total_amount = sum([inv['amount'] for inv in overdue_invoices])
    
    # Get report HTML
    html_report = generate_html_report(overdue_invoices, total_amount, days_threshold)
    
    # Get all users with Partner, Manager, or Admin roles
    recipient_roles = ["Partner", "Manager", "Admin"]
    recipients = db.query(User).filter(User.role.in_(recipient_roles)).filter(User.is_active == True).all()
    
    if not recipients:
        raise HTTPException(
            status_code=404,
            detail="No active partners, managers, or administrators found to send report to."
        )
    
    # Send email to each recipient in background
    subject = f"Weekly Overdue Invoice Report - {datetime.now().strftime('%B %d, %Y')}"
    
    for recipient in recipients:
        background_tasks.add_task(
            send_email_report,
            recipient_email=recipient.email,
            recipient_role=recipient.role,
            subject=subject,
            html_content=html_report
        )
    
    return {
        "status": "Report generation and distribution initiated",
        "report_date": datetime.now(),
        "days_threshold": days_threshold,
        "total_invoices_overdue": len(overdue_invoices),
        "total_amount_overdue": total_amount,
        "recipients_count": len(recipients),
        "message": f"Weekly report will be sent to {len(recipients)} recipients (Partners, Managers, Admins)"
    }


@router.get("/overdue-by-client")
def get_overdue_invoices_by_client(
    days_threshold: int = 30,
    db: Session = Depends(get_db),
    current_user: UserModel = Depends(has_role(["Partner", "Manager", "Admin"]))
):
    """
    GET /api/v1/reporting/overdue-by-client
    
    Get overdue invoices grouped and aggregated by client.
    Shows total overdue amount per client for easier follow-up.
    """
    
    overdue_invoices = get_overdue_invoices(db, days_threshold, include_draft=False)
    
    # Group by client
    client_totals = {}
    for invoice in overdue_invoices:
        client = invoice['client_name']
        if client not in client_totals:
            client_totals[client] = {
                'total_amount': 0,
                'invoice_count': 0,
                'oldest_invoice_days': 0
            }
        client_totals[client]['total_amount'] += invoice['amount']
        client_totals[client]['invoice_count'] += 1
        client_totals[client]['oldest_invoice_days'] = max(
            client_totals[client]['oldest_invoice_days'],
            invoice['days_overdue']
        )
    
    # Sort by total amount (descending)
    sorted_clients = sorted(
        client_totals.items(),
        key=lambda x: x[1]['total_amount'],
        reverse=True
    )
    
    return {
        "report_date": datetime.now(),
        "days_threshold": days_threshold,
        "total_clients_with_overdue": len(sorted_clients),
        "total_overdue_amount": sum([c[1]['total_amount'] for c in sorted_clients]),
        "clients": [
            {
                "client_name": client,
                "total_overdue_amount": data['total_amount'],
                "invoice_count": data['invoice_count'],
                "oldest_overdue_days": data['oldest_invoice_days']
            }
            for client, data in sorted_clients
        ]
    }


@router.get("/overdue-aging")
def get_overdue_aging_report(
    db: Session = Depends(get_db),
    current_user: UserModel = Depends(has_role(["Partner", "Manager", "Admin"]))
):
    """
    GET /api/v1/reporting/overdue-aging
    
    Get overdue invoices organized by aging buckets:
    - 30-60 days overdue
    - 61-90 days overdue
    - 91+ days overdue (critical)
    
    Useful for prioritizing collection efforts.
    """
    
    overdue_invoices = get_overdue_invoices(db, days_threshold=30, include_draft=False)
    
    aging_buckets = {
        "30_to_60": {"count": 0, "amount": 0},
        "61_to_90": {"count": 0, "amount": 0},
        "91_plus": {"count": 0, "amount": 0}
    }
    
    for invoice in overdue_invoices:
        days = invoice['days_overdue']
        if 30 <= days <= 60:
            bucket = "30_to_60"
        elif 61 <= days <= 90:
            bucket = "61_to_90"
        else:
            bucket = "91_plus"
        
        aging_buckets[bucket]["count"] += 1
        aging_buckets[bucket]["amount"] += invoice['amount']
    
    return {
        "report_date": datetime.now(),
        "aging_analysis": {
            "30_to_60_days": {
                "count": aging_buckets["30_to_60"]["count"],
                "total_amount": aging_buckets["30_to_60"]["amount"],
                "description": "30-60 days overdue"
            },
            "61_to_90_days": {
                "count": aging_buckets["61_to_90"]["count"],
                "total_amount": aging_buckets["61_to_90"]["amount"],
                "description": "61-90 days overdue"
            },
            "91_plus_days": {
                "count": aging_buckets["91_plus"]["count"],
                "total_amount": aging_buckets["91_plus"]["amount"],
                "description": "91+ days overdue (Critical)"
            }
        },
        "total_overdue": {
            "count": sum([b["count"] for b in aging_buckets.values()]),
            "amount": sum([b["amount"] for b in aging_buckets.values()])
        }
    }
