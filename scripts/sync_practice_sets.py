#!/usr/bin/env python3
"""Validate practice sets, render chart SVGs, and rebuild their catalog."""

import html
import json
import os
from pathlib import Path, PurePosixPath
import re
import sys
import tempfile

try:
    from .practice_charts import render_chart
    from .practice_diagrams import render_reasoning_diagram
except ImportError:
    from practice_charts import render_chart
    from practice_diagrams import render_reasoning_diagram


ROOT = Path(__file__).resolve().parent.parent
PRACTICE_DIR = ROOT / "practice-sets"
MASTER_INDEX = PRACTICE_DIR / "index.json"
IMAGE_PREFIX = "practice-sets/images/"
QUESTION_FIELDS = (
    "id",
    "topic",
    "sub_topic",
    "difficulty",
    "question_en",
    "question_hi",
    "options",
    "answer",
    "explanation",
)


def read_json(path):
    with path.open(encoding="utf-8-sig") as file:
        return json.load(file)


def atomic_write_json(path, data):
    path.parent.mkdir(parents=True, exist_ok=True)
    temporary_path = None
    try:
        with tempfile.NamedTemporaryFile(
            "w", encoding="utf-8", newline="\n", dir=path.parent, delete=False
        ) as file:
            temporary_path = Path(file.name)
            json.dump(data, file, ensure_ascii=False, indent=2)
            file.write("\n")
        os.replace(temporary_path, path)
    finally:
        if temporary_path and temporary_path.exists():
            temporary_path.unlink()


def _read_previous_catalog(index_path):
    if not index_path.exists():
        return {}
    catalog = read_json(index_path)
    if not isinstance(catalog, dict) or not isinstance(catalog.get("subjects", []), list):
        raise ValueError(f"{index_path} must contain a subjects array.")
    return {
        subject["id"]: subject
        for subject in catalog.get("subjects", [])
        if isinstance(subject, dict) and subject.get("id")
    }


def _validate_questions(path, questions):
    if not isinstance(questions, list) or not questions:
        raise ValueError(f"{path} must contain a non-empty question array.")
    question_ids = set()
    for position, question in enumerate(questions, 1):
        label = f"{path}, question {position}"
        if not isinstance(question, dict):
            raise ValueError(f"{label} must be a JSON object.")
        missing = [field for field in QUESTION_FIELDS if field not in question]
        if missing:
            raise ValueError(f"{label} is missing: {', '.join(missing)}.")
        question_id = question["id"]
        if not isinstance(question_id, str) or not question_id.strip():
            raise ValueError(f"{label} needs a non-empty string id.")
        if question_id in question_ids:
            raise ValueError(f"{path} contains duplicate question id '{question_id}'.")
        question_ids.add(question_id)
        if not isinstance(question.get("options"), dict) or set(question["options"]) != {"A", "B", "C", "D"}:
            raise ValueError(f"{label} options must contain exactly A, B, C, and D.")
        if question.get("answer") not in question["options"]:
            raise ValueError(f"{label} answer must match one of its option ids.")
        for field in ("topic", "sub_topic"):
            if not isinstance(question.get(field), str) or not question[field].strip():
                raise ValueError(f"{label} needs non-empty {field} text.")
        if not any(
            isinstance(question.get(field), str) and question[field].strip()
            for field in ("question_en", "question_hi")
        ):
            raise ValueError(f"{label} needs non-empty question_en or question_hi text.")
        for field in ("question_en", "question_hi"):
            if question[field] is not None and not isinstance(question[field], str):
                raise ValueError(f"{label} {field} must be a string or null.")


def _safe_asset_path(image_path, source_path, root_dir, practice_dir):
    if not isinstance(image_path, str) or not image_path.startswith(IMAGE_PREFIX):
        raise ValueError(
            f"{source_path} image paths must be inside '{IMAGE_PREFIX}'."
        )
    relative = PurePosixPath(image_path)
    if ".." in relative.parts:
        raise ValueError(f"{source_path} image path cannot traverse parent folders.")
    local_path = (root_dir / Path(*relative.parts)).resolve()
    if not local_path.is_relative_to((practice_dir / "images").resolve()):
        raise ValueError(f"{source_path} image path is outside practice-sets/images/.")
    if not local_path.is_file():
        raise ValueError(f"{source_path} refers to missing image '{image_path}'.")
    return image_path


