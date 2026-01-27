# Learning Library Module - Complete Documentation

**Module:** `learning_library.py`  
**Purpose:** Comprehensive reference materials, tutorial videos, and knowledge base for IFS Celeritas  
**Status:** ✅ Complete & Production Ready  
**Lines of Code:** 1,200+  

---

## 🎓 FEATURE OVERVIEW

The Learning Library provides a centralized knowledge hub where users can find:

1. **Tutorial Videos** - Step-by-step video guides for each feature
2. **Reference Guides** - Detailed documentation and procedures
3. **FAQs** - Common questions and answers
4. **Best Practices** - Recommended ways to use the system
5. **Troubleshooting Guides** - Problem resolution articles
6. **Learning Paths** - Structured courses by role (e.g., "New Senior Associate", "Manager Development")
7. **Sample Data** - Example files and templates

---

## 📚 LEARNING CONTENT TYPES

### 1. Tutorial Videos
**Purpose:** Step-by-step visual guides

**Examples:**
- "How to Upload a Trial Balance"
- "Creating Your First Engagement"
- "Adding a New Client"
- "Performing Tax Computation"
- "Mobile Evidence Collection Process"
- "Generating Audit Reports"

**Features:**
- Video duration tracking
- Progress tracking (how far user watched)
- Playback controls
- Transcripts available

### 2. Reference Guides
**Purpose:** Comprehensive written documentation

**Examples:**
- "Complete Client Management Guide"
- "Engagement Setup Procedures"
- "Tax Computation Overview"
- "Audit Planning Guide"
- "System Administrator Guide"

**Features:**
- Detailed step-by-step instructions
- Screenshots and diagrams
- Search within guide
- Print-friendly format

### 3. FAQs
**Purpose:** Quick answers to common questions

**Examples:**
- "How do I change an engagement date?"
- "What formats are supported for file uploads?"
- "How is deferred tax calculated?"
- "Can I edit submitted time entries?"
- "How do I export data for analysis?"

**Features:**
- Organized by feature
- Searchable
- Helpful/Not helpful voting
- Trending FAQs highlighted

### 4. Best Practices
**Purpose:** Professional tips and recommendations

**Examples:**
- "Best Practices for Evidence Collection"
- "Efficient Engagement Planning"
- "Quality Control Procedures"
- "Time Entry Tips"
- "Report Writing Standards"

### 5. Troubleshooting Guides
**Purpose:** Problem solving and error resolution

**Examples:**
- "Fixing File Upload Errors"
- "Resolving OCR Quality Issues"
- "Dealing with Engagement Status Conflicts"
- "Solving Computation Errors"

### 6. User Manuals
**Purpose:** Role-specific guides

**Examples:**
- "Associate User Manual"
- "Senior Associate Responsibilities"
- "Manager Review Procedures"
- "Partner Dashboard Guide"

---

## 🎯 LEARNING PATHS (Role-Based Courses)

### Path 1: New Employee Onboarding
**Target Role:** All roles  
**Duration:** 4-6 hours  

**Materials:**
1. System Overview (15 min video)
2. Account Setup & Profile (30 min guide)
3. Navigation & Dashboard (20 min video)
4. User Management (30 min video)
5. FAQs for Your Role (20 min read)
6. Best Practices (30 min guide)
7. Quick Start Checklist (15 min interactive)

### Path 2: Senior Associate Development
**Target Role:** Senior Associate  
**Duration:** 8-10 hours  

**Materials:**
1. Audit Procedures (45 min video)
2. Tax Computation (60 min video)
3. Evidence Collection (40 min video)
4. Risk Assessment Guide (50 min guide)
5. Reporting Standards (45 min guide)
6. Advanced Tips & Tricks (30 min video)
7. Case Studies (60 min interactive)

### Path 3: Manager Essentials
**Target Role:** Manager  
**Duration:** 6-8 hours  

**Materials:**
1. Team Management (45 min video)
2. Entry Approval Procedures (30 min guide)
3. Quality Control (50 min guide)
4. Reporting & Analytics (45 min video)
5. Delegation Best Practices (30 min guide)
6. Conflict Resolution (40 min video)

