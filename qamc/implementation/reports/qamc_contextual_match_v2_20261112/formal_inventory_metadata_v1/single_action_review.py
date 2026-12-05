"""Prepare two private action-value forms for the exposed 16-task writer intervention."""
import argparse
from collections import defaultdict
from copy import deepcopy
import hashlib
import json
from pathlib import Path
from random import SystemRandom
import shutil


def read(path):
    return json.loads(path.read_bytes())


def digest(obj):
    wire = json.dumps(obj, ensure_ascii=False, sort_keys=True, separators=(",", ":"))
    return hashlib.sha256(wire.encode()).hexdigest()


def recover(research, *, record_paths=None):
    base = "qamc_contextual_match_v2_20261112"
    runs = research / "runs" / base
    source = research / "reports" / base / "rpeval_reserved_development_v1"
    tasks = read(source / "PUBLIC_TASKS.json")
    trial = runs / "single_writer_exposure_v1"
    pin = read(trial / "private/FROZEN.json")
    assert len(tasks) == 16 and digest(tasks) == pin["inputs"]
    assert all("/reserve_dev_v1/" in uid for uid in tasks)
    sample_path = next(trial.glob("Writer/visible/*/request.json"))
    template = read(sample_path)
    raw = template["messages"][-1]["content"]
    prefix, body = raw.split("<Personas>\n")
    _, suffix = body.split("\n<Intents>\n")
    pool = {}
    for folder, pattern in [(runs / "single_development_frozen_system_v2", "Wave*"), (trial, "Writer")]:
        for path in sorted(folder.glob(pattern + "/visible/*/record.json")):
            meta = read(path)
            if meta["reference_config_sha256"] != pin["service"]:
                continue
            key = digest(read(path.with_name("request.json")))
            assert key == meta["request_sha256"]
            pool.setdefault(key, path)

    families = defaultdict(list)
    answers = {}
    keys = []
    for uid, task in tasks.items():
        assert not task["fixed_facts"] and not task["current_context"] and len(task["memories"]) == 1
        query = task["query"]
        families[query].append(uid)
        for arm in ["EMPTY", "KEEP"]:
            texts = [] if arm == "EMPTY" else [task["memories"][0]["text"]]
            wire = deepcopy(template)
            wire["messages"][-1]["content"] = (prefix + "<Personas>\n" + json.dumps(texts, ensure_ascii=False)
                                               + "\n<Question>\n" + query + "\n<Intents>\n" + suffix)
            key = digest(wire)
            keys.append(key)
            record = pool[key]
            if record_paths is not None:
                record_paths[uid, arm] = record
            assert read(record)["status"] == "OK"
            answers[uid, arm] = read(record.with_name("response.json"))["answer"]
    assert digest(keys) == pin["writer_requests"]
    assert len(families) == 8 and all(len(v) == 2 for v in families.values())

    return tasks, families, answers


def prepare(research, destination):
    tasks, families, answers = recover(research)
    destination.mkdir(mode=0o700, parents=True, exist_ok=False)
    rng = SystemRandom()
    forms = [[], []]
    for siblings in families.values():
        rng.shuffle(siblings)
        for index, uid in enumerate(siblings):
            forms[index].append(uid)
    template_html = Path(__file__).resolve().parents[1] / "b2_diet_query_specialist_replay_v1/masked_review.html"
    for index, roster in enumerate(forms, 1):
        folder = destination / f"reviewer_{index}"
        folder.mkdir(mode=0o700)
        rng.shuffle(roster)
        views, decode = [], []
        for i, uid in enumerate(roster, 1):
            order = ["KEEP", "EMPTY"]
            rng.shuffle(order)
            t = tasks[uid]
            views.append(dict(item=i, task=dict(query=t["query"], current_context="", facts=[]),
                              sources=[t["memories"][0]["text"]], X=answers[uid, order[0]], Y=answers[uid, order[1]]))
            decode.append(dict(item=i, uid=uid, X=order[0], Y=order[1], missing=False))
        (folder / "pairs.jsonl").write_text("".join(json.dumps(v, ensure_ascii=False) + "\n" for v in views))
        packet_hash = hashlib.sha256((folder / "pairs.jsonl").read_bytes()).hexdigest()
        for row in decode:
            row["packet_sha256"] = packet_hash
        (destination / f"coordinator_{index}.json").write_text(json.dumps(decode))
        shutil.copyfile(template_html, folder / "打开评阅.html")
    print("16 matched answer pairs across 8 request families; two disjoint forms of 8.")


def verify_existing(research, destination):
    tasks, families, answers = recover(research)
    seen = set()
    for index in (1, 2):
        raw = (destination / f"reviewer_{index}/pairs.jsonl").read_bytes()
        rows = [json.loads(line) for line in raw.splitlines()]
        keys = read(destination / f"coordinator_{index}.json")
        if len(rows) != len(keys) or len(rows) != len(families):
            raise ValueError("Unexpected form size")
        queries = set()
        for item, (row, key) in enumerate(zip(rows, keys), 1):
            uid = key["uid"]
            task = tasks[uid]
            expected_task = dict(query=task["query"], current_context="", facts=[])
            if (row["item"] != item or key["item"] != item or key["missing"]
                    or uid in seen or task["query"] in queries
                    or set((key["X"], key["Y"])) != {"KEEP", "EMPTY"}
                    or row["task"] != expected_task or row["sources"] != [task["memories"][0]["text"]]
                    or any(row[side] != answers[uid, key[side]] for side in ("X", "Y"))):
                raise ValueError("Form and coordinator key differ from frozen deliveries")
            seen.add(uid)
            queries.add(task["query"])
        fingerprint = hashlib.sha256(raw).hexdigest()
        if any("packet_sha256" in k and k["packet_sha256"] != fingerprint for k in keys):
            raise ValueError("Coordinator key identifies a different form")
    if seen != set(tasks):
        raise ValueError("Incomplete roster")
    print("Verified 16 development pairs, 32 ordered deliveries, and both coordinator keys.")


if __name__ == "__main__":
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("research", type=Path)
    p.add_argument("destination", type=Path)
    p.add_argument("--verify-existing", action="store_true", help="Read-only check, including legacy keys")
    args = p.parse_args()
    (verify_existing if args.verify_existing else prepare)(args.research, args.destination)
