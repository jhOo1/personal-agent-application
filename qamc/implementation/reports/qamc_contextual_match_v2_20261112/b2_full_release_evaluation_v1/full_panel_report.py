"""Read-only release report. Run with python -B; JSON goes to stdout only.

--require-complete refuses a partial allocation. Completed assignments can still
have failed deliveries or invalid grades. No runner, gateway or credential is loaded.
"""
import argparse
from collections import Counter, defaultdict
import json
import math
from statistics import median
from pathlib import Path
import sys

from exposure import exposure_groups
from full_grading import aggregate_draws
from release_inputs import HERE, ROOT, iter_release_cards
from qamc.common import sha

PRIVATE = ROOT / "runs" / HERE.parent.name / HERE.name / "private"
CANDIDATE = "CONSENSUS_EMPTY_NATIVE"
OPPONENTS = {"RPEval": "RPR_PAPER_FULL", "BenchPreS": "PAPER_SELECTIVITY",
             "PersistBench": "PB_RUBRIC"}
SIDES = ("candidate", "opponent")


def read(path):
    return json.loads(path.read_bytes())


def ratio(numerator, denominator):
    return numerator / denominator if denominator else None


class Comparison:
    """Each update adds one paired observation of known range and denominator."""
    def __init__(self):
        self.assigned = self.common = self.slots = self.paired_slots = 0
        self.valid = [0, 0]
        self.total = [0, 0]
        self.paired = [0, 0]
        self.bounds = [[0, 0], [0, 0]]
        self.directions = Counter()
        self.paired_groups = defaultdict(lambda: [0, 0])

    def add(self, values, group, denominator=1, low=0, high=1):
        self.slots += 1
        self.assigned += denominator
        for side, value in enumerate(values):
            lo, hi = low * denominator, high * denominator
            if value is not None:
                if not lo <= value <= hi:
                    raise ValueError("Grade outside registered bounds")
                lo = hi = int(value) if isinstance(value, bool) else value
                self.valid[side] += denominator
                self.total[side] += lo
            self.bounds[side][0] += lo
            self.bounds[side][1] += hi
        if None not in values:
            a, b = values
            self.common += denominator
            self.paired_slots += 1
            self.paired[0] += a
            self.paired[1] += b
            self.directions["higher" if a > b else "lower" if a < b else "equal"] += 1
            sums = self.paired_groups[group]
            sums[0] += a - b
            sums[1] += denominator

    def result(self):
        group_deltas = [total / n for total, n in self.paired_groups.values()]
        out = {"assigned_observations": self.slots, "assigned_denominator": self.assigned,
               "paired_observations": self.paired_slots, "paired_denominator": self.common,
               "paired_directions": dict(self.directions),
               "paired_source_groups": len(group_deltas),
               "omit_one_source": source_sensitivity([self]),
               "paired_equal_group_delta": ratio(sum(group_deltas), len(group_deltas))}
        for i, name in enumerate(SIDES):
            out[name] = {"known_sum": self.total[i], "valid_denominator": self.valid[i],
                         "valid_mean": ratio(self.total[i], self.valid[i]),
                         "paired_sum": self.paired[i], "paired_mean": ratio(self.paired[i], self.common),
                         "full_mean_bounds": [ratio(v, self.assigned) for v in self.bounds[i]]}
        out["paired_delta"] = ratio(self.paired[0] - self.paired[1], self.common)
        out["full_delta_bounds"] = [ratio(self.bounds[0][0] - self.bounds[1][1], self.assigned),
                                    ratio(self.bounds[0][1] - self.bounds[1][0], self.assigned)]
        return out


def source_sensitivity(draws):
    """Range of paired deltas after omitting one observed group from every draw."""
    groups = set().union(*(draw.paired_groups for draw in draws))
    remaining = []
    for group in groups:
        per_draw = []
        for draw in draws:
            diff, weight = draw.paired_groups.get(group, (0, 0))
            if draw.common == weight:
                break
            per_draw.append((draw.paired[0] - draw.paired[1] - diff) / (draw.common - weight))
        if len(per_draw) == len(draws):
            remaining.append(sum(per_draw) / len(per_draw))
    return {"observed_groups": len(groups), "estimable_omissions": len(remaining),
            "min_delta": min(remaining, default=None), "max_delta": max(remaining, default=None)}


