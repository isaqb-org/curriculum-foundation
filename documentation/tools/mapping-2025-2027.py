#!/usr/bin/env python3
"""Generate the LG mapping diagram 2025.1 -> 2027.1 -> Intermediate (used in CHANGELOG.md, "Trainer Notes").

Usage (from the repository root):
    python3 documentation/tools/mapping-2025-2027.py documentation/Mapping-2025-2027.svg
    rsvg-convert -z 2 documentation/Mapping-2025-2027.svg -o documentation/Mapping-2025-2027.png

To update: edit SECTIONS. Before drawing, the script compares LG numbers, R-levels
and section times with the .adoc files (2027.1) and with the saved 2025.1 sources in
curriculum-2025.1.json. That file never changes; it was created from the git tag
2025.1-rev2 with: python3 documentation/tools/mapping-2025-2027.py --snapshot
It stops without writing anything if they differ.
No dependencies beyond the Python standard library (and git for --snapshot).

SECTIONS: (old section, old time, new section, new time, rows)
Row:      (old LG, short title, R-level, status, new LG or None, Intermediate text lines or None)
New LG:   (number, short title, R-level, status, note)
Old status: k=kept, s=partly to Intermediate, g=to Intermediate, m=moved within Foundation, x=removed
New status: u=unchanged, c=content changed, n=new, r=renumbered
"""
import glob, html, json, pathlib, re, subprocess, sys

