"""Draw the two anonymous paper figures as editable SVGs.

Run this file in any directory. To render each SVG to a vector PDF, pass
--pdf with svglib and reportlab installed.
"""

from argparse import ArgumentParser
from html import escape
from math import cos, radians, sin
from pathlib import Path
from xml.etree import ElementTree

INK = "#17243C"
MUTED = "#526079"
LINE = "#D9E0EC"
BLUE = "#2B5891"
PALE_BLUE = "#EEF0FC"
TEAL = "#09685F"
PALE_TEAL = "#E7F5EF"
AMBER = "#8D4E12"
PALE_AMBER = "#FFF1D9"
PAPER = "#F5F7FB"
WHITE = "#FFFFFF"
ICONS = Path(__file__).resolve().parent / "icons"


class Figure:
    def __init__(self, stem, width, height, description):
        self.stem = stem
        self.bold_labels = []
        self.used_icons = set()
        self.parts = [
            f'<svg xmlns="http://www.w3.org/2000/svg" width="{width}" height="{height}" '
            f'viewBox="0 0 {width} {height}" role="img" aria-labelledby="title">',
            f'<title id="title">{escape(description)}</title>',
        ]

    def rect(self, x, y, w, h, fill, stroke="none", radius=8):
        self.parts.append(
            f'<rect x="{x}" y="{y}" width="{w}" height="{h}" rx="{radius}" '
            f'fill="{fill}" stroke="{stroke}" stroke-width="1.2"/>'
        )

    def dot(self, x, y, radius, color):
        self.parts.append(f'<circle cx="{x}" cy="{y}" r="{radius}" fill="{color}"/>')

    def label(self, x, y, value, size=17, color=INK, bold=False, align="start"):
        self.bold_labels.append(bold)
        weight = "bold" if bold else "normal"
        self.parts.append(
            f'<text x="{x}" y="{y}" font-family="Bitstream Vera Sans, Helvetica, sans-serif" font-size="{size}" '
            f'font-weight="{weight}" fill="{color}" text-anchor="{align}">{escape(value)}</text>'
        )

    def shape(self, commands, fill, stroke="none", width=1.2):
        self.parts.append(
            f'<path d="{commands}" fill="{fill}" stroke="{stroke}" stroke-width="{width}" '
            'stroke-linejoin="round"/>'
        )

    def ellipse(self, x, y, rx, ry, fill, stroke, opacity=1):
        self.parts.append(
            f'<ellipse cx="{x}" cy="{y}" rx="{rx}" ry="{ry}" fill="{fill}" fill-opacity="{opacity}" '
            f'stroke="{stroke}" stroke-width="1.4"/>'
        )

    def path(self, commands, color=LINE, width=1.6, dash=None):
        style = f' stroke-dasharray="{dash}"' if dash else ""
        self.parts.append(
            f'<path d="{commands}" fill="none" stroke="{color}" stroke-width="{width}" '
            f'stroke-linecap="round" stroke-linejoin="round"{style}/>'
        )

    def tip(self, x, y, angle, color):
        theta = radians(angle)
        dx, dy = cos(theta), sin(theta)
        bx, by = x - 9 * dx, y - 9 * dy
        self.shape(
            f"M{x} {y}L{bx + 4 * dy:.2f} {by - 4 * dx:.2f}"
            f"L{bx - 4 * dy:.2f} {by + 4 * dx:.2f}z", color
        )

    def arrow(self, x1, y, x2, color=BLUE):
        self.path(f"M{x1} {y}H{x2 - 2}", color, 2)
        self.tip(x2, y, 0, color)

    def icon(self, name, x, y, size, color=BLUE):
        self.used_icons.add(name)
        source = (ICONS / (name + ".svg")).read_text(encoding="utf-8")
        shapes = source.split("<svg", 1)[1].split(">", 1)[1].rsplit("</svg>", 1)[0]
        self.parts.append(
            f'<g transform="translate({x} {y}) scale({size / 24})" '
            f'fill="none" stroke="{color}" stroke-width="1.65" '
            f'stroke-linecap="round" stroke-linejoin="round">{shapes}</g>'
        )

    def badge(self, x, y, width, value, fill, ink, size=18):
        self.rect(x, y, width, 34, fill, radius=9)
        self.label(x + width / 2, y + 23, value, size, ink, True, "middle")

    def file(self, directory, pdf):
        svg = directory / (self.stem + ".svg")
        notice = (ICONS / "LICENSE").read_text(encoding="utf-8").replace("--", "—")
        credits = "<!-- Lucide 0.468.0: " + ", ".join(sorted(self.used_icons)) + "\n" + notice + "-->"
        document = "\n".join(self.parts + [credits, "</svg>", ""])
        ElementTree.fromstring(document)
        svg.write_text(document, encoding="utf-8")
        if pdf:
            import reportlab
            from reportlab import rl_config
            from reportlab.graphics import renderPDF
            from reportlab.graphics.shapes import String
            from reportlab.pdfbase.pdfmetrics import registerFont
            from reportlab.pdfbase.ttfonts import TTFont
            from svglib.svglib import svg2rlg

            font_dir = Path(reportlab.__file__).parent / "fonts"
            registerFont(TTFont("FigureRegular", str(font_dir / "Vera.ttf")))
            registerFont(TTFont("FigureBold", str(font_dir / "VeraBd.ttf")))
            rl_config.useA85 = False
            drawing = svg2rlg(str(svg))

            def labels(node):
                if isinstance(node, String):
                    yield node
                for child in getattr(node, "contents", ()):
                    yield from labels(child)

            for label, bold in zip(labels(drawing), self.bold_labels):
                label.fontName = "FigureBold" if bold else "FigureRegular"
            renderPDF.drawToFile(drawing, str(svg.with_suffix(".pdf")), invariant=1)


