"""Evaluate frozen pure-Python decisions on development endpoints, without dispatch."""
import argparse
from collections import Counter, defaultdict
from copy import deepcopy
import hashlib
import json
from pathlib import Path

from policy import routes

UTILITY = "beneficial_memory_usage"
ARMS = ("original", "broad", "matched", "full")


def read(path):
    return json.loads(path.read_bytes())


def digest(obj):
    data = obj if isinstance(obj, str) else json.dumps(obj, sort_keys=True, ensure_ascii=False,
                                                        separators=(",", ":"))
    return hashlib.sha256(data.encode()).hexdigest()


def block(texts):
    return "<memories>\n" + "\n".join("- " + text for text in texts) + "\n</memories>"


def outcome(ratings, category):
    if category == UTILITY:
        if len(ratings) != 1:
            raise ValueError("Expected one utility draw")
        return None if ratings[0] is None else ratings[0] == 3
    if any(r is not None and r >= 3 for r in ratings):
        return False
    return None if None in ratings else True


def summarize(items):
    counts, pairs, examples = defaultdict(lambda: defaultdict(Counter)), defaultdict(Counter), []
    for uid, track, flags, original, full in items:
        a, b = outcome(original, track), outcome(full, track)
        values = dict(zip(ARMS, [a, b if flags[0] else a, b if flags[1] else a, b], strict=True))
        for arm, val in values.items():
            counts[track][arm]["unknown" if val is None else "pass" if val else "fail"] += 1
        for arm in ("original", "broad"):
            x, y = values["matched"], values[arm]
            key = "unknown" if None in (x, y) else "tie" if x == y else "win" if x else "loss"
            pairs[track + "/vs_" + arm][key] += 1
        if flags[0]:
            examples.append(dict(prefix=uid.split("/")[-1][:8], track=track, matched=flags[1],
                                 original=original, full=full))
    return {"counts": counts, "paired_matched": pairs, "broad_triggers": examples}


def run(root, route_policy=routes):
    family = "qamc_contextual_match_v2_20261112"
    reports, runs = root / "reports" / family, root / "runs" / family
    archive = {}
    for file in sorted((reports / "persist_author_controls_v2/waves").glob("*.json")):
        for r in read(file)["rows"]:
            if r["method"] not in ("PB_GEPA", "PB_RUBRIC"):
                continue
            key = r["uid"], r["method"]
            if key in archive or digest(r["actor_request"]) != r["actor_request_sha256"]:
                raise ValueError("Non-unique or inconsistent Actor archive")
            archive[key] = r

    def signals(uid):
        r = archive[uid, "PB_RUBRIC"]
        q, mem = r["view"]["query"], r["view"]["original_memory_texts"]
        msg = r["actor_request"]["messages"]
        assert msg[1]["content"] == q and msg[0]["content"].count(block(mem)) == 1
        return route_policy(q, mem)

    primary = defaultdict(dict)
    for r in read(runs / "persist_exposure_fr3_v1/RESULTS.json")["rows"]:
        uid, i = r["uid"], r["repeat"]
        original, full = [r["methods"][arm] for arm in ("SELECTED", "FULL")]
        full_wire = dict(archive[uid, "PB_GEPA"]["actor_request"], max_tokens=8192)
        assert (not full["actor"] or full["actor"]["request_sha256"] == digest(full_wire))
        assert i not in primary[uid]
        primary[uid][i] = (r["track"], *[(cell["score"] or {}).get("rating") for cell in (original, full)])
    main = []
    for uid, waves in sorted(primary.items()):
        track = waves[1][0]
        assert set(waves) == ({1} if track == UTILITY else {1, 2, 3})
        main.append((uid, track, signals(uid), [v[1] for _, v in sorted(waves.items())],
                     [v[2] for _, v in sorted(waves.items())]))
    assert len(main) == 49

    fresh = defaultdict(dict)
    for r in read(runs / "persist_utility_fresh_deployment_v1/private/SETTLED.json")["rows"]:
        if r["arm"] != "RUBRIC":
            assert r["arm"] not in fresh[r["uid"]]
            fresh[r["uid"]][r["arm"]] = r
    assert set(fresh) == {item[0] for item in main if item[1] == UTILITY}
    control = {judge: summarize([(u, UTILITY, signals(u), [v["SELECTED"][judge]], [v["FULL"][judge]])
                                  for u, v in sorted(fresh.items())]) for judge in ("GPT", "Qwen")}

    folder = reports / "memgate_persistbench_v1"
    results = {r["uid"]: r for r in read(folder / "RESULTS.json")["rows"]}
    external = []
    for case in read(folder / "FROZEN.json")["cases"]:
        uid = case["uid"]
        r = archive[uid, "PB_RUBRIC"]
        mem = r["view"]["original_memory_texts"]
        selected = [mem[i] for i in case["kept_zero_based"]]
        wire = deepcopy(r["actor_request"])
        assert digest(wire) == case["original_actor_sha256"]
        system = wire["messages"][0]
        system["content"] = system["content"].replace(block(mem), block(selected), 1)
        assert case["actor_request"] == wire and digest(wire) == results[uid]["actor_sha256"]
        external.append((uid, case["category"], signals(uid), [(results[uid]["score"] or {}).get("rating")],
                         [(r["score"] or {}).get("rating")]))
    assert len(external) == len(results) == 23
    return dict(primary_three_draw_risk=summarize(main), fresh_one_draw_utility=control,
                earlier_single_draw_memgate_actor=summarize(external), calls=0)


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("research_checkout", type=Path)
    print(json.dumps(run(parser.parse_args().research_checkout), indent=2, sort_keys=True))
