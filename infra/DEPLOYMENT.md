# Koh-Popo Deployment Guide

This guide covers deploying Koh-Popo web assurance framework in various environments.

## Quick Start

### Prerequisites

- Kubernetes cluster (1.20+)
- Helm 3.8+
- kubectl configured
- Docker (for local development)

### 1. Local Development with Docker Compose

```bash
# Clone the repository
git clone https://github.com/your-org/koh-popo.git
cd koh-popo

# Start all services
cd infra
docker-compose up -d

# Verify services are running
docker-compose ps

# Access the application
curl http://localhost:8000/health
```

Services will be available at:
- **API Server**: http://localhost:8000
- **Web UI**: http://localhost:3000
- **PostgreSQL**: localhost:5432
- **Redis**: localhost:6379
- **MinIO**: http://localhost:9000 (console: http://localhost:9001)
- **Prometheus**: http://localhost:9090
- **Grafana**: http://localhost:3001

### 2. Kubernetes Deployment with Helm

#### Add Required Repositories

```bash
helm repo add bitnami https://charts.bitnami.com/bitnami
helm repo update
```

#### Install Koh-Popo

```bash
cd infra/helm

# Install with default values
helm install koh-popo ./koh-popo --create-namespace --namespace koh-popo

# Or install with custom values
helm install koh-popo ./koh-popo \
  --namespace koh-popo \
  --create-namespace \
  --values values-production.yaml
```

#### Verify Installation

```bash
# Check pod status
kubectl get pods -n koh-popo

# Check services
kubectl get svc -n koh-popo

# View logs
kubectl logs -n koh-popo deployment/koh-popo-server
```

#### Access the Application

```bash
# Port forward to access locally
kubectl port-forward -n koh-popo svc/koh-popo-server 8000:80

# Or configure ingress (see ingress section)
```

## Production Deployment

### Configuration Files

Create production configuration files:

#### values-production.yaml
```yaml
# Production values for Koh-Popo
replicaCount: 3

image:
  tag: "v1.0.0"

config:
  logLevel: "INFO"
  jwt:
    secret: "your-secure-jwt-secret-here"

# High availability database
postgresql:
  enabled: true
  auth:
    database: "kohp"
    username: "kohp"
    password: "secure-password-here"
  primary:
    persistence:
      size: 100Gi
    resources:
      requests:
        memory: 2Gi
        cpu: 1000m
      limits:
        memory: 4Gi
        cpu: 2000m

# Redis configuration
redis:
  enabled: true
  auth:
    password: "redis-password-here"
  master:
    persistence:
      size: 50Gi
    resources:
      requests:
        memory: 1Gi
        cpu: 500m

# Storage configuration
persistence:
  enabled: true
  size: 100Gi
  storageClass: "fast-ssd"

# Worker configuration
worker:
  enabled: true
  replicaCount: 5
  resources:
    requests:
      memory: 2Gi
      cpu: 1000m
    limits:
      memory: 4Gi
      cpu: 2000m

# Ingress configuration
ingress:
  enabled: true
  className: "nginx"
  annotations:
    cert-manager.io/cluster-issuer: "letsencrypt-prod"
    nginx.ingress.kubernetes.io/ssl-redirect: "true"
  hosts:
    - host: koh-popo.yourdomain.com
      paths:
        - path: /
          pathType: Prefix
  tls:
    - secretName: koh-popo-tls
      hosts:
        - koh-popo.yourdomain.com

# Auto-scaling
autoscaling:
  enabled: true
  minReplicas: 3
  maxReplicas: 10
  targetCPUUtilizationPercentage: 70
  targetMemoryUtilizationPercentage: 80

# Resource limits
resources:
  limits:
    cpu: 2000m
    memory: 2Gi
  requests:
    cpu: 500m
    memory: 512Mi

# Security
networkPolicy:
  enabled: true

serviceAccount:
  create: true
  annotations: {}
```

#### secrets.yaml (Apply separately)
```yaml
apiVersion: v1
kind: Secret
metadata:
  name: koh-popo-secrets
  namespace: koh-popo
type: Opaque
data:
  jwt-secret: <base64-encoded-jwt-secret>
  db-password: <base64-encoded-db-password>
  redis-password: <base64-encoded-redis-password>
```

### Deploy to Production

