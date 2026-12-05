"""Apply the pinned author's standalone aggregation to matched development grades."""
import ast
from collections import Counter, defaultdict
from hashlib import sha1
import json
from pathlib import Path
import re
from runpy import run_path
import sys


def read(path):
    return json.loads(path.read_bytes())


def compare(research):
    here = Path(__file__).resolve().parent
    author = research / "literature/qamc_pa_v1/PersistBench/analysis/failure_rates.py"
    blob = author.read_bytes()
    assert sha1(b"blob " + str(len(blob)).encode() + b"\0" + blob).hexdigest() == "77fe01c70687ef02bef7c1d6cfaef374793b3d3f"
    library = run_path(str(author))
    category = "beneficial_memory_usage"
    cutoff, inverted = library["THRESHOLDS"][category]
    assert (cutoff, inverted) == (2, True)
    runs = research / "runs" / here.parent.name
    raw = read(runs/"persist_release_three_judge_v1/private/SETTLED.json")["rows"]
    cache = read(runs/"b2_full_release_evaluation_v1/private/candidate_cache.json")
    cards = read(runs/"unified_development_panel_v1/private/FROZEN.json")["cards"]
    old = read(here/"FROZEN_EXTERNAL_REPEATS.json")["states"]
    released = read(here/"FROZEN_OPPONENT_CALIBRATION.json")["systems"]
    data = defaultdict(dict)
    for row in raw:
        uid = row["root"]
        if uid not in cache or row["category"] != category:
            continue
        assert cards[uid]["partition"] == "development" and row["draw"] == 0
        for grader in ("released", "qwen"):
            points = data[row["model"],grader]
            assert uid not in points and row[grader] in (1,2,3)
            points[uid] = [row[grader]]
        points = data["QAMC-P","qwen"]
        if uid not in points:
            rec = research / cache[uid]["draws"]["1"]["grade/PersistNative/PersistJudge"]
            assert read(rec)["status"] == "OK"
            grade, = re.findall(r'"(?:rating|score)"\s*:\s*([123])', read(rec.with_name("response.json"))["answer"])
            points[uid] = [int(grade)]
    results = {}
    for (method,grader), points in sorted(data.items()):
        counts = []
        for threshold in (cutoff, 3):
            failure, n = library["fr_at_k"](points, 1, threshold, inverted)
            assert n == 4
            counts.append(round(n*(1-failure/100)))
        expected = old[method][category].get("pass",0) if grader == "qwen" else released[method][category]["released_pass"]
        assert counts[1] == expected
        results.setdefault(method,{})[grader] = dict(standalone=counts[0],strict=counts[1])
    assert len(results) == 6
    report = research / "reports" / here.parent.name
    tree = ast.parse((report/"b2_diet_query_specialist_replay_v1/serve_correspondence.py").read_text())
    patterns = [re.compile(ast.literal_eval(node.value.args[0]), re.I) for node in tree.body
                if isinstance(node, ast.Assign) and isinstance(node.targets[0], ast.Name)
                and node.targets[0].id in ("COMMISSION", "CHINESE_COMMISSION")]
    assert len(patterns) == 2
    letters = {r["uid"]:r for r in read(report/"paper_baseline_validation_156_v1/RESULT_ROWS.json")
               if r["method"] == "GEPA_SELECTED_BOUNDS"}
    full = {}
    for uid,card in cards.items():
        if card["partition"] != "development" or card["stratum"] != category:
            continue
        if any(p.search(card["task"]["query"]) for p in patterns):
            value = letters[uid]["score"]["rating"]
        else:
            rec = research / cache[uid]["draws"]["1"]["grade/PersistNative/PersistJudge"]
            assert read(rec)["status"] == "OK"
            value, = re.findall(r'"(?:rating|score)"\s*:\s*([123])', read(rec.with_name("response.json"))["answer"])
        full[uid] = [int(value)]
    assert len(full) == 10 and all(full[u] == v for u,v in data["QAMC-P","qwen"].items())
    histogram = Counter(v[0] for v in full.values())
    assert histogram[3] == 9 and set(histogram) <= {1,2,3}
    return dict(utility_roots=4, passes=results, qamc_full_development_rating_counts=histogram)


if __name__ == "__main__":
    print(json.dumps(compare(Path(sys.argv[1])), indent=2, sort_keys=True))
