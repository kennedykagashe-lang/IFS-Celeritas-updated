# api/auth.py - Authentication & Authorization
from fastapi import APIRouter, Depends, HTTPException, status, Request
from fastapi.security import OAuth2PasswordRequestForm
from sqlalchemy.orm import Session
from datetime import timedelta
import logging

# Absolute imports from root modules
from database import get_db
from models import User
from schemas import Token
from security import verify_password, create_jwt_token, has_role
from config import settings
from error_handling import AuthenticationError, DatabaseError, FieldValidator
from input_validation import InputSanitizer
from rate_limiting import check_rate_limit

logger = logging.getLogger(__name__)

router = APIRouter()

@router.post("/token", response_model=Token)
async def login_for_access_token(
    request: Request,
    db: Session = Depends(get_db),
    form_data: OAuth2PasswordRequestForm = Depends(),
    rate_limit_info = Depends(lambda req: check_rate_limit(req, "auth.login"))
):
    """
    POST /api/v1/auth/token - Authenticates user and returns JWT token.
    
    Rate limited to 5 attempts per 60 seconds to prevent brute force attacks.
    """
    try:
        # Sanitize email input
        email = InputSanitizer.sanitize_string(form_data.username).lower()
        
        # Query user from database
        user = db.query(User).filter(User.email == email).first()
        if not user or not verify_password(form_data.password, user.hashed_password):
            logger.warning(f"Failed login attempt for email: {email}")
            raise AuthenticationError("Invalid email or password")
        
        # Create access token
        access_token_expires = timedelta(minutes=settings.ACCESS_TOKEN_EXPIRE_MINUTES)
        access_token, expiration_time = create_jwt_token(
            data={"email": user.email, "role": user.role}, 
            expires_delta=access_token_expires
        )
        
        logger.info(f"User logged in successfully: {user.email}")
        
        return Token(
            access_token=access_token, 
            token_type="bearer", 
            expires_in=int(expiration_time.timestamp()),
            refresh_token=access_token  # For now, using same token as refresh (placeholder)
        )
    
    except AuthenticationError:
        raise
    except Exception as e:
        logger.error(f"Login error: {str(e)}", exc_info=True)
        raise DatabaseError("login", str(e), "User")

@router.post("/register", status_code=status.HTTP_201_CREATED)
def create_user(user_data: dict, db: Session = Depends(get_db), current_user: User = Depends(has_role(["Admin", "Partner"]))):
    # ... (Rest of the function logic is unchanged)
    pass