"""
Learning Library Module - IFS Celeritas

Provides comprehensive reference materials, tutorial videos, and knowledge base
for all features of the IFS Celeritas management system.

Features:
- Tutorial video management
- Reference material storage
- Knowledge base articles
- FAQs and troubleshooting
- Best practices guides
- User guides by feature
- Video categorization (by feature, difficulty level, language)
- Search and filtering
- User progress tracking
- Bookmarking/favorites
"""

from fastapi import APIRouter, Depends, HTTPException, UploadFile, File, Query
from sqlalchemy.orm import Session
from sqlalchemy import Column, Integer, String, Text, DateTime, Boolean, Float, ForeignKey, func, Enum as SQLEnum
from sqlalchemy.orm import relationship
from pydantic import BaseModel, Field, EmailStr
from typing import List, Optional
from datetime import datetime
import enum
import json
from database import Base, get_db
from security import has_role
from models import User

# ========== ENUMS ==========

class ContentType(str, enum.Enum):
    """Type of learning content"""
    TUTORIAL_VIDEO = "tutorial_video"
    REFERENCE_GUIDE = "reference_guide"
    FAQ = "faq"
    BEST_PRACTICE = "best_practice"
    TROUBLESHOOTING = "troubleshooting"
    USER_MANUAL = "user_manual"
    QUICK_START = "quick_start"
    SAMPLE_DATA = "sample_data"


class DifficultyLevel(str, enum.Enum):
    """Difficulty level of learning material"""
    BEGINNER = "beginner"
    INTERMEDIATE = "intermediate"
    ADVANCED = "advanced"


class FeatureCategory(str, enum.Enum):
    """Feature categories in Celeritas"""
    CLIENTS = "clients"
    ENGAGEMENTS = "engagements"
    AUDIT = "audit"
    TAX = "tax"
    ATTENDANCE = "attendance"
    TIME_BILLING = "time_billing"
    EVIDENCE = "evidence"
    EXTRACTION = "extraction"
    REPORTING = "reporting"
    ADMIN = "admin"
    ACCOUNTING = "accounting"
    ADVISORY = "advisory"
    HR = "hr"
    BANK_RECONCILIATION = "bank_reconciliation"
    DOCUMENT_MANAGEMENT = "document_management"
    MOBILE = "mobile"


class Language(str, enum.Enum):
    """Language of content"""
    ENGLISH = "english"
    SPANISH = "spanish"
    FRENCH = "french"
    PORTUGUESE = "portuguese"
    GERMAN = "german"


# ========== DATABASE MODELS ==========

class LearningMaterial(Base):
    """Learning materials and tutorials"""
    __tablename__ = "learning_materials"
    
    id = Column(Integer, primary_key=True, index=True)
    material_id = Column(String(50), unique=True, index=True)
    
    # Basic info
    title = Column(String(255), index=True)
    description = Column(Text)
    content_type = Column(SQLEnum(ContentType))
    feature_category = Column(SQLEnum(FeatureCategory), index=True)
    difficulty_level = Column(SQLEnum(DifficultyLevel), default=DifficultyLevel.BEGINNER)
    language = Column(SQLEnum(Language), default=Language.ENGLISH)
    
    # Content details
    content_url = Column(String(1000), nullable=True)  # Video URL, document link
    video_duration_minutes = Column(Integer, nullable=True)  # For videos
    estimated_read_time_minutes = Column(Integer, nullable=True)  # For articles
    file_path = Column(String(1000), nullable=True)  # Local file path if stored
    file_size_mb = Column(Float, nullable=True)
    
    # Metadata
    author_id = Column(Integer, ForeignKey("users.id"))
    created_date = Column(DateTime, default=func.now())
    last_updated = Column(DateTime, default=func.now(), onupdate=func.now())
    is_active = Column(Boolean, default=True)
    is_featured = Column(Boolean, default=False)
    
    # Keywords for search
    keywords = Column(String(500))  # Comma-separated
    
    # Statistics
    view_count = Column(Integer, default=0)
    rating_count = Column(Integer, default=0)
    total_rating = Column(Float, default=0)  # Sum of ratings
    average_rating = Column(Float, default=0)  # average_rating = total_rating / rating_count
    
    # Relationships
    author = relationship("User", back_populates="learning_materials_authored")
    user_progress = relationship("UserLearningProgress", back_populates="material")
    ratings = relationship("MaterialRating", back_populates="material")
    
    # JSON field for prerequisites
    prerequisites = Column(String(1000), nullable=True)  # JSON list of material_ids


class UserLearningProgress(Base):
    """Track user progress through learning materials"""
    __tablename__ = "user_learning_progress"
    
    id = Column(Integer, primary_key=True, index=True)
    user_id = Column(Integer, ForeignKey("users.id"), index=True)
    material_id = Column(Integer, ForeignKey("learning_materials.id"), index=True)
    
    # Progress tracking
    viewed = Column(Boolean, default=False)
    completion_percentage = Column(Integer, default=0)  # 0-100
    is_completed = Column(Boolean, default=False)
    
    # Engagement
    time_spent_seconds = Column(Integer, default=0)
    is_bookmarked = Column(Boolean, default=False)
    has_taken_notes = Column(Boolean, default=False)
    user_notes = Column(Text, nullable=True)
    
    # Interaction
    last_accessed = Column(DateTime, nullable=True)
    first_accessed = Column(DateTime, default=func.now())
    access_count = Column(Integer, default=0)
    
    # Relationships
    user = relationship("User", back_populates="learning_progress")
    material = relationship("LearningMaterial", back_populates="user_progress")


