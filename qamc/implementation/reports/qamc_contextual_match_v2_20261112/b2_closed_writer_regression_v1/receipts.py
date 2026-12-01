"""Read exact development receipts. Preserve first delivery even when it failed."""
from collections import defaultdict
import json
import sqlite3
import subprocess

from wide_development import READ, ROOT, sha


def history(jobs, service, roster, exclude):
    if not jobs:
        return {}
    by_digest = {sha(request): request for request in jobs.values()}
    roots = ROOT.parents[1]
    args = ["rg", "--files", "-g", "samples.sqlite"]
    for keyword in ("seal", "holdout", "confirm", "phase_check", "phase-check", exclude):
        args += ["-g", f"!**/*{keyword}*/**"]
    paths = subprocess.run([*args, "runs", "reports"], cwd=roots, check=True,
                           capture_output=True, text=True).stdout.splitlines()
    marks = ",".join("?" for _ in by_digest)
    query = f"""SELECT unit_key,request_sha,json_extract(unit_json,'$.root_id') FROM samples
                WHERE request_sha IN ({marks})
                  AND json_extract(unit_json,'$.root_id') IN (SELECT value FROM json_each(?))"""
    parameters = (*by_digest,json.dumps(list(roster)))
    hits = defaultdict(list)
    for name in sorted(paths):
        db = roots / name
        if any(term in part.lower() for part in db.relative_to(roots).parts
               for term in ("seal","holdout","confirm","phase_check","phase-check")):
            continue
        with sqlite3.connect(db.as_uri() + "?mode=ro", uri=True) as conn:
            if not {"request_sha","unit_json"} <= {r[1] for r in conn.execute("PRAGMA table_info(samples)")}:
                continue
            matches = conn.execute(query, parameters).fetchall()
        for key, digest, allowed_uid in matches:
            path = db.parent / "visible" / key / "record.json"
            if not path.is_file():
                continue
            rec = READ(path)
            uid = rec["unit"]["root_id"]
            if uid != allowed_uid or uid not in roster:
                raise ValueError("SQLite UID and receipt UID disagree")
            if rec["reference_config_sha256"] != service:
                continue
            if digest != rec["request_sha256"] or READ(path.with_name("request.json")) != by_digest[digest]:
                raise ValueError("Exact development receipt is not bound to its request")
            hits[digest].append((uid, rec.get("started_unix", 0), str(path.relative_to(roots))))
    result = {}
    for key, request in jobs.items():
        matches = hits[sha(request)]
        if matches:
            uid = key[0]
            result[key] = min(matches, key=lambda r: (r[0] != uid, r[1], r[2]))[2]
    return result


def receipt(name, request, service):
    path = ROOT.parents[1] / name
    rec = READ(path)
    if (rec["reference_config_sha256"] != service or rec["request_sha256"] != sha(request)
            or READ(path.with_name("request.json")) != request):
        raise ValueError("Cached physical request or service changed")
    answer = READ(path.with_name("response.json"))["answer"] if rec["status"] == "OK" else None
    return {"status":rec["status"], "answer":answer, "request_sha256":rec["request_sha256"]}
