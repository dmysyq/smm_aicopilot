# Структура проекта для IT-специалиста

## Назначение

Проект — локальный Telegram-бот для SMM, который запускается без внешней БД и хранит контекст в SQLite.

## Директории

- `bot.py` — минимальный entrypoint, вызывает `app.main.main()`.
- `app/main.py` — инициализация приложения, preflight-checks, DI через `workflow_data`, запуск polling.
- `app/config.py` — загрузка и валидация настроек из env.
- `app/preflight.py` — проверки перед запуском (версия Python, зависимости, env-файл).
- `app/handlers/` — Telegram-обработчики (`common.py`, `ai.py`).
- `app/services/` — бизнес-логика SMM и AI-вызовов.
- `app/storage/sqlite_repo.py` — слой доступа к SQLite (сессии/история сообщений).
- `app/middlewares/rate_limit.py` — защита от частых запросов.
- `docs/` — эксплуатационные и архитектурные документы.
- `scripts/` — скрипты локального запуска.

## Поток запроса `/ai`

1. Handler валидирует вход и длину запроса.
2. Из `sqlite_repo` читается профиль сессии + последние сообщения.
3. Формируется список `messages` для LLM.
4. `AIService` отправляет запрос с таймаутом.
5. В БД сохраняются `user` и `assistant` сообщения.
6. История триммится до `MAX_HISTORY_MESSAGES`.

## Хранилище

SQLite файл: `data/bot.db`.

Таблицы:
- `sessions(user_id, chat_id, profile_prompt, updated_at)` — профиль и метаданные сессии.
- `messages(id, user_id, chat_id, role, content, created_at)` — история диалога.