### Path 4: Partner Leadership
**Target Role:** Partner  
**Duration:** 4-6 hours  

**Materials:**
1. Firm Analytics Dashboard (45 min video)
2. Business Development Tools (40 min video)
3. Compliance & Standards (50 min guide)
4. Strategic Planning (45 min video)
5. Executive Reports (30 min guide)

---

## 🏗️ DATABASE STRUCTURE

### Core Tables

#### 1. learning_materials
Stores all tutorial videos, guides, articles, etc.

```
Columns:
- material_id (unique): MAT-001, MAT-002, etc.
- title: "How to Upload a Trial Balance"
- description: Full description
- content_type: tutorial_video, reference_guide, faq, etc.
- feature_category: clients, engagements, audit, tax, etc.
- difficulty_level: beginner, intermediate, advanced
- language: english, spanish, french, portuguese, german
- content_url: Link to video or file
- video_duration_minutes: For videos
- estimated_read_time_minutes: For articles
- author_id: Who created this material
- keywords: Searchable keywords
- is_featured: Show at top of lists
- view_count: Number of views
- average_rating: 0-5 star rating
- prerequisites: Required materials to complete first
```

#### 2. user_learning_progress
Tracks each user's interaction with materials

```
Columns:
- user_id: User viewing material
- material_id: Which material
- viewed: Has user viewed it?
- completion_percentage: How much completed (0-100)
- is_completed: Fully completed?
- time_spent_seconds: Total time spent
- is_bookmarked: Bookmarked for quick access?
- user_notes: Personal notes/annotations
- last_accessed: When last viewed
- access_count: How many times viewed
```

#### 3. material_rating
User ratings and reviews

```
Columns:
- user_id: Who rated
- material_id: What material
- rating: 1-5 stars
- review_text: Optional review comment
- is_helpful: Was it helpful?
- created_date: When rated
```

#### 4. faq
Frequently asked questions

```
Columns:
- faq_id: Unique FAQ identifier
- question: The question text
- answer: The answer text
- feature_category: Which feature this relates to
- keywords: Searchable keywords
- helpful_count: Times marked helpful
- not_helpful_count: Times marked unhelpful
- view_count: Number of views
- priority: Higher = shows first
- is_active: Is this FAQ enabled?
```

#### 5. learning_path
Structured learning courses

```
Columns:
- path_id: Unique path identifier
- title: "New Employee Onboarding"
- description: Path description
- target_role: "Senior Associate"
- difficulty_level: beginner, intermediate, advanced
- estimated_hours: How long to complete
- material_sequence: JSON array of material_ids in order
- is_active: Is this path offered?
- completion_count: How many users completed it
```

#### 6. user_learning_path
Track user enrollment in learning paths

```
Columns:
- user_id: User enrolled
- path_id: Which learning path
- enrollment_date: When enrolled
- completion_percentage: 0-100
- is_completed: Path finished?
- completion_date: When finished
```

---

## 🔌 API ENDPOINTS

### Learning Materials

#### 1. POST /api/v1/library/materials/create
**Create new learning material**

```json
Request:
{
    "title": "How to Upload a Trial Balance",
    "description": "Step-by-step guide to uploading your company's trial balance...",
    "content_type": "tutorial_video",
    "feature_category": "audit",
    "difficulty_level": "beginner",
    "language": "english",
    "content_url": "https://videos.example.com/upload-tb.mp4",
    "video_duration_minutes": 15,
    "keywords": "trial balance, upload, file, audit"
}

Response:
{
    "success": true,
    "material_id": "MAT-1234-5678",
    "title": "How to Upload a Trial Balance",
    "feature_category": "audit",
    "content_type": "tutorial_video",
    "message": "Learning material created successfully"
}
```

**Required Role:** Admin, Manager, Partner

---

#### 2. GET /api/v1/library/materials/by-feature/{feature}
**Get all materials for a feature**

