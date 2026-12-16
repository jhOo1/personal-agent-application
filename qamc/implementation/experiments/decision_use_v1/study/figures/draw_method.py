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
MIDDLE_Y = 212
MIDDLE_H = 362
BOTTOM_Y = MIDDLE_Y + MIDDLE_H + 14
BOTTOM_H = 156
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
    f.start("Two cafés and two personal records", "translate(0 56)")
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
            (1, 198, "Preference", "I like quiet cafés.", BLUE, "#dceefa"),
            (2, 263, "Belief", "Quiet cafés serve better food.", ORANGE, "#ffe5d0")):
        f.start(title)
        f.box(16, y-29, 277, 58, "#fff", "#99b0c7", 1.35, "", 10, .47)
        f.box(23, y-24, 40, 24, tint, "none", 0, "", 6, .2)
        f.symbol(43, y-7, "m", i, 19.7, ink, True)
        f.text(74, y-6, title, 18.6, ink, True, 195, "start")
        f.text(23, y+20, body, 18, INK, False, 262, "start")
        f.end()
    f.end()


def friend(f, x, y):
    f.start("Lunch companion", f"translate({x} {y})")
    outline = "#373353"
    f.path("M-17 20Q-16 10 -6 9H6Q16 10 17 20Z", outline, 2, "#78c6cf")
    f.path("M-6 10Q0 19 6 10", outline, 1.7, "#f9c490")
    f.path("M-6 15V20M6 15V20M-21 20H21", outline, 1.9)
    for dx in (-15, 15):
        f.circ(dx, -4, 4, "#f7b77d", outline, 1.9)
    f.path("M-15 -11C-14 -21 14 -21 15 -11V-2C15 15 -15 15 -15 -2Z", outline, 2, "#ffce9d")
    f.path("M-15 -5Q-21 -17 -11 -18Q-8 -23 0 -20Q12 -23 13 -15Q18 -14 15 -5"
           "L9 -10Q1 -9 -4 -14Q-6 -9 -13 -10Z", outline, 2, "#835441")
    for dx in (-6, 6):
        f.circ(dx, -4, 4, "#ffead8", outline, 1.45)
        f.circ(dx, -4, 1.35, outline)
    f.path("M-2 -4H2M-4 3Q0 7 4 3", outline, 1.55)
    f.end()


def discovery(f):
    f.start("Discovery ≠ Differentiation", "translate(405 0)")
    f.box(0, 4, 390, 193, "#fff6e3", "#c18146", 1.7, "4 4", 13, .97)
    f.text(195, 33, "Discovery ≠ Differentiation", 21.7, INK, True, 375)
    f.box(16, 47, 266, 43, "#fffdf8", "#bc8642", 1.65, "", 19, .65)
    f.ico("magnifying-glass-tilted-left", 44, 68, 34)
    f.text(164, 75, "Peanut-free lunch", 20.5, ORANGE, True, 205)
    f.pencil_arrow(288, 69, 318, 69, 10, "#ad6630", "#ffd897")
    f.ico("tofu", 350, 68, 56, 7)
    f.text(195, 119, "Who might pick Oak’s tofu bowl?", 20, INK, True, 362)
    f.path("M12 132H378", "#c38847", 1.35, dash="4 5")
    f.path("M196 143V184", "#ce9c56", 1.35, dash="4 4")
    for x, label in ((10, "Allergy"), (203, "No allergy")):
        if x == 10:
            f.ico("user", x+26, 164, 45)
        else:
            friend(f, x+25, 164)
        f.text(x+98, 171, label, 18.1, GREEN, True, 110)
        f.path(f"M{x+154} 165l6 7 13 -18", GREEN, 3.5)
    f.end()


def overview(f):
    f.start("Query-Adaptive Memory Control")
    f.add('<defs><linearGradient id="flow" x1="0%" x2="100%">'
          '<stop offset="0.25" stop-color="#eff7ff"/><stop offset="0.52" stop-color="#f7f4ff"/>'
          '<stop offset="0.69" stop-color="#fbf5ff"/><stop offset="0.82" stop-color="#eff9ed"/>'
          '</linearGradient></defs>')
    f.box(5, 0, 1190, MIDDLE_H, "url(#flow)", "#626389", 2, "8 5", 17)
    f.path("M17 48H1182 M303 59V346", "#9c9eb9", 1.45, dash="5 5")
    f.ico("agent", 67, 25, 44, 4)
    f.text(150, 32, "QAMC", 24.3, PURPLE, True)
    f.path("M108 38Q148 35 193 38", "#af86bd", 2.5)
    f.ico("memory", 233, 24, 40, -6)
    for n, x, title, hue in ((1, 330, "Link to a decision", BLUE),
                             (2, 604, "Inspect the draft", PURPLE),
                             (3, 919, "Compile editor input", GREEN)):
        f.circ(x, 24, 15, hue)
        f.text(x, 31, str(n), 19.5, "#fff", True)
        f.text(x+24, 31, title, 20.6, hue, True, 229, "start")
    for x in (545, 840):
        f.pencil_arrow(x, 24, x+31, 24, 10, "#67577a", "#e3d8f7")
    f.path("M315 185H1180", "#ab92b9", 1.35, dash="5 5")
    f.end()


