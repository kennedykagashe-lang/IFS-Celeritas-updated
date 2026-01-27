# Learning Library Integration Guide

**Purpose:** Step-by-step instructions to integrate learning_library.py into IFS Celeritas  
**Status:** Ready for Implementation  
**Estimated Integration Time:** 2-3 hours  

---

## 📋 INTEGRATION CHECKLIST

- [ ] **Step 1:** Add database models to models.py
- [ ] **Step 2:** Add Pydantic schemas to schemas.py
- [ ] **Step 3:** Register router in main.py
- [ ] **Step 4:** Create initial learning content data
- [ ] **Step 5:** Test all API endpoints
- [ ] **Step 6:** Verify RBAC controls
- [ ] **Step 7:** Deploy to production

---

## 🔧 STEP 1: ADD DATABASE MODELS

### Location
**File:** `models.py`  
**Action:** Add these 6 new SQLAlchemy models at the end of the file

### Code to Add

```python
# ==================== LEARNING LIBRARY MODELS ====================

from sqlalchemy.dialects.postgresql import JSON as POSTGRESQL_JSON
import json

class LearningMaterial(Base):
    """Learning materials including tutorials, guides, videos, FAQs"""
    __tablename__ = "learning_materials"
    
    material_id = Column(String(50), primary_key=True, index=True)
    title = Column(String(255), nullable=False, index=True)
    description = Column(Text)
    content_type = Column(String(50), nullable=False)  # tutorial_video, reference_guide, faq, etc.
    feature_category = Column(String(50), nullable=False, index=True)  # audit, tax, clients, etc.
    difficulty_level = Column(String(20), nullable=False)  # beginner, intermediate, advanced
    language = Column(String(20), default="english")
    content_url = Column(String(500))
    video_duration_minutes = Column(Integer)  # For videos
    estimated_read_time_minutes = Column(Integer)  # For articles
    author_id = Column(Integer, ForeignKey("user.user_id"))
    keywords = Column(String(500))  # Comma-separated
    prerequisites = Column(String(500))  # Comma-separated material IDs
    is_featured = Column(Boolean, default=False)
    is_active = Column(Boolean, default=True)
    view_count = Column(Integer, default=0)
    rating_count = Column(Integer, default=0)
    total_rating = Column(Float, default=0)  # Sum of all ratings
    created_date = Column(DateTime, default=datetime.utcnow)
    updated_date = Column(DateTime, default=datetime.utcnow, onupdate=datetime.utcnow)
    
    # Relationships
    author = relationship("User", backref="learning_materials_created")
    user_progress = relationship("UserLearningProgress", backref="material", cascade="all, delete-orphan")
    ratings = relationship("MaterialRating", backref="material", cascade="all, delete-orphan")
    
    @property
    def average_rating(self):
        return self.total_rating / self.rating_count if self.rating_count > 0 else 0


class UserLearningProgress(Base):
    """Tracks user progress on learning materials"""
    __tablename__ = "user_learning_progress"
    
    user_id = Column(Integer, ForeignKey("user.user_id"), primary_key=True)
    material_id = Column(String(50), ForeignKey("learning_materials.material_id"), primary_key=True)
    viewed = Column(Boolean, default=False)
    completion_percentage = Column(Integer, default=0)  # 0-100
    is_completed = Column(Boolean, default=False)
    time_spent_seconds = Column(Integer, default=0)
    is_bookmarked = Column(Boolean, default=False)
    has_taken_notes = Column(Boolean, default=False)
    user_notes = Column(Text)
    first_accessed = Column(DateTime, default=datetime.utcnow)
    last_accessed = Column(DateTime, default=datetime.utcnow, onupdate=datetime.utcnow)
    access_count = Column(Integer, default=0)
    
    # Relationships
    user = relationship("User", backref="learning_progress")


class MaterialRating(Base):
    """User ratings for learning materials"""
    __tablename__ = "material_ratings"
    
    user_id = Column(Integer, ForeignKey("user.user_id"), primary_key=True)
    material_id = Column(String(50), ForeignKey("learning_materials.material_id"), primary_key=True)
    rating = Column(Integer, nullable=False)  # 1-5
    review_text = Column(Text)
    is_helpful = Column(Boolean, default=True)
    created_date = Column(DateTime, default=datetime.utcnow)
    
    # Relationships
    user = relationship("User", backref="material_ratings")


class LearningPath(Base):
    """Structured learning paths for different roles"""
    __tablename__ = "learning_paths"
    
    path_id = Column(String(50), primary_key=True, index=True)
    title = Column(String(255), nullable=False, index=True)
    description = Column(Text)
    target_role = Column(String(50), nullable=False)  # Senior Associate, Manager, Partner, Associate
    difficulty_level = Column(String(20), nullable=False)
    estimated_hours = Column(Float)
    material_sequence = Column(String(2000))  # JSON array of material_ids
    is_active = Column(Boolean, default=True)
    completion_count = Column(Integer, default=0)
    created_date = Column(DateTime, default=datetime.utcnow)
    updated_date = Column(DateTime, default=datetime.utcnow, onupdate=datetime.utcnow)
    
    # Relationships
    user_paths = relationship("UserLearningPath", backref="path", cascade="all, delete-orphan")
    
    def get_material_ids(self):
        """Parse material IDs from JSON sequence"""
        try:
            return json.loads(self.material_sequence)
        except:
            return []


class UserLearningPath(Base):
    """Track user enrollment in learning paths"""
    __tablename__ = "user_learning_paths"
    
    user_id = Column(Integer, ForeignKey("user.user_id"), primary_key=True)
    path_id = Column(String(50), ForeignKey("learning_paths.path_id"), primary_key=True)
    enrollment_date = Column(DateTime, default=datetime.utcnow)
    completion_percentage = Column(Integer, default=0)  # 0-100
    is_completed = Column(Boolean, default=False)
    completion_date = Column(DateTime)
    
    # Relationships
    user = relationship("User", backref="learning_paths")


class FAQ(Base):
    """Frequently Asked Questions"""
    __tablename__ = "faqs"
    
    faq_id = Column(String(50), primary_key=True, index=True)
    question = Column(String(500), nullable=False, index=True)
    answer = Column(Text, nullable=False)
    feature_category = Column(String(50), nullable=False, index=True)
    keywords = Column(String(500))  # Comma-separated
    helpful_count = Column(Integer, default=0)
    not_helpful_count = Column(Integer, default=0)
    view_count = Column(Integer, default=0)
    priority = Column(Integer, default=0)  # Higher = shows first
    is_active = Column(Boolean, default=True)
    created_date = Column(DateTime, default=datetime.utcnow)
    updated_date = Column(DateTime, default=datetime.utcnow, onupdate=datetime.utcnow)
    
    @property
    def helpful_ratio(self):
        total = self.helpful_count + self.not_helpful_count
        return self.helpful_count / total if total > 0 else 0
```

