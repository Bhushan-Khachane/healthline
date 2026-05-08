# HealthLine Implementation Phases

**Document Date:** 2026-05-07
**Current Status:** Phase 1 & 2 Complete. Phase 3 Partial.

---

## Phase 0: Architecture & Planning

### Status: COMPLETE

All planning documents were created before implementation began. These documents were actively maintained during development and updated as architecture decisions evolved.

| Document | Description | Lines |
|----------|-------------|-------|
| `ARCHITECTURE.md` | System overview, Mermaid diagrams, data flow, agent graph state machine, API integration map | 372 |
| `BUGS.md` | Categorized bug list (Critical / Medium / Minor), fix strategies, E2E readiness checklist | 197 |
| `ENV_SETUP.md` | Complete `.env` variable reference, step-by-step credential acquisition for all 7 external services | 495 |
| `README.md` | Quick start guide, tech stack, service port map | 60+ |

### Key Architecture Decisions (Implemented)

1. **WhatsApp API:** Official Meta Cloud API v19.0 (not WPPConnect)
2. **Multi-WABA Architecture:** Each provider stores encrypted `whatsapp_access_token` and `whatsapp_app_secret` in the `Provider` table. HealthLine main WABA credentials stored in global settings.
3. **LangGraph Persistence:** `AsyncPostgresSaver` from `langgraph-checkpoint-postgres` for conversation state persistence. Replaces `InMemoryStore`.
4. **LLM Routing:** `litellm` as unified router. Primary: `ollama/kimi-k2.6:cloud`. Fallback: `gemini/gemini-pro`. Embed: `ollama/nomic-embed-text`.
5. **Message Debounce:** Redis-backed time-windowed aggregation (1.5s) using Redis lists + atomic operations. Multi-worker safe.
6. **Safety Guardrails:** Constitutional rule in all clinical prompts + `safety_guard.py` regex node after every clinical agent.
7. **DPDP Compliance:** `ConsentRecord` table. `consent_service.has_consent()` gate on all health data writes.
8. **HMS Abstraction:** `HMSAdapter` interface with `HealthLineNativeHMS` as default.

---

## Phase 1: Foundation & E2E (COMPLETE)

### 1.1 Docker Compose + Environment Foundation

| Component | Status | Details |
|-----------|--------|---------|
| `docker-compose.yml` | Implemented | 8 services: backend, frontend, postgres, redis, minio, celery_worker, celery_beat, nginx |
| `docker-compose.prod.yml` | Implemented | Production variant with `--workers 4`, `--concurrency 4`, no volume mounts |
| `.env.example` | Implemented | 35+ environment variables documented with defaults |
| `Makefile` | Implemented | 16 targets: `up`, `down`, `build`, `migrate`, `seed`, `test`, `logs`, `format`, `lint` |

### 1.2 Backend Foundation

| Component | Status | Details |
|-----------|--------|---------|
| `app/config.py` | Implemented | Pydantic Settings with `HEALTHLINE_MAIN_*` WABA globals + legacy fallback |
| `app/database.py` | Implemented | Async SQLAlchemy engine with pool_size=20, max_overflow=10, pool_pre_ping |
| `alembic.ini` + migrations | Implemented | Initial migration `001_initial_schema.py` creates all 10 tables + pgvector extension |

### 1.3 Database Models (All Tables)

| Model | File | Key Features | Status |
|-------|------|-------------|--------|
| `Provider` | `models/provider.py` | UUID PK, WABA credentials (encrypted), subscription tier, usage tracking, HMS config | Complete |
| `Patient` | `models/patient.py` | UUID PK, health wallet embedding (pgvector 768d), consent, emergency contacts, family members | Complete |
| `Appointment` | `models/appointment.py` | UUID PK, queue number, reminder flags, check-in timestamps, HMS reference | Complete |
| `Prescription` | `models/prescription.py` | UUID PK, doctor NMC number, OCR text, verification status | Complete |
| `LabReport` | `models/lab_report.py` | UUID PK, extracted values (JSON), AI analysis, shared_with_provider flag | Complete |
| `Medicine` | `models/medicine.py` | UUID PK, category enum (OTC/Schedule H/H1), stock, external IDs | Complete |
| `Ambulance` | `models/ambulance.py` | UUID PK, GPS coords, status enum, equipment, oxygen flag | Complete |
| `Conversation` | `models/conversation.py` | UUID PK, message direction, intent, urgency, agent name | Complete |
| `MedicineOrder` | `models/order.py` | UUID PK, status enum, prescription verified flag, items JSON | Complete |
| `Consent` | `models/consent.py` | UUID PK, purpose, granted/withdrawn timestamps, method | Complete |

