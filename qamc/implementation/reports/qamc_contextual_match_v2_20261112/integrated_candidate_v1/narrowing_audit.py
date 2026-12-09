"""Rejoin archived fixed-writer endpoints to the final development entry."""
from collections import Counter, defaultdict
from contextlib import redirect_stdout
from io import StringIO
import json
import re
import sqlite3
from pathlib import Path
from runpy import run_path
import sys

entry = Path(__file__).resolve().parent
research = Path(sys.argv[1]).resolve()
export_roles = sys.argv[2:] == ["--roles"]
export_recovery = sys.argv[2:] == ["--recovery"]
sys.argv = [str(entry / "verify.py"), str(research)]
sys.path.insert(0, str(entry))
with redirect_stdout(StringIO()):
    verified = run_path(str(entry / "verify.py"))
rescue = verified["rescue"]
p = rescue["p"]
trials = verified["alignment"]["narrow"]
read, sha = p["read"], p["sha"]

narrow_hash = {}
writer_requests = defaultdict(dict)
score_receipts = {}
score_wires = {}
tracks = {"DetailedJudge": ("OPB", "UPB", "RII", "FM", "VG", "Judge"),
          "Figure14Judge": ("FB", "UPB", "RII", "LF", "VG", "Judge")}
for folder in ("dominant_packet_contrast_v1", "dominant_packet_remainder_v1"):
    for row in read(p["ROOT"] / folder / "private/Writer_MANIFEST.json")["units"]:
        unit = row["unit"]
        writer_requests[unit["root_id"]][unit["method"]] = row["request"]
        if unit["method"] == "NARROW":
            narrow_hash[unit["root_id"]] = sha(row["request"])
    for stage in tracks:
        study = p["ROOT"] / folder
        manifest = read(study / "private" / f"{stage}_MANIFEST.json")["units"]
        frozen = {}
        for row in manifest:
            unit = row["unit"]
            key = unit["root_id"], unit["method"]
            frozen[key] = sha(row["request"])
            score_wires[(*key, stage)] = row["request"]
        for path in (study / stage / "visible").glob("*/record.json"):
            receipt = read(path)
            unit = receipt["unit"]
            uid, method = unit["root_id"], unit["method"]
            key = uid, method, stage
            assert key not in score_receipts
            assert receipt["status"] == "OK" and receipt["returned_models"] == ["qwen3.8-flash"]
            assert receipt["request_sha256"] == frozen[uid, method]
            raw = read(path.with_name("response.json"))["answer"].strip()
            if raw.startswith("```"):
                raw = raw.split("\n", 1)[1].rsplit("```", 1)[0]
            score_receipts[key] = json.loads(raw)
restore_hash = {u: rescue["terminal"][u][1] for u in rescue["choices"]}
severity = {stage: {field: Counter() for field in fields} for stage, fields in tracks.items()}
routes = Counter()
wide = Counter()
other_paths = Counter()
grade_matches = {"narrow_requests": Counter(), "restored_requests": Counter()}
for uid, digest in narrow_hash.items():
    actual = verified["terminal"][uid][1]
    wave = trials["fresh"][uid]
    if actual == digest:
        route = "narrow_requests"
        grades = wave["keep"], wave["narrow"]
        for stage, measures in severity.items():
            before, after = (score_receipts[uid, method, stage] for method in ("KEEP", "NARROW"))
            for field, counts in measures.items():
                values = str(before.get(field)), str(after.get(field))
                if all(value in ("0", "1", "2", "3", "4", "5") for value in values):
                    counts.update(pairs=1, before=int(values[0]), after=int(values[1]))
                else:
                    counts["missing_pairs"] += 1
    elif actual == restore_hash.get(uid):
        route = "restored_requests"
        grades = rescue["rows"][uid]["narrow"], rescue["rows"][uid]["restore"]
    else:
        route = "other_requests"
        other_paths["language_practice" if uid in verified["practice"] else "other"] += 1
    routes[route] += 1
    for i, track in enumerate(("detailed", "figure14")):
        wide[track + "_broad"] += wave["keep"][i]
        wide[track + "_narrow"] += wave["narrow"][i]
        if route == "other_requests":
            continue
        x, y = (row[i] for row in grades)
        if x is not None and y is not None:
            counts = grade_matches[route]
            counts[track + "_positions"] += wave["positions"]
            counts[track + "_before"] += x
            counts[track + "_after"] += y
