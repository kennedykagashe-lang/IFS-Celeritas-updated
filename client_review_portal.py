# client_review_portal.py - Client Review Portal for Engagement Work Review
"""
Client Review Portal allows clients to:
1. Review work done especially on HR services and accounting
2. Suggest changes and improvements
3. Add comments addressed to specific team members
4. Track all reviews and suggestions
5. View team responses to their feedback

The portal is integrated with engagement setup and can be edited anytime before engagement closure.
"""

from datetime import datetime
from typing import List, Optional
from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy.orm import Session
from sqlalchemy import func, and_, or_

from database import get_db
from models import (
    User, Client, Engagement, ClientReview, ReviewComment, 
    ReviewResponse, EngagementAssignment
)
from schemas import (
    ClientReviewCreate, ClientReviewUpdate, ClientReviewOut,
    ReviewCommentCreate, ReviewCommentOut,
    ReviewResponseCreate, ReviewResponseOut,
    ReviewSummaryOut
)
from security import has_role
from config import settings

router = APIRouter()


# ============================================================================
# 1. CLIENT REVIEW MANAGEMENT
# ============================================================================

@router.post("/reviews/create", response_model=ClientReviewOut, status_code=status.HTTP_201_CREATED)
def create_client_review(
    review_data: ClientReviewCreate,
    db: Session = Depends(get_db),
    current_user: User = Depends(has_role(["Admin", "Partner", "Manager"]))
):
    """
    Create a new client review session for an engagement.
    
    Parameters:
    - engagement_id: ID of the engagement to review
    - service_type: Service type being reviewed (Accounting, HR Services, Tax, etc.)
    - scope_of_review: Detailed scope of what will be reviewed
    - review_deadline: Deadline for client to submit comments
    
    Returns:
    - Created ClientReview object with review_code
    """
    # Verify engagement exists
    engagement = db.query(Engagement).filter(
        Engagement.id == review_data.engagement_id
    ).first()
    
    if not engagement:
        raise HTTPException(status_code=404, detail="Engagement not found")
    
    # Verify engagement is not closed
    if engagement.status == "Completed" or engagement.status == "Closed":
        raise HTTPException(
            status_code=400, 
            detail="Cannot create review for closed or completed engagement"
        )
    
    # Create unique review code
    review_count = db.query(ClientReview).filter(
        ClientReview.engagement_id == review_data.engagement_id
    ).count()
    review_code = f"{engagement.unique_engagement_code}-REV{review_count + 1}"
    
    db_review = ClientReview(
        engagement_id=review_data.engagement_id,
        client_id=engagement.client_id,
        service_type=review_data.service_type,
        scope_of_review=review_data.scope_of_review,
        review_code=review_code,
        review_deadline=review_data.review_deadline,
        initiated_by_user_id=current_user.id,
        initiated_at=func.now(),
        status="Active",
        total_comments=0,
        total_responses=0
    )
    
    db.add(db_review)
    db.commit()
    db.refresh(db_review)
    
    return db_review


@router.get("/reviews/engagement/{engagement_id}", response_model=List[ClientReviewOut])
def list_engagement_reviews(
    engagement_id: str,
    status_filter: Optional[str] = None,
    db: Session = Depends(get_db),
    current_user: User = Depends(has_role(["Admin", "Partner", "Manager", "Associate"]))
):
    """
    List all reviews for a specific engagement.
    
    Query Parameters:
    - status_filter: Filter by review status (Active, Pending Response, Completed)
    
    Returns:
    - List of ClientReview objects
    """
    query = db.query(ClientReview).filter(
        ClientReview.engagement_id == engagement_id
    )
    
    if status_filter:
        query = query.filter(ClientReview.status == status_filter)
    
    reviews = query.order_by(ClientReviewOut.initiated_at.desc()).all()
    
    if not reviews:
        raise HTTPException(status_code=404, detail="No reviews found for this engagement")
    
    return reviews


@router.get("/reviews/{review_id}", response_model=ClientReviewOut)
def get_review_details(
    review_id: int,
    db: Session = Depends(get_db),
    current_user: User = Depends(has_role(["Admin", "Partner", "Manager", "Associate"]))
):
    """
    Get detailed information about a specific review including stats.
    
    Returns:
    - ClientReview with comment count and response information
    """
    review = db.query(ClientReview).filter(
        ClientReview.id == review_id
    ).first()
    
    if not review:
        raise HTTPException(status_code=404, detail="Review not found")
    
    return review


