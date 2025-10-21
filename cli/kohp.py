#!/usr/bin/env python3
"""
Koh-Popo CLI
Command-line interface for the Koh-Popo web assurance framework
"""

import os
import sys
import json
import click
import requests
from pathlib import Path
from typing import Optional, Dict, Any
import yaml
from datetime import datetime
import time

class KohPopoClient:
    """API client for Koh-Popo server"""
    
    def __init__(self, base_url: str, token: Optional[str] = None):
        self.base_url = base_url.rstrip('/')
        self.session = requests.Session()
        
        if token:
            self.session.headers.update({"Authorization": f"Bearer {token}"})
    
    def login(self, username: str, password: str) -> str:
        """Login and get JWT token"""
        response = self.session.post(
            f"{self.base_url}/api/v1/auth/token",
            data={"username": username, "password": password}
        )
        response.raise_for_status()
        return response.json()["access_token"]
    
    def upload_file(self, file_path: str, project: Optional[str] = None) -> Dict[str, Any]:
        """Upload a .koh file"""
        with open(file_path, 'rb') as f:
            files = {"file": f}
            data = {}
            if project:
                data["project"] = project
            
            response = self.session.post(
                f"{self.base_url}/api/v1/upload",
                files=files,
                data=data
            )
        response.raise_for_status()
        return response.json()
    
    def start_scan(self, capture_id: Optional[str] = None, target_url: Optional[str] = None, 
                   plugins: Optional[list] = None, policy_id: str = "default") -> Dict[str, Any]:
        """Start a security scan"""
        data = {
            "policy_id": policy_id,
            "plugins": plugins or ["sqlmap"]
        }
        
        if capture_id:
            data["capture_id"] = capture_id
        if target_url:
            data["target_url"] = target_url
        
        response = self.session.post(
            f"{self.base_url}/api/v1/scan",
            json=data
        )
        response.raise_for_status()
        return response.json()
    
    def get_run_status(self, run_id: str) -> Dict[str, Any]:
        """Get scan run status"""
        response = self.session.get(f"{self.base_url}/api/v1/runs/{run_id}/status")
        response.raise_for_status()
        return response.json()
    
    def get_run_findings(self, run_id: str) -> list:
        """Get scan run findings"""
        response = self.session.get(f"{self.base_url}/api/v1/runs/{run_id}/findings")
        response.raise_for_status()
        return response.json()
    
    def list_runs(self, project: Optional[str] = None, limit: int = 50) -> list:
        """List scan runs"""
        params = {"limit": limit}
        if project:
            params["project"] = project
        
        response = self.session.get(f"{self.base_url}/api/v1/runs", params=params)
        response.raise_for_status()
        return response.json()
    
    def list_plugins(self) -> list:
        """List available plugins"""
        response = self.session.get(f"{self.base_url}/api/v1/plugins")
        response.raise_for_status()
        return response.json()

class Config:
    """CLI configuration management"""
    
    def __init__(self):
        self.config_dir = Path.home() / ".kohp"
        self.config_file = self.config_dir / "config.yaml"
        self.config_dir.mkdir(exist_ok=True)
        
        self.data = self.load_config()
    
    def load_config(self) -> Dict[str, Any]:
        """Load configuration from file"""
        if not self.config_file.exists():
            return {
                "server_url": "http://localhost:8000",
                "default_project": "default"
            }
        
        try:
            with open(self.config_file, 'r') as f:
                return yaml.safe_load(f) or {}
        except Exception:
            return {}
    
    def save_config(self):
        """Save configuration to file"""
        with open(self.config_file, 'w') as f:
            yaml.dump(self.data, f, default_flow_style=False)
    
    def get(self, key: str, default=None):
        """Get configuration value"""
        return self.data.get(key, default)
    
    def set(self, key: str, value: Any):
        """Set configuration value"""
        self.data[key] = value
        self.save_config()

# Global config instance
config = Config()

def get_client() -> KohPopoClient:
    """Get authenticated API client"""
    server_url = config.get("server_url", "http://localhost:8000")
    token = config.get("token")
    
    if not token:
        click.echo("Not authenticated. Please run 'kohp auth login' first.", err=True)
        sys.exit(1)
    
    return KohPopoClient(server_url, token)

@click.group()
@click.version_option(version="1.0.0")
def cli():
    """Koh-Popo CLI - Web Assurance Framework"""
    pass

@cli.group()
def auth():
    """Authentication commands"""
    pass

