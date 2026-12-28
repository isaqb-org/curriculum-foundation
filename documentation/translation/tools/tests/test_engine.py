"""Tests for translation_engine: AsciiDoc markup protection and block translation."""
import sys
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))
import translation_engine as te  # noqa: E402


class FakeTranslator:
    """Stands in for DeepL: known texts are looked up, all others get the prefix 'ES:'."""

    def __init__(self, known=None):
        self.known = known or {}
        self.calls = []

    def translate(self, texts, context):
        self.calls.append({"texts": list(texts), "context": context})
        return [self.known.get(t, "ES:" + t) for t in texts]

    @property
    def sent(self):
        return [t for call in self.calls for t in call["texts"]]


VOCAB = {
    "LG": "OA",
    "relevant terms": "términos fundamentales",
    "correlation between feedback loops and risks": "correlación entre los bucles de retroalimentación y los riesgos",
}


def translate(lines, known=None, vocab=VOCAB):
    translator = FakeTranslator(known)
    return te.translate_block(lines, vocab, translator), translator


class ProtectTest(unittest.TestCase):

    def roundtrip(self, text, lg="OA"):
        xml, slots = te.protect(text, lg)
        return te.restore(xml, slots)

    def test_link_text_stays_translatable_and_target_is_hidden(self):
        xml, slots = te.protect("{glossary_url}building-block[components/building blocks] with interfaces", "OA")

        self.assertEqual('<g id="1">components/building blocks</g> with interfaces', xml)
        self.assertEqual("{glossary_url}building-block[componentes/bloques] con interfaces",
                         te.restore('<g id="1">componentes/bloques</g> con interfaces', slots))

    def test_url_with_link_text_is_a_link(self):
        xml, _ = te.protect("the official https://public.isaqb.org/curriculum-foundation/[download page] is", "OA")

        self.assertEqual('the official <g id="1">download page</g> is', xml)

    def test_cross_reference_becomes_a_placeholder(self):
        xml, slots = te.protect("see <<gof,GOF>> and <<bass>>.", "OA")

        self.assertEqual('see <x id="1"/> and <x id="2"/>.', xml)
        self.assertEqual("véase <<gof,GOF>> y <<bass>>.", te.restore('véase <x id="1"/> y <x id="2"/>.', slots))

    def test_bare_url_becomes_a_placeholder_without_trailing_punctuation(self):
        xml, slots = te.protect("by IREB e. V., https://ireb.org, International", "OA")

        self.assertEqual('by IREB e. V., <x id="1"/>, International', xml)
        self.assertEqual("https://ireb.org", slots[0]["literal"])

    def test_attribute_reference_becomes_a_placeholder(self):
        xml, _ = te.protect("=== {learning_goals} overview", "OA")

        self.assertEqual('=== <x id="1"/> overview', xml)

    def test_emphasis_stays_translatable(self):
        xml, slots = te.protect("Contents *will be* part of (_Postel's law_).", "OA")

        self.assertEqual('Contents <g id="1">will be</g> part of (<g id="2">Postel\'s law</g>).', xml)
        self.assertEqual("El contenido *formará* parte de (_ley de Postel_).",
                         te.restore('El contenido <g id="1">formará</g> parte de (<g id="2">ley de Postel</g>).', slots))

    def test_learning_goal_number_gets_the_abbreviation_of_the_target_language(self):
        self.assertEqual("previously OA 1-6 and OA 03-05", self.roundtrip("previously LG 1-6 and LG 03-05"))

    def test_relevance_levels_are_placeholders(self):
        xml, _ = te.protect("coupling (R1) of building blocks (R1, R3) and (R1-R3)", "OA")

        self.assertEqual('coupling <x id="1"/> of building blocks <x id="2"/> and <x id="3"/>', xml)

    def test_xml_special_characters_survive(self):
        xml, slots = te.protect("A & B, x < y > z", "OA")

        self.assertEqual("A &amp; B, x &lt; y &gt; z", xml)
        self.assertEqual("A & B, x < y > z", te.restore(xml, slots))

    def test_text_without_markup_is_unchanged(self):
        self.assertEqual("Plain text, nothing special.", self.roundtrip("Plain text, nothing special."))

    def test_whitespace_inside_a_translated_tag_moves_outside(self):
        _, slots = te.protect("Contents *will be* part", "OA")

        self.assertEqual("El contenido *formará* parte", te.restore('El contenido<g id="1"> formará </g>parte', slots))

    def test_empty_element_written_as_pair_is_accepted(self):
        _, slots = te.protect("see <<bass>>", "OA")

        self.assertEqual("véase <<bass>>", te.restore('véase <x id="1"></x>', slots))

    def test_missing_placeholder_is_an_error(self):
        _, slots = te.protect("see <<bass>> and <<gof>>", "OA")

        with self.assertRaises(te.MarkupError):
            te.restore('véase <x id="1"/>', slots)

    def test_doubled_placeholder_is_an_error(self):
        _, slots = te.protect("see <<bass>>", "OA")

        with self.assertRaises(te.MarkupError):
            te.restore('véase <x id="1"/> y <x id="1"/>', slots)

    def test_unbalanced_tag_is_an_error(self):
        _, slots = te.protect("Contents *will be* part", "OA")

        with self.assertRaises(te.MarkupError):
            te.restore('El contenido <g id="1">formará parte', slots)

    def test_unknown_tag_is_an_error(self):
        _, slots = te.protect("Plain text", "OA")

        with self.assertRaises(te.MarkupError):
            te.restore("Texto <b>simple</b>", slots)

    def test_blank_before_a_placeholder_is_put_back_when_the_translator_drops_it(self):
        _, slots = te.protect("for documenting decisions (R2).", "OA")

        self.assertEqual("para documentar las decisiones (R2).",
                         te.restore('para documentar las decisiones<x id="1"/>.', slots))

    def test_blank_after_a_placeholder_is_put_back_when_the_translator_drops_it(self):
        _, slots = te.protect("coupling (R1) of building blocks", "OA")

        self.assertEqual("acoplamiento (R1) de los bloques",
                         te.restore('acoplamiento <x id="1"/>de los bloques', slots))

    def test_blank_before_a_url_is_put_back(self):
        _, slots = te.protect("by ISTQB e.V., https://istqb.org, International Board", "OA")

        self.assertEqual("de ISTQB e.V. https://istqb.org, International Board",
                         te.restore('de ISTQB e.V.<x id="1"/>, International Board', slots))

    def test_no_blank_is_added_behind_an_opening_bracket_or_where_the_source_had_none(self):
        _, slots = te.protect("see <<bass>> or (<<gof>>)", "OA")

        self.assertEqual("(<<bass>>) o (<<gof>>)", te.restore('(<x id="1"/>) o (<x id="2"/>)', slots))

    def test_no_blank_is_added_between_an_opening_mark_and_a_placeholder(self):
        _, slots = te.protect("Contents *see <<bass>> now* part", "OA")

        self.assertEqual("Contenido *<<bass>> véase ahora* parte",
                         te.restore('Contenido <g id="1"><x id="2"/> véase ahora</g> parte', slots))


