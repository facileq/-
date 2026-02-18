"""
SQLAlchemy Models for Social Network
Python/FastAPI Implementation
"""

from datetime import datetime
from typing import Optional, List
from uuid import UUID, uuid4

from sqlalchemy import (
    Column, String, Text, Boolean, DateTime, ForeignKey, CheckConstraint,
    UniqueConstraint, Index
)
from sqlalchemy.dialects.postgresql import UUID as PGUUID
from sqlalchemy.ext.declarative import declarative_base
from sqlalchemy.orm import relationship, backref
from sqlalchemy.sql import func

Base = declarative_base()


class User(Base):
    """User model"""
    __tablename__ = "users"

    id = Column(PGUUID(as_uuid=True), primary_key=True, default=uuid4, index=True)
    username = Column(String(50), unique=True, nullable=False, index=True)
    # Email больше не обязателен для регистрации/входа.
    # Оставляем колонку для будущего (и совместимости со старой схемой).
    email = Column(String(255), unique=True, nullable=True, index=True)
    password_hash = Column(String(255), nullable=False)
    bio = Column(Text, nullable=True)
    avatar_url = Column(String(500), nullable=True)
    is_active = Column(Boolean, default=True, nullable=False)
    is_verified = Column(Boolean, default=False, nullable=False)
    created_at = Column(DateTime(timezone=True), server_default=func.now(), nullable=False)
    updated_at = Column(DateTime(timezone=True), server_default=func.now(), 
                        onupdate=func.now(), nullable=False)
    last_seen_at = Column(DateTime(timezone=True), nullable=True)

    # Relationships
    posts = relationship("Post", back_populates="user", cascade="all, delete-orphan")
    likes = relationship("Like", back_populates="user", cascade="all, delete-orphan")
    comments = relationship("Comment", back_populates="user", cascade="all, delete-orphan")
    
    # Follow relationships
    following = relationship(
        "Follow",
        foreign_keys="Follow.follower_id",
        back_populates="follower",
        cascade="all, delete-orphan"
    )
    followers = relationship(
        "Follow",
        foreign_keys="Follow.following_id",
        back_populates="following",
        cascade="all, delete-orphan"
    )
    
    # Messages
    sent_messages = relationship("Message", foreign_keys="Message.sender_id", 
                                back_populates="sender", cascade="all, delete-orphan")
    conversations_as_user1 = relationship("Conversation", foreign_keys="Conversation.user1_id",
                                          back_populates="user1", cascade="all, delete-orphan")
    conversations_as_user2 = relationship("Conversation", foreign_keys="Conversation.user2_id",
                                        back_populates="user2", cascade="all, delete-orphan")
    
    # Notifications
    notifications = relationship("Notification", foreign_keys="Notification.user_id",
                               back_populates="user", cascade="all, delete-orphan")
    triggered_notifications = relationship("Notification", foreign_keys="Notification.actor_id",
                                         back_populates="actor")

    def __repr__(self):
        return f"<User(id={self.id}, username={self.username})>"


class Post(Base):
    """Post model"""
    __tablename__ = "posts"

    id = Column(PGUUID(as_uuid=True), primary_key=True, default=uuid4, index=True)
    user_id = Column(PGUUID(as_uuid=True), ForeignKey("users.id", ondelete="CASCADE"), 
                     nullable=False, index=True)
    content = Column(Text, nullable=False)
    image_url = Column(String(500), nullable=True)
    video_url = Column(String(500), nullable=True)
    is_deleted = Column(Boolean, default=False, nullable=False)
    created_at = Column(DateTime(timezone=True), server_default=func.now(), nullable=False, index=True)
    updated_at = Column(DateTime(timezone=True), server_default=func.now(), 
                        onupdate=func.now(), nullable=False)

    # Relationships
    user = relationship("User", back_populates="posts")
    likes = relationship("Like", back_populates="post", cascade="all, delete-orphan")
    comments = relationship("Comment", back_populates="post", cascade="all, delete-orphan")

    __table_args__ = (
        CheckConstraint("char_length(content) > 0", name="posts_content_check"),
        CheckConstraint(
            "image_url IS NOT NULL OR video_url IS NOT NULL OR char_length(content) > 0",
            name="posts_media_check"
        ),
        Index("idx_posts_user_id", "user_id", "created_at"),
        Index("idx_posts_user_active", "user_id", "is_deleted"),
    )

    def __repr__(self):
        return f"<Post(id={self.id}, user_id={self.user_id})>"


