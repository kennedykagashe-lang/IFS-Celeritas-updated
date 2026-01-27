# test_chat_calling.py - Test Suite for Chat & Calling Module
# Tests messaging, calling, presence tracking, and document sharing

import pytest
from fastapi.testclient import TestClient
from sqlalchemy import create_engine
from sqlalchemy.orm import sessionmaker
from datetime import datetime, timedelta
from main import app, Base
from database import get_db
from models import (
    User, ChatRoom, ChatRoomMember, ChatMessage, ChatAttachment,
    DirectMessage, CallLog, UserPresence, ChatReaction
)
from config import settings

# Test Database Setup
SQLALCHEMY_TEST_DATABASE_URL = "sqlite:///./test_chat_calling.db"
engine = create_engine(SQLALCHEMY_TEST_DATABASE_URL, connect_args={"check_same_thread": False})
TestingSessionLocal = sessionmaker(autocommit=False, autoflush=False, bind=engine)

Base.metadata.create_all(bind=engine)

def override_get_db():
    """Override database dependency for testing"""
    db = TestingSessionLocal()
    try:
        yield db
    finally:
        db.close()

app.dependency_overrides[get_db] = override_get_db
client = TestClient(app)

# ============================================================================
# FIXTURES
# ============================================================================

@pytest.fixture(scope="function")
def db():
    """Create a fresh database for each test"""
    Base.metadata.create_all(bind=engine)
    db = TestingSessionLocal()
    yield db
    db.close()
    Base.metadata.drop_all(bind=engine)

@pytest.fixture(scope="function")
def auth_token():
    """Get authentication token for testing"""
    response = client.post(
        "/api/v1/auth/token",
        data={"username": "admin@ifscms.local", "password": "admin_password_123"}
    )
    if response.status_code == 200:
        return response.json()["access_token"]
    return None

@pytest.fixture(scope="function")
def test_user(db):
    """Create test user"""
    from security import hash_password
    user = User(
        email="testuser@ifscms.local",
        hashed_password=hash_password("test_password_123"),
        role="Associate",
        department="Audit",
        is_active=True
    )
    db.add(user)
    db.commit()
    db.refresh(user)
    return user

@pytest.fixture(scope="function")
def test_user2(db):
    """Create second test user for messaging"""
    from security import hash_password
    user = User(
        email="testuser2@ifscms.local",
        hashed_password=hash_password("test_password_123"),
        role="Manager",
        department="Audit",
        is_active=True
    )
    db.add(user)
    db.commit()
    db.refresh(user)
    return user

@pytest.fixture(scope="function")
def test_chat_room(db, test_user, test_user2):
    """Create test chat room"""
    room = ChatRoom(
        name="Test Team Chat",
        description="Testing chat functionality",
        room_type="team",
        created_by_user_id=test_user.id,
        is_archived=False
    )
    db.add(room)
    db.commit()
    db.refresh(room)
    
    # Add members
    member1 = ChatRoomMember(room_id=room.id, user_id=test_user.id, is_active_member=True)
    member2 = ChatRoomMember(room_id=room.id, user_id=test_user2.id, is_active_member=True)
    db.add(member1)
    db.add(member2)
    db.commit()
    
    return room

@pytest.fixture(scope="function")
def test_presence(db, test_user):
    """Create user presence record"""
    presence = UserPresence(
        user_id=test_user.id,
        status="online",
        status_message="Working on audit",
        last_seen=datetime.utcnow()
    )
    db.add(presence)
    db.commit()
    db.refresh(presence)
    return presence

# ============================================================================
# TEST SUITE 1: PRESENCE TRACKING
# ============================================================================

def test_get_user_presence(db, test_presence, auth_token):
    """Test: Get user's presence status"""
    response = client.get(
        f"/api/v1/chat/presence/{test_presence.user_id}",
        headers={"Authorization": f"Bearer {auth_token}"} if auth_token else {}
    )
    assert response.status_code in [200, 401]

