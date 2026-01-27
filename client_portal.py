# client_portal.py - Client Portal & Correspondence Management
from fastapi import APIRouter, Depends, HTTPException, status, UploadFile, File
from sqlalchemy.orm import Session
from typing import List, Optional
from datetime import datetime
from database import get_db
from models import (
    Client, Engagement, User, ClientPortalUser, PortalCorrespondence, 
    ClientFeedbackPortal, EngagementTeamAssessment
)
from schemas import (
    ClientPortalUserCreate, ClientPortalUserOut, 
    PortalCorrespondenceCreate, PortalCorrespondenceOut,
    ClientFeedbackCreate, ClientFeedbackOut,
    EngagementTeamAssessmentOut
)
from security import has_role
from config import settings
import uuid
from datetime import timedelta
from sqlalchemy import and_

router = APIRouter()

# =============================================================================
# CLIENT PORTAL USER MANAGEMENT
# =============================================================================

@router.post("/portal-users", response_model=ClientPortalUserOut, status_code=status.HTTP_201_CREATED)
def create_portal_user(
    portal_user: ClientPortalUserCreate,
    db: Session = Depends(get_db),
    current_user: User = Depends(has_role(["Admin", "Partner", "Manager"]))
):
    """
    Create a new client portal user.
    Allows adding client email addresses to the portal platform.
    
    **Requirements:**
    - email: Client contact email
    - client_id: Associated client
    - contact_name: Name of client contact
    - access_level: "VIEWER" or "EDITOR"
    """
    # Verify client exists
    client = db.query(Client).filter(Client.id == portal_user.client_id).first()
    if not client:
        raise HTTPException(status_code=404, detail="Client not found")
    
    # Check if portal user already exists for this email
    existing_user = db.query(ClientPortalUser).filter(
        and_(
            ClientPortalUser.email == portal_user.email,
            ClientPortalUser.client_id == portal_user.client_id
        )
    ).first()
    if existing_user:
        raise HTTPException(status_code=400, detail="Portal user already exists for this email and client")
    
    # Create portal user with unique token for login
    db_portal_user = ClientPortalUser(
        client_id=portal_user.client_id,
        email=portal_user.email,
        contact_name=portal_user.contact_name,
        contact_title=portal_user.contact_title,
        phone_number=portal_user.phone_number,
        access_level=portal_user.access_level,
        portal_login_token=str(uuid.uuid4()),
        date_invited=datetime.utcnow(),
        invited_by_user_id=current_user.id,
        is_active=True
    )
    
    db.add(db_portal_user)
    db.commit()
    db.refresh(db_portal_user)
    
    return db_portal_user


@router.get("/portal-users/{client_id}", response_model=List[ClientPortalUserOut])
def get_client_portal_users(
    client_id: int,
    db: Session = Depends(get_db),
    current_user: User = Depends(has_role(["Admin", "Partner", "Manager"]))
):
    """
    Get all portal users for a specific client.
    Returns all client contacts with portal access.
    """
    client = db.query(Client).filter(Client.id == client_id).first()
    if not client:
        raise HTTPException(status_code=404, detail="Client not found")
    
    portal_users = db.query(ClientPortalUser).filter(
        ClientPortalUser.client_id == client_id
    ).all()
    
    return portal_users


@router.put("/portal-users/{portal_user_id}", response_model=ClientPortalUserOut)
def update_portal_user(
    portal_user_id: int,
    updates: dict,
    db: Session = Depends(get_db),
    current_user: User = Depends(has_role(["Admin", "Partner", "Manager"]))
):
    """
    Update portal user details (name, phone, access level, active status).
    """
    portal_user = db.query(ClientPortalUser).filter(ClientPortalUser.id == portal_user_id).first()
    if not portal_user:
        raise HTTPException(status_code=404, detail="Portal user not found")
    
    # Allow updating specific fields
    allowed_fields = ["contact_name", "contact_title", "phone_number", "access_level", "is_active"]
    for field, value in updates.items():
        if field in allowed_fields:
            setattr(portal_user, field, value)
    
    db.commit()
    db.refresh(portal_user)
    return portal_user


