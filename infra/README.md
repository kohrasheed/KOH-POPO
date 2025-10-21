# Koh-Popo Infrastructure

Infrastructure configuration and deployment manifests for the Koh-Popo web assurance framework.

## Components

- **Docker Compose**: Local development setup with all services
- **Helm Charts**: Kubernetes deployment configuration
- **Monitoring**: Prometheus and Grafana configuration
- **CI/CD**: GitHub Actions workflows

## Quick Start

### Local Development with Docker Compose

1. **Start all services:**
   ```bash
   cd infra
   docker-compose up -d
   ```

2. **Services will be available at:**
   - PostgreSQL: `localhost:5432`
   - Redis: `localhost:6379`
   - MinIO (S3): `localhost:9000` (console: `localhost:9001`)
   - Prometheus: `localhost:9090`
   - Grafana: `localhost:3001`

3. **Stop services:**
   ```bash
   docker-compose down
   ```

### Kubernetes Deployment with Helm

1. **Add required Helm repositories:**
   ```bash
   helm repo add bitnami https://charts.bitnami.com/bitnami
   helm repo update
   ```

2. **Install Koh-Popo:**
   ```bash
   cd infra/helm
   helm install koh-popo ./koh-popo --create-namespace --namespace koh-popo
   ```

3. **Access the application:**
   ```bash
   kubectl port-forward -n koh-popo svc/koh-popo-server 8000:80
   ```

4. **Upgrade deployment:**
   ```bash
   helm upgrade koh-popo ./koh-popo --namespace koh-popo
   ```

## Configuration

### Docker Compose Configuration

The `docker-compose.yml` includes:

- **PostgreSQL 14**: Primary database
- **Redis 7**: Message queue and caching
- **MinIO**: S3-compatible object storage
- **Prometheus**: Metrics collection
- **Grafana**: Metrics visualization

### Helm Chart Configuration

Key configuration options in `values.yaml`:

```yaml
# Scaling
replicaCount: 1
worker:
  replicaCount: 2

# Database
postgresql:
  enabled: true
  auth:
    database: "kohp"
    username: "kohp"

# Storage
config:
  storage:
    type: "filesystem"
    path: "/app/artifacts"

# Ingress
ingress:
  enabled: true
  hosts:
    - host: koh-popo.yourdomain.com
```

### Production Configuration

For production deployments, consider:

1. **Security:**
   ```yaml
   config:
     jwt:
       secret: "your-secure-jwt-secret"
     database:
       password: "secure-db-password"
   ```

2. **High Availability:**
   ```yaml
   replicaCount: 3
   worker:
     replicaCount: 5
   
   postgresql:
     primary:
       persistence:
         size: 100Gi
   
   redis:
     master:
       persistence:
         size: 50Gi
   ```

3. **Resource Limits:**
   ```yaml
   resources:
     limits:
       cpu: 2000m
       memory: 2Gi
     requests:
       cpu: 500m
       memory: 512Mi
   ```

## Monitoring Setup

### Prometheus Configuration

Metrics are collected from:
- Koh-Popo API server (`/metrics`)
- Worker processes
- PostgreSQL (via postgres_exporter)
- Redis (via redis_exporter)

### Grafana Dashboards

Pre-configured dashboards for:
- System overview and health
- Scan execution metrics
- Finding severity trends
- Resource utilization

Access Grafana at `http://localhost:3001` (admin/admin)

## Storage Configuration

### Local Development

Uses Docker volumes for persistence:
- `postgres_data`: Database storage
- `minio_data`: Object storage
- `prometheus_data`: Metrics storage
- `grafana_data`: Dashboard configuration

### Kubernetes

Uses PersistentVolumes:
- Database: 8Gi (configurable)
- Artifacts: 20Gi (configurable)
- Redis: 8Gi (configurable)

### External Storage

For production, consider external storage:

```yaml
config:
  storage:
    type: "s3"
    bucket: "koh-popo-artifacts"
    region: "us-west-2"
    endpoint: "https://s3.amazonaws.com"
```

## Network Configuration

### Security Groups / Network Policies

Recommended network policies:

```yaml
# API Server
- from: []  # Allow from all (with ingress controller)
  to: 
    - postgresql:5432
    - redis:6379

# Worker
- from: []  # No inbound
  to:
    - postgresql:5432
    - redis:6379
    - internet:443  # For plugin downloads
```

### Service Mesh

For advanced deployments, consider Istio integration:
- mTLS between services
- Traffic policies and routing
- Observability and tracing

## Backup and Recovery

### Database Backup

```bash
# Automated backup script
kubectl exec -n koh-popo deployment/postgresql -- \
  pg_dump -U kohp kohp > backup-$(date +%Y%m%d).sql
```

### Artifact Backup

```bash
# Sync artifacts to external storage
kubectl exec -n koh-popo deployment/koh-popo-server -- \
  aws s3 sync /app/artifacts s3://koh-popo-backups/
```

## Scaling Guidelines

### Horizontal Scaling

- **API Server**: Scale based on request load
- **Workers**: Scale based on queue depth
- **Database**: Consider read replicas for reporting

### Vertical Scaling

- **Memory**: Workers need more memory for large scans
- **CPU**: API server benefits from more CPU cores
- **Storage**: Monitor artifact growth over time

### Auto-scaling Configuration

```yaml
autoscaling:
  enabled: true
  minReplicas: 2
  maxReplicas: 10
  targetCPUUtilizationPercentage: 70
  targetMemoryUtilizationPercentage: 80
```

## Troubleshooting

### Common Issues

1. **Database Connection Failures**
   ```bash
   kubectl logs -n koh-popo deployment/koh-popo-server
   kubectl describe pod -n koh-popo -l app.kubernetes.io/component=server
   ```

2. **Worker Plugin Failures**
   ```bash
   kubectl exec -n koh-popo deployment/koh-popo-worker -- docker ps
   kubectl logs -n koh-popo deployment/koh-popo-worker
   ```

3. **Storage Issues**
   ```bash
   kubectl get pvc -n koh-popo
   kubectl describe pvc -n koh-popo koh-popo-artifacts
   ```

### Health Checks

All components include health check endpoints:
- API: `GET /health`
- Database: Connection test
- Redis: PING command
- Workers: Process status

## CI/CD Integration

### GitHub Actions

Example workflow for automated deployment:

```yaml
name: Deploy to Production
on:
  push:
    branches: [main]

jobs:
  deploy:
    runs-on: ubuntu-latest
    steps:
      - uses: actions/checkout@v2
      - name: Deploy to Kubernetes
        run: |
          helm upgrade --install koh-popo ./infra/helm/koh-popo \
            --namespace production \
            --set image.tag=${{ github.sha }}
```

### ArgoCD Integration

For GitOps-style deployments:

```yaml
apiVersion: argoproj.io/v1alpha1
kind: Application
metadata:
  name: koh-popo
spec:
  source:
    repoURL: https://github.com/your-org/koh-popo
    path: infra/helm/koh-popo
    targetRevision: HEAD
  destination:
    server: https://kubernetes.default.svc
    namespace: koh-popo
```