def _image_assets(subject_id, set_id, path, questions, root_dir, practice_dir):
    changed = False
    paths_by_prompt = {}
    assets_by_path = {}
    for question in questions:
        image = question.get("image")
        if image is None:
            if question.get("imagePrompt") is not None:
                raise ValueError(
                    f"{path} question '{question['id']}' has imagePrompt but no image path."
                )
            continue
        if not isinstance(image, str) or not image.strip():
            raise ValueError(f"{path} question '{question['id']}' image must be null or a string.")

        if image.startswith(IMAGE_PREFIX):
            _safe_asset_path(image, path, root_dir, practice_dir)
            prompt = question.get("imagePrompt")
            if subject_id.casefold() == "reasoning" and isinstance(prompt, str):
                local_path = root_dir / Path(*PurePosixPath(image).parts)
                existing_svg = local_path.read_text(encoding="utf-8", errors="replace")
                generated_description = (
                    f'<desc id="diagram-desc">{html.escape(prompt, quote=True)}</desc>'
                )
                if (
                    'data-generator="practice-diagrams"' in existing_svg
                    or generated_description in existing_svg
                ):
                    try:
                        svg = render_reasoning_diagram(prompt)
                    except ValueError as error:
                        raise ValueError(
                            f"{path} question '{question['id']}' has a generated reasoning "
                            f"diagram whose prompt can no longer be rendered: {error}"
                        ) from error
                    assets_by_path[image] = (local_path, svg)
            continue

        if image.startswith("http:") or image.startswith("https:") or image.startswith("data:"):
            raise ValueError(
                f"{path} question '{question['id']}' must use a local image asset path."
            )

        prompt = image.strip()
        if prompt not in paths_by_prompt:
            filename = re.sub(r"[^A-Za-z0-9_-]+", "-", question["id"]).strip("-")
            asset_path = (
                f"{IMAGE_PREFIX}{subject_id}/{set_id}/{filename}.svg"
            )
            try:
                svg = render_chart(prompt)
            except ValueError as chart_error:
                if subject_id.casefold() == "reasoning":
                    try:
                        svg = render_reasoning_diagram(prompt)
                    except ValueError as diagram_error:
                        raise ValueError(
                            f"{path} question '{question['id']}' image prompt is not a "
                            f"supported chart or reasoning diagram. Add a generated image in "
                            f"'{IMAGE_PREFIX}{subject_id}/{set_id}/', set image to that "
                            f"relative path, and retain the prompt in imagePrompt. "
                            f"Chart: {chart_error} Diagram: {diagram_error}"
                        ) from diagram_error
                else:
                    raise ValueError(
                        f"{path} question '{question['id']}' image prompt is not a supported "
                        f"chart. Add a generated image in '{IMAGE_PREFIX}{subject_id}/{set_id}/', "
                        f"set image to that relative path, and retain the prompt in imagePrompt. "
                        f"Details: {chart_error}"
                    ) from chart_error
            paths_by_prompt[prompt] = (asset_path, svg)

        asset_path, _ = paths_by_prompt[prompt]
        assets_by_path[asset_path] = (
            root_dir / Path(*PurePosixPath(asset_path).parts),
            paths_by_prompt[prompt][1],
        )
        if question.get("imagePrompt") != prompt:
            question["imagePrompt"] = prompt
            changed = True
        if image != asset_path:
            question["image"] = asset_path
            changed = True

    return changed, list(assets_by_path.values())


def _humanize(value):
    return re.sub(r"[-_]+", " ", value).strip().title()


