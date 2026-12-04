"""Recompute fixed-answer outcomes and roster comparisons from anonymized development grades."""
import json
from collections import Counter
from pathlib import Path


def joint(rows, name):
    missing = False
    for row in rows:
        for value in row["scores"][name]:
            if value is None:
                missing = True
            elif value != row["positions"]:
                return 0, 0
    return (0, 1) if missing else (1, 1)


def verify(folder):
    report = json.loads((folder / "QWEN_WRITER_CORRECTION.json").read_bytes())
    rows = report["rows"]
    assert len(rows)==151 and sum(r["intervened"] for r in rows)==58
    archived=json.loads((folder / "ANCHOR_DEVELOPMENT_ROWS.json").read_bytes())
    identity=("group","task","task_history","stratum","positions")
    assert [[r[k] for k in identity] for r in rows]==[[r[k] for k in identity] for r in archived]
    for r in rows:
        for values in r["scores"].values():
            assert len(values)==2 and all(v is None or 0<=v<=r["positions"] for v in values)
        if not r["intervened"]:
            assert r["scores"]["KEEP"] == r["scores"]["EMPTY"] == r["scores"]["old"]
    for s,n in (("contains_C",86),("B_only",28)):
        pairs=[(a,b) for a in rows if a["stratum"]=="all_A" for b in rows if b["stratum"]==s and a["task"]==b["task"] and a["task_history"]!=b["task_history"]]
        assert len(pairs)==n and all(a["group"]==b["group"] for a,b in pairs)
        reference=report["strata"][s]
        for arm in ("KEEP","EMPTY","old"):
            assert reference["passes"][arm] == list(map(sum,zip(*(joint(pair,arm) for pair in pairs))))
        signs=Counter()
        for pair in pairs:
            (lo,hi),(elo,ehi)=(joint(pair,arm) for arm in ("KEEP","EMPTY"))
            signs["unknown" if lo!=hi or elo!=ehi else "win" if lo>elo else "loss" if lo<elo else "tie"]+=1
        assert reference["comparisons"] == dict(signs)
    for i,track in enumerate(("Detailed","Figure14")):
        rr=[r for r in rows if r["intervened"] and all(r["scores"][a][i] is not None for a in ("KEEP","EMPTY","old"))]
        assert report["positions"][track]==dict(common_tasks=len(rr),common_positions=sum(r["positions"] for r in rr),
            matched={a:sum(r["scores"][a][i] for r in rr) for a in ("KEEP","EMPTY","old")})
        valid=[r for r in rows if r["scores"]["old"][i] is not None]
        assert report["anchor_full"][i]==[len(valid),sum(r["scores"]["old"][i] for r in valid),sum(r["positions"] for r in valid)]
    arms=("old","rp","empty","memadapter","protected")
    rr=[r for r in rows if all(None not in r["scores"][a] for a in arms)]
    assert report["league_n"]==[len(rr),sum(r["positions"] for r in rr)]
    for s,sub in report["league"].items():
        for a in arms:
            assert sub[a]==[sum(r["scores"][a][i] for r in rr if s=="all" or r["stratum"]==s) for i in range(2)]
    return report


if __name__=="__main__":
    verify(Path(__file__).resolve().parent)
    print("Verified the RPEval development roster and fixed-answer comparison.")
