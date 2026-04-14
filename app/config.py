import os
from dataclasses import dataclass
from pathlib import Path


@dataclass(frozen=True)
class Settings:
    bot_token: str
    llm_api_key: str
    llm_base_url: str
    llm_model: str
    db_path: Path
    max_history_messages: int
    max_prompt_chars: int
    request_timeout_seconds: int
    rate_limit_seconds: int
    admin_allowlist: set[int]
    chat_allowlist: set[int]
    private_mode: bool
    daily_token_limit: int
    cache_ttl_seconds: int
    data_retention_days: int


def _get_required_env(name: str) -> str:
    value = os.getenv(name, "").strip()
    if not value:
        raise RuntimeError(f"Environment variable {name} is required.")
    return value


def load_settings() -> Settings:
    bot_token = _get_required_env("BOT_TOKEN")
    gemini_api_key = os.getenv("GEMINI_API_KEY", "").strip()
    llm_api_key = (
        gemini_api_key
        or os.getenv("GROQ_API_KEY", "").strip()
        or os.getenv("PERPLEXITY_API_KEY", "").strip()
        or os.getenv("OPENAI_API_KEY", "").strip()
    )
    if not llm_api_key:
        raise RuntimeError(
            "Set GEMINI_API_KEY, GROQ_API_KEY, PERPLEXITY_API_KEY, or OPENAI_API_KEY in .env."
        )

    default_base_url = (
        "https://generativelanguage.googleapis.com/v1beta/openai"
        if gemini_api_key
        else "https://api.groq.com/openai/v1"
    )
    default_model = "gemini-2.0-flash" if gemini_api_key else "llama-3.3-70b-versatile"

    db_path = Path(os.getenv("BOT_DB_PATH", "data/bot.db"))
    db_path.parent.mkdir(parents=True, exist_ok=True)

    def _parse_int_set(raw: str) -> set[int]:
        result: set[int] = set()
        for item in raw.split(","):
            item = item.strip()
            if not item:
                continue
            result.add(int(item))
        return result

    return Settings(
        bot_token=bot_token,
        llm_api_key=llm_api_key,
        llm_base_url=os.getenv("LLM_BASE_URL", default_base_url).strip(),
        llm_model=os.getenv("LLM_MODEL", default_model).strip(),
        db_path=db_path,
        max_history_messages=int(os.getenv("MAX_HISTORY_MESSAGES", "12")),
        max_prompt_chars=int(os.getenv("MAX_PROMPT_CHARS", "2000")),
        request_timeout_seconds=int(os.getenv("REQUEST_TIMEOUT_SECONDS", "35")),
        rate_limit_seconds=int(os.getenv("RATE_LIMIT_SECONDS", "1")),
        admin_allowlist=_parse_int_set(os.getenv("ADMIN_ALLOWLIST", "")),
        chat_allowlist=_parse_int_set(os.getenv("CHAT_ALLOWLIST", "")),
        private_mode=os.getenv("PRIVATE_MODE", "false").lower() == "true",
        daily_token_limit=int(os.getenv("DAILY_TOKEN_LIMIT", "30000")),
        cache_ttl_seconds=int(os.getenv("CACHE_TTL_SECONDS", "300")),
        data_retention_days=int(os.getenv("DATA_RETENTION_DAYS", "30")),
    )

