# AI-First Personal Injury Law Platform

A comprehensive, HIPAA-compliant case management system for personal injury attorneys powered by Claude AI.

## 🚀 Features

### AI-Powered Capabilities
- **Document Analysis**: Automatically examine and extract insights from case documents
- **Case Recommendations**: AI-driven next steps and strategy recommendations
- **Case Law Research**: Automated legal research and precedent identification
- **Document Generation**: AI-assisted creation of legal documents (discoveries, interrogatories, filings)

### Case Management
- Complete lifecycle management from intake to disposition
- Optimized for Georgia personal injury cases
- Timeline tracking and milestone management
- Client and opposing party management
- Medical records and evidence tracking

### Document Management
- PDF generation with metadata and branding
- Multi-storage support (Local, S3, SharePoint)
- In-browser viewing and editing
- Version control and audit trails

### Security & Compliance
- HIPAA-compliant architecture
- Deep data validation on all inputs
- XSS and injection protection
- OWASP Top 10 compliance
- End-to-end encryption for sensitive data
- Comprehensive audit logging

### Integrations
- **Microsoft 365**: Full integration with Outlook, Teams, OneDrive, SharePoint
- **Claude AI**: Advanced language model for legal analysis
- **Google Maps API**: Address validation and verification
- **Cloud Storage**: AWS S3 and Azure integration

## 🏗️ Architecture

### Microservices
- **API Gateway**: Request routing and rate limiting
- **Auth Service**: Authentication, authorization, and user management
- **Case Management Service**: Core case management functionality
- **AI Service**: Claude API integration and AI features
- **Document Service**: Document generation, storage, and management
- **Storage Service**: Multi-backend storage abstraction
- **M365 Integration Service**: Microsoft 365 connectivity
- **Notification Service**: Email, SMS, and in-app notifications

### Technology Stack
- **Backend**: Python 3.11+ with FastAPI
- **Frontend**: React 18+ with TypeScript
- **Database**: PostgreSQL with encryption at rest
- **Cache**: Redis for session and data caching
- **Message Queue**: RabbitMQ for async processing
- **Storage**: Local, AWS S3, Azure Blob, SharePoint
- **Container**: Docker & Docker Compose
- **Orchestration**: Kubernetes (AWS EKS)
- **IaC**: Terraform for AWS infrastructure

## 📦 Quick Start

### Prerequisites
- Docker and Docker Compose
- Python 3.11+
- Node.js 18+
- PostgreSQL 15+
- Redis 7+

### Local Development

1. **Clone the repository**
```bash
git clone <repository-url>
cd PopulateActiveDirectory
```

2. **Set up environment variables**
```bash
cp .env.example .env
# Edit .env with your configuration
```

3. **Start services with Docker Compose**
```bash
docker-compose up -d
```

4. **Access the application**
- Frontend: http://localhost:3000
- API Gateway: http://localhost:8000
- API Documentation: http://localhost:8000/docs

### Manual Setup

#### Backend Services
```bash
cd services/<service-name>
python -m venv venv
source venv/bin/activate  # On Windows: venv\Scripts\activate
pip install -r requirements.txt
uvicorn main:app --reload --port <port>
```

#### Frontend
```bash
cd frontend
npm install
npm start
```

## 🧪 Testing

### Backend Tests
```bash
cd services/<service-name>
pytest tests/ -v --cov=./ --cov-report=html
```

### Frontend Tests
```bash
cd frontend
npm test
npm run test:coverage
```

### Integration Tests
```bash
docker-compose -f docker-compose.test.yml up --abort-on-container-exit
```

## 🚢 Deployment

### Docker Deployment
```bash
docker-compose -f docker-compose.prod.yml up -d
```

### AWS Deployment
```bash
cd infrastructure/terraform
terraform init
terraform plan
terraform apply
```

## 📊 Monitoring & Logging

- **Logs**: Centralized logging with structured JSON format
- **Metrics**: Prometheus metrics exposed on `/metrics` endpoint
- **Tracing**: Distributed tracing with OpenTelemetry
- **Health Checks**: `/health` and `/ready` endpoints on all services

## 🔒 Security

- All sensitive data encrypted at rest and in transit
- Regular security audits and dependency updates
- Secrets management with AWS Secrets Manager / Azure Key Vault
- Rate limiting and DDoS protection
- HIPAA compliance documentation in `/docs/compliance`

## 📚 Documentation

- API Documentation: `/docs/api`
- User Guide: `/docs/user-guide`
- Development Guide: `/docs/development`
- Deployment Guide: `/docs/deployment`
- Security & Compliance: `/docs/compliance`

## 🤝 Contributing

Please read our contributing guidelines and code of conduct before submitting pull requests.

## 📄 License

Copyright © 2024. All rights reserved.

## 🆘 Support

For support, please contact your system administrator or open an issue in the repository.