class UnconstrainedMarkupTest(unittest.TestCase):

    def test_bold_written_with_two_asterisks_stays_translatable(self):
        xml, slots = te.protect("**Abstraction** (R2)", "OA")

        self.assertEqual('<g id="1">Abstraction</g> <x id="2"/>', xml)
        self.assertEqual("**Abstracción** (R2)", te.restore('<g id="1">Abstracción</g> <x id="2"/>', slots))

    def test_emphasis_written_with_two_underscores_stays_translatable(self):
        xml, slots = te.protect("micro__service__s", "OA")

        self.assertEqual('micro<g id="1">service</g>s', xml)
        self.assertEqual("micro__servicio__s", te.restore('micro<g id="1">servicio</g>s', slots))


class TranslateBlockTest(unittest.TestCase):

    def test_lines_without_text_are_copied(self):
        lines = ["[[LG-01-01]]", "", '[cols="1,2",options="header"]', "|===", "// a comment", "<<<", "===="]

        result, translator = translate(lines)

        self.assertEqual(lines, result)
        self.assertEqual([], translator.sent)

    def test_heading_keeps_its_level(self):
        result, _ = translate(["=== What Does this Curriculum Contain"])

        self.assertEqual(["=== ES:What Does this Curriculum Contain"], result)

    def test_list_items_keep_their_markers(self):
        result, _ = translate(["* first", "** nested", "  ** indented nested", "- dash", ". numbered"])

        self.assertEqual(["* ES:first", "** ES:nested", "  ** ES:indented nested", "- ES:dash", ". ES:numbered"], result)

    def test_table_cells_are_translated_one_by_one(self):
        result, translator = translate(["| Duration: 120 min. | Exercises: none", "| ID"])

        self.assertEqual(["| ES:Duration: 120 min. | ES:Exercises: none", "| ES:ID"], result)
        self.assertEqual(["Duration: 120 min.", "Exercises: none", "ID"], translator.sent)

    def test_learning_goal_heading_is_assembled_from_its_parts(self):
        result, translator = translate(
            ["==== LG 03-05 [previously LG 1-6]: Correlation between Feedback Loops and Risks (R1, R2)"],
            known={'previously <x id="1"/>': 'antes <x id="1"/>'})

        self.assertEqual(
            ["==== OA 03-05 [antes OA 1-6]: Correlación entre los bucles de retroalimentación y los riesgos (R1, R2)"],
            result)
        self.assertEqual(['previously <x id="1"/>'], translator.sent)

    def test_learning_goal_heading_without_bracket(self):
        result, _ = translate(["==== LG 01-01: Understand Definitions of Software Architecture (R1)"])

        self.assertEqual(["==== OA 01-01: ES:Understand Definitions of Software Architecture (R1)"], result)

    def test_text_that_is_exactly_a_vocabulary_entry_is_not_sent(self):
        result, translator = translate(["=== Relevant Terms"])

        self.assertEqual(["=== Términos fundamentales"], result)
        self.assertEqual([], translator.sent)

    def test_vocabulary_entry_inside_a_longer_text_is_left_to_the_translator(self):
        result, translator = translate(["The relevant terms follow."])

        self.assertEqual(["ES:The relevant terms follow."], result)

    def test_sentence_continued_on_the_next_line_is_one_unit_on_one_line(self):
        result, translator = translate([
            "* Interfacing patterns like Adapter,",
            "  and Proxy.",
            "  Architects should know that these patterns can be used",
            "  independently of a particular framework.",
        ])

        self.assertEqual(["Interfacing patterns like Adapter, and Proxy.",
                          "Architects should know that these patterns can be used independently of a particular framework."],
                         translator.sent)
        self.assertEqual(["* ES:Interfacing patterns like Adapter, and Proxy.",
                          "  ES:Architects should know that these patterns can be used independently of a particular framework."],
                         result)

    def test_lines_that_end_a_sentence_or_an_item_stay_separate(self):
        result, _ = translate(["First sentence.  ", "Second sentence.", "architecture domains;", "structure"])

        self.assertEqual(["ES:First sentence.", "ES:Second sentence.", "ES:architecture domains;", "ES:structure"], result)

    def test_list_item_after_an_open_line_starts_a_new_unit(self):
        result, _ = translate(["They", "* are able to explain"])

        self.assertEqual(["ES:They", "* ES:are able to explain"], result)

    def test_the_english_block_is_passed_as_context(self):
        lines = ["==== LG 01-01: Understand Definitions (R1)", "", "Software architects know definitions."]

        _, translator = translate(lines)

        self.assertEqual("\n".join(lines), translator.calls[0]["context"])

    def test_block_without_text_does_not_call_the_translator(self):
        _, translator = translate(["[[LG-01-01]]", ""])

        self.assertEqual([], translator.calls)

    def test_broken_markup_in_the_answer_is_an_error(self):
        with self.assertRaises(te.MarkupError):
            translate(["see <<bass>> for details"], known={'see <x id="1"/> for details': "véase los detalles"})

    def test_wrong_number_of_answers_is_an_error(self):
        class Short:
            def translate(self, texts, context):
                return texts[:-1]

        with self.assertRaises(te.TranslationError):
            te.translate_block(["One.", "Two."], VOCAB, Short())


    def test_vocabulary_entry_that_starts_with_punctuation_gets_its_capital(self):
        result, _ = translate(["=== What Does this Curriculum Contain"],
                              vocab={"what does this curriculum contain": "¿qué contiene este plan de estudios?"})

        self.assertEqual(["=== ¿Qué contiene este plan de estudios?"], result)

    def test_empty_answer_is_an_error(self):
        with self.assertRaises(te.TranslationError):
            translate(["Some text."], known={"Some text.": "  "})

    def test_answer_with_a_line_break_is_an_error(self):
        with self.assertRaises(te.TranslationError):
            translate(["Some text."], known={"Some text.": "Texto.\n// end::ES[]"})

    def test_line_ending_with_an_abbreviation_is_continued_on_the_next_line(self):
        result, translator = translate(["Conflicts between goals (e.g., business goals vs.", "architecture goals)."])

        self.assertEqual(["Conflicts between goals (e.g., business goals vs. architecture goals)."], translator.sent)
        self.assertEqual(1, len(result))

    def test_text_without_letters_is_copied_not_sent(self):
        result, translator = translate(["| Total | 1080"])

        self.assertEqual(["Total"], translator.sent)
        self.assertEqual(["| ES:Total | 1080"], result)

    def test_first_letter_follows_the_english_text_that_starts_in_lower_case(self):
        result, _ = translate(["* clarify requirements. Coordinate them."],
                              known={"clarify requirements. Coordinate them.": "Aclarar los requisitos. Coordinarlos."})

        self.assertEqual(["* aclarar los requisitos. Coordinarlos."], result)

    def test_first_letter_stays_for_english_in_upper_case_and_for_an_acronym(self):
        result, _ = translate(["Architects decide.", "* connections with tcp"],
                              known={"Architects decide.": "Los arquitectos deciden.",
                                     "connections with tcp": "TCP para las conexiones"})

        self.assertEqual(["Los arquitectos deciden.", "* TCP para las conexiones"], result)

    def test_first_letter_stays_for_a_name_with_capitals_inside(self):
        result, _ = translate(["* domain-driven design, see the book"],
                              known={"domain-driven design, see the book": "Domain-Driven Design, vedi il libro"})

        self.assertEqual(["* Domain-Driven Design, vedi il libro"], result)

    def test_first_letter_inside_a_link_follows_the_english_text(self):
        result, _ = translate(["{glossary_url}component[components];"],
                              known={'<g id="1">components</g>;': '<g id="1">Componentes</g>;'})

        self.assertEqual(["{glossary_url}component[componentes];"], result)

    def test_note_of_a_learning_goal_heading_takes_its_word_from_the_vocabulary(self):
        result, translator = translate(["==== LG 03-06 [previously LG 2-7]: Manage Dependencies (R1)"],
                                       vocab=dict(VOCAB, previously="antes"))

        self.assertEqual(["==== OA 03-06 [antes OA 2-7]: ES:Manage Dependencies (R1)"], result)
        self.assertEqual(['Manage Dependencies'], translator.sent)

    def test_longer_note_of_a_learning_goal_heading_is_left_to_the_translator(self):
        _, translator = translate(["==== LG 03-01 [previously LG 2-8, new content]: Meeting Requirements (R1)"],
                                  vocab=dict(VOCAB, previously="antes"))

        self.assertEqual(2, len(translator.sent))

    def test_longer_note_takes_the_word_before_the_abbreviation_from_the_vocabulary(self):
        sent, _ = te.protect("previously LG 4-3 and 4-4", "OA")
        result, _ = translate(["==== LG 05-02 [previously LG 4-3 and 4-4]: Analyze (R1)"],
                              vocab=dict(VOCAB, previously="antes"),
                              known={sent: sent.replace("previously", "con anterioridad").replace(" and ", " y ")})

        self.assertEqual(["==== OA 05-02 [antes OA 4-3 y 4-4]: ES:Analyze (R1)"], result)

    def test_longer_note_without_vocabulary_entry_stays_as_translated(self):
        sent, _ = te.protect("previous LG 4-3 and 4-4", "OA")
        result, _ = translate(["==== LG 05-02 [previous LG 4-3 and 4-4]: Analyze (R1)"],
                              vocab=dict(VOCAB, previously="antes"),
                              known={sent: sent.replace("previous", "anterior").replace(" and ", " y ")})

        self.assertEqual(["==== OA 05-02 [anterior OA 4-3 y 4-4]: ES:Analyze (R1)"], result)


