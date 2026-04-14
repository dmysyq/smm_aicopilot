from app.config import Settings
from app.services.smm_service import SMMService
from app.storage.sqlite_repo import SQLiteSessionRepository


class SessionContextService:
    def __init__(
        self,
        settings: Settings,
        smm_service: SMMService,
        session_repo: SQLiteSessionRepository,
    ) -> None:
        self._settings = settings
        self._smm_service = smm_service
        self._session_repo = session_repo

    async def build_context_messages(
        self,
        user_id: int,
        chat_id: int,
        user_prompt: str,
        active_mode: str,
        active_topic: str,
    ) -> list[dict[str, str]]:
        profile = await self._session_repo.get_user_profile(user_id, chat_id)
        tone = profile.get("tone", "экспертный")
        profile_prompt = await self._session_repo.get_profile_prompt(
            user_id,
            chat_id,
            self._smm_service.build_profile_prompt(tone),
        )
        history = await self._session_repo.get_recent_messages(
            user_id,
            chat_id,
            self._settings.max_history_messages,
        )
        meta_prompt = (
            "Рабочий контекст:\n"
            f"- active_mode: {active_mode or 'general'}\n"
            f"- active_topic: {active_topic or 'не задана'}\n"
            f"- niche: {profile.get('niche', '') or 'не задана'}\n"
            f"- audience: {profile.get('audience', '') or 'не задана'}\n"
            f"- offer: {profile.get('offer', '') or 'не задан'}\n"
            f"- platform: {profile.get('platform', 'telegram')}\n"
            f"- frequency: {profile.get('frequency', 'ежедневно')}\n"
            f"- language: {profile.get('language', 'ru')}"
        )
        return [
            {"role": "system", "content": profile_prompt},
            {"role": "system", "content": meta_prompt},
            *history,
            {"role": "user", "content": user_prompt},
        ]

    async def build_ai_transparency(self, user_id: int, chat_id: int) -> str:
        profile = await self._session_repo.get_user_profile(user_id, chat_id)
        state = await self._session_repo.get_session_state(user_id, chat_id)
        history = await self._session_repo.get_recent_messages(
            user_id,
            chat_id,
            self._settings.max_history_messages,
        )
        return (
            "О работе ИИ:\n"
            f"- Ниша: {profile.get('niche', '') or 'не задана'}\n"
            f"- ЦА: {profile.get('audience', '') or 'не задана'}\n"
            f"- Оффер: {profile.get('offer', '') or 'не задан'}\n"
            f"- Площадка: {profile.get('platform', 'telegram')}\n"
            f"- Tone: {profile.get('tone', 'экспертный')}\n"
            f"- Язык: {profile.get('language', 'ru')}\n"
            f"- Активный режим: {state.get('active_mode', '') or 'general'}\n"
            f"- Активная тема: {state.get('active_topic', '') or 'не задана'}\n"
            f"- Размер контекста: {len(history)} сообщений"
        )