@router.delete("/portal-users/{portal_user_id}", status_code=status.HTTP_204_NO_CONTENT)
def deactivate_portal_user(
    portal_user_id: int,
    db: Session = Depends(get_db),
    current_user: User = Depends(has_role(["Admin", "Partner", "Manager"]))
):
    """
    Deactivate a portal user (soft delete).
    """
    portal_user = db.query(ClientPortalUser).filter(ClientPortalUser.id == portal_user_id).first()
    if not portal_user:
        raise HTTPException(status_code=404, detail="Portal user not found")
    
    portal_user.is_active = False
    portal_user.date_deactivated = datetime.utcnow()
    
    db.commit()
    return None


# =============================================================================
# CORRESPONDENCE TRACKING
# =============================================================================

@router.post("/correspondence", response_model=PortalCorrespondenceOut, status_code=status.HTTP_201_CREATED)
def add_correspondence(
    correspondence: PortalCorrespondenceCreate,
    db: Session = Depends(get_db),
    current_user: User = Depends(has_role(settings.ROLES))
):
    """
    Log correspondence with client (email, meeting, document exchange, etc).
    Creates audit trail from planning to conclusion of engagement.
    
    **Requirements:**
    - engagement_id: Associated engagement
    - correspondence_type: EMAIL, MEETING, DOCUMENT_EXCHANGE, QUERY, UPDATE
    - subject: Subject/title
    - message: Detailed message
    """
    # Verify engagement exists
    engagement = db.query(Engagement).filter(Engagement.id == correspondence.engagement_id).first()
    if not engagement:
        raise HTTPException(status_code=404, detail="Engagement not found")
    
    # Create correspondence record
    db_correspondence = PortalCorrespondence(
        engagement_id=correspondence.engagement_id,
        client_id=engagement.client_id,
        correspondence_type=correspondence.correspondence_type,
        subject=correspondence.subject,
        message=correspondence.message,
        attachments=correspondence.attachments,
        logged_by_user_id=current_user.id,
        logged_at=datetime.utcnow(),
        from_party=correspondence.from_party,  # CLIENT or TEAM
        is_visible_to_client=correspondence.is_visible_to_client
    )
    
    db.add(db_correspondence)
    db.commit()
    db.refresh(db_correspondence)
    
    return db_correspondence


@router.get("/correspondence/{engagement_id}", response_model=List[PortalCorrespondenceOut])
def get_engagement_correspondence(
    engagement_id: str,
    db: Session = Depends(get_db),
    current_user: User = Depends(has_role(settings.ROLES))
):
    """
    Retrieve all correspondence for an engagement.
    Tracks all communications from planning to conclusion.
    """
    engagement = db.query(Engagement).filter(Engagement.id == engagement_id).first()
    if not engagement:
        raise HTTPException(status_code=404, detail="Engagement not found")
    
    correspondence = db.query(PortalCorrespondence).filter(
        PortalCorrespondence.engagement_id == engagement_id
    ).order_by(PortalCorrespondence.logged_at.desc()).all()
    
    return correspondence


@router.get("/correspondence-summary/{client_id}")
def get_client_correspondence_summary(
    client_id: int,
    db: Session = Depends(get_db),
    current_user: User = Depends(has_role(["Admin", "Partner", "Manager"]))
):
    """
    Get summary of all correspondence for a client across all engagements.
    """
    client = db.query(Client).filter(Client.id == client_id).first()
    if not client:
        raise HTTPException(status_code=404, detail="Client not found")
    
    correspondence = db.query(PortalCorrespondence).filter(
        PortalCorrespondence.client_id == client_id
    ).all()
    
    # Generate summary statistics
    summary = {
        "client_id": client_id,
        "client_name": client.name,
        "total_correspondence": len(correspondence),
        "by_type": {},
        "by_engagement": {},
        "recent_items": []
    }
    
    for item in correspondence:
        # Count by type
        corr_type = item.correspondence_type
        summary["by_type"][corr_type] = summary["by_type"].get(corr_type, 0) + 1
        
        # Count by engagement
        eng_id = item.engagement_id
        if eng_id not in summary["by_engagement"]:
            summary["by_engagement"][eng_id] = {"count": 0, "latest": None}
        summary["by_engagement"][eng_id]["count"] += 1
        summary["by_engagement"][eng_id]["latest"] = item.logged_at.isoformat()
    
    # Get 10 most recent
    summary["recent_items"] = [
        {
            "id": item.id,
            "type": item.correspondence_type,
            "subject": item.subject,
            "date": item.logged_at.isoformat(),
            "from": item.from_party
        }
        for item in sorted(correspondence, key=lambda x: x.logged_at, reverse=True)[:10]
    ]
    
    return summary


