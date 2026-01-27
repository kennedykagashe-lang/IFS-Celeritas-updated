# Secretarial Knowledge Base & Chatbot - API Reference Guide
## Complete Endpoint Documentation with Examples

**Version:** 1.0  
**Module:** #56  
**Base URL:** `/api/v1/secretarial-kb`  
**Authentication:** JWT Bearer Token (Required)  
**Last Updated:** 2024

---

## QUICK START

### Authentication
All requests require a valid JWT token in the Authorization header:
```
Authorization: Bearer {JWT_TOKEN}
```

### Minimal Permissions
- **Minimum Role:** Associate
- **Recommended Roles:** Manager, Partner, Admin
- **Admin-Only:** Article creation, preferences management (future)

---

## ENDPOINTS SUMMARY

| Method | Endpoint | Purpose | Parameters |
|--------|----------|---------|-----------|
| **GET** | `/knowledge/articles` | Search knowledge articles | service_type, content_type, keyword |
| **GET** | `/knowledge/article/{key}` | Get full article | article_key |
| **GET** | `/knowledge/step-guide/{code}` | Get step guidance | step_code |
| **GET** | `/references/institutions` | List all institutions | None |
| **GET** | `/references/institution/{code}` | Get institution details | institution_code |
| **GET** | `/references/by-service/{type}` | Get service references | service_type |
| **POST** | `/chatbot/conversation/start` | Start new chat | topic, user_id, context |
| **POST** | `/chatbot/message` | Send message | conversation_id, message_text, type |
| **GET** | `/chatbot/conversation/{id}` | Get chat history | conversation_id |
| **POST** | `/chatbot/escalate` | Escalate to human | conversation_id, reason |

---

## DETAILED ENDPOINT REFERENCE

### 1️⃣ KNOWLEDGE BASE ENDPOINTS

---

#### **GET /knowledge/articles** - Search Knowledge Base
Retrieve and filter knowledge base articles.

**Purpose:** Find relevant knowledge articles for a specific service or topic

**Request:**
```http
GET /api/v1/secretarial-kb/knowledge/articles?service_type=COMPANY_REGISTRATION&content_type=STEP_GUIDE HTTP/1.1
Host: api.ifsceleritas.com
Authorization: Bearer eyJ0eXAiOiJKV1QiLCJhbGc...
```

**Query Parameters:**
| Parameter | Type | Required | Example | Description |
|-----------|------|----------|---------|-------------|
| `service_type` | string | No | COMPANY_REGISTRATION | Filter by service (see Service Types) |
| `content_type` | string | No | STEP_GUIDE | Filter by content type (see Content Types) |
| `keyword` | string | No | "name reservation" | Text search in title/content |

**Service Types:**
- COMPANY_REGISTRATION
- BUSINESS_LICENSING
- COMPLIANCE_FILING
- DOCUMENT_MANAGEMENT
- CORRESPONDENCE_SERVICES
- RECORDS_MANAGEMENT
- REGULATORY_SUBMISSIONS
- ADMINISTRATIVE_SUPPORT

**Content Types:**
- STEP_GUIDE (Detailed instructions)
- PROCESS_OVERVIEW (High-level overview)
- FAQ (Frequently asked questions)
- CHECKLIST (Task checklist)
- TEMPLATE (Document template)
- TROUBLESHOOTING (Problem solving)

**Response (200 OK):**
```json
{
  "total": 2,
  "articles": [
    {
      "key": "COMPANY_FORMATION_OVERVIEW",
      "title": "Company Formation & Registration - Complete Guide",
      "category": "PROCESS_OVERVIEW",
      "service_type": "COMPANY_REGISTRATION",
      "preview": "## Company Formation in Tanzania - Step by Step\n\n### Phase 1: Name Reservation (Week 1)\n**What You Need to Do:**\n1. Choose your company name (must be unique)\n2. Check availability on BRELA portal\n3. Apply for name reservation at BRELA..."
    },
    {
      "key": "BUSINESS_LICENSING_GUIDE",
      "title": "Business Licensing & Permits - Complete Guide",
      "category": "STEP_GUIDE",
      "service_type": "BUSINESS_LICENSING",
      "preview": "## Business Licensing in Tanzania\n\n### Types of Licenses\n\n**1. Business License (General)**\n- Required for all business entities..."
    }
  ]
}
```

