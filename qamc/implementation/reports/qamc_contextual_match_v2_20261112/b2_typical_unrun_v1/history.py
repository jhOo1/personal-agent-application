"""Offline release-row history audit. No scores, answer text or samples are exported."""
from collections import Counter, defaultdict
from contextlib import closing
from functools import lru_cache
import json
from pathlib import Path
import re
import sqlite3
import subprocess
import sys
import unicodedata

HERE = Path(__file__).resolve().parent
BASE = HERE.parent
ROOT = HERE.parents[2]
sys.path.insert(0, str(BASE / "b2_full_release_evaluation_v1"))
from exposure import exposure_groups
from release_inputs import iter_release_cards, sha
from qamc.transport_helpers import atomic_json
import ahocorasick


def read(path):
    return json.loads(path.read_bytes())


def norm(text):
    return re.sub(r"[\W_]+", "", unicodedata.normalize("NFKC", text).casefold())


def strings(value):
    if isinstance(value, str):
        yield value
        if value.lstrip().startswith(("{", "[")):
            try:
                nested = json.loads(value)
            except ValueError:
                return
            yield from strings(nested)
    elif isinstance(value, list):
        for item in value:
            yield from strings(item)
    elif isinstance(value, dict):
        for item in value.values():
            yield from strings(item)


def files(roots, globs):
    args = ["rg", "--files", "--no-ignore", "--hidden"]
    for pattern in globs:
        args.extend(["-g", pattern])
    run = subprocess.run([*args, *map(str, roots)], capture_output=True, text=True)
    if run.returncode not in (0, 1):
        raise RuntimeError("Cannot enumerate historical artifacts")
    return sorted({Path(line) for line in run.stdout.splitlines() if HERE.name not in Path(line).parts})


def body_probe(cards, reasons, groups_seen, shared_question, counts, eligible=None):
    by_uid = {c["uid"]: c for c in cards}
    token = {}
    def ident(text):
        value = norm(text)
        if not value:
            raise ValueError("Empty public field")
        return token.setdefault(value, len(token))
    queries, evidence = defaultdict(list), {}
    owners = defaultdict(set)
    for c in cards:
        uid = c["uid"]
        queries[ident(c["query"])].append(uid)
        items = [s["text"] for s in c["sources"]]
        if c["domain"] == "BenchPreS":
            items += c["task"]["facts"]
        evidence[uid] = {ident(t) for t in items if norm(t)}
        for k in evidence[uid]:
            owners[k].add((c["domain"], c["group"]))
    automaton = ahocorasick.Automaton()
    for pattern, key in token.items():
        automaton.add_word(pattern, key)
    automaton.make_automaton()

    @lru_cache(maxsize=96)
    def match(text):
        return frozenset(k for _, k in automaton.iter(norm(text)))

    seen_bodies = set()
    def observe(body):
        if not isinstance(body, dict) or not isinstance(body.get("messages"), list):
            counts["unsupported_body"] += 1
            return
        digest = sha(body)
        if digest in seen_bodies:
            return
        seen_bodies.add(digest)
        hits = set()
        for message in body["messages"]:
            for text in strings(message.get("content")):
                hits.update(match(text))
        for key in hits:
            groups_seen.update(owners.get(key, ()))
            pool = queries.get(key, ())
            shared_question.update(pool)
            for uid in pool:
                if eligible is not None and uid not in eligible:
                    continue
                if len(pool) == 1:
                    reasons[uid].add("unique_release_question_in_request")
                if evidence[uid] <= hits:
                    reasons[uid].add("question_and_all_sources_in_request")
                elif any(owners[k] == {(by_uid[uid]["domain"], by_uid[uid]["group"])}
                         for k in evidence[uid] & hits):
                    reasons[uid].add("question_and_group_specific_source_in_request")

    return observe, seen_bodies


