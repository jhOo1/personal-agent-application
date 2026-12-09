"""Draw the two anonymous paper figures as editable SVGs.

Run this file in any directory. To render each SVG to a vector PDF, pass
--pdf with svglib and reportlab installed.
"""

from argparse import ArgumentParser
from html import escape
from pathlib import Path

INK = "#17243C"
MUTED = "#526079"
LINE = "#D9E0EC"
NAVY = "#1C2944"
BLUE = "#4449A0"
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

    def path(self, commands, color=LINE, width=1.6):
        self.parts.append(
            f'<path d="{commands}" fill="none" stroke="{color}" stroke-width="{width}" '
            'stroke-linecap="round" stroke-linejoin="round"/>'
        )

    def arrow(self, x1, y, x2, color=BLUE):
        self.path(f"M{x1} {y}H{x2} m-5 -5 5 5-5 5", color)

    def icon(self, name, x, y, size, color=BLUE):
        self.used_icons.add(name)
        source = (ICONS / (name + ".svg")).read_text(encoding="utf-8")
        shapes = source.partition(">")[2].rpartition("</svg>")[0]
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
        svg.write_text("\n".join(self.parts + [credits, "</svg>", ""]), encoding="utf-8")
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


def motivation():
    f = Figure("cross_history_protocol", 560, 408,
               "An observed example of discovering a different plan and the separate crossed-history test.")
    f.rect(1, 1, 558, 212, PALE_BLUE, radius=16)
    f.label(20, 32, "A · Can one draft serve two histories?", 24, INK, True)
    f.label(20, 62, "“Picnic or board games with friends?”", 21, INK)
    f.badge(20, 74, 283, "Pollen sensitivity in history", PALE_AMBER, AMBER, 15)

    for x, tint, color, title, scene in (
        (20, WHITE, BLUE, "A · Lawn first", "trees"),
        (290, PALE_TEAL, TEAL, "B · Indoors first", "house"),
    ):
        f.rect(x, 126, 250, 68, tint, radius=12)
        f.dot(x + 33, 160, 23, WHITE if color == TEAL else PALE_BLUE)
        f.icon(scene, x + 19, 146, 28, color)
        f.label(x + 66, 152, "Empty history" if color == BLUE else "History + uses", 16, color, True)
        f.label(x + 66, 179, title, 21, INK, True)

    f.path("M42 227a10 10 0 1 0 0 20a10 10 0 1 0 0 -20", BLUE, 2)
    f.path("M51 227a10 10 0 1 0 0 20a10 10 0 1 0 0 -20", TEAL, 2)
    f.label(73, 243, "Could the indoor plan suit both histories?", 19, INK, True)
    f.path("M20 263h520")
    f.label(20, 281, "B · Regrade each unchanged draft", 22, INK, True)
    f.label(306, 313, "Ignore history", 17, BLUE, True, "middle")
    f.label(469, 313, "Applicable history", 17, TEAL, True, "middle")
    for i, (draft, y) in enumerate((("A · Lawn first", 326), ("B · Indoors first", 368))):
        f.icon("scroll-text", 21, y + 5, 23, BLUE if i == 0 else TEAL)
        f.label(56, y + 24, draft, 19, INK, True)
        for j, (x, color, tint) in enumerate(((238, BLUE, PALE_BLUE), (401, TEAL, PALE_TEAL))):
            f.badge(x, y, 136, f"P(y{chr(65 + i)}, h{j})", tint, color)
    return f


def framework():
    f = Figure("qamc_method", 1160, 444,
               "QAMC uses a writing contract to compile the request. An illustrative advice trace shows optional source projection.")
    f.rect(1, 1, 1158, 76, PAPER, radius=15)
    for x, icon, heading, sub, color in (
        (22, "user", "Task + fixed memory", "Request, facts and records", BLUE),
        (435, "panels-top-left", "Writing contract", "Selects the compilation path", BLUE),
        (908, "bot", "Writer", "Produces the answer", TEAL),
    ):
        f.dot(x + 22, 39, 22, PALE_TEAL if color == TEAL else PALE_BLUE)
        f.icon(icon, x + 9, 26, 26, color)
        f.label(x + 55, 34, heading, 24, INK, True)
        f.label(x + 55, 59, sub, 17, MUTED)
    f.arrow(370, 39, 414)
    f.arrow(826, 39, 884, TEAL)

    f.label(20, 109, "Illustrative advice trace", 21, BLUE, True)
    f.label(328, 109, "“Help me choose a takeaway lunch.”", 21, INK)
    f.path("M20 123h1120")
    f.label(22, 157, "Admitted packet (B, U)", 22, INK, True)
    f.label(879, 157, "Final writer request", 22, INK, True)

    # IDs travel with verbatim records and their associated use instructions.
    sources = (
        ("m1", "Prefers vegetarian", "Prioritize vegetarian", TEAL, PALE_TEAL),
        ("m2", "Peanut allergy", "Exclude peanuts", AMBER, PALE_AMBER),
        ("m3", "Likes quiet restaurants", "Consider quiet venues", MUTED, PAPER),
    )

    def card(x, y, width, source):
        key, record, use, ink, tint = source
        f.rect(x, y, width, 58, tint, radius=9)
        f.rect(x, y, 4, 58, ink, radius=2)
        f.label(x + 14, y + 24, key, 17, ink, True)
        f.label(x + 55, y + 24, record, 17, INK, True)
        f.label(x + 55, y + 47, use, 17, MUTED)

    row_y = (205, 273, 341)
    f.label(22, 184, "Original text + attached use", 18, MUTED)
    for y, source in zip(row_y, sources):
        card(22, y - 10, 281, source)
        f.path(f"M303 {y + 19}h32", source[3], 2)

    f.rect(335, 135, 511, 264, NAVY, radius=15)
    f.label(357, 164, "Source-linked projection", 23, WHITE, True)
    for x, column in ((438, "Intent prior"), (555, "Query fit"), (696, "Action")):
        f.label(x, 189, column, 17, "#D5DEEE", True, "middle")
    for y, source, signals, action in zip(
        row_y, sources,
        (("Drive", "Drive"), ("Other", "Drive"), ("Other", "Other")),
        (("Consensus · J", "#87D9C4"), ("Exclusion · X", "#FFD18E"), ("Withhold both", "#CCD6E6")),
    ):
        f.path(f"M354 {y - 1}h468", "#495775")
        f.label(357, y + 26, source[0], 17, action[1], True)
        for x, signal in zip((401, 518), signals):
            f.badge(x, y + 5, 75, signal, "#344264", WHITE if signal == "Drive" else "#CAD3E4", 17)
        f.label(636, y + 25, action[0], 19, action[1], True)
        if action[0] == "Withhold both":
            f.path(f"M804 {y + 26}h15m0 -5v10", "#C8D2E2", 2)

    f.rect(878, 171, 261, 203, WHITE, LINE, 12)
    f.icon("file-check-2", 891, 182, 27, TEAL)
    f.label(927, 201, "Task + optional plan", 17, INK, True)
    for i, source in enumerate(sources[:2]):
        y = row_y[i]
        card(891, y + 9, 235, source)
        f.path(f"M846 {y + 19}h24v19h17m-5 -4 5 4-5 4", source[3], 2)
    f.label(891, 361, "Verbatim text and uses", 16, TEAL, True)
    f.rect(20, 410, 1120, 33, PAPER, radius=8)
    f.label(34, 433, "If J is a nonempty strict subset of B, keep IDs in J or X. Otherwise pass the packet through.", 18, INK)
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