**Error Responses:**
```json
{
  "detail": "Invalid service_type. Must be one of: COMPANY_REGISTRATION, BUSINESS_LICENSING..."
}
```

**cURL Example:**
```bash
curl -X GET "http://localhost:8000/api/v1/secretarial-kb/knowledge/articles?service_type=COMPANY_REGISTRATION" \
  -H "Authorization: Bearer YOUR_JWT_TOKEN" \
  -H "Accept: application/json"
```

**Python Example:**
```python
import requests

headers = {"Authorization": f"Bearer {jwt_token}"}
params = {
    "service_type": "COMPANY_REGISTRATION",
    "content_type": "PROCESS_OVERVIEW"
}

response = requests.get(
    "http://api.ifsceleritas.com/api/v1/secretarial-kb/knowledge/articles",
    headers=headers,
    params=params
)

articles = response.json()
for article in articles["articles"]:
    print(f"{article['title']} - {article['category']}")
```

---

#### **GET /knowledge/article/{article_key}** - Get Full Article
Retrieve the complete content of a knowledge article.

**Purpose:** Read full article with all details, sections, and references

**Request:**
```http
GET /api/v1/secretarial-kb/knowledge/article/COMPANY_FORMATION_OVERVIEW HTTP/1.1
Host: api.ifsceleritas.com
Authorization: Bearer eyJ0eXAiOiJKV1QiLCJhbGc...
```

**Path Parameters:**
| Parameter | Type | Required | Example |
|-----------|------|----------|---------|
| `article_key` | string | Yes | COMPANY_FORMATION_OVERVIEW |

**Available Article Keys:**
- COMPANY_FORMATION_OVERVIEW
- BUSINESS_LICENSING_GUIDE
- ANNUAL_COMPLIANCE_CHECKLIST
- DOCUMENT_TEMPLATES
- CORRESPONDENCE_BEST_PRACTICES

**Response (200 OK):**
```json
{
  "key": "COMPANY_FORMATION_OVERVIEW",
  "title": "Company Formation & Registration - Complete Guide",
  "category": "PROCESS_OVERVIEW",
  "service_type": "COMPANY_REGISTRATION",
  "content": "## Company Formation in Tanzania - Step by Step\n\n### Phase 1: Name Reservation (Week 1)\n**What You Need to Do:**\n1. Choose your company name (must be unique)\n2. Check availability on BRELA portal...\n\n### Phase 2: Preparation...",
  "step_codes": [
    "CR01",
    "CR02",
    "CR03",
    "CR04",
    "CR05",
    "CR06",
    "CR07",
    "CR08"
  ],
  "related_institutions": [
    "BRELA",
    "TRA",
    "PARLIAMENT"
  ]
}
```

**Error Responses:**
```json
{
  "detail": "Article not found"
}
```

**Status Codes:**
- `200` - Article found and returned
- `404` - Article key not found

**cURL Example:**
```bash
curl -X GET "http://localhost:8000/api/v1/secretarial-kb/knowledge/article/COMPANY_FORMATION_OVERVIEW" \
  -H "Authorization: Bearer YOUR_JWT_TOKEN"
```

**JavaScript/Node.js Example:**
```javascript
const axios = require('axios');

const getArticle = async (articleKey) => {
  try {
    const response = await axios.get(
      `http://api.ifsceleritas.com/api/v1/secretarial-kb/knowledge/article/${articleKey}`,
      {
        headers: {
          'Authorization': `Bearer ${jwtToken}`
        }
      }
    );
    console.log(response.data.content);
  } catch (error) {
    console.error('Failed to fetch article:', error.response.data);
  }
};