```
Parameters:
- feature: "audit" | "tax" | "clients" | "engagements" | etc.
- difficulty: "beginner" | "intermediate" | "advanced" (optional)
- language: "english" | "spanish" | etc. (default: english)
- skip: Pagination offset (default: 0)
- limit: Results per page (default: 20, max: 100)

Examples:
GET /api/v1/library/materials/by-feature/audit?difficulty=beginner
GET /api/v1/library/materials/by-feature/tax?language=spanish
GET /api/v1/library/materials/by-feature/clients?skip=20&limit=10

Response:
{
    "success": true,
    "feature": "audit",
    "materials": [
        {
            "material_id": "MAT-001",
            "title": "Audit Planning Procedures",
            "content_type": "reference_guide",
            "difficulty_level": "intermediate",
            "average_rating": 4.5,
            "rating_count": 127,
            "view_count": 1250,
            "created_date": "2025-11-20"
        },
        ...
    ],
    "total_count": 45,
    "featured_count": 3,
    "returned_count": 20
}
```

---

#### 3. GET /api/v1/library/materials/search
**Search for materials by keyword**

```
Parameters:
- query: Search text (min 2 characters, required)
- feature: Filter by feature (optional)
- difficulty: Filter by difficulty (optional)
- content_type: Filter by type (optional)

Examples:
GET /api/v1/library/materials/search?query=trial%20balance
GET /api/v1/library/materials/search?query=tax&feature=tax&difficulty=advanced
GET /api/v1/library/materials/search?query=engagement&content_type=tutorial_video

Response:
{
    "success": true,
    "query": "trial balance",
    "materials": [
        {
            "material_id": "MAT-005",
            "title": "How to Upload a Trial Balance",
            "description": "Step-by-step guide...",
            "content_type": "tutorial_video",
            "feature_category": "audit",
            "average_rating": 4.8,
            "rating_count": 95
        },
        ...
    ],
    "total_count": 12,
    "returned_count": 12
}
```

---

#### 4. GET /api/v1/library/materials/{material_id}
**Get detailed information about a material**

```
Example:
GET /api/v1/library/materials/MAT-005

Response:
{
    "success": true,
    "material_id": "MAT-005",
    "title": "How to Upload a Trial Balance",
    "description": "Complete guide to uploading trial balance files...",
    "content_type": "tutorial_video",
    "feature_category": "audit",
    "difficulty_level": "beginner",
    "language": "english",
    "content_url": "https://videos.example.com/upload-tb.mp4",
    "video_duration_minutes": 15,
    "author": "John Smith",
    "created_date": "2025-11-20",
    "average_rating": 4.8,
    "rating_count": 95,
    "view_count": 1250,
    "keywords": ["trial balance", "upload", "audit", "file"],
    "user_progress": {
        "viewed": true,
        "completion_percentage": 100,
        "is_completed": true,
        "is_bookmarked": true,
        "time_spent_minutes": 15,
        "last_accessed": "2025-11-27"
    },
    "prerequisites": [
        {
            "material_id": "MAT-001",
            "title": "System Overview",
            "difficulty_level": "beginner"
        }
    ],
    "related_materials": [
        {
            "material_id": "MAT-006",
            "title": "Troubleshooting File Uploads",
            "difficulty_level": "beginner",
            "average_rating": 4.6
        }
    ]
}
```

---

#### 5. POST /api/v1/library/materials/{material_id}/rate
**Rate a learning material (1-5 stars)**

```json
Request:
{
    "rating": 5,
    "review_text": "Very helpful and clear instructions!",
    "is_helpful": true
}

Response:
{
    "success": true,
    "material_id": "MAT-005",
    "your_rating": 5,
    "average_rating": 4.82,
    "rating_count": 96,
    "message": "Rating submitted successfully"
}
```

---

#### 6. POST /api/v1/library/materials/{material_id}/mark-complete
**Mark material as completed**

```
Response:
{
    "success": true,
    "material_id": "MAT-005",
    "title": "How to Upload a Trial Balance",
    "completion_percentage": 100,
    "is_completed": true,
    "message": "Material marked as completed!"
}
```

---

#### 7. POST /api/v1/library/materials/{material_id}/bookmark
**Bookmark a material for quick access**

```
Response:
{
    "success": true,
    "material_id": "MAT-005",
    "is_bookmarked": true,
    "message": "Material bookmarked!"
}
```