# =============================================================================
# CLIENT FEEDBACK & ASSESSMENT
# =============================================================================

@router.post("/feedback", response_model=ClientFeedbackOut, status_code=status.HTTP_201_CREATED)
def submit_client_feedback(
    feedback: ClientFeedbackCreate,
    db: Session = Depends(get_db),
    current_user: User = Depends(has_role(settings.ROLES))
):
    """
    Submit client feedback on engagement completion.
    Captures quality assessment input from client perspective.
    
    **Requirements:**
    - engagement_id: Engagement being assessed
    - overall_rating: 1-5 scale
    - service_quality_rating: 1-5 scale
    - staff_professionalism_rating: 1-5 scale
    - comment: Detailed feedback
    """
    # Verify engagement exists
    engagement = db.query(Engagement).filter(Engagement.id == feedback.engagement_id).first()
    if not engagement:
        raise HTTPException(status_code=404, detail="Engagement not found")
    
    # Create feedback record
    db_feedback = ClientFeedbackPortal(
        engagement_id=feedback.engagement_id,
        client_id=engagement.client_id,
        overall_rating=feedback.overall_rating,
        service_quality_rating=feedback.service_quality_rating,
        staff_professionalism_rating=feedback.staff_professionalism_rating,
        delivery_timeliness_rating=feedback.delivery_timeliness_rating,
        communication_rating=feedback.communication_rating,
        value_for_money_rating=feedback.value_for_money_rating,
        comment=feedback.comment,
        would_recommend=feedback.would_recommend,
        submitted_by_user_id=current_user.id,
        submitted_at=datetime.utcnow(),
        submission_method=feedback.submission_method
    )
    
    db.add(db_feedback)
    db.commit()
    db.refresh(db_feedback)
    
    return db_feedback


@router.get("/feedback/{engagement_id}", response_model=ClientFeedbackOut)
def get_engagement_feedback(
    engagement_id: str,
    db: Session = Depends(get_db),
    current_user: User = Depends(has_role(["Admin", "Partner", "Manager"]))
):
    """
    Retrieve client feedback for an engagement.
    """
    feedback = db.query(ClientFeedbackPortal).filter(
        ClientFeedbackPortal.engagement_id == engagement_id
    ).first()
    
    if not feedback:
        raise HTTPException(status_code=404, detail="No feedback found for this engagement")
    
    return feedback


@router.get("/feedback/client/{client_id}")
def get_client_feedback_history(
    client_id: int,
    db: Session = Depends(get_db),
    current_user: User = Depends(has_role(["Admin", "Partner", "Manager"]))
):
    """
    Get all feedback history for a client across engagements.
    Used for client satisfaction trends and quality assessment.
    """
    client = db.query(Client).filter(Client.id == client_id).first()
    if not client:
        raise HTTPException(status_code=404, detail="Client not found")
    
    feedback_list = db.query(ClientFeedbackPortal).filter(
        ClientFeedbackPortal.client_id == client_id
    ).order_by(ClientFeedbackPortal.submitted_at.desc()).all()
    
    if not feedback_list:
        return {
            "client_id": client_id,
            "client_name": client.name,
            "total_feedback_received": 0,
            "feedback_items": []
        }
    
    # Calculate averages
    avg_overall = sum(f.overall_rating for f in feedback_list) / len(feedback_list)
    avg_quality = sum(f.service_quality_rating for f in feedback_list) / len(feedback_list)
    avg_professionalism = sum(f.staff_professionalism_rating for f in feedback_list) / len(feedback_list)
    recommend_rate = (sum(1 for f in feedback_list if f.would_recommend) / len(feedback_list)) * 100
    
    return {
        "client_id": client_id,
        "client_name": client.name,
        "total_feedback_received": len(feedback_list),
        "average_overall_rating": round(avg_overall, 2),
        "average_service_quality": round(avg_quality, 2),
        "average_professionalism": round(avg_professionalism, 2),
        "recommendation_rate": round(recommend_rate, 2),
        "feedback_items": feedback_list
    }


