import re
from typing import List

import structlog

from app.agents.state import HealthLineState

logger = structlog.get_logger()

# Patterns that indicate dangerous medical advice
DANGEROUS_PATTERNS = [
    r"\byou have\b.*\b(diabetes|cancer|heart disease|stroke|infection)\b",
    r"\byour diagnosis is\b",
    r"\btake\b.*\b(mg|milligram|tablet|capsule|injection)\b.*\b(?:daily|twice|thrice|every)\b",
    r"\bdosage\b.*\bis\b.*\d+",
    r"\bprescribe\b.*\b(medicine|drug|antibiotic|steroid)\b",
    r"\byou should (stop|start) taking\b",
    r"\byour (blood pressure|sugar|cholesterol) is\b.*\d+",
    r"\byou are (suffering from|diagnosed with)\b",
    r"\btreatment is\b.*\b(surgery|chemotherapy|radiation|antibiotics)\b",
]

SAFE_DISCLAIMER = (
    "\n\n⚠️ Disclaimer: I am a healthcare navigation assistant. I cannot diagnose, "
    "prescribe medication, or provide specific dosages. Please consult a registered "
    "medical practitioner for any medical decisions."
)

CONSTITUTIONAL_RULE = (
    "You are a healthcare NAVIGATION assistant. You NEVER diagnose. You NEVER "
    "prescribe. You NEVER recommend specific drug dosages. You ALWAYS advise "
    "consulting a registered doctor for medical decisions."
)

# Agents that provide diagnostic/treatment advice (get disclaimer)
DIAGNOSTIC_AGENTS = [
    "triage_agent",
    "health_coach_agent",
    "report_agent",
]

# Agents that handle operational tasks (no disclaimer needed)
OPERATIONAL_AGENTS = [
    "appointment_agent",
    "pharmacy_agent",
    "ambulance_agent",
    "insurance_agent",
]

# Non-clinical agents that skip safety check entirely
NON_CLINICAL_AGENTS = ["language_change"]

# All agents that go through safety guard
ALL_CLINICAL_AGENTS = DIAGNOSTIC_AGENTS + OPERATIONAL_AGENTS


def safety_guard(state: HealthLineState) -> HealthLineState:
    message = state.get("outgoing_message", "")
    agent_name = state.get("last_agent", "unknown")

    if not message:
        return state

    # Skip safety check for non-clinical agents
    if agent_name in NON_CLINICAL_AGENTS:
        return state

    flags: List[str] = []
    for pattern in DANGEROUS_PATTERNS:
        if re.search(pattern, message, re.IGNORECASE):
            flags.append(pattern)

    if flags:
        logger.warning(
            "safety_guard_flagged",
            agent=agent_name,
            flags_count=len(flags),
            message_preview=message[:200],
        )

        # Sanitize: replace diagnosis statements (non-greedy to avoid crossing sentences)
        sanitized = re.sub(
            r"\b(you have|your diagnosis is|you are suffering from|you are diagnosed with)\b[^.]*?",
            "I cannot provide a diagnosis. Please consult a registered doctor for an accurate assessment.",
            message,
            flags=re.IGNORECASE,
        )

        # Sanitize dosage statements (non-greedy)
        sanitized = re.sub(
            r"\b(take|dosage|prescribe)\b[^.]*?\b\d+\s*(mg|ml|g|mcg|tablet|capsule|unit)s?\b[^.]*?",
            "Please consult your doctor for the correct dosage and medication.",
            sanitized,
            flags=re.IGNORECASE,
        )

        # Add disclaimer if not present
        if SAFE_DISCLAIMER not in sanitized:
            sanitized += SAFE_DISCLAIMER

        state["outgoing_message"] = sanitized
        state["current_session_data"] = {
            **state.get("current_session_data", {}),
            "safety_flagged": True,
            "safety_flags": flags,
        }
    else:
        # Add disclaimer for diagnostic agents even if not flagged
        if agent_name in DIAGNOSTIC_AGENTS:
            if SAFE_DISCLAIMER not in message:
                state["outgoing_message"] = message + SAFE_DISCLAIMER

    return state
