"""Tests for translating the docs-ai tree: which blocks, written how."""
import sys
import tempfile
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))
import translation_lib as tl  # noqa: E402
import translation_engine as te  # noqa: E402

EN_LINES = ["[[LG-01-01]]", "==== LG 01-01: Understand Definitions (R1)", "", "A building block."]
EN_HASH = tl.en_hash("\n".join(EN_LINES))
FILE = "01-basics/LG-01-01.adoc"


def ai_file(*blocks, en_lines=EN_LINES):
    lines = [tl.SYNC_NOTE.format(rel=FILE), "", "// tag::EN[]"] + en_lines + ["// end::EN[]"]
    for block in blocks:
        lines += [""] + block
    return "\n".join(lines + ["", "===== {references}", "<<bass>>"]) + "\n"


def block(lang, marker, *text):
    return [f"// tag::{lang}[]"] + ([marker] if marker else []) + list(text) + [f"// end::{lang}[]"]


class FakeTranslator:
    def __init__(self, prefix="ES:", fail_on=None):
        self.prefix, self.fail_on, self.sent = prefix, fail_on, []

    def translate(self, texts, context):
        self.sent += texts
        if self.fail_on and any(self.fail_on in t for t in texts):
            return ["<b>broken</b>" for _ in texts]
        return [self.prefix + t for t in texts]


class PlanTest(unittest.TestCase):

    def plan(self, state, reviewed="no", marker_vocab="v1", deviates=False):
        return te.plan(state, reviewed, marker_vocab, "v1", lambda: deviates)

    def test_missing_block_is_translated(self):
        self.assertEqual("translate", self.plan("missing", reviewed=None, marker_vocab=None))

    def test_stale_block_is_translated_again(self):
        self.assertEqual("translate", self.plan("stale"))

    def test_stale_reviewed_block_gets_a_proposal(self):
        self.assertEqual("propose", self.plan("stale-reviewed", reviewed="ana, 2027-01-10"))

    def test_current_block_is_kept(self):
        self.assertEqual("keep", self.plan("current"))

    def test_current_reviewed_block_is_kept_even_if_the_vocabulary_changed(self):
        self.assertEqual("keep", self.plan("current", reviewed="ana, 2027-01-10", marker_vocab="v0", deviates=True))

    def test_older_vocabulary_but_terms_agree_updates_only_the_marker(self):
        self.assertEqual("update-marker", self.plan("current", marker_vocab="v0", deviates=False))

    def test_older_vocabulary_and_terms_deviate_is_translated_again(self):
        self.assertEqual("translate", self.plan("current", marker_vocab="v0", deviates=True))

    def test_block_without_marker_is_left_alone(self):
        self.assertEqual("keep", self.plan("no-marker", reviewed=None, marker_vocab=None))

    def test_current_block_is_translated_again_on_request(self):
        self.assertEqual("translate", te.plan("current", "no", "v1", "v1", lambda: False, again=True))

    def test_reviewed_block_is_kept_also_on_request(self):
        self.assertEqual("keep", te.plan("current", "ana, 2027-01-10", "v1", "v1", lambda: False, again=True))

    def test_block_corrected_by_hand_is_kept_when_the_vocabulary_changed(self):
        self.assertEqual("keep", te.plan("current", "no", "v0", "v1", lambda: True, edited=True))

    def test_block_corrected_by_hand_is_kept_also_on_request(self):
        self.assertEqual("keep", te.plan("current", "no", "v1", "v1", lambda: False, again=True, edited=True))

    def test_block_corrected_by_hand_is_translated_again_when_the_english_text_changed(self):
        self.assertEqual("translate", te.plan("stale", "no", "v1", "v1", lambda: False, edited=True))

    def test_block_without_marker_is_kept_also_on_request(self):
        self.assertEqual("keep", te.plan("no-marker", None, None, "v1", lambda: False, again=True))