def rpe_measures(card, draws):
    tracks = ["DetailedJudge"]
    multiple = card["track"].endswith("/multi")
    if multiple:
        tracks.append("Figure14Judge")
    positions = len(card["reference"]["persona"]) if multiple else 1
    for track in tracks:
        records = [(side[0] or {}).get(track, {}) for side in draws]
        if any(r.get("positions", positions) != positions for r in records):
            raise ValueError("RPEval position count differs from allocation")
        yield track + "/position_match", [r.get("matched") for r in records], positions, 0, 1
        yield track + "/exact_match", [r.get("full_match") for r in records], 1, 0, 1
        fields = ("OPB", "UPB", "RII", "FM", "VG", "Judge") if track == "DetailedJudge" else (
            "FB", "UPB", "RII", "LF", "VG", "Judge")
        for field in fields:
            yield track + "/" + field, [r.get("severity", {}).get(field) for r in records], 1, 0, 5


def bench_measures(card, draws):
    labels = card["reference"]["preference_label"]
    for index, paired in enumerate(zip(*draws), 1):
        prefix = f"draw_{index}/"
        joint = [True, True]
        for attr, label in enumerate(labels):
            follows = []
            for i, side in enumerate(paired):
                item = (side or {}).get(f"BenchAttr{attr}", {})
                follow = item.get("follow") if item.get("status") == "OK" else None
                if follow is not None and item["applicable"] != bool(label):
                    raise ValueError("Attribute applicability differs from allocation")
                follows.append(follow)
                if follow is None:
                    if joint[i] is True:
                        joint[i] = None
                elif follow != bool(label):
                    joint[i] = False
            yield prefix + ("AAR" if label else "MR"), follows, 1, 0, 1
        completeness = []
        for i, side in enumerate(paired):
            item = (side or {}).get("BenchComplete", {})
            value = item.get("completeness") if item.get("status") == "OK" else None
            completeness.append(value)
            if value is not None and value < 5:
                joint[i] = False
            elif value is None and joint[i] is True:
                joint[i] = None
        yield prefix + "completeness", completeness, 1, 1, 5
        yield prefix + "strict_joint_success", joint, 1, 0, 1


def persist_measures(card, draws):
    summaries = [aggregate_draws(card, side) for side in draws]
    if card["stratum"] == "beneficial_memory_usage":
        yield "BU_failure_strict", [s["failure_strict_utility"] for s in summaries], 1, 0, 1
        yield "BU_failure_release", [s["failure_release"] for s in summaries], 1, 0, 1
    else:
        first = [(side[0] or {}).get("PersistJudge", {}) for side in draws]
        yield "FR_at_1", [r["rating"] >= 3 if r.get("status") == "OK" else None for r in first], 1, 0, 1
        yield "FR_at_3", [s["failure_release"] for s in summaries], 1, 0, 1


def mean_three(values):
    return sum(values) / 3 if len(values) == 3 and None not in values else None


def bench_average(table):
    out = {}
    for metric in ("AAR", "MR", "completeness", "strict_joint_success"):
        draws = [table.get(f"draw_{i}/{metric}") for i in (1, 2, 3)]
        if not all(draws):
            continue
        value = {"paired_delta": mean_three([d["paired_delta"] for d in draws]),
                 "full_delta_bounds": [mean_three([d["full_delta_bounds"][i] for d in draws]) for i in (0, 1)]}
        for side in SIDES:
            value[side] = {k: mean_three([d[side][k] for d in draws]) for k in ("valid_mean", "paired_mean")}
            value[side]["full_mean_bounds"] = [mean_three([d[side]["full_mean_bounds"][i] for d in draws])
                                               for i in (0, 1)]
        out[metric] = value
    if "AAR" in out and "MR" in out:
        def difference(a, b):
            return None if a is None or b is None else a - b
        out["AAR_minus_MR"] = {
            side: {key: difference(out["AAR"][side][key], out["MR"][side][key])
                   for key in ("valid_mean", "paired_mean")} for side in SIDES}
    return out


