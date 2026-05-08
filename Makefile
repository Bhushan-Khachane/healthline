.PHONY: up down build migrate seed test logs shell-backend shell-db

# Docker Compose
up:
	docker-compose up -d

down:
	docker-compose down

build:
	docker-compose build

logs:
	docker-compose logs -f

# Backend
shell-backend:
	docker-compose exec backend bash

shell-db:
	docker-compose exec postgres psql -U healthline -d healthline

# Database
migrate:
	docker-compose exec backend alembic upgrade head

makemigrations:
	docker-compose exec backend alembic revision --autogenerate -m "$(msg)"

seed:
	docker-compose exec backend python scripts/seed_data.py

# Testing
test:
	docker-compose exec backend pytest -v

test-agents:
	docker-compose exec backend pytest tests/test_agents.py -v

test-webhook:
	docker-compose exec backend pytest tests/test_webhook.py -v

test-services:
	docker-compose exec backend pytest tests/test_services.py -v

# Frontend
shell-frontend:
	docker-compose exec frontend sh

# Utilities
format:
	docker-compose exec backend black app/ tests/
	docker-compose exec backend isort app/ tests/

lint:
	docker-compose exec backend flake8 app/ tests/

db-reset:
	docker-compose down -v
	docker-compose up -d postgres
	sleep 3
	make migrate
	make seed
