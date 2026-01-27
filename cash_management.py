# cash_management.py - Cash Receipts and Petty Cash Management Module
"""
Cash Management Module for IFS Celeritas
Handles:
- Cash receipts (hand and M-PESA)
- Petty cash payments
- Cash book reconciliation
- Chart of accounts integration
"""

from datetime import datetime, date
from typing import List, Optional
from fastapi import APIRouter, Depends, HTTPException, status, Query
from sqlalchemy.orm import Session
from sqlalchemy import func, and_, or_, desc
from pydantic import BaseModel, Field
from enum import Enum

from database import get_db
from models import (
    User, Client, Engagement, 
    CashReceipt, PettyCashPayment, PettyCashBalance, ChartOfAccount
)
from security import User as CurrentUser, has_role
from config import settings

router = APIRouter()


# =============================================================================
# ENUMS
# =============================================================================

class PaymentMethod(str, Enum):
    """Cash receipt payment methods"""
    CASH = "CASH"
    MPESA = "MPESA"
    BANK_TRANSFER = "BANK_TRANSFER"
    CHEQUE = "CHEQUE"


class PettyCashStatus(str, Enum):
    """Petty cash payment status"""
    PENDING = "PENDING"
    APPROVED = "APPROVED"
    PAID = "PAID"
    REJECTED = "REJECTED"


# =============================================================================
# PYDANTIC SCHEMAS - CASH RECEIPTS
# =============================================================================

class CashReceiptCreate(BaseModel):
    """Schema for recording cash receipt"""
    receipt_date: date
    client_code: str = Field(..., description="Client unique code for lookup")
    engagement_code: Optional[str] = Field(None, description="Engagement code for receipt allocation")
    amount: float = Field(..., gt=0, description="Amount received")
    payment_method: PaymentMethod
    mpesa_reference: Optional[str] = Field(None, description="M-PESA transaction reference")
    received_by: str = Field(..., description="Name of person who received payment")
    receipt_notes: Optional[str] = None


class CashReceiptOut(BaseModel):
    """Schema for cash receipt response"""
    id: int
    receipt_number: str
    receipt_date: date
    client_code: str
    client_name: str
    engagement_code: Optional[str]
    amount: float
    payment_method: str
    received_by: str
    created_at: datetime
    
    class Config:
        from_attributes = True


# =============================================================================
# PYDANTIC SCHEMAS - PETTY CASH
# =============================================================================

class PettyCashPaymentCreate(BaseModel):
    """Schema for recording petty cash payment"""
    payment_date: date
    payee: str = Field(..., min_length=2, description="Person/entity receiving payment")
    pv_number: str = Field(..., description="Payment voucher number")
    amount: float = Field(..., gt=0, description="Payment amount")
    reason: str = Field(..., min_length=5, description="Reason for payment")
    account_code: Optional[str] = Field(None, description="Chart of accounts code")
    engagement_code: Optional[str] = None
    billable_to_client: bool = False


class PettyCashPaymentOut(BaseModel):
    """Schema for petty cash payment response"""
    id: int
    pv_number: str
    payment_date: date
    payee: str
    amount: float
    reason: str
    account_code: Optional[str]
    account_name: Optional[str]
    status: str
    created_at: datetime
    
    class Config:
        from_attributes = True


class AccountCodeSuggestion(BaseModel):
    """Schema for account code suggestions based on payment reason"""
    account_code: str
    account_name: str
    account_category: str
    relevance_score: float


# =============================================================================
# HELPER FUNCTIONS
# =============================================================================

def generate_receipt_number(db: Session, receipt_date: date) -> str:
    """Generate unique receipt number: CR-YYYY-NNNN"""
    year = receipt_date.year
    count = db.query(CashReceipt).filter(
        func.extract('year', CashReceipt.receipt_date) == year
    ).count()
    return f"CR-{year}-{count + 1:04d}"


def generate_pv_number(db: Session, payment_date: date) -> str:
    """Generate payment voucher number: PV-YYYY-NNNN"""
    year = payment_date.year
    count = db.query(PettyCashPayment).filter(
        func.extract('year', PettyCashPayment.payment_date) == year
    ).count()
    return f"PV-{year}-{count + 1:04d}"


