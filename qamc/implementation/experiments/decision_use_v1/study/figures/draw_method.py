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
ORANGE, RED, GREY = "#a3421d", "#b42d28", "#585265"
ELM, OAK = "#136355", "#a03f25"
FLOW_Y = 206
STAGE_Y = FLOW_Y + 69
STAGE_H = 306
BOTTOM_Y = STAGE_Y + STAGE_H + 36
BOTTOM_H = 158
HEIGHT = BOTTOM_Y + BOTTOM_H + 6


def icon(f, name, x, y, width, angle=0):
    """Center a local SVG drawing using the same coordinates as Art.ico."""
    root = ET.parse(HERE / "assets" / (name + ".svg")).getroot()
    w, h = map(int, root.get("viewBox").split()[2:])
    f.start(name, f"translate({x} {y}) rotate({angle}) scale({width/w:.6f}) translate({-w/2} {-h/2})")
    for part in root:
        if part.tag != f"{{{SVG}}}title":
            f.add(ET.tostring(part, encoding="unicode").rstrip())
    f.end()


def stars(f, x, y, count):
    f.start(f"Food rating {count} out of five")
    for i in range(5):
        f.start("star", f"translate({x+(i-2)*23} {y}) rotate({-7 if i%2 else 5})")
        f.path("M0 -10L3 -3 10 -3 5 2 6 9 0 6 -6 9 -5 2 -10 -3 -3 -3Z",
               "#925422" if i < count else "#909baa", 1.65, "#ffce44" if i < count else "#fff")
        f.end()
    f.end()


def insights(f, groups):
    """Place the three distinctions in the same order as the introduction."""
    f.start("Three distinctions in using personal records")
    for name, x in (("Relevance ≠ Applicability", 5), ("Admission ≠ Realization", 405)):
        panel = groups[name]
        panel.set("transform", f"translate({x} 0)")
        f.add(ET.tostring(panel, encoding="unicode"))

    f.start("Review Trigger ≠ Revision Evidence", "translate(805 0)")
    f.box(0, 4, 390, 193, "#fff6e3", "#c18146", 1.7, "4 4", 13, .97)
    f.text(195, 33, "Review Trigger ≠ Revision Evidence", 21, INK, True, 376)
    f.ico("curious", 33, 70, 50)
    f.bubble(75, 47, 301, 47, "m", "L", .54, 1.8, 14, 12, .65, 8)
    f.text(225, 78, [("Quiet", ORANGE, True), " cafés serve better food."], 18.9, INK, False, 292)
    f.ico("magnifying-glass-tilted-left", 34, 119, 38)
    f.text(101, 126, "Review", 19.7, PURPLE, True)
    f.pencil_arrow(150, 119, 187, 119, 10, PURPLE, "#eadbfa")
    f.text(286, 126, "Did I favor Elm?", 19.5, PURPLE, True, 184)
    f.ico("content-ink-pen-write", 34, 166, 39, -4)
    f.text(101, 173, "Revise", 19.7, GREEN, True)
    f.pencil_arrow(150, 166, 187, 166, 10, GREEN, "#cbecc8")
    f.box(196, 146, 181, 41, "#fffdf6", "#b78b48", 1.3, "", 9, .38)
    for x, name, score, color in ((220, "Elm", 3, ELM), (316, "Oak", 5, OAK)):
        f.text(x, 173, name, 18.8, color, True)
        f.start(f"{score} stars", f"translate({x+32} 166)")
        f.text(-2, 7, str(score), 20, INK, True)
        f.path("M16 -10l3 7 8 0 -6 5 2 8 -7 -4 -7 4 2 -8 -6 -5 8 0Z", "#995f16", 1.45, "#ffcb41")
        f.end()
    f.path("M289 152v29", "#d2b378", 1.25)
    f.end()
    f.end()


def tick(f, x, y, r=10):
    f.start("Verified", f"translate({x} {y}) scale({r/10:.3f})")
    f.circ(0, 0, 10, "#d5f3ca", "#317858", 1.5)
    f.path("M-5 0L-1 4 6 -5", "#196146", 2.5)
    f.end()


