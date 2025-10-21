# Koh-Popo Server API

FastAPI-based server providing REST endpoints for the Koh-Popo web assurance framework.

## Features

- **File Upload**: Upload .koh files for security analysis
- **Scan Management**: Start, monitor, and manage security scans
- **Plugin System**: Extensible plugin architecture for security tools
- **Authentication**: JWT-based authentication with RBAC
- **Audit Logging**: Complete audit trail of all actions
- **Artifact Storage**: Secure storage and retrieval of scan artifacts

## Quick Start

### Development Setup

1. **Install dependencies:**
   ```bash
   pip install -r requirements.txt
   ```

2. **Configure environment:**
   ```bash
   cp .env.example .env
   # Edit .env with your configuration
   ```

3. **Initialize database:**
   ```bash
   python init_db.py
   ```

4. **Start the server:**
   ```bash
   uvicorn main:app --reload --host 0.0.0.0 --port 8000
   ```

5. **Access the API documentation:**
   - Swagger UI: http://localhost:8000/docs
   - ReDoc: http://localhost:8000/redoc

### Production Deployment

```bash
# Using Docker
docker build -t koh-popo-server .
docker run -d -p 8000:8000 --env-file .env koh-popo-server

# Using uvicorn
uvicorn main:app --host 0.0.0.0 --port 8000 --workers 4
```

## API Endpoints

### Authentication
- `POST /api/v1/auth/token` - Login and get JWT token
- `POST /api/v1/users` - Create new user (admin only)

### File Management
- `POST /api/v1/upload` - Upload .koh file
- `GET /api/v1/files/{path}` - Download artifact files

### Scan Management
- `POST /api/v1/scan` - Start security scan
- `GET /api/v1/runs/{run_id}/status` - Get scan status
- `GET /api/v1/runs/{run_id}/findings` - Get scan findings
- `GET /api/v1/runs` - List user's scan runs

### Plugin Management
- `GET /api/v1/plugins` - List available plugins
- `POST /api/v1/plugins` - Install new plugin

## Configuration

The server uses environment variables for configuration. Key settings:

```bash
# Database
KOHP_DATABASE_URL=postgresql://user:pass@localhost/kohp

# Redis
KOHP_REDIS_URL=redis://localhost:6379/0

# JWT
KOHP_JWT_SECRET=your-secret-key

# Storage
KOHP_ARTIFACT_STORAGE_PATH=./artifacts
KOHP_MAX_FILE_SIZE_MB=50

# Security
KOHP_SCAN_TIMEOUT_MINUTES=30
KOHP_MAX_CONCURRENT_SCANS=5
```

## Database Schema

The server uses PostgreSQL with the following main tables:

- **users** - User accounts and permissions
- **captures** - Uploaded .koh files metadata
- **scan_runs** - Security scan executions
- **findings** - Security vulnerabilities discovered
- **plugins** - Available security testing plugins
- **audit_logs** - Complete audit trail

## Security Features

- **JWT Authentication**: Stateless token-based auth
- **RBAC**: Role-based access control for resources
- **File Validation**: Strict .koh file format validation
- **Path Traversal Protection**: Secure file serving
- **Audit Logging**: Complete activity tracking
- **Rate Limiting**: Configurable scan concurrency limits

## Monitoring

The server exports Prometheus metrics and structured JSON logs:

### Metrics
- Request counts and latencies
- Scan queue depth and processing times
- Finding counts by severity
- User activity metrics

### Logging
All operations are logged in structured JSON format with correlation IDs for tracing.

## Plugin Architecture

Plugins are containerized security tools that follow a standard interface:

1. Accept job parameters via environment variables
2. Process target/capture data
3. Output findings in standardized JSON format
4. Store evidence files in designated output directory

See the [Plugin Development Guide](../docs/plugins.md) for details.