@router.put("/reviews/{review_id}", response_model=ClientReviewOut)
def update_review(
    review_id: int,
    review_update: ClientReviewUpdate,
    db: Session = Depends(get_db),
    current_user: User = Depends(has_role(["Admin", "Partner", "Manager"]))
):
    """
    Update review details before engagement is closed.
    
    Allowed Updates:
    - scope_of_review: Update the review scope
    - review_deadline: Extend the deadline
    - status: Change status (Active, Pending Response, Completed)
    
    Returns:
    - Updated ClientReview object
    """
    review = db.query(ClientReview).filter(
        ClientReview.id == review_id
    ).first()
    
    if not review:
        raise HTTPException(status_code=404, detail="Review not found")
    
    # Verify engagement is not closed
    engagement = db.query(Engagement).filter(
        Engagement.id == review.engagement_id
    ).first()
    
    if engagement.status in ["Completed", "Closed"]:
        raise HTTPException(
            status_code=400,
            detail="Cannot modify review for closed engagement"
        )
    
    # Update allowed fields
    if review_update.scope_of_review:
        review.scope_of_review = review_update.scope_of_review
    
    if review_update.review_deadline:
        review.review_deadline = review_update.review_deadline
    
    if review_update.status:
        review.status = review_update.status
    
    review.last_modified_at = func.now()
    review.last_modified_by_user_id = current_user.id
    
    db.commit()
    db.refresh(review)
    
    return review


@router.delete("/reviews/{review_id}", status_code=status.HTTP_200_OK)
def delete_review(
    review_id: int,
    db: Session = Depends(get_db),
    current_user: User = Depends(has_role(["Admin", "Partner"]))
):
    """
    Soft delete a review (mark as Cancelled).
    Only allowed before any comments are added.
    
    Returns:
    - Success message
    """
    review = db.query(ClientReview).filter(
        ClientReview.id == review_id
    ).first()
    
    if not review:
        raise HTTPException(status_code=404, detail="Review not found")
    
    # Check if review has comments
    comment_count = db.query(ReviewComment).filter(
        ReviewComment.review_id == review_id
    ).count()
    
    if comment_count > 0:
        raise HTTPException(
            status_code=400,
            detail="Cannot delete review with existing comments. Mark as Completed instead."
        )
    
    review.status = "Cancelled"
    review.last_modified_at = func.now()
    
    db.commit()
    
    return {"message": f"Review {review.review_code} cancelled successfully"}


# ============================================================================
# 2. REVIEW COMMENTS - CLIENT SUBMISSIONS
# ============================================================================

@router.post("/reviews/{review_id}/comments", response_model=ReviewCommentOut, status_code=status.HTTP_201_CREATED)
def add_review_comment(
    review_id: int,
    comment_data: ReviewCommentCreate,
    db: Session = Depends(get_db),
    current_user: User = Depends(has_role(["Admin", "Partner", "Manager"]))
):
    """
    Add a client comment/suggestion to the review.
    
    Parameters:
    - review_id: The review this comment belongs to
    - comment_type: Type of comment (Feedback, Suggestion, Issue, Clarification)
    - comment_text: The actual comment or suggestion
    - work_area: Specific area of work being commented on
    - addressed_to_role: Role/title of team member comment is addressed to
    - addressed_to_user_id: Optional - specific user if known
    - priority: Priority level (Low, Medium, High, Critical)
    
    Returns:
    - Created ReviewComment object
    """
    # Verify review exists
    review = db.query(ClientReview).filter(
        ClientReview.id == review_id
    ).first()
    
    if not review:
        raise HTTPException(status_code=404, detail="Review not found")
    
    # Check if review is still active
    if review.status == "Completed" or review.status == "Cancelled":
        raise HTTPException(
            status_code=400,
            detail="Cannot add comments to completed or cancelled review"
        )
    
    # Check review deadline
    if datetime.now() > review.review_deadline and review.status != "Pending Response":
        review.status = "Pending Response"
    
    db_comment = ReviewComment(
        review_id=review_id,
        engagement_id=review.engagement_id,
        client_id=review.client_id,
        comment_type=comment_data.comment_type,
        comment_text=comment_data.comment_text,
        work_area=comment_data.work_area,
        addressed_to_role=comment_data.addressed_to_role,
        addressed_to_user_id=comment_data.addressed_to_user_id,
        priority=comment_data.priority,
        submitted_by_user_id=current_user.id,
        submitted_at=func.now(),
        status="Pending Review"
    )
    
    db.add(db_comment)
    
    # Update review comment count
    review.total_comments = db.query(ReviewComment).filter(
        ReviewComment.review_id == review_id
    ).count() + 1
    
    db.commit()
    db.refresh(db_comment)
    
    return db_comment