def get_current_petty_cash_balance(db: Session) -> float:
    """Get current petty cash balance"""
    latest = db.query(PettyCashBalance).order_by(
        desc(PettyCashBalance.transaction_date),
        desc(PettyCashBalance.id)
    ).first()
    return latest.balance if latest else 0.0


def suggest_account_codes(db: Session, reason: str) -> List[AccountCodeSuggestion]:
    """Suggest account codes based on payment reason using keyword matching"""
    reason_lower = reason.lower()
    
    # Keyword mapping for common expenses
    keyword_map = {
        "transport": ["TRANSPORT", "TRAVEL", "FARE"],
        "fuel": ["FUEL", "PETROL", "DIESEL"],
        "office": ["OFFICE", "STATIONERY", "SUPPLIES"],
        "internet": ["INTERNET", "DATA", "WIFI"],
        "phone": ["PHONE", "AIRTIME", "MOBILE"],
        "lunch": ["MEALS", "LUNCH", "FOOD"],
        "parking": ["PARKING"],
        "courier": ["COURIER", "DELIVERY", "SHIPPING"],
        "repair": ["REPAIR", "MAINTENANCE"],
        "utilities": ["UTILITIES", "WATER", "ELECTRICITY"],
    }
    
    suggestions = []
    
    # Find matching keywords
    matched_categories = []
    for keyword, categories in keyword_map.items():
        if keyword in reason_lower:
            matched_categories.extend(categories)
    
    if matched_categories:
        # Query accounts matching categories
        accounts = db.query(ChartOfAccount).filter(
            or_(*[ChartOfAccount.account_name.ilike(f"%{cat}%") for cat in matched_categories])
        ).limit(5).all()
        
        for account in accounts:
            suggestions.append(AccountCodeSuggestion(
                account_code=account.account_code,
                account_name=account.account_name,
                account_category=account.account_category,
                relevance_score=0.9
            ))
    
    # If no matches, return common expense accounts
    if not suggestions:
        common_accounts = db.query(ChartOfAccount).filter(
            ChartOfAccount.account_category.in_(["EXPENSE", "OPERATING_EXPENSE"])
        ).limit(5).all()
        
        for account in common_accounts:
            suggestions.append(AccountCodeSuggestion(
                account_code=account.account_code,
                account_name=account.account_name,
                account_category=account.account_category,
                relevance_score=0.5
            ))
    
    return suggestions


# =============================================================================
# CASH RECEIPTS ENDPOINTS
# =============================================================================

@router.post("/receipts", status_code=status.HTTP_201_CREATED)
def record_cash_receipt(
    receipt: CashReceiptCreate,
    db: Session = Depends(get_db),
    current_user: CurrentUser = Depends(has_role(settings.ROLES))
):
    """
    POST /api/v1/cash/receipts
    Record cash receipt (cash on hand or M-PESA).
    Client and engagement selected from dropdown based on active codes.
    """
    # Validate client code
    client = db.query(Client).filter(
        Client.unique_client_code == receipt.client_code,
        Client.is_deleted == False
    ).first()
    
    if not client:
        raise HTTPException(
            status_code=404,
            detail=f"Client with code '{receipt.client_code}' not found or inactive"
        )
    
    # Validate engagement code if provided
    engagement = None
    if receipt.engagement_code:
        engagement = db.query(Engagement).filter(
            Engagement.id == receipt.engagement_code,
            Engagement.client_id == client.id
        ).first()
        
        if not engagement:
            raise HTTPException(
                status_code=404,
                detail=f"Engagement '{receipt.engagement_code}' not found for this client"
            )
    
    # Validate M-PESA reference if payment method is M-PESA
    if receipt.payment_method == PaymentMethod.MPESA and not receipt.mpesa_reference:
        raise HTTPException(
            status_code=400,
            detail="M-PESA reference number is required for M-PESA payments"
        )
    
    # Generate receipt number
    receipt_number = generate_receipt_number(db, receipt.receipt_date)
    
    # Create cash receipt record
    cash_receipt = CashReceipt(
        receipt_number=receipt_number,
        receipt_date=receipt.receipt_date,
        client_id=client.id,
        client_code=client.unique_client_code,
        client_name=client.name,
        engagement_id=engagement.id if engagement else None,
        engagement_code=receipt.engagement_code,
        amount=receipt.amount,
        payment_method=receipt.payment_method.value,
        mpesa_reference=receipt.mpesa_reference,
        received_by=receipt.received_by,
        received_by_user_id=current_user.id,
        receipt_notes=receipt.receipt_notes,
        reconciled=False
    )
    
    db.add(cash_receipt)
    db.commit()
    db.refresh(cash_receipt)
    
    return {
        "message": "Cash receipt recorded successfully",
        "receipt_number": receipt_number,
        "client_name": client.name,
        "client_code": client.unique_client_code,
        "engagement_code": receipt.engagement_code,
        "amount": receipt.amount,
        "payment_method": receipt.payment_method.value,
        "mpesa_reference": receipt.mpesa_reference,
        "received_by": receipt.received_by,
        "receipt_date": receipt.receipt_date.isoformat()
    }


