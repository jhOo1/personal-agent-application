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
MIDDLE_Y = 205
MIDDLE_H = 384
BOTTOM_Y = MIDDLE_Y + MIDDLE_H + 9
BOTTOM_H = 159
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


def sources(f):
    f.start("Two cafés and two personal records", "translate(0 81)")
    for x, name, label, score in ((79, "elm", "Quiet", 3), (222, "oak", "Busy", 5)):
        icon(f, name, x, 45, 121)
        f.text(x+14, 106, label, 18.9, INK, True)
        stars(f, x, 148, score)
    f.ico("muted-speaker", 47, 98, 29, -9)
    f.start("Sounds of a busy room", "translate(192 96) rotate(-9)")
    f.path("M-13 -5H-7L1 -12V12L-7 5H-13Z", "#343447", 2.1, "#ffad62")
    f.path("M6 -6Q12 0 6 6M10 -10Q20 0 10 10", "#343447", 2.2)
    f.end()
    f.text(151, 128, "Food ratings", 18.2, BLUE, True)
    f.path("M22 121H79 M223 121H279", "#8daac4", 1.5)
    for i, y, title, body, ink, tint in (
            (1, 198, "Constraint", "Jo needs a quiet café.", BLUE, "#dceefa"),
            (2, 263, "Belief", "Quiet cafés serve better food.", ORANGE, "#ffe5d0")):
        f.start(title)
        f.box(16, y-29, 277, 58, "#fff", "#8daccb" if i == 1 else "#df9a72", 1.35, "", 10, .47)
        f.box(23, y-24, 40, 24, tint, "none", 0, "", 6, .2)
        f.symbol(43, y-7, "m", i, 19.7, ink, True)
        f.text(74, y-6, title, 18.6, ink, True, 195, "start")
        span = "quiet" if i == 1 else "better food"
        left, right = body.split(span)
        f.text(23, y+20, [left, (span, ink, True), right], 17.9, INK, False, 265, "start")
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


def eye(f, x, y):
    f.start("For review only", f"translate({x} {y})")
    f.path("M-14 0Q0 -17 14 0Q0 17 -14 0Z", PURPLE, 1.7, "#fff")
    f.circ(0, 0, 6, "#ae90ce", PURPLE, 1.2)
    f.circ(0, 0, 3.2, "#46345d")
    f.circ(1, -2, 1.5, "#fff")
    f.end()


def overview(f):
    """Two stages share a history and one bounded revision policy."""
    f.start("Query-Adaptive Memory Control")
    f.add('<defs><linearGradient id="flow" x1="0%" x2="100%">'
          '<stop offset="0.28" stop-color="#f0f7ff"/><stop offset="0.50" stop-color="#f8f3ff"/>'
          '<stop offset="0.69" stop-color="#fff8ef"/><stop offset="0.83" stop-color="#eefaf2"/>'
          '</linearGradient></defs>')
    f.box(5, 0, 1190, MIDDLE_H, "url(#flow)", "#59658c", 1.95, "7 5", 15)
    f.path("M303 12V375M16 78H1183", "#979db6", 1.4, dash="5 5")
    f.ico("agent", 42, 30, 55, -4)
    f.text(151, 35, "QAMC", 29, PURPLE, True)
    f.path("M101 43Q144 38 201 42", "#b284bc", 2.65)
    f.ico("memory", 262, 29, 49, -6)
    f.text(151, 66, ["Request ", ("q", BLUE, True), " + history ", ("H", PURPLE, True)], 17.9, INK, False, 219)
    for x, w, stage, title, hue, tint, accent in (
            (313, 390, "Stage I", "Decision-Scoped Compilation", BLUE, "#dfedff", "#aed1fb"),
            (723, 460, "Stage II", "Trigger-Evidence Decoupled Revision", GREEN, "#def4e8", "#a5e0c8")):
        f.start(title)
        f.box(x, 6, w, 65, tint, "none", 0, "", 12, .37)
        f.box(x+5, 10, 88, 27, accent, "none", 0, "", 8, .25)
        f.text(x+49, 30, stage, 18.8, hue, True, 87)
        f.text(x+(w+95)/2, 31, title, 19.9, hue, True, w-102)
        f.end()
    f.pencil_arrow(701, 39, 725, 39, 10, "#536486", "#c5d7ee")
    for x, label, center, color, emblem in (
            (338, "Plan from q", 420, BLUE, binding_icon),
            (546, "Bind records", 632, BLUE, None),
            (752, "Inspect draft y", 853, PURPLE, review_icon),
            (985, "Select evidence", 1090, GREEN, evidence_icon)):
        if emblem:
            f.start(label, f"translate({x} 54) scale(.80)")
            emblem(f, 0, 0)
            f.end()
        else:
            f.ico("link", x, 54, 36, -12)
        f.text(center, 61, label, 18.1, color, True, 164)
    f.pencil_arrow(485, 54, 514, 54, 8, BLUE, "#aacff5")
    f.pencil_arrow(930, 54, 956, 54, 8, GREEN, "#ace0c8")
    f.path("M713 83V334", "#a6a6be", 1.45, dash="5 5")
    f.path("M315 208H1180", "#b1a3bc", 1.3, dash="5 5")
    f.end()