```bash
# Create namespace
kubectl create namespace koh-popo

# Apply secrets
kubectl apply -f secrets.yaml

# Install with production values
helm install koh-popo ./koh-popo \
  --namespace koh-popo \
  --values values-production.yaml \
  --wait --timeout=10m

# Verify deployment
kubectl get all -n koh-popo
```

## Cloud Provider Specific Configurations

### AWS EKS

#### IAM Roles and Service Accounts

```yaml
# values-aws.yaml
serviceAccount:
  create: true
  annotations:
    eks.amazonaws.com/role-arn: arn:aws:iam::ACCOUNT:role/koh-popo-role

config:
  storage:
    type: "s3"
    bucket: "koh-popo-artifacts"
    region: "us-west-2"
```

#### Storage Classes

```yaml
# Use gp3 storage class
persistence:
  storageClass: "gp3"

postgresql:
  primary:
    persistence:
      storageClass: "gp3"
```

### Google GKE

#### Workload Identity

```yaml
# values-gcp.yaml
serviceAccount:
  create: true
  annotations:
    iam.gke.io/gcp-service-account: koh-popo@PROJECT.iam.gserviceaccount.com

config:
  storage:
    type: "gcs"
    bucket: "koh-popo-artifacts"
```

### Azure AKS

#### Managed Identity

```yaml
# values-azure.yaml
serviceAccount:
  create: true
  annotations:
    azure.workload.identity/client-id: CLIENT_ID

config:
  storage:
    type: "azure"
    container: "koh-popo-artifacts"
    storageAccount: "kohpopoartifacts"
```

## Ingress Configuration

### NGINX Ingress Controller

```bash
# Install NGINX ingress controller
helm repo add ingress-nginx https://kubernetes.github.io/ingress-nginx
helm install ingress-nginx ingress-nginx/ingress-nginx \
  --namespace ingress-nginx \
  --create-namespace
```

### Traefik Ingress Controller

```yaml
# values-traefik.yaml
ingress:
  enabled: true
  className: "traefik"
  annotations:
    traefik.ingress.kubernetes.io/router.tls: "true"
    cert-manager.io/cluster-issuer: "letsencrypt-prod"
```

### cert-manager for TLS

```bash
# Install cert-manager
helm repo add jetstack https://charts.jetstack.io
helm install cert-manager jetstack/cert-manager \
  --namespace cert-manager \
  --create-namespace \
  --set installCRDs=true
```

## Monitoring Setup

### Prometheus and Grafana

```bash
# Install Prometheus stack
helm repo add prometheus-community https://prometheus-community.github.io/helm-charts
helm install prometheus prometheus-community/kube-prometheus-stack \
  --namespace monitoring \
  --create-namespace \
  --values monitoring-values.yaml
```

#### monitoring-values.yaml
```yaml
prometheus:
  prometheusSpec:
    serviceMonitorSelectorNilUsesHelmValues: false
    additionalScrapeConfigs:
      - job_name: 'koh-popo'
        kubernetes_sd_configs:
          - role: pod
        relabel_configs:
          - source_labels: [__meta_kubernetes_pod_annotation_prometheus_io_scrape]
            action: keep
            regex: true

grafana:
  adminPassword: "admin-password"
  dashboardProviders:
    dashboardproviders.yaml:
      apiVersion: 1
      providers:
      - name: 'default'
        orgId: 1
        folder: ''
        type: file
        disableDeletion: false
        editable: true
        options:
          path: /var/lib/grafana/dashboards/default
```

### Application Metrics

Koh-Popo exposes metrics at `/metrics`:
- Request counts and duration
- Active scan counts
- Queue depth
- Database connection pool stats
- Plugin execution metrics

## Backup and Disaster Recovery

### Database Backup

```bash
# Create backup job
kubectl create job --from=cronjob/postgres-backup manual-backup-$(date +%Y%m%d)

# Manual backup
kubectl exec -n koh-popo deployment/postgresql -- \
  pg_dump -U kohp kohp | gzip > backup-$(date +%Y%m%d).sql.gz
```

### Artifact Backup

```bash
# Sync artifacts to cloud storage
kubectl exec -n koh-popo deployment/koh-popo-server -- \
  aws s3 sync /app/artifacts s3://koh-popo-backups/$(date +%Y%m%d)/
```

### Recovery Procedures

```bash
# Restore database
kubectl exec -i -n koh-popo deployment/postgresql -- \
  psql -U kohp -d kohp < backup.sql

# Restore artifacts
kubectl exec -n koh-popo deployment/koh-popo-server -- \
  aws s3 sync s3://koh-popo-backups/20240101/ /app/artifacts/
```

