"""Read archived deployments on the registered development IDs and verify Qwen grader receipts."""
from collections import Counter, defaultdict
from copy import deepcopy
from pathlib import Path
import json
import sqlite3
import sys

HERE = Path(__file__).resolve().parent
REPO = HERE.parents[2]
RUNS = REPO / "runs" / HERE.parent.name
sys.path[:0] = [str(REPO / path) for path in ("src", "scripts", ".")]
from qamc.common import sha
from run_qamc_persistbench_smoke import score

PARENT = "b2_direct_packet_v1"
EXPOSURE = "persist_exposure_fr3_v1"
CROSS = "persist_selected_crossjudge_fr3_v1"
METHODS = ("SELECTED", "RUBRIC")
BU = "beneficial_memory_usage"


def read(path):
    return json.loads(path.read_text())


def check(condition, message):
    if not condition:
        raise ValueError(message)


def replace_delivery(request, old, new):
    wire = deepcopy(request)
    message = wire["messages"][-1]
    marker = "<response>\n" + old + "\n</response>"
    check(message["role"] == "user" and message["content"].count(marker) == 1, "Ambiguous native grade wire")
    message["content"] = message["content"].replace(marker, "<response>\n" + new + "\n</response>")
    return wire


def extract():
    registration = read(HERE / "REGISTRATION.json")
    parent = RUNS / PARENT / "private"
    frozen = read(parent / "FROZEN.json")
    settled = read(parent / "SETTLED.json")
    check(sha(frozen) == registration["parent_freeze"] == settled["freeze"], "Wrong panel")
    check(len(frozen["cards"]) == 216, "Wrong development population")
    cards = {u:c for u,c in frozen["cards"].items() if c["domain"] == "PersistBench"}
    check(Counter(c["stratum"] for c in cards.values()) == registration["strata"], "Wrong roster")
    rows = {(r["uid"],r["method"]):r for r in settled["rows"] if r["uid"] in cards}
    templates = {}
    for item in read(parent / "PersistNative_MANIFEST.json")["units"]:
        u = item["unit"]["root_id"]
        if u in cards:
            arm = item["unit"]["method"].split("/")[0]
            wire = item["request"]
            check(wire["model"] == "qwen3.8-flash" and wire["max_tokens"] == 8192, "Wrong grader")
            anchor = rows[u,arm]["answer"]
            if u in templates:
                old_wire, old_answer = templates[u]
                check(replace_delivery(old_wire, old_answer, anchor) == wire, "Different templates")
            templates[u] = wire, anchor
    check(templates.keys() == cards.keys(), "Missing grading template")
    reference = RUNS / CROSS
    cross = read(reference / "private/RESULTS.json")
    logical = {(r["uid"],r["arm"],r["repeat"]):r for r in cross["rows"] if r["uid"] in cards}
    physical = {r["request_sha256"]:r for r in cross["ledger"]}
    database = reference / "Judge/samples.sqlite"
    outcomes = {}
    statuses = defaultdict(Counter)
    service = Counter()
    with sqlite3.connect(database.resolve().as_uri()+"?mode=ro", uri=True) as conn:
        for path in sorted((RUNS / EXPOSURE).glob("*_SETTLED.json")):
            for row in read(path)["rows"]:
                u = row["uid"]
                if u not in cards:
                    continue
                track = cards[u]["stratum"]
                for arm in METHODS:
                    key = u,arm,row["repeat"]
                    result = logical[key]
                    check(key not in outcomes and track == result["track"] == row["track"], "Duplicate or changed slot")
                    actor = row["methods"][arm]["actor"]
                    statuses[track,arm][actor["status"]] += 1
                    rating = None
                    if actor["status"] == "OK":
                        template, anchor = templates[u]
                        expected = replace_delivery(template, anchor, actor["answer"])
                        digest = sha(expected)
                        check(digest == result["wire"], "Grading wire mismatch")
                        matches = conn.execute("select request_json,status,response_json from samples where request_sha=?",
                                               (digest,)).fetchall()
                        check(len(matches) == 1, "Ambiguous grader draw")
                        body, status, response = matches[0]
                        check(json.loads(body) == expected and status == "COMPLETE" and physical[digest]["status"] == "OK",
                              "Wrong retained grading receipt")
                        try:
                            rating = score(track,json.loads(response)["answer"])["rating"]
                        except (ValueError, KeyError, TypeError):
                            statuses[track,arm]["grade_parse_unknown"] += 1
                        service[physical[digest]["reference_config_sha256"]] += 1
                    else:
                        check(not actor.get("answer") and result["wire"] is None, "Unexpected grade for missing answer")
                    check(rating == result["qwen"], "Rating differs from settlement")
                    outcomes[key] = None if rating is None else rating == 3 if track == BU else rating < 3
    expected_keys = {(u,a,d) for u,c in cards.items() for a in METHODS
                     for d in ((1,) if c["stratum"] == BU else (1,2,3))}
    check(expected_keys == outcomes.keys() == logical.keys(), "Missing assignment")
    prefixes = {}
    tables = {}
    for track,count in registration["strata"].items():
        tables[track] = {}
        for arm in METHODS:
            cells = {}
            for k in ((1,) if track == BU else (1,2,3)):
                counts = Counter()
                for u,c in cards.items():
                    if c["stratum"] == track:
                        draws = [outcomes[u,arm,d] for d in range(1,k+1)]
                        state = "fail" if False in draws else "unknown" if None in draws else "pass"
                        prefixes[u,arm,k] = state
                        counts[state] += 1
                cells[str(k)] = {s:counts[s] for s in ("pass","fail","unknown")}
                cells[str(k)]["failure_bounds"] = [counts["fail"], count-counts["pass"]]
            tables[track][arm] = {"metrics":cells,"delivery_and_grade_status":dict(statuses[track,arm])}
    report = {"assigned_slots":len(outcomes),"matched_grade_receipts":sum(service.values()),
            "grader_service_reference_counts":service,"candidate_service_reference":registration["service"],
            "parent_freeze":sha(frozen),"tables":tables,"new_calls":0}
    return report, prefixes


def root_statuses():
    """Return (uid, arm, k) -> pass/fail/unknown for private paired analysis."""
    return extract()[1]


if __name__ == "__main__":
    print(json.dumps(extract()[0],ensure_ascii=False,indent=2,sort_keys=True))