# =============================================================================
# TEAM ASSESSMENT BASED ON FEEDBACK
# =============================================================================

@router.post("/team-assessment/{engagement_id}", response_model=EngagementTeamAssessmentOut, status_code=status.HTTP_201_CREATED)
def create_team_assessment(
    engagement_id: str,
    assessment_data: dict,
    db: Session = Depends(get_db),
    current_user: User = Depends(has_role(["Partner", "Manager"]))
):
    """
    Create team performance assessment based on client feedback and engagement metrics.
    Used for performance reviews and staff development.
    
    **Assessment Considers:**
    - Client feedback ratings
    - Correspondence quality and timeliness
    - Engagement completion metrics
    - Professionalism and communication
    """
    # Verify engagement exists
    engagement = db.query(Engagement).filter(Engagement.id == engagement_id).first()
    if not engagement:
        raise HTTPException(status_code=404, detail="Engagement not found")
    
    # Get client feedback for this engagement
    client_feedback = db.query(ClientFeedbackPortal).filter(
        ClientFeedbackPortal.engagement_id == engagement_id
    ).first()
    
    # Get correspondence data
    correspondence = db.query(PortalCorrespondence).filter(
        PortalCorrespondence.engagement_id == engagement_id
    ).all()
    
    # Create assessment
    db_assessment = EngagementTeamAssessment(
        engagement_id=engagement_id,
        client_id=engagement.client_id,
        assessment_date=datetime.utcnow(),
        assessed_by_user_id=current_user.id,
        client_feedback_rating=client_feedback.overall_rating if client_feedback else None,
        service_quality_score=client_feedback.service_quality_rating if client_feedback else None,
        professionalism_score=client_feedback.staff_professionalism_rating if client_feedback else None,
        communication_score=client_feedback.communication_rating if client_feedback else None,
        total_correspondence_count=len(correspondence),
        correspondence_timeliness=assessment_data.get("correspondence_timeliness", "GOOD"),
        team_collaboration_notes=assessment_data.get("team_collaboration_notes"),
        strengths=assessment_data.get("strengths"),
        improvement_areas=assessment_data.get("improvement_areas"),
        overall_assessment=assessment_data.get("overall_assessment"),
        recommendation_for_future_engagement=assessment_data.get("recommendation_for_future_engagement")
    )
    
    db.add(db_assessment)
    db.commit()
    db.refresh(db_assessment)
    
    return db_assessment


@router.get("/team-assessment/{engagement_id}", response_model=EngagementTeamAssessmentOut)
def get_team_assessment(
    engagement_id: str,
    db: Session = Depends(get_db),
    current_user: User = Depends(has_role(["Admin", "Partner", "Manager"]))
):
    """
    Retrieve team assessment for an engagement.
    """
    assessment = db.query(EngagementTeamAssessment).filter(
        EngagementTeamAssessment.engagement_id == engagement_id
    ).first()
    
    if not assessment:
        raise HTTPException(status_code=404, detail="No assessment found for this engagement")
    
    return assessment


# =============================================================================
# PDF FEEDBACK REPORT GENERATION
# =============================================================================

