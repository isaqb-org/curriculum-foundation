"""Tests for the vocabulary as glossary and for the term check."""
import sys
import tempfile
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))
import translation_lib as tl  # noqa: E402

ENTRIES = {
    "building block": "bloque estructural",
    "building-block view": "vista de bloque estructural",
    "architecture decision": "decisión de arquitectura",
    "quality": "calidad",
    "UML": "UML",
}


class TermDeviationsTest(unittest.TestCase):

    def deviations(self, en, target):
        return tl.term_deviations(en, target, ENTRIES)

    def test_no_deviation_when_the_counterpart_is_used(self):
        self.assertEqual([], self.deviations("a building block", "un bloque estructural"))

    def test_deviation_when_the_counterpart_is_missing(self):
        self.assertEqual([("building block", "bloque estructural")],
                         self.deviations("a building block", "un componente básico"))

    def test_plural_forms_are_tolerated_on_both_sides(self):
        self.assertEqual([], self.deviations("Building blocks and qualities", "Bloques estructurales y calidades"))

    def test_portuguese_plural_of_a_short_word_ending_in_ao_is_tolerated(self):
        self.assertEqual([], tl.term_deviations("in the following sections", "nas seções a seguir", {"section": "seção"}))
        self.assertEqual([], tl.term_deviations("based on views", "com base em visões", {"view": "visão"}))

    def test_term_is_found_regardless_of_case_and_accents(self):
        self.assertEqual([], self.deviations("Architecture Decisions", "DECISIONES DE ARQUITECTURA"))

    def test_other_wording_is_a_deviation(self):
        self.assertEqual([("architecture decision", "decisión de arquitectura")],
                         self.deviations("architecture decisions", "decisiones arquitectónicas"))

    def test_longer_term_hides_the_shorter_term_inside_it(self):
        self.assertEqual([], self.deviations("the building-block view", "la vista de bloque estructural"))

    def test_term_is_not_found_inside_another_word(self):
        self.assertEqual([], self.deviations("qualitys equality", "igualdad"))

    def test_terms_absent_from_the_english_text_are_not_checked(self):
        self.assertEqual([], self.deviations("nothing relevant", "nada relevante"))

    def test_link_targets_are_not_text(self):
        en = "{glossary_url}building-block[components] are parts"
        self.assertEqual([], self.deviations(en, "{glossary_url}building-block[componentes] son partes"))

    def test_term_kept_as_is_must_appear_unchanged(self):
        self.assertEqual([("UML", "UML")], self.deviations("diagrams in UML", "diagramas en LUM"))
        self.assertEqual([], self.deviations("diagrams in UML", "diagramas en UML"))


class GlossaryTest(unittest.TestCase):

    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.addCleanup(self.tmp.cleanup)
        self.vocab = Path(self.tmp.name)
        (self.vocab / "en-es.csv").write_text(
            "en,es,status,source,note\n"
            "building block,bloque estructural,human,2025.1-ES,\n"
            "IT,TI,human,2025.1-ES,\n"
            "LG,OA,human,2025.1-ES,\n", encoding="utf-8")
        (self.vocab / "keep-as-is.csv").write_text("term,note\narc42,\n", encoding="utf-8")
        (self.vocab / "deepl-exclude.txt").write_text("# ambiguous\nIT\n", encoding="utf-8")

    def test_glossary_leaves_out_excluded_terms_and_adds_terms_kept_as_is(self):
        entries, problems = tl.glossary_entries("es", self.vocab)

        self.assertEqual({"building block": "bloque estructural", "LG": "OA", "arc42": "arc42"}, entries)
        self.assertEqual([], problems)

    def test_vocabulary_lookup_contains_excluded_terms_too(self):
        lookup = tl.vocabulary_lookup("es", self.vocab)

        self.assertEqual("TI", lookup["IT"])
        self.assertEqual("OA", lookup["LG"])
        self.assertEqual("arc42", lookup["arc42"])

    def test_fingerprint_changes_with_a_term_but_not_with_a_note(self):
        before = tl.vocabulary_fingerprint("es", self.vocab)
        path = self.vocab / "en-es.csv"

        path.write_text(path.read_text(encoding="utf-8").replace("2025.1-ES,\nIT", "2025.1-ES,a note\nIT"),
                        encoding="utf-8")
        self.assertEqual(before, tl.vocabulary_fingerprint("es", self.vocab))

        path.write_text(path.read_text(encoding="utf-8").replace("bloque estructural", "bloque de construcción"),
                        encoding="utf-8")
        self.assertNotEqual(before, tl.vocabulary_fingerprint("es", self.vocab))
        self.assertRegex(before, r"^[0-9a-f]{8}$")

    def test_fingerprint_changes_with_a_term_that_is_not_uploaded_to_deepl(self):
        before = tl.vocabulary_fingerprint("es", self.vocab)
        path = self.vocab / "en-es.csv"

        path.write_text(path.read_text(encoding="utf-8").replace("IT,TI,", "IT,T.I.,"), encoding="utf-8")

        self.assertNotEqual(before, tl.vocabulary_fingerprint("es", self.vocab))

    def test_fingerprint_changes_when_a_term_is_no_longer_uploaded_to_deepl(self):
        before = tl.vocabulary_fingerprint("es", self.vocab)

        (self.vocab / "deepl-exclude.txt").write_text("# ambiguous\nIT\nLG\n", encoding="utf-8")

        self.assertNotEqual(before, tl.vocabulary_fingerprint("es", self.vocab))

    def test_duplicate_term_is_a_problem(self):
        path = self.vocab / "en-es.csv"
        path.write_text(path.read_text(encoding="utf-8") + "building block,otro,human,2025.1-ES,\n", encoding="utf-8")

        _, problems = tl.glossary_entries("es", self.vocab)

        self.assertEqual(1, len(problems))
        self.assertIn("duplicate", problems[0])


class ChineseTermsTest(unittest.TestCase):
    """Chinese has no blanks between words: a term is looked for as a string of characters."""

    ENTRIES = {"building block": "构建块", "architecture decision": "架构决策", "IT system": "IT系统"}

    def test_term_inside_a_run_of_chinese_characters_is_found(self):
        self.assertEqual([], tl.term_deviations("Building blocks and architecture decisions",
                                                "构建块和架构决策的影响", self.ENTRIES))

    def test_other_chinese_wording_is_a_deviation(self):
        self.assertEqual([("building block", "构建块")],
                         tl.term_deviations("a building block", "一个组件", self.ENTRIES))

    def test_latin_term_next_to_chinese_characters_is_found(self):
        self.assertEqual([], tl.term_deviations("UML for iSAQB members", "面向iSAQB成员的UML基础知识",
                                                {"UML": "UML", "iSAQB": "iSAQB"}))

    def test_term_made_of_a_link_with_prefix_and_the_text_before_it_is_found(self):
        self.assertEqual([], tl.term_deviations("high {glossary_url}cohesion[cohesion]",
                                                "高link:{glossary_url}cohesion[内聚]", {"high cohesion": "高内聚"}))

    def test_blank_between_latin_and_chinese_characters_does_not_count(self):
        self.assertEqual([], tl.term_deviations("types of IT systems", "不同类型的 IT 系统", self.ENTRIES))


if __name__ == "__main__":
    unittest.main()
