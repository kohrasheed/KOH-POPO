# Test Environment Configuration for Koh-Popo
# Used when Docker services are not available

import os

# Database Configuration (SQLite for testing)
DATABASE_URL = "sqlite:///./test_kohp.db"

# Redis Configuration (Mock for testing)
REDIS_URL = "redis://localhost:6379"  # Will use mock if not available

# JWT Configuration
JWT_SECRET = "test-secret-key-for-development-only"
JWT_ALGORITHM = "HS256"
JWT_EXPIRE_HOURS = 24

# File Storage
UPLOAD_DIR = "./test_uploads"
MAX_FILE_SIZE = 100 * 1024 * 1024  # 100MB

# Worker Configuration
WORKER_COUNT = 1
PLUGIN_TIMEOUT = 300  # 5 minutes for testing

# Logging
LOG_LEVEL = "INFO"

# Development flags
ENABLE_CORS = True
DEBUG_MODE = True

print("✅ Using test configuration with SQLite database")