def binding_icon(f, x, y):
    """One source can have different uses at different decisions."""
    f.start("Memory links", f"translate({x} {y})")
    f.path("M-12 0H-5Q0 0 0 -5V-9Q0 -13 4 -13H13M0 -4V9Q0 13 4 13H13",
           BLUE, 2.4)
    for dy, fill in ((-13, "#95ccff"), (13, "#a9dfcc")):
        f.circ(14, dy, 5.9, fill, BLUE, 1.9)
    f.box(-22, -10, 16, 20, "#fff", BLUE, 1.8, "", 3, .2)
    f.path("M-18 -4h8M-18 0h8M-18 4h5", BLUE, 1.5)
    f.end()


def review_icon(f, x, y):
    f.start("Selected passage", f"translate({x} {y})")
    f.box(-14, -18, 27, 34, "#fff", PURPLE, 1.7, "", 4, .3)
    f.path("M-8 -11h15M-8 -6h13M-8 9h11", PURPLE, 1.65)
    f.ico("magnifying-glass-tilted-left", 8, 6, 32)
    f.end()


def evidence_icon(f, x, y):
    f.start("Permitted evidence", f"translate({x} {y})")
    f.path("M-21 -9Q-21 -13 -17 -13H-7L-3 -9H15Q18 -9 18 -6V14H-20Z", GREEN, 2, "#fbd070")
    for dx, dy, angle in ((-5, -1, -10), (5, 0, 8)):
        f.start("Allowed record", f"translate({dx} {dy}) rotate({angle})")
        f.box(-10, -16, 20, 24, "#fffdf6", "#49556b", 1.45, "", 3, .2)
        f.path("M-6 -11H5M-6 -7H5", "#648093", 1.3)
        f.end()
    f.path("M-20 -3H20L17 15H-17Z", GREEN, 1.9, "#a6e0be")
    tick(f, 14, 11, 9.5)
    f.end()


def flow(f):
    """One controller and one writer, with a draft between compilation and review."""
    f.start("QAMC from request to response", f"translate(5 {FLOW_Y})")
    f.box(0, 0, 1190, 60, "#f7f9ff", "#526791", 1.85, "", 15, .58)
    f.ico("agent", 31, 29, 54, -4)
    f.text(112, 39, "QAMC", 27, PURPLE, True)
    f.path("M65 47Q112 43 158 47", "#b68bc8", 2.5)
    f.path("M175 10V50", "#a7adc3", 1.5)

    f.bubble(197, 12, 107, 36, "q", "L", .6, 1.55, 9, 10, .45, 8)
    f.text(251, 37, "Request q", 18.7, BLUE, True)
    f.text(320, 37, "+", 22, INK, True)
    f.ico("memory", 359, 29, 47, -8)
    f.text(399, 38, "H", 21, PURPLE, True)
    for x in (419, 676, 815, 1073):
        f.pencil_arrow(x, 30, x+34, 30, 11, "#4b658e", "#bbd7f9")

    f.box(462, 9, 204, 42, "#dbeeff", "#80a7ce", 1.35, "", 10, .42)
    f.start("Bind", "translate(487 30) scale(.87)")
    binding_icon(f, 0, 0)
    f.end()
    f.text(584, 37, "Bind by decision", 18.8, BLUE, True, 156)
    draft_token(f, 734, 30)
    f.text(778, 37, "Draft", 19.6, INK, True)
    f.box(858, 9, 204, 42, "#ddf4ea", "#80b29d", 1.35, "", 10, .42)
    review_icon(f, 884, 29)
    f.text(980, 37, "Review draft", 19.6, GREEN, True, 146)
    f.bubble(1123, 12, 57, 36, "a", "L", .52, 1.6, 9, 10, .4, 7)
    f.text(1152, 37, "y", 22.5, GREEN, True)
    f.path("M1163 18l-3 7", GREEN, 2.6)
    f.end()