@router.get("/receipts")
def get_cash_receipts(
    from_date: Optional[date] = None,
    to_date: Optional[date] = None,
    client_code: Optional[str] = None,
    payment_method: Optional[str] = None,
    db: Session = Depends(get_db),
    current_user: CurrentUser = Depends(has_role(settings.ROLES))
):
    """
    GET /api/v1/cash/receipts
    Get all cash receipts with optional filters.
    """
    query = db.query(CashReceipt)
    
    if from_date:
        query = query.filter(CashReceipt.receipt_date >= from_date)
    
    if to_date:
        query = query.filter(CashReceipt.receipt_date <= to_date)
    
    if client_code:
        query = query.filter(CashReceipt.client_code == client_code)
    
    if payment_method:
        query = query.filter(CashReceipt.payment_method == payment_method)
    
    receipts = query.order_by(desc(CashReceipt.receipt_date)).all()
    
    total_amount = sum(r.amount for r in receipts)
    
    return {
        "receipts": [
            {
                "receipt_number": r.receipt_number,
                "receipt_date": r.receipt_date,
                "client_code": r.client_code,
                "client_name": r.client_name,
                "engagement_code": r.engagement_code,
                "amount": r.amount,
                "payment_method": r.payment_method,
                "mpesa_reference": r.mpesa_reference,
                "received_by": r.received_by,
                "reconciled": r.reconciled
            }
            for r in receipts
        ],
        "total_receipts": len(receipts),
        "total_amount": total_amount
    }


@router.get("/receipts/{receipt_number}")
def get_cash_receipt_detail(
    receipt_number: str,
    db: Session = Depends(get_db),
    current_user: CurrentUser = Depends(has_role(settings.ROLES))
):
    """
    GET /api/v1/cash/receipts/{receipt_number}
    Get detailed cash receipt information.
    """
    receipt = db.query(CashReceipt).filter(
        CashReceipt.receipt_number == receipt_number
    ).first()
    
    if not receipt:
        raise HTTPException(status_code=404, detail="Receipt not found")
    
    return {
        "receipt_number": receipt.receipt_number,
        "receipt_date": receipt.receipt_date,
        "client": {
            "code": receipt.client_code,
            "name": receipt.client_name
        },
        "engagement_code": receipt.engagement_code,
        "amount": receipt.amount,
        "payment_method": receipt.payment_method,
        "mpesa_reference": receipt.mpesa_reference,
        "received_by": receipt.received_by,
        "receipt_notes": receipt.receipt_notes,
        "reconciled": receipt.reconciled,
        "reconciliation_date": receipt.reconciliation_date,
        "created_at": receipt.created_at
    }


# =============================================================================
# PETTY CASH ENDPOINTS
# =============================================================================

