import asyncio
import sqlite3
from pathlib import Path
from threading import Lock
from typing import Dict, List


class SQLiteSessionRepository:
    def __init__(self, db_path: Path) -> None:
        self._db_path = db_path
        self._lock = Lock()

    async def init(self) -> None:
        await asyncio.to_thread(self._init_sync)

    def _connect(self) -> sqlite3.Connection:
        conn = sqlite3.connect(self._db_path)
        conn.row_factory = sqlite3.Row
        return conn

    def _init_sync(self) -> None:
        with self._lock:
            with self._connect() as conn:
                conn.execute(
                    """
                    CREATE TABLE IF NOT EXISTS sessions (
                        user_id INTEGER NOT NULL,
                        chat_id INTEGER NOT NULL,
                        profile_prompt TEXT NOT NULL,
                        updated_at TEXT NOT NULL DEFAULT CURRENT_TIMESTAMP,
                        PRIMARY KEY (user_id, chat_id)
                    )
                    """
                )
                conn.execute(
                    """
                    CREATE TABLE IF NOT EXISTS messages (
                        id INTEGER PRIMARY KEY AUTOINCREMENT,
                        user_id INTEGER NOT NULL,
                        chat_id INTEGER NOT NULL,
                        role TEXT NOT NULL,
                        content TEXT NOT NULL,
                        created_at TEXT NOT NULL DEFAULT CURRENT_TIMESTAMP
                    )
                    """
                )
                conn.execute(
                    """
                    CREATE INDEX IF NOT EXISTS idx_messages_user_chat
                    ON messages (user_id, chat_id, id)
                    """
                )
                conn.execute(
                    """
                    CREATE TABLE IF NOT EXISTS user_profiles (
                        user_id INTEGER NOT NULL,
                        chat_id INTEGER NOT NULL,
                        niche TEXT NOT NULL DEFAULT '',
                        audience TEXT NOT NULL DEFAULT '',
                        offer TEXT NOT NULL DEFAULT '',
                        platform TEXT NOT NULL DEFAULT 'telegram',
                        frequency TEXT NOT NULL DEFAULT 'ежедневно',
                        tone TEXT NOT NULL DEFAULT 'экспертный',
                        language TEXT NOT NULL DEFAULT 'ru',
                        updated_at TEXT NOT NULL DEFAULT CURRENT_TIMESTAMP,
                        PRIMARY KEY (user_id, chat_id)
                    )
                    """
                )
                conn.execute(
                    """
                    CREATE TABLE IF NOT EXISTS daily_usage (
                        user_id INTEGER NOT NULL,
                        usage_date TEXT NOT NULL,
                        tokens_used INTEGER NOT NULL DEFAULT 0,
                        PRIMARY KEY (user_id, usage_date)
                    )
                    """
                )
                conn.execute(
                    """
                    CREATE TABLE IF NOT EXISTS ai_cache (
                        user_id INTEGER NOT NULL,
                        chat_id INTEGER NOT NULL,
                        prompt_hash TEXT NOT NULL,
                        answer TEXT NOT NULL,
                        created_at TEXT NOT NULL DEFAULT CURRENT_TIMESTAMP,
                        PRIMARY KEY (user_id, chat_id, prompt_hash)
                    )
                    """
                )
                conn.execute(
                    """
                    CREATE TABLE IF NOT EXISTS session_state (
                        user_id INTEGER NOT NULL,
                        chat_id INTEGER NOT NULL,
                        active_mode TEXT NOT NULL DEFAULT '',
                        active_topic TEXT NOT NULL DEFAULT '',
                        updated_at TEXT NOT NULL DEFAULT CURRENT_TIMESTAMP,
                        PRIMARY KEY (user_id, chat_id)
                    )
                    """
                )
                conn.commit()

    async def get_profile_prompt(self, user_id: int, chat_id: int, default_prompt: str) -> str:
        return await asyncio.to_thread(
            self._get_profile_prompt_sync,
            user_id,
            chat_id,
            default_prompt,
        )

    def _get_profile_prompt_sync(self, user_id: int, chat_id: int, default_prompt: str) -> str:
        with self._lock:
            with self._connect() as conn:
                row = conn.execute(
                    """
                    SELECT profile_prompt
                    FROM sessions
                    WHERE user_id = ? AND chat_id = ?
                    """,
                    (user_id, chat_id),
                ).fetchone()
                if row:
                    return str(row["profile_prompt"])

                conn.execute(
                    """
                    INSERT INTO sessions (user_id, chat_id, profile_prompt)
                    VALUES (?, ?, ?)
                    """,
                    (user_id, chat_id, default_prompt),
                )
                conn.commit()
                return default_prompt

    async def add_message(self, user_id: int, chat_id: int, role: str, content: str) -> None:
        await asyncio.to_thread(self._add_message_sync, user_id, chat_id, role, content)

    def _add_message_sync(self, user_id: int, chat_id: int, role: str, content: str) -> None:
        with self._lock:
            with self._connect() as conn:
                conn.execute(
                    """
                    INSERT OR IGNORE INTO sessions (user_id, chat_id, profile_prompt)
                    VALUES (?, ?, ?)
                    """,
                    (user_id, chat_id, "Базовый профиль SMM-ассистента."),
                )
                conn.execute(
                    """
                    INSERT INTO messages (user_id, chat_id, role, content)
                    VALUES (?, ?, ?, ?)
                    """,
                    (user_id, chat_id, role, content),
                )
                conn.execute(
                    """
                    UPDATE sessions
                    SET updated_at = CURRENT_TIMESTAMP
                    WHERE user_id = ? AND chat_id = ?
                    """,
                    (user_id, chat_id),
                )
                conn.commit()

    async def set_profile_prompt(self, user_id: int, chat_id: int, profile_prompt: str) -> None:
        await asyncio.to_thread(self._set_profile_prompt_sync, user_id, chat_id, profile_prompt)

    def _set_profile_prompt_sync(self, user_id: int, chat_id: int, profile_prompt: str) -> None:
        with self._lock:
            with self._connect() as conn:
                conn.execute(
                    """
                    INSERT INTO sessions (user_id, chat_id, profile_prompt)
                    VALUES (?, ?, ?)
                    ON CONFLICT(user_id, chat_id)
                    DO UPDATE SET profile_prompt = excluded.profile_prompt, updated_at = CURRENT_TIMESTAMP
                    """,
                    (user_id, chat_id, profile_prompt),
                )
                conn.commit()

    async def get_recent_messages(
        self, user_id: int, chat_id: int, limit: int
    ) -> List[Dict[str, str]]:
        return await asyncio.to_thread(self._get_recent_messages_sync, user_id, chat_id, limit)

    def _get_recent_messages_sync(
        self, user_id: int, chat_id: int, limit: int
    ) -> List[Dict[str, str]]:
        with self._lock:
            with self._connect() as conn:
                rows = conn.execute(
                    """
                    SELECT role, content
                    FROM messages
                    WHERE user_id = ? AND chat_id = ?
                    ORDER BY id DESC
                    LIMIT ?
                    """,
                    (user_id, chat_id, limit),
                ).fetchall()
        messages = [{"role": str(row["role"]), "content": str(row["content"])} for row in rows]
        messages.reverse()
        return messages

    async def trim_history(self, user_id: int, chat_id: int, keep_last: int) -> None:
        await asyncio.to_thread(self._trim_history_sync, user_id, chat_id, keep_last)

    def _trim_history_sync(self, user_id: int, chat_id: int, keep_last: int) -> None:
        with self._lock:
            with self._connect() as conn:
                conn.execute(
                    """
                    DELETE FROM messages
                    WHERE user_id = ? AND chat_id = ? AND id NOT IN (
                        SELECT id
                        FROM messages
                        WHERE user_id = ? AND chat_id = ?
                        ORDER BY id DESC
                        LIMIT ?
                    )
                    """,
                    (user_id, chat_id, user_id, chat_id, keep_last),
                )
                conn.commit()

    async def set_user_profile(self, user_id: int, chat_id: int, profile: dict[str, str]) -> None:
        await asyncio.to_thread(self._set_user_profile_sync, user_id, chat_id, profile)

    def _set_user_profile_sync(self, user_id: int, chat_id: int, profile: dict[str, str]) -> None:
        with self._lock:
            with self._connect() as conn:
                conn.execute(
                    """
                    INSERT INTO user_profiles (
                        user_id, chat_id, niche, audience, offer, platform, frequency, tone, language
                    ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?)
                    ON CONFLICT(user_id, chat_id)
                    DO UPDATE SET
                        niche = excluded.niche,
                        audience = excluded.audience,
                        offer = excluded.offer,
                        platform = excluded.platform,
                        frequency = excluded.frequency,
                        tone = excluded.tone,
                        language = excluded.language,
                        updated_at = CURRENT_TIMESTAMP
                    """,
                    (
                        user_id,
                        chat_id,
                        profile.get("niche", ""),
                        profile.get("audience", ""),
                        profile.get("offer", ""),
                        profile.get("platform", "telegram"),
                        profile.get("frequency", "ежедневно"),
                        profile.get("tone", "экспертный"),
                        profile.get("language", "ru"),
                    ),
                )
                conn.commit()

    async def get_user_profile(self, user_id: int, chat_id: int) -> dict[str, str]:
        return await asyncio.to_thread(self._get_user_profile_sync, user_id, chat_id)

    def _get_user_profile_sync(self, user_id: int, chat_id: int) -> dict[str, str]:
        with self._lock:
            with self._connect() as conn:
                row = conn.execute(
                    """
                    SELECT niche, audience, offer, platform, frequency, tone, language
                    FROM user_profiles
                    WHERE user_id = ? AND chat_id = ?
                    """,
                    (user_id, chat_id),
                ).fetchone()
        if row is None:
            return {
                "niche": "",
                "audience": "",
                "offer": "",
                "platform": "telegram",
                "frequency": "ежедневно",
                "tone": "экспертный",
                "language": "ru",
            }
        return {k: str(row[k]) for k in row.keys()}

    async def increment_daily_usage(self, user_id: int, usage_date: str, tokens: int) -> None:
        await asyncio.to_thread(self._increment_daily_usage_sync, user_id, usage_date, tokens)

    def _increment_daily_usage_sync(self, user_id: int, usage_date: str, tokens: int) -> None:
        with self._lock:
            with self._connect() as conn:
                conn.execute(
                    """
                    INSERT INTO daily_usage (user_id, usage_date, tokens_used)
                    VALUES (?, ?, ?)
                    ON CONFLICT(user_id, usage_date)
                    DO UPDATE SET tokens_used = tokens_used + excluded.tokens_used
                    """,
                    (user_id, usage_date, tokens),
                )
                conn.commit()

    async def get_daily_usage(self, user_id: int, usage_date: str) -> int:
        return await asyncio.to_thread(self._get_daily_usage_sync, user_id, usage_date)

    def _get_daily_usage_sync(self, user_id: int, usage_date: str) -> int:
        with self._lock:
            with self._connect() as conn:
                row = conn.execute(
                    """
                    SELECT tokens_used
                    FROM daily_usage
                    WHERE user_id = ? AND usage_date = ?
                    """,
                    (user_id, usage_date),
                ).fetchone()
        return int(row["tokens_used"]) if row else 0

    async def get_cached_answer(self, user_id: int, chat_id: int, prompt_hash: str) -> str | None:
        return await asyncio.to_thread(self._get_cached_answer_sync, user_id, chat_id, prompt_hash)

    def _get_cached_answer_sync(self, user_id: int, chat_id: int, prompt_hash: str) -> str | None:
        with self._lock:
            with self._connect() as conn:
                row = conn.execute(
                    """
                    SELECT answer
                    FROM ai_cache
                    WHERE user_id = ? AND chat_id = ? AND prompt_hash = ?
                    """,
                    (user_id, chat_id, prompt_hash),
                ).fetchone()
        return str(row["answer"]) if row else None

    async def set_cached_answer(
        self,
        user_id: int,
        chat_id: int,
        prompt_hash: str,
        answer: str,
    ) -> None:
        await asyncio.to_thread(self._set_cached_answer_sync, user_id, chat_id, prompt_hash, answer)

    def _set_cached_answer_sync(
        self,
        user_id: int,
        chat_id: int,
        prompt_hash: str,
        answer: str,
    ) -> None:
        with self._lock:
            with self._connect() as conn:
                conn.execute(
                    """
                    INSERT INTO ai_cache (user_id, chat_id, prompt_hash, answer)
                    VALUES (?, ?, ?, ?)
                    ON CONFLICT(user_id, chat_id, prompt_hash)
                    DO UPDATE SET answer = excluded.answer, created_at = CURRENT_TIMESTAMP
                    """,
                    (user_id, chat_id, prompt_hash, answer),
                )
                conn.commit()

    async def cleanup_old_data(self, retention_days: int) -> None:
        await asyncio.to_thread(self._cleanup_old_data_sync, retention_days)

    def _cleanup_old_data_sync(self, retention_days: int) -> None:
        with self._lock:
            with self._connect() as conn:
                conn.execute(
                    "DELETE FROM messages WHERE created_at < datetime('now', ?)",
                    (f"-{retention_days} days",),
                )
                conn.execute(
                    "DELETE FROM ai_cache WHERE created_at < datetime('now', '-1 day')"
                )
                conn.execute(
                    "DELETE FROM daily_usage WHERE usage_date < date('now', '-30 day')"
                )
                conn.commit()

    async def set_session_state(
        self,
        user_id: int,
        chat_id: int,
        active_mode: str,
        active_topic: str,
    ) -> None:
        await asyncio.to_thread(
            self._set_session_state_sync,
            user_id,
            chat_id,
            active_mode,
            active_topic,
        )

    def _set_session_state_sync(
        self,
        user_id: int,
        chat_id: int,
        active_mode: str,
        active_topic: str,
    ) -> None:
        with self._lock:
            with self._connect() as conn:
                conn.execute(
                    """
                    INSERT INTO session_state (user_id, chat_id, active_mode, active_topic)
                    VALUES (?, ?, ?, ?)
                    ON CONFLICT(user_id, chat_id)
                    DO UPDATE SET
                        active_mode = excluded.active_mode,
                        active_topic = excluded.active_topic,
                        updated_at = CURRENT_TIMESTAMP
                    """,
                    (user_id, chat_id, active_mode, active_topic),
                )
                conn.commit()

    async def get_session_state(self, user_id: int, chat_id: int) -> dict[str, str]:
        return await asyncio.to_thread(self._get_session_state_sync, user_id, chat_id)

    def _get_session_state_sync(self, user_id: int, chat_id: int) -> dict[str, str]:
        with self._lock:
            with self._connect() as conn:
                row = conn.execute(
                    """
                    SELECT active_mode, active_topic, updated_at
                    FROM session_state
                    WHERE user_id = ? AND chat_id = ?
                    """,
                    (user_id, chat_id),
                ).fetchone()
        if row is None:
            return {"active_mode": "", "active_topic": "", "updated_at": ""}
        return {
            "active_mode": str(row["active_mode"]),
            "active_topic": str(row["active_topic"]),
            "updated_at": str(row["updated_at"]),
        }

