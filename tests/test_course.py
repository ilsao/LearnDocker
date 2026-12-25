"""COURSE-1..6. Guard timing, coverage, and required worksheet evidence."""

import re
import unittest
from pathlib import Path


class Course(unittest.TestCase):
    def test_course1_assessment(self):
        for name in (
            "README.md",
            "prerequisites.md",
            "syllabus.md",
            "instructor/teaching-guide.md",
            "instructor/common-mistakes.md",
            "instructor/grading-rubric.md",
        ):
            self.assertTrue(Path(name).is_file(), name)
        syllabus = Path("syllabus.md").read_text()
        for term in ("480", "AI", "預測", "遷移", "Secrets", "Backup"):
            self.assertIn(term, syllabus)
        rubric = Path("instructor/grading-rubric.md").read_text()
        self.assertEqual(
            [int(n) for n in re.findall(r"\| (\d+) 分 \|", rubric)], [30, 25, 20, 15, 10]
        )

    def test_course2_to_6_labs(self):
        labs = sorted(Path("labs").glob("lab*"))
        self.assertEqual(len(labs), 3)
        schedules = [[20, 15, 25, 25, 20, 15], [25, 25, 30, 30, 25, 15], [45, 30, 25, 35, 25, 20]]
        for n, lab in enumerate(labs, 1):
            with self.subTest(lab=n):
                guide = (lab / "README.md").read_text()
                self.assertEqual(
                    re.findall(r"^## (.+)$", guide, re.M),
                    "學習目標 先備條件 背景 任務 實驗 概念題 驗收測試 交付成果 參考資料".split(),
                )
                tasks = re.findall(
                    r"^### (?:Task|Milestone) (\d) · (.+)（(\d+) 分鐘）$", guide, re.M
                )
                self.assertEqual([int(t[0]) for t in tasks], list(range(1, 7)))
                self.assertEqual([int(t[2]) for t in tasks], schedules[n - 1])
                sheet = (lab / "worksheet.md").read_text()
                for word in ("預測", "觀察", "證據", "解釋", "遷移"):
                    self.assertIn(word, sheet)
                self.assertIn("清理", guide)
                self.assertIn("sh tests/smoke-test.sh", guide)
                self.assertIn("https://docs.docker.com/", guide)
                if n == 3:
                    for prefix, count in [("FR", 6), ("NFR", 8)]:
                        self.assertEqual(
                            set(re.findall(rf"\b{prefix}-(\d\d)", guide)),
                            {f"{i:02}" for i in range(1, count + 1)},
                        )
                    self.assertEqual(guide.count("- [ ] "), 13)
                    self.assertNotIn("services:", guide)
                else:
                    self.assertIn("fault-report.md", guide)
                    self.assertIn("控制", sheet)
