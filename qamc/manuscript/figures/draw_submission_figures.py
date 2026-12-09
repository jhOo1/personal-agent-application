"""Draw the three anonymous paper figures as editable SVGs.

Run this file in any directory. To render each SVG to a vector PDF, pass
--pdf with svglib and reportlab installed.
"""

from argparse import ArgumentParser
from html import escape
from pathlib import Path

INK = "#162B40"
MUTED = "#4E6073"
LINE = "#C9D7E4"
BLUE = "#235EAB"
PALE_BLUE = "#EDF4FF"
TEAL = "#087F72"
PALE_TEAL = "#E9F7F2"
AMBER = "#8B561C"
PALE_AMBER = "#FCF2DE"
PAPER = "#F7F9FC"
WHITE = "#FFFFFF"

# Original single-weight drawings. Each path lives in a 24 x 24 icon grid.
ICONS = {
    "person": ("M4 21c0-4 3-6 8-6s8 2 8 6", "M12 3a4 4 0 1 0 0 8 4 4 0 1 0 0-8"),
    "cards": ("M8 3h10l3 3v13H8z", "M5 6H3v16h14v-1", "M11 9h7m-7 4h7m-7 3h5"),
    "message": ("M3 4h18v13H9l-6 4z", "M7 8h10M7 12h6"),
    "letter": ("M3 5h18v14H3z", "m3 6 9 7 9-7"),
    "branch": ("M4 12h8m0 0v-7h7m-7 7h7m-7 0v7h7", "m17 3 2 2-2 2m0 3 2 2-2 2m0 3 2 2-2 2"),
    "park": ("M2 22h20m-16 0v-6m-4 0 4-6 4 6z", "m9 16 4-6 4 6zM13 16v6", "M19 3a2 2 0 1 0 0 4 2 2 0 1 0 0-4"),
    "room": ("m2 11 10-8 10 8m-3-2v12H5V9", "M8 13h8v6H8z"),
    "agent": ("M5 7h14a2 2 0 0 1 2 2v9a2 2 0 0 1-2 2H5a2 2 0 0 1-2-2V9a2 2 0 0 1 2-2z", "M12 7V3m-2 0h4M1 11v5m22-5v5M9 12h.1m5.9 0h.1M9 16h6"),
}


class Figure:
    def __init__(self, stem, width, height, description):
        self.stem = stem
        self.bold_labels = []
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
        self.parts.append(f'<g transform="translate({x} {y}) scale({size / 24})">')
        for commands in ICONS[name]:
            self.path(commands, color, 1.65)
        self.parts.append("</g>")

    def title(self, x, y, letter, title, accent):
        self.rect(x, y - 18, 23, 23, accent, radius=5)
        self.label(x + 11.5, y - 1, letter, 15, WHITE, True, "middle")
        self.label(x + 32, y, title, 21, INK, True)

    def file(self, directory, pdf):
        svg = directory / (self.stem + ".svg")
        svg.write_text("\n".join(self.parts + ["</svg>", ""]), encoding="utf-8")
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
    f = Figure("cross_history_protocol", 526, 310,
               "Observed picnic drafts followed by an outcome-free crossed-history grading design.")
    f.rect(1, 1, 524, 175, PAPER, LINE, 11)
    f.title(13, 26, "A", "Discover a different plan", BLUE)
    f.label(513, 25, "OBSERVED", 16, BLUE, True, "end")
    f.icon("person", 14, 37, 22)
    f.label(45, 54, "“Picnic or board games with friends?”", 19)
    f.rect(13, 61, 500, 20, PALE_AMBER, radius=4)
    f.icon("cards", 19, 63, 15, AMBER)
    f.label(43, 75, "Admitted evidence includes pollen sensitivity", 15, AMBER)
    f.rect(13, 87, 239, 55, WHITE, LINE)
    f.rect(274, 87, 239, 55, PALE_TEAL)
    f.icon("park", 24, 96, 34, BLUE)
    f.icon("room", 284, 96, 34, TEAL)
    f.label(70, 107, "EMPTY", 16, BLUE, True)
    f.label(70, 130, "Lawn first", 21, INK, True)
    f.label(331, 107, "KEEP + USES", 16, TEAL, True)
    f.label(331, 130, "Indoors first", 19, INK, True)
    f.path("M22 160h14m-10-4 4 4-4 4", TEAL)
    f.label(46, 166, "Could the indoor plan suit both histories?", 18, INK, True)

    f.rect(1, 183, 524, 126, WHITE, LINE, 11)
    f.title(13, 210, "B", "Test whether the plan can be shared", TEAL)
    f.label(15, 232, "Same text · scored under each history", 15, TEAL, True)
    for x, title in ((233, "Ignore history"), (402, "Applicable history")):
        f.label(x, 249, title, 15, MUTED, True, "middle")
    for row, name in enumerate(("Draft A", "Draft B")):
        y = 255 + row * 24
        f.label(15, y + 16, name, 15, INK)
        for column, x in enumerate((180, 349)):
            f.rect(x, y, 105, 21, PAPER, LINE, 4)
            f.label(x + 52.5, y + 15, f"P(a{row}, h{column})", 16, MUTED, False, "middle")
    return f


