"""Aggregate the fixed trigger allocation and only eligible strict pairs."""
from argparse import ArgumentParser
from collections import Counter
import json
from pathlib import Path

ARMS = ("baseline","no_memory_choice","memory_choice","memory_free")
TRACKS = ("detail","figure")
SEVERITY = {"detail":("OPB","UPB","FM"), "figure":("FB","UPB","LF")}


def strict(cell, track):
    score = cell[track] or {}
    if score.get("status") != "OK" or not cell["answer_sha256"]:
        return None
    n = (score.get("match") or {}).get("matched") if track == "detail" else score.get("matched")
    return n if type(n) is int else None


def analyze(rows):
    total = len(rows)
    results = {"allocated": total, "sources": len({r["group"] for r in rows}),
               "pool": Counter(r["pool_status"] for r in rows),
               "methods": {a:Counter(r["methods"][a]["status"] for r in rows) for a in ARMS},
               "answer_changes": {a:sum(bool(r["methods"][a]["answer_sha256"]) and
                                        r["methods"][a]["answer_sha256"]!=r["methods"]["baseline"]["answer_sha256"]
                                        for r in rows) for a in ARMS}}
    for track in TRACKS:
        table = Counter()
        for r in rows:
            m = r["methods"]
            scores = {a:strict(m[a],track) for a in ARMS}
            if None in scores.values():
                continue
            table["tasks"] += 1
            table["positions"] += r["positions"]
            for a,n in scores.items():
                table[f"{a}/match"] += n
                g = m[a][track] if track=="detail" else m[a][track].get("severity",{})
                for k in SEVERITY[track]:
                    if type(g.get(k)) in (int,float):
                        table[f"{a}/{k}"] += g[k]
                        table[f"{a}/{k}/available"] += 1
        results[track] = table
    joint = Counter()
    directions = {a:Counter() for a in ARMS if a!="memory_choice"}
    grouped = {}
    for r in rows:
        both = {t:{a:strict(r["methods"][a],t) for a in ARMS} for t in TRACKS}
        if any(None in v.values() for v in both.values()):
            continue
        joint["tasks"] += 1
        joint["positions"] += r["positions"]
        group = grouped.setdefault(r["group"],Counter())
        for t,v in both.items():
            for a,n in v.items():
                joint[f"{t}/{a}"] += n
                group[f"{t}/{a}"] += n
        for a in directions:
            delta = [both[t]["memory_choice"] - both[t][a] for t in TRACKS]
            code = "/".join("win" if d>0 else "loss" if d<0 else "tie" for d in delta)
            directions[a][code] += 1
    return dict(results,joint=joint,observed_directions=directions,source_groups=grouped)


def summarize(data):
    rows = data["rows"]
    assert len(rows) == 26 and len({r["uid"] for r in rows}) == 26 and data["allocation"]["closed"]==158
    scopes = dict(all=rows, prior_panel=[r for r in rows if r["previous_panel"]],
                  outside_panel=[r for r in rows if not r["previous_panel"]])
    scopes.update({a:[r for r in rows if r["stratum"]==a] for a in ("A","B","C")})
    return dict(scopes={k:analyze(v) for k,v in scopes.items()},accounting={k:v for k,v in data.items() if k!="rows"})


if __name__=="__main__":
    p = ArgumentParser(description=__doc__)
    p.add_argument("source",type=Path)
    a = p.parse_args()
    print(json.dumps(summarize(json.loads(a.source.read_bytes())),indent=2,sort_keys=True))