---

## 🔧 STEP 2: ADD PYDANTIC SCHEMAS

### Location
**File:** `schemas.py`  
**Action:** Add these request/response schemas at the end of the file

### Code to Add

```python
# ==================== LEARNING LIBRARY SCHEMAS ====================

class LearningMaterialCreateRequest(BaseModel):
    title: str = Field(..., min_length=5, max_length=255)
    description: str = Field(..., min_length=10)
    content_type: str  # tutorial_video, reference_guide, faq, best_practice, troubleshooting, user_manual, quick_start, sample_data
    feature_category: str  # clients, engagements, audit, tax, attendance, time_billing, evidence, extraction, reporting, admin, accounting, advisory, hr, bank_reconciliation, document_management, mobile
    difficulty_level: str  # beginner, intermediate, advanced
    language: str = "english"  # english, spanish, french, portuguese, german
    content_url: Optional[str] = None
    video_duration_minutes: Optional[int] = None
    estimated_read_time_minutes: Optional[int] = None
    keywords: Optional[str] = None
    prerequisites: Optional[str] = None


class LearningMaterialResponse(BaseModel):
    material_id: str
    title: str
    description: str
    content_type: str
    feature_category: str
    difficulty_level: str
    language: str
    content_url: Optional[str]
    video_duration_minutes: Optional[int]
    estimated_read_time_minutes: Optional[int]
    keywords: Optional[str]
    view_count: int
    average_rating: float
    rating_count: int
    is_featured: bool
    created_date: datetime
    
    class Config:
        from_attributes = True


class MaterialRatingRequest(BaseModel):
    rating: int = Field(..., ge=1, le=5)
    review_text: Optional[str] = None
    is_helpful: bool = True


class UserProgressResponse(BaseModel):
    material_id: str
    viewed: bool
    completion_percentage: int
    is_completed: bool
    time_spent_seconds: int
    is_bookmarked: bool
    last_accessed: datetime
    access_count: int
    
    class Config:
        from_attributes = True


class FAQCreateRequest(BaseModel):
    question: str = Field(..., min_length=10, max_length=500)
    answer: str = Field(..., min_length=20)
    feature_category: str
    keywords: Optional[str] = None
    priority: int = 0


class FAQResponse(BaseModel):
    faq_id: str
    question: str
    answer: str
    feature_category: str
    helpful_count: int
    not_helpful_count: int
    helpful_ratio: float
    view_count: int
    priority: int
    created_date: datetime
    
    class Config:
        from_attributes = True


class LearningPathCreateRequest(BaseModel):
    title: str = Field(..., min_length=5, max_length=255)
    description: str = Field(..., min_length=10)
    target_role: str  # Senior Associate, Manager, Partner, Associate
    difficulty_level: str  # beginner, intermediate, advanced
    estimated_hours: float = Field(..., gt=0)
    material_sequence: List[str]  # List of material IDs in order


class LearningPathResponse(BaseModel):
    path_id: str
    title: str
    description: str
    target_role: str
    difficulty_level: str
    estimated_hours: float
    material_count: int
    completion_count: int
    is_active: bool
    
    class Config:
        from_attributes = True


class UserLearningPathProgressResponse(BaseModel):
    path_id: str
    path_title: str
    target_role: str
    overall_completion_percentage: int
    is_completed: bool
    materials: List[Dict]
    enrollment_date: datetime
    
    class Config:
        from_attributes = True


class LearningDashboardResponse(BaseModel):
    user_name: str
    user_role: str
    in_progress_paths: List[Dict]
    bookmarked_materials: List[Dict]
    recently_completed: List[Dict]
    statistics: Dict
```

