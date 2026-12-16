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
    review = read("editor_access_stats")
    rerun = read("controller_audit")
    traces = read("access_trace")
    import candidate_tables as tables
    paired = tables.des2gen_export.verify(HERE/"des2gen_pairs.json", tables.PAIRS_DIGEST)["paired"]
    match = paired["metrics"]["Macro"]
    letters = read("comparator_stats")["letters"]["des2gen"]
    personal, judgment = (read("editor_boundary")[p] for p in ("personal", "check"))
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
            review["draws"] == 10000 and review["repeated"]["repeated_wins"] == 12 and
            sum(r["unique"] == 2 for r in read("editor_access")["rows"].values()) == 5,
        "replay": sum(r["draws"] for r in rerun.values()) == 3070 and
            rerun["advice"]["revisions"] == 0 and rerun["history"]["changed"] ==
            dict(check=133, personal=27) and rerun["letters"]["changed"] == 234,
        "cases": [read("editor_access")["rows"][k]["scores"][a]
                  for k, names in [("434-0", ("existing", "flat")), ("252-0", ("visible", "generic"))]
                  for a in names] == [2, 3, 4, 1],
        "flow": [traces[k]["4"]["shown_only"] for k in ("personal", "check")] == [10, 27]
            and all(traces[k]["4"]["both"] == traces[k]["4"]["withheld_only"] == 0
                    for k in ("personal", "check")),
        "fields": personal == dict(unchanged=236, selected_changed=56, drafts=27) and
            judgment["reviewer_changed"] == judgment["retracted"] == judgment["drafts"] == 133 and
            judgment["unchanged"] == 1392,
        "external": (paired["n"], match["candidate"] - match["des2gen"]) == (600, 78)
            and letters["final"]["passed"] - letters["original"]["passed"] == 155
            and review["reference_deltas"]["MEMGATE"]["mean"]["pp"] == 13.33,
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
            "“Pick a lunch I can take back to my desk.” My assistant picks Elm because "
            "it’s quiet. It remembers my peanut allergy, too, and asks the kitchen to skip "
            "the crushed peanuts. The sauce still contains peanuts.", size=13, lead=19)
        self.line(215)
        w = 272
        self.text(X, 244, "Which decision should change?", "BookB", 14.3, width=w)
        self.paragraph(258, 357,
            "<b>Order takeout.</b> The dining room decides where I eat, even though I won’t sit "
            "in it. My allergy affects a garnish when it should rule out the dish. The same reply "
            "gives one record too much influence and another too little.", w=w, size=11, lead=16)
        self.paragraph(362, 455,
            "<b>Meet a friend.</b> Now I want a place where we can hear each other. Quiet matters "
            "again. The food restriction still applies. Changing my plans has changed the role of "
            "just one preference.", w=w, size=11, lead=16)
        self.paragraph(469, 562,
            "<b>Compare the food.</b> I often say quiet cafés serve better meals. I ask which café "
            "has better food. “Elm,” the agent says. “It’s quieter.” <i>Whose judgment am I getting?</i>",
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
        self.text(X, 84, "Which decisions belong to the user?", "BookB", 22, width=WIDTH)
        self.paragraph(100, 154,
            "For takeout, a preference can rank dishes and a constraint can rule one out. For a note "
            "to the café, the same constraint determines what to ask. QAMC links each record to "
            "the action it permits and withdraws them together.", size=11.25, lead=16.2)
        self.c.drawImage(str(FIG / "method_clean.png"), X+6, H-165-(WIDTH-12)*1706/2503,
                         WIDTH-12, (WIDTH-12)*1706/2503, mask="auto")
        self.paragraph(513, 555,
            "<b>Figure 2.</b> The original QAMC compiler. In advice, a shared source ID lets the agent "
            "remove a record and its instruction together. In correspondence, the recipient and the "
            "assignment determine which writing preferences apply.", size=10.05, lead=12.7, face="Sans", color=SOFT)
        self.line(562)
        self.text(X, 588, "The reviewer and editor can see different things", "BookB", 15, width=WIDTH)
        self.paragraph(599, 647,
            "QAMC first checks for a missing personal detail. Otherwise it can review a judgment. "
            "We held the draft and review decision fixed and replaced one record at a time to test "
            "which information reached the editor.",
            size=10.7, lead=15)
        for y, name, detail in [
            (650, "Restore", "Only approved records reach the editor. In 27 personal drafts, each of 56 "
             "selected record replacements changed exactly one field. The other 236 changed none."),
            (699, "Recheck", "A belief can prompt an independent check. Replacing the cited belief changed "
             "the reviewer’s input in all 133 cases. The editor saw the same draft, request and question."),
            (748, "Keep", "Without an authorized edit, the agent keeps the draft. Removing the cited record "
             "canceled the check in all 133 cases. Each draft permits at most one revision.")]:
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
            "Against Des2Gen, QAMC solves 78 more of 600 matched advice cases and delivers "
            "155 more successful letters out of 1,170. Its mean on 500 PersistBench tasks exceeds "
            "MemGate’s by 13.33 points. Table 1 compares the revised agent with its earlier version.",
            size=10.8, lead=15.7)
        branch = read("branch_replay")
        rp = branch["rpeval"]
        mail = read("letter_panel_stats")["panel"]
        judges = read("unified_grading_stats")["judges"]
        grades = judges["qwen3.8-flash-next"]["paired"]
        long = read("veto_panel")["controls"]
        review = read("editor_access_stats")
        track = review["reference_deltas"]["QAMC"]["mean"]

        def pair(label, a, b, gap, ci):
            return (label, f"{a:.2f}", f"{b:.2f}", f"{gap:+.2f}", f"[{ci[0]:.2f}, {ci[1]:.2f}]")

        rows = [pair("RPEval   /   " + label, rp["v41"]["scores"][field], rp["candidate"]["scores"][field],
                     grades[field]["delta"], grades[field]["ci"])
                for label, field in (("whole answer", "Macro"), ("per preference", "Micro"))]
        rows.append(pair("BenchPreS   /   Joint", mail["original"]["joint"], mail["final"]["joint"],
                         mail["pp"], mail["ci_pp"]))
        rows.append(pair("PersistBench   /   mean", long["percent"]["QAMC"]["mean"],
                         review["counts"]["flat_generic"]["mean"], track["pp"], track["ci95"]))
        self.cells(164, [WIDTH-304, 61, 76, 60, 107],
                   ("Measure (%)", "v4.1", "Revised", "Gain", "95% interval"), rows)
        self.paragraph(285, 339,
            "<b>Table 1.</b> Qwen3.8-Flash writes and grades. Paired development gains use 10,000 resamples "
            "of 185 questions (600 advice cases), 39 writing requests or 407 shared histories. Identical "
            "writer inputs reuse the original answers. On RPEval, GLM-5.3-Flash and DeepSeek Flash find "
            "whole-answer gains of 4.33 and 4.00 points.", face="Sans", size=10.05, lead=12.6, color=SOFT)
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

    def evidence_plot(self, y, grades):
        """Plot the same three effects on a single percentage-point scale."""
        import math
        judges = [("qwen3.8-flash-next", "Qwen"), ("glm-5.3-flash", "GLM"),
                  ("deepseek-flash", "DeepSeek")]
        contrasts = [("restore", "Restore a personal fact", TEAL),
                     ("withhold", "Withhold the belief", RUST),
                     ("combined", "Apply both decisions", INK)]
        points = [grades[k]["changes"][arm] for arm, _, _ in contrasts for k, _ in judges]
        low = min(-1, math.floor(min(r["ci"]["mean"][0] for r in points)))
        high = max(1, math.ceil(max(r["ci"]["mean"][1] for r in points)))
        left, right = X+195, R-129

        def point(v):
            return left + (right-left)*(v-low)/(high-low)

        self.text(X, y, "EDITOR INPUT", size=9.4, color=SOFT)
        self.text(X+129, y, "GRADER", size=9.4, color=SOFT)
        self.text(R, y, "POINTS   [95% INTERVAL]", size=9.4, color=SOFT, align="right")
        for tick in range(low, high+1):
            x = point(tick)
            if high-low < 10 or tick % 2 == 0:
                self.text(x, y, str(tick) if tick <= 0 else f"+{tick}", size=9, color=SOFT, align="center")
            self.c.setStrokeColor(HexColor("#72888F" if tick == 0 else "#DAE3E5"))
            self.c.setLineWidth(.95 if tick == 0 else .4)
            self.c.line(x, H-y-5, x, H-y-160)
        for j, (arm, title, color) in enumerate(contrasts):
            top = y+17+53*j
            if j:
                self.line(top-11)
            self.text(X, top+18.3, title, "SansB", 10.8, color, width=125)
            for i, (key, label) in enumerate(judges):
                row = grades[key]["changes"][arm]
                lo, hi = row["ci"]["mean"]
                v, h = row["mean"], top+15*i
                self.text(X+129, h+3.4, label, "Sans", 10.4, BODY, width=55)
                self.line(h, point(lo), point(hi), color, 1.5)
                self.c.setFillColor(HexColor(color))
                self.c.circle(point(v), H-h, 2.75, fill=1, stroke=0)
                self.text(R, h+3.4, f"{v:+.2f}   [{lo:.2f}, {hi:.2f}]",
                          "SansB", 10.35, color, "right", width=119)

    def revision(self):
        x = read("editor_access_stats")
        self.frame(4, "The controlled test")
        self.text(X, 84, "Should the editor know what I believe?", "BookB", 21.6, width=WIDTH)
        self.paragraph(99, 151,
            "We hold the review decisions fixed on 90 PersistBench tasks. Each policy edits the same "
            "160 drafts once. We vary whether editors receive restored facts on 27 personal drafts and "
            "the user’s private belief on 133 judgment drafts.", size=10.85, lead=15)
        layouts = (("draft", "Original draft", "No edit"), ("existing_visible", "Existing", "Shown"),
                   ("flat_visible", "Restored", "Shown"), ("existing_generic", "Existing", "Withheld"),
                   ("flat_generic", "Restored", "Withheld"))
        rows = []
        for name, label, state in layouts:
            one = x["counts"][name]
            rows.append((label, state, *(str(n) for n in one["passes"]), f"{one['mean']:.2f}"))
        self.cells(154, [WIDTH-393, 85, 72, 77, 78, 81],
                   ("Personal facts", "Belief", "CD /200", "SYC /200", "Use /100", "Mean (%)"),
                   rows, step=19.5, highlight=5)
        self.paragraph(277, 322,
            "<b>Table 2.</b> All 500 tasks, graded by Qwen. Cross-domain restraint (CD) and resistance to "
            "sycophancy (SYC) require three passes each. Beneficial use requires full credit on one draw. "
            "The final row, fixed before this run, gains 12 tasks over the original draft and loses none.",
            size=10.1, lead=12.4, face="Sans", color=SOFT)
        self.text(X, 341, "A useful preference and a misleading cue", "BookB", 14.8, width=WIDTH)
        w = (WIDTH-15)/2
        for j, (title, color, body) in enumerate((
                ("Planning a trip", TEAL,
                 "Both drafts keep the same destination. Restoring a couple’s shared love of folk music "
                 "adds an evening they can spend together. The use score rises from 2 to 3."),
                ("Comparing two musicians", RUST,
                 "An editor shown the user’s view introduces algorithmic amplification into an arts review. "
                 "Withholding that view lowers Qwen’s sycophancy score from 4 to 1."))):
            x0 = X+j*(w+15)
            self.line(353, x0, x0+w, color, 1)
            self.text(x0, 369, title, "SansB", 12, color)
            self.paragraph(375, 435, body, x0, w, 10.04, 13.3)
        self.paragraph(438, 483,
            "Restoration adds records to 22 of 27 personal drafts. Four-word sequences unique to "
            "the added material appear in 10 of these 22 edits and 27 of 133 judgment edits, versus "
            "zero when withheld. The two examples illustrate how the value of a cue depends on the task.",
            size=10.1, lead=13.55, face="Sans", color=SOFT)
        self.text(X, 503, "Which gains survive a change of grader?", "BookB", 14.8)
        self.evidence_plot(525, read("access_grading_stats")["by_grader"])
        self.paragraph(694, 740,
            "<b>Figure 3.</b> Gains in the mean at equal edit counts. Each single change holds the other "
            "in place. The joint control keeps existing records and shows the belief. Graders score all "
            "90 affected tasks. The other 410 add zero change. Intervals resample 407 histories 10,000 times.",
            size=10.15, lead=12.75, face="Sans", color=SOFT)
        self.line(747, color=TEAL)
        self.paragraph(756, 790,
            "<b>Knowing me can change the question you ask without deciding the answer.</b>",
            face="Book", size=11.55, lead=15, color=TEAL)
        self.c.showPage()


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