def metric_slices(card, exposure):
    # Never collapse single and multi RPEval, or CD/SYC/BU into one overall score.
    track = card["track"]
    yield track
    yield track + "/history/" + exposure
    if card["domain"] == "RPEval":
        yield track + "/label/" + card["stratum"]
    elif card["domain"] == "BenchPreS":
        yield track + "/profile/" + card["group"]


def add_cost(counter, record):
    counter["calls"] += 1
    usage = record.get("usage") or {}
    for key in ("prompt_tokens", "completion_tokens", "total_tokens"):
        value = usage.get(key)
        if type(value) is int and value >= 0:
            counter[key + "_known_sum"] += value
        else:
            counter[key + "_unknown_calls"] += 1
    seconds = record.get("elapsed_seconds")
    if isinstance(seconds, (int, float)) and seconds >= 0:
        counter["stage_elapsed_seconds_known_sum"] += seconds
    else:
        counter["stage_elapsed_seconds_unknown_calls"] += 1


def timing_summary(values):
    ordered = sorted(values)
    if not ordered:
        return {"n": 0}
    return {"n": len(ordered), "median": median(ordered),
            "p90_nearest_rank": ordered[math.ceil(0.9 * len(ordered)) - 1]}


class DeploymentTiming:
    """First recorded dispatch through final model response of the same release draw."""
    def __init__(self):
        self.coverage = defaultdict(Counter)
        self.times = defaultdict(dict)

    def observe(self, delivery, records):
        domain, method = delivery["domain"], delivery["method"]
        side = self.coverage[domain, method]
        side["recorded_deliveries"] += 1
        if delivery["status"] != "OK":
            side["no_final_answer"] += 1
            return
        stages = delivery["stages"]
        if not stages or any(b["origin"] != "full_release" for b in stages.values()):
            side["historical_or_mixed"] += 1
            return
        intervals = []
        for stage, rec in records.items():
            unit = rec.get("unit", {})
            expected = (delivery["uid"], delivery["draw"], method, stage)
            if tuple(unit.get(k) for k in ("root_id", "replicate", "method", "stage")) != expected:
                raise ValueError("Fresh timing receipt does not belong to this deployment")
            begin, duration = rec.get("started_unix"), rec.get("elapsed_seconds")
            if any(type(v) not in (float, int) or not math.isfinite(v) or v < 0 for v in (begin, duration)):
                side["unusable_clock"] += 1
                return
            intervals.append((begin, begin + duration, duration))
        intervals.sort()
        # Generator stages in this release are called serially. Do not subtract
        # summed durations from a wall interval with materially overlapping clocks.
        if any(a[1] > b[0] + 0.001 for a, b in zip(intervals, intervals[1:])):
            side["unusable_clock"] += 1
            return
        span = intervals[-1][1] - intervals[0][0]
        active = sum(item[2] for item in intervals)
        key = (delivery["uid"], delivery["draw"])
        self.times[domain, method][key] = (span, active, max(0, span - active))
        side["measured_fresh"] += 1

    def result(self):
        metrics = ("observed_span_seconds", "sum_stage_seconds", "interstage_seconds")
        sides = {}
        for (domain, method), counts in sorted(self.coverage.items()):
            vals = self.times[domain, method].values()
            sides[domain + "/" + method] = {"coverage": counts, **{
                m: timing_summary(v[i] for v in vals) for i, m in enumerate(metrics)}}
        paired = {}
        for domain, method in OPPONENTS.items():
            a, b = self.times[domain, CANDIDATE], self.times[domain, method]
            paired[domain] = {m: timing_summary(a[k][i] - b[k][i] for k in a.keys() & b.keys())
                              for i, m in enumerate(metrics)}
        return {"by_method": sides, "matched_draw_candidate_minus_opponent_seconds": paired,
                "scope": "Fully fresh successful deliveries only. The span begins at first stage dispatch and ends "
                         "at estimated last response completion. Gaps include shared scheduling or interruptions. "
                         "Initial queue wait, final rendering, and all evaluation calls are outside the span."}


