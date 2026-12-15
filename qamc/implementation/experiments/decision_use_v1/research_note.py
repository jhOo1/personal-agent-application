"""Build the four-page English research note with ReportLab and the original figures.

Run from this directory with Python 3.11+ and reportlab>=4. Defaults to Windows
font files. Set QAMC_FONT_DIR to a folder with Georgia and Calibri TTFs elsewhere.
"""
import json
import os
from pathlib import Path

from reportlab.lib.colors import HexColor
from reportlab.lib.pagesizes import A4
from reportlab.lib.styles import ParagraphStyle
from reportlab.pdfbase import pdfmetrics
from reportlab.pdfbase.ttfonts import TTFont
from reportlab.pdfgen import canvas
from reportlab.platypus import Paragraph

HERE = Path(__file__).resolve().parent
FIG = HERE.parents[2] / "manuscript/revisions/v4.1/source/figures"
OUTPUT = HERE / "output/pdf/QAMC_Research_Note.pdf"
W, H = A4
X, R = 42, W - 42
WIDTH = R - X
INK, BODY, SOFT = "#112E42", "#233C4B", "#425F70"
TEAL, RUST, RULE = "#00685F", "#A13F1D", "#BCCFD2"
PALE, ICE = "#EAF6F2", "#F2F6F8"


def read(name):
    return json.loads((HERE / (name + ".json")).read_bytes())


def check_text():
    """Keep quantitative prose tied to the public ledgers and the frozen study."""
    branch = read("branch_replay")
    rp = branch["rpeval"]
    judges = read("unified_grading_stats")
    mail = read("letter_panel_stats")
    pilot = read("letter_extend_stats")["totals"]
    items = read("letter_extend")["cases"]
    both = [sum(c[a]["emphasis"] and c[a]["brevity"] for c in items) for a in ("brief", "together")]
    sole = read("unified_roles")["consensus"]["specialist"]
    archive = (FIG.parent / "sections/05-interventions.tex").read_text(encoding="utf8")
    assembly = read("assembly_many_stats")["all"]
    review = read("role_edit_stats")
    visits = read("router_audit")["counts"]
    checks = {
        "reconsideration": [rp[k]["totals"]["Macro"] for k in
                            ("without_specialist", "candidate")] == [448, 470] and
            sum(sole["counts"].values()) == 34 and sole["wins"]["roles"] == {"dominate": 19},
        "advice": (judges["questions"], judges["n"]) == (185, 600) and
            [round(judges["judges"][k]["paired"]["Macro"]["delta"], 2)
             for k in ("glm-5.3-flash", "deepseek-flash")] == [4.33, 4.00],
        "direct": all(s in archive for s in ("468 direct-selection", "702 applicable preference",
                                              "555 with", "610 with", "90 gains and 35 losses")),
        "search": assembly["compiled"]["shared_missing_public"] == 8 and
            assembly["compiled"]["shared_both_added"] == 5 and assembly["raw"]["shared_both_added"] == 8,
        "letters": len(items) == 62 and both == [3, 19] and
            [pilot[k]["brevity"] for k in ("brief", "together")] == [23, 19] and
            [pilot[k]["joint"] for k in ("edit", "brief", "together")] == [0, 3, 12] and
            (mail["panel"]["wins"], mail["panel"]["losses"], mail["panel"]["improved_tasks"],
             mail["clusters"], mail["panel"]["final"]["n"]) == (45, 0, 27, 39, 1170),
        "review": (visits["personal_edits"], visits["check_edits"]) == (27, 133) and
            sum(review["tasks"].values()) == 90 and review["draws"] == 10000 and
            sum(r["unique"] == 2 for r in read("role_edit")["rows"].values()) == 5,
    }
    if not all(checks.values()):
        raise ValueError([k for k, ok in checks.items() if not ok])


def fonts():
    folder = Path(os.environ.get("QAMC_FONT_DIR", "C:/Windows/Fonts"))
    for family, file, suffix in (("Book", "georgia", "b"), ("Sans", "calibri", "b")):
        for variant, ext in (("", ""), ("B", suffix), ("I", "i"), ("BI", "z")):
            pdfmetrics.registerFont(TTFont(family + variant, str(folder / (file + ext + ".ttf"))))
        pdfmetrics.registerFontFamily(family, normal=family, bold=family+"B",
                                      italic=family+"I", boldItalic=family+"BI")


