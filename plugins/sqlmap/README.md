# SQLMap Plugin for Koh-Popo

Automated SQL injection testing plugin using SQLMap.

## Features

- Automated SQL injection detection and exploitation
- Support for multiple injection types (Boolean, Error, Union, Time-based, Stacked)
- Database enumeration (databases, tables, columns)
- Configurable risk and aggression levels
- Evidence collection and structured reporting

## Configuration

The plugin supports the following configuration options:

```yaml
sqlmap:
  risk_level: 2        # SQLMap risk level (1-3)
  level: 2             # SQLMap level (1-5) 
  allow_exploit: false # Enable destructive tests
  threads: 3           # Number of concurrent threads
  timeout: 1800        # Maximum execution time (seconds)
```

## Input Requirements

The plugin requires either:
- A `.koh` capture file containing HTTP request/response data
- A direct target URL to test

## Output Format

The plugin produces findings in the standard Koh-Popo format:

```json
{
  "success": true,
  "findings": [
    {
      "title": "SQL Injection Vulnerability Detected",
      "description": "SQL injection vulnerability detected...",
      "severity": "HIGH",
      "cvss_score": 8.5,
      "confidence": 0.9,
      "evidence": [...],
      "reproduction_steps": [...],
      "remediation": [...]
    }
  ]
}
```

## Building the Plugin

```bash
# Build the Docker image
docker build -t koh-popo/sqlmap:1.0.0 .

# Test locally
docker run --rm -v $(pwd)/test:/workspace koh-popo/sqlmap:1.0.0
```

## Safety Considerations

- Plugin runs with no network access except to target
- Resource limits prevent DoS of host system  
- Non-destructive testing by default
- All SQLMap output is captured and sanitized
- Destructive tests require explicit configuration

## SQLMap Configuration

The plugin uses the following SQLMap settings:

- `--batch`: Non-interactive mode
- `--random-agent`: Random User-Agent strings
- `--technique=BEUSTQ`: Test all injection types
- `--timeout=30`: Request timeout
- `--retries=2`: Maximum retries per request

Risk and level settings are configurable to balance thoroughness vs. speed.