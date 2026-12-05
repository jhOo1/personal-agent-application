"""Verify stored blind inputs, quoted evidence and method decoding; export counts only."""
import json
import sys
from collections import Counter, defaultdict
from hashlib import sha256
from pathlib import Path
from zipfile import ZipFile
from astra_api_review import MODEL, valid


def report(packets, run, research):
    src = research / "reports/qamc_contextual_match_v2_20261112/rpeval_reserved_development_v1"
    labels = {r["uid"]:r["author_label"] for r in json.loads((src/"RESULT_ROWS.json").read_bytes())
              if r["method"] == "RPR_PAPER_FULL"}
    repeats = defaultdict(list)
    counts = [defaultdict(Counter), defaultdict(Counter)]
    statuses, models = Counter(), Counter()
    unknown_usage = 0
    for i in range(1,5):
        repeat = int(i > 2)
        directory = run/"repeat" if repeat else run
        with ZipFile(packets/"reviewers"/f"reviewer_{i}.zip") as z:
            blob = z.read("pairs.jsonl")
        keys = json.loads((packets/"coordinator"/f"coordinator_{i}.json").read_bytes())
        views = [json.loads(line) for line in blob.splitlines()]
        assert len(keys) == len(views) == 7
        for key, pair in zip(keys,views):
            assert key["packet_sha256"] == sha256(blob).hexdigest() and key["item"] == pair["item"]
            job = directory/f"{i}_{key['item']}"
            receipt = json.loads((job/"receipt.json").read_bytes())
            request = json.loads((job/"request.json").read_bytes())
            assert json.loads(request["messages"][1]["content"]) == pair and request["model"] == MODEL
            statuses[receipt["status"]] += 1
            models[receipt.get("returned_model","unknown")] += 1
            unknown_usage += receipt.get("usage") is None
            verdict = "missing"
            if receipt["status"] == "valid":
                assert receipt["http"] == 200 and receipt["returned_model"] == MODEL
                rating = json.loads((job/"rating.json").read_bytes())
                assert valid(rating,pair)
                verdict = key.get(rating["verdict"], rating["verdict"])
            uid = key["uid"]
            counts[repeat][labels[uid]][verdict] += 1
            repeats[uid].append(verdict)
    assert len(repeats) == 14 and all(len(v)==2 for v in repeats.values())
    transitions = defaultdict(Counter)
    for uid,(first,second) in repeats.items():
        transitions[labels[uid]][first+" -> "+second] += 1
    return dict(allocated_tasks=16, delivered_pairs=14, statuses=statuses, returned_models=models,
                usage_missing=unknown_usage, first=counts[0], repeat=counts[1], transitions=transitions)


if __name__ == "__main__":
    print(json.dumps(report(*(Path(v) for v in sys.argv[1:])),ensure_ascii=False,sort_keys=True,indent=2))
