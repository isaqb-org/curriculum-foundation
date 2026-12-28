"""Tests for the check that the PDF font has every Chinese character of docs-ai/.

The PDF build only prints a warning for a missing character and goes on: the PDF shows an empty box.
"""
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

TOOLS = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(TOOLS))
import translation_lib as tl  # noqa: E402

FONTS = tl.REPO_ROOT / "pdf-theme-cjk" / "fonts"
RARE = "\u9ea4"  # 麤, not in the subset for simplified Chinese


class FontCharactersTest(unittest.TestCase):

    def test_reads_the_characters_a_font_has(self):
        points = tl.font_code_points(FONTS / "NotoSansSC-Regular.ttf")

        self.assertIn(ord("架"), points)
        self.assertIn(ord("（"), points)
        self.assertNotIn(ord(RARE), points)


class MissingCharactersTest(unittest.TestCase):

    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.addCleanup(self.tmp.cleanup)
        self.ai = Path(self.tmp.name) / "docs-ai"
        (self.ai / "01-basics").mkdir(parents=True)

    def write(self, text):
        (self.ai / "01-basics" / "LG-01-01.adoc").write_text(text, encoding="utf-8")

    def test_reports_file_line_and_character_the_fonts_lack(self):
        self.write("// tag::ZH[]\n软件架构\n软件" + RARE + "构\n// end::ZH[]\n")

        self.assertEqual(tl.characters_without_glyph(self.ai, FONTS),
                         [("01-basics/LG-01-01.adoc", 3, RARE)])

    def test_accepts_text_the_fonts_cover(self):
        self.write("// tag::ZH[]\n软件架构（Software Architecture）：“示例”\n// end::ZH[]\n")

        self.assertEqual(tl.characters_without_glyph(self.ai, FONTS), [])

    def test_leaves_text_in_latin_letters_to_the_shared_fonts(self):
        self.write("// tag::ES[]\nRevisión: señal ≥ 1 €\n// end::ES[]\n")

        self.assertEqual(tl.characters_without_glyph(self.ai, FONTS), [])

    def test_strict_check_fails_for_a_character_the_fonts_lack(self):
        self.write("// tag::ZH[]\n软件" + RARE + "构\n// end::ZH[]\n")
        docs = Path(self.tmp.name) / "docs"
        docs.mkdir()

        result = subprocess.run(
            [sys.executable, str(TOOLS / "check-translations.py"), "--docs", str(docs), "--docs-ai", str(self.ai),
             "--languages", "ZH", "--strict"], capture_output=True, text=True)

        self.assertEqual(result.returncode, 1, result.stdout + result.stderr)
        self.assertIn("docs-ai/01-basics/LG-01-01.adoc:2", result.stdout)
        self.assertIn(RARE, result.stdout)


if __name__ == "__main__":
    unittest.main()
