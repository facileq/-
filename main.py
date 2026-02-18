"""
FastAPI Application - Registration and Authentication Endpoints
FastAPI приложение - эндпоинты регистрации и аутентификации
"""

import os
from datetime import datetime
from fastapi import FastAPI, Depends, HTTPException, status
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import HTMLResponse, JSONResponse
from sqlalchemy.orm import Session
from sqlalchemy import or_
from sqlalchemy.exc import IntegrityError

from database import get_db, init_db
from models import User
from schemas import (
    UserRegister,
    UserLogin,
    UserResponse,
    TokenResponse,
    MessageResponse,
    ErrorResponse
)
from auth import (
    get_password_hash,
    verify_password,
    create_access_token,
    decode_access_token,
    get_user_id_from_token
)

# Initialize FastAPI app
app = FastAPI(
    title="SeaNet Social Network API",
    description="API for mini social network with registration and authentication",
    version="1.0.0"
)

# Configure CORS - разрешить запросы с фронтенда
# Для разработки разрешаем все источники, в продакшене укажите конкретные домены
cors_origins = [
    "http://localhost:8000",
    "http://localhost:3000",
    "http://localhost:8080",
    "http://127.0.0.1:8000",
    "http://127.0.0.1:3000",
    "http://127.0.0.1:8080",
]

# В режиме разработки разрешаем все источники
if os.getenv("DEBUG", "True").lower() == "true":
    cors_origins.append("*")

app.add_middleware(
    CORSMiddleware,
    allow_origins=cors_origins,
    allow_credentials=True,
    allow_methods=["GET", "POST", "PUT", "DELETE", "OPTIONS"],
    allow_headers=["*"],
    expose_headers=["*"],
)


# =====================================================
# Registration Endpoint
# =====================================================

@app.post("/register", response_model=TokenResponse, status_code=status.HTTP_201_CREATED)
def register(user_data: UserRegister, db: Session = Depends(get_db)):
    """
    Register a new user
    Регистрация нового пользователя
    
    - **username**: 3-50 characters, alphanumeric + underscore
    - **email**: Valid email address
    - **password**: Minimum 6 characters
    
    Returns JWT token and user data on success.
    """
    # Check if username already exists
    existing_user = db.query(User).filter(
        User.username == user_data.username
    ).first()
    
    if existing_user:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Username already exists",
            headers={"error_code": "USERNAME_EXISTS"}
        )
    
    # Check if email already exists
    existing_email = db.query(User).filter(
        User.email == user_data.email
    ).first()
    
    if existing_email:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Email already registered",
            headers={"error_code": "EMAIL_EXISTS"}
        )
    
    # Hash password
    hashed_password = get_password_hash(user_data.password)
    
    # Create new user
    new_user = User(
        username=user_data.username,
        email=user_data.email,
        password_hash=hashed_password,
        bio=None,
        avatar_url=None,
        is_active=True,
        is_verified=False
    )
    
    try:
        db.add(new_user)
        db.commit()
        db.refresh(new_user)
    except IntegrityError as e:
        db.rollback()
        # Check if it's a unique constraint violation
        error_msg = str(e.orig)
        if "username" in error_msg.lower():
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail="Username already exists",
                headers={"error_code": "USERNAME_EXISTS"}
            )
        elif "email" in error_msg.lower():
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail="Email already registered",
                headers={"error_code": "EMAIL_EXISTS"}
            )
        else:
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail="Database integrity error"
            )
    except Exception as e:
        db.rollback()
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=f"Failed to create user: {str(e)}"
        )
    
    # Create access token
    access_token = create_access_token(data={"sub": str(new_user.id)})
    
    # Return token and user data
    return TokenResponse(
        access_token=access_token,
        token_type="bearer",
        user=UserResponse.model_validate(new_user)  # Pydantic v2 syntax
    )


# =====================================================
# Login Endpoint
# =====================================================

