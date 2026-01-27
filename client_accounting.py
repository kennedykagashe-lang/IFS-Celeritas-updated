# api/client_accounting.py - Client Accounting Module (Module 19)
from datetime import datetime, date
from typing import List
from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy.orm import Session
from sqlalchemy import func

# Additional imports for ChartOfAccount and schemas
from models import ChartOfAccount
from schemas import COAEntryCreate, COAEntryOut, TrialBalanceOut, TrialBalanceLine

# Absolute imports
from database import get_db
from models import ClientAccount, ClientTransaction, Client
from schemas import (
    ClientAccountCreate, ClientAccountOut, 
    ClientTransactionCreate, ClientTransactionOut
)
from security import User as CurrentUser, has_role
from config import settings

router = APIRouter()

# --- SECURITY ASSUMPTION ---
# We assume that a special role 'ClientUser' exists, and the current_user object
# contains a client_id attribute if they are a ClientUser.

def get_client_account_id(db: Session, current_user: CurrentUser) -> int:
    """
    Helper function to enforce security: maps the logged-in user to their single ClientAccount ID.
    Raises 403 if IFS staff tries to use this endpoint without specifying a client, or if ClientUser
    has no account setup.
    """
    if current_user.role == "ClientUser":
        # Client Users are automatically mapped to their client account
        client_account = db.query(ClientAccount).join(Client).filter(Client.primary_user_id == current_user.id).first()
        if not client_account:
            raise HTTPException(status_code=403, detail="Client account not yet established.")
        return client_account.id
    
    # IFS Staff (Admin/Partner/Manager) must specify the account they are working on via the path
    # This function is not used for IFS staff, they must use a different dedicated endpoint if needed.
    raise HTTPException(status_code=403, detail="Access denied. IFS Staff must access client books via specific Engagement tools.")


# --- 1. ACCOUNT SETUP (For IFS Celeritas Internal Use) ---

@router.post("/accounts", response_model=ClientAccountOut, status_code=status.HTTP_201_CREATED)
def create_client_account(
    account_data: ClientAccountCreate,
    db: Session = Depends(get_db),
    current_user: CurrentUser = Depends(has_role(["Admin", "Partner"]))
):
    """
    IFS Staff endpoint: Creates the separate accounting 'books' for a new client (like setting up a new QuickBooks file).
    """
    # 1. Check if Client exists
    client = db.query(Client).filter(Client.id == account_data.client_id).first()
    if not client:
        raise HTTPException(status_code=404, detail="Client not found in IFS system.")
        
    # 2. Check for existing account to enforce uniqueness
    existing = db.query(ClientAccount).filter(ClientAccount.client_id == account_data.client_id).first()
    if existing:
        raise HTTPException(status_code=400, detail="Client already has an established accounting platform.")
        
    db_account = ClientAccount(**account_data.model_dump())
    db.add(db_account)
    db.commit()
    db.refresh(db_account)
    return db_account

# --- 2. TRANSACTION MANAGEMENT (Client User Access) ---

@router.post("/transactions", response_model=ClientTransactionOut, status_code=status.HTTP_201_CREATED)
def record_transaction(
    transaction_data: ClientTransactionCreate,
    db: Session = Depends(get_db),
    current_user: CurrentUser = Depends(has_role(["ClientUser", "JuniorAssociate"]))
):
    """
    Client or assigned associate endpoint: Records a new financial transaction into the client's ledger.
    """
    # Enforce security: Get the account ID scoped to the current user
    try:
        account_id = get_client_account_id(db, current_user)
    except HTTPException:
        # IFS Staff must be explicitly assigned to the client account for data entry
        raise HTTPException(status_code=403, detail="Not authorized to perform client data entry.")

    db_transaction = ClientTransaction(
        **transaction_data.model_dump(),
        account_id=account_id,
        recorded_by_user_id=current_user.id
    )
    
    db.add(db_transaction)
    db.commit()
    db.refresh(db_transaction)
    return db_transaction