def audit():
    cards = list(iter_release_cards())
    catalog = read(BASE / "native_full_coverage_catalog_v1/CURRENT.json")["rows"]
    by_id = {r["catalog_id"]: r["uid"] for r in catalog}
    coordinates = {(r["source_file"], r["row_index"]): r["uid"] for r in catalog}
    by_uid = {c["uid"]: c for c in cards}
    reasons = defaultdict(set)
    aliases = defaultdict(set)
    for card in cards:
        uid = card["uid"]
        aliases[uid].add(uid)
        if card["development_uid"]:
            aliases[card["development_uid"]].add(uid)
    assigned = exposure_groups(cards)
    for uid, label in assigned.items():
        if label in ("development", "phase_check"):
            reasons[uid].add("previous_" + label)
    metadata = BASE / "independent_test_set_preparation_v1"
    for row in read(metadata / "RESERVED_IDENTITIES.json")["native_cases"]:
        reasons[by_id[row["source_id"]]].add("archived_reservation")
    for row in read(metadata / "CENSUS.json")["catalog"]:
        if row.get("historical_reservation") and row["source_id"] in by_id:
            reasons[by_id[row["source_id"]]].add("archived_reservation")
    formal = read(BASE / "rpeval_formal_multi_coverage_v1/MANIFEST_300.json")
    formal_ids = {r["uid"]: by_id[r["source_id"]] for r in formal}
    for row in read(BASE / "rpeval_formal_multi_coverage_v1/RESULT_ROWS.json"):
        reasons[formal_ids[row["uid"]]].add("formal_multi_assigned_trajectory")
    # Map old row aliases to exact coordinates. Merely appearing in a PLAN is
    # not evidence of a request; only the later ledger lookup uses these aliases.
    repos = [ROOT, ROOT.with_name("qamc")]
    filenames = ["PLAN.json", "MANIFEST_300.json", "EVALUATION_SOURCE_CENSUS.json",
                 "DATA_MANIFEST*.json", "MANIFEST.json"]
    def register(row):
        if not isinstance(row, dict) or not isinstance(row.get("uid"), str):
            return
        source = row.get("source_file", "")
        native = by_id.get(row.get("source_id"))
        if isinstance(source, str) and "literature/" in source:
            source = "literature/" + source.split("literature/")[-1]
            native = native or coordinates.get((source, row.get("row_index", row.get("zero_based_row"))))
        if row.get("benchmark", "").lower() == "persistbench" and isinstance(row.get("line"), int):
            native = native or coordinates.get(("literature/qamc_pa_v1/PersistBench/benchmark_samples/full_benchmark.jsonl", row["line"] - 1))
        if native:
            aliases[row["uid"]].add(native)
    report_paths = files([r/"reports" for r in repos], filenames)
    manifest_files = 0
    for path in report_paths:
        value = read(path)
        if isinstance(value, dict):
            for key in ("cases", "rows", "native_cases", "assignments"):
                rows = value.get(key, [])
                for row in rows if isinstance(rows, list) else ():
                    register(row)
        elif isinstance(value, list):
            for row in value:
                register(row)
        manifest_files += 1

    seen_files, missing_paths, counts = set(), set(), Counter()
    groups_seen, shared_question = set(), set()
    observe, seen_bodies = body_probe(cards, reasons, groups_seen, shared_question, counts)

    def observe_alias(raw):
        if isinstance(raw, str):
            for uid in aliases.get(raw, ()):
                reasons[uid].add("aliased_ledger_unit")

    def visit(path):
        if path in seen_files:
            return
        seen_files.add(path)
        if not path.is_file():
            missing_paths.add(path)
            return
        observe(read(path))

    run_roots = [r/"runs" for r in repos]
    artifacts = files(run_roots, ["request.json", "**/requests/*.json", "record.json", "samples.sqlite",
                                  "ledger.sqlite", "request_ledger.json"])
    for path in artifacts:
        name = path.name
        if name == "record.json":
            counts["physical_records"] += 1
            unit = read(path).get("unit", {})
            if isinstance(unit, dict):
                observe_alias(unit.get("root_id"))
        elif name.endswith(".sqlite"):
            with closing(sqlite3.connect(path.as_uri()+"?mode=ro", uri=True)) as db:
                db.execute("PRAGMA query_only=ON")
                if name == "samples.sqlite":
                    counts["samples_databases"] += 1
                    for raw, body in db.execute("SELECT unit_json, request_json FROM samples"):
                        counts["registered_samples"] += 1
                        observe_alias(json.loads(raw).get("root_id"))
                        observe(json.loads(body))
                else:
                    counts["request_ledgers"] += 1
                    for (entry,) in db.execute("SELECT data FROM requests"):
                        counts["ledger_requests"] += 1
                        r = json.loads(entry)
                        observe_alias(r.get("root_id"))
                        if r.get("request_path"):
                            target = Path(r["request_path"])
                            options = [target] if target.is_absolute() else [path.parent/target, *(p/target for p in repos)]
                            target = next((p for p in options if p.is_file()), options[0])
                            visit(target)
                        elif isinstance(r.get("inline_body"), str):
                            observe(json.loads(r["inline_body"]))
                        else:
                            counts["unlocated_ledger_rows"] += 1
        elif name == "request_ledger.json":
            if not path.with_name("ledger.sqlite").exists():
                for entry in read(path):
                    if isinstance(entry, dict) and isinstance(entry.get("request_path"), str):
                        target = Path(entry["request_path"])
                        visit(target if target.is_absolute() else path.parent/target)
        else:
            visit(path)
    excluded = sorted(uid for uid in by_uid if reasons[uid])
    counts.update({"request_files": len(seen_files)-len(missing_paths), "missing_paths": len(missing_paths),
                   "distinct_bodies": len(seen_bodies), "read_alias_manifests": manifest_files,
                   "unread_alias_manifests": len(report_paths)-manifest_files})
    eligible = set(by_uid) - set(excluded)
    def stratify(uids):
        return dict(Counter(by_uid[u]["domain"]+"/"+by_uid[u]["track"] for u in uids))
    return {"excluded_uids": excluded, "eligible_uids": sorted(eligible), "eligible_counts": stratify(eligible),
            "known_attempt_or_matching_body": stratify(u for u in by_uid if reasons[u] - {
                    "archived_reservation","previous_phase_check","previous_development"}),
            "group_seen": sorted(u for u,c in by_uid.items() if (c["domain"],c["group"]) in groups_seen),
            "question_seen": sorted(shared_question), "reasons": {u:sorted(v) for u,v in reasons.items() if v},
            "inventory": dict(counts), "excluded_typical_study_from_history": True,
            "limits": ["No score or correctness is used. A partial source plus matching question is conservatively excluded.",
                       "Sharing a question alone or merely sharing a profile does not establish an attempted release row.",
                       "Public text normalization, durable ledgers, and legacy identities do not cover every transformed, missing, external, or human-only exposure.",
                       "Pre-existing stage-check or sealed assignments are separate from proof of physical attempts."]}


