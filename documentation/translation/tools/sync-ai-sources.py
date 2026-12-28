#!/usr/bin/env python3
"""Bring docs-ai/ in line with docs/.

docs/ holds the curriculum in German and English, maintained by the FLWG.
docs-ai/ mirrors it for the AI-supported translations: every content file is
copied without its DE block, and each EN block is followed by its translations
(ES, PT, ...), see documentation/translation/translation-concept.adoc.

This script copies the current EN text and the untagged lines from docs/ to
docs-ai/. Translation blocks in docs-ai/ stay as they are. When their EN block
changed, their marker no longer matches it, and check-translations.py reports
them as stale.

Run it after every change of the EN text in docs/. It is not part of the build;
the build only warns when docs-ai/ is not in sync.

Never touched: the files that exist only in docs-ai/ (main document, config/,
notice page, README, list of learning goals).

Options:
  --check    change nothing; exit code 1 if docs-ai/ is not in sync with docs/
  --prune    delete docs-ai files without a source in docs/, and drop reviewed
             translations whose EN block no longer exists
  --docs DIR, --docs-ai DIR   use other directories
"""
import argparse
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import translation_lib as tl  # noqa: E402


def main():
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("--check", action="store_true")
    parser.add_argument("--prune", action="store_true")
    parser.add_argument("--docs", default=str(tl.DOCS_DIR))
    parser.add_argument("--docs-ai", default=str(tl.AI_DOCS_DIR))
    args = parser.parse_args()
    docs_dir, ai_dir = Path(args.docs), Path(args.docs_ai)

    report = tl.sync_tree(docs_dir, ai_dir, write=not args.check, prune=args.prune)

    would = "would be " if args.check else ""
    for rel in report.created:
        print(f"{would}created  docs-ai/{rel}")
    for rel in report.updated:
        print(f"{would}updated  docs-ai/{rel}")
    for rel, dropped in report.dropped:
        if rel in report.blocked:
            continue
        reviewed = f" (reviewed: {dropped['reviewed']})" if tl.is_reviewed(dropped["reviewed"]) else ""
        print(f"WARNING docs-ai/{rel}: {dropped['lang']} translation {would}dropped, "
              f"its EN block no longer exists{reviewed}")
    for rel in report.blocked:
        print(f"ERROR docs-ai/{rel}: not updated. A translation that is reviewed or has no valid marker "
              f"would be dropped because its EN block no longer exists. Move the text by hand, "
              f"or use --prune to drop it.")
    for rel, number, line in report.malformed:
        print(tl.malformed_message("docs-ai", rel, number, line))
    for rel in sorted({rel for rel, _, _ in report.malformed}):
        print(f"ERROR docs-ai/{rel}: not updated, see above.")
    for rel in report.orphans:
        if args.prune and not args.check:
            print(f"deleted  docs-ai/{rel}")
        else:
            print(f"ERROR docs-ai/{rel} has no source in docs/. Use --prune to delete it.")
    for rel in report.missing_includes:
        print(f"ERROR docs-ai/{tl.MAIN_DOCUMENT} does not include {rel}, but docs/{tl.MAIN_DOCUMENT} does. "
              f"Add the include by hand.")

    print(f"{len(report.created)} created, {len(report.updated)} updated, {len(report.unchanged)} unchanged")
    if args.check:
        if not report.in_sync:
            print("docs-ai/ is not in sync with docs/: run sync-ai-sources.py")
        return 0 if report.in_sync else 1
    unresolved = (report.blocked or report.malformed or report.missing_includes
                  or (report.orphans and not args.prune))
    return 1 if unresolved else 0


if __name__ == "__main__":
    sys.exit(main())