@router.get("/reviews/{review_id}/comments", response_model=List[ReviewCommentOut])
def list_review_comments(
    review_id: int,
    comment_type: Optional[str] = None,
    priority: Optional[str] = None,
    db: Session = Depends(get_db),
    current_user: User = Depends(has_role(["Admin", "Partner", "Manager", "Associate"]))
):
    """
    List all comments for a review.
    
    Query Parameters:
    - comment_type: Filter by type (Feedback, Suggestion, Issue, Clarification)
    - priority: Filter by priority (Low, Medium, High, Critical)
    
    Returns:
    - List of ReviewComment objects with response count
    """
    # Verify review exists
    review = db.query(ClientReview).filter(
        ClientReview.id == review_id
    ).first()
    
    if not review:
        raise HTTPException(status_code=404, detail="Review not found")
    
    query = db.query(ReviewComment).filter(
        ReviewComment.review_id == review_id
    )
    
    if comment_type:
        query = query.filter(ReviewComment.comment_type == comment_type)
    
    if priority:
        query = query.filter(ReviewComment.priority == priority)
    
    comments = query.order_by(ReviewComment.submitted_at.desc()).all()
    
    return comments


@router.get("/reviews/comments/{comment_id}", response_model=ReviewCommentOut)
def get_comment_details(
    comment_id: int,
    db: Session = Depends(get_db),
    current_user: User = Depends(has_role(["Admin", "Partner", "Manager", "Associate"]))
):
    """
    Get detailed information about a specific comment.
    
    Returns:
    - ReviewComment with all responses
    """
    comment = db.query(ReviewComment).filter(
        ReviewComment.id == comment_id
    ).first()
    
    if not comment:
        raise HTTPException(status_code=404, detail="Comment not found")
    
    return comment


@router.put("/reviews/comments/{comment_id}", response_model=ReviewCommentOut)
def update_comment(
    comment_id: int,
    comment_update: ReviewCommentCreate,
    db: Session = Depends(get_db),
    current_user: User = Depends(has_role(["Admin", "Partner", "Manager"]))
):
    """
    Update a comment (before any response is submitted).
    
    Allowed Updates:
    - comment_text: Update the comment content
    - priority: Change priority level
    - addressed_to_role: Change who it's addressed to
    
    Returns:
    - Updated ReviewComment object
    """
    comment = db.query(ReviewComment).filter(
        ReviewComment.id == comment_id
    ).first()
    
    if not comment:
        raise HTTPException(status_code=404, detail="Comment not found")
    
    # Can only update if no response yet
    response_count = db.query(ReviewResponse).filter(
        ReviewResponse.comment_id == comment_id
    ).count()
    
    if response_count > 0:
        raise HTTPException(
            status_code=400,
            detail="Cannot modify comment after response has been submitted"
        )
    
    # Update fields
    if comment_update.comment_text:
        comment.comment_text = comment_update.comment_text
    
    if comment_update.priority:
        comment.priority = comment_update.priority
    
    if comment_update.addressed_to_role:
        comment.addressed_to_role = comment_update.addressed_to_role
    
    if comment_update.addressed_to_user_id:
        comment.addressed_to_user_id = comment_update.addressed_to_user_id
    
    db.commit()
    db.refresh(comment)
    
    return comment


# ============================================================================
# 3. REVIEW RESPONSES - TEAM RESPONSES TO COMMENTS
# ============================================================================