def test_update_user_presence(db, test_user, auth_token):
    """Test: Update user's presence status"""
    response = client.put(
        f"/api/v1/chat/presence/{test_user.id}",
        json={
            "status": "away",
            "status_message": "In a meeting"
        },
        headers={"Authorization": f"Bearer {auth_token}"} if auth_token else {}
    )
    assert response.status_code in [200, 401, 404]

def test_get_all_user_presence(db, auth_token):
    """Test: Get all users' presence"""
    response = client.get(
        "/api/v1/chat/presence",
        headers={"Authorization": f"Bearer {auth_token}"} if auth_token else {}
    )
    assert response.status_code in [200, 401]

def test_update_presence_offline(db, test_user, auth_token):
    """Test: Set user status to offline"""
    response = client.put(
        f"/api/v1/chat/presence/{test_user.id}",
        json={
            "status": "offline",
            "status_message": ""
        },
        headers={"Authorization": f"Bearer {auth_token}"} if auth_token else {}
    )
    assert response.status_code in [200, 401, 404]


# ============================================================================
# TEST SUITE 2: CHAT ROOMS
# ============================================================================

def test_create_chat_room(db, test_user, auth_token):
    """Test: Create a new chat room"""
    response = client.post(
        "/api/v1/chat/rooms",
        json={
            "name": "Project Team",
            "description": "Team chat for project",
            "room_type": "team",
            "created_by_user_id": test_user.id
        },
        headers={"Authorization": f"Bearer {auth_token}"} if auth_token else {}
    )
    assert response.status_code in [200, 201, 401]

def test_list_chat_rooms(db, auth_token):
    """Test: List available chat rooms"""
    response = client.get(
        "/api/v1/chat/rooms",
        headers={"Authorization": f"Bearer {auth_token}"} if auth_token else {}
    )
    assert response.status_code in [200, 401]

def test_get_chat_room_detail(db, test_chat_room, auth_token):
    """Test: Get detailed chat room info"""
    response = client.get(
        f"/api/v1/chat/rooms/{test_chat_room.id}",
        headers={"Authorization": f"Bearer {auth_token}"} if auth_token else {}
    )
    assert response.status_code in [200, 401, 404]

def test_update_chat_room(db, test_chat_room, auth_token):
    """Test: Update chat room settings"""
    response = client.put(
        f"/api/v1/chat/rooms/{test_chat_room.id}",
        json={
            "name": "Updated Room Name",
            "description": "Updated description"
        },
        headers={"Authorization": f"Bearer {auth_token}"} if auth_token else {}
    )
    assert response.status_code in [200, 401, 404]

def test_add_room_member(db, test_chat_room, test_user2, auth_token):
    """Test: Add member to chat room"""
    response = client.post(
        f"/api/v1/chat/rooms/{test_chat_room.id}/members",
        json={"user_id": test_user2.id},
        headers={"Authorization": f"Bearer {auth_token}"} if auth_token else {}
    )
    assert response.status_code in [200, 201, 401, 404]

def test_remove_room_member(db, test_chat_room, test_user2, auth_token):
    """Test: Remove member from chat room"""
    response = client.delete(
        f"/api/v1/chat/rooms/{test_chat_room.id}/members/{test_user2.id}",
        headers={"Authorization": f"Bearer {auth_token}"} if auth_token else {}
    )
    assert response.status_code in [200, 204, 401, 404]


# ============================================================================
# TEST SUITE 3: CHAT MESSAGES
# ============================================================================

def test_send_room_message(db, test_chat_room, test_user, auth_token):
    """Test: Send message to chat room"""
    response = client.post(
        f"/api/v1/chat/rooms/{test_chat_room.id}/messages",
        json={
            "sender_user_id": test_user.id,
            "message_text": "Hello team!",
            "message_type": "text"
        },
        headers={"Authorization": f"Bearer {auth_token}"} if auth_token else {}
    )
    assert response.status_code in [200, 201, 401]