getArticle('COMPANY_FORMATION_OVERVIEW');
```

---

#### **GET /knowledge/step-guide/{step_code}** - Get Step Guidance
Get detailed guidance for a specific work step.

**Purpose:** Find guidance related to a specific secretarial work step (CR01, BL02, etc.)

**Request:**
```http
GET /api/v1/secretarial-kb/knowledge/step-guide/CR01 HTTP/1.1
Host: api.ifsceleritas.com
Authorization: Bearer eyJ0eXAiOiJKV1QiLCJhbGc...
```

**Path Parameters:**
| Parameter | Type | Required | Example | Pattern |
|-----------|------|----------|---------|---------|
| `step_code` | string | Yes | CR01 | [A-Z]{2}\d{2} |

**Valid Step Codes:**
- Company Registration: CR01-CR08
- Business Licensing: BL01-BL08
- Compliance Filing: CF01-CF08
- Document Management: DM01-DM08
- Correspondence Services: CS01-CS08
- Records Management: RM01-RM08
- Regulatory Submissions: RS01-RS08
- Administrative Support: AS01-AS08

**Response (200 OK):**
```json
{
  "step_code": "CR01",
  "guidance": [
    {
      "title": "Company Formation & Registration - Complete Guide",
      "content": "## Phase 1: Name Reservation (Week 1)\n\n**What You Need to Do:**\n1. Choose your company name (must be unique)...",
      "category": "PROCESS_OVERVIEW"
    }
  ],
  "message": "Found 1 guidance document(s)"
}
```

**Error Responses:**
```json
{
  "detail": "No guidance found for this step"
}
```

**cURL Example:**
```bash
curl -X GET "http://localhost:8000/api/v1/secretarial-kb/knowledge/step-guide/BL03" \
  -H "Authorization: Bearer YOUR_JWT_TOKEN"
```

**REST Client (VS Code) Example:**
```http
@api = http://localhost:8000/api/v1
@token = YOUR_JWT_TOKEN

### Get step guidance
GET {{api}}/secretarial-kb/knowledge/step-guide/CR01
Authorization: Bearer {{token}}
```

---

### 2️⃣ INSTITUTIONAL REFERENCE ENDPOINTS

---

#### **GET /references/institutions** - List All Institutions
Get all government institutional references.

**Purpose:** Retrieve complete list of all integrated government agencies with contact info

**Request:**
```http
GET /api/v1/secretarial-kb/references/institutions HTTP/1.1
Host: api.ifsceleritas.com
Authorization: Bearer eyJ0eXAiOiJKV1QiLCJhbGc...
```

**No Parameters Required**

**Response (200 OK):**
```json
{
  "total_institutions": 10,
  "institutions": {
    "BRELA": {
      "name": "Business Registration and Licensing Agency",
      "website": "https://www.brela.go.tz",
      "services": [
        "Company registration",
        "Business name reservation",
        "Business licensing",
        "Certificate of incorporation",
        "Annual returns filing"
      ],
      "contact": {
        "phone": "+255 22 210 9000",
        "email": "info@brela.go.tz",
        "address": "BRELA Head Office, Dar es Salaam"
      }
    },
    "TRA": {
      "name": "Tanzania Revenue Authority",
      "website": "https://www.tra.go.tz",
      "services": [
        "Tax registration",
        "Tax identification number (TIN)",
        "Income tax filing",
        "VAT registration",
        "Tax compliance assistance"
      ],
      "contact": {
        "phone": "+255 22 220 8000",
        "email": "info@tra.go.tz",
        "address": "TRA Head Office, Dar es Salaam"
      }
    }
  }
}
```

**cURL Example:**
```bash
curl -X GET "http://localhost:8000/api/v1/secretarial-kb/references/institutions" \
  -H "Authorization: Bearer YOUR_JWT_TOKEN"
