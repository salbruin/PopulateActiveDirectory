.PHONY: help install test dev prod clean

help:
	@echo "PI Law Platform - Make Commands"
	@echo ""
	@echo "  install     - Install all dependencies"
	@echo "  test        - Run all tests"
	@echo "  dev         - Start development environment"
	@echo "  prod        - Start production environment"
	@echo "  clean       - Clean up containers and volumes"
	@echo "  logs        - View logs from all services"

install:
	@echo "Installing backend dependencies..."
	cd shared && pip install -r requirements.txt
	@echo "Installing frontend dependencies..."
	cd frontend && npm install

test:
	@echo "Running backend tests..."
	pytest services/*/tests/ -v --cov
	@echo "Running frontend tests..."
	cd frontend && npm test -- --coverage --watchAll=false

dev:
	@echo "Starting development environment..."
	docker-compose up -d
	@echo "Services started. Access the application at http://localhost:3000"

prod:
	@echo "Starting production environment..."
	docker-compose -f docker-compose.prod.yml up -d

clean:
	@echo "Cleaning up..."
	docker-compose down -v
	docker-compose -f docker-compose.prod.yml down -v

logs:
	docker-compose logs -f

deploy-aws:
	@echo "Deploying to AWS..."
	cd infrastructure/terraform && terraform init && terraform apply