class MaterialRating(Base):
    """User ratings for learning materials"""
    __tablename__ = "material_ratings"
    
    id = Column(Integer, primary_key=True, index=True)
    user_id = Column(Integer, ForeignKey("users.id"), index=True)
    material_id = Column(Integer, ForeignKey("learning_materials.id"), index=True)
    
    rating = Column(Integer)  # 1-5 stars
    review_text = Column(Text, nullable=True)
    is_helpful = Column(Boolean, nullable=True)
    
    created_date = Column(DateTime, default=func.now())
    
    # Relationships
    user = relationship("User")
    material = relationship("LearningMaterial", back_populates="ratings")


class LearningPath(Base):
    """Structured learning paths for different roles/goals"""
    __tablename__ = "learning_paths"
    
    id = Column(Integer, primary_key=True, index=True)
    path_id = Column(String(50), unique=True, index=True)
    
    # Path details
    title = Column(String(255), index=True)
    description = Column(Text)
    target_role = Column(String(100))  # e.g., "Senior Associate", "Manager"
    difficulty_level = Column(SQLEnum(DifficultyLevel))
    estimated_hours = Column(Float)
    
    # Path structure (JSON array of material_ids in order)
    material_sequence = Column(String(2000))  # JSON array
    
    # Metadata
    created_date = Column(DateTime, default=func.now())
    last_updated = Column(DateTime, default=func.now(), onupdate=func.now())
    is_active = Column(Boolean, default=True)
    completion_count = Column(Integer, default=0)
    
    # Relationships
    user_paths = relationship("UserLearningPath", back_populates="path")


class UserLearningPath(Base):
    """Track user enrollment and progress in learning paths"""
    __tablename__ = "user_learning_paths"
    
    id = Column(Integer, primary_key=True, index=True)
    user_id = Column(Integer, ForeignKey("users.id"), index=True)
    path_id = Column(Integer, ForeignKey("learning_paths.id"), index=True)
    
    # Progress
    enrollment_date = Column(DateTime, default=func.now())
    completion_percentage = Column(Integer, default=0)
    is_completed = Column(Boolean, default=False)
    completion_date = Column(DateTime, nullable=True)
    
    # Relationships
    user = relationship("User")
    path = relationship("LearningPath", back_populates="user_paths")


class FAQ(Base):
    """Frequently Asked Questions"""
    __tablename__ = "faqs"
    
    id = Column(Integer, primary_key=True, index=True)
    faq_id = Column(String(50), unique=True, index=True)
    
    # Question and answer
    question = Column(String(500), index=True)
    answer = Column(Text)
    
    # Categorization
    feature_category = Column(SQLEnum(FeatureCategory), index=True)
    keywords = Column(String(500))  # Comma-separated
    
    # Statistics
    helpful_count = Column(Integer, default=0)
    not_helpful_count = Column(Integer, default=0)
    view_count = Column(Integer, default=0)
    
    # Metadata
    created_date = Column(DateTime, default=func.now())
    last_updated = Column(DateTime, default=func.now(), onupdate=func.now())
    is_active = Column(Boolean, default=True)
    priority = Column(Integer, default=0)  # Higher number = higher priority


# ========== PYDANTIC SCHEMAS ==========

class LearningMaterialCreateRequest(BaseModel):
    """Request to create new learning material"""
    title: str = Field(..., min_length=3, max_length=255)
    description: str = Field(..., min_length=10)
    content_type: ContentType
    feature_category: FeatureCategory
    difficulty_level: DifficultyLevel = DifficultyLevel.BEGINNER
    language: Language = Language.ENGLISH
    
    content_url: Optional[str] = None
    video_duration_minutes: Optional[int] = Field(None, ge=1, le=480)
    estimated_read_time_minutes: Optional[int] = Field(None, ge=1, le=120)
    
    keywords: str = Field(..., description="Comma-separated keywords")
    prerequisites: Optional[List[str]] = Field(None, description="List of prerequisite material IDs")


class LearningMaterialResponse(BaseModel):
    """Response with learning material details"""
    material_id: str
    title: str
    description: str
    content_type: ContentType
    feature_category: FeatureCategory
    difficulty_level: DifficultyLevel
    language: Language
    
    content_url: Optional[str]
    video_duration_minutes: Optional[int]
    estimated_read_time_minutes: Optional[int]
    
    author_name: str
    created_date: datetime
    last_updated: datetime
    is_featured: bool
    
    view_count: int
    average_rating: float
    rating_count: int
    
    class Config:
        from_attributes = True


class UserProgressResponse(BaseModel):
    """User progress on a learning material"""
    material_id: str
    title: str
    viewed: bool
    completion_percentage: int
    is_completed: bool
    time_spent_minutes: int
    is_bookmarked: bool
    access_count: int
    last_accessed: Optional[datetime]
    
    class Config:
        from_attributes = True


class MaterialRatingRequest(BaseModel):
    """Request to rate a learning material"""
    rating: int = Field(..., ge=1, le=5)
    review_text: Optional[str] = Field(None, max_length=500)
    is_helpful: Optional[bool] = None


class FAQResponse(BaseModel):
    """FAQ response"""
    faq_id: str
    question: str
    answer: str
    feature_category: FeatureCategory
    helpful_count: int
    not_helpful_count: int
    view_count: int
    priority: int
    
    class Config:
        from_attributes = True


class LearningPathResponse(BaseModel):
    """Learning path response"""
    path_id: str
    title: str
    description: str
    target_role: str
    difficulty_level: DifficultyLevel
    estimated_hours: float
    material_count: int
    created_date: datetime
    is_active: bool
    completion_count: int
    
    class Config:
        from_attributes = True


