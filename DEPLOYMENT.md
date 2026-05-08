# HealthLine Deployment Guide

## Prerequisites

- Docker 24.0+ and Docker Compose v2+
- 4GB RAM minimum (8GB recommended)
- 20GB free disk space
- SSL certificates (for production)

## Environment Setup

1. **Copy environment file**
   ```bash
   cp .env.example .env
   ```

2. **Configure required variables**
   ```bash
   # Edit .env with your credentials
   vim .env
   ```

3. **Required credentials:**
   - Meta WhatsApp Business API (access token, phone number ID, app secret)
   - PostgreSQL credentials
   - JWT secret key (generate with `openssl rand -hex 32`)
   - Encryption key (generate with `python -c "from cryptography.fernet import Fernet; print(Fernet.generate_key().decode())"`)

## Development Deployment

```bash
# Start all services
make up

# Run database migrations
make migrate

# Seed test data
make seed

# View logs
make logs

# Run tests
make test
```

## Production Deployment

```bash
# Use production compose
docker-compose -f docker-compose.prod.yml up -d

# Verify all services are healthy
docker-compose -f docker-compose.prod.yml ps

# View logs
docker-compose -f docker-compose.prod.yml logs -f backend
```

## SSL Setup

1. Place certificates in `nginx/ssl/`:
   ```
   nginx/ssl/
   ├── cert.pem
   └── key.pem
   ```

2. Update `nginx/nginx.conf` to enable HTTPS.

3. Restart nginx:
   ```bash
   docker-compose restart nginx
   ```

## WhatsApp Webhook Configuration

1. **Meta Developer Dashboard** → Your App → WhatsApp → Configuration
2. **Callback URL:** `https://your-domain.com/webhook/whatsapp`
3. **Verify Token:** Match `WHATSAPP_VERIFY_TOKEN` in `.env`
4. **Webhook Fields:** Subscribe to `messages`

## Monitoring

- Backend health: `GET /health`
- Frontend health: `GET /health` (nginx static)
- Database: `docker-compose exec postgres pg_isready`
- Redis: `docker-compose exec redis redis-cli ping`

## Backup

```bash
# Database backup
docker-compose exec postgres pg_dump -U healthline healthline > backup.sql

# MinIO backup
mc mirror minio/healthline-media ./minio-backup
```

## Troubleshooting

| Issue | Solution |
|-------|----------|
| Webhook verification fails | Check `WHATSAPP_VERIFY_TOKEN` matches Meta dashboard |
| Messages not sending | Verify `HEALTHLINE_MAIN_WABA_ACCESS_TOKEN` |
| Database connection error | Check `DATABASE_URL` and ensure postgres is healthy |
| Redis connection error | Check `REDIS_URL` and ensure redis is running |
| 3D frontend not loading | Ensure WebGL is enabled in browser |
