# Learning Library - Quick Reference Guide

**Purpose:** Fast lookup guide for common tasks and endpoints  
**Audience:** Developers, Content Creators, System Administrators  
**Format:** Command-line examples and quick tips  

---

## 🚀 QUICK START

### For Developers
```bash
# 1. Add models to models.py (Step 1 in integration guide)
# 2. Add schemas to schemas.py (Step 2 in integration guide)
# 3. Register router in main.py (Step 3 in integration guide)

# 4. Test endpoints
curl -X GET "http://localhost:8000/api/v1/learning/materials/by-feature/audit" \
  -H "Authorization: Bearer {token}"

# 5. Check documentation
open http://localhost:8000/docs  # Swagger UI
```

### For Content Creators
```bash
# 1. Create a FAQ
curl -X POST "http://localhost:8000/api/v1/learning/faqs/create" \
  -H "Authorization: Bearer {token}" \
  -H "Content-Type: application/json" \
  -d '{
    "question": "How do I add a client?",
    "answer": "To add a client: 1. Navigate to Clients 2. Click Add New...",
    "feature_category": "clients",
    "priority": 5
  }'

# 2. Create a learning material
curl -X POST "http://localhost:8000/api/v1/learning/materials/create" \
  -H "Authorization: Bearer {token}" \
  -H "Content-Type: application/json" \
  -d '{
    "title": "How to Add a Client",
    "description": "Step-by-step guide to adding new clients",
    "content_type": "tutorial_video",
    "feature_category": "clients",
    "difficulty_level": "beginner",
    "language": "english",
    "content_url": "https://example.com/video.mp4",
    "video_duration_minutes": 15,
    "keywords": "client, add, create, setup"
  }'

# 3. Verify content created
curl -X GET "http://localhost:8000/api/v1/learning/materials/by-feature/clients" \
  -H "Authorization: Bearer {token}"
```

### For End Users
```bash
# 1. View dashboard
curl -X GET "http://localhost:8000/api/v1/learning/dashboard/my-learning" \
  -H "Authorization: Bearer {token}"

# 2. Search for help
curl -X GET "http://localhost:8000/api/v1/learning/faqs/search?query=trial%20balance" \
  -H "Authorization: Bearer {token}"

# 3. View learning path
curl -X GET "http://localhost:8000/api/v1/learning/paths/for-role/Senior%20Associate" \
  -H "Authorization: Bearer {token}"

# 4. Enroll in path
curl -X POST "http://localhost:8000/api/v1/learning/paths/PATH-SA-001/enroll" \
  -H "Authorization: Bearer {token}"

# 5. Mark material as complete
curl -X POST "http://localhost:8000/api/v1/learning/materials/MAT-001/mark-complete" \
  -H "Authorization: Bearer {token}"
```

---

## 📚 API ENDPOINTS QUICK REFERENCE

### Learning Materials (7 endpoints)

| Method | Endpoint | Purpose | Role Required |
|--------|----------|---------|---------------|
| POST | `/materials/create` | Create new material | Admin, Manager, Partner |
| GET | `/materials/by-feature/{feature}` | Get materials for feature | All |
| GET | `/materials/search` | Search materials | All |
| GET | `/materials/{material_id}` | Get material details | All |
| POST | `/materials/{material_id}/rate` | Rate material | All |
| POST | `/materials/{material_id}/mark-complete` | Mark complete | All |
| POST | `/materials/{material_id}/bookmark` | Bookmark material | All |

### FAQs (3 endpoints)

| Method | Endpoint | Purpose | Role Required |
|--------|----------|---------|---------------|
| GET | `/faqs/by-feature/{feature}` | Get FAQs for feature | All |
| GET | `/faqs/search` | Search FAQs | All |
| POST | `/faqs/{faq_id}/helpful` | Mark helpful/unhelpful | All |

### Learning Paths (3 endpoints)

| Method | Endpoint | Purpose | Role Required |
|--------|----------|---------|---------------|
| GET | `/paths/for-role/{role}` | Get paths for role | All |
| POST | `/paths/{path_id}/enroll` | Enroll in path | All |
| GET | `/paths/{path_id}/progress` | Get path progress | All |

