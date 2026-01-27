"""
Chat & Calling Module - API Router
Implements messaging, voice/video calling, presence tracking, and document sharing
"""
from fastapi import APIRouter, Depends, HTTPException, Query, WebSocket, WebSocketDisconnect, UploadFile, File
from sqlalchemy.orm import Session
from sqlalchemy import and_, or_, desc, func
from datetime import datetime, timedelta
from typing import List, Optional
import json
import uuid

from database import get_db
from models import (
    User, ChatRoom, ChatRoomMember, ChatMessage, ChatAttachment, 
    DirectMessage, CallLog, UserPresence, ChatReaction
)
from schemas import (
    UserPresenceBase, UserPresenceOut,
    ChatRoomBase, ChatRoomCreate, ChatRoomUpdate, ChatRoomOut, ChatRoomDetailOut,
    ChatMessageBase, ChatMessageCreate, ChatMessageUpdate, ChatMessageOut,
    ChatAttachmentBase, ChatAttachmentCreate, ChatAttachmentOut,
    DirectMessageBase, DirectMessageCreate, DirectMessageOut,
    CallLogBase, CallLogCreate, CallLogUpdate, CallLogOut,
    ChatReactionBase, ChatReactionCreate, ChatReactionOut,
    ChatRoomMemberOut, ConversationThreadOut, ChatDashboardOut
)
from security import has_role
from config import settings

router = APIRouter(prefix="/api/v1/chat", tags=["Chat & Calling"])

# WebSocket connection manager for real-time features
class ConnectionManager:
    def __init__(self):
        self.active_connections: dict = {}
    
    async def connect(self, user_id: int, websocket: WebSocket):
        await websocket.accept()
        if user_id not in self.active_connections:
            self.active_connections[user_id] = []
        self.active_connections[user_id].append(websocket)
    
    async def disconnect(self, user_id: int, websocket: WebSocket):
        if user_id in self.active_connections:
            self.active_connections[user_id].remove(websocket)
            if not self.active_connections[user_id]:
                del self.active_connections[user_id]
    
    async def broadcast_to_user(self, user_id: int, message: dict):
        if user_id in self.active_connections:
            for connection in self.active_connections[user_id]:
                try:
                    await connection.send_json(message)
                except:
                    pass
    
    async def broadcast_to_room(self, room_id: int, message: dict, db: Session):
        """Broadcast to all users in a room"""
        members = db.query(ChatRoomMember).filter(
            and_(ChatRoomMember.room_id == room_id, ChatRoomMember.is_active_member == True)
        ).all()
        
        for member in members:
            await self.broadcast_to_user(member.user_id, message)

manager = ConnectionManager()


# ===== PRESENCE ENDPOINTS =====

@router.get("/presence/{user_id}", response_model=UserPresenceOut)
def get_user_presence(
    user_id: int,
    db: Session = Depends(get_db),
    current_user: User = Depends(has_role(["Admin", "Partner", "Manager", "Senior Associate", "Associate", "Support Staff"]))
):
    """Get user's current presence status"""
    presence = db.query(UserPresence).filter(UserPresence.user_id == user_id).first()
    if not presence:
        raise HTTPException(status_code=404, detail="User presence not found")
    return presence


@router.put("/presence/{user_id}", response_model=UserPresenceOut)
def update_user_presence(
    user_id: int,
    presence_data: UserPresenceBase,
    db: Session = Depends(get_db),
    current_user: User = Depends(has_role(["Admin", "Partner", "Manager", "Senior Associate", "Associate", "Support Staff"]))
):
    """Update user's presence status"""
    if current_user.id != user_id and current_user.role != "Admin":
        raise HTTPException(status_code=403, detail="Cannot update other users' presence")
    
    presence = db.query(UserPresence).filter(UserPresence.user_id == user_id).first()
    if not presence:
        presence = UserPresence(
            user_id=user_id,
            status=presence_data.status,
            status_message=presence_data.status_message,
            device_type=presence_data.device_type,
            last_activity=datetime.utcnow(),
            came_online_at=datetime.utcnow() if presence_data.status == "ONLINE" else None
        )
        db.add(presence)
    else:
        presence.status = presence_data.status
        presence.status_message = presence_data.status_message
        presence.device_type = presence_data.device_type
        presence.last_activity = datetime.utcnow()
        if presence_data.status == "ONLINE":
            presence.came_online_at = datetime.utcnow()
    
    db.commit()
    db.refresh(presence)
    return presence


@router.get("/presence/online-users", response_model=List[UserPresenceOut])
def get_online_users(
    db: Session = Depends(get_db),
    current_user: User = Depends(has_role(["Admin", "Partner", "Manager", "Senior Associate", "Associate", "Support Staff"]))
):
    """Get all currently online users"""
    online_users = db.query(UserPresence).filter(UserPresence.status == "ONLINE").all()
    return online_users


@router.post("/presence/{user_id}/away")
def mark_user_away(
    user_id: int,
    reason: Optional[str] = None,
    estimated_return: Optional[datetime] = None,
    db: Session = Depends(get_db),
    current_user: User = Depends(has_role(["Admin", "Partner", "Manager", "Senior Associate", "Associate", "Support Staff"]))
):
    """Mark user as away"""
    if current_user.id != user_id and current_user.role != "Admin":
        raise HTTPException(status_code=403, detail="Cannot update other users' presence")
    
    presence = db.query(UserPresence).filter(UserPresence.user_id == user_id).first()
    if not presence:
        presence = UserPresence(user_id=user_id, status="AWAY")
        db.add(presence)
    
    presence.status = "AWAY"
    presence.is_away_reason = reason
    presence.estimated_return = estimated_return
    presence.last_activity = datetime.utcnow()
    
    db.commit()
    db.refresh(presence)
    return {"message": "User marked as away", "presence": UserPresenceOut.from_orm(presence).model_dump()}


