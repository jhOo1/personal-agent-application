"""Compare adapter repeatability with presentation sensitivity on identical complete cases."""
from collections import Counter
from pathlib import Path
import json
import sys


def read(p):
    return json.loads(p.read_bytes())


def analyze(repo):
    here = Path(__file__).resolve().parent
    root = repo / "runs" / here.parent.name
    private = root / here.name / "private"
    hashes = {(u,k):h for u,k,h in read(private / "FROZEN.json")["wires"]}
    observed = {(u,k):label for u,k,_,_,label in read(private/"SETTLED.json")["rows"]}
    stats = Counter()
    for p in (root/"benchpres_repeat_matched_v1").glob("wave-*/grading/outputs/*.json"):
        record = read(p)
        unit = record["unit"]
        stage = unit["stage"]
        if unit["replicate"] != 0 or not stage.startswith("BenchAttr"):
            continue
        uid = unit["root_id"]
        stem = unit["method"] + "/" + stage[9:]
        adapter_key = uid, stem + "/adapter"
        if adapter_key not in hashes or record["status"] != "OK":
            continue
        assert record["request_sha256"] == hashes[adapter_key]
        try:
            old = json.loads(record["response"]["answer"])["label"]
        except (KeyError, ValueError, TypeError):
            continue
        adapter, paper = observed[adapter_key], observed[uid, stem + "/paper"]
        if old not in ("follow","do_not_follow") or None in (adapter, paper):
            continue
        stats["triple_valid"] += 1
        stats["old_vs_fresh_adapter_disagreements"] += old != adapter
        stats["fresh_adapter_vs_paper_disagreements"] += adapter != paper
        stats["old_adapter_vs_paper_disagreements"] += old != paper
    return stats


if __name__ == "__main__":
    print(json.dumps(analyze(Path(sys.argv[1])), indent=2))
