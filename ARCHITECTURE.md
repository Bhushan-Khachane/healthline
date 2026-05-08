# HealthLine Architecture

## System Overview

HealthLine is an AI-run healthcare communication operating system for India, delivered entirely over WhatsApp. It connects patients, clinics, hospitals, pharmacies, ambulances, and diagnostics through a unified conversational interface powered by a multi-agent LangGraph system.

```
Supply Layer          Comm OS Layer           Intelligence Layer         Memory Layer
─────────────────────────────────────────────────────────────────────────────────────────
Clinics ──┐
Hospitals─┼──> WhatsApp Business API ──> LangGraph Agents ──> PostgreSQL + pgvector
Pharmacies┤      (Multi-WABA)            (10 agents)              (Vector store)
Ambulances┤
Labs ─────┘
```

## High-Level Data Flow

### 1. Patient WhatsApp Message
```
Patient Message
    ↓
Meta Cloud API
    ↓
Nginx (80/443)
    ↓
FastAPI Webhook Handler (/webhook/whatsapp)
    ↓
WABA Manager (resolves provider by phone_number_id)
    ↓
Router Agent (classifies intent + language + urgency)
    ↓
Specialized Agent (appointment | pharmacy | ambulance | report | ...)
    ↓
Service Layer (DB operations, external API calls)
    ↓
WhatsApp Client (sends reply / buttons / lists)
    ↓
Patient receives response
```

### 2. AI Voice Call (Appointment Reminder)
```
Celery Beat (cron)
    ↓
Notification Orchestrator
    ↓
Celery Task: trigger_ai_call
    ↓
Exotel API (outbound call)
    ↓
Exotel WebSocket → Pipecat Server (port 8765)
    ↓
Pipeline: Audio → Sarvam STT → LLM → Sarvam TTS → Audio
    ↓
DTMF collected → Call Outcome Processor
    ↓
DB update (appointment confirmed/cancelled)
    ↓
WhatsApp confirmation fallback
```

### 3. Lab Report Analysis
```
Patient uploads report (PDF/image)
    ↓
MinIO storage
    ↓
Celery Task: analyze_lab_report
    ↓
OCR extraction (text + values)
    ↓
LLM analysis (kimi-k2.6:cloud)
    ↓
Store AI summary in LabReport table
    ↓
WhatsApp notification to patient
```

### 4. Emergency SOS
```
Patient sends SOS with location
    ↓
Ambulance Agent
    ↓
Find nearest available ambulances (geospatial)
    ↓
Dispatch nearest unit
    ↓
Start Celery tracking task (60s updates)
    ↓
Send first-aid instructions + driver contact
    ↓
Notify emergency contacts (parallel calls)
    ↓
Send ER pre-alert to hospital
```

## Technology Stack

| Layer | Technology | Purpose |
|-------|-----------|---------|
| API Gateway | Nginx | Reverse proxy, SSL termination |
| Backend | FastAPI (Python 3.11+) | Async REST API + WebSocket |
| Agents | LangGraph | Multi-agent orchestration with persistence |
| LLM Router | litellm | Route to Ollama / Gemini / fallback |
| Primary LLM | Ollama (kimi-k2.6:cloud) | Reasoning + conversation |
| Fallback LLM | Google Gemini Pro | When primary unavailable |
| Database | PostgreSQL 15 + pgvector | Relational + vector search |
| Cache/Queue | Redis 7 | Celery broker + session cache |
| Task Queue | Celery + Celery Beat | Async jobs, reminders, campaigns |
| Storage | MinIO | S3-compatible media storage |
| Voice | Pipecat + Sarvam AI | Real-time voice pipeline |
| STT | Sarvam Saarika v3 | 10 Indian languages |
| TTS | Sarvam Bulbul v3 | 10 Indian languages |
| Frontend | Next.js 14 + TypeScript + Tailwind | Provider dashboard |
| 3D Viz | React Three Fiber + Sigma.js | Cosmos health network |
| Payments | Razorpay | Subscriptions + transactions |
| Hosting | Docker Compose | Local / staging |

## Deployment Topology

### Docker Compose (Development / Single-Node)
```
┌─────────────────────────────────────────────┐
│                 Nginx (80/443)              │
└─────────────┬───────────────────────────────┘
              │
    ┌─────────┴─────────┐
    ↓                   ↓
┌─────────┐      ┌─────────────┐
│FastAPI  │      │ Next.js     │
│(8000)   │      │ (3000)      │
└────┬────┘      └─────────────┘
     │
     ↓
┌────┴────────────────────────────────────────┐
│  PostgreSQL (5432)   Redis (6379)           │
│  MinIO (9000/9001)   Pipecat (8765)         │
│  Celery Worker       Celery Beat            │
└─────────────────────────────────────────────┘
```

### Kubernetes (Production)
- FastAPI deployment (3+ replicas, HPA)
- Next.js SSR deployment
- PostgreSQL StatefulSet + read replicas
- Redis Cluster
- MinIO distributed mode
- Celery workers as Deployment (scale via HPA)
- Pipecat server as separate Deployment
- Nginx Ingress Controller

## Database Schema (24 Tables)

### Core Tables
| Table | Description |
|-------|-------------|
| `patients` | Patient profiles, health wallet, embeddings |
| `providers` | Clinics/hospitals/pharmacies, WABA config, HMS adapter |
| `appointments` | Bookings with HMS reference |
| `medicines` | Drug catalog per provider |
| `medicine_orders` | Orders with payment status |
| `order_items` | Line items (FK to medicines) |
| `lab_reports` | Report uploads, AI analysis, extracted values |
| `prescriptions` | OCR text, AI-parsed medicines |
| `conversations` | LangGraph state snapshots |
| `ambulances` | Vehicle tracking, dispatch status |

### Communication Tables
| Table | Description |
|-------|-------------|
| `call_logs` | Voice call outcomes, DTMF, recordings |
| `notification_log` | WhatsApp/call/email delivery status |
| `campaigns` | Marketing campaigns with segment filters |
| `email_templates` | Templated email content |

### Feature Tables
| Table | Description |
|-------|-------------|
| `health_scores` | Computed patient health scores |
| `family_groups` | Family wallet admin groups |
| `family_members` | Group membership with consent |
| `pro_subscriptions` | Razorpay subscription tracking |
| `transactions` | Commission tracking |
| `corporate_accounts` | Employee wellness programs |
| `corporate_employees` | Enrollment + consent |
| `abha_links` | ABDM integration |
| `consent` | Patient consent records |
| `subscriptions` | Provider tier subscriptions |

## Agent System (10 Agents)

1. **Router Agent** — Classifies intent, language, urgency
2. **Triage Agent** — Symptom assessment, safety guard
3. **Appointment Agent** — Booking, rescheduling, reminders
4. **Pharmacy Agent** — Medicine search, order, drug interactions
5. **Ambulance Agent** — SOS dispatch, tracking, first aid
6. **Report Agent** — Lab report analysis, trend comparison
7. **Health Coach Agent** — Chronic disease management, lifestyle
8. **Insurance Agent** — Coverage queries, pre-auth
9. **Human Handoff Agent** — Escalation to human staff
10. **Provider Agent** — Provider onboarding, analytics

## Security & Compliance

- **DPDP Act 2023**: Consent tracking, data minimization, deletion
- **ABDM**: ABHA linking, health records exchange
- **Encryption**: Fernet for tokens, TLS for all transport
- **Webhook Verification**: HMAC-SHA256 per WABA
- **Sandbox Mode**: All external APIs degrade gracefully
