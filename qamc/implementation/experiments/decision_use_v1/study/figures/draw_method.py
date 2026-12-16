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
MID_HEIGHT = 518
# Keep the original top and letter sections at their native scale.
LETTER_OFFSET = 216 + MID_HEIGHT + 20 - 398
HEIGHT = LETTER_OFFSET + 584


def icon(f, name, x, y, width, angle=0):
    """Place one of the new local SVG drawings in the same coordinates as Art.ico."""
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
    f.start("Two cafés and two personal records")
    f.box(5, 0, 340, 390, "#eff7ff", "#4875a3", 1.9, "7 6", 16)
    for x, name, label, score in ((90, "elm", "Quiet", 3), (258, "oak", "Busy", 5)):
        icon(f, name, x, 62, 150)
        f.text(x+15, 139, label, 20.2, INK, True)
        stars(f, x, 188, score)
    f.ico("muted-speaker", 54, 131, 32, -9)
    f.start("Sounds of a busy room", "translate(225 128) rotate(-9)")
    f.path("M-13 -5H-7L1 -12V12L-7 5H-13Z", "#343447", 2.1, "#ffad62")
    f.path("M6 -6Q12 0 6 6M10 -10Q20 0 10 10", "#343447", 2.2)
    f.end()
    f.text(175, 165, "Food ratings", 19.6, BLUE, True)
    f.path("M24 158Q55 157 102 158 M248 158Q272 157 325 158", "#8daac4", 1.5)
    f.path("M18 217H332", "#7e9cba", 1.5, dash="5 6")
    f.box(61, 205, 228, 32, "#eff7ff", "none", 0, "")
    f.ico("memory", 91, 222, 42, -6)
    f.text(197, 230, "My memories", 21.4, INK, True)
    for i, y, title, body, ink, tint in (
            (1, 279, "Preference", "I like quiet cafés.", BLUE, "#dceefa"),
            (2, 349, "Belief", "Quiet cafés serve better food.", ORANGE, "#ffe5d0")):
        f.start(title)
        f.box(17, y-31, 316, 62, "#ffffff", "#99b0c7", 1.35, "", 10, .47)
        f.box(26, y-24, 46, 27, tint, "none", 0, "", 6, .2)
        f.symbol(49, y-5, "m", i, 20.5, ink, True)
        f.text(83, y-4, title, 19.3, ink, True, 225, "start")
        f.text(29, y+22, body, 19.1, INK, False, 294, "start")
        f.end()
    f.end()


def review(f):
    f.start("QAMC inspects each decision separately")
    f.add('<defs><linearGradient id="review" x1="0%" x2="100%">'
          '<stop offset="0.48" stop-color="#faf5ff"/><stop offset="0.68" stop-color="#eff9ed"/>'
          '</linearGradient></defs>')
    f.box(391, 0, 804, 390, "url(#review)", "#746283", 1.9, "7 6", 16)
    f.ico("magnifying-glass-tilted-left", 432, 28, 46)
    f.text(631, 36, [("QAMC", PURPLE, True), "   Decision review"], 23.6, INK, True, 334)
    f.path("M490 44Q529 40 566 44", "#af86bd", 2.7)
    f.circ(581, 28, 2.6, PURPLE)
    for i, y, face, question, draft, wrong, issue, ink, tint in (
            (1, 55, "user", "Where should we meet?", "Meet at ", "Oak.", "Missed preference", BLUE, "#e1efff"),
            (2, 222, "curious", "Which café has better food?", "Elm, ", "because it’s quiet.", "Unsupported claim", ORANGE, "#ffe9d5")):
        f.start("Check " + question, f"translate(0 {y})")
        f.ico(face, 432, 29, 56)
        f.bubble(477, 2, 337, 49, "q", "L", .5, 1.8, 13, 13, .76, 8)
        f.text(645, 34, question, 20.4, BLUE, True, 316)
        f.ico("page", 431, 82, 43, -8)
        f.text(461, 89, "Draft", 19.5, GREY, True, 60, "start")
        start = 531
        pos = start + f.text(start, 89, draft, 19.7, INK, False, 123, "start")
        length = f.text(pos, 89, wrong, 19.7, RED, True, 201, "start")
        f.path(f"M{pos} 96 q{length*.5} -2.7 {length} -1", "#d96d60", 2.6)
        f.box(408, 112, 407, 40, "#fff", "#bda4ca", 1.4, "", 9, .39)
        f.symbol(433, 138, "m", i, 20.3, ink, True)
        f.ico("link", 472, 132, 30, -14)
        f.text(541, 139, "Venue" if i == 1 else "Quality", 19, PURPLE, True, 94)
        f.box(594, 116, 216, 32, tint, "none", 0, "", 6, .2)
        f.text(702, 139, issue, 18.9, ink, True, 209)
        f.end()
    f.path("M405 214Q805 212 1180 214", "#ab92b9", 1.3, dash="5 6")
    # A memory reaches the reviewer on either path.
    f.path("M345 273H360V190Q360 182 368 182H377V175L394 188L377 201V194H372V277Q372 285 364 285H345Z",
           "#355981", 1.9, "#badcf6")
    f.pencil_arrow(345, 353, 393, 353, 13.2, "#ae5a2a", "#ffd6a8")
    f.end()