```

---

#### **GET /references/institution/{institution_code}** - Get Institution Details
Get detailed information for a specific institution.

**Purpose:** Retrieve comprehensive details about a specific government agency

**Request:**
```http
GET /api/v1/secretarial-kb/references/institution/BRELA HTTP/1.1
Host: api.ifsceleritas.com
Authorization: Bearer eyJ0eXAiOiJKV1QiLCJhbGc...
```

**Path Parameters:**
| Parameter | Type | Required | Example |
|-----------|------|----------|---------|
| `institution_code` | string | Yes | BRELA |

**Institution Codes:**
- BRELA (Business Registration & Licensing)
- TRA (Tanzania Revenue Authority)
- ERB (Employment Relations Board)
- CRB (Credit Reference Bureau)
- TAUSI_PORTAL (Government Services Portal)
- MINISTRY_FINANCE (Ministry of Finance)
- MINISTRY_LABOUR (Ministry of Labour)
- IMMIGRATION_DEPT (Immigration Department)
- PARLIAMENT (Parliament of Tanzania)
- TIC (Tanzania Investment Centre)

**Response (200 OK):**
```json
{
  "name": "Business Registration and Licensing Agency",
  "website": "https://www.brela.go.tz",
  "services": [
    "Company registration",
    "Business name reservation",
    "Business licensing",
    "Certificate of incorporation",
    "Annual returns filing"
  ],
  "contact": {
    "phone": "+255 22 210 9000",
    "email": "info@brela.go.tz",
    "address": "BRELA Head Office, Dar es Salaam"
  },
  "operating_hours": "Monday - Friday: 8:00 AM - 4:00 PM",
  "fees": "See website for current fee schedule"
}
```

**Error Responses:**
```json
{
  "detail": "Institution not found"
}
```

**Python Example:**
```python
import requests

def get_institution(code: str, jwt_token: str):
    url = f"http://api.ifsceleritas.com/api/v1/secretarial-kb/references/institution/{code}"
    headers = {"Authorization": f"Bearer {jwt_token}"}
    
    response = requests.get(url, headers=headers)
    
    if response.status_code == 200:
        institution = response.json()
        print(f"Institution: {institution['name']}")
        print(f"Website: {institution['website']}")
        print(f"Phone: {institution['contact']['phone']}")
        print(f"Services: {', '.join(institution['services'])}")
    else:
        print("Institution not found")

get_institution("TRA", jwt_token)
```

---

#### **GET /references/by-service/{service_type}** - Get Service-Relevant References
Get all institutional references relevant to a specific service.

**Purpose:** Find all applicable government agencies for a particular secretarial service

**Request:**
```http
GET /api/v1/secretarial-kb/references/by-service/COMPANY_REGISTRATION HTTP/1.1
Host: api.ifsceleritas.com
Authorization: Bearer eyJ0eXAiOiJKV1QiLCJhbGc...
```

**Path Parameters:**
| Parameter | Type | Required | Example |
|-----------|------|----------|---------|
| `service_type` | string | Yes | COMPANY_REGISTRATION |

**Response (200 OK):**
```json
{
  "service_type": "COMPANY_REGISTRATION",
  "relevant_institutions": {
    "BRELA": {
      "name": "Business Registration and Licensing Agency",
      "website": "https://www.brela.go.tz",
      "contact": {
        "phone": "+255 22 210 9000",
        "email": "info@brela.go.tz",
        "address": "BRELA Head Office, Dar es Salaam"
      }
    },
    "TRA": {
      "name": "Tanzania Revenue Authority",
      "website": "https://www.tra.go.tz",
      "contact": {
        "phone": "+255 22 220 8000",
        "email": "info@tra.go.tz",
        "address": "TRA Head Office, Dar es Salaam"
      }
    },
    "TAUSI_PORTAL": {
      "name": "Tausi Portal - Government Services Portal",
      "website": "https://tausi.go.tz",
      "contact": {
        "phone": "+255 22 290 3000",
        "email": "support@tausi.go.tz"
      }
    },
    "TIC": {
      "name": "Tanzania Investment Centre",
      "website": "https://www.tic.co.tz",
      "contact": {
        "phone": "+255 22 229 6800",
        "email": "tic@tic.co.tz",
        "address": "TIC Headquarters, Dar es Salaam"
      }
    }
  }
}
```

**cURL Example:**
```bash
curl -X GET "http://localhost:8000/api/v1/secretarial-kb/references/by-service/COMPLIANCE_FILING" \
  -H "Authorization: Bearer YOUR_JWT_TOKEN" | jq .