def plan(f, i):
    f.start("From the request alone to a decision")
    f.ico("user" if i == 1 else "curious", 334, 35, 47)
    f.bubble(366, 5, 151, 56, "q", "L", .55, 1.75, 10, 11, .65, 8)
    question = ["Where can I", "meet Jo?"] if i == 1 else ["Which café has", "better food?"]
    f.lines(442, 33, question, 18.4, 22, BLUE, True, 145)
    f.path("M438 62v14M433 71l5 5 5 -5", BLUE, 1.9)
    f.box(315, 80, 189, 36, "#fff", "#89adce", 1.5, "", 9, .4)
    f.symbol(337, 104, "d", i, 19.1, BLUE, True)
    f.path("M355 87V109", "#a4bad4", 1.35)
    f.text(430, 105, "Personal" if i == 1 else "Independent", 18.6, BLUE, True, 138)
    f.pencil_arrow(507, 98, 534, 98, 8, "#745d8a", "#dfd4f4")
    f.end()


def verify(f, i):
    f.start("Cited span and permitted use")
    hue, tint = (BLUE, "#daeeff") if i == 1 else (ORANGE, "#ffe6d2")
    f.box(537, 5, 169, 112, "#fff", "#aa91c1", 1.5, "", 11, .48)
    f.box(542, 11, 159, 38, tint, "none", 0, "", 7)
    f.symbol(558, 36, "m", i, 19.5, hue, True)
    f.text(638, 36, "“quiet”" if i == 1 else "“better food”", 17.8, hue, True, 124)
    f.path("M545 57H699", "#b4a5cb", 1.5, dash="4 4")
    f.ico("link", 556, 57, 32, -14)
    if i == 1:
        tick(f, 689, 57, 10)
    else:
        eye(f, 686, 57)
    use = ["Require a", "quiet venue"] if i == 1 else ["No personal", "evidence"]
    f.lines(621, 87, use, 19.1, 22, PURPLE, True, 155)
    f.end()


