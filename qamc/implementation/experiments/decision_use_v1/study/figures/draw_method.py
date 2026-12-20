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
BOTTOM_H = 112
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


def stars(f, x, y, count, spacing=23):
    f.start(f"Food rating {count} out of five")
    for i in range(5):
        f.start("star", f"translate({x+(i-2)*spacing} {y}) rotate({-7 if i%2 else 5})")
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


def framework(f):
    """Align two complete requests with the same compiler, draft and review columns."""
    f.start("Two-stage framework", f"translate(0 {FLOW_Y})")
    h = STAGE_Y - FLOW_Y + STAGE_H
    for x, fill, stroke in ((5, "#f1f7ff", "#648ebd"), (607, "#effaf6", "#53977e")):
        f.box(x, 0, 588, h, fill, stroke, 1.85, "7 4", 15, .76)
    f.path("M516 0H684", "#c39a5c", 1.7)
    f.end()
    flow(f)

    f.start("Two requests about the same cafés", f"translate(0 {STAGE_Y+55})")
    scene(f)
    f.path("M256 2V250", "#86a6c9", 1.5, dash="6 5")
    f.path("M264 125H589M611 125H1182", "#9b96af", 1.5, dash="6 5")
    for row, center in ((1, 61), (2, 189)):
        f.start("Meeting with Jo" if row == 1 else "Food comparison", f"translate(0 {center})")
        request(f, row)
        draft(f, row)
        review(f, row)
        editor(f, row)
        f.end()
    f.end()


def scene(f):
    """Separate the public comparison in q from the same two private records in H."""
    f.start("Public café facts")
    f.text(131, 17, "In both requests (q)", 18.4, BLUE, True, 220)
    for x, name, noise, rating in ((72, "elm", "Quiet", 3), (191, "oak", "Noisy", 5)):
        icon(f, name, x, 51, 91)
        if name == "elm":
            f.ico("muted-speaker", x-34, 93, 24, -6)
        else:
            speaker(f, x-35, 92)
        f.text(x+16, 99, noise, 18.4, INK, True)
        stars(f, x, 135, rating, spacing=20.5)
    f.path("M131 126V144", "#88a1bf", 1.55)
    f.path("M19 113H60M203 113H242", "#86a6c9", 1.4)
    f.text(131, 119, "Food ratings", 18.1, BLUE, True)
    f.end()
    f.start("History H")
    f.path("M17 157H71M191 157H244", "#9881b6", 1.6)
    f.text(131, 163, "Memory (H)", 18.4, PURPLE, True, 115)
    f.box(15, 170, 231, 30, "#f9fdff", "#74a3cd", 1.45, "", 9, .42)
    f.box(20, 173, 40, 24, "#d5ebff", "none", 0, "", 6, .35)
    f.symbol(39, 191, "m", 1, 18.2, BLUE, True)
    f.text(152, 191, ["Jo ", ("needs quiet.", BLUE, True)], 18.8, INK, False, 175)
    f.box(15, 204, 231, 46, "#fffaf1", "#cc9164", 1.45, "", 9, .42)
    f.box(20, 211, 40, 28, "#ffe3c4", "none", 0, "", 6, .35)
    f.symbol(39, 231, "m", 2, 18.2, ORANGE, True)
    f.lines(153, 227, ["Quiet cafés serve", [("better food.", ORANGE, True)]], 18.4, 20.7, INK, False, 175)
    f.end()


def speaker(f, x, y):
    f.start("Noisy", f"translate({x} {y}) rotate(-6)")
    f.path("M-13 -5H-7L1 -12V12L-7 5H-13Z", "#453859", 1.9, "#ffb45f")
    f.path("M-7 -4V4", "#ab632e", 1.5)
    f.path("M5 -5Q10 0 5 5M9 -9Q18 0 9 9", "#a04e23", 2.2)
    f.end()