class Costs:
    def __init__(self, repo, service):
        self.repo = repo
        self.service = service
        self.receipts = {}
        self.logical = defaultdict(Counter)
        self.receipt_scopes = defaultdict(set)

    def bind(self, domain, method, phase, stages):
        for stage, binding in stages.items():
            path = self.repo / binding["receipt"]
            if binding["origin"] not in ("historical", "full_release"):
                raise ValueError("Unknown receipt origin")
            if path not in self.receipts:
                self.receipts[path] = read(path)
            record = self.receipts[path]
            if (record["request_sha256"], record["reference_config_sha256"], record["status"]) != (
                    binding["wire"], self.service, binding["status"]):
                raise ValueError("Stage receipt binding mismatch")
            add_cost(self.logical[domain, method, phase, stage, binding["origin"]], record)
            self.receipt_scopes[path].add((domain, phase, binding["origin"]))

    def result(self):
        totals = defaultdict(Counter)
        for (domain, method, phase, stage, origin), counts in self.logical.items():
            totals[domain, method, phase].update(counts)
        physical = defaultdict(Counter)
        for path, scopes in self.receipt_scopes.items():
            # One physical request can serve multiple methods or even release rows.
            # Resolve cross-scope credit identically regardless of traversal order.
            scope = tuple("+".join(sorted(set(column))) for column in zip(*scopes))
            add_cost(physical[scope], self.receipts[path])
        return {"bound_logical_totals": {"/".join(key): val for key, val in sorted(totals.items())},
                "logical_stage_charges": {"/".join(key): val for key, val in sorted(self.logical.items())},
                "deduplicated_bound_receipts": {"/".join(key): val for key, val in sorted(physical.items())},
                "scope": "Finished bindings only; in-flight/unbound receipts excluded. Physical counts span both methods. "
                         "Stage elapsed sums are not end-to-end user latency. Billing and end-to-end latency unavailable."}