@router.post("/presence/{user_id}/busy")
def mark_user_busy(
    user_id: int,
    is_in_call: bool = False,
    is_in_meeting: bool = False,
    db: Session = Depends(get_db),
    current_user: User = Depends(has_role(["Admin", "Partner", "Manager", "Senior Associate", "Associate", "Support Staff"]))
):
    """Mark user as busy"""
    if current_user.id != user_id and current_user.role != "Admin":
        raise HTTPException(status_code=403, detail="Cannot update other users' presence")
    
    presence = db.query(UserPresence).filter(UserPresence.user_id == user_id).first()
    if not presence:
        presence = UserPresence(user_id=user_id, status="BUSY")
        db.add(presence)
    
    presence.status = "BUSY"
    presence.is_in_call = is_in_call
    presence.is_in_meeting = is_in_meeting
    presence.last_activity = datetime.utcnow()
    
    db.commit()
    db.refresh(presence)
    return {"message": "User marked as busy", "presence": UserPresenceOut.from_orm(presence).model_dump()}


@router.post("/presence/{user_id}/online")
def mark_user_online(
    user_id: int,
    device_type: Optional[str] = None,
    db: Session = Depends(get_db),
    current_user: User = Depends(has_role(["Admin", "Partner", "Manager", "Senior Associate", "Associate", "Support Staff"]))
):
    """Mark user as online"""
    if current_user.id != user_id and current_user.role != "Admin":
        raise HTTPException(status_code=403, detail="Cannot update other users' presence")
    
    presence = db.query(UserPresence).filter(UserPresence.user_id == user_id).first()
    if not presence:
        presence = UserPresence(
            user_id=user_id,
            status="ONLINE",
            device_type=device_type,
            came_online_at=datetime.utcnow()
        )
        db.add(presence)
    else:
        presence.status = "ONLINE"
        presence.device_type = device_type
        presence.came_online_at = datetime.utcnow()
        presence.went_offline_at = None
    
    presence.last_activity = datetime.utcnow()
    
    db.commit()
    db.refresh(presence)
    return {"message": "User marked as online", "presence": UserPresenceOut.from_orm(presence).model_dump()}


# ===== CHAT ROOM ENDPOINTS =====

@router.post("/rooms", response_model=ChatRoomOut)
def create_chat_room(
    room_data: ChatRoomCreate,
    db: Session = Depends(get_db),
    current_user: User = Depends(has_role(["Admin", "Partner", "Manager", "Senior Associate", "Associate"]))
):
    """Create a new chat room"""
    room_code = f"ROOM-{datetime.now().strftime('%Y')}-{str(uuid.uuid4())[:8].upper()}"
    
    new_room = ChatRoom(
        room_code=room_code,
        room_name=room_data.room_name,
        description=room_data.description,
        room_type=room_data.room_type,
        created_by_user_id=current_user.id,
        created_date=datetime.utcnow(),
        allow_document_sharing=room_data.allow_document_sharing,
        allow_voice_calls=room_data.allow_voice_calls,
        allow_video_calls=room_data.allow_video_calls,
        is_public=room_data.is_public,
        requires_approval=room_data.requires_approval,
        notification_level="ALL"
    )
    db.add(new_room)
    db.flush()
    
    # Add creator as owner
    creator_membership = ChatRoomMember(
        room_id=new_room.id,
        user_id=current_user.id,
        member_role="OWNER",
        joined_date=datetime.utcnow(),
        is_active_member=True
    )
    db.add(creator_membership)
    db.commit()
    db.refresh(new_room)
    
    return new_room


@router.get("/rooms", response_model=List[ChatRoomOut])
def list_user_rooms(
    skip: int = Query(0, ge=0),
    limit: int = Query(10, ge=1, le=100),
    room_type: Optional[str] = None,
    db: Session = Depends(get_db),
    current_user: User = Depends(has_role(["Admin", "Partner", "Manager", "Senior Associate", "Associate", "Support Staff"]))
):
    """List user's chat rooms"""
    query = db.query(ChatRoom).join(
        ChatRoomMember,
        ChatRoom.id == ChatRoomMember.room_id
    ).filter(
        and_(
            ChatRoomMember.user_id == current_user.id,
            ChatRoomMember.is_active_member == True,
            ChatRoom.is_deleted == False
        )
    )
    
    if room_type:
        query = query.filter(ChatRoom.room_type == room_type)
    
    rooms = query.order_by(desc(ChatRoom.last_message_date)).offset(skip).limit(limit).all()
    return rooms


