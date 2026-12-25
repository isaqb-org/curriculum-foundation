"""Tests for the translation states and the learning goal list of docs-ai/."""
import sys
import tempfile
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))
import translation_lib as tl  # noqa: E402

EN_LINES = ["[[LG-01-01]]", "==== LG 01-01: Understand Definitions (R1)", "", "English text."]
EN_HASH = tl.en_hash("\n".join(EN_LINES))


def ai_file(*translation_blocks):
    lines = ["// Synced from docs/x.adoc", "", "// tag::EN[]"] + EN_LINES + ["// end::EN[]"]
    for block in translation_blocks:
        lines += [""] + block
    return "\n".join(lines) + "\n"


def es_block(marker=None, heading="==== OA 01-01: Comprender las definiciones (R1)"):
    return ["// tag::ES[]"] + ([marker] if marker else []) + ["[[LG-01-01]]", heading, "", "Texto.", "// end::ES[]"]


class TreeTest(unittest.TestCase):

    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.addCleanup(self.tmp.cleanup)
        self.ai = Path(self.tmp.name) / "docs-ai"

    def write(self, rel, text):
        path = self.ai / rel
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_text(text, encoding="utf-8")

    def state(self, text, lang="ES"):
        self.write("01-basics/LG-01-01.adoc", text)
        states = tl.translation_states(self.ai, [lang])
        self.assertEqual(1, len(states))
        return states[0]


class TranslationStatesTest(TreeTest):

    def test_en_block_without_translation_is_missing(self):
        state = self.state(ai_file())

        self.assertEqual("missing", state["state"])
        self.assertEqual("01-basics/LG-01-01.adoc", state["file"])
        self.assertEqual(EN_HASH, state["en_hash"])

    def test_marker_with_the_hash_of_the_en_block_is_current(self):
        marker = tl.format_marker(EN_HASH, "2025-12")

        self.assertEqual("current", self.state(ai_file(es_block(marker)))["state"])

    def test_marker_with_another_hash_is_stale(self):
        marker = tl.format_marker("00000000", "2025-12")

        self.assertEqual("stale", self.state(ai_file(es_block(marker)))["state"])

    def test_stale_block_that_was_reviewed_is_stale_reviewed(self):
        marker = tl.format_marker("00000000", "2025-12", reviewed="ana, 2027-01-10")

        state = self.state(ai_file(es_block(marker)))

        self.assertEqual("stale-reviewed", state["state"])
        self.assertEqual("ana, 2027-01-10", state["reviewed"])

    def test_block_without_marker_is_reported(self):
        self.assertEqual("no-marker", self.state(ai_file(es_block()))["state"])

    def test_each_language_has_its_own_state(self):
        self.write("01-basics/LG-01-01.adoc", ai_file(es_block(tl.format_marker(EN_HASH, "2025-12"))))

        states = {s["lang"]: s["state"] for s in tl.translation_states(self.ai, ["ES", "PT"])}

        self.assertEqual({"ES": "current", "PT": "missing"}, states)

    def test_files_owned_by_docs_ai_are_not_checked(self):
        self.write("config/i18n-definitions.adoc", "// tag::EN[]\n:x: y\n// end::EN[]\n")
        self.write("00-preamble/00-ai-translation-notice.adoc", "// tag::EN[]\nNotice\n// end::EN[]\n")

        self.assertEqual([], tl.translation_states(self.ai, ["ES"]))


class AiLanguagesTest(TreeTest):

    def test_languages_are_those_configured_in_the_i18n_definitions_of_docs_ai(self):
        self.write("config/i18n-definitions.adoc",
                   "// tag::PT[]\n:references: Referências\n// end::PT[]\n\n"
                   "// tag::ES[]\n:references: Referencias\n// end::ES[]\n")

        self.assertEqual(["ES", "PT"], tl.ai_languages(self.ai))

    def test_no_languages_without_i18n_definitions(self):
        self.assertEqual([], tl.ai_languages(self.ai))


class LearningGoalListTest(TreeTest):

    def test_lists_translated_headings_with_their_anchor_sorted_by_number(self):
        second = ai_file(es_block(heading="==== OA 01-02: Segundo (R1)")).replace("LG-01-01", "LG-01-02")
        self.write("01-basics/LG-01-02.adoc", second)
        self.write("01-basics/LG-01-01.adoc", ai_file(es_block(heading="==== OA 01-01: Primero (R1)")))
        self.write("02-requirements/LG-02-01.adoc",
                   ai_file(es_block(heading="==== OA 02-01: Tercero (R1)")).replace("LG-01-01", "LG-02-01"))

        text = tl.lg_list_text(self.ai, ["ES"])

        self.assertIn("// tag::ES[]\n== Relación de objetivos de aprendizaje\n\n"
                      "- <<LG-01-01, OA 01-01: Primero (R1)>>\n"
                      "- <<LG-01-02, OA 01-02: Segundo (R1)>>\n"
                      "- <<LG-02-01, OA 02-01: Tercero (R1)>>\n"
                      "// end::ES[]", text)

    def test_language_without_translations_gets_an_empty_list(self):
        self.write("01-basics/LG-01-01.adoc", ai_file())

        text = tl.lg_list_text(self.ai, ["PT"])

        self.assertIn("// tag::PT[]\n== Índice dos objetivos de aprendizagem\n\n// end::PT[]", text)

    def test_english_headings_are_not_listed(self):
        self.write("01-basics/LG-01-01.adoc", ai_file())

        self.assertNotIn("Understand Definitions", tl.lg_list_text(self.ai, ["ES"]))


if __name__ == "__main__":
    unittest.main()