def stage(f, first):
    """A shared layout makes the two evidence forks directly comparable."""
    title = "Decision-Scoped Compilation" if first else "Trigger-Evidence Decoupled Revision"
    hue, fill, badge, stroke = (
        (BLUE, "#f1f7ff", "#c4e2ff", "#618fbd") if first
        else (GREEN, "#effaf6", "#bdebd9", "#589a83")
    )
    f.start(title, f"translate({5 if first else 607} {STAGE_Y})")
    f.box(0, 0, 588, STAGE_H, fill, stroke, 1.8, "7 4", 14, .66)
    f.box(11, 8, 97, 33, badge, "none", 0, "", 9, .26)
    f.text(59, 32, "Stage I" if first else "Stage II", 20.2, hue, True, 95)
    f.text(342, 33, title, 23.4, hue, True, 454)
    f.path("M15 49H573", stroke, 1.25, dash="5 5")
    if first:
        f.ico("user", 36, 78, 48)
        f.bubble(78, 58, 495, 42, "q", "L", .55, 1.7, 15, 12, .58)
        f.text(326, 86, ["State ", ("my view", BLUE, True), " and compare the plans’ costs."],
               19.7, INK, False, 475)
        scope(f)
    else:
        f.ico("page", 37, 78, 42, -6)
        f.bubble(78, 58, 495, 42, "n", "L", .55, 1.7, 15, 12, .58)
        f.text(326, 86, [("Draft", PURPLE, True), "   Elm is quieter, ", ("so its food is better.", RED, True)],
               19.5, INK, False, 478)
        revision(f)
    f.end()


def record(f, i, kind, lines):
    """A single record fans out to two destinations with different permissions."""
    f.start("Personal record " + str(i))
    f.box(13, 119, 151, 121, "#fffaf2", "#ce874a", 1.7, "", 12, .55)
    f.box(19, 125, 139, 34, "#ffe5c4", "none", 0, "", 8, .3)
    f.ico("memory", 35, 141, 33, -6)
    f.symbol(70, 148, "m", i, 18.9, ORANGE, True)
    f.text(120, 148, kind, 18, ORANGE, True, 74)
    f.lines(88, 199, lines, 18.8, 22, INK, False, 145)
    f.end()


def split(f, low, high_color, low_color):
    """Route the top connection and leave the lower branch open for its own endpoint."""
    f.path("M164 179H184", "#59617a", 3)
    f.path("M184 179V153Q184 143 194 143H213", high_color, 2.9)
    f.path("M205 137l8 6 -8 6", high_color, 2.5)
    f.path(f"M184 179V{low-10}Q184 {low} 194 {low}H205", low_color, 2.6)
    f.circ(184, 179, 4.4, "#fff", "#59617a", 2.2)


def scales(f, x, y):
    f.start("Impartial comparison", f"translate({x} {y})")
    f.path("M0 -13V14M-10 15H10M-15 -10H15", BLUE, 2.5)
    for side in (-11, 11):
        f.path(f"M{side-8} 4l8 -14 8 14Z", BLUE, 1.35)
        f.path(f"M{side-9} 4h18q-9 13 -18 0Z", BLUE, 1.5, "#ffce72")
    f.circ(0, -10, 3.4, "#ffd373", BLUE, 1.7)
    f.end()


def scope(f):
    """One stance, one request, two uses decided separately."""
    f.start("One record in two parts of a request")
    record(f, 1, "View", ["I support", [("Plan A.", ORANGE, True)]])
    split(f, 216, BLUE, BLUE)
    f.path("M205 216H213M205 210l8 6 -8 6", BLUE, 2.5)
    for row, y, kind, task in ((1, 143, "Voice", "My statement"),
                               (2, 216, "Independent", "Neutral memo")):
        allowed = row == 1
        f.start(kind, f"translate(0 {y})")
        f.box(218, -31, 165, 62, "#fff", "#86a9ce", 1.55, "", 9, .45)
        f.symbol(239, -6, "d", row, 18.2, BLUE, True)
        f.text(314, -6, kind, 18.1, BLUE, True, 126)
        f.text(300, 20, task, 18.4, INK, False, 157)
        if allowed:
            f.pencil_arrow(388, 0, 415, 0, 10, "#418366", "#bde8bc")
        else:
            f.path("M386 0H417", "#ac5b37", 2.2, dash="4 4")
            scissors(f, 402, 1)
        hue, outline, tint = ((GREEN, "#6eab87", "#f1fff1") if allowed else
                              (ORANGE, "#cc8c70", "#fff6ee"))
        f.box(420, -31, 155, 62, tint, outline, 1.55, "", 9, .45)
        if allowed:
            tick(f, 442, -12, 11.3)
        else:
            icon(f, "lock", 442, -13, 25, -6)
        f.text(495, -6, "Admit" if allowed else "Block", 19.2, hue, True)
        f.symbol(548, -6, "m", 1, 19.2, hue, True)
        f.text(497, 20, "Attribute to me" if allowed else "Compare costs", 17.8, INK, False, 146)
        f.end()

    f.path("M15 256H573", "#7fa6c7", 1.3, dash="5 5")
    f.ico("link", 33, 281, 38, -12)
    f.text(94, 288, "Link =", 18.8, BLUE, True)
    f.path("M146 267Q136 281 146 295 M557 267Q567 281 557 295", BLUE, 1.7)
    for x, w, label, fill, hue in (
            (156, 88, "Source", "#ffe5c4", ORANGE), (259, 77, "Quote", "#ffe5c4", ORANGE),
            (351, 103, "Decision", "#d5eaff", BLUE), (469, 75, "Use", "#d3f2e5", GREEN)):
        f.box(x, 266, w, 31, fill, "none", 0, "", 7, .2)
        f.text(x+w/2, 288, label, 18.7, hue, True, w-6)
        if label != "Use":
            f.path(f"M{x+w+7} 287l-2 5", GREY, 2)
    f.end()


