"""Tests for the docs/ -> docs-ai/ sync (translation_lib.sync_text, sync_tree).

Run: python3 -m unittest discover -s documentation/translation/tools/tests
"""
import sys
import tempfile
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))
import translation_lib as tl  # noqa: E402


def adoc(*lines):
    return "\n".join(lines) + "\n"


SOURCE = adoc(
    "",
    "// tag::DE[]",
    "[[LG-01-01]]",
    "==== LZ 01-01: Definitionen verstehen (R1)",
    "",
    "Deutscher Text.",
    "// end::DE[]",
    "",
    "// tag::EN[]",
    "[[LG-01-01]]",
    "==== LG 01-01: Understand Definitions (R1)",
    "",
    "English text.",
    "// end::EN[]",
    "",
    "===== {references}",
    "<<bass>>",
)

ES_BLOCK = [
    "// tag::ES[]",
    "// translation: ai | en-hash: 11111111 | vocab: 2025-12 | reviewed: no",
    "[[LG-01-01]]",
    "==== OA 01-01: Comprender las definiciones (R1)",
    "",
    "Texto en español.",
    "// end::ES[]",
]


def with_translation(synced_text, block_lines, after_en_index=0):
    """Insert a translation block after the n-th EN block of a synced file."""
    lines = synced_text.splitlines()
    ends = [i for i, l in enumerate(lines) if l.strip() == "// end::EN[]"]
    at = ends[after_en_index] + 1
    return "\n".join(lines[:at] + [""] + block_lines + lines[at:]) + "\n"


class SyncTextTest(unittest.TestCase):

    def test_first_sync_keeps_en_and_untagged_lines_and_drops_de(self):
        text, dropped = tl.sync_text(SOURCE, None, "01-basics/LG-01-01.adoc")

        self.assertIn("==== LG 01-01: Understand Definitions (R1)", text)
        self.assertIn("===== {references}\n<<bass>>", text)
        self.assertNotIn("Deutscher Text", text)
        self.assertNotIn("tag::DE", text)
        self.assertEqual([], dropped)

    def test_synced_file_names_its_source_in_the_first_line(self):
        text, _ = tl.sync_text(SOURCE, None, "01-basics/LG-01-01.adoc")

        first = text.splitlines()[0]
        self.assertTrue(first.startswith("//"), first)
        self.assertIn("docs/01-basics/LG-01-01.adoc", first)

    def test_removed_de_block_leaves_no_double_blank_lines(self):
        text, _ = tl.sync_text(SOURCE, None, "01-basics/LG-01-01.adoc")

        self.assertNotIn("\n\n\n", text)

    def test_sync_is_idempotent(self):
        once, _ = tl.sync_text(SOURCE, None, "x.adoc")
        twice, _ = tl.sync_text(SOURCE, once, "x.adoc")

        self.assertEqual(once, twice)

    def test_existing_translation_stays_directly_after_its_en_block(self):
        synced, _ = tl.sync_text(SOURCE, None, "x.adoc")
        translated = with_translation(synced, ES_BLOCK)

        text, dropped = tl.sync_text(SOURCE, translated, "x.adoc")

        self.assertEqual(translated, text)
        self.assertEqual([], dropped)

    def test_changed_en_text_is_copied_and_translation_keeps_its_old_marker(self):
        synced, _ = tl.sync_text(SOURCE, None, "x.adoc")
        translated = with_translation(synced, ES_BLOCK)
        changed_source = SOURCE.replace("English text.", "Changed English text.")

        text, _ = tl.sync_text(changed_source, translated, "x.adoc")

        self.assertIn("Changed English text.", text)
        self.assertNotIn("\nEnglish text.", text)
        self.assertIn("en-hash: 11111111", text)
        self.assertIn("Texto en español.", text)

    def test_translations_are_ordered_by_language_code(self):
        synced, _ = tl.sync_text(SOURCE, None, "x.adoc")
        pt_block = ["// tag::PT[]", "Texto em português.", "// end::PT[]"]
        translated = with_translation(with_translation(synced, ES_BLOCK), pt_block)  # PT before ES

        text, _ = tl.sync_text(SOURCE, translated, "x.adoc")

        self.assertLess(text.index("tag::ES[]"), text.index("tag::PT[]"))

    def test_translation_follows_its_en_block_when_a_block_is_inserted_before_it(self):
        two_blocks = adoc(
            "// tag::EN[]", "First.", "// end::EN[]", "",
            "// tag::EN[]", "Second.", "// end::EN[]",
        )
        synced, _ = tl.sync_text(two_blocks, None, "x.adoc")
        translated = with_translation(synced, ["// tag::ES[]", "Segundo.", "// end::ES[]"], after_en_index=1)
        three_blocks = adoc(
            "// tag::EN[]", "First.", "// end::EN[]", "",
            "// tag::EN[]", "Brand new.", "// end::EN[]", "",
            "// tag::EN[]", "Second.", "// end::EN[]",
        )

        text, dropped = tl.sync_text(three_blocks, translated, "x.adoc")

        lines = text.splitlines()
        second_en_end = lines.index("Second.") + 1
        self.assertEqual("// end::EN[]", lines[second_en_end])
        self.assertEqual(["", "// tag::ES[]", "Segundo.", "// end::ES[]"], lines[second_en_end + 1:second_en_end + 5])
        self.assertEqual(1, text.count("tag::ES[]"))
        self.assertEqual([], dropped)

    def test_translation_of_a_removed_en_block_is_reported_as_dropped(self):
        two_blocks = adoc(
            "// tag::EN[]", "First.", "// end::EN[]", "",
            "// tag::EN[]", "Second.", "// end::EN[]",
        )
        synced, _ = tl.sync_text(two_blocks, None, "x.adoc")
        reviewed = [
            "// tag::ES[]",
            "// translation: ai | en-hash: 22222222 | vocab: 2025-12 | reviewed: ana, 2027-01-10",
            "Segundo.",
            "// end::ES[]",
        ]
        translated = with_translation(synced, reviewed, after_en_index=1)
        one_block = adoc("// tag::EN[]", "First.", "// end::EN[]")

        text, dropped = tl.sync_text(one_block, translated, "x.adoc")

        self.assertNotIn("Segundo.", text)
        self.assertEqual(1, len(dropped))
        self.assertEqual("ES", dropped[0]["lang"])
        self.assertEqual("ana, 2027-01-10", dropped[0]["reviewed"])


