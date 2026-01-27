# Accounting Work Steps Sign-Off & Approval System Guide
## Module #51 - Complete Implementation & Usage

**Created:** November 27, 2025  
**Module:** 51  
**File:** `accounting_work_steps_signoff.py`  
**Database Models:** 4 (AccountingWorkStep, AccountingWorkStepSignOff, AccountingApprovalReminder, AccountingSignOffAuditTrail)  
**API Endpoints:** 14  
**Work Steps:** 35 across 7 phases  
**Total Estimated Hours:** 145 hours per month

---

## Table of Contents

1. [Overview & Purpose](#overview--purpose)
2. [Module Architecture](#module-architecture)
3. [Accounting Phases & Work Steps](#accounting-phases--work-steps)
4. [API Endpoints Reference](#api-endpoints-reference)
5. [Multi-Level Approval Workflow](#multi-level-approval-workflow)
6. [Database Schema](#database-schema)
7. [Implementation Examples](#implementation-examples)
8. [Compliance & Audit Trail](#compliance--audit-trail)
9. [Integration with Audit Department](#integration-with-audit-department)

---

## Overview & Purpose

The **Accounting Work Steps Sign-Off Module** provides a comprehensive framework for managing monthly accounting close procedures with built-in quality control and audit readiness. This module ensures:

- **Monthly Cycle Management:** All accounting close steps tracked for each calendar/fiscal month
- **Multi-Level Approval Hierarchy:** 4-level sign-off (Preparer → Reviewer → Partner Approver → Partner Final)
- **Trial Balance Finalization:** End-of-month trial balance as the final deliverable
- **Audit-Ready Output:** Complete documentation package for internal/external audits
- **Compliance Tracking:** Audit trail of all actions with evidence preservation
- **Automated Reminders:** Escalation system to prevent approvals from stalling

### Key Differentiators from Compilation Module

| Aspect | Compilation | Accounting |
|--------|-------------|-----------|
| **Trigger** | Per engagement | Monthly calendar-based |
| **Deliverable** | Compiled financial statements | Trial balance + GL review |
| **Materiality** | Client-specific materiality threshold | Monthly variance thresholds |
| **Duration** | Multi-week engagement | Ongoing monthly process |
| **End Product** | Client-ready compilation | Audit preparation package |

---

## Module Architecture

### Component Overview

```
┌─────────────────────────────────────────────────────────────┐
│   Accounting Work Steps Sign-Off Module (#51)               │
├─────────────────────────────────────────────────────────────┤
│                                                              │
│  ┌────────────────────────────────────────────────────┐   │
│  │  API Layer (14 Endpoints)                          │   │
│  │  - Initialize work steps                           │   │
│  │  - List/filter work steps                          │   │
│  │  - Multi-level sign-offs                           │   │
│  │  - Trial balance finalization                      │   │
│  │  - Approval matrix & dashboard                     │   │
│  │  - Reminder management                             │   │
│  │  - Audit trail queries                             │   │
│  └────────────────────────────────────────────────────┘   │
│                           ↓                                   │
│  ┌────────────────────────────────────────────────────┐   │
│  │  Business Logic Layer                              │   │
│  │  - 35 Work steps across 7 phases                   │   │
│  │  - Status tracking & transitions                   │   │
│  │  - Role-based validation (RBAC)                    │   │
│  │  - Reminder escalation logic                       │   │
│  │  - Audit trail logging                             │   │
│  └────────────────────────────────────────────────────┘   │
│                           ↓                                   │
│  ┌────────────────────────────────────────────────────┐   │
│  │  Data Layer (SQLAlchemy ORM)                       │   │
│  │  - AccountingWorkStep (35 definitions)             │   │
│  │  - AccountingWorkStepSignOff (4-level tracking)    │   │
│  │  - AccountingApprovalReminder (escalation)         │   │
│  │  - AccountingSignOffAuditTrail (complete history)  │   │
│  └────────────────────────────────────────────────────┘   │
│                                                              │
└─────────────────────────────────────────────────────────────┘
```

### Dependencies & Imports

```python
from fastapi import APIRouter, Depends, HTTPException, Query
from sqlalchemy.orm import Session
from datetime import datetime, timedelta
from enum import Enum
from pydantic import BaseModel, Field
from database import get_db
from models import (
    User, Engagement, 
    AccountingWorkStep, 
    AccountingWorkStepSignOff,
    AccountingApprovalReminder, 
    AccountingSignOffAuditTrail
)
from security import has_role
```

### Key Enums

#### AccountingPhaseEnum
```python
TRANSACTION_PROCESSING      # Steps TP01-TP05
RECONCILIATION             # Steps RC01-RC05
ADJUSTMENTS                # Steps ADJ01-ADJ05
GL_REVIEW                  # Steps GLR01-GLR05
FINANCIAL_STATEMENT_PREP   # Steps FSP01-FSP05
DISCLOSURE_REVIEW          # Steps DR01-DR05
TRIAL_BALANCE_FINALIZATION # Steps TBF01-TBF03
```

#### SignOffStatusEnum
```python
PENDING           # Initial state
IN_PROGRESS       # Currently being worked
SUBMITTED         # By preparer awaiting review
APPROVED          # Approved by all required levels
NEEDS_REVISION    # Sent back to preparer
REJECTED          # Approval chain ended
```

#### ReminderTypeEnum
```python
PREPARER_SUBMITTED     # Notify reviewers
REVIEWER_PENDING       # Notify to prompt review
APPROVER_PENDING       # Notify approver
PARTNER_PENDING        # Notify partner
REVISION_REQUIRED      # Notify preparer of revisions
TRIAL_BALANCE_PENDING  # Final trial balance reminder
```

---

## Accounting Phases & Work Steps

### 1. TRANSACTION_PROCESSING (5 Steps, 21 Hours)

Handle all routine client transactions and initial GL entries.

| Code | Name | Hours | Description |
|------|------|-------|-------------|
| TP01 | Invoice Processing & Coding | 6.0 | Process and code all client invoices with proper GL accounts |
| TP02 | Expense Allocation & Classification | 5.0 | Allocate expenses to appropriate cost centers |
| TP03 | Payroll Processing & Accruals | 4.0 | Process payroll and accrue related expenses |
| TP04 | Fixed Asset Transactions | 3.0 | Process asset additions, disposals, transfers |
| TP05 | Loan & Debt Transactions | 3.0 | Record loan disbursements, repayments, interest |

**Responsible Role:** Senior Associate / Manager  
**Partner Approval Required:** No  
**Expected Outcomes:** All transactions recorded with proper coding

### 2. RECONCILIATION (5 Steps, 24 Hours)

Reconcile all balance sheet accounts to supporting documents.

| Code | Name | Hours | Description |
|------|------|-------|-------------|
| RC01 | Bank Reconciliation | 5.0 | Reconcile bank statements with GL bank accounts |
| RC02 | Accounts Receivable Reconciliation | 4.0 | Reconcile AR to customer records and aging |
| RC03 | Accounts Payable Reconciliation | 4.0 | Reconcile AP to vendor records and aging |
| RC04 | Inventory Reconciliation | 6.0 | Reconcile inventory balances to physical counts |
| RC05 | Intercompany Reconciliation | 5.0 | Reconcile intercompany accounts and transactions |

**Responsible Role:** Senior Associate  
**Partner Approval Required:** No  
**Expected Outcomes:** All accounts reconciled with supporting documentation

### 3. ADJUSTMENTS (5 Steps, 17 Hours)

Record period-end and accounting policy adjustments.

| Code | Name | Hours | Partner Approval |
|------|------|-------|---|
| ADJ01 | Depreciation & Amortization | 3.0 | No |
| ADJ02 | Accruals & Provisions | 4.0 | No |
| ADJ03 | Revenue Recognition Adjustments | 3.0 | No |
| ADJ04 | Expense Cutoff Adjustments | 3.0 | No |
| ADJ05 | Estimate & Reserve Adjustments | 4.0 | **Yes** ⭐ |

**Note:** ADJ05 (Estimate & Reserve Adjustments) requires partner approval due to accounting judgments and estimate sensitivity.

### 4. GL_REVIEW (5 Steps, 21 Hours)

Comprehensive review of all GL accounts and entries.

| Code | Name | Hours | Partner Approval |
|------|------|-------|---|
| GLR01 | GL Account Balance Review | 5.0 | No |
| GLR02 | Support Documentation Verification | 6.0 | No |
| GLR03 | Journal Entry Testing | 4.0 | No |
| GLR04 | Tax Account Classification | 3.0 | **Yes** ⭐ |
| GLR05 | Inter-period Transaction Review | 3.0 | No |

**Note:** GLR04 (Tax Account Classification) requires partner review for tax compliance.

### 5. FINANCIAL_STATEMENT_PREP (5 Steps, 15 Hours)

Prepare draft financial statements from GL.

| Code | Name | Hours | Partner Approval |
|------|------|-------|---|
| FSP01 | Trial Balance Preparation | 2.0 | No |
| FSP02 | Balance Sheet Preparation | 3.0 | No |
| FSP03 | Income Statement Preparation | 3.0 | No |
| FSP04 | Statement of Cash Flows Preparation | 4.0 | No |
| FSP05 | Statement Linking & Verification | 2.0 | No |

**Expected Output:** Complete draft financial statements ready for review.

### 6. DISCLOSURE_REVIEW (5 Steps, 16 Hours)

Prepare required accounting disclosures.

| Code | Name | Hours | Partner Approval |
|------|------|-------|---|
| DR01 | Accounting Policies Disclosure | 3.0 | No |
| DR02 | Critical Judgments & Estimates | 3.0 | **Yes** ⭐ |
| DR03 | Related Party Transactions | 3.0 | **Yes** ⭐ |
| DR04 | Contingent Liabilities | 2.0 | **Yes** ⭐ |
| DR05 | Subsequent Events Review | 2.0 | No |

**Note:** DR02, DR03, DR04 require partner approval due to significant accounting judgments.

### 7. TRIAL_BALANCE_FINALIZATION (3 Steps, 6 Hours)

Monthly close finalization and audit preparation.

| Code | Name | Hours | Partner Approval |
|------|------|-------|---|
| TBF01 | Trial Balance Review & Sign-Off | 2.0 | **Yes** ⭐ |
| TBF02 | Management Review & Certification | 1.0 | No |
| TBF03 | Audit Readiness Package Preparation | 3.0 | No |

**Note:** TBF01 is final partner sign-off on trial balance. This is critical gate.

---

## API Endpoints Reference

### 1. Initialize Work Steps
**POST** `/api/v1/accounting-work-signoff/initialize/{engagement_id}`

Initialize all 35 accounting work steps for a specific engagement and month.

**Parameters:**
- `engagement_id` (path): Engagement ID
- `month` (query): Month (1-12)
- `year` (query): Fiscal year
- Current user must have: Admin, Partner, or Manager role

**Request:**
```bash
curl -X POST "http://localhost:8000/api/v1/accounting-work-signoff/initialize/42?month=11&year=2024" \
  -H "Authorization: Bearer {token}"
```

**Response (200):**
```json
{
  "message": "35 accounting work steps initialized for 11/2024",
  "engagement_id": 42,
  "month": 11,
  "year": 2024,
  "total_steps": 35,
  "partner_approval_required": 6
}
```

**Errors:**
- `404`: Engagement not found
- `400`: Work steps already initialized for this month/year
- `500`: Database error

---

### 2. List Work Steps
**GET** `/api/v1/accounting-work-signoff/work-steps/{engagement_id}`

List accounting work steps for an engagement with optional filtering.

**Query Parameters:**
- `month` (optional): Filter by month (1-12)
- `year` (optional): Filter by year
- `phase` (optional): Filter by phase (TRANSACTION_PROCESSING, RECONCILIATION, etc.)

**Example:**
```bash
curl "http://localhost:8000/api/v1/accounting-work-signoff/work-steps/42?month=11&phase=RECONCILIATION" \
  -H "Authorization: Bearer {token}"
```

**Response (200):**
```json
[
  {
    "id": 101,
    "engagement_id": 42,
    "code": "RC01",
    "name": "Bank Reconciliation",
    "phase": "RECONCILIATION",
    "description": "Reconcile bank statements with GL bank accounts",
    "estimated_hours": 5.0,
    "requires_partner_approval": false,
    "status": "PENDING",
    "created_at": "2024-11-01T09:00:00"
  },
  {
    "id": 102,
    "engagement_id": 42,
    "code": "RC02",
    "name": "Accounts Receivable Reconciliation",
    "phase": "RECONCILIATION",
    "description": "Reconcile AR to customer records and aging",
    "estimated_hours": 4.0,
    "requires_partner_approval": false,
    "status": "PENDING",
    "created_at": "2024-11-01T09:00:00"
  }
]
```

---

### 3. Preparer Submits Work Step
**POST** `/api/v1/accounting-work-signoff/signoff/prepare`

Preparer (Associate/Senior Associate) submits completed work step with evidence.

**Request Body:**
```json
{
  "work_step_id": 101,
  "preparation_notes": "Bank reconciliation completed. Minor timing differences noted and investigated. All differences under $100 threshold. Supporting reconciliation in folder G:\\Client_Files\\Client001\\BankRec_Nov2024.xlsx",
  "evidence_submitted": "Bank statement, reconciliation spreadsheet, variance analysis",
  "hours_spent": 4.5
}
```

**Validation:**
- `preparation_notes`: Minimum 10 characters
- `evidence_submitted`: Minimum 5 characters
- `hours_spent`: Must be > 0 and < 24

**Response (200):**
```json
{
  "message": "Work step submitted successfully",
  "signoff_id": 501,
  "work_step_code": "RC01",
  "status": "SUBMITTED"
}
```

**Automatic Actions:**
1. Creates AccountingWorkStepSignOff record with preparer details
2. Updates work step status to "SUBMITTED"
3. Creates reminders for all managers in the firm
4. Logs action to audit trail

---

### 4. Reviewer Reviews Submission
**POST** `/api/v1/accounting-work-signoff/signoff/review`

Manager/Partner reviews preparer's submission and approves/rejects.

**Request Body:**
```json
{
  "signoff_id": 501,
  "reviewer_comments": "Bank reconciliation is complete and well-documented. All variances have been investigated. Recommend approval to partner for sign-off.",
  "reviewer_status": "APPROVED"
}
```

**Valid Statuses:**
- `APPROVED`: Moves to partner approval (if required)
- `NEEDS_REVISION`: Sends back to preparer
- `REJECTED`: Ends approval chain

**Response (200):**
```json
{
  "message": "Review completed successfully",
  "signoff_id": 501,
  "review_status": "APPROVED",
  "next_status": "APPROVED_BY_REVIEWER"
}
```

**Automatic Actions:**
- If APPROVED and partner approval required: Creates reminder for partner
- If APPROVED and no partner needed: Marks step as APPROVED
- If NEEDS_REVISION: Creates reminder for preparer
- If REJECTED: Marks step as REJECTED
- Logs action to audit trail

---

### 5. Partner Approves
**POST** `/api/v1/accounting-work-signoff/signoff/partner-approve`

Partner approves high-risk accounting items (6 critical steps).

**Request Body:**
```json
{
  "signoff_id": 502,
  "approver_comments": "Estimate reserves appear reasonable given market conditions. IFRS 9 methodology correctly applied. Approved for finalization.",
  "approver_status": "APPROVED"
}
```

**Valid Statuses:**
- `APPROVED`: Final approval
- `REJECTED`: Rejects the submission

**Response (200):**
```json
{
  "message": "Partner approval completed successfully",
  "signoff_id": 502,
  "approval_status": "APPROVED",
  "final_status": "APPROVED"
}
```

---

### 6. Finalize Trial Balance
**POST** `/api/v1/accounting-work-signoff/finalize-trial-balance`

Partner final gate: Confirms all steps completed and marks trial balance finalized for the month.

**Request Body:**
```json
{
  "engagement_id": 42,
  "month": 11,
  "year": 2024,
  "trial_balance_amount": 5250000.00,
  "audit_ready": true,
  "notes": "November 2024 accounting close complete. Trial balance balanced to $5.25M. All reconciliations complete. Ready for audit review."
}
```

**Validation:**
- All 35 work steps must be APPROVED before finalization
- Requires Partner role

**Response (200):**
```json
{
  "message": "Trial balance finalized successfully",
  "engagement_id": 42,
  "month": 11,
  "year": 2024,
  "trial_balance_amount": 5250000.00,
  "audit_ready": true,
  "total_steps_finalized": 35,
  "audit_package_ready": true
}
```

**Automatic Actions:**
1. Marks all 35 work steps as FINALIZED
2. Updates engagement status to "ACCOUNTING_COMPLETE"
3. Triggers audit package generation
4. Creates comprehensive audit log entry

---

### 7. Approval Matrix Dashboard
**GET** `/api/v1/accounting-work-signoff/approval-matrix/{engagement_id}`

Real-time dashboard showing completion by phase and overall progress.

**Query Parameters:**
- `month` (optional): Filter by month
- `year` (optional): Filter by year

**Example:**
```bash
curl "http://localhost:8000/api/v1/accounting-work-signoff/approval-matrix/42?month=11&year=2024"
```

**Response (200):**
```json
{
  "engagement_id": 42,
  "overall_completion_percentage": 71.43,
  "total_steps": 35,
  "completed_steps": 25,
  "phases": {
    "TRANSACTION_PROCESSING": {
      "engagement_id": 42,
      "phase": "TRANSACTION_PROCESSING",
      "total_steps": 5,
      "completed_steps": 5,
      "pending_steps": 0,
      "completion_percentage": 100.0,
      "pending_approvals": 0,
      "partner_approval_required": 0,
      "partner_approval_completed": 0
    },
    "RECONCILIATION": {
      "engagement_id": 42,
      "phase": "RECONCILIATION",
      "total_steps": 5,
      "completed_steps": 5,
      "pending_steps": 0,
      "completion_percentage": 100.0,
      "pending_approvals": 0,
      "partner_approval_required": 0,
      "partner_approval_completed": 0
    },
    "ADJUSTMENTS": {
      "engagement_id": 42,
      "phase": "ADJUSTMENTS",
      "total_steps": 5,
      "completed_steps": 3,
      "pending_steps": 2,
      "completion_percentage": 60.0,
      "pending_approvals": 2,
      "partner_approval_required": 1,
      "partner_approval_completed": 0
    }
    // ... more phases
  }
}
```

---

### 8. Pending Approvals Work Queue
**GET** `/api/v1/accounting-work-signoff/pending-approvals`

Get all pending approvals assigned to current user.

**Response (200):**
```json
[
  {
    "engagement_id": 42,
    "engagement_code": "A2024-ABC1",
    "client_name": "ABC Corporation",
    "pending_count": 3,
    "days_outstanding": 2
  },
  {
    "engagement_id": 45,
    "engagement_code": "A2024-XYZ2",
    "client_name": "XYZ Industries",
    "pending_count": 1,
    "days_outstanding": 5
  }
]
```

**Sorted By:** Days outstanding (longest first)

---

### 9. Get Reminders for User
**GET** `/api/v1/accounting-work-signoff/reminders/{user_id}`

Get all pending reminders for a specific user.

**Response (200):**
```json
[
  {
    "id": 1001,
    "engagement_id": 42,
    "user_id": 5,
    "reminder_type": "REVIEWER_PENDING",
    "status": "PENDING",
    "escalation_count": 1,
    "created_at": "2024-11-03T14:30:00"
  }
]
```

---

### 10. Acknowledge Reminder
**PUT** `/api/v1/accounting-work-signoff/reminders/{reminder_id}/acknowledge`

Mark a reminder as acknowledged/dismissed.

**Response (200):**
```json
{
  "message": "Reminder acknowledged",
  "reminder_id": 1001
}
```

---

### 11. Audit Trail Query
**GET** `/api/v1/accounting-work-signoff/audit-trail/{engagement_id}`

Complete audit trail of all actions on an engagement.

**Response (200):**
```json
[
  {
    "id": 2001,
    "engagement_id": 42,
    "action": "INITIALIZE",
    "user_id": 1,
    "status_change": "35 work steps initialized for 11/2024",
    "comments": "Accounting engagement work steps initialized by admin@firm.com",
    "created_at": "2024-11-01T09:00:00"
  },
  {
    "id": 2002,
    "engagement_id": 42,
    "action": "PREPARE_SUBMIT",
    "user_id": 5,
    "status_change": "RC01 submitted by preparer",
    "comments": "Hours spent: 4.5",
    "created_at": "2024-11-02T16:15:00"
  },
  {
    "id": 2003,
    "engagement_id": 42,
    "action": "REVIEW",
    "user_id": 3,
    "status_change": "RC01 reviewed: APPROVED",
    "comments": "Bank reconciliation is complete and well-documented",
    "created_at": "2024-11-03T09:30:00"
  }
]
```

---

### 12. Executive Dashboard
**GET** `/api/v1/accounting-work-signoff/dashboard/{engagement_id}`

High-level overview for partners/admins.

**Response (200):**
```json
{
  "engagement_id": 42,
  "client_name": "ABC Corporation",
  "engagement_code": "A2024-ABC1",
  "total_estimated_hours": 145,
  "total_steps": 35,
  "completed_steps": 25,
  "pending_steps": 10,
  "completion_percentage": 71.43,
  "partner_approval_required": 6,
  "partner_approval_completed": 4,
  "audit_ready": false
}
```

---

## Multi-Level Approval Workflow

### Approval Hierarchy

```
                    PREPARER (Associate)
                            ↓
                    [Prepares work step]
                            ↓
                    SUBMITTED to Reviewer
                            ↓
                    REVIEWER (Manager)
                            ↓
                    [Reviews evidence]
                            ↓
                    ┌───────────────────┐
                    │   Decision        │
                    ├───────────────────┤
                    │ APPROVED → Next   │
                    │ REJECTED → End    │
                    │ REVISION → Back   │
                    └───────────────────┘
                            ↓
        ┌───────────────────────────────┐
        │  Partner Approval Required?   │
        │  (6 critical steps)           │
        └───────┬───────────────┬───────┘
                │ YES           │ NO
                ↓               ↓
        PARTNER APPROVES    FINALIZE
        (Final Gate)
                ↓
        [Work step APPROVED]
```

### Partner Approval Required Steps (6 total)

These 6 steps require explicit partner approval due to accounting judgments and risk:

1. **ADJ05** - Estimate & Reserve Adjustments (accounting estimates & judgments)
2. **GLR04** - Tax Account Classification (tax compliance risk)
3. **DR02** - Critical Judgments & Estimates (IFRS/GAAP judgments)
4. **DR03** - Related Party Transactions (disclosure requirements)
5. **DR04** - Contingent Liabilities (legal assessment)
6. **TBF01** - Trial Balance Review & Sign-Off (final sign-off gate)

### Step Status Transitions

```
PENDING
   ↓
SUBMITTED (preparer submitted)
   ↓
APPROVED_BY_REVIEWER (manager approved)
   ↓
[If partner approval required]
   ├→ Awaiting Partner Review
   │  ├→ APPROVED (final)
   │  └→ REJECTED (end)
   │
[If no partner approval required]
   └→ APPROVED (final)

Alternative Paths:
NEEDS_REVISION (sent back to preparer)
REJECTED (approval chain ended)
```

---

## Database Schema

### 1. AccountingWorkStep

Defines the work steps for accounting close.

```python
class AccountingWorkStep(Base):
    __tablename__ = "accounting_work_steps"
    
    id                         Integer (PK)
    engagement_id              Integer (FK → Engagement)
    code                       String(10)      # TP01, RC02, etc.
    name                       String(200)     # Step name
    phase                      String(50)      # Phase enum
    description                Text
    estimated_hours            Float
    requires_partner_approval  Boolean
    accounting_month           Integer         # 1-12
    accounting_year            Integer
    status                     String(50)      # PENDING, SUBMITTED, APPROVED, etc.
    created_at                 DateTime
    updated_at                 DateTime
```

### 2. AccountingWorkStepSignOff

4-level sign-off tracking.

```python
class AccountingWorkStepSignOff(Base):
    __tablename__ = "accounting_work_step_signoffs"
    
    # Preparer Level
    prepared_by_user_id        Integer (FK)
    prepared_date              DateTime
    preparation_notes          Text
    evidence_submitted         Text
    hours_spent                Float
    preparer_status            String(50)
    
    # Reviewer Level (Manager)
    reviewed_by_user_id        Integer (FK)
    reviewed_date              DateTime
    reviewer_comments          Text
    reviewer_status            String(50)
    
    # Approver Level (Partner)
    approved_by_user_id        Integer (FK)
    approval_date              DateTime
    approver_comments          Text
    approver_status            String(50)
```

### 3. AccountingApprovalReminder

Tracks reminders with escalation.

```python
class AccountingApprovalReminder(Base):
    __tablename__ = "accounting_approval_reminders"
    
    engagement_id              Integer (FK)
    user_id                    Integer (FK)
    reminder_type              String(50)
    status                     String(50)      # PENDING, ACKNOWLEDGED
    escalation_count           Integer         # Tracks escalations
    created_at                 DateTime
    updated_at                 DateTime
```

### 4. AccountingSignOffAuditTrail

Complete action history.

```python
class AccountingSignOffAuditTrail(Base):
    __tablename__ = "accounting_signoff_audit_trail"
    
    engagement_id              Integer (FK)
    action                     String(100)     # INITIALIZE, PREPARE_SUBMIT, REVIEW, etc.
    user_id                    Integer (FK)
    status_change              String(200)     # What changed
    comments                   Text            # Action context
    created_at                 DateTime
```

---

## Implementation Examples

### Example 1: Complete Monthly Close Workflow

**Scenario:** ABC Corporation's November 2024 accounting close

#### Step 1: Initialize Work Steps
```python
POST /api/v1/accounting-work-signoff/initialize/42?month=11&year=2024

Response:
{
  "message": "35 accounting work steps initialized for 11/2024",
  "total_steps": 35,
  "partner_approval_required": 6
}
```

#### Step 2: Preparer (John - Associate) Works on RC01 Bank Reconciliation
```python
# John receives notification that work steps are ready
# John completes bank reconciliation
# John submits with evidence

POST /api/v1/accounting-work-signoff/signoff/prepare

{
  "work_step_id": 1001,
  "preparation_notes": "Bank reconciliation completed. Final balance $500,000 matches GL bank account balance. All reconciling items < $100 and documented. Supporting reconciliation and bank statement attached.",
  "evidence_submitted": "BankReconciliation_Nov2024.xlsx, bank_statement_11_2024.pdf",
  "hours_spent": 4.5
}

Response:
{
  "message": "Work step submitted successfully",
  "signoff_id": 501,
  "work_step_code": "RC01",
  "status": "SUBMITTED"
}
```

#### Step 3: Reviewer (Sarah - Manager) Reviews
```python
# Sarah receives reminder: "RC01 awaiting your review"
# Sarah reviews evidence and approves

POST /api/v1/accounting-work-signoff/signoff/review

{
  "signoff_id": 501,
  "reviewer_comments": "Bank reconciliation is complete, accurate, and properly documented. All variances investigated. Ready for final sign-off.",
  "reviewer_status": "APPROVED"
}

Response:
{
  "message": "Review completed successfully",
  "review_status": "APPROVED",
  "next_status": "APPROVED_BY_REVIEWER"
}
```

#### Step 4: Bank Reconciliation is APPROVED
- RC01 doesn't require partner approval
- Step immediately marked as APPROVED
- Next steps in RECONCILIATION phase can proceed

---

### Example 2: High-Risk Item (ADJ05 - Estimate Adjustment)

**Scenario:** John (Associate) prepares ADJ05 Estimate Reserve Adjustment

#### Step 1: Preparer Submits
```python
POST /api/v1/accounting-work-signoff/signoff/prepare

{
  "work_step_id": 1020,
  "preparation_notes": "IFRS 9 expected credit loss calculation completed. Using 3-year historical default rate of 2.1% applied to current receivables balance. Reserve increased from $45K to $62K based on Q4 credit environment deterioration. Variance of $17K documented and traced to aging analysis.",
  "evidence_submitted": "ECL_Calculation_IFRS9.xlsx, aging_analysis_nov.pdf, policy_reference.docx",
  "hours_spent": 5.0
}
```

#### Step 2: Manager Reviews
```python
POST /api/v1/accounting-work-signoff/signoff/review

{
  "signoff_id": 502,
  "reviewer_comments": "IFRS 9 methodology appears correct. Historical default rate reasonable. $17K reserve increase seems appropriate given Q4 credit quality deterioration. Recommend approval to partner.",
  "reviewer_status": "APPROVED"
}

# Note: Status becomes "AWAITING_PARTNER" because ADJ05 requires partner approval
```

#### Step 3: Partner Approves
```python
POST /api/v1/accounting-work-signoff/signoff/partner-approve

{
  "signoff_id": 502,
  "approver_comments": "IFRS 9 ECL model properly applied. Reserve calculation methodology sound. $17K increase supported by deterioration in aging profile. Estimate appears reasonable under current market conditions. APPROVED.",
  "approver_status": "APPROVED"
}

Response:
{
  "message": "Partner approval completed successfully",
  "approval_status": "APPROVED",
  "final_status": "APPROVED"
}
```

#### Final Result
- ADJ05 now marked APPROVED
- Partner sign-off documented in audit trail
- Ready for audit reference

---

## Compliance & Audit Trail

### Audit Trail Features

Every action is logged with full context:

```json
{
  "id": 2010,
  "engagement_id": 42,
  "action": "REVIEW",
  "user_id": 3,
  "status_change": "ADJ05 reviewed: APPROVED",
  "comments": "IFRS 9 ECL model properly applied. Reserve increase justified.",
  "created_at": "2024-11-10T14:22:00"
}
```

### Complete Audit Trail Retrieval

```python
GET /api/v1/accounting-work-signoff/audit-trail/42

Returns complete chronological history of:
- Initialization (who, when)
- Each preparer submission (who, when, hours)
- Each review decision (who, when, comments)
- Each partner approval (who, when, decision)
- Trial balance finalization (who, when, status)
```

### Compliance Requirements Met

✅ **Evidence Preservation:** All evidence submitted by preparer stored  
✅ **Audit Trail:** Complete action history with timestamps  
✅ **Role-Based Access:** Different views for different roles  
✅ **Approval Gates:** Multi-level reviews for critical items  
✅ **Partner Sign-Off:** Required on 6 high-risk steps  
✅ **Reminders:** Automated escalation to prevent delays  
✅ **Monthly Finalization:** Clear end-of-month close process  
✅ **Audit Package:** Complete documentation for audit review  

---

## Integration with Audit Department

### Using Accounting Output for Audit

Once trial balance is finalized, audit department can:

1. **Access Complete GL Review:** All transactions reviewed and approved
2. **Review Estimates:** Partner-approved estimates with full documentation
3. **Verify Disclosures:** All critical disclosures prepared and approved
4. **Verify Reconciliations:** All accounts reconciled to supporting documents
5. **Obtain Audit Package:** Complete documentation ready for audit procedures

### Audit Ready Exports

```python
GET /api/v1/accounting-work-signoff/dashboard/42

Returns:
{
  "audit_ready": true,
  "total_steps": 35,
  "completed_steps": 35,
  "completion_percentage": 100.0,
  "partner_approval_completed": 6,
  "audit_package_ready": true
}
```

### External vs. Internal Audit

This module supports both:
- **Internal Audit:** Complete accounting records and approvals
- **External Audit:** Audit-ready package with all evidence and approvals

The trial balance export includes complete cross-references to approval records.

---

## Configuration & Customization

### Modifying Work Steps

To add/modify work steps, update `ACCOUNTING_WORK_STEPS` dictionary:

```python
ACCOUNTING_WORK_STEPS = {
    "NEW_PHASE": [
        {
            "code": "NP01",
            "name": "New work step",
            "description": "...",
            "estimated_hours": 3.0,
            "requires_partner_approval": False,
            "expected_outcome": "..."
        }
    ]
}
```

### Adjusting Partner Approval Requirements

Modify `requires_partner_approval` flag per step:

```python
{
    "code": "XXX01",
    "requires_partner_approval": True,  # Changed to require partner approval
    ...
}
```

### Customizing Reminder Escalation

Modify `AccountingApprovalReminder` escalation logic in reminder endpoints.

---

## Troubleshooting

### Issue: "Work steps already initialized for this month/year"

**Cause:** Work steps have already been created for this month/year  
**Solution:** Either use the existing work steps or delete them first

### Issue: Partner approval cannot be submitted

**Cause:** Work step doesn't require partner approval  
**Solution:** Check `requires_partner_approval` flag. Only 6 steps require partner approval.

### Issue: Trial balance finalization fails

**Cause:** Not all work steps are APPROVED  
**Solution:** Check approval matrix to identify pending steps. Complete all reviews first.

---

## Summary

The **Accounting Work Steps Sign-Off Module** provides a comprehensive framework for managing monthly accounting closes with:

- **35 structured work steps** across 7 accounting phases
- **145 hours estimated** for complete monthly close
- **6 partner approval gates** for high-risk items
- **Complete audit trail** for compliance
- **Automated reminders** for workflow execution
- **Trial balance finalization** as monthly deliverable
- **Audit-ready output** for audit departments
- **Real-time dashboard** for management visibility

This module is essential for firms wanting to ensure accounting quality and audit readiness on a monthly basis.