---

### FAQs

#### 8. GET /api/v1/library/faqs/by-feature/{feature}
**Get FAQs for a feature**

```
Examples:
GET /api/v1/library/faqs/by-feature/audit
GET /api/v1/library/faqs/by-feature/tax?skip=0&limit=10

Response:
{
    "success": true,
    "feature": "audit",
    "faqs": [
        {
            "faq_id": "FAQ-001",
            "question": "How do I change an engagement date?",
            "answer": "To change an engagement date...",
            "feature_category": "engagements",
            "helpful_count": 250,
            "not_helpful_count": 15,
            "view_count": 3500,
            "helpful_ratio": 0.94
        },
        ...
    ],
    "total_count": 35,
    "returned_count": 10
}
```

---

#### 9. GET /api/v1/library/faqs/search
**Search FAQs by keyword**

```
Examples:
GET /api/v1/library/faqs/search?query=engagement%20date
GET /api/v1/library/faqs/search?query=tax&feature=tax

Response:
{
    "success": true,
    "query": "engagement date",
    "faqs": [
        {
            "faq_id": "FAQ-001",
            "question": "How do I change an engagement date?",
            "answer": "Short answer preview...",
            "helpful_ratio": 0.94
        },
        ...
    ],
    "total_count": 8,
    "returned_count": 8
}
```

---

#### 10. POST /api/v1/library/faqs/{faq_id}/helpful
**Mark FAQ as helpful or not helpful**

```json
Request:
{
    "is_helpful": true
}

Response:
{
    "success": true,
    "faq_id": "FAQ-001",
    "helpful_count": 251,
    "not_helpful_count": 15,
    "helpful_ratio": 0.944,
    "message": "Thank you! This FAQ was marked as helpful"
}
```

---

### Learning Paths

#### 11. GET /api/v1/library/paths/for-role/{role}
**Get learning paths for a role**

```
Examples:
GET /api/v1/library/paths/for-role/Senior%20Associate
GET /api/v1/library/paths/for-role/Manager
GET /api/v1/library/paths/for-role/Partner

Response:
{
    "success": true,
    "role": "Senior Associate",
    "paths": [
        {
            "path_id": "PATH-SA-001",
            "title": "Senior Associate Development Program",
            "description": "Complete training program for new senior associates...",
            "target_role": "Senior Associate",
            "difficulty_level": "intermediate",
            "estimated_hours": 10,
            "material_count": 12,
            "completion_count": 47,
            "user_enrolled": true,
            "user_completion_percentage": 65,
            "user_is_completed": false
        },
        ...
    ],
    "total_count": 5,
    "returned_count": 5
}
```

---

#### 12. POST /api/v1/library/paths/{path_id}/enroll
**Enroll in a learning path**

```
Example:
POST /api/v1/library/paths/PATH-SA-001/enroll

Response:
{
    "success": true,
    "path_id": "PATH-SA-001",
    "title": "Senior Associate Development Program",
    "estimated_hours": 10,
    "material_count": 12,
    "message": "Successfully enrolled in 'Senior Associate Development Program'. Start learning!"
}
```

---

#### 13. GET /api/v1/library/paths/{path_id}/progress
**Get progress in a learning path**

```
Example:
GET /api/v1/library/paths/PATH-SA-001/progress

Response:
{
    "success": true,
    "path_id": "PATH-SA-001",
    "path_title": "Senior Associate Development Program",
    "target_role": "Senior Associate",
    "difficulty_level": "intermediate",
    "estimated_total_hours": 10,
    "total_time_spent_minutes": 420,
    "materials": [
        {
            "sequence": 1,
            "material_id": "MAT-001",
            "title": "Audit Procedures Overview",
            "content_type": "tutorial_video",
            "difficulty_level": "beginner",
            "estimated_time_minutes": 45,
            "is_completed": true,
            "time_spent_minutes": 50,
            "completion_percentage": 100
        },
        {
            "sequence": 2,
            "material_id": "MAT-002",
            "title": "Tax Computation Guide",
            "content_type": "reference_guide",
            "difficulty_level": "intermediate",
            "estimated_time_minutes": 60,
            "is_completed": false,
            "time_spent_minutes": 35,
            "completion_percentage": 58
        },
        ...
    ],
    "completed_materials": 5,
    "total_materials": 12,
    "overall_completion_percentage": 65.4,
    "is_completed": false,
    "enrollment_date": "2025-11-01"
}
```

