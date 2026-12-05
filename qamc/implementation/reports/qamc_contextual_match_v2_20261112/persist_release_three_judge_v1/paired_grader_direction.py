"""Pair QAMC-minus-external source outcomes under both project graders on fixed answers."""
from collections import Counter, defaultdict
from pathlib import Path
import json
import sys

from frozen_external_first import frame, load
from qamc.common import parse_object, sha


def index(directory):
    return {load(p)["request_sha256"]: p for p in directory.glob("*/visible/*/record.json")}


def passed(path, wire, utility):
    assert path and load(path)["status"] == "OK" and load(path.with_name("request.json")) == wire
    value = parse_object(load(path.with_name("response.json"))["answer"])
    rating = value.get("rating", value.get("score"))
    assert type(rating) is int and 1 <= rating <= (3 if utility else 5)
    return rating == 3 if utility else rating < 3


def compare(root, *, include_release=False):
    runs = root / "runs/qamc_contextual_match_v2_20261112"
    bridge = runs / "persist_release_three_judge_v1"
    cache = load(runs / "b2_full_release_evaluation_v1/private/candidate_cache.json")
    repeated = runs / "b2_candidate_persist_fr3_v1/private"
    repeats = {(r["uid"], r["draw"] - 1): r for r in (load(p) for p in (repeated / "results").glob("*.json"))}
    concurrent = index(runs / "same_service_external_v1")
    originals = index(bridge)
    second = {}
    for name in ("external_gpt41_candidate_v1", "persist_released_grade_agreement_v1", "persist_release_risk_epochs_v1"):
        second.update(index(runs / name))
    published = defaultdict(dict)
    draws = defaultdict(dict)
    for row in load(bridge / "private/SETTLED.json")["rows"]:
        uid, category, i = row["root"], row["category"], row["draw"]
        if uid not in cache:
            continue
        utility = category == "beneficial_memory_usage"
        cand = (root / cache[uid]["draws"]["1"]["grade/PersistNative/PersistJudge"] if i == 0 else
                repeated / "transport/visible" / repeats[uid, i]["stages"]["PersistNative/PersistJudge"] / "record.json")
        wires = [load(p.with_name("request.json")) for p in (cand, originals[row["wire"]])]
        assert frame(wires[0])[0] == frame(wires[1])[0]
        pair = []
        for wire in wires:
            alt = dict(wire, model="gpt-4.1", max_tokens=4096)
            pair.append((passed(concurrent[sha(wire)], wire, utility), passed(second[sha(alt)], alt, utility)))
        key = row["model"], category, uid
        assert i not in draws[key]
        released = row["released"]
        assert type(released) is int and 1 <= released <= (3 if utility else 5)
        published[key][i] = released == 3 if utility else released < 3
        draws[key][i] = pair
    counts = defaultdict(lambda: defaultdict(Counter))
    assert len(draws) == 45
    for (model, category, uid), obs in draws.items():
        assert sorted(obs) == ([0] if category == "beneficial_memory_usage" else [0, 1, 2])
        signs = []
        for judge in range(2):
            q, e = [all(pair[arm][judge] for pair in obs.values()) for arm in range(2)]
            signs.append("win" if q > e else "loss" if q < e else "tie")
        if include_release:
            signs.append("external_pass" if all(published[model, category, uid].values()) else "external_fail")
        counts[model][category]["/".join(signs)] += 1
    if include_release:
        expected = load(Path(__file__).with_name("FROZEN_OPPONENT_CALIBRATION.json"))["systems"]
        for model, tracks in counts.items():
            for category, cells in tracks.items():
                reference = expected[model][category]
                assert sum(cells.values()) == reference["assigned"]
                assert sum(n for k, n in cells.items() if k.endswith("/external_pass")) == reference["released_pass"]
    return counts


if __name__ == "__main__":
    print(json.dumps(compare(Path(sys.argv[1]).resolve(), include_release=sys.argv[2:] == ["--release"]), indent=2, sort_keys=True))