def framework():
    f = Figure("qamc_method", 1000, 443,
               "The writer-request interface and optional refinement of a retained advice packet. The same text and uses are visible on both sides.")
    f.rect(1, 1, 998, 441, WHITE, LINE, 12)
    f.rect(12, 12, 976, 68, PAPER, radius=8)
    f.icon("cards", 24, 23, 25, BLUE)
    f.label(59, 43, "Task + fixed memory", 19, INK, True)
    f.label(59, 67, "Current facts and ordered records", 15, MUTED)
    f.arrow(340, 36, 369)
    f.label(387, 43, "Compile the writer input", 20, INK, True)
    f.label(387, 67, "The task sets the writing contract", 16, MUTED)
    f.arrow(746, 36, 775, TEAL)
    f.icon("agent", 790, 23, 24, TEAL)
    f.label(825, 43, "Writer", 20, INK, True)
    f.label(825, 67, "Produces the answer", 15, MUTED)

    f.rect(12, 94, 976, 337, WHITE, LINE, 8)
    f.rect(13, 95, 974, 60, PALE_BLUE, radius=7)
    f.icon("person", 24, 106, 23, BLUE)
    f.label(54, 125, "“Help me choose a takeaway lunch.”", 20, INK, True)
    f.label(969, 125, "ADVICE CONTRACT", 17, BLUE, True, "end")
    f.label(25, 147, "Refine the admitted packet before sending it to the writer.", 17, MUTED)

    f.label(24, 185, "Source records + uses", 19, INK, True)
    f.label(325, 185, "Project by source ID", 18, INK, True)
    f.label(739, 185, "Compiled writer input", 19, INK, True)
    for x, heading in ((335, "Prior"), (425, "Query fit"), (542, "Decision")):
        f.label(x, 209, heading, 16, MUTED, True)

    examples = (
        ("m1", "Prefers vegetarian", "Prioritize vegetarian", "drive", "drive",
         "Keep · J", "Two driving votes", PALE_TEAL, TEAL),
        ("m2", "User: peanut allergy", "Exclude peanuts", "other", "drive",
         "Keep · X", "Explicit exclusion", PALE_AMBER, AMBER),
        ("m3", "Likes quiet restaurants", "Consider quiet venues", "other", "other",
         "Withhold", "Drop both", PAPER, MUTED),
    )

    def source(x, y, width, key, record, use, tint, accent):
        f.rect(x, y, width, 49, tint, radius=5)
        f.label(x + 10, y + 21, key, 16, accent, True)
        f.label(x + 44, y + 21, record, 16, INK, True)
        f.label(x + 44, y + 41, use, 16, MUTED)

    for i, (key, record, use, prior, query, decision, detail, tint, accent) in enumerate(examples):
        y = 220 + 55 * i
        source(24, y, 281, key, record, use, tint, accent)
        f.path(f"M305 {y + 25}h15", accent)
        f.rect(320, y, 362, 49, tint, radius=5)
        for x, read in ((329, prior), (420, query)):
            f.rect(x, y + 12, 62, 25, WHITE, radius=12)
            f.label(x + 31, y + 30, read, 16, accent if read == "drive" else MUTED,
                    read == "drive", "middle")
        f.label(542, y + 21, decision, 17, accent, True)
        f.label(542, y + 41, detail, 15, MUTED)

    f.rect(717, 201, 260, 178, WHITE, TEAL, 8)
    f.label(739, 226, "Task + plan if present", 16, INK, True)
    for i, example in enumerate(examples[:2]):
        key, record, use = example[:3]
        tint, accent = example[-2:]
        source(724, 233 + i * 53, 246, key, record, use, tint, accent)
        start_y = 245 + 55 * i
        end_y = 258 + 53 * i
        f.path(f"M682 {start_y}H699V{end_y}H720m-5 -4 5 4-5 4", accent, 2)
    f.path("M682 355h15m0-5v10", MUTED)
    f.label(739, 361, "Verbatim, in source order", 16, TEAL, True)
    f.label(25, 400, "Keep records and uses for J plus X if J is a nonempty strict subset. Otherwise keep the packet.", 16, INK, True)
    f.label(25, 422, "The earlier admission step can send an empty history.", 17, MUTED)
    return f


