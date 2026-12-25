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
import json
import os
import sys
import urllib.error
import urllib.request
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import translation_lib as tl  # noqa: E402

DEFAULT_NAME = "iSAQB CPSA Foundation"

# Glossary target codes. A dictionary with a base code (e.g. "pt") applies to
# all variants (pt-BR, pt-PT) according to the DeepL v3 documentation, which
# avoids the documented uncertainty about variant-specific glossaries.
GLOSSARY_TARGET = {"es": "es", "pt": "pt", "it": "it", "zh": "zh"}


def build_entries(lang, keep, exclude):
    entries, problems = {}, []
    for row in tl.read_vocabulary(lang):
        en, target = row["en"], row["target"]
        if en in exclude:
            continue
        entries_problem = check_phrase(en) or check_phrase(target)
        if entries_problem:
            problems.append(f"en-{lang}.csv: {en!r}: {entries_problem}")
            continue
        if en in entries:
            problems.append(f"en-{lang}.csv: duplicate {en!r}")
            continue
        entries[en] = target
    for term in keep:
        entries.setdefault(term, term)
    return entries, problems


def check_phrase(value):
    if not value:
        return "empty"
    if value != value.strip():
        return "surrounding whitespace"
    if any(ord(c) < 32 for c in value):
        return "control character"
    if len(value.encode("utf-8")) > 1024:
        return "longer than 1024 bytes"
    return None


def to_tsv(entries):
    return "\n".join(f"{en}\t{target}" for en, target in sorted(entries.items(), key=lambda e: e[0].lower()))


# --------------------------------------------------------------------------
# DeepL API

def api_base(key):
    return "https://api-free.deepl.com" if key.endswith(":fx") else "https://api.deepl.com"


def call(method, url, key, body=None):
    data = json.dumps(body).encode("utf-8") if body is not None else None
    req = urllib.request.Request(url, data=data, method=method)
    req.add_header("Authorization", f"DeepL-Auth-Key {key}")
    req.add_header("User-Agent", "isaqb-curriculum-translation-tools/1.0")
    if data is not None:
        req.add_header("Content-Type", "application/json")
    try:
        with urllib.request.urlopen(req, timeout=60) as resp:
            raw = resp.read()
            return json.loads(raw) if raw else {}
    except urllib.error.HTTPError as e:
        detail = e.read().decode("utf-8", "replace")[:500]
        sys.exit(f"DeepL API error {e.code} on {method} {url.split('?')[0]}: {detail}")


def upload(name, dictionaries, key):
    base = api_base(key)
    existing = call("GET", f"{base}/v3/glossaries", key).get("glossaries", [])
    match = [g for g in existing if g.get("name") == name]
    if len(match) > 1:
        sys.exit(f"Several DeepL glossaries named {name!r} exist; delete the extra ones first.")
    if not match:
        result = call("POST", f"{base}/v3/glossaries", key, {"name": name, "dictionaries": dictionaries})
        print(f"created glossary {name!r}: {result.get('glossary_id')}")
        return result.get("glossary_id")
    glossary_id = match[0]["glossary_id"]
    for d in dictionaries:
        call("PUT", f"{base}/v3/glossaries/{glossary_id}/dictionaries", key, d)
        print(f"replaced dictionary {d['source_lang']}->{d['target_lang']} ({d['entries'].count(chr(10)) + 1} entries)")
    print(f"updated glossary {name!r}: {glossary_id}")
    return glossary_id


def main():
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("--languages", help="comma-separated, default: all vocabularies")
    parser.add_argument("--out", default=str(tl.REPO_ROOT / "build" / "deepl"), help="output directory for TSV files")
    parser.add_argument("--upload", action="store_true", help="create or update the DeepL glossary")
    parser.add_argument("--name", default=DEFAULT_NAME, help="glossary name")
    args = parser.parse_args()

    langs = [l.strip().lower() for l in args.languages.split(",")] if args.languages else tl.vocabulary_languages()
    keep = tl.read_keep_as_is()
    exclude = tl.read_term_list(tl.VOCAB_DIR / "deepl-exclude.txt")

    out = Path(args.out)
    out.mkdir(parents=True, exist_ok=True)
    dictionaries, all_problems = [], []
    for lang in langs:
        entries, problems = build_entries(lang, keep, exclude)
        all_problems += problems
        tsv = to_tsv(entries)
        (out / f"en-{lang}.tsv").write_text(tsv + "\n", encoding="utf-8")
        print(f"en-{lang}: {len(entries)} entries -> {out / f'en-{lang}.tsv'}")
        dictionaries.append({"source_lang": "en", "target_lang": GLOSSARY_TARGET.get(lang, lang),
                             "entries": tsv, "entries_format": "tsv"})

    for p in all_problems:
        print(f"ERROR {p}")
    if all_problems:
        return 1

    if args.upload:
        key = os.environ.get("DEEPL_AUTH_KEY", "").strip()
        if not key:
            sys.exit("DEEPL_AUTH_KEY is not set (see translation-concept.adoc, section API key handling).")
        upload(args.name, dictionaries, key)
    return 0


if __name__ == "__main__":
    sys.exit(main())