@router.get("/rooms/{room_id}", response_model=ChatRoomDetailOut)
def get_room_details(
    room_id: int,
    db: Session = Depends(get_db),
    current_user: User = Depends(has_role(["Admin", "Partner", "Manager", "Senior Associate", "Associate", "Support Staff"]))
):
    """Get detailed chat room information"""
    room = db.query(ChatRoom).filter(ChatRoom.id == room_id, ChatRoom.is_deleted == False).first()
    if not room:
        raise HTTPException(status_code=404, detail="Chat room not found")
    
    # Check membership
    membership = db.query(ChatRoomMember).filter(
        and_(ChatRoomMember.room_id == room_id, ChatRoomMember.user_id == current_user.id)
    ).first()
    
    if not membership and room.room_type == "PRIVATE":
        raise HTTPException(status_code=403, detail="Access denied to this room")
    
    members = db.query(ChatRoomMember).filter(
        ChatRoomMember.room_id == room_id
    ).all()
    
    recent_messages = db.query(ChatMessage).filter(
        and_(ChatMessage.room_id == room_id, ChatMessage.is_deleted == False)
    ).order_by(desc(ChatMessage.sent_date)).limit(20).all()
    
    return {
        "id": room.id,
        "room_code": room.room_code,
        "room_name": room.room_name,
        "description": room.description,
        "room_type": room.room_type,
        "created_date": room.created_date,
        "last_message_date": room.last_message_date,
        "member_count": len(members),
        "members": [ChatRoomMemberOut.from_orm(m) for m in members],
        "recent_messages": [ChatMessageOut.from_orm(m) for m in reversed(recent_messages)]
    }


@router.put("/rooms/{room_id}", response_model=ChatRoomOut)
def update_chat_room(
    room_id: int,
    room_data: ChatRoomUpdate,
    db: Session = Depends(get_db),
    current_user: User = Depends(has_role(["Admin", "Partner", "Manager"]))
):
    """Update chat room settings"""
    room = db.query(ChatRoom).filter(ChatRoom.id == room_id).first()
    if not room:
        raise HTTPException(status_code=404, detail="Chat room not found")
    
    # Check if user is room owner or admin
    membership = db.query(ChatRoomMember).filter(
        and_(ChatRoomMember.room_id == room_id, ChatRoomMember.user_id == current_user.id)
    ).first()
    
    if not membership and current_user.role != "Admin":
        raise HTTPException(status_code=403, detail="Only room owner can update settings")
    
    if membership and membership.member_role not in ["OWNER", "ADMIN"]:
        raise HTTPException(status_code=403, detail="Insufficient permissions")
    
    # Update fields
    if room_data.room_name:
        room.room_name = room_data.room_name
    if room_data.description is not None:
        room.description = room_data.description
    if room_data.allow_document_sharing is not None:
        room.allow_document_sharing = room_data.allow_document_sharing
    if room_data.allow_voice_calls is not None:
        room.allow_voice_calls = room_data.allow_voice_calls
    if room_data.allow_video_calls is not None:
        room.allow_video_calls = room_data.allow_video_calls
    if room_data.is_read_only is not None:
        room.is_read_only = room_data.is_read_only
    if room_data.notification_level:
        room.notification_level = room_data.notification_level
    
    db.commit()
    db.refresh(room)
    return room


@router.post("/rooms/{room_id}/members")
def add_room_member(
    room_id: int,
    user_id: int,
    member_role: str = "MEMBER",
    db: Session = Depends(get_db),
    current_user: User = Depends(has_role(["Admin", "Partner", "Manager"]))
):
    """Add user to chat room"""
    room = db.query(ChatRoom).filter(ChatRoom.id == room_id).first()
    if not room:
        raise HTTPException(status_code=404, detail="Chat room not found")
    
    # Check permissions
    membership = db.query(ChatRoomMember).filter(
        and_(ChatRoomMember.room_id == room_id, ChatRoomMember.user_id == current_user.id)
    ).first()
    
    if not membership and current_user.role != "Admin":
        raise HTTPException(status_code=403, detail="Not a member of this room")
    
    if membership and membership.member_role not in ["OWNER", "ADMIN"]:
        raise HTTPException(status_code=403, detail="Insufficient permissions to add members")
    
    # Check if already member
    existing = db.query(ChatRoomMember).filter(
        and_(ChatRoomMember.room_id == room_id, ChatRoomMember.user_id == user_id)
    ).first()
    
    if existing:
        if not existing.is_active_member:
            existing.is_active_member = True
            db.commit()
        return {"message": "User is now member of the room"}
    
    new_member = ChatRoomMember(
        room_id=room_id,
        user_id=user_id,
        member_role=member_role,
        joined_date=datetime.utcnow(),
        is_active_member=True
    )
    db.add(new_member)
    db.commit()
    
    return {"message": "User added to room", "member_id": new_member.id}


@router.get("/rooms/{room_id}/members", response_model=List[ChatRoomMemberOut])
def get_room_members(
    room_id: int,
    db: Session = Depends(get_db),
    current_user: User = Depends(has_role(["Admin", "Partner", "Manager", "Senior Associate", "Associate", "Support Staff"]))
):
    """Get room members"""
    room = db.query(ChatRoom).filter(ChatRoom.id == room_id).first()
    if not room:
        raise HTTPException(status_code=404, detail="Chat room not found")
    
    members = db.query(ChatRoomMember).filter(ChatRoomMember.room_id == room_id).all()
    return [ChatRoomMemberOut.from_orm(m) for m in members]


@router.delete("/rooms/{room_id}/members/{user_id}")
def remove_room_member(
    room_id: int,
    user_id: int,
    db: Session = Depends(get_db),
    current_user: User = Depends(has_role(["Admin", "Partner", "Manager"]))
):
    """Remove user from chat room"""
    membership = db.query(ChatRoomMember).filter(
        and_(ChatRoomMember.room_id == room_id, ChatRoomMember.user_id == user_id)
    ).first()
    
    if not membership:
        raise HTTPException(status_code=404, detail="Member not found in room")
    
    # Check permissions
    current_membership = db.query(ChatRoomMember).filter(
        and_(ChatRoomMember.room_id == room_id, ChatRoomMember.user_id == current_user.id)
    ).first()
    
    if not current_membership and current_user.role != "Admin":
        raise HTTPException(status_code=403, detail="Not a member of this room")
    
    if current_membership and current_membership.member_role not in ["OWNER", "ADMIN"]:
        raise HTTPException(status_code=403, detail="Insufficient permissions")
    
    membership.is_active_member = False
    membership.left_date = datetime.utcnow()
    db.commit()
    
    return {"message": "User removed from room"}


