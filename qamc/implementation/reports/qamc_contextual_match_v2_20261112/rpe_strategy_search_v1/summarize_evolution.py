"""Compare first-generation prompts on common answers and independent behavior worksheets."""
from collections import Counter
import json
from pathlib import Path

from summarize_pilot import TRACKS, match
from summarize_seed_behavior import summarize


HERE = Path(__file__).resolve().parent
RUN = HERE.parents[2]/"runs"/HERE.parent.name/HERE.name
SLOTS = ("construction","substitution","shared_basis")


def read(path):
    return json.loads(path.read_bytes())


def reflect_pairs(rows):
    keyed = {(r["uid"],r["strategy"]):r for r in rows}
    if len(keyed)!=len(rows):
        raise ValueError("Duplicate method and task")
    uids = sorted({u for u,_ in keyed})
    result = {}
    for slot in SLOTS:
        pairs = {}
        for track in TRACKS:
            with_match = []
            for uid in uids:
                a,b = (keyed[uid,f"{arm}/{slot}"] for arm in ("SCORE_ONLY","REFLECTIVE"))
                if a["positions"]!=b["positions"] or not a["history_open"] or not b["history_open"]:
                    raise ValueError("Candidate comparison is not aligned")
                n = a["positions"]
                s,r = match(a["scores"],n,track),match(b["scores"],n,track)
                if s is not None and r is not None:
                    with_match.append((n,s,r))
            pairs[track] = dict(common=len(with_match),positions=sum(n for n,_,_ in with_match),
                                score_only=sum(s for _,s,_ in with_match),reflection=sum(r for _,_,r in with_match),
                                wins=sum(r>s for _,s,r in with_match), losses=sum(r<s for _,s,r in with_match),
                                exact_score_only=sum(s==n for n,s,_ in with_match),
                                exact_reflection=sum(r==n for n,_,r in with_match))
        result[slot] = pairs
    return result


def replay():
    terminal = read(HERE/"OPTIMIZER_RESULTS.json")
    alloc = read(HERE/"OPTIMIZER_PROPOSALS.json")
    observation = read(HERE/"OPTIMIZER_BEHAVIOR.json")
    initial_behavior = read(HERE/"TRAINING_BEHAVIOR.json")
    selection = read(RUN/"SourceGroupScreen/private/CANDIDATE.json")
    if (terminal["actors_unresolved"] or any(v["status"] in ("UNISSUED","PENDING_DELIVERY_UNKNOWN")
          for r in terminal["rows"] for v in r["scores"].values())
            or terminal["plan_sha256"]!=alloc["plan_sha256"]):
        raise ValueError("Evolution did not settle on the frozen plan")
    baseline = [r for r in initial_behavior["rows"] if r["strategy"]=="FIGURE17"]
    if {r["task_sha256"] for r in baseline}!={r["task_sha256"] for r in observation["rows"]}:
        raise ValueError("Behavior source roster differs")
    compared = summarize(dict(observation,rows=baseline+observation["rows"],
                              strategies=["FIGURE17",*observation["strategies"]]))
    accounting = dict(proposal_requests=alloc["physical"], generation_and_score_requests=terminal["physical"],
                      behavioral_requests=observation["physical"], known_tokens=alloc["known_tokens"]+
                      terminal["known_tokens"]+observation["known_tokens"],
                      usage_unknown=terminal["unknown_usage"]+observation["unknown_usage"],
                      retries=terminal["retries"])
    accounting["total_requests"] = sum(v for k,v in accounting.items() if k.endswith("_requests"))
    return dict(
        plan_sha256=terminal["plan_sha256"], accounting=accounting,
        estimated_scores=terminal["versus_figure17"], same_slot_pairs=reflect_pairs(terminal["rows"]),
        paired_behavior=compared["comparisons"], observation_status=Counter(r["status"] for r in observation["rows"]),
        selection={m:{f:r[f] for f in ("delta","positive_groups","adverse_groups")} for m,r in
                   selection["comparisons"].items()}, selected_for_promotion=selection["name"],
        isolated_promotion_outcomes_used=False,
    )


if __name__=="__main__":
    print(json.dumps(replay(),sort_keys=True,indent=2))
