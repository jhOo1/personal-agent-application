"""Paired end-to-end RPEval cells and the fixed-writer analysis in Figure 4."""
from collections import defaultdict
from functools import lru_cache
from pathlib import Path
from random import Random

from reportlab.lib.colors import HexColor
from reportlab.pdfbase.pdfmetrics import stringWidth
from reportlab.pdfgen.canvas import Canvas
import two_writer_report as tw

EXP = Path(__file__).resolve().parents[1]


@lru_cache(maxsize=1)
def paired():
    old = tw.read(EXP/"two_writer_scores.json")
    primary = tw.read(EXP/"two_writer_primary.json")
    new = tw.read(EXP/"ds_full_scores.json")
    tw.validate(old)
    tw.validate(new, tw.CELLS[2:])
    assert [r[:2]+[v[::2] for v in r[2:]] for r in old] == primary
    panel = []
    for prev, full in zip(old, new, strict=True):
        assert prev[:2] == full[:2]
        # Keep both original all-Qwen cells. Replace only the terminal-transfer pair.
        panel.append([*prev[:2], *[a[:2]+b for a,b in zip(prev[2:],full[2:],strict=True)]])
    tw.validate(panel)
    report = tw.report(panel)
    expected = [(474,"MemAdapter",402), (479,"Des2Gen",409),
                (457,"RP-Reasoner",388), (465,"RP-Reasoner",399)]
    for name, (wins, rival, count) in zip(tw.CELLS,expected,strict=True):
        arm = report[name]
        top = max(tw.METHODS[:-1], key=lambda m: arm[m]["overall"]["correct"])
        assert top == rival and arm[top]["overall"]["correct"] == count
        assert arm["QAMC"]["overall"]["correct"] == wins
    assert max(g[m]["macro_contrast"]["holm"] for g in report.values() for m in tw.METHODS[:-1]) < .011
    return old, panel


def deltas():
    """Full minus writer-only. Keep all presentations of a sampled question together."""
    old, panel = paired()
    groups = []
    for label, size, expected in (("Single", 300, (-29,-27)), ("Multiple", 300, (20,15)),
                                  ("Overall", 600, (-9,-12))):
        blocks = defaultdict(lambda: [0,0,0])
        for prev, full in zip(old, panel, strict=True):
            if label != "Overall" and (prev[1] == 1) != (label == "Single"):
                continue
            block = blocks[prev[0]]
            block[0] += 1
            for j in (2,3):
                block[j-1] += full[-1][j][1] - prev[-1][j][1]
        sample = [blocks[k] for k in sorted(blocks)]
        n, q, g = map(sum,zip(*sample))
        assert n == size and (q,g) == expected
        rng = Random(20261215)
        draws = [[],[]]
        for _ in range(10000):
            total, dq, dg = map(sum,zip(*rng.choices(sample, k=len(sample))))
            for values, change in zip(draws,(dq,dg)):
                values.append(100*change/total)
        effects = []
        for values, change in zip(draws, (q,g)):
            values.sort()
            effects.append((100*change/n, values[250], values[9750]))
        groups.append((label,effects))
    return groups


def draw(path):
    width, height = 232, 120
    c = Canvas(str(path), pagesize=(width,height), invariant=1)
    c.setAuthor("Anonymous")
    c.setTitle("RPEval with DeepSeek writing: effect of changing the upstream model")
    navy, gray, blue, teal = "#182F40","#465E70","#255A91","#006D63"

    def text(x,y,s,limit,sz=9,color=navy,bold=False,align=0):
        face = "SansB" if bold else "Sans"
        w = stringWidth(s,face,sz)
        x -= align*w
        assert w <= limit and x >= 0 and x+w <= width and sz < y < height-1, (s,w)
        c.setFillColor(HexColor(color))
        c.setFont(face,sz)
        c.drawString(x,height-y,s)

    def line(x,y,x2,y2,color,weight=.55):
        c.setStrokeColor(HexColor(color))
        c.setLineWidth(weight)
        c.line(x,height-y,x2,height-y2)

    def mark(x,y,idx):
        c.setStrokeColor(HexColor((blue,teal)[idx]))
        c.setFillColor(HexColor(blue if idx == 0 else "#FFFFFF"))
        c.setLineWidth(1.2)
        if idx:
            c.rect(x-2.2,height-y-2.2,4.4,4.4,stroke=1,fill=1)
        else:
            c.circle(x,height-y,2.3,stroke=1,fill=1)

    def scale(v):
        assert -16.5 <= v <= 11.5
        return 48 + (v+16.5)*5.25

    text(1,11,"Change in Macro (pp)",110,9.3,navy,True)
    for i,(x,name) in enumerate(((137,"Qwen"),(192,"GLM"))):
        mark(x,8,i)
        text(x+6,11,name,34,9,(blue,teal)[i],True)
    for k in (-15,-10,-5,0,5,10):
        x = scale(k)
        line(x,19,x,105,gray if k==0 else "#D6E1E6",.95 if k==0 else .5)
        text(x,116,str(k).replace("-","−"),22,8.5,gray,align=.5)
    line(0,16,width,16,"#A1B8C2")
    for i,(label,points) in enumerate(deltas()):
        mid = 32 + 29*i
        text(1,mid+3,label,44,9,navy,True)
        if i:
            line(0,mid-14.5,width,mid-14.5,"#D6E1E6")
        for j,(value,lo,hi) in enumerate(points):
            y = mid-5.7+11.4*j
            color = (blue,teal)[j]
            line(scale(lo),y,scale(hi),y,color,1.3)
            for edge in (lo,hi):
                line(scale(edge),y-2.2,scale(edge),y+2.2,color,1)
            mark(scale(value),y,j)
            text(231,y+3,f"{value:+.2f}".replace("-","−"),33,9,color,True,1)
    c.showPage()
    c.save()