@router.post("/rooms/{room_id}/leave")
def leave_room(
    room_id: int,
    db: Session = Depends(get_db),
    current_user: User = Depends(has_role(["Admin", "Partner", "Manager", "Senior Associate", "Associate", "Support Staff"]))
):
    """Leave a chat room"""
    membership = db.query(ChatRoomMember).filter(
        and_(ChatRoomMember.room_id == room_id, ChatRoomMember.user_id == current_user.id)
    ).first()
    
    if not membership:
        raise HTTPException(status_code=404, detail="Not a member of this room")
    
    membership.is_active_member = False
    membership.left_date = datetime.utcnow()
    db.commit()
    
    return {"message": "Successfully left the room"}


# ===== MESSAGE ENDPOINTS =====

@router.post("/rooms/{room_id}/messages", response_model=ChatMessageOut)
def send_message(
    room_id: int,
    message_data: ChatMessageCreate,
    db: Session = Depends(get_db),
    current_user: User = Depends(has_role(["Admin", "Partner", "Manager", "Senior Associate", "Associate", "Support Staff"]))
):
    """Send message to chat room"""
    room = db.query(ChatRoom).filter(ChatRoom.id == room_id).first()
    if not room:
        raise HTTPException(status_code=404, detail="Chat room not found")
    
    if room.is_deleted:
        raise HTTPException(status_code=400, detail="Chat room is deleted")
    
    if room.is_read_only:
        raise HTTPException(status_code=403, detail="Room is read-only")
    
    # Check membership
    membership = db.query(ChatRoomMember).filter(
        and_(ChatRoomMember.room_id == room_id, ChatRoomMember.user_id == current_user.id)
    ).first()
    
    if not membership or not membership.is_active_member:
        raise HTTPException(status_code=403, detail="Not a member of this room")
    
    new_message = ChatMessage(
        room_id=room_id,
        sent_by_user_id=current_user.id,
        message_text=message_data.message_text,
        message_type=message_data.message_type,
        parent_message_id=message_data.parent_message_id,
        is_pinned=message_data.is_pinned,
        sent_date=datetime.utcnow(),
        mentioned_user_ids=message_data.mentioned_user_ids
    )
    db.add(new_message)
    
    # Update room's last message date
    room.last_message_date = datetime.utcnow()
    
    db.commit()
    db.refresh(new_message)
    
    return new_message


@router.get("/rooms/{room_id}/messages", response_model=List[ChatMessageOut])
def get_room_messages(
    room_id: int,
    skip: int = Query(0, ge=0),
    limit: int = Query(20, ge=1, le=100),
    db: Session = Depends(get_db),
    current_user: User = Depends(has_role(["Admin", "Partner", "Manager", "Senior Associate", "Associate", "Support Staff"]))
):
    """Get messages from a room (paginated, newest first)"""
    room = db.query(ChatRoom).filter(ChatRoom.id == room_id).first()
    if not room:
        raise HTTPException(status_code=404, detail="Chat room not found")
    
    # Check membership
    membership = db.query(ChatRoomMember).filter(
        and_(ChatRoomMember.room_id == room_id, ChatRoomMember.user_id == current_user.id)
    ).first()
    
    if not membership and room.room_type == "PRIVATE":
        raise HTTPException(status_code=403, detail="Access denied to this room")
    
    messages = db.query(ChatMessage).filter(
        and_(ChatMessage.room_id == room_id, ChatMessage.is_deleted == False)
    ).order_by(desc(ChatMessage.sent_date)).offset(skip).limit(limit).all()
    
    return list(reversed(messages))


@router.put("/messages/{message_id}", response_model=ChatMessageOut)
def edit_message(
    message_id: int,
    message_data: ChatMessageUpdate,
    db: Session = Depends(get_db),
    current_user: User = Depends(has_role(["Admin", "Partner", "Manager", "Senior Associate", "Associate", "Support Staff"]))
):
    """Edit a message"""
    message = db.query(ChatMessage).filter(ChatMessage.id == message_id).first()
    if not message:
        raise HTTPException(status_code=404, detail="Message not found")
    
    if message.sent_by_user_id != current_user.id and current_user.role != "Admin":
        raise HTTPException(status_code=403, detail="Can only edit your own messages")
    
    if message.is_deleted:
        raise HTTPException(status_code=400, detail="Cannot edit deleted message")
    
    # Store original text if not already stored
    if not message.original_text:
        message.original_text = message.message_text
    
    if message_data.message_text:
        message.message_text = message_data.message_text
        message.is_edited = True
        message.edited_date = datetime.utcnow()
        message.edited_count = (message.edited_count or 0) + 1
    
    if message_data.is_pinned is not None:
        message.is_pinned = message_data.is_pinned
    
    message.updated_at = datetime.utcnow()
    db.commit()
    db.refresh(message)
    
    return message


