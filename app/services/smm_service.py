import random
from datetime import date, timedelta
from typing import Optional

from app.domain.content_seed import DEFAULT_HASHTAGS, DEFAULT_IDEAS, HASHTAGS, IDEAS


class SMMService:
    TONE_PROFILES = {
        "экспертный": (
            "Пиши как senior SMM-стратег: давай структуру, метрики, гипотезы, "
            "варианты креативов, CTA и ожидаемый эффект."
        ),
        "дружелюбный": (
            "Пиши мягко и по-человечески, простыми словами, но с практическими шагами."
        ),
        "продающий": (
            "Фокус на конверсии: офферы, дедлайны, возражения, призыв к действию."
        ),
    }
    FORMATS = ["post", "reels", "stories"]
    PLATFORMS = {
        "telegram": "Короткий вовлекающий текст + опрос/реакция.",
        "instagram": "Сильный хук в первых строках + CTA в конце.",
        "vk": "Подробный полезный текст с призывом к комментарию.",
        "youtube_shorts": "Сценарный крючок в первые 2 секунды.",
    }

    @staticmethod
    def normalize_topic(topic: Optional[str]) -> Optional[str]:
        if not topic:
            return None
        normalized = topic.strip().lower()
        return normalized or None

    def get_random_idea(self, topic: Optional[str]) -> str:
        ideas_list = IDEAS.get(topic, DEFAULT_IDEAS)
        return random.choice(ideas_list)

    def get_hashtags(self, topic: Optional[str]) -> str:
        tags_list = HASHTAGS.get(topic, DEFAULT_HASHTAGS)
        return " ".join(tags_list)

    def build_system_prompt(self) -> str:
        return (
            "Ты AI-второй пилот для SMM-специалиста. "
            "Давай практичные ответы на русском: идеи, рубрики, офферы, контент-планы, "
            "тональность, CTA и улучшение охватов. "
            "Отвечай структурно и прикладно, без воды."
        )

    def build_profile_prompt(self, tone: str) -> str:
        base = self.build_system_prompt()
        tone_instruction = self.TONE_PROFILES.get(tone, self.TONE_PROFILES["экспертный"])
        return f"{base} {tone_instruction}"

    def get_rubrics(self, topic: Optional[str]) -> list[str]:
        seed = [
            "Экспертные разборы",
            "Кейсы и результаты",
            "Ошибки и антипримеры",
            "Инструменты и шаблоны",
            "Закулисье процессов",
            "Ответы на вопросы аудитории",
            "Тренды и новости ниши",
        ]
        if not topic:
            return seed
        return [f"{item} в теме '{topic}'" for item in seed]

    def build_content_plan(
        self,
        days: int,
        topic: Optional[str],
        platform: str,
        tone: str,
    ) -> list[dict[str, str]]:
        rubrics = self.get_rubrics(topic)
        platform_hint = self.PLATFORMS.get(platform, self.PLATFORMS["telegram"])
        rows: list[dict[str, str]] = []
        today = date.today()
        for idx in range(days):
            day_num = idx + 1
            publish_date = today + timedelta(days=idx)
            rubric = rubrics[idx % len(rubrics)]
            format_name = self.FORMATS[idx % len(self.FORMATS)]
            rows.append(
                {
                    "day": f"{day_num} ({publish_date.isoformat()})",
                    "rubric": rubric,
                    "format": format_name,
                    "topic": f"{rubric}. Платформа: {platform}. Стиль: {tone}. {platform_hint}",
                    "cta": "Сохрани, напиши в комментарии и отправь коллеге.",
                }
            )
        return rows

    @staticmethod
    def quality_check(answer: str) -> list[str]:
        checks: list[str] = []
        unique_ratio = len(set(answer.split())) / max(1, len(answer.split()))
        checks.append("Уникальность: ok" if unique_ratio > 0.55 else "Уникальность: низкая")
        has_cta = "?" in answer or "призыв" in answer.lower() or "действ" in answer.lower()
        checks.append("CTA: ok" if has_cta else "CTA: добавить явный призыв")
        checks.append("Цель: ok" if len(answer) > 120 else "Цель: ответ слишком краткий")
        return checks

    def build_idea_prompt(self, topic: str | None) -> str:
        base_topic = topic or "универсальная SMM-тема"
        return (
            f"Сгенерируй 7 сильных контент-идей для темы: {base_topic}. "
            "Формат: нумерованный список. Для каждой идеи укажи хук и краткий CTA."
        )

    def build_hashtags_prompt(self, topic: str | None) -> str:
        base_topic = topic or "универсальная SMM-тема"
        return (
            f"Сгенерируй 20 релевантных хэштегов для темы: {base_topic}. "
            "Смешай высокочастотные и нишевые, выведи одной строкой через пробел."
        )

    def build_rubrics_prompt(self, topic: str | None) -> str:
        base_topic = topic or "универсальная SMM-тема"
        return (
            f"Собери рубрикатор для темы: {base_topic}. "
            "Нужно 10 рубрик. Для каждой: название и что публиковать в этой рубрике."
        )