class UserLearningPathProgressResponse(BaseModel):
    """User progress in a learning path"""
    path_id: str
    path_title: str
    enrollment_date: datetime
    completion_percentage: int
    is_completed: bool
    completion_date: Optional[datetime]
    
    class Config:
        from_attributes = True


# ========== API ROUTES ==========

router = APIRouter()


# ===== LEARNING MATERIALS ENDPOINTS =====

@router.post("/materials/create")
async def create_learning_material(
    request: LearningMaterialCreateRequest,
    db: Session = Depends(get_db),
    current_user: User = Depends(has_role(["Admin", "Manager", "Partner"]))
):
    """
    Create new learning material
    
    Required roles: Admin, Manager, Partner
    
    Parameters:
    - title: Material title
    - description: Detailed description
    - content_type: Type of content (tutorial, guide, FAQ, etc.)
    - feature_category: Which feature this relates to
    - difficulty_level: Beginner, Intermediate, Advanced
    - language: Language of content
    - content_url: URL to video or external resource (optional)
    - video_duration_minutes: For videos (optional)
    - estimated_read_time_minutes: For articles (optional)
    - keywords: Comma-separated keywords for search
    - prerequisites: List of prerequisite material IDs (optional)
    
    Returns:
    - success: bool
    - material_id: ID of created material
    - message: Creation confirmation
    """
    try:
        material_id = f"MAT-{current_user.id}-{int(datetime.now().timestamp())}"
        
        prerequisites_json = json.dumps(request.prerequisites) if request.prerequisites else None
        
        new_material = LearningMaterial(
            material_id=material_id,
            title=request.title,
            description=request.description,
            content_type=request.content_type,
            feature_category=request.feature_category,
            difficulty_level=request.difficulty_level,
            language=request.language,
            content_url=request.content_url,
            video_duration_minutes=request.video_duration_minutes,
            estimated_read_time_minutes=request.estimated_read_time_minutes,
            author_id=current_user.id,
            keywords=request.keywords,
            prerequisites=prerequisites_json,
            is_active=True
        )
        
        db.add(new_material)
        db.commit()
        db.refresh(new_material)
        
        return {
            "success": True,
            "material_id": material_id,
            "title": request.title,
            "feature_category": request.feature_category.value,
            "content_type": request.content_type.value,
            "message": "Learning material created successfully"
        }
    
    except Exception as e:
        db.rollback()
        raise HTTPException(400, f"Error creating material: {str(e)}")


@router.get("/materials/by-feature/{feature}")
async def get_materials_by_feature(
    feature: FeatureCategory,
    difficulty: Optional[DifficultyLevel] = None,
    language: Optional[Language] = Language.ENGLISH,
    skip: int = Query(0, ge=0),
    limit: int = Query(20, ge=1, le=100),
    db: Session = Depends(get_db),
    current_user: User = Depends(has_role(["Admin", "Manager", "Partner", "Senior Associate", "Associate"]))
):
    """
    Get learning materials for a specific feature
    
    Parameters:
    - feature: Feature category (e.g., clients, engagements, audit, tax)
    - difficulty: Filter by difficulty level (optional)
    - language: Language of content (default: English)
    - skip: Pagination offset
    - limit: Number of materials to return
    
    Returns:
    - materials: List of learning materials
    - total_count: Total available materials
    - featured_count: Number of featured materials
    
    Examples of features:
    - clients: How to add new clients, manage client info
    - engagements: How to create engagement, set up engagement details
    - audit: Audit procedures, risk assessment, planning
    - tax: Tax computation, income tax, deferred tax
    - attendance: Time tracking, attendance reporting
    - evidence: Document scanning, evidence collection
    - extraction: Data extraction, report generation
    """
    try:
        query = db.query(LearningMaterial).filter(
            LearningMaterial.feature_category == feature,
            LearningMaterial.is_active == True,
            LearningMaterial.language == language
        )
        
        if difficulty:
            query = query.filter(LearningMaterial.difficulty_level == difficulty)
        
        total_count = query.count()
        
        # Get featured materials first, then others
        featured = query.filter(LearningMaterial.is_featured == True).all()
        featured_count = len(featured)
        
        other = query.filter(LearningMaterial.is_featured == False).offset(skip).limit(limit).all()
        
        materials = featured[:limit] + other[:(limit - len(featured[:limit]))]
        
        result = []
        for material in materials:
            material.view_count += 1
            result.append({
                "material_id": material.material_id,
                "title": material.title,
                "description": material.description[:100] + "...",
                "content_type": material.content_type.value,
                "difficulty_level": material.difficulty_level.value,
                "language": material.language.value,
                "video_duration_minutes": material.video_duration_minutes,
                "estimated_read_time_minutes": material.estimated_read_time_minutes,
                "author": material.author.full_name if material.author else "Unknown",
                "created_date": material.created_date,
                "is_featured": material.is_featured,
                "average_rating": round(material.average_rating, 2),
                "rating_count": material.rating_count,
                "view_count": material.view_count
            })
        
        db.commit()
        
        return {
            "success": True,
            "feature": feature.value,
            "materials": result,
            "total_count": total_count,
            "featured_count": featured_count,
            "returned_count": len(materials)
        }
    
    except Exception as e:
        raise HTTPException(400, f"Error retrieving materials: {str(e)}")


