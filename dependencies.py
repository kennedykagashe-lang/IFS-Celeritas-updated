# dependencies.py - Global Multi-Tenancy Enforcement

from fastapi import Depends, HTTPException, status, Request
from typing import Optional

# Assuming CurrentUser is extracted from JWT token and contains user_id and company_id
from security import User as CurrentUser, get_current_user # Must be imported from security module

# --- GLOBAL TENANCY DEPENDENCY ---

def get_current_company_id(
    current_user: CurrentUser = Depends(get_current_user) # Assumed function from security.py
) -> int:
    """
    Dependency that enforces company selection and returns the active company ID.
    This must be used in ALL read/write endpoints across ALL modules (Audit, Time, Docs, etc.).
    """
    if not hasattr(current_user, 'company_id') or not current_user.company_id:
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="User is not associated with any active company. Please complete setup."
        )
    
    # In a production system, this would also check if the Company ID is active/subscribed.
    
    return current_user.company_id