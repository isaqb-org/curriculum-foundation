"""Translate an English AsciiDoc block line by line, with its markup protected.

Used by translate-curriculum.py. See documentation/translation/translation-concept.adoc,
section "Translating with DeepL".

The translator (DeepL) only sees text. Before sending, inline markup is converted to XML:

  {glossary_url}building-block[building blocks]   ->  <g id="1">building blocks</g>
  *will be*, **Abstraction**, _scope_             ->  <g id="2">will be</g>   (text stays translatable)
  <<bass>>, https://ireb.org, {attribute}, (R1)   ->  <x id="3"/>             (cannot be changed)
  LG 03-05                                        ->  <x id="4"/>             (restored as "OA 03-05")

After translation the tags are converted back. A missing, doubled or unknown tag is an error.
"""
import difflib
import html
import re
from collections import Counter
from dataclasses import dataclass, field
from xml.sax.saxutils import escape

import translation_lib as tl


class TranslationError(Exception):
    pass


class MarkupError(TranslationError):
    pass


# --------------------------------------------------------------------------
# inline markup <-> XML

RELEVANCE = tl.RELEVANCE

INLINE = re.compile(r"""
    (?P<link>(?P<link_open>(?:\{[\w-]+\}[\w./\#%-]*|(?:link:)?https?://[^\s\[\]<>]+)\[)(?P<link_text>[^\]]*)\])
  | (?P<xref><<[^<>]+>>)
  | (?P<url>https?://[^\s\[\]<>]*[^\s\[\]<>.,;:!?)])
  | (?P<attribute>\{[\w-]+\})
  | (?P<lg>\bLG[ ](?P<lg_number>\d+-\d+)\b)
  | (?P<relevance>""" + RELEVANCE + r""")
  | (?P<code>`[^`\s][^`]*`)
  | (?P<strong2>\*\*(?P<strong2_text>[^\s*](?:[^*]*[^\s*])?)\*\*)
  | (?P<emphasis2>__(?P<emphasis2_text>[^\s_](?:[^_]*[^\s_])?)__)
  | (?P<strong>(?<![\w*])\*(?P<strong_text>[^\s*](?:[^*]*[^\s*])?)\*(?![\w*]))
  | (?P<emphasis>(?<![\w_])_(?P<emphasis_text>[^\s_](?:[^_]*[^\s_])?)_(?![\w_]))
""", re.X)

OPENING = "([{¿¡«“‘"
# AsciiDoc reads "https://..." as a link at the start of a line, behind a blank or behind one of these
LINK_PREFIX = "<>()[];\"'"
ADDRESS = re.compile(r"https?://")
OPENED = object()       # marks, while restoring, that the last thing written opened a wrapping tag
TOKEN = re.compile(r'<x id="(\d+)"\s*/>|<x id="(\d+)">\s*</x>|<g id="(\d+)">|(</g>)')


def protect(text, lg_abbreviation):
    """Return (xml, slots). slots[n-1] belongs to the tag with id n."""
    slots = []

    def placeholder(match, part, literal=None):
        # the translator tends to drop the blank next to an empty tag: remember where one was
        slots.append({"literal": match.group(0) if literal is None else literal,
                      "blank_before": part[:match.start()][-1:].isspace(),
                      "blank_after": part[match.end():][:1].isspace()})
        return f'<x id="{len(slots)}"/>'

    def wrapped(opening, inner, closing):
        slots.append({"open": opening, "close": closing})
        return f'<g id="{len(slots)}">{convert(inner)}</g>'

    def convert(part):
        out, pos = [], 0
        for m in INLINE.finditer(part):
            out.append(escape(part[pos:m.start()]))
            pos = m.end()
            if m.group("link") is not None:
                if m.group("link_text").strip():
                    out.append(wrapped(m.group("link_open"), m.group("link_text"), "]"))
                else:
                    out.append(placeholder(m, part))
            elif m.group("lg") is not None:
                out.append(placeholder(m, part, f"{lg_abbreviation} {m.group('lg_number')}"))
            elif m.group("strong2") is not None:
                out.append(wrapped("**", m.group("strong2_text"), "**"))
            elif m.group("emphasis2") is not None:
                out.append(wrapped("__", m.group("emphasis2_text"), "__"))
            elif m.group("strong") is not None:
                out.append(wrapped("*", m.group("strong_text"), "*"))
            elif m.group("emphasis") is not None:
                out.append(wrapped("_", m.group("emphasis_text"), "_"))
            else:
                out.append(placeholder(m, part))
        out.append(escape(part[pos:]))
        return "".join(out)

    return convert(text), slots


