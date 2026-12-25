#!/usr/bin/env python3
"""Check the reference vocabularies in documentation/translation/vocabulary/.

Checks every en-<lang>.csv file for:
- header row "en,<lang>,status,source,note"
- 5 columns per row, no empty en/target field
- no leading/trailing whitespace, no control characters (DeepL rule)
- phrases at most 1024 UTF-8 bytes (DeepL rule)
- unique en terms (DeepL refuses duplicates)
- valid status (human, ai-proposed, reviewed); source given for human entries
- no overlap with keep-as-is.csv

Also reports EN terms that occur in one language file but not in another.

Usage: python3 check-vocabulary.py [vocabulary-dir]
Exit code 1 if any error was found.
"""
import csv
import sys
from pathlib import Path

STATUSES = {"human", "ai-proposed", "reviewed"}
MAX_BYTES = 1024


def bad_text(value):
    if value != value.strip():
        return "leading/trailing whitespace"
    if any(ord(c) < 32 or c in "\u2028\u2029" for c in value):
        return "control character or newline"
    if len(value.encode("utf-8")) > MAX_BYTES:
        return f"longer than {MAX_BYTES} bytes"
    return None


def read_keep_as_is(vocab_dir, errors):
    path = vocab_dir / "keep-as-is.csv"
    if not path.exists():
        return set()
    with path.open(encoding="utf-8", newline="") as f:
        rows = list(csv.reader(f))
    if not rows or rows[0] != ["term", "note"]:
        errors.append(f"{path.name}: header must be 'term,note'")
        return set()
    terms = set()
    for n, row in enumerate(rows[1:], start=2):
        if len(row) != 2 or not row[0]:
            errors.append(f"{path.name}:{n}: expected 2 columns with a term")
            continue
        problem = bad_text(row[0])
        if problem:
            errors.append(f"{path.name}:{n}: term {row[0]!r}: {problem}")
        if row[0] in terms:
            errors.append(f"{path.name}:{n}: duplicate term {row[0]!r}")
        terms.add(row[0])
    return terms


def check_language_file(path, keep, errors, warnings):
    lang = path.stem.split("-", 1)[1]
    with path.open(encoding="utf-8", newline="") as f:
        rows = list(csv.reader(f))
    expected = ["en", lang, "status", "source", "note"]
    if not rows or rows[0] != expected:
        errors.append(f"{path.name}: header must be {','.join(expected)!r}")
        return lang, set()
    seen = {}
    counts = {s: 0 for s in STATUSES}
    for n, row in enumerate(rows[1:], start=2):
        if len(row) != 5:
            errors.append(f"{path.name}:{n}: expected 5 columns, got {len(row)}")
            continue
        en, target, status, source, _note = row
        for name, value in (("en", en), (lang, target)):
            if not value:
                errors.append(f"{path.name}:{n}: empty {name}")
                continue
            problem = bad_text(value)
            if problem:
                errors.append(f"{path.name}:{n}: {name} {value!r}: {problem}")
        if en in seen:
            errors.append(f"{path.name}:{n}: duplicate en {en!r} (first in line {seen[en]})")
        seen.setdefault(en, n)
        if status not in STATUSES:
            errors.append(f"{path.name}:{n}: invalid status {status!r}")
        else:
            counts[status] += 1
        if status == "human" and not source:
            errors.append(f"{path.name}:{n}: status human needs a source")
        if en in keep:
            warnings.append(f"{path.name}:{n}: {en!r} is also in keep-as-is.csv")
    summary = ", ".join(f"{counts[s]} {s}" for s in sorted(STATUSES))
    print(f"{path.name}: {len(seen)} terms ({summary})")
    return lang, set(seen)


def main():
    vocab_dir = Path(sys.argv[1]) if len(sys.argv) > 1 else Path(__file__).resolve().parent.parent / "vocabulary"
    errors, warnings = [], []
    keep = read_keep_as_is(vocab_dir, errors)
    print(f"keep-as-is.csv: {len(keep)} terms")
    terms = {}
    for path in sorted(vocab_dir.glob("en-*.csv")):
        lang, en_terms = check_language_file(path, keep, errors, warnings)
        terms[lang] = en_terms
    all_terms = set().union(*terms.values()) if terms else set()
    for lang, en_terms in sorted(terms.items()):
        missing = sorted(all_terms - en_terms)
        if missing:
            warnings.append(f"en-{lang}.csv: {len(missing)} EN terms only in other languages, e.g. {', '.join(missing[:5])}")
    for w in warnings:
        print(f"WARNING {w}")
    for e in errors:
        print(f"ERROR {e}")
    print(f"{len(errors)} errors, {len(warnings)} warnings")
    return 1 if errors else 0


if __name__ == "__main__":
    sys.exit(main())
