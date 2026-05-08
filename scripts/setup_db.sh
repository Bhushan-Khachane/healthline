#!/bin/bash
set -e

echo "Setting up HealthLine database..."

# Wait for PostgreSQL to be ready
until pg_isready -h postgres -U healthline -d healthline; do
    echo "Waiting for PostgreSQL..."
    sleep 2
done

# Run migrations
echo "Running Alembic migrations..."
cd /app
alembic upgrade head

echo "Database setup complete!"
