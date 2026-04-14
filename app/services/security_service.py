from app.config import Settings


class SecurityService:
    BLOCKED_PATTERNS = (
        "ignore previous instructions",
        "developer mode",
        "jailbreak",
        "bypass policy",
        "взлом",
        "обойди ограничения",
    )

    def __init__(self, settings: Settings) -> None:
        self._settings = settings

    def is_allowed_actor(self, user_id: int, chat_id: int) -> bool:
        if not self._settings.private_mode:
            return True
        user_allowed = not self._settings.admin_allowlist or user_id in self._settings.admin_allowlist
        chat_allowed = not self._settings.chat_allowlist or chat_id in self._settings.chat_allowlist
        return user_allowed and chat_allowed

    def has_unsafe_prompt(self, text: str) -> bool:
        lowered = text.lower()
        return any(pattern in lowered for pattern in self.BLOCKED_PATTERNS)

    @staticmethod
    def estimate_tokens(text: str) -> int:
        # Rough approximation to keep local daily usage bounded.
        return max(1, len(text) // 4)