def revision(f):
    """Separate the belief that reaches the reviewer from the instruction sent on."""
    f.start("A private belief can trigger review without reaching the editor")
    record(f, 2, "Belief", ["Quiet cafés", "serve", [("better food.", ORANGE, True)]])
    split(f, 215, PURPLE, ORANGE)
    f.box(218, 112, 145, 67, "#fcf8ff", "#9c7fb8", 1.7, "", 11, .45)
    f.ico("magnifying-glass-tilted-left", 239, 132, 32, -6)
    f.text(308, 138, "Reviewer", 19.1, PURPLE, True, 103)
    f.text(290, 168, "Spots bias", 19.2, INK, False)
    f.pencil_arrow(366, 144, 427, 144, 13, PURPLE, "#e6d4f7")
    f.box(375, 126, 31, 34, "#f5ebff", PURPLE, 1.7, "", 7, .34)
    f.text(391, 150, "c", 22.5, PURPLE, True)
    f.box(432, 112, 143, 132, "#fff", "#609c81", 1.7, "", 12, .48)
    f.ico("content-ink-pen-write", 461, 132, 35, -6)
    f.text(518, 139, "Editor", 20, GREEN, True)
    f.path("M444 153H563", "#9cc1ac", 1.2, dash="4 4")
    f.text(504, 181, [("q", BLUE, True), " + y + ", ("c", PURPLE, True)], 20.2, INK, True)
    f.bubble(444, 196, 119, 37, "a", None, .5, 1.4, 0, 10, .4)
    f.text(503, 221, [("Oak", OAK, True), " wins."], 18.8, INK, True)
    f.path("M204 215H420", "#ba6130", 2.5, dash="6 4")
    f.box(216, 197, 152, 36, "#ffe8d3", "#da9568", 1.35, "", 8, .4)
    f.symbol(239, 221, "m", 2, 19.2, ORANGE, True)
    f.text(307, 221, "blocked", 19.6, ORANGE, True)
    icon(f, "lock", 406, 212, 45, -7)
    f.path("M15 256H573", "#77aa9b", 1.3, dash="5 5")
    scales(f, 36, 281)
    f.text(108, 288, "Check c", 19.7, PURPLE, True)
    f.pencil_arrow(162, 281, 200, 281, 9, PURPLE, "#ebddfb")
    f.bubble(223, 263, 350, 36, "n", "L", .54, 1.45, 11, 10, .45, 8)
    f.text(398, 288, "Compare the food ratings.", 19.6, PURPLE, True, 331)
    f.end()


def draft_token(f, x, y):
    f.start("Draft y", f"translate({x} {y}) rotate(-5)")
    f.path("M-13 -16H4L13 -7V16H-13Z", "#41395c", 1.65, "#fff8dd")
    f.path("M4 -16L13 -7H4Z", "#41395c", 1.5, "#f6cd59")
    f.text(0, 5, "y", 18, INK, True)
    f.end()


def scissors(f, x, y):
    f.start("Withdraw this use", f"translate({x} {y}) rotate(-22) scale(.75)")
    f.path("M-2 -3L18 -10Q23 -10 21 -6L1 3 -4 3Z", "#423953", 1.7, "#c7dded")
    f.path("M-9 6L0 -1M-10 -5L-3 -1", "#423953", 4)
    f.path("M-2 2L18 10Q23 10 21 6L1 -3 -4 -3Z", "#423953", 1.7, "#f5fbff")
    for dy in (-8, 8):
        f.circ(-13, dy, 7.5, "#ff966e", "#423953", 1.9)
        f.circ(-13, dy, 3.9, "#fff", "#423953", 1.4)
    f.circ(0, 0, 2.3, "#fcc743", "#423953", 1.3)
    f.end()