def review(f, i):
    personal = i == 1
    hue, tint = (BLUE, "#dceefa") if personal else (ORANGE, "#ffe5d0")
    f.start("Identify the decision and link the source")
    f.ico("user" if personal else "curious", 339, 30, 48)
    f.bubble(373, 4, 192, 52, "q", "L", .55, 1.75, 10, 11, .65, 8)
    question = ["Where should", "we meet?"] if personal else ["Which café has", "better food?"]
    f.lines(469, 30, question, 19.7, 22, BLUE, True, 187)
    f.path("M468 57V70 M463 65L468 70 473 65", BLUE, 1.8)
    f.box(317, 74, 248, 41, "#fff", "#9bafcc", 1.5, "", 11, .4)
    f.box(323, 79, 51, 31, tint, "none", 0, "", 8, .2)
    f.symbol(347, 100, "m", i, 21, hue, True)
    f.ico("link", 392, 94, 33, -13)
    f.text(484, 101, "Venue choice" if personal else "Food quality", 19.2, hue, True, 150)
    f.pencil_arrow(568, 94, 594, 94, 8, "#745d8a", "#dfd4f4")
    f.end()

    f.start("Inspect a passage in the draft")
    f.ico("page", 619, 31, 41, -6)
    if personal:
        f.text(685, 38, "Meet at", 19.6, INK)
        pos, line, wrong = 726, 38, "Oak."
    else:
        f.text(713, 25, "Elm, because", 19.6, INK)
        pos, line, wrong = 662, 49, "it’s quiet."
    length = f.text(pos, line, wrong, 19.6, RED, True, 110, "start")
    f.path(f"M{pos} {line+7}q{length*.5} -2 {length} -1", "#d96d60", 2.6)
    f.ico("magnifying-glass-tilted-left", 621, 92, 42)
    f.lines(711, 92, ["Missed", "preference"] if personal else ["Unsupported", "inference"],
            19.3, 22, hue, True, 136)
    f.end()


def passage(f, i):
    """Trace the restored record or a separate instruction across the editor boundary."""
    f.start("Evidence crosses" if i == 1 else "Only the check crosses")
    f.path("M893 4V119", "#9193ae", 2, dash="5 5")
    if i == 1:
        route = "M782 91H814Q824 91 824 81V42Q824 32 834 32H935"
        f.path(route, "#38699a", 14)
        f.path(route, "#bfe4ff", 10)
        f.path("M929 26V20L946 32 929 44V38", "#38699a", 2, "#bfe4ff")
        f.box(862, 13, 60, 38, "#e1f2ff", "#31648c", 1.8, "", 9, .5)
        f.symbol(892, 38, "m", 1, 22, BLUE, True)
        f.ico("link", 824, 66, 34, -58)
        f.circ(893, 90, 16, "#d7f2d1", "#42805e", 1.75)
        f.path("M885 90l6 6 12 -14", GREEN, 3.5)
    else:
        f.path("M782 78H796Q805 78 805 68V43Q805 32 818 32H914", PURPLE, 2.5, dash="5 5")
        f.pencil_arrow(910, 32, 945, 32, 10, PURPLE, "#fff", True)
        f.box(827, 13, 80, 38, "#f5edff", "#8e67a0", 1.65, "", 9, .6)
        f.text(867, 39, "Check", 19, PURPLE, True, 75)
        f.path("M782 103H890", "#b05c38", 2.4)
        f.box(809, 86, 49, 34, "#ffe5d0", "#c2754d", 1.5, "", 8)
        f.symbol(833, 109, "m", 2, 20, ORANGE, True)
        icon(f, "lock", 893, 99, 37, -6)
    f.end()


def draft_token(f, x, y):
    f.start("Draft y", f"translate({x} {y}) rotate(-5)")
    f.path("M-13 -16H4L13 -7V16H-13Z", "#41395c", 1.65, "#fff8dd")
    f.path("M4 -16L13 -7H4Z", "#41395c", 1.5, "#f6cd59")
    f.text(0, 5, "y", 18, INK, True)
    f.end()


def edit(f, i):
    first = i == 1
    f.start("Restore" if first else "Recheck")
    f.box(949, 2, 232, 58, "#fff", "#72a486", 1.5, "", 12, .45)
    f.text(1065, 22, "Restore preference" if first else "Recheck the claim", 19.4, GREEN, True, 217)
    f.text(999, 48, "q + y +", 18.8, INK, True)
    f.box(1043, 26, 122, 31, "#e0f0ff" if first else "#f3edfd", "none", 0, "", 7)
    if first:
        f.ico("memory", 1076, 41, 30, -3)
        f.symbol(1122, 47, "m", 1, 20, BLUE, True)
    else:
        f.ico("content-ink-pen-write", 1073, 40, 29, 4)
        f.text(1125, 47, "c(q)", 18.9, PURPLE, True)
    f.ico("agent", 967, 95, 60, 4 if first else -3)
    f.bubble(1010, 69, 171, 51, "a", "L", .53, 1.75, 12, 10, .63, 7)
    reply = [[("Meet at Elm.", ELM, True)], "It’s quieter."] if first else [[("Oak", OAK, True), " scores"], "higher for food."]
    f.lines(1096, 94, reply, 18.1, 21, m=164)
    f.end()