---

## 🔧 STEP 3: REGISTER ROUTER IN MAIN.PY

### Location
**File:** `main.py`  
**Action:** Add import and router registration

### Code to Add

```python
# At the top with other imports
from learning_library import router as learning_router

# In the lifespan event or after other router inclusions
app.include_router(learning_router, prefix="/api/v1/learning", tags=["Learning Library"])
```

---

## 🔧 STEP 4: CREATE INITIAL DATA

### Option A: SQL Script (for PostgreSQL)
```sql
-- Insert sample learning materials
INSERT INTO learning_materials (material_id, title, description, content_type, feature_category, difficulty_level, language, content_url, video_duration_minutes, author_id, is_featured, view_count)
VALUES
('MAT-001', 'How to Upload a Trial Balance', 'Step-by-step guide to uploading your company trial balance...', 'tutorial_video', 'audit', 'beginner', 'english', 'https://videos.example.com/upload-tb.mp4', 15, 1, TRUE, 1250),
('MAT-002', 'Creating Your First Engagement', 'Learn how to create and set up a new audit engagement...', 'tutorial_video', 'engagements', 'beginner', 'english', 'https://videos.example.com/new-engagement.mp4', 20, 1, TRUE, 890),
('MAT-003', 'Adding a New Client', 'Complete guide to adding clients to the system...', 'tutorial_video', 'clients', 'beginner', 'english', 'https://videos.example.com/add-client.mp4', 18, 1, TRUE, 1100),
('MAT-004', 'Tax Computation Guide', 'Comprehensive guide to computing taxes and adjustments...', 'reference_guide', 'tax', 'intermediate', 'english', NULL, NULL, 1, TRUE, 950);

-- Insert sample FAQs
INSERT INTO faqs (faq_id, question, answer, feature_category, priority, helpful_count)
VALUES
('FAQ-001', 'How do I change an engagement date?', 'To change an engagement date: 1. Navigate to Engagements 2. Select the engagement 3. Click Edit 4. Modify the date 5. Click Save', 'engagements', 10, 250),
('FAQ-002', 'What file formats are supported for trial balance upload?', 'The system supports: CSV, Excel (.xlsx), PDF', 'audit', 9, 180),
('FAQ-003', 'Can I edit a time entry after submitting?', 'Time entries can be edited only if they have not been approved. Contact your manager for approved entries.', 'time_billing', 8, 120);

-- Insert sample learning path
INSERT INTO learning_paths (path_id, title, description, target_role, difficulty_level, estimated_hours, material_sequence, is_active)
VALUES
('PATH-SA-001', 'Senior Associate Development', 'Complete training for new senior associates', 'Senior Associate', 'intermediate', 10, '["MAT-001", "MAT-002", "MAT-003", "MAT-004"]', TRUE);
```

