"""Score precommitted routes from matched development endpoints."""
from collections import Counter, defaultdict
from contextlib import redirect_stdout
from io import StringIO
import json

from check_fixed_gate import main
from deployment_cost import measure
from named_reference import named_reference
from replay import ROOT, read
from serve_correspondence import correspondence
from serve_scheduled import generate


def summarize():
    cards = read(ROOT / "b2_direct_packet_v1/private/FROZEN.json")["cards"]
    switched = set()
    eligible = set()
    coverage = defaultdict(Counter)
    for uid, c in cards.items():
        counts = coverage[c["domain"]]
        counts["assigned"] += 1
        query = c["task"]["query"]
        if not correspondence(query):
            eligible.add(uid)
            if named_reference(query, c["sources"]):
                switched.add(uid)
                counts["changed"] += 1
    upstream = {}
    from serve_named_reference import generate as candidate
    from replay import HERE
    previous, proposed = {}, {}
    measure(generate, terminal=previous, upstream=upstream)
    execution = measure(candidate, terminal=proposed)
    gates = {r["uid"]: r for r in read(HERE.parent/"paper_baseline_validation_156_v1/RESULT_ROWS.json")
             if r["method"] == "GEPA_SELECTED_BOUNDS"}
    for uid in cards:
        if uid in switched:
            assert proposed[uid] == ("Actor", gates[uid]["actor_request_sha256"])
        else:
            assert proposed[uid] == previous[uid]
    calls = Counter(uid for uid, stage in upstream)
    paired = set()
    outcomes = defaultdict(Counter)
    eligible_diff = []
    switched_count = 0

    def observe(uid, category, passed, gate):
        nonlocal switched_count
        paired.add(uid)
        if uid in eligible:
            eligible_diff.append(gate - passed)
        changed = uid in switched
        switched_count += changed
        chosen = gate if changed else passed
        for key in (category, "all"):
            outcomes[key].update(tasks=1, changes=int(changed), anchor=passed, candidate=chosen,
                                 improved=int(chosen>passed), lost=int(chosen<passed),
                                 anchor_calls=calls[uid]+1, candidate_calls=2 if changed else calls[uid]+1)

    with redirect_stdout(StringIO()):
        main(persist_observer=observe)
    total = outcomes["all"]
    return dict(verified_terminal_requests=len(proposed), candidate_calls_all_assigned=execution["total_calls"], coverage=coverage, paired=outcomes, missing_persist=[
        dict(switched=u in switched, category=c["stratum"]) for u,c in cards.items()
        if c["domain"]=="PersistBench" and u not in paired],
        uniform_reference=dict(eligible=len(eligible_diff), switches=switched_count,
            expected_passes=total["anchor"]+switched_count*sum(eligible_diff)/len(eligible_diff)))


if __name__ == "__main__":
    print(json.dumps(summarize(), indent=2, sort_keys=True))