@router.delete("/messages/{message_id}")
def delete_message(
    message_id: int,
    deletion_reason: Optional[str] = None,
    db: Session = Depends(get_db),
    current_user: User = Depends(has_role(["Admin", "Partner", "Manager", "Senior Associate", "Associate", "Support Staff"]))
):
    """Soft delete a message"""
    message = db.query(ChatMessage).filter(ChatMessage.id == message_id).first()
    if not message:
        raise HTTPException(status_code=404, detail="Message not found")
    
    if message.sent_by_user_id != current_user.id and current_user.role != "Admin":
        raise HTTPException(status_code=403, detail="Can only delete your own messages")
    
    if message.is_deleted:
        raise HTTPException(status_code=400, detail="Message already deleted")
    
    message.is_deleted = True
    message.deleted_by_user_id = current_user.id
    message.deleted_date = datetime.utcnow()
    message.deletion_reason = deletion_reason
    
    db.commit()
    
    return {"message": "Message deleted successfully"}


@router.get("/rooms/{room_id}/pinned", response_model=List[ChatMessageOut])
def get_pinned_messages(
    room_id: int,
    db: Session = Depends(get_db),
    current_user: User = Depends(has_role(["Admin", "Partner", "Manager", "Senior Associate", "Associate", "Support Staff"]))
):
    """Get all pinned messages in a room"""
    messages = db.query(ChatMessage).filter(
        and_(
            ChatMessage.room_id == room_id,
            ChatMessage.is_pinned == True,
            ChatMessage.is_deleted == False
        )
    ).order_by(desc(ChatMessage.sent_date)).all()
    
    return messages


@router.post("/messages/{message_id}/reactions", response_model=ChatReactionOut)
def add_reaction(
    message_id: int,
    reaction_data: ChatReactionCreate,
    db: Session = Depends(get_db),
    current_user: User = Depends(has_role(["Admin", "Partner", "Manager", "Senior Associate", "Associate", "Support Staff"]))
):
    """Add emoji reaction to a message"""
    message = db.query(ChatMessage).filter(ChatMessage.id == message_id).first()
    if not message:
        raise HTTPException(status_code=404, detail="Message not found")
    
    if message.is_deleted:
        raise HTTPException(status_code=400, detail="Cannot react to deleted message")
    
    # Check if reaction already exists
    existing = db.query(ChatReaction).filter(
        and_(
            ChatReaction.message_id == message_id,
            ChatReaction.user_id == current_user.id,
            ChatReaction.reaction_emoji == reaction_data.reaction_emoji
        )
    ).first()
    
    if existing:
        return existing
    
    new_reaction = ChatReaction(
        message_id=message_id,
        user_id=current_user.id,
        reaction_emoji=reaction_data.reaction_emoji,
        reaction_type=reaction_data.reaction_type,
        created_date=datetime.utcnow()
    )
    db.add(new_reaction)
    
    # Increment reaction count
    message.reaction_count = (message.reaction_count or 0) + 1
    
    db.commit()
    db.refresh(new_reaction)
    
    return new_reaction


@router.get("/messages/{message_id}/reactions", response_model=List[ChatReactionOut])
def get_message_reactions(
    message_id: int,
    db: Session = Depends(get_db),
    current_user: User = Depends(has_role(["Admin", "Partner", "Manager", "Senior Associate", "Associate", "Support Staff"]))
):
    """Get all reactions on a message"""
    reactions = db.query(ChatReaction).filter(ChatReaction.message_id == message_id).all()
    return reactions


# ===== DOCUMENT/ATTACHMENT ENDPOINTS =====

@router.post("/messages/{message_id}/attachments", response_model=ChatAttachmentOut)
async def upload_attachment(
    message_id: int,
    file: UploadFile = File(...),
    document_type: Optional[str] = None,
    is_sensitive: bool = False,
    db: Session = Depends(get_db),
    current_user: User = Depends(has_role(["Admin", "Partner", "Manager", "Senior Associate", "Associate"]))
):
    """Upload file attachment to message"""
    message = db.query(ChatMessage).filter(ChatMessage.id == message_id).first()
    if not message:
        raise HTTPException(status_code=404, detail="Message not found")
    
    # Check room permissions
    room = db.query(ChatRoom).filter(ChatRoom.id == message.room_id).first()
    if not room.allow_document_sharing:
        raise HTTPException(status_code=403, detail="Document sharing not allowed in this room")
    
    # Read file
    content = await file.read()
    file_size_mb = len(content) / (1024 * 1024)
    
    if file_size_mb > 100:
        raise HTTPException(status_code=400, detail="File size exceeds 100MB limit")
    
    import hashlib
    file_hash = hashlib.sha256(content).hexdigest()
    
    # Create attachment (in production, upload to S3 or other storage)
    attachment = ChatAttachment(
        message_id=message_id,
        uploaded_by_user_id=current_user.id,
        file_name=file.filename,
        file_type=file.content_type or "application/octet-stream",
        file_extension=file.filename.split('.')[-1] if '.' in file.filename else "",
        mime_type=file.content_type or "application/octet-stream",
        file_size_mb=file_size_mb,
        file_url=f"/files/{uuid.uuid4()}.bin",
        file_hash=file_hash,
        storage_location="local",
        document_type=document_type,
        is_sensitive=is_sensitive,
        uploaded_date=datetime.utcnow()
    )
    db.add(attachment)
    
    # Update message
    message.has_attachments = True
    message.attachment_count = (message.attachment_count or 0) + 1
    
    db.commit()
    db.refresh(attachment)
    
    return attachment


