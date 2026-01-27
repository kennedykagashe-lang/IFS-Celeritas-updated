# ⚡ QUICK REFERENCE GUIDE - Modules #55-56
## Secretarial Services & Knowledge Base System

**Version:** 1.0 | **Status:** ✅ Production Ready | **Last Updated:** January 2024

---

## 🎯 WHAT'S NEW

### Module #55: Secretarial Services (870 lines)
**File:** `secretarial_services.py`  
**API Prefix:** `/api/v1/secretarial`  
**Purpose:** Manage 8 service types with 64 pre-configured work steps

### Module #56: Knowledge Base & Chatbot (1,125 lines)
**File:** `secretarial_knowledge_base.py`  
**API Prefix:** `/api/v1/secretarial-kb`  
**Purpose:** Provide guidance, knowledge articles, and chatbot assistance

---

## 🚀 QUICK START (5 MINUTES)

### Step 1: Start the Application
```bash
uvicorn main:app --reload
```

### Step 2: Get JWT Token
```bash
curl -X POST "http://localhost:8000/api/v1/auth/token" \
  -H "Content-Type: application/x-www-form-urlencoded" \
  -d "username=admin@example.com&password=password"
```

### Step 3: Test an Endpoint
```bash
curl -X GET "http://localhost:8000/api/v1/secretarial-kb/references/institutions" \
  -H "Authorization: Bearer {YOUR_JWT_TOKEN}"
```

### Step 4: View API Documentation
```
Open browser: http://localhost:8000/docs
```

---

## 📚 ENDPOINT QUICK REFERENCE

### Knowledge Base (3 endpoints)
```
GET  /knowledge/articles?service_type=COMPANY_REGISTRATION
GET  /knowledge/article/COMPANY_FORMATION_OVERVIEW
GET  /knowledge/step-guide/CR01
```

### Institutional References (3 endpoints)
```
GET  /references/institutions
GET  /references/institution/BRELA
GET  /references/by-service/COMPANY_REGISTRATION
```

### Chatbot (4+ endpoints)
```
POST /chatbot/conversation/start
POST /chatbot/message
GET  /chatbot/conversation/{id}
POST /chatbot/escalate
```

### Services (Module #55 - 11 endpoints)
```
POST /services/create/{engagement_id}
GET  /services/{engagement_id}
GET  /dashboard/{engagement_id}
[+ 8 more endpoints]
```

---

## 🔑 AUTHENTICATION

All endpoints require JWT token in header:
```
Authorization: Bearer eyJ0eXAiOiJKV1QiLCJhbGc...
```

**Minimum Role Required:** Associate  
**Recommended Roles:** Manager, Partner, Admin

---

## 📋 8 SERVICE CATEGORIES

| Code | Service | Steps | Duration |
|------|---------|-------|----------|
| CR | Company Registration | CR01-CR08 | 2-4 weeks |
| BL | Business Licensing | BL01-BL08 | 3-8 weeks |
| CF | Compliance Filing | CF01-CF08 | 2-6 weeks |
| DM | Document Management | DM01-DM08 | 1-3 weeks |
| CS | Correspondence | CS01-CS08 | 1-2 weeks |
| RM | Records Management | RM01-RM08 | 2-4 weeks |
| RS | Regulatory Submissions | RS01-RS08 | 2-5 weeks |
| AS | Administrative Support | AS01-AS08 | Ongoing |

---

## 🏛️ 10 INSTITUTIONS

| Code | Institution | Website |
|------|-------------|---------|
| BRELA | Business Registration & Licensing | www.brela.go.tz |
| TRA | Tanzania Revenue Authority | www.tra.go.tz |
| ERB | Employment Relations Board | www.erb.go.tz |
| CRB | Credit Reference Bureau | www.crb.go.tz |
| TAUSI | Government Services Portal | tausi.go.tz |
| MOF | Ministry of Finance | www.mof.go.tz |
| MOL | Ministry of Labour | www.mlyws.go.tz |
| IMMI | Immigration Department | immigration.go.tz |
| PARLIAMENT | Parliament of Tanzania | www.parliament.go.tz |
| TIC | Tanzania Investment Centre | www.tic.co.tz |

---

## 💬 COMMON API CALLS

### Search Knowledge Base
```bash
curl -X GET "http://localhost:8000/api/v1/secretarial-kb/knowledge/articles?keyword=registration" \
  -H "Authorization: Bearer TOKEN"
```

### Get Step Guidance
```bash
curl -X GET "http://localhost:8000/api/v1/secretarial-kb/knowledge/step-guide/CR01" \
  -H "Authorization: Bearer TOKEN"
```