@router.post("/petty-cash/payments", status_code=status.HTTP_201_CREATED)
def record_petty_cash_payment(
    payment: PettyCashPaymentCreate,
    db: Session = Depends(get_db),
    current_user: CurrentUser = Depends(has_role(settings.ROLES))
):
    """
    POST /api/v1/cash/petty-cash/payments
    Record petty cash payment with auto-suggested account code.
    """
    # Validate PV number uniqueness
    existing = db.query(PettyCashPayment).filter(
        PettyCashPayment.pv_number == payment.pv_number
    ).first()
    
    if existing:
        raise HTTPException(
            status_code=400,
            detail=f"Payment voucher {payment.pv_number} already exists"
        )
    
    # Validate account code if provided
    account = None
    if payment.account_code:
        account = db.query(ChartOfAccount).filter(
            ChartOfAccount.account_code == payment.account_code
        ).first()
        
        if not account:
            raise HTTPException(
                status_code=404,
                detail=f"Account code '{payment.account_code}' not found"
            )
    
    # Check petty cash balance
    current_balance = get_current_petty_cash_balance(db)
    if current_balance < payment.amount:
        raise HTTPException(
            status_code=400,
            detail=f"Insufficient petty cash balance. Current: {current_balance}, Required: {payment.amount}"
        )
    
    # Create payment record
    petty_payment = PettyCashPayment(
        pv_number=payment.pv_number,
        payment_date=payment.payment_date,
        payee=payment.payee,
        amount=payment.amount,
        payment_reason=payment.reason,
        account_code=payment.account_code,
        account_name=account.account_name if account else None,
        engagement_code=payment.engagement_code,
        billable_to_client=payment.billable_to_client,
        requested_by_user_id=current_user.id,
        payment_status="PENDING"
    )
    
    db.add(petty_payment)
    db.commit()
    db.refresh(petty_payment)
    
    return {
        "message": "Petty cash payment recorded successfully",
        "pv_number": payment.pv_number,
        "payee": payment.payee,
        "amount": payment.amount,
        "payment_date": payment.payment_date.isoformat(),
        "account_code": payment.account_code,
        "account_name": account.account_name if account else None,
        "status": "PENDING",
        "current_balance": current_balance,
        "balance_after": current_balance - payment.amount
    }


@router.get("/petty-cash/payments")
def get_petty_cash_payments(
    from_date: Optional[date] = None,
    to_date: Optional[date] = None,
    status: Optional[str] = None,
    db: Session = Depends(get_db),
    current_user: CurrentUser = Depends(has_role(settings.ROLES))
):
    """
    GET /api/v1/cash/petty-cash/payments
    Get all petty cash payments with optional filters.
    """
    query = db.query(PettyCashPayment)
    
    if from_date:
        query = query.filter(PettyCashPayment.payment_date >= from_date)
    
    if to_date:
        query = query.filter(PettyCashPayment.payment_date <= to_date)
    
    if status:
        query = query.filter(PettyCashPayment.payment_status == status.upper())
    
    payments = query.order_by(desc(PettyCashPayment.payment_date)).all()
    
    total_amount = sum(p.amount for p in payments)
    
    return {
        "payments": [
            {
                "pv_number": p.pv_number,
                "payment_date": p.payment_date,
                "payee": p.payee,
                "amount": p.amount,
                "reason": p.payment_reason,
                "account_code": p.account_code,
                "account_name": p.account_name,
                "status": p.payment_status
            }
            for p in payments
        ],
        "total_payments": len(payments),
        "total_amount": total_amount
    }


@router.get("/petty-cash/balance")
def get_petty_cash_balance(
    db: Session = Depends(get_db),
    current_user: CurrentUser = Depends(has_role(settings.ROLES))
):
    """
    GET /api/v1/cash/petty-cash/balance
    Get current petty cash balance.
    """
    current_balance = get_current_petty_cash_balance(db)
    
    # Get today's transactions
    today = date.today()
    today_payments = db.query(PettyCashPayment).filter(
        PettyCashPayment.payment_date == today,
        PettyCashPayment.payment_status == "PAID"
    ).all()
    
    today_receipts = db.query(CashReceipt).filter(
        CashReceipt.receipt_date == today
    ).all()
    
    return {
        "current_balance": current_balance,
        "today": {
            "payments_count": len(today_payments),
            "payments_total": sum(p.amount for p in today_payments),
            "receipts_count": len(today_receipts),
            "receipts_total": sum(r.amount for r in today_receipts)
        }
    }


@router.get("/account-suggestions")
def get_account_code_suggestions(
    reason: str = Query(..., min_length=3, description="Payment reason to suggest account codes"),
    db: Session = Depends(get_db),
    current_user: CurrentUser = Depends(has_role(settings.ROLES))
):
    """
    GET /api/v1/cash/account-suggestions?reason=transport
    Get account code suggestions based on payment reason.
    """
    suggestions = suggest_account_codes(db, reason)
    
    return {
        "reason": reason,
        "suggestions": [
            {
                "account_code": s.account_code,
                "account_name": s.account_name,
                "account_category": s.account_category,
                "relevance": s.relevance_score
            }
            for s in suggestions
        ]
    }