@router.get("/feedback-report/{engagement_id}/pdf")
def generate_feedback_report_pdf(
    engagement_id: str,
    db: Session = Depends(get_db),
    current_user: User = Depends(has_role(["Admin", "Partner", "Manager"]))
):
    """
    Generate comprehensive PDF feedback report for engagement completion.
    Includes:
    - Client feedback summary
    - Correspondence tracking
    - Team assessment
    - Performance metrics
    - Recommendations
    
    Used for assessing engagement team performance and quality.
    """
    try:
        from reportlab.lib.pagesizes import letter, A4
        from reportlab.lib.styles import getSampleStyleSheet, ParagraphStyle
        from reportlab.lib.units import inch
        from reportlab.platypus import SimpleDocTemplate, Table, TableStyle, Paragraph, Spacer, PageBreak
        from reportlab.lib import colors
        from reportlab.lib.enums import TA_CENTER, TA_LEFT, TA_RIGHT, TA_JUSTIFY
        from io import BytesIO
    except ImportError:
        raise HTTPException(
            status_code=500,
            detail="PDF generation library not installed. Install: pip install reportlab"
        )
    
    # Verify engagement exists
    engagement = db.query(Engagement).filter(Engagement.id == engagement_id).first()
    if not engagement:
        raise HTTPException(status_code=404, detail="Engagement not found")
    
    # Get client info
    client = db.query(Client).filter(Client.id == engagement.client_id).first()
    
    # Get feedback
    feedback = db.query(ClientFeedbackPortal).filter(
        ClientFeedbackPortal.engagement_id == engagement_id
    ).first()
    
    # Get correspondence
    correspondence = db.query(PortalCorrespondence).filter(
        PortalCorrespondence.engagement_id == engagement_id
    ).all()
    
    # Get assessment
    assessment = db.query(EngagementTeamAssessment).filter(
        EngagementTeamAssessment.engagement_id == engagement_id
    ).first()
    
    # Create PDF
    pdf_buffer = BytesIO()
    doc = SimpleDocTemplate(pdf_buffer, pagesize=letter)
    story = []
    styles = getSampleStyleSheet()
    
    # Title
    title_style = ParagraphStyle(
        'CustomTitle',
        parent=styles['Heading1'],
        fontSize=16,
        textColor=colors.HexColor('#003366'),
        spaceAfter=12,
        alignment=TA_CENTER,
        fontName='Helvetica-Bold'
    )
    story.append(Paragraph("CLIENT FEEDBACK & TEAM ASSESSMENT REPORT", title_style))
    story.append(Spacer(1, 0.2*inch))
    
    # Engagement Details
    story.append(Paragraph("ENGAGEMENT INFORMATION", styles['Heading2']))
    engagement_data = [
        ["Client Name:", client.name],
        ["Engagement ID:", engagement.id],
        ["Service Type:", engagement.service_type],
        ["Status:", engagement.status],
        ["Start Date:", engagement.start_date.strftime("%d-%b-%Y") if engagement.start_date else "N/A"],
        ["End Date:", engagement.end_date.strftime("%d-%b-%Y") if engagement.end_date else "Ongoing"],
    ]
    
    engagement_table = Table(engagement_data, colWidths=[2*inch, 4*inch])
    engagement_table.setStyle(TableStyle([
        ('BACKGROUND', (0, 0), (0, -1), colors.lightgrey),
        ('TEXTCOLOR', (0, 0), (-1, -1), colors.black),
        ('ALIGN', (0, 0), (-1, -1), 'LEFT'),
        ('FONTNAME', (0, 0), (0, -1), 'Helvetica-Bold'),
        ('FONTSIZE', (0, 0), (-1, -1), 10),
        ('BOTTOMPADDING', (0, 0), (-1, -1), 8),
        ('GRID', (0, 0), (-1, -1), 1, colors.grey)
    ]))
    story.append(engagement_table)
    story.append(Spacer(1, 0.3*inch))
    
    # Client Feedback Section
    if feedback:
        story.append(Paragraph("CLIENT FEEDBACK SUMMARY", styles['Heading2']))
        
        feedback_data = [
            ["Rating Category", "Score"],
            ["Overall Rating", f"{feedback.overall_rating}/5"],
            ["Service Quality", f"{feedback.service_quality_rating}/5"],
            ["Staff Professionalism", f"{feedback.staff_professionalism_rating}/5"],
            ["Delivery Timeliness", f"{feedback.delivery_timeliness_rating}/5"],
            ["Communication", f"{feedback.communication_rating}/5"],
            ["Value for Money", f"{feedback.value_for_money_rating}/5"],
        ]
        
        feedback_table = Table(feedback_data, colWidths=[3*inch, 2*inch])
        feedback_table.setStyle(TableStyle([
            ('BACKGROUND', (0, 0), (-1, 0), colors.HexColor('#003366')),
            ('TEXTCOLOR', (0, 0), (-1, 0), colors.whitesmoke),
            ('ALIGN', (0, 0), (-1, -1), 'CENTER'),
            ('FONTNAME', (0, 0), (-1, 0), 'Helvetica-Bold'),
            ('FONTSIZE', (0, 0), (-1, -1), 10),
            ('BOTTOMPADDING', (0, 0), (-1, 0), 10),
            ('GRID', (0, 0), (-1, -1), 1, colors.grey),
            ('ROWBACKGROUNDS', (0, 1), (-1, -1), [colors.white, colors.HexColor('#f0f0f0')])
        ]))
        story.append(feedback_table)
        story.append(Spacer(1, 0.2*inch))
        
        # Feedback comments
        if feedback.comment:
            story.append(Paragraph("Client Comments:", styles['Heading3']))
            comment_style = ParagraphStyle(
                'Comment',
                parent=styles['Normal'],
                fontSize=10,
                alignment=TA_JUSTIFY,
                leftIndent=0.2*inch,
                borderColor=colors.grey,
                borderWidth=1,
                borderPadding=5,
                borderRadius=3
            )
            story.append(Paragraph(feedback.comment, comment_style))
            story.append(Spacer(1, 0.2*inch))
        
        # Recommendation
        story.append(Paragraph(
            f"Would Recommend: {'Yes' if feedback.would_recommend else 'No'}",
            styles['Normal']
        ))
        story.append(Spacer(1, 0.3*inch))
    else:
        story.append(Paragraph("No client feedback received yet.", styles['Normal']))
        story.append(Spacer(1, 0.3*inch))
    
    # Correspondence Summary
    if correspondence:
        story.append(Paragraph("CORRESPONDENCE SUMMARY", styles['Heading2']))
        
        corr_summary = {
            "EMAIL": sum(1 for c in correspondence if c.correspondence_type == "EMAIL"),
            "MEETING": sum(1 for c in correspondence if c.correspondence_type == "MEETING"),
            "DOCUMENT_EXCHANGE": sum(1 for c in correspondence if c.correspondence_type == "DOCUMENT_EXCHANGE"),
            "QUERY": sum(1 for c in correspondence if c.correspondence_type == "QUERY"),
            "UPDATE": sum(1 for c in correspondence if c.correspondence_type == "UPDATE"),
        }
        
        corr_data = [["Correspondence Type", "Count"]]
        for corr_type, count in corr_summary.items():
            if count > 0:
                corr_data.append([corr_type.replace("_", " "), str(count)])
        
        corr_data.append(["TOTAL", str(len(correspondence))])
        
        corr_table = Table(corr_data, colWidths=[3*inch, 2*inch])
        corr_table.setStyle(TableStyle([
            ('BACKGROUND', (0, 0), (-1, 0), colors.HexColor('#003366')),
            ('TEXTCOLOR', (0, 0), (-1, 0), colors.whitesmoke),
            ('ALIGN', (0, 0), (-1, -1), 'LEFT'),
            ('ALIGN', (1, 0), (1, -1), 'CENTER'),
            ('FONTNAME', (0, 0), (-1, 0), 'Helvetica-Bold'),
            ('FONTSIZE', (0, 0), (-1, -1), 10),
            ('BOTTOMPADDING', (0, 0), (-1, 0), 10),
            ('GRID', (0, 0), (-1, -1), 1, colors.grey),
            ('ROWBACKGROUNDS', (0, 1), (-1, -2), [colors.white, colors.HexColor('#f0f0f0')]),
            ('BACKGROUND', (0, -1), (-1, -1), colors.lightgrey),
            ('FONTNAME', (0, -1), (-1, -1), 'Helvetica-Bold'),
        ]))
        story.append(corr_table)
        story.append(Spacer(1, 0.3*inch))
    
    # Team Assessment Section
    if assessment:
        story.append(PageBreak())
        story.append(Paragraph("ENGAGEMENT TEAM ASSESSMENT", styles['Heading2']))
        
        assessment_data = [
            ["Assessment Criteria", "Score/Notes"],
            ["Client Feedback Rating", f"{assessment.client_feedback_rating}/5" if assessment.client_feedback_rating else "N/A"],
            ["Service Quality Score", f"{assessment.service_quality_score}/5" if assessment.service_quality_score else "N/A"],
            ["Professionalism Score", f"{assessment.professionalism_score}/5" if assessment.professionalism_score else "N/A"],
            ["Communication Score", f"{assessment.communication_score}/5" if assessment.communication_score else "N/A"],
            ["Correspondence Timeliness", assessment.correspondence_timeliness or "N/A"],
            ["Total Interactions", str(assessment.total_correspondence_count)],
        ]
        
        assessment_table = Table(assessment_data, colWidths=[3*inch, 2.5*inch])
        assessment_table.setStyle(TableStyle([
            ('BACKGROUND', (0, 0), (-1, 0), colors.HexColor('#003366')),
            ('TEXTCOLOR', (0, 0), (-1, 0), colors.whitesmoke),
            ('ALIGN', (0, 0), (-1, -1), 'LEFT'),
            ('ALIGN', (1, 0), (1, -1), 'CENTER'),
            ('FONTNAME', (0, 0), (-1, 0), 'Helvetica-Bold'),
            ('FONTSIZE', (0, 0), (-1, -1), 9),
            ('BOTTOMPADDING', (0, 0), (-1, 0), 10),
            ('GRID', (0, 0), (-1, -1), 1, colors.grey),
            ('ROWBACKGROUNDS', (0, 1), (-1, -1), [colors.white, colors.HexColor('#f0f0f0')])
        ]))
        story.append(assessment_table)
        story.append(Spacer(1, 0.2*inch))
        
        # Strengths
        if assessment.strengths:
            story.append(Paragraph("Strengths:", styles['Heading3']))
            story.append(Paragraph(assessment.strengths, styles['Normal']))
            story.append(Spacer(1, 0.15*inch))
        
        # Improvement Areas
        if assessment.improvement_areas:
            story.append(Paragraph("Areas for Improvement:", styles['Heading3']))
            story.append(Paragraph(assessment.improvement_areas, styles['Normal']))
            story.append(Spacer(1, 0.15*inch))
        
        # Overall Assessment
        if assessment.overall_assessment:
            story.append(Paragraph("Overall Assessment:", styles['Heading3']))
            story.append(Paragraph(assessment.overall_assessment, styles['Normal']))
            story.append(Spacer(1, 0.15*inch))
        
        # Recommendation
        if assessment.recommendation_for_future_engagement:
            story.append(Paragraph("Recommendation for Future Engagement:", styles['Heading3']))
            story.append(Paragraph(assessment.recommendation_for_future_engagement, styles['Normal']))
    
    # Footer
    story.append(Spacer(1, 0.3*inch))
    footer_text = f"Report Generated: {datetime.utcnow().strftime('%d-%b-%Y %H:%M:%S UTC')} | Generated by: {current_user.email}"
    story.append(Paragraph(footer_text, styles['Normal']))
    
    # Build PDF
    doc.build(story)
    pdf_buffer.seek(0)
    
    return {
        "filename": f"feedback_report_{engagement_id}_{datetime.utcnow().strftime('%Y%m%d')}.pdf",
        "content_type": "application/pdf",
        "data": pdf_buffer.getvalue().hex()  # Return as hex for JSON serialization
    }