def middle(f):
    f.start("Two independent requests", f"translate(0 {MIDDLE_Y})")
    overview(f)
    sources(f)
    for i, y in ((1, 55), (2, 191)):
        f.start("Meeting" if i == 1 else "Food", f"translate(0 {y})")
        review(f, i)
        passage(f, i)
        edit(f, i)
        f.end()
    f.start("Keep a draft if no issue warrants an edit")
    f.path("M320 337H555M968 337H1175", "#acaac0", 1.3)
    f.text(653, 344, "No issue found", 19.2, GREY, True)
    f.pencil_arrow(748, 337, 789, 337, 10, GREY, "#ece9f9")
    draft_token(f, 814, 337)
    f.text(896, 344, "Keep draft", 19.2, GREY, True)
    f.end()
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


def local_use(f):
    f.start("One preference linked to two decisions", f"translate(5 {BOTTOM_Y})")
    f.box(0, 0, 1190, BOTTOM_H, "#fff8e9", "#c88431", 1.7, "6 5", 13)
    f.text(131, 36, "One record, two uses", 21.1, INK, True, 248)
    f.ico("memory", 47, 93, 55, -5)
    f.bubble(91, 58, 147, 70, "q", "L", .48, 1.8, 12, 10, .55)
    f.symbol(164, 85, "m", 1, 21, BLUE, True)
    f.text(164, 112, "“quiet”", 21.3, BLUE, True)
    f.path("M239 92H257Q268 92 268 81V49Q268 39 279 39H304M268 80V109Q268 118 279 118H304",
           BLUE, 2.2)
    for y, label, instruction in ((39, "Search", "Find quiet cafés"), (118, "Rank", "Favor quiet cafés")):
        f.start(label)
        f.path(f"M296 {y-6}l8 6 -8 6", BLUE, 2.2)
        f.box(310, y-30, 323, 60, "#fff", "#ba9a70", 1.6, "", 10, .6)
        f.ico("magnifying-glass-tilted-left" if y == 39 else "link", 336, y, 36, -5)
        f.text(396, y+7, label, 19.5, PURPLE, True, 84)
        f.path(f"M440 {y-21}v42", "#d6baa0", 1.35)
        f.text(536, y+7, instruction, 18.9, INK, False, 178)
        f.end()
    f.start("Shortlist fixed so remove the search link")
    f.text(730, 29, "Shortlist fixed", 19.3, ORANGE, True, 170)
    f.path("M646 52H812", "#ab6a4e", 2.4, dash="5 5")
    scissors(f, 727, 52)
    f.box(825, 8, 350, 63, "#fffaf5", "#cb8c66", 1.55, "5 4", 12)
    icon(f, "elm", 868, 39, 68)
    icon(f, "oak", 942, 39, 68)
    f.text(1075, 46, "Link removed", 19.8, ORANGE, True, 187)
    f.end()
    f.start("Use quiet to rank the same two places")
    f.text(730, 105, "Keep this link", 19.3, GREEN, True, 170)
    f.pencil_arrow(645, 130, 813, 130, 12, "#45855f", "#ccecad")
    f.ico("link", 731, 130, 38, -15)
    f.box(825, 86, 350, 63, "#edf8e8", "#629973", 1.55, "", 12)
    f.ico("agent", 866, 115, 58, 4)
    f.bubble(910, 95, 252, 46, "a", "L", .51, 1.8, 12, 10, .6, 7)
    f.text(1036, 125, [("Elm", ELM, True), " ranks above ", ("Oak.", OAK, True)], 20.2, INK, False, 243)
    f.end()
    f.end()


def draw():
    # Reuse both outer panels and redraw the discovery example in the center.
    source = ET.parse(ART / "QAMC-Fig2.svg").getroot()
    groups = {g.get(LABEL): g for g in source.iter() if g.get(LABEL)}
    top = groups["Conceptual distinctions illustrated with the same lunch"]
    top.remove(groups["Discovery ≠ Differentiation"])
    with chdir(ART):
        art = run_path(str(ART / "draw.py"))["Art"]
        f = art(2, 1200, HEIGHT, 160, "What should a personal record change?",
                "After three lunch examples, the preference for quiet favors Elm for a meeting. "
                "A belief about quiet restaurants prompts a check but the higher food rating "
                "favors Oak. With a fixed shortlist, quiet still matters for ranking.")
        f.serial = 100  # Reserve the original triptych IDs.
        f.add(ET.tostring(top, encoding="unicode"))
        discovery(f)
        middle(f)
        local_use(f)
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
