from pydantic_settings import BaseSettings
from typing import List
import os

class Settings(BaseSettings):
    # Server settings
    host: str = "0.0.0.0"
    port: int = 8000
    
    # Database
    database_url: str = "sqlite:///./test_kohp.db"
    
    # Redis
    redis_url: str = "redis://localhost:6379/0"
    
    # JWT
    jwt_secret: str = "your-secret-key-change-this-in-production"
    jwt_algorithm: str = "HS256"
    jwt_expiration_hours: int = 24
    
    # File storage
    artifact_storage_path: str = "./artifacts"
    max_file_size_mb: int = 10  # Reduced from 50MB for security
    
    # CORS - More restrictive and secure origins
    cors_origins: List[str] = [
        "http://localhost:3000",
        "http://127.0.0.1:3000",
        "http://localhost:8000", 
        "http://127.0.0.1:8000"
    ]
    
    # Security - Enhanced security settings
    allowed_file_extensions: List[str] = [".koh", ".json"]
    scan_timeout_minutes: int = 30
    max_concurrent_scans: int = 3  # Reduced from 5 to prevent resource exhaustion
    
    # Agent API Security
    agent_api_key: str = os.getenv("AGENT_API_KEY", "secure-change-in-production")
    require_agent_auth: bool = True
    
    # Rate Limiting
    rate_limit_requests_per_minute: int = 100
    rate_limit_burst: int = 200
    
    # Monitoring
    prometheus_enabled: bool = True
    prometheus_port: int = 9090
    
    class Config:
        env_file = ".env"
        env_prefix = "KOHP_"

_settings = None

def get_settings() -> Settings:
    global _settings
    if _settings is None:
        _settings = Settings()
    return _settings