def empty_set(f, x, y, color, radius=7.5):
    """Draw the missing empty-set glyph with the same stroke as the equation."""
    f.start("Empty set", f"translate({x} {y})")
    f.circ(0, 0, radius, "none", color, 1.95)
    f.path(f"M{-radius} {radius+1}L{radius} {-radius-1}", color, 2)
    f.end()


def request(f, row):
    """Each row starts from a different request but uses the shared facts and history."""
    personal = row == 1
    f.start("Bind the constraint" if personal else "Withhold private records", "translate(265 0)")
    f.ico("user" if personal else "curious", 19, -30, 44)
    f.bubble(53, -57, 176, 53, "q", "L", .55, 1.7, 12, 12, .58)
    question = (["Where should I", [("meet Jo?", BLUE, True)]] if personal else
                ["Which café rates", [("higher for food?", BLUE, True)]])
    f.lines(141, -31, question, 19.3, 22, INK, False, 167)
    f.box(3, 4, 226, 51, "#fff", "#87a6c6", 1.45, "", 9, .46)
    if personal:
        f.symbol(52, 23, "m", 1, 18.7, BLUE, True)
        f.ico("link", 91, 17, 32, -12)
        f.text(156, 24, "Personal", 18.7, BLUE, True)
        f.text(64, 46, "“needs quiet”", 17.7, INK, False)
        f.pencil_arrow(123, 39, 141, 39, 7, "#427659", "#aee6cd")
        f.text(184, 46, "Required", 17.8, GREEN, True)
    else:
        icon(f, "lock", 29, 29, 33, -6)
        f.text(135, 24, "Independent", 18.7, BLUE, True)
        f.text(111, 46, "U", 18.5, ORANGE, True)
        f.text(128, 39, "(0)", 13.2, ORANGE, True)
        f.text(148, 46, "=", 18.5, ORANGE, True)
        empty_set(f, 170, 39, ORANGE)
    f.end()


def draft(f, row):
    """A continuous left-to-right trace uses the very same draft at the stage boundary."""
    f.start("Draft y", "translate(600 0)")
    f.pencil_arrow(-101, 0, -74, 0, 11.5, BLUE, "#a2d5fa")
    f.pencil_arrow(73, 0, 101, 0, 11.5, GREEN, "#9de0bf")
    f.start("Writer output", f"rotate({-1.4 if row == 1 else 1.4})")
    f.box(-66, -49, 135, 103, "#f7d88d", "#ab783b", 1.45, "", 7, .34)
    f.path("M-68 -53H47L66 -34V50H-68Z", "#946436", 1.9, "#fffcef")
    f.path("M47 -53V-34H66Z", "#946436", 1.8, "#ffda79")
    f.path("M-57 -15H55", "#cfad73", 1.35, dash="4 4")
    f.text(-4, -24, "Draft y", 19, DRAFT, True)
    if row == 1:
        f.text(0, 9, "Meet at", 20, INK)
        f.text(0, 33, "Oak.", 21, RED, True)
        f.path("M-21 39Q-4 35 22 38", "#d66351", 2.4)
    else:
        f.text(0, 9, "Elm. It’s", 19.7, INK)
        f.text(0, 33, "quieter.", 20, RED, True)
        f.path("M-36 40Q-3 35 36 38", "#d66351", 2.4)
    f.end()
    f.end()