def no_link_prefix(before):
    """Does the character before an address keep AsciiDoc from reading the address as a link?"""
    return bool(before) and not before.isspace() and before not in LINK_PREFIX


def restore(xml, slots):
    """Convert translated XML back to AsciiDoc. Every tag must occur exactly once."""
    # blanks directly inside a wrapping tag belong outside of it: "*text*", not "* text *"
    xml = re.sub(r'(<g id="\d+">)(\s+)', r"\2\1", xml)
    xml = re.sub(r"(\s+)(</g>)", r"\2\1", xml)

    out, open_tags, seen, pos = [], [], [], 0
    marks = {}          # id of a wrapping tag -> [index of its opening piece in out, index of its closing piece]

    def literal(slot, following):
        """The literal of a placeholder, with the blanks of the source the translator dropped."""
        result = slot["literal"]
        written = [piece for piece in out if piece]
        opened = bool(written) and written[-1] is OPENED       # directly behind "*", "_" or "link["
        before = "" if opened or not written else written[-1][-1:]
        if slot.get("blank_before") and before and not before.isspace() and before not in OPENING:
            result = " " + result
        if slot.get("blank_after") and (following[:1].isalnum() or following[:1] in OPENING
                                        or following.startswith(("<g ", "<x "))):
            result += " "
        if ADDRESS.match(slot["literal"]):
            # Chinese text has no blanks: behind a character AsciiDoc does not see the address, and a
            # character that follows would become part of it. The link macro has neither problem.
            behind = "" if result.startswith(" ") else before
            ahead = "" if result.endswith(" ") else following[:1]
            if no_link_prefix(behind) or (ahead and not ahead.isspace() and not ahead.isascii()):
                result = result.replace(slot["literal"], f"link:{slot['literal']}[]")
        return result

    def text(part):
        if "<" in part or ">" in part:
            raise MarkupError(f"unexpected tag in translation: {xml!r}")
        return html.unescape(part)

    for m in TOKEN.finditer(xml):
        out.append(text(xml[pos:m.start()]))
        pos = m.end()
        if m.group(4):
            if not open_tags:
                raise MarkupError(f"closing tag without opening tag: {xml!r}")
            marks[open_tags[-1]].append(len(out))
            out.append(slots[open_tags.pop() - 1]["close"])
            continue
        number = int(m.group(1) or m.group(2) or m.group(3))
        if not 1 <= number <= len(slots):
            raise MarkupError(f"unknown tag id {number}: {xml!r}")
        slot = slots[number - 1]
        seen.append(number)
        if m.group(3):
            if "open" not in slot:
                raise MarkupError(f"tag {number} changed its kind: {xml!r}")
            open_tags.append(number)
            marks[number] = [len(out)]
            out.append(slot["open"])
            out.append(OPENED)
        else:
            if "literal" not in slot:
                raise MarkupError(f"tag {number} changed its kind: {xml!r}")
            out.append(literal(slot, xml[pos:]))
    out.append(text(xml[pos:]))

    if open_tags:
        raise MarkupError(f"tag not closed: {xml!r}")
    if sorted(seen) != list(range(1, len(slots) + 1)):
        raise MarkupError(f"expected each of {len(slots)} tags once, found {sorted(seen)}: {xml!r}")
    # "*bold*" and "_emphasis_" are only read as such between blanks or punctuation. Next to a
    # letter, which is the rule in Chinese, AsciiDoc needs the doubled mark: "**bold**".
    for number, (first, last) in marks.items():
        mark = slots[number - 1]["open"]
        written = "".join(piece for piece in out[:first] if piece is not OPENED)
        if slots[number - 1]["close"] == "]":
            # a link with text: behind a character that is no blank it needs the prefix "link:"
            if not mark.startswith("link:") and not written.endswith("link:") and no_link_prefix(written[-1:]):
                out[first] = "link:" + mark
            continue
        if mark not in ("*", "_"):
            continue
        after = "".join(piece for piece in out[last + 1:] if piece is not OPENED)[:1]
        if re.match(r"\w", written[-1:]) or re.match(r"\w", after):
            out[first] = out[last] = mark * 2
    return "".join(piece for piece in out if piece is not OPENED)


