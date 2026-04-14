from aiogram import Dispatcher

from app.handlers.ai import router as ai_router
from app.handlers.common import router as common_router


def register_handlers(dp: Dispatcher) -> None:
    dp.include_router(common_router)
    dp.include_router(ai_router)