@app.post("/login", response_model=TokenResponse)
def login(credentials: UserLogin, db: Session = Depends(get_db)):
    """
    Login user with username/email and password
    Вход пользователя по username/email и паролю
    
    - **username_or_email**: Username or email address
    - **password**: User password
    
    Returns JWT token and user data on success.
    """
    # Find user by username or email
    user = db.query(User).filter(
        or_(
            User.username == credentials.username_or_email,
            User.email == credentials.username_or_email
        )
    ).first()
    
    if not user:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Invalid username/email or password",
            headers={"WWW-Authenticate": "Bearer"}
        )
    
    # Check if user is active
    if not user.is_active:
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="User account is inactive"
        )
    
    # Verify password
    if not verify_password(credentials.password, user.password_hash):
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Invalid username/email or password",
            headers={"WWW-Authenticate": "Bearer"}
        )
    
    # Create access token
    access_token = create_access_token(data={"sub": str(user.id)})
    
    # Update last_seen_at
    try:
        user.last_seen_at = datetime.utcnow()
        db.commit()
    except Exception as e:
        db.rollback()
        # Log error but don't fail login
        print(f"Warning: Failed to update last_seen_at: {e}")
    
    # Return token and user data
    return TokenResponse(
        access_token=access_token,
        token_type="bearer",
        user=UserResponse.model_validate(user)  # Pydantic v2 syntax
    )


# =====================================================
# Protected Endpoint Example
# =====================================================

# Импорт dependency для защищенных эндпоинтов
try:
    from auth_dependency import get_current_user as get_current_user_dep
except ImportError:
    # Fallback: создаем простую версию
    from fastapi.security import HTTPBearer, HTTPAuthorizationCredentials
    security = HTTPBearer()
    
    def get_current_user_dep(
        credentials: HTTPAuthorizationCredentials = Depends(security),
        db: Session = Depends(get_db)
    ) -> User:
        token = credentials.credentials
        user_id = get_user_id_from_token(token)
        user = db.query(User).filter(User.id == user_id).first()
        if not user or not user.is_active:
            raise HTTPException(
                status_code=status.HTTP_401_UNAUTHORIZED,
                detail="Invalid authentication credentials"
            )
        return user

@app.get("/me", response_model=UserResponse)
def get_current_user_endpoint(
    current_user: User = Depends(get_current_user_dep),
):
    """
    Get current authenticated user
    Получить текущего аутентифицированного пользователя
    
    Requires: Authorization header with Bearer token
    Example: Authorization: Bearer <your_token>
    """
    return UserResponse.model_validate(current_user)


# =====================================================
# Health Check
# =====================================================

@app.get("/health")
def health_check(db: Session = Depends(get_db)):
    """Health check endpoint with database connection test"""
    try:
        # Test database connection
        db.execute("SELECT 1")
        return {
            "status": "ok",
            "message": "API is running",
            "database": "connected"
        }
    except Exception as e:
        return JSONResponse(
            status_code=status.HTTP_503_SERVICE_UNAVAILABLE,
            content={
                "status": "error",
                "message": "API is running but database connection failed",
                "database": "disconnected",
                "error": str(e) if app.debug else None
            }
        )


# =====================================================
# Initialize Database on Startup (Optional)
# =====================================================

@app.on_event("startup")
async def on_startup():
    """Initialize database tables on startup"""
    # В продакшене используйте Alembic миграции вместо этого!
    # Раскомментируйте следующую строку для автоматического создания таблиц при запуске
    # init_db()
    print("SeaNet API started successfully!")
    print("API Documentation available at: http://localhost:8000/docs")


@app.on_event("shutdown")
async def on_shutdown():
    """Cleanup on shutdown"""
    print("SeaNet API shutting down...")


# =====================================================
# Exception Handlers
# =====================================================

@app.exception_handler(HTTPException)
async def http_exception_handler(request, exc: HTTPException):
    """Custom HTTP exception handler"""
    return JSONResponse(
        status_code=exc.status_code,
        content={
            "detail": exc.detail,
            "error_code": exc.headers.get("error_code") if exc.headers else None
        }
    )


@app.exception_handler(Exception)
async def general_exception_handler(request, exc: Exception):
    """General exception handler"""
    print(f"Unhandled exception: {exc}")
    return JSONResponse(
        status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
        content={
            "detail": "Internal server error",
            "error": str(exc) if app.debug else None
        }
    )


if __name__ == "__main__":
    import uvicorn
    # Run with: uvicorn main:app --reload --host 0.0.0.0 --port 8000
    uvicorn.run(app, host="0.0.0.0", port=8000)
