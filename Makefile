.PHONY: help install dev-install setup test lint format type-check clean docker-up docker-down migrate

help:  ## Show this help message
	@echo 'Usage: make [target]'
	@echo ''
	@echo 'Available targets:'
	@grep -E '^[a-zA-Z_-]+:.*?## .*$$' $(MAKEFILE_LIST) | sort | awk 'BEGIN {FS = ":.*?## "}; {printf "  \033[36m%-20s\033[0m %s\n", $$1, $$2}'

install:  ## Install production dependencies
	pip install -r requirements.txt

dev-install:  ## Install development dependencies
	pip install -r requirements.txt
	pre-commit install

setup:  ## Initial project setup
	cp .env.example .env
	@echo "✅ Created .env file - please update with your credentials"
	mkdir -p models logs data/raw data/processed
	@echo "✅ Created project directories"

test:  ## Run tests with coverage
	pytest tests/ -v --cov=core --cov=infrastructure --cov=presentation --cov-report=term-missing

test-unit:  ## Run unit tests only
	pytest tests/unit/ -v

test-integration:  ## Run integration tests only
	pytest tests/integration/ -v

test-e2e:  ## Run end-to-end tests
	pytest tests/e2e/ -v

lint:  ## Run linting
	ruff check .

format:  ## Format code
	black .
	ruff check --fix .

type-check:  ## Run type checking
	mypy core/ infrastructure/ presentation/

clean:  ## Clean up generated files
	find . -type f -name '*.pyc' -delete
	find . -type d -name '__pycache__' -delete
	find . -type d -name '.pytest_cache' -exec rm -rf {} +
	find . -type d -name '.ruff_cache' -exec rm -rf {} +
	rm -rf htmlcov/ .coverage build/ dist/ *.egg-info

docker-up:  ## Start all services
	docker-compose up -d
	@echo "✅ Services starting..."
	@echo "  PostgreSQL: localhost:5432"
	@echo "  Redis: localhost:6379"
	@echo "  Kafka: localhost:9092"
	@echo "  Prometheus: localhost:9090"
	@echo "  Grafana: localhost:3001"

docker-down:  ## Stop all services
	docker-compose down

docker-restart:  ## Restart all services
	docker-compose restart

docker-logs:  ## View service logs
	docker-compose logs -f

migrate:  ## Run database migrations
	alembic upgrade head

migrate-create:  ## Create new migration
	@read -p "Enter migration message: " msg; \
	alembic revision --autogenerate -m "$$msg"

migrate-rollback:  ## Rollback last migration
	alembic downgrade -1

run-api:  ## Run API server
	uvicorn presentation.api.main:app --reload --host 0.0.0.0 --port 8000

run-dev:  ## Run in development mode with auto-reload
	uvicorn presentation.api.main:app --reload --host 0.0.0.0 --port 8000 --log-level debug

check:  ## Run all checks (lint, type, test)
	@echo "Running linting..."
	$(MAKE) lint
	@echo "\nRunning type checking..."
	$(MAKE) type-check
	@echo "\nRunning tests..."
	$(MAKE) test

ci:  ## Run CI pipeline locally
	$(MAKE) format
	$(MAKE) lint
	$(MAKE) type-check
	$(MAKE) test

all: clean install setup docker-up migrate  ## Complete setup
