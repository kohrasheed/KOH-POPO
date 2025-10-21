from pydantic import BaseModel, Field
from datetime import datetime
from typing import Optional, List, Dict, Any
from enum import Enum

class SeverityLevel(str, Enum):
    LOW = "LOW"
    MEDIUM = "MEDIUM"
    HIGH = "HIGH"
    CRITICAL = "CRITICAL"

class RunStatus(str, Enum):
    QUEUED = "queued"
    RUNNING = "running"
    COMPLETED = "completed"
    FAILED = "failed"
    CANCELLED = "cancelled"

# Auth schemas
class UserLogin(BaseModel):
    username: str
    password: str

class UserCreate(BaseModel):
    username: str
    email: str
    password: str

class User(BaseModel):
    id: int
    username: str
    email: str
    is_active: bool
    is_admin: bool
    created_at: datetime

    class Config:
        from_attributes = True

class Token(BaseModel):
    access_token: str
    token_type: str

# Upload schemas
class CaptureResponse(BaseModel):
    capture_id: str
    filename: str
    project: str
    status: str
    created_at: datetime

# Scan schemas
class ScanRequest(BaseModel):
    capture_id: Optional[str] = None
    target_url: Optional[str] = None
    policy_id: str = "default"
    plugins: List[str] = Field(default_factory=lambda: ["sqlmap"])

class ScanResponse(BaseModel):
    run_id: str
    status: str
    created_at: datetime

class RunStatus(BaseModel):
    run_id: str
    status: RunStatus
    progress: Optional[int] = None
    started_at: Optional[datetime] = None
    completed_at: Optional[datetime] = None
    error_message: Optional[str] = None

# Finding schemas
class Evidence(BaseModel):
    type: str
    file_path: Optional[str] = None
    content: Optional[str] = None
    metadata: Dict[str, Any] = Field(default_factory=dict)

class Finding(BaseModel):
    finding_id: str
    run_id: str
    capture_id: Optional[str] = None
    title: str
    description: str
    severity: SeverityLevel
    cvss_score: Optional[float] = None
    tool: str
    confidence: Optional[float] = None
    evidence: List[Evidence] = Field(default_factory=list)
    reproduction_steps: List[str] = Field(default_factory=list)
    remediation: List[str] = Field(default_factory=list)
    status: str = "open"
    created_at: datetime
    updated_at: Optional[datetime] = None

    class Config:
        from_attributes = True

# Plugin schemas
class PluginInstallRequest(BaseModel):
    name: str
    source: str  # git repo, docker image, etc.
    version: Optional[str] = None

class Plugin(BaseModel):
    name: str
    version: str
    type: str
    capabilities: List[str]
    enabled: bool
    config_schema: Optional[Dict[str, Any]] = None

# Run listing schemas
class ScanRunSummary(BaseModel):
    run_id: str
    capture_id: Optional[str]
    target_url: Optional[str]
    status: RunStatus
    plugins: List[str]
    findings_count: int
    created_at: datetime
    completed_at: Optional[datetime]

    class Config:
        from_attributes = True