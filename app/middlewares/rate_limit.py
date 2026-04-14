import time
from typing import Any, Awaitable, Callable, Dict

from aiogram import BaseMiddleware
from aiogram.types import Message, TelegramObject


class RateLimitMiddleware(BaseMiddleware):
    def __init__(self, min_interval_seconds: int) -> None:
        self._min_interval = float(min_interval_seconds)
        self._last_seen: Dict[int, float] = {}

    async def __call__(
        self,
        handler: Callable[[TelegramObject, Dict[str, Any]], Awaitable[Any]],
        event: TelegramObject,
        data: Dict[str, Any],
    ) -> Any:
        if not isinstance(event, Message) or event.from_user is None:
            return await handler(event, data)

        user_id = event.from_user.id
        now = time.monotonic()
        previous = self._last_seen.get(user_id)
        if previous is not None and now - previous < self._min_interval:
            await event.answer("Слишком часто. Подождите пару секунд и повторите запрос.")
            return None

        self._last_seen[user_id] = now
        return await handler(event, data)

