"""Bind the single-task entry point to the physical, exposed first draws and final deliveries."""
from collections import Counter, defaultdict
import json
import os
from pathlib import Path
from runpy import run_path
import sys

HERE = Path(__file__).resolve().parent
if not os.environ.get("QAMC_GENERATOR_REPLAY"):
    launcher = HERE.parent / "b2_rpe_released_memadapter_v1/trial.sh"
    os.environ["QAMC_GENERATOR_REPLAY"] = str(Path(__file__).resolve())
    marker = 'script="$1/released_comparison.py"'
    assert launcher.read_text().count(marker) == 1
    os.execvp("bash", ["bash", "-c", launcher.read_text().replace(marker, 'script="$QAMC_GENERATOR_REPLAY"'), str(launcher)])

replay = run_path(str(HERE / "replay.py"))
s = replay["s"]
sys.addaudithook(s.offline)
from generate import generate

pin, _, cards, rows, _ = replay["materialize"]()
base = s.read(s.BASE / "private/SETTLED.json")
assert s.sha(s.read(s.BASE / "private/FROZEN.json")) == base["freeze"] == pin["parent"]
service = pin["service"]
paths = defaultdict(dict)


def bind(uid, stage, digest, path):
    slot = paths[uid, stage]
    if digest in slot and path != slot[digest]:
        # A closed writer shared by both readers must be the same first draw.
        assert s.read(s.REPO / path)["unit"] == s.read(s.REPO / slot[digest])["unit"]
    slot[digest] = path


def controls(folder, stage, original_name):
    within_stage = defaultdict(set)
    archive = folder / "private" / (original_name + "_ARCHIVE.json")
    if archive.exists():
        for uid, _, rec in s.read(archive):
            if uid not in cards:
                continue
            path = Path(rec["archive"]).parent / "visible" / rec["archive_unit"] / "record.json"
            assert not any(term in part.lower() for term in s.BLOCK for part in path.parts)
            bind(uid, stage, rec["request_sha256"], str(path))
            within_stage[rec["request_sha256"]].add(str(path))
    for path in (folder / original_name / "visible").glob("*/record.json"):
        rec = s.read(path)
        uid = rec["unit"]["root_id"]
        if uid in cards:
            relative = str(path.relative_to(s.REPO))
            bind(uid, stage, rec["request_sha256"], relative)
            within_stage[rec["request_sha256"]].add(relative)
    # The frozen dispatcher shared one physical sample for equal requests within
    # this stage. Restore only assignments explicitly enrolled in that same wave.
    frame = folder / "private/TRACES.json"
    if folder.name.startswith("development-"):
        kind = "PLAN" if stage == "ExtensionPlan" else "ROUTE"
        for uid, trace in s.read(frame).items():
            digest = trace["controls"][kind]["wire"]
            refs = within_stage[digest]
            assert uid in cards and len(refs) == 1
            bind(uid, stage, digest, next(iter(refs)))


for stage, old in (("ExtensionPlan", "SharedPlan"), ("ExtensionRoute", "MemoryRoute")):
    controls(s.ROOT / "shared_task_expert_v1", stage, old)
    controls(s.ROOT / "routed_expert_extension_roster_v1", stage, stage)
    for wave in sorted((s.ROOT / "unified_development_panel_v1").glob("development-*")):
        controls(wave, stage, stage)
physical = s.by_physical(s.BASE, base)
for name, stage in (("PacketPreparation", "PacketPreparation"), ("PacketWriter", "Writer")):
    for uid, method, donor, arm, digest in base["physical_origins"][name]:
        if method == s.GENERAL:
            bind(uid, stage, digest, physical[name, donor, arm])
for ledger, physical_stage, destination in (
    (s.SETTLED, s.RANK, None),
    (s.SETTLED, s.WRITER, "Writer"),
    (replay["empty"].SETTLED, "EmptyWriter", "Writer"),
):
    for uid, arm, digest, path in s.read(ledger)["bindings"][physical_stage]:
        if physical_stage != "EmptyWriter" or arm == "EMPTY_NATIVE":
            bind(uid, destination or arm, digest, path)

outcomes, calls, actions = Counter(), Counter(), defaultdict(Counter)
for uid, card in cards.items():
    original = rows[uid, "CONSENSUS_EMPTY_NATIVE"]
    def request(stage, wire):
        calls[stage] += 1
        h = s.sha(wire)
        if stage == "Writer":
            assert h == original["actor_request_sha256"]
        return s.receipt(paths[uid, stage][h], wire, service)

    result = generate(card["task"], card["sources"], request)
    assert result["answer"] == original.get("answer")
    status = result["status"]
    assert status == original["actor_status"], (status, original["actor_status"], result["action"])
    actions[card["domain"]][result["action"]] += 1
    outcomes[status] += 1
registered = s.read(HERE / "OUTCOMES.json")["routes"]
assert dict(actions) == {domain: entry["CONSENSUS_EMPTY_NATIVE"] for domain, entry in registered.items()}
assert len(cards) == 216 and sum(calls.values()) == 1079
print(json.dumps({"assigned": len(cards), "matched_delivery_status": outcomes, "logical_calls": calls,
                  "actions": actions, "new_cloud_calls": 0}, ensure_ascii=False, sort_keys=True, indent=2))
