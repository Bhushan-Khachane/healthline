# HealthLine Environment Setup Guide

Complete guide to obtaining and configuring all API keys and credentials required to run HealthLine.

---

## Quick Reference Table

| Variable | Required | Source | Used By |
|----------|----------|--------|---------|
| `DATABASE_URL` | Yes | Docker Compose (local) or managed Postgres (prod) | SQLAlchemy |
| `REDIS_URL` | Yes | Docker Compose (local) or managed Redis (prod) | Celery, debounce cache |
| `HEALTHLINE_MAIN_WABA_ACCESS_TOKEN` | Yes | Meta Developer Portal | HealthLine Main WABA |
| `HEALTHLINE_MAIN_PHONE_NUMBER_ID` | Yes | Meta Business Manager | HealthLine Main WABA |
| `HEALTHLINE_MAIN_APP_SECRET` | Yes | Meta App Dashboard | Webhook signature verification |
| `WHATSAPP_VERIFY_TOKEN` | Yes | Any random string you choose | Webhook verification |
| `WHATSAPP_API_VERSION` | No | Default: `v19.0` | Meta Graph API |
| `OLLAMA_BASE_URL` | Yes (local) | Ollama installation | Primary LLM |
| `OLLAMA_MODEL` | No | Default: `kimi-k2.6:cloud` | Primary LLM |
| `OLLAMA_EMBED_MODEL` | No | Default: `nomic-embed-text` | Embeddings |
| `GEMINI_API_KEY` | Yes | Google Cloud Console | Fallback LLM |
| `SARVAM_API_KEY` | Yes (Prod) | Sarvam AI Dashboard | Indic voice STT |
| `RAZORPAY_KEY_ID` | Yes (Prod) | Razorpay Dashboard | Payments |
| `RAZORPAY_KEY_SECRET` | Yes (Prod) | Razorpay Dashboard | Payments |
| `RAZORPAY_WEBHOOK_SECRET` | Yes (Prod) | Razorpay Dashboard | Payment webhooks |
| `JWT_SECRET_KEY` | Yes | Generate with `openssl rand -hex 32` | Auth tokens |
| `ENCRYPTION_KEY` | Yes | Generate with `openssl rand -hex 32` | Fernet encryption |
| `OPENFDA_API_KEY` | No | No key needed | Drug data |
| `GOOGLE_MAPS_API_KEY` | Yes (Prod) | Google Cloud Console | Geocoding |
| `MINIO_ENDPOINT` | Yes | Docker Compose | Media storage |
| `MINIO_ACCESS_KEY` | Yes | Docker Compose | Media storage |
| `MINIO_SECRET_KEY` | Yes | Docker Compose | Media storage |
| `CELERY_BROKER_URL` | Yes | Docker Compose | Task queue |
| `CELERY_RESULT_BACKEND` | Yes | Docker Compose | Task results |
| `SENTRY_DSN` | No | Sentry dashboard | Error tracking |

---

## Step-by-Step Setup Instructions

### 1. Meta WhatsApp Business API

**Purpose:** Send and receive WhatsApp messages via Meta's official Cloud API.

**Steps:**