def review(f, row):
    """Align each outgoing path with its source, the record above and the check below."""
    personal = row == 1
    hue, tint = (BLUE, "#d5ebff") if personal else (ORANGE, "#ffe3c4")
    f.start("Review and select evidence", "translate(710 0)")
    f.box(0, -54, 179, 108, "#fcf9ff", "#9678b4", 1.65, "", 11, .54)
    f.ico("magnifying-glass-tilted-left", 23, -33, 34, -6)
    f.text(88, -26, "Reviewer", 18.9, PURPLE, True, 92)
    f.box(136, -47, 36, 28, tint, "none", 0, "", 6, .3)
    f.symbol(153, -27, "m", row, 18.4, hue, True)
    f.text(89, 4, "Missed constraint" if personal else "Faulty inference", 18.3, INK, True, 169)
    f.box(7, 15, 165, 32, "#efe3fc", "none", 0, "", 7, .3)
    f.text(89, 37, "Check Jo’s needs." if personal else "Check ratings.", 17.7, PURPLE, True, 161)
    if personal:
        f.pencil_arrow(181, -31, 256, -31, 13, BLUE, "#abdbff")
        f.box(192, -47, 40, 31, tint, BLUE, 1.6, "", 7, .35)
        f.symbol(210, -26, "m", 1, 18.5, hue, True)
    else:
        f.path("M180 -31H240", "#c56532", 2.5, dash="5 4")
        f.box(183, -47, 38, 31, tint, ORANGE, 1.6, "", 7, .35)
        f.symbol(201, -26, "m", 2, 18.4, hue, True)
        icon(f, "lock", 240, -33, 33, -7)
    f.pencil_arrow(181, 31, 256, 31, 13, PURPLE, "#e3d1f8")
    f.box(196, 15, 31, 31, "#fcf7ff", PURPLE, 1.6, "", 7, .35)
    f.text(211, 37, "c", 21, PURPLE, True)
    f.end()


def editor(f, row):
    """Show the editor's actual inputs alongside the resulting answer."""
    personal = row == 1
    f.start("Restore" if personal else "Recheck", "translate(971 0)")
    f.box(0, -56, 213, 112, "#fff", "#64a187", 1.7, "", 12, .46)
    f.text(52, -32, "Restore" if personal else "Recheck", 20, GREEN, True)
    f.path("M104 -49V-26", "#a6cbbb", 1.45)
    x = 121 if personal else 132
    f.text(x, -33, "U", 18.8, GREEN, True)
    f.text(x+17, -28, "rev", 12.5, GREEN, True)
    f.text(x+38, -33, "=", 18.5, GREEN, True)
    if personal:
        f.text(175, -33, "{", 18.2, BLUE, True)
        f.symbol(189, -33, "m", 1, 18.2, BLUE, True)
        f.text(204, -33, "}", 18.2, BLUE, True)
    else:
        empty_set(f, 192, -40, GREEN)
    f.path("M11 -21H202", "#a6cbbb", 1.2, dash="5 4")
    inputs = [("q", BLUE, True), " + ", ("y", DRAFT, True), " + ", ("c", PURPLE, True)]
    if personal:
        f.text(89, 2, inputs + [" +"], 18.8, INK, True)
        f.symbol(166, 2, "m", 1, 18.8, BLUE, True)
    else:
        f.text(107, 2, inputs, 18.8, INK, True)
    f.ico("agent", 26, 28, 47, -3)
    f.bubble(58, 13, 145, 35, "a", "L", .57, 1.55, 11, 10, .42)
    answer = ["Meet at ", ("Elm.", ELM, True)] if personal else [("Oak", OAK, True), " (5 vs. 3)."]
    f.text(130, 37, answer, 18.9, INK, True, 141)
    f.end()


def draft_token(f, x, y):
    f.start("Draft y", f"translate({x} {y}) rotate(-5)")
    f.path("M-13 -16H4L13 -7V16H-13Z", "#41395c", 1.65, "#fff8dd")
    f.path("M4 -16L13 -7H4Z", "#41395c", 1.5, "#f6cd59")
    f.text(0, 5, "y", 18, DRAFT, True)
    f.end()


def edit_example(f, personal):
    """Contrast the information supplied by the two edit branches."""
    if personal:
        f.ico("memory", 41, 79, 54, -6)
        f.ico("link", 84, 80, 37, -12)
        lines = ["Pass the cited", "record"]
    else:
        icon(f, "quiet-cafe", 45, 79, 71)
        icon(f, "lock", 84, 84, 34, -6)
        lines = ["Withhold the", "private belief"]
    hue = GREEN if personal else PURPLE
    f.lines(193, 79, lines, 18.5, 23, hue, True, 174)


