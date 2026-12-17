"""The three controlled comparisons in Figure 3, drawn directly from paired outcomes."""
from reportlab.pdfgen.canvas import Canvas
from reportlab.lib.colors import HexColor
from reportlab.pdfbase.pdfmetrics import stringWidth


def draw(path, advice, letters, by_grader):
    width, height = 480, 136
    c = Canvas(str(path), pagesize=(width, height), invariant=1)
    c.setAuthor("Anonymous")
    c.setTitle("Decisions, retained preferences and edit evidence")
    ink, muted, grid = "#182F40", "#465E70", "#D6E1E6"
    blue, teal, violet = "#255A91", "#006D63", "#674584"

    def text(x, y, s, size=9, color=ink, bold=False, align=0, limit=150):
        face = "SansB" if bold else "Sans"
        length = stringWidth(s, face, size)
        x -= length * align
        if length > limit or x < 0 or x + length > width:
            raise ValueError(f"Figure text overrun: {s} ({length})")
        c.setFillColor(HexColor(color))
        c.setFont(face, size)
        c.drawString(x, height-y, s)

    def line(x, y, x2, y2, color=grid, weight=.55):
        c.setStrokeColor(HexColor(color))
        c.setLineWidth(weight)
        c.line(x, height-y, x2, height-y2)

    def dot(x, y, color, hollow=False, radius=2.9):
        c.setStrokeColor(HexColor(color))
        c.setFillColor(HexColor("#FFFFFF" if hollow else color))
        c.setLineWidth(1.25)
        c.circle(x, height-y, radius, fill=1, stroke=1)

    def axis(a, b, ticks, lo, hi):
        def coord(t):
            assert lo <= t <= hi
            return a + (b-a)*(t-lo)/(hi-lo)
        line(a, 118, b, 118)
        for t in ticks:
            x = coord(t)
            line(x, 47, x, 120)
            text(x, 130, str(t), 8.3, muted, align=.5)
        return coord

    for x in (157, 323):
        line(x, 3, x, 132, grid, .7)
    panels = [
        (3, blue, "(a)  Balanced  /  Qwen", "Which drafts to rewrite?", "Correct answers out of 240"),
        (166, teal, "(b)  BenchPreS", "Which preferences survive?", "Requirements met out of 702"),
        (332, violet, "(c)  PersistBench", "What can the editor use?", "Mean gain at 160 edits (pp)"),
    ]
    for x, color, name, title, metric in panels:
        line(x, 2, x+144, 2, color, 1.6)
        text(x, 14, name, 9.3, color, True)
        text(x, 27, title, 11, ink, True)
        text(x, 39, metric, 9, muted)

    # An open marker separates the unlimited control from the matched budget.
    ax = axis(67, 144, (170,190,210), 170,210)
    rows = [("All (108)",advice["all"]["correct"]),
            ("Uniform (20)",advice["initial"]+advice["uniform_expected_net"]),
            ("QAMC (20)",advice["second_D"]["correct"])]
    for i,(name,v) in enumerate(rows):
        y = (58,84,106)[i]
        color = blue if i==2 else muted
        text(3, y+3, name, 9.2, color, i==2, limit=61)
        x = ax(v)
        dot(x,y,color,i==0)
        text(x-6 if i==2 else x+6, y+3, f"{v:g}",9.4,color,True,1 if i==2 else 0)
    line(3,70,148,70)

    bx = axis(211, 310, (480,550,620),480,620)
    dot(173,53,muted,True,2.35)
    text(180,56,"Full",8.6,muted)
    dot(220,53,teal,False,2.35)
    text(227,56,"Filtered",8.6,teal)
    for i,g in enumerate(("Qwen","DeepSeek")):
        row=letters[g]
        left,right=row["full"],row["filtered"]
        x1,x2=bx(left),bx(right)
        y=81+28*i
        text(166,y+3,g,9,ink,limit=43)
        line(x1,y,x2,y,teal,1.65)
        for x,v,color,hollow in [(x1,left,muted,True),(x2,right,teal,False)]:
            dot(x,y,color,hollow)
            text(x,y-6,str(v),9,color,True,.5)

    cx = axis(375,450,(0,2,4,6),0,6)
    line(375,47,375,118,muted,.7)
    for i,(label,model) in enumerate(zip(("Qwen","GLM","DeepSeek"),
            ("qwen3.8-flash-next","glm-5.3-flash","deepseek-flash"),strict=True)):
        change=by_grader[model]["changes"]["combined"]
        y=59+i*24
        lo,hi=map(cx,change["ci"]["mean"])
        text(332,y+3,label,9,ink,limit=42)
        line(lo,y,hi,y,violet,1.5)
        for x in (lo,hi):
            line(x,y-2.6,x,y+2.6,violet,1)
        dot(cx(change["mean"]),y,violet)
        text(479,y+3,f"{change['mean']:+.2f}",9.2,violet,True,1,limit=27)
    c.showPage()
    c.save()
