import asyncio
import os
import tempfile
import unittest
from pathlib import Path

from app.storage.sqlite_repo import SQLiteSessionRepository


class TestSQLiteRepo(unittest.TestCase):
    def test_profile_roundtrip(self) -> None:
        async def run_case() -> None:
            fd, tmp_name = tempfile.mkstemp(suffix=".db")
            os.close(fd)
            db_path = Path(tmp_name)
            repo = SQLiteSessionRepository(db_path)
            await repo.init()
            profile = {
                "niche": "кофейня",
                "audience": "молодежь",
                "offer": "2+1",
                "platform": "instagram",
                "frequency": "ежедневно",
                "tone": "экспертный",
                "language": "ru",
            }
            await repo.set_user_profile(1, 1, profile)
            loaded = await repo.get_user_profile(1, 1)
            self.assertEqual(loaded["niche"], "кофейня")

        asyncio.run(run_case())


if __name__ == "__main__":
    unittest.main()

