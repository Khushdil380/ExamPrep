import json
from pathlib import Path
import tempfile
import unittest
import xml.etree.ElementTree as ET

from scripts.practice_charts import render_chart
from scripts.practice_diagrams import render_reasoning_diagram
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

    def test_assigns_new_subjects_after_existing_orders(self):
        catalog_path = self.practice_dir / "index.json"
        catalog_path.write_text(json.dumps({
            "subjects": [
                {"id": "aptitude", "name": "Aptitude", "order": 1, "sets": []},
                {"id": "reasoning", "name": "Reasoning", "order": 2, "sets": []},
            ]
        }), encoding="utf-8")
        for subject_id in ("english", "general-awareness", "hindi", "reasoning"):
            subject_sets = self.practice_dir / subject_id / "sets"
            subject_sets.mkdir(parents=True)
            (subject_sets / f"{subject_id}_set_01.json").write_text(
                json.dumps([question(f"{subject_id}_Q01")]), encoding="utf-8"
            )

        catalog, _, _ = build_catalog(self.practice_dir)

        subject_orders = {subject["id"]: subject["order"] for subject in catalog["subjects"]}
        self.assertEqual(subject_orders, {
            "english": 3,
            "general-awareness": 4,
            "hindi": 5,
            "reasoning": 2,
        })
        self.assertEqual(len(set(subject_orders.values())), len(subject_orders))

    def test_accepts_single_language_questions_but_rejects_missing_both(self):
        english_question = question("ENG_S01_Q01")
        english_question["question_hi"] = None
        hindi_question = question("HIN_S01_Q01")
        hindi_question["question_en"] = None
        source = self.sets_dir / "aptitude_set_01.json"
        source.write_text(
            json.dumps([english_question, hindi_question]), encoding="utf-8"
        )

        catalog, _, _ = build_catalog(self.practice_dir)

        self.assertEqual(catalog["subjects"][0]["sets"][0]["questionCount"], 2)

        english_question["question_en"] = None
        source.write_text(json.dumps([english_question]), encoding="utf-8")
        with self.assertRaisesRegex(ValueError, "question_en or question_hi"):
            build_catalog(self.practice_dir)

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

    def test_regenerates_reasoning_diagrams_from_preserved_prompts(self):
        prompt = (
            "A reasoning diagram showing two different positions of a dice. "
            "Position I shows a cube with top face = '3', front-left face = '5', "
            "front-right face = '2'. Position II shows a cube with top face = '3', "
            "front-left face = '1', front-right face = '6'."
        )
        reasoning_sets = self.practice_dir / "reasoning" / "sets"
        reasoning_sets.mkdir(parents=True)
        question_data = question("REA_S01_Q01")
        question_data["image"] = (
            "practice-sets/images/reasoning/reasoning_set_01/REA_S01_Q01.svg"
        )
        question_data["imagePrompt"] = prompt
        image_path = self.root / Path(*question_data["image"].split("/"))
        image_path.parent.mkdir(parents=True)
        image_path.write_text(render_reasoning_diagram(prompt), encoding="utf-8")
        (reasoning_sets / "reasoning_set_01.json").write_text(
            json.dumps([question_data]), encoding="utf-8"
        )

        _, _, assets = build_catalog(self.practice_dir)

        self.assertEqual(len(assets), 1)
        self.assertEqual(assets[0][0], image_path)
        self.assertIn('data-generator="practice-diagrams"', assets[0][1])


if __name__ == "__main__":
    unittest.main()
