#!/usr/bin/env python3
"""Build the Read Notes catalog from notes/<subject>/<chapter>/*.pdf."""

import json
import os
from pathlib import Path
import re
import sys
import tempfile


ROOT = Path(__file__).resolve().parent.parent
NOTES_DIR = ROOT / "notes"
MASTER_INDEX = NOTES_DIR / "index.json"
KNOWN_ACRONYMS = {"api", "cn", "css", "dbms", "dsa", "html", "os", "sql", "url"}


def humanize(value):
    words = re.sub(r"[-_]+", " ", value).split()
    return " ".join(
        word.upper() if word.casefold() in KNOWN_ACRONYMS else word.capitalize()
        for word in words
    )


def read_index(path):
    if not path.exists():
        return {}
    with path.open(encoding="utf-8-sig") as file:
        catalog = json.load(file)
    if not isinstance(catalog, dict) or not isinstance(catalog.get("subjects", []), list):
        raise ValueError(f"{path.relative_to(ROOT)} must contain a subjects array.")
    return catalog


def saved_items(catalog):
    subjects = {}
    for subject in catalog.get("subjects", []):
        subject_id = subject.get("subjectId")
        if not subject_id:
            continue
        chapters = {}
        for chapter in subject.get("chapters", []):
            chapter_id = chapter.get("chapterId")
            if not chapter_id:
                continue
            notes = {}
            for note in chapter.get("notes", []):
                path = note.get("file")
                if path:
                    notes[path] = note
            chapters[chapter_id] = {**chapter, "notes_by_file": notes}
        subjects[subject_id] = {**subject, "chapters_by_id": chapters}
    return subjects


def pdf_files(folder):
    return sorted(
        (
            path for path in folder.iterdir()
            if path.is_file() and path.suffix.casefold() == ".pdf"
        ),
        key=lambda path: path.name.casefold(),
    )


def validate_pdf(path):
    with path.open("rb") as file:
        header = file.read(5)
    if header != b"%PDF-":
        raise ValueError(f"{path} does not begin with a PDF header.")


def build_catalog(notes_dir=NOTES_DIR):
    index_path = notes_dir / "index.json"
    previous = saved_items(read_index(index_path))
    subjects = []
    root_pdfs = pdf_files(notes_dir)
    if root_pdfs:
        raise ValueError("Put each PDF in notes/<subject>/<chapter>/, not directly in notes/.")

    for subject_dir in sorted(
        (path for path in notes_dir.iterdir() if path.is_dir() and not path.name.startswith(".")),
        key=lambda path: path.name.casefold(),
    ):
        subject_id = subject_dir.name
        if pdf_files(subject_dir):
            raise ValueError(
                f"Put PDFs for '{subject_id}' inside a chapter folder: "
                f"notes/{subject_id}/<chapter>/"
            )
        previous_subject = previous.get(subject_id, {})
        chapters = []
        for chapter_dir in sorted(
            (path for path in subject_dir.iterdir() if path.is_dir() and not path.name.startswith(".")),
            key=lambda path: path.name.casefold(),
        ):
            chapter_id = chapter_dir.name
            previous_chapter = previous_subject.get("chapters_by_id", {}).get(chapter_id, {})
            notes = []

            for pdf_path in pdf_files(chapter_dir):
                relative_path = pdf_path.relative_to(notes_dir.parent).as_posix()
                validate_pdf(pdf_path)
                previous_note = previous_chapter.get("notes_by_file", {}).get(relative_path, {})
                notes.append(
                    {
                        "title": previous_note.get("title", humanize(pdf_path.stem)),
                        "file": relative_path,
                        "sizeBytes": pdf_path.stat().st_size,
                        "order": previous_note.get("order", len(notes) + 1),
                    }
                )

            nested_pdfs = [
                path for path in chapter_dir.rglob("*")
                if path.is_file() and path.suffix.casefold() == ".pdf"
                and path.parent != chapter_dir
            ]
            if nested_pdfs:
                nested = ", ".join(
                    path.relative_to(notes_dir.parent).as_posix()
                    for path in nested_pdfs
                )
                raise ValueError(
                    f"Put PDFs directly inside a chapter folder, not deeper: {nested}"
                )

            if notes:
                chapters.append(
                    {
                        "chapterId": chapter_id,
                        "chapterName": previous_chapter.get("chapterName", humanize(chapter_id)),
                        "order": previous_chapter.get("order", len(chapters) + 1),
                        "notes": notes,
                    }
                )

        if chapters:
            subjects.append(
                {
                    "subjectId": subject_id,
                    "subjectName": previous_subject.get("subjectName", humanize(subject_id)),
                    "order": previous_subject.get("order", len(subjects) + 1),
                    "chapters": chapters,
                }
            )

    return {
        "_comment": "Generated catalog of study PDFs. Add PDFs under notes/<subject>/<chapter>/ and run scripts/sync_notes_index.py.",
        "_howToAdd": "Create notes/<subject>/<chapter>/<note-name>.pdf. Edit subjectName, chapterName, or title below to customize display names; the sync script preserves them.",
        "subjects": subjects,
    }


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


def main():
    try:
        catalog = build_catalog()
        atomic_write_json(MASTER_INDEX, catalog)
    except (OSError, json.JSONDecodeError, ValueError) as error:
        print(f"Could not update notes catalog:\n{error}", file=sys.stderr)
        return 1

    subject_count = len(catalog["subjects"])
    chapter_count = sum(len(subject["chapters"]) for subject in catalog["subjects"])
    note_count = sum(
        len(chapter["notes"])
        for subject in catalog["subjects"]
        for chapter in subject["chapters"]
    )
    print(
        f"Updated notes catalog: {subject_count} subjects, "
        f"{chapter_count} chapters, {note_count} PDFs."
    )
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