FIRST_LETTER = re.compile(r"^((?:\s|<[^>]*>)*)([^\W\d_])([^\W\d_]?)")
FIRST_WORD = re.compile(r"[^\s<]*")


def follow_case(source_xml, answer_xml):
    """Lower case for the first letter of a translation whose English text starts in lower case.

    DeepL capitalizes some list items and link texts and leaves others. An acronym stays,
    and so does a name with capitals inside its first word ("Domain-Driven Design").
    """
    source, answer = FIRST_LETTER.match(source_xml), FIRST_LETTER.match(answer_xml)
    if source and answer and source.group(2).islower() and answer.group(2).isupper() \
            and not any(c.isupper() for c in FIRST_WORD.match(answer_xml[answer.end(2):]).group()):
        return answer_xml[:answer.start(2)] + answer.group(2).lower() + answer_xml[answer.end(2):]
    return answer_xml


# --------------------------------------------------------------------------
# lines -> units

COPIED = re.compile(r"^\s*(//.*|\[.*\]|\|={3,}|={4,}|-{4,}|\.{4,}|_{4,}|\*{4,}|\+{4,}|--|<<<|\+)?\s*$")
HEADING = re.compile(r"^(={1,6})\s+(.*\S)\s*$")
LIST_ITEM = re.compile(r"^(\s*(?:\*+|-|\.+)\s+)(.*\S)\s*$")
LG_HEADING = tl.LG_TITLE
SENTENCE_END = re.compile(r"[.;:!?)]$")
NOTE = re.compile(r"^(\w+) LG (\d+-\d+)$")
LONG_NOTE = re.compile(r"^(\w+) LG \d+-\d+\b.")       # "previously LG 4-3 and 4-4", "previously LG 2-8, new content"
ABBREVIATION_END = re.compile(r"(?:\bvs|\be\.g|\bi\.e|\bcf)\.$")    # these never end a sentence


@dataclass
class Unit:
    """A piece of text that is translated as a whole."""
    text: str
    result: str = None
    lead: str = None        # word of the vocabulary that starts the translation, see LONG_NOTE


@dataclass
class Line:
    parts: list = field(default_factory=list)   # str (copied) or Unit

    def render(self):
        return "".join(p.result if isinstance(p, Unit) else p for p in self.parts).rstrip()


def parse(lines, lg_abbreviation, continued=True):
    """Split the lines of a block into output lines and translation units.

    continued: a sentence that goes on in the next line is one unit, as in the English text.
               A translation has one line per unit: its lines are parsed with continued=False.
    """
    result, units, open_unit = [], [], None

    def unit(text):
        units.append(Unit(text.strip()))
        return units[-1]

    for raw in lines:
        line = raw.rstrip()
        if COPIED.match(line):
            result.append(Line([line]))
            open_unit = None
            continue

        heading = HEADING.match(line)
        if heading:
            marker, text = heading.groups()
            lg = LG_HEADING.match(text)
            if lg:
                number, bracket, title, relevance = lg.groups()
                parts = [f"{marker} {lg_abbreviation} {number}"]
                if bracket is not None:
                    parts += [" [", unit(bracket), "]"]
                parts += [": ", unit(title)]
                if relevance:
                    parts.append(f" {relevance}")
            else:
                parts = [f"{marker} ", unit(text)]
            result.append(Line(parts))
            open_unit = None
            continue

        if line.lstrip().startswith("|"):
            first, *cells = line.split("|")
            parts = [first]
            for cell in cells:
                stripped = cell.strip()
                if stripped:
                    lead = cell[:len(cell) - len(cell.lstrip())]
                    trail = cell[len(cell.rstrip()):]
                    parts += ["|" + lead, unit(stripped), trail]
                else:
                    parts.append("|" + cell)
            result.append(Line(parts))
            open_unit = None
            continue

        item = LIST_ITEM.match(line)
        if item:
            new = unit(item.group(2))
            result.append(Line([item.group(1), new]))
        elif open_unit is not None:
            # the sentence of the previous line continues: one unit, one output line
            open_unit.text += " " + line.strip()
            new = open_unit
        else:
            new = unit(line)
            result.append(Line([line[:len(line) - len(line.lstrip())], new]))
        ends = SENTENCE_END.search(new.text) and not ABBREVIATION_END.search(new.text)
        open_unit = None if ends or not continued else new
    return result, units


