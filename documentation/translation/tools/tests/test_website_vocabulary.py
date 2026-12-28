"""Tests for the vocabularies published on the website."""
import csv
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

TOOLS = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(TOOLS))
import translation_lib as tl  # noqa: E402

SCRIPT = TOOLS / "export-website-vocabulary.py"
VOCABULARY = """en,es,status,source,note
building block,bloque estructural,human,2025.1-ES,internal note
"trade-off, technical",compromiso técnico,ai-proposed,,mistranslation
view,vista,reviewed,2025.1-ES,
"""


class WebsiteVocabularyTest(unittest.TestCase):

    def setUp(self):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.vocab, self.docs = Path(tmp.name, "vocab"), Path(tmp.name, "docs")
        self.vocab.mkdir()
        self.docs.mkdir()
        self.write(VOCABULARY)
        self.target = self.docs / "vocabulary-en-es.csv"

    def write(self, text):
        (self.vocab / "en-es.csv").write_text(text, encoding="utf-8")

    def run_script(self, *args):
        return subprocess.run([sys.executable, str(SCRIPT), "--vocabulary", str(self.vocab),
                               "--docs", str(self.docs), *args], capture_output=True, text=True)

    def test_exports_term_translation_and_status_only(self):
        self.assertEqual(0, self.run_script().returncode)
        with self.target.open(encoding="utf-8", newline="") as f:
            self.assertEqual([["English", "Spanish", "Status"],
                              ["building block", "bloque estructural", "human"],
                              ["trade-off, technical", "compromiso técnico", "AI-proposed"],
                              ["view", "vista", "reviewed"]], list(csv.reader(f)))

    def test_unknown_status_is_an_error_and_writes_nothing(self):
        self.write(VOCABULARY.replace("reviewed", "checked"))
        result = self.run_script()
        self.assertEqual(1, result.returncode)
        self.assertIn("checked", result.stdout)
        self.assertFalse(self.target.exists())

    def test_check_reports_a_missing_file_without_writing_it(self):
        self.assertEqual(1, self.run_script("--check").returncode)
        self.assertFalse(self.target.exists())

    def test_check_reports_an_outdated_file(self):
        self.run_script()
        self.assertEqual(0, self.run_script("--check").returncode)
        self.write(VOCABULARY.replace("vista", "perspectiva"))
        self.assertEqual(1, self.run_script("--check").returncode)
        self.assertIn("vista", self.target.read_text(encoding="utf-8"))

    def test_published_files_are_up_to_date(self):
        result = subprocess.run([sys.executable, str(SCRIPT), "--check"], capture_output=True, text=True)
        self.assertEqual(0, result.returncode, result.stdout + result.stderr)

    def test_every_vocabulary_has_a_page(self):
        for lang in tl.vocabulary_languages():
            page = tl.DOCS_DIR / f"vocabulary-{lang.lower()}.adoc"
            self.assertTrue(page.exists(), page)
            self.assertIn(f"include::vocabulary-en-{lang.lower()}.csv[]", page.read_text(encoding="utf-8"))

    def test_website_pages_are_not_mirrored_to_docs_ai(self):
        for name in ("index.adoc", "translations.adoc", "vocabulary-es.adoc", "content.adoc"):
            (self.docs / name).write_text("text\n", encoding="utf-8")
        self.assertEqual(["content.adoc"], tl.content_files(self.docs))


if __name__ == "__main__":
    unittest.main()
