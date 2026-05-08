import asyncio
import base64
from collections import deque
from typing import Any, Dict, List, Optional

import litellm
import structlog
from tenacity import (
    retry,
    retry_if_exception_type,
    stop_after_attempt,
    wait_exponential,
)

from app.config import settings

logger = structlog.get_logger()

if getattr(litellm, "set_verbose", None) is not None:
    litellm.set_verbose = False


class HealthLineLLM:
    def __init__(self):
        self.ollama_base = settings.ollama_base_url
        self.gemini_key = settings.gemini_api_key
        self.cost_log: deque = deque(maxlen=1000)

    def _log_cost(
        self,
        model: str,
        prompt_tokens: int,
        completion_tokens: int,
        cost: float,
    ):
        entry = {
            "model": model,
            "prompt_tokens": prompt_tokens,
            "completion_tokens": completion_tokens,
            "cost_usd": cost,
        }
        self.cost_log.append(entry)
        logger.info("llm_cost", **entry)

    @retry(
        stop=stop_after_attempt(3),
        wait=wait_exponential(multiplier=1, min=1, max=10),
        retry=retry_if_exception_type((Exception,)),
    )
    async def reason(
        self,
        prompt: str,
        context: Optional[List[Dict[str, str]]] = None,
        system_prompt: Optional[str] = None,
        temperature: float = 0.3,
    ) -> str:
        messages: List[Dict[str, str]] = []
        if system_prompt:
            messages.append({"role": "system", "content": system_prompt})
        if context:
            messages.extend(context)
        messages.append({"role": "user", "content": prompt})

        try:
            response = await litellm.acompletion(
                model="ollama/kimi-k2.6:cloud",
                messages=messages,
                api_base=self.ollama_base,
                temperature=temperature,
                max_tokens=4096,
            )
            content = response.choices[0].message.content
            usage = response.get("usage", {})
            self._log_cost(
                "ollama/kimi-k2.6:cloud",
                usage.get("prompt_tokens", 0),
                usage.get("completion_tokens", 0),
                0.0,
            )
            return content or ""
        except Exception as e:
            logger.warning("kimi_reason_failed", error=str(e))
            # Fallback to Gemini
            return await self._gemini_fallback(messages, temperature)

    async def _gemini_fallback(
        self, messages: List[Dict[str, str]], temperature: float
    ) -> str:
        try:
            response = await litellm.acompletion(
                model="gemini/gemini-pro",
                messages=messages,
                temperature=temperature,
                max_tokens=4096,
            )
            content = response.choices[0].message.content
            usage = response.get("usage", {})
            self._log_cost(
                "gemini/gemini-pro",
                usage.get("prompt_tokens", 0),
                usage.get("completion_tokens", 0),
                0.0,
            )
            return content or ""
        except Exception as e:
            logger.error("gemini_fallback_failed", error=str(e))
            raise

    @retry(
        stop=stop_after_attempt(3),
        wait=wait_exponential(multiplier=1, min=1, max=10),
        retry=retry_if_exception_type((Exception,)),
    )
    async def fast(
        self,
        prompt: str,
        system_prompt: Optional[str] = None,
        temperature: float = 0.5,
    ) -> str:
        messages: List[Dict[str, str]] = []
        if system_prompt:
            messages.append({"role": "system", "content": system_prompt})
        messages.append({"role": "user", "content": prompt})

        response = await litellm.acompletion(
            model="gemini/gemini-pro",
            messages=messages,
            temperature=temperature,
            max_tokens=2048,
        )
        content = response.choices[0].message.content
        usage = response.get("usage", {})
        self._log_cost(
            "gemini/gemini-pro",
            usage.get("prompt_tokens", 0),
            usage.get("completion_tokens", 0),
            0.0,
        )
        return content or ""

    @retry(
        stop=stop_after_attempt(3),
        wait=wait_exponential(multiplier=1, min=1, max=10),
        retry=retry_if_exception_type((Exception,)),
    )
    async def vision(
        self,
        image_bytes: bytes,
        prompt: str,
        system_prompt: Optional[str] = None,
        temperature: float = 0.3,
    ) -> str:
        b64_image = base64.b64encode(image_bytes).decode("utf-8")
        messages: List[Dict[str, Any]] = []
        if system_prompt:
            messages.append({"role": "system", "content": system_prompt})
        messages.append(
            {
                "role": "user",
                "content": [
                    {"type": "text", "text": prompt},
                    {
                        "type": "image_url",
                        "image_url": {"url": f"data:image/jpeg;base64,{b64_image}"},
                    },
                ],
            }
        )

        try:
            response = await litellm.acompletion(
                model="ollama/kimi-k2.6:cloud",
                messages=messages,
                api_base=self.ollama_base,
                temperature=temperature,
                max_tokens=4096,
            )
            content = response.choices[0].message.content
            return content or ""
        except Exception as e:
            logger.warning("kimi_vision_failed", error=str(e))
            # Fallback to Gemini vision
            response = await litellm.acompletion(
                model="gemini/gemini-pro-vision",
                messages=messages,
                temperature=temperature,
                max_tokens=4096,
            )
            return response.choices[0].message.content or ""

    @retry(
        stop=stop_after_attempt(3),
        wait=wait_exponential(multiplier=1, min=1, max=10),
        retry=retry_if_exception_type((Exception,)),
    )
    async def embed(self, text: str) -> List[float]:
        response = await litellm.aembedding(
            model="ollama/nomic-embed-text",
            input=[text],
            api_base=self.ollama_base,
        )
        return response.data[0]["embedding"]


llm_client = HealthLineLLM()
