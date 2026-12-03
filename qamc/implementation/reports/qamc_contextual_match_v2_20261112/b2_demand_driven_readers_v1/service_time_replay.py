"""Estimate reader-stage critical paths using recorded service durations, without dispatch."""
import argparse
import json
from pathlib import Path
import math
from collections import Counter, defaultdict
from statistics import mean, median

HERE = Path(__file__).resolve().parent

ORDERS = ("IPE", "MLE")


def summarize(values):
    def distribution(seq):
        ordered = sorted(seq)
        return {"mean": round(mean(ordered), 3), "median": round(median(ordered), 3),
                "p90_nearest_rank": round(ordered[math.ceil(.9 * len(ordered))-1], 3)}
    result = {"n": len(values)}
    if not values:
        return result
    for method in values[0]:
        times = [v[method][0] for v in values]
        drain = [v[method][1] for v in values]
        change = [v[method][0] - v["wait_both"][0] for v in values]
        result[method] = {"until_decision_s": distribution(times), "all_returned_s": distribution(drain),
                          "calls": sum(v[method][2] for v in values), "delta_seconds": distribution(change),
                          "faster_tie_slower": [sum(x < 0 for x in change), sum(x == 0 for x in change),
                                                sum(x > 0 for x in change)]}
    return result


def delayed(first, delay, duration, accept):
    """First valid accepting result decides; if both reject, wait for both."""
    second = "MLE" if first == "IPE" else "IPE"
    t1 = duration[first]
    if accept[first] and t1 <= delay:
        return (t1, t1, 1)
    finish2 = min(t1, delay) + duration[second]
    drain = max(t1, finish2)
    votes = ([t1] if accept[first] else []) + ([finish2] if accept[second] else [])
    return (min(votes, default=drain), drain, 2)


def extract():
    from measure import read, readers, rows, sha
    observations = []
    unique = {}
    coverage = Counter()
    ref = read(HERE.parent/"b2_full_release_evaluation_v1/REGISTRATION.json")["service"]
    for panel, domain, digest, paths, _, _ in rows():
        coverage["deployments"] += 1
        if not any(x in paths for x in ORDERS):
            continue
        assert all(x in paths for x in ORDERS)
        coverage["both_readers_recorded"] += 1
        route = json.loads(read(paths["ExtensionRoute"].with_name("request.json"))["messages"][-1]["content"])
        task, sources = route["task"], route["history"]
        assert sha([task, sources]) == digest
        evidence = readers.core.public(task, sources)
        duration, accept = {}, {}
        for name in ORDERS:
            record = read(paths[name])
            wire = read(paths[name].with_name("request.json"))
            assert record["reference_config_sha256"] == ref
            assert sha(wire) == record["request_sha256"]
            assert wire == readers.core.text_request(readers.PROMPTS[name], evidence.payload())
            if record["status"] != "OK":
                continue
            raw = read(paths[name].with_name("response.json"))["answer"]
            try:
                rank = readers.core.rankings(evidence, readers.core.parse_object(raw))
            except (ValueError, KeyError, AttributeError, TypeError):
                continue
            accept[name] = any(x.startswith("C") for x in rank.values())
            t = record.get("elapsed_seconds")
            if isinstance(t, (int, float)) and math.isfinite(t) and t > 0:
                duration[name] = t
        if len(accept) < 2:
            coverage["no_two_valid_rankings"] += 1
            continue
        if len(duration) < 2:
            coverage["missing_service_time"] += 1
            continue
        key = tuple(paths[name].resolve() for name in ORDERS)
        pair = unique.setdefault(key, len(unique))
        observations.append({"pair": pair, "panel": panel, "domain": domain, "accept": accept, "duration": duration})
    assert coverage["deployments"] == 334
    assert coverage["both_readers_recorded"] == len(observations) + coverage["no_two_valid_rankings"] + coverage["missing_service_time"]
    return {"coverage": coverage, "observations": observations}


def evaluate(archive):
    values = defaultdict(list)
    unique = {}
    coverage = Counter(archive["coverage"])
    for record in archive["observations"]:
        panel, domain = record["panel"], record["domain"]
        duration, accept = record["duration"], record["accept"]
        assert set(duration) == set(accept) == set(ORDERS)
        assert all(math.isfinite(t) and t > 0 for t in duration.values())
        assert all(type(v) is bool for v in accept.values())
        parallel = max(duration.values())
        times = {"wait_both": (parallel, parallel, 2),
                 "parallel_early": delayed("IPE", 0, duration, accept),
                 "IPE_first": delayed("IPE", math.inf, duration, accept),
                 "MLE_first": delayed("MLE", math.inf, duration, accept)}
        for delay in (15, 30, 60):
            times["IPE_delay_" + str(delay)] = delayed("IPE", delay, duration, accept)
        assert times["parallel_early"][0] <= min(times["IPE_first"][0], times["MLE_first"][0])
        key = record["pair"]
        assert key not in unique or unique[key] == times
        unique[key] = times
        for bucket in ("all_valid", f"{panel}/{domain}",
                       "IPE_accepts" if accept["IPE"] else "IPE_needs_MLE"):
            values[bucket].append(times)
    coverage["unique_valid_physical_pairs"] = len(unique)
    values["unique_physical_pairs"] = list(unique.values())
    n = len(values["all_valid"])
    assert coverage["deployments"] == 334 and coverage["both_readers_recorded"] == n + coverage["no_two_valid_rankings"] + coverage["missing_service_time"]
    return {"coverage": coverage, "new_requests": 0, "groups": {k:summarize(v) for k,v in sorted(values.items())}}


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--extract", action="store_true", help="Read original development receipts")
    args = parser.parse_args()
    if args.extract:
        print(json.dumps(extract(), sort_keys=True))
    else:
        manifest = json.loads((HERE / "SERVICE_TIME_PAIRS.json").read_text())
        print(json.dumps(evaluate(manifest), sort_keys=True, indent=2))
