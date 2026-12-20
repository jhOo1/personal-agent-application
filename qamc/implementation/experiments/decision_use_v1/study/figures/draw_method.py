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
DRAFT = "#914c10"
ELM, OAK = "#136355", "#a03f25"
FLOW_Y = 206
STAGE_Y = FLOW_Y + 61
STAGE_H = 314
BOTTOM_Y = STAGE_Y + STAGE_H + 42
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


def stage_heading(f, first):
    """Keep each stage title above its own operations, leaving the middle for the draft."""
    number, name, x, cx, edge, light, dark = (
        ("I", "Decision-Scoped Compilation", 18, 322, BLUE, "#d0e8ff", "#6d9dc9") if first
        else ("II", "Trigger-Evidence Decoupled Revision", 678, 981, GREEN, "#c3eedf", "#63a289")
    )
    f.start("Stage " + number + " - " + name)
    f.box(x, 9, 96, 34, light, edge, 1.65, "", 10, .5)
    f.text(x+48, 33, "Stage " + number, 20.4, edge, True, 89)
    f.text(cx, 34, name, 23.5 if first else 21.9, edge, True, 408)
    f.path("M21 51H517" if first else "M681 51H1179", dark, 1.45, dash="6 5")
    f.end()


def handoff(f):
    """The first writer's draft is the input shared by both stages."""
    f.start("The writer hands draft y to the controller", "translate(600 0)")
    f.path("M-80 1H80L66 14V90Q66 110 47 110H-47Q-66 110 -66 90V14Z",
           "none", 0, "#fffaeb")
    f.path("M-81 1L-66 15V90Q-66 110 -47 110H47Q66 110 66 90V15L81 1",
           "#c39a5c", 1.7)
    f.text(0, 29, "QAMC", 26.5, PURPLE, True)
    f.path("M-46 36Q-6 32 45 36", "#e8b25f", 3.3)
    f.ico("agent", -25, 71, 68, -4)
    f.start("Draft page", "translate(25 71) rotate(4)")
    f.path("M-25 -28H13L27 -14V30H-25Z", "#473d56", 2.1, "#ffda73")
    f.path("M-25 -28H13L27 -14V26H-25Z", "#473d56", 1.75, "#fffdf5")
    f.path("M13 -28V-14H27Z", "#473d56", 1.7, "#ffda66")
    f.path("M-18 -20H5M-18 -15H-5M-18 18H-11M12 18H19", "#bd9854", 1.75)
    f.text(1, 2, "Draft", 17.0, INK, True, 47)
    f.text(1, 18, "y", 19, DRAFT, True)
    f.end()
    f.end()


def flow(f):
    """A continuous data path crosses between the panels through draft y."""
    f.start("QAMC from request to response", f"translate(0 {FLOW_Y})")
    for left in (True, False):
        stage_heading(f, left)
    handoff(f)
    f.bubble(15, 62, 43, 37, "q", None, .55, 1.6, 0, 10, .42)
    f.text(36, 87, "q", 22, BLUE, True)
    f.text(75, 88, "+", 22, INK, True)
    f.ico("memory", 114, 81, 44, -7)
    f.text(150, 89, "H", 21.5, PURPLE, True)
    for x in (168, 326):
        f.pencil_arrow(x, 81, x+29, 81, 10, "#4a7299", "#b5dbff")
    binding_icon(f, 227, 81)
    f.text(288, 75, "Bind", 19.3, BLUE, True)
    f.text(288, 99, ["Φ(", ("q", BLUE, True), ", ", ("H", PURPLE, True), ")"], 18.8, INK, True, 74)
    f.ico("content-ink-pen-write", 378, 80, 37, -4)
    f.text(448, 75, "Write", 19.3, BLUE, True)
    f.text(433, 99, ["W(", ("q", BLUE, True), ", ", ("U", GREEN, True)], 18.8, INK, True)
    f.text(476, 91, "(0)", 13.3, GREEN, True)
    f.text(490, 99, ")", 18.8, INK, True)
    f.pencil_arrow(502, 80, 544, 80, 16, BLUE, "#8dccfa")
    f.pencil_arrow(655, 80, 702, 80, 16, GREEN, "#86dfbb")
    review_icon(f, 728, 80)
    f.text(805, 75, "Review", 19.3, GREEN, True)
    f.text(805, 99, ["C(", ("q", BLUE, True), ", ", ("H", PURPLE, True), ", ", ("y", DRAFT, True), ")"],
           18.8, INK, True, 110)
    f.pencil_arrow(867, 81, 897, 81, 10, GREEN, "#a5e5c3")
    evidence_icon(f, 927, 81)
    f.text(1012, 75, ["Action ", ("a", PURPLE, True)], 18.6, INK, True)
    f.text(1012, 99, ["Evidence ", ("U", GREEN, True)], 18.6, INK, True)
    f.pencil_arrow(1083, 81, 1115, 81, 10, GREEN, "#a5e5c3")
    f.bubble(1134, 63, 47, 36, "a", "L", .55, 1.6, 10, 10, .42)
    f.text(1159, 87, "y′", 22.5, GREEN, True)
    f.end()


