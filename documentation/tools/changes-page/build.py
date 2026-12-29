#!/usr/bin/env python3
"""Generate the interactive page "What changed from 2025.1 to 2027.1" (docs/static/changes-2025-2027.html).

Usage (from the repository root):
    python3 documentation/tools/changes-page/build.py           # write the page
    python3 documentation/tools/changes-page/build.py --check   # only check that the committed page is current

One source for both views: the mapping comes from documentation/tools/mapping-2025-2027.py,
titles, R-levels, times and wording come from the .adoc files (2027.1) and the git tag
2025.1-rev2 (2025.1). The result is a single file without external requests.

The page is committed, because the release build has no git tags to compare with.
No dependencies beyond the Python standard library and git.
"""
import base64, difflib, glob, importlib.util, json, pathlib, re, sys

HERE = pathlib.Path(__file__).parent
OUT = pathlib.Path("docs/static/changes-2025-2027.html")

spec = importlib.util.spec_from_file_location("mapping", HERE.parent / "mapping-2025-2027.py")
mapping = importlib.util.module_from_spec(spec); spec.loader.exec_module(mapping)

# German wording of the short notes and Intermediate topics in the mapping script
DE = {
 "+ write explicit specifications (R2)": "+ explizite Spezifikationen schreiben (R2)",
 "− global analysis, model-based design": "− globale Analyse, modellbasierter Entwurf",
 "DRY R3 → R2; − SOLID as a block": "DRY R3 → R2; − SOLID als Block",
 "− possibilities to reduce coupling": "− Möglichkeiten zur Reduktion von Kopplung",
 "− implementation approaches (R3)": "− Implementierungsansätze (R3)",
 "Dependency Injection, Adapter, Facade now R1": "Dependency Injection, Adapter, Facade jetzt R1",
 "− harmonise contributions (R1)": "− Beiträge vereinheitlichen (R1)",
 "read + create UML, choose notation (R2)": "UML lesen + erstellen, Notation auswählen (R2)",
 "+ technical details in building block view": "+ technische Details in der Bausteinsicht",
 "now R2 (arc42, C4); − ISO 42010": "jetzt R2 (arc42, C4); − ISO 42010",
 "was 03-10": "bisher 03-10", "was 06-01": "bisher 06-01", "was 06-02": "bisher 06-02",
 "Role of architects among other stakeholders": "Rolle von Architekt:innen gegenüber anderen Stakeholdern",
 "Domain-Driven Design, evolutionary architecture": "Domain-Driven Design, evolutionäre Architektur",
 "Liskov substitution, expect errors": "Liskovsches Substitutionsprinzip, Fehler erwarten",
 "Approaches for remote service interfaces": "Ansätze für Remote-Service-Schnittstellen",
 "Microservices, CQRS, Broker, Ports & Adapters, MVC, …": "Microservices, CQRS, Broker, Ports & Adapters, MVC, …",
 "Proxy pattern": "Proxy-Muster", "Software deployment": "Software-Deployment", "Distributed systems": "Verteilte Systeme",
}
# Former LGs whose content went into an LG with another number: compared together
MERGED = {"03-08": ["03-08", "03-09"]}
REPLACED = {"01-07": "section-5", "03-09": "03-08"}

def both(text):
    if not text: return None
    if text not in DE: sys.exit(f"German wording missing in {__file__}: {text!r}")
    return {"en": text, "de": DE[text]}

def region(source, lang):
    return "\n".join(re.findall(rf"^// *tag::{lang}\[\]\s*$(.*?)^// *end::{lang}\[\]\s*$", source, re.M | re.S))

def plain(text, lang):
    lg = "LZ" if lang == "DE" else "LG"
    text = text.replace("{nbsp}", "\u00a0")
    text = re.sub(r"\{glossary_url\}[\w-]+\[([^\]]*)\]", r"\1", text)
    text = re.sub(r"(?:link:|https?://)\S*?\[([^\]]*)\]", r"\1", text)
    text = re.sub(r"<<LG-(\d\d-\d\d)[^>]*>>", rf"{lg} \1", text)
    text = re.sub(r"<<[^>,]+,([^>]+)>>", r"\1", text)
    text = re.sub(r"<<([^>]+)>>", r"[\1]", text)
    text = re.sub(r"\*\*(.+?)\*\*", r"\1", text)
    text = re.sub(r"(?<![\w*])\*(\S(?:[^*]*\S)?)\*(?![\w*])", r"\1", text)
    text = re.sub(r"(?<!\w)_(\S(?:[^_]*\S)?)_(?!\w)", r"\1", text)
    return re.sub(r"[ \t\n]+", " ", text).strip()

def items(body, lang):
    """Split the text of an LG into [depth, text]; depth 0 is a paragraph."""
    result, current = [], None
    for line in body.split("\n"):
        s = line.strip()
        if s.startswith("//") or re.match(r"^(\[.*\]|\|===|ifdef.*|endif.*)$", s): continue
        if not s: current = None; continue
        bullet = re.match(r"^(\*+|-) +(.*)", s)
        cell = re.match(r"^\| *(.*)", s)
        if bullet: current = [len(bullet[1]) if bullet[1] != "-" else 1, bullet[2]]; result.append(current)
        elif cell: current = [1, cell[1]]; result.append(current)
        elif current: current[1] += " " + s
        else: current = [0, s]; result.append(current)
    return [[d, plain(t, lang)] for d, t in result if t.strip()]

