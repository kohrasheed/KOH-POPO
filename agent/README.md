# Koh-Popo IAST Agent

The IAST (Interactive Application Security Testing) Agent captures HTTP/HTTPS traffic for configured domains and generates `.koh` files for security analysis.

## Features

- Transparent HTTP/HTTPS proxy with traffic interception
- Domain-based filtering (e.g., `*.test.com`)
- Automatic header and body field redaction
- Configurable retention and sampling policies
- Clean JSON output format for automated processing

## Quick Start

1. **Build the agent:**
   ```bash
   go build -o kohp-agent
   ```

2. **Configure domains in `config.yaml`:**
   ```yaml
   agent:
     domain_patterns:
       - "*.test.com"
       - "*.dev.local"
   ```

3. **Start the agent:**
   ```bash
   ./kohp-agent --port 8080
   ```

4. **Configure your browser/application to use the proxy:**
   - HTTP Proxy: `localhost:8080`
   - HTTPS Proxy: `localhost:8080`

## Configuration

The agent uses a YAML configuration file (`config.yaml`):

```yaml
agent:
  domain_patterns:          # Domains to capture (glob patterns)
    - "*.test.com"
  retention_days: 7         # Auto-delete files older than N days
  redact:
    headers:                # Headers to redact
      - Authorization
      - Cookie
    body_fields:            # JSON body fields to redact
      - password
      - ssn
  output:
    directory: "./captures" # Output directory for .koh files
    format: "json"         # Output format (currently only JSON)
  sampling:
    enabled: false         # Enable traffic sampling
    rate: 1.0             # Sampling rate (1.0 = 100%)
```

## .koh File Format

Each captured request/response pair is stored as a JSON file with the naming convention:
`{domain}_{method}_{path_slug}_{timestamp}.koh`

Example content:
```json
{
  "capture_id": "uuid-v4",
  "timestamp": "2025-10-14T14:25:01Z",
  "domain": "api.test.com",
  "request": {
    "method": "GET",
    "path": "/api/users?id=5",
    "headers": {
      "Host": "api.test.com",
      "Authorization": "REDACTED"
    },
    "body": null
  },
  "response": {
    "status_code": 200,
    "headers": { "Content-Type": "application/json" },
    "body_snippet": "{\"users\": [...]}"
  },
  "metadata": {
    "source": "IAST-Agent",
    "agent_version": "1.0.0"
  }
}
```

## Security Considerations

- The agent automatically redacts sensitive headers and body fields
- Use the agent only on test/development environments
- Ensure proper network isolation when capturing traffic
- Files are stored locally - implement secure upload mechanisms for production use

## Browser Configuration

### Chrome
1. Go to Settings > Advanced > System
2. Click "Open your computer's proxy settings"
3. Set HTTP and HTTPS proxy to `localhost:8080`

### Firefox  
1. Go to Settings > Network Settings
2. Select "Manual proxy configuration"
3. Set HTTP and HTTPS proxy to `localhost:8080`

### cURL
```bash
curl --proxy http://localhost:8080 https://api.test.com/endpoint
```