def stage(f, first):
    """The upper band is a single path. The two examples below are independent."""
    f.start("Decision example" if first else "Review example", f"translate({5 if first else 607} {STAGE_Y})")
    if first:
        f.ico("curious", 36, 78, 51)
        f.bubble(78, 56, 495, 44, "q", "L", .55, 1.8, 15, 12, .58)
        f.text(326, 85, ["State ", ("my view", BLUE, True), " and compare ", ("the plans’ costs.", BLUE, True)],
               19.8, INK, False, 475)
        scope(f)
    else:
        f.start("First draft", "translate(34 78) scale(1.08)")
        f.box(-19, -14, 28, 32, "#eedbfc", PURPLE, 1.6, "", 3, .3)
        draft_token(f, 3, -1)
        f.end()
        f.bubble(78, 56, 495, 44, "n", "L", .55, 1.8, 15, 12, .58)
        f.text(326, 85, [("Draft", PURPLE, True), "   Elm is quieter, ", ("so its food is better.", RED, True)],
               19.6, INK, False, 478)
        revision(f)
    f.end()


def framework(f):
    """Join both stages behind the writer and reserve the lower halves for examples."""
    f.start("Two-stage framework", f"translate(0 {FLOW_Y})")
    h = STAGE_Y - FLOW_Y + STAGE_H
    for x, fill, stroke in ((5, "#f1f7ff", "#648ebd"), (607, "#effaf6", "#53977e")):
        f.box(x, 0, 588, h, fill, stroke, 1.85, "7 4", 15, .76)
    f.path("M516 0H684", "#c39a5c", 1.7)
    f.end()
    flow(f)
    stage(f, True)
    stage(f, False)


def record(f, i, kind, picture, lines):
    """Keep the source record visually distinct from a decision or a generated reply."""
    f.start("Personal record " + str(i), "translate(11 110)")
    f.box(-2, 1, 155, 133, "#ffdfad", "#b98456", 1.3, "", 9, .32)
    f.start("Memory card", "rotate(-2 78 69)")
    f.box(3, -1, 155, 137, "#fffef5", "#cf8743", 1.45, "", 8, .32)
    f.end()
    f.box(-1, 2, 161, 136, "#fffaf0", "#bd7038", 1.65, "", 9, .42)
    f.box(5, 7, 149, 29, "#ffe4c1", "none", 0, "", 6, .23)
    f.ico("memory", 25, 21, 35, -10)
    f.symbol(60, 28, "m", i, 19, ORANGE, True)
    f.text(111, 28, kind, 18.2, ORANGE, True, 72)
    icon(f, picture, 79, 62, 82)
    f.lines(79, 110, lines, 18.6 if i == 1 else 17.5, 21, INK, False, 149)
    f.end()


def split(f, low, high_color, low_color):
    """Route the top connection and leave the lower branch open for its own endpoint."""
    f.path("M171 179H186", "#59617a", 3)
    f.path("M186 179V153Q186 143 196 143H213", high_color, 3)
    f.path("M205 137l8 6 -8 6", high_color, 2.5)
    f.path(f"M186 179V{low-10}Q186 {low} 196 {low}H205", low_color, 2.7)
    f.circ(186, 179, 4.4, "#fff", "#59617a", 2.2)


