import json
from datetime import datetime, timezone
from pathlib import Path
from typing import Any


class UserAuditService:
    def __init__(self, root_dir: Path) -> None:
        self._root_dir = root_dir
        self._root_dir.mkdir(parents=True, exist_ok=True)

    def log_event(
        self,
        user_id: int,
        chat_id: int,
        event_type: str,
        payload: dict[str, Any],
    ) -> None:
        user_dir = self._root_dir / str(user_id)
        user_dir.mkdir(parents=True, exist_ok=True)
        session_file = user_dir / f"session_{datetime.now().strftime('%Y%m%d')}.jsonl"
        record = {
            "ts": datetime.now(timezone.utc).isoformat(),
            "user_id": user_id,
            "chat_id": chat_id,
            "event_type": event_type,
            "payload": payload,
        }
        with session_file.open("a", encoding="utf-8") as f:
            f.write(json.dumps(record, ensure_ascii=False) + "\n")

