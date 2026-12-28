#!/usr/bin/env python3
"""Translate the translations back into English with DeepL and compare them with the source.

Without native-speaking reviewers, this finds omissions and changed meaning: the lines whose
back-translation differs most from the English text come first in the report. A low value
is a reason to look at a line, not proof of an error; synonyms lower it as well.

The back-translation uses no glossary, so that a wrong term is not hidden.
Every run sends all translated text of the chosen languages to DeepL (about 40,000
characters per language). The API key is read ONLY from DEEPL_AUTH_KEY.

Writes one file per language: <report>/back-translation-<language>.tsv with the columns
similarity, file, english, back-translation, translation.

Options:
  --languages ES,PT   default: the languages configured in docs-ai/config/i18n-definitions.adoc
  --only PART ...     only files whose path contains one of the parts
  --report DIR        default: build/translation
  --threshold 0.6     lines below this similarity are counted in the summary
  --docs-ai DIR
"""
import argparse
import os
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import deepl_client as dc  # noqa: E402
import translation_engine as te  # noqa: E402
import translation_lib as tl  # noqa: E402


def main():
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("--languages")
    parser.add_argument("--only", nargs="*")
    parser.add_argument("--report", default=str(tl.REPO_ROOT / "build" / "translation"))
    parser.add_argument("--threshold", type=float, default=0.6)
    parser.add_argument("--docs", help=argparse.SUPPRESS)
    parser.add_argument("--docs-ai", default=str(tl.AI_DOCS_DIR))
    parser.add_argument("--vocabulary", help=argparse.SUPPRESS)
    args = parser.parse_args()
    ai_dir, report_dir = Path(args.docs_ai), Path(args.report)
    langs = ([l.strip().upper() for l in args.languages.split(",") if l.strip()] if args.languages
             else tl.ai_languages(ai_dir))

    try:
        client = dc.DeepLClient(os.environ.get("DEEPL_AUTH_KEY", ""), server_url=os.environ.get("DEEPL_SERVER_URL"))
    except dc.DeepLError as error:
        print(f"ERROR {error}")
        return 2

    report_dir.mkdir(parents=True, exist_ok=True)
    failed = False
    for lang in langs:
        translator = dc.DeepLTranslator(client, "EN-US", source_lang=tl.DEEPL_SOURCE.get(lang, lang))
        rows = []
        for rel in tl.translated_files(ai_dir):
            if args.only and not any(part in rel for part in args.only):
                continue
            groups, _ = tl.find_groups((ai_dir / rel).read_text(encoding="utf-8").splitlines())
            for group in groups:
                block = group.translations.get(lang)
                if block is None:
                    continue
                try:
                    compared = te.compare_with_back_translation(group.en.lines, tl.translation_text(block), translator)
                except te.TranslationError as error:
                    print(f"FAILED docs-ai/{rel} {lang}: {error}")
                    failed = True
                    continue
                except dc.DeepLError as error:
                    print(f"ERROR {error}")
                    return 2
                rows += [(row["similarity"], f"docs-ai/{rel}", row["en"], row["back"], row["translation"])
                         for row in compared]
        rows.sort()
        path = report_dir / f"back-translation-{lang.lower()}.tsv"
        lines = ["similarity\tfile\tenglish\tback-translation\ttranslation"]
        lines += ["\t".join([f"{value:.2f}"] + [text.replace("\t", " ") for text in texts]) for value, *texts in rows]
        path.write_text("\n".join(lines) + "\n", encoding="utf-8")
        average = sum(row[0] for row in rows) / len(rows) if rows else 0
        below = sum(1 for row in rows if row[0] < args.threshold)
        print(f"{lang}: {len(rows)} lines compared, average similarity {average:.2f}, "
              f"{below} below {args.threshold:.2f}; report: {path}")
    print(f"billed by DeepL: {client.billed_characters:,} characters")
    return 1 if failed else 0


if __name__ == "__main__":
    sys.exit(main())
