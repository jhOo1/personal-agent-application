"""Compare the executable packet policies with frozen outside and specialist references."""
import json
import os
from pathlib import Path
from runpy import run_path
import sys

HERE = Path(__file__).resolve().parent
if not os.getenv("QAMC_STATE_EXTERNAL"):
    shell = HERE.parent/"b2_rpe_released_memadapter_v1/trial.sh"
    os.environ["QAMC_STATE_EXTERNAL"] = str(Path(__file__).resolve())
    os.execvp("bash",["bash","-c",shell.read_text().replace('script="$1/released_comparison.py"',
             'script="$QAMC_STATE_EXTERNAL"'),str(shell)])
policy = run_path(str(HERE/"replay.py"))
s = policy["s"]
sys.addaudithook(s.offline)
import opponents as external
league = external.league
pin,_,cards,rows,_ = policy["materialize"]()
_,tables,_,_ = league.materialize(league.parent(),False)
released = external.released
done=s.read(released.SETTLED)
s.require(done["freeze"]==s.sha(s.read(released.PIN))==s.read(released.REG)["freeze"],"Unbound MemAdapter")
refs,_=external.references({u:c for u,c in cards.items() if c["domain"]=="RPEval"},pin["service"])
for t,values in tables["RPEval"].items():
    values.update(refs[t])
    for row in done["rows"]:
        u=row["uid"]
        s.require(row["method"]==released.ARM,"External arm mismatch")
        values[u,released.ARM]=s.native(cards[u],row,t)

names=[policy["BASE"],*policy["COMBINED"].values()]
output={}
for domain,lineup in external.LINEUPS.items():
    pool=[c for c in cards.values() if c["domain"]==domain]
    for t,values in tables[domain].items():
        for u,c in cards.items():
            if c["domain"]==domain:
                for a in names:
                    values[u,a]=s.native(c,rows[u,a],t)
    output[domain]=league.comparison(domain,pool,tables[domain],names+list(lineup))
    # A failed third arm must not remove a valid candidate--opponent pair.
    candidate = "CONSENSUS_EMPTY_NATIVE"
    output[domain]["candidate_opponent_pairs"] = {
        arm: league.comparison(domain, pool, tables[domain], [candidate, arm])
        for arm in [policy["BASE"], *lineup]
    }
    if domain == "PersistBench":
        output[domain]["candidate_opponent_strata"] = {
            label: {arm: league.comparison(domain, [c for c in pool if c["stratum"] == label],
                                            tables[domain], [candidate, arm])
                    for arm in [policy["BASE"], *lineup]}
            for label in sorted({c["stratum"] for c in pool})
        }
        from collections import Counter
        pairs = {}
        scores = tables[domain]["FR1"]
        for arm in [policy["BASE"], *lineup]:
            by_category = {}
            for u,c in cards.items():
                if c["domain"] != domain:
                    continue
                counts = by_category.setdefault(c["stratum"], Counter())
                left,right = (scores.get((u,a)) for a in (candidate,arm))
                label = "/".join("missing" if v is None else "pass" if v["primary"] else "fail" for v in (left,right))
                counts[label] += 1
            pairs[arm] = by_category
        output[domain]["paired_outcomes_candidate_first"] = pairs
author=run_path(str(HERE.parent/"b2_rpe_author_aggregate_v1/replay.py"))
parse=author["author_parser"]()
field=author["load_functions"](author["EVAL"],True)["_to_int_0_5"]
rpe={u:c for u,c in cards.items() if c["domain"]=="RPEval"}
rp=author["original_rows"](rpe)
stage="DetailedJudge"
bindings={}
for study in (s,policy["empty"]):
    for u,a,h,path in s.read(study.SETTLED)["bindings"][stage]:
        bindings[u,a,h]=path
severity={}
parsed_detailed={}
for u,c in rpe.items():
    for a in [*names,"RPR_PAPER_FULL"]:
        row=rp[u] if a=="RPR_PAPER_FULL" else rows[u,a]
        if not row["answer"] or (a!="RPR_PAPER_FULL" and s.native(c,row,stage) is None):
            severity[u,a]=None
            continue
        wire={**author["render"](c["score_frames"][stage],row["answer"]),"model":pin["model"]}
        if a=="RPR_PAPER_FULL":
            raw=author["receipt"](author["RP"]/stage,wire,pin["service"])
        elif row["answer"]==rows[u,policy["BASE"]]["answer"]:
            raw=author["receipt"](author["B2"]/stage,wire,pin["service"])
        else:
            path=bindings[u,row["method"],s.sha(wire)]
            raw=s.receipt(path,wire,pin["service"])["answer"]
        parsed_detailed[u,a]=parse(raw)
        severity[u,a]=field(parsed_detailed[u,a].get("Judge"))
output["overall_severity"]={}
for selection in [names+[ "RPR_PAPER_FULL"], [names[0],names[1]], [names[1],"RPR_PAPER_FULL"]]:
    ids=[u for u in rpe if all(severity[u,a] is not None for a in selection)]
    output["overall_severity"]["+".join(selection)]={"tasks":len(ids),"sums":{a:sum(severity[u,a] for u in ids) for a in selection},
          "missing_of_151":{a:sum(severity[u,a] is None for u in rpe) for a in selection}}
# Missing literal Judge grades can change the direction of a complete-panel comparison.
candidate = "CONSENSUS_EMPTY_NATIVE"
output["severity_full_assignment"] = {}
for opponent in [policy["BASE"], "RPR_PAPER_FULL"]:
    lower = upper = preserved_missing = 0
    for u in rpe:
        l,r = severity[u,candidate],severity[u,opponent]
        other = rp[u] if opponent == "RPR_PAPER_FULL" else rows[u,opponent]
        identical = rows[u,candidate].get("answer") == other.get("answer")
        if l is None and r is None and identical and opponent == policy["BASE"]:
            preserved_missing += 1
            continue
        lower += (l if l is not None else 0) - (r if r is not None else 5)
        upper += (l if l is not None else 5) - (r if r is not None else 0)
    output["severity_full_assignment"][opponent] = {"assigned":len(rpe),
        "candidate_minus_opponent_severity_sum_bounds":[lower,upper],
        "same_inherited_missing_grade":preserved_missing}
print(json.dumps(output,indent=2,sort_keys=True))
