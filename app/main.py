import asyncio
import logging
from pathlib import Path

from aiogram import Bot, Dispatcher
from aiogram.exceptions import TelegramConflictError

from app.config import load_settings
from app.handlers import register_handlers
from app.logging_setup import configure_logging
from app.middlewares.rate_limit import RateLimitMiddleware
from app.middlewares.request_logger import RequestLoggerMiddleware
from app.preflight import preflight_checks
from app.runtime_lock import SingleInstanceGuard
from app.services.ai_service import AIService
from app.services.ai_usecase_service import AIUseCaseService
from app.services.audit_service import UserAuditService
from app.services.export_service import ExportService
from app.services.security_service import SecurityService
from app.services.session_context_service import SessionContextService
from app.services.smm_service import SMMService
from app.storage.sqlite_repo import SQLiteSessionRepository


async def _cleanup_worker(
    repo: SQLiteSessionRepository,
    retention_days: int,
    period_seconds: int = 3600,
) -> None:
    while True:
        await repo.cleanup_old_data(retention_days)
        await asyncio.sleep(period_seconds)


async def run() -> None:
    project_root = Path(__file__).resolve().parents[1]
    configure_logging(project_root / "logs")
    warnings = preflight_checks(project_root)
    for warning in warnings:
        logging.warning(warning)

    settings = load_settings()
    bot = Bot(token=settings.bot_token)
    dp = Dispatcher()

    # Ensure polling mode and drop stale pending updates from previous sessions.
    await bot.delete_webhook(drop_pending_updates=True)

    session_repo = SQLiteSessionRepository(settings.db_path)
    await session_repo.init()

    ai_service = AIService(settings)
    smm_service = SMMService()
    security_service = SecurityService(settings)
    export_service = ExportService(project_root / "exports")
    audit_service = UserAuditService(project_root / "data" / "users")
    context_service = SessionContextService(settings, smm_service, session_repo)
    ai_usecase_service = AIUseCaseService(
        ai_service, smm_service, context_service, session_repo, audit_service
    )

    dp.workflow_data.update(
        {
            "settings": settings,
            "ai_service": ai_service,
            "smm_service": smm_service,
            "security_service": security_service,
            "export_service": export_service,
            "context_service": context_service,
            "ai_usecase_service": ai_usecase_service,
            "audit_service": audit_service,
            "session_repo": session_repo,
        }
    )
    dp.update.middleware(RequestLoggerMiddleware())
    dp.message.middleware(RateLimitMiddleware(settings.rate_limit_seconds))

    register_handlers(dp)
    logging.info("Bot started")
    cleanup_task = asyncio.create_task(
        _cleanup_worker(session_repo, settings.data_retention_days)
    )
    try:
        await dp.start_polling(
            bot,
            polling_timeout=20,
            allowed_updates=dp.resolve_used_update_types(),
        )
    except TelegramConflictError as exc:
        raise RuntimeError(
            "Обнаружен конфликт polling: этот токен уже используется другим процессом.\n"
            "Остановите другой экземпляр бота (локально или на сервере) либо смените токен."
        ) from exc
    finally:
        cleanup_task.cancel()


def main() -> None:
    try:
        guard = SingleInstanceGuard()
        guard.acquire()
        try:
            asyncio.run(run())
        finally:
            guard.release()
    except RuntimeError as exc:
        print("\nОшибка запуска:\n")
        print(str(exc))
        print("\nПодсказка: проверьте README.md (раздел 'Быстрый старт').")


if __name__ == "__main__":
    main()