def build_catalog(practice_dir=PRACTICE_DIR):
    practice_dir = Path(practice_dir).resolve()
    root_dir = practice_dir.parent
    index_path = practice_dir / "index.json"
    previous_subjects = _read_previous_catalog(index_path)
    subjects = []
    updated_sets = []
    generated_assets = []
    existing_subject_orders = [
        subject["order"]
        for subject in previous_subjects.values()
        if isinstance(subject.get("order"), int) and not isinstance(subject.get("order"), bool)
    ]
    next_subject_order = max(existing_subject_orders, default=0) + 1

    for subject_dir in sorted(
        (path for path in practice_dir.iterdir()
         if path.is_dir() and path.name != "images" and not path.name.startswith(".")),
        key=lambda path: path.name.casefold(),
    ):
        subject_id = subject_dir.name
        previous_subject = previous_subjects.get(subject_id, {})
        sets_dir = subject_dir / "sets"
        if not sets_dir.is_dir():
            raise ValueError(
                f"Create a 'sets' folder inside {subject_dir.relative_to(ROOT)} "
                "and place each JSON set there."
            )
        previous_sets = {
            entry["file"]: entry
            for entry in previous_subject.get("sets", [])
            if isinstance(entry, dict) and entry.get("file")
        }
        sets = []
        for set_path in sorted(
            (path for path in sets_dir.glob("*.json") if path.name.casefold() != "index.json"),
            key=lambda path: path.name.casefold(),
        ):
            file_path = set_path.relative_to(root_dir).as_posix()
            questions = read_json(set_path)
            _validate_questions(file_path, questions)

            set_id = set_path.stem
            changed, assets = _image_assets(
                subject_id, set_id, set_path, questions, root_dir, practice_dir
            )
            if changed:
                updated_sets.append((set_path, questions))
            generated_assets.extend(assets)

            old_entry = previous_sets.get(file_path, {})
            topics = sorted({question["topic"] for question in questions}, key=str.casefold)
            image_count = sum(bool(question.get("image")) for question in questions)
            sets.append(
                {
                    "id": set_id,
                    "name": old_entry.get("name", _humanize(set_id)),
                    "file": file_path,
                    "questionCount": len(questions),
                    "topics": topics,
                    "imageCount": image_count,
                    "order": old_entry.get("order", len(sets) + 1),
                }
            )

        if sets:
            if "order" in previous_subject:
                subject_order = previous_subject["order"]
            else:
                subject_order = next_subject_order
                next_subject_order += 1
            subjects.append(
                {
                    "id": subject_id,
                    "name": previous_subject.get("name", _humanize(subject_id)),
                    "order": subject_order,
                    "sets": sets,
                }
            )

    for subject in subjects:
        for set_entry in subject["sets"]:
            set_path = root_dir / Path(*PurePosixPath(set_entry["file"]).parts)
            questions = read_json(set_path)
            for question in questions:
                image_path = question.get("image")
                if image_path and image_path.startswith(IMAGE_PREFIX):
                    _safe_asset_path(image_path, set_path, root_dir, practice_dir)

    catalog = {
        "_comment": "Generated practice library catalog. Add sets under practice-sets/<subject>/sets/ and run scripts/sync_practice_sets.py.",
        "_howToAdd": "Use the bilingual daily-practice question format. Store question images under practice-sets/images/<subject>/<set>/.",
        "subjects": subjects,
    }
    return catalog, updated_sets, generated_assets


def main():
    try:
        catalog, updated_sets, generated_assets = build_catalog()
        for path, svg in generated_assets:
            path.parent.mkdir(parents=True, exist_ok=True)
            path.write_text(svg + "\n", encoding="utf-8", newline="\n")
        for path, questions in updated_sets:
            atomic_write_json(path, questions)
        atomic_write_json(MASTER_INDEX, catalog)
    except (OSError, json.JSONDecodeError, ValueError) as error:
        print(f"Could not update daily practice sets:\n{error}", file=sys.stderr)
        return 1

    set_count = sum(len(subject["sets"]) for subject in catalog["subjects"])
    question_count = sum(
        entry["questionCount"]
        for subject in catalog["subjects"]
        for entry in subject["sets"]
    )
    image_count = sum(
        entry["imageCount"]
        for subject in catalog["subjects"]
        for entry in subject["sets"]
    )
    print(
        f"Updated daily practice catalog: {len(catalog['subjects'])} subjects, "
        f"{set_count} sets, {question_count} questions, {image_count} image questions."
    )
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
