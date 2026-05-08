# HealthLine

India's first AI health assistant on WhatsApp. A WhatsApp-as-a-Healthcare-OS SaaS platform connecting patients, clinics, pharmacies, and ambulances through a unified conversational interface.

## Features

- **Book Appointments** — Find doctors, check real-time slots, and book via WhatsApp
- **Order Medicines** — Upload prescriptions, check drug interactions, find nearest pharmacies
- **Lab Reports** — Upload reports, get AI analysis, track health trends
- **Emergency SOS** — One-tap ambulance dispatch with real-time tracking
- **Health Coaching** — Chronic disease management and proactive health nudges
- **Insurance Support** — Coverage queries and pre-authorization assistance
- **Medical Knowledge Graph** — GitNexus-inspired 3D visualization of patient health data
- **3D Cosmos Dashboard** — Immersive WebGL health intelligence network (React Three Fiber)
- **Multilingual** — Supports Hindi, Marathi, Tamil, Telugu, Kannada, Bengali, English, and Hinglish

## Tech Stack

- **Backend:** FastAPI, Python 3.11+, async/await throughout
- **Agents:** LangGraph multi-agent orchestration with PostgreSQL persistence
- **LLM:** litellm router → Ollama (kimi-k2.6:cloud) / Google Gemini Pro
- **Database:** PostgreSQL 15 + pgvector extension
- **Cache/Queue:** Redis 7 + Celery
- **Storage:** MinIO (S3-compatible)
- **Frontend:** Next.js 14 + TypeScript + shadcn/ui
- **WhatsApp:** Meta Cloud API (official)
- **Infrastructure:** Docker + Docker Compose + Nginx

## Quick Start

```bash
# 1. Clone and navigate
cd healthline

# 2. Copy environment variables
cp .env.example .env
# Edit .env with your API keys

# 3. Start all services
make up

# 4. Run database migrations
make migrate

# 5. Seed test data
make seed

# 6. Run tests
make test
```

## Services

| Service | Port | Description |
|---------|------|-------------|
| FastAPI Backend | 8000 | Main API + WhatsApp webhook |
| Next.js Frontend | 3000 | Provider dashboard |
| PostgreSQL | 5432 | Primary database + pgvector |
| Redis | 6379 | Cache + task queue |
| MinIO | 9000/9001 | File storage + console |
| Nginx | 80/443 | Reverse proxy |

## WhatsApp Webhook Setup

1. Create a Meta Developer account and WhatsApp Business App
2. Configure webhook URL: `https://your-domain.com/webhook/whatsapp`
3. Set verify token to match `WHATSAPP_VERIFY_TOKEN` in `.env`
4. Subscribe to `messages` webhook events

## Architecture

See the system architecture diagram in the project documentation.

## Testing

```bash
# Run all tests
make test

# Run specific test suites
make test-agents
make test-webhook
make test-services

# E2E WhatsApp flow simulator
python scripts/test_whatsapp_flow.py
```

## License

MIT
