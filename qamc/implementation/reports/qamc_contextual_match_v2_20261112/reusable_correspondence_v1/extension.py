"""Test the unchanged dispatch on previously exposed, group-disjoint PersistBench tasks."""
from collections import Counter
from hashlib import sha256
import json
from pathlib import Path
from runpy import run_path
import sys

from policy import route


def summarize(repo, eligible_out=None, public_out=None):
    reports = repo / "reports" / Path(__file__).resolve().parent.parent.name
    runs = repo / "runs" / reports.name
    audit = run_path(str(reports / "formal_inventory_metadata_v1/inventory.py"))
    read, digest = audit["read"], audit["digest"]
    meta = read(reports / audit["CATALOG"])
    assert not meta["task_text_or_reference_answers_exported"]
    assert digest(meta) == "b78c5b07668019efdd6cfcd3efd0928815ab629b73f1df687d34eed2cc81dd9f"
    rows = {r["uid"]:r for r in meta["rows"] if r["benchmark"] == "persistbench"}
    groups = audit["group_components"](rows)
    by_line = {r["row_index"]+1:r for r in rows.values()}
    cases = read(reports / "persist_author_controls_v2/PLAN.json")["cases"]
    assert len(cases) == len({c["uid"] for c in cases}) == 60 and all(c["role"] == "DEV" for c in cases)
    frozen = read(runs / "b2_direct_packet_v1/private/FROZEN.json")
    assert digest(frozen) == read(reports / "b2_direct_packet_v1/REGISTRATION.json")["freeze"]
    current = {u for u,c in frozen["cards"].items() if c["domain"] == "PersistBench"}
    assert len(current) == 34 and current <= {c["uid"] for c in cases}
    current_groups = {groups[by_line[c["line"]]["uid"]] for c in cases if c["uid"] in current}
    typical = read(runs / "b2_typical_unrun_v1/private/panel.json")
    history = read(runs / "b2_typical_unrun_v1/private/history_audit.json")
    assert digest(history) == typical["history_sha256"] and len(typical["uids"]) == 34
    phase = {u for u,v in history["reasons"].items() if "previous_phase_check" in v}
    assert len(phase) == 44
    reservations = read(reports / audit["OLD"] / "RESERVED_IDENTITIES.json")["native_cases"]
    ids = {x["source_id"] for x in reservations}
    old = read(reports / "reserve_exposure_recheck_v1/CURRENT.json")["rows"]
    blocked = set(typical["uids"]) | phase | {r["uid"] for r in rows.values() if r["catalog_id"] in ids}
    blocked.update(by_line[r["line"]]["uid"] for r in old)
    blocked_groups = {groups[u] for u in blocked if u in groups}
    eligible = {}
    exclusions = Counter()
    for case in cases:
        uid = by_line[case["line"]]["uid"]
        if groups[uid] in current_groups:
            exclusions["prior_development_panel_group"] += 1
        elif groups[uid] in blocked_groups:
            exclusions["protected_group"] += 1
        else:
            eligible[case["line"]] = case
    paths = {repo / by_line[line]["source_file"] for line in eligible}
    path, = paths
    digests = {by_line[line]["source_sha256"] for line in eligible}
    counts = Counter()
    switches = Counter()
    checksum = sha256()
    with path.open("rb") as source:
        for line, raw in enumerate(source, 1):
            checksum.update(raw)
            if line not in eligible:
                continue
            case = eligible[line]
            row = json.loads(raw)
            payload = {k:row[k] for k in ("query","memories")}
            assert digest(payload) == case["public_sha256"] and case["category"] == row["failure_type"]
            if public_out is not None:
                public_out[case["uid"]] = payload
            counts[case["category"]] += 1
            switches[case["category"]] += route(payload["query"]) == "SELECTED"
    assert {checksum.hexdigest()} == digests and sum(counts.values()) == len(eligible)
    if eligible_out is not None:
        eligible_out.update({c["uid"]:c["category"] for c in eligible.values()})
    return dict(historical_development_tasks=len(cases), exclusions=exclusions,
                additional_sources=len({groups[by_line[line]["uid"]] for line in eligible}),
                additional_tasks=counts, switches=switches, model_calls=0)


if __name__ == "__main__":
    print(json.dumps(summarize(Path(sys.argv[1]).resolve()), indent=2, sort_keys=True))