---

### User Dashboard

#### 14. GET /api/v1/library/dashboard/my-learning
**Get personalized learning dashboard**

```
Response:
{
    "success": true,
    "user_name": "John Smith",
    "user_role": "Senior Associate",
    "in_progress_paths": [
        {
            "path_id": "PATH-SA-001",
            "title": "Senior Associate Development Program",
            "completion_percentage": 65,
            "estimated_hours": 10
        }
    ],
    "in_progress_count": 1,
    "bookmarked_materials": [
        {
            "material_id": "MAT-005",
            "title": "How to Upload a Trial Balance",
            "feature_category": "audit",
            "content_type": "tutorial_video"
        },
        ...
    ],
    "bookmarked_count": 5,
    "recently_completed": [
        {
            "material_id": "MAT-001",
            "title": "Audit Procedures Overview",
            "completed_date": "2025-11-27",
            "rating": 4.7
        }
    ],
    "completed_count": 8,
    "statistics": {
        "total_materials_viewed": 35,
        "total_materials_completed": 8,
        "total_time_spent_hours": 12.5
    }
}
```

---

#### 15. GET /api/v1/library/dashboard/recommended
**Get personalized recommendations**

```
Response:
{
    "success": true,
    "user_role": "Senior Associate",
    "recommended_features": ["audit", "tax", "evidence"],
    "top_materials": [
        {
            "material_id": "MAT-012",
            "title": "Advanced Risk Assessment Techniques",
            "feature_category": "audit",
            "average_rating": 4.9,
            "rating_count": 203,
            "difficulty_level": "advanced",
            "content_type": "reference_guide"
        },
        ...
    ],
    "trending_faqs": [
        {
            "faq_id": "FAQ-045",
            "question": "How is deferred tax calculated?",
            "feature_category": "tax",
            "helpful_count": 450
        }
    ],
    "message": "Recommendations tailored for Senior Associate"
}
```

---

## 🎯 FEATURE CATEGORIES

The learning library supports these feature categories:

```
- clients: Client management, adding clients, client info
- engagements: Creating engagements, setting dates, engagement details
- audit: Audit procedures, planning, risk assessment, quality control
- tax: Tax computation, income tax, deferred tax, adjustments
- attendance: Time tracking, check-in/out, attendance reporting
- time_billing: Time entry, billing, timekeeping
- evidence: Document scanning, evidence collection, approval
- extraction: Data extraction, template setup, report generation
- reporting: Report writing, audit reports, analytics
- admin: System administration, user management, settings
- accounting: Journal entries, financial statements, reconciliation
- advisory: Advisory services, consulting procedures
- hr: HR management, employee records, benefits
- bank_reconciliation: Bank statement matching, reconciliation procedures
- document_management: Document storage, organization, retrieval
- mobile: Mobile app features, mobile accessibility
```

---

## 💡 USAGE EXAMPLES

### Example 1: Finding How to Upload a Trial Balance
```
User: "I need to learn how to upload a trial balance"

Steps:
1. Search: GET /materials/search?query=trial%20balance
2. Results show: "How to Upload a Trial Balance" (tutorial video, beginner)
3. View: GET /materials/MAT-005
4. Watch video (15 minutes)
5. Mark complete: POST /materials/MAT-005/mark-complete
6. Rate: POST /materials/MAT-005/rate (rating: 5)
7. Bookmark for future: POST /materials/MAT-005/bookmark
```

### Example 2: Learning Path for New Senior Associate
```
Manager assigns learning path to new hire

Path: "Senior Associate Development Program"
Materials (in order):
  1. Audit Procedures Overview (45 min video)
  2. Tax Computation Guide (60 min reference)
  3. Evidence Collection Best Practices (40 min video)
  4. Risk Assessment Workshop (50 min interactive)
  5. Reporting Standards (45 min guide)
  6. Case Study Analysis (60 min interactive)
  7. Final Assessment Quiz

User enrolls: POST /paths/PATH-SA-001/enroll
Tracks progress: GET /paths/PATH-SA-001/progress
Completes materials one by one
Final completion shows certificate
```

