from sqlalchemy.orm import Session
from sqlalchemy import and_, desc
from passlib.context import CryptContext
from datetime import datetime
from typing import List, Optional
import uuid

from . import models, schemas

# Password hashing
pwd_context = CryptContext(schemes=["bcrypt"], deprecated="auto")

def verify_password(plain_password: str, hashed_password: str) -> bool:
    return pwd_context.verify(plain_password, hashed_password)

def get_password_hash(password: str) -> str:
    return pwd_context.hash(password)

# User CRUD operations
def get_user(db: Session, user_id: int) -> Optional[models.User]:
    return db.query(models.User).filter(models.User.id == user_id).first()

def get_user_by_id(db: Session, user_id: int) -> Optional[models.User]:
    return db.query(models.User).filter(models.User.id == user_id).first()

def get_user_by_username(db: Session, username: str) -> Optional[models.User]:
    return db.query(models.User).filter(models.User.username == username).first()

def create_user(db: Session, user: schemas.UserCreate) -> models.User:
    hashed_password = get_password_hash(user.password)
    db_user = models.User(
        username=user.username,
        email=user.email,
        hashed_password=hashed_password
    )
    db.add(db_user)
    db.commit()
    db.refresh(db_user)
    return db_user

def authenticate_user(db: Session, username: str, password: str) -> Optional[models.User]:
    user = get_user_by_username(db, username)
    if not user or not verify_password(password, user.hashed_password):
        return None
    return user

# Capture CRUD operations
def create_capture(
    db: Session,
    capture_id: str,
    filename: str,
    file_path: str,
    project: str,
    user_id: int,
    metadata: dict = None
) -> models.Capture:
    db_capture = models.Capture(
        capture_id=capture_id,
        filename=filename,
        file_path=file_path,
        project=project,
        user_id=user_id,
        meta_data=metadata or {}
    )
    db.add(db_capture)
    db.commit()
    db.refresh(db_capture)
    return db_capture

def get_capture(db: Session, capture_id: str) -> Optional[models.Capture]:
    return db.query(models.Capture).filter(models.Capture.capture_id == capture_id).first()

def get_user_captures(
    db: Session, 
    user_id: int, 
    project: Optional[str] = None,
    limit: int = 50, 
    offset: int = 0
) -> List[models.Capture]:
    query = db.query(models.Capture).filter(models.Capture.user_id == user_id)
    
    if project:
        query = query.filter(models.Capture.project == project)
    
    return query.order_by(desc(models.Capture.created_at)).offset(offset).limit(limit).all()

def get_captures(
    db: Session,
    project: Optional[str] = None,
    limit: int = 50,
    offset: int = 0
) -> List[models.Capture]:
    """Get all captures (not user-specific) for dashboard display"""
    query = db.query(models.Capture)
    
    if project:
        query = query.filter(models.Capture.project == project)
    
    return query.order_by(desc(models.Capture.created_at)).offset(offset).limit(limit).all()

# Scan Run CRUD operations
def create_scan_run(
    db: Session,
    run_id: str,
    user_id: int,
    capture_id: Optional[str] = None,
    target_url: Optional[str] = None,
    policy_id: str = "default",
    plugins: List[str] = None
) -> models.ScanRun:
    db_run = models.ScanRun(
        run_id=run_id,
        capture_id=capture_id,
        target_url=target_url,
        policy_id=policy_id,
        plugins=plugins or [],
        user_id=user_id
    )
    db.add(db_run)
    db.commit()
    db.refresh(db_run)
    return db_run

def get_scan_run(db: Session, run_id: str) -> Optional[models.ScanRun]:
    return db.query(models.ScanRun).filter(models.ScanRun.run_id == run_id).first()