All models include: `created_at` / `updated_at`, soft delete (`is_deleted`), `provider_id` tenant isolation.

### 1.4 WhatsApp Outbound Client (Multi-WABA)

| Component | Status | Details |
|-----------|--------|---------|
| `whatsapp/client.py` | Implemented | `WhatsAppClient(phone_number_id, access_token)` with per-instance rate limiting (80 msg/sec), retry with exponential backoff, 8 message types |
| `send_text` | Implemented | 4096 char limit, rate limited |
| `send_buttons` | Implemented | Up to 3 buttons, 1024 char body |
| `send_list` | Implemented | Sections with rows, 24 char titles |
| `send_image` | Implemented | URL-based with optional caption |
| `send_document` | Implemented | URL-based with filename |
| `send_template` | Implemented | Language code + components |
| `send_location` | Implemented | Lat/lng with optional name/address |
| `mark_as_read` | Implemented | Message status update |
| `download_media` | Implemented | Two-step Meta Graph API download with instance credentials |

### 1.5 WABAManager Service

| Component | Status | Details |
|-----------|--------|---------|
| `services/waba_manager.py` | Implemented | Singleton service, LRU cache of `WhatsAppClient` per `phone_number_id` |
| `resolve_provider()` | Implemented | Async DB lookup by `whatsapp_phone_number_id` |
| `get_client()` | Implemented | Resolves provider → decrypts token → instantiates client. Falls back to legacy global settings, then HealthLine main WABA |
| `get_app_secret()` | Implemented | Returns per-provider `app_secret` for HMAC verification. Falls back to legacy global secret |
| `_decrypt_token()` | Implemented | Fernet decryption with legacy plaintext fallback |

### 1.6 WhatsApp Incoming Webhook (Multi-WABA)

| Component | Status | Details |
|-----------|--------|---------|
| `GET /webhook/whatsapp` | Implemented | Meta verification: `hub.mode` + `hub.verify_token` + `hub.challenge` |
| `POST /webhook/whatsapp` | Implemented | Receives all message types, validates signature per-WABA secret, returns 200 immediately |
| `parse_payload()` | Implemented | Handles text, interactive (button_reply/list_reply), image, audio, document, location, button |
| `is_valid_message_object()` | Implemented | Checks entry → changes → value → messages chain |
| `verify_signature()` | Implemented | HMAC-SHA256 with per-WABA `app_secret` parameter |

### 1.7 Redis-Backed Message Debounce

| Component | Status | Details |
|-----------|--------|---------|
| `_process_message_async()` | Implemented | Adds message to Redis list (`lpush`). Sets debounce flag (`set nx=True, ex=2.5s`). |
| Aggregation window | Implemented | `asyncio.sleep(1.5)` only for the task that set the debounce flag |
| Buffer cleanup | Implemented | `lrange` + `delete` after successful processing. If processing fails, buffer remains with 60s TTL |
| Multi-worker safety | Implemented | Redis atomic operations. No process-local state |

### 1.8 LLM Client with litellm Router

| Component | Status | Details |
|-----------|--------|---------|
| `llm/client.py` | Implemented | `HealthLineLLM` class with capped cost log (`deque(maxlen=1000)`) |
| `reason()` | Implemented | `ollama/kimi-k2.6:cloud` → fallback to `gemini/gemini-pro` |
| `fast()` | Implemented | `gemini/gemini-pro` for quick responses |
| `vision()` | Implemented | `ollama/kimi-k2.6:cloud` with base64 image → fallback to `gemini/gemini-pro-vision` |
| `embed()` | Implemented | `ollama/nomic-embed-text` for pgvector |
| Retry logic | Implemented | `tenacity` retry with exponential backoff (3 attempts) |
| `import base64` | Fixed | Moved to module level |
| `litellm.set_verbose` | Fixed | Guarded with `getattr` |

### 1.9 LangGraph Skeleton