@router.post("/reviews/comments/{comment_id}/response", response_model=ReviewResponseOut, status_code=status.HTTP_201_CREATED)
def submit_response(
    comment_id: int,
    response_data: ReviewResponseCreate,
    db: Session = Depends(get_db),
    current_user: User = Depends(has_role(["Admin", "Partner", "Manager", "Associate"]))
):
    """
    Submit a response to a client comment.
    
    Parameters:
    - comment_id: The comment being responded to
    - response_text: The team's response
    - action_taken: What action was taken (Accepted, Declined, Clarified, Modified)
    - modifications_made: Description of modifications if applicable
    
    Returns:
    - Created ReviewResponse object
    """
    # Verify comment exists
    comment = db.query(ReviewComment).filter(
        ReviewComment.id == comment_id
    ).first()
    
    if not comment:
        raise HTTPException(status_code=404, detail="Comment not found")
    
    # Check if response already exists
    existing_response = db.query(ReviewResponse).filter(
        ReviewResponse.comment_id == comment_id
    ).first()
    
    if existing_response:
        raise HTTPException(
            status_code=400,
            detail="Response already submitted for this comment. Use PUT to update."
        )
    
    db_response = ReviewResponse(
        comment_id=comment_id,
        review_id=comment.review_id,
        engagement_id=comment.engagement_id,
        client_id=comment.client_id,
        response_text=response_data.response_text,
        action_taken=response_data.action_taken,
        modifications_made=response_data.modifications_made,
        responded_by_user_id=current_user.id,
        responded_at=func.now(),
        response_status="Submitted"
    )
    
    db.add(db_response)
    
    # Update comment status
    comment.status = "Responded"
    
    # Update review response count
    review = db.query(ClientReview).filter(
        ClientReview.id == comment.review_id
    ).first()
    
    review.total_responses = db.query(ReviewResponse).filter(
        ReviewResponse.review_id == comment.review_id
    ).count() + 1
    
    # Check if all comments have responses
    pending_comments = db.query(ReviewComment).filter(
        and_(
            ReviewComment.review_id == comment.review_id,
            ReviewComment.status == "Pending Review"
        )
    ).count()
    
    if pending_comments == 0:
        review.status = "Completed"
    
    db.commit()
    db.refresh(db_response)
    
    return db_response


@router.get("/reviews/comments/{comment_id}/responses", response_model=List[ReviewResponseOut])
def get_comment_responses(
    comment_id: int,
    db: Session = Depends(get_db),
    current_user: User = Depends(has_role(["Admin", "Partner", "Manager", "Associate"]))
):
    """
    Get all responses to a specific comment.
    
    Returns:
    - List of ReviewResponse objects
    """
    # Verify comment exists
    comment = db.query(ReviewComment).filter(
        ReviewComment.id == comment_id
    ).first()
    
    if not comment:
        raise HTTPException(status_code=404, detail="Comment not found")
    
    responses = db.query(ReviewResponse).filter(
        ReviewResponse.comment_id == comment_id
    ).order_by(ReviewResponse.responded_at.asc()).all()
    
    return responses


@router.put("/reviews/comments/{comment_id}/response", response_model=ReviewResponseOut)
def update_response(
    comment_id: int,
    response_update: ReviewResponseCreate,
    db: Session = Depends(get_db),
    current_user: User = Depends(has_role(["Admin", "Partner", "Manager"]))
):
    """
    Update a response before client acknowledges it.
    
    Returns:
    - Updated ReviewResponse object
    """
    response = db.query(ReviewResponse).filter(
        ReviewResponse.comment_id == comment_id
    ).first()
    
    if not response:
        raise HTTPException(status_code=404, detail="Response not found")
    
    if response.response_status == "Acknowledged":
        raise HTTPException(
            status_code=400,
            detail="Cannot modify response after client acknowledgement"
        )
    
    # Update fields
    if response_update.response_text:
        response.response_text = response_update.response_text
    
    if response_update.action_taken:
        response.action_taken = response_update.action_taken
    
    if response_update.modifications_made:
        response.modifications_made = response_update.modifications_made
    
    response.last_modified_at = func.now()
    response.last_modified_by_user_id = current_user.id
    
    db.commit()
    db.refresh(response)
    
    return response


@router.post("/reviews/comments/{comment_id}/response/acknowledge", response_model=ReviewResponseOut)
def acknowledge_response(
    comment_id: int,
    db: Session = Depends(get_db),
    current_user: User = Depends(has_role(["Admin", "Partner", "Manager"]))
):
    """
    Client acknowledges team response to their comment.
    
    Returns:
    - Updated ReviewResponse with acknowledged status
    """
    response = db.query(ReviewResponse).filter(
        ReviewResponse.comment_id == comment_id
    ).first()
    
    if not response:
        raise HTTPException(status_code=404, detail="Response not found")
    
    response.response_status = "Acknowledged"
    response.acknowledged_at = func.now()
    response.acknowledged_by_user_id = current_user.id
    
    db.commit()
    db.refresh(response)
    
    return response


# ============================================================================
# 4. REVIEW ANALYTICS & SUMMARIES
# ============================================================================