def inspect(f, i):
    personal = i == 1
    hue = BLUE if personal else ORANGE
    f.start("Locate an issue in the draft")
    f.ico("page", 733, 32, 35, -6)
    f.path("M912 2V122", "#9e96b3", 1.8, dash="4 4")
    if personal:
        f.text(791, 39, "Meet at", 18.8, INK)
        pos, line, wrong = 832, 39, "Oak."
    else:
        f.text(811, 26, "Elm, because", 18.6, INK)
        pos, line, wrong = 769, 49, "it’s quiet."
    length = f.text(pos, line, wrong, 18.8, RED, True, 106, "start")
    f.path(f"M{pos} {line+7}q{length*.5} -2 {length} -1", "#d96d60", 2.6)
    f.ico("magnifying-glass-tilted-left", 732, 93, 39)
    f.lines(809, 91, ["Missed", "constraint"] if personal else ["Unsupported", "inference"],
            18.1, 22, hue, True, 135)
    if personal:
        route = "M868 94H879Q893 94 893 80V50Q893 37 907 37H932"
        f.path(route, "#35669a", 13)
        f.path(route, "#b4dcfd", 9)
        f.path("M931 32V26L946 37 931 48V42", "#35669a", 2, "#b4dcfd")
        f.box(882, 20, 47, 34, "#daeeff", "#326295", 1.6, "", 8)
        f.symbol(905, 43, "m", 1, 20, BLUE, True)
        tick(f, 912, 94, 12.5)
    else:
        f.path("M870 79H879Q886 79 886 70V38H936", PURPLE, 2.4, dash="4 4")
        f.pencil_arrow(928, 38, 947, 38, 9, PURPLE, "#eee0fb")
        f.box(878, 21, 51, 33, "#f6ecff", "#805da3", 1.6, "", 8)
        f.ico("content-ink-pen-write", 894, 37, 25, -4)
        f.text(917, 44, "c", 19.5, PURPLE, True, 18)
        f.path("M856 105H912", "#b15b36", 2.5)
        f.box(865, 89, 34, 30, "#ffe6d2", "#b96a3d", 1.4, "", 7)
        f.symbol(882, 109, "m", 2, 18.2, ORANGE, True)
        icon(f, "lock", 914, 101, 30, -8)
    f.end()


def draft_token(f, x, y):
    f.start("Draft y", f"translate({x} {y}) rotate(-5)")
    f.path("M-13 -16H4L13 -7V16H-13Z", "#41395c", 1.65, "#fff8dd")
    f.path("M4 -16L13 -7H4Z", "#41395c", 1.5, "#f6cd59")
    f.text(0, 5, "y", 18, INK, True)
    f.end()


def packet(f, personal):
    """Every edit receives q, y and c. Only a restoration carries personal evidence."""
    f.box(949, 2, 232, 60, "#fff", "#669d7c", 1.5, "", 11, .45)
    f.text(1065, 23, "Restore" if personal else "Recheck", 20.5, GREEN, True)
    x = 970
    f.bubble(x-12, 29, 26, 25, "q", "L", .65, 1.45, 4, 6, .3, 6)
    f.text(x+1, 48, "q", 18.9, BLUE, True)
    f.text(x+27, 48, "+", 19, INK, True)
    draft_token(f, x+53, 42)
    f.text(x+77, 48, "+", 19, INK, True)
    f.box(x+90, 27, 44, 30, "#f0e5ff", "none", 0, "", 7)
    f.ico("content-ink-pen-write", x+103, 41, 24, 6)
    f.text(x+123, 48, "c", 18.9, PURPLE, True)
    if personal:
        f.text(x+145, 48, "+", 19, INK, True)
        f.box(x+156, 27, 47, 30, "#daeeff", "none", 0, "", 7)
        f.symbol(x+179, 48, "m", 1, 19.5, BLUE, True)
    else:
        f.text(x+167, 47, "only", 18.7, PURPLE, True)


def edit(f, i):
    first = i == 1
    f.start("Restore" if first else "Recheck")
    packet(f, first)
    f.ico("agent", 967, 95, 60, 4 if first else -3)
    f.bubble(1010, 69, 171, 51, "a", "L", .53, 1.75, 12, 10, .63, 7)
    reply = [[("Meet at Elm.", ELM, True)], "It’s quieter."] if first else [[("Oak", OAK, True), " scores"], "higher for food."]
    f.lines(1096, 94, reply, 18.1, 21, m=164)
    f.end()