@router.get("/attachments/{attachment_id}", response_model=ChatAttachmentOut)
def get_attachment(
    attachment_id: int,
    db: Session = Depends(get_db),
    current_user: User = Depends(has_role(["Admin", "Partner", "Manager", "Senior Associate", "Associate", "Support Staff"]))
):
    """Get attachment details"""
    attachment = db.query(ChatAttachment).filter(ChatAttachment.id == attachment_id).first()
    if not attachment:
        raise HTTPException(status_code=404, detail="Attachment not found")
    
    # Update download info
    attachment.download_count = (attachment.download_count or 0) + 1
    attachment.last_downloaded_by_user_id = current_user.id
    attachment.last_downloaded_date = datetime.utcnow()
    db.commit()
    
    return attachment


@router.get("/messages/{message_id}/attachments", response_model=List[ChatAttachmentOut])
def get_message_attachments(
    message_id: int,
    db: Session = Depends(get_db),
    current_user: User = Depends(has_role(["Admin", "Partner", "Manager", "Senior Associate", "Associate", "Support Staff"]))
):
    """Get all attachments in a message"""
    attachments = db.query(ChatAttachment).filter(ChatAttachment.message_id == message_id).all()
    return attachments


@router.get("/rooms/{room_id}/documents", response_model=List[ChatAttachmentOut])
def get_room_documents(
    room_id: int,
    skip: int = Query(0, ge=0),
    limit: int = Query(20, ge=1, le=100),
    db: Session = Depends(get_db),
    current_user: User = Depends(has_role(["Admin", "Partner", "Manager", "Senior Associate", "Associate", "Support Staff"]))
):
    """List all shared documents in a room"""
    documents = db.query(ChatAttachment).join(
        ChatMessage,
        ChatAttachment.message_id == ChatMessage.id
    ).filter(
        and_(ChatMessage.room_id == room_id, ChatMessage.is_deleted == False)
    ).order_by(desc(ChatAttachment.uploaded_date)).offset(skip).limit(limit).all()
    
    return documents


# ===== DIRECT MESSAGE ENDPOINTS =====

@router.post("/direct-messages", response_model=DirectMessageOut)
def send_direct_message(
    dm_data: DirectMessageCreate,
    db: Session = Depends(get_db),
    current_user: User = Depends(has_role(["Admin", "Partner", "Manager", "Senior Associate", "Associate", "Support Staff"]))
):
    """Send direct message to another user"""
    if dm_data.from_user_id != current_user.id and current_user.role != "Admin":
        raise HTTPException(status_code=403, detail="Can only send from your own account")
    
    # Check recipient exists
    recipient = db.query(User).filter(User.id == dm_data.to_user_id).first()
    if not recipient:
        raise HTTPException(status_code=404, detail="Recipient not found")
    
    dm = DirectMessage(
        from_user_id=dm_data.from_user_id,
        to_user_id=dm_data.to_user_id,
        message_text=dm_data.message_text,
        message_type=dm_data.message_type,
        sent_date=datetime.utcnow()
    )
    db.add(dm)
    db.commit()
    db.refresh(dm)
    
    return dm


@router.get("/direct-messages/{user_id}", response_model=List[DirectMessageOut])
def get_conversation(
    user_id: int,
    skip: int = Query(0, ge=0),
    limit: int = Query(20, ge=1, le=100),
    db: Session = Depends(get_db),
    current_user: User = Depends(has_role(["Admin", "Partner", "Manager", "Senior Associate", "Associate", "Support Staff"]))
):
    """Get conversation history with a user"""
    messages = db.query(DirectMessage).filter(
        or_(
            and_(DirectMessage.from_user_id == current_user.id, DirectMessage.to_user_id == user_id),
            and_(DirectMessage.from_user_id == user_id, DirectMessage.to_user_id == current_user.id)
        )
    ).order_by(desc(DirectMessage.sent_date)).offset(skip).limit(limit).all()
    
    return list(reversed(messages))


@router.get("/direct-messages", response_model=List[DirectMessageOut])
def list_direct_messages(
    skip: int = Query(0, ge=0),
    limit: int = Query(10, ge=1, le=100),
    db: Session = Depends(get_db),
    current_user: User = Depends(has_role(["Admin", "Partner", "Manager", "Senior Associate", "Associate", "Support Staff"]))
):
    """List all direct message conversations for current user"""
    messages = db.query(DirectMessage).filter(
        or_(
            DirectMessage.from_user_id == current_user.id,
            DirectMessage.to_user_id == current_user.id
        )
    ).order_by(desc(DirectMessage.sent_date)).offset(skip).limit(limit).all()
    
    return messages


@router.delete("/direct-messages/{message_id}")
def delete_direct_message(
    message_id: int,
    db: Session = Depends(get_db),
    current_user: User = Depends(has_role(["Admin", "Partner", "Manager", "Senior Associate", "Associate", "Support Staff"]))
):
    """Delete a direct message"""
    dm = db.query(DirectMessage).filter(DirectMessage.id == message_id).first()
    if not dm:
        raise HTTPException(status_code=404, detail="Message not found")
    
    # Mark as deleted by sender or recipient
    if dm.from_user_id == current_user.id:
        dm.is_deleted_by_sender = True
    elif dm.to_user_id == current_user.id:
        dm.is_deleted_by_recipient = True
    else:
        raise HTTPException(status_code=403, detail="Cannot delete other users' messages")
    
    db.commit()
    return {"message": "Message deleted"}