@router.get("/materials/search")
async def search_materials(
    query: str = Query(..., min_length=2),
    feature: Optional[FeatureCategory] = None,
    difficulty: Optional[DifficultyLevel] = None,
    content_type: Optional[ContentType] = None,
    skip: int = Query(0, ge=0),
    limit: int = Query(20, ge=1, le=100),
    db: Session = Depends(get_db),
    current_user: User = Depends(has_role(["Admin", "Manager", "Partner", "Senior Associate", "Associate"]))
):
    """
    Search learning materials by keyword
    
    Parameters:
    - query: Search query (min 2 characters)
    - feature: Filter by feature category (optional)
    - difficulty: Filter by difficulty level (optional)
    - content_type: Filter by content type (optional)
    
    Returns:
    - materials: List of matching materials
    - total_count: Total matching materials
    
    Examples:
    - "how to create engagement"
    - "upload trial balance"
    - "tax computation"
    - "client management"
    """
    try:
        search_filter = query.lower()
        
        materials_query = db.query(LearningMaterial).filter(
            LearningMaterial.is_active == True
        )
        
        # Search in title, description, and keywords
        materials_query = materials_query.filter(
            (LearningMaterial.title.ilike(f"%{search_filter}%")) |
            (LearningMaterial.description.ilike(f"%{search_filter}%")) |
            (LearningMaterial.keywords.ilike(f"%{search_filter}%"))
        )
        
        if feature:
            materials_query = materials_query.filter(LearningMaterial.feature_category == feature)
        if difficulty:
            materials_query = materials_query.filter(LearningMaterial.difficulty_level == difficulty)
        if content_type:
            materials_query = materials_query.filter(LearningMaterial.content_type == content_type)
        
        # Order by rating and view count
        materials_query = materials_query.order_by(
            LearningMaterial.is_featured.desc(),
            LearningMaterial.average_rating.desc(),
            LearningMaterial.view_count.desc()
        )
        
        total_count = materials_query.count()
        materials = materials_query.offset(skip).limit(limit).all()
        
        result = []
        for material in materials:
            result.append({
                "material_id": material.material_id,
                "title": material.title,
                "description": material.description[:100] + "...",
                "content_type": material.content_type.value,
                "feature_category": material.feature_category.value,
                "difficulty_level": material.difficulty_level.value,
                "average_rating": round(material.average_rating, 2),
                "rating_count": material.rating_count,
                "view_count": material.view_count
            })
        
        return {
            "success": True,
            "query": query,
            "materials": result,
            "total_count": total_count,
            "returned_count": len(materials)
        }
    
    except Exception as e:
        raise HTTPException(400, f"Error searching materials: {str(e)}")