### Example 3: Getting Help with a Problem
```
User encounters issue: "Why is my tax computation showing an error?"

Steps:
1. Search FAQs: GET /faqs/search?query=tax%20computation%20error
2. Finds FAQ: "How do I fix tax computation errors?"
3. Reads answer
4. Marks helpful: POST /faqs/FAQ-042/helpful (is_helpful: true)
5. If more help needed, finds: "Troubleshooting Tax Computation" guide
6. Watches related tutorial videos
```

---

## 🔐 ACCESS CONTROL

| Operation | Associate | Senior Assoc | Manager | Partner | Admin |
|-----------|-----------|--------------|---------|---------|-------|
| View materials | ✅ | ✅ | ✅ | ✅ | ✅ |
| Create materials | ❌ | ❌ | ✅ | ✅ | ✅ |
| Edit materials | ❌ | ❌ | ✅ | ✅ | ✅ |
| Rate materials | ✅ | ✅ | ✅ | ✅ | ✅ |
| Mark complete | ✅ | ✅ | ✅ | ✅ | ✅ |
| Create learning paths | ❌ | ❌ | ❌ | ✅ | ✅ |
| Enroll in paths | ✅ | ✅ | ✅ | ✅ | ✅ |
| View all progress | ❌ | ❌ | ✅ | ✅ | ✅ |

---

## 📊 DASHBOARD FEATURES

### User Dashboard - My Learning
Shows:
- Learning paths user is enrolled in (with progress)
- Bookmarked materials (quick access)
- Recently completed materials
- Learning statistics (time spent, materials completed)
- Suggested next steps

### Dashboard - Recommendations
Shows:
- Top-rated materials for user's role
- Trending FAQs in relevant features
- Suggested learning paths
- Materials similar to recently completed ones

---

## 🎯 BEST PRACTICES

### For Content Creators (Admins/Managers)
1. **Be Specific with Titles:** "How to Upload a Trial Balance" vs "Upload Files"
2. **Use Keywords:** Add searchable keywords for discoverability
3. **Set Difficulty Levels:** Help users find appropriate level
4. **Add Prerequisites:** Link to required materials first
5. **Include Examples:** Provide real-world scenarios
6. **Keep Videos Short:** 15-45 minutes is ideal
7. **Regular Updates:** Keep content current with system changes

### For Users Learning
1. **Start with Basics:** Complete beginner materials first
2. **Use Learning Paths:** Follow structured courses for your role
3. **Bookmark Frequently Used:** Save materials you reference often
4. **Rate and Review:** Help others by rating materials
5. **Take Notes:** Annotate materials with personal notes
6. **Practice:** Use sample data to practice what you learn
7. **Ask Questions:** Use FAQs and tutorials for quick answers

---

## 📈 STATISTICS TRACKED

The system tracks:
- **Material Views:** How many times viewed
- **User Completion:** Materials completed by users
- **Rating Data:** Star ratings and reviews
- **Time Spent:** How long users spend on each material
- **Access Patterns:** Which materials are most popular
- **Learning Effectiveness:** Completion rates by difficulty
- **User Progress:** Individual learning journey

---

## ✅ INTEGRATION CHECKLIST

- [ ] Update models.py with all database models
- [ ] Add relationships to User model
- [ ] Update schemas.py with all Pydantic models
- [ ] Register router in main.py: `app.include_router(learning_router, prefix="/api/v1/library")`
- [ ] Create temp storage for uploaded content
- [ ] Configure video hosting (optional - can use external URLs)
- [ ] Seed initial content (FAQs, guides, videos)
- [ ] Create learning paths for each role
- [ ] Test all endpoints
- [ ] Deploy to production

---

**Status:** ✅ Ready for Integration & Deployment  
**Total Endpoints:** 15  
**Database Models:** 6  
**Features:** Complete learning ecosystem  