def from_vocabulary(text, lookup):
    """The vocabulary's translation if text is exactly an entry, else None."""
    target = lookup.get(text.casefold())
    if target is None:
        return None
    if text[:1].isupper():
        # capital for the first letter, also behind opening punctuation: "¿qué ..." -> "¿Qué ..."
        first = next((i for i, c in enumerate(target) if c.isalnum() or c.isspace()), None)
        if first is not None and target[first].islower():
            target = target[:first] + target[first].upper() + target[first + 1:]
    return target


def _prepare(lines, vocabulary, continued=True):
    abbreviation = vocabulary.get("LG", "LG")
    lookup = {en.casefold(): target for en, target in vocabulary.items()}
    parsed, units = parse(lines, abbreviation, continued)
    for unit in units:
        unit.result = from_vocabulary(unit.text, lookup)
        note = NOTE.match(unit.text)              # "previously LG 2-7" in a learning goal heading
        if unit.result is None and note and from_vocabulary(note.group(1), lookup):
            unit.result = f"{from_vocabulary(note.group(1), lookup)} {abbreviation} {note.group(2)}"
        if unit.result is None and not any(c.isalpha() for c in unit.text):
            unit.result = unit.text           # a number: DeepL would reformat it (1080 -> 1.080)
        long_note = LONG_NOTE.match(unit.text)
        if unit.result is None and long_note:
            unit.lead = from_vocabulary(long_note.group(1), lookup)
    return parsed, units, abbreviation


def vocabulary_deviations(en_lines, translation_lines, terms, vocabulary):
    """Where a translation disagrees with the vocabulary: [(english, expected counterpart)].

    terms: tl.TermCheck of the terms DeepL enforces, looked for inside the text.
    vocabulary: all terms. A heading or cell that is exactly a term must be its counterpart.
    """
    text = "\n".join(translation_lines)
    _, units, _ = _prepare(en_lines, vocabulary)
    found = [(u.text, u.result) for u in units if u.result is not None and u.result not in text]
    whole = {en.casefold() for en, _ in found}
    return found + [(en, target) for en, target in terms.deviations("\n".join(en_lines), text)
                    if en.casefold() not in whole]


def characters_to_send(lines, vocabulary):
    """Number of characters of a block that would be sent to the translator."""
    _, units, _ = _prepare(lines, vocabulary)
    return sum(len(u.text) for u in units if u.result is None)


def translate_block(lines, vocabulary, translator, continued=True):
    """Translate the content lines of an English block.

    vocabulary: dict EN term -> term of the target language. Text that is exactly an entry
                is taken from it; the entry "LG" gives the abbreviation for learning goals.
    translator: object with translate(texts, context) -> translated texts, same order.
    """
    parsed, units, abbreviation = _prepare(lines, vocabulary, continued)
    to_send = [u for u in units if u.result is None]
    if to_send:
        protected = [protect(u.text, abbreviation) for u in to_send]
        answers = translator.translate([xml for xml, _ in protected], "\n".join(lines))
        if len(answers) != len(to_send):
            raise TranslationError(f"sent {len(to_send)} texts, got {len(answers)} back")
        for unit, (xml, slots), answer in zip(to_send, protected, answers):
            result = restore(follow_case(xml, answer), slots).strip()
            if not result:
                raise TranslationError(f"empty translation of {unit.text!r}")
            if "\n" in result or "\r" in result:      # would add lines to the block
                raise TranslationError(f"line break in the translation of {unit.text!r}")
            if unit.lead:           # DeepL words the start of a longer note differently in every heading
                result = re.sub(rf"^.*?(?={re.escape(abbreviation)} \d)", unit.lead + " ", result, count=1)
            unit.result = result
    return [line.render() for line in parsed]


