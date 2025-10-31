# Getting Started with PI Law Platform

## Quick Start (5 minutes)

### 1. Prerequisites
Ensure you have installed:
- Docker Desktop (includes Docker and Docker Compose)
- Git

### 2. Clone and Configure

```bash
# Clone the repository
git clone <repository-url>
cd PopulateActiveDirectory

# Copy environment template
cp .env.example .env

# IMPORTANT: Edit .env and update these values:
# - CLAUDE_API_KEY (your Claude API key is already set)
# - SECRET_KEY (generate a secure random string)
# - JWT_SECRET_KEY (generate another secure random string)
# - ENCRYPTION_KEY (32-character string)
```

### 3. Start the Platform

```bash
# Start all services
docker-compose up -d

# Wait for services to be ready (30-60 seconds)
# Check status
docker-compose ps
```

### 4. Access the Platform

- **Frontend**: http://localhost:3000
- **API Documentation**: http://localhost:8000/docs
- **API Gateway**: http://localhost:8000

### 5. Create Your First User

```bash
curl -X POST http://localhost:8000/auth/register \
  -H "Content-Type: application/json" \
  -d '{
    "email": "your-email@example.com",
    "password": "YourSecurePassword123!",
    "first_name": "Your",
    "last_name": "Name",
    "role": "attorney"
  }'
```

### 6. Login

Visit http://localhost:3000/login and use your credentials.

## Key Features to Explore

### 1. AI Document Analysis
- Upload documents (PDF, DOCX)
- Get instant AI-powered analysis
- Extract key facts and recommendations

### 2. Case Management
- Create and manage personal injury cases
- Track case timeline and events
- Manage clients and opposing parties

### 3. AI Assistant
- Ask legal questions
- Get case recommendations
- Research case law

### 4. Document Generation
- Generate legal documents using AI
- Customize templates
- Attorney review and approval workflow

## Architecture Overview

```
Frontend (React)
    ↓
API Gateway (Port 8000)
    ↓
Microservices:
  - Auth Service (8001): User authentication
  - Case Service (8002): Case management
  - AI Service (8003): Claude AI integration
  - Document Service (8004): Document handling
  - Storage Service (8005): File storage
  - M365 Service (8006): Microsoft integration
  - Notification Service (8007): Alerts
    ↓
Data Layer:
  - PostgreSQL: Primary database
  - Redis: Cache and sessions
  - RabbitMQ: Message queue
  - S3/Local: Document storage
```

## Development Workflow

### Running Tests

```bash
# Backend tests
pytest services/*/tests/ -v

# Frontend tests
cd frontend && npm test

# Run all tests
make test
```

### Viewing Logs

```bash
# All services
docker-compose logs -f

# Specific service
docker-compose logs -f ai-service

# Using Make
make logs
```

### Stopping Services

```bash
# Stop all services
docker-compose down

# Stop and remove volumes (fresh start)
docker-compose down -v
```

## Common Tasks

### Add a New Case

```bash
curl -X POST http://localhost:8000/cases \
  -H "Authorization: Bearer YOUR_TOKEN" \
  -H "Content-Type: application/json" \
  -d '{
    "title": "Smith v. Jones - Motor Vehicle Accident",
    "case_type": "motor_vehicle_accident",
    "incident_date": "2024-01-15",
    "jurisdiction": "Georgia"
  }'
```

### Analyze a Document with AI

```bash
curl -X POST http://localhost:8000/ai/analyze-document \
  -H "Authorization: Bearer YOUR_TOKEN" \
  -H "Content-Type: application/json" \
  -d '{
    "document_id": "doc-123",
    "document_type": "medical_record",
    "document_text": "Your document text here...",
    "case_context": {}
  }'
```

### Get Case Recommendations

```bash
curl -X POST http://localhost:8000/ai/case-recommendations \
  -H "Authorization: Bearer YOUR_TOKEN" \
  -H "Content-Type: application/json" \
  -d '{
    "case_id": "case-123",
    "case_type": "motor_vehicle_accident",
    "case_status": "investigation",
    "incident_date": "2024-01-15",
    "case_summary": "Rear-end collision with injuries",
    "available_evidence": ["police_report", "medical_records"]
  }'
```

## Troubleshooting

### Services Won't Start

1. Check Docker is running: `docker ps`
2. Check logs: `docker-compose logs`
3. Verify ports aren't in use: `lsof -i :8000`

### Database Connection Errors

1. Wait for database to be ready (can take 30-60 seconds on first start)
2. Check database health: `docker-compose exec postgres pg_isready`
3. Restart database: `docker-compose restart postgres`

### AI Service Errors

1. Verify Claude API key in `.env`
2. Check AI service logs: `docker-compose logs ai-service`
3. Verify network connectivity

### Frontend Build Issues

1. Rebuild frontend: `docker-compose up -d --build frontend`
2. Clear cache: `docker-compose down && docker-compose up -d`

## Next Steps

1. **Customize Logo**: Update `frontend/public/logo.png`
2. **Configure Integrations**: Add Google Maps API, M365 credentials
3. **Set Up Email**: Configure SMTP settings for notifications
4. **Production Deployment**: See `DEPLOYMENT.md`
5. **Security Review**: Complete the security checklist

## Support

- Documentation: `/docs` directory
- API Docs: http://localhost:8000/docs
- Deployment Guide: `DEPLOYMENT.md`
- Architecture: `README.md`

## Important Notes

### HIPAA Compliance
- All PHI is encrypted at rest and in transit
- Audit logs track all data access
- Ensure proper configuration before production use

### Security
- Change all default passwords
- Use strong secrets
- Enable HTTPS in production
- Regular security audits

### Performance
- Redis caching for improved performance
- Background jobs for heavy operations
- Horizontal scaling supported

Happy case management! 🚀
