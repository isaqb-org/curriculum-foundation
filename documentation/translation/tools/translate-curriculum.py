#!/usr/bin/env python3
"""Translate the English blocks of docs-ai/ with DeepL.

A block is translated if it has no translation yet, if its English text changed, or if
the vocabulary changed and the translation no longer agrees with it. Reviewed blocks are
never changed: when their English text changed, they get an AI proposal as a comment.
A block corrected by hand (marker "translation: ai-edited") is translated again only when
its English text changed; the run names it, because the corrections are replaced.
See documentation/translation/translation-concept.adoc, section "Translating with DeepL".

Before a run:
  python3 sync-ai-sources.py                                   # docs-ai/ in sync with docs/
  python3 export-deepl-glossary.py --upload                    # glossary at DeepL up to date

The API key is read ONLY from the environment variable DEEPL_AUTH_KEY. It is never printed.

Options:
  --languages ES,PT   default: the languages configured in docs-ai/config/i18n-definitions.adoc
  --dry-run           send nothing, change nothing: list the blocks and count the characters
  --only PART ...     only files whose path contains one of the parts, e.g. --only 01-basics
  --limit N           stop after N blocks, for a first trial
  --again             also translate the current blocks again, e.g. after a change of the tools.
                      Reviewed blocks and blocks corrected by hand are not changed.
                      Combine it with --only.
  --glossary-name NAME, --docs DIR, --docs-ai DIR, --vocabulary DIR
"""
import argparse
import os
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import deepl_client as dc  # noqa: E402
import translation_engine as te  # noqa: E402
import translation_lib as tl  # noqa: E402


def glossary_problems(client, glossary, name, entries_by_lang):
    """Is the glossary at DeepL the local vocabulary, entry by entry? Returns the reasons why not.

    The markers record the local vocabulary. A block must not get that record when DeepL
    translated it with other terms, for example because a corrected term was not uploaded.
    """
    if glossary is None:
        return [f"DeepL has no glossary named {name!r}"]
    dictionaries = {str(d.get("target_lang")).lower() for d in glossary.get("dictionaries", [])
                    if str(d.get("source_lang", "en")).lower() == "en"}
    problems = []
    for lang, entries in entries_by_lang.items():
        code = tl.GLOSSARY_TARGET.get(lang.lower(), lang.lower())
        if code not in dictionaries:
            problems.append(f"the glossary {name!r} has no dictionary en -> {code}")
            continue
        at_deepl = client.glossary_entries(glossary["glossary_id"], "en", code)
        differing = sorted(en for en in set(entries) | set(at_deepl) if entries.get(en) != at_deepl.get(en))
        if differing:
            examples = "; ".join(f"{en!r}: local {entries.get(en)!r}, DeepL {at_deepl.get(en)!r}"
                                 for en in differing[:5])
            problems.append(f"the dictionary en -> {code} at DeepL differs from the local vocabulary "
                            f"in {len(differing)} entries, for example {examples}")
    return problems


def usage_text(usage):
    return f"{usage.get('character_count', 0):,} of {usage.get('character_limit', 0):,} characters"