def update_scan_run_status(
    db: Session,
    run_id: str,
    status: str,
    progress: Optional[int] = None,
    error_message: Optional[str] = None
) -> Optional[models.ScanRun]:
    db_run = get_scan_run(db, run_id)
    if not db_run:
        return None
    
    db_run.status = status
    if progress is not None:
        db_run.progress = progress
    if error_message:
        db_run.error_message = error_message
    
    if status == "running" and not db_run.started_at:
        db_run.started_at = datetime.utcnow()
    elif status in ["completed", "failed", "cancelled"]:
        db_run.completed_at = datetime.utcnow()
    
    db.commit()
    db.refresh(db_run)
    return db_run

def get_user_scan_runs(
    db: Session,
    user_id: int,
    project: Optional[str] = None,
    limit: int = 50,
    offset: int = 0
) -> List[models.ScanRun]:
    query = db.query(models.ScanRun).filter(models.ScanRun.user_id == user_id)
    
    if project:
        # Join with captures to filter by project
        query = query.join(models.Capture, models.ScanRun.capture_id == models.Capture.capture_id)
        query = query.filter(models.Capture.project == project)
    
    return query.order_by(desc(models.ScanRun.created_at)).offset(offset).limit(limit).all()

# Finding CRUD operations
def create_finding(
    db: Session,
    finding_id: str,
    run_id: str,
    title: str,
    severity: str,
    tool: str,
    capture_id: Optional[str] = None,
    description: Optional[str] = None,
    cvss_score: Optional[float] = None,
    confidence: Optional[float] = None,
    evidence: List[dict] = None,
    reproduction_steps: List[str] = None,
    remediation: List[str] = None
) -> models.Finding:
    db_finding = models.Finding(
        finding_id=finding_id,
        run_id=run_id,
        capture_id=capture_id,
        title=title,
        description=description,
        severity=severity,
        cvss_score=cvss_score,
        tool=tool,
        confidence=confidence,
        evidence=evidence or [],
        reproduction_steps=reproduction_steps or [],
        remediation=remediation or []
    )
    db.add(db_finding)
    db.commit()
    db.refresh(db_finding)
    return db_finding

def get_finding(db: Session, finding_id: str) -> Optional[models.Finding]:
    return db.query(models.Finding).filter(models.Finding.finding_id == finding_id).first()

def get_findings_by_run_id(db: Session, run_id: str) -> List[models.Finding]:
    return db.query(models.Finding).filter(models.Finding.run_id == run_id).all()

def update_finding_status(db: Session, finding_id: str, status: str) -> Optional[models.Finding]:
    db_finding = get_finding(db, finding_id)
    if not db_finding:
        return None
    
    db_finding.status = status
    db.commit()
    db.refresh(db_finding)
    return db_finding

# Plugin CRUD operations
def get_plugins(db: Session) -> List[models.Plugin]:
    return db.query(models.Plugin).filter(models.Plugin.enabled == True).all()

def get_plugin_by_name(db: Session, name: str) -> Optional[models.Plugin]:
    return db.query(models.Plugin).filter(models.Plugin.name == name).first()

def create_plugin(
    db: Session,
    name: str,
    version: str,
    type: str,
    capabilities: List[str],
    image_url: Optional[str] = None,
    config_schema: Optional[dict] = None
) -> models.Plugin:
    db_plugin = models.Plugin(
        name=name,
        version=version,
        type=type,
        capabilities=capabilities,
        image_url=image_url,
        config_schema=config_schema
    )
    db.add(db_plugin)
    db.commit()
    db.refresh(db_plugin)
    return db_plugin

# Audit logging
def create_audit_log(
    db: Session,
    action: str,
    user_id: Optional[int] = None,
    resource_type: Optional[str] = None,
    resource_id: Optional[str] = None,
    ip_address: Optional[str] = None,
    user_agent: Optional[str] = None,
    metadata: Optional[dict] = None
):
    db_log = models.AuditLog(
        user_id=user_id,
        action=action,
        resource_type=resource_type,
        resource_id=resource_id,
        ip_address=ip_address,
        user_agent=user_agent,
        meta_data=metadata or {}
    )
    db.add(db_log)
    db.commit()