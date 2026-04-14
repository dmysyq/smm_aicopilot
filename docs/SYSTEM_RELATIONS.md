# Связи компонентов

```mermaid
flowchart TD
    TelegramUser[TelegramUser] --> BotHandlers[Handlers]
    BotHandlers --> SMMService[SMMService]
    BotHandlers --> AIService[AIService]
    BotHandlers --> SQLiteRepo[SQLiteSessionRepository]
    AIService --> LlmProvider[LLMProviderApi]
    SQLiteRepo --> SQLiteDb[SQLiteDataFile]
    MainModule[app.main] --> BotHandlers
    MainModule --> RateLimit[RateLimitMiddleware]
```

## Комментарии по связям

- `app.main` связывает зависимости и передает их в handlers через `workflow_data`.
- `handlers` не работают с внешним API напрямую, только через `AIService`.
- Контекст диалога централизован в `SQLiteSessionRepository`.
- `RateLimitMiddleware` срабатывает до обработчика сообщения и ограничивает частоту.