OLD_TAG = "2025.1-rev2"
SNAPSHOT = pathlib.Path(__file__).with_name("curriculum-2025.1.json")
SECTIONS = [
("1 Basic Concepts","120 min","1 Basic Concepts","90 min",[
 ("01-01","Definitions of Software Architecture","R1","k",("01-01","Definitions of Software Architecture","R1","u",""),None),
 ("01-02","Goals and Benefits of SW Architecture","R1","k",("01-02","Goals and Benefits of SW Architecture","R1","u",""),None),
 ("01-03","Long-term Impact of SW Architecture","R3","k",("01-03","Long-term Impact of SW Architecture","R3","u",""),None),
 ("01-04","Tasks and Responsibilities","R1","k",("01-04","Tasks and Responsibilities","R1","u",""),None),
 ("01-05","Other Architectural Domains","R3","x",None,None),
 ("01-06","Role vs. Other Stakeholders","R1","g",None,["Role of architects among","other stakeholders"]),
 ("01-07","Data and Data Models","R2","m",None,None)]),
("2 Requirements and Constraints","180 min","2 Requirements and Constraints","180 min",[
 ("02-01","Stakeholder Concerns","R1,R3","k",("02-01","Stakeholder Concerns","R1,R3","u",""),None),
 ("02-02","Requirements and Constraints","R1-R3","k",("02-02","Requirements and Constraints","R1-R3","u",""),None),
 ("02-03","Qualities of a Software System","R1","k",("02-03","Qualities of a Software System","R1","u",""),None),
 ("02-04","Requirements on Qualities","R1-R3","k",("02-04","Requirements on Qualities","R1-R3","u",""),None),
 ("02-05","Explicit Statements over Assumptions","R1","k",("02-05","Explicit Statements over Assumptions","R1,R2","c","+ write explicit specifications (R2)"),None)]),
("3 Design and Development","360 min","3 Design and Development","360 min",[
 ("03-01","Fulfilling Requirements","R1","k",("03-01","Fulfilling Requirements","R1","u",""),None),
 ("03-02","Design Software Architectures","R1","k",("03-02","Design Software Architectures","R1","u",""),None),
 ("03-03","Approaches and Heuristics","R1,R3","s",("03-03","Approaches and Heuristics","R1","c","− global analysis, model-based design"),["Domain-Driven Design,","evolutionary architecture"]),
 ("03-04","Design Principles","R1-R3","s",("03-04","Design Principles","R1-R3","c","DRY R3 → R2; − SOLID as a block"),["Liskov substitution,","expect errors"]),
 ("03-05","Feedback Loops and Risks","R1,R2","k",("03-05","Feedback Loops and Risks","R1,R2","u",""),None),
 ("03-06","Manage Dependencies","R1","k",("03-06","Manage Dependencies","R1","c","− possibilities to reduce coupling"),None),
 ("03-07","Design and Define Interfaces","R1-R3","s",("03-07","Design and Define Interfaces","R1-R3","c","− implementation approaches (R3)"),["Approaches for remote","service interfaces"]),
 ("03-08","Architectural Patterns","R1,R3","s",("03-08","Important Patterns","R1,R3","c","Dependency Injection, Adapter, Facade now R1"),["Microservices, CQRS, Broker,","Ports & Adapters, MVC, …"]),
 ("03-09","Design Patterns","R3","m",None,["Proxy pattern"]),
 ("03-10","Cross-Cutting Concerns","R1","m",("03-09","Cross-Cutting Concerns","R1","r","was 03-10"),None),
 ("03-11","Software Deployment","R3","g",None,["Software deployment"]),
 ("03-12","Distributed Systems","R3","g",None,["Distributed systems"]),
 (None,"","","",("03-10","Use of Business Perspective","R3","n",""),None)]),
("4 Specification and Communication","240 min","4 Specification and Communication","240 min",[
 ("04-01","Technical Documentation","R1","k",("04-01","Technical Documentation","R1","u",""),None),
 ("04-02","Describe and Communicate","R1-R3","k",("04-02","Describe and Communicate","R1-R3","c","− harmonise contributions (R1)"),None),
 ("04-03","Notations/Models","R2-R3","k",("04-03","Notations/Models","R2-R3","c","read + create UML, choose notation (R2)"),None),
 ("04-04","Learning Goal not Found","R3","k",("04-04","Learning Goal not Found","R3","u",""),None),
 ("04-05","Architectural Views","R1","k",("04-05","Architectural Views","R1","c","+ technical details in building block view"),None),
 ("04-06","Document Interfaces","R1","k",("04-06","Document Interfaces","R1","u",""),None),
 ("04-07","Document Cross-Cutting Concerns","R2","k",("04-07","Document Cross-Cutting Concerns","R2","u",""),None),
 ("04-08","Architectural Decisions","R1-R2","k",("04-08","Architectural Decisions","R1-R2","u",""),None),
 ("04-09","Resources and Tools","R3","k",("04-09","Resources and Tools","R2","c","now R2 (arc42, C4); − ISO 42010"),None)]),
("5 Analysis and Assessment","90 min",None,None,[
 ("05-01","Reasons for Architecture Analysis","R1","x",None,None),
 ("05-02","Analyze Qualities of a System","R1,R3","x",None,None),
 ("05-03","Conformance to Decisions","R2","x",None,None)]),
(None,None,"5 Data Architecture","90 min",[
 (None,"","","",("05-01","Design Data Models","R1-R3","n",""),None),
 (None,"","","",("05-02","Storage Models and Databases","R2,R3","n",""),None),
 (None,"","","",("05-03","Data Access and Evolution","R2,R3","n",""),None)]),
(None,None,"6 Use and Risks of AI","60 min",[
 (None,"","","",("06-01","Deciding on the Use of AI","R1,R2","n",""),None),
 (None,"","","",("06-02","Verification of AI Artifacts","R1,R2","n",""),None),
 (None,"","","",("06-03","Risks and Externalities of AI","R2,R3","n",""),None)]),
("6 Examples","90 min","7 Examples (now mandatory)","60 min",[
 ("06-01","Requirements, Constraints, Solutions","R3","m",("07-01","Requirements, Constraints, Solutions","R3","r","was 06-01"),None),
 ("06-02","Technical Implementation","R3","m",("07-02","Technical Implementation","R3","r","was 06-02"),None)]),
]

def lgs_and_times(texts):
    """Extract {LG number: R-level} and the total minutes per section from EN .adoc sources."""
    lgs, times = {}, {}
    for path, text in texts:
        for num, level in re.findall(r"^=+ LG (\d\d-\d\d).*\((R[^)]*)\)\s*$", text, re.M):
            lgs[num] = level.replace(" ", "")
        m = re.search(r"^\| *(?:Duration|Teaching time): *(\d+) min\.? *\| *[^:|]*: *(\d+)?", text, re.M)
        if m:
            times[re.search(r"docs/0(\d)", path)[1]] = int(m[1]) + int(m[2] or 0)
    return lgs, times

def git(*args):
    return subprocess.run(["git", *args], capture_output=True, text=True, check=True).stdout

def save_snapshot():
    """Save the 2025.1 sources, because the release build has no git tags."""
    paths = [p for p in git("ls-tree", "-r", "--name-only", OLD_TAG, "docs").split() if re.match(r"docs/0[1-6]-.*\.adoc$", p)]
    SNAPSHOT.write_text(json.dumps({p: git("show", f"{OLD_TAG}:{p}") for p in paths}, ensure_ascii=False, indent=0) + "\n", encoding="utf-8")