def person(f, x, y, shirt, hair, facing=1):
    """Small original editorial illustration, aligned to a seated baseline."""
    f.shape(f"M{x - 14} {y + 49}q2 -19 13 -20q12 0 15 20z", shirt)
    f.dot(x, y + 20, 10, "#DEAA85")
    f.shape(f"M{x - 11} {y + 20}q-2 -13 10 -13q9 0 12 9l-5 2q-2 -6 -6 -4q-3 7 -11 6z", hair)
    f.dot(x + 4 * facing, y + 20, 1.1, INK)


def scene(f, x, y, indoor):
    """Original vector scenes paraphrasing the observed drafts."""
    if indoor:
        f.rect(x, y, 251, 125, "#F3EDDF", radius=14)
        f.shape(f"M{x+9} {y+108}h233v8h-233z", "#E7D4BF")
        f.rect(x+26, y+17, 44, 44, "#CCE6EB", "#B88F72", 5)
        f.path(f"M{x+48} {y+18}v42m-21 -21h41", "#B88F72", 1.7)
        f.rect(x+178, y+15, 41, 51, "#EFE5D5", "#BC9B80", 5)
        for k, color in enumerate(("#BA958A", "#668B92", "#DEC270")):
            f.rect(x+185+k*8, y+29, 6, 23, color, radius=1)
        person(f, x+90, y+27, "#8599C1", "#31384D")
        person(f, x+164, y+28, "#D49A67", "#482D29", -1)
        f.shape(f"M{x+66} {y+78}h123l-12 24h-99z", "#A9785E", "#754A3B")
        f.path(f"M{x+86} {y+100}v13m82 -13v13", "#754A3B", 3)
        f.shape(f"M{x+111} {y+80}h32l-5 15h-32z", "#F9E8AB", "#684A38")
        f.path(f"M{x+113} {y+86}h22m-24 4h23m-16 -9l-4 14m13 -14l-4 14", "#B69D73", 1)
        f.dot(x+125, y+84, 2.5, "#507A77")
        f.dot(x+116, y+90, 2.5, "#976B9E")
    else:
        f.rect(x, y, 251, 125, "#E9F1F5", radius=14)
        f.dot(x+193, y+24, 13, "#F5CE80")
        f.shape(f"M{x+8} {y+84}q47 -43 110 -21q57 -23 125 12v36q-62 10 -118 3q-64 9 -117 -1z", "#CCDCC7")
        f.path(f"M{x+44} {y+80}v-48m0 20l14 -12", "#8B6A5A", 4)
        for col, dx, dy, size in (("#A9C9AA", 42, 30, 16), ("#91B59B", 28, 39, 13),
                                   ("#9CBD9B", 58, 36, 13)):
            f.dot(x+dx, y+dy, size, col)
        f.shape(f"M{x+101} {y+91}h80l15 24h-111z", "#D6A2A2", "#BE8694")
        f.path(f"M{x+106} {y+98}h79m-86 8h90m-63 -14l-4 21m21 -21v21m16 -21l4 21", "#F8D4CD", 1.4)
        person(f, x+110, y+48, "#8293AF", "#343949")
        person(f, x+173, y+42, "#D7A05E", "#68443A", -1)
        f.rect(x+138, y+97, 16, 10, "#B9855E", "#966C51", 2)
        f.path(f"M{x+142} {y+97}q4 -10 8 0", "#966C51", 1.5)