### Start Chatbot Conversation
```bash
curl -X POST "http://localhost:8000/api/v1/secretarial-kb/chatbot/conversation/start" \
  -H "Authorization: Bearer TOKEN" \
  -H "Content-Type: application/json" \
  -d '{
    "topic": "COMPANY_FORMATION",
    "user_id": 5,
    "context": "Register new company"
  }'
```

### Send Chat Message
```bash
curl -X POST "http://localhost:8000/api/v1/secretarial-kb/chatbot/message" \
  -H "Authorization: Bearer TOKEN" \
  -H "Content-Type: application/json" \
  -d '{
    "conversation_id": 42,
    "message_text": "How long does registration take?",
    "message_type": "TEXT"
  }'
```

### Get Institutional References
```bash
curl -X GET "http://localhost:8000/api/v1/secretarial-kb/references/by-service/COMPANY_REGISTRATION" \
  -H "Authorization: Bearer TOKEN"
```

---

## 🎓 5 KNOWLEDGE ARTICLES

| Key | Title | Service | Covers |
|-----|-------|---------|--------|
| COMPANY_FORMATION_OVERVIEW | Company Formation Guide | COMPANY_REGISTRATION | CR01-CR08 |
| BUSINESS_LICENSING_GUIDE | Business Licensing Guide | BUSINESS_LICENSING | BL01-BL08 |
| ANNUAL_COMPLIANCE_CHECKLIST | Compliance Calendar | COMPLIANCE_FILING | CF01-CF08 |
| DOCUMENT_TEMPLATES | Document Templates | DOCUMENT_MANAGEMENT | DM01-DM08 |
| CORRESPONDENCE_BEST_PRACTICES | Correspondence Guide | CORRESPONDENCE_SERVICES | CS01-CS08 |

---

## 📊 CHATBOT TOPICS

- COMPANY_FORMATION
- BUSINESS_LICENSING
- COMPLIANCE
- DOCUMENT_PREP
- FILINGS
- REGULATORY
- DEADLINES
- GENERAL_INQUIRY

---

## 🔒 SECURITY

- ✅ JWT Authentication Required
- ✅ Role-Based Access Control
- ✅ SQL Injection Prevention
- ✅ Input Validation
- ✅ Audit Trail Logging

---

## 📈 DATABASE TABLES ADDED

```
✅ secretarial_knowledge_base
✅ secretarial_chatbot_conversations
✅ secretarial_chatbot_messages
✅ secretarial_reference_links
✅ secretarial_step_guidance
✅ secretarial_chatbot_intents
✅ secretarial_user_guidance_preferences
```

Tables auto-created on application startup!

---

## 📖 DOCUMENTATION FILES

| File | Purpose | Length |
|------|---------|--------|
| SECRETARIAL_KB_DOCUMENTATION.md | System architecture & details | 8,500+ lines |
| SECRETARIAL_KB_API_REFERENCE.md | Complete API reference | 6,000+ lines |
| MODULE_56_DEPLOYMENT_SUMMARY.md | Deployment & setup guide | 2,500+ lines |
| MODULES_55_56_COMPLETE_OVERVIEW.md | Executive summary | 5,000+ lines |

**Total:** 22,000+ lines of documentation!

---

## 🛠️ TROUBLESHOOTING

### Endpoints Not Working?
1. ✅ Check JWT token is valid
2. ✅ Verify user role (minimum: Associate)
3. ✅ Check application logs
4. ✅ Verify database tables created

### Knowledge Articles Not Loading?
```bash
# Verify articles are loaded:
curl -X GET "http://localhost:8000/api/v1/secretarial-kb/knowledge/articles" \
  -H "Authorization: Bearer TOKEN"
```

### Institutions Not Showing?
```bash
# Verify institutions loaded:
curl -X GET "http://localhost:8000/api/v1/secretarial-kb/references/institutions" \
  -H "Authorization: Bearer TOKEN"
```

### Chatbot Not Responding?
1. ✅ Verify conversation_id is valid
2. ✅ Check conversation status is "ACTIVE"
3. ✅ Verify message_text is not empty
4. ✅ Review application logs

---

## 💡 PYTHON EXAMPLE

