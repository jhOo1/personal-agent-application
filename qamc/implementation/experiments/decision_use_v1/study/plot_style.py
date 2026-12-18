"""Vector drawing primitives for the two empirical figures, in final-size points."""
from reportlab.lib.colors import HexColor
from reportlab.pdfbase.pdfmetrics import stringWidth
from reportlab.pdfgen.canvas import Canvas

INK, MUTED, GRID, BASE = "#192E44", "#465C70", "#C6D1DB", "#657C90"
BLUE, TEAL, PURPLE = "#4B80BF", "#209884", "#9281C6"
LIGHT, SLATE = "#DFE7F0", "#A7BCD3"


class Plot:
    def __init__(self, path, width, height, title):
        self.width, self.height = width, height
        self.c = Canvas(str(path), pagesize=(width, height), invariant=1)
        self.c.setAuthor("Anonymous")
        self.c.setTitle(title)

    def text(self, x, y, label, size=9, color=INK, bold=False, align=.5, limit=None, knockout=False):
        face = "SansB" if bold else "Sans"
        length = stringWidth(label, face, size)
        x -= align * length
        if (limit and length > limit) or x < 0 or x + length > self.width or not size <= y <= self.height - 1:
            raise ValueError(f"Label out of bounds: {label} ({x}, {y}, width {length})")
        if knockout:
            self.c.setFillColor(HexColor("#FFFFFF"))
            self.c.rect(x-1, self.height-y-size*.15, length+2, size*.92, stroke=0, fill=1)
        self.c.setFont(face, size)
        self.c.setFillColor(HexColor(color))
        self.c.drawString(x, self.height-y, label)

    def line(self, x1, y1, x2, y2, color=GRID, weight=.5, dashed=False):
        self.c.setStrokeColor(HexColor(color))
        self.c.setLineWidth(weight)
        self.c.setDash([2, 1.6] if dashed else [])
        self.c.line(x1, self.height-y1, x2, self.height-y2)

    def bar(self, x, zero, end, width, fill, stripe=False):
        y, h = self.height-max(zero, end), abs(end-zero)
        x0 = x - width/2
        self.c.setFillColor(HexColor(fill))
        self.c.rect(x0, y, width, h, stroke=0, fill=1)
        if stripe:
            self.c.saveState()
            bounds = self.c.beginPath()
            bounds.rect(x0, y, width, h)
            self.c.clipPath(bounds, stroke=0)
            self.c.setStrokeColor(HexColor("#FFFFFF"))
            self.c.setStrokeAlpha(.48)
            self.c.setDash([])
            self.c.setLineWidth(.68)
            for i in range(-int(h)-1, int(width)+1, 4):
                self.c.line(x0+i, y, x0+i+h, y+h)
            self.c.restoreState()

    def interval(self, x, top, bottom):
        self.line(x, top, x, bottom, INK, .95)
        for y in (top, bottom):
            self.line(x-3.3, y, x+3.3, y, INK, 1.05)

    def save(self):
        self.c.showPage()
        self.c.save()