1. Go to [Meta for Developers](https://developers.facebook.com/)
2. Create a Business Account (if you don't have one)
3. Create a new App:
   - Select "Business" as app type
   - App name: `HealthLine Main`
   - Contact email: your business email
4. Add WhatsApp product to your app
5. Create a WhatsApp Business Account (WABA):
   - Go to Business Manager → WhatsApp Accounts → Add
   - Verify your business (may take 2-7 days)
6. Add a phone number:
   - Business Settings → WhatsApp Business Account → Phone Numbers → Add
   - Verify via OTP
   - Note the `Phone Number ID` (looks like `123456789012345`)
7. Generate an Access Token:
   - App Dashboard → WhatsApp → API Setup → Generate Access Token
   - Select "System User" token with `whatsapp_business_messaging` and `whatsapp_business_management` permissions
   - **Important:** This token expires in 60 days unless you use a System User with admin role
8. Get App Secret:
   - App Dashboard → Settings → Basic → App Secret → Show
   - Used for webhook HMAC-SHA256 signature verification
9. Configure Webhook:
   - App Dashboard → WhatsApp → Configuration → Webhooks → Edit
   - Callback URL: `https://your-domain.com/webhook/whatsapp`
   - Verify Token: any random string (set as `WHATSAPP_VERIFY_TOKEN`)
   - Subscribe to `messages` field
10. For each provider clinic, repeat steps 5-9 in their own Meta Business Manager, or use the provisioning script:
    ```bash
    python scripts/provision_waba.py --provider-id <uuid> --phone-number +91XXXXXXXXXX
    ```

**Variables to set:**
```bash
HEALTHLINE_MAIN_WABA_ACCESS_TOKEN=EAABsbCS1iHgBA...
HEALTHLINE_MAIN_PHONE_NUMBER_ID=123456789012345
HEALTHLINE_MAIN_APP_SECRET=a1b2c3d4e5f6...
WHATSAPP_VERIFY_TOKEN=healthline_webhook_verify_token_2024
```

---

### 2. Google Cloud / Gemini API

**Purpose:** Fallback LLM for reasoning, vision, and Indic language voice transcription.

**Steps:**

1. Go to [Google Cloud Console](https://console.cloud.google.com/)
2. Create a new project (e.g., `healthline-ai`)
3. Enable APIs:
   - Go to "APIs & Services" → "Library"
   - Search and enable:
     - "Gemini API" (or "Vertex AI API")
     - "Maps JavaScript API" (for geocoding)
     - "Maps Geocoding API"
4. Create API Key:
   - "APIs & Services" → "Credentials" → "Create Credentials" → "API Key"
   - Restrict the key to the enabled APIs above
   - Optionally restrict by IP or HTTP referrer
5. For production, set up a service account instead of API key for better security

**Variables to set:**
```bash
GEMINI_API_KEY=AIzaSyB...
GOOGLE_MAPS_API_KEY=AIzaSyC...
```

---

### 3. Razorpay Payments

**Purpose:** Payment links, subscription billing, and HealthLine Pro upgrades.

**Steps:**

1. Go to [Razorpay Dashboard](https://dashboard.razorpay.com/)
2. Sign up / Log in with your business account
3. Complete KYC verification (required for live mode)
4. Get API Keys:
   - Dashboard → Account & Settings → API Keys
   - Generate Key ID and Key Secret
   - **Important:** Use Test Mode keys for development, Live Mode for production
5. Set up Webhook:
   - Dashboard → Account & Settings → Webhooks → Add New Webhook
   - URL: `https://your-domain.com/api/v1/payments/webhook`
   - Secret: Generate a random string
   - Subscribe to events: `payment.captured`, `subscription.activated`, `subscription.cancelled`

**Variables to set:**
```bash
RAZORPAY_KEY_ID=rzp_test_...
RAZORPAY_KEY_SECRET=...
RAZORPAY_WEBHOOK_SECRET=healthline_razorpay_webhook_secret_...
```

---

### 4. Sarvam AI (Indic Voice Transcription)

**Purpose:** Speech-to-text for Hindi, Marathi, Tamil, Telugu, Kannada, Bengali.

**Steps:**

1. Go to [Sarvam AI Dashboard](https://dashboard.sarvam.ai/)
2. Sign up with your business email
3. Navigate to API Keys section
4. Generate a new API key
5. Note the base URL (usually `https://api.sarvam.ai`)

**Variables to set:**
```bash
SARVAM_API_KEY=...
```

---

### 5. OpenFDA (Drug Data)

**Purpose:** Drug interaction checking, generic substitution, Schedule H verification.

**Steps:**

1. No API key required for basic usage
2. Rate limit: 240 requests per minute per IP
3. For higher limits, email openfda@fda.hhs.gov
4. Documentation: [open.fda.gov/apis/drug/](https://open.fda.gov/apis/drug/)

**Variables:** None needed. Hardcoded in `app/services/pharmacy_service.py`.

---

### 6. PostgreSQL + pgvector

**Purpose:** Primary database with vector extension for semantic search on lab reports.

**Local (Docker):**
```bash
# Already configured in docker-compose.yml
docker-compose up -d postgres
```

**Production (Managed):**
1. Use AWS RDS PostgreSQL 15+ or Google Cloud SQL
2. Enable `pgvector` extension:
   ```sql
   CREATE EXTENSION IF NOT EXISTS vector;
   ```
3. Create database and user:
   ```sql
   CREATE DATABASE healthline;
   CREATE USER healthline WITH PASSWORD 'your_strong_password';
   GRANT ALL PRIVILEGES ON DATABASE healthline TO healthline;
   ```

**Variables to set:**
```bash
DATABASE_URL=postgresql+asyncpg://healthline:healthline@postgres:5432/healthline
# Production example:
# DATABASE_URL=postgresql+asyncpg://healthline:STRONG_PASSWORD@your-db-host:5432/healthline
```

---

### 7. Redis

**Purpose:** Celery broker, task results, message debounce cache, rate limiting.

**Local (Docker):**
```bash
# Already configured in docker-compose.yml
docker-compose up -d redis
```

**Production (Managed):**
1. Use AWS ElastiCache or Redis Cloud
2. Enable persistence for task durability
3. Set up VPC security groups to allow backend access

**Variables to set:**
```bash
REDIS_URL=redis://redis:6379/0
CELERY_BROKER_URL=redis://redis:6379/0
CELERY_RESULT_BACKEND=redis://redis:6379/0
```

---

### 8. MinIO (S3-Compatible Storage)

**Purpose:** Store patient media (lab reports, prescriptions, voice notes).

**Local (Docker):**
```bash
# Already configured in docker-compose.yml
docker-compose up -d minio
# Access console at http://localhost:9001 (minioadmin/minioadmin)
```

**Production (AWS S3 or MinIO cluster):**
1. Create S3 bucket or MinIO deployment
2. Create IAM user with restricted permissions:
   ```json
   {
     "Version": "2012-10-17",
     "Statement": [
       {
         "Effect": "Allow",
         "Action": ["s3:PutObject", "s3:GetObject", "s3:DeleteObject"],
         "Resource": "arn:aws:s3:::healthline-media/*"
       }
     ]
   }
   ```

**Variables to set:**
```bash
MINIO_ENDPOINT=minio:9000
MINIO_ACCESS_KEY=minioadmin
MINIO_SECRET_KEY=minioadmin
MINIO_BUCKET_NAME=healthline-media
MINIO_SECURE=false
# Production S3 example:
# MINIO_ENDPOINT=s3.amazonaws.com
# MINIO_SECURE=true
```

---

### 9. Ollama (Local LLM)

**Purpose:** Primary LLM for reasoning and vision. Runs locally, no API key needed.

**Steps:**

1. Install Ollama:
   ```bash
   # macOS
   brew install ollama
   
   # Linux
   curl -fsSL https://ollama.com/install.sh | sh
   ```
2. Pull models:
   ```bash
   ollama pull kimi-k2.6:cloud
   ollama pull nomic-embed-text
   ```
3. Start Ollama server:
   ```bash
   ollama serve
   ```
4. For Docker deployment, use the official Ollama image or run on host network

**Variables to set:**
```bash
OLLAMA_BASE_URL=http://localhost:11434
OLLAMA_MODEL=kimi-k2.6:cloud
OLLAMA_EMBED_MODEL=nomic-embed-text
```

---

### 10. Security Keys

Generate these once and store securely (use a password manager or secret manager like AWS Secrets Manager / HashiCorp Vault):

```bash
# JWT signing key
JWT_SECRET_KEY=$(openssl rand -hex 32)

# Fernet encryption key (must be 32 bytes, base64-encoded)
# Python: from cryptography.fernet import Fernet; Fernet.generate_key()
ENCRYPTION_KEY=$(python3 -c "from cryptography.fernet import Fernet; print(Fernet.generate_key().decode())")
```

**Variables to set:**
```bash
JWT_SECRET_KEY=your_random_64_char_hex_string
JWT_ALGORITHM=HS256
JWT_EXPIRATION_HOURS=24
ENCRYPTION_KEY=your_fernet_key_32_bytes_base64==
```

---

## Example .env Files

### Local Development

```bash
# Environment
ENVIRONMENT=development
DEBUG=true
ALLOWED_ORIGINS=http://localhost:3000,http://localhost:8000

# Database
DATABASE_URL=postgresql+asyncpg://healthline:healthline@postgres:5432/healthline
DATABASE_POOL_SIZE=20
DATABASE_MAX_OVERFLOW=10

# Redis
REDIS_URL=redis://redis:6379/0
REDIS_POOL_SIZE=50

# MinIO
MINIO_ENDPOINT=minio:9000
MINIO_ACCESS_KEY=minioadmin
MINIO_SECRET_KEY=minioadmin
MINIO_BUCKET_NAME=healthline-media
MINIO_SECURE=false

# HealthLine Main WABA
HEALTHLINE_MAIN_WABA_ACCESS_TOKEN=your_main_access_token
HEALTHLINE_MAIN_PHONE_NUMBER_ID=your_main_phone_number_id
HEALTHLINE_MAIN_APP_SECRET=your_main_app_secret
WHATSAPP_VERIFY_TOKEN=healthline_dev_verify_token
WHATSAPP_API_VERSION=v19.0

# LLM
OLLAMA_BASE_URL=http://host.docker.internal:11434
OLLAMA_MODEL=kimi-k2.6:cloud
OLLAMA_EMBED_MODEL=nomic-embed-text
GEMINI_API_KEY=your_gemini_key
SARVAM_API_KEY=your_sarvam_key

# Payments (use Razorpay test keys)
RAZORPAY_KEY_ID=rzp_test_...
RAZORPAY_KEY_SECRET=...
RAZORPAY_WEBHOOK_SECRET=razorpay_dev_webhook_secret

# Auth
JWT_SECRET_KEY=dev_jwt_secret_change_in_production
JWT_ALGORITHM=HS256
JWT_EXPIRATION_HOURS=24
ENCRYPTION_KEY=dev_encryption_key_change_in_production_32bytes==

# External APIs
OPENFDA_API_KEY=
GOOGLE_MAPS_API_KEY=your_maps_key

# Monitoring
LOG_LEVEL=INFO
SENTRY_DSN=

# Celery
CELERY_BROKER_URL=redis://redis:6379/0
CELERY_RESULT_BACKEND=redis://redis:6379/0
```

### Production

```bash
# Environment
ENVIRONMENT=production
DEBUG=false
ALLOWED_ORIGINS=https://dashboard.healthline.in,https://api.healthline.in

# Database (use managed Postgres)
DATABASE_URL=postgresql+asyncpg://healthline:STRONG_PASSWORD@your-db-host:5432/healthline
DATABASE_POOL_SIZE=50
DATABASE_MAX_OVERFLOW=20

# Redis (use managed Redis)
REDIS_URL=redis://your-redis-host:6379/0
REDIS_POOL_SIZE=100

# MinIO (use AWS S3 or managed MinIO)
MINIO_ENDPOINT=s3.amazonaws.com
MINIO_ACCESS_KEY=your_iam_access_key
MINIO_SECRET_KEY=your_iam_secret_key
MINIO_BUCKET_NAME=healthline-prod-media
MINIO_SECURE=true

# HealthLine Main WABA
HEALTHLINE_MAIN_WABA_ACCESS_TOKEN=EAAB...
HEALTHLINE_MAIN_PHONE_NUMBER_ID=123456789012345
HEALTHLINE_MAIN_APP_SECRET=your_app_secret
WHATSAPP_VERIFY_TOKEN=healthline_prod_verify_token_random_string
WHATSAPP_API_VERSION=v19.0

# LLM
OLLAMA_BASE_URL=http://ollama-internal:11434
OLLAMA_MODEL=kimi-k2.6:cloud
OLLAMA_EMBED_MODEL=nomic-embed-text
GEMINI_API_KEY=your_gemini_key
SARVAM_API_KEY=your_sarvam_key

# Payments (use Razorpay live keys)
RAZORPAY_KEY_ID=rzp_live_...
RAZORPAY_KEY_SECRET=...
RAZORPAY_WEBHOOK_SECRET=razorpay_prod_webhook_secret

# Auth (use strong random keys)
JWT_SECRET_KEY=$(openssl rand -hex 32)
JWT_ALGORITHM=HS256
JWT_EXPIRATION_HOURS=24
ENCRYPTION_KEY=$(python3 -c "from cryptography.fernet import Fernet; print(Fernet.generate_key().decode())")

# External APIs
OPENFDA_API_KEY=
GOOGLE_MAPS_API_KEY=your_maps_key

# Monitoring
LOG_LEVEL=WARNING
SENTRY_DSN=https://your-sentry-dsn

# Celery
CELERY_BROKER_URL=redis://your-redis-host:6379/0
CELERY_RESULT_BACKEND=redis://your-redis-host:6379/0
```

---

## Provider WABA Onboarding

When a new clinic/hospital is onboarded:

1. **Admin creates Provider** via dashboard or API
2. **Admin runs provisioning script:**
   ```bash
   python scripts/provision_waba.py \
     --provider-id <provider_uuid> \
     --business-name "Apollo Clinic Pune" \
     --phone-number +91-20-XXXX-XXXX \
     --business-category HEALTH
   ```
3. **Script output:**
   - `whatsapp_phone_number_id`
   - `whatsapp_business_account_id`
   - Access token (stored encrypted in DB)
   - App secret (stored encrypted in DB)
4. **Admin enters credentials** in Provider settings dashboard
5. **System encrypts and stores** credentials using `ENCRYPTION_KEY`
6. **Webhook automatically routes** messages to this provider's WABA

---

## Security Checklist

- [ ] All production secrets are at least 32 bytes of random data
- [ ] `JWT_SECRET_KEY` is different from `ENCRYPTION_KEY`
- [ ] `ENCRYPTION_KEY` is backed up in a secure location (password manager / vault)
- [ ] Meta Access Token is a System User token (not a personal token)
- [ ] Razorpay Live keys are only used in production
- [ ] Google Maps API key is restricted by IP/HTTP referrer
- [ ] `.env` file is in `.gitignore` and never committed
- [ ] Production database uses SSL/TLS connections
- [ ] Redis is password-protected in production
- [ ] MinIO/S3 bucket is not publicly readable
