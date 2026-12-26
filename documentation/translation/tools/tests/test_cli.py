"""Tests for the command line of sync-ai-sources.py and check-translations.py."""
import json
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

TOOLS = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(TOOLS))
import translation_lib as tl  # noqa: E402

SOURCE = "\n".join([
    "// tag::DE[]", "[[LG-01-01]]", "==== LZ 01-01: Verstehen (R1)", "", "Deutsch.", "// end::DE[]", "",
    "// tag::EN[]", "[[LG-01-01]]", "==== LG 01-01: Understand (R1)", "", "English.", "// end::EN[]", "",
])
MAIN = "include::01-basics/LG-01-01.adoc[]\n"


class CliTest(unittest.TestCase):

    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.addCleanup(self.tmp.cleanup)
        self.root = Path(self.tmp.name)
        self.docs, self.ai = self.root / "docs", self.root / "docs-ai"
        self.write(self.docs / "01-basics" / "LG-01-01.adoc", SOURCE)
        self.write(self.docs / "curriculum-foundation.adoc", MAIN)
        self.write(self.ai / "curriculum-foundation.adoc", MAIN)
        self.write(self.ai / "config" / "i18n-definitions.adoc",
                   "// tag::ES[]\n:references: Referencias\n// end::ES[]\n\n"
                   "// tag::PT[]\n:references: Referências\n// end::PT[]\n")

    @staticmethod
    def write(path, text):
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_text(text, encoding="utf-8")

    def run_tool(self, script, *args):
        return subprocess.run(
            [sys.executable, str(TOOLS / script), "--docs", str(self.docs), "--docs-ai", str(self.ai), *args],
            capture_output=True, text=True)

    def translate_es(self, en_hash=None):
        """Add an ES block to the synced file, as the translation tool would."""
        path = self.ai / "01-basics" / "LG-01-01.adoc"
        lines = path.read_text(encoding="utf-8").splitlines()
        groups, _ = tl.find_groups(lines)
        marker = tl.format_marker(en_hash or tl.en_hash(groups[0].en.text), "2025-12")
        block = ["", "// tag::ES[]", marker, "[[LG-01-01]]", "==== OA 01-01: Comprender (R1)", "", "Español.",
                 "// end::ES[]"]
        at = groups[0].en.end + 1
        path.write_text("\n".join(lines[:at] + block + lines[at:]) + "\n", encoding="utf-8")


class SyncCliTest(CliTest):

    def test_sync_creates_the_mirror_and_succeeds(self):
        result = self.run_tool("sync-ai-sources.py")

        self.assertEqual(0, result.returncode, result.stdout + result.stderr)
        self.assertIn("English.", (self.ai / "01-basics" / "LG-01-01.adoc").read_text(encoding="utf-8"))
        self.assertIn("created", result.stdout)

    def test_check_fails_and_names_the_file_when_docs_changed(self):
        self.run_tool("sync-ai-sources.py")
        self.write(self.docs / "01-basics" / "LG-01-01.adoc", SOURCE.replace("English.", "Changed."))

        result = self.run_tool("sync-ai-sources.py", "--check")

        self.assertEqual(1, result.returncode)
        self.assertIn("01-basics/LG-01-01.adoc", result.stdout)
        self.assertIn("English.", (self.ai / "01-basics" / "LG-01-01.adoc").read_text(encoding="utf-8"))

    def test_check_succeeds_when_in_sync(self):
        self.run_tool("sync-ai-sources.py")

        result = self.run_tool("sync-ai-sources.py", "--check")

        self.assertEqual(0, result.returncode, result.stdout + result.stderr)

    def test_sync_fails_when_a_file_without_source_remains(self):
        self.run_tool("sync-ai-sources.py")
        self.write(self.ai / "01-basics" / "LG-01-99.adoc", "// tag::ES[]\nTexto.\n// end::ES[]\n")

        result = self.run_tool("sync-ai-sources.py")

        self.assertEqual(1, result.returncode)
        self.assertIn("LG-01-99.adoc", result.stdout)
        self.assertIn("--prune", result.stdout)


