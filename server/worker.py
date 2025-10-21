#!/usr/bin/env python3
"""
Koh-Popo Worker
Processes security scan jobs from Redis queue using plugins
"""

import os
import sys
import json
import time
import signal
import logging
import subprocess
import tempfile
import shutil
import uuid
from datetime import datetime
from pathlib import Path
from typing import Dict, Any, Optional, List

import redis
import structlog
import yaml

# Add server module to path
sys.path.append(os.path.join(os.path.dirname(__file__), '..', 'server'))

from server import database, crud, models
from server.config import get_settings
from server.worker_queue import get_next_job, update_job_status

# Configure logging
structlog.configure(
    processors=[
        structlog.stdlib.filter_by_level,
        structlog.stdlib.add_logger_name, 
        structlog.stdlib.add_log_level,
        structlog.stdlib.PositionalArgumentsFormatter(),
        structlog.processors.TimeStamper(fmt="iso"),
        structlog.processors.StackInfoRenderer(),
        structlog.processors.format_exc_info,
        structlog.processors.UnicodeDecoder(),
        structlog.processors.JSONRenderer()
    ],
    context_class=dict,
    logger_factory=structlog.stdlib.LoggerFactory(),
    wrapper_class=structlog.stdlib.BoundLogger,
    cache_logger_on_first_use=True,
)

logger = structlog.get_logger()

