import logging
from typing import Any, Awaitable, Callable, Dict

from aiogram import BaseMiddleware
from aiogram.types import CallbackQuery, Message, TelegramObject


class RequestLoggerMiddleware(BaseMiddleware):
    async def __call__(
        self,
        handler: Callable[[TelegramObject, Dict[str, Any]], Awaitable[Any]],
        event: TelegramObject,
        data: Dict[str, Any],
    ) -> Any:
        if isinstance(event, Message) and event.from_user is not None:
            audit_service = data.get("audit_service")
            logging.info(
                "incoming_message user_id=%s chat_id=%s text=%r",
                event.from_user.id,
                event.chat.id,
                event.text or "",
            )
            if audit_service is not None:
                audit_service.log_event(
                    user_id=event.from_user.id,
                    chat_id=event.chat.id,
                    event_type="incoming_message",
                    payload={"text": event.text or ""},
                )
        elif isinstance(event, CallbackQuery) and event.from_user is not None:
            chat_id = event.message.chat.id if event.message is not None else None
            audit_service = data.get("audit_service")
            logging.info(
                "incoming_callback user_id=%s chat_id=%s data=%r",
                event.from_user.id,
                chat_id,
                event.data or "",
            )
            if audit_service is not None and chat_id is not None:
                audit_service.log_event(
                    user_id=event.from_user.id,
                    chat_id=chat_id,
                    event_type="incoming_callback",
                    payload={"data": event.data or ""},
                )
        return await handler(event, data)

