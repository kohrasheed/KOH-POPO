from sqlalchemy import Column, Integer, String, DateTime, Boolean, Text, JSON, ForeignKey, Float
from sqlalchemy.ext.declarative import declarative_base
from sqlalchemy.orm import relationship
from datetime import datetime

Base = declarative_base()

class User(Base):
    __tablename__ = "users"
    
    id = Column(Integer, primary_key=True, index=True)
    username = Column(String, unique=True, index=True, nullable=False)
    email = Column(String, unique=True, index=True, nullable=False)
    hashed_password = Column(String, nullable=False)
    is_active = Column(Boolean, default=True)
    is_admin = Column(Boolean, default=False)
    created_at = Column(DateTime, default=datetime.utcnow)
    updated_at = Column(DateTime, default=datetime.utcnow, onupdate=datetime.utcnow)
    
    # Relationships
    captures = relationship("Capture", back_populates="user")
    scan_runs = relationship("ScanRun", back_populates="user")

class Capture(Base):
    __tablename__ = "captures"
    
    id = Column(Integer, primary_key=True, index=True)
    capture_id = Column(String, unique=True, index=True, nullable=False)
    filename = Column(String, nullable=False)
    file_path = Column(String, nullable=False)
    project = Column(String, index=True, nullable=False)
    user_id = Column(Integer, ForeignKey("users.id"), nullable=False)
    meta_data = Column(JSON)
    created_at = Column(DateTime, default=datetime.utcnow)
    
    # Relationships
    user = relationship("User", back_populates="captures")
    scan_runs = relationship("ScanRun", back_populates="capture")

class ScanRun(Base):
    __tablename__ = "scan_runs"
    
    id = Column(Integer, primary_key=True, index=True)
    run_id = Column(String, unique=True, index=True, nullable=False)
    capture_id = Column(String, ForeignKey("captures.capture_id"), nullable=True)
    target_url = Column(String, nullable=True)
    policy_id = Column(String, nullable=False, default="default")
    plugins = Column(JSON)  # List of plugin names
    status = Column(String, nullable=False, default="queued")  # queued, running, completed, failed, cancelled
    progress = Column(Integer, default=0)  # 0-100
    user_id = Column(Integer, ForeignKey("users.id"), nullable=False)
    started_at = Column(DateTime, nullable=True)
    completed_at = Column(DateTime, nullable=True)
    error_message = Column(Text, nullable=True)
    created_at = Column(DateTime, default=datetime.utcnow)
    updated_at = Column(DateTime, default=datetime.utcnow, onupdate=datetime.utcnow)
    
    # Relationships
    user = relationship("User", back_populates="scan_runs")
    capture = relationship("Capture", back_populates="scan_runs")
    findings = relationship("Finding", back_populates="scan_run")

class Finding(Base):
    __tablename__ = "findings"
    
    id = Column(Integer, primary_key=True, index=True)
    finding_id = Column(String, unique=True, index=True, nullable=False)
    run_id = Column(String, ForeignKey("scan_runs.run_id"), nullable=False)
    capture_id = Column(String, nullable=True)
    title = Column(String, nullable=False)
    description = Column(Text, nullable=True)
    severity = Column(String, nullable=False)  # LOW, MEDIUM, HIGH, CRITICAL
    cvss_score = Column(Float, nullable=True)
    tool = Column(String, nullable=False)
    confidence = Column(Float, nullable=True)  # 0.0-1.0
    evidence = Column(JSON)  # List of evidence objects
    reproduction_steps = Column(JSON)  # List of steps
    remediation = Column(JSON)  # List of remediation recommendations
    status = Column(String, nullable=False, default="open")  # open, confirmed, false_positive, fixed
    created_at = Column(DateTime, default=datetime.utcnow)
    updated_at = Column(DateTime, default=datetime.utcnow, onupdate=datetime.utcnow)
    
    # Relationships
    scan_run = relationship("ScanRun", back_populates="findings")

class Plugin(Base):
    __tablename__ = "plugins"
    
    id = Column(Integer, primary_key=True, index=True)
    name = Column(String, unique=True, index=True, nullable=False)
    version = Column(String, nullable=False)
    type = Column(String, nullable=False)  # scanner, fuzzer, exploit, etc.
    capabilities = Column(JSON)  # List of capability strings
    enabled = Column(Boolean, default=True)
    image_url = Column(String, nullable=True)  # Docker image
    config_schema = Column(JSON, nullable=True)  # JSON schema for plugin config
    created_at = Column(DateTime, default=datetime.utcnow)
    updated_at = Column(DateTime, default=datetime.utcnow, onupdate=datetime.utcnow)

class AuditLog(Base):
    __tablename__ = "audit_logs"
    
    id = Column(Integer, primary_key=True, index=True)
    user_id = Column(Integer, ForeignKey("users.id"), nullable=True)
    action = Column(String, nullable=False)  # upload, scan_start, file_download, etc.
    resource_type = Column(String, nullable=True)  # capture, run, finding, etc.
    resource_id = Column(String, nullable=True)
    ip_address = Column(String, nullable=True)
    user_agent = Column(String, nullable=True)
    meta_data = Column(JSON, nullable=True)
    created_at = Column(DateTime, default=datetime.utcnow)