# --------------------------------------------------------------------------
# the docs-ai tree: which blocks are translated, and how they are written

PROPOSAL_TITLE, COMMENT_BLOCK = tl.PROPOSAL_TITLE, tl.COMMENT_BLOCK
PROPOSAL_NOTE = [
    PROPOSAL_TITLE + " Merge what applies into the text above.",
    "Then replace the marker above by the one below, enter your review and delete this comment.",
]


@dataclass
class Language:
    code: str                  # language tag in docs-ai, e.g. ES
    vocabulary: dict           # all terms EN -> target: whole headings and cells, abbreviation of "LG"
    glossary: dict             # the terms DeepL enforces inside the text
    fingerprint: str           # identifies both, written into the markers
    translator: object = None  # translate(texts, context); not needed for a dry run

    def __post_init__(self):
        self.terms = tl.TermCheck(self.glossary)


@dataclass
class RunReport:
    translated: list = field(default_factory=list)   # (file, language)
    proposed: list = field(default_factory=list)     # reviewed blocks that got an AI proposal
    remarked: list = field(default_factory=list)     # only the vocabulary fingerprint of the marker changed
    failed: list = field(default_factory=list)       # (file, language, error)
    invalid: list = field(default_factory=list)      # (file, language, problem): invalid marker, not changed
    corrections_replaced: list = field(default_factory=list)   # translated again, were corrected by hand
    characters: int = 0                              # characters of the texts to send
    stopped: str = None                              # why the run ended early (API failure)


def plan(state, reviewed, marker_vocab, vocab, deviates, again=False, edited=False):
    """What to do with a translation block: translate, propose, update-marker or keep.

    deviates: function, called only if needed: does the block disagree with the vocabulary?
    again: translate a current block again, e.g. after a change of the tools. Never a reviewed one.
    edited: the block was corrected by hand. It is translated again only when its English text changed.
    """
    if state == "missing":
        return "translate"
    if tl.is_reviewed(reviewed):
        return "propose" if state == "stale-reviewed" else "keep"
    if state == "stale":
        return "translate"
    if edited:
        return "keep"
    if state == "current" and again:
        return "translate"
    if state == "current" and marker_vocab != vocab:
        return "translate" if deviates() else "update-marker"
    return "keep"


def put_translation(lines, en_index, lang, content):
    """Return lines with the block of lang below the given EN block set to content."""
    groups, _ = tl.find_groups(lines)
    group = groups[en_index]
    new = [f"// tag::{lang}[]"] + content + [f"// end::{lang}[]"]
    existing = group.translations.get(lang)
    if existing:
        return lines[:existing.start] + new + lines[existing.end + 1:]
    after = max([group.en.end] + [b.end for code, b in group.translations.items() if code < lang])
    return lines[:after + 1] + [""] + new + lines[after + 1:]


def _translate_group(lines, index, language, rel, report, dry_run, again=False):
    """Bring the block of one language below one EN block up to date. Returns the new lines."""
    group = tl.find_groups(lines)[0][index]
    block = group.translations.get(language.code)
    state, en_hash, _ = tl.block_state(group.en, block)
    if state == "invalid-marker":             # nobody knows whether a person reviewed it: hands off
        report.invalid.append((rel, language.code, block.marker_problem))
        return lines
    marker = block.marker if block else {}
    edited = marker.get("translation") == tl.EDITED
    action = plan(state, marker.get("reviewed"), marker.get("vocab"), language.fingerprint,
                  lambda: bool(vocabulary_deviations(group.en.lines, tl.translation_text(block),
                                                     language.terms, language.vocabulary)), again, edited)
    where = (rel, language.code)
    if action == "keep":
        return lines
    if action == "update-marker":
        at = next(i for i, line in enumerate(block.lines) if tl.parse_marker(line))
        content = list(block.lines)
        content[at] = tl.format_marker(en_hash, language.fingerprint, marker.get("reviewed", "no"),
                                       marker.get("translation", "ai"))
        report.remarked.append(where)
        return put_translation(lines, index, language.code, content)

    reviewed_text, proposal_hash = tl.split_proposal(block.lines) if action == "propose" else (None, None)
    if proposal_hash == en_hash:
        return lines                          # this English text already has its proposal
    done = report.translated if action == "translate" else report.proposed
    report.characters += characters_to_send(group.en.lines, language.vocabulary)
    if dry_run:
        done.append(where)
        report.corrections_replaced += [where] if edited else []
        return lines
    try:
        translated = translate_block(group.en.lines, language.vocabulary, language.translator)
    except TranslationError as error:         # unusable answer for this block: skip it
        report.failed.append((rel, language.code, str(error)))
        return lines
    except Exception as error:                # the API itself failed: no point in going on
        report.stopped = str(error)
        return lines
    new_marker = tl.format_marker(en_hash, language.fingerprint)
    if action == "translate":
        content = [new_marker] + translated
    else:
        content = reviewed_text + ["", COMMENT_BLOCK] + PROPOSAL_NOTE + [new_marker] + translated + [COMMENT_BLOCK]
    done.append(where)
    report.corrections_replaced += [where] if edited else []
    return put_translation(lines, index, language.code, content)