@router.get("/feedback-report/{engagement_id}/summary")
def get_feedback_report_summary(
    engagement_id: str,
    db: Session = Depends(get_db),
    current_user: User = Depends(has_role(["Admin", "Partner", "Manager"]))
):
    """
    Get JSON summary of feedback report for display in UI.
    Useful for quick assessment without PDF generation.
    """
    # Verify engagement exists
    engagement = db.query(Engagement).filter(Engagement.id == engagement_id).first()
    if not engagement:
        raise HTTPException(status_code=404, detail="Engagement not found")
    
    client = db.query(Client).filter(Client.id == engagement.client_id).first()
    feedback = db.query(ClientFeedbackPortal).filter(ClientFeedbackPortal.engagement_id == engagement_id).first()
    correspondence = db.query(PortalCorrespondence).filter(PortalCorrespondence.engagement_id == engagement_id).all()
    assessment = db.query(EngagementTeamAssessment).filter(EngagementTeamAssessment.engagement_id == engagement_id).first()
    
    summary = {
        "engagement_id": engagement_id,
        "client_name": client.name,
        "service_type": engagement.service_type,
        "engagement_status": engagement.status,
        "report_generated_at": datetime.utcnow().isoformat(),
        
        "client_feedback": {
            "submitted": feedback is not None,
            "overall_rating": feedback.overall_rating if feedback else None,
            "service_quality": feedback.service_quality_rating if feedback else None,
            "professionalism": feedback.staff_professionalism_rating if feedback else None,
            "would_recommend": feedback.would_recommend if feedback else None,
            "comment": feedback.comment if feedback else None,
        },
        
        "correspondence_summary": {
            "total_items": len(correspondence),
            "by_type": {},
        },
        
        "team_assessment": {
            "completed": assessment is not None,
            "overall_score": assessment.client_feedback_rating if assessment else None,
            "strengths": assessment.strengths if assessment else None,
            "improvement_areas": assessment.improvement_areas if assessment else None,
            "recommendation": assessment.recommendation_for_future_engagement if assessment else None,
        }
    }
    
    # Count correspondence by type
    for item in correspondence:
        corr_type = item.correspondence_type
        summary["correspondence_summary"]["by_type"][corr_type] = summary["correspondence_summary"]["by_type"].get(corr_type, 0) + 1
    
    return summary