class SyncTreeTest(unittest.TestCase):

    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.addCleanup(self.tmp.cleanup)
        root = Path(self.tmp.name)
        self.docs, self.ai = root / "docs", root / "docs-ai"
        self.write(self.docs / "01-basics" / "LG-01-01.adoc", SOURCE)
        self.write(self.docs / "01-basics" / "00-basic-concepts.adoc",
                   adoc("=== {learning_goals}", "", "include::./LG-01-01.adoc[{include_configuration}]"))
        self.write(self.docs / "config" / "setup.adoc", ":doctype: book\n")
        self.write(self.docs / "curriculum-foundation.adoc",
                   adoc("include::config/setup.adoc[]", "", "include::01-basics/00-basic-concepts.adoc[]"))
        self.write(self.docs / "learning-objectives.adoc", "// generated\n")
        self.write(self.docs / "index.adoc", "= Index\n")
        # docs-ai has its own, hand-maintained main document
        self.write(self.ai / "curriculum-foundation.adoc",
                   adoc("include::config/setup.adoc[]", "", "include::01-basics/00-basic-concepts.adoc[]"))

    @staticmethod
    def write(path, text):
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_text(text, encoding="utf-8")

    def ai_files(self):
        return sorted(p.relative_to(self.ai).as_posix() for p in self.ai.rglob("*.adoc"))

    def test_mirrors_content_files_but_not_configuration_or_generated_files(self):
        report = tl.sync_tree(self.docs, self.ai)

        self.assertEqual(["01-basics/00-basic-concepts.adoc", "01-basics/LG-01-01.adoc"], sorted(report.created))
        self.assertEqual(
            ["01-basics/00-basic-concepts.adoc", "01-basics/LG-01-01.adoc", "curriculum-foundation.adoc"],
            self.ai_files())

    def test_second_run_changes_nothing(self):
        tl.sync_tree(self.docs, self.ai)

        report = tl.sync_tree(self.docs, self.ai)

        self.assertEqual([], report.created)
        self.assertEqual([], report.updated)
        self.assertTrue(report.in_sync)

    def test_check_mode_reports_changes_without_writing(self):
        tl.sync_tree(self.docs, self.ai)
        self.write(self.docs / "01-basics" / "LG-01-01.adoc", SOURCE.replace("English text.", "New text."))
        before = (self.ai / "01-basics" / "LG-01-01.adoc").read_text(encoding="utf-8")

        report = tl.sync_tree(self.docs, self.ai, write=False)

        self.assertEqual(["01-basics/LG-01-01.adoc"], report.updated)
        self.assertFalse(report.in_sync)
        self.assertEqual(before, (self.ai / "01-basics" / "LG-01-01.adoc").read_text(encoding="utf-8"))

    def test_file_without_source_is_reported_and_kept(self):
        tl.sync_tree(self.docs, self.ai)
        self.write(self.ai / "01-basics" / "LG-01-99.adoc", "// tag::ES[]\nTexto.\n// end::ES[]\n")

        report = tl.sync_tree(self.docs, self.ai)

        self.assertEqual(["01-basics/LG-01-99.adoc"], report.orphans)
        self.assertFalse(report.in_sync)
        self.assertTrue((self.ai / "01-basics" / "LG-01-99.adoc").exists())

    def test_prune_deletes_files_without_source(self):
        tl.sync_tree(self.docs, self.ai)
        self.write(self.ai / "01-basics" / "LG-01-99.adoc", "// tag::ES[]\nTexto.\n// end::ES[]\n")

        tl.sync_tree(self.docs, self.ai, prune=True)

        self.assertFalse((self.ai / "01-basics" / "LG-01-99.adoc").exists())

    def reviewed_translation_of_a_block_that_disappears(self):
        two_blocks = adoc("// tag::EN[]", "First.", "// end::EN[]", "", "// tag::EN[]", "Second.", "// end::EN[]")
        self.write(self.docs / "01-basics" / "LG-01-01.adoc", two_blocks)
        tl.sync_tree(self.docs, self.ai)
        target = self.ai / "01-basics" / "LG-01-01.adoc"
        reviewed = ["// tag::ES[]",
                    "// translation: ai | en-hash: 22222222 | vocab: 2025-12 | reviewed: ana, 2027-01-10",
                    "Segundo.", "// end::ES[]"]
        self.write(target, with_translation(target.read_text(encoding="utf-8"), reviewed, after_en_index=1))
        self.write(self.docs / "01-basics" / "LG-01-01.adoc", adoc("// tag::EN[]", "First.", "// end::EN[]"))
        return target

    def test_file_is_not_rewritten_when_a_reviewed_translation_would_be_dropped(self):
        target = self.reviewed_translation_of_a_block_that_disappears()

        report = tl.sync_tree(self.docs, self.ai)

        self.assertIn("Segundo.", target.read_text(encoding="utf-8"))
        self.assertEqual(["01-basics/LG-01-01.adoc"], report.blocked)
        self.assertFalse(report.in_sync)

    def test_prune_drops_a_reviewed_translation_whose_en_block_is_gone(self):
        target = self.reviewed_translation_of_a_block_that_disappears()

        report = tl.sync_tree(self.docs, self.ai, prune=True)

        self.assertNotIn("Segundo.", target.read_text(encoding="utf-8"))
        self.assertEqual([], report.blocked)

    def test_hand_maintained_files_of_docs_ai_are_never_touched(self):
        own = {
            "README.adoc": "= About\n",
            "curriculum-foundation.adoc": "include::01-basics/00-basic-concepts.adoc[]\n",
            "config/setup.adoc": ":x: y\n",
            "config/i18n-definitions.adoc": "// tag::ES[]\n// end::ES[]\n",
            "00-preamble/00-ai-translation-notice.adoc": "notice\n",
            "learning-objectives.adoc": "// generated\n",
        }
        for rel, text in own.items():
            self.write(self.ai / rel, text)

        report = tl.sync_tree(self.docs, self.ai, prune=True)

        self.assertEqual([], report.orphans)
        for rel, text in own.items():
            self.assertEqual(text, (self.ai / rel).read_text(encoding="utf-8"), rel)

    def test_reports_content_include_missing_from_the_docs_ai_main_document(self):
        self.write(self.ai / "curriculum-foundation.adoc", "include::config/setup.adoc[]\n")

        report = tl.sync_tree(self.docs, self.ai)

        self.assertEqual(["01-basics/00-basic-concepts.adoc"], report.missing_includes)
        self.assertFalse(report.in_sync)

    def test_no_missing_include_when_main_documents_agree(self):
        report = tl.sync_tree(self.docs, self.ai)

        self.assertEqual([], report.missing_includes)