def read_curriculum(sources):
    """{LG number: {lang: (title, items)}} and {section number: {lang: (name, teaching, exercises)}}"""
    lgs, sections = {}, {}
    for path, source in sources:
        for lang in ("DE", "EN"):
            text = region(source, lang)
            heading = re.search(r"^=+ L[GZ] (\d\d-\d\d)[^:\n]*: *(.+?) *\((R[^)]*)\) *$", text, re.M)
            if heading and "/LG-" in path:
                lgs.setdefault(heading[1], {})[lang.lower()] = (heading[2], items(text[heading.end():], lang))
            time = re.search(r"^\| *(?:Dauer|Lehrzeit|Duration|Teaching time): *(\d+)[^|]*\| *[^:|]*: *(\d+)?", text, re.M)
            if time:
                name = re.search(r"^== (.+)$", text, re.M)[1]
                sections.setdefault(re.search(r"docs/0(\d)", path)[1], {})[lang.lower()] = (name, int(time[1]), int(time[2] or 0))
    return lgs, sections

def norm(text): return re.sub(r"\W+", " ", re.sub(r"\[\w+\]", "", text)).lower().strip()

def words(old, new):
    a, b = re.findall(r"\S+\s*", old), re.findall(r"\S+\s*", new)
    out = []
    for op, i, j, k, m in difflib.SequenceMatcher(None, [w.strip() for w in a], [w.strip() for w in b], autojunk=False).get_opcodes():
        if op == "equal": out.append(["=", "".join(b[k:m])])
        else:
            if i < j: out.append(["-", "".join(a[i:j])])
            if k < m: out.append(["+", "".join(b[k:m])])
    return out

def compare(old, new):
    """Rows of [kind, old depth, new depth, text or word segments]; kind: = same, ~ changed, - removed, + added,
    < and > same wording at another position (old and new place)."""
    rows = []
    a, b = [norm(t) for _, t in old], [norm(t) for _, t in new]
    for op, i, j, k, m in difflib.SequenceMatcher(None, a, b, autojunk=False).get_opcodes():
        if op == "equal":
            rows += [["=", old[x][0], new[y][0], new[y][1]] for x, y in zip(range(i, j), range(k, m))]
            continue
        y = k
        for x in range(i, j):
            scores = [(difflib.SequenceMatcher(None, a[x], b[z]).ratio(), -z) for z in range(y, m)]
            best = max(scores, default=(0, 0))
            if best[0] >= 0.6:
                z = -best[1]
                rows += [["+", None, new[q][0], new[q][1]] for q in range(y, z)]
                rows.append(["~", old[x][0], new[z][0], words(old[x][1], new[z][1])])
                y = z + 1
            else: rows.append(["-", old[x][0], None, old[x][1]])
        rows += [["+", None, new[q][0], new[q][1]] for q in range(y, m)]
    for gone in (r for r in rows if r[0] == "-"):
        twin = next((r for r in rows if r[0] == "+" and norm(r[3]) == norm(gone[3])), None)
        if twin: gone[0], twin[0] = "<", ">"
    return rows

def build():
    errors, _, _ = mapping.check()
    if errors: sys.exit("Mapping does not match the curriculum:\n  " + "\n  ".join(errors))
    old_paths = [p for p in mapping.git("ls-tree", "-r", "--name-only", mapping.OLD_TAG, "docs").split() if re.match(r"docs/0[1-6]-.*\.adoc$", p)]
    old, old_sections = read_curriculum((p, mapping.git("show", f"{mapping.OLD_TAG}:{p}")) for p in old_paths)
    new, new_sections = read_curriculum((p, open(p, encoding="utf-8").read()) for p in sorted(glob.glob("docs/0[1-7]-*/*.adoc")))
    data = []
    for so, _, sn, _, rows in mapping.SECTIONS:
        section = {"old": so and {"n": so[0], **{l: v[0] for l, v in old_sections[so[0]].items()}, "t": old_sections[so[0]]["en"][1:]},
                   "new": sn and {"n": sn[0], **{l: v[0] for l, v in new_sections[sn[0]].items()}, "t": new_sections[sn[0]]["en"][1:]},
                   "rows": []}
        for num, _, level, status, target, inter in rows:
            row = {"status": ("removed" if status == "x" else "intermediate" if status == "g" else "moved" if status == "m" and not target
                              else {"u": "unchanged", "c": "changed", "n": "new", "r": "moved"}[target[3]])}
            if num: row["old"] = {"n": num, "r": level, **{l: v[0] for l, v in old[num].items()}}
            if target: row["new"] = {"n": target[0], "r": target[2], **{l: v[0] for l, v in new[target[0]].items()}}
            if target and target[4]: row["note"] = both(target[4])
            if inter: row["inter"] = both(" ".join(inter))
            if num in REPLACED: row["to"] = REPLACED[num]
            row["diff"] = {}
            for l in ("de", "en"):
                before = [i for n in MERGED.get(num, [num] if num else []) for i in old[n][l][1]]
                after = new[target[0]][l][1] if target else []
                row["diff"][l] = compare(before, after)
            if target and num in MERGED: row["merged"] = MERGED[num]
            section["rows"].append(row)
        data.append(section)
    page = (HERE / "template.html").read_text(encoding="utf-8")
    for weight in ("400", "700"):
        font = base64.b64encode((HERE / f"montserrat-latin-{weight}-normal.woff2").read_bytes()).decode()
        page = page.replace(f"@@FONT{weight}@@", font)
    return page.replace("@@DATA@@", json.dumps(data, ensure_ascii=False, separators=(",", ":")).replace("</", "<\\/")), data

if __name__ == "__main__":
    page, data = build()
    if "--check" in sys.argv:
        if not OUT.exists() or OUT.read_text(encoding="utf-8") != page: sys.exit(f"{OUT} is outdated: run {__file__}")
        print(f"{OUT} is up to date")
    else:
        OUT.parent.mkdir(exist_ok=True)
        OUT.write_text(page, encoding="utf-8")
        print(f"{OUT}: {len(page) // 1024} KB, {sum(len(s['rows']) for s in data)} rows")