### Dashboard (2 endpoints)

| Method | Endpoint | Purpose | Role Required |
|--------|----------|---------|---------------|
| GET | `/dashboard/my-learning` | My learning dashboard | All |
| GET | `/dashboard/recommended` | Recommendations | All |

---

## 🔧 COMMON TASKS

### Task 1: Create a Tutorial Video

**Steps:**
```bash
# 1. Film and upload video to hosting service (or CDN)
# 2. Create material record

curl -X POST "http://localhost:8000/api/v1/learning/materials/create" \
  -H "Authorization: Bearer {admin_token}" \
  -H "Content-Type: application/json" \
  -d '{
    "title": "How to Upload a Trial Balance",
    "description": "Step-by-step tutorial for uploading trial balance files",
    "content_type": "tutorial_video",
    "feature_category": "audit",
    "difficulty_level": "beginner",
    "language": "english",
    "content_url": "https://cdn.example.com/videos/upload-tb.mp4",
    "video_duration_minutes": 15,
    "keywords": "trial balance, upload, audit, file, import"
  }'

# 3. Response includes material_id: MAT-XXXX-XXXX
# 4. Use this ID to reference material in learning paths
```

### Task 2: Create a Learning Path for Senior Associates

**Steps:**
```bash
# 1. Gather list of material IDs to sequence
# Materials for Senior Associate path:
# - MAT-AUDIT-001 (Risk Assessment)
# - MAT-TAX-001 (Tax Computation)
# - MAT-EVIDENCE-001 (Evidence Collection)
# - MAT-AUDIT-002 (Quality Control)

# 2. Insert path directly into database (via SQL or admin tool)

INSERT INTO learning_paths (
  path_id,
  title,
  description,
  target_role,
  difficulty_level,
  estimated_hours,
  material_sequence,
  is_active
) VALUES (
  'PATH-SENIOR-001',
  'Senior Associate Development Program',
  'Complete training for senior associates at IFS Celeritas',
  'Senior Associate',
  'intermediate',
  10.0,
  '["MAT-AUDIT-001", "MAT-TAX-001", "MAT-EVIDENCE-001", "MAT-AUDIT-002"]',
  TRUE
);

# 3. Verify path creation
curl -X GET "http://localhost:8000/api/v1/learning/paths/for-role/Senior%20Associate" \
  -H "Authorization: Bearer {token}"
```

### Task 3: Find Answer to User Question

**Steps:**
```bash
# User asks: "How do I upload a trial balance?"

# 1. Search FAQs
curl -X GET "http://localhost:8000/api/v1/learning/faqs/search?query=trial%20balance" \
  -H "Authorization: Bearer {token}"

# 2. Or search learning materials
curl -X GET "http://localhost:8000/api/v1/learning/materials/search?query=trial%20balance" \
  -H "Authorization: Bearer {token}"

# 3. Return relevant FAQ or material link to user
# FAQ-001: "How do I upload a trial balance?"
# MAT-001: "How to Upload a Trial Balance" (15 min video)
```

### Task 4: Track User Learning Progress

**Steps:**
```bash
# Get user's learning dashboard
curl -X GET "http://localhost:8000/api/v1/learning/dashboard/my-learning" \
  -H "Authorization: Bearer {user_token}"

# Response shows:
{
  "in_progress_paths": [
    {
      "path_id": "PATH-SA-001",
      "title": "Senior Associate Development Program",
      "completion_percentage": 65,
      "estimated_hours": 10
    }
  ],
  "bookmarked_materials": [...],
  "recently_completed": [...],
  "statistics": {
    "total_materials_viewed": 35,
    "total_materials_completed": 8,
    "total_time_spent_hours": 12.5
  }
}
```

### Task 5: Get Recommendations for New User

**Steps:**
```bash
# New Associate user wants to know what to learn

curl -X GET "http://localhost:8000/api/v1/learning/dashboard/recommended" \
  -H "Authorization: Bearer {new_user_token}"

# Response recommends:
# - Top-rated materials for Associate role
# - Suggested learning path: "New Employee Onboarding"
# - Key materials to start with
```

---

## 🎓 FEATURE CATEGORIES (Quick List)

