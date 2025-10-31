# Deployment Guide

## Prerequisites

- Docker and Docker Compose
- Python 3.11+
- Node.js 18+
- AWS CLI (for AWS deployment)
- Terraform (for infrastructure)

## Local Development

### 1. Environment Setup

```bash
# Copy environment template
cp .env.example .env

# Edit .env with your configuration
# IMPORTANT: Update the Claude API key and other sensitive values
```

### 2. Start Services

```bash
# Using Docker Compose
docker-compose up -d

# Or using Make
make dev
```

### 3. Access the Application

- Frontend: http://localhost:3000
- API Gateway: http://localhost:8000
- API Documentation: http://localhost:8000/docs

### 4. Create First User

```bash
curl -X POST http://localhost:8000/auth/register \
  -H "Content-Type: application/json" \
  -d '{
    "email": "admin@example.com",
    "password": "SecurePass123!@#",
    "first_name": "Admin",
    "last_name": "User",
    "role": "admin"
  }'
```

## Production Deployment

### Option 1: Docker Deployment

```bash
# Build production images
docker-compose -f docker-compose.prod.yml build

# Start production services
docker-compose -f docker-compose.prod.yml up -d
```

### Option 2: AWS Deployment

#### Step 1: Configure AWS Credentials

```bash
aws configure
```

#### Step 2: Deploy Infrastructure

```bash
cd infrastructure/terraform

# Initialize Terraform
terraform init

# Review plan
terraform plan

# Apply infrastructure
terraform apply
```

#### Step 3: Deploy Services

```bash
# Build and push Docker images to ECR
aws ecr get-login-password --region us-east-1 | docker login --username AWS --password-stdin <account-id>.dkr.ecr.us-east-1.amazonaws.com

docker-compose -f docker-compose.prod.yml build
docker tag pilaw-api-gateway:latest <account-id>.dkr.ecr.us-east-1.amazonaws.com/pilaw-api-gateway:latest
docker push <account-id>.dkr.ecr.us-east-1.amazonaws.com/pilaw-api-gateway:latest

# Repeat for all services
```

#### Step 4: Update ECS Services

```bash
# Update ECS task definitions and services
aws ecs update-service --cluster pilaw-cluster --service api-gateway --force-new-deployment
```

## Environment Variables

### Required Variables

- `CLAUDE_API_KEY`: Your Claude API key
- `JWT_SECRET_KEY`: Secret key for JWT tokens
- `ENCRYPTION_KEY`: 32-character encryption key
- `DATABASE_URL`: PostgreSQL connection string
- `REDIS_URL`: Redis connection string

### Optional Variables

- `GOOGLE_MAPS_API_KEY`: For address validation
- `AWS_ACCESS_KEY_ID`: For S3 storage
- `AZURE_CLIENT_ID`: For M365 integration
- `SMTP_HOST`: For email notifications

## Security Checklist

- [ ] Change all default passwords
- [ ] Configure HTTPS/TLS
- [ ] Set up firewall rules
- [ ] Enable database encryption
- [ ] Configure backup strategy
- [ ] Set up monitoring and alerts
- [ ] Review HIPAA compliance settings
- [ ] Configure secrets management
- [ ] Enable audit logging
- [ ] Set up rate limiting

## Monitoring

### Health Checks

```bash
# Check all services
curl http://localhost:8000/health
curl http://localhost:8001/health  # Auth service
curl http://localhost:8002/health  # Case service
curl http://localhost:8003/health  # AI service
```

### Logs

```bash
# View all logs
docker-compose logs -f

# View specific service
docker-compose logs -f auth-service

# Using Make
make logs
```

### Metrics

Access Prometheus metrics at: http://localhost:8000/metrics

## Backup and Recovery

### Database Backup

```bash
# Backup PostgreSQL
docker-compose exec postgres pg_dump -U pilaw pilaw_db > backup.sql

# Restore PostgreSQL
docker-compose exec -T postgres psql -U pilaw pilaw_db < backup.sql
```

### Document Backup

```bash
# Backup local documents
tar -czf documents-backup.tar.gz /var/pilaw/documents

# Backup S3 documents
aws s3 sync s3://pilaw-documents ./documents-backup
```

## Scaling

### Horizontal Scaling

```bash
# Scale services
docker-compose up -d --scale case-service=3 --scale ai-service=2
```

### AWS Auto Scaling

Configure auto-scaling in Terraform:

```hcl
resource "aws_appautoscaling_target" "ecs_target" {
  max_capacity       = 10
  min_capacity       = 2
  resource_id        = "service/pilaw-cluster/api-gateway"
  scalable_dimension = "ecs:service:DesiredCount"
  service_namespace  = "ecs"
}
```

## Troubleshooting

### Service Not Starting

1. Check logs: `docker-compose logs <service-name>`
2. Verify environment variables
3. Check database connectivity
4. Verify Redis connectivity

### Database Connection Issues

1. Verify DATABASE_URL is correct
2. Check network connectivity
3. Verify database credentials
4. Check database is running

### AI Service Errors

1. Verify Claude API key is correct
2. Check API rate limits
3. Review error logs
4. Verify network connectivity to Anthropic API

## Support

For issues and questions:
- Review logs and error messages
- Check documentation in `/docs`
- Review GitHub issues
- Contact support team