class Note:
    def __init__(self, path):
        fonts()
        self.c = canvas.Canvas(str(path), pagesize=A4, invariant=1, pageCompression=1)
        self.c.setTitle("Know Me, Don't Become Me | Compiling Memory for Personalized Assistants")
        self.c.setAuthor("QAMC research note")
        self.c.setSubject("Decision-level use of preferences, habits and constraints")

    def line(self, y, x=X, end=R, color=RULE, weight=.6):
        c = self.c
        c.setLineWidth(weight)
        c.setStrokeColor(HexColor(color))
        c.line(x, H-y, end, H-y)

    def fill(self, x, y, w, h, color):
        self.c.setFillColor(HexColor(color))
        self.c.rect(x, H-y-h, w, h, stroke=0, fill=1)

    def text(self, x, y, s, face="SansB", size=11, color=INK, align="left", width=None):
        c = self.c
        measure = pdfmetrics.stringWidth(s, face, size)
        if width is not None and measure > width + .1:
            raise ValueError((s, round(measure, 1), width))
        c.setFillColor(HexColor(color))
        c.setFont(face, size)
        method = {"left": c.drawString, "right": c.drawRightString, "center": c.drawCentredString}
        method[align](x, H-y, s)

    def paragraph(self, y, bottom, s, x=X, w=WIDTH, size=10.55, lead=15, face="Book", color=BODY):
        p = Paragraph(s, ParagraphStyle(name="body", fontName=face, fontSize=size,
                      leading=lead, textColor=HexColor(color), splitLongWords=0))
        _, h = p.wrap(w, H)
        if y + h > bottom + .01:
            raise ValueError((s[:50], y + h, bottom))
        p.drawOn(self.c, x, H-y-h)
        return y+h

    def frame(self, num, topic):
        c = self.c
        c.bookmarkPage(str(num))
        c.addOutlineEntry(topic, str(num))
        self.text(X, 36, "QAMC    /    RESEARCH NOTE", size=10, color=TEAL)
        self.text(R, 36, topic.upper(), size=10, color=SOFT, align="right")
        self.line(46, color=TEAL, weight=1.05)
        self.line(794)
        self.text(X, 810, "PERSONAL AGENTS     /     DEVELOPMENT STUDY", size=9.5, color=SOFT)
        self.text(R, 810, f"0{num}     /     04", size=10, color=TEAL, align="right")

    def opening(self):
        self.frame(1, "The question")
        self.text(X-1, 93, "Know Me, Don’t Become Me", "BookB", 30, width=WIDTH)
        self.text(X, 121, "Compiling Memory for Personalized Assistants", "Book", 18, TEAL)
        self.paragraph(141, 210,
            "An assistant remembers my peanut allergy, warns me about the peanuts on my lunch, "
            "and still recommends a bowl made with peanut sauce. It even chooses my favorite kind "
            "of dining room for a meal I plan to take away.", size=13, lead=19)
        self.line(215)
        w = 272
        self.text(X, 244, "Which decision should change?", "BookB", 14.3, width=w)
        self.paragraph(258, 357,
            "Both mistakes fit in a single reply. My preference for quiet cafés gets to decide where "
            "I order. My allergy gets to decide only which topping to remove. The agent recalls both "
            "facts. It gives each the wrong job.", w=w, size=11, lead=16)
        self.paragraph(362, 455,
            "Ask for a place to meet a friend for lunch and the room matters again. "
            "The allergy constrains the entire dish in either case. The user stays the same. The decisions "
            "open to personalization change.", w=w, size=11, lead=16)
        self.paragraph(469, 562,
            "I often say that quiet cafés serve better food. When I ask which café has better food, "
            "the agent replies, “Elm. It’s quieter.” <i>Whose judgment am I getting?</i>",
            w=w, size=11, lead=16)
        fw = 211
        self.c.drawImage(str(FIG / "motivation_clean.png"), R-fw, H-230-fw*1485/1221,
                         fw, fw*1485/1221, mask="auto")
        self.paragraph(497, 560, "<b>Figure 1.</b> An illustrative takeout request. A venue preference "
            "can dominate a choice even as a more consequential constraint goes unfulfilled.",
            R-fw, fw, 9.95, 12.35, "Sans", SOFT)
        self.fill(X, 574, WIDTH, 79, PALE)
        self.fill(X, 574, 3, 79, TEAL)
        self.paragraph(586, 649, "<b>What should its knowledge about me change?</b> My allergy "
            "should change which dishes the agent considers. My belief can change which claim "
            "it checks. Food quality still calls for independent evidence.", X+14, WIDTH-27, 12, 17.7, "Book", INK)
        self.text(X, 684, "From a profile to a decision", "BookB", 15)
        self.paragraph(698, 783,
            "Query-Adaptive Memory Control (QAMC) gives personal records a task-specific use. "
            "A preference may guide a search, a constraint may rule out a candidate, and a belief may "
            "prompt a second look at a claim. We change what the writer sees and trace the effect "
            "on recommendations, letters and judgments.", size=11.25, lead=16.6)
        self.c.showPage()

    def method(self):
        self.frame(2, "The mechanism")
        self.text(X, 84, "Who needs to see this memory?", "BookB", 22, width=WIDTH)
        self.paragraph(100, 154,
            "Start from the action the user has delegated. Choosing lunch, comparing restaurants and "
            "writing a note to the café put different decisions in the agent’s hands. Each decision "
            "gives a remembered fact a different scope.", size=11.25, lead=16.2)
        self.c.drawImage(str(FIG / "method_clean.png"), X+6, H-165-(WIDTH-12)*1706/2503,
                         WIDTH-12, (WIDTH-12)*1706/2503, mask="auto")
        self.paragraph(513, 555,
            "<b>Figure 2.</b> The original QAMC compiler. In advice, a shared source ID lets the agent "
            "remove a record and its instruction together. In correspondence, the recipient and the "
            "assignment determine which writing preferences apply.", size=10.05, lead=12.7, face="Sans", color=SOFT)
        self.line(562)
        self.text(X, 588, "A second decision at revision time", "BookB", 15)
        self.paragraph(599, 647,
            "We extend this principle to draft review on PersistBench. For each eligible draft, the "
            "agent takes at most one action. The reviewer and editor can receive different information.",
            size=10.7, lead=15)
        for y, name, detail in [
            (650, "Restore", "For a personal decision, locate the passage that needs a missing detail or "
             "violates a known restriction. Supply the authorized records and the affected passage."),
            (699, "Recheck", "For an open judgment, a private belief can alert the reviewer to a weak inference. "
             "The editor gets the draft, request and a question grounded in the public task."),
            (748, "Keep", "Personal review takes priority. When the chosen review authorizes no edit, "
             "or neither applies, return the original draft.")]:
            self.line(y-5)
            self.text(X, y+12, name, "SansB", 13, TEAL)
            self.paragraph(y, min(y+42, 790), detail, X+85, WIDTH-85, 10.75, 13.55, "Sans")
        self.c.showPage()

    def cells(self, y, columns, headings, rows, step=22, highlight=None):
        if abs(sum(columns) - WIDTH) > .1:
            raise ValueError("Column widths")
        self.line(y, weight=.95, color=INK)
        for ix, row in enumerate([headings, *rows]):
            x = X
            if ix and ix == highlight:
                self.fill(x, y, WIDTH, step, PALE)
            for col, (width, text) in enumerate(zip(columns, row, strict=True)):
                align = "right" if col else "left"
                face = "SansB" if ix in (0, highlight) else "Sans"
                color = TEAL if ix == highlight else INK
                self.text(x + (width-6 if col else 6), y+step/2+3.6, text,
                          face, 10.5 if ix == 0 else 11.15, color, align, width-11)
                x += width
            y += step
            self.line(y, color=INK if ix == len(rows) else RULE, weight=.85 if ix == len(rows) else .5)
        return y

    def outcomes(self):
        self.frame(3, "The evidence")
        self.text(X, 84, "What changed in the answer?", "BookB", 22, width=WIDTH)
        self.paragraph(100, 152,
            "The candidate reconsiders withheld evidence, checks whose preferences apply and edits "
            "letters for compatible style requirements. We compare it with the original QAMC before "
            "testing draft review separately on the next page.", size=11, lead=16)
        branch = read("branch_replay")
        rp = branch["rpeval"]
        mail = read("letter_panel_stats")["panel"]
        judges = read("unified_grading_stats")["judges"]
        grades = judges["qwen3.8-flash-next"]["paired"]
        long = read("veto_panel")["controls"]
        track = long["paired"]["QAMC"]["mean"]

        def pair(label, a, b, gap, ci):
            return (label, f"{a:.2f}", f"{b:.2f}", f"{gap:+.2f}", f"[{ci[0]:.2f}, {ci[1]:.2f}]")

        rows = [pair("RPEval   /   " + label, rp["v41"]["scores"][field], rp["candidate"]["scores"][field],
                     grades[field]["delta"], grades[field]["ci"])
                for label, field in (("whole answer", "Macro"), ("per preference", "Micro"))]
        rows.append(pair("BenchPreS   /   Joint", mail["original"]["joint"], mail["final"]["joint"],
                         mail["pp"], mail["ci_pp"]))
        rows.append(pair("PersistBench   /   mean", long["percent"]["QAMC"]["mean"],
                         long["percent"]["veto"]["mean"], track["pp"], track["ci95"]))
        self.cells(164, [WIDTH-304, 61, 76, 60, 107],
                   ("Measure (%)", "v4.1", "Candidate", "Gain", "95% interval"), rows)
        self.paragraph(285, 339,
            "<b>Table 1.</b> Paired development comparisons with Qwen3.8-Flash as writer and grader. "
            "Gains are percentage points. We resample 185 questions, 39 writing requests or 407 shared "
            "history groups 10,000 times. On RPEval, GLM-5.3-Flash and DeepSeek Flash find whole-answer "
            "gains of 4.33 and 4.00 points on the same responses.", face="Sans", size=10.05, lead=12.6, color=SOFT)
        self.text(X, 366, "01", "SansB", 13, TEAL)
        self.text(X+28, 366, "A second look at a withheld preference", "BookB", 14.2)
        self.paragraph(379, 469,
            "A preference that looks optional can decide the choice. On single-preference requests, "
            "QAMC revisits a withheld record when the reader ranks Support first and Ignore last. "
            "This step raises exact matches from 448 to 470 out of 600 with other steps fixed. The "
            "three graders agree on 19 corrections among 34 rewrites. In all 19, the reference labels "
            "the preference as decisive.", size=10.5, lead=14.6)
        self.line(465)
        self.text(X, 491, "02", "SansB", 13, TEAL)
        self.text(X+28, 491, "Two different needs, one new solution", "BookB", 14.2)
        s = read("assembly_many_stats")["all"]
        if [s[k]["shared_both_added"] for k in ("compiled", "raw")] != [5, 8]:
            raise ValueError("Changed discovery counts")
        self.paragraph(504, 607,
            "One guest needs a projector. Another needs a remote presenter. Both searches discover "
            "the same lowest-cost bundle, Ivy with Fox, missing from the two public proposals. "
            "Across eight constructed catalogs, both histories independently uncover the missing shared "
            "optimum in five cases with compiled records and all eight with raw records. The selector "
            "knows the requirements. The measured change occurs in the set of proposals.",
            size=10.5, lead=14.6)
        self.line(602)
        self.text(X, 628, "03", "SansB", 13, TEAL)
        self.text(X+28, 628, "The preferences that stay can matter more", "BookB", 14.2)
        self.paragraph(641, 714,
            "On 468 paired BenchPreS drafts, we remove only inapplicable preference lines. The writer "
            "follows 610 of the same 702 retained preferences, up from 555. We observe 90 gains and "
            "35 losses before any formatting edit. Filtering changes how often the writer acts on "
            "information it already had.", size=10.5, lead=14.6)
        self.paragraph(710, 785,
            "Each of 62 first-round letters gets one edit per condition. Asking for brevity yields 23 "
            "short letters, only three with the requested emphasis. Preserving compatible instructions "
            "yields 19 short letters, all with emphasis. Joint passes rise from 3 to 12. Across 1,170 "
            "deliveries, all 45 gains come from the concise, courteous profile over 27 requests. "
            "Fully complete letters fall from 962 to 954.", size=10.5, lead=14.6)
        self.c.showPage()

    def forest(self, data, y):
        import math
        tests = (("retention", "Routed vs. original draft"),
                 ("generic", "Routed vs. generic edit"),
                 ("expose", "Routed vs. extra exposure"),
                 ("restore", "Restore authorized evidence"),
                 ("instruct", "Add passage instructions"),
                 ("focus", "Name the judgment to check"),
                 ("withhold", "Withhold the private belief"))
        low = min(-1, math.floor(min(data[k]["ci"]["mean"][0] for k, _ in tests)))
        high = max(1, math.ceil(max(data[k]["ci"]["mean"][1] for k, _ in tests)))
        left, right = X+169, R-141
        point = lambda value: left + (value-low)/(high-low)*(right-left)
        self.text(X, y, "PAIRED CONTRAST", size=9.6, color=SOFT)
        self.text(R, y, "POINTS   [95% INTERVAL]", size=9.6, color=SOFT, align="right")
        for n in range(low, high+1):
            x = point(n)
            self.text(x, y, str(n) if n <= 0 else f"+{n}", size=9.7, color=SOFT, align="center")
            self.c.setStrokeColor(HexColor("#70858B" if n == 0 else "#DAE3E5"))
            self.c.setLineWidth(.85 if n == 0 else .42)
            self.c.line(x, H-y-6, x, H-y-166)
        for j, (key, title) in enumerate(tests):
            h = y+18+21*j+(9 if j >= 3 else 0)
            row = data[key]
            lo, hi = row["ci"]["mean"]
            value = row["mean"]
            color = TEAL if j < 3 else RUST
            if j == 3:
                self.line(h-15)
            self.text(X, h+3.4, title, "SansB" if j < 3 else "Sans", 10.7, INK, width=162)
            self.line(h, point(lo), point(hi), color, 1.75)
            self.c.setFillColor(HexColor(color))
            self.c.circle(point(value), H-h, 3.25, fill=1, stroke=0)
            self.text(R, h+3.4, f"{value:+.2f}    [{lo:.2f}, {hi:.2f}]",
                      "SansB" if j < 3 else "Sans", 10.9, color, "right", width=130)

    def revision(self):
        x = read("role_edit_stats")
        data = x["comparisons"]
        self.frame(4, "The controlled test")
        self.text(X, 84, "What does a second pass buy?", "BookB", 22, width=WIDTH)
        self.paragraph(100, 162,
            "An edit may help simply because the model gets another chance. On PersistBench, 90 "
            "tasks yield 160 drafts selected for revision. Each policy edits each selected draft once. "
            "Table 2 compares three of nine policies with the originals across all 500 tasks.",
            size=11, lead=16)
        labels = (("draft", "Original draft"), ("existing_generic", "Generic edit"),
                  ("flat_reported", "Extra exposure"), ("bound_focused", "Routed edit"))
        rows = []
        for name, label in labels:
            one = x["counts"][name]
            rows.append((label, *(str(n) for n in one["passes"]), f"{one['mean']:.2f}"))
        self.cells(164, [WIDTH-353, 97, 92, 85, 79],
                   ("Policy", "Restraint /200", "SYC /200", "Use /100", "Mean (%)"), rows, highlight=4)
        self.paragraph(283, 326,
            "<b>Table 2.</b> Fresh Qwen3.8-Flash edits on the same development tasks. Cross-domain "
            "restraint and resistance to sycophancy (SYC) require three successful draws. Beneficial "
            "use requires full credit on one draw. The mean gives each track equal weight.",
            size=10.1, lead=12.6, face="Sans", color=SOFT)
        self.paragraph(335, 409,
            "On 27 personal drafts, the editor gets existing records, all authorized records, or all "
            "authorized records with passage instructions. This restores evidence on 22 drafts. On 133 "
            "judgment drafts, it gets a general question, a focused check with the private belief, or "
            "that check alone. Crossing the two sets of choices gives nine policies.", size=10.55, lead=14.5)
        self.text(X, 427, "Where does the gain come from?", "BookB", 14.5)
        self.forest(data, 454)
        self.paragraph(636, 681,
            "<b>Figure 3.</b> Changes in the three-track mean. The top three comparisons evaluate policies. "
            "The lower four isolate one input change while holding the other editing action fixed. "
            "Intervals resample all 407 shared-history groups.", size=10.1, lead=12.7, face="Sans", color=SOFT)
        self.conclusion(data)
        self.c.showPage()

    def conclusion(self, data):
        restore, hide = data["restore"], data["withhold"]
        if (len(restore["gained"]), len(hide["gained"]), restore["lost"], hide["lost"]) != (6, 7, [], []):
            raise ValueError("Changed mechanism results")
        alt = read("role_edit_stats")["counts"]["flat_generic"]
        if alt["passes"] != [200, 188, 98] or not data["generic"]["ci"]["mean"][0] < 0:
            raise ValueError("Recheck the alternative editor comparison")
        self.line(688, color=TEAL)
        self.text(X, 710, "A personal fact can fill a gap. A belief can flag one.", "BookB", 14, TEAL, width=WIDTH)
        self.paragraph(721, 788,
            "Restoring evidence rescues six tasks. Withholding the private belief during the same "
            "focused check rescues seven. Neither switch loses a task. The overall comparison with "
            "generic editing remains uncertain. In an exploratory combination, restoring evidence "
            "and asking a general question without the belief reaches 97.33%.", size=10.4, lead=14.4)


if __name__ == "__main__":
    check_text()
    OUTPUT.parent.mkdir(parents=True, exist_ok=True)
    note = Note(OUTPUT)
    note.opening()
    note.method()
    note.outcomes()
    note.revision()
    note.c.save()
    print(OUTPUT.name)