REVIEWED_ES = [
    "// tag::ES[]",
    "// translation: ai | en-hash: 11111111 | vocab: 2025-12 | reviewed: ana, 2027-01-10",
    "Español revisado por Ana.",
    "// end::ES[]",
]
# what a reviewer may type in the web editor instead of the two tag lines of REVIEWED_ES
MISTYPED = {
    "end tag with one colon": (REVIEWED_ES[0], "// end:ES[]"),
    "end tag missing": (REVIEWED_ES[0], ""),
    "lower-case language": ("// tag::es[]", "// end::es[]"),
    "blank before the brackets": ("// tag::ES []", "// end::ES []"),
    "language with region": ("// tag::PT-BR[]", "// end::PT-BR[]"),
    "text after the start tag": ("// tag::ES[] // reviewed", REVIEWED_ES[3]),
    "text after the end tag": (REVIEWED_ES[0], "// end::ES[] ok"),
    "tag lines deleted": ("", ""),
}


def mistyped(synced_text, start, end):
    return with_translation(synced_text, [start] + REVIEWED_ES[1:3] + [end])


class MalformedTagsTest(unittest.TestCase):

    def setUp(self):
        self.synced, _ = tl.sync_text(SOURCE, None, "01-basics/LG-01-01.adoc")

    def test_well_formed_file_has_no_malformed_tags(self):
        self.assertEqual([], tl.malformed_tags(with_translation(self.synced, REVIEWED_ES).splitlines()))

    def test_mistyped_tag_lines_are_found(self):
        for name, (start, end) in MISTYPED.items():
            with self.subTest(name):
                self.assertNotEqual([], tl.malformed_tags(mistyped(self.synced, start, end).splitlines()))

    def test_finding_names_the_line(self):
        lines = mistyped(self.synced, REVIEWED_ES[0], "// end:ES[]").splitlines()

        self.assertEqual((lines.index("// tag::ES[]") + 1, "// tag::ES[]"), tl.malformed_tags(lines)[0])

    def test_tag_inside_a_language_block_is_malformed(self):
        nested = with_translation(self.synced, REVIEWED_ES[:3] + ["// tag::PT[]", "Texto.", "// end::PT[]", "// end::ES[]"])

        self.assertEqual(["// tag::PT[]", "// end::PT[]"], [line for _, line in tl.malformed_tags(nested.splitlines())])


