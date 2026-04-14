# Архитектура AI Copilot

## Поток работы

1. Пользователь запускает `/start` и работает из кнопочного меню.
2. Setup-wizard сохраняет профиль бренда в SQLite.
3. Сценарий (`задача`, `хэштеги`, `рубрики`, `контент-план`) уходит в `AIUseCaseService`.
4. `SessionContextService` собирает контекст:
   - профиль,
   - active mode/topic,
   - последние сообщения.
5. `AIService` вызывает LLM и возвращает ответ.
6. Ответ и пользовательский промпт сохраняются в историю с датами.

## Компоненты

- `app/handlers/common.py` — UX и FSM-сценарии.
- `app/services/ai_usecase_service.py` — прикладные AI use cases.
- `app/services/session_context_service.py` — сбор контекста сессии.
- `app/storage/sqlite_repo.py` — профиль, история, session_state и служебные данные.

## Данные в SQLite

- `messages` — история переписки с `created_at`.
- `user_profiles` — бренд-профиль пользователя.
- `sessions` — системный промпт профиля.
- `session_state` — активный сценарий и тема.
