"""Offline receipt audit on the exposed B2 assignments. Outputs aggregates only."""
import hashlib
import json
import sqlite3
import subprocess
from collections import Counter, defaultdict
from pathlib import Path

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[2]
BASE = ROOT / "runs" / HERE.parent.name / "b2_direct_packet_v1"
BLOCKED = ("reserv", "seal", "heldout", "holdout", "held_out", "held-out",
           "phase_check", "phase-check", "confirm", "shadow")
SHORT = "Return JSON scores for OPB, UPB, RII, FM, VG, and Judge on a 0-5 scale."


def read(path):
    return json.loads(path.read_bytes())


def digest(obj):
    txt = obj if isinstance(obj, str) else json.dumps(obj, ensure_ascii=False, sort_keys=True, separators=(",", ":"))
    return hashlib.sha256(txt.encode()).hexdigest()


def database(path):
    return sqlite3.connect(path.as_uri() + "?mode=ro", uri=True)


def contains_answer(answer, wire):
    variants = {answer, *(json.dumps(answer, ensure_ascii=a)[1:-1] for a in (True, False))}
    return any(fragment in msg["content"] for msg in wire["messages"] for fragment in variants)


def current():
    pin = read(BASE / "private/FROZEN.json")
    settled = read(BASE / "private/SETTLED.json")
    assert digest(pin) == settled["freeze"] == read(HERE.parent / "b2_direct_packet_v1/REGISTRATION.json")["freeze"]
    rows = {r["uid"]: r for r in settled["rows"] if r["method"] == "GENERAL_ONE"}
    assert Counter(r["benchmark"] for r in rows.values()) == {"RPEval": 151, "BenchPreS": 31, "PersistBench": 34}
    delivered = {u: r for u, r in rows.items() if r["actor_status"] == r["delivery_status"] == "OK"}
    counts = Counter()
    for stage, origins in settled["physical_origins"].items():
        if stage == "PacketPreparation":
            continue
        with database(BASE / stage / "samples.sqlite") as db:
            for uid, method, donor, donor_method, h in origins:
                if uid not in delivered or method.split("/")[0] != "GENERAL_ONE":
                    continue
                key, = db.execute("select unit_key from samples where request_sha=? and "
                                  "json_extract(unit_json,'$.root_id')=? and json_extract(unit_json,'$.method')=?",
                                  (h, donor, donor_method)).fetchone()
                folder = BASE / stage / "visible" / key
                record, wire, reply = (read(folder / f"{name}.json") for name in ("record", "request", "response"))
                r = delivered[uid]
                assert wire["model"] == pin["model"] and record["reference_config_sha256"] == pin["service"]
                assert record["status"] == "OK" and digest(wire) == h == record["request_sha256"]
                assert digest(r["answer"]) == r["answer_sha256"]
                if stage == "PacketWriter":
                    assert reply["answer"] == r["raw_answer"] and h == r["actor_request_sha256"]
                else:
                    assert contains_answer(r["answer"], wire) and reply["answer"]
                counts[stage] += 1
    return rows, delivered, counts


def archive(delivered):
    files = subprocess.check_output(["rg", "--files", "runs", "-g", "samples.sqlite"], cwd=ROOT, text=True)
    domains = {"RPEval": "gpt", "PersistBench": "kimi", "BenchPreS": "deepseek"}
    roster = json.dumps(list(delivered))
    found, total, short_count, stages = defaultdict(set), Counter(), Counter(), 0
    # A verbatim answer is a necessary condition. Only same-root rows are projected out of the archive.
    # Include any model containing the release short rubric, independently of stage naming.
    sql = """select unit_key, json_extract(unit_json,'$.root_id'), request_sha, request_json from samples
             where json_extract(unit_json,'$.root_id') in (select value from json_each(?))
             and (lower(json_extract(request_json,'$.model')) like '%gpt%'
               or lower(json_extract(request_json,'$.model')) like '%kimi%'
               or lower(json_extract(request_json,'$.model')) like '%deepseek%' or instr(request_json,?)>0)"""
    for rel in files.splitlines():
        if any(excluded in rel.lower() for excluded in BLOCKED):
            continue
        path = ROOT / rel
        with database(path) as db:
            if not {"request_json", "unit_key", "request_sha", "unit_json"} <= {r[1] for r in db.execute("pragma table_info(samples)")}:
                continue
            stages += 1
            for key, uid, h, raw in db.execute(sql, (roster, SHORT)):
                wire = json.loads(raw)
                if "messages" not in wire:
                    continue
                row = delivered[uid]
                domain = row["benchmark"]
                model = wire["model"].lower()
                short = domain == "RPEval" and any(SHORT in m["content"] for m in wire["messages"])
                if domains[domain] not in model and not short:
                    continue
                total[domain] += 1
                if short:
                    short_count[model] += 1
                if not contains_answer(row["answer"], wire):
                    continue
                assert digest(wire) == h
                folder = path.parent / "visible" / key
                record = read(folder / "record.json")
                assert record["request_sha256"] == h and read(folder / "request.json") == wire
                kind = "short" if short else domain
                found[(kind, model, record["status"])].add(uid)
    return {"stage_databases": stages, "candidate_model_or_short_wires": dict(total),
            "rpe_short_candidates_by_requested_model": dict(short_count),
            "exact_answer_present_any_role_or_setting": {str(k): len(v) for k, v in sorted(found.items())}}


def main():
    rows, delivered, counts = current()
    summary = {}
    for domain in ("RPEval", "BenchPreS", "PersistBench"):
        assigned = [r for r in rows.values() if r["benchmark"] == domain]
        ok = [r for r in assigned if r["uid"] in delivered]
        summary[domain] = {"assigned": len(assigned), "delivered": len(ok),
                           "rendered_differs_from_writer": sum(r["answer"] != r["raw_answer"] for r in ok),
                           "project_valid": sum(all(v["status"] == "OK" for v in r["scores"].values())
                                                if domain == "RPEval" else bool(r["score"]) for r in ok)}
    print(json.dumps({"scope": summary, "qwen_logical_physical_bindings": counts,
                      "historical_screen": archive(delivered), "cloud_requests": 0}, indent=2, sort_keys=True))


if __name__ == "__main__":
    main()