@router.get("/materials/{material_id}")
async def get_material_details(
    material_id: str,
    db: Session = Depends(get_db),
    current_user: User = Depends(has_role(["Admin", "Manager", "Partner", "Senior Associate", "Associate"]))
):
    """
    Get detailed information about a learning material
    
    Returns:
    - Full material details
    - Prerequisite materials (if any)
    - User's progress on this material (if applicable)
    - Related materials
    """
    try:
        material = db.query(LearningMaterial).filter(
            LearningMaterial.material_id == material_id,
            LearningMaterial.is_active == True
        ).first()
        
        if not material:
            raise HTTPException(404, "Material not found")
        
        # Get user's progress
        user_progress = db.query(UserLearningProgress).filter(
            UserLearningProgress.user_id == current_user.id,
            UserLearningProgress.material_id == material.id
        ).first()
        
        progress = {
            "viewed": user_progress.viewed if user_progress else False,
            "completion_percentage": user_progress.completion_percentage if user_progress else 0,
            "is_completed": user_progress.is_completed if user_progress else False,
            "is_bookmarked": user_progress.is_bookmarked if user_progress else False,
            "time_spent_minutes": (user_progress.time_spent_seconds // 60) if user_progress else 0,
            "last_accessed": user_progress.last_accessed if user_progress else None
        } if user_progress else None
        
        # Get prerequisites
        prerequisites = []
        if material.prerequisites:
            prereq_ids = json.loads(material.prerequisites)
            prereq_materials = db.query(LearningMaterial).filter(
                LearningMaterial.material_id.in_(prereq_ids)
            ).all()
            prerequisites = [
                {
                    "material_id": p.material_id,
                    "title": p.title,
                    "difficulty_level": p.difficulty_level.value
                }
                for p in prereq_materials
            ]
        
        # Get related materials (same category, different difficulty)
        related = db.query(LearningMaterial).filter(
            LearningMaterial.feature_category == material.feature_category,
            LearningMaterial.id != material.id,
            LearningMaterial.is_active == True
        ).limit(5).all()
        
        return {
            "success": True,
            "material_id": material.material_id,
            "title": material.title,
            "description": material.description,
            "content_type": material.content_type.value,
            "feature_category": material.feature_category.value,
            "difficulty_level": material.difficulty_level.value,
            "language": material.language.value,
            "content_url": material.content_url,
            "video_duration_minutes": material.video_duration_minutes,
            "estimated_read_time_minutes": material.estimated_read_time_minutes,
            "author": material.author.full_name if material.author else "Unknown",
            "created_date": material.created_date,
            "last_updated": material.last_updated,
            "average_rating": round(material.average_rating, 2),
            "rating_count": material.rating_count,
            "view_count": material.view_count,
            "keywords": material.keywords.split(","),
            "user_progress": progress,
            "prerequisites": prerequisites,
            "related_materials": [
                {
                    "material_id": r.material_id,
                    "title": r.title,
                    "difficulty_level": r.difficulty_level.value,
                    "average_rating": round(r.average_rating, 2)
                }
                for r in related
            ]
        }
    
    except HTTPException:
        raise
    except Exception as e:
        raise HTTPException(400, f"Error retrieving material: {str(e)}")


@router.post("/materials/{material_id}/rate")
async def rate_material(
    material_id: str,
    request: MaterialRatingRequest,
    db: Session = Depends(get_db),
    current_user: User = Depends(has_role(["Admin", "Manager", "Partner", "Senior Associate", "Associate"]))
):
    """
    Rate a learning material
    
    Parameters:
    - rating: 1-5 stars
    - review_text: Optional review comment
    - is_helpful: Was this material helpful? (yes/no/neutral)
    
    Returns:
    - success: bool
    - average_rating: Updated average rating
    - rating_count: Total number of ratings
    """
    try:
        material = db.query(LearningMaterial).filter(
            LearningMaterial.material_id == material_id
        ).first()
        
        if not material:
            raise HTTPException(404, "Material not found")
        
        # Check if user already rated
        existing_rating = db.query(MaterialRating).filter(
            MaterialRating.user_id == current_user.id,
            MaterialRating.material_id == material.id
        ).first()
        
        if existing_rating:
            # Update existing rating
            material.total_rating -= existing_rating.rating
            existing_rating.rating = request.rating
            existing_rating.review_text = request.review_text
            existing_rating.is_helpful = request.is_helpful
            material.total_rating += request.rating
        else:
            # Create new rating
            new_rating = MaterialRating(
                user_id=current_user.id,
                material_id=material.id,
                rating=request.rating,
                review_text=request.review_text,
                is_helpful=request.is_helpful
            )
            db.add(new_rating)
            material.rating_count += 1
            material.total_rating += request.rating
        
        material.average_rating = material.total_rating / material.rating_count if material.rating_count > 0 else 0
        
        db.commit()
        
        return {
            "success": True,
            "material_id": material_id,
            "your_rating": request.rating,
            "average_rating": round(material.average_rating, 2),
            "rating_count": material.rating_count,
            "message": "Rating submitted successfully"
        }
    
    except HTTPException:
        raise
    except Exception as e:
        db.rollback()
        raise HTTPException(400, f"Error rating material: {str(e)}")


@router.post("/materials/{material_id}/mark-complete")
async def mark_material_complete(
    material_id: str,
    db: Session = Depends(get_db),
    current_user: User = Depends(has_role(["Admin", "Manager", "Partner", "Senior Associate", "Associate"]))
):
    """
    Mark a learning material as completed
    
    Returns:
    - success: bool
    - completion_percentage: Updated completion
    - is_completed: Whether material is now completed
    """
    try:
        material = db.query(LearningMaterial).filter(
            LearningMaterial.material_id == material_id
        ).first()
        
        if not material:
            raise HTTPException(404, "Material not found")
        
        progress = db.query(UserLearningProgress).filter(
            UserLearningProgress.user_id == current_user.id,
            UserLearningProgress.material_id == material.id
        ).first()
        
        if not progress:
            progress = UserLearningProgress(
                user_id=current_user.id,
                material_id=material.id,
                completion_percentage=100,
                is_completed=True,
                viewed=True
            )
            db.add(progress)
        else:
            progress.completion_percentage = 100
            progress.is_completed = True
            progress.viewed = True
        
        progress.last_accessed = datetime.now()
        db.commit()
        
        return {
            "success": True,
            "material_id": material_id,
            "title": material.title,
            "completion_percentage": 100,
            "is_completed": True,
            "message": "Material marked as completed!"
        }
    
    except HTTPException:
        raise
    except Exception as e:
        db.rollback()
        raise HTTPException(400, f"Error marking material complete: {str(e)}")


@router.post("/materials/{material_id}/bookmark")
async def bookmark_material(
    material_id: str,
    db: Session = Depends(get_db),
    current_user: User = Depends(has_role(["Admin", "Manager", "Partner", "Senior Associate", "Associate"]))
):
    """
    Bookmark a learning material for quick access
    
    Returns:
    - success: bool
    - is_bookmarked: Whether material is now bookmarked
    """
    try:
        material = db.query(LearningMaterial).filter(
            LearningMaterial.material_id == material_id
        ).first()
        
        if not material:
            raise HTTPException(404, "Material not found")
        
        progress = db.query(UserLearningProgress).filter(
            UserLearningProgress.user_id == current_user.id,
            UserLearningProgress.material_id == material.id
        ).first()
        
        if not progress:
            progress = UserLearningProgress(
                user_id=current_user.id,
                material_id=material.id,
                is_bookmarked=True
            )
            db.add(progress)
        else:
            progress.is_bookmarked = not progress.is_bookmarked
        
        db.commit()
        
        return {
            "success": True,
            "material_id": material_id,
            "is_bookmarked": progress.is_bookmarked,
            "message": f"Material {'bookmarked' if progress.is_bookmarked else 'removed from bookmarks'}"
        }
    
    except HTTPException:
        raise
    except Exception as e:
        db.rollback()
        raise HTTPException(400, f"Error bookmarking material: {str(e)}")


# ===== FAQ ENDPOINTS =====

@router.get("/faqs/by-feature/{feature}")
async def get_faqs_by_feature(
    feature: FeatureCategory,
    skip: int = Query(0, ge=0),
    limit: int = Query(10, ge=1, le=50),
    db: Session = Depends(get_db),
    current_user: User = Depends(has_role(["Admin", "Manager", "Partner", "Senior Associate", "Associate"]))
):
    """
    Get FAQs for a specific feature
    
    Parameters:
    - feature: Feature category
    
    Examples:
    - clients: FAQ about adding clients, managing client information
    - engagements: FAQ about creating engagements, setting dates
    - audit: FAQ about audit procedures, risk assessment
    - tax: FAQ about tax computation, deferred tax
    """
    try:
        faqs = db.query(FAQ).filter(
            FAQ.feature_category == feature,
            FAQ.is_active == True
        ).order_by(
            FAQ.priority.desc(),
            FAQ.helpful_count.desc(),
            FAQ.view_count.desc()
        ).offset(skip).limit(limit).all()
        
        total_count = db.query(FAQ).filter(
            FAQ.feature_category == feature,
            FAQ.is_active == True
        ).count()
        
        result = []
        for faq in faqs:
            faq.view_count += 1
            result.append({
                "faq_id": faq.faq_id,
                "question": faq.question,
                "answer": faq.answer,
                "feature_category": faq.feature_category.value,
                "helpful_count": faq.helpful_count,
                "not_helpful_count": faq.not_helpful_count,
                "view_count": faq.view_count,
                "helpful_ratio": faq.helpful_count / (faq.helpful_count + faq.not_helpful_count) if (faq.helpful_count + faq.not_helpful_count) > 0 else 0
            })
        
        db.commit()
        
        return {
            "success": True,
            "feature": feature.value,
            "faqs": result,
            "total_count": total_count,
            "returned_count": len(result)
        }
    
    except Exception as e:
        raise HTTPException(400, f"Error retrieving FAQs: {str(e)}")


@router.get("/faqs/search")
async def search_faqs(
    query: str = Query(..., min_length=2),
    feature: Optional[FeatureCategory] = None,
    skip: int = Query(0, ge=0),
    limit: int = Query(10, ge=1, le=50),
    db: Session = Depends(get_db),
    current_user: User = Depends(has_role(["Admin", "Manager", "Partner", "Senior Associate", "Associate"]))
):
    """
    Search FAQs by keyword
    
    Returns:
    - faqs: List of matching FAQs
    - total_count: Total matching FAQs
    """
    try:
        search_filter = query.lower()
        
        faqs_query = db.query(FAQ).filter(
            FAQ.is_active == True,
            ((FAQ.question.ilike(f"%{search_filter}%")) |
             (FAQ.answer.ilike(f"%{search_filter}%")) |
             (FAQ.keywords.ilike(f"%{search_filter}%")))
        )
        
        if feature:
            faqs_query = faqs_query.filter(FAQ.feature_category == feature)
        
        faqs_query = faqs_query.order_by(
            FAQ.priority.desc(),
            FAQ.helpful_count.desc()
        )
        
        total_count = faqs_query.count()
        faqs = faqs_query.offset(skip).limit(limit).all()
        
        result = []
        for faq in faqs:
            result.append({
                "faq_id": faq.faq_id,
                "question": faq.question,
                "answer": faq.answer[:200] + "...",
                "feature_category": faq.feature_category.value,
                "helpful_count": faq.helpful_count,
                "helpful_ratio": faq.helpful_count / (faq.helpful_count + faq.not_helpful_count) if (faq.helpful_count + faq.not_helpful_count) > 0 else 0
            })
        
        return {
            "success": True,
            "query": query,
            "faqs": result,
            "total_count": total_count,
            "returned_count": len(result)
        }
    
    except Exception as e:
        raise HTTPException(400, f"Error searching FAQs: {str(e)}")


@router.post("/faqs/{faq_id}/helpful")
async def mark_faq_helpful(
    faq_id: str,
    is_helpful: bool,
    db: Session = Depends(get_db),
    current_user: User = Depends(has_role(["Admin", "Manager", "Partner", "Senior Associate", "Associate"]))
):
    """
    Mark an FAQ as helpful or not helpful
    
    Parameters:
    - is_helpful: true if helpful, false if not helpful
    
    Returns:
    - helpful_count: Updated helpful count
    - not_helpful_count: Updated not helpful count
    """
    try:
        faq = db.query(FAQ).filter(FAQ.faq_id == faq_id).first()
        
        if not faq:
            raise HTTPException(404, "FAQ not found")
        
        if is_helpful:
            faq.helpful_count += 1
        else:
            faq.not_helpful_count += 1
        
        db.commit()
        
        return {
            "success": True,
            "faq_id": faq_id,
            "helpful_count": faq.helpful_count,
            "not_helpful_count": faq.not_helpful_count,
            "helpful_ratio": faq.helpful_count / (faq.helpful_count + faq.not_helpful_count),
            "message": f"Thank you! This FAQ was marked as {'helpful' if is_helpful else 'not helpful'}"
        }
    
    except HTTPException:
        raise
    except Exception as e:
        db.rollback()
        raise HTTPException(400, f"Error marking FAQ: {str(e)}")


# ===== LEARNING PATHS ENDPOINTS =====

@router.get("/paths/for-role/{role}")
async def get_learning_paths_for_role(
    role: str,
    skip: int = Query(0, ge=0),
    limit: int = Query(10, ge=1, le=50),
    db: Session = Depends(get_db),
    current_user: User = Depends(has_role(["Admin", "Manager", "Partner", "Senior Associate", "Associate"]))
):
    """
    Get learning paths recommended for a specific role
    
    Parameters:
    - role: User role (e.g., "Senior Associate", "Manager", "Partner")
    
    Returns:
    - paths: List of recommended learning paths
    - user_progress: User's enrollment and completion status
    
    Example roles:
    - Senior Associate: Audit procedures, tax computation, evidence collection
    - Manager: Team management, engagement review, quality control
    - Partner: Firm management, business development, compliance
    - Associate: Basic operations, data entry, evidence collection
    """
    try:
        paths = db.query(LearningPath).filter(
            LearningPath.target_role == role,
            LearningPath.is_active == True
        ).offset(skip).limit(limit).all()
        
        total_count = db.query(LearningPath).filter(
            LearningPath.target_role == role,
            LearningPath.is_active == True
        ).count()
        
        result = []
        for path in paths:
            # Check user's enrollment
            user_path = db.query(UserLearningPath).filter(
                UserLearningPath.user_id == current_user.id,
                UserLearningPath.path_id == path.id
            ).first()
            
            result.append({
                "path_id": path.path_id,
                "title": path.title,
                "description": path.description[:100] + "...",
                "target_role": path.target_role,
                "difficulty_level": path.difficulty_level.value,
                "estimated_hours": path.estimated_hours,
                "material_count": len(json.loads(path.material_sequence) if path.material_sequence else []),
                "completion_count": path.completion_count,
                "user_enrolled": user_path is not None,
                "user_completion_percentage": user_path.completion_percentage if user_path else None,
                "user_is_completed": user_path.is_completed if user_path else False
            })
        
        return {
            "success": True,
            "role": role,
            "paths": result,
            "total_count": total_count,
            "returned_count": len(result)
        }
    
    except Exception as e:
        raise HTTPException(400, f"Error retrieving learning paths: {str(e)}")


@router.post("/paths/{path_id}/enroll")
async def enroll_learning_path(
    path_id: str,
    db: Session = Depends(get_db),
    current_user: User = Depends(has_role(["Admin", "Manager", "Partner", "Senior Associate", "Associate"]))
):
    """
    Enroll user in a learning path
    
    Returns:
    - success: bool
    - path_id: Path ID
    - title: Path title
    - estimated_hours: Estimated completion time
    - message: Enrollment confirmation
    """
    try:
        path = db.query(LearningPath).filter(LearningPath.path_id == path_id).first()
        
        if not path:
            raise HTTPException(404, "Learning path not found")
        
        # Check if already enrolled
        existing = db.query(UserLearningPath).filter(
            UserLearningPath.user_id == current_user.id,
            UserLearningPath.path_id == path.id
        ).first()
        
        if existing:
            return {
                "success": False,
                "message": "You are already enrolled in this learning path"
            }
        
        enrollment = UserLearningPath(
            user_id=current_user.id,
            path_id=path.id
        )
        
        db.add(enrollment)
        db.commit()
        
        return {
            "success": True,
            "path_id": path_id,
            "title": path.title,
            "estimated_hours": path.estimated_hours,
            "material_count": len(json.loads(path.material_sequence) if path.material_sequence else []),
            "message": f"Successfully enrolled in '{path.title}'. Start learning!"
        }
    
    except HTTPException:
        raise
    except Exception as e:
        db.rollback()
        raise HTTPException(400, f"Error enrolling in path: {str(e)}")


@router.get("/paths/{path_id}/progress")
async def get_learning_path_progress(
    path_id: str,
    db: Session = Depends(get_db),
    current_user: User = Depends(has_role(["Admin", "Manager", "Partner", "Senior Associate", "Associate"]))
):
    """
    Get user's progress in a learning path
    
    Returns:
    - path details
    - Ordered list of materials in path
    - User's progress on each material
    - Overall completion percentage
    """
    try:
        path = db.query(LearningPath).filter(LearningPath.path_id == path_id).first()
        
        if not path:
            raise HTTPException(404, "Learning path not found")
        
        user_path = db.query(UserLearningPath).filter(
            UserLearningPath.user_id == current_user.id,
            UserLearningPath.path_id == path.id
        ).first()
        
        if not user_path:
            raise HTTPException(404, "You are not enrolled in this learning path")
        
        # Get materials in path
        material_ids = json.loads(path.material_sequence) if path.material_sequence else []
        materials = db.query(LearningMaterial).filter(
            LearningMaterial.material_id.in_(material_ids)
        ).all()
        
        material_list = []
        completed_count = 0
        total_time = 0
        
        for idx, mat_id in enumerate(material_ids):
            material = next((m for m in materials if m.material_id == mat_id), None)
            if not material:
                continue
            
            progress = db.query(UserLearningProgress).filter(
                UserLearningProgress.user_id == current_user.id,
                UserLearningProgress.material_id == material.id
            ).first()
            
            is_completed = progress.is_completed if progress else False
            if is_completed:
                completed_count += 1
            
            time_minutes = (progress.time_spent_seconds // 60) if progress and progress.time_spent_seconds else 0
            total_time += time_minutes
            
            material_list.append({
                "sequence": idx + 1,
                "material_id": material.material_id,
                "title": material.title,
                "content_type": material.content_type.value,
                "difficulty_level": material.difficulty_level.value,
                "estimated_time_minutes": material.estimated_read_time_minutes or material.video_duration_minutes,
                "is_completed": is_completed,
                "time_spent_minutes": time_minutes,
                "completion_percentage": progress.completion_percentage if progress else 0
            })
        
        overall_completion = (completed_count / len(material_ids) * 100) if material_ids else 0
        
        return {
            "success": True,
            "path_id": path_id,
            "path_title": path.title,
            "target_role": path.target_role,
            "difficulty_level": path.difficulty_level.value,
            "estimated_total_hours": path.estimated_hours,
            "total_time_spent_minutes": total_time,
            "materials": material_list,
            "completed_materials": completed_count,
            "total_materials": len(material_ids),
            "overall_completion_percentage": round(overall_completion, 2),
            "is_completed": user_path.is_completed,
            "enrollment_date": user_path.enrollment_date,
            "completion_date": user_path.completion_date
        }
    
    except HTTPException:
        raise
    except Exception as e:
        raise HTTPException(400, f"Error retrieving path progress: {str(e)}")


# ===== USER DASHBOARD ENDPOINTS =====

@router.get("/dashboard/my-learning")
async def get_my_learning_dashboard(
    db: Session = Depends(get_db),
    current_user: User = Depends(has_role(["Admin", "Manager", "Partner", "Senior Associate", "Associate"]))
):
    """
    Get user's personalized learning dashboard
    
    Returns:
    - Recommended materials (based on role)
    - In-progress learning paths
    - Bookmarked materials
    - Recently completed materials
    - Learning streak
    - Suggested next steps
    """
    try:
        # Get enrolled learning paths
        user_paths = db.query(UserLearningPath).filter(
            UserLearningPath.user_id == current_user.id,
            UserLearningPath.is_completed == False
        ).all()
        
        in_progress_paths = []
        for user_path in user_paths[:5]:  # Top 5
            path = user_path.path
            in_progress_paths.append({
                "path_id": path.path_id,
                "title": path.title,
                "completion_percentage": user_path.completion_percentage,
                "estimated_hours": path.estimated_hours
            })
        
        # Get bookmarked materials
        bookmarked = db.query(UserLearningProgress).filter(
            UserLearningProgress.user_id == current_user.id,
            UserLearningProgress.is_bookmarked == True
        ).limit(5).all()
        
        bookmarked_materials = []
        for progress in bookmarked:
            material = progress.material
            bookmarked_materials.append({
                "material_id": material.material_id,
                "title": material.title,
                "feature_category": material.feature_category.value,
                "content_type": material.content_type.value
            })
        
        # Get recently completed
        completed = db.query(UserLearningProgress).filter(
            UserLearningProgress.user_id == current_user.id,
            UserLearningProgress.is_completed == True
        ).order_by(UserLearningProgress.last_accessed.desc()).limit(5).all()
        
        recently_completed = []
        for progress in completed:
            material = progress.material
            recently_completed.append({
                "material_id": material.material_id,
                "title": material.title,
                "completed_date": progress.last_accessed,
                "rating": material.average_rating
            })
        
        # Get learning statistics
        total_materials_viewed = db.query(UserLearningProgress).filter(
            UserLearningProgress.user_id == current_user.id,
            UserLearningProgress.viewed == True
        ).count()
        
        total_materials_completed = db.query(UserLearningProgress).filter(
            UserLearningProgress.user_id == current_user.id,
            UserLearningProgress.is_completed == True
        ).count()
        
        total_time = db.query(UserLearningProgress).filter(
            UserLearningProgress.user_id == current_user.id
        ).with_entities(func.sum(UserLearningProgress.time_spent_seconds)).scalar() or 0
        
        return {
            "success": True,
            "user_name": current_user.full_name,
            "user_role": current_user.role,
            "in_progress_paths": in_progress_paths,
            "in_progress_count": len(in_progress_paths),
            "bookmarked_materials": bookmarked_materials,
            "bookmarked_count": len(bookmarked_materials),
            "recently_completed": recently_completed,
            "completed_count": len(recently_completed),
            "statistics": {
                "total_materials_viewed": total_materials_viewed,
                "total_materials_completed": total_materials_completed,
                "total_time_spent_hours": round(total_time / 3600, 2)
            }
        }
    
    except Exception as e:
        raise HTTPException(400, f"Error retrieving learning dashboard: {str(e)}")


@router.get("/dashboard/recommended")
async def get_recommended_materials(
    db: Session = Depends(get_db),
    current_user: User = Depends(has_role(["Admin", "Manager", "Partner", "Senior Associate", "Associate"]))
):
    """
    Get materials recommended based on user's role and learning history
    
    Returns:
    - Top-rated materials
    - Most helpful FAQs for your role
    - Suggested next learning steps
    - Trending materials in your field
    """
    try:
        # Get role-based features
        role_to_features = {
            "Senior Associate": [FeatureCategory.AUDIT, FeatureCategory.TAX, FeatureCategory.EVIDENCE],
            "Manager": [FeatureCategory.AUDIT, FeatureCategory.REPORTING, FeatureCategory.ADMIN],
            "Partner": [FeatureCategory.ADMIN, FeatureCategory.REPORTING, FeatureCategory.CLIENTS],
            "Associate": [FeatureCategory.EVIDENCE, FeatureCategory.ATTENDANCE, FeatureCategory.DOCUMENT_MANAGEMENT],
        }
        
        recommended_features = role_to_features.get(current_user.role, [])
        
        # Get top-rated materials in relevant features
        top_materials = db.query(LearningMaterial).filter(
            LearningMaterial.feature_category.in_(recommended_features),
            LearningMaterial.is_active == True
        ).order_by(
            LearningMaterial.average_rating.desc(),
            LearningMaterial.view_count.desc()
        ).limit(10).all()
        
        materials_list = []
        for material in top_materials:
            materials_list.append({
                "material_id": material.material_id,
                "title": material.title,
                "feature_category": material.feature_category.value,
                "average_rating": round(material.average_rating, 2),
                "rating_count": material.rating_count,
                "difficulty_level": material.difficulty_level.value,
                "content_type": material.content_type.value
            })
        
        # Get trending FAQs
        trending_faqs = db.query(FAQ).filter(
            FAQ.feature_category.in_(recommended_features),
            FAQ.is_active == True
        ).order_by(
            FAQ.view_count.desc()
        ).limit(5).all()
        
        faqs_list = []
        for faq in trending_faqs:
            faqs_list.append({
                "faq_id": faq.faq_id,
                "question": faq.question,
                "feature_category": faq.feature_category.value,
                "helpful_count": faq.helpful_count
            })
        
        return {
            "success": True,
            "user_role": current_user.role,
            "recommended_features": [f.value for f in recommended_features],
            "top_materials": materials_list,
            "trending_faqs": faqs_list,
            "message": f"Recommendations tailored for {current_user.role}"
        }
    
    except Exception as e:
        raise HTTPException(400, f"Error retrieving recommendations: {str(e)}")
