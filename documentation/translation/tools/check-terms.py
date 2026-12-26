#!/usr/bin/env python3
"""Check the terms of the translations against the reference vocabulary. Sends nothing.

Default: term use. Lists the translated blocks whose English text contains a vocabulary
term while the translation does not contain its counterpart, and the headings and table
cells that are exactly a vocabulary term but not its counterpart. The comparison tolerates
plural and gender endings; its findings are candidates, to be judged by a person:
either the block or the vocabulary is corrected.

--coverage: lists the terms of the English text that have no vocabulary entry: section and
learning goal titles, texts of glossary links, the items under "Relevant Terms".

See documentation/translation/translation-concept.adoc, section "Keeping the vocabularies
up to date".

Options:
  --languages ES,PT   default: the languages configured in docs-ai/config/i18n-definitions.adoc
  --coverage          report English terms without vocabulary entry instead
  --strict            exit code 1 if anything is reported
  --docs-ai DIR, --vocabulary DIR
"""
import argparse
import sys
from collections import Counter
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import translation_engine as te  # noqa: E402
import translation_lib as tl  # noqa: E402


def groups_of(ai_dir):
    for rel in tl.translated_files(ai_dir):
        groups, _ = tl.find_groups((ai_dir / rel).read_text(encoding="utf-8").splitlines())
        for group in groups:
            yield rel, group


def term_use(ai_dir, vocab_dir, langs):
    found = 0
    for lang in langs:
        check = tl.TermCheck(tl.glossary_entries(lang, vocab_dir)[0])
        vocabulary = tl.vocabulary_lookup(lang, vocab_dir)
        blocks, with_deviation, terms = 0, 0, Counter()
        for rel, group in groups_of(ai_dir):
            block = group.translations.get(lang)
            if block is None:
                continue
            blocks += 1
            deviations = te.vocabulary_deviations(group.en.lines, tl.translation_text(block), check, vocabulary)
            if not deviations:
                continue
            with_deviation += 1
            reviewed = " (reviewed)" if tl.is_reviewed(block.marker.get("reviewed")) else ""
            print(f"docs-ai/{rel} {lang}{reviewed}")
            for en, target in deviations:
                terms[f"{en} -> {target}"] += 1
                print(f"    {en} -> {target}")
        found += with_deviation
        print(f"{lang}: {with_deviation} of {blocks} blocks do not use {sum(terms.values())} terms as in the vocabulary")
        for term, count in terms.most_common(15):
            if count > 1:
                print(f"    {count} blocks: {term}")
    return found


def coverage(ai_dir, vocab_dir, langs):
    terms = {}
    for rel, group in groups_of(ai_dir):
        for term in tl.english_terms(group.en.lines):
            terms.setdefault(term, rel)
    found = 0
    for lang in langs:
        missing = tl.missing_terms(list(terms), tl.vocabulary_lookup(lang, vocab_dir))
        found += len(missing)
        print(f"{lang}: {len(missing)} of {len(terms)} English terms have no entry in en-{lang.lower()}.csv")
        for term in missing:
            print(f"    {term}    (docs-ai/{terms[term]})")
    return found


def main():
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("--languages")
    parser.add_argument("--coverage", action="store_true")
    parser.add_argument("--strict", action="store_true")
    parser.add_argument("--docs", help=argparse.SUPPRESS)
    parser.add_argument("--docs-ai", default=str(tl.AI_DOCS_DIR))
    parser.add_argument("--vocabulary", default=str(tl.VOCAB_DIR))
    args = parser.parse_args()
    ai_dir, vocab_dir = Path(args.docs_ai), Path(args.vocabulary)
    langs = ([l.strip().upper() for l in args.languages.split(",") if l.strip()] if args.languages
             else tl.ai_languages(ai_dir))

    found = (coverage if args.coverage else term_use)(ai_dir, vocab_dir, langs)
    return 1 if args.strict and found else 0


if __name__ == "__main__":
    sys.exit(main())