class SyncKeepsWhatItDoesNotUnderstandTest(unittest.TestCase):

    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.addCleanup(self.tmp.cleanup)
        self.docs, self.ai = Path(self.tmp.name) / "docs", Path(self.tmp.name) / "docs-ai"
        self.rel = "01-basics/LG-01-01.adoc"
        for path, text in ((self.docs / self.rel, SOURCE),
                           (self.docs / "curriculum-foundation.adoc", f"include::{self.rel}[]\n"),
                           (self.ai / "curriculum-foundation.adoc", f"include::{self.rel}[]\n")):
            path.parent.mkdir(parents=True, exist_ok=True)
            path.write_text(text, encoding="utf-8")
        tl.sync_tree(self.docs, self.ai)
        self.target = self.ai / self.rel

    def test_file_with_mistyped_tag_lines_is_not_rewritten(self):
        synced = self.target.read_text(encoding="utf-8")
        for name, (start, end) in MISTYPED.items():
            for prune in (False, True):
                with self.subTest(name, prune=prune):
                    broken = mistyped(synced, start, end)
                    self.target.write_text(broken, encoding="utf-8")

                    report = tl.sync_tree(self.docs, self.ai, prune=prune)

                    self.assertEqual(broken, self.target.read_text(encoding="utf-8"))
                    self.assertEqual([self.rel], sorted({rel for rel, _, _ in report.malformed}))
                    self.assertEqual([], report.updated)
                    self.assertFalse(report.in_sync)

    def en_block_disappears_below(self, block):
        two_blocks = adoc("// tag::EN[]", "First.", "// end::EN[]", "", "// tag::EN[]", "Second.", "// end::EN[]")
        (self.docs / self.rel).write_text(two_blocks, encoding="utf-8")
        tl.sync_tree(self.docs, self.ai)
        self.target.write_text(with_translation(self.target.read_text(encoding="utf-8"), block, after_en_index=1),
                               encoding="utf-8")
        (self.docs / self.rel).write_text(adoc("// tag::EN[]", "First.", "// end::EN[]"), encoding="utf-8")

    def test_file_is_not_rewritten_when_a_translation_without_marker_would_be_dropped(self):
        self.en_block_disappears_below(["// tag::ES[]", "Texto escrito por una persona.", "// end::ES[]"])

        report = tl.sync_tree(self.docs, self.ai)

        self.assertIn("Texto escrito por una persona.", self.target.read_text(encoding="utf-8"))
        self.assertEqual([self.rel], report.blocked)

    def test_file_is_not_rewritten_when_a_translation_with_an_invalid_marker_would_be_dropped(self):
        self.en_block_disappears_below([
            "// tag::ES[]", "// translation: ai | en-hash: 22222222 | vocab: 2025-12 | Reviewed: ana, 2027-01-10",
            "Segundo.", "// end::ES[]"])

        report = tl.sync_tree(self.docs, self.ai)

        self.assertIn("Segundo.", self.target.read_text(encoding="utf-8"))
        self.assertEqual([self.rel], report.blocked)

    def test_unreviewed_ai_translation_is_still_dropped_with_its_en_block(self):
        self.en_block_disappears_below([
            "// tag::ES[]", "// translation: ai | en-hash: 22222222 | vocab: 2025-12 | reviewed: no",
            "Segundo.", "// end::ES[]"])

        report = tl.sync_tree(self.docs, self.ai)

        self.assertNotIn("Segundo.", self.target.read_text(encoding="utf-8"))
        self.assertEqual([], report.blocked)


if __name__ == "__main__":
    unittest.main()
