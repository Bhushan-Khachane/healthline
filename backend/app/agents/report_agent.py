import json
from datetime import datetime
from typing import Any, Dict, List, Optional

import structlog
from langchain_core.messages import HumanMessage
from sqlalchemy import select

from app.agents.state import HealthLineState
from app.database import AsyncSessionLocal
from app.llm.client import llm_client
from app.models.lab_report import LabReport
from app.services.report_service import report_service
from app.services.consent_service import consent_service
import uuid

logger = structlog.get_logger()

REPORT_SYSTEM_PROMPT = """You are HealthLine's lab report analysis assistant. Help patients understand their lab reports.

CRITICAL RULES:
- You NEVER diagnose conditions based on lab values.
- You explain what each value means in plain language.
- You flag values outside normal range and suggest consulting a doctor.
- You compare with previous reports if available and note trends.
- You ALWAYS add a disclaimer that this is an AI summary and not medical advice.

Respond in the patient's preferred language. Use emojis for readability (✅ normal, ⚠️ abnormal)."""


async def report_agent(state: HealthLineState) -> HealthLineState:
    incoming = state.get("incoming_message", "")
    language = state.get("language", "en")
    intent = state.get("current_intent", "report_query")
    history = state.get("conversation_history", [])
    session_data = state.get("current_session_data", {})
    provider_id = state.get("provider_id")
    patient_id = state.get("patient_id")

    context = []
    for msg in history[-5:]:
        if hasattr(msg, "content"):
            role = "Patient" if isinstance(msg, HumanMessage) else "HealthLine"
            context.append(f"{role}: {msg.content}")
    context_text = "\n".join(context) if context else "No prior conversation."

    # Handle report upload
    if intent == "report_upload":
        stored_media = session_data.get("stored_media_path")
        if stored_media and patient_id and provider_id:
            try:
                async with AsyncSessionLocal() as db:
                    # Persist report record in agent flow
                    report = LabReport(
                        patient_id=uuid.UUID(patient_id),
                        provider_id=uuid.UUID(provider_id),
                        minio_path=stored_media,
                        report_type="Lab Report",
                    )
                    db.add(report)
                    await db.commit()
                    await db.refresh(report)
                    report_id_str = str(report.id)

                # Trigger async analysis task with real report_id
                from app.tasks.report_tasks import analyze_lab_report

                analyze_lab_report.delay(
                    report_id=report_id_str,
                    minio_path=stored_media,
                )

                state["outgoing_message"] = (
                    "📊 Report received! I'm analyzing it now. This may take 1-2 minutes.\n\n"
                    "You'll receive a detailed summary with:\n"
                    "• Key values and their meaning\n"
                    "• Abnormal values flagged\n"
                    "• Trends vs previous reports\n"
                    "• Plain-language explanation\n\n"
                    "I'll notify you once the analysis is complete."
                )
                state["outgoing_message_type"] = "text"

            except Exception as e:
                logger.error("report_upload_handling_failed", error=str(e))
                state["outgoing_message"] = (
                    "📊 Report received! Our system is processing it. "
                    "You'll get a detailed analysis shortly."
                )
                state["outgoing_message_type"] = "text"

            state["last_agent"] = "report_agent"
            state["completed"] = True
            return state
        else:
            state["outgoing_message"] = (
                "Please upload your lab report (PDF or image). "
                "I'll analyze it and provide a detailed summary."
            )
            state["outgoing_message_type"] = "text"
            state["last_agent"] = "report_agent"
            state["completed"] = True
            return state

    # Handle share with doctor button
    if state.get("button_id") == "share_with_doctor" or intent == "share_with_doctor":
        if patient_id and provider_id:
            try:
                async with AsyncSessionLocal() as db:
                    stmt = select(LabReport).where(
                        LabReport.patient_id == uuid.UUID(patient_id),
                        LabReport.is_deleted == False,
                    ).order_by(LabReport.created_at.desc()).limit(1)
                    result = await db.execute(stmt)
                    latest = result.scalar_one_or_none()
                    if latest:
                        latest.shared_with_provider = True
                        latest.shared_with_provider_id = uuid.UUID(provider_id)
                        latest.shared_at = datetime.utcnow()
                        await db.commit()
                        state["outgoing_message"] = (
                            "✅ Your latest report has been shared with your doctor. "
                            "They will review it and get back to you if needed."
                        )
                    else:
                        state["outgoing_message"] = (
                            "You don't have any reports to share yet. "
                            "Upload a lab report first."
                        )
                    state["outgoing_message_type"] = "text"
                    state["last_agent"] = "report_agent"
                    state["completed"] = True
                    return state
            except Exception as e:
                logger.error("share_with_doctor_failed", error=str(e))
                state["outgoing_message"] = (
                    "Unable to share report right now. Please try again later."
                )
                state["outgoing_message_type"] = "text"
                state["last_agent"] = "report_agent"
                state["completed"] = True
                return state
        else:
            state["outgoing_message"] = (
                "Please complete your profile before sharing reports with your doctor."
            )
            state["outgoing_message_type"] = "text"
            state["last_agent"] = "report_agent"
            state["completed"] = True
            return state

    # Handle report query - fetch previous reports
    if intent in ("report_query", "report_trend") and patient_id:
        try:
            async with AsyncSessionLocal() as db:
                stmt = select(LabReport).where(
                    LabReport.patient_id == uuid.UUID(patient_id),
                    LabReport.is_deleted == False,
                ).order_by(LabReport.report_date.desc()).limit(5)
                result = await db.execute(stmt)
                reports = result.scalars().all()

                if reports:
                    if intent == "report_trend" and len(reports) >= 2:
                        # Build actual trend analysis by comparing extracted values
                        lines = ["📊 Report Trends:\n"]
                        # Gather values per test name across reports
                        test_history: Dict[str, List[Dict[str, Any]]] = {}
                        for r in reports[:3]:
                            lines.append(
                                f"• {r.report_type or 'Lab Report'} ({r.report_date or r.created_at.date() or 'N/A'})"
                            )
                            values = r.extracted_values or []
                            for v in values:
                                tname = v.get("test_name", "Unknown")
                                if tname not in test_history:
                                    test_history[tname] = []
                                test_history[tname].append({
                                    "value": v.get("value"),
                                    "status": v.get("status"),
                                    "date": r.report_date or r.created_at.date(),
                                })

                        # Identify trends
                        trend_lines = []
                        for tname, hist in test_history.items():
                            if len(hist) < 2:
                                continue
                            try:
                                numeric = []
                                for h in hist:
                                    val = h["value"]
                                    if isinstance(val, (int, float)):
                                        numeric.append(float(val))
                                    elif isinstance(val, str):
                                        # Strip units and try parse
                                        cleaned = val.split()[0].replace(",", "")
                                        numeric.append(float(cleaned))
                                if len(numeric) >= 2:
                                    first, last = numeric[0], numeric[-1]
                                    if last > first * 1.1:
                                        trend = "📈 Increasing"
                                    elif last < first * 0.9:
                                        trend = "📉 Decreasing"
                                    else:
                                        trend = "➡️ Stable"
                                    trend_lines.append(
                                        f"• {tname}: {first} → {last} ({trend})"
                                    )
                            except Exception:
                                continue

                        if trend_lines:
                            lines.append("\n🔍 Key Trends:")
                            lines.extend(trend_lines[:5])
                        else:
                            lines.append(
                                "\nTrend analysis requires numeric values across multiple reports. "
                                "Upload more reports for detailed trends."
                            )
                        state["outgoing_message"] = "\n".join(lines)
                    else:
                        # Show latest report summary
                        latest = reports[0]
                        lines = [f"📊 Latest Report: {latest.report_type or 'Lab Report'}\n"]
                        if latest.ai_analysis:
                            lines.append(f"Summary:\n{latest.ai_analysis[:300]}...")
                        else:
                            # Trigger async analysis and inform patient
                            from app.tasks.report_tasks import analyze_lab_report

                            analyze_lab_report.delay(str(latest.id))
                            lines.append(
                                "Your report is being analyzed by our AI. "
                                "You'll receive the summary shortly."
                            )
                        if latest.shared_with_provider:
                            lines.append("\n✅ Shared with your doctor")
                        state["outgoing_message"] = "\n".join(lines)

                    state["outgoing_message_type"] = "text"
                    state["outgoing_buttons"] = [
                        {"id": "view_all_reports", "title": "📋 All Reports"},
                        {"id": "share_with_doctor", "title": "👨‍⚕️ Share with Doctor"},
                        {"id": "upload_new", "title": "📤 Upload New"},
                    ]
                else:
                    state["outgoing_message"] = (
                        "You don't have any reports on file yet. "
                        "Upload a lab report and I'll analyze it for you!"
                    )
                    state["outgoing_message_type"] = "text"

                state["last_agent"] = "report_agent"
                state["completed"] = True
                return state
        except Exception as e:
            logger.error("report_query_failed", error=str(e))

    # Fallback to LLM
    prompt = f"""Conversation context:
{context_text}

Patient intent: {intent}
Provider ID: {provider_id}
Patient ID: {patient_id}

Current message: {incoming}

Help the patient with their lab report query."""

    try:
        response = await llm_client.reason(
            prompt=prompt,
            system_prompt=REPORT_SYSTEM_PROMPT,
            temperature=0.3,
        )
        state["outgoing_message"] = response
        state["outgoing_message_type"] = "text"
        state["last_agent"] = "report_agent"
        state["completed"] = True

    except Exception as e:
        logger.error("report_agent_error", error=str(e))
        state["outgoing_message"] = (
            "I'm sorry, I couldn't process your report query right now. "
            "Please try again or contact your lab directly."
        )
        state["outgoing_message_type"] = "text"
        state["error"] = str(e)

    return state