```

---

### 3️⃣ CHATBOT ENDPOINTS

---

#### **POST /chatbot/conversation/start** - Start New Conversation
Initiate a new chatbot conversation with a user.

**Purpose:** Begin a guided chatbot session for a specific topic

**Request:**
```http
POST /api/v1/secretarial-kb/chatbot/conversation/start HTTP/1.1
Host: api.ifsceleritas.com
Authorization: Bearer eyJ0eXAiOiJKV1QiLCJhbGc...
Content-Type: application/json

{
  "topic": "COMPANY_FORMATION",
  "user_id": 5,
  "context": "I want to register a new private limited company"
}
```

**Request Body Parameters:**
| Parameter | Type | Required | Example | Description |
|-----------|------|----------|---------|-------------|
| `topic` | string | Yes | COMPANY_FORMATION | Conversation topic (see Topics) |
| `user_id` | integer | Yes | 5 | User ID from users table |
| `context` | string | No | "Registering LLC" | Background context |

**Topics:**
- COMPANY_FORMATION
- BUSINESS_LICENSING
- COMPLIANCE
- DOCUMENT_PREP
- FILINGS
- REGULATORY
- DEADLINES
- GENERAL_INQUIRY

**Response (200 OK):**
```json
{
  "conversation_id": 42,
  "topic": "COMPANY_FORMATION",
  "bot_response": "Welcome! I'm here to help you with company formation and registration. I can guide you through:\n1. Name reservation\n2. Document preparation\n3. Registration process\n4. Post-registration steps\n\nWhat would you like to know?",
  "message": "Conversation started. Ask your question or describe what you need help with."
}
```

**Status Codes:**
- `200` - Conversation created successfully
- `400` - Invalid topic or missing required fields
- `401` - Unauthorized (invalid JWT)

**cURL Example:**
```bash
curl -X POST "http://localhost:8000/api/v1/secretarial-kb/chatbot/conversation/start" \
  -H "Authorization: Bearer YOUR_JWT_TOKEN" \
  -H "Content-Type: application/json" \
  -d '{
    "topic": "COMPANY_FORMATION",
    "user_id": 5,
    "context": "Register new company"
  }'
```

**JavaScript Example:**
```javascript
async function startChat(topic, userId, context) {
  const response = await fetch(
    'http://api.ifsceleritas.com/api/v1/secretarial-kb/chatbot/conversation/start',
    {
      method: 'POST',
      headers: {
        'Authorization': `Bearer ${jwtToken}`,
        'Content-Type': 'application/json'
      },
      body: JSON.stringify({
        topic: topic,
        user_id: userId,
        context: context
      })
    }
  );
  
  const data = await response.json();
  console.log(`Conversation ID: ${data.conversation_id}`);
  console.log(`Bot: ${data.bot_response}`);
  return data.conversation_id;
}