class Like(Base):
    """Like model - Many-to-Many relationship between Users and Posts"""
    __tablename__ = "likes"

    id = Column(PGUUID(as_uuid=True), primary_key=True, default=uuid4)
    user_id = Column(PGUUID(as_uuid=True), ForeignKey("users.id", ondelete="CASCADE"), 
                     nullable=False, index=True)
    post_id = Column(PGUUID(as_uuid=True), ForeignKey("posts.id", ondelete="CASCADE"), 
                     nullable=False, index=True)
    created_at = Column(DateTime(timezone=True), server_default=func.now(), nullable=False)

    # Relationships
    user = relationship("User", back_populates="likes")
    post = relationship("Post", back_populates="likes")

    __table_args__ = (
        UniqueConstraint("user_id", "post_id", name="uq_likes_user_post"),
        Index("idx_likes_post_id", "post_id", "created_at"),
        Index("idx_likes_user_id", "user_id", "created_at"),
    )

    def __repr__(self):
        return f"<Like(user_id={self.user_id}, post_id={self.post_id})>"


class Comment(Base):
    """Comment model"""
    __tablename__ = "comments"

    id = Column(PGUUID(as_uuid=True), primary_key=True, default=uuid4)
    post_id = Column(PGUUID(as_uuid=True), ForeignKey("posts.id", ondelete="CASCADE"), 
                     nullable=False, index=True)
    user_id = Column(PGUUID(as_uuid=True), ForeignKey("users.id", ondelete="CASCADE"), 
                     nullable=False, index=True)
    parent_id = Column(PGUUID(as_uuid=True), ForeignKey("comments.id", ondelete="CASCADE"), 
                       nullable=True, index=True)
    content = Column(Text, nullable=False)
    is_deleted = Column(Boolean, default=False, nullable=False)
    created_at = Column(DateTime(timezone=True), server_default=func.now(), nullable=False)
    updated_at = Column(DateTime(timezone=True), server_default=func.now(), 
                        onupdate=func.now(), nullable=False)

    # Relationships
    post = relationship("Post", back_populates="comments")
    user = relationship("User", back_populates="comments")
    parent = relationship("Comment", remote_side=[id], backref="replies")

    __table_args__ = (
        CheckConstraint("char_length(content) > 0", name="comments_content_check"),
        Index("idx_comments_post_id", "post_id", "created_at"),
        Index("idx_comments_user_id", "user_id", "created_at"),
        Index("idx_comments_parent_id", "parent_id"),
    )

    def __repr__(self):
        return f"<Comment(id={self.id}, post_id={self.post_id})>"


class Follow(Base):
    """Follow model - Many-to-Many relationship between Users"""
    __tablename__ = "follows"

    id = Column(PGUUID(as_uuid=True), primary_key=True, default=uuid4)
    follower_id = Column(PGUUID(as_uuid=True), ForeignKey("users.id", ondelete="CASCADE"), 
                        nullable=False, index=True)
    following_id = Column(PGUUID(as_uuid=True), ForeignKey("users.id", ondelete="CASCADE"), 
                          nullable=False, index=True)
    created_at = Column(DateTime(timezone=True), server_default=func.now(), nullable=False)

    # Relationships
    follower = relationship("User", foreign_keys=[follower_id], back_populates="following")
    following = relationship("User", foreign_keys=[following_id], back_populates="followers")

    __table_args__ = (
        UniqueConstraint("follower_id", "following_id", name="uq_follows_follower_following"),
        CheckConstraint("follower_id != following_id", name="follows_no_self_follow"),
        Index("idx_follows_follower_id", "follower_id", "created_at"),
        Index("idx_follows_following_id", "following_id", "created_at"),
    )

    def __repr__(self):
        return f"<Follow(follower_id={self.follower_id}, following_id={self.following_id})>"


