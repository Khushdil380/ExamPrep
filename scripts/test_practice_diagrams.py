import json
from pathlib import Path
import unittest
import xml.etree.ElementTree as ET

from scripts.practice_diagrams import render_reasoning_diagram


ROOT = Path(__file__).resolve().parent.parent
SVG_NS = "{http://www.w3.org/2000/svg}"


class ReasoningDiagramTests(unittest.TestCase):
    def test_renders_dice_positions_as_accessible_svg(self):
        prompt = (
            "Clean reasoning diagram showing two different positions of a standard six-faced dice. "
            "Position I shows a cube with top face = '3', front-left face = '5', "
            "front-right face = '2'. Position II shows a cube with top face = '3', "
            "front-left face = '1', front-right face = '6'."
        )

        root = ET.fromstring(render_reasoning_diagram(prompt))

        self.assertEqual(root.attrib["viewBox"], "0 0 1200 560")
        self.assertEqual(root.attrib["data-generator"], "practice-diagrams")
        self.assertIn("Compare the dice positions", root.find(f"{SVG_NS}title").text)

    def test_renders_cube_net_and_folded_options(self):
        prompt = (
            "An unfolded open cube net with a vertical column of 4 squares "
            "(from top to bottom: '1', '2', '3', '4'). "
            "Option (A): A 3D isometric cube showing top face = '2', "
            "front-left face = '5', front-right face = '6'. "
            "Option (B): A 3D isometric cube showing top face = '1', "
            "front-left face = '3', front-right face = '5'. "
            "Option (C): A 3D isometric cube showing top face = '2', "
            "front-left face = '4', front-right face = '6'. "
            "Option (D): A 3D isometric cube showing top face = '5', "
            "front-left face = '6', front-right face = '3'."
        )

        root = ET.fromstring(render_reasoning_diagram(prompt))

        self.assertEqual(root.attrib["viewBox"], "0 0 1200 690")
        self.assertIn("Fold the cube net", root.find(f"{SVG_NS}title").text)

    def test_all_generated_reasoning_assets_keep_their_source_prompts(self):
        sets_dir = ROOT / "practice-sets" / "reasoning" / "sets"
        self.assertTrue(sets_dir.is_dir(), "Reasoning sets must be present in the practice library.")
        generated_count = 0

        for set_path in sorted(sets_dir.glob("*.json")):
            questions = json.loads(set_path.read_text(encoding="utf-8"))
            for question in questions:
                image_path = question.get("image")
                if not image_path or not question.get("imagePrompt"):
                    continue
                local_path = ROOT / Path(*image_path.split("/"))
                self.assertTrue(local_path.is_file(), f"Missing generated image: {image_path}")
                root = ET.parse(local_path).getroot()
                description = root.find(f"{SVG_NS}desc")
                if description is not None and description.text == question["imagePrompt"]:
                    generated_count += 1

        self.assertEqual(generated_count, 36)

    def test_rejects_unknown_reasoning_prompts(self):
        with self.assertRaisesRegex(ValueError, "No supported reasoning diagram"):
            render_reasoning_diagram("A prompt describing an unsupported visual.")


if __name__ == "__main__":
    unittest.main()