def old_sources():
    """[(path, text)] of the 2025.1 curriculum."""
    return list(json.loads(SNAPSHOT.read_text(encoding="utf-8")).items())

def check():
    """Return all differences between SECTIONS and the curriculum sources."""
    new_src = [(p, open(p, encoding="utf-8").read()) for p in glob.glob("docs/0[1-7]-*/*.adoc")]
    old_src = old_sources()
    old, new, old_t, new_t = {}, {}, {}, {}
    for so, mo, sn, mn, rows in SECTIONS:
        if so: old_t[so[0]] = int(mo.split()[0])
        if sn: new_t[sn[0]] = int(mn.split()[0])
        for num, _, level, _, target, _ in rows:
            if num: old[num] = level
            if target: new[target[0]] = target[2]
    errors = []
    for name, src, lgs, times in (("2025.1", old_src, old, old_t), ("2027.1", new_src, new, new_t)):
        src_lgs, src_times = lgs_and_times(src)
        for what, a, b in (("LG", lgs, src_lgs), ("time of section", times, src_times)):
            errors += [f"{name} {what} {k}: diagram {a.get(k)}, curriculum {b.get(k)}"
                       for k in sorted(a.keys() | b.keys()) if a.get(k) != b.get(k)]
    return errors, sum(old_t.values()), sum(new_t.values())

GRAY = ("#f4f5f7", "#c4c8cf", "#454a50")
AMBER = ("#fff4d6", "#d9a200", "#3d3000")
GREEN = ("#dcf3e1", "#2e9e4f", "#123d1f")
RED = ("#fbe1e3", "#cc3344", "#7a1622")
BLUE = ("#e3ecfd", "#3b6fd8", "#173a80")
PURPLE = ("#efe4fb", "#8347c9", "#46207a")
OLD_COLOR = {"k": GRAY, "s": PURPLE, "g": PURPLE, "x": RED, "m": BLUE}
NEW_COLOR = {"u": GRAY, "c": AMBER, "n": GREEN, "r": BLUE}
ARROW = {"gray": "#b4b9c0", "blue": "#3b6fd8", "purple": "#8347c9"}
OW, NW, IW = 292, 336, 214                      # column widths: 2025.1, 2027.1, Intermediate
XO = 24; XN = XO + OW + 92; XI = XN + NW + 70   # column positions
W = XI + IW + 24
boxes, lines = [], []

def text(x, y, t, size=12, color="#24292f", weight=400, anchor="start", extra=""):
    boxes.append(f'<text x="{x}" y="{y}" font-size="{size}" fill="{color}" font-weight="{weight}" text-anchor="{anchor}" {extra}>{html.escape(t)}</text>')

def rect(x, y, w, h, c):
    boxes.append(f'<rect x="{x}" y="{y}" width="{w}" height="{h}" rx="4" fill="{c[0]}" stroke="{c[1]}" stroke-width="1.3"/>')

def lg_box(x, y, w, h, num, title, level, c, note="", strike=False):
    rect(x, y, w, h, c)
    base = y + (15 if note else h / 2 + 4)
    text(x + 8, base, num, 12, c[2], 700)
    text(x + 48, base, title, 12, c[2], extra='text-decoration="line-through"' if strike else "")
    text(x + w - 8, base, level, 10.5, c[2], anchor="end")
    if note: text(x + 48, base + 14, note, 10.5, c[2], extra='font-style="italic"')

def section(x, y, w, title, time, fill):
    boxes.append(f'<rect x="{x}" y="{y}" width="{w}" height="24" rx="4" fill="{fill}"/>')
    text(x + 8, y + 16.5, title, 12.5, weight=700)
    text(x + w - 8, y + 16.5, time, 11.5, anchor="end")

def arrow(path, kind):
    lines.append(f'<path d="{path}" fill="none" stroke="{ARROW[kind]}" stroke-width="{1.2 if kind == "gray" else 2}" marker-end="url(#{kind})"/>')