class PluginExecutor:
    """Executes security testing plugins in containers"""
    
    def __init__(self, settings):
        self.settings = settings
        self.plugins_dir = Path(__file__).parent / "plugins"
        
    def load_plugin_manifest(self, plugin_name: str) -> Optional[Dict]:
        """Load plugin manifest YAML"""
        manifest_path = self.plugins_dir / plugin_name / "manifest.yaml"
        
        if not manifest_path.exists():
            logger.error("Plugin manifest not found", plugin=plugin_name, path=str(manifest_path))
            return None
            
        try:
            with open(manifest_path, 'r') as f:
                return yaml.safe_load(f)
        except Exception as e:
            logger.error("Failed to load plugin manifest", plugin=plugin_name, error=str(e))
            return None
    
    def execute_plugin(self, plugin_name: str, job_data: Dict[str, Any]) -> Dict[str, Any]:
        """Execute a plugin with the given job data"""
        
        manifest = self.load_plugin_manifest(plugin_name)
        if not manifest:
            return {"success": False, "error": "Plugin manifest not found"}
        
        logger.info("Executing plugin", plugin=plugin_name, run_id=job_data['run_id'])
        
        # Create temporary workspace
        with tempfile.TemporaryDirectory() as workspace:
            workspace_path = Path(workspace)
            
            try:
                # Prepare plugin inputs
                input_data = self._prepare_plugin_inputs(job_data, workspace_path, manifest)
                
                # Execute plugin container
                result = self._run_plugin_container(manifest, input_data, workspace_path)
                
                # Process plugin outputs
                return self._process_plugin_outputs(result, workspace_path, manifest, job_data)
                
            except Exception as e:
                logger.error("Plugin execution failed", plugin=plugin_name, error=str(e))
                return {"success": False, "error": str(e)}
    
    def _prepare_plugin_inputs(self, job_data: Dict, workspace: Path, manifest: Dict) -> Dict:
        """Prepare inputs for plugin execution"""
        
        input_data = {
            "RUN_ID": job_data['run_id'],
            "PLUGIN_NAME": manifest['name'],
            "WORKSPACE": "/workspace"
        }
        
        # Add capture file if available
        if job_data.get('capture_id'):
            capture_file = self._get_capture_file(job_data['capture_id'])
            if capture_file:
                # Copy to workspace
                dest_path = workspace / "input.koh"
                shutil.copy2(capture_file, dest_path)
                input_data["CAPTURE_FILE"] = "/workspace/input.koh"
        
        # Add target URL if available
        if job_data.get('target_url'):
            input_data["TARGET_URL"] = job_data['target_url']
        
        # Add plugin-specific configuration
        plugin_config = job_data.get('plugin_config', {}).get(manifest['name'], {})
        for key, value in plugin_config.items():
            input_data[f"CONFIG_{key.upper()}"] = str(value)
        
        return input_data
    
    def _get_capture_file(self, capture_id: str) -> Optional[str]:
        """Get file path for a capture ID"""
        try:
            db = database.SessionLocal()
            capture = crud.get_capture(db, capture_id)
            db.close()
            
            if capture and os.path.exists(capture.file_path):
                return capture.file_path
                
        except Exception as e:
            logger.error("Failed to get capture file", capture_id=capture_id, error=str(e))
        
        return None
    
    def _run_plugin_container(self, manifest: Dict, input_data: Dict, workspace: Path) -> Dict:
        """Run plugin in Docker container"""
        
        # Build docker run command
        cmd = [
            "docker", "run", "--rm",
            "-v", f"{workspace}:/workspace",
            "--network", "none",  # No network access by default
        ]
        
        # Add environment variables
        for key, value in input_data.items():
            cmd.extend(["-e", f"{key}={value}"])
        
        # Add resource limits
        cmd.extend([
            "--memory", "512m",
            "--cpus", "1.0",
            "--timeout", "1800"  # 30 minutes
        ])
        
        # Add image
        image = manifest.get('image', f"koh-popo/{manifest['name']}:latest")
        cmd.append(image)
        
        logger.info("Starting plugin container", cmd=" ".join(cmd))
        
        try:
            # Run container
            result = subprocess.run(
                cmd,
                timeout=1800,  # 30 minutes
                capture_output=True,
                text=True,
                cwd=workspace
            )
            
            return {
                "success": result.returncode == 0,
                "returncode": result.returncode,
                "stdout": result.stdout,
                "stderr": result.stderr
            }
            
        except subprocess.TimeoutExpired:
            logger.error("Plugin execution timed out", plugin=manifest['name'])
            return {"success": False, "error": "Plugin execution timed out"}
        except Exception as e:
            logger.error("Plugin execution failed", plugin=manifest['name'], error=str(e))
            return {"success": False, "error": str(e)}
    
    def _process_plugin_outputs(self, result: Dict, workspace: Path, manifest: Dict, job_data: Dict) -> Dict:
        """Process plugin outputs and store results"""
        
        if not result["success"]:
            return result
        
        # Look for result.json
        result_file = workspace / "result.json"
        if not result_file.exists():
            logger.warning("Plugin did not produce result.json", plugin=manifest['name'])
            return {"success": True, "findings": [], "artifacts": []}
        
        try:
            with open(result_file, 'r') as f:
                plugin_output = json.load(f)
            
            # Store findings in database
            findings = self._store_findings(plugin_output, job_data, manifest['name'])
            
            # Store artifacts
            artifacts = self._store_artifacts(workspace, job_data)
            
            return {
                "success": True,
                "findings": findings,
                "artifacts": artifacts,
                "plugin_output": plugin_output
            }
            
        except Exception as e:
            logger.error("Failed to process plugin outputs", error=str(e))
            return {"success": False, "error": f"Failed to process outputs: {e}"}
    
    def _store_findings(self, plugin_output: Dict, job_data: Dict, tool_name: str) -> List[str]:
        """Store findings in database"""
        
        findings = plugin_output.get('findings', [])
        stored_findings = []
        
        try:
            db = database.SessionLocal()
            
            for finding_data in findings:
                finding_id = str(uuid.uuid4())
                
                db_finding = crud.create_finding(
                    db=db,
                    finding_id=finding_id,
                    run_id=job_data['run_id'],
                    capture_id=job_data.get('capture_id'),
                    title=finding_data.get('title', 'Unknown Vulnerability'),
                    description=finding_data.get('description'),
                    severity=finding_data.get('severity', 'MEDIUM'),
                    cvss_score=finding_data.get('cvss_score'),
                    tool=tool_name,
                    confidence=finding_data.get('confidence'),
                    evidence=finding_data.get('evidence', []),
                    reproduction_steps=finding_data.get('reproduction_steps', []),
                    remediation=finding_data.get('remediation', [])
                )
                
                stored_findings.append(finding_id)
                logger.info("Stored finding", finding_id=finding_id, severity=finding_data.get('severity'))
            
            db.close()
            
        except Exception as e:
            logger.error("Failed to store findings", error=str(e))
        
        return stored_findings
    
    def _store_artifacts(self, workspace: Path, job_data: Dict) -> List[str]:
        """Store plugin artifacts"""
        
        artifacts = []
        artifact_dir = Path(self.settings.artifact_storage_path) / "runs" / job_data['run_id']
        artifact_dir.mkdir(parents=True, exist_ok=True)
        
        try:
            # Copy all files from workspace/output to artifact storage
            output_dir = workspace / "output"
            if output_dir.exists():
                for file_path in output_dir.rglob("*"):
                    if file_path.is_file():
                        rel_path = file_path.relative_to(output_dir)
                        dest_path = artifact_dir / rel_path
                        dest_path.parent.mkdir(parents=True, exist_ok=True)
                        shutil.copy2(file_path, dest_path)
                        artifacts.append(str(rel_path))
                        
        except Exception as e:
            logger.error("Failed to store artifacts", error=str(e))
        
        return artifacts