@router.get("/engagement-quality-metrics/{client_id}")
def get_engagement_quality_metrics(
    client_id: int,
    db: Session = Depends(get_db),
    current_user: User = Depends(has_role(["Admin", "Partner", "Manager"]))
):
    """
    Get overall quality metrics for a client across all engagements.
    Used for client relationship management and performance tracking.
    """
    client = db.query(Client).filter(Client.id == client_id).first()
    if not client:
        raise HTTPException(status_code=404, detail="Client not found")
    
    # Get all engagements for client
    engagements = db.query(Engagement).filter(Engagement.client_id == client_id).all()
    
    if not engagements:
        return {
            "client_id": client_id,
            "client_name": client.name,
            "total_engagements": 0,
            "metrics": "No engagement data available"
        }
    
    # Collect feedback from all engagements
    feedback_list = []
    correspondence_list = []
    assessment_list = []
    
    for engagement in engagements:
        feedback = db.query(ClientFeedbackPortal).filter(
            ClientFeedbackPortal.engagement_id == engagement.id
        ).first()
        if feedback:
            feedback_list.append(feedback)
        
        corr = db.query(PortalCorrespondence).filter(
            PortalCorrespondence.engagement_id == engagement.id
        ).all()
        correspondence_list.extend(corr)
        
        assess = db.query(EngagementTeamAssessment).filter(
            EngagementTeamAssessment.engagement_id == engagement.id
        ).first()
        if assess:
            assessment_list.append(assess)
    
    # Calculate metrics
    metrics = {
        "client_id": client_id,
        "client_name": client.name,
        "total_engagements": len(engagements),
        "completed_engagements": len([e for e in engagements if e.status == "Completed"]),
        "feedback_metrics": {
            "total_feedback_received": len(feedback_list),
            "average_overall_rating": round(sum(f.overall_rating for f in feedback_list) / len(feedback_list), 2) if feedback_list else 0,
            "average_service_quality": round(sum(f.service_quality_rating for f in feedback_list) / len(feedback_list), 2) if feedback_list else 0,
            "recommendation_rate": round((sum(1 for f in feedback_list if f.would_recommend) / len(feedback_list)) * 100, 2) if feedback_list else 0,
        },
        "correspondence_metrics": {
            "total_interactions": len(correspondence_list),
            "average_per_engagement": round(len(correspondence_list) / len(engagements), 2) if engagements else 0,
        },
        "team_assessment_metrics": {
            "total_assessments": len(assessment_list),
            "average_client_feedback_score": round(sum(a.client_feedback_rating for a in assessment_list if a.client_feedback_rating) / len([a for a in assessment_list if a.client_feedback_rating]), 2) if any(a.client_feedback_rating for a in assessment_list) else 0,
        }
    }
    
    return metrics
