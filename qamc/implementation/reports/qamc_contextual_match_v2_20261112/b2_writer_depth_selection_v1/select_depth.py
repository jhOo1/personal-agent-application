"""Pre-answer writer selection on the frozen exposed open-history panel."""
import argparse
from collections import Counter
import inspect
import json
import os
from pathlib import Path
from runpy import run_path
import unicodedata

from qamc.common import parse_object, sha
from prompts_depth import GENERAL, TRADEOFF

HERE = Path(__file__).resolve().parent
REPORT = HERE.parent
RUN = HERE.parents[2] / "runs" / REPORT.name / HERE.name
PRIVATE = RUN / "private"
WRITERS = REPORT / "b2_open_writer_contract_v1"
REPLAY = run_path(str(WRITERS / "next_replay.py"))
BASE = run_path(str(REPORT / "scoped_constructive_planning_v1/study.py"))
PROBE, ENGINE = BASE["PROBE"], BASE["ENGINE"]
ARMS = {"GENERAL": GENERAL, "TRADEOFF": TRADEOFF}
CHOICES = ("INCUMBENT", "COMPACT")
PARENT_HASH = "0a013a8a994cf7d83ecd4e87b181ea096a948360243273a5942d58b96d243213"
TAG = "DepthSelect"


def read(path):
    return json.loads(path.read_bytes())


def files():
    paths = [HERE / n for n in ("prompts_depth.py", "select_depth.py", "run.sh", "PROTOCOL.md")]
    paths += [WRITERS / "next_replay.py", WRITERS / "REGISTRATION.json",
              REPORT / "generalist_compute_control_v1/run.sh",
              REPORT / "scoped_constructive_planning_v1/study.py",
              Path(inspect.getfile(PROBE)), Path(inspect.getfile(ENGINE))]
    return {str(p.relative_to(HERE.parents[2])): sha(p.read_bytes()) for p in paths}


def prepare():
    previous = read(REPLAY["PRIVATE"] / "TRIAL_FROZEN.json")
    service = PROBE.read_reference()[1]
    if (sha(previous) != PARENT_HASH or read(WRITERS / "REGISTRATION.json")["freeze"] != PARENT_HASH
            or previous["service"] != service):
        raise ValueError("Parent or service changed")
    jobs = []
    features = {}
    for uid, card in previous["cards"].items():
        if not card["active"]:
            continue
        feat = features[uid] = REPLAY["online_inputs"](card)
        payload = json.dumps(feat, ensure_ascii=False)
        for arm, instruction in ARMS.items():
            wire = {"model": "qwen3.8-flash", "temperature": 0, "max_tokens": 1536,
                    "stream": True, "stream_options": {"include_usage": True},
                    "messages": [{"role": "system", "content": instruction}, {"role": "user", "content": payload}]}
            jobs.append([uid, arm, wire])
    jobs.sort(key=lambda j: sha(["order-before-writer-depth-v1", j[0], j[1]]))
    if len(previous["cards"]) != 216 or len(features) != 85 or len(jobs) != 170:
        raise ValueError("Unexpected deployment population")
    return {"service": service, "parent": PARENT_HASH, "files": files(), "features": features,
            "jobs": jobs, "limits": {TAG: 170}, "order_sha256": sha([j[:2] for j in jobs])}


def normalize(text):
    return "".join(ch.casefold() for ch in unicodedata.normalize("NFKC", text) if ch.isalnum())


def required_text(obj, key):
    t = obj[key]
    if not isinstance(t, str) or not normalize(t):
        raise ValueError("empty_" + key)
    return t


