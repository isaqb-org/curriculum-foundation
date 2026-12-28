#!/usr/bin/env python3
"""Check the AI-supported translations in docs-ai/ against their English source.

In docs-ai/, each EN block is followed by its translations (ES, PT, ...).
Each translated block starts with a marker:

  // translation: ai | en-hash: 3f9a1c2e | vocab: 5d2e9f10 | reviewed: no

en-hash is the first 8 hex characters of the SHA-256 of the normalized EN block.
Block states:
  current           marker hash matches the EN block
  stale             EN block changed since translation (reviewed: no -> translate again)
  stale-reviewed    EN block changed, block was reviewed -> needs a reviewer, never overwritten
  missing           no block for this language
  no-marker         block exists but has no translation marker
  orphan            translation block without an EN block before it

The summary also counts the blocks corrected by hand: their marker starts with
"translation: ai-edited". They are translated again only when their EN block changes.

The script also warns when docs-ai/ is not in sync with docs/ (see sync-ai-sources.py),
when the list of learning goals (docs-ai/learning-objectives.adoc) is outdated,
and when docs-ai/ contains a Chinese character that the fonts in pdf-theme-cjk/fonts/ lack.

Options:
  --languages ES,PT   languages to check (default: the languages configured in
                      docs-ai/config/i18n-definitions.adoc)
  --list              list every block that is not current
  --json FILE         write the full result as JSON
  --lg-list           write docs-ai/learning-objectives.adoc (all configured languages)
  --strict            exit code 1 if anything is not current, in sync and up to date
  --docs DIR, --docs-ai DIR   use other directories

DE blocks in docs/ may carry "// en-hash: xxxxxxxx" (without "translation:") to track
their alignment with EN; they are reported with --languages DE.
"""
import argparse
import json
import re
import sys
from collections import Counter
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import translation_lib as tl  # noqa: E402

DE_HASH = re.compile(r"^\s*//\s*en-hash:\s*([0-9a-f]{8})\s*$")
STATES = ("current", "stale", "stale-reviewed", "missing", "no-marker", "invalid-marker", "orphan")


def de_states(docs_dir):
    """DE blocks of docs/: the n-th DE block belongs to the n-th EN block of the same file."""
    results = []
    for rel in tl.content_files(docs_dir):
        blocks = tl.find_blocks((docs_dir / rel).read_text(encoding="utf-8").splitlines())
        de_blocks = [b for b in blocks if b.lang == "DE"]
        for i, en in enumerate(b for b in blocks if b.lang == "EN"):
            expected = tl.en_hash(en.text)
            block = de_blocks[i] if i < len(de_blocks) else None
            found = next((m.group(1) for m in map(DE_HASH.match, block.lines) if m), None) if block else None
            if block is None:
                state = "missing"
            elif found is None:
                state = "no-marker"
            else:
                state = "current" if found == expected else "stale"
            results.append({
                "file": rel, "lang": "DE", "index": i, "state": state,
                "en_hash": expected, "marker_hash": found,
                "en_lines": [en.start + 1, en.end + 1],
                "block_lines": [block.start + 1, block.end + 1] if block else None,
                "reviewed": None,
            })
    return results


def main():
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("--languages")
    parser.add_argument("--list", action="store_true")
    parser.add_argument("--json")
    parser.add_argument("--lg-list", action="store_true")
    parser.add_argument("--strict", action="store_true")
    parser.add_argument("--docs", default=str(tl.DOCS_DIR))
    parser.add_argument("--docs-ai", default=str(tl.AI_DOCS_DIR))
    args = parser.parse_args()
    docs_dir, ai_dir = Path(args.docs), Path(args.docs_ai)

    configured = tl.ai_languages(ai_dir)
    langs = [l.strip().upper() for l in args.languages.split(",") if l.strip()] if args.languages else configured
    ai_langs = [l for l in langs if l not in ("DE", "EN")]

    results = tl.translation_states(ai_dir, ai_langs)
    if "DE" in langs:
        results += de_states(docs_dir)
    tree = {"DE": "docs"}
    for lang in langs:
        if lang == "EN":
            continue
        counts = Counter(r["state"] for r in results if r["lang"] == lang)
        total = sum(v for k, v in counts.items() if k != "orphan")
        reviewed = sum(1 for r in results if r["lang"] == lang and r["state"] == "current"
                       and tl.is_reviewed(r["reviewed"]))
        edited = sum(1 for r in results if r["lang"] == lang and r.get("translation") == tl.EDITED)
        parts = ", ".join(f"{counts[s]} {s}" for s in STATES if counts[s])
        print(f"{lang}: {total} blocks: {parts or 'none'}; {reviewed} reviewed"
              + (f", {edited} corrected by hand" if edited else ""))

    if args.list:
        for r in results:
            if r["state"] != "current":
                path = f"{tree.get(r['lang'], 'docs-ai')}/{r['file']}"
                where = f"{path}:{r['block_lines'][0]}" if r["block_lines"] else f"{path}:{r['en_lines'][0]} (EN)"
                problem = f"  ({r['problem']})" if r.get("problem") else ""
                print(f"  {r['lang']} {r['state']:<15} {where}{problem}")
    if args.json:
        Path(args.json).write_text(json.dumps(results, indent=1, ensure_ascii=False), encoding="utf-8")

    problems = [r for r in results if r["state"] != "current"]
    if ai_langs:
        sync = tl.sync_tree(docs_dir, ai_dir, write=False)
        for rel, number, line in sync.malformed:
            print(tl.malformed_message("docs-ai", rel, number, line))
        if not sync.in_sync:
            changed = len(sync.created) + len(sync.updated) + len(sync.blocked) + len({m[0] for m in sync.malformed})
            print(f"WARNING docs-ai/ is not in sync with docs/ ({changed} files differ, "
                  f"{len(sync.orphans)} without source, {len(sync.missing_includes)} missing includes): "
                  f"run sync-ai-sources.py")
            problems.append(sync)

        lg_list, lg_text = ai_dir / "learning-objectives.adoc", tl.lg_list_text(ai_dir, configured or ai_langs)
        if args.lg_list:
            lg_list.write_text(lg_text, encoding="utf-8")
            print(f"wrote the list of learning goals to docs-ai/{lg_list.name}")
        elif not lg_list.exists() or lg_list.read_text(encoding="utf-8") != lg_text:
            print(f"WARNING docs-ai/{lg_list.name} is outdated: run check-translations.py --lg-list")
            problems.append(lg_list)

        for rel, number, char in tl.characters_without_glyph(ai_dir):
            print(f"WARNING docs-ai/{rel}:{number} the fonts in pdf-theme-cjk/fonts/ have no character "
                  f"{char} (U+{ord(char):04X}): the PDF would show an empty box")
            problems.append(char)

    return 1 if args.strict and problems else 0


if __name__ == "__main__":
    sys.exit(main())