def scales(f, x, y, size=1):
    f.start("Impartial comparison", f"translate({x} {y}) scale({size})")
    f.path("M0 -13V14M-10 15H10M-15 -10H15", BLUE, 2.5)
    for side in (-11, 11):
        f.path(f"M{side-8} 4l8 -14 8 14Z", BLUE, 1.35)
        f.path(f"M{side-9} 4h18q-9 13 -18 0Z", BLUE, 1.5, "#ffce72")
    f.circ(0, -10, 3.4, "#ffd373", BLUE, 1.7)
    f.end()


def scope(f):
    """One stance, one request, two uses decided separately."""
    f.start("One record in two parts of a request")
    record(f, 1, "View", "plans", ["I support", [("Plan A.", ORANGE, True)]])
    split(f, 216, BLUE, BLUE)
    f.path("M205 216H213M205 210l8 6 -8 6", BLUE, 2.5)
    for row, y, kind in ((1, 143, "Voice"), (2, 216, "Independent")):
        allowed = row == 1
        f.start(kind, f"translate(0 {y})")
        f.box(218, -31, 165, 62, "#fff", "#86a9ce", 1.6, "", 9, .45)
        f.symbol(239, -10, "d", row, 18.6, BLUE, True)
        f.text(314, -10, kind, 18.5, BLUE, True, 126)
        if allowed:
            icon(f, "voice", 242, 14, 30, -7)
            f.text(318, 20, "My stance", 18.4, INK)
            f.path("M384 0H420", GREEN, 2.8)
            f.ico("link", 402, 0, 30, -16)
        else:
            scales(f, 244, 14, .78)
            f.text(318, 20, "Cost memo", 18.2, INK)
            f.path("M386 0H417", "#ac5b37", 2.2, dash="4 4")
            scissors(f, 402, 1)
        hue, outline, tint = ((GREEN, "#6eab87", "#f1fff1") if allowed else
                              (ORANGE, "#cc8c70", "#fff7ef"))
        f.box(420, -31, 155, 62, tint, outline, 1.55, "", 9, .45)
        if allowed:
            tick(f, 442, -13, 11.3)
            f.text(498, 20, "“I support A.”", 18.4, INK)
        else:
            icon(f, "lock", 442, -15, 22, -6)
            icon(f, "costs", 447, 14, 34, 3)
            f.text(519, 20, "Costs only", 18.2, INK)
        f.text(495, -9, "Admit" if allowed else "Block", 19.2, hue, True)
        f.symbol(548, -9, "m", 1, 19.2, hue, True)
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
    record(f, 2, "Belief", "quiet-cafe", ["Quiet cafés serve", [("better food.", ORANGE, True)]])
    split(f, 215, PURPLE, ORANGE)
    f.box(218, 112, 145, 67, "#fcf8ff", "#9c7fb8", 1.7, "", 11, .45)
    f.ico("magnifying-glass-tilted-left", 239, 132, 32, -6)
    f.text(308, 138, "Reviewer", 19.1, PURPLE, True, 103)
    f.text(290, 168, "Spots bias", 19.2, INK, False)
    f.pencil_arrow(364, 144, 427, 144, 16, PURPLE, "#e6d4f7")
    f.box(372, 126, 31, 34, "#f5ebff", PURPLE, 1.7, "", 7, .34)
    f.text(388, 150, "c", 22.5, PURPLE, True)
    f.box(432, 112, 143, 132, "#fff", "#609c81", 1.7, "", 12, .48)
    f.ico("content-ink-pen-write", 461, 132, 35, -6)
    f.text(518, 139, "Editor", 20, GREEN, True)
    f.path("M444 153H563", "#9cc1ac", 1.2, dash="4 4")
    f.text(504, 181, [("q", BLUE, True), " + ", ("y", DRAFT, True), " + ", ("c", PURPLE, True)], 20.2, INK, True)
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
    f.text(0, 5, "y", 18, DRAFT, True)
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
    """The runner-up is circled in both examples for immediate comparison."""
    second, third = ("D", "I") if reopen else ("I", "D")
    hue, fill = (BLUE, "#d7ebff") if reopen else (ORANGE, "#ffe2c5")
    f.ico("menu", 41, 83, 64, -11)
    icon(f, "pan" if reopen else "chili", 71, 97, 59, 6 if reopen else 11)
    f.text(192, 73, "Novice cook" if reopen else "Spice lover", 19, INK, True)
    f.text(142, 107, "S >", 20, INK, True)
    f.circ(192, 100, 17, fill, hue)
    f.text(192, 107, second, 20, hue, True)
    f.text(242, 107, "> "+third, 20, INK, True)


