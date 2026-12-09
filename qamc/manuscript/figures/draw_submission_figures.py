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
    f.title(13, 26, "A", "Same task, two drafts", BLUE)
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
    f.title(13, 210, "B", "Score each unchanged draft twice", TEAL)
    f.label(513, 228, "OFFLINE TEST", 15, TEAL, True, "end")
    for x, title in ((245, "Ignore"), (369, "Applicable")):
        f.label(x, 249, title, 15, MUTED, True, "middle")
    for row, name in enumerate(("Ignore draft", "Applicable draft")):
        y = 255 + row * 24
        f.label(15, y + 16, name, 15, INK)
        for column, x in enumerate((193, 313)):
            f.rect(x, y, 105, 21, PAPER, LINE, 4)
            f.label(x + 52.5, y + 15, f"P(a{row}, h{column})", 16, MUTED, False, "middle")
    return f


def framework():
    f = Figure("qamc_method", 1000, 381,
               "Contract-conditioned memory compilation. A worked advice example tracks source text and its attached uses into the writer request.")
    f.rect(1, 1, 998, 379, WHITE, LINE, 12)
    f.icon("message", 17, 14, 27, BLUE)
    f.label(54, 31, "Task specification", 19, INK, True)
    f.arrow(292, 24, 331)
    f.label(347, 31, "Prepare contract-specific evidence", 19, INK, True)
    f.arrow(734, 24, 771)
    f.icon("agent", 785, 10, 26, BLUE)
    f.label(820, 31, "Writer request", 18, INK, True)
    # Compact overview. Each contract has its own writer and evidence format.
    for x, title, line1, line2, fill in (
        (12, "Select original records", "Template request without context", "GEPA uses style or grounding records", PALE_BLUE),
        (338, "Compile or delegate", "Commission with recipient instruction", "Profile compiler or Strong Gate", PALE_AMBER),
        (664, "Control the evidence packet", "Advice and remaining requests", "Eligible specialist packet shown below", PALE_TEAL),
    ):
        f.rect(x, 51, 320, 77, fill, radius=7)
        f.label(x + 12, 75, title, 17, INK, True)
        f.label(x + 12, 97, line1, 15, MUTED)
        f.label(x + 12, 117, line2, 15, INK)
    f.path("M930 130v10m-4-4 4 4 4-4", TEAL)
    f.rect(12, 145, 972, 222, PAPER, LINE, 8)
    f.label(26, 171, "Inside an admitted advice packet", 20, TEAL, True)
    f.label(966, 170, "Illustrative records · two valid rankings", 15, MUTED, align="end")
    f.path("M26 183h940", LINE)
    f.label(29, 208, "Source and attached use", 16, INK, True)
    f.label(325, 208, "Prior", 16, INK, True)
    f.label(408, 208, "Query fit", 16, INK, True)
    f.label(536, 208, "Refinement", 16, INK, True)
    for y, key, use, prior, query, action, shade in (
        (236, "m1", "u1", "drive", "drive", "Agreement (J)", PALE_TEAL),
        (266, "m2", "u2", "other", "drive", "Explicit exclusion (X)", PALE_AMBER),
        (296, "m3", "u3", "other", "other", "Withhold", WHITE),
    ):
        f.rect(27, y - 20, 676, 27, shade, radius=4)
        f.icon("cards", 33, y - 16, 18, MUTED)
        f.label(63, y, key + "  +  " + use, 16, INK, True)
        f.label(325, y, prior, 15)
        f.label(408, y, query, 15)
        f.label(536, y, action, 15)
    f.arrow(705, 257, 729, TEAL)
    f.rect(737, 192, 231, 115, WHITE, TEAL, 7)
    f.label(749, 217, "Compiled input", 17, TEAL, True)
    f.label(749, 245, "Records    [m1, m2]", 17, INK)
    f.label(749, 271, "Uses         [u1, u2]", 17, INK)
    f.label(749, 293, "Original order preserved", 14, MUTED)
    f.label(28, 333, "Apply only when the joint driving set is a nonempty, strict subset of the packet.", 16, INK)
    f.label(28, 355, "Otherwise keep the admitted packet. A separate, earlier gate can withdraw history altogether.", 15, MUTED)
    return f


def exposure():
    f = Figure("fixed_writer_exposure", 530, 330,
               "Fixed-writer evidence interventions with separate, explicitly marked controls.")
    f.title(13, 24, "A", "Advice · exact under both templates", BLUE)
    f.label(14, 46, "Fixed writer and plan", 15, MUTED)
    f.title(13, 176, "B", "Letters · joint passes", TEAL)
    f.label(14, 198, "Fixed writer and factual dossier", 15, MUTED)

    def bar(y, name, value, maximum, color, emphasize=False):
        f.label(14, y + 5, name, 16, INK, emphasize)
        f.rect(151, y - 9, 260, 13, PAPER, radius=3)
        f.rect(151, y - 9, 260 * value / maximum, 13, color, radius=3)
        f.label(431, y + 5, f"{value}/{maximum}", 17, INK, emphasize)

    bar(66, "KEEP", 17, 55, TEAL, True)
    bar(89, "EMPTY", 5, 55, "#8796A7")
    f.rect(13, 104, 499, 24, PALE_BLUE, radius=4)
    f.label(22, 121, "Separate query-only writer", 16, BLUE)
    f.label(431, 121, "6/55", 17, BLUE)
    f.path("M13 141h501")
    bar(219, "Selected", 22, 29, TEAL, True)
    bar(242, "Full", 6, 29, "#8796A7")
    bar(265, "Empty", 5, 29, "#A9B4C1")
    f.path("M13 280h501")
    bar(295, "Bold-only", 17, 29, "#BD8A51")
    bar(318, "Three fitted rules", 20, 29, "#BD8A51")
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
