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
    for n, x, title, hue in ((1, 328, "Plan decisions", BLUE), (2, 548, "Verify links", PURPLE),
                             (3, 748, "Inspect draft", "#964818"), (4, 976, "Compile the edit", GREEN)):
        f.circ(x, 24, 15, hue)
        f.text(x, 31, str(n), 19.5, "#fff", True)
        f.text(x+24, 31, title, 19.8, hue, True, 186, "start")
    for x in (493, 691, 917):
        f.pencil_arrow(x, 24, x+31, 24, 10, "#67577a", "#e3d8f7")
    f.path("M315 185H1180", "#ab92b9", 1.35, dash="5 5")
    f.end()


def review(f, i):
    personal = i == 1
    hue, tint = (BLUE, "#dceefa") if personal else (ORANGE, "#ffe5d0")
    f.start("Plan from the request")
    f.ico("user" if personal else "curious", 334, 34, 47)
    f.bubble(366, 4, 150, 61, "q", "L", .55, 1.75, 10, 11, .65, 8)
    question = ["Where should", "we meet?"] if personal else ["Which café has", "better food?"]
    f.lines(441, 34, question, 18.4, 23, BLUE, True, 145)
    f.path("M441 66V78 M436 73L441 78 446 73", BLUE, 1.8)
    f.box(320, 82, 185, 34, "#fff", "#98b3cc", 1.35, "", 9, .4)
    f.text(412, 106, "Choose a venue" if personal else "Compare food", 19, BLUE, True, 173)
    f.end()
    f.start("Verify the source and the proposed use")
    f.pencil_arrow(507, 99, 535, 99, 8, "#745d8a", "#dfd4f4")
    f.box(537, 6, 168, 110, "#fff", "#b4a5cb", 1.35, "", 11, .48)
    f.box(543, 12, 156, 36, tint, "none", 0, "", 7)
    f.symbol(562, 36, "m", i, 19.5, hue, True)
    f.text(637, 36, "quiet" if personal else "better food", 18.4, hue, True, 110)
    f.path("M549 58H691", "#b4a5cb", 1.4, dash="4 4")
    f.ico("link", 559, 58, 32, -14)
    use = ["Rank by", "noise level"] if personal else ["Prompt a", "review only"]
    f.lines(621, 87, use, 18.6, 21, PURPLE, True, 155)
    f.end()
    f.start("Locate an issue in the draft")
    f.ico("page", 735, 32, 36, -6)
    if personal:
        f.text(796, 39, "Meet at", 18.8, INK)
        pos, line, wrong = 836, 39, "Oak."
    else:
        f.text(819, 26, "Elm, because", 18.6, INK)
        pos, line, wrong = 776, 49, "it’s quiet."
    length = f.text(pos, line, wrong, 18.8, RED, True, 106, "start")
    f.path(f"M{pos} {line+7}q{length*.5} -2 {length} -1", "#d96d60", 2.6)
    f.ico("magnifying-glass-tilted-left", 737, 93, 39)
    f.lines(822, 91, ["Missed", "preference"] if personal else ["Unsupported", "inference"],
            18.8, 22, hue, True, 135)
    if personal:
        f.path("M887 87H901V35Q901 28 909 28H927V21L944 33L927 45V38H911V89Q911 97 903 97H887Z",
               "#417748", 1.9, "#bde7ab")
        f.ico("link", 906, 64, 32, -55)
    else:
        f.path("M887 98H909", "#b05c38", 2.5)
        icon(f, "lock", 914, 98, 29, -8)
        f.path("M887 79H900Q906 79 906 72V39Q906 33 912 33H918", "#615372", 2.4, dash="5 5")
        f.pencil_arrow(915, 33, 944, 33, 11, "#605669", "#fff", True)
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
    f.text(1065, 22, "Restore" if first else "Recheck", 19.8, GREEN, True)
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


