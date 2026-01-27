# utils.py - Code Generation Utilities
from sqlalchemy.orm import Session
from datetime import datetime
import uuid
from models import Client

def generate_client_code(db: Session, client_name: str) -> str:
    """Generates a unique client code (e.g., IFS-NOVA-001)."""
    # Uses the first part of the client name and an incrementing counter
    base_name = "".join(filter(str.isalnum, client_name)).upper()[:4]
    if not base_name:
        base_name = "CLNT"
        
    # Get the count of existing clients to generate the suffix
    # Note: In a large system, this should use a dedicated sequence table for atomic counting.
    client_count = db.query(Client).count()
    
    unique_code = f"IFS-{base_name}-{client_count + 1:03d}"
    return unique_code

def generate_engagement_code(service_type: str, client_code: str) -> str:
    """
    Generates a specific engagement code based on service type, client code, and a unique identifier.
    Format: [ClientCode]-[ServicePrefix][YY]-[UUID] (e.g., IFS-NOVA-001-AUD25-A7B4)
    """
    prefix_map = {
        "Audit": "AUD",
        "Tax": "TAX",
        "Accounting/Bookkeeping": "ACC",
        "Advisory/Consulting": "ADV",
        "Time & Billing": "ADM", 
        "Other": "OTH"
    }
    
    prefix = prefix_map.get(service_type, "OTH")
    year = datetime.now().year % 100 # Last two digits of the year
    sequence = str(uuid.uuid4())[:4].upper() # 4-digit unique sequence
    
    return f"{client_code}-{prefix}{year}-{sequence}"