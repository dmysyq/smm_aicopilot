import time

from app.services.ai_service import AIService
from app.services.audit_service import UserAuditService
from app.services.session_context_service import SessionContextService
from app.services.smm_service import SMMService
from app.storage.sqlite_repo import SQLiteSessionRepository


class AIUseCaseService:
    def __init__(
        self,
        ai_service: AIService,
        smm_service: SMMService,
        context_service: SessionContextService,
        session_repo: SQLiteSessionRepository,
        audit_service: UserAuditService,
    ) -> None:
        self._ai_service = ai_service
        self._smm_service = smm_service
        self._context_service = context_service
        self._session_repo = session_repo
        self._audit_service = audit_service

    async def generate_ideas(self, user_id: int, chat_id: int, topic: str | None) -> str:
        profile = await self._session_repo.get_user_profile(user_id, chat_id)
        final_topic = topic or profile.get("niche", "") or None
        prompt = self._smm_service.build_idea_prompt(final_topic)
        return await self._run(user_id, chat_id, "ideas", final_topic or "", prompt)

    async def generate_rubrics(self, user_id: int, chat_id: int, topic: str | None) -> str:
        profile = await self._session_repo.get_user_profile(user_id, chat_id)
        final_topic = topic or profile.get("niche", "") or None
        prompt = self._smm_service.build_rubrics_prompt(final_topic)
        return await self._run(user_id, chat_id, "rubrics", final_topic or "", prompt)

    async def generate_hashtags(self, user_id: int, chat_id: int, topic: str | None) -> str:
        profile = await self._session_repo.get_user_profile(user_id, chat_id)
        final_topic = topic or profile.get("niche", "") or None
        prompt = self._smm_service.build_hashtags_prompt(final_topic)
        return await self._run(user_id, chat_id, "hashtags", final_topic or "", prompt)

    async def build_week_plan(self, user_id: int, chat_id: int, topic: str | None) -> str:
        profile = await self._session_repo.get_user_profile(user_id, chat_id)
        final_topic = topic or profile.get("niche", "") or "универсальная"
        prompt = (
            "Собери контент-план строго на 7 дней.\n"
            f"Тема: {final_topic}.\n"
            f"Платформа: {profile.get('platform', 'telegram')}.\n"
            f"Частота: {profile.get('frequency', 'ежедневно')}.\n"
            "Формат ответа: День 1..7, у каждого пункта: цель, формат, тема, CTA."
        )
        return await self._run(user_id, chat_id, "week_plan", final_topic, prompt)

    async def rewrite_content(self, user_id: int, chat_id: int, source_text: str) -> str:
        prompt = (
            "Улучши текст для SMM: усили хук, ценность, читаемость, CTA. "
            "Сначала выдай улучшенную версию, затем 3 альтернативных хука.\n\n"
            f"Текст:\n{source_text}"
        )
        return await self._run(user_id, chat_id, "rewrite", "", prompt)

    async def continue_session(self, user_id: int, chat_id: int, user_request: str) -> str:
        return await self._run(user_id, chat_id, "general", "", user_request)

    async def _run(
        self,
        user_id: int,
        chat_id: int,
        mode: str,
        topic: str,
        prompt: str,
    ) -> str:
        await self._session_repo.set_session_state(user_id, chat_id, mode, topic)
        self._audit_service.log_event(
            user_id=user_id,
            chat_id=chat_id,
            event_type="ai_request",
            payload={"mode": mode, "topic": topic, "prompt": prompt},
        )
        messages = await self._context_service.build_context_messages(
            user_id=user_id,
            chat_id=chat_id,
            user_prompt=prompt,
            active_mode=mode,
            active_topic=topic,
        )
        started = time.perf_counter()
        try:
            answer = await self._ai_service.ask(messages)
        except Exception as exc:
            elapsed_ms = int((time.perf_counter() - started) * 1000)
            self._audit_service.log_event(
                user_id=user_id,
                chat_id=chat_id,
                event_type="ai_error",
                payload={
                    "mode": mode,
                    "topic": topic,
                    "error_type": type(exc).__name__,
                    "error": str(exc),
                    "elapsed_ms": elapsed_ms,
                },
            )
            raise
        elapsed_ms = int((time.perf_counter() - started) * 1000)
        await self._session_repo.add_message(user_id, chat_id, "user", prompt)
        await self._session_repo.add_message(user_id, chat_id, "assistant", answer)
        if elapsed_ms > 8000:
            self._audit_service.log_event(
                user_id=user_id,
                chat_id=chat_id,
                event_type="ai_slow_response",
                payload={"mode": mode, "topic": topic, "elapsed_ms": elapsed_ms},
            )
        self._audit_service.log_event(
            user_id=user_id,
            chat_id=chat_id,
            event_type="ai_exchange",
            payload={
                "mode": mode,
                "topic": topic,
                "prompt": prompt,
                "answer": answer,
                "elapsed_ms": elapsed_ms,
            },
        )
        return answer