def advice(f):
    f.start("Menu advice for two cooks", f"translate(5 {BOTTOM_Y})")
    f.box(0, 0, 588, BOTTOM_H, "#fff9e9", "#bb8643", 1.8, "6 6", 14)
    f.ico("menu", 38, 24, 41, -8)
    f.text(79, 31, "Menu advice", 22, INK, True, 151, "start")
    f.path("M232 11V37", "#c7a16a", 1.6)
    f.text(405, 31, "One preference per cook", 20, "#785126", False, 325)
    f.path("M16 47H572", "#c7a16a", 1.4, dash="5 5")
    for y, item, cue, second, third, colored in (
            (76, "pan", "Basic skills", "D", "I", BLUE),
            (127, "chili", "Likes spice", "I", "D", ORANGE)):
        icon(f, item, 36, y, 43, -5)
        f.text(143, y+7, cue, 19.7, INK, True, 143)
        f.text(245, y+7, "S >", 19.6, INK, True)
        f.circ(290, y, 17, "#dceefc" if second == "D" else "#ffe3ce", colored)
        f.text(290, y+7, second, 20.4, colored, True)
        f.text(335, y+7, "> "+third, 19.6, INK, True)
        f.pencil_arrow(366, y, 400, y, 11, "#98612f", "#ffcf8d")
    f.ico("link", 427, 76, 35, -14)
    f.lines(514, 76, ["Check recipe", "difficulty"], 18.6, 21, PURPLE, True, 139)
    f.ico("page", 426, 127, 37, -7)
    f.lines(514, 127, ["Skip review", "Keep draft"], 18.6, 21, GREY, True, 139)
    f.end()


def letter(f):
    f.start("Write on behalf of the user", f"translate(608 {BOTTOM_Y})")
    f.box(0, 0, 587, BOTTOM_H, "#fff5ed", "#ab6843", 1.8, "6 6", 14)
    f.ico("envelope-letter", 37, 24, 43, -9)
    f.text(77, 31, "Letter to Oak", 22, INK, True, 166, "start")
    f.path("M244 11V37", "#c58f71", 1.6)
    f.text(413, 31, "Ask about peanuts", 20, "#804025", False, 307)
    f.path("M16 47H571", "#c58f71", 1.4, dash="5 5")
    f.ico("memory", 36, 71, 36, -9)
    f.text(151, 78, "Select for Oak", 19.7, INK, True, 193)
    f.path("M23 102l6 6 12 -16", GREEN, 3.5)
    f.text(53, 109, "Bold key questions.", 19.4, GREEN, True, 194, "start")
    f.path("M25 127l14 14M39 127l-14 14", GREY, 2.7)
    f.text(53, 141, "Friends call me Jo.", 19.4, GREY, False, 194, "start")
    f.path("M51 133Q127 134 225 133", "#746576", 2.1)
    f.pencil_arrow(252, 107, 295, 107, 11, "#855635", "#ffce8b")
    f.ico("content-ink-pen-write", 338, 69, 34, 6)
    f.text(464, 78, "Apply emphasis", 19.7, INK, True, 190)
    f.bubble(310, 90, 259, 57, "a", "L", .46, 1.8, 11, 12, .72, 7)
    f.lines(440, 118, ["Dear Oak team,", [("Is the bowl peanut-free?", INK, True)]], 19, 22, m=251)
    f.end()


def draw():
    # Preserve the lunch triptych from the original editable illustration.
    source = ET.parse(ART / "QAMC-Fig2.svg").getroot()
    groups = {g.get(LABEL): g for g in source.iter() if g.get(LABEL)}
    top = groups["Conceptual distinctions illustrated with the same lunch"]
    with chdir(ART):
        art = run_path(str(ART / "draw.py"))["Art"]
        f = art(2, 1200, HEIGHT, 160, "What should a personal record change?",
                "After three lunch examples, the preference for quiet favors Elm for a meeting. "
                "A belief about quiet restaurants prompts a check but the higher food rating "
                "favors Oak. Separate examples show selective rereading and a letter to Oak.")
        f.serial = 100  # Reserve the original triptych IDs.
        f.add(ET.tostring(top, encoding="unicode"))
        middle(f)
        advice(f)
        letter(f)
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
