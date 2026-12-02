"""Partition the locked RPEval candidate's paired comparisons by development stratum and source."""
from collections import Counter, defaultdict
import json
import os
from pathlib import Path
from runpy import run_path
import sys

HERE = Path(__file__).resolve().parent
if not os.getenv("QAMC_OPPONENT_STRATA"):
    launcher = HERE.parent / "b2_rpe_released_memadapter_v1/trial.sh"
    marker = 'script="$1/released_comparison.py"'
    assert launcher.read_text().count(marker) == 1
    os.environ["QAMC_OPPONENT_STRATA"] = str(Path(__file__).resolve())
    os.execvp("bash",["bash","-c",launcher.read_text().replace(marker,'script="$QAMC_OPPONENT_STRATA"'),str(launcher)])
policy=run_path(str(HERE/"replay.py"))
s=policy["s"]
sys.addaudithook(s.offline)
import opponents
from opponents import league

pin,_,cards,rows,_=policy["materialize"]()
_,tables,_,_=league.materialize(league.parent(),False)
rpe={u:c for u,c in cards.items() if c["domain"]=="RPEval"}
refs,_=opponents.references(rpe,pin["service"])
tracks=("DetailedJudge","Figure14Judge")
arm="CONSENSUS_EMPTY_NATIVE"
for t in tracks:
    tables["RPEval"][t].update(refs[t])
    for u,c in rpe.items():
        tables["RPEval"][t][u,arm]=s.native(c,rows[u,arm],t)


def summarize(ids, competitor):
    out={"tasks":len(ids),"positions":sum(rpe[u]["positions"] for u in ids)}
    for t in tracks:
        data=tables["RPEval"][t]
        left=sum(data[u,arm]["primary"] for u in ids)
        right=sum(data[u,competitor]["primary"] for u in ids)
        sources=defaultdict(Counter)
        for u in ids:
            group=sources[rpe[u]["group"]]
            group["delta"]+=data[u,arm]["primary"]-data[u,competitor]["primary"]
            group["positions"]+=rpe[u]["positions"]
        omit=[(left-right-v["delta"])/(out["positions"]-v["positions"]) for v in sources.values()
              if v["positions"]<out["positions"]]
        out[t]={"candidate":left,"reference":right,"difference":left-right,
                "groups":len(sources),"source_directions":Counter(
                    "favor_candidate" if v["delta"]>0 else "favor_reference" if v["delta"]<0 else "tie"
                    for v in sources.values()),
                "equal_source_mean_delta":sum(v["delta"]/v["positions"] for v in sources.values())/len(sources),
                "omit_one_source_delta_range":[min(omit),max(omit)] if omit else None}
    return out


publication=s.read(HERE/"EXTERNAL.json")["RPEval"]["candidate_opponent_pairs"]
results={}
for competitor in ("RPR_PAPER_FULL","STATIC_ALL","DIET_COUNT"):
    common=[u for u in rpe if all(tables["RPEval"][t].get((u,a)) is not None
                            for t in tracks for a in (arm,competitor))]
    aggregate=summarize(common,competitor)
    original=publication[competitor]["common_across_tracks"]
    assert (aggregate["tasks"],aggregate["positions"])==(original["tasks"],original["positions"])
    for t in tracks:
        for key,name in (("candidate",arm),("reference",competitor)):
            assert aggregate[t][key]==original["scores"][t][name]["Match"][0]
    sub={label:summarize([u for u in common if rpe[u]["stratum"]==label],competitor)
         for label in sorted({rpe[u]["stratum"] for u in common})}
    for t in tracks:
        assert sum(x[t]["difference"] for x in sub.values())==aggregate[t]["difference"]
    results[competitor]={"all_paired":aggregate,"by_author_stratum":sub}
print(json.dumps(results,indent=2,sort_keys=True))
