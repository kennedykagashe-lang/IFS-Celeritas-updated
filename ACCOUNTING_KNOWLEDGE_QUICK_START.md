# 🚀 Accounting Knowledge Module - Quick Start Guide

## 30-Second Overview

The **Accounting Knowledge Module** (#46) is now live in your IFS Celeritas system. It provides AI-powered chatbot guidance for accounting procedures across 10 major phases with 20+ detailed procedures.

**Base URL:** `http://localhost:8000/api/v1/accounting-knowledge`

---

## ⚡ 5 Quick Examples

### 1. Start a Chat Session
```bash
curl -X POST http://localhost:8000/api/v1/accounting-knowledge/chat/session/start \
  -H "Authorization: Bearer YOUR_JWT_TOKEN" \
  -H "Content-Type: application/json" \
  -d '{
    "engagement_id": "A2025-ABC1",
    "accounting_phase": "financial_statement_prep"
  }'
```

**Response:**
```json
{
  "session_id": "ACC-A1B2C3D4E5F6G7H8",
  "engagement_id": "A2025-ABC1",
  "accounting_phase": "financial_statement_prep",
  "started_date": "2024-01-15T10:30:00Z",
  "status": "active"
}
```

---

### 2. Ask a Question
```bash
curl -X POST http://localhost:8000/api/v1/accounting-knowledge/chat/message \
  -H "Authorization: Bearer YOUR_JWT_TOKEN" \
  -H "Content-Type: application/json" \
  -d '{
    "engagement_id": "A2025-ABC1",
    "current_phase": "financial_statement_prep",
    "current_step": "fs_adjustments",
    "message": "How do I record depreciation?",
    "input_type": "text"
  }'
```

**Response:**
```json
{
  "message_id": "msg_ABC123XYZ456",
  "response": "Depreciation allocates asset cost over useful life. For office equipment, calculate as: (Cost - Salvage Value) / Useful Life = Annual Depreciation. Record with a debit to depreciation expense and credit to accumulated depreciation.",
  "response_type": "guidance",
  "related_standards": ["IFRS 16", "ASC 360"],
  "next_steps": ["exp_depreciation", "fs_adjustments"],
  "timestamp": "2024-01-15T10:30:00Z"
}
```

---

### 3. Get All Procedures
```bash
curl http://localhost:8000/api/v1/accounting-knowledge/all-procedures \
  -H "Authorization: Bearer YOUR_JWT_TOKEN"
```

**Response:**
```json
{
  "count": 20,
  "procedures": {
    "fs_chart_of_accounts": {
      "title": "Chart of Accounts Setup",
      "description": "Establish and maintain a comprehensive chart of accounts",
      "difficulty": "beginner",
      "hours": 4.0,
      "phase": "financial_statement_prep"
    },
    "fs_trial_balance": {
      "title": "Trial Balance Preparation",
      "description": "Prepare trial balance to verify account balances",
      "difficulty": "beginner",
      "hours": 3.0,
      "phase": "financial_statement_prep"
    }
    // ... 18 more procedures
  },
  "timestamp": "2024-01-15T10:30:00Z"
}
```

---

### 4. Get Phase Guidance
```bash
curl http://localhost:8000/api/v1/accounting-knowledge/accounting-phases \
  -H "Authorization: Bearer YOUR_JWT_TOKEN"
```

**Response:**
```json
{
  "count": 10,
  "phases": {
    "financial_statement_prep": {
      "title": "Financial Statement Preparation",
      "description": "Prepare complete and accurate financial statements",
      "key_tasks": [
        "Establish chart of accounts",
        "Prepare trial balance",
        "Record adjustments",
        "Consolidate if needed",
        "Prepare statements"
      ],
      "duration": "2-3 weeks"
    },
    "revenue_recognition": {
      "title": "Revenue Recognition",
      "description": "Properly recognize revenue per IFRS 15 / ASC 606",
      "key_tasks": [
        "Identify revenue contracts",
        "Determine performance obligations",
        "Calculate transaction prices",
        "Recognize revenue appropriately"
      ],
      "duration": "1-2 weeks"
    }
    // ... 8 more phases
  },
  "timestamp": "2024-01-15T10:30:00Z"
}
```

---

### 5. Search the Knowledge Base
```bash
curl -X POST http://localhost:8000/api/v1/accounting-knowledge/search \
  -H "Authorization: Bearer YOUR_JWT_TOKEN" \
  -H "Content-Type: application/json" \
  -d '{"query": "revenue recognition"}'
```

**Response:**
```json
{
  "query": "revenue recognition",
  "results_count": 4,
  "results": [
    {
      "id": "rev_identify_contracts",
      "title": "Identifying Revenue Contracts",
      "description": "Identify and document revenue contracts",
      "difficulty": "intermediate"
    },
    {
      "id": "rev_performance_obligations",
      "title": "Identifying Performance Obligations",
      "description": "Identify distinct performance obligations in contracts",
      "difficulty": "advanced"
    },
    {
      "id": "rev_transaction_price",
      "title": "Determining Transaction Price",
      "description": "Calculate transaction price including variable consideration",
      "difficulty": "advanced"
    },
    {
      "id": "rev_recognize_revenue",
      "title": "Recognizing Revenue",
      "description": "Record revenue as performance obligations are satisfied",
      "difficulty": "advanced"
    }
  ],
  "timestamp": "2024-01-15T10:30:00Z"
}
```

---

## 📋 Available Accounting Phases

| Phase | Description | Procedures | Duration |
|---|---|---|---|
| **Financial Statement Prep** | Prepare complete financial statements | 5 | 2-3 weeks |
| **Revenue Recognition** | Apply IFRS 15 / ASC 606 | 4 | 1-2 weeks |
| **Expense Management** | Classify and record expenses | 5 | 1 week |
| **Asset Management** | Manage assets throughout lifecycle | 4 | 1-2 weeks |
| **Liability Management** | Record and measure liabilities | - | 1 week |
| **Equity Management** | Manage equity transactions | - | 1 week |
| **Reconciliation** | Reconcile accounts and systems | 2 | 1 week |
| **Compliance** | Ensure regulatory requirements | 2 | 1 week |
| **Reporting** | Prepare financial reports | - | 1 week |
| **Audit Prep** | Prepare for audit process | - | 1 week |

---

## 🔑 Key Accounting Procedures

### Financial Statement Preparation
- Chart of Accounts Setup (4 hours, Beginner)
- Trial Balance Preparation (3 hours, Beginner)
- Recording Adjustment Entries (8 hours, Intermediate)
- Consolidation of Statements (16 hours, Advanced)
- Financial Statement Preparation (20 hours, Advanced)

### Revenue Recognition (IFRS 15 / ASC 606)
- Identifying Revenue Contracts (6 hours, Intermediate)
- Identifying Performance Obligations (10 hours, Advanced)
- Determining Transaction Price (8 hours, Advanced)
- Recognizing Revenue (12 hours, Advanced)

### Expense Management
- Expense Classification (3 hours, Beginner)
- Recording Expense Accruals (6 hours, Intermediate)
- Recording Provisions (8 hours, Advanced)
- Recording Depreciation/Amortization (5 hours, Intermediate)

### Asset Management
- Asset Capitalization Decision (4 hours, Intermediate)
- Asset Valuation Methods (10 hours, Advanced)
- Asset Impairment Testing (12 hours, Advanced)
- Asset Disposal (3 hours, Intermediate)

### Other Key Procedures
- Bank Reconciliation (2 hours, Beginner)
- Account Reconciliation (3 hours, Intermediate)
- Tax Compliance Accounting (8 hours, Advanced)
- Audit Requirement Compliance (6 hours, Intermediate)

---

## 👥 Who Can Use It?

| Role | Access Level |
|---|---|
| **Admin** | Full access to all endpoints |
| **Partner** | Full access to all endpoints |
| **Manager** | Full access to all endpoints |
| **Senior Associate** | Full access except detailed guidance |
| **Associate** | Chat access, can send messages |
| **Support Staff** | Read-only access |

---

## 🔗 Integration with Other Knowledge Bases

### Tax Knowledge (`/api/v1/tax-knowledge`)
- Tax compliance accounting
- Deferred tax calculations
- Tax provisions
- Example: "How does revenue affect taxes?"

### Advisory Knowledge (`/api/v1/advisory-knowledge`)
- Internal controls assessment
- Financial analysis
- Risk assessment
- Example: "What controls should we have?"

### Audit Knowledge (`/api/v1/audit-knowledge`)
- Audit procedures
- Evidence collection
- ISQM compliance
- Example: "What evidence do we need?"

---

## 🎯 Common Use Cases

### Use Case 1: Year-End Financial Statement Prep
**Scenario:** Accountant needs to close the books

**Workflow:**
1. Start session with phase = "financial_statement_prep"
2. Chat message: "What's the process for year-end?"
3. Get guidance on all 5 FS procedures
4. Work through each procedure in order
5. Submit feedback on helpfulness

---

### Use Case 2: Revenue Recognition Question
**Scenario:** Senior associate needs guidance on IFRS 15

**Workflow:**
1. Start session with phase = "revenue_recognition"
2. Ask specific questions: "How do I identify performance obligations?"
3. Receive detailed guidance with examples
4. Get references to IFRS 15 standards
5. Move through 4-step revenue process

---

### Use Case 3: Depreciation Recording
**Scenario:** Associate needs to record depreciation entries

**Workflow:**
1. Send chat message about depreciation
2. Receive calculation formula
3. Get link to related asset management procedures
4. Access common mistakes to avoid
5. See required documentation checklist

---

### Use Case 4: Compliance Check
**Scenario:** Manager needs to verify tax compliance accounting

**Workflow:**
1. Get guidance on tax compliance procedures
2. Access related tax knowledge base
3. Review required disclosures
4. Check audit requirements
5. Print guidance for team reference

---

## 🔐 Authentication

All endpoints require JWT bearer token:

```bash
Authorization: Bearer <your_jwt_token>
```

**Get Token Example:**
```bash
curl -X POST http://localhost:8000/api/v1/auth/token \
  -H "Content-Type: application/x-www-form-urlencoded" \
  -d "username=admin@firm.com&password=your_password"
```

---

## 📱 Interactive API Documentation

View all endpoints and try them out live:

**Swagger UI:** `http://localhost:8000/docs`
- Click on "46. Accounting Knowledge Chatbot & Guidance" section
- Try any endpoint directly from the interface
- See real request/response examples

**ReDoc:** `http://localhost:8000/redoc`
- Alternative interactive documentation
- Better for reading complex schemas

---

## 🛠️ Troubleshooting

### Q: I get "Unauthorized" error
**A:** Ensure your JWT token is valid and includes required role (Admin, Manager, Partner, or Senior Associate)

### Q: Endpoint not found
**A:** Verify the full URL: `http://localhost:8000/api/v1/accounting-knowledge/endpoint`

### Q: WebSocket connection failed
**A:** Use `wss://` for HTTPS. Ensure session_id is valid from session start response.

### Q: Can't find a specific procedure
**A:** Use `/search` endpoint to find procedures by keyword

---

## 📚 Documentation Links

- **Full Module Documentation:** `ACCOUNTING_KNOWLEDGE_MODULE_DOCUMENTATION.md`
- **Integration Summary:** `ACCOUNTING_KNOWLEDGE_INTEGRATION_SUMMARY.md`
- **API Swagger UI:** `http://localhost:8000/docs`
- **System Status:** `http://localhost:8000/api/v1/status`

---

## 🚀 Getting Started Checklist

- [ ] Authenticate and get JWT token
- [ ] Review available phases with `/accounting-phases`
- [ ] List all procedures with `/all-procedures`
- [ ] Start a chat session with `/chat/session/start`
- [ ] Send first chat message with `/chat/message`
- [ ] Try different accounting phases
- [ ] Use `/search` to find specific topics
- [ ] Review feedback and satisfaction ratings

---

## 📊 Module Stats at a Glance

- ✅ **20+ Accounting Procedures** with detailed steps
- ✅ **4 Database Models** for persistent storage
- ✅ **14 API Endpoints** for full functionality
- ✅ **10 Accounting Phases** covering full cycle
- ✅ **Integration with 3 Knowledge Bases** (Tax, Advisory, Audit)
- ✅ **Multi-user Support** with role-based access
- ✅ **Real-time Chat** via WebSocket
- ✅ **Progress Tracking** across engagements

---

## 💡 Pro Tips

1. **Start with phases** - Use `/accounting-phases` to understand the big picture
2. **Search first** - Use `/search` to find relevant procedures quickly
3. **Read documentation** - Each procedure has key points and common mistakes
4. **Reference standards** - All guidance linked to IFRS, IAS, or GAAP
5. **Track progress** - Use `/progress/{engagement_id}` to monitor completion
6. **Provide feedback** - Use `/chat/feedback` to help improve responses

---

## 🎓 Learning Path Recommendation

**For New Users:**
1. Start: `/accounting-phases` (understand structure)
2. Browse: `/all-procedures` (see all options)
3. Search: `/search` (find your topic)
4. Chat: `/chat/message` (ask questions)
5. Reference: Get related standards and next steps

**For Managers:**
1. Start session: `/chat/session/start`
2. Check progress: `/progress/{engagement_id}`
3. Get references: `/reference-materials`
4. Access admin: Full access to all endpoints

---

## 📞 Support

For detailed information, see:
- **Full Documentation:** `ACCOUNTING_KNOWLEDGE_MODULE_DOCUMENTATION.md`
- **Integration Details:** `ACCOUNTING_KNOWLEDGE_INTEGRATION_SUMMARY.md`
- **API Examples:** Check Swagger UI at `/docs`

---

**Status: ✅ Ready to Use**

The Accounting Knowledge Module is fully integrated and available in your IFS Celeritas system!

Start at: `http://localhost:8000/api/v1/accounting-knowledge`

Happy accounting! 📊