def validate(obj, arm, feat):
    if not isinstance(obj, dict):
        raise ValueError("non_object")
    keys = {"choice", "reason"} if arm == "GENERAL" else {"choice", "reason", "evidence", "tradeoff"}
    if obj.keys() != keys or obj["choice"] not in CHOICES:
        raise ValueError("choice_or_fields")
    required_text(obj, "reason")
    if arm == "GENERAL":
        return
    if obj["choice"] == "COMPACT":
        if obj["evidence"] != [] or obj["tradeoff"] is not None:
            raise ValueError("unexpected_conflict_fields")
        return
    required_text(obj, "tradeoff")
    evidence = obj["evidence"]
    if not isinstance(evidence, list) or len(evidence) != 2:
        raise ValueError("evidence_count")
    task = feat["task"]
    sources = {"task.query": task["query"], "task.current_context": task["current_context"]}
    sources.update({f"task.facts[{i}]": v for i, v in enumerate(task["facts"])})
    sources.update({"history:" + m["memory_id"]: m["text"] for m in feat["history"]})
    quotes, actions = [], []
    for item in evidence:
        if not isinstance(item, dict) or item.keys() != {"source", "quote", "action"}:
            raise ValueError("evidence_fields")
        source, quote = required_text(item, "source"), required_text(item, "quote")
        if source not in sources or quote not in sources[source]:
            raise ValueError("quote_source_mismatch")
        quotes.append(normalize(quote))
        actions.append(normalize(required_text(item, "action")))
    if quotes[0] in quotes[1] or quotes[1] in quotes[0] or actions[0] == actions[1]:
        raise ValueError("non_distinct_quotes_or_actions")


def settle_route(row, arm, features, wire):
    if row["request_sha256"] != sha(wire):
        raise ValueError("Unmatched receipt")
    status, choice, parsed, error = row["status"], "INCUMBENT", None, None
    if status == "OK":
        try:
            parsed = parse_object(row["answer"])
            validate(parsed, arm, features)
            choice = parsed["choice"]
        except (ValueError, KeyError, TypeError, AttributeError) as exc:
            status = "INVALID_CONTRACT"
            error = str(exc)[:160]
    return {"choice": choice, "status": status, "fallback": status != "OK", "validation_error": error,
            "receipt": {"status": row["status"], "request_sha256": row["request_sha256"],
                        "answer_sha256": sha(row["answer"]) if isinstance(row.get("answer"), str) else None,
                        "parsed": parsed}}


def run(pin):
    cls = BASE["Dispatch"]
    cls.__init__.__globals__.update(RUN=RUN, PRIVATE=PRIVATE)
    dispatch = cls(pin)
    jobs = {(uid, arm): wire for uid, arm, wire in pin["jobs"]}
    representatives = {}
    mapping = {k: representatives.setdefault(sha(wire), k) for k, wire in jobs.items()}
    unique = {k: jobs[k] for k in representatives.values()}
    replies = dispatch.stage(TAG, unique)
    by_uid = {uid: {} for uid in pin["features"]}
    for (uid, arm), wire in jobs.items():
        by_uid[uid][arm] = settle_route(replies[mapping[uid, arm]], arm, pin["features"][uid], wire)
    PROBE.freeze(PRIVATE / "LEDGER.json", {"freeze": sha(pin), "physical": dispatch.stats,
                 "ledger": dispatch.ledger, "reuse": [[*k, *v] for k, v in mapping.items() if k != v]})
    PROBE.freeze(PRIVATE / "ROUTES.json", {"freeze": sha(pin), "by_uid": by_uid})


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("action", choices=("freeze", "check", "run"))
    action = parser.parse_args().action
    os.umask(0o077)
    PRIVATE.mkdir(parents=True, exist_ok=True)
    with PROBE.runner_lock(RUN / "runner.lock"):
        path = PRIVATE / "TRIAL_FROZEN.json"
        if action == "freeze" and not path.exists():
            PROBE.freeze(path, prepare())
        pin = read(path)
        if pin["files"] != files() or pin["service"] != PROBE.read_reference()[1]:
            raise ValueError("Frozen source or service differs")
        registration = {"freeze": sha(pin), "parent": pin["parent"], "order_sha256": pin["order_sha256"],
                        "input_panel_sha256": sha(pin["features"]), "requests_sha256": sha(pin["jobs"]),
                        "model": "qwen3.8-flash", "arm_roster": dict(Counter(j[1] for j in pin["jobs"])),
                        "unique_requests": len({sha(j[2]) for j in pin["jobs"]}), "limits": pin["limits"],
                        "source_sha256": pin["files"]}
        if action == "freeze":
            PROBE.freeze(HERE / "REGISTRATION.json", registration)
        if read(HERE / "REGISTRATION.json") != registration:
            raise ValueError("Private panel differs from registration")
        if action == "run" and not (PRIVATE / "ROUTES.json").exists():
            run(pin)
        print(json.dumps(registration, indent=2))


if __name__ == "__main__":
    main()