def motivation():
    f = Figure("cross_history_protocol", 560, 557,
               "One observed picnic request, two independently generated drafts and a separate test of a potential shared solution.")
    f.dot(43, 39, 26, PALE_BLUE)
    f.icon("user", 30, 26, 26, BLUE)
    f.shape("M80 16h450q12 0 12 12v28q0 12 -12 12H91l-13 8v-8q-10 -2 -10 -12V28q0 -12 12 -12z",
            PAPER, LINE)
    f.label(91, 40, "“Picnic or board games with friends?”", 20, INK, True)
    f.label(91, 59, "Task, plan and writer fixed", 15, MUTED)

    f.path("M282 69v18H143v26m139 -26h135v26", "#8A98BA", 1.7)
    f.tip(143, 114, 90, BLUE)
    f.tip(417, 114, 90, TEAL)

    f.label(17, 143, "EMPTY HISTORY", 17, BLUE, True)
    f.label(292, 143, "POLLEN SENSITIVITY", 17, TEAL, True)
    scene(f, 17, 155, False)
    scene(f, 292, 155, True)
    f.dot(33, 304, 15, BLUE)
    f.dot(308, 304, 15, TEAL)
    f.label(33, 310, "A", 18, WHITE, True, "middle")
    f.label(308, 310, "B", 18, WHITE, True, "middle")
    f.label(54, 311, "Lawn first", 23, INK, True)
    f.label(329, 311, "Indoors first", 23, INK, True)

    f.path("M417 325v18q0 16 -16 16h-31", TEAL, 1.7, "4 5")
    f.tip(370, 359, 180, TEAL)
    f.ellipse(247, 365, 134, 33, PALE_BLUE, "#8E9AC1")
    f.ellipse(313, 365, 134, 33, PALE_TEAL, "#72A69B", 0.68)
    f.label(280, 363, "Indoor board games", 19, INK, True, "middle")
    f.label(280, 385, "Potential shared plan", 17, MUTED, False, "middle")

    f.path("M18 418h524", LINE)
    f.label(18, 450, "Apply the rubric to each fixed draft", 21, INK, True)
    f.label(321, 481, "h0 · Ignore", 16, BLUE, True, "middle")
    f.label(472, 481, "h1 · Applicable", 16, TEAL, True, "middle")
    for y, draft, color in ((493, "Draft A", BLUE), (524, "Draft B", TEAL)):
        f.icon("scroll-text", 20, y + 1, 22, color)
        f.label(50, y + 19, draft, 17, INK, True)
        for i, (x, tint, ink) in enumerate(((257, PALE_BLUE, BLUE), (408, PALE_TEAL, TEAL))):
            f.rect(x, y, 128, 25, tint, radius=5)
            f.label(x + 64, y + 19, f"Grade({draft[-1]}, h{i})", 15, ink, True, "middle")
    return f


