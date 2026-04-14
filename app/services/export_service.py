from datetime import datetime
from pathlib import Path


class ExportService:
    def __init__(self, export_dir: Path) -> None:
        self._export_dir = export_dir
        self._export_dir.mkdir(parents=True, exist_ok=True)

    def export_week_plan_text(self, user_id: int, text: str) -> tuple[Path, Path]:
        timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")
        md_path = self._export_dir / f"content_plan_{user_id}_7d_{timestamp}.md"
        txt_path = self._export_dir / f"content_plan_{user_id}_7d_{timestamp}.txt"
        with md_path.open("w", encoding="utf-8") as f:
            f.write("# Контент-план на 7 дней\n\n")
            f.write(text.strip())
            f.write("\n")

        with txt_path.open("w", encoding="utf-8") as f:
            f.write(text.strip())
            f.write("\n")

        return md_path, txt_path