```
1. clients           → How to add/manage clients
2. engagements      → How to create/manage engagements
3. audit            → Audit procedures and standards
4. tax              → Tax computation and compliance
5. attendance       → Time tracking and attendance
6. time_billing     → Time entry and billing
7. evidence         → Document collection
8. extraction       → Data extraction and export
9. reporting        → Report generation
10. admin           → System administration
11. accounting      → GL and financial statements
12. advisory        → Advisory services
13. hr              → Human resources
14. bank_reconciliation → Bank reconciliation
15. document_management → File storage and org
16. mobile          → Mobile app features
```

---

## 🔍 SEARCH EXAMPLES

### Find all audit-related materials
```bash
curl -X GET "http://localhost:8000/api/v1/learning/materials/by-feature/audit" \
  -H "Authorization: Bearer {token}"
```

### Find beginner-friendly tax materials
```bash
curl -X GET "http://localhost:8000/api/v1/learning/materials/by-feature/tax?difficulty=beginner" \
  -H "Authorization: Bearer {token}"
```

### Search for "time entry" in all content
```bash
curl -X GET "http://localhost:8000/api/v1/learning/materials/search?query=time%20entry" \
  -H "Authorization: Bearer {token}"
```

### Find video tutorials on clients
```bash
curl -X GET "http://localhost:8000/api/v1/learning/materials/by-feature/clients?content_type=tutorial_video" \
  -H "Authorization: Bearer {token}"
```

### Get trending FAQs for audit
```bash
curl -X GET "http://localhost:8000/api/v1/learning/faqs/by-feature/audit" \
  -H "Authorization: Bearer {token}"
```

---

## 📊 USAGE STATISTICS

### Check Material Performance
```bash
# Get details including ratings and views
curl -X GET "http://localhost:8000/api/v1/learning/materials/MAT-001" \
  -H "Authorization: Bearer {token}"

# Response includes:
{
  "material_id": "MAT-001",
  "title": "How to Upload a Trial Balance",
  "view_count": 1250,
  "average_rating": 4.8,
  "rating_count": 95,
  "user_progress": {
    "viewed": true,
    "completion_percentage": 100,
    "is_bookmarked": true,
    "time_spent_minutes": 15
  }
}
```

### Rate a Material
```bash
curl -X POST "http://localhost:8000/api/v1/learning/materials/MAT-001/rate" \
  -H "Authorization: Bearer {token}" \
  -H "Content-Type: application/json" \
  -d '{
    "rating": 5,
    "review_text": "Very helpful! Clear instructions.",
    "is_helpful": true
  }'

# Response:
{
  "success": true,
  "material_id": "MAT-001",
  "your_rating": 5,
  "average_rating": 4.82,
  "rating_count": 96
}
```

---

## 🔐 ROLE-BASED ACCESS QUICK REFERENCE

### Who Can Create Content?
```
✅ Admin
✅ Partner
✅ Manager
❌ Senior Associate
❌ Associate
❌ Support Staff
```

### Who Can View Content?
```
✅ Admin
✅ Partner
✅ Manager
✅ Senior Associate
✅ Associate
✅ Support Staff (limited)
```

### Who Can Rate & Review?
```
✅ All roles
```

### Who Can Enroll in Paths?
```
✅ All roles
```

---

## 🐛 TROUBLESHOOTING

### Issue: "Material not found"
```bash
# Check if material exists
curl -X GET "http://localhost:8000/api/v1/learning/materials/by-feature/audit" \
  -H "Authorization: Bearer {token}"

# Verify material_id is correct
# Format should be: MAT-XXXX-XXXX
```

### Issue: "Search returns no results"
```bash
# Verify content exists in database
SELECT COUNT(*) FROM learning_materials WHERE keywords LIKE '%trial%';

# Try broader search
curl -X GET "http://localhost:8000/api/v1/learning/materials/search?query=upload" \
  -H "Authorization: Bearer {token}"
```

### Issue: "Cannot enroll in learning path"
```bash
# Verify path exists
SELECT * FROM learning_paths WHERE path_id = 'PATH-SA-001';

# Verify material_sequence is valid JSON
curl -X GET "http://localhost:8000/api/v1/learning/paths/for-role/Senior%20Associate" \
  -H "Authorization: Bearer {token}"
```