class Worker:
    """Main worker process"""
    
    def __init__(self):
        self.settings = get_settings()
        self.plugin_executor = PluginExecutor(self.settings)
        self.running = True
        
        # Setup signal handlers
        signal.signal(signal.SIGINT, self._signal_handler)
        signal.signal(signal.SIGTERM, self._signal_handler)
    
    def _signal_handler(self, signum, frame):
        """Handle shutdown signals"""
        logger.info("Received shutdown signal", signal=signum)
        self.running = False
    
    def run(self):
        """Main worker loop"""
        logger.info("Starting Koh-Popo worker")
        
        while self.running:
            try:
                # Get next job from queue
                job_data = get_next_job()
                
                if not job_data:
                    # No jobs available, continue polling
                    time.sleep(1)
                    continue
                
                # Process the job
                self._process_job(job_data)
                
            except KeyboardInterrupt:
                logger.info("Received keyboard interrupt")
                break
            except Exception as e:
                logger.error("Worker error", error=str(e))
                time.sleep(5)  # Backoff on error
        
        logger.info("Worker shutdown complete")
    
    def _process_job(self, job_data: Dict[str, Any]):
        """Process a single scan job"""
        
        run_id = job_data['run_id']
        plugins = job_data.get('plugins', ['sqlmap'])
        
        logger.info("Processing job", run_id=run_id, plugins=plugins)
        
        try:
            # Update status to running
            update_job_status(run_id, "running", 0)
            self._update_db_status(run_id, "running", 0)
            
            total_plugins = len(plugins)
            all_findings = []
            
            # Execute each plugin
            for i, plugin_name in enumerate(plugins):
                logger.info("Executing plugin", plugin=plugin_name, run_id=run_id)
                
                try:
                    result = self.plugin_executor.execute_plugin(plugin_name, job_data)
                    
                    if result["success"]:
                        all_findings.extend(result.get("findings", []))
                        logger.info("Plugin completed successfully", 
                                   plugin=plugin_name, 
                                   findings_count=len(result.get("findings", [])))
                    else:
                        logger.error("Plugin failed", plugin=plugin_name, error=result.get("error"))
                    
                except Exception as e:
                    logger.error("Plugin execution error", plugin=plugin_name, error=str(e))
                
                # Update progress
                progress = int((i + 1) / total_plugins * 100)
                update_job_status(run_id, "running", progress)
                self._update_db_status(run_id, "running", progress)
            
            # Move .koh file to SQLfinding/ if vulnerabilities found
            if all_findings and job_data.get('capture_id'):
                self._move_to_sql_findings(job_data['capture_id'])
            
            # Mark as completed
            update_job_status(run_id, "completed", 100)
            self._update_db_status(run_id, "completed", 100)
            
            logger.info("Job completed", run_id=run_id, total_findings=len(all_findings))
            
        except Exception as e:
            logger.error("Job processing failed", run_id=run_id, error=str(e))
            update_job_status(run_id, "failed", error_message=str(e))
            self._update_db_status(run_id, "failed", error_message=str(e))
    
    def _update_db_status(self, run_id: str, status: str, progress: int = None, error_message: str = None):
        """Update scan run status in database"""
        try:
            db = database.SessionLocal()
            crud.update_scan_run_status(db, run_id, status, progress, error_message)
            db.close()
        except Exception as e:
            logger.error("Failed to update database status", run_id=run_id, error=str(e))
    
    def _move_to_sql_findings(self, capture_id: str):
        """Move .koh file to SQLfinding/ directory"""
        try:
            db = database.SessionLocal()
            capture = crud.get_capture(db, capture_id)
            db.close()
            
            if not capture:
                return
            
            # Create SQLfinding directory
            sql_findings_dir = Path(self.settings.artifact_storage_path) / "SQLfinding"
            sql_findings_dir.mkdir(exist_ok=True)
            
            # Copy file to SQLfinding/
            source_path = Path(capture.file_path)
            dest_path = sql_findings_dir / f"{capture_id}.koh"
            
            if source_path.exists():
                shutil.copy2(source_path, dest_path)
                logger.info("Moved capture to SQLfinding", capture_id=capture_id)
            
        except Exception as e:
            logger.error("Failed to move to SQLfinding", capture_id=capture_id, error=str(e))

def main():
    """Main entry point"""
    worker = Worker()
    worker.run()

if __name__ == "__main__":
    main()