def replies(f):
    f.start("Separate the inspection from the edit")
    f.ico("content-ink-pen-write", 922, 27, 42, -4)
    f.text(1050, 35, "Editor input", 23, INK, True, 226)
    # Start at the verified use. The second path ends the belief at the
    # reviewer, then transmits just a request for a new judgment.
    f.path("M815 181H841V86Q841 79 848 79H878V71L898 85L878 99V91H854V185Q854 193 846 193H815Z",
           "#417748", 1.9, "#bde7ab")
    f.ico("link", 848, 136, 37, -55)
    f.path("M815 354H848V324", "#b05c38", 2.5)
    icon(f, "lock", 848, 320, 32, -7)
    f.path("M848 293V253Q848 251 852 251H863", "#555469", 2.1, dash="4 4")
    f.pencil_arrow(862, 251, 900, 251, 12, "#605669", "#fff", True)
    for i, y, action, detail, reply in (
            (1, 53, "Restore", ["Draft + ", ("my preference", BLUE, True)],
             [[("Meet at Elm.", ELM, True)], "It’s quieter."]),
            (2, 220, "Recheck", ["Draft + ", ("food ratings", GREEN, True)],
             [[("Oak", OAK, True), " scores"], "higher for food."])):
        f.start(action, f"translate(0 {y})")
        f.box(902, 0, 275, 65, "#fff", "#72a486", 1.5, "", 13, .56)
        if i == 1:
            f.text(1005, 26, action, 21.1, GREEN, True)
            f.box(1064, 4, 57, 27, "#dceefa", "none", 0, "", 6, .2)
            f.symbol(1093, 24, "m", 1, 20, BLUE, True)
        else:
            f.text(1039, 26, action, 21.1, GREEN, True)
        f.text(1038, 53, detail, 19.3, INK, False, 264)
        f.ico("agent", 922, 116, 82, 4 if i == 1 else -3)
        f.bubble(976, 82, 204, 68, "a", "L", .55, 1.88, 14, 12, .88, 7)
        f.lines(1078, 116, reply, 20.2, 26, m=186)
        f.end()
    f.end()


def advice(f):
    f.start("One withheld preference per cook", "translate(0 406)")
    f.box(5, 0, 1190, 112, "#fff9e9", "#bb8643", 1.8, "6 6", 14)
    f.ico("menu", 49, 56, 65, -8)
    f.text(164, 43, "Menu advice", 21.4, INK, True, 156)
    f.text(164, 76, "Two profiles", 19.6, GREY, False, 146)
    f.path("M254 15V97", "#c39f65", 1.4, dash="4 6")
    for y, item, cue, second, third, colored in (
            (31, "pan", "Simple meals", "D", "I", BLUE),
            (81, "chili", "Spicy food", "I", "D", ORANGE)):
        icon(f, item, 294, y, 48, -5)
        f.text(400, y+7, cue, 20, INK, True, 155)
        f.text(525, y+7, "S  >", 19.6, INK, True)
        f.circ(574, y, 17, "#dceefc" if second == "D" else "#ffe3ce", colored)
        f.text(574, y+7, second, 20.4, colored, True)
        f.text(623, y+7, ">  "+third, 19.6, INK, True)
        f.pencil_arrow(669, y, 718, y, 11, "#98612f", "#ffcf8d")
    f.ico("link", 755, 31, 36, -12)
    f.text(875, 38, "Check difficulty", 19.5, PURPLE, True, 186)
    f.pencil_arrow(972, 31, 1011, 31, 10, "#417748", "#bde7ab")
    f.text(1102, 38, "Write if linked", 19.7, GREEN, True, 166)
    f.ico("page", 755, 81, 38, -7)
    f.text(875, 88, "Skip review", 19.5, GREY, True, 186)
    f.pencil_arrow(973, 81, 1011, 81, 10, GREY, "#eeeaf2")
    f.text(1102, 88, "Keep the draft", 19.7, GREY, True, 166)
    f.end()


def middle(f):
    f.start("What should a record change?", "translate(0 216)")
    sources(f)
    review(f)
    replies(f)
    advice(f)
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
        f = art(2, 1200, HEIGHT, 160, "What should a personal record change?",
                "After three lunch examples, the preference for quiet favors Elm for a meeting. "
                "A belief about quiet restaurants prompts a check but the higher food rating "
                "favors Oak. Separate examples show selective rereading and a letter to Oak.")
        f.serial = 100  # Reserve the original IDs for the two reused rows.
        f.add(ET.tostring(top, encoding="unicode"))
        middle(f)
        f.start("Correspondence", f"translate(0 {LETTER_OFFSET})")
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
