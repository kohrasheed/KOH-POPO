# Koh-Popo CLI

Command-line interface for the Koh-Popo web assurance framework.

## Installation

```bash
# Install dependencies
pip install -r requirements.txt

# Make CLI executable
chmod +x kohp.py

# Optional: Create symlink for global access
sudo ln -s $(pwd)/kohp.py /usr/local/bin/kohp
```

## Quick Start

### 1. Login to Server

```bash
# Login to Koh-Popo server
kohp auth login --server http://localhost:8000 --username admin

# Check authentication status
kohp auth status
```

### 2. Upload and Scan Files

```bash
# Upload a .koh file
kohp upload ./capture.koh --project myproject

# Start a scan on uploaded file
kohp scan start --capture-id <capture-id> --plugins sqlmap

# Start direct URL scan
kohp scan start --target-url https://api.test.com/users?id=1 --plugins sqlmap

# Wait for scan completion
kohp scan start --capture-id <capture-id> --wait
```

### 3. Monitor and Export Results

```bash
# Check scan status
kohp scan status <run-id>

# List all runs
kohp runs --limit 10

# Export findings
kohp findings export <run-id> --format json --output findings.json
kohp findings export <run-id> --format csv --output findings.csv
```

### 4. Plugin Management

```bash
# List available plugins
kohp plugins

# Use specific plugins in scan
kohp scan start --capture-id <id> --plugins "sqlmap,nikto"
```

## Commands Reference

### Authentication
- `kohp auth login` - Login to server
- `kohp auth logout` - Logout  
- `kohp auth status` - Show login status

### File Management
- `kohp upload <file>` - Upload .koh file
  - `--project` - Specify project name

### Scan Management
- `kohp scan start` - Start security scan
  - `--capture-id` - Scan uploaded file
  - `--target-url` - Scan direct URL
  - `--plugins` - Comma-separated plugin list
  - `--policy` - Scan policy (default: default)
  - `--wait` - Wait for completion
- `kohp scan status <run-id>` - Get scan status

### Results & Findings
- `kohp runs` - List scan runs
  - `--project` - Filter by project
  - `--limit` - Number of runs to show
- `kohp findings export <run-id>` - Export findings
  - `--format` - Output format (table/json/csv)
  - `--output` - Output file

### Plugin Management
- `kohp plugins` - List available plugins

### Configuration
- `kohp config get [key]` - Get configuration
- `kohp config set <key> <value>` - Set configuration

## Configuration

CLI configuration is stored in `~/.kohp/config.yaml`:

```yaml
server_url: http://localhost:8000
default_project: myproject
token: jwt-token-here
username: admin
```

## Examples

### Complete Workflow

```bash
# 1. Login
kohp auth login --server https://koh-popo.company.com --username analyst

# 2. Upload captured traffic
kohp upload ./api_traffic.koh --project webapp-testing

# 3. Start comprehensive scan
kohp scan start --capture-id abc123 --plugins "sqlmap,nikto" --wait

# 4. Export results
kohp findings export def456 --format json --output webapp-findings.json

# 5. List recent activity
kohp runs --project webapp-testing --limit 5
```

### Batch Processing

```bash
#!/bin/bash
# Process multiple .koh files

for file in *.koh; do
    echo "Processing $file..."
    
    # Upload file
    capture_id=$(kohp upload "$file" --project batch-scan | grep "Capture ID" | cut -d: -f2 | xargs)
    
    # Start scan
    run_id=$(kohp scan start --capture-id "$capture_id" | grep "Run ID" | cut -d: -f2 | xargs)
    
    # Wait for completion
    kohp scan status "$run_id"
    
    # Export findings
    kohp findings export "$run_id" --format json --output "${file%.koh}-findings.json"
done
```

### CI/CD Integration

```yaml
# .github/workflows/security-scan.yml
name: Security Scan
on: [push]

jobs:
  security:
    runs-on: ubuntu-latest
    steps:
      - uses: actions/checkout@v2
      
      - name: Setup Python
        uses: actions/setup-python@v2
        with:
          python-version: 3.9
      
      - name: Install CLI
        run: |
          pip install -r cli/requirements.txt
          chmod +x cli/kohp.py
      
      - name: Run security scan
        run: |
          ./cli/kohp.py auth login --server ${{ secrets.KOHP_SERVER }} --username ${{ secrets.KOHP_USER }}
          ./cli/kohp.py scan start --target-url ${{ secrets.TEST_URL }} --wait
        env:
          KOHP_PASSWORD: ${{ secrets.KOHP_PASSWORD }}
      
      - name: Export findings
        run: |
          ./cli/kohp.py findings export $RUN_ID --format json --output security-findings.json
      
      - name: Upload artifacts
        uses: actions/upload-artifact@v2
        with:
          name: security-findings
          path: security-findings.json
```

## Error Handling

The CLI provides helpful error messages and exit codes:

- `0` - Success
- `1` - General error (network, API, validation)
- `2` - Authentication error
- `3` - File not found or invalid format

## Troubleshooting

### Common Issues

**Authentication Failed**
```bash
# Check server connectivity
curl -f http://localhost:8000/health

# Verify credentials
kohp auth status
kohp auth logout
kohp auth login
```

**File Upload Failed**
```bash
# Check file format
file capture.koh  # Should show JSON data

# Validate JSON
python -m json.tool capture.koh
```

**Scan Stuck**
```bash
# Check worker status on server
docker logs koh-popo-worker

# Cancel and restart scan
kohp scan start --capture-id <id> --plugins sqlmap
```