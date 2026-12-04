"""Recalculate the performance-anchor comparison and Figure 1 from anonymous scores."""
from collections import Counter, defaultdict
import json


def verify(directory):
    def read(name):
        return json.loads((directory / name).read_bytes())

    rows = read("ANCHOR_DEVELOPMENT_ROWS.json")
    league = read("ANCHOR_RPE_OPPONENTS.json")
    pairs = read("ANCHOR_HISTORY_PAIRS.json")
    if len(rows)!=151 or len({r["group"] for r in rows})!=35:
        raise ValueError("Development roster changed")
    common = [r for r in rows if all(None not in scores for scores in r["scores"].values())]
    for label, reference in league.items():
        pool = [r for r in common if label=="all" or r["stratum"]==label]
        scores = {a:[sum(r["scores"][a][i] for r in pool) for i in range(2)] for a in reference["matches"]}
        if reference!=dict(matches=scores, tasks=len(pool), positions=sum(r["positions"] for r in pool)):
            raise ValueError(f"Opponent comparison mismatch for {label}")

    def dual_pass(pair, arm):
        grades=[(v,r["positions"]) for r in pair for v in r["scores"][arm]]
        if any(v is not None and v!=n for v,n in grades):
            return False
        if any(v is None for v,_ in grades):
            raise ValueError("Perfect-pair status is unresolved")
        return True

    for stratum,reference in pairs.items():
        outcomes=Counter()
        group_delta=defaultdict(int)
        for a in rows:
            if a["stratum"]!="all_A":
                continue
            for b in rows:
                if b["stratum"]!=stratum or b["task"]!=a["task"] or b["task_history"]==a["task_history"]:
                    continue
                if a["group"]!=b["group"]:
                    raise ValueError("History pair crosses source groups")
                x,y=(dual_pass((a,b),arm) for arm in ("anchor","empty"))
                outcomes["both" if x and y else "candidate_only" if x else "empty_only" if y else "neither"]+=1
                group_delta[a["group"]]+=int(x)-int(y)
        net=sum(group_delta.values())
        leave=[net-v for v in group_delta.values()]
        if (dict(outcomes),len(group_delta),[min(leave),max(leave)])!=(
            reference["outcomes"],reference["groups"],reference["net_after_omitting_one_group"]):
            raise ValueError(f"Figure 1 outcomes or group sensitivity mismatch for {stratum}")
    from runpy import run_path
    corrected = run_path(str(directory / "verify_qwen_rescore.py"))["verify"](directory)
    print("Verified historical rows and corrected Figure 1;",
          corrected["league_n"], "common tasks and positions",flush=True)
