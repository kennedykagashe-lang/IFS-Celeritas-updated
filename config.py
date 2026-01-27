# config.py
from pydantic_settings import BaseSettings

class Settings(BaseSettings):
    # Security Requirements
    SECRET_KEY: str = "YOUR_SUPER_SECURE_SECRET_KEY_FOR_JWT"
    ALGORITHM: str = "HS256"
    ACCESS_TOKEN_EXPIRE_MINUTES: int = 30 
    
    # Database Configuration
    DATABASE_URL: str = "sqlite:///./ifscms.db" 
    
    # Firm Specific Roles for RBAC
    ROLES: list = ['Admin', 'Partner', 'Manager', 'Senior Associate', 'Associate', 'Support Staff']
    
    # Bolt Business Integration
    BOLT_COMPANY_ID: str = "316195"
    BOLT_USERNAME: str = "kenedy.kagashe@ifs.co.tz"
    BOLT_PASSWORD: str = "rNF!DeRmbm.3vph"
    BOLT_RIDES_URL: str = "https://business.bolt.eu/company/316195/rides/orders"
    BOLT_STAFF_URL: str = "https://business.bolt.eu/company/316195/people/users"
    BOLT_ADMIN_URL: str = "https://business.bolt.eu/company/316195/people/administrators"

    class Config:
        env_file = ".env"

settings = Settings()