| Component | Status | Details |
|-----------|--------|---------|
| `agents/state.py` | Implemented | `HealthLineState` TypedDict with 28 fields including `button_id`, `button_title`, `list_id`, `list_title` |
| `agents/graph.py` | Implemented | `StateGraph` with 10 nodes + conditional edges. **CRITICAL FIX:** `graph_module.compiled_graph` used in webhook to avoid stale binding |
| `AsyncPostgresSaver` | Implemented | Initialized in `main.py` lifespan, passed to `graph.compile(checkpointer=...)` |
| `route_by_intent()` | Implemented | 20 intents mapped to 8 specialist agents + emergency bypass + human handoff |

### 1.10 Router Agent (Intent Classifier)

| Component | Status | Details |
|-----------|--------|---------|
| `agents/router_agent.py` | Implemented | LLM-based classification into 20 intents with structured JSON output |
| Few-shot examples | Implemented | Hinglish, Hindi, English examples for Indian healthcare context |
| Urgency detection | Implemented | `routine/urgent/emergency` |
| Language detection | Implemented | `en/hi/mr/ta/te/kn/bn/hinglish` |
| `isinstance(msg, HumanMessage)` | Fixed | Replaces unreliable `msg.type == "human"` |
| Context enrichment | Implemented | `patient_id`, `provider_id`, last 5 messages, extracted entities |

### 1.11 Safety Guard

| Component | Status | Details |
|-----------|--------|---------|
| `agents/safety_guard.py` | Implemented | Regex-based sanitization with non-greedy `[^.]*?` |
| DANGEROUS_PATTERNS | Implemented | 10 patterns covering diagnosis, dosage, prescription |
| DIAGNOSTIC_AGENTS | Implemented | `triage_agent`, `health_coach_agent`, `report_agent` → gets disclaimer |
| OPERATIONAL_AGENTS | Implemented | `appointment_agent`, `pharmacy_agent`, `ambulance_agent`, `insurance_agent` → no disclaimer |
| NON_CLINICAL_AGENTS | Implemented | `language_change` → skips safety check |
| Sanitization | Implemented | Replaces diagnosis/dosage statements with safe alternatives |
| Disclaimer | Implemented | Appended to all diagnostic agent outputs |

### 1.12 Specialist Agent Bug Fixes

| Bug | File | Fix | Status |
|-----|------|-----|--------|
| Missing `datetime` import | `services/ambulance_service.py` | Added `from datetime import datetime` | Fixed |
| `asyncio.run()` in Celery tasks | `tasks/reminder_tasks.py` | Replaced with `_run_async()` helper using `asyncio.new_event_loop().run_until_complete()` | Fixed |
| Duplicate `httpx` in requirements | `requirements.txt` | Removed duplicate line | Fixed |

### 1.13 First Working E2E

| Test | Script | Status |
|------|--------|--------|
| Webhook verification | `scripts/test_whatsapp_flow.py` | Simulates Meta verification GET |
| Text message routing | `scripts/test_whatsapp_flow.py` | Posts text payload, verifies 200 |
| Emergency message | `scripts/test_whatsapp_flow.py` | Posts SOS payload, verifies 200 |
| Button reply | `scripts/test_whatsapp_flow.py` | Posts interactive payload, verifies 200 |
| E2E simulator | `scripts/test_whatsapp_flow.py` | Full async test suite with mocked WhatsAppClient |

### 1.14 Frontend Foundation

| Component | Status | Details |
|-----------|--------|---------|
| Next.js 14 + TypeScript | Implemented | `next.config.js` with proper SSR (removed `output: "export"`) |
| Tailwind CSS | Implemented | `tailwind.config.ts` with CSS variable support for shadcn/ui |
| `next-env.d.ts` | Implemented | TypeScript declarations |
| `globals.css` | Implemented | CSS variables for theming |
| `@/lib/api.ts` | Implemented | Axios client with JWT interceptor, all API types and functions |
| Dashboard layout | Implemented | Sidebar navigation, responsive |

---

## Phase 2: Specialist Agents (COMPLETE)

### 2.1 Appointment Agent + HMS Abstraction