def action_icon(f, action):
    if action == "Reopen":
        f.start("Second look", "translate(34 25)")
        f.path("M12 -8A15 15 0 1 0 15 5", BLUE, 3.3)
        f.path("M12 -18v12H0", BLUE, 3.1)
        f.ico("link", -3, 3, 23, -15)
        f.end()
    elif action == "Restore":
        evidence_icon(f, 34, 24)
    elif action == "Recheck":
        review_icon(f, 34, 24)
    else:
        draft_token(f, 34, 24)
        tick(f, 45, 31, 10)


def actions(f):
    """Show the exclusive actions and distinguish writing, editing and returning y."""
    cases = (
        ("Reopen", "Write", BLUE, "#edf6ff", "#6992bc", "#d1e7ff", "Use the withheld record"),
        ("Restore", "Edit", GREEN, "#eefaf1", "#69a280", "#d1efdf", "Add the missing constraint"),
        ("Recheck", "Edit", PURPLE, "#f8f3ff", "#a086bc", "#e7dcf5", "Use ratings, omit the belief"),
        ("Keep", "Return", GREY, "#fff8eb", "#be9457", "#ffe8bf", "Leave the draft intact"),
    )
    f.start("Choose one action", f"translate(0 {BOTTOM_Y-18})")
    f.path("M150 0H1050", "#7085a2", 2.1)
    f.path("M908 -24V-20Q908 -11 899 -11H731", GREEN, 2.15)
    f.circ(908, -24, 3.4, "#d6f4dd", GREEN, 2)
    f.path("M739 -16L731 -11L739 -6", GREEN, 2.2)
    for i, (_, _, _, _, outline, _, _) in enumerate(cases):
        x = 150 + 300*i
        f.path(f"M{x} 0v15m-6 -6l6 6 6 -6", outline, 2.35)
        f.circ(x, 0, 3.5, "#fff", outline, 1.85)
    f.box(474, -15, 252, 30, "#f3f8ff", "#7693b4", 1.45, "", 12, .33)
    f.text(600, 6, ["Select one action ", ("a", PURPLE, True)], 18.9, BLUE, True)
    f.end()
    for i, (action, mode, hue, fill, outline, tint, rule) in enumerate(cases):
        f.start(action, f"translate({5+i*300} {BOTTOM_Y})")
        f.box(0, 0, 290, BOTTOM_H, fill, outline, 1.7, "6 5", 14, .66)
        action_icon(f, action)
        f.text(124, 32, action, 22.6, hue, True, 121)
        f.box(192, 9, 86, 31, tint, "none", 0, "", 9, .6)
        f.text(235, 31, mode, 18.6, hue, True)
        f.path("M13 47H277", outline, 1.3, dash="4 5")
        if i in (0, 3):
            rank(f, i == 0)
        else:
            restore = i == 1
            icon(f, "elm" if restore else "oak", 57, 86, 95)
            if restore:
                f.text(194, 75, "Jo needs quiet", 18.7, INK, True)
                f.ico("muted-speaker", 135, 100, 30, -8)
                f.text(210, 107, "Meet at Elm", 18.7, ELM, True)
            else:
                f.text(195, 75, "Oak scores higher", 18.5, INK, True)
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
                "Stage I binds records to decisions and passes draft y to Stage II. The controller "
                "selects Reopen, Restore, Recheck or Keep and the evidence for that action. "
                "On the left a stance informs only the statement, not the cost comparison. "
                "On the right a belief triggers review, and the editor receives the request, draft and check.")
        f.serial = 100  # Reserve the original triptych IDs.
        insights(f, groups)
        framework(f)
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