class CountTest(unittest.TestCase):

    def test_characters_to_send_exclude_copied_lines_and_vocabulary_matches(self):
        lines = ["[[LG-01-01]]", "=== Relevant Terms", "", "Plain text."]

        self.assertEqual(len("Plain text."), te.characters_to_send(lines, VOCAB))


class MarkupNextToWordCharactersTest(unittest.TestCase):
    """AsciiDoc reads *bold* only between blanks or punctuation. Chinese has no blanks."""

    def test_bold_next_to_a_word_character_is_written_with_two_asterisks(self):
        _, slots = te.protect("architects *can* explain", "LG")

        self.assertEqual("软件架构师**能够**解释", te.restore('软件架构师<g id="1">能够</g>解释', slots))

    def test_emphasis_followed_by_a_word_character_is_written_with_two_underscores(self):
        _, slots = te.protect("a _hint_ only", "LG")

        self.assertEqual("仅是 __提示__而已", te.restore('仅是 <g id="1">提示</g>而已', slots))

    def test_bold_between_punctuation_keeps_one_asterisk(self):
        _, slots = te.protect("*Abstraction* in short", "LG")

        self.assertEqual("*抽象*（详见下文）", te.restore('<g id="1">抽象</g>（详见下文）', slots))

    def test_link_behind_a_character_that_is_no_blank_gets_the_link_prefix(self):
        # AsciiDoc reads "https://...[text]" as a link only behind a blank, a bracket or a quote
        _, slots = te.protect("see {glossary_url}view[views] here", "LG")

        self.assertEqual("参见link:{glossary_url}view[视图]部分", te.restore('参见<g id="1">视图</g>部分', slots))

    def test_link_behind_a_blank_or_an_opening_parenthesis_stays_as_it_is(self):
        _, slots = te.protect("see {glossary_url}view[views] here", "LG")

        self.assertEqual("参见 {glossary_url}view[视图]部分", te.restore('参见 <g id="1">视图</g>部分', slots))
        self.assertEqual("({glossary_url}view[视图])", te.restore('(<g id="1">视图</g>)', slots))
        self.assertEqual("{glossary_url}view[视图]部分", te.restore('<g id="1">视图</g>部分', slots))

    def test_link_that_has_the_prefix_does_not_get_it_twice(self):
        _, slots = te.protect("see link:https://example.org/a[the page] here", "LG")

        self.assertEqual("参见link:https://example.org/a[页面]。", te.restore('参见<g id="1">页面</g>。', slots))

    def test_address_followed_by_a_character_that_would_become_part_of_it_is_written_as_link(self):
        # AsciiDoc ends an address at a blank: "https://ireb.org，国际" would be one address
        _, slots = te.protect("see https://ireb.org, the board", "LG")

        self.assertEqual("参见 link:https://ireb.org[]，国际委员会", te.restore('参见<x id="1"/>，国际委员会', slots))

    def test_address_between_blanks_and_ascii_punctuation_stays_as_it_is(self):
        _, slots = te.protect("see https://ireb.org, the board", "LG")

        self.assertEqual("véase https://ireb.org, el consejo", te.restore('véase <x id="1"/>, el consejo', slots))
        self.assertEqual("(https://ireb.org)", te.restore('(<x id="1"/>)', slots))

    def test_address_behind_a_character_that_is_no_blank_is_written_as_link(self):
        _, slots = te.protect("(https://ireb.org)", "LG")

        self.assertEqual("（link:https://ireb.org[]）", te.restore('（<x id="1"/>）', slots))


if __name__ == "__main__":
    unittest.main()
