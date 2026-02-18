"""
Pydantic Schemas for Request/Response Validation
Схемы для валидации запросов и ответов
"""

from datetime import datetime
from typing import Optional
from uuid import UUID

from pydantic import BaseModel, EmailStr, Field, validator


# =====================================================
# Registration Schemas
# =====================================================

class UserRegister(BaseModel):
    """Schema for user registration request"""
    username: str = Field(..., min_length=3, max_length=50, description="Username (3-50 characters)")
    email: EmailStr = Field(..., description="Valid email address")
    password: str = Field(..., min_length=6, max_length=100, description="Password (min 6 characters)")

    @validator('username')
    def validate_username(cls, v):
        """Validate username format"""
        if not v.isalnum() and '_' not in v:
            raise ValueError('Username must contain only letters, numbers, and underscores')
        if v.startswith('_') or v.endswith('_'):
            raise ValueError('Username cannot start or end with underscore')
        return v.lower()  # Normalize to lowercase

    class Config:
        schema_extra = {
            "example": {
                "username": "johndoe",
                "email": "john@example.com",
                "password": "securepassword123"
            }
        }


class UserLogin(BaseModel):
    """Schema for user login request"""
    username_or_email: str = Field(..., description="Username or email")
    password: str = Field(..., description="Password")

    class Config:
        schema_extra = {
            "example": {
                "username_or_email": "johndoe",
                "password": "securepassword123"
            }
        }


# =====================================================
# Response Schemas
# =====================================================

class UserResponse(BaseModel):
    """Schema for user data in responses (without sensitive info)"""
    id: UUID
    username: str
    email: str
    bio: Optional[str] = None
    avatar_url: Optional[str] = None
    is_active: bool
    is_verified: bool
    created_at: datetime
    updated_at: datetime

    class Config:
        from_attributes = True  # For SQLAlchemy models (Pydantic v2)
        schema_extra = {
            "example": {
                "id": "123e4567-e89b-12d3-a456-426614174000",
                "username": "johndoe",
                "email": "john@example.com",
                "bio": "Marine enthusiast",
                "avatar_url": None,
                "is_active": True,
                "is_verified": False,
                "created_at": "2024-01-01T00:00:00Z",
                "updated_at": "2024-01-01T00:00:00Z"
            }
        }


class TokenResponse(BaseModel):
    """Schema for authentication token response"""
    access_token: str
    token_type: str = "bearer"
    user: UserResponse

    class Config:
        schema_extra = {
            "example": {
                "access_token": "eyJhbGciOiJIUzI1NiIsInR5cCI6IkpXVCJ9...",
                "token_type": "bearer",
                "user": {
                    "id": "123e4567-e89b-12d3-a456-426614174000",
                    "username": "johndoe",
                    "email": "john@example.com"
                }
            }
        }


class MessageResponse(BaseModel):
    """Schema for simple message responses"""
    message: str
    success: bool = True

    class Config:
        schema_extra = {
            "example": {
                "message": "User registered successfully",
                "success": True
            }
        }


class ErrorResponse(BaseModel):
    """Schema for error responses"""
    detail: str
    error_code: Optional[str] = None

    class Config:
        schema_extra = {
            "example": {
                "detail": "Username already exists",
                "error_code": "USERNAME_EXISTS"
            }
        }
