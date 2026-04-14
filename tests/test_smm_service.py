import unittest

from app.services.smm_service import SMMService


class TestSMMService(unittest.TestCase):
    def test_build_content_plan_length(self) -> None:
        service = SMMService()
        rows = service.build_content_plan(7, "кофейня", "instagram", "экспертный")
        self.assertEqual(len(rows), 7)
        self.assertIn("day", rows[0])
        self.assertIn("rubric", rows[0])

    def test_quality_check(self) -> None:
        result = SMMService.quality_check("Сделайте пост и добавьте призыв к действию?")
        self.assertEqual(len(result), 3)


if __name__ == "__main__":
    unittest.main()

