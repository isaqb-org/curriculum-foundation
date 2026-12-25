#!/usr/bin/env python3
"""Export the reference vocabularies as a DeepL glossary.

Without --upload (default): writes one TSV file per language to build/deepl/,
so the result can be inspected. Nothing is sent anywhere.

With --upload: creates or updates the DeepL v3 glossary (default name
"iSAQB CPSA Foundation"), one dictionary per language pair, and prints its id.

The API key is read ONLY from the environment variable DEEPL_AUTH_KEY.
Keys ending in ":fx" use the DeepL API Free endpoint. The key is never printed.

Rules applied (DeepL requirements, see translation-concept.adoc):
- entries in vocabulary/deepl-exclude.txt are not exported
- keep-as-is.csv terms are exported as identical pairs for every language
- duplicate EN terms, empty fields, surrounding whitespace, control characters
  and phrases over 1024 bytes are refused

Usage:
  python3 export-deepl-glossary.py [--languages es,pt] [--out DIR]
  python3 export-deepl-glossary.py --upload [--languages es,pt] [--name NAME]
"""
import argparse
import os
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import deepl_client as dc  # noqa: E402
import translation_lib as tl  # noqa: E402


def main():
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("--languages", help="comma-separated, default: all vocabularies")
    parser.add_argument("--out", default=str(tl.REPO_ROOT / "build" / "deepl"), help="output directory for TSV files")
    parser.add_argument("--upload", action="store_true", help="create or update the DeepL glossary")
    parser.add_argument("--name", default=tl.GLOSSARY_NAME, help="glossary name")
    args = parser.parse_args()

    langs = [l.strip().lower() for l in args.languages.split(",")] if args.languages else tl.vocabulary_languages()

    out = Path(args.out)
    out.mkdir(parents=True, exist_ok=True)
    dictionaries, all_problems = [], []
    for lang in langs:
        entries, problems = tl.glossary_entries(lang)
        all_problems += problems
        tsv = tl.glossary_tsv(entries)
        (out / f"en-{lang}.tsv").write_text(tsv + "\n", encoding="utf-8")
        print(f"en-{lang}: {len(entries)} entries, fingerprint {tl.vocabulary_fingerprint(lang)} -> {out / f'en-{lang}.tsv'}")
        dictionaries.append({"source_lang": "en", "target_lang": tl.GLOSSARY_TARGET.get(lang, lang),
                             "entries": tsv, "entries_format": "tsv"})

    for p in all_problems:
        print(f"ERROR {p}")
    if all_problems:
        return 1

    if args.upload:
        try:
            client = dc.DeepLClient(os.environ.get("DEEPL_AUTH_KEY", ""), server_url=os.environ.get("DEEPL_SERVER_URL"))
            glossary_id = client.upload_glossary(args.name, dictionaries)
        except dc.DeepLError as error:
            print(f"ERROR {error}")
            return 1
        print(f"uploaded {len(dictionaries)} dictionaries to the DeepL glossary {args.name!r}: {glossary_id}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
