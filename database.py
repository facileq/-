"""
Database Configuration
Настройка подключения к базе данных
"""

import os
from sqlalchemy import create_engine
from sqlalchemy.orm import sessionmaker, Session
from sqlalchemy.pool import NullPool
from sqlalchemy.exc import OperationalError

from models import Base

# Database URL - измените на свой
# В продакшене используйте переменную окружения DATABASE_URL
DATABASE_URL = os.getenv(
    "DATABASE_URL",
    "postgresql://postgres:password@localhost/social_network"
)

# Create engine
# Для разработки можно использовать NullPool, для продакшена лучше connection pool
engine = create_engine(
    DATABASE_URL,
    poolclass=NullPool,  # Можно заменить на pool_size=20 для продакшена
    echo=True  # Логировать SQL запросы (отключить в продакшене)
)

# Create session factory
SessionLocal = sessionmaker(autocommit=False, autoflush=False, bind=engine)


def get_db() -> Session:
    """
    Dependency to get database session
    Dependency для получения сессии базы данных
    
    Usage in FastAPI:
        @app.get("/users")
        def get_users(db: Session = Depends(get_db)):
            ...
    """
    db = SessionLocal()
    try:
        yield db
    finally:
        db.close()


def init_db():
    """
    Initialize database (create all tables)
    Инициализация базы данных (создание всех таблиц)
    
    Внимание: В продакшене используйте Alembic для миграций!
    """
    try:
        Base.metadata.create_all(bind=engine)
        print("✓ Database tables created successfully!")
        return True
    except OperationalError as e:
        print(f"✗ Database connection error: {e}")
        print(f"  Please check your DATABASE_URL: {DATABASE_URL}")
        return False
    except Exception as e:
        print(f"✗ Error creating tables: {e}")
        return False


if __name__ == "__main__":
    # Run this script to create tables
    init_db()