@auth.command()
@click.option('--server', default="http://localhost:8000", help='Server URL')
@click.option('--username', prompt=True, help='Username')
@click.option('--password', prompt=True, hide_input=True, help='Password')
def login(server: str, username: str, password: str):
    """Login to Koh-Popo server"""
    try:
        client = KohPopoClient(server)
        token = client.login(username, password)
        
        config.set("server_url", server)
        config.set("token", token)
        config.set("username", username)
        
        click.echo(f"Successfully logged in as {username}")
        
    except requests.exceptions.RequestException as e:
        click.echo(f"Login failed: {e}", err=True)
        sys.exit(1)

@auth.command()
def logout():
    """Logout from Koh-Popo server"""
    config.set("token", None)
    config.set("username", None)
    click.echo("Logged out successfully")

@auth.command()
def status():
    """Show authentication status"""
    token = config.get("token")
    username = config.get("username")
    server = config.get("server_url")
    
    if token and username:
        click.echo(f"Logged in as {username}")
        click.echo(f"Server: {server}")
    else:
        click.echo("Not logged in")

@cli.command()
@click.argument('file_path', type=click.Path(exists=True))
@click.option('--project', help='Project name')
def upload(file_path: str, project: Optional[str]):
    """Upload a .koh file for analysis"""
    
    # Validate file extension
    if not file_path.endswith('.koh'):
        click.echo("Error: Only .koh files are supported", err=True)
        sys.exit(1)
    
    try:
        client = get_client()
        project = project or config.get("default_project", "default")
        
        click.echo(f"Uploading {file_path}...")
        result = client.upload_file(file_path, project)
        
        click.echo(f"✓ File uploaded successfully")
        click.echo(f"  Capture ID: {result['capture_id']}")
        click.echo(f"  Project: {result['project']}")
        click.echo(f"  Status: {result['status']}")
        
        return result['capture_id']
        
    except requests.exceptions.RequestException as e:
        click.echo(f"Upload failed: {e}", err=True)
        sys.exit(1)

@cli.group()
def scan():
    """Scan management commands"""
    pass

@scan.command()
@click.option('--capture-id', help='Capture ID to scan')
@click.option('--target-url', help='Target URL to scan directly')  
@click.option('--plugins', default='sqlmap', help='Comma-separated list of plugins')
@click.option('--policy', default='default', help='Scan policy')
@click.option('--wait', is_flag=True, help='Wait for scan completion')
def start(capture_id: Optional[str], target_url: Optional[str], plugins: str, policy: str, wait: bool):
    """Start a security scan"""
    
    if not capture_id and not target_url:
        click.echo("Error: Either --capture-id or --target-url must be provided", err=True)
        sys.exit(1)
    
    try:
        client = get_client()
        plugin_list = [p.strip() for p in plugins.split(',')]
        
        click.echo("Starting scan...")
        result = client.start_scan(capture_id, target_url, plugin_list, policy)
        
        run_id = result['run_id']
        click.echo(f"✓ Scan started")
        click.echo(f"  Run ID: {run_id}")
        click.echo(f"  Plugins: {', '.join(plugin_list)}")
        
        if wait:
            click.echo("\nWaiting for scan completion...")
            wait_for_completion(client, run_id)
        else:
            click.echo(f"\nCheck status with: kohp scan status {run_id}")
        
    except requests.exceptions.RequestException as e:
        click.echo(f"Scan failed to start: {e}", err=True)
        sys.exit(1)

@scan.command()
@click.argument('run_id')
def status(run_id: str):
    """Get scan status"""
    try:
        client = get_client()
        result = client.get_run_status(run_id)
        
        click.echo(f"Run ID: {run_id}")
        click.echo(f"Status: {result['status']}")
        
        if result.get('progress'):
            click.echo(f"Progress: {result['progress']}%")
        
        if result.get('started_at'):
            click.echo(f"Started: {result['started_at']}")
        
        if result.get('completed_at'):
            click.echo(f"Completed: {result['completed_at']}")
        
        if result.get('error_message'):
            click.echo(f"Error: {result['error_message']}")
        
    except requests.exceptions.RequestException as e:
        click.echo(f"Failed to get status: {e}", err=True)
        sys.exit(1)

def wait_for_completion(client: KohPopoClient, run_id: str):
    """Wait for scan completion with progress updates"""
    
    last_progress = -1
    
    while True:
        try:
            status_data = client.get_run_status(run_id)
            status = status_data['status']
            progress = status_data.get('progress', 0)
            
            # Show progress updates
            if progress != last_progress:
                click.echo(f"Progress: {progress}%")
                last_progress = progress
            
            if status in ['completed', 'failed', 'cancelled']:
                click.echo(f"\nScan {status}")
                
                if status == 'completed':
                    # Show findings summary
                    findings = client.get_run_findings(run_id)
                    click.echo(f"Found {len(findings)} findings")
                    
                    for finding in findings:
                        severity = finding['severity']
                        title = finding['title']
                        click.echo(f"  [{severity}] {title}")
                
                break
                
            time.sleep(2)  # Poll every 2 seconds
            
        except KeyboardInterrupt:
            click.echo("\nScan monitoring interrupted (scan continues in background)")
            break
        except requests.exceptions.RequestException as e:
            click.echo(f"Error checking status: {e}", err=True)
            break