@router.get("/reviews/{review_id}/summary", response_model=ReviewSummaryOut)
def get_review_summary(
    review_id: int,
    db: Session = Depends(get_db),
    current_user: User = Depends(has_role(["Admin", "Partner", "Manager", "Associate"]))
):
    """
    Get comprehensive summary of a review including:
    - Total comments by type
    - Comments by priority
    - Response status
    - Open items and critical issues
    
    Returns:
    - ReviewSummary with all metrics
    """
    # Verify review exists
    review = db.query(ClientReview).filter(
        ClientReview.id == review_id
    ).first()
    
    if not review:
        raise HTTPException(status_code=404, detail="Review not found")
    
    # Get all comments
    comments = db.query(ReviewComment).filter(
        ReviewComment.review_id == review_id
    ).all()
    
    # Calculate metrics
    total_comments = len(comments)
    
    comments_by_type = {}
    comments_by_priority = {}
    comments_by_status = {}
    critical_issues = []
    
    for comment in comments:
        # By type
        comment_type = comment.comment_type
        comments_by_type[comment_type] = comments_by_type.get(comment_type, 0) + 1
        
        # By priority
        priority = comment.priority
        comments_by_priority[priority] = comments_by_priority.get(priority, 0) + 1
        
        # By status
        status = comment.status
        comments_by_status[status] = comments_by_status.get(status, 0) + 1
        
        # Critical issues
        if priority == "Critical":
            critical_issues.append({
                "comment_id": comment.id,
                "work_area": comment.work_area,
                "comment_text": comment.comment_text,
                "addressed_to": comment.addressed_to_role
            })
    
    # Get responses
    responses = db.query(ReviewResponse).filter(
        ReviewResponse.review_id == review_id
    ).all()
    
    responses_by_action = {}
    for response in responses:
        action = response.action_taken
        responses_by_action[action] = responses_by_action.get(action, 0) + 1
    
    summary = ReviewSummaryOut(
        review_id=review_id,
        review_code=review.review_code,
        engagement_id=review.engagement_id,
        service_type=review.service_type,
        status=review.status,
        total_comments=total_comments,
        total_responses=len(responses),
        comments_by_type=comments_by_type,
        comments_by_priority=comments_by_priority,
        comments_by_status=comments_by_status,
        responses_by_action=responses_by_action,
        critical_issues_count=len(critical_issues),
        critical_issues=critical_issues,
        initiated_at=review.initiated_at,
        review_deadline=review.review_deadline,
        completion_percentage=int((len(responses) / max(total_comments, 1)) * 100)
    )
    
    return summary


@router.get("/reviews/engagement/{engagement_id}/summary", response_model=List[ReviewSummaryOut])
def get_engagement_reviews_summary(
    engagement_id: str,
    db: Session = Depends(get_db),
    current_user: User = Depends(has_role(["Admin", "Partner", "Manager", "Associate"]))
):
    """
    Get summaries of all reviews for an engagement.
    
    Returns:
    - List of ReviewSummary objects
    """
    # Get all reviews for engagement
    reviews = db.query(ClientReview).filter(
        ClientReview.engagement_id == engagement_id
    ).all()
    
    if not reviews:
        raise HTTPException(status_code=404, detail="No reviews found for this engagement")
    
    summaries = []
    for review in reviews:
        # Get comments
        comments = db.query(ReviewComment).filter(
            ReviewComment.review_id == review.id
        ).all()
        
        # Get responses
        responses = db.query(ReviewResponse).filter(
            ReviewResponse.review_id == review.id
        ).all()
        
        summary = ReviewSummaryOut(
            review_id=review.id,
            review_code=review.review_code,
            engagement_id=review.engagement_id,
            service_type=review.service_type,
            status=review.status,
            total_comments=len(comments),
            total_responses=len(responses),
            completion_percentage=int((len(responses) / max(len(comments), 1)) * 100),
            initiated_at=review.initiated_at,
            review_deadline=review.review_deadline
        )
        summaries.append(summary)
    
    return summaries