@router.get("/direct-messages/{user_id}/unread")
def get_unread_count(
    user_id: int,
    db: Session = Depends(get_db),
    current_user: User = Depends(has_role(["Admin", "Partner", "Manager", "Senior Associate", "Associate", "Support Staff"]))
):
    """Get unread message count with a user"""
    unread_count = db.query(DirectMessage).filter(
        and_(
            DirectMessage.to_user_id == current_user.id,
            DirectMessage.from_user_id == user_id,
            DirectMessage.is_read == False
        )
    ).count()
    
    return {"unread_count": unread_count}


# ===== CALL ENDPOINTS =====

@router.post("/calls/initiate", response_model=CallLogOut)
def initiate_call(
    call_data: CallLogCreate,
    db: Session = Depends(get_db),
    current_user: User = Depends(has_role(["Admin", "Partner", "Manager", "Senior Associate", "Associate"]))
):
    """Initiate a call"""
    if call_data.initiated_by_user_id != current_user.id and current_user.role != "Admin":
        raise HTTPException(status_code=403, detail="Cannot initiate call from other accounts")
    
    call_code = f"CALL-{datetime.now().strftime('%Y')}-{str(uuid.uuid4())[:8].upper()}"
    
    call = CallLog(
        call_code=call_code,
        call_type=call_data.call_type,
        call_direction=call_data.call_direction,
        initiated_by_user_id=call_data.initiated_by_user_id,
        initiated_with_user_id=call_data.initiated_with_user_id,
        room_id=call_data.room_id,
        status=call_data.status,
        initiated_date=datetime.utcnow(),
        call_notes=call_data.call_notes,
        is_recorded=call_data.is_recorded
    )
    db.add(call)
    db.commit()
    db.refresh(call)
    
    return call


@router.get("/calls/{call_id}", response_model=CallLogOut)
def get_call_details(
    call_id: int,
    db: Session = Depends(get_db),
    current_user: User = Depends(has_role(["Admin", "Partner", "Manager", "Senior Associate", "Associate", "Support Staff"]))
):
    """Get call details"""
    call = db.query(CallLog).filter(CallLog.id == call_id).first()
    if not call:
        raise HTTPException(status_code=404, detail="Call not found")
    
    return call


@router.put("/calls/{call_id}", response_model=CallLogOut)
def update_call(
    call_id: int,
    call_data: CallLogUpdate,
    db: Session = Depends(get_db),
    current_user: User = Depends(has_role(["Admin", "Partner", "Manager", "Senior Associate", "Associate"]))
):
    """Update call status (answer, end, etc.)"""
    call = db.query(CallLog).filter(CallLog.id == call_id).first()
    if not call:
        raise HTTPException(status_code=404, detail="Call not found")
    
    if call_data.status:
        call.status = call_data.status
    if call_data.answered_date:
        call.answered_date = call_data.answered_date
    if call_data.ended_date:
        call.ended_date = call_data.ended_date
        if call.answered_date:
            duration = (call_data.ended_date - call.answered_date).total_seconds()
            call.duration_seconds = int(duration)
    if call_data.audio_quality:
        call.audio_quality = call_data.audio_quality
    if call_data.video_quality:
        call.video_quality = call_data.video_quality
    if call_data.latency_ms:
        call.latency_ms = call_data.latency_ms
    if call_data.packet_loss_percentage:
        call.packet_loss_percentage = call_data.packet_loss_percentage
    
    db.commit()
    db.refresh(call)
    
    return call


@router.get("/calls/history", response_model=List[CallLogOut])
def get_call_history(
    skip: int = Query(0, ge=0),
    limit: int = Query(20, ge=1, le=100),
    call_type: Optional[str] = None,
    db: Session = Depends(get_db),
    current_user: User = Depends(has_role(["Admin", "Partner", "Manager", "Senior Associate", "Associate", "Support Staff"]))
):
    """Get user's call history"""
    query = db.query(CallLog).filter(
        or_(
            CallLog.initiated_by_user_id == current_user.id,
            CallLog.initiated_with_user_id == current_user.id
        )
    )
    
    if call_type:
        query = query.filter(CallLog.call_type == call_type)
    
    calls = query.order_by(desc(CallLog.initiated_date)).offset(skip).limit(limit).all()
    
    return calls


@router.post("/calls/{call_id}/quality-metrics")
def record_quality_metrics(
    call_id: int,
    audio_quality: Optional[str] = None,
    video_quality: Optional[str] = None,
    latency_ms: Optional[int] = None,
    packet_loss_percentage: Optional[float] = None,
    db: Session = Depends(get_db),
    current_user: User = Depends(has_role(["Admin", "Partner", "Manager", "Senior Associate", "Associate"]))
):
    """Record call quality metrics"""
    call = db.query(CallLog).filter(CallLog.id == call_id).first()
    if not call:
        raise HTTPException(status_code=404, detail="Call not found")
    
    if audio_quality:
        call.audio_quality = audio_quality
    if video_quality:
        call.video_quality = video_quality
    if latency_ms:
        call.latency_ms = latency_ms
    if packet_loss_percentage:
        call.packet_loss_percentage = packet_loss_percentage
    
    db.commit()
    
    return {"message": "Quality metrics recorded"}


# ===== SEARCH & FILTER ENDPOINTS =====

@router.get("/search")
def search_messages(
    query: str,
    room_id: Optional[int] = None,
    skip: int = Query(0, ge=0),
    limit: int = Query(20, ge=1, le=100),
    db: Session = Depends(get_db),
    current_user: User = Depends(has_role(["Admin", "Partner", "Manager", "Senior Associate", "Associate", "Support Staff"]))
):
    """Search messages by content"""
    search_query = db.query(ChatMessage).filter(
        ChatMessage.message_text.ilike(f"%{query}%"),
        ChatMessage.is_deleted == False
    )
    
    if room_id:
        search_query = search_query.filter(ChatMessage.room_id == room_id)
    
    results = search_query.order_by(desc(ChatMessage.sent_date)).offset(skip).limit(limit).all()
    
    return {"count": len(results), "results": [ChatMessageOut.from_orm(r) for r in results]}


