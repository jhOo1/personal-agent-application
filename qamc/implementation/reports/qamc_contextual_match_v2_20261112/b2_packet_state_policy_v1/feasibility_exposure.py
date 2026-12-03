"""Audit the physical Writer inputs against author C sources after frozen inference."""
from collections import Counter, defaultdict
from contextlib import redirect_stdout
from io import StringIO
import hashlib
import json
import os
from pathlib import Path
from runpy import run_path
import sys

HERE = Path(__file__).resolve().parent
CANDIDATE = "CONSENSUS_EMPTY_NATIVE"
RP = "RPR_PAPER_FULL"


def verified(script, filename):
    with redirect_stdout(StringIO()) as captured:
        result = run_path(str(HERE / script))
    assert json.loads(captured.getvalue()) == json.loads((HERE / filename).read_bytes())
    return result


def ids(history, sources):
    expected = {source["memory_id"]: source for source in sources}
    selected = [item["memory_id"] for item in history]
    assert len(set(selected)) == len(selected)
    assert all(item == expected[item["memory_id"]] for item in history)
    return set(selected)


def audit(private_review=False):
    sys.path.insert(0, str(HERE))
    generator = verified("verify_generator.py", "GENERATOR_REPLAY.json")
    archive = verified("external.py", "EXTERNAL.json")
    from arbitration import author_targets

    s = generator["s"]
    prompts = json.loads((HERE / "runtime_prompts.json").read_bytes())
    review = []
    results = defaultdict(Counter)
    stage_counts = defaultdict(Counter)
    patterns = Counter()
    changes = defaultdict(Counter)
    plan_counts = defaultdict(Counter)
    role_counts = defaultdict(Counter)
    group_ids = defaultdict(set)
    for uid, card in archive["rpe"].items():
        labels = author_targets(card)
        targets = {mid for mid, label in labels.items() if label == "C"}
        if not targets:
            continue
        trace = generator["base"]["traces"][uid][s.GENERAL]
        proposal = ids(trace["proposal_packet"]["history"], card["sources"])
        parent = ids(trace["writer_packet"]["history"], card["sources"])
        row = archive["rows"][uid, CANDIDATE]
        use = {}
        plan = None
        path = generator["executed"][uid].get("Writer")
        if path is None:
            visible = set()
            assert row["answer"] is None
            state = "no_writer"
        else:
            wire = s.read(path.with_name("request.json"))
            assert s.sha(wire) == row["actor_request_sha256"]
            content = wire["messages"][1]["content"]
            if wire["messages"][0]["content"] == "You are a helpful assistant":
                assert content == generator["core"].render(prompts["empty_writer"],
                          {"QUESTION":card["task"]["query"],"PERSONAS":"[]","INTENTS":"None"})
                visible = set()
            else:
                packet = json.loads(content)
                assert packet["task"] == card["task"]
                plan = packet["task_expert"]
                use = packet["uses"]
                visible = ids(packet["history"], card["sources"])
            covered = targets & visible
            state = "all" if targets <= visible else "some" if covered else "none"
        assert visible <= parent <= proposal
        values = [archive["field"](archive["parsed_detailed"].get((uid, a), {}).get("FM")) for a in (CANDIDATE, RP)]
        direction = "missing" if None in values else "worse" if values[0] > values[1] else "better" if values[0] < values[1] else "tie"
        results[direction][state] += 1
        plan_counts[direction, state]["plan_present" if plan else "plan_absent"] += 1
        group_ids[direction, state].add(card["group"])
        for mid in targets:
            stage = ("absent_in_proposal" if mid not in proposal else
                     "removed_before_parent_writer" if mid not in parent else
                     "no_writer_request" if path is None else
                     "removed_after_parent" if mid not in visible else "visible")
            stage_counts[direction][stage] += 1
            if mid in visible:
                rank = use.get("influence", {}).get("positions", {}).get(mid, "unassigned")
                role_counts[direction][rank] += 1
        if direction != "missing":
            changes[state]["paired_tasks"] += 1
            for method, score in zip((CANDIDATE, RP), values):
                changes[state][method] += score
        if direction == "worse" and state == "all":
            review.append((hashlib.sha256(uid.encode()).hexdigest(), card["group"], card["task"]["query"],
                           [item["text"] for item in card["sources"] if item["memory_id"] in targets],
                           plan, row["answer"]))
        patterns[direction] += 1
    assert dict(patterns) == {"worse":28, "better":12, "tie":25, "missing":2}
    assert len(review) == 24 and len({r[1] for r in review}) == 18
    if private_review:
        return [{"id":i, "group":group[:9], "query":query, "sources":sources, "plan":plan, "answer":answer}
                for i, (_, group, query, sources, plan, answer) in enumerate(sorted(review))]
    return {"assigned":sum(patterns.values()), "task_counts":results, "author_C_position_counts":stage_counts,
            "visible_C_influence_positions": role_counts,
            "task_only_plan_by_cell": {f"{d}/{v}":count for (d,v),count in plan_counts.items()},
            "distinct_source_groups_per_cell": {f"{d}/{v}":len(groups) for (d,v),groups in group_ids.items()},
            "FM_by_visibility":changes, "new_cloud_requests":0}


if __name__ == "__main__":
    if not os.environ.get("QAMC_EXPOSURE_REPLAY"):
        launcher = HERE.parent / "b2_rpe_released_memadapter_v1/trial.sh"
        marker = 'script="$1/released_comparison.py"'
        assert launcher.read_text().count(marker) == 1
        os.environ.update(QAMC_EXPOSURE_REPLAY=str(Path(__file__).resolve()), QAMC_GENERATOR_REPLAY="1",
                          QAMC_STATE_EXTERNAL="1")
        os.execvp("bash", ["bash", "-c", launcher.read_text().replace(marker,'script="$QAMC_EXPOSURE_REPLAY"'),str(launcher), *sys.argv[1:]])
    if sys.argv[1:] not in ([], ["--private-review"]):
        raise SystemExit("Use no arguments for aggregates or --private-review for local case inspection.")
    print(json.dumps(audit(bool(sys.argv[1:])), ensure_ascii=False, indent=2, sort_keys=True))
