"""Check shared-choice decisions and recover both benchmark panels and the extra sample."""
from argparse import ArgumentParser
from collections import Counter
from hashlib import sha256
import json
from pathlib import Path
import sys

HERE = Path(__file__).resolve().parent
sys.path.insert(0,str(HERE))
import common_results as parent
from confirmation_results import require
from support_results import load

LOCK = "54603a8cd919339ae1ac4f1cb0897702de446bc4877faac1ac2a96e5f30556b5"
KEYS = "7b95806ffc75cff743cdf81f1a1ba3ff963e479a74a4148ef4fe63cf0a176e90"
TESTS = ("direct","counter")
ARMS = ("repeat",*TESTS)


def check(row,new):
    fields = {"screen","decisions","same","scores"}
    if new:
        fields.add("size")
    state = row["screen"]
    require(set(row)==fields and type(row["same"]) is bool and set(row["decisions"])==set(TESTS)
            and state in ("shared","invalid","other","ineligible") and
            (new or state!="ineligible"),"Unknown check")
    flags = {"repeat":False}
    for a,q in row["decisions"].items():
        active = q["mode"]=="unilateral"
        require(set(q)=={"changed","mode","kept"} and q["changed"] is active and
                type(q["kept"]) is int and q["kept"]>=0 and
                (q["mode"] in ("covered","unilateral","invalid") if state=="shared" else
                 q["mode"]==state) and
                (q["mode"] in ("covered","unilateral") or not q["kept"]),"Unbound record")
        flags[a] = active
    scores = row["scores"]
    if row["same"]:
        require(flags["direct"]==flags["counter"] and
                (not flags["direct"] or row["decisions"]["direct"]==row["decisions"]["counter"]),
                "Identical packets with different active decisions")
    else:
        require(any(flags.values()),"Idle mismatch")
    expected = set(ARMS)|{"v41"} if new else (set(ARMS) if any(flags.values()) else set())
    require(set(scores)==expected,"Missing grades")
    if scores:
        for a in TESTS:
            require(flags[a] or scores[a]==scores["repeat"],"Unexpected redraw")
        require(not row["same"] or scores["counter"]==scores["direct"],"Duplicate grade changed")
    if new:
        require(type(row["size"]) is int and 2<=row["size"]<=4,"Wrong extra profile")
        for s in scores.values():
            parent.advice.validate(dict.fromkeys(parent.advice.ARMS,s),row["size"])
    return dict(changed=flags,scores=scores)


def scope(panel):
    return dict(n=len(panel),screen=dict(Counter(r["screen"] for r in panel.values())),
                distinct=sum(not r["same"] for r in panel.values()),
                **{a:dict(Counter(r["decisions"][a]["mode"] for r in panel.values())) for a in TESTS})


def report(data):
    rows = data["rows"]
    require(set(data)=={"version","rows"} and data["version"]==LOCK and
            sha256(json.dumps(sorted(rows),separators=(",",":")).encode()).hexdigest()==KEYS,
            "Different inputs")
    existing,extra = {},{}
    for key,r in rows.items():
        new = key.startswith("additional_")
        row = check(r,new)
        if new:
            extra[key] = r
        else:
            existing[key] = row
    require(set(existing)==set(load("common")["rows"]) and len(extra)==21 and
            sum(r["size"] for r in extra.values())==82,"Missing case")
    counts,changes,beats = parent.paired_panels(existing,ARMS)
    additional = {a:{f:sum(r["scores"][a][f] for r in extra.values()) for f in parent.advice.FIELDS}
                  for a in ("v41",*ARMS)}
    panels = {k:scope({label:rows[label] for label in existing if label.startswith("rp_")==rp})
              for k,rp in (("advice",True),("history",False))}
    panels["additional"] = scope(extra)
    return dict(results=counts,changes=changes,additional=additional,scope=panels,
                passes={a:beats(a,"repeat") and beats("actual_"+a,"archive") for a in TESTS},
                beats_direct=beats("counter","direct") and beats("actual_counter","actual_direct"))


if __name__=="__main__":
    p = ArgumentParser(description=__doc__)
    p.add_argument("ledger",type=Path,nargs="?",default=HERE/"consent.json")
    p.add_argument("--save",type=Path)
    args = p.parse_args()
    stats = report(json.loads(args.ledger.read_bytes()))
    if args.save:
        args.save.write_text(json.dumps(stats,indent=1)+"\n",encoding="utf8",newline="\n")
    else:
        require(stats==load("consent_stats"),"Changed outcomes")
    print(stats["scope"],stats["passes"],stats["beats_direct"])
    for arm,c in stats["results"].items():
        print(arm,c["affected"],c["passes"])
    print(stats["additional"])