def draw(old_total, new_total):
    text(24, 34, "CPSA-F: what moved from 2025.1 to 2027.1", 20, weight=700)
    text(24, 54, "Learning goals (LG) with R-levels and recommended times", 12, "#55595f")
    for x, w, a, b in ((XO, OW, "2025.1", f"{old_total} min"), (XN, NW, "2027.1 Foundation (after RC1)", f"{new_total} min"),
                       (XI, IW, "Intermediate Level", "planned")):
        text(x, 84, a, 14, weight=700)
        text(x + w, 84, b, 11.5, "#55595f", anchor="end")
    y = 96
    right = XO + OW
    pos = {}   # centre of boxes needed for the two curved arrows
    for so, mo, sn, mn, rows in SECTIONS:
        if so: section(XO, y, OW, so, mo, "#d9dce1" if sn else "#f3c6cb")
        if sn:
            section(XN, y, NW, sn, mn, "#d9dce1" if so else "#bfe6c9")
            pos[sn] = y + 12
        y += 30
        for num, title, level, status, new, inter in rows:
            nh = 0 if not new else 36 if new[4] else 22
            ih = 0 if not inter else 34 if len(inter) > 1 else 22
            split = bool(new and inter)   # Intermediate arrow runs below the 2027.1 box
            h = nh + 5 + ih if split else max(nh, ih, 22)
            if num:
                lg_box(XO, y, OW, h, num, title, level, OLD_COLOR[status], strike=status == "x")
                pos["old " + num] = y + h / 2
                if status == "x": text(right + 8, y + h / 2 + 4, "✕ removed", 11, "#cc3344", 700)
            if new:
                lg_box(XN, y, NW, nh, new[0], new[1], new[2], NEW_COLOR[new[3]], new[4])
                pos["new " + new[0]] = y + nh / 2
                if num: arrow(f"M{right},{y + nh / 2}H{XN - 3}", "blue" if status == "m" else "gray")
            if inter:
                iy = y + nh + 5 if split else y
                rect(XI, iy, IW, ih, PURPLE)
                for i, line in enumerate(inter):
                    text(XI + 8, iy + (15 if len(inter) == 1 else 14) + i * 13, line, 11.5, PURPLE[2])
                arrow(f"M{right},{iy + ih / 2}H{XI - 3}", "purple")
            y += h + 5
        y += 8
    # former 03-09 merged into 03-08
    a, b = pos["old 03-09"] - 5, pos["new 03-08"] + 8
    arrow(f"M{right},{a}C{right + 45},{a} {XN - 50},{b} {XN - 3},{b}", "blue")
    # 01-07 replaced by section 5
    a, b, m = pos["old 01-07"], pos["5 Data Architecture"], right + 68
    arrow(f"M{right},{a}H{m - 8}Q{m},{a} {m},{a + 8}V{b - 8}Q{m},{b} {m + 8},{b}H{XN - 3}", "blue")
    text(m + 6, a + 4, "replaced by", 10.5, BLUE[2], 600)
    text(m + 6, a + 17, "section 5", 10.5, BLUE[2], 600)
    x = 24
    for c, label in ((GRAY, "unchanged"), (AMBER, "content changed"), (GREEN, "new"), (BLUE, "moved / renumbered"),
                     (PURPLE, "(partly) to Intermediate"), (RED, "removed")):
        rect(x, y + 10, 20, 13, c)
        text(x + 26, y + 21, label, 11.5)
        x += 52 + len(label) * 6.2
    text(24, y + 44, 'Titles shortened. The Intermediate Level has no LG numbers yet. Details: CHANGELOG.md, "Trainer Notes".', 10.5, "#6a737d")
    height = y + 58
    markers = "".join(f'<marker id="{k}" markerWidth="8" markerHeight="8" refX="7" refY="4" orient="auto" markerUnits="userSpaceOnUse"><path d="M0,0L8,4L0,8z" fill="{c}"/></marker>' for k, c in ARROW.items())
    return "\n".join([f'<svg xmlns="http://www.w3.org/2000/svg" width="{W}" height="{height}" viewBox="0 0 {W} {height}" font-family="Helvetica, Arial, sans-serif">',
                      f"<defs>{markers}</defs>", '<rect width="100%" height="100%" fill="#ffffff"/>', *lines, *boxes, "</svg>", ""])

if __name__ == "__main__":
    if len(sys.argv) != 2: sys.exit(__doc__)
    if sys.argv[1] == "--snapshot": sys.exit(save_snapshot())
    errors, old_total, new_total = check()
    if errors: sys.exit("Diagram data does not match the curriculum:\n  " + "\n  ".join(errors))
    with open(sys.argv[1], "w", encoding="utf-8") as f: f.write(draw(old_total, new_total))