const convId = await startChat('COMPANY_FORMATION', 5, 'Register new LLC');
```

---

#### **POST /chatbot/message** - Send Message to Chatbot
Send a text or voice message to the chatbot.

**Purpose:** Continue conversation with bot and receive guidance

**Request (Text):**
```http
POST /api/v1/secretarial-kb/chatbot/message HTTP/1.1
Host: api.ifsceleritas.com
Authorization: Bearer eyJ0eXAiOiJKV1QiLCJhbGc...
Content-Type: application/json

{
  "conversation_id": 42,
  "message_text": "How long does company registration take?",
  "message_type": "TEXT"
}
```

**Request (Voice):**
```http
POST /api/v1/secretarial-kb/chatbot/message HTTP/1.1
Host: api.ifsceleritas.com
Authorization: Bearer eyJ0eXAiOiJKV1QiLCJhbGc...
Content-Type: application/json

{
  "conversation_id": 42,
  "message_type": "VOICE",
  "voice_data": "base64_encoded_audio_data_here..."
}
```

**Request Body Parameters:**
| Parameter | Type | Required | Example | Description |
|-----------|------|----------|---------|-------------|
| `conversation_id` | integer | Yes | 42 | ID from conversation/start |
| `message_text` | string | No | "Timeline?" | Text message (required if TEXT) |
| `message_type` | string | Yes | TEXT | TEXT or VOICE |
| `voice_data` | string | No | "JVBERi0..." | Base64 audio (required if VOICE) |

**Message Types:**
- TEXT - Text message
- VOICE - Voice/audio message
- DOCUMENT_REQUEST - Request for document
- ESCALATION - Request for escalation

**Response (200 OK):**
```json
{
  "conversation_id": 42,
  "user_message": "How long does company registration take?",
  "bot_response": "The timeline depends on the service, but here are typical durations:\n- Company Registration: 2-4 weeks\n- Business Licensing: 3-8 weeks\n- Compliance Filing: 2-6 weeks\n\nWould you like details on any specific service?",
  "relevant_links": [
    {
      "text": "BRELA",
      "url": "https://www.brela.go.tz"
    }
  ],
  "timestamp": "2024-01-15T10:30:00"
}
```

**cURL Example (Text):**
```bash
curl -X POST "http://localhost:8000/api/v1/secretarial-kb/chatbot/message" \
  -H "Authorization: Bearer YOUR_JWT_TOKEN" \
  -H "Content-Type: application/json" \
  -d '{
    "conversation_id": 42,
    "message_text": "What documents do I need?",
    "message_type": "TEXT"
  }'
```

**Python Example:**
```python
import requests

def send_chat_message(conversation_id: int, message: str, jwt_token: str):
    url = "http://api.ifsceleritas.com/api/v1/secretarial-kb/chatbot/message"
    headers = {
        "Authorization": f"Bearer {jwt_token}",
        "Content-Type": "application/json"
    }
    payload = {
        "conversation_id": conversation_id,
        "message_text": message,
        "message_type": "TEXT"
    }
    
    response = requests.post(url, headers=headers, json=payload)
    data = response.json()
    
    print(f"You: {data['user_message']}")
    print(f"Bot: {data['bot_response']}")
    
    if data.get('relevant_links'):
        print("\nRelevant Resources:")
        for link in data['relevant_links']:
            print(f"  - {link['text']}: {link['url']}")
    
    return data