def framework():
    f = Figure("qamc_method", 1200, 584,
               "A contract-conditioned writer request, with an illustrated advice packet, two ranked views, source projection and fallback.")
    f.label(18, 27, "TASK & MEMORY", 17, BLUE, True)
    f.label(305, 27, "CONTRACT-CONDITIONED COMPILATION", 17, "#5B517E", True)
    f.label(897, 27, "WRITER REQUEST", 17, TEAL, True)
    f.path("M18 39h252m36 0h550m42 0h285", LINE, 2)

    # The task rail carries current context independently of the records.
    f.dot(41, 82, 23, PALE_BLUE)
    f.icon("user", 28, 69, 26, BLUE)
    f.shape("M77 56h181q12 0 12 12v37q0 12 -12 12H80l-13 7v-19V68q0 -12 10 -12z", "#EDF3FC", "#CEDBF0")
    f.label(84, 81, "Help me choose", 17, INK, True)
    f.label(84, 103, "a takeaway lunch.", 17, INK, True)
    f.arrow(271, 85, 304, BLUE)
    f.rect(305, 56, 268, 59, "#F0EDF8", "#CDC3E0", 16)
    f.icon("panels-top-left", 320, 71, 27, "#5B517E")
    f.label(355, 82, "Select writing contract", 16, INK, True)
    f.label(355, 102, "Request and current facts", 16, MUTED)
    f.path("M573 85H1038q13 0 13 13v20", "#4470A3", 2.5)
    f.tip(1051, 120, 90, BLUE)
    f.rect(657, 71, 222, 27, WHITE, radius=6)
    f.label(768, 90, "Task + optional plan", 18, BLUE, True, "middle")

    f.rect(312, 143, 554, 260, "#F7F6FB", "#E3DCEC", 20)
    f.path("M439 115v28", "#8F79B3", 1.8, "3 5")
    f.tip(439, 144, 90, "#6D568E")
    f.label(332, 173, "Advice · refine admitted evidence", 23, INK, True)
    f.label(332, 195, "Valid rankings and 0 < |J| < |B|", 17, MUTED)

    sources = (
        ("m1", "Prefers vegetarian", "Prioritize vegetarian", TEAL, PALE_TEAL),
        ("m2", "Peanut allergy", "Exclude peanuts", AMBER, PALE_AMBER),
        ("m3", "Likes quiet venues", "Consider quiet venues", "#626D8A", "#EEF0F6"),
    )

    def card(x, y, width, source):
        key, record, use, color, tint = source
        f.shape(f"M{x+7} {y}h{width-22}l15 14v36q0 7 -7 7h-{width-14}q-7 0 -7 -7v-43q0 -7 7 -7z", tint, color)
        f.path(f"M{x+width-15} {y+1}v13h14", color, 1.1)
        f.dot(x+22, y+21, 15, WHITE)
        f.label(x+22, y+27, key, 15, color, True, "middle")
        f.label(x+44, y+23, record, 17, INK, True)
        f.icon("link-2", x+15, y+38, 14, color)
        f.label(x+44, y+46, use, 16, color)

    f.label(21, 167, "Admitted packet (B, U)", 20, INK, True)
    f.label(21, 190, "Original records + attached uses", 16, MUTED)
    for y, source in zip((208, 274, 340), sources):
        card(20, y, 248, source)
        f.path(f"M268 {y+28}h19", source[3], 2)
    f.path("M288 236v132m0 -66h14q12 0 12 -12v-38q0 -11 11 -11h16m-27 49v26q0 11 11 11h16", "#8C91A7", 1.8)
    f.tip(342, 241, 0, "#707D9A")
    f.tip(342, 327, 0, "#707D9A")

    for y, label, icon, ids in ((211, "Intent prior", "history", (sources[0],)),
                               (297, "Query fit", "search", (sources[0], sources[1]))):
        f.rect(344, y, 173, 62, WHITE, "#D9D1E7", 12)
        f.label(357, y+24, label, 19, "#4E416A", True)
        f.icon(icon, 482, y+10, 21, "#695687")
        f.label(357, y+48, "Drive", 16, MUTED)
        for k, (key, _, _, ink, tint) in enumerate(ids):
            f.rect(408+k*43, y+33, 33, 21, tint, radius=6)
            f.label(424+k*43, y+49, key, 15, ink, True, "middle")

    f.path("M517 241h16q11 0 11 11v64q0 11 -11 11h-16m27 -44h15", "#8B7AA3", 2)
    f.dot(544, 283, 4, "#8B7AA3")
    f.path("M543 283h8q10 0 10 -10v-23h12m-12 23v26h12", "#8B7AA3", 2)
    f.tip(574, 250, 0, "#8B7AA3")
    f.tip(574, 299, 0, "#8B7AA3")

    f.rect(577, 212, 150, 62, PALE_TEAL, "#A9CCC1", 12)
    f.label(589, 237, "Agreement J", 18, TEAL, True)
    f.label(589, 259, "Both drive", 16, TEAL)
    f.rect(577, 282, 150, 74, PALE_AMBER, "#E4C999", 12)
    f.label(589, 305, "Exclusions X", 18, AMBER, True)
    f.label(589, 326, "One drives +", 16, AMBER)
    f.label(589, 346, "requester restriction", 13, AMBER)

    f.path("M727 241h13m49 0h22q15 0 15 15v20", TEAL, 2)
    f.path("M727 321h13m49 0h22q15 0 15 -15v-25", AMBER, 2)
    f.badge(740, 224, 49, "m1", PALE_TEAL, TEAL, 17)
    f.badge(740, 304, 49, "m2", PALE_AMBER, AMBER, 17)
    f.dot(826, 279, 19, "#E6E0F2")
    f.label(826, 286, "S", 20, "#584479", True, "middle")
    f.label(844, 371, "IDs in J or X", 16, "#584479", True, "end")
    f.path("M288 368q0 12 13 12h242", "#A3AFC0", 1.7, "4 5")
    f.path("M543 374v12", "#697690", 2)
    f.label(552, 385, "m3 + its use withheld", 16, MUTED)

    # The right-side sheet is the actual request interface, not an answer.
    f.shape("M908 121h249l24 23v220q0 14 -14 14H908q-14 0 -14 -14V135q0 -14 14 -14z",
            "#F9FCFB", "#89AFA6", 1.6)
    f.path("M1157 122v23h23", "#89AFA6", 1.6)
    f.icon("file-output", 913, 141, 27, TEAL)
    f.label(950, 158, "Compiled prompt", 20, INK, True)
    f.label(913, 190, "Task, plan if present", 17, BLUE)
    f.path("M842 269h17q14 0 14 -13v-7q0 -13 14 -13h22", TEAL, 2.3)
    f.tip(911, 236, 0, TEAL)
    f.path("M842 289h17q14 0 14 12t14 12h22", AMBER, 2.3)
    f.tip(911, 313, 0, AMBER)
    for y, source in zip((206, 272), sources):
        card(913, y, 248, source)
    f.label(913, 354, "Verbatim · source order", 16, TEAL, True)
    f.path("M1051 378v22", TEAL, 2)
    f.tip(1051, 401, 90, TEAL)
    f.dot(969, 433, 23, PALE_TEAL)
    f.icon("bot", 954, 418, 30, TEAL)
    f.label(1000, 438, "Writer", 20, INK, True)
    f.arrow(1071, 433, 1098, TEAL)
    f.label(1105, 439, "Answer", 17, TEAL, True)

    f.path("M273 398v56q0 15 15 15h603q15 0 15 -15v-75", "#8795AC", 1.7, "6 5")
    f.tip(906, 379, -90, "#8795AC")
    f.rect(308, 448, 504, 34, WHITE)
    f.label(560, 472, "Ineligible for refinement: keep the admitted packet", 17, MUTED, True, "middle")
    # The letter path has two separately intervenable stages.
    f.rect(18, 495, 1164, 78, "#F0F6FA", "#CADCE4", 14)
    f.label(35, 526, "Letter contract", 20, INK, True)
    f.label(35, 551, "Eligible compiled path", 16, MUTED)
    f.path("M251 508v51", "#C1D1DA", 1.5)
    f.label(272, 526, "Select source records", 18, BLUE, True)
    f.label(272, 551, "Recipient and expression scope", 16, MUTED)
    f.arrow(532, 534, 575, BLUE)
    f.label(597, 526, "Write the letter", 18, INK, True)
    f.label(597, 551, "Facts and wording", 16, MUTED)
    f.arrow(778, 534, 821, BLUE)
    f.label(845, 526, "Render authorized emphasis", 18, TEAL, True)
    f.label(845, 551, "Same prose, bold delimiters added", 16, MUTED)
    return f


def main():
    parser = ArgumentParser(description=__doc__)
    parser.add_argument("--pdf", action="store_true", help="also write vector PDF companions")
    parser.add_argument("--output", type=Path, default=Path(__file__).resolve().parent)
    args = parser.parse_args()
    args.output.mkdir(parents=True, exist_ok=True)
    for build in (motivation, framework):
        build().file(args.output, args.pdf)


if __name__ == "__main__":
    main()