@cli.group()
def findings():
    """Findings management commands"""
    pass

@findings.command()
@click.argument('run_id')
@click.option('--format', 'output_format', default='table', type=click.Choice(['table', 'json', 'csv']))
@click.option('--output', type=click.File('w'), help='Output file (default: stdout)')
def export(run_id: str, output_format: str, output):
    """Export scan findings"""
    try:
        client = get_client()
        findings = client.get_run_findings(run_id)
        
        if not findings:
            click.echo("No findings found")
            return
        
        output_file = output or click.get_text_stream('stdout')
        
        if output_format == 'json':
            json.dump(findings, output_file, indent=2)
        
        elif output_format == 'csv':
            import csv
            writer = csv.writer(output_file)
            
            # Header
            writer.writerow(['Finding ID', 'Title', 'Severity', 'CVSS', 'Tool', 'Status'])
            
            # Data rows
            for finding in findings:
                writer.writerow([
                    finding['finding_id'],
                    finding['title'],
                    finding['severity'],
                    finding.get('cvss_score', ''),
                    finding['tool'],
                    finding['status']
                ])
        
        else:  # table format
            click.echo(f"Findings for Run {run_id}")
            click.echo("=" * 80)
            
            for finding in findings:
                click.echo(f"ID: {finding['finding_id']}")
                click.echo(f"Title: {finding['title']}")
                click.echo(f"Severity: {finding['severity']}")
                if finding.get('cvss_score'):
                    click.echo(f"CVSS: {finding['cvss_score']}")
                click.echo(f"Tool: {finding['tool']}")
                click.echo(f"Status: {finding['status']}")
                
                if finding.get('description'):
                    click.echo(f"Description: {finding['description']}")
                
                click.echo("-" * 40)
        
        if output_format != 'table':
            click.echo(f"Exported {len(findings)} findings to {output_format} format")
        
    except requests.exceptions.RequestException as e:
        click.echo(f"Export failed: {e}", err=True)
        sys.exit(1)

@cli.command()
@click.option('--project', help='Filter by project')
@click.option('--limit', default=20, help='Number of runs to show')
def runs(project: Optional[str], limit: int):
    """List scan runs"""
    try:
        client = get_client()
        runs_list = client.list_runs(project, limit)
        
        if not runs_list:
            click.echo("No runs found")
            return
        
        click.echo("Recent Scan Runs")
        click.echo("=" * 80)
        
        for run in runs_list:
            click.echo(f"Run ID: {run['run_id']}")
            click.echo(f"Status: {run['status']}")
            
            if run.get('capture_id'):
                click.echo(f"Capture: {run['capture_id']}")
            if run.get('target_url'):
                click.echo(f"Target: {run['target_url']}")
            
            click.echo(f"Plugins: {', '.join(run.get('plugins', []))}")
            click.echo(f"Created: {run['created_at']}")
            
            if run.get('findings_count'):
                click.echo(f"Findings: {run['findings_count']}")
            
            click.echo("-" * 40)
        
    except requests.exceptions.RequestException as e:
        click.echo(f"Failed to list runs: {e}", err=True)
        sys.exit(1)

@cli.command()
def plugins():
    """List available plugins"""
    try:
        client = get_client()
        plugins_list = client.list_plugins()
        
        click.echo("Available Plugins")
        click.echo("=" * 50)
        
        for plugin in plugins_list:
            status = "✓" if plugin['enabled'] else "✗"
            click.echo(f"{status} {plugin['name']} v{plugin['version']}")
            click.echo(f"   Type: {plugin['type']}")
            click.echo(f"   Capabilities: {', '.join(plugin['capabilities'])}")
            click.echo()
        
    except requests.exceptions.RequestException as e:
        click.echo(f"Failed to list plugins: {e}", err=True)
        sys.exit(1)

@cli.group()
def config():
    """Configuration commands"""
    pass

@config.command()
@click.argument('key')
@click.argument('value')
def set(key: str, value: str):
    """Set configuration value"""
    config.set(key, value)
    click.echo(f"Set {key} = {value}")

@config.command()
@click.argument('key', required=False)
def get(key: Optional[str]):
    """Get configuration value(s)"""
    if key:
        value = config.get(key)
        click.echo(f"{key} = {value}")
    else:
        click.echo("Configuration:")
        for k, v in config.data.items():
            if k == 'token':
                v = '***' if v else None
            click.echo(f"  {k} = {v}")

if __name__ == '__main__':
    cli()