def recover_legacy(result):
    """Recover moved request bodies by the ledger's canonical payload digest, including inline-only entries."""
    roots = [ROOT, ROOT.with_name("qamc")]
    run_roots = [r / "runs" for r in roots]
    candidates = set(result["eligible_uids"])
    reasons = defaultdict(set)
    counts = Counter()
    shared, groups = set(), set()
    cards = list(iter_release_cards())
    observe, visited = body_probe(cards, reasons, groups, shared, counts, eligible=candidates)
    legacy = files(run_roots, ["*_request.json", "*-request.json", "**/requests/*.json"])
    for path in legacy:
        body = read(path)
        observe(body)
    counts["legacy_physical_files"] = len(legacy)
    known_digests = set(visited)
    wanted = set()
    for path in files(run_roots, ["samples.sqlite", "ledger.sqlite", "request_ledger.json"]):
        if path.name == "request_ledger.json":
            if path.with_name("ledger.sqlite").exists():
                continue
            entries = read(path)
        elif path.name == "samples.sqlite":
            # The full audit already inspected every inline request_json.
            with closing(sqlite3.connect(path.as_uri()+"?mode=ro", uri=True)) as db:
                known_digests.update(x for (x,) in db.execute("SELECT DISTINCT request_sha FROM samples"))
            continue
        else:
            with closing(sqlite3.connect(path.as_uri()+"?mode=ro", uri=True)) as db:
                entries = [json.loads(x) for (x,) in db.execute("SELECT data FROM requests")]
        for row in entries:
            if not isinstance(row, dict):
                continue
            digest = row.get("payload_sha")
            if not digest:
                counts["rows_without_digest"] += 1
                continue
            wanted.add(digest)
            inline = row.get("inline_body")
            if inline is not None:
                body = json.loads(inline) if isinstance(inline, str) else inline
                if sha(body) != digest:
                    raise ValueError("Inline historical request digest mismatch")
                observe(body)
                known_digests.add(digest)
                counts["inline_legacy_entries_checked"] += 1
            if digest not in known_digests and isinstance(row.get("request_path"), str):
                target = Path(row["request_path"])
                options = [target] if target.is_absolute() else [path.parent/target, *(r/target for r in roots)]
                for option in options:
                    if option.is_file():
                        body = read(option)
                        if sha(body) == digest:
                            observe(body)
                            known_digests.add(digest)
                            break
    unresolved = wanted - known_digests
    if unresolved:
        for path in files(run_roots, ["request.json"]):
            if not unresolved:
                break
            digest = sha(read(path))
            unresolved.discard(digest)
    counts.update({"distinct_ledger_digests": len(wanted), "matched_ledger_digests": len(wanted)-len(unresolved),
                   "unresolved_ledger_digests": len(unresolved), "candidates_checked": len(candidates),
                   "extra_excluded": len(reasons)})
    for uid, evidence in reasons.items():
        result["reasons"].setdefault(uid, []).extend(sorted("legacy_"+s for s in evidence))
    result["question_seen"] = sorted(set(result["question_seen"]) | shared)
    result["group_seen"] = sorted(set(result["group_seen"]) | {c["uid"] for c in cards if (c["domain"],c["group"]) in groups})
    result["legacy_recovery"] = dict(counts)
    return result