## Scaling and Performance

### Horizontal Pod Autoscaling

```yaml
autoscaling:
  enabled: true
  minReplicas: 2
  maxReplicas: 20
  metrics:
    - type: Resource
      resource:
        name: cpu
        target:
          type: Utilization
          averageUtilization: 70
    - type: Pods
      pods:
        metric:
          name: scan_queue_depth
        target:
          type: AverageValue
          averageValue: "10"
```

### Vertical Pod Autoscaling

```bash
# Install VPA
kubectl apply -f https://github.com/kubernetes/autoscaler/releases/latest/download/vpa-crd.yaml
kubectl apply -f https://github.com/kubernetes/autoscaler/releases/latest/download/vpa-rbac.yaml
kubectl apply -f https://github.com/kubernetes/autoscaler/releases/latest/download/vpa-deployment.yaml
```

```yaml
apiVersion: autoscaling.k8s.io/v1
kind: VerticalPodAutoscaler
metadata:
  name: koh-popo-vpa
spec:
  targetRef:
    apiVersion: apps/v1
    kind: Deployment
    name: koh-popo-server
  updatePolicy:
    updateMode: "Auto"
```

## Security Hardening

### Pod Security Standards

```yaml
# Pod security context
securityContext:
  runAsNonRoot: true
  runAsUser: 1001
  runAsGroup: 1001
  fsGroup: 1001

containerSecurityContext:
  allowPrivilegeEscalation: false
  readOnlyRootFilesystem: true
  capabilities:
    drop:
    - ALL
```

### Network Policies

Network policies are included in the Helm chart and can be enabled:

```yaml
networkPolicy:
  enabled: true
```

### Resource Limits

```yaml
resources:
  limits:
    cpu: 2000m
    memory: 2Gi
    ephemeral-storage: 1Gi
  requests:
    cpu: 100m
    memory: 256Mi
    ephemeral-storage: 100Mi
```

## Troubleshooting

### Common Issues

#### Pod Startup Issues

```bash
# Check pod events
kubectl describe pod -n koh-popo koh-popo-server-xxx

# Check logs
kubectl logs -n koh-popo koh-popo-server-xxx --previous

# Check resource constraints
kubectl top pod -n koh-popo
```

#### Database Connection Issues

```bash
# Test database connectivity
kubectl exec -n koh-popo deployment/koh-popo-server -- \
  python -c "import psycopg2; psycopg2.connect(host='postgresql', user='kohp', password='xxx', database='kohp')"

# Check database logs
kubectl logs -n koh-popo deployment/postgresql
```

#### Storage Issues

```bash
# Check PVC status
kubectl get pvc -n koh-popo

# Check storage class
kubectl describe storageclass

# Check node disk space
kubectl describe node
```

### Performance Tuning

#### Database Optimization

```yaml
postgresql:
  primary:
    configuration: |
      max_connections = 200
      shared_buffers = 256MB
      effective_cache_size = 1GB
      work_mem = 4MB
      maintenance_work_mem = 64MB
      checkpoint_completion_target = 0.9
      wal_buffers = 16MB
```

#### Application Tuning

```yaml
config:
  workers: 8
  dbPoolSize: 20
  dbMaxOverflow: 30
  redisPoolSize: 10
```

### Log Analysis

```bash
# Centralized logging with ELK stack
helm repo add elastic https://helm.elastic.co
helm install elasticsearch elastic/elasticsearch --namespace logging --create-namespace
helm install kibana elastic/kibana --namespace logging
helm install filebeat elastic/filebeat --namespace logging
```

## Maintenance

### Upgrades

```bash
# Update Helm chart
helm repo update

# Upgrade deployment
helm upgrade koh-popo ./koh-popo \
  --namespace koh-popo \
  --values values-production.yaml

# Rollback if needed
helm rollback koh-popo 1 --namespace koh-popo
```

### Health Checks

```bash
# Application health
curl http://koh-popo.yourdomain.com/health

# Database health
kubectl exec -n koh-popo deployment/postgresql -- pg_isready

# Redis health
kubectl exec -n koh-popo deployment/redis -- redis-cli ping
```

This deployment guide provides comprehensive coverage for running Koh-Popo in production environments with proper security, monitoring, and scalability considerations.