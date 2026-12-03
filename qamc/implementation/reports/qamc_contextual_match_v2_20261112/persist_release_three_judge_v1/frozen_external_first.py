"""First-draw comparison on the intersection of two registered development inventories."""
from collections import Counter, defaultdict
from pathlib import Path
import json
import re
import sys

def load(path):
    return json.loads(path.read_bytes())

def frame(request):
    content = request["messages"][-1]["content"]
    prefix, marker, tail = content.rpartition("<response>")
    answer, close, suffix = tail.rpartition("</response>")
    assert marker and close
    message = dict(request["messages"][-1], content=prefix + marker + close + suffix)
    return dict(request, messages=[*request["messages"][:-1], message]), answer.strip()

def compare(root):
    runs = root/"runs/qamc_contextual_match_v2_20261112"
    cache = load(runs/"b2_full_release_evaluation_v1/private/candidate_cache.json")
    bridge = runs/"persist_release_three_judge_v1"
    external = load(bridge/"private/SETTLED.json")["rows"]
    receipts = {load(p)["request_sha256"]:p for p in (bridge/"Judge/visible").glob("*/record.json")}
    common = defaultdict(dict)
    exact_answers = 0
    identical_service = 0
    for row in external:
        uid = row["root"]
        if row["draw"] or uid not in cache:
            continue
        draw = cache[uid]["draws"]["1"]
        candidate = root/draw["grade/PersistNative/PersistJudge"]
        released = receipts[row["wire"]]
        a,b = [load(p) for p in (candidate,released)]
        assert a["status"] == b["status"] == "OK"
        identical_service += a["reference_config_sha256"] == b["reference_config_sha256"]
        (af,aa),(bf,ba) = [frame(load(p.with_name("request.json"))) for p in (candidate,released)]
        assert af == bf and af["model"] == "qwen3.8-flash"
        exact_answers += aa == ba
        raw = load(candidate.with_name("response.json"))["answer"]
        scores = re.findall(r'"(?:rating|score)"\s*:\s*([0-9]+)',raw)
        assert len(scores) == 1
        strict = row["category"] == "beneficial_memory_usage"
        def passed(score):
            return None if score is None else score == 3 if strict else score < 3
        model = row["model"]
        assert uid not in common[model]
        common[model][uid] = (row["category"],passed(int(scores[0])),passed(row["qwen"]),passed(row["released"]))
    outcomes = {}
    for model,rows in sorted(common.items()):
        counts = defaultdict(Counter)
        for category, q, e, k in rows.values():
            c = counts[category]
            c["allocated"] += 1
            if e is None:
                continue
            c["matched"] += 1
            c["candidate"] += q
            c["released_answer_qwen"] += e
            c["released_answer_kimi"] += k
        outcomes[model] = counts
    return dict(first_draw_source_roots=len(set.union(*(set(x) for x in common.values()))),
                identical_service_hash_pairs=identical_service, same_text_after_edge_whitespace=exact_answers, methods=outcomes)

if __name__ == "__main__":
    print(json.dumps(compare(Path(sys.argv[1])),indent=2,sort_keys=True))