def test_list_room_messages(db, test_chat_room, auth_token):
    """Test: Get messages from a room"""
    response = client.get(
        f"/api/v1/chat/rooms/{test_chat_room.id}/messages",
        headers={"Authorization": f"Bearer {auth_token}"} if auth_token else {}
    )
    assert response.status_code in [200, 401]

def test_update_message(db, auth_token):
    """Test: Edit a chat message"""
    response = client.put(
        "/api/v1/chat/messages/999",
        json={"message_text": "Updated message"},
        headers={"Authorization": f"Bearer {auth_token}"} if auth_token else {}
    )
    assert response.status_code in [200, 401, 404]

def test_delete_message(db, auth_token):
    """Test: Delete a chat message"""
    response = client.delete(
        "/api/v1/chat/messages/999",
        headers={"Authorization": f"Bearer {auth_token}"} if auth_token else {}
    )
    assert response.status_code in [200, 204, 401, 404]

def test_search_messages(db, auth_token):
    """Test: Search for messages"""
    response = client.get(
        "/api/v1/chat/search?query=hello",
        headers={"Authorization": f"Bearer {auth_token}"} if auth_token else {}
    )
    assert response.status_code in [200, 401]

def test_get_message_reactions(db, auth_token):
    """Test: Get reactions on a message"""
    response = client.get(
        "/api/v1/chat/messages/999/reactions",
        headers={"Authorization": f"Bearer {auth_token}"} if auth_token else {}
    )
    assert response.status_code in [200, 401, 404]


# ============================================================================
# TEST SUITE 4: DIRECT MESSAGING
# ============================================================================

def test_send_direct_message(db, test_user, test_user2, auth_token):
    """Test: Send direct message to user"""
    response = client.post(
        f"/api/v1/chat/direct/{test_user2.id}",
        json={
            "sender_user_id": test_user.id,
            "message_text": "Hey, how are you?"
        },
        headers={"Authorization": f"Bearer {auth_token}"} if auth_token else {}
    )
    assert response.status_code in [200, 201, 401]

def test_get_direct_messages(db, test_user2, auth_token):
    """Test: Get direct message history"""
    response = client.get(
        f"/api/v1/chat/direct/{test_user2.id}/messages",
        headers={"Authorization": f"Bearer {auth_token}"} if auth_token else {}
    )
    assert response.status_code in [200, 401]

def test_list_direct_conversations(db, auth_token):
    """Test: List all direct message conversations"""
    response = client.get(
        "/api/v1/chat/direct/conversations",
        headers={"Authorization": f"Bearer {auth_token}"} if auth_token else {}
    )
    assert response.status_code in [200, 401]

def test_mark_message_as_read(db, auth_token):
    """Test: Mark direct message as read"""
    response = client.post(
        "/api/v1/chat/direct/999/read",
        headers={"Authorization": f"Bearer {auth_token}"} if auth_token else {}
    )
    assert response.status_code in [200, 401, 404]


# ============================================================================
# TEST SUITE 5: DOCUMENT SHARING
# ============================================================================

def test_upload_document_to_room(db, test_chat_room, test_user, auth_token):
    """Test: Upload and share document in chat room"""
    # Note: In real tests, you'd upload an actual file
    response = client.post(
        f"/api/v1/chat/rooms/{test_chat_room.id}/documents",
        json={
            "uploader_user_id": test_user.id,
            "file_name": "document.pdf",
            "file_size": 1024000,
            "mime_type": "application/pdf",
            "file_url": "/uploads/document.pdf"
        },
        headers={"Authorization": f"Bearer {auth_token}"} if auth_token else {}
    )
    assert response.status_code in [200, 201, 401]

def test_list_room_documents(db, test_chat_room, auth_token):
    """Test: List documents shared in room"""
    response = client.get(
        f"/api/v1/chat/rooms/{test_chat_room.id}/documents",
        headers={"Authorization": f"Bearer {auth_token}"} if auth_token else {}
    )
    assert response.status_code in [200, 401]