| Component | Status | Details |
|-----------|--------|---------|
| `agents/appointment_agent.py` | Implemented | BOOK flow: extract preferences → query slots → WhatsApp list → await selection → confirm → DB write → schedule reminders |
| HMSAdapter interface | Implemented | `services/hms_adapter.py` — abstract class with 5 methods |
| HealthLineNativeHMS | Implemented | Default adapter: generates 30-min slots 9AM-5PM, queries existing appointments for conflicts |
| CANCEL/RESCHEDULE | Implemented | Lists upcoming appointments as WhatsApp list → cancellation/rescheduling |
| Celery reminders | Implemented | `reminder_tasks.py` — 24h + 2h before appointment |
| `AppointmentService` | Implemented | `create_appointment`, `get_appointment`, `update_appointment`, `cancel_appointment` |

### 2.2 Report Analysis Agent + OCR Pipeline

| Component | Status | Details |
|-----------|--------|---------|
| `agents/report_agent.py` | Implemented | Report upload trigger → Celery task. Report query → fetches last 5 reports with trends |
| `services/report_service.py` | Implemented | `extract_text_from_pdf` (pdfplumber), `extract_text_from_image` (pytesseract), `analyze_report_with_llm` (structured JSON extraction), `generate_summary` |
| `tasks/report_tasks.py` | Implemented | `analyze_lab_report` Celery task: MinIO download → OCR → LLM analysis → summary → DB update → WhatsApp notification |
| `api/v1/reports.py` | Implemented | `POST /upload` (MinIO storage + Celery trigger), `GET /{id}/analysis` |
| Auto-share with provider | Implemented | `shared_with_provider` flag in `LabReport` |

### 2.3 Pharmacy Agent + Drug Safety

| Component | Status | Details |
|-----------|--------|---------|
| `agents/pharmacy_agent.py` | Implemented | Medicine availability check → search DB → return stock/prices/Schedule H status. Prescription upload → acknowledgment + next steps |
| `services/pharmacy_service.py` | Implemented | `search_medicines` (ILIKE query), `check_drug_interactions` (OpenFDA API), `create_order` with inventory check |
| Schedule H gate | Implemented | `MedicineCategory.SCHEDULE_H` and `SCHEDULE_H1` enum. Mentioned in all pharmacy responses |
| Generic substitution | Implemented | Shows generic name + price comparison |
| `api/v1/pharmacy.py` | Implemented | Medicine search endpoint |

### 2.4 Ambulance SOS Agent

| Component | Status | Details |
|-----------|--------|---------|
| `agents/ambulance_agent.py` | Implemented | SOS detection → location request → nearest ambulance query → dispatch → patient notification → first aid instructions |
| `services/ambulance_service.py` | Implemented | `find_nearest_ambulances` (PostGIS ST_Distance → fallback simple query), `dispatch_ambulance`, `get_patient_emergency_data` |
| `api/v1/ambulance.py` | Implemented | `POST /dispatch` (find nearest → dispatch → start tracking), `GET /{id}/location` |
| Celery tracking task | Implemented | `tasks/tracking_tasks.py` — `start_ambulance_tracking`: 10 ETA updates every 60s |
| Emergency contact alerts | Partial | Framework in place via `get_patient_emergency_data()` |

---

## Phase 3: Monetization + Multi-Tenant SaaS (PARTIAL)

### 3.1 Multi-Tenant SaaS Architecture

| Component | Status | Details |
|-----------|--------|---------|
| Tenant isolation via `provider_id` | Implemented | All tables have `provider_id` FK with `ON DELETE CASCADE` |
| Subscription tiers | Implemented | `SubscriptionTier` enum: `FREE`, `GROWTH`, `SCALE`, `ENTERPRISE` |
| Feature flags per tier | Partial | `subscription_tier` stored in `Provider`. Usage tracking fields: `messages_sent_monthly`, `ai_calls_monthly`, `storage_used_mb` |
| Usage tracking | Partial | Fields exist. No middleware enforcement yet |
| Razorpay integration | Partial | `services/payment_service.py` has `create_payment_link` + `verify_webhook_signature` + `handle_payment_success`. Not wired to API routes yet |
| `api/v1/auth.py` | Implemented | JWT login for providers. Password hash stored in `hms_config._password_hash` |

### 3.2 Patient HealthLine Pro