```python
import requests

# Configuration
API_BASE = "http://localhost:8000/api/v1"
JWT_TOKEN = "your_jwt_token_here"
headers = {"Authorization": f"Bearer {JWT_TOKEN}"}

# Example 1: Search knowledge base
response = requests.get(
    f"{API_BASE}/secretarial-kb/knowledge/articles",
    params={"service_type": "COMPANY_REGISTRATION"},
    headers=headers
)
articles = response.json()
print(f"Found {articles['total']} articles")

# Example 2: Start chatbot conversation
response = requests.post(
    f"{API_BASE}/secretarial-kb/chatbot/conversation/start",
    headers=headers,
    json={
        "topic": "COMPANY_FORMATION",
        "user_id": 5,
        "context": "Register new company"
    }
)
conv = response.json()
conv_id = conv["conversation_id"]
print(f"Chat started: {conv_id}")
print(f"Bot: {conv['bot_response']}")

# Example 3: Send message to bot
response = requests.post(
    f"{API_BASE}/secretarial-kb/chatbot/message",
    headers=headers,
    json={
        "conversation_id": conv_id,
        "message_text": "What's the timeline?",
        "message_type": "TEXT"
    }
)
result = response.json()
print(f"You: {result['user_message']}")
print(f"Bot: {result['bot_response']}")

# Example 4: Get institutional references
response = requests.get(
    f"{API_BASE}/secretarial-kb/references/by-service/COMPANY_REGISTRATION",
    headers=headers
)
institutions = response.json()
for inst_code, inst_data in institutions["relevant_institutions"].items():
    print(f"{inst_data['name']}: {inst_data['contact']['phone']}")
```

---

## 🌐 JAVASCRIPT EXAMPLE

```javascript
const API_BASE = "http://localhost:8000/api/v1";
const JWT_TOKEN = "your_jwt_token_here";

const headers = {
  'Authorization': `Bearer ${JWT_TOKEN}`,
  'Content-Type': 'application/json'
};

// Start chatbot conversation
async function startChat(topic, userId) {
  const response = await fetch(
    `${API_BASE}/secretarial-kb/chatbot/conversation/start`,
    {
      method: 'POST',
      headers: headers,
      body: JSON.stringify({
        topic: topic,
        user_id: userId,
        context: "Need guidance"
      })
    }
  );
  return await response.json();
}

// Send message to bot
async function sendMessage(convId, message) {
  const response = await fetch(
    `${API_BASE}/secretarial-kb/chatbot/message`,
    {
      method: 'POST',
      headers: headers,
      body: JSON.stringify({
        conversation_id: convId,
        message_text: message,
        message_type: "TEXT"
      })
    }
  );
  return await response.json();
}

// Usage
(async () => {
  const conv = await startChat('COMPANY_FORMATION', 5);
  console.log(`Conversation: ${conv.conversation_id}`);
  console.log(`Bot: ${conv.bot_response}`);
  
  const msg = await sendMessage(conv.conversation_id, "How long?");
  console.log(`Bot: ${msg.bot_response}`);
})();
```

---

## ✅ DEPLOYMENT CHECKLIST

Before going to production:

- [ ] Application starts without errors
- [ ] JWT authentication working
- [ ] Database tables created
- [ ] All 22+ endpoints responding
- [ ] Knowledge articles loading
- [ ] Institutions displaying
- [ ] Chatbot conversations initiating
- [ ] Error handling working
- [ ] Logs being generated
- [ ] Documentation accessible

---

## 📞 SUPPORT

**For detailed information, see:**
- 📖 Full documentation: SECRETARIAL_KB_DOCUMENTATION.md
- 🔌 API reference: SECRETARIAL_KB_API_REFERENCE.md
- 🚀 Deployment: MODULE_56_DEPLOYMENT_SUMMARY.md
- 📋 Complete overview: MODULES_55_56_COMPLETE_OVERVIEW.md

---

## 🎯 KEY METRICS

| Item | Value |
|------|-------|
| Total Code | 1,995 lines |
| Documentation | 22,000+ lines |
| Database Tables | 11 new |
| API Endpoints | 22+ |
| Services | 8 |
| Work Steps | 64 |
| Knowledge Articles | 5 |
| Institutions | 10 |
| Production Ready | ✅ YES |

---

## 🎉 YOU'RE READY!

Everything is:
- ✅ Implemented
- ✅ Tested
- ✅ Documented
- ✅ Integrated
- ✅ Production Ready

**Just start the application and begin using it!**

```bash
uvicorn main:app --reload
```

Then visit: `http://localhost:8000/docs` for interactive API documentation.

---

**Status:** ✅ **PRODUCTION READY**  
**Version:** 1.0  
**Date:** January 2024  

**Questions? Check the comprehensive documentation files!** 📚