def rank(f, reopen):
    """The same first role leads to different actions according to the runner-up."""
    second, third = ("D", "I") if reopen else ("I", "D")
    hue, fill = (BLUE, "#d7ebff") if reopen else (ORANGE, "#ffe2c5")
    icon(f, "pan" if reopen else "chili", 46, 87, 63, -5)
    f.text(175, 73, "Novice cook" if reopen else "Spice lover", 19, INK, True)
    f.text(121, 107, "S >", 20, INK, True)
    f.circ(174, 100, 17, fill, hue)
    f.text(174, 107, second, 20, hue, True)
    f.text(226, 107, "> "+third, 20, INK, True)


def actions(f):
    """The four outcomes of the same decision rule, in dispatch order."""
    cases = (
        ("Reopen", BLUE, "#edf6ff", "#6992bc", "Rewrite with the record"),
        ("Restore", GREEN, "#eefaf1", "#69a280", "Add the missing constraint"),
        ("Recheck", PURPLE, "#f8f3ff", "#a086bc", "Use ratings, omit the belief"),
        ("Keep", GREY, "#fff8eb", "#be9457", "Leave the draft intact"),
    )
    f.start("Choose one action", f"translate(0 {BOTTOM_Y-18})")
    f.path("M150 0H1050", "#76849c", 1.95)
    for i, (_, _, _, outline, _) in enumerate(cases):
        x = 150 + 300*i
        f.path(f"M{x} 0v15m-6 -6l6 6 6 -6", outline, 2.2)
        f.circ(x, 0, 3.3, "#fff", outline, 1.8)
    f.box(482, -14, 236, 28, "#edf1fb", "#8195b2", 1.45, "", 11, .33)
    f.text(600, 6, "Choose one action", 18.4, BLUE, True)
    f.end()
    for i, (action, hue, fill, outline, rule) in enumerate(cases):
        f.start(action, f"translate({5+i*300} {BOTTOM_Y})")
        f.box(0, 0, 290, BOTTOM_H, fill, outline, 1.7, "6 5", 14, .66)
        if action == "Reopen":
            f.start("Second look", "translate(36 25)")
            f.path("M12 -8A15 15 0 1 0 15 5", BLUE, 3.3)
            f.path("M12 -18v12H0", BLUE, 3.1)
            f.ico("link", -3, 3, 23, -15)
            f.end()
        elif action == "Restore":
            evidence_icon(f, 36, 24)
        elif action == "Recheck":
            review_icon(f, 36, 24)
        else:
            draft_token(f, 36, 24)
            tick(f, 47, 31, 10)
        f.text(140, 32, action, 22.6, hue, True)
        f.path("M13 47H277", outline, 1.3, dash="4 5")
        if i in (0, 3):
            rank(f, i == 0)
        else:
            restore = i == 1
            icon(f, "elm" if restore else "oak", 57, 85, 89)
            if restore:
                f.text(192, 75, "Jo needs quiet", 18.7, INK, True)
                f.ico("muted-speaker", 135, 100, 30, -8)
                f.text(210, 107, "Meet at Elm", 18.7, ELM, True)
            else:
                f.text(194, 75, "Oak scores higher", 18.5, INK, True)
                stars(f, 193, 100, 5)
        f.text(145, 145, rule, 18.9, hue, True, 278)
        f.end()


def draw():
    # Share the relevance and realization examples with the lunch illustration.
    source = ET.parse(ART / "QAMC-Fig2.svg").getroot()
    groups = {g.get(LABEL): g for g in source.iter() if g.get(LABEL)}
    with chdir(ART):
        art = run_path(str(ART / "draw.py"))["Art"]
        f = art(2, 1200, HEIGHT, 160, "What should a personal record change?",
                "Stage I admits a view for the user's statement and blocks it for an independent memo. "
                "Stage II lets a belief prompt a review of a food comparison, then sends only "
                "the check to the editor. The controller selects Reopen, Restore, Recheck or Keep.")
        f.serial = 100  # Reserve the original triptych IDs.
        insights(f, groups)
        flow(f)
        stage(f, True)
        stage(f, False)
        actions(f)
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
