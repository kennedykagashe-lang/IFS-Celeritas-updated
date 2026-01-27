# Integration test for document metadata sync
from fastapi.testclient import TestClient
from main import app
from database import SessionLocal
from models import User, Client, Engagement, Document
from security import create_jwt_token

client = TestClient(app)
db = SessionLocal()

# 1. Create test user
user = User(email="testuser@example.com", hashed_password="fakehash", role="Partner")
db.add(user)
db.commit()
db.refresh(user)

# 2. Create test client
client_obj = Client(name="Test Client", is_deleted=False)
db.add(client_obj)
db.commit()
db.refresh(client_obj)

# 3. Create test engagement
engagement = Engagement(client_id=client_obj.id, service_type="Audit", status="Quality Control Complete")
db.add(engagement)
db.commit()
db.refresh(engagement)

# 4. Create test document
document = Document(engagement_id=engagement.id, filename="test.pdf", is_read=False)
db.add(document)
db.commit()
db.refresh(document)

token = create_jwt_token({"email": user.email, "role": user.role}, None)
headers = {"Authorization": f"Bearer {token}"}

# 5. Call sync endpoint
response = client.post("/api/v1/integration/sync/document_metadata", json={"document_id": document.id, "is_read": True}, headers=headers)

# 6. Check response and DB update
assert response.status_code == 200, response.text
db.refresh(document)
assert document.is_read is True
print("Integration test passed.")

db.close()