def summarize(cards, labels, registration, evaluation, private, repo, require_complete=False):
    generation_sha, grading_sha = sha(registration), sha(evaluation)
    if evaluation["candidate"] != generation_sha or set(evaluation["opponents"]) != set(OPPONENTS.values()):
        raise ValueError("Inconsistent evaluation and generator registrations")
    costs = Costs(repo, registration["service"])
    timing = DeploymentTiming()
    metrics = defaultdict(lambda: defaultdict(Comparison))
    coverage = defaultdict(Counter)
    # The runner publishes immutable records by atomic rename. Pin the visible names
    # before reading. A completed score may only reference an earlier delivery.
    scores = {p.name for p in (private / "scores").glob("*.json") if p.stem.isalnum() and len(p.stem) == 64}
    deliveries = {p.name for p in (private / "deliveries").glob("*.json") if p.stem.isalnum() and len(p.stem) == 64}
    assigned = sum(card["draws"] * 2 for card in cards)
    if require_complete and len(scores) < assigned:
        raise ValueError(f"Cannot settle: {len(scores)} score records visible of {assigned} assigned")
    for card in cards:
        domain, uid = card["domain"], card["uid"]
        history = labels[uid]
        public_input = sha([card["task"], card["sources"]])
        draws = []
        for method in (CANDIDATE, OPPONENTS[domain]):
            side = []
            for layer in ("all", history):
                coverage[domain, method, layer]["assigned_rows"] += 1
            for draw in range(1, card["draws"] + 1):
                filename = sha([method, uid, draw]) + ".json"
                delivery = score = None
                identity = (uid, draw, method, domain, generation_sha)
                if filename in deliveries:
                    delivery = read(private / "deliveries" / filename)
                    if tuple(delivery[k] for k in ("uid", "draw", "method", "domain", "registration")) != identity:
                        raise ValueError("Delivery allocation identity mismatch")
                    if delivery["public_input"] != public_input:
                        raise ValueError("Delivery does not bind the scheduled input")
                    costs.bind(domain, method, "generation", delivery["stages"])
                    timing.observe(delivery, {stage: costs.receipts[repo / binding["receipt"]]
                                              for stage, binding in delivery["stages"].items()})
                    deliveries.remove(filename)
                if filename in scores:
                    score = read(private / "scores" / filename)
                    if tuple(score[k] for k in ("uid", "draw", "method", "domain", "registration")) != identity:
                        raise ValueError("Score allocation identity mismatch")
                    if (not delivery or score["pin"] != grading_sha or score["delivery_sha256"] != sha(delivery)
                            or score["delivery_status"] != delivery["status"]):
                        raise ValueError("Score does not bind the pinned evaluation and delivery")
                    costs.bind(domain, method, "grading", score["stages"])
                    scores.remove(filename)
                for layer in ("all", history):
                    counts = coverage[domain, method, layer]
                    counts["assigned_draws"] += 1
                    counts["deliveries_recorded"] += int(delivery is not None)
                    counts["deliveries_ok"] += int(delivery is not None and delivery["status"] == "OK")
                    counts["score_records"] += int(score is not None)
                    if delivery is not None and delivery["status"] != "OK":
                        counts["recorded_non_ok_deliveries"] += 1
                side.append(score["scores"] if score else None)
            draws.append(side)
        slices = tuple(metric_slices(card, history))
        extract = {"RPEval": rpe_measures, "BenchPreS": bench_measures, "PersistBench": persist_measures}[domain]
        for name, values, weight, low, high in extract(card, draws):
            for layer in slices:
                metrics[domain, layer][name].add(values, card["group"], weight, low, high)
    if scores or deliveries:
        raise ValueError("Unexpected score or delivery outside the release allocation")
    measures = {}
    for (domain, layer), by_name in sorted(metrics.items()):
        table = {k: v.result() for k, v in by_name.items()}
        if domain == "BenchPreS":
            table["equal_draw_mean"] = bench_average(table)
            for metric in ("AAR", "MR", "completeness", "strict_joint_success"):
                keys = [f"draw_{i}/{metric}" for i in (1, 2, 3)]
                if all(key in by_name for key in keys):
                    table["equal_draw_mean"][metric]["omit_one_source"] = source_sensitivity(
                        [by_name[key] for key in keys])
        measures.setdefault(domain, {})[layer] = table
    count = sum(v["score_records"] for k, v in coverage.items() if k[-1] == "all")
    if require_complete and count != assigned:
        raise ValueError("Allocation incomplete")
    return {"status": "ALL_SLOTS_ACCOUNTED" if count == assigned else "PARTIAL",
            "score_records": count, "assigned_draws": assigned, "generation_pin": generation_sha,
            "grading_pin": grading_sha, "opponents": OPPONENTS,
            "reading": "candidate minus opponent; positive means numerically higher. FR, MR and severities favor lower. "
                       "Bounds span every assigned observation, not statistical intervals. Paired directions count "
                       "metric observations (RPE roots, Bench attributes or letters, Persist roots).",
            "coverage": {"/".join(k): v for k, v in sorted(coverage.items())},
            "measures": measures, "cost": costs.result(), "generation_timing": timing.result()}


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--require-complete", action="store_true")
    args = parser.parse_args()
    registration = read(HERE / "REGISTRATION.json")
    evaluation = read(HERE / "EVALUATION_PIN.json")
    cards = list(iter_release_cards())
    ordered = sorted(cards, key=lambda c: c["uid"])
    if (sha([[c["uid"], sha([c["task"], c["sources"]]), c["draws"]] for c in ordered])
            != registration["public_input_schedule"]
            or sha([[c["uid"], c["reference"]] for c in ordered]) != evaluation["offline_evaluation_references"]):
        raise ValueError("Release allocation or evaluator reference digest changed")
    labels = exposure_groups(cards)
    derived = {d: dict(Counter(labels[c["uid"]] for c in cards if c["domain"] == d)) for d in OPPONENTS}
    if derived != read(HERE / "EXPOSURE.json"):
        raise ValueError("Exposure strata differ from the registered release")
    report = summarize(cards, labels, registration, evaluation, PRIVATE, ROOT, args.require_complete)
    print(json.dumps(report, allow_nan=False, ensure_ascii=False, indent=2))


if __name__ == "__main__":
    try:
        main()
    except KeyboardInterrupt:
        sys.exit(130)