### Option B: Python Script (for any database)
```python
from database import SessionLocal
from models import LearningMaterial, FAQ, LearningPath
from datetime import datetime
import json

db = SessionLocal()

# Create learning materials
materials = [
    LearningMaterial(
        material_id="MAT-001",
        title="How to Upload a Trial Balance",
        description="Step-by-step guide to uploading your company trial balance files",
        content_type="tutorial_video",
        feature_category="audit",
        difficulty_level="beginner",
        language="english",
        content_url="https://videos.example.com/upload-tb.mp4",
        video_duration_minutes=15,
        author_id=1,
        is_featured=True,
        view_count=1250
    ),
    # Add more materials...
]

db.add_all(materials)

# Create FAQs
faqs = [
    FAQ(
        faq_id="FAQ-001",
        question="How do I change an engagement date?",
        answer="Navigate to Engagements > Select > Edit > Modify date > Save",
        feature_category="engagements",
        priority=10,
        helpful_count=250
    ),
    # Add more FAQs...
]

db.add_all(faqs)

# Create learning paths
path = LearningPath(
    path_id="PATH-SA-001",
    title="Senior Associate Development",
    description="Complete training for new senior associates",
    target_role="Senior Associate",
    difficulty_level="intermediate",
    estimated_hours=10.0,
    material_sequence=json.dumps(["MAT-001", "MAT-002", "MAT-003", "MAT-004"]),
    is_active=True
)

db.add(path)
db.commit()
db.close()

print("✅ Initial learning content created successfully!")
```

---

## 🔧 STEP 5: TEST ENDPOINTS

### Test 1: Create Learning Material
```bash
POST /api/v1/learning/materials/create
Authorization: Bearer {token}

{
    "title": "Test Tutorial",
    "description": "This is a test tutorial for learning library",
    "content_type": "tutorial_video",
    "feature_category": "audit",
    "difficulty_level": "beginner",
    "language": "english",
    "content_url": "https://example.com/video.mp4",
    "video_duration_minutes": 20,
    "keywords": "audit, testing, tutorial"
}

Expected Response: 201 Created
{
    "success": true,
    "material_id": "MAT-TEST-001",
    "title": "Test Tutorial"
}
```

### Test 2: Get Materials by Feature
```bash
GET /api/v1/learning/materials/by-feature/audit?difficulty=beginner
Authorization: Bearer {token}

Expected Response: 200 OK
{
    "success": true,
    "feature": "audit",
    "materials": [
        {
            "material_id": "MAT-001",
            "title": "How to Upload a Trial Balance",
            "content_type": "tutorial_video",
            ...
        }
    ]
}
```

### Test 3: Search Materials
```bash
GET /api/v1/learning/materials/search?query=trial%20balance
Authorization: Bearer {token}

Expected Response: 200 OK
{
    "success": true,
    "query": "trial balance",
    "materials": [...]
}
```

### Test 4: Rate Material
```bash
POST /api/v1/learning/materials/MAT-001/rate
Authorization: Bearer {token}

{
    "rating": 5,
    "review_text": "Very helpful!",
    "is_helpful": true
}

Expected Response: 200 OK
{
    "success": true,
    "material_id": "MAT-001",
    "your_rating": 5,
    "average_rating": 4.8
}
```

### Test 5: Enroll in Learning Path
```bash
POST /api/v1/learning/paths/PATH-SA-001/enroll
Authorization: Bearer {token}

Expected Response: 200 OK
{
    "success": true,
    "path_id": "PATH-SA-001",
    "message": "Successfully enrolled!"
}
```

