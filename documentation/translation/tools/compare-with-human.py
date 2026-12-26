#!/usr/bin/env python3
"""Compare the AI-supported translation with a human translation, learning goal by learning goal.

Without native-speaking reviewers, the earlier human translations are the best reference
there is. The report shows both texts of every learning goal, the most different first.
The similarity counts the words both texts have in common, in order (1.00 = same words).
A low value is a reason to read both texts, not proof of an error: the human translation
may be older than the English text, and two good translations differ.

Sends nothing. Reads the PDFs in documentation/translation/sources/ with pdftotext (poppler).

Writes <report>/human-comparison-<language>.txt.

Options:
  --language ES        the language to compare (required)
  --human FILE         the human translation: PDF, or its text as written by pdftotext -layout (required)
  --numbering auto     how the goals are paired: current = by their number; earlier = by the number
                       they had before 2023 ("previously LG 1-6" in the English heading);
                       auto = earlier if the human translation numbers its goals 1-1, not 01-01
  --report DIR         default: build/translation
  --threshold 0.5      goals below this similarity are counted in the summary
  --docs-ai DIR, --vocabulary DIR
"""
import argparse
import re
import subprocess
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import translation_engine as te  # noqa: E402
import translation_lib as tl  # noqa: E402


def text_of(path):
    """The text of the human translation. Returns (text, error)."""
    if path.suffix.lower() != ".pdf":
        return path.read_text(encoding="utf-8"), None
    try:
        result = subprocess.run(["pdftotext", "-layout", str(path), "-"], capture_output=True, text=True)
    except FileNotFoundError:
        return None, "pdftotext is not installed (it is part of poppler)"
    return (result.stdout, None) if result.returncode == 0 else (None, result.stderr.strip())


def references_title(ai_dir, lang):
    """The title of the references of a learning goal, from the i18n definitions of docs-ai/."""
    path = ai_dir / "config" / "i18n-definitions.adoc"
    if path.exists():
        for block in tl.find_blocks(path.read_text(encoding="utf-8").splitlines()):
            for line in block.lines:
                if block.lang == lang and line.startswith(":references:"):
                    return line.split(":", 2)[2].strip()
    return None


def numbers(keys):
    return ", ".join(f"{chapter}-{number}" for chapter, number in keys)


def main():
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("--language", required=True)
    parser.add_argument("--human", required=True)
    parser.add_argument("--numbering", choices=("auto", "current", "earlier"), default="auto")
    parser.add_argument("--report", default=str(tl.REPO_ROOT / "build" / "translation"))
    parser.add_argument("--threshold", type=float, default=0.5)
    parser.add_argument("--docs", help=argparse.SUPPRESS)
    parser.add_argument("--docs-ai", default=str(tl.AI_DOCS_DIR))
    parser.add_argument("--vocabulary", default=str(tl.VOCAB_DIR))
    args = parser.parse_args()
    lang, human_path, ai_dir = args.language.upper(), Path(args.human), Path(args.docs_ai)

    text, error = text_of(human_path)
    if error:
        print(f"ERROR cannot read {human_path}: {error}")
        return 2
    abbreviation = tl.vocabulary_lookup(lang, Path(args.vocabulary)).get("LG", "LG")
    human = te.human_goals(text, abbreviation, references_title(ai_dir, lang))
    if not human:
        print(f"ERROR no learning goals found in {human_path} (looked for lines like '{abbreviation} 01-01: ...')")
        return 2
    earlier = args.numbering == "earlier" or (
        args.numbering == "auto" and not re.search(rf"^\s*{re.escape(abbreviation)}\s+0\d-", text, re.M))
    rows, unmatched = te.match_goals(te.ai_goals(ai_dir, lang), human, earlier)

    compared = [row for row in rows if row["similarity"] is not None]
    out = [f"Comparison of the AI-supported translation ({lang}) with the human translation {human_path.name}",
           "Learning goals are paired by their number." if not earlier else
           "Learning goals are paired by the number they had before the renumbering, as the English heading "
           "names it. A goal without such a note is paired with the goal of the same number, which may be "
           "another goal.",
           "similarity: share of words both texts have in common, in order. 1.00 = same words.",
           "A low value is a reason to read both texts, not proof of an error.", ""]
    for row in rows:
        if row["similarity"] is None:
            out += [f"{row['label']}   no counterpart in the human translation   docs-ai/{row['file']}",
                    f"AI:    {row['text']}", ""]
        else:
            out += [f"{row['label']}   similarity {row['similarity']:.2f}   docs-ai/{row['file']}   "
                    f"(human translation: {abbreviation} {numbers(row['human_numbers'])})",
                    f"AI:    {row['text']}", f"Human: {row['human']}", ""]
    if unmatched:
        out += ["Learning goals of the human translation without counterpart: " + numbers(unmatched), ""]
        out += [f"{abbreviation} {numbers([key])}: {human[key]}" for key in unmatched]

    report_dir = Path(args.report)
    report_dir.mkdir(parents=True, exist_ok=True)
    path = report_dir / f"human-comparison-{lang.lower()}.txt"
    path.write_text("\n".join(out) + "\n", encoding="utf-8")
    average = sum(row["similarity"] for row in compared) / len(compared) if compared else 0
    below = sum(1 for row in compared if row["similarity"] < args.threshold)
    print(f"{lang}: {len(compared)} learning goals compared with {human_path.name}, average similarity "
          f"{average:.2f}, {below} below {args.threshold:.2f}; {len(rows) - len(compared)} without counterpart, "
          f"{len(unmatched)} of the human translation without counterpart; report: {path}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