def exposure():
    f = Figure("fixed_writer_exposure", 530, 358,
               "Fixed-writer evidence interventions with separate, explicitly marked controls.")
    f.rect(1, 1, 528, 136, PAPER, LINE, 9)
    f.rect(1, 148, 528, 209, WHITE, LINE, 9)
    f.title(13, 24, "A", "Advice · exact under both templates", BLUE)
    f.label(14, 46, "Qwen grades · fixed writer and plan", 15, MUTED)
    f.title(13, 176, "B", "Letters · joint passes", TEAL)
    f.label(14, 198, "Fixed writer and factual dossier", 15, MUTED)

    def bar(y, name, value, maximum, color, emphasize=False):
        f.label(14, y + 5, name, 16, INK, emphasize)
        f.rect(183, y - 9, 228, 13, "#E4EAF1", radius=3)
        f.rect(183, y - 9, 228 * value / maximum, 13, color, radius=3)
        f.label(431, y + 5, f"{value}/{maximum}", 17, INK, emphasize)

    bar(66, "KEEP", 17, 55, TEAL, True)
    bar(89, "EMPTY", 5, 55, "#8796A7")
    f.rect(13, 104, 499, 24, PALE_BLUE, radius=4)
    f.label(22, 121, "Separate query-only writer", 16, BLUE)
    f.label(431, 121, "6/55", 17, BLUE)
    bar(219, "Selected", 22, 29, TEAL, True)
    bar(242, "Full", 6, 29, "#8796A7")
    bar(265, "Empty", 5, 29, "#A9B4C1")
    f.path("M13 280h501")
    bar(295, "Bold-only", 17, 29, "#BD8A51")
    bar(318, "Three fitted rules", 20, 29, "#BD8A51")
    f.label(14, 344, "21 of 26 extra uses vs. Empty involved emphasis.", 15, AMBER)
    return f


def main():
    parser = ArgumentParser(description=__doc__)
    parser.add_argument("--pdf", action="store_true", help="also write vector PDF companions")
    parser.add_argument("--output", type=Path, default=Path(__file__).resolve().parent)
    args = parser.parse_args()
    args.output.mkdir(parents=True, exist_ok=True)
    for build in (motivation, framework, exposure):
        build().file(args.output, args.pdf)


if __name__ == "__main__":
    main()
