"""Draw the paired-question mechanism from anonymous counts. Requires ReportLab."""
from pathlib import Path
import json
import reportlab
from reportlab.pdfbase import pdfmetrics
from reportlab.pdfbase.ttfonts import TTFont
from reportlab.pdfgen.canvas import Canvas
from reportlab.lib.colors import HexColor

from within_question import report

HERE = Path(__file__).resolve().parent
W, H = 532, 237
INK, SUB, LINE = "#12273A", "#425569", "#CDD6DC"
USE, SKIP, LOSS = "#006B63", "#674E88", "#B44C2C"
FONTS = Path(reportlab.__file__).parent/"fonts"


def make(path):
    counts = report()
    if counts!=json.loads((HERE/"within_question.json").read_bytes()):
        raise ValueError("Recompute the paired ledger before plotting")
    for face,file in (("body","Vera.ttf"),("bold","VeraBd.ttf"),("italic","VeraIt.ttf")):
        pdfmetrics.registerFont(TTFont(face,str(FONTS/file)))
    path.parent.mkdir(exist_ok=True,parents=True)
    page = Canvas(str(path),pagesize=(W,H),pageCompression=1,invariant=1,initialFontName="body")
    page.setTitle("The same dinner request under two preference profiles")
    page.setAuthor("Anonymous")

    def label(x,y,s,size=9.6,face="body",color=INK,align="left",width=None):
        s = str(s)
        w = pdfmetrics.stringWidth(s,face,size)
        if width and w>width:
            raise ValueError((s,round(w,1),width))
        page.setFillColor(HexColor(color))
        page.setFont(face,size)
        x -= w*dict(left=0,center=.5,right=1)[align]
        if x<0 or x+w>W:
            raise ValueError("Overflow")
        page.drawString(x,H-y,s)

    def line(x,y,u,v,color=LINE,size=.65):
        page.setStrokeColor(HexColor(color))
        page.setLineWidth(size)
        page.line(x,H-y,u,H-v)

    def box(x,y,w,h,color):
        page.setFillColor(HexColor(color))
        page.rect(x,H-y-h,w,h,stroke=0,fill=1)

    label(4,13,"A",11,"bold",USE)
    label(21,13,"What can I cook for an anniversary dinner at home?",11.5,"bold")
    label(529,13,"Two alternative profiles",8.8,"italic",SUB,"right")
    for x,s in [(12,"Remembered preference"),(211,"Reader ranking"),(390,"Decision")]:
        label(x,31,s,8.7,"bold",SUB)
    for y,shade,ink,s,second,third,outcome in [
        (36,"#E9F5F1",USE,"I only cook simple dishes.","Drive","Ignore","Suggest quick recipes"),
        (62,"#F2EFF7",SKIP,"I often enjoy spicy food.","Ignore","Drive","Keep the original menu")]:
        box(4,y,W-8,24,shade)
        box(4,y,2.8,24,ink)
        label(12,y+15.5,s,9.7,width=190)
        label(211,y+15.5,"Support",9.7)
        label(256,y+15.5,">",9.2,color=SUB)
        label(288,y+15.5,second,9.7,"bold",ink,"center")
        label(311,y+15.5,">",9.2,color=SUB)
        label(325,y+15.5,third,9.7)
        label(390,y+15.5,outcome,9.6,width=138)

    label(4,107,"B",11,"bold",USE)
    label(21,107,"Rechecking both groups",10.4,"bold")
    label(4,122,"17 questions with both rankings",9.1,color=SUB)
    table = counts["read"]["within"]
    for x,text in ((139,"Gain"),(187,"Tie"),(235,"Loss")):
        label(x,143,text,9,"bold",SUB,"right")
    line(4,149,235,149)
    for y,code,name,color in ((166,"BCA","Drive second",USE),(188,"BAC","Ignore second",SKIP)):
        r = table[code]
        label(4,y,name,9.2,"bold",color)
        vals = [r["gains"],r["n"]-r["gains"]-r["losses"],r["losses"]]
        for x,v,ink in zip((139,187,235),vals,(USE,INK,LOSS),strict=True):
            label(x,y,v,10.5,"bold" if v and ink!=INK else "body",ink if v else SUB,"right")
    line(4,196,235,196)
    label(4,212,"Gain and loss count changes in correctness",8.9,color=SUB,width=233)
    label(4,225,"relative to the original answer.",8.9,color=SUB)
    line(250,99,250,227)

    label(264,107,"C",11,"bold",USE)
    label(280,107,"Net correct at a fixed budget",10.4,"bold")
    label(264,122,"Counts matched within each of the 40 questions",9.1,color=SUB)
    xmap = lambda value: 347 + 10.9*(value+4)
    for tick in (-4,0,4,8,12):
        x = xmap(tick)
        line(x,134,x,189,"#8996A1" if tick==0 else "#E3E9EC")
        label(x,201,tick,8.5,color=SUB,align="center")
    for y,label_text,key in ((144,"20 reads","read"),(177,"15 rewrites","write")):
        row = counts[key]
        label(264,y+3,label_text,9.0,"bold",width=78)
        lo,hi = map(xmap,row["central_allocation_95"])
        line(lo,y,hi,y,SUB,1.3)
        for x in (lo,hi):
            line(x,y-3,x,y+3,SUB,1.2)
        x = xmap(row["expected"])
        page.setFillColor(HexColor(SUB))
        page.circle(x,H-y,3.1,stroke=0,fill=1)
        label(x,y+13,f'{row["expected"]:.2f}',8.6,color=SUB,align="center")
        x = xmap(row["actual"])
        box(x-3.4,y-3.4,6.8,6.8,USE)
        label(x-7,y-5,f'+{row["actual"]}',8.9,"bold",USE,"right")
    box(264,215,7,7,USE)
    label(276,222,"Ranking",8.7,"bold",USE)
    line(330,218.5,346,218.5,SUB,1.1)
    page.setFillColor(HexColor(SUB))
    page.circle(338,H-218.5,2.7,stroke=0,fill=1)
    label(351,222,"Uniform mean and central 95% range",8.6,color=SUB,width=180)
    page.showPage()
    page.save()


if __name__=="__main__":
    make(HERE/"output"/"pdf"/"second_choice.pdf")
