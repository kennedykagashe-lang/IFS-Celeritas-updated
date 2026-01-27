# security.py - JWT, Hashing, and RBAC Implementation
from datetime import datetime, timedelta, timezone
from typing import Optional, List
from passlib.context import CryptContext
from jose import JWTError, jwt
from fastapi import Depends, HTTPException, status
from fastapi.security import OAuth2PasswordBearer
from sqlalchemy.orm import Session
from config import settings
from models import User
from schemas import TokenData
from database import get_db

pwd_context = CryptContext(schemes=["pbkdf2_sha256"], deprecated="auto")
oauth2_scheme = OAuth2PasswordBearer(tokenUrl="/api/v1/auth/token")


def verify_password(plain_password: str, hashed_password: str) -> bool:
	return pwd_context.verify(plain_password, hashed_password)


def get_password_hash(password: str) -> str:
	return pwd_context.hash(password)


def create_jwt_token(data: dict, expires_delta: Optional[timedelta] = None):
	to_encode = data.copy()
	if expires_delta:
		expire = datetime.now(timezone.utc) + expires_delta
	else:
		expire = datetime.now(timezone.utc) + timedelta(minutes=15)
	to_encode.update({"exp": int(expire.timestamp())})
	token = jwt.encode(to_encode, settings.SECRET_KEY, algorithm=settings.ALGORITHM)
	return token, expire


def get_user_by_email(db: Session, email: str):
	return db.query(User).filter(User.email == email).first()


def get_current_user(token: str = Depends(oauth2_scheme), db: Session = Depends(get_db)):
	credentials_exception = HTTPException(
		status_code=status.HTTP_401_UNAUTHORIZED,
		detail="Could not validate credentials",
		headers={"WWW-Authenticate": "Bearer"},
	)
	try:
		payload = jwt.decode(token, settings.SECRET_KEY, algorithms=[settings.ALGORITHM])
		email: str = payload.get("email")
		if email is None:
			raise credentials_exception
	except JWTError:
		raise credentials_exception
	user = get_user_by_email(db, email)
	if user is None:
		raise credentials_exception
	return user


def has_role(allowed_roles: List[str]):
	def role_checker(current_user: User = Depends(get_current_user)):
		# Allow if user's role is in allowed_roles or user is Admin
		if current_user.role not in allowed_roles and current_user.role != "Admin":
			raise HTTPException(status_code=status.HTTP_403_FORBIDDEN, detail="Operation not permitted for this role")
		return current_user

	return role_checker


def create_initial_admin_user(db: Session):
	# Create an initial admin user if none exists (development convenience)
	admin = db.query(User).filter(User.role == "Admin").first()
	if admin:
		return admin
	default_email = "admin@ifsceleritas.local"
	default_password = "adminpass"
	existing = get_user_by_email(db, default_email)
	if existing:
		return existing
	hashed = get_password_hash(default_password)
	new_admin = User(
		email=default_email,
		hashed_password=hashed,
		role="Admin",
		is_active=True,
		name="System Administrator",
		department="Administration"
	)
	db.add(new_admin)
	db.commit()
	db.refresh(new_admin)
	return new_admin