@router.get("/clients/active")
def get_active_clients_dropdown(
    search: Optional[str] = None,
    db: Session = Depends(get_db),
    current_user: CurrentUser = Depends(has_role(settings.ROLES))
):
    """
    GET /api/v1/cash/clients/active
    Get active clients for dropdown selection.
    """
    query = db.query(Client).filter(Client.is_deleted == False)
    
    if search:
        query = query.filter(
            or_(
                Client.unique_client_code.ilike(f"%{search}%"),
                Client.name.ilike(f"%{search}%")
            )
        )
    
    clients = query.order_by(Client.name).limit(50).all()
    
    return {
        "clients": [
            {
                "client_code": c.unique_client_code,
                "client_name": c.name,
                "industry": c.industry
            }
            for c in clients
        ]
    }


@router.get("/clients/{client_code}/engagements")
def get_client_engagements_dropdown(
    client_code: str,
    db: Session = Depends(get_db),
    current_user: CurrentUser = Depends(has_role(settings.ROLES))
):
    """
    GET /api/v1/cash/clients/{client_code}/engagements
    Get active engagements for a client (for dropdown selection).
    """
    client = db.query(Client).filter(
        Client.unique_client_code == client_code,
        Client.is_deleted == False
    ).first()
    
    if not client:
        raise HTTPException(status_code=404, detail="Client not found")
    
    engagements = db.query(Engagement).filter(
        Engagement.client_id == client.id
    ).order_by(desc(Engagement.start_date)).all()
    
    return {
        "client_code": client_code,
        "client_name": client.name,
        "engagements": [
            {
                "engagement_code": e.id,
                "service_type": e.service_type,
                "start_date": e.start_date,
                "status": e.workflow_status
            }
            for e in engagements
        ]
    }


@router.put("/petty-cash/payments/{pv_number}/approve")
def approve_petty_cash_payment(
    pv_number: str,
    db: Session = Depends(get_db),
    current_user: CurrentUser = Depends(has_role(["Admin", "Partner", "Manager"]))
):
    """
    PUT /api/v1/cash/petty-cash/payments/{pv_number}/approve
    Approve petty cash payment.
    """
    payment = db.query(PettyCashPayment).filter(
        PettyCashPayment.pv_number == pv_number
    ).first()
    
    if not payment:
        raise HTTPException(status_code=404, detail="Payment not found")
    
    if payment.payment_status != "PENDING":
        raise HTTPException(
            status_code=400,
            detail=f"Cannot approve payment with status: {payment.payment_status}"
        )
    
    payment.payment_status = "APPROVED"
    payment.approved_by_user_id = current_user.id
    payment.approval_date = datetime.utcnow()
    
    db.commit()
    
    return {
        "message": "Payment approved successfully",
        "pv_number": pv_number,
        "approved_by": current_user.name if hasattr(current_user, 'name') else current_user.email
    }


@router.put("/petty-cash/payments/{pv_number}/pay")
def mark_payment_as_paid(
    pv_number: str,
    db: Session = Depends(get_db),
    current_user: CurrentUser = Depends(has_role(settings.ROLES))
):
    """
    PUT /api/v1/cash/petty-cash/payments/{pv_number}/pay
    Mark payment as paid and update petty cash balance.
    """
    payment = db.query(PettyCashPayment).filter(
        PettyCashPayment.pv_number == pv_number
    ).first()
    
    if not payment:
        raise HTTPException(status_code=404, detail="Payment not found")
    
    if payment.payment_status != "APPROVED":
        raise HTTPException(
            status_code=400,
            detail="Payment must be approved before marking as paid"
        )
    
    # Update payment status
    payment.payment_status = "PAID"
    payment.paid_by_user_id = current_user.id
    payment.paid_date = datetime.utcnow()
    
    # Update petty cash balance
    current_balance = get_current_petty_cash_balance(db)
    new_balance = current_balance - payment.amount
    
    balance_entry = PettyCashBalance(
        transaction_date=date.today(),
        transaction_type="PAYMENT",
        reference_number=pv_number,
        debit_amount=0.0,
        credit_amount=payment.amount,
        balance=new_balance,
        description=f"Payment to {payment.payee}: {payment.payment_reason}"
    )
    
    db.add(balance_entry)
    db.commit()
    
    return {
        "message": "Payment marked as paid successfully",
        "pv_number": pv_number,
        "amount": payment.amount,
        "payee": payment.payee,
        "previous_balance": current_balance,
        "new_balance": new_balance
    }
