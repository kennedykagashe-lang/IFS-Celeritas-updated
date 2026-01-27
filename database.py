# database.py
from sqlalchemy import create_engine
from sqlalchemy.ext.declarative import declarative_base
from sqlalchemy.orm import sessionmaker
from typing import Dict, Any, List
from uuid import uuid4
from config import settings # Use absolute import for top-level package layout

# Database engine initialization
engine = create_engine(settings.DATABASE_URL, connect_args={"check_same_thread": False})
SessionLocal = sessionmaker(autocommit=False, autoflush=False, bind=engine)

# Base class for declarative class definitions (Models)
Base = declarative_base()

# Dependency to get the database session (used in API routes)
def get_db():
    db = SessionLocal()
    try:
        yield db
    finally:
        db.close()