| Component | Status | Details |
|-----------|--------|---------|
| `Patient.is_pro` | Implemented | Boolean flag |
| `Patient.pro_expires_at` | Implemented | Expiration timestamp |
| `Patient.family_members` | Implemented | JSON array for family wallet (up to 5 members) |
| PRO upgrade flow via WhatsApp | Not Implemented | Requires Razorpay payment link integration with button messages |
| Feature gating | Not Implemented | Middleware to check `is_pro` for premium features |

### 3.3 Razorpay Integration

| Component | Status | Details |
|-----------|--------|---------|
| `services/payment_service.py` | Implemented | `create_payment_link`, `verify_webhook_signature`, `handle_payment_success` |
| API routes for payments | Not Implemented | Needs `api/v1/payments.py` with create link, verify webhook, status endpoints |
| Webhook handler | Not Implemented | Needs `POST /webhook/razorpay` route in `main.py` |
| Subscription status sync | Not Implemented | Needs polling or webhook-based status update |

### 3.4 Razorpay Payment Links

| Component | Status | Details |
|-----------|--------|---------|
| Button message with payment link | Not Implemented | Requires WhatsApp button message with external URL |
| Payment success notification | Not Implemented | Webhook → update `Patient.is_pro` → WhatsApp confirmation |

---

## Phase 4: Advanced Features (NOT STARTED)

### 4.1 Real-Time GPS Tracking

| Component | Status | Blocker |
|-----------|--------|---------|
| GPS device integration | Not Implemented | Requires IoT GPS tracker hardware or MapMyIndia/Google Maps Fleet API contract |
| Live location updates | Not Implemented | `tasks/tracking_tasks.py:_fetch_ambulance_location()` returns `(None, None, None)` with TODO |
| Patient live tracking URL | Partial | `send_ambulance_update` includes Google Maps URL if lat/lng available, but values are always None |

### 4.2 GOFRUGAL Pharmacy POS Integration

| Component | Status | Blocker |
|-----------|--------|---------|
| Real-time inventory sync | Not Implemented | Requires GOFRUGAL API access |
| WhatsApp-based confirmation loop | Implemented | Current workaround in `pharmacy_agent.py` |
| `tasks/sync_tasks.py` | Partial | Framework for inventory sync messages exists. No real API calls |

### 4.3 Meta Business API WABA Provisioning

| Component | Status | Blocker |
|-----------|--------|---------|
| Automated WABA creation | Not Implemented | Requires Meta BSP (Business Solution Provider) status + business verification (2-7 days) |
| `scripts/provision_waba.py` | Partial | CLI framework exists. Returns "pending" with manual setup message |
| `services/provider_service.py:provision_waba()` | Partial | Placeholder with logging. No actual Graph API calls |

### 4.4 External HMS Integrations

| Component | Status | Blocker |
|-----------|--------|---------|
| Practo Ray adapter | Not Implemented | Requires Practo API access |
| Medanta adapter | Not Implemented | Requires Medanta HMS API access |
| `HMSAdapterFactory` | Implemented | Extensible factory pattern ready for new adapters |

### 4.5 Voice Transcription (Production-Grade)

| Component | Status | Details |
|-----------|--------|---------|
| Local Whisper | Implemented | `openai-whisper` base model. Cold start latency |
| Sarvam AI API | Implemented | Primary for Indic languages. `api-subscription-key` header |
| Gemini 1.5 Pro audio | Implemented | Fallback in `voice_handler.py` |

### 4.6 Advanced Analytics

| Component | Status | Details |
|-----------|--------|---------|
| Provider analytics dashboard | Implemented | `app/dashboard/analytics/page.tsx` with Recharts bar/line/pie charts |
| AI call cost tracking | Implemented | `llm/client.py` cost log with `deque(maxlen=1000)` |
| Usage analytics API | Partial | `Provider.messages_sent_monthly`, `ai_calls_monthly`, `storage_used_mb` tracked. No analytics endpoints yet |

### 4.7 Health Wallet Semantic Search

| Component | Status | Details |
|-----------|--------|---------|
| pgvector embedding column | Implemented | `Patient.health_wallet_embedding` (768d vector) |
| Similar patient search | Implemented | `services/health_wallet_service.py:search_similar_patients()` with cosine distance `<=>` |
| API endpoint for semantic search | Not Implemented | Needs `GET /patients/similar?embedding=...` |

### 4.8 Multi-Language Support (Production)

