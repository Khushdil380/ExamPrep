import json
from pathlib import Path
import tempfile
import unittest
import xml.etree.ElementTree as ET

from scripts.practice_charts import render_chart
from scripts.sync_practice_sets import build_catalog


BAR_PROMPT = (
    "Clean educational bar chart showing 'Books Sold'. X-axis labeled 'Stores'. "
    "Y-axis labeled 'Books Sold' ranging from 0 to 100. Exact data labels: "
    "Store P = 45, Store Q = 70, Store R = 55, Store S = 80, Store T = 50."
)
PIE_PROMPT = (
    "Clean educational pie chart titled 'Family expenditure'. "
    "Rent = 25% (Blue), Food = 30% (Green), Education = 20% (Orange), "
    "Transport = 10% (Purple), Savings = 15% (Teal)."
)


def question(question_id, image=None):
    return {
        "id": question_id,
        "subject": "Aptitude",
        "topic": "Data interpretation",
        "sub_topic": "Charts",
        "difficulty": "Easy",
        "question_en": "Read the chart.",
        "question_hi": "चार्ट पढ़ें।",
        "image": image,
        "options": {"A": "1", "B": "2", "C": "3", "D": "4"},
        "answer": "A",
        "explanation": "Example explanation.",
    }


class PracticeSetTests(unittest.TestCase):
    def setUp(self):
        self.temporary_directory = tempfile.TemporaryDirectory()
        self.root = Path(self.temporary_directory.name)
        self.practice_dir = self.root / "practice-sets"
        self.sets_dir = self.practice_dir / "aptitude" / "sets"
        self.sets_dir.mkdir(parents=True)

    def tearDown(self):
        self.temporary_directory.cleanup()

    def test_builds_catalog_and_reuses_chart_for_matching_prompts(self):
        questions = [
            question("APT_S01_Q01", BAR_PROMPT),
            question("APT_S01_Q02", BAR_PROMPT),
            question("APT_S01_Q03", None),
        ]
        source = self.sets_dir / "aptitude_set_01.json"
        source.write_text(json.dumps(questions), encoding="utf-8")

        catalog, updates, assets = build_catalog(self.practice_dir)

        self.assertEqual(len(catalog["subjects"]), 1)
        set_data = catalog["subjects"][0]["sets"][0]
        self.assertEqual(set_data["questionCount"], 3)
        self.assertEqual(set_data["imageCount"], 2)
        self.assertEqual(len(assets), 1)
        self.assertEqual(len(updates), 1)
        changed_questions = updates[0][1]
        self.assertEqual(changed_questions[0]["image"], changed_questions[1]["image"])
        self.assertEqual(changed_questions[0]["imagePrompt"], BAR_PROMPT)
        self.assertIsNone(changed_questions[2]["image"])
        ET.fromstring(assets[0][1])

    def test_preserves_custom_subject_and_set_names(self):
        (self.practice_dir / "index.json").write_text(json.dumps({
            "subjects": [{
                "id": "aptitude",
                "name": "Quantitative Aptitude",
                "order": 2,
                "sets": [{
                    "id": "aptitude_set_01",
                    "name": "Fractions and DI",
                    "order": 4,
                    "file": "practice-sets/aptitude/sets/aptitude_set_01.json",
                }],
            }]
        }), encoding="utf-8")
        (self.sets_dir / "aptitude_set_01.json").write_text(
            json.dumps([question("APT_S01_Q01")]), encoding="utf-8"
        )

        catalog, _, _ = build_catalog(self.practice_dir)

        subject = catalog["subjects"][0]
        self.assertEqual(subject["name"], "Quantitative Aptitude")
        self.assertEqual(subject["order"], 2)
        self.assertEqual(subject["sets"][0]["name"], "Fractions and DI")
        self.assertEqual(subject["sets"][0]["order"], 4)

    def test_renders_pie_chart_values_as_valid_svg(self):
        svg = render_chart(PIE_PROMPT)

        root = ET.fromstring(svg)
        self.assertEqual(root.attrib["viewBox"], "0 0 1000 640")
        self.assertIn("Family expenditure", svg)
        self.assertIn("25%", svg)

    def test_rejects_unrecognized_prompts_instead_of_silently_dropping_images(self):
        source = self.sets_dir / "aptitude_set_01.json"
        source.write_text(
            json.dumps([question("APT_S01_Q01", "Draw a complex reasoning figure.")]),
            encoding="utf-8",
        )

        with self.assertRaisesRegex(ValueError, "not a supported chart"):
            build_catalog(self.practice_dir)


if __name__ == "__main__":
    unittest.main()