@router.get("/reviews/team-member/{user_id}/assigned-comments", response_model=List[ReviewCommentOut])
def get_assigned_comments(
    user_id: int,
    status_filter: Optional[str] = None,
    db: Session = Depends(get_db),
    current_user: User = Depends(has_role(["Admin", "Partner", "Manager", "Associate"]))
):
    """
    Get all comments assigned to a specific team member.
    
    Query Parameters:
    - status_filter: Filter by status (Pending Review, Responded, Acknowledged)
    
    Returns:
    - List of ReviewComment objects assigned to user
    """
    query = db.query(ReviewComment).filter(
        ReviewComment.addressed_to_user_id == user_id
    )
    
    if status_filter:
        query = query.filter(ReviewComment.status == status_filter)
    
    comments = query.order_by(ReviewComment.priority.desc(), ReviewComment.submitted_at.desc()).all()
    
    if not comments:
        raise HTTPException(status_code=404, detail="No assigned comments found for this team member")
    
    return comments


# ============================================================================
# 5. ENGAGEMENT INTEGRATION - ADD REVIEWS TO ENGAGEMENT SETUP
# ============================================================================

@router.post("/engagements/{engagement_id}/setup-review", response_model=ClientReviewOut, status_code=status.HTTP_201_CREATED)
def setup_engagement_review(
    engagement_id: str,
    review_data: ClientReviewCreate,
    db: Session = Depends(get_db),
    current_user: User = Depends(has_role(["Admin", "Partner"]))
):
    """
    Setup client review when creating or editing an engagement.
    This allows reviews to be configured at engagement setup time.
    
    Returns:
    - Created ClientReview object
    """
    # Verify engagement exists
    engagement = db.query(Engagement).filter(
        Engagement.id == engagement_id
    ).first()
    
    if not engagement:
        raise HTTPException(status_code=404, detail="Engagement not found")
    
    # Check if review already exists for this service type
    existing_review = db.query(ClientReview).filter(
        and_(
            ClientReview.engagement_id == engagement_id,
            ClientReview.service_type == review_data.service_type,
            ClientReview.status.in_(["Active", "Pending Response"])
        )
    ).first()
    
    if existing_review:
        raise HTTPException(
            status_code=400,
            detail=f"Review for {review_data.service_type} already exists for this engagement"
        )
    
    # Create review
    review_count = db.query(ClientReview).filter(
        ClientReview.engagement_id == engagement_id
    ).count()
    review_code = f"{engagement.unique_engagement_code}-REV{review_count + 1}"
    
    db_review = ClientReview(
        engagement_id=engagement_id,
        client_id=engagement.client_id,
        service_type=review_data.service_type,
        scope_of_review=review_data.scope_of_review,
        review_code=review_code,
        review_deadline=review_data.review_deadline,
        initiated_by_user_id=current_user.id,
        initiated_at=func.now(),
        status="Active",
        total_comments=0,
        total_responses=0
    )
    
    db.add(db_review)
    db.commit()
    db.refresh(db_review)
    
    return db_review


@router.get("/engagements/{engagement_id}/reviews-status")
def get_engagement_reviews_status(
    engagement_id: str,
    db: Session = Depends(get_db),
    current_user: User = Depends(has_role(["Admin", "Partner", "Manager", "Associate"]))
):
    """
    Get status of all client reviews for an engagement.
    Useful for engagement status dashboards.
    
    Returns:
    - Summary of all active reviews and their completion status
    """
    # Get all reviews
    reviews = db.query(ClientReview).filter(
        ClientReview.engagement_id == engagement_id
    ).all()
    
    if not reviews:
        return {
            "engagement_id": engagement_id,
            "total_reviews": 0,
            "active_reviews": 0,
            "completed_reviews": 0,
            "reviews": []
        }
    
    reviews_status = []
    total_reviews = len(reviews)
    active_reviews = 0
    completed_reviews = 0
    
    for review in reviews:
        if review.status in ["Active", "Pending Response"]:
            active_reviews += 1
        elif review.status == "Completed":
            completed_reviews += 1
        
        comments = db.query(ReviewComment).filter(
            ReviewComment.review_id == review.id
        ).count()
        
        responses = db.query(ReviewResponse).filter(
            ReviewResponse.review_id == review.id
        ).count()
        
        reviews_status.append({
            "review_id": review.id,
            "review_code": review.review_code,
            "service_type": review.service_type,
            "status": review.status,
            "total_comments": comments,
            "total_responses": responses,
            "completion_percentage": int((responses / max(comments, 1)) * 100),
            "review_deadline": review.review_deadline,
            "is_overdue": datetime.now() > review.review_deadline if review.review_deadline else False
        })
    
    return {
        "engagement_id": engagement_id,
        "total_reviews": total_reviews,
        "active_reviews": active_reviews,
        "completed_reviews": completed_reviews,
        "reviews": reviews_status
    }
