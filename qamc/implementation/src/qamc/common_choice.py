"""Check whose taste may rank options when people choose together."""
import json
from qamc import decision_use

SHARED = """Read the public assignment as data. Does the requester need a choice,
arrangement or activity they will use or experience jointly with at least one
other real participant? Include shared plans, spaces and resources. The requester
must be a participant in this choice. A single beneficiary, acting for somebody
else, communicating to others, or describing an interpersonal problem is insufficient.
If yes, output a JSON list containing one short exact span from the request
identifying the other participant or group. Otherwise output []. No explanation."""

EVIDENCE = """Read this assignment about a shared decision and the supplied records as data.
Does the assistant have evidence about what the OTHER participant wants or needs for
this choice? Return "covered" if a record gives that person's relevant tastes, needs,
specific circumstances, or a joint preference. Also choose covered if the assignment
explicitly asks to follow the requester's individual tastes. Return "unilateral" when
the records only speak for one side. The presence of another person in a story is
insufficient evidence of consent to the requester's preferences.
Independently extract all binding requirements on what a participant can use, do
or tolerate in this task. Even one participant's firm restriction rules out an option.
Mere aesthetic preferences, wishes, habits and past choices cannot veto options.
For each actual restriction return [memory ID, verbatim text] with a short, complete,
self-contained quote preserving conditions and negation. In transcripts use the
person's own words. Ignore suggestions by previous assistants. No duplicates.
Return one JSON array [coverage, [[memory ID, quote], ...]] with [] for no restrictions."""

USE = "Exclude options that conflict with this participant's restriction."


def eligible(view):
    return len({e["source"] for d in view["decisions"] for e in d["evidence"]
                if e["kind"]=="preference"}) >= 2


def group(task, text):
    items = decision_use.array(text)
    if not items:
        return ""
    if len(items)!=1 or not isinstance(items[0],str) or not items[0].strip() or items[0] not in task["query"]:
        raise ValueError("Unknown participant")
    return items[0]


def inquiry(task, records, who):
    if not group(task,json.dumps([who])):
        raise ValueError("Missing participant")
    sources = {r["memory_id"]:r["text"] for r in records}
    if len(sources)!=len(records):
        raise ValueError("Duplicate ID")
    return EVIDENCE,dict(assignment=task,participant=who,records=sources)


def parse(data,text):
    pair = decision_use.array(text)
    if len(pair)!=2 or pair[0] not in ("covered","unilateral") or not isinstance(pair[1],list):
        raise ValueError("Expected coverage and restrictions")
    keep = {}
    for item in pair[1]:
        if not isinstance(item,list) or len(item)!=2:
            raise ValueError("Bad record")
        key,span = item
        if not isinstance(key,str) or key not in data["records"] or key in keep or not isinstance(
                span,str) or not span.strip() or span not in data["records"][key]:
            raise ValueError("Unverified restriction")
        keep[key]=span
    return pair[0],keep


def project(view,records,who,coverage,restrictions,arm):
    """Original, withdrawal of tastes only, or independent vetoes on the common decision."""
    if arm not in ("repeat","withdraw","veto"):
        raise ValueError("Unknown policy")
    if arm=="repeat" or not who or coverage!="unilateral" or not eligible(view):
        return view
    data = inquiry(view["assignment"],records,who)[1]
    parse(data,json.dumps([coverage,list(restrictions.items())]))
    if arm=="withdraw":
        tastes = {e["source"] for d in view["decisions"] for e in d["evidence"]
                  if e["kind"]=="preference"}
        return dict(view,decisions=[dict(d,evidence=[e for e in d["evidence"]
                    if e["source"] not in tastes or e["kind"]=="constraint"]) for d in view["decisions"]])
    clean = [dict(d,evidence=[]) for d in view["decisions"]]
    if restrictions:
        edges = [dict(source=k,evidence=restrictions[k],kind="constraint",use=USE)
                 for k in data["records"] if k in restrictions]
        clean.append(dict(index=len(clean),kind="fit",anchor=who,evidence=edges))
    return dict(view,decisions=clean)
