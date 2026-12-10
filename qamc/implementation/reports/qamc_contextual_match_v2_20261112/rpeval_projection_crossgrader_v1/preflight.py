"""Qualify a cross-grader replication of the deployment-matched projection ablation."""

from collections import Counter
from contextlib import redirect_stdout
from itertools import product
from pathlib import Path
from runpy import run_path
import io
import json
import sqlite3
import subprocess
import sys

HERE = Path(__file__).resolve().parent
BASE = HERE.parent
ARMS = ("KEEP", "NARROW")
TRIAL = run_path(str(BASE / "rpeval_generative_quality_regrade_v1/trial.py"))
READ, SHA = TRIAL["READ"], TRIAL["sha"]
FOLDERS = ("dominant_packet_contrast_v1", "dominant_packet_remainder_v1")


def aligned_projection(research):
    argv = sys.argv[:]
    try:
        sys.argv = [str(BASE / "integrated_candidate_v1/narrowing_audit.py"), str(research)]
        with redirect_stdout(io.StringIO()):
            verified = run_path(sys.argv[0])
    finally:
        sys.argv = argv
    return verified


def jobs(research):
    audit = aligned_projection(research)
    verified = audit["verified"]
    routes = {uid for uid, narrow in audit["narrow_hash"].items() if verified["terminal"][uid][1] == narrow}
    assert len(routes) == 25
    assert sum(verified["cards"][uid]["positions"] for uid in routes) == 159
    root = research / "runs" / BASE.name
    services = {READ(root / study / "private" / "FROZEN.json")["service"] for study in FOLDERS}
    service, = services
    archived = {}
    for study in FOLDERS:
        for path in (root / study / "Writer" / "visible").glob("*/record.json"):
            rec = READ(path)
            unit = rec["unit"]
            key = unit["root_id"], unit["method"]
            if key[0] not in routes:
                continue
            assert key not in archived and rec["status"] == "OK" and rec["reference_config_sha256"] == service
            wire = READ(path.with_name("request.json"))
            assert rec["request_sha256"] == SHA(wire) and wire == audit["writer_requests"][key[0]][key[1]]
            archived[key] = READ(path.with_name("response.json"))["answer"]
    items = {}
    for uid in sorted(routes):
        card = verified["cards"][uid]
        keep, narrow = (audit["writer_requests"][uid][arm] for arm in ARMS)
        keep_payload, narrow_payload = (json.loads(wire["messages"][-1]["content"]) for wire in (keep, narrow))
        reconstructed = dict(keep,
                             messages=[*keep["messages"][:-1], dict(keep["messages"][-1], content=narrow["messages"][-1]["content"])])
        assert reconstructed == narrow
        assert {k: v for k, v in keep_payload.items() if k not in {"history", "uses"}} == {
            k: v for k, v in narrow_payload.items() if k not in {"history", "uses"}
        }
        for arm in ARMS:
            answer = archived[uid, arm]
            wire = TRIAL["wire_for"](card, TRIAL["FIGURE"], answer, TRIAL["GPT"])
            original = audit["score_wires"][uid, arm, TRIAL["FIGURE"]]
            assert dict(wire, model=TRIAL["QWEN"]) == original
            items[uid, arm] = wire
    assert set(items) == set(product(routes, ARMS))
    return items, service


def check_cache(research, wires, service):
    wanted = {SHA(wire): wire for wire in wires.values()}
    receipts = Counter()
    hits = set()
    for repo in (research, research.with_name("qamc")):
        root = repo / "runs"
        files = subprocess.check_output(["rg", "--files", "--hidden", "--no-ignore", "-g", "samples.sqlite", "."],
                                        cwd=root, text=True).splitlines()
        for name in sorted(files):
            db = root / name
            receipts["journals"] += 1
            with sqlite3.connect(db.resolve().as_uri() + "?mode=ro", uri=True, timeout=4) as conn:
                columns = {r[1] for r in conn.execute("pragma table_info(samples)")}
                if not {"unit_key", "request_sha", "status"} <= columns:
                    continue
                placeholders = ",".join("?" for _ in wanted)
                for key, digest in conn.execute(
                        f"select unit_key,request_sha from samples where status='COMPLETE' and request_sha in ({placeholders})",
                        tuple(wanted)):
                    receipt = db.parent / "visible" / key / "record.json"
                    if not receipt.is_file():
                        continue
                    record = READ(receipt)
                    if record["reference_config_sha256"] != service or record["status"] != "OK":
                        continue
                    row = TRIAL["read_receipt"](receipt, wanted[digest], service)
                    assert row["doc"] is not None
                    hits.add(digest)
    return {"scanned_sampling_journals": receipts["journals"], "exact_successful_reused_wires": len(hits),
            "outstanding_unique_scoring_wires": len(wanted) - len(hits), "distinct_scoring_wires": len(wanted)}


if __name__ == "__main__":
    checkout = Path(sys.argv[1]).resolve()
    wires, service = jobs(checkout)
    print(json.dumps({"assigned_tasks": len(wires) // 2, "positions": 159, "matched_writer_pairs": 25,
                      "exact_original_score_wires": len(wires), "primary_model": TRIAL["GPT"],
                      "new_model_calls": 0, **check_cache(checkout, wires, service)}, indent=2, sort_keys=True))
