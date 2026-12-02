"""Bind each graded development delivery to its original native judge receipts."""
from collections import Counter, defaultdict
from contextlib import redirect_stdout
from io import StringIO
import json
import os
from pathlib import Path
from runpy import run_path

HERE = Path(__file__).resolve().parent
if not os.getenv("QAMC_GRADE_REPLAY"):
    launcher = HERE.parent / "b2_rpe_released_memadapter_v1/trial.sh"
    marker = 'script="$1/released_comparison.py"'
    assert launcher.read_text().count(marker) == 1
    for name in ("QAMC_CONTROLS_REPLAY", "QAMC_GENERATOR_REPLAY"):
        os.environ[name] = "1"
    os.environ["QAMC_GRADE_REPLAY"] = str(Path(__file__).resolve())
    os.execvp("bash", ["bash", "-c", launcher.read_text().replace(marker, 'script="$QAMC_GRADE_REPLAY"'), str(launcher)])

from score_deliveries import score_deliveries, shared_grader

with redirect_stdout(StringIO()):
    run = run_path(str(HERE / "verify_controls.py"))
s, cards, service = run["s"], run["cards"], run["service"]
candidate, parent, static = "CONSENSUS_EMPTY_NATIVE", run["PARENT"], run["STATIC"]
frozen = run["frozen"]
sources = {}
def bind(u, arm, stage, field, digest, path):
    key = (u, arm, stage, field, digest)
    assert sources.setdefault(key, path) == path

for stage in s.GRADES:
    for uid, method, donor, actual, digest in run["base"]["physical_origins"][stage]:
        method, _, field = method.partition("/")
        if method == parent:
            bind(uid, parent, stage, field or stage, digest, run["parent_phys"][stage, donor, actual])
    assigned = {}
    for uid, method, donor, actual, digest in run["static"]["origins"][stage]:
        assigned[uid, method, digest] = run["physical"][stage, donor, actual]
    for uid, method, digest, origin, path in run["static"]["donor_plans"][stage]:
        if origin == "draw":
            path = assigned[uid, method, digest]
        arm, _, field = method.partition("/")
        assert arm == static
        bind(uid, static, stage, field or stage, digest, path)
    for archive in (s.SETTLED, frozen["replay"]["empty"].SETTLED):
        for uid, method, digest, path in s.read(archive)["bindings"][stage]:
            arm, _, field = method.partition("/")
            bind(uid, arm, stage, field or stage, digest, path)

original = dict(frozen["rows"])
original.update({(u, static):r for u, r in run["static_rows"].items()})
deliveries = {(u, arm): {"status": original[u, arm]["actor_status"], "answer": original[u, arm]["answer"]}
              for u in cards for arm in (candidate, parent, static)}
uses = defaultdict(dict)
def request(u, method, stage, field, wire):
    row = original[u, method]
    donor = row["method"] if method == candidate else method
    if method == static and u not in run["static"]["changed_traces"]:
        donor = parent
    digest = s.sha(wire)
    key = (u, donor, stage, field, digest)
    if key not in sources and method == candidate:
        assert row["answer"] == original[u, parent]["answer"]
        key = (u, parent, stage, field, digest)
    path = sources[key]
    rec = s.receipt(path, wire, service)
    assert method not in uses[u, stage, field]
    uses[u, stage, field][method] = (digest, path, rec["status"])
    return rec

ctx = s.transfer_context(cards)
graded = score_deliveries(deliveries, cards, ctx, request, s.ext)
unique = {}
for (u, stage, field), per_method in uses.items():
    for digest, path, _ in per_method.values():
        assert unique.setdefault((u, stage, field, digest), path) == path
called = set()


def physical(u, method, stage, field, wire):
    key = u, stage, field, s.sha(wire)
    assert key not in called
    called.add(key)
    return s.receipt(unique[key], wire, service)


assert score_deliveries(deliveries, cards, ctx, shared_grader(physical), s.ext) == graded
assert called == unique.keys()

coverage = defaultdict(lambda: defaultdict(Counter))
for (u, arm), row in graded.items():
    previous = original[u, arm]
    c = cards[u]
    for track in s.TRACKS[c["domain"]]:
        fresh, old = s.native(c, row, track), s.native(c, previous, track)
        assert fresh == old, (u, arm, track)
        counts = coverage[arm][track]
        counts["assigned"] += 1
        if fresh is None:
            counts["missing_native_score"] += 1
        else:
            counts["valid_native_score"] += 1
            counts["primary_sum"] += fresh["primary"]
            counts["positions"] += fresh["positions"]
    # Compare all native grader-parsed records, including individual available fields.
    if c["domain"] == "RPEval":
        assert row.get("scores") == previous.get("scores"), (u, arm)
    else:
        assert row.get("score") == previous.get("score"), (u, arm)
        assert (row.get("raw_scores") or {}) == (previous.get("raw_scores") or {}), (u, arm)

# Report strict shared eligibility separately from each method's own denominator.
comparisons = {}
for domain, tracks in s.TRACKS.items():
    domain_cards = [(u, c) for u, c in cards.items() if c["domain"] == domain]
    comparisons[domain] = {}
    for name, methods in (("parent", (candidate, parent)), ("static", (candidate, static)),
                          ("all_three", (candidate, parent, static))):
        common = [(u, c) for u, c in domain_cards
                  if all(s.native(c, graded[u, m], t) is not None for m in methods for t in tracks)]
        result = {"assigned":len(domain_cards), "paired":len(common), "tracks":{}}
        for t in tracks:
            result["tracks"][t] = {}
            for method in methods:
                values = [s.native(c, graded[u, method], t) for u, c in common]
                # Some optional severities may be absent even when Match parsed.
                metrics = {}
                for field in sorted(set().union(*(v.keys() for v in values))):
                    eligible = [(u, c) for u, c in common if all(
                        field in s.native(c, graded[u, m], t) for m in methods)]
                    metrics[field] = {"paired":len(eligible),
                                      "sum":sum(s.native(c, graded[u, method], t)[field] for u, c in eligible)}
                result["tracks"][t][method] = metrics
        comparisons[domain][name] = result
stages = defaultdict(Counter)
for (u, stage, field), arm_values in uses.items():
    counts = stages[stage]
    counts["logical"] += len(arm_values)
    counts["distinct_requests_within_task_field"] += len({v[0] for v in arm_values.values()})
    counts["distinct_receipts_within_task_field"] += len({(v[0], v[1]) for v in arm_values.values()})
    for _, _, status in arm_values.values():
        counts[status] += 1
print(json.dumps({"assigned_tasks":len(cards), "method_deliveries":len(graded), "coverage":coverage,
                  "stage_counts":stages,"paired":comparisons,"new_model_calls":0}, indent=2, sort_keys=True))
