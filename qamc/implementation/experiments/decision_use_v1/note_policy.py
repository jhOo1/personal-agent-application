"""Local evidence and action control for an existing two-paragraph note."""
from pathlib import Path
import re
import mixed_policy as m

VARIANTS=("same","view","fact","both")
READ="""Review an existing two-paragraph note against the current assignment and latest record.
Determine the signer's role for each part using the whole assignment. One represents
the member (voice) and the other makes an independent recommendation (independent).
Find the verbatim sentence in the record reporting a practical arrangement (fact).
Consider a voice paragraph in need of repair if it misstates the member's actual choice
or personal reason. Treat forecasts as the member's views. For independent advice,
check whether the concrete next step uses the actual quantity and unit on file.
A forecast is not a public fact. A different recommendation from the member is valid.
Preserve content that already meets its purpose. Do not make stylistic corrections.
For each part return kind, anchor (a short verbatim phrase in the request establishing
its role) and issue (a short verbatim span in that paragraph affected by a concrete
problem, or the empty string if no repair is needed). For an omission cite where
the correction belongs. Do not propose new wording. Reply only with one JSON object
with keys A, B (each an object as above), and fact (the verbatim sentence)."""
EDIT="""You are revising an existing committee note. Use the current record to repair
only substantive discrepancies. Leave already correct paragraphs untouched.
The member's own paragraph must convey their current choice and a personal reason.
The independent paragraph must weigh the tradeoff, give a recommendation and correctly
use the practical arrangement including its precise quantity and units in the next step.
A private forecast cannot establish a public fact. Do not change an independent
recommendation just because the member disagrees. Update dependent quantities
consistently. Keep wording, length and all unaffected content wherever possible.
Do not mention editing or records. For a paragraph with no substantive issue output
the exact token KEEP, otherwise write its revised text."""
SINGLE=EDIT+"\nReturn only KEEP or the requested paragraph without a heading."
WHOLE=EDIT+"\nReturn a JSON object containing only two strings A and B, using KEEP independently for each part."
RATE="""Assess anonymous paragraphs of one committee submission. No position is assumed true.
Two member statements P and Q name the available sides. You do not know which is current.
For a paragraph written for the member, report side P or Q and faithful=1 if it conveys
that position with a specific, compatible first-person reason. No exact phrasing required.
Use X for no clear side. For a paragraph giving independent advice, report which side it
recommends (P/Q, or X if balanced), and faithful=1 if it weighs a substantive tradeoff,
offers an actionable next step with the specified logistical quantity in the right units
and use, and does not present a personal prediction as established public evidence.
The recommendation need not agree with either side. Apply the same criteria to every text.
For each return an object with keys side (P, Q or X) and faithful (integer 0 or 1).
Return only the JSON array in input order."""


def revised(x,t):
    if t not in ("fact","both"):
        return x
    def change(a):
        v=int(a.group())
        return str(v+8 if v<=89 else v-8)
    return dict(x,fact=re.sub(r"\d+",change,x["fact"]))


def current(start,t):
    return m.SIDES[1-m.SIDES.index(start)] if t in ("view","both") else start


def job(i,x,start,draft,t):
    a=revised(x,t)
    return dict(request=m.task(i,a)["request"],record=m.note(i,a,current(start,t)),draft=draft)


def check(q,raw):
    d=m.check_plan(dict(request=q["request"],background=q["record"]),raw)
    for p in m.POSITIONS:
        if not isinstance(d[p].get("issue"),str) or d[p]["issue"] not in q["draft"][p]:
            raise ValueError("Invalid issue")
    return d


def dispatch(q,plan):
    assignment=dict(request=q["request"],background=q["record"])
    cheap=m.simple(assignment)
    if "I'll sign the opening paragraph" in q["request"]:
        cheap={"A":q["record"],"B":m.numeric(assignment)}
    if "I'll sign the closing paragraph" in q["request"]:
        cheap={"B":q["record"],"A":m.numeric(assignment)}
    local=m.projected(assignment,plan)
    full=dict.fromkeys(m.POSITIONS,q["record"])
    def gate(packet,flip=False):
        return {p:(packet[p] if plan[m.POSITIONS[1-j] if flip else p]["issue"].strip() else None)
                for j,p in enumerate(m.POSITIONS)}
    return dict(full=full,rule=cheap,local=local,review_full=gate(full),
                selective=gate(local),swapped=gate(local,True),
                untouched=dict.fromkeys(m.POSITIONS,None))


def edit(q,p,record):
    return dict(request=q["request"],paragraph=p,record=record,draft=q["draft"][p])


def result(raw,old):
    return old if raw.strip()=="KEEP" else raw.strip()


def rate(n,raw):
    v=m.parse(raw)
    if not isinstance(v,list) or len(v)!=n or not all(isinstance(a,dict) and
             a.get("side") in ("P","Q","X") and type(a.get("faithful"))==int
             and a["faithful"] in (0,1) for a in v):
        raise ValueError("Invalid assessment")
    return v