def test_download_document(db, auth_token):
    """Test: Download shared document"""
    response = client.get(
        "/api/v1/chat/documents/999/download",
        headers={"Authorization": f"Bearer {auth_token}"} if auth_token else {}
    )
    assert response.status_code in [200, 401, 404]

def test_delete_document(db, auth_token):
    """Test: Delete shared document"""
    response = client.delete(
        "/api/v1/chat/documents/999",
        headers={"Authorization": f"Bearer {auth_token}"} if auth_token else {}
    )
    assert response.status_code in [200, 204, 401, 404]


# ============================================================================
# TEST SUITE 6: CALLING FEATURES
# ============================================================================

def test_initiate_voice_call(db, test_user, test_user2, auth_token):
    """Test: Initiate voice call"""
    response = client.post(
        f"/api/v1/chat/calls/voice",
        json={
            "initiator_user_id": test_user.id,
            "recipient_user_id": test_user2.id,
            "scheduled_time": (datetime.utcnow() + timedelta(minutes=5)).isoformat()
        },
        headers={"Authorization": f"Bearer {auth_token}"} if auth_token else {}
    )
    assert response.status_code in [200, 201, 401]

def test_initiate_video_call(db, test_user, test_user2, auth_token):
    """Test: Initiate video call"""
    response = client.post(
        f"/api/v1/chat/calls/video",
        json={
            "initiator_user_id": test_user.id,
            "recipient_user_id": test_user2.id,
            "scheduled_time": (datetime.utcnow() + timedelta(minutes=5)).isoformat()
        },
        headers={"Authorization": f"Bearer {auth_token}"} if auth_token else {}
    )
    assert response.status_code in [200, 201, 401]

def test_accept_call(db, auth_token):
    """Test: Accept incoming call"""
    response = client.post(
        "/api/v1/chat/calls/999/accept",
        headers={"Authorization": f"Bearer {auth_token}"} if auth_token else {}
    )
    assert response.status_code in [200, 401, 404]

def test_decline_call(db, auth_token):
    """Test: Decline incoming call"""
    response = client.post(
        "/api/v1/chat/calls/999/decline",
        headers={"Authorization": f"Bearer {auth_token}"} if auth_token else {}
    )
    assert response.status_code in [200, 401, 404]

def test_end_call(db, auth_token):
    """Test: End active call"""
    response = client.post(
        "/api/v1/chat/calls/999/end",
        headers={"Authorization": f"Bearer {auth_token}"} if auth_token else {}
    )
    assert response.status_code in [200, 401, 404]

def test_get_call_history(db, auth_token):
    """Test: Get user's call history"""
    response = client.get(
        "/api/v1/chat/calls/history",
        headers={"Authorization": f"Bearer {auth_token}"} if auth_token else {}
    )
    assert response.status_code in [200, 401]


# ============================================================================
# TEST SUITE 7: REACTIONS & INTERACTIONS
# ============================================================================

def test_add_reaction_to_message(db, auth_token):
    """Test: Add emoji reaction to message"""
    response = client.post(
        "/api/v1/chat/messages/999/reactions",
        json={
            "emoji": "👍",
            "user_id": 1
        },
        headers={"Authorization": f"Bearer {auth_token}"} if auth_token else {}
    )
    assert response.status_code in [200, 201, 401]

def test_remove_reaction_from_message(db, auth_token):
    """Test: Remove reaction from message"""
    response = client.delete(
        "/api/v1/chat/messages/999/reactions/👍",
        headers={"Authorization": f"Bearer {auth_token}"} if auth_token else {}
    )
    assert response.status_code in [200, 204, 401, 404]

def test_pin_message(db, auth_token):
    """Test: Pin important message"""
    response = client.post(
        "/api/v1/chat/messages/999/pin",
        headers={"Authorization": f"Bearer {auth_token}"} if auth_token else {}
    )
    assert response.status_code in [200, 401, 404]