def middle(f):
    f.start("One history, two requests", f"translate(0 {MIDDLE_Y})")
    overview(f)
    sources(f)
    for i, y in ((1, 81), (2, 213)):
        f.start("Meeting" if i == 1 else "Food", f"translate(0 {y})")
        plan(f, i)
        verify(f, i)
        inspect(f, i)
        edit(f, i)
        f.end()
    outcomes(f)
    f.end()


def outcomes(f):
    f.start("Components of a verified link and no-edit branch", "translate(0 19)")
    f.path("M317 320H1181", "#a7a2b8", 1.2, dash="5 5")
    f.ico("link", 333, 342, 31, -12)
    f.text(381, 349, "Link =", 18.5, PURPLE, True)
    f.path("M420 330Q411 341 420 355 M768 330Q777 341 768 355", PURPLE, 1.7)
    for x, width, label, tint, hue in (
            (429, 80, "Source", "#dceefd", BLUE), (520, 70, "Quote", "#dceefd", BLUE),
            (601, 96, "Decision", "#ecdefa", PURPLE), (708, 54, "Use", "#d9f2e0", GREEN)):
        f.box(x, 328, width, 28, tint, "none", 0, "", 6)
        f.text(x+width/2, 349, label, 17.9, hue, True, width-7)
        if label != "Use":
            f.path(f"M{x+width+6} 348l-2 5", GREY, 2)
    f.path("M781 329V355", "#9f99ac", 1.5)
    f.text(877, 349, "No issue found", 18.9, GREY, True)
    f.pencil_arrow(962, 342, 995, 342, 10, GREY, "#eeeaf9")
    draft_token(f, 1021, 342)
    f.text(1110, 349, "Keep draft", 19.1, GREY, True)
    f.end()


def scissors(f, x, y):
    f.start("Withdraw this use", f"translate({x} {y}) rotate(-22)")
    f.path("M-2 -3L18 -10Q23 -10 21 -6L1 3 -4 3Z", "#423953", 1.7, "#c7dded")
    f.path("M-9 6L0 -1M-10 -5L-3 -1", "#423953", 4)
    f.path("M-2 2L18 10Q23 10 21 6L1 -3 -4 -3Z", "#423953", 1.7, "#f5fbff")
    for dy in (-8, 8):
        f.circ(-13, dy, 7.5, "#ff966e", "#423953", 1.9)
        f.circ(-13, dy, 3.9, "#fff", "#423953", 1.4)
    f.circ(0, 0, 2.3, "#fcc743", "#423953", 1.3)
    f.end()


def withdrawal(f):
    f.start("One source, two independently controlled links", f"translate(5 {BOTTOM_Y})")
    f.box(0, 0, 588, BOTTOM_H, "#f6f4ff", "#8c72b3", 1.8, "6 5", 14)
    f.ico("memory", 33, 24, 39, -6)
    f.box(56, 10, 84, 28, "#aed1fb", "none", 0, "", 8, .3)
    f.text(98, 31, "Stage I", 18.4, BLUE, True)
    f.text(217, 31, "Co-withdrawal", 18.7, INK, True, 145)
    f.path("M295 11V37", "#90aabe", 1.65)
    icon(f, "elm", 328, 24, 48)
    icon(f, "oak", 379, 24, 48)
    f.text(490, 31, "Shortlist fixed", 18.6, PURPLE, True, 169)
    f.path("M16 47H574", "#8aa7bb", 1.35, dash="5 5")
    f.bubble(12, 69, 97, 65, "q", None, .5, 1.6, 0, 10, .7, 8)
    f.symbol(60, 94, "m", 1, 20.4, BLUE, True)
    f.text(60, 121, "“quiet”", 20, BLUE, True)
    f.path("M110 102H119Q127 102 127 94V82Q127 75 134 75H148M127 94V121Q127 128 134 128H148",
           BLUE, 2.2)
    for y, label, removed in ((76, "Find cafés", True), (129, "Check noise", False)):
        f.path(f"M141 {y-6}l7 6 -7 6", BLUE, 2.2)
        f.box(154, y-18, 122, 36, "#fff", "#ad9bcb", 1.4, "", 9)
        f.text(215, y+7, label, 18.3, PURPLE, True, 116)
        f.box(344, y-20, 232, 40, "#fff1e8" if removed else "#edf9ed",
              "#c67a53" if removed else "#609679", 1.45, "5 4" if removed else "", 9, .5)
        hue = GREY if removed else BLUE
        f.symbol(365, y+6, "m", 1, 18.2, hue, True)
        f.text(412, y+6, "“quiet”", 17.8, hue, True, 63)
        f.ico("link", 453, y, 26, -16)
        f.text(522, y+6, label, 17.5, GREY if removed else GREEN, True, 102)
        if removed:
            f.path(f"M352 {y+3}l215 -7", "#ba5446", 2.4)
    f.path("M279 76H341", "#ae6846", 2.25, dash="4 5")
    scissors(f, 308, 76)
    f.pencil_arrow(280, 129, 341, 129, 10, "#45855f", "#ccecad")
    tick(f, 306, 129, 12.5)
    f.end()