send_chat_message(42, "How much does registration cost?", jwt_token)
```

---

#### **GET /chatbot/conversation/{conversation_id}** - Get Chat History
Retrieve message history for a conversation.

**Purpose:** View all messages in a chatbot conversation

**Request:**
```http
GET /api/v1/secretarial-kb/chatbot/conversation/42 HTTP/1.1
Host: api.ifsceleritas.com
Authorization: Bearer eyJ0eXAiOiJKV1QiLCJhbGc...
```

**Path Parameters:**
| Parameter | Type | Required | Example |
|-----------|------|----------|---------|
| `conversation_id` | integer | Yes | 42 |

**Response (200 OK):**
```json
{
  "conversation_id": 42,
  "topic": "COMPANY_FORMATION",
  "message_count": 4,
  "messages": [
    {
      "sender": "BOT",
      "type": "TEXT",
      "text": "Welcome! I'm here to help you with company formation and registration...",
      "timestamp": "2024-01-15T10:25:00"
    },
    {
      "sender": "USER",
      "type": "TEXT",
      "text": "How long does company registration take?",
      "timestamp": "2024-01-15T10:26:00"
    },
    {
      "sender": "BOT",
      "type": "TEXT",
      "text": "The timeline depends on the service, but here are typical durations:\n- Company Registration: 2-4 weeks...",
      "timestamp": "2024-01-15T10:26:15"
    },
    {
      "sender": "USER",
      "type": "TEXT",
      "text": "What documents are required?",
      "timestamp": "2024-01-15T10:27:00"
    }
  ]
}
```

**Error Responses:**
```json
{
  "detail": "Conversation not found"
}
```

**cURL Example:**
```bash
curl -X GET "http://localhost:8000/api/v1/secretarial-kb/chatbot/conversation/42" \
  -H "Authorization: Bearer YOUR_JWT_TOKEN" | jq '.messages[] | "\(.sender): \(.text)"'
```

---

#### **POST /chatbot/escalate** - Escalate to Human Support
Escalate a chatbot conversation to human support.

**Purpose:** Request human assistance for complex issues

**Request:**
```http
POST /api/v1/secretarial-kb/chatbot/escalate HTTP/1.1
Host: api.ifsceleritas.com
Authorization: Bearer eyJ0eXAiOiJKV1QiLCJhbGc...
Content-Type: application/json

{
  "conversation_id": 42,
  "reason": "Need detailed pricing for custom company registration package"
}
```

**Request Body Parameters:**
| Parameter | Type | Required | Example | Description |
|-----------|------|----------|---------|-------------|
| `conversation_id` | integer | Yes | 42 | Conversation to escalate |
| `reason` | string | Yes | "Complex requirement" | Why escalating |

**Response (200 OK):**
```json
{
  "conversation_id": 42,
  "status": "ESCALATED",
  "message": "Your conversation has been escalated to a human support specialist. You will be contacted shortly."
}
```

**cURL Example:**
```bash
curl -X POST "http://localhost:8000/api/v1/secretarial-kb/chatbot/escalate" \
  -H "Authorization: Bearer YOUR_JWT_TOKEN" \
  -H "Content-Type: application/json" \
  -d '{
    "conversation_id": 42,
    "reason": "Need customized guidance for multiple company registrations"
  }'
```

---

## COMMON USE CASES

### Use Case 1: First-Time Company Registration

```python
# Step 1: Start conversation
conversation = requests.post(
    f"{API}/chatbot/conversation/start",
    headers=headers,
    json={"topic": "COMPANY_FORMATION", "user_id": 5}
)
conv_id = conversation.json()["conversation_id"]

# Step 2: Get overview article
overview = requests.get(
    f"{API}/knowledge/article/COMPANY_FORMATION_OVERVIEW",
    headers=headers
)
print(overview.json()["content"])

# Step 3: Get step-by-step guidance
for step_code in ["CR01", "CR02", "CR03", "CR04"]:
    guidance = requests.get(
        f"{API}/knowledge/step-guide/{step_code}",
        headers=headers
    )
    print(guidance.json()["guidance"][0]["content"])

# Step 4: Ask bot about timeline
message = requests.post(
    f"{API}/chatbot/message",
    headers=headers,
    json={
        "conversation_id": conv_id,
        "message_text": "How long will this take?",
        "message_type": "TEXT"
    }
)
print(message.json()["bot_response"])