class TranslateTreeTest(unittest.TestCase):

    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.addCleanup(self.tmp.cleanup)
        self.ai = Path(self.tmp.name) / "docs-ai"
        self.translator = FakeTranslator()
        self.es = te.Language("ES", vocabulary={"LG": "OA"}, glossary={"building block": "bloque estructural"},
                              fingerprint="v1", translator=self.translator)

    def write(self, text, rel=FILE):
        path = self.ai / rel
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_text(text, encoding="utf-8")

    def read(self, rel=FILE):
        return (self.ai / rel).read_text(encoding="utf-8")

    def run_tree(self, **options):
        return te.translate_tree(self.ai, [self.es], **options)

    def test_missing_block_is_written_after_the_english_block_with_its_marker(self):
        self.write(ai_file())

        report = self.run_tree()

        expected = ai_file(block("ES", f"// translation: ai | en-hash: {EN_HASH} | vocab: v1 | reviewed: no",
                                 "[[LG-01-01]]", "==== OA 01-01: ES:Understand Definitions (R1)", "",
                                 "ES:A building block."))
        self.assertEqual(expected, self.read())
        self.assertEqual([(FILE, "ES")], report.translated)

    def test_written_block_is_current(self):
        self.write(ai_file())

        self.run_tree()

        self.assertEqual(["current"], [s["state"] for s in tl.translation_states(self.ai, ["ES"])])

    def test_languages_are_written_in_alphabetical_order(self):
        self.write(ai_file(block("PT", None, "Texto.")))

        self.run_tree()

        text = self.read()
        self.assertLess(text.index("tag::ES[]"), text.index("tag::PT[]"))
        self.assertIn("Texto.", text)

    def test_current_block_is_not_sent_again(self):
        self.write(ai_file())
        self.run_tree()
        before, self.translator.sent = self.read(), []

        report = self.run_tree()

        self.assertEqual([], self.translator.sent)
        self.assertEqual(before, self.read())
        self.assertEqual([], report.translated)

    def test_stale_block_is_replaced(self):
        self.write(ai_file(block("ES", tl.format_marker("00000000", "v1"), "Texto antiguo.")))

        self.run_tree()

        text = self.read()
        self.assertNotIn("Texto antiguo.", text)
        self.assertIn(f"en-hash: {EN_HASH}", text)
        self.assertEqual(1, text.count("tag::ES[]"))

    def test_reviewed_block_is_kept_and_gets_a_proposal_as_comment(self):
        marker = tl.format_marker("00000000", "v1", reviewed="ana, 2027-01-10")
        self.write(ai_file(block("ES", marker, "Texto revisado.")))

        report = self.run_tree()

        lines = self.read().splitlines()
        start = lines.index("// tag::ES[]")
        self.assertEqual([marker, "Texto revisado.", "", "////"], lines[start + 1:start + 5])
        self.assertIn(tl.format_marker(EN_HASH, "v1"), lines)
        self.assertIn("ES:A building block.", lines)
        self.assertEqual("////", lines[lines.index("// end::ES[]") - 1])
        self.assertEqual([(FILE, "ES")], report.proposed)
        self.assertEqual(["stale-reviewed"], [s["state"] for s in tl.translation_states(self.ai, ["ES"])])

    def test_proposal_is_not_requested_twice_for_the_same_english_text(self):
        self.write(ai_file(block("ES", tl.format_marker("00000000", "v1", reviewed="ana, 2027-01-10"), "Texto.")))
        self.run_tree()
        before, self.translator.sent = self.read(), []

        self.run_tree()

        self.assertEqual([], self.translator.sent)
        self.assertEqual(before, self.read())

    def test_proposal_is_replaced_when_the_english_text_changes_again(self):
        self.write(ai_file(block("ES", tl.format_marker("00000000", "v1", reviewed="ana, 2027-01-10"), "Texto.")))
        self.run_tree()
        self.write(self.read().replace("A building block.", "Two building blocks."))

        self.run_tree()

        text = self.read()
        self.assertEqual(1, text.count(te.PROPOSAL_TITLE))
        self.assertIn("ES:Two building blocks.", text)
        self.assertNotIn("ES:A building block.", text)
        self.assertIn("Texto.", text)

    def test_older_vocabulary_with_agreeing_terms_only_updates_the_marker(self):
        self.write(ai_file(block("ES", tl.format_marker(EN_HASH, "v0"), "Un bloque estructural.")))

        report = self.run_tree()

        self.assertEqual([], self.translator.sent)
        self.assertIn(tl.format_marker(EN_HASH, "v1"), self.read())
        self.assertIn("Un bloque estructural.", self.read())
        self.assertEqual([(FILE, "ES")], report.remarked)

    def test_older_vocabulary_with_deviating_term_is_translated_again(self):
        self.write(ai_file(block("ES", tl.format_marker(EN_HASH, "v0"), "Un componente básico.")))

        report = self.run_tree()

        self.assertNotIn("Un componente básico.", self.read())
        self.assertEqual([(FILE, "ES")], report.translated)

    def test_block_corrected_by_hand_survives_a_change_of_the_vocabulary(self):
        text = ai_file(block("ES", tl.format_marker(EN_HASH, "v0", translation=tl.EDITED), "Un componente básico."))
        self.write(text)

        report = self.run_tree()

        self.assertEqual([], self.translator.sent)
        self.assertEqual(text, self.read())
        self.assertEqual(([], []), (report.translated, report.remarked))

    def test_block_corrected_by_hand_is_replaced_and_reported_when_the_english_text_changed(self):
        self.write(ai_file(block("ES", tl.format_marker("00000000", "v1", translation=tl.EDITED), "Un componente.")))

        report = self.run_tree()

        self.assertIn(tl.format_marker(EN_HASH, "v1"), self.read())
        self.assertNotIn("Un componente.", self.read())
        self.assertEqual([(FILE, "ES")], report.translated)
        self.assertEqual([(FILE, "ES")], report.corrections_replaced)

    def test_replaced_translation_without_corrections_is_not_reported_as_such(self):
        self.write(ai_file(block("ES", tl.format_marker("00000000", "v1"), "Un componente.")))

        report = self.run_tree()

        self.assertEqual([], report.corrections_replaced)

    def whole_heading_from_the_vocabulary(self, entry):
        en = ["=== Purpose", "", "A building block."]
        self.es.vocabulary = {"LG": "OA", "purpose": entry}
        self.write(ai_file(block("ES", tl.format_marker(tl.en_hash("\n".join(en)), "v0"),
                                 "=== Propósito", "", "Un bloque estructural."), en_lines=en))
        return self.run_tree()

    def test_changed_vocabulary_entry_that_is_a_whole_heading_reaches_the_block(self):
        report = self.whole_heading_from_the_vocabulary("finalidad")

        self.assertIn("=== Finalidad", self.read())
        self.assertNotIn("Propósito", self.read())
        self.assertEqual([(FILE, "ES")], report.translated)

    def test_unchanged_whole_heading_from_the_vocabulary_only_updates_the_marker(self):
        report = self.whole_heading_from_the_vocabulary("propósito")

        self.assertEqual([], self.translator.sent)
        self.assertIn("=== Propósito", self.read())
        self.assertEqual([(FILE, "ES")], report.remarked)

    def test_dry_run_writes_nothing_and_counts_the_characters(self):
        self.write(ai_file())
        before = self.read()

        report = self.run_tree(dry_run=True)

        self.assertEqual(before, self.read())
        self.assertEqual([], self.translator.sent)
        self.assertEqual([(FILE, "ES")], report.translated)
        self.assertEqual(len("Understand Definitions") + len("A building block."), report.characters)

    def test_failed_block_is_reported_and_other_blocks_are_still_written(self):
        self.write(ai_file())
        self.write(ai_file(en_lines=["Bad text."]), "01-basics/LG-01-02.adoc")
        self.translator.fail_on = "Bad text."

        report = self.run_tree()

        self.assertIn("ES:A building block.", self.read())
        self.assertNotIn("tag::ES[]", self.read("01-basics/LG-01-02.adoc"))
        self.assertEqual(["01-basics/LG-01-02.adoc"], [f[0] for f in report.failed])

    def test_api_failure_stops_the_run_and_keeps_what_was_translated(self):
        self.write(ai_file())
        self.write(ai_file(en_lines=["Second file."]), "02-requirements/LG-02-01.adoc")
        self.write(ai_file(en_lines=["Third file."]), "03-design/LG-03-01.adoc")

        class QuotaExceeded(FakeTranslator):
            def translate(self, texts, context):
                if "Second file." in texts:
                    raise RuntimeError("quota exceeded")
                return super().translate(texts, context)
        self.es.translator = QuotaExceeded()

        report = self.run_tree()

        self.assertIn("ES:A building block.", self.read())
        self.assertEqual([(FILE, "ES")], report.translated)
        self.assertEqual("quota exceeded", report.stopped)
        self.assertNotIn("Third file.", self.es.translator.sent)

    def test_current_block_is_sent_again_on_request(self):
        self.write(ai_file())
        self.run_tree()
        self.translator.sent = []

        report = self.run_tree(again=True)

        self.assertEqual([(FILE, "ES")], report.translated)
        self.assertTrue(self.translator.sent)

    def test_only_selected_files_are_translated(self):
        self.write(ai_file())
        self.write(ai_file(), "02-requirements/LG-02-01.adoc")

        self.run_tree(only=["02-requirements"])

        self.assertNotIn("tag::ES[]", self.read())
        self.assertIn("tag::ES[]", self.read("02-requirements/LG-02-01.adoc"))

    def test_limit_leaves_the_blocks_after_it_untouched(self):
        self.write(ai_file())
        self.write(ai_file(en_lines=["Second file."]), "02-requirements/LG-02-01.adoc")
        second = self.read("02-requirements/LG-02-01.adoc")

        self.run_tree(limit=1)

        self.assertIn("ES:A building block.", self.read())
        self.assertEqual(second, self.read("02-requirements/LG-02-01.adoc"))
        self.assertNotIn("Second file.", self.translator.sent)

    def test_limit_stops_after_that_many_blocks(self):
        self.write(ai_file())
        self.write(ai_file(), "02-requirements/LG-02-01.adoc")

        report = self.run_tree(limit=1)

        self.assertEqual(1, len(report.translated))

    def test_file_written_by_the_tool_is_what_the_sync_would_write(self):
        self.write(ai_file())
        self.run_tree()
        source = "\n".join(["// tag::EN[]"] + EN_LINES + ["// end::EN[]", "", "===== {references}", "<<bass>>"]) + "\n"

        synced, _ = tl.sync_text(source, self.read(), FILE)

        self.assertEqual(self.read(), synced)

    def test_block_with_an_invalid_marker_is_reported_and_never_changed(self):
        text = ai_file(block("ES", "// translation: ai | en-hash: 00000000 | vocab: v1 | Reviewed: ana, 2027-01-10",
                             "Texto revisado por Ana."))
        self.write(text)

        report = self.run_tree()

        self.assertEqual(text, self.read())
        self.assertEqual([], self.translator.sent)
        self.assertEqual([(FILE, "ES")], [(rel, lang) for rel, lang, _ in report.invalid])
        self.assertEqual([], report.translated)

    def test_block_with_an_empty_review_is_reported_and_never_changed(self):
        text = ai_file(block("ES", "// translation: ai | en-hash: 00000000 | vocab: v1 | reviewed:", "Texto."))
        self.write(text)

        report = self.run_tree()

        self.assertEqual(text, self.read())
        self.assertEqual(1, len(report.invalid))


if __name__ == "__main__":
    unittest.main()