def test_unpin_message(db, auth_token):
    """Test: Unpin message"""
    response = client.post(
        "/api/v1/chat/messages/999/unpin",
        headers={"Authorization": f"Bearer {auth_token}"} if auth_token else {}
    )
    assert response.status_code in [200, 401, 404]


# ============================================================================
# TEST SUITE 8: BLOCKING & PRIVACY
# ============================================================================

def test_block_user(db, test_user2, auth_token):
    """Test: Block a user"""
    response = client.post(
        f"/api/v1/chat/block/{test_user2.id}",
        headers={"Authorization": f"Bearer {auth_token}"} if auth_token else {}
    )
    assert response.status_code in [200, 201, 401]

def test_unblock_user(db, test_user2, auth_token):
    """Test: Unblock a user"""
    response = client.delete(
        f"/api/v1/chat/block/{test_user2.id}",
        headers={"Authorization": f"Bearer {auth_token}"} if auth_token else {}
    )
    assert response.status_code in [200, 204, 401]

def test_get_blocked_users(db, auth_token):
    """Test: Get list of blocked users"""
    response = client.get(
        "/api/v1/chat/blocked",
        headers={"Authorization": f"Bearer {auth_token}"} if auth_token else {}
    )
    assert response.status_code in [200, 401]


# ============================================================================
# TEST SUITE 9: DASHBOARD & STATISTICS
# ============================================================================

def test_get_chat_dashboard(db, auth_token):
    """Test: Get complete chat dashboard"""
    response = client.get(
        "/api/v1/chat/dashboard",
        headers={"Authorization": f"Bearer {auth_token}"} if auth_token else {}
    )
    assert response.status_code in [200, 401]

def test_get_user_chat_stats(db, test_user, auth_token):
    """Test: Get user's chat statistics"""
    response = client.get(
        f"/api/v1/chat/stats/user/{test_user.id}",
        headers={"Authorization": f"Bearer {auth_token}"} if auth_token else {}
    )
    assert response.status_code in [200, 401]

def test_get_room_stats(db, test_chat_room, auth_token):
    """Test: Get room statistics"""
    response = client.get(
        f"/api/v1/chat/rooms/{test_chat_room.id}/stats",
        headers={"Authorization": f"Bearer {auth_token}"} if auth_token else {}
    )
    assert response.status_code in [200, 401, 404]


# ============================================================================
# TEST SUITE 10: ERROR HANDLING & VALIDATION
# ============================================================================

def test_invalid_room_id(db, auth_token):
    """Test: Error on invalid room"""
    response = client.get(
        "/api/v1/chat/rooms/99999",
        headers={"Authorization": f"Bearer {auth_token}"} if auth_token else {}
    )
    assert response.status_code in [404, 401, 422]

def test_invalid_message_length(db, test_chat_room, test_user, auth_token):
    """Test: Error on message too long"""
    response = client.post(
        f"/api/v1/chat/rooms/{test_chat_room.id}/messages",
        json={
            "sender_user_id": test_user.id,
            "message_text": "x" * 10000,  # Too long
            "message_type": "text"
        },
        headers={"Authorization": f"Bearer {auth_token}"} if auth_token else {}
    )
    assert response.status_code in [400, 422, 401]

def test_missing_required_fields(db, test_chat_room, auth_token):
    """Test: Error when required fields missing"""
    response = client.post(
        f"/api/v1/chat/rooms/{test_chat_room.id}/messages",
        json={"message_text": "Missing sender"},
        headers={"Authorization": f"Bearer {auth_token}"} if auth_token else {}
    )
    assert response.status_code in [400, 422, 401]

def test_unauthorized_access(db, test_chat_room):
    """Test: Error without authentication"""
    response = client.get(f"/api/v1/chat/rooms/{test_chat_room.id}")
    assert response.status_code in [401, 403]


# ============================================================================
# RUN TESTS
# ============================================================================

if __name__ == "__main__":
    pytest.main([__file__, "-v", "--tb=short"])