def main():
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("--languages")
    parser.add_argument("--dry-run", action="store_true")
    parser.add_argument("--only", nargs="*")
    parser.add_argument("--limit", type=int)
    parser.add_argument("--again", action="store_true")
    parser.add_argument("--glossary-name", default=tl.GLOSSARY_NAME)
    parser.add_argument("--docs", default=str(tl.DOCS_DIR))
    parser.add_argument("--docs-ai", default=str(tl.AI_DOCS_DIR))
    parser.add_argument("--vocabulary", default=str(tl.VOCAB_DIR))
    args = parser.parse_args()
    docs_dir, ai_dir, vocab_dir = Path(args.docs), Path(args.docs_ai), Path(args.vocabulary)

    configured = tl.ai_languages(ai_dir)
    langs = [l.strip().upper() for l in args.languages.split(",") if l.strip()] if args.languages else configured
    langs = [l for l in langs if l not in ("DE", "EN")]
    if not langs:
        print("ERROR no languages: docs-ai/config/i18n-definitions.adoc has no language blocks")
        return 2

    sync = tl.sync_tree(docs_dir, ai_dir, write=False)
    for rel, number, line in sync.malformed:
        print(tl.malformed_message("docs-ai", rel, number, line))
    if sync.malformed:
        print("ERROR nothing was translated: correct the lines above first")
        return 2
    if not sync.in_sync:
        print("ERROR docs-ai/ is not in sync with docs/: run sync-ai-sources.py first")
        return 2

    entries_by_lang, problems = {}, []
    for lang in langs:
        entries_by_lang[lang], found = tl.glossary_entries(lang, vocab_dir)
        problems += found
    if problems:
        for problem in problems:
            print(f"ERROR {problem}")
        return 2

    client, glossary_id = None, None
    if not args.dry_run:
        try:
            client = dc.DeepLClient(os.environ.get("DEEPL_AUTH_KEY", ""), server_url=os.environ.get("DEEPL_SERVER_URL"))
            glossary = client.find_glossary(args.glossary_name)
            problems = glossary_problems(client, glossary, args.glossary_name, entries_by_lang)
            if problems:
                for problem in problems:
                    print(f"ERROR {problem}")
                print(f"Run export-deepl-glossary.py --upload --languages {','.join(l.lower() for l in langs)} first.")
                return 2
            glossary_id = glossary["glossary_id"]
            print(f"DeepL usage before the run: {usage_text(client.usage())}")
        except dc.DeepLError as error:
            print(f"ERROR {error}")
            return 2

    languages = []
    for lang in langs:
        fingerprint = tl.vocabulary_fingerprint(lang, vocab_dir)
        translator = dc.DeepLTranslator(client, tl.DEEPL_TARGET.get(lang, lang), glossary_id) if client else None
        languages.append(te.Language(lang, tl.vocabulary_lookup(lang, vocab_dir), entries_by_lang[lang],
                                     fingerprint, translator))
        print(f"{lang}: vocabulary {fingerprint}, {len(entries_by_lang[lang])} glossary entries")

    report = te.translate_tree(ai_dir, languages, dry_run=args.dry_run, only=args.only, limit=args.limit, again=args.again)

    would = "would be " if args.dry_run else ""
    for rel, lang in report.translated:
        print(f"{would}translated  docs-ai/{rel} {lang}")
    for rel, lang in report.proposed:
        print(f"{would}proposed    docs-ai/{rel} {lang} (reviewed block: not changed, AI proposal added as comment)")
    for rel, lang in report.remarked:
        print(f"{would}re-marked   docs-ai/{rel} {lang} (agrees with the new vocabulary, not sent)")
    for rel, lang in report.corrections_replaced:
        print(f"NOTE        docs-ai/{rel} {lang} was corrected by hand and its English text changed: "
              f"the corrections {'would be' if args.dry_run else 'are'} replaced, see the previous version (git diff)")
    for rel, lang, error in report.failed:
        print(f"FAILED      docs-ai/{rel} {lang}: {error}")
    for rel, lang, problem in report.invalid:
        print(f"INVALID     docs-ai/{rel} {lang}: {problem}. The block was not changed: correct its marker by hand.")
    if report.stopped:
        print(f"ERROR the run stopped: {report.stopped}")

    print(f"{len(report.translated)} translated, {len(report.proposed)} proposals for reviewed blocks, "
          f"{len(report.remarked)} markers updated, {len(report.failed)} failed, "
          f"{len(report.invalid)} with an invalid marker")
    if args.dry_run:
        print(f"nothing was sent or changed; a run would send {report.characters:,} characters")
        return 0

    (ai_dir / "learning-objectives.adoc").write_text(tl.lg_list_text(ai_dir, configured or langs), encoding="utf-8")
    print(f"characters sent: {report.characters:,}, billed by DeepL: {client.billed_characters:,}")
    try:
        print(f"DeepL usage after the run: {usage_text(client.usage())}")
    except dc.DeepLError as error:
        print(f"WARNING could not read the usage: {error}")
    return 1 if report.failed or report.stopped or report.invalid else 0


if __name__ == "__main__":
    sys.exit(main())