def translate_tree(ai_dir, languages, dry_run=False, only=None, limit=None, again=False):
    """Translate what is missing or outdated in docs-ai/. Reviewed blocks are never changed:
    they get an AI proposal as a comment. Returns a RunReport.

    again: also translate the current blocks that are not reviewed.

    A block whose translation is unusable (broken markup) is reported and skipped.
    Any other failure of the translator (network, quota) ends the run; what was
    translated until then is written.
    """
    report = RunReport()

    def finished():
        return report.stopped or (limit is not None and len(report.translated) + len(report.proposed) >= limit)

    for rel in tl.translated_files(ai_dir):
        if finished():
            break
        if only and not any(part in rel for part in only):
            continue
        path = ai_dir / rel
        original = path.read_text(encoding="utf-8").splitlines()
        lines = list(original)
        for index in range(len(tl.find_groups(lines)[0])):
            for language in languages:
                if not finished():
                    lines = _translate_group(lines, index, language, rel, report, dry_run, again)
        if lines != original and not dry_run:
            path.write_text("\n".join(lines) + "\n", encoding="utf-8")
    return report


# --------------------------------------------------------------------------
# back-translation: translate the translation back and compare it with the English source

class _Unchanged:
    def translate(self, texts, context):
        return texts


def similarity(a, b):
    """Share of words two texts have in common, in order: 1.0 = same words. Markup, case and
    punctuation do not count. In Chinese text every character is a word."""
    def words(text):
        return tl.words(tl.plain_text(text))
    return difflib.SequenceMatcher(None, words(a), words(b), autojunk=False).ratio()


def compare_with_back_translation(en_lines, translated_lines, back_translator):
    """Translate a translation back into English and compare it line by line with the source.

    Returns one row per line with text: similarity, en, back, translation.
    """
    english = translate_block(en_lines, {}, _Unchanged())      # same line structure as a translation
    back = translate_block(translated_lines, {}, back_translator, continued=False)
    if len(english) != len(back):
        raise TranslationError(f"the translation has {len(back)} lines, the English block {len(english)}")
    return [{"similarity": similarity(en, again), "en": en, "back": again, "translation": translated.rstrip()}
            for en, again, translated in zip(english, back, translated_lines) if not COPIED.match(en)]


# --------------------------------------------------------------------------
# comparison with a human translation, learning goal by learning goal

