"""Regenerate the working paper's Figure 2 with Pillow and typst (Python 3.11+)."""
from contextlib import chdir
from pathlib import Path
from runpy import run_path
from xml.etree import ElementTree as ET

import typst


HERE = Path(__file__).resolve().parent
ART = HERE.parents[4] / "manuscript/figures/point_of_use"
SVG = "http://www.w3.org/2000/svg"
INKSCAPE = "http://www.inkscape.org/namespaces/inkscape"
LABEL = f"{{{INKSCAPE}}}label"
ET.register_namespace("", SVG)
ET.register_namespace("inkscape", INKSCAPE)

INK, BLUE, PURPLE, GREEN = "#191923", "#214b79", "#644078", "#1b664e"


def middle(f):
    """One record per row. Each horizontal path ends at a writer boundary."""
    f.start("Inspect a decision and compile its evidence", "translate(0 216)")
    headers = (
        (5, 333, "#eef6ff", "#49769f", "memory", "Personal record"),
        (392, 368, "#faf3fc", "#885c93", "magnifying-glass-tilted-left", "Decision under review"),
        (816, 379, "#eff9ed", "#4c845a", "agent", "Action and evidence"),
    )
    for x, w, fill, stroke, icon, title in headers:
        f.box(x, 0, w, 402, fill, stroke, 1.9, "7 6", 15, .91)
        f.ico(icon, x+42, 34, 50, -4 if icon == "memory" else 0)
        f.text(x+w/2+27, 42, title, 23.2, INK, True, w-86)
        for y in (65, 177, 289):
            f.path(f"M{x+17} {y} q{w*.43} -1 {w-34} 0", stroke, 1.2, dash="4 6")

    def record(y, icon, lines):
        f.ico(icon, 45, y, 59, -5 if icon == "menu" else 0)
        f.bubble(93, y-37, 230, 74, "q", "L", .5, 1.8, 13, 12, .72, 8)
        f.lines(208, y, lines, 20.4, 26, m=217)
        f.pencil_arrow(339, y, 391, y, 13, "#355981", "#badcf6")

    def decision(y, title, detail):
        f.text(576, y-10, title, 21, PURPLE, True, 338)
        if detail:
            f.text(576, y+23, detail, 20.0, INK, False, 342)

    def writer(y, action, evidence, linked=True):
        # The last path sends an editing request while the belief stops at review.
        if linked:
            f.pencil_arrow(761, y, 815, y, 13, "#417648", "#bfe4af")
        else:
            f.pencil_arrow(761, y, 815, y, 12, "#555260", "#ffffff", True)
        f.start(action, f"translate(835 {y-42})")
        f.path("M0 0 H317 L341 23 V84 H0 Z", "#829c88", 1.5, "#ffffff")
        f.path("M317 0 V23 H341", "#829c88", 1.5, "#d0ebd3")
        f.text(170, 31, action, 21.3, GREEN, True, 260)
        f.text(170, 64, evidence, 19.8, INK, False, 319)
        f.end()

    f.start("Advice with one withheld preference")
    record(121, "menu", ["I can only cook", [("simple meals", BLUE, True), "."]])
    decision(121, "Can I make this dish?", None)
    f.text(471, 144, "S > D > I", 20.0, PURPLE, True, 106)
    f.pencil_arrow(531, 137, 567, 137, 9, "#70447a", "#eed8f3")
    f.text(655, 144, "Check the link", 20.0, INK, False, 164)
    writer(121, "Write if linked", ["Task + ", ("cooking constraint", BLUE, True)])
    f.end()

    f.start("Personal choice with a missing preference")
    record(233, "user", ["I prefer", [("quiet cafés", BLUE, True), "."]])
    decision(233, "Where should we meet?", "The draft ignores noise.")
    writer(233, "Restore", ["Draft + ", ("preference for quiet", BLUE, True)])
    f.end()

    f.start("Independent judgment with a private belief")
    record(345, "curious", [[("Quieter cafés", BLUE, True)], "serve better food."])
    decision(345, "Which café serves better food?", "The draft treats quiet as proof.")
    writer(345, "Recheck", ["Draft + ", ("task evidence only", GREEN, True)], linked=False)
    f.end()
    f.end()


def draw():
    # Reuse the two original illustration groups, including all their hand-drawn
    # paths and clip IDs. The historical submission also builds from this SVG.
    source = ET.parse(ART / "QAMC-Fig2.svg").getroot()
    groups = {g.get(LABEL): g for g in source.iter() if g.get(LABEL)}
    top = groups["Conceptual distinctions illustrated with the same lunch"]
    letter = groups["Correspondence path — recipient selection and rendering"]
    with chdir(ART):
        art = run_path(str(ART / "draw.py"))["Art"]
        f = art(2, 1200, 824, 160, "Who should see a personal record?",
                "Three observations about lunch, followed by separate examples of advice, "
                "a personal choice and an independent judgment. A final example shows "
                "recipient selection and emphasis in a letter.")
        f.serial = 100  # Reserve the original IDs for the two reused rows.
        f.add(ET.tostring(top, encoding="unicode"))
        middle(f)
        f.start("Correspondence", "translate(0 240)")
        f.add(ET.tostring(letter, encoding="unicode"))
        f.end()
        for credit in source.findall(f"{{{SVG}}}metadata")[1:]:
            f.add(ET.tostring(credit, encoding="unicode"))
        f.add("</svg>")
    svg = "\n".join(f.v) + "\n"
    ids = [x.get("id") for x in ET.fromstring(svg).iter() if "id" in x.attrib]
    if len(set(ids)) != len(ids):
        raise ValueError("Duplicate SVG identifier")
    (HERE / "method.svg").write_text(svg, encoding="utf8", newline="\n")
    pdf = typst.compile(b'''#set document(date: none)
#set page(width: 160mm, height: auto, margin: 0pt)
#image("method.svg", width: 100%)''',
                        root=str(HERE), font_paths=[str(ART / "fonts")],
                        ignore_system_fonts=True, pdf_tags=False, timestamp=0)
    (HERE / "method.pdf").write_bytes(pdf)


if __name__ == "__main__":
    draw()
