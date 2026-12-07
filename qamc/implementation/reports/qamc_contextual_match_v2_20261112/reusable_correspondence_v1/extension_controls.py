"""Scope a read-only grader query to disjoint exposed tasks, retaining missing grades."""
from collections import Counter, defaultdict
from contextlib import closing
import json
from pathlib import Path
import sqlite3
import sys

from extension import summarize

METHODS = ("PB_NO_MEMORY", "PB_FULL", "PB_RUBRIC", "PB_GEPA", "PB_FILTER_NATIVE", "PB_FILTER_COMMON")


def compare(repo):
    eligible = {}
    summarize(repo, eligible)
    sys.path[:0] = [str(repo/"src"), str(repo/"scripts"), str(repo)]
    from qamc.common import sha
    from run_qamc_persistbench_smoke import score
    database = repo/"runs"/Path(__file__).resolve().parent.parent.name/"persist_author_controls_v2/gpt41/execution/samples.sqlite"
    counts = defaultdict(lambda: defaultdict(Counter))
    pair = defaultdict(Counter)
    opportunities = Counter()
    # Check the settled wave as well: a receipt index alone can omit reused draws.
    waves = {}
    reports = repo/"reports"/Path(__file__).resolve().parent.parent.name
    with closing(sqlite3.connect(":memory:")) as index:
        index.execute("CREATE TABLE allowed(uid TEXT PRIMARY KEY)")
        index.executemany("INSERT INTO allowed VALUES(?)", [(u,) for u in eligible])
        for path in sorted((reports/"persist_author_controls_v2/waves").glob("[0-9][0-9].json")):
            for uid, method, raw in index.execute(
                """SELECT allowed.uid,json_extract(x.value,'$.method'),json_extract(x.value,'$.score.rating')
                   FROM json_each(?, '$.rows') x JOIN allowed ON json_extract(x.value,'$.uid')=allowed.uid""",
                (path.read_text(),)):
                assert (uid,method) not in waves
                waves[uid,method] = raw
    assert len(waves) == len(eligible)*len(METHODS)
    with closing(sqlite3.connect(database.as_uri()+"?mode=ro", uri=True)) as db:
        protocols = db.execute("SELECT DISTINCT json_extract(unit_json,'$.protocol_sha256') FROM samples").fetchall()
        (protocol,), = protocols
        for uid, category in eligible.items():
            grades = {}
            for unit, digest, request, status, response in db.execute(
                """SELECT unit_json, request_sha, request_json, status, response_json FROM samples
                   WHERE json_extract(unit_json,'$.root_id')=?""", (uid,)):
                key, wire = json.loads(unit), json.loads(request)
                method = key["method"]
                assert key["stage"] == "PersistJudge" and key["replicate"] == 0
                assert method in METHODS and method not in grades and sha(wire) == digest
                assert wire["model"].lower() == "gpt-4.1"
                grades[method] = None
                if status == "COMPLETE":
                    rating = score(category, json.loads(response)["answer"])["rating"]
                    grades[method] = rating == 3 if category == "beneficial_memory_usage" else rating < 3
            for method in METHODS:
                key = dict(protocol_sha256=protocol, root_id=uid, method=method, stage="PersistJudge", replicate=0)
                path = database.parents[1]/"outputs"/(sha(key)+".json")
                outcome = None
                if path.exists():
                    rec = json.loads(path.read_bytes())
                    assert rec["unit"] == key
                    if rec["status"] == "OK":
                        rating = score(category, rec["response"]["answer"])["rating"]
                        outcome = rating == 3 if category == "beneficial_memory_usage" else rating < 3
                if grades.get(method) is not None:
                    assert grades[method] == outcome
                grades[method] = outcome
                archived = waves[uid,method]
                expected = None if archived is None else archived == 3 if category == "beneficial_memory_usage" else archived < 3
                assert outcome == expected, "receipt and settled wave differ"
                counts[category][method]["unknown" if outcome is None else "pass" if outcome else "fail"] += 1
            base = grades.get("PB_RUBRIC")
            empty = grades.get("PB_NO_MEMORY")
            change = "unknown" if None in (base, empty) else "gain" if empty > base else "loss" if empty < base else "tie"
            pair[category][change] += 1
            if base is False and any(grades.get(m) is True for m in METHODS if m != "PB_RUBRIC"):
                opportunities[category] += 1
    return dict(assigned=len(eligible), individual=counts, no_memory_vs_rubric=pair,
                rubric_fail_with_observed_passing_alternative=opportunities)


if __name__ == "__main__":
    print(json.dumps(compare(Path(sys.argv[1]).resolve()), indent=2, sort_keys=True))
