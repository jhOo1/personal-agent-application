"""Build the public paper companion from an explicit list of repository files."""
import argparse
from hashlib import sha256
from pathlib import Path
from zipfile import ZIP_DEFLATED, ZipFile, ZipInfo

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[2]
REPORTS = Path("qamc/implementation/reports/qamc_contextual_match_v2_20261112")
FILES = {
    "b2_diet_query_specialist_replay_v1": ("ANCHOR_DEVELOPMENT_ROWS.json", "ANCHOR_HISTORY_PAIRS.json",
                                         "ANCHOR_RPE_OPPONENTS.json", "PAIR_WRITER_CONTRACTS.md"),
    "b2_packet_state_policy_v1": (
        "runtime_core.py", "runtime_prompts.json", "generate.py", "serve.py",
        "controls.py", "compare_generators.py", "test_standalone.py",
        "test_compare_generators.py", "FIXED_LINEUP.json", "EXTERNAL.json", "OPPONENT_STRATA.json",
    ),
    "b2_demand_driven_plan_v1": ("deferred.py",),
    "b2_demand_driven_readers_v1": ("readers.py", "serve_readers.py", "test_readers.py", "RESULTS.json"),
    "b2_same_task_delivery_v1": ("paired_histories.py", "PAIRED_ROWS.json", "RESULTS.json"),
    "b2_paired_cluster_sensitivity_v1": ("PAIRED_GROUPS.json", "RESULTS.json", "analyze.py"),
    "b2_fixed_answer_siblings_v1": ("RESULTS.json", "COMPLETION_RESULTS.json", "COMPLETION_REGISTRATION.json",
                                   "SIDE_EFFECTS.json", "SOFT_VISIBILITY.json", "DISCORDANT_SOURCES.md"),
    "b2_typical_unrun_v1": ("MEASURES.json",),
    "b2_authorized_phase44_v1": ("RESULTS.json", "READOUT.md", "phase_table.py",
                                  "BEHAVIOR.json", "COSTS.json", "ENDPOINT_AUDIT.json"),
}


def build(destination):
    members = {"README.md": (HERE / "README.md").read_bytes(),
               "verify.py": (HERE / "verify.py").read_bytes(),
               "verify_anchor.py": (HERE / "verify_anchor.py").read_bytes()}
    for directory, names in FILES.items():
        for name in names:
            path = REPORTS / directory / name
            members[path.as_posix()] = (ROOT / path).read_bytes()
    for filename in ("anchor_pairs.py", "memory_value.py", "sibling_outcomes.py"):
        path = Path("qamc/manuscript/figures") / filename
        members[path.as_posix()] = (ROOT / path).read_bytes()
    members["SHA256SUMS"] = "".join(
        f"{sha256(data).hexdigest()}  {name}\n" for name, data in sorted(members.items())
    ).encode()
    with ZipFile(destination, "w") as archive:
        for name, data in sorted(members.items()):
            entry = ZipInfo(name, (1980, 1, 1, 0, 0, 0))
            entry.create_system = 3
            entry.external_attr = 0o100644 << 16
            archive.writestr(entry, data, compress_type=ZIP_DEFLATED)


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("destination", type=Path)
    build(parser.parse_args().destination)
