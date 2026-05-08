import asyncio
from typing import Any, Dict

import structlog

from app.calling.language_profiles import LANGUAGE_PROFILES
from app.config import settings

logger = structlog.get_logger()


class SimulationPipeline:
    """Fallback pipeline when Pipecat is not installed.

    Logs the full simulated conversation transcript and closes the websocket gracefully.
    """

    def __init__(self, websocket, engine: "HealthLineCallEngine"):
        self.websocket = websocket
        self.engine = engine

    async def run(self):
        logger.warning(
            "pipecat_simulation_mode_active",
            language=self.engine.language_code,
            patient_id=self.engine.patient_context.get("patient_id"),
        )

        greeting = self.engine.profile.get("greeting", "Hello")
        farewell = self.engine.profile.get("farewell", "Goodbye")
        simulated_digit = "1"

        logger.info("simulated_call_start", greeting=greeting)

        # Keep websocket alive briefly to mimic a call duration
        try:
            await asyncio.wait_for(self.websocket.receive_text(), timeout=3.0)
        except Exception:
            pass

        logger.info("simulated_dtmf_received", digit=simulated_digit)
        logger.info(
            "simulated_call_complete",
            transcript=f"{greeting} -> [patient listens] -> DTMF:{simulated_digit} -> {farewell}",
        )

        try:
            await self.websocket.close()
        except Exception:
            pass


class HealthLineCallEngine:
    """
    Builds a real-time Pipecat voice pipeline for a given language and call script.
    Connects: Exotel WebSocket audio → Sarvam STT → kimi-k2.6:cloud LLM → Sarvam TTS → Exotel
    """

    def __init__(self, language_code: str, call_script: str, patient_context: dict):
        self.language_code = language_code
        self.call_script = call_script
        self.patient_context = patient_context
        self.profile = LANGUAGE_PROFILES.get(language_code, LANGUAGE_PROFILES["en-IN"])

    async def build_pipeline(self, websocket) -> "Pipeline":
        try:
            from pipecat.pipeline.pipeline import Pipeline
            from pipecat.frames.frames import TextFrame
            from pipecat.services.sarvam import SarvamSTTService, SarvamTTSService
            from pipecat.services.openai import OpenAILLMService
            from pipecat.transports.network.fastapi_websocket import (
                FastAPIWebsocketTransport,
                FastAPIWebsocketParams,
            )
        except ImportError as exc:
            logger.warning("pipecat_not_installed_simulation_mode", error=str(exc))
            return SimulationPipeline(websocket, self)

        transport = FastAPIWebsocketTransport(
            websocket=websocket,
            params=FastAPIWebsocketParams(
                audio_out_enabled=True,
                audio_in_enabled=True,
                add_wav_header=False,
                vad_enabled=True,
                vad_analyzer=None,
            ),
        )

        stt = SarvamSTTService(
            api_key=settings.sarvam_api_key,
            language_code=self.profile["stt_language_code"],
            model="saarika:v3",
        )

        llm = OpenAILLMService(
            api_key="not-needed",
            model="ollama/kimi-k2.6:cloud",
            base_url=settings.ollama_base_url,
        )

        tts = SarvamTTSService(
            api_key=settings.sarvam_api_key,
            target_language_code=self.profile["stt_language_code"],
            speaker=self.profile["tts_speaker"],
            model="bulbul:v3",
        )

        system_prompt = self._build_system_prompt()

        pipeline = Pipeline(
            [
                transport.input(),
                stt,
                llm,
                tts,
                transport.output(),
            ]
        )

        # Seed the LLM with the system prompt via a text frame
        await llm.push_frame(TextFrame(system_prompt))

        logger.info(
            "pipeline_built",
            language=self.language_code,
            speaker=self.profile["tts_speaker"],
        )
        return pipeline

    def _build_system_prompt(self) -> str:
        greeting = self.profile["greeting"]
        disclosure = self.profile["disclosure"]
        farewell = self.profile["farewell"]
        ctx = self.patient_context
        name = ctx.get("name", "patient")

        return (
            f"{greeting}\n{disclosure}\n\n"
            f"You are calling {name} on behalf of HealthLine. "
            f"Call purpose: {self.call_script}\n"
            f"Patient context: {ctx}\n\n"
            f"Instructions:\n"
            f"1. Speak naturally and warmly in the patient's language.\n"
            f"2. Be brief — no more than 2 sentences per turn.\n"
            f"3. After each question or key point, tell the patient to press a number:\n"
            f"   - Press 1 to confirm\n"
            f"   - Press 2 to cancel\n"
            f"   - Press 3 to reschedule or get more options\n"
            f"   - Press 9 to repeat the last message\n"
            f"4. If the patient seems confused, simplify and repeat.\n"
            f"5. End with: {farewell}"
        )
