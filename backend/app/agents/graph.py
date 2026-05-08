from typing import Literal, Optional

import structlog
from langgraph.graph import END, START, StateGraph
from langgraph.checkpoint.postgres.aio import AsyncPostgresSaver

from app.agents.state import HealthLineState

logger = structlog.get_logger()

# Real agent imports
from app.agents.router_agent import router_agent
from app.agents.appointment_agent import appointment_agent
from app.agents.pharmacy_agent import pharmacy_agent
from app.agents.ambulance_agent import ambulance_agent
from app.agents.report_agent import report_agent
from app.agents.triage_agent import triage_agent
from app.agents.health_coach_agent import health_coach_agent
from app.agents.insurance_agent import insurance_agent
from app.agents.human_handoff_agent import human_handoff_agent


# Global checkpointer — initialized in main.py lifespan
checkpointer: Optional[AsyncPostgresSaver] = None


def route_by_intent(state: HealthLineState) -> Literal[
    "appointment_agent",
    "pharmacy_agent",
    "ambulance_agent",
    "report_agent",
    "triage_agent",
    "health_coach_agent",
    "insurance_agent",
    "human_handoff_agent",
    "safety_guard",
]:
    intent = state.get("current_intent", "unknown")
    urgency = state.get("urgency_level", "routine")
    requires_human = state.get("requires_human", False)

    # Emergency bypass
    if urgency == "emergency" or intent in ("ambulance_sos", "ambulance_track"):
        return "ambulance_agent"
    if requires_human:
        return "human_handoff_agent"

    routing_map = {
        "appointment_book": "appointment_agent",
        "appointment_cancel": "appointment_agent",
        "appointment_reschedule": "appointment_agent",
        "prescription_upload": "pharmacy_agent",
        "medicine_order": "pharmacy_agent",
        "medicine_availability": "pharmacy_agent",
        "report_upload": "report_agent",
        "report_query": "report_agent",
        "report_trend": "report_agent",
        "symptom_check": "triage_agent",
        "general_health_query": "triage_agent",
        "insurance_coverage": "insurance_agent",
        "insurance_preauth": "insurance_agent",
        "health_wallet_query": "health_coach_agent",
        "language_change": END,
        "telemedicine_request": "appointment_agent",
        "human_agent_request": "human_handoff_agent",
    }
    return routing_map.get(intent, "triage_agent")


def safety_guard_node(state: HealthLineState) -> HealthLineState:
    from app.agents.safety_guard import safety_guard

    return safety_guard(state)


def create_healthline_graph() -> StateGraph:
    builder = StateGraph(HealthLineState)

    # Nodes
    builder.add_node("router", router_agent)
    builder.add_node("safety_guard", safety_guard_node)
    builder.add_node("appointment_agent", appointment_agent)
    builder.add_node("pharmacy_agent", pharmacy_agent)
    builder.add_node("ambulance_agent", ambulance_agent)
    builder.add_node("report_agent", report_agent)
    builder.add_node("triage_agent", triage_agent)
    builder.add_node("health_coach_agent", health_coach_agent)
    builder.add_node("insurance_agent", insurance_agent)
    builder.add_node("human_handoff_agent", human_handoff_agent)

    # Edges
    builder.add_edge(START, "router")
    builder.add_conditional_edges("router", route_by_intent)

    # All specialist agents go through safety guard then end
    for agent in [
        "appointment_agent",
        "pharmacy_agent",
        "ambulance_agent",
        "report_agent",
        "triage_agent",
        "health_coach_agent",
        "insurance_agent",
        "human_handoff_agent",
    ]:
        builder.add_edge(agent, "safety_guard")

    builder.add_edge("safety_guard", END)

    return builder


# Create graph builder (not yet compiled — compiled in main.py lifespan)
graph_builder = create_healthline_graph()

# Compile graph without checkpointer at module level (fallback)
# Re-compiled with checkpointer in main.py lifespan
compiled_graph = graph_builder.compile()