@router.get("/search/documents")
def search_documents(
    query: str,
    skip: int = Query(0, ge=0),
    limit: int = Query(20, ge=1, le=100),
    db: Session = Depends(get_db),
    current_user: User = Depends(has_role(["Admin", "Partner", "Manager", "Senior Associate", "Associate", "Support Staff"]))
):
    """Search documents by name or type"""
    results = db.query(ChatAttachment).filter(
        or_(
            ChatAttachment.file_name.ilike(f"%{query}%"),
            ChatAttachment.document_type.ilike(f"%{query}%")
        )
    ).order_by(desc(ChatAttachment.uploaded_date)).offset(skip).limit(limit).all()
    
    return {"count": len(results), "results": [ChatAttachmentOut.from_orm(r) for r in results]}


# ===== DASHBOARD ENDPOINT =====

@router.get("/dashboard", response_model=ChatDashboardOut)
def get_chat_dashboard(
    db: Session = Depends(get_db),
    current_user: User = Depends(has_role(["Admin", "Partner", "Manager", "Senior Associate", "Associate", "Support Staff"]))
):
    """Get user's chat dashboard"""
    # Get user's active rooms
    active_rooms = db.query(ChatRoom).join(
        ChatRoomMember,
        ChatRoom.id == ChatRoomMember.room_id
    ).filter(
        and_(
            ChatRoomMember.user_id == current_user.id,
            ChatRoomMember.is_active_member == True,
            ChatRoom.is_deleted == False
        )
    ).order_by(desc(ChatRoom.last_message_date)).limit(10).all()
    
    # Get user's presence
    presence = db.query(UserPresence).filter(UserPresence.user_id == current_user.id).first()
    if not presence:
        presence = UserPresence(user_id=current_user.id, status="OFFLINE")
        db.add(presence)
        db.commit()
    
    # Get online contacts
    online_contacts = db.query(UserPresence).filter(UserPresence.status == "ONLINE").limit(20).all()
    
    # Get recent direct messages
    recent_dms = db.query(DirectMessage).filter(
        or_(
            DirectMessage.from_user_id == current_user.id,
            DirectMessage.to_user_id == current_user.id
        )
    ).order_by(desc(DirectMessage.sent_date)).limit(10).all()
    
    # Calculate total unread messages
    unread_count = db.query(DirectMessage).filter(
        and_(
            DirectMessage.to_user_id == current_user.id,
            DirectMessage.is_read == False
        )
    ).count()
    
    return {
        "active_rooms": [ChatRoomOut.from_orm(r) for r in active_rooms],
        "recent_conversations": [ChatRoomOut.from_orm(r) for r in active_rooms],
        "total_unread_messages": unread_count,
        "presence_status": UserPresenceOut.from_orm(presence),
        "online_contacts": [UserPresenceOut.from_orm(oc) for oc in online_contacts],
        "recent_direct_messages": [DirectMessageOut.from_orm(dm) for dm in recent_dms]
    }


# ===== WEBSOCKET ENDPOINT =====

@router.websocket("/ws/{user_id}")
async def websocket_endpoint(websocket: WebSocket, user_id: int):
    """WebSocket connection for real-time messaging and presence updates"""
    await manager.connect(user_id, websocket)
    try:
        while True:
            data = await websocket.receive_text()
            message_data = json.loads(data)
            
            # Route different message types
            message_type = message_data.get("type")
            
            if message_type == "presence_update":
                # Broadcast presence change to all users in common rooms
                await manager.broadcast_to_user(user_id, {
                    "type": "presence_changed",
                    "user_id": user_id,
                    "status": message_data.get("status"),
                    "timestamp": datetime.utcnow().isoformat()
                })
            
            elif message_type == "typing":
                # Broadcast typing indicator
                room_id = message_data.get("room_id")
                await manager.broadcast_to_room(room_id, {
                    "type": "user_typing",
                    "user_id": user_id,
                    "room_id": room_id,
                    "timestamp": datetime.utcnow().isoformat()
                }, None)
            
            elif message_type == "incoming_call":
                # Notify recipient of incoming call
                recipient_id = message_data.get("recipient_id")
                await manager.broadcast_to_user(recipient_id, {
                    "type": "call_incoming",
                    "caller_id": user_id,
                    "call_id": message_data.get("call_id"),
                    "call_type": message_data.get("call_type"),
                    "timestamp": datetime.utcnow().isoformat()
                })
            
            elif message_type == "call_answered":
                # Notify caller that call was answered
                caller_id = message_data.get("caller_id")
                await manager.broadcast_to_user(caller_id, {
                    "type": "call_answered",
                    "call_id": message_data.get("call_id"),
                    "timestamp": datetime.utcnow().isoformat()
                })
            
            elif message_type == "call_rejected":
                # Notify caller of rejection
                caller_id = message_data.get("caller_id")
                await manager.broadcast_to_user(caller_id, {
                    "type": "call_rejected",
                    "call_id": message_data.get("call_id"),
                    "timestamp": datetime.utcnow().isoformat()
                })
    
    except WebSocketDisconnect:
        await manager.disconnect(user_id, websocket)
