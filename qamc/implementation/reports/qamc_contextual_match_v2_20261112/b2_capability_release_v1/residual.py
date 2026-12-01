"""Attribute archived B2 opponent gaps to the compiler states eligible for an intervention."""
from collections import defaultdict
import json

from combined import measured_rows, previous
from compiler import candidates
from offline import development_inputs
from trial_release import PRIVATE, READ, TRACKS


def aggregate(cohort):
    valid = [(c, left, right) for c,left,right in cohort if left and right]
    deltas = [right["primary"] - left["primary"] for _,left,right in valid]
    secondary = {}
    for key in ("OPB","UPB","FM","MR","MR_denominator","completeness","nonbold"):
        covered = [(a[key],b[key]) for _,a,b in valid if key in a and key in b]
        if covered:
            secondary[key] = {"pairs":len(covered),"b2":sum(a for a,b in covered),
                              "specialist":sum(b for a,b in covered)}
    return {"secondary":secondary, "assigned":len(cohort), "paired":len(valid), "source_groups":len({c["group"] for c,_,_ in valid}),
            "positions":sum(left["positions"] for _,left,_ in valid),
            "b2":sum(left["primary"] for _,left,_ in valid),
            "specialist":sum(right["primary"] for _,_,right in valid),
            "net_specialist_minus_b2":sum(deltas),
            "hindsight_positive_specialist_advantage":sum(max(0,d) for d in deltas),
            "hindsight_positive_b2_advantage":sum(max(0,-d) for d in deltas)}


def main():
    trial = READ(PRIVATE/"TRIAL_FROZEN.json")
    states = {}
    for u, old, wire, packet, sources, ranks, _ in development_inputs():
        influence = packet["uses"].get("influence",{})
        if candidates(packet["task"],sources,packet,ranks):
            state = "eligible_enrolled" if u in trial["cards"] else "eligible_other"
        elif influence.get("hard_gate_open") is False:
            state = "closed_no_candidates"
        elif influence.get("hard_gate_open") is True:
            state = "open"
        else:
            state = "no_influence_decision_in_packet"
        states[u] = state
    cards, rows = measured_rows()
    if set(states) != set(cards) or {u for u,x in states.items() if x=="eligible_enrolled"} != set(trial["cards"]):
        raise ValueError("Study roster or observed gate mismatch")
    report = {}
    for domain,track,ref in (("RPEval",TRACKS[0],"NATIVE"),("RPEval",TRACKS[1],"NATIVE"),
                              ("BenchPreS","AAR","STRONG_GATE"),("PersistBench","FR1","SELECTED")):
        cohort = [c for c in cards.values() if c["domain"]==domain]
        cells,refs = previous["cells_for"](domain,cohort,rows,track)
        if ref not in refs:
            raise ValueError(f"Unknown reference {ref}; expected one of {refs}")
        buckets = defaultdict(list)
        for c in cohort:
            u = c["uid"]
            pair = c,cells.get((u,"MASK")),cells.get((u,ref))
            buckets["all"].append(pair)
            buckets[states[u]].append(pair)
        report[domain+"/"+track] = {state:aggregate(entries) for state,entries in sorted(buckets.items())}
    print(json.dumps(report,indent=2,sort_keys=True))


if __name__ == "__main__":
    main()
