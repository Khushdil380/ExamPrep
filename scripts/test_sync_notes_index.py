import json
from pathlib import Path
import tempfile
import unittest

from scripts import sync_notes_index


class SyncNotesIndexTests(unittest.TestCase):
    def setUp(self):
        self.temporary_directory = tempfile.TemporaryDirectory()
        self.root = Path(self.temporary_directory.name)
        self.notes = self.root / "notes"
        self.notes.mkdir()

    def tearDown(self):
        self.temporary_directory.cleanup()

    def test_builds_nested_catalog_and_preserves_custom_names(self):
        pdf = self.notes / "dsa" / "arrays-fundamental" / "quick_revision.pdf"
        pdf.parent.mkdir(parents=True)
        pdf.write_bytes(b"%PDF-1.7\nexample")
        index = {
            "subjects": [
                {
                    "subjectId": "dsa",
                    "subjectName": "Data Structures & Algorithms",
                    "order": 4,
                    "chapters": [
                        {
                            "chapterId": "arrays-fundamental",
                            "chapterName": "Arrays",
                            "order": 2,
                            "notes": [
                                {
                                    "title": "Quick Revision",
                                    "file": "notes/dsa/arrays-fundamental/quick_revision.pdf",
                                    "order": 3,
                                }
                            ],
                        }
                    ],
                }
            ]
        }
        (self.notes / "index.json").write_text(json.dumps(index), encoding="utf-8")

        catalog = sync_notes_index.build_catalog(self.notes)

        note = catalog["subjects"][0]["chapters"][0]["notes"][0]
        self.assertEqual(catalog["subjects"][0]["subjectName"], "Data Structures & Algorithms")
        self.assertEqual(catalog["subjects"][0]["chapters"][0]["chapterName"], "Arrays")
        self.assertEqual(note["title"], "Quick Revision")
        self.assertEqual(note["order"], 3)
        self.assertEqual(note["sizeBytes"], len(b"%PDF-1.7\nexample"))

    def test_rejects_files_that_are_not_pdf_documents(self):
        pdf = self.notes / "physics" / "motion" / "not-a-pdf.pdf"
        pdf.parent.mkdir(parents=True)
        pdf.write_text("not a PDF", encoding="utf-8")

        with self.assertRaisesRegex(ValueError, "does not begin with a PDF header"):
            sync_notes_index.build_catalog(self.notes)

    def test_rejects_pdfs_nested_below_the_chapter_folder(self):
        pdf = self.notes / "physics" / "motion" / "extra" / "nested.pdf"
        pdf.parent.mkdir(parents=True)
        pdf.write_bytes(b"%PDF-1.7")

        with self.assertRaisesRegex(ValueError, "directly inside a chapter folder"):
            sync_notes_index.build_catalog(self.notes)


if __name__ == "__main__":
    unittest.main()
