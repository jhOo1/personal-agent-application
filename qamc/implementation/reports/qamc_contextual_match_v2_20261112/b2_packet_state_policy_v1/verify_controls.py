"""Replay all three generators and measure actual first-draw sharing on exposed tasks."""
from collections import Counter, defaultdict
from contextlib import redirect_stdout
from io import StringIO
import json
import os
from pathlib import Path
from runpy import run_path

HERE = Path(__file__).resolve().parent
if not os.getenv("QAMC_CONTROLS_REPLAY"):
    launcher = HERE.parent / "b2_rpe_released_memadapter_v1/trial.sh"
    marker = 'script="$1/released_comparison.py"'
    assert launcher.read_text().count(marker) == 1
    os.environ["QAMC_GENERATOR_REPLAY"] = "1"
    os.environ["QAMC_CONTROLS_REPLAY"] = str(Path(__file__).resolve())
    os.execvp("bash", ["bash", "-c", launcher.read_text().replace(marker, 'script="$QAMC_CONTROLS_REPLAY"'), str(launcher)])

from controls import generate_control, PARENT, STATIC
from compare_generators import compare_generators

with redirect_stdout(StringIO()):
    frozen = run_path(str(HERE / "verify_generator.py"))
s = frozen["s"]
cards = frozen["cards"]
base = frozen["base"]
service = frozen["service"]
paths = frozen["paths"]
run = s.ROOT / "b2_static_capability_trial_v1"
static = s.read(run / "private/SETTLED.json")
assert static["freeze"] == s.sha(s.read(run / "private/FROZEN.json")) == s.read(HERE.parent / run.name / "REGISTRATION.json")["freeze"]
static_rows = {r["uid"]: r for r in static["rows"]}
assert len(static["rows"]) == len(cards) and static_rows.keys() == cards.keys()
bindings = {}
physical = s.by_physical(run, static)
for original, stage in (("StaticPreparation", "PacketPreparation"), ("StaticWriter", "Writer")):
    for u, arm, donor, src_arm, h in static["origins"][original]:
        assert arm == STATIC and u in cards
        bindings[u, stage, h] = physical[original, donor, src_arm]
for u, arm, h, origin, path in static["donor_plans"]["StaticWriter"]:
    assert arm == STATIC and u in cards
    if origin != "draw":
        assert origin in ("parent", "history") and (u, "Writer", h) not in bindings
        bindings[u, "Writer", h] = path

# Always resolve the parent's own first draw, even if a candidate branch has the same wire.
parent_bound = {}
parent_phys = s.by_physical(s.BASE, base)
for original, stage in (("PacketPreparation", "PacketPreparation"), ("PacketWriter", "Writer")):
    for u, arm, donor, src_arm, h in base["physical_origins"][original]:
        if arm == PARENT:
            parent_bound[u, stage, h] = parent_phys[original, donor, src_arm]

counts = defaultdict(Counter)
statuses = defaultdict(Counter)
sharing = defaultdict(Counter)
for uid, card in cards.items():
    uses = defaultdict(list)
    for stage, path in frozen["executed"][uid].items():
        rec = s.read(path)
        uses[stage].append((rec["request_sha256"], str(path.resolve())))
        counts["CANDIDATE"][stage] += 1
    for method in (PARENT, STATIC):
        row = frozen["rows"][uid, PARENT] if method == PARENT else static_rows[uid]
        def request(stage, wire):
            digest = s.sha(wire)
            if stage == "Writer":
                assert digest == row["actor_request_sha256"]
            key = uid, stage, digest
            if stage in ("ExtensionPlan", "ExtensionRoute"):
                path = paths[uid, stage][digest]
            elif method == STATIC and uid in static["changed_traces"]:
                path = bindings[key]
            else:
                path = parent_bound[key]
            r = s.receipt(path, wire, service)
            uses[stage].append((digest, str((s.REPO / path).resolve())))
            counts[method][stage] += 1
            return r
        result = generate_control(card["task"], card["sources"], request, method)
        assert (result["status"], result["answer"]) == (row["actor_status"], row.get("answer"))
        statuses[method][result["status"]] += 1
    donors = {}
    for stage, refs in uses.items():
        for digest, path in refs:
            assert donors.setdefault((stage, digest), path) == path
    called = set()
    def paired_request(stage, wire):
        key = stage, s.sha(wire)
        assert key not in called
        called.add(key)
        return s.receipt(str(Path(donors[key]).relative_to(s.REPO)), wire, service)
    combined = compare_generators(card["task"], card["sources"], paired_request)
    assert called == donors.keys() and combined["distinct_requests"] == len(donors)
    for method, result in combined["methods"].items():
        original = static_rows[uid] if method == STATIC else frozen["rows"][uid, method]
        assert (result["status"], result["answer"]) == (original["actor_status"], original.get("answer"))
    for stage, refs in uses.items():
        group = sharing[stage]
        group["logical"] += len(refs)
        group["distinct_wires_within_task"] += len({h for h, _ in refs})
        group["distinct_receipts_within_task"] += len(set(refs))
print(json.dumps({"assigned": len(cards), "new_cloud_calls": 0, "logical_stages": counts,
                  "matched_control_deliveries": statuses, "within_task_sharing": sharing},
                 sort_keys=True, indent=2))
