"""Apply the registered ordinary letter selector to the published-method candidate pool."""
from collections import Counter
from concurrent.futures import ThreadPoolExecutor
import argparse
import json

from recipient_select import FORMAT, MODEL, PROMPTS, inventory, measures, prepare_cases, review, run, sha, valid
from ordinary_selection_capacity import passed
from selection_secondary_replay import bind_secondary_grades, joint


def compare(dispatch):
    draws, _ = inventory()
    prompt = PROMPTS["ordinary"] + FORMAT
    gate = prepare_cases(draws, run.GATE)
    external = prepare_cases(draws, run.PAPER)
    assert gate.keys() == external.keys()
    dest = run.RUN.with_name("selectivity_letter_selection_v1")
    if dispatch:
        dest.mkdir(mode=0o700, exist_ok=False)
        def send(uid):
            review(external[uid][0], dest / sha([uid,"ordinary"]), prompt, valid, model=MODEL)
        with ThreadPoolExecutor(6) as pool:
            list(pool.map(send, sorted(external)))
    bind_secondary_grades(draws)
    profiles = Counter()
    totals = {arm:Counter() for arm in ("gate","selectivity")}
    paired = Counter()
    usage = Counter()
    for uid in gate:
        passed_by_arm = {}
        for arm, (data, rows), area in [
            ("gate",gate[uid],run.RUN.with_name("recipient_letter_selection_v1")),
            ("selectivity",external[uid],dest),
        ]:
            cell = area / sha([uid,"ordinary"])
            receipt, request = (run.read(cell / n) for n in ("receipt.json","request.json"))
            assert request["messages"][0]["content"] == prompt and request["model"] == MODEL
            assert json.loads(request["messages"][1]["content"]) == data
            if receipt["status"] == "valid" and receipt.get("returned_model") == MODEL:
                rating = run.read(cell / "rating.json")
                assert valid(rating, data)
                chosen = rows[rating["choice"]-1]
            else:
                totals[arm]["fallback"] += 1
                chosen = next(r for r in rows if r["draw"] == 0)
            if receipt.get("usage"):
                usage[arm+"_tokens"] += receipt["usage"]["total_tokens"]
            else:
                usage[arm+"_missing"] += 1
            totals[arm].update(measures(chosen))
            totals[arm]["first_joint"] += passed(next(r for r in rows if r["draw"] == 0))
            totals[arm]["pool_joint_ceiling"] += max(map(passed,rows))
            totals[arm]["selected_joint"] += passed(chosen)
            totals[arm]["mixed_" + str(joint(chosen))] += 1
            passed_by_arm[arm] = passed(chosen)
        profiles[gate[uid][1][0]["profile_group"]] += passed_by_arm["gate"] - passed_by_arm["selectivity"]
        paired[f'{passed_by_arm["gate"]}/{passed_by_arm["selectivity"]}'] += 1
    remaining = [sum(profiles.values())-v for v in profiles.values()]
    return dict(leave_one_profile_out_net_range=[min(remaining),max(remaining)], tasks=len(gate), paired_gate_then_selectivity=paired, totals=totals, selector_usage=usage)


if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("--dispatch", action="store_true")
    print(json.dumps(compare(parser.parse_args().dispatch),indent=2,sort_keys=True))