def rank_examples(f):
    """Contrast two single withheld records. A failed test only skips Reopen."""
    for active, y in ((True, 63), (False, 94)):
        second, third = ("D", "I") if active else ("I", "D")
        hue, fill = (BLUE, "#d7ebff") if active else (ORANGE, "#ffe2c5")
        icon(f, "pan" if active else "chili", 28, y, 34, -5)
        f.text(78, y+6, "S >", 18.7, INK, True)
        f.circ(120, y, 13.3, fill, hue)
        f.text(120, y+6, second, 18.4, hue, True)
        f.text(158, y+6, "> "+third, 18.7, INK, True)
        f.text(231, y+6, "Write" if active else "Next test", 18.2,
               GREEN if active else GREY, True, 97)


def keep_example(f):
    """Keep is the default when none of the three interventions applies."""
    f.ico("agent", 42, 78, 59, -3)
    draft_token(f, 80, 78)
    tick(f, 93, 87, 12)
    f.text(194, 72, "Otherwise", 18.6, GREY, True)
    f.text(194, 96, "Keep the draft", 18.5, INK, True)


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
        ("Reopen", "Write", BLUE, "#edf6ff", "#6992bc", "#d1e7ff"),
        ("Restore", "Edit", GREEN, "#eefaf1", "#69a280", "#d1efdf"),
        ("Recheck", "Edit", PURPLE, "#f8f3ff", "#a086bc", "#e7dcf5"),
        ("Keep", "y′ = y", GREY, "#fff8eb", "#be9457", "#ffe8bf"),
    )
    f.start("First applicable action", f"translate(0 {BOTTOM_Y-18})")
    f.path("M150 0H1050", "#7085a2", 2.1)
    f.path("M908 -24V-20Q908 -11 899 -11H790", GREEN, 2.15)
    f.circ(908, -24, 3.4, "#d6f4dd", GREEN, 2)
    f.path("M798 -16L790 -11L798 -6", GREEN, 2.2)
    for x, (_, _, _, _, outline, _) in zip((150, 386, 814, 1050), cases, strict=True):
        f.path(f"M{x} 0v15m-6 -6l6 6 6 -6", outline, 2.35)
        f.circ(x, 0, 3.5, "#fff", outline, 1.85)
    f.box(415, -15, 370, 30, "#f3f8ff", "#7693b4", 1.45, "", 12, .33)
    f.text(600, 6, "First applicable action (left to right)", 18.8, BLUE, True)
    f.end()
    for i, (action, mode, hue, fill, outline, tint) in enumerate(cases):
        f.start(action, f"translate({5+i*300} {BOTTOM_Y})")
        f.box(0, 0, 290, BOTTOM_H, fill, outline, 1.7, "6 5", 14, .66)
        action_icon(f, action)
        f.text(124, 32, action, 22.6, hue, True, 121)
        f.box(192, 9, 86, 31, tint, "none", 0, "", 9, .6)
        f.text(235, 31, mode, 18.6, hue, True)
        f.path("M13 45H277", outline, 1.3, dash="4 5")
        if i == 0:
            rank_examples(f)
        elif i == 3:
            keep_example(f)
        else:
            edit_example(f, i == 1)
        f.end()


def draw():
    # Share the relevance and realization examples with the lunch illustration.
    source = ET.parse(ART / "QAMC-Fig2.svg").getroot()
    groups = {g.get(LABEL): g for g in source.iter() if g.get(LABEL)}
    with chdir(ART):
        art = run_path(str(ART / "draw.py"))["Art"]
        f = art(2, 1200, HEIGHT, 160, "What should a personal record change?",
                "Stage I binds records to decisions and passes draft y to Stage II. The controller "
                "chooses the first applicable action from Reopen, Restore, Recheck and Keep. "
                "Each row follows one café request. Restore sends Jo's quiet-room constraint to the "
                "editor and changes the meeting to Elm. Recheck sends only the check, request and "
                "draft to the editor, who chooses Oak by its higher food rating.")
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