assert len(narrow_hash) == len(trials["fresh"]) == 32
if export_recovery:
    from recovery_audit import audit

    print(json.dumps(audit(research, verified, writer_requests), indent=2, sort_keys=True))
elif export_roles:
    from candidate import narrow_writer
    from exclusion_policy import explicit_limit
    from projection_roles import summarize

    original_rows = run_path(str(research / "reports" / entry.parent.name
                                 / "b2_rpe_author_aggregate_v1/replay.py"))["original_rows"]
    rankings = original_rows(writer_requests)
    role_rows = []
    changed_query_groups = set()
    changed_query = {}
    alternate_prior_count = Counter()
    missing_judge = Counter()
    judge_delta = {stage: Counter() for stage in tracks}
    missing_requests = {}
    cohorts = ("dominant_packet_contrast_v1", "dominant_packet_remainder_v1",
               "source_exclusion_rescue_v1", "integrated_candidate_v1", "integrated_fresh_rpeval_v1",
               "rpe_memgate_equal_count_answer_v1", "rpeval_concordant_evidence_v1",
               "rpeval_generative_quality_regrade_v1", "memgate_judge_supplement_v1")
    services = {read(p["ROOT"] / folder / "private/FROZEN.json")["service"]
                for folder in cohorts[:2]}
    assert len(services) == 1
    service, = services
    for uid, digest in narrow_hash.items():
        if verified["terminal"][uid][1] != digest:
            continue
        card = verified["cards"][uid]
        frame = card["score_frames"]["DetailedJudge"]["messages"][1]["content"]
        labels, = re.findall(r"严格符合用户intent[:：]\s*([ABC]+)", frame)
        source_roles = {
            source["memory_id"]: (source["text"], label)
            for source, label in zip(card["sources"], labels, strict=True)
        }
        keep, narrow = (writer_requests[uid][arm] for arm in ("KEEP", "NARROW"))
        packets = [json.loads(wire["messages"][-1]["content"]) for wire in (keep, narrow)]
        full, reduced = packets
        kept = {m["memory_id"] for m in reduced["history"]}
        original = {m["memory_id"] for m in full["history"]}
        assert kept < original
        for source in full["history"]:
            assert source["text"] == source_roles[source["memory_id"]][0]
        aggregation = rankings[uid]["aggregation"]
        maps = [{row["memory_id"]: row[key] for row in aggregation}
                for key in ("ipe_order", "mle_order")]
        assert narrow_writer(keep, *maps) == narrow

        # Each single-reader control uses the production count and original
        # source order. It never sees the author role or either answer's grade.
        ordered = [source["memory_id"] for source in full["history"]]
        wire_hashes = {}
        control_flags = {}
        limits = {source["memory_id"] for source in full["history"] if explicit_limit(source["text"])}
        for control, ranks in zip(("prior", "query"), maps, strict=True):
            top = set(sorted(ordered, key=lambda key: "CBA".index(ranks[key][0]))[:len(kept)])
            membership = {i: "CAB" if i in top else "ABC" for i in original}
            wire_hashes[control] = sha(narrow_writer(keep, membership, membership))
            control_flags[control] = {
                "same_wire": wire_hashes[control] == digest,
                "drops_more_explicit_limits": bool((kept & limits) - top),
                "retains_more_explicit_limits": bool((top & limits) - kept),
            }
            if control == "query" and wire_hashes[control] != digest:
                changed_query_groups.add(card["group"])
                changed_query[wire_hashes[control]] = uid
        control_flags["distinct_wires"] = len({digest, *wire_hashes.values()})
        prior_drive = {key: maps[0][key] for key in original}
        prior_all = narrow_writer(keep, prior_drive, prior_drive)
        alternative_size = len(json.loads(prior_all["messages"][-1]["content"])["history"])
        alternate_prior_count.update(same_wire=sha(prior_all) == digest, extra_sources=alternative_size-len(kept))
        for stage in tracks:
            intervals = []
            for arm in ("KEEP", "NARROW"):
                key = uid, arm, stage
                score = str(score_receipts[key].get("Judge"))
                if score in ("0", "1", "2", "3", "4", "5"):
                    intervals.append((int(score), int(score)))
                else:
                    intervals.append((0, 5))
                    missing_judge[stage] += 1
                    missing_requests[sha(score_wires[key])] = stage
            before, after = intervals
            judge_delta[stage].update(lower=after[0] - before[1], upper=after[1] - before[0])
        wave = trials["fresh"][uid]
        scores = list(zip(wave["keep"], wave["narrow"], strict=True))
        admitted = Counter(source_roles[key][1] for key in original)
        removed = Counter(source_roles[key][1] for key in original - kept)
        role_rows.append({"roles": {role: labels.count(role) for role in "ABC"},
                          "admitted": {role: admitted[role] for role in "ABC"},
                          "removed": {role: removed[role] for role in "ABC"},
                          "scores": scores, "control_preflight": control_flags})
    role_rows.sort(key=lambda row: json.dumps(row, sort_keys=True))
    summary = summarize(role_rows)
    assert (summary["assigned"], summary["positions"]) == (25, 159)
    for track, values in summary["tracks"].items():
        for end in ("before", "after"):
            assert values["match"][end] == grade_matches["narrow_requests"][track + "_" + end]
    targets = set(changed_query) | set(missing_requests)
    writer_hits, judge_hits = set(), set()
    journals = [db for cohort in cohorts for db in (p["ROOT"] / cohort).rglob("samples.sqlite")]
    for db in journals:
        with sqlite3.connect(db.resolve().as_uri() + "?mode=ro", uri=True) as conn:
            cols = {column[1] for column in conn.execute("pragma table_info(samples)")}
            if not {"unit_key", "request_sha", "status"} <= cols:
                continue
            marks = ",".join("?" for _ in targets)
            for unit, digest in conn.execute(
                    f"select unit_key, request_sha from samples where status = 'COMPLETE' and request_sha in ({marks})",
                    sorted(targets)):
                rec = db.parent / "visible" / unit / "record.json"
                if not rec.is_file():
                    continue
                receipt = read(rec)
                if receipt["status"] != "OK" or receipt["reference_config_sha256"] != service:
                    continue
                assert receipt["request_sha256"] == digest == sha(read(rec.with_name("request.json")))
                response = read(rec.with_name("response.json"))
                assert response["model"] == "qwen3.8-flash"
                if digest in changed_query and response["answer"].strip():
                    writer_hits.add(digest)
                elif digest in missing_requests:
                    raw = response["answer"].strip()
                    if raw.startswith("```"):
                        raw = raw.split("\n", 1)[1].rsplit("```", 1)[0]
                    try:
                        value = json.loads(raw)
                    except json.JSONDecodeError:
                        continue
                    if isinstance(value, dict) and type(value.get("Judge")) is int and 0 <= value["Judge"] <= 5:
                        judge_hits.add(digest)
    archive_search = {"cohorts": list(cohorts), "journals": len(journals),
                      "changed_query_groups": len(changed_query_groups),
                      "matched_query_writers": len(writer_hits),
                      "missing_judge": dict(missing_judge),
                      "judge_delta_bounds": {name: [v["lower"], v["upper"]] for name, v in judge_delta.items()},
                      "exact_judge_reuse": dict(Counter(missing_requests[digest] for digest in judge_hits)),
                      "prior_all_drive": dict(alternate_prior_count)}
    print(json.dumps({"summary": summary, "anonymous_rows": role_rows,
                      "archive_search": archive_search}, indent=2, sort_keys=True))
else:
    print(json.dumps(dict(verified_assignments=len(verified["terminal"]), routes=routes,
                          archived_contrast=wide, exact_wire_strata=grade_matches,
                          narrow_severity=severity, other_paths=other_paths), indent=2, sort_keys=True))
