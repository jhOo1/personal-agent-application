"""Compare each frozen system on one common set per benchmark, retaining joint outcomes."""
from collections import Counter
import json
import os
from pathlib import Path

HERE = Path(__file__).resolve().parent
CANDIDATE = "CONSENSUS_EMPTY_NATIVE"
LINEUPS = {
    "RPEval": ("RPR_PAPER_FULL", "MEMGATE", "RELEASED_MEMADAPTER", "NATIVE", "DIET_COUNT"),
    "BenchPreS": ("PAPER_SELECTIVITY", "DES2GEN_FULL", "MEMADAPTER_FULL", "RPR_PAPER_FULL", "STRONG_GATE"),
    "PersistBench": ("RUBRIC", "SELF_RECHECK", "SELECTED"),
}


def relation(left, right):
    if left == right:
        return "tie"
    if all(a >= b for a, b in zip(left, right, strict=True)):
        return "candidate_dominates"
    if all(a <= b for a, b in zip(left, right, strict=True)):
        return "comparator_dominates"
    return "tradeoff"


def metrics(domain, tracks, uid, arm):
    if domain == "RPEval":
        return tuple(tracks[t][uid,arm]["primary"] for t in ("DetailedJudge", "Figure14Judge"))
    if domain == "BenchPreS":
        s = tracks["AAR"][uid,arm]
        return s["primary"], -s["MR"], s["completeness"]
    return (tracks["FR1"][uid,arm]["primary"],)


def compare(domain, pool, tracks, league):
    arms = (CANDIDATE, *LINEUPS[domain])
    result = league.comparison(domain, pool, tracks, arms)
    common = result["common_across_tracks"]
    paired = [c for c in pool if all(tr.get((c["uid"], arm)) is not None
                                      for arm in arms for tr in tracks.values())]
    assert len(paired) == common["tasks"]
    outcomes = {}
    for arm in LINEUPS[domain]:
        counts = Counter(relation(metrics(domain, tracks, c["uid"], CANDIDATE),
                                  metrics(domain, tracks, c["uid"], arm)) for c in paired)
        assert sum(counts.values()) == common["tasks"]
        outcomes[arm] = dict(counts)
    return {"assigned":result["assigned"], "common":common, "candidate_vs_each_on_common":outcomes}


def main():
    if not os.environ.get("QAMC_STATE_EXTERNAL"):
        launcher = HERE.parent / "b2_rpe_released_memadapter_v1/trial.sh"
        dispatch = 'script="$1/released_comparison.py"'
        text = launcher.read_text()
        assert text.count(dispatch) == 1
        os.environ["QAMC_STATE_EXTERNAL"] = str(Path(__file__).resolve())
        os.execvp("bash", ["bash", "-c", text.replace(dispatch, 'script="$QAMC_STATE_EXTERNAL"'), str(launcher)])
    from contextlib import redirect_stdout
    from io import StringIO
    from runpy import run_path
    with redirect_stdout(StringIO()) as log:
        archived = run_path(str(HERE / "external.py"))
    assert json.loads(log.getvalue()) == json.loads((HERE / "EXTERNAL.json").read_bytes())
    results = {}
    for domain in LINEUPS:
        pool = [c for c in archived["cards"].values() if c["domain"] == domain]
        results[domain] = compare(domain, pool, archived["tables"][domain], archived["league"])
    print(json.dumps(results, indent=2, sort_keys=True))


if __name__ == "__main__":
    main()
