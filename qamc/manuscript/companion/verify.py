"""Verify the extracted companion and reproduce the paired whole-answer analysis."""
import argparse
from hashlib import sha256
import json
from pathlib import Path
from runpy import run_path
import subprocess
import sys

ROOT = Path(__file__).resolve().parent
REPORTS = ROOT / "qamc/implementation/reports/qamc_contextual_match_v2_20261112"


def verify():
    for line in (ROOT / "SHA256SUMS").read_text().splitlines():
        expected, name = line.split("  ", 1)
        if sha256((ROOT / name).read_bytes()).hexdigest() != expected:
            raise ValueError(f"File digest mismatch: {name}")
    paired = REPORTS / "b2_same_task_delivery_v1"
    evaluate = run_path(str(paired / "paired_histories.py"))["evaluate"]
    observed = evaluate(json.loads((paired / "PAIRED_ROWS.json").read_bytes()))
    if observed != json.loads((paired / "RESULTS.json").read_bytes()):
        raise ValueError("Recomputed paired outcomes differ from the archive")
    rp = observed["RPR_PAPER_FULL"]
    print(f"Fully scored history pairs: {rp['coverage']['history_pairs']}")
    for track, row in rp["tracks"].items():
        counts = row["exact_pattern"]
        print(f"{track}: QAMC {counts['CONSENSUS_EMPTY_NATIVE']['both']}, "
              f"RP reconstruction {counts['RPR_PAPER_FULL']['both']}", flush=True)


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--runtime", action="store_true", help="Also exercise inference with synthetic replies")
    parser.add_argument("--sensitivity", action="store_true", help="Also repeat the grouped resampling")
    args = parser.parse_args()
    verify()
    if args.runtime:
        for report, tests in (
            ("b2_packet_state_policy_v1", ["test_standalone", "test_compare_generators"]),
            ("b2_demand_driven_readers_v1", ["test_readers"]),
        ):
            subprocess.run([sys.executable, "-B", "-m", "unittest", "-v", *tests],
                           cwd=REPORTS / report, check=True)
    if args.sensitivity:
        subprocess.run([sys.executable, "-B", "analyze.py", "--check"],
                       cwd=REPORTS / "b2_paired_cluster_sensitivity_v1", check=True)