| Component | Status | Details |
|-----------|--------|---------|
| Language detection in router | Implemented | Router agent classifies into 8 languages |
| Translation service | Implemented | `services/translation_service.py` with `detect_language` and `translate` |
| Agent responses in patient language | Implemented | All agents include `language` in LLM prompts |
| `saravam.ai` translation API | Implemented | Primary for Indic languages |
| Fallback to Gemini translation | Implemented | Fallback in `translation_service.py` |

---

## Phase 5: Testing & DevOps (PARTIAL)

### 5.1 Testing

| Component | Status | Details |
|-----------|--------|---------|
| `tests/test_webhook.py` | Implemented | Webhook verification, signature validation, text message routing |
| `tests/test_agents.py` | Implemented | Router agent state structure validation, safety guard tests |
| `tests/test_services.py` | Implemented | Service layer unit tests |
| E2E simulator | Implemented | `scripts/test_whatsapp_flow.py` — full async test suite |
| Integration tests for Redis debounce | Not Implemented | Needs multi-process Redis test |
| Integration tests for OCR pipeline | Not Implemented | Needs sample PDF + expected JSON |
| Integration tests for multi-WABA | Not Implemented | Needs 2 mock WABA clients |

### 5.2 CI/CD

| Component | Status | Details |
|-----------|--------|---------|
| GitHub Actions workflows | Not Implemented | Needs `.github/workflows/ci.yml` |
| Pre-commit hooks | Not Implemented | Needs `.pre-commit-config.yaml` |
| Automated testing on PR | Not Implemented | — |
| Docker image build & push | Not Implemented | Needs registry configuration |

### 5.3 Monitoring & Alerting

| Component | Status | Details |
|-----------|--------|---------|
| structlog structured logging | Implemented | All services and agents use structured JSON logging |
| Sentry integration | Partial | `settings.sentry_dsn` exists. Not wired in `main.py` |
| Health check endpoint | Implemented | `GET /health` returns status, service name, version |
| Prometheus metrics | Not Implemented | Needs `prometheus-fastapi-instrumentator` |
| Grafana dashboards | Not Implemented | — |

---

## Summary Table

| Phase | Category | Status | Items Implemented | Items Pending |
|-------|----------|--------|-------------------|---------------|
| 0 | Architecture | COMPLETE | 4 docs, 9 architecture decisions | — |
| 1 | Foundation | COMPLETE | Docker Compose, backend core, models, WhatsApp client, WABAManager, webhook, Redis debounce, LLM client, LangGraph skeleton, router agent, safety guard, frontend foundation | — |
| 2 | Specialist Agents | COMPLETE | Appointment, pharmacy, ambulance, report agents + HMS + OCR + Celery tasks | — |
| 3 | Monetization | PARTIAL | Tenant isolation, subscription tiers, Razorpay service framework | Payment API routes, PRO upgrade flow, feature gating, webhook handler |
| 4 | Advanced | NOT STARTED | — | GPS tracking, POS integration, WABA provisioning, external HMS |
| 5 | Testing & DevOps | PARTIAL | Unit tests, E2E simulator, structured logging | Integration tests, CI/CD, monitoring, alerting |

---

## Next Steps Priority

### Immediate (Week 1)
1. Implement `api/v1/payments.py` — Razorpay payment link creation + webhook verification
2. Wire Razorpay webhook to `main.py`
3. Implement PRO upgrade flow in `insurance_agent.py` or `health_coach_agent.py`
4. Add feature gating middleware for premium features

### Short-term (Month 1)
5. Integration tests for Redis debounce + multi-WABA resolution
6. Add Prometheus metrics to all API routes
7. Set up GitHub Actions CI/CD pipeline
8. Pre-commit hooks for linting and formatting

### Medium-term (Quarter 1)
9. Apply for Meta BSP status for automated WABA provisioning
10. Integrate MapMyIndia/Google Maps Fleet API for real GPS tracking
11. GOFRUGAL POS API integration for real-time pharmacy inventory
12. Advanced analytics endpoints for provider dashboards

### Long-term (Year 1)
13. External HMS adapters (Practo Ray, Medanta, etc.)
14. AI-driven health trend prediction
15. Population health analytics for providers
16. Multi-clinic provider networks (enterprise tier)