class Conversation(Base):
    """Conversation model for private messaging"""
    __tablename__ = "conversations"

    id = Column(PGUUID(as_uuid=True), primary_key=True, default=uuid4)
    user1_id = Column(PGUUID(as_uuid=True), ForeignKey("users.id", ondelete="CASCADE"), 
                     nullable=False, index=True)
    user2_id = Column(PGUUID(as_uuid=True), ForeignKey("users.id", ondelete="CASCADE"), 
                     nullable=False, index=True)
    last_message_at = Column(DateTime(timezone=True), server_default=func.now(), nullable=False, index=True)
    user1_deleted_at = Column(DateTime(timezone=True), nullable=True)
    user2_deleted_at = Column(DateTime(timezone=True), nullable=True)
    created_at = Column(DateTime(timezone=True), server_default=func.now(), nullable=False)

    # Relationships
    user1 = relationship("User", foreign_keys=[user1_id], back_populates="conversations_as_user1")
    user2 = relationship("User", foreign_keys=[user2_id], back_populates="conversations_as_user2")
    messages = relationship("Message", back_populates="conversation", cascade="all, delete-orphan")

    __table_args__ = (
        UniqueConstraint("user1_id", "user2_id", name="uq_conversations_users"),
        CheckConstraint("user1_id < user2_id", name="conversations_user_order"),
        Index("idx_conversations_user1", "user1_id", "last_message_at"),
        Index("idx_conversations_user2", "user2_id", "last_message_at"),
    )

    def __repr__(self):
        return f"<Conversation(id={self.id}, user1_id={self.user1_id}, user2_id={self.user2_id})>"


class Message(Base):
    """Message model for private messaging"""
    __tablename__ = "messages"

    id = Column(PGUUID(as_uuid=True), primary_key=True, default=uuid4)
    conversation_id = Column(PGUUID(as_uuid=True), ForeignKey("conversations.id", ondelete="CASCADE"), 
                            nullable=False, index=True)
    sender_id = Column(PGUUID(as_uuid=True), ForeignKey("users.id", ondelete="CASCADE"), 
                      nullable=False, index=True)
    content = Column(Text, nullable=False)
    is_read = Column(Boolean, default=False, nullable=False)
    read_at = Column(DateTime(timezone=True), nullable=True)
    is_deleted = Column(Boolean, default=False, nullable=False)
    created_at = Column(DateTime(timezone=True), server_default=func.now(), nullable=False, index=True)

    # Relationships
    conversation = relationship("Conversation", back_populates="messages")
    sender = relationship("User", foreign_keys=[sender_id], back_populates="sent_messages")

    __table_args__ = (
        CheckConstraint("char_length(content) > 0", name="messages_content_check"),
        Index("idx_messages_conversation_id", "conversation_id", "created_at"),
        Index("idx_messages_sender_id", "sender_id", "created_at"),
        Index("idx_messages_unread", "conversation_id", "is_read", "created_at"),
    )

    def __repr__(self):
        return f"<Message(id={self.id}, conversation_id={self.conversation_id})>"


class Notification(Base):
    """Notification model"""
    __tablename__ = "notifications"

    id = Column(PGUUID(as_uuid=True), primary_key=True, default=uuid4)
    user_id = Column(PGUUID(as_uuid=True), ForeignKey("users.id", ondelete="CASCADE"), 
                    nullable=False, index=True)
    type = Column(String(50), nullable=False)
    actor_id = Column(PGUUID(as_uuid=True), ForeignKey("users.id", ondelete="CASCADE"), 
                     nullable=True, index=True)
    target_type = Column(String(50), nullable=True)
    target_id = Column(PGUUID(as_uuid=True), nullable=True)
    is_read = Column(Boolean, default=False, nullable=False)
    read_at = Column(DateTime(timezone=True), nullable=True)
    created_at = Column(DateTime(timezone=True), server_default=func.now(), nullable=False, index=True)

    # Relationships
    user = relationship("User", foreign_keys=[user_id], back_populates="notifications")
    actor = relationship("User", foreign_keys=[actor_id], back_populates="triggered_notifications")

    __table_args__ = (
        CheckConstraint(
            "type IN ('like', 'comment', 'follow', 'message', 'mention', 'reply')",
            name="notifications_type_check"
        ),
        Index("idx_notifications_user_id", "user_id", "created_at"),
        Index("idx_notifications_user_unread", "user_id", "is_read", "created_at"),
        Index("idx_notifications_target", "target_type", "target_id"),
    )

    def __repr__(self):
        return f"<Notification(id={self.id}, user_id={self.user_id}, type={self.type})>"
