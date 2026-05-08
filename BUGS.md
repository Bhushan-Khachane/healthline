# HealthLine Bug Audit Report

**Audit Date:** 2026-05-07
**Auditor:** Claude Code
**Scope:** Full backend codebase E2E readiness review
**Status:** Complete — all 19 bugs fixed

---

## Critical Bugs (Must Fix Before Launch)

### BUG-001: Single-WABA Hardcoding in Config
- **File:** `backend/app/config.py`
- **Line:** 35-41
- **Description:** Only global `whatsapp_access_token`, `whatsapp_phone_number_id`, `whatsapp_app_secret` exist. No support for per-provider WABA credentials.
- **Impact:** Cannot onboard multiple clinics with their own WhatsApp numbers.
- **Fix Strategy:** Add `HEALTHLINE_MAIN_WABA_ACCESS_TOKEN`, `HEALTHLINE_MAIN_PHONE_NUMBER_ID`, `HEALTHLINE_MAIN_APP_SECRET` as global settings for HealthLine's own WABA. Provider-specific tokens will be stored in DB.
- **Status:** 🟢 Fixed

### BUG-002: WhatsAppClient Uses Global Credentials Only
- **File:** `backend/app/whatsapp/client.py`
- **Line:** 17-23, 237-238
- **Description:** `WhatsAppClient.__init__()` reads from `settings` directly. No way to instantiate per-provider client. `download_media` also uses global `settings.whatsapp_api_base`.
- **Impact:** All outgoing messages sent from HealthLine's WABA only.
- **Fix Strategy:** Redesign `WhatsAppClient` to accept `phone_number_id` and `access_token` as constructor params. Add factory method for per-provider instantiation.
- **Status:** 🟢 Fixed

### BUG-003: Webhook Uses Global WhatsAppClient
- **File:** `backend/app/api/v1/webhook.py`
- **Line:** 14, 161, 196, 205
- **Description:** `whatsapp_client` is a module-level singleton with global credentials. No provider identification from `metadata.phone_number_id`.
- **Impact:** Responses always sent from wrong WABA. Cannot route to correct clinic.
- **Fix Strategy:** Use `WABAManager` to resolve client per message. Query `Provider` table by `phone_number_id`.
- **Status:** 🟢 Fixed

### BUG-004: Buffer Cleared Before Processing
- **File:** `backend/app/api/v1/webhook.py`
- **Line:** 103-104
- **Description:** `_message_buffers[sender] = []` runs before `_process_aggregated()` completes. If processing throws, messages are lost permanently.
- **Impact:** Message loss on any exception during processing.
- **Fix Strategy:** Clear buffer only after successful processing, or use Redis list with atomic pop.
- **Status:** 🟢 Fixed

### BUG-005: Graph Compiled on Every Message
- **File:** `backend/app/api/v1/webhook.py`
- **Line:** 188
- **Description:** `graph = graph_builder.compile()` called inside `_process_aggregated()`. Expensive operation.
- **Impact:** High latency per message, unnecessary CPU usage.
- **Fix Strategy:** Compile once at module level: `compiled_graph = graph_builder.compile(checkpointer=...)`.
- **Status:** 🟢 Fixed

### BUG-006: In-Memory Buffers Not Multi-Worker Safe
- **File:** `backend/app/api/v1/webhook.py`
- **Line:** 28-29
- **Description:** `_message_buffers` and `_buffer_tasks` are process-local `dict`s. Will fail with multiple FastAPI workers or container replicas.
- **Impact:** Rapid-fire messages from same sender processed separately in different workers. Debounce broken in production.
- **Fix Strategy:** Replace with Redis-backed time-windowed aggregation using Redis lists + TTL.
- **Status:** 🟢 Fixed

### BUG-007: Missing Checkpointer in Graph
- **File:** `backend/app/agents/graph.py`
- **Line:** 114
- **Description:** Graph compiled without `checkpointer=AsyncPostgresSaver(...)`. Conversation history will not persist across restarts.
- **Impact:** Every restart resets all patient conversations. State completely lost.
- **Fix Strategy:** Initialize `AsyncPostgresSaver` in FastAPI lifespan, pass to `graph.compile(checkpointer=checkpointer)`.
- **Status:** 🟢 Fixed

### BUG-008: Missing Patient/Provider DB Lookup in Webhook
- **File:** `backend/app/api/v1/webhook.py`
- **Line:** 129-156
- **Description:** `HealthLineState` starts with `patient_id: None, provider_id: None`. No database lookup before starting graph.
- **Impact:** Agents have no context about who the patient is or which clinic they belong to.
- **Fix Strategy:** Query `Patient` by `wa_number` and `Provider` by `phone_number_id` before building state.
- **Status:** 🟢 Fixed

---

## Medium Bugs (Fix Before Production)

### BUG-009: Safety Guard Regex Over-Match
- **File:** `backend/app/agents/safety_guard.py`
- **Line:** 62-67, 70-75
- **Description:** `re.sub(r"\b(you have|...)\b[^.]*", ...)` uses greedy `[^.]*` that can cross sentence boundaries.
- **Impact:** May incorrectly sanitize valid sentences after a flagged sentence.
- **Fix Strategy:** Use `[^.]*?` (non-greedy) or sentence tokenization before regex.
- **Status:** 🟢 Fixed

### BUG-010: Safety Guard Adds Disclaimer to Operational Messages
- **File:** `backend/app/agents/safety_guard.py`
- **Line:** 89-99
- **Description:** `appointment_agent` is in the clinical agents list, so appointment confirmations get a medical disclaimer appended.
- **Impact:** Poor UX — "Your appointment is confirmed ⚠️ Disclaimer: I cannot diagnose..."
- **Fix Strategy:** Split into `DIAGNOSTIC_AGENTS` (gets disclaimer) and `OPERATIONAL_AGENTS` (no disclaimer).
- **Status:** 🟢 Fixed