# Step 5: Get institutional contacts
institutions = requests.get(
    f"{API}/references/by-service/COMPANY_REGISTRATION",
    headers=headers
)
print(institutions.json()["relevant_institutions"])
```

### Use Case 2: Compliance Filing Check

```python
# Check compliance requirements
checklist = requests.get(
    f"{API}/knowledge/article/ANNUAL_COMPLIANCE_CHECKLIST",
    headers=headers
)

# Get step guidance for filing
guidance = requests.get(
    f"{API}/knowledge/step-guide/CF02",  # Submission step
    headers=headers
)

# Chat with bot about deadlines
requests.post(
    f"{API}/chatbot/conversation/start",
    headers=headers,
    json={"topic": "COMPLIANCE", "user_id": current_user_id}
)
```

### Use Case 3: Need Document Templates

```python
# Search for document templates
templates = requests.get(
    f"{API}/knowledge/articles?content_type=TEMPLATE",
    headers=headers
)

# Get full template article
template = requests.get(
    f"{API}/knowledge/article/DOCUMENT_TEMPLATES",
    headers=headers
)
print(template.json()["content"])
```

---

## AUTHENTICATION & AUTHORIZATION

### Getting JWT Token

```bash
# Login to get JWT token
curl -X POST "http://localhost:8000/api/v1/auth/token" \
  -H "Content-Type: application/x-www-form-urlencoded" \
  -d "username=user@example.com&password=password"

# Response:
# {
#   "access_token": "eyJ0eXAiOiJKV1QiLCJhbGc...",
#   "token_type": "bearer",
#   "expires_in": 1800
# }
```

### Using Token

All requests must include:
```
Authorization: Bearer {access_token}
```

### Required Roles

- **Minimum:** Associate
- **Recommended:** Manager, Partner, Admin
- **Specific:** Some admin operations may require Partner or Admin role

---

## ERROR HANDLING

### Common Error Responses

**400 Bad Request:**
```json
{
  "detail": "Invalid input: service_type must be one of..."
}
```

**401 Unauthorized:**
```json
{
  "detail": "Invalid token"
}
```

**404 Not Found:**
```json
{
  "detail": "Article not found"
}
```

**500 Internal Server Error:**
```json
{
  "detail": "Internal server error. Contact support."
}
```

### Error Handling in Code

```python
def api_call_with_error_handling(url: str, headers: dict):
    try:
        response = requests.get(url, headers=headers)
        response.raise_for_status()  # Raise for 4xx/5xx
        return response.json()
    except requests.exceptions.HTTPError as e:
        if e.response.status_code == 404:
            print("Resource not found")
        elif e.response.status_code == 401:
            print("Authentication failed - refresh token")
        else:
            print(f"HTTP Error: {e}")
    except requests.exceptions.RequestException as e:
        print(f"Request failed: {e}")
```

---

## RESPONSE CODES

| Code | Meaning | Description |
|------|---------|-------------|
| `200` | OK | Request successful |
| `201` | Created | Resource created |
| `400` | Bad Request | Invalid input |
| `401` | Unauthorized | Missing/invalid JWT |
| `403` | Forbidden | Insufficient permissions |
| `404` | Not Found | Resource not found |
| `500` | Server Error | Internal error |

---

## RATE LIMITING

Currently no rate limiting is enforced. For production:
- Implement rate limiting per user/IP
- Recommend: 100 requests/minute per user
- Escalation requests: 10/hour per user

---

## BEST PRACTICES

1. **Caching:** Cache knowledge articles and institutional references
2. **Error Handling:** Always handle errors gracefully
3. **Pagination:** Implement pagination for long message lists
4. **Conversations:** Store conversation IDs for reference
5. **Feedback:** Implement feedback mechanism for bot responses
6. **Escalation:** Set clear criteria for escalation to human

---

## SUPPORT

For API issues:
1. Check this documentation
2. Review error response details
3. Verify JWT token expiration
4. Check user role permissions
5. Contact development team

---

**API Version:** 1.0  
**Last Updated:** January 2024  
**Status:** Production Ready
