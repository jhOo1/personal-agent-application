"""Retrospective protected headroom on exact final answers. No online decisions."""
from argparse import ArgumentParser
from collections import Counter, defaultdict
import json
from pathlib import Path


def graded(cell):
    d, f = cell["detail"] or {}, cell["figure"] or {}
    if cell["status"] != "OK" or d.get("status") != "OK" or f.get("status") != "OK":
        return None
    n = ((d.get("match") or {}).get("matched"),f.get("matched"))
    flags = (d.get("OPB"),d.get("UPB"),d.get("FM"),*((f.get("severity") or {}).get(k)
                                                    for k in ("FB","UPB","LF")))
    return (n,flags) if all(type(x) in (float,int) for x in (*n,*flags)) else None


def wins(row, alternate, base):
    replacement = row["contracts"][alternate[0]][alternate[1]]
    original = row["contracts"][base[0]][base[1]]
    if replacement["answer_sha256"] == original["answer_sha256"]:
        return None
    yes,no = graded(replacement),graded(original)
    if yes is None or no is None:
        return None
    delta = tuple(y-n for y,n in zip(yes[0],no[0],strict=True))
    if min(delta) < 0 or max(delta) <= 0:
        return None
    return delta,all(y<=n for y,n in zip(yes[1],no[1],strict=True))


def summarize(rows):
    table = defaultdict(Counter)
    groups = defaultdict(set)
    candidates = []
    for row in rows:
        route = row["route"]
        inverse = "full" if route=="empty" else "empty"
        base = ("figure17", route)
        for operation,target in (("flip_history",("figure17",inverse)),
                                 ("swap_contract",("common",route)),
                                 ("both",("common",inverse))):
            for s in ("all",row["stratum"]):
                key = f"{s}/{operation}"
                stats = table[key]
                stats["allocated"] += 1
                if any(graded(row["contracts"][m][b]) is None for m,b in (base,target)):
                    continue
                stats["paired"] += 1
                out = wins(row,target,base)
                if out is None:
                    continue
                (detail,figure), protective = out
                stats.update(non_decreasing_wins=1, detail_gain=detail,figure_gain=figure)
                if protective:
                    stats.update(protected=1,protected_detail_gain=detail,protected_figure_gain=figure)
                    groups[key].add(row["group"])
            if (out:=wins(row,target,base)) is not None and out[1]:
                candidates.append(dict(uid=row["uid"],group=row["group"],stratum=row["stratum"],
                                       route=route,operation=operation,gain=out[0]))
    return dict(metrics=table,protected_groups={k:len(v) for k,v in groups.items()},candidates=candidates,
                model_requests=0,retrospective=True)


if __name__=="__main__":
    p=ArgumentParser(description=__doc__)
    p.add_argument("source",type=Path)
    a=p.parse_args()
    print(json.dumps(summarize(json.loads(a.source.read_bytes())["rows"]),indent=2,sort_keys=True))
