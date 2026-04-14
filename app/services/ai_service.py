import asyncio
import logging
import os
import re
from typing import Dict, List

from openai import APIError, AsyncOpenAI, RateLimitError

from app.config import Settings


class AIService:
    def __init__(self, settings: Settings) -> None:
        self._settings = settings
        self._providers = self._build_provider_chain()

    def _build_provider_chain(self) -> list[dict[str, str]]:
        providers: list[dict[str, str]] = []
        seen: set[tuple[str, str, str]] = set()

        def add_provider(name: str, api_key: str, base_url: str, model: str) -> None:
            if not api_key:
                return
            sig = (name, base_url, model)
            if sig in seen:
                return
            seen.add(sig)
            providers.append(
                {
                    "name": name,
                    "api_key": api_key,
                    "base_url": base_url,
                    "model": model,
                }
            )

        add_provider("primary", self._settings.llm_api_key, self._settings.llm_base_url, self._settings.llm_model)

        # Auto-fallback providers for quota/network issues.
        add_provider(
            "groq",
            os.getenv("GROQ_API_KEY", "").strip() or os.getenv("PERPLEXITY_API_KEY", "").strip(),
            os.getenv("GROQ_BASE_URL", "https://api.groq.com/openai/v1").strip(),
            os.getenv("GROQ_MODEL", "llama-3.3-70b-versatile").strip(),
        )
        add_provider(
            "openai",
            os.getenv("OPENAI_API_KEY", "").strip(),
            os.getenv("OPENAI_BASE_URL", "https://api.openai.com/v1").strip(),
            os.getenv("OPENAI_MODEL", "gpt-4o-mini").strip(),
        )

        return providers

    async def ask(self, messages: List[Dict[str, str]]) -> str:
        last_error: Exception | None = None

        for provider in self._providers:
            client = AsyncOpenAI(
                api_key=provider["api_key"],
                base_url=provider["base_url"],
            )
            try:
                response = await asyncio.wait_for(
                    client.chat.completions.create(
                        model=provider["model"],
                        messages=messages,
                    ),
                    timeout=self._settings.request_timeout_seconds,
                )
                content = response.choices[0].message.content
                return self._clean_output((content or "").strip())
            except (RateLimitError, APIError) as exc:
                last_error = exc
                logging.warning(
                    "llm_provider_failed provider=%s model=%s error=%s",
                    provider["name"],
                    provider["model"],
                    type(exc).__name__,
                )
                continue
            except Exception as exc:
                last_error = exc
                logging.warning(
                    "llm_provider_unavailable provider=%s model=%s error=%s",
                    provider["name"],
                    provider["model"],
                    type(exc).__name__,
                )
                continue

        if last_error is not None:
            logging.error("llm_request_failed error=%s", repr(last_error))
            raise RuntimeError(
                "Все AI-провайдеры временно недоступны или исчерпали квоту. "
                "Проверьте ключи/лимиты и повторите позже."
            ) from last_error
        raise RuntimeError("Не удалось инициализировать AI-провайдеры.")

    @staticmethod
    def _clean_output(text: str) -> str:
        if not text:
            return "Не удалось получить содержательный ответ."
        # Remove markdown bold to keep Telegram output clean.
        text = re.sub(r"\*\*(.*?)\*\*", r"\1", text)
        text = re.sub(r"__([^_]+)__", r"\1", text)
        # Normalize repeated spaces while preserving newlines.
        text = re.sub(r"[ \t]{2,}", " ", text)
        text = re.sub(r"\n{3,}", "\n\n", text)
        return text.strip()

