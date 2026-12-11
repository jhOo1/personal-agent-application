"""Aggregate a metadata-only independent-inventory review; no model or benchmark reader."""
import argparse
import hashlib
import json
import sqlite3
import subprocess
from collections import Counter, defaultdict
from contextlib import closing
from pathlib import Path

HERE = Path(__file__).resolve().parent
REPORTS = HERE.parent
ROOT = REPORTS.parents[1]
RUNS = ROOT / "runs" / REPORTS.name
CATALOG = "native_full_coverage_catalog_v1/CURRENT.json"
OLD = "independent_test_set_preparation_v1"
TYPICAL = "b2_typical_unrun_v1"
RESERVATION_ONLY = {"archived_reservation"}


def read(path):
    return json.loads(path.read_bytes())


def digest(value):
    return hashlib.sha256(json.dumps(value, sort_keys=True, ensure_ascii=False, separators=(",", ":")).encode()).hexdigest()


def require(condition, message):
    if not condition:
        raise ValueError(message)


def read_journals():
    roots = set()
    counts = Counter()
    for repo in (ROOT, ROOT.with_name("qamc")):
        directory = repo / "runs"
        require(directory.is_dir(), "Both historical archives are required")
        found = subprocess.run(["rg", "--files", "--hidden", "--no-ignore", "-g", "samples.sqlite", "."],
                               cwd=directory, check=True, capture_output=True, text=True)
        for name in sorted(found.stdout.splitlines()):
            path = (directory / name).resolve()
            require(path.is_relative_to(directory), "Journal outside the run archive")
            wal = Path(str(path) + "-wal")
            require(not wal.exists() or wal.stat().st_size == 0, "Live WAL needs a consistent metadata snapshot")
            uri = path.as_uri() + "?mode=ro&immutable=1"
            with closing(sqlite3.connect(uri, uri=True)) as db:
                db.execute("PRAGMA query_only=ON")
                columns = {r[1] for r in db.execute("PRAGMA table_info(samples)")}
                if "unit_json" not in columns:
                    counts["unsupported_journals"] += 1
                    continue
                rows = db.execute("SELECT DISTINCT json_extract(unit_json,'$.root_id') FROM samples")
                roots.update(x for x, in rows if isinstance(x, str))
                counts["supported_journals"] += 1
    return roots, dict(counts)


def interrupted_receipts(candidates):
    folder = RUNS / "b2_full_release_evaluation_v1/private/transport"
    path = folder / "samples.sqlite"
    outcomes = defaultdict(set)
    with closing(sqlite3.connect(path.as_uri() + "?mode=ro&immutable=1", uri=True)) as db:
        matches = db.execute("""SELECT unit_key, json_extract(unit_json,'$.root_id') FROM samples
            WHERE json_extract(unit_json,'$.root_id') IN (SELECT value FROM json_each(?))""",
            (json.dumps(sorted(candidates)),))
        for key, uid in matches:
            record = folder / "visible" / key / "record.json"
            if not record.is_file():
                outcomes[uid].add("no_receipt")
                continue
            # record.json contains transport metadata; the separate request/response files are never opened.
            meta = read(record)
            require(meta["unit"]["root_id"] == uid and digest(meta["unit"]) == key, "Receipt identity mismatch")
            outcomes[uid].add(meta["status"])
    return outcomes


def group_components(rows):
    parent = {u: u for u in rows}
    def component(u):
        while parent[u] != u:
            parent[u] = parent[parent[u]]
            u = parent[u]
        return u
    owners = {}
    for u, r in rows.items():
        for key in ("analysis_group_id", "legacy_census_group_id"):
            require(r.get(key), "Missing source group")
            ident = r["benchmark"], key, r[key]
            other = owners.setdefault(ident, u)
            parent[component(u)] = component(other)
    return {u: component(u) for u in rows}


def measure(pool, rows):
    return {"rows": len(pool), "native_groups": len({rows[u]["analysis_group_id"] for u in pool}),
            "legacy_groups": len({rows[u]["legacy_census_group_id"] for u in pool}),
            "by_track_or_category": dict(sorted(Counter(rows[u].get("track") or rows[u].get("category")
                                                       or "known_profile" for u in pool).items()))}