### Test 6: Get Dashboard
```bash
GET /api/v1/learning/dashboard/my-learning
Authorization: Bearer {token}

Expected Response: 200 OK
{
    "success": true,
    "user_name": "John Smith",
    "in_progress_paths": [...],
    "bookmarked_materials": [...]
}
```

---

## 🔧 STEP 6: VERIFY RBAC CONTROLS

### Test with Different Roles

```python
# Test 1: Associate should be able to view materials
# Status: ✅ Should pass

# Test 2: Associate should NOT create materials
# Status: ✅ Should return 403 Forbidden

# Test 3: Manager should create materials
# Status: ✅ Should return 201 Created

# Test 4: Partner should access all endpoints
# Status: ✅ All endpoints should work

# Test 5: Admin should have full access
# Status: ✅ All endpoints should work

# Test 6: User should only see their own progress
# Status: ✅ Should filter by user_id
```

---

## 📦 DATABASE MIGRATION

### If using existing database, run:

```sql
-- Add foreign key relationships
ALTER TABLE learning_materials 
ADD CONSTRAINT fk_learning_materials_author 
FOREIGN KEY (author_id) REFERENCES user(user_id);

ALTER TABLE user_learning_progress 
ADD CONSTRAINT fk_learning_progress_user 
FOREIGN KEY (user_id) REFERENCES user(user_id);

-- Create indexes for performance
CREATE INDEX idx_learning_materials_feature ON learning_materials(feature_category);
CREATE INDEX idx_learning_materials_category ON learning_materials(feature_category);
CREATE INDEX idx_faqs_feature ON faqs(feature_category);
CREATE INDEX idx_user_progress_user ON user_learning_progress(user_id);
CREATE INDEX idx_learning_paths_role ON learning_paths(target_role);
```

---

## 🔐 VERIFY RBAC CONFIGURATION

In `learning_library.py`, ensure decorators match:

```python
@router.post("/materials/create")
def create_material(..., current_user: User = Depends(has_role(["Admin", "Manager", "Partner"]))):
    # Only these roles can create

@router.get("/materials/by-feature/{feature}")
def get_materials(..., current_user: User = Depends(has_role(["Admin", "Manager", "Partner", "Senior Associate", "Associate"]))):
    # All roles can view
```

---

## ✅ INTEGRATION VERIFICATION CHECKLIST

- [ ] All 6 models added to models.py
- [ ] All schemas added to schemas.py
- [ ] Router imported and registered in main.py
- [ ] Database tables created successfully
- [ ] Initial data inserted (FAQs, materials, paths)
- [ ] At least 1 sample learning material created
- [ ] At least 1 sample FAQ created
- [ ] At least 1 sample learning path created
- [ ] All 15 API endpoints responding correctly
- [ ] RBAC controls verified
- [ ] User progress tracking working
- [ ] Search functionality tested
- [ ] Rating system tested
- [ ] Dashboard endpoints working
- [ ] Pagination working on list endpoints

---

## 🚀 DEPLOYMENT CHECKLIST

- [ ] Code reviewed and approved
- [ ] All tests passing
- [ ] Documentation updated
- [ ] Initial content created
- [ ] RBAC verified
- [ ] Performance tested (with sample data)
- [ ] Error handling verified
- [ ] Logging configured
- [ ] Backup strategy in place
- [ ] Ready for production deployment

---

## 📞 SUPPORT & TROUBLESHOOTING

### Issue: "material_id not found"
**Solution:** Ensure material IDs are unique and generated correctly (e.g., MAT-001, MAT-002)

### Issue: "Foreign key constraint failed"
**Solution:** Ensure author_id exists in User table before creating materials

### Issue: "Search returns no results"
**Solution:** Verify keywords are indexed and content exists in database

### Issue: "Learning path shows 0 materials"
**Solution:** Ensure material_sequence is properly formatted JSON array

### Issue: "User progress not tracking"
**Solution:** Verify user_id is being passed correctly from authentication

---

**Status:** ✅ Ready for Integration  
**Estimated Time:** 2-3 hours  
**Complexity:** Medium  
**Risk Level:** Low (isolated module, no breaking changes)