### BUG-011: Unbounded Cost Log Memory Leak
- **File:** `backend/app/llm/client.py`
- **Line:** 24, 39
- **Description:** `self.cost_log: List[Dict[str, Any]] = []` grows forever. In long-running process, this is an unbounded memory leak.
- **Impact:** OOM crash after sufficient LLM calls.
- **Fix Strategy:** Cap to last 1000 entries using `collections.deque(maxlen=1000)`.
- **Status:** 🟢 Fixed

### BUG-012: base64 Import Inside Method
- **File:** `backend/app/llm/client.py`
- **Line:** 150
- **Description:** `import base64` inside `vision()` method. Suboptimal and unusual.
- **Impact:** Minor performance hit, code style issue.
- **Fix Strategy:** Move import to top of file.
- **Status:** 🟢 Fixed

### BUG-013: litellm.set_verbose May Fail
- **File:** `backend/app/llm/client.py`
- **Line:** 17
- **Description:** `litellm.set_verbose = False` is a property assignment that may not exist in all litellm versions.
- **Impact:** Import-time crash on litellm version mismatch.
- **Fix Strategy:** Use `getattr(litellm, "set_verbose", None)` guard.
- **Status:** 🟢 Fixed

### BUG-014: Ambulance Service Missing datetime Import
- **File:** `backend/app/services/ambulance_service.py`
- **Line:** 60
- **Description:** Uses `datetime.utcnow()` but `datetime` is not imported in module scope. Only `from datetime import datetime` is used in `find_nearest_ambulances` method body (line 23 is a SQL query string, not Python code).
- **Impact:** `NameError` when `dispatch_ambulance` is called.
- **Fix Strategy:** Add `from datetime import datetime` at module level.
- **Status:** 🟢 Fixed

### BUG-015: Celery Tasks Use asyncio.run() Inside Sync Tasks
- **File:** `backend/app/tasks/reminder_tasks.py`
- **Line:** 23, 39
- **Description:** `asyncio.run(whatsapp_client.send_text(...))` inside sync Celery tasks. Will fail or deadlock if Celery worker runs in an event loop.
- **Impact:** Reminder tasks may crash or hang.
- **Fix Strategy:** Use `asgiref.sync.async_to_sync` or `asyncio.new_event_loop().run_until_complete()`.
- **Status:** 🟢 Fixed

### BUG-016: Router Agent Uses msg.type == "human"
- **File:** `backend/app/agents/router_agent.py`
- **Line:** 91
- **Description:** `msg.type == "human"` — `BaseMessage` doesn't reliably have `.type` attribute in all serialization contexts.
- **Impact:** `AttributeError` when conversation history is restored from checkpointer.
- **Fix Strategy:** Use `isinstance(msg, HumanMessage)` from `langchain_core.messages`.
- **Status:** 🟢 Fixed

---

## Minor Issues (Fix When Convenient)

### BUG-017: Unused Imports in Webhook
- **File:** `backend/app/api/v1/webhook.py`
- **Line:** 2, 12, 16
- **Description:** `asynccontextmanager`, `get_db_context`, `WhatsAppTemplate` imported but not used.
- **Impact:** Code cleanliness, slightly slower import.
- **Fix Strategy:** Remove unused imports.
- **Status:** 🟢 Fixed

### BUG-018: Webhook Signature Verification Uses Global Secret
- **File:** `backend/app/whatsapp/webhook_handler.py`
- **Line:** 22
- **Description:** `verify_signature` hardcodes `settings.whatsapp_app_secret`. Does not accept per-provider secret.
- **Impact:** Signature verification fails for provider WABAs.
- **Fix Strategy:** Add `app_secret: str` parameter to `verify_signature`, resolved by `WABAManager`.
- **Status:** 🟢 Fixed

### BUG-019: Rate Limiting is Process-Local
- **File:** `backend/app/whatsapp/client.py`
- **Line:** 24, 27-33
- **Description:** `_last_send_time` is per-process, not per-WABA. Multiple WABAs share the same rate limiter.
- **Impact:** One busy clinic can starve others.
- **Fix Strategy:** Make `_last_send_time` per-client instance. Consider Redis-backed rate limiter for multi-worker safety.
- **Status:** 🟢 Fixed

---

## E2E Readiness Checklist

| # | Check | Status |
|---|-------|--------|
| 1 | Docker Compose starts all services | ⬜ |
| 2 | Alembic migrations run successfully | ⬜ |
| 3 | Seed data creates test provider + patient | ⬜ |
| 4 | Webhook verification endpoint returns challenge | ⬜ |
| 5 | Webhook signature verification passes with valid signature | ⬜ |
| 6 | Webhook signature verification rejects invalid signature | ⬜ |
| 7 | Message debounce aggregates rapid-fire messages | ⬜ |
| 8 | Patient lookup by wa_number works | ⬜ |
| 9 | Provider lookup by phone_number_id works | ⬜ |
| 10 | WABAManager resolves correct client per WABA | ⬜ |
| 11 | Graph checkpointer persists conversation | ⬜ |
| 12 | Intent classification works for all 20 intents | ⬜ |
| 13 | Safety guard blocks diagnosis statements | ⬜ |
| 14 | Safety guard does not block appointment confirmations | ⬜ |
| 15 | Response sent via correct WABA | ⬜ |
| 16 | Celery reminder tasks execute without error | ⬜ |
| 17 | Full E2E simulator passes | ⬜ |
| 18 | Backend test suite passes | ⬜ |
| 19 | Frontend dev server starts | ⬜ |
| 20 | Multi-WABA test with 2 providers passes | ⬜ |