def human_goals(text, abbreviation, references_title=None):
    """The learning goals of a human translation, from the text of its PDF (pdftotext -layout):
    {(chapter, number): text in one line}.

    A goal starts at a line "<abbreviation> 01-01: ..." and ends before its references, the
    next goal or the next chapter. Page headers and footers are left out. The Chinese
    translation writes a full-width colon, and sometimes no blank before the number.
    """
    lines = []
    pages = [page.split("\n") for page in text.split("\f")]
    header, pages_with_header = Counter(next((l.strip() for l in page if l.strip()), "")
                                        for page in pages).most_common(1)[0]
    for page in pages:
        filled = [i for i, line in enumerate(page) if line.strip()]
        furniture = set()
        if filled and pages_with_header > 1 and page[filled[0]].strip() == header:
            furniture.add(filled[0])
        if filled and page[filled[-1]].lstrip().startswith("©"):
            furniture.add(filled[-1])
        lines += [line for i, line in enumerate(page) if i not in furniture]

    start = re.compile(rf"^\s*{re.escape(abbreviation)}\s*(\d+)-(\d+)\s*(?:[\[(][^\])]*[\])])?\s*[:：]")
    chapter = re.compile(r"^\s*(\d+)\.\s+\S")
    # A list of learning goals at the beginning repeats the headings. Its entries follow each other
    # directly, at most a wrapped title lies between them, and each goal comes again later:
    # they are not the goals.
    lines = [line for line in lines if line.strip()]
    headings = [(i, tuple(int(n) for n in start.match(line).groups()))
                for i, line in enumerate(lines) if start.match(line)]
    last = {number: i for i, number in headings}
    listed = set()
    for n, (i, number) in enumerate(headings):
        next_is_close = n + 1 < len(headings) and headings[n + 1][0] - i <= 2
        ends_the_list = n > 0 and headings[n - 1][0] in listed and i - headings[n - 1][0] <= 2
        if last[number] > i and (next_is_close or ends_the_list):
            listed.add(i)

    goals, key = {}, None
    for i, line in enumerate(lines):
        heading = None if i in listed else start.match(line)
        if i in listed:
            key = None
        elif heading:
            key = (int(heading.group(1)), int(heading.group(2)))
            key = None if key in goals else key        # a goal is taken where it occurs first
            if key:
                goals[key] = [line.strip()]
        elif key:
            next_chapter = chapter.match(line)
            if line.strip() == references_title or (next_chapter and int(next_chapter.group(1)) == key[0] + 1):
                key = None
            else:
                goals[key].append(re.sub(r"^[•◦▪■○]\s*", "", line.strip()))
    return {key: " ".join(" ".join(parts).split()) for key, parts in goals.items()}


def ai_goals(ai_dir, lang):
    """The translated learning goals of docs-ai/: label and number of the goal, the bracket of
    its English heading ("previously LG 1-6"), its file, and the translation in one line."""
    goals = []
    for rel in tl.translated_files(ai_dir):
        groups, _ = tl.find_groups((ai_dir / rel).read_text(encoding="utf-8").splitlines())
        for group in groups:
            headings = (HEADING.match(line) for line in group.en.lines)
            goal = next((m for m in (LG_HEADING.match(h.group(2)) for h in headings if h) if m), None)
            block = group.translations.get(lang)
            if goal is None or block is None:
                continue
            lines = [line for line in tl.translation_text(block) if not COPIED.match(line)]
            text = " ".join(tl.plain_text(re.sub(r"^\s*(?:=+|\*+|-|\.+)\s+", "", line)) for line in lines)
            goals.append({"label": f"LG {goal.group(1)}", "number": tuple(int(n) for n in goal.group(1).split("-")),
                          "bracket": goal.group(2), "file": rel, "text": " ".join(text.split())})
    return goals


def match_goals(ai, human, earlier_numbering):
    """Pair the translated learning goals with those of a human translation.

    earlier_numbering: the human translation is older than the renumbering of the goals. A goal
    is then looked up by the numbers its English heading names in brackets ("previously LG 1-6").
    A goal marked as new has no counterpart. A goal without bracket is paired with the goal of
    the same number, unless that number belonged to a goal that moved elsewhere.
    Returns (rows, numbers of the human goals without counterpart). The rows are the goals with
    the human text and the similarity (None without counterpart), the most different first.
    """
    def earlier(goal):
        return [(int(a), int(b)) for a, b in re.findall(r"(\d+)-(\d+)", goal["bracket"] or "")]

    moved = {number for goal in ai for number in earlier(goal)} if earlier_numbering else set()
    rows, used = [], set()
    for goal in ai:
        numbers = [goal["number"]]
        if earlier_numbering:
            numbers = earlier(goal) if goal["bracket"] else [n for n in numbers if n not in moved]
        found = [number for number in numbers if number in human]
        used.update(found)
        text = " ".join(human[number] for number in found) if found else None
        rows.append({**goal, "human": text, "human_numbers": found,
                     "similarity": similarity(goal["text"], text) if found else None})
    rows.sort(key=lambda row: (row["similarity"] is not None, row["similarity"] or 0))
    return rows, sorted(number for number in human if number not in used)