@router.get("/ledger", response_model=List[ClientTransactionOut])
def get_client_ledger(
    db: Session = Depends(get_db),
    current_user: CurrentUser = Depends(has_role(["ClientUser", "Partner", "Manager"]))
):
    """
    Retrieves the full list of transactions for the user's client account (the 'QuickBooks' ledger view).
    """
    if current_user.role == "ClientUser":
        try:
            account_id = get_client_account_id(db, current_user)
        except HTTPException:
             raise HTTPException(status_code=403, detail="Client account not yet established.")
    
    elif current_user.role in ["Partner", "Manager"]:
        # IFS Staff must use query parameters or a dedicated engagement-linked endpoint to select a client
        raise HTTPException(status_code=403, detail="IFS Staff must use the dedicated Report module to view client ledgers.")
    else:
        raise HTTPException(status_code=403, detail="Access denied.")
    
    transactions = db.query(ClientTransaction).filter(
        ClientTransaction.account_id == account_id
    ).order_by(ClientTransaction.transaction_date.desc()).all()
    
    return transactions

# api/client_accounting.py - Module 19 Update: Trial Balance Generation

# NOTE: Additional imports below are already covered above (absolute imports)
# from models import ClientAccount, ClientTransaction, Client, ChartOfAccount
# from schemas import (
#     ClientAccountCreate, ClientAccountOut, 
#     ClientTransactionCreate, ClientTransactionOut,
#     COAEntryCreate, COAEntryOut,
#     TrialBalanceOut, TrialBalanceLine # Import new schemas
# )
# ... (Existing router setup and security helpers) ...

# --- 1. CHART OF ACCOUNTS ENDPOINTS ---

@router.post("/accounts/{account_id}/coa", response_model=COAEntryOut, status_code=status.HTTP_201_CREATED)
def create_chart_of_account_entry(
    account_id: int,
    coa_data: COAEntryCreate,
    db: Session = Depends(get_db),
    current_user: CurrentUser = Depends(has_role(["Admin", "ClientUser"]))
):
    """Creates a new line item (e.g., '4000 Revenue') in the client's Chart of Accounts."""
    # Ensure COA is created for the correct client account
    if coa_data.client_account_id != account_id:
        raise HTTPException(status_code=400, detail="Mismatched account IDs.")
    
    db_coa = ChartOfAccount(**coa_data.model_dump())
    db.add(db_coa)
    db.commit()
    db.refresh(db_coa)
    return db_coa

# --- 2. TRIAL BALANCE GENERATION ---

@router.get("/accounts/{client_id}/trial_balance", response_model=TrialBalanceOut)
def generate_trial_balance(
    client_id: int,
    db: Session = Depends(get_db),
    current_user: CurrentUser = Depends(has_role(settings.ROLES))
):
    """
    Generates the Trial Balance for a client's accounting platform.
    This is the data source for the Audit Module.
    """
    # Find the Client's Account
    client_account = db.query(ClientAccount).filter(ClientAccount.client_id == client_id).first()
    if not client_account:
        raise HTTPException(status_code=404, detail="Client Accounting Platform not found.")

    # Core logic: Aggregate transactions by COA and calculate balances
    results = db.query(
        ChartOfAccount.account_number,
        ChartOfAccount.account_name,
        ChartOfAccount.account_type,
        ChartOfAccount.normal_balance,
        func.sum(ClientTransaction.amount).label('total_amount')
    ).join(ClientTransaction).filter(
        ClientTransaction.account_id == client_account.id
    ).group_by(
        ChartOfAccount.account_number, ChartOfAccount.account_name, ChartOfAccount.account_type, ChartOfAccount.normal_balance
    ).all()
    
    tb_lines: List[TrialBalanceLine] = []
    total_debits = 0.0
    total_credits = 0.0

    for res in results:
        amount = res.total_amount
        debit = 0.0
        credit = 0.0
        
        # Apply Normal Balance Rule for presentation
        if res.normal_balance == 'DEBIT':
            if amount >= 0:
                debit = amount
            else:
                credit = -amount # Debit accounts with negative amounts become credits
        else: # Normal Balance is CREDIT
            if amount >= 0:
                credit = amount
            else:
                debit = -amount # Credit accounts with negative amounts become debits

        total_debits += debit
        total_credits += credit
        
        tb_lines.append(TrialBalanceLine(
            account_number=res.account_number,
            account_name=res.account_name,
            account_type=res.account_type,
            normal_balance=res.normal_balance,
            debit_balance=round(debit, 2),
            credit_balance=round(credit, 2)
        ))

    return TrialBalanceOut(
        client_id=client_id,
        as_of_date=date.today(),
        lines=tb_lines,
        total_debits=round(total_debits, 2),
        total_credits=round(total_credits, 2)
    )