### Issue: "Permission denied - cannot create material"
```bash
# Verify user role
# Only Admin, Manager, Partner can create

# Check authorization header
curl -I -X POST "http://localhost:8000/api/v1/learning/materials/create" \
  -H "Authorization: Bearer {token}"

# Should return 200 if authorized, 403 if not
```

### Issue: "Learning progress not tracking"
```bash
# Verify user is marking materials complete
curl -X POST "http://localhost:8000/api/v1/learning/materials/MAT-001/mark-complete" \
  -H "Authorization: Bearer {token}"

# Check dashboard
curl -X GET "http://localhost:8000/api/v1/learning/dashboard/my-learning" \
  -H "Authorization: Bearer {token}"
```

---

## 📱 MOBILE ACCESS

### Learning Library on Mobile
```
1. Open app
2. Navigate to: Menu > Learning Library
3. Or: Dashboard > Learning section
4. Search for materials
5. Enroll in learning paths
6. Track progress

Features available on mobile:
✅ View learning materials
✅ Search and filter
✅ Watch tutorial videos
✅ Rate materials
✅ Track progress
✅ View learning paths
✅ Read FAQs
```

---

## 🎯 RECOMMENDED WORKFLOWS

### Workflow 1: New Employee First Day
```
1. Login to system
2. Go to Learning Library
3. Enroll in "New Employee Onboarding" path
4. Complete materials in order:
   - System Overview (15 min video)
   - Navigation Tutorial (20 min video)
   - Quick Start Guide (15 min)
   - Role-specific materials
5. Complete first real task
6. Continue with next materials as needed
```

### Workflow 2: Senior Associate Needs Help
```
1. Encounters issue: "How do I change an engagement date?"
2. Option A - Search FAQ:
   - Click Learning Library
   - Search: "engagement date"
   - Find FAQ answer
3. Option B - View Tutorial:
   - Go to Learning Library
   - Browse: Engagements category
   - View related tutorials
4. Still need help? Email support
```

### Workflow 3: Manager Reviews Team Learning
```
1. As manager, access admin panel
2. View team learning progress
3. See which team members completed onboarding
4. Identify materials needing improvement (low ratings)
5. Assign specific materials to team members
6. Monitor completion rates
7. Update content based on feedback
```

---

## 📞 QUICK SUPPORT CONTACTS

**For Technical Issues:**
- Email: tech-support@ifsceleritas.com
- Phone: +1-555-LEARNING

**For Content Questions:**
- Email: content@ifsceleritas.com
- Slack: #learning-library-support

**For System Administration:**
- Email: admin@ifsceleritas.com
- Phone: +1-555-ADMIN

---

## 📚 DOCUMENTATION QUICK LINKS

| Document | Purpose |
|----------|---------|
| LEARNING_LIBRARY_DOCUMENTATION.md | Complete feature documentation |
| LEARNING_LIBRARY_INTEGRATION_GUIDE.md | Implementation instructions |
| LEARNING_LIBRARY_SAMPLE_CONTENT.md | Content examples and templates |
| LEARNING_LIBRARY_IMPLEMENTATION_ROADMAP.md | Deployment timeline and checklist |

---

## ⚡ PERFORMANCE TIPS

### For Fast Search
```bash
# Use specific keywords
curl -X GET "http://localhost:8000/api/v1/learning/materials/search?query=trial%20balance%20upload" \
  -H "Authorization: Bearer {token}"

# Filter by category for narrower results
curl -X GET "http://localhost:8000/api/v1/learning/materials/by-feature/audit?difficulty=beginner" \
  -H "Authorization: Bearer {token}"
```

### For Better Recommendations
```bash
# Complete more materials to get better recommendations
# System learns from:
- Materials viewed
- Completion percentage
- Ratings you give
- Learning paths enrolled in
- Time spent learning
```

### For Faster Path Completion
```bash
# Start with shorter materials first
# Filter by difficulty level (beginner → intermediate → advanced)
# Use bookmarks for quick access to frequently needed materials
```

---

**Version:** 1.0  
**Last Updated:** 2025-11-27  
**Status:** ✅ Ready for Use  

