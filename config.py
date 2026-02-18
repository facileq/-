"""
Configuration Settings
Настройки конфигурации приложения
"""

import os
from typing import List

# Database Configuration
DATABASE_URL = os.getenv(
    "DATABASE_URL",
    "postgresql://postgres:password@localhost/social_network"
)

# Security Configuration
SECRET_KEY = os.getenv(
    "SECRET_KEY",
    "your-secret-key-change-this-in-production-use-env-variable-min-32-chars"
)
ALGORITHM = "HS256"
ACCESS_TOKEN_EXPIRE_MINUTES = 30 * 24 * 60  # 30 days

# CORS Configuration
CORS_ORIGINS: List[str] = [
    "http://localhost:8000",
    "http://localhost:3000",
    "http://localhost:8080",
    "http://127.0.0.1:8000",
    "http://127.0.0.1:3000",
    "http://127.0.0.1:8080",
    "file://",  # For local HTML files
]

# Development settings
DEBUG = os.getenv("DEBUG", "False").lower() == "true"

# API Configuration
API_V1_PREFIX = "/api/v1"
PROJECT_NAME = "SeaNet Social Network API"
VERSION = "1.0.0"
