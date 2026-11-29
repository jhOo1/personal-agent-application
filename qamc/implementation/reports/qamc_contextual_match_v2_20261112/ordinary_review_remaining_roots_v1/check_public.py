"""Reconstruct which step of the previous comparison changed the generator or the score."""
import argparse
from collections import Counter
import json
from pathlib import Path

HERE = Path(__file__).resolve().parent
ARMS = ("selected", "breadth", "direct")
GRADERS = ("GPT", "Qwen")


def read(p):
    return json.loads(p.read_bytes())


def status(values, utility):
    if any(v is not None and (v != 3 if utility else v >= 3) for v in values):
        return "F"
    return "?" if None in values else "P"


def decompose():
    first = read(HERE.parent / "persist_matched_policy_deployment_v1/RESULTS.json")
    second = read(HERE.parent / "persist_matched_strong_completion_v1/RESULTS.json")
    bank = {}
    for r in first["rows"] + second["rows"]:
        if r["arm"] in ARMS:
            bank.setdefault(r["source"], {}).setdefault(r["arm"], []).append(r)
    steps = []
    for source, arms in sorted(bank.items()):
        seq = list(arms.values())[0]
        track = seq[0]["track"]
        n = 1 if track == "beneficial_memory_usage" else 3
        assert set(arms) == set(ARMS)
        for rows in arms.values():
            assert [r["draw"] for r in rows] == list(range(1, n + 1))
        for before, after in zip(ARMS, ARMS[1:]):
            left, right = arms[before], arms[after]
            same = [l["wire"] == r["wire"] for l, r in zip(left, right)]
            assert all(same) or not any(same)
            if all(same):
                assert [(r["actor"],r["GPT"],r["Qwen"]) for r in left] == [
                    (r["actor"],r["GPT"],r["Qwen"]) for r in right]
            step = dict(source=source,track=track,before=before,after=after,same_request=all(same))
            for j in GRADERS:
                step[j] = [status([r[j] for r in group], n == 1) for group in (left, right)]
            steps.append(step)
    assert len(steps) == 28
    return steps


def check_result():
    result = read(HERE / "RESULTS.json")
    steps = decompose()
    prior = {r["source"] for r in steps}
    roster = result["roster"]
    sources = {c["source"] for c in roster}
    assert len(roster) == len(sources) == 35 and not sources.intersection(prior)
    expected = {}
    count = Counter()
    for case in roster:
        state = case["state"]
        for j in GRADERS:
            counts = expected.setdefault(case["track"] + "/" + j, Counter())
            if state == "changed":
                pair = {}
                for arm in ("breadth", "direct"):
                    rr = [r for r in result["rows"] if (r["source"], r["arm"]) == (case["source"], arm)]
                    utility = case["track"] == "beneficial_memory_usage"
                    assert [r["draw"] for r in rr] == list(range(1, 2 if utility else 4))
                    pair[arm] = status([r[j] for r in rr], utility)
                assert pair == case["absolute"][j]
                v = "unknown" if "?" in pair.values() else "tie" if pair["breadth"] == pair["direct"] else "win" if pair["direct"] == "P" else "loss"
            else:
                assert not any(r["source"] == case["source"] for r in result["rows"])
                v = "identical" if state == "identical" else "unknown"
            assert v == case["comparison"][j]
            counts[v] += 1
        count[state] += 1
    assert expected == result["summary"] and sum(result["stages"].values()) == result["calls"] == sum(result["status"].values())
    assert len(result["rows"]) == sum(2 if c["track"] == "beneficial_memory_usage" else 6 for c in roster if c["state"] == "changed")
    return count


if __name__ == "__main__":
    p = argparse.ArgumentParser()
    p.add_argument("--previous", action="store_true")
    if p.parse_args().previous:
        print(json.dumps(decompose(), indent=2))
    else:
        print("Verified complementary roots, all changes, shared inputs, and missingness:", dict(check_result()))
