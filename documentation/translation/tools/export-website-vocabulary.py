#!/usr/bin/env python3
"""Export the reference vocabularies for the curriculum website.

Writes docs/vocabulary-en-<lang>.csv from vocabulary/en-<lang>.csv, with the English
term, its translation and the status. Sources and internal notes are not published.
The pages docs/vocabulary-<lang>.adoc show these files as tables.

Run it after every change of a vocabulary, and commit the result.

Options:
  --check    change nothing; exit code 1 if a published file is missing or out of date
  --vocabulary DIR, --docs DIR   use other directories
"""
import argparse
import csv
import io
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import translation_lib as tl  # noqa: E402

LANGUAGE_NAMES = {"es": "Spanish", "it": "Italian", "pt": "Portuguese (Brazil)", "zh": "Chinese (simplified)"}
STATUS_LABELS = {"human": "human", "ai-proposed": "AI-proposed", "reviewed": "reviewed"}


def website_csv(lang, vocab_dir):
    out = io.StringIO()
    writer = csv.writer(out, lineterminator="\n")
    writer.writerow(["English", LANGUAGE_NAMES[lang], "Status"])
    for row in tl.read_vocabulary(lang, vocab_dir):
        if row["status"] not in STATUS_LABELS:
            raise ValueError(f"en-{lang}.csv: unknown status '{row['status']}' of '{row['en']}'")
        writer.writerow([row["en"], row["target"], STATUS_LABELS[row["status"]]])
    return out.getvalue()


def main():
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("--check", action="store_true")
    parser.add_argument("--vocabulary", default=str(tl.VOCAB_DIR))
    parser.add_argument("--docs", default=str(tl.DOCS_DIR))
    args = parser.parse_args()
    vocab_dir, docs_dir = Path(args.vocabulary), Path(args.docs)

    try:
        exports = {f"vocabulary-en-{lang.lower()}.csv": website_csv(lang.lower(), vocab_dir)
                   for lang in tl.vocabulary_languages(vocab_dir)}
    except ValueError as error:
        print(f"ERROR {error}")
        return 1

    outdated = False
    for name, text in exports.items():
        path = docs_dir / name
        if path.exists() and path.read_text(encoding="utf-8") == text:
            print(f"up to date  docs/{name}")
        elif args.check:
            print(f"ERROR docs/{name} is missing or out of date: run export-website-vocabulary.py")
            outdated = True
        else:
            path.write_text(text, encoding="utf-8")
            print(f"written  docs/{name}")
    return 1 if outdated else 0


if __name__ == "__main__":
    sys.exit(main())