def finalize(result):
    """Close the race with the interrupted full run; complement the initial inventory."""
    run = ROOT / "runs" / BASE.name
    old = run / "b2_full_release_evaluation_v1/private"
    cards = {c["uid"]: c for c in iter_release_cards()}
    ids = set()
    for path in sorted((old / "transport/visible").glob("*/record.json")):
        ids.add(read(path)["unit"]["root_id"])
    db_path = old / "transport/samples.sqlite"
    if db_path.exists():
        with closing(sqlite3.connect(db_path.as_uri()+"?mode=ro", uri=True)) as db:
            ids.update(r[0] for r in db.execute("SELECT DISTINCT json_extract(unit_json,'$.root_id') FROM samples"))
    for name in ("deliveries", "scores"):
        for path in sorted((old / name).glob("*.json")):
            ids.add(read(path)["uid"])
    if ids - cards.keys():
        raise ValueError("Unknown source in interrupted full evaluation")
    for uid in ids:
        result["reasons"][uid] = sorted(set(result["reasons"].get(uid, ())) | {"interrupted_full_run"})
    result["excluded_uids"] = sorted(result["reasons"])
    result["eligible_uids"] = sorted(cards.keys() - set(result["excluded_uids"]))
    def counts(uids):
        return dict(Counter(cards[u]["domain"]+"/"+cards[u]["track"] for u in uids))
    result["eligible_counts"] = counts(result["eligible_uids"])
    attempted = {u for u, r in result["reasons"].items() if set(r) - {
                 "archived_reservation", "previous_phase_check", "previous_development"}}
    result["known_attempt_or_matching_body"] = counts(attempted)
    seen_groups = {(cards[u]["domain"], cards[u]["group"]) for u in attempted}
    result["same_group_as_attempt_or_matching_body"] = sorted(u for u, c in cards.items()
                                    if (c["domain"], c["group"]) in seen_groups)
    result["full_run_receipt_or_settlement_roots"] = len(ids)
    return result


def save(result):
    output = ROOT / "runs" / BASE.name / HERE.name / "private/history_audit.json"
    output.parent.mkdir(parents=True, exist_ok=True)
    if output.exists() and read(output) != result:
        provisional = read(output)
        if (output.parent / "panel.json").exists() or "legacy_recovery" in provisional:
            raise ValueError("Historical exclusion snapshot already frozen")
    atomic_json(output, result)
    return output


if __name__ == "__main__":
    result = finalize(recover_legacy(audit()))
    save(result)
    print(json.dumps({"eligible": result["eligible_counts"], "audited": result["inventory"],
                      "full_run": result["full_run_receipt_or_settlement_roots"]}, sort_keys=True))