class CheckCliTest(CliTest):

    def setUp(self):
        super().setUp()
        self.run_tool("sync-ai-sources.py")

    def test_reports_missing_translations_per_language(self):
        result = self.run_tool("check-translations.py", "--languages", "ES,PT")

        self.assertEqual(0, result.returncode, result.stdout + result.stderr)
        self.assertIn("ES: 1 blocks: 1 missing", result.stdout)
        self.assertIn("PT: 1 blocks: 1 missing", result.stdout)

    def test_checks_the_languages_configured_in_docs_ai_by_default(self):
        result = self.run_tool("check-translations.py")

        self.assertIn("ES: 1 blocks", result.stdout)
        self.assertIn("PT: 1 blocks", result.stdout)

    def test_strict_fails_while_a_translation_is_missing(self):
        result = self.run_tool("check-translations.py", "--languages", "ES", "--strict")

        self.assertEqual(1, result.returncode)

    def test_strict_succeeds_when_everything_is_current(self):
        self.translate_es()
        self.run_tool("check-translations.py", "--languages", "ES", "--lg-list")

        result = self.run_tool("check-translations.py", "--languages", "ES", "--strict")

        self.assertEqual(0, result.returncode, result.stdout + result.stderr)
        self.assertIn("ES: 1 blocks: 1 current", result.stdout)

    def test_list_names_stale_blocks_with_file_and_line(self):
        self.translate_es(en_hash="00000000")

        result = self.run_tool("check-translations.py", "--languages", "ES", "--list")

        self.assertRegex(result.stdout, r"ES stale\s+docs-ai/01-basics/LG-01-01\.adoc:\d+")

    def test_warns_when_docs_ai_is_not_in_sync_with_docs(self):
        self.write(self.docs / "01-basics" / "LG-01-01.adoc", SOURCE.replace("English.", "Changed."))

        result = self.run_tool("check-translations.py", "--languages", "ES")

        self.assertIn("not in sync", result.stdout)
        self.assertIn("sync-ai-sources.py", result.stdout)

    def test_strict_fails_when_docs_ai_is_not_in_sync(self):
        self.translate_es()
        self.run_tool("check-translations.py", "--languages", "ES", "--lg-list")
        self.write(self.docs / "01-basics" / "LG-01-01.adoc", SOURCE.replace("English.", "Changed."))

        result = self.run_tool("check-translations.py", "--languages", "ES", "--strict")

        self.assertEqual(1, result.returncode)

    def test_lg_list_writes_the_learning_goal_list_into_docs_ai(self):
        self.translate_es()

        self.run_tool("check-translations.py", "--lg-list")

        text = (self.ai / "learning-objectives.adoc").read_text(encoding="utf-8")
        self.assertIn("- <<LG-01-01, OA 01-01: Comprender (R1)>>", text)

    def test_lg_list_covers_all_configured_languages_even_if_only_one_is_checked(self):
        self.run_tool("check-translations.py", "--languages", "ES", "--lg-list")

        text = (self.ai / "learning-objectives.adoc").read_text(encoding="utf-8")
        self.assertIn("// tag::ES[]", text)
        self.assertIn("// tag::PT[]", text)

    def test_warns_when_the_learning_goal_list_is_outdated(self):
        self.run_tool("check-translations.py", "--languages", "ES", "--lg-list")
        self.translate_es()

        result = self.run_tool("check-translations.py", "--languages", "ES")

        self.assertIn("learning-objectives.adoc is outdated", result.stdout)

    def test_json_contains_one_entry_per_block_and_language(self):
        out = self.root / "state.json"

        self.run_tool("check-translations.py", "--languages", "ES,PT", "--json", str(out))

        entries = json.loads(out.read_text(encoding="utf-8"))
        self.assertEqual([("ES", "missing"), ("PT", "missing")], [(e["lang"], e["state"]) for e in entries])

    def test_de_blocks_with_en_hash_are_checked_in_docs(self):
        en = tl.en_hash("[[LG-01-01]]\n==== LG 01-01: Understand (R1)\n\nEnglish.")
        self.write(self.docs / "01-basics" / "LG-01-01.adoc",
                   SOURCE.replace("// tag::DE[]\n", f"// tag::DE[]\n// en-hash: {en}\n"))

        result = self.run_tool("check-translations.py", "--languages", "DE")

        self.assertIn("DE: 1 blocks: 1 current", result.stdout)


class MistypedTagCliTest(CliTest):

    def setUp(self):
        super().setUp()
        self.run_tool("sync-ai-sources.py")
        self.translate_es()
        self.path = self.ai / "01-basics" / "LG-01-01.adoc"
        self.broken = self.path.read_text(encoding="utf-8").replace("// end::ES[]", "// end:ES[]")
        self.path.write_text(self.broken, encoding="utf-8")

    def test_sync_fails_names_the_line_and_keeps_the_file(self):
        result = self.run_tool("sync-ai-sources.py")

        line = self.broken.splitlines().index("// tag::ES[]") + 1
        self.assertEqual(1, result.returncode, result.stdout + result.stderr)
        self.assertIn(f"ERROR docs-ai/01-basics/LG-01-01.adoc:{line}", result.stdout)
        self.assertEqual(self.broken, self.path.read_text(encoding="utf-8"))

    def test_check_translations_names_the_line_and_strict_fails(self):
        result = self.run_tool("check-translations.py", "--languages", "ES", "--strict")

        line = self.broken.splitlines().index("// tag::ES[]") + 1
        self.assertEqual(1, result.returncode, result.stdout + result.stderr)
        self.assertIn(f"ERROR docs-ai/01-basics/LG-01-01.adoc:{line}", result.stdout)

    def test_check_translations_lists_a_block_with_an_invalid_marker(self):
        self.path.write_text(self.broken.replace("// end:ES[]", "// end::ES[]").replace("reviewed: no", "Reviewed: ana"),
                             encoding="utf-8")

        result = self.run_tool("check-translations.py", "--languages", "ES", "--list", "--strict")

        self.assertEqual(1, result.returncode, result.stdout + result.stderr)
        self.assertIn("1 invalid-marker", result.stdout)
        self.assertRegex(result.stdout, r"ES invalid-marker\s+docs-ai/01-basics/LG-01-01.adoc:\d+")


if __name__ == "__main__":
    unittest.main()