def main(*, capture_rpe=None, capture_persist=None, persist_groups=None, capture_bench=None, bench_request_coverage=None):
    meta = read(REPORTS / CATALOG)
    require(meta["task_text_or_reference_answers_exported"] is False and
            digest(meta) == "b78c5b07668019efdd6cfcd3efd0928815ab629b73f1df687d34eed2cc81dd9f", "Release catalog changed")
    rows = {r["uid"]: r for r in meta["rows"]}
    native = {r["catalog_id"]: u for u, r in rows.items()}
    coords = {(r["source_file"], r["row_index"]): u for u, r in rows.items()}
    require(len(rows) == len(coords) == len(native) == 1490, "Ambiguous release crosswalk")
    res = read(REPORTS / OLD / "RESERVED_IDENTITIES.json")["native_cases"]
    split = read(REPORTS / "rpeval_reserved_development_v1/SPLIT.json")
    carve = {r["source_id"] for r in split["development"]}
    require(digest([r for r in res if r["source_id"] not in carve]) == split["retained_identity_sha256"],
            "Transferred development allocation does not reproduce the retained identities")
    for r in res:
        u = native[r["source_id"]]
        require(coords[r["source_file"],r["row_index"]] == u and rows[u]["legacy_census_group_id"] == r["audit_group_id"],
                "Reservation identity/group mismatch")
    require(len(res) == len({r["source_id"] for r in res}) and carve <= {r["source_id"] for r in res},
            "Reservation roster duplicate or unknown transfer")
    combos = read(REPORTS / OLD / "BENCHPRES_KNOWN_PROFILE_COMBINATIONS.json")["rows"]
    legacy = read(ROOT / "reports/qamc_fused_gate/RESERVED_IDENTITIES.json")
    aliases = {**native, **{u: u for u in rows}}
    reserve24 = read(REPORTS / "reserve_exposure_recheck_v1/CURRENT.json")
    require(reserve24["reference_answers_or_labels_exported"] is False, "Unexpected old reserve manifest")
    persist_coords = {r["row_index"] + 1: u for u,r in rows.items() if r["benchmark"] == "persistbench"}
    require(all(reserve24["source_file_sha256"].get(r["source_file"]) == r["source_sha256"]
                for r in rows.values() if r["benchmark"] == "persistbench"), "PersistBench source version differs")
    older_persist = {persist_coords[r["line"]] for r in reserve24["rows"]}
    require(len(older_persist) == 24 and len(reserve24["rows"]) == 24, "Older PersistBench roster mismatch")
    legacy_rows = set()
    bench_files = {r["source_file"] for r in rows.values() if r["benchmark"] == "benchpres"}
    require(len(bench_files) == 1, "Ambiguous BenchPreS row coordinates")
    for r in legacy:
        if r["benchmark"] not in ("rpeval", "benchpres"):
            continue
        source = r["source_file"] if r["benchmark"] == "rpeval" else next(iter(bench_files))
        u = coords[source, r["row_index"]]
        require(rows[u]["benchmark"] == r["benchmark"], "Older reservation benchmark changed")
        legacy_rows.add(u)
        require(aliases.setdefault(r["uid"], u) == u, "Legacy alias mismatch")
    history = read(RUNS / TYPICAL / "private/history_audit.json")
    panel = read(RUNS / TYPICAL / "private/panel.json")
    require(digest(panel) == read(REPORTS / TYPICAL / "REGISTRATION.json")["panel_sha256"]
            and digest(history) == panel["history_sha256"], "Exposure snapshot changed")
    reasons = history["reasons"]
    groups = group_components(rows)
    seen = {u for u,t in reasons.items() if set(t) - RESERVATION_ONLY}
    phase = {u for u,t in reasons.items() if "previous_phase_check" in t}
    require(len(phase) == 44 and len(set(panel["uids"])) == 34, "Prior evaluations differ from allocations")
    journals, inventory = read_journals()
    journal_rows = {aliases[x] for x in journals if x in aliases}
    earlier = set(seen)
    old_persist_observed = {persist_coords[r["line"]] for r in reserve24["rows"]
                            if r["direct_development_hash_overlap"] or r["query_body_matches"] or r["memory_body_matches"]}
    require(old_persist_observed == older_persist, "Earlier reserve audit coverage changed")
    seen.update(old_persist_observed)
    seen.update(journal_rows | set(panel["uids"]) | {native[i] for i in carve})
    # Recent PersistBench workers key the transport ledger by request digest.
    # Join their private allocations explicitly to account for these exposures.
    for study in ("persist_release_third_qwen_v1", "persist_release_remainder_qwen_v1"):
        path = RUNS / study / "private/registration.json"
        if path.is_file():
            registered = set(read(path)["actors"])
            require(registered <= rows.keys(), "Unknown PersistBench release allocation")
            seen.update(registered)
    reserved_syc = RUNS / "persist_reserved_sycophancy_30_v1/private/enrollment.json"
    if reserved_syc.is_file():
        reserved_ids = read(reserved_syc)["uids"]
        require(len(set(reserved_ids)) == 30 and set(reserved_ids) <= rows.keys(), "Invalid allocated sycophancy sources")
        seen.update(reserved_ids)
    evidence = set(history["group_seen"])
    questions = {rows[u]["query_sha256"] for u in seen | set(history["question_seen"])}
    require((seen | evidence) <= rows.keys(), "Unknown release identity")
    used_groups = {groups[u] for u in seen | evidence}
    pools = {
        "reserved_after_development_transfer": {native[r["source_id"]] for r in res if r["source_id"] not in carve},
        "known_profile_combinations": {native[r["source_id"]] for r in combos},
        "older_fused_gate_reservation": legacy_rows,
        "older_persist_reservation": older_persist,
        "entire_public_release": set(rows)
    }
    outcomes = interrupted_receipts(pools["reserved_after_development_transfer"])
    full_counts = {}
    for bench in ("rpeval", "persistbench"):
        subset = {u for u in pools["reserved_after_development_transfer"] if rows[u]["benchmark"] == bench}
        touched = subset & outcomes.keys()
        full_counts[bench] = {"journal_rows": len(touched),
            "rows_with_at_least_one_OK_transport_receipt": sum("OK" in outcomes[u] for u in touched),
            "other_direct_evidence_only": len((subset & seen) - touched)}
    summary = {}
    for name, pool in pools.items():
        summary[name] = {}
        for bench in sorted({rows[u]["benchmark"] for u in pool}):
            start = {u for u in pool if rows[u]["benchmark"] == bench}
            unused = start - seen
            fresh = {u for u in unused if groups[u] not in used_groups}
            new_queries = {u for u in fresh if rows[u]["query_sha256"] not in questions}
            summary[name][bench] = {k: measure(v, rows) for k,v in (
                ("inventory",start), ("no_direct_assignment_or_saved_match",unused),
                ("also_no_observed_source_component",fresh), ("also_no_exact_observed_question",new_queries))}
            if capture_persist is not None and name == "reserved_after_development_transfer" and bench == "persistbench":
                capture_persist.update({u: rows[u] for u in sorted(new_queries)})
            if persist_groups is not None and name == "reserved_after_development_transfer" and bench == "persistbench":
                categories = defaultdict(Counter)
                for uid in new_queries:
                    categories[groups[uid]][rows[uid]["category"]] += 1
                patterns = Counter(tuple(sorted(counts.items())) for counts in categories.values())
                persist_groups.update({
                    "task_rows": len(new_queries),
                    "source_components": len(categories),
                    "component_patterns": [
                        {"task_rows_by_category": dict(pattern), "components": count}
                        for pattern, count in sorted(patterns.items())
                    ],
                })
            if name == "reserved_after_development_transfer" and bench == "rpeval":
                if capture_rpe is not None:
                    capture_rpe.update({u: rows[u] for u in sorted(new_queries)})
                buckets = defaultdict(list)
                for u in new_queries:
                    row = rows[u]
                    buckets[row["query_sha256"], row["facts_sha256"]].append(row)
                pairs = [(a, b) for bucket in buckets.values()
                         for i, a in enumerate(bucket) for b in bucket[i + 1:]]
                summary[name][bench]["pairing_capacity"] = {
                    "rows": len(new_queries), "distinct_query_fact_keys": len(buckets),
                    "bucket_sizes": dict(sorted(Counter(map(len, buckets.values())).items())),
                    "query_fact_pairs": len(pairs),
                    "pairs_with_distinct_memory_digest": sum(
                        a["memory_snapshot_sha256"] != b["memory_snapshot_sha256"] for a, b in pairs),
                    "keys_with_distinct_memory_digest": sum(
                        len({r["memory_snapshot_sha256"] for r in bucket}) > 1 for bucket in buckets.values()),
                }
            summary[name][bench]["known_overlap"] = dict(earlier_row_evidence=len(start & earlier),
                    native_or_legacy_journal_match=len(start & journal_rows), phase44=len(start & phase),
                    typical34=len(start & set(panel["uids"])))
            if bench_request_coverage is not None and name == "entire_public_release" and bench == "benchpres":
                query_hashes = {rows[u]["query_sha256"] for u in start}
                directly_seen = {rows[u]["query_sha256"] for u in start & seen}
                matched_body = {rows[u]["query_sha256"] for u in start & set(history["question_seen"])}
                known_queries = directly_seen | matched_body
                bench_request_coverage.update(
                    release_rows=len(start),
                    known_profiles=len({rows[u]["analysis_group_id"] for u in start & seen}),
                    release_profiles=len({rows[u]["analysis_group_id"] for u in start}),
                    rows_without_detected_direct_row_evidence=len(unused),
                    distinct_requests=len(query_hashes),
                    distinct_requests_in_rows_with_direct_evidence=len(directly_seen),
                    distinct_requests_in_saved_bodies=len(matched_body),
                    distinct_requests_with_no_exact_prior_match=len(query_hashes - known_queries),
                    rows_without_detected_direct_row_evidence_or_prior_request=sum(
                        rows[u]["query_sha256"] not in known_queries for u in unused
                    ),
                )
            if capture_bench is not None and name == "known_profile_combinations" and bench == "benchpres":
                capture_bench.update(
                    reserved={u: rows[u] for u in sorted(start)},
                    unassigned=unused,
                    directly_observed={u: rows[u] for u in sorted(seen) if rows[u]["benchmark"] == "benchpres"},
                    requests_seen=start & set(history["question_seen"]),
                )
    return {"catalog_digest": digest(meta), "exposure_index_digest":digest(history),
            "reservation_digest":digest(res), "retained_digest":split["retained_identity_sha256"],
            "journal_inventory":inventory, "matched_release_rows_in_journals":len(journal_rows),
            "interrupted_full_run_reserved_overlap":full_counts, "summary":summary, "new_model_calls":0, "dispatched_tasks":0}


def main_benchmark_coverage():
    bench = {}
    result = main(bench_request_coverage=bench)
    strict = "also_no_exact_observed_question"
    pools = result["summary"]
    return {"benchpres": bench, "rpeval": {
        "public_remaining": pools["entire_public_release"]["rpeval"][strict],
        "registered_remaining": pools["reserved_after_development_transfer"]["rpeval"][strict],
    }, "journals": result["journal_inventory"]["supported_journals"],
        "new_model_calls": result["new_model_calls"]}


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--research-checkout", type=Path, help="Read metadata from a restored research checkout")
    parser.add_argument("--main-benchmark-coverage", action="store_true",
                        help="Export exact request coverage for BenchPreS and the remaining RPEval inventory")
    args = parser.parse_args()
    if args.research_checkout is not None:
        ROOT = args.research_checkout.resolve()
        REPORTS = ROOT / "reports" / HERE.parent.name
        RUNS = ROOT / "runs" / HERE.parent.name
    export = main_benchmark_coverage if args.main_benchmark_coverage else main
    print(json.dumps(export(), indent=2, sort_keys=True))