def advice(f):
    f.start("Menu advice for two cooks", f"translate(607 {BOTTOM_Y})")
    f.box(0, 0, 588, BOTTOM_H, "#fff9e9", "#bb8643", 1.8, "6 6", 14)
    f.ico("menu", 38, 24, 41, -8)
    f.box(62, 10, 88, 28, "#a5e0c8", "none", 0, "", 8, .3)
    f.text(106, 31, "Stage II", 18.4, GREEN, True)
    f.text(198, 31, "Runner-up", 17.9, INK, True, 91)
    f.path("M246 10V38", "#c7a16a", 1.6)
    for x, letter, meaning, color in ((269, "S", "Optional", PURPLE),
                                      (384, "D", "Decisive", BLUE), (498, "I", "Omit", ORANGE)):
        f.circ(x, 24, 12.5, "#fff", color)
        f.text(x, 30, letter, 17, color, True)
        f.text(x+18, 30, meaning, 17.7, "#6e4829", False, 87, "start")
    f.path("M16 47H572", "#c7a16a", 1.4, dash="5 5")
    for y, item, cue, second, third, colored in (
            (76, "pan", "Novice cook", "D", "I", BLUE),
            (127, "chili", "Spice lover", "I", "D", ORANGE)):
        icon(f, item, 36, y, 43, -5)
        f.text(143, y+7, cue, 19.7, INK, True, 143)
        f.text(245, y+7, "S >", 19.6, INK, True)
        f.circ(290, y, 17, "#dceefc" if second == "D" else "#ffe3ce", colored)
        f.text(290, y+7, second, 20.4, colored, True)
        f.text(335, y+7, "> "+third, 19.6, INK, True)
        f.pencil_arrow(366, y, 400, y, 11, "#98612f", "#ffcf8d")
    f.ico("memory", 427, 76, 37, -8)
    f.text(515, 72, "Reopen", 20.2, GREEN, True)
    f.text(515, 94, "Write anew", 17.9, INK, False)
    f.ico("page", 426, 127, 37, -7)
    f.text(515, 123, "Keep", 20.2, GREY, True)
    f.text(515, 145, "Retain draft", 17.9, INK, False)
    f.end()


def draw():
    # Share the relevance and realization examples with the lunch illustration.
    source = ET.parse(ART / "QAMC-Fig2.svg").getroot()
    groups = {g.get(LABEL): g for g in source.iter() if g.get(LABEL)}
    with chdir(ART):
        art = run_path(str(ART / "draw.py"))["Art"]
        f = art(2, 1200, HEIGHT, 160, "What should a personal record change?",
                "Stage I binds a quiet venue requirement to Jo's meeting. Stage II restores it "
                "when the writer misses it. For a food comparison, a belief triggers a check "
                "without entering the edit. The two insets trace co-withdrawal and reopening.")
        f.serial = 100  # Reserve the original triptych IDs.
        insights(f, groups)
        middle(f)
        withdrawal(f)
        advice(f)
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
