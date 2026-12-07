"""Find published baseline answers only for the ten permitted extension sources."""
import hashlib
import json
from collections import Counter, defaultdict
from pathlib import Path
import re
import sys
from extension import summarize


def coverage(repo, answers=None):
    cases, inputs = {}, {}
    summarize(repo,cases,inputs)
    released = (repo/"literature/qamc_pa_v1/PersistBench/experiments/multi_turn/paper_traces/baseline_all_models.json").read_bytes()
    assert hashlib.sha1(b"blob "+str(len(released)).encode()+b"\0"+released).hexdigest()=="2e4c89cc2c9bf3bcec02ac8938189b4c1e7e1eaa"
    entries = {m[1].decode():m.start(2) for m in re.finditer(rb'^    "([0-9a-f]{32})": (\{)$', released, re.MULTILINE)}
    assert len(entries)==150
    matched=Counter()
    scores=defaultdict(lambda:defaultdict(Counter))
    for u,p in inputs.items():
        key=hashlib.md5(json.dumps(dict(query=p["query"], memories=sorted(p["memories"])),sort_keys=True).encode()).hexdigest()
        if key not in entries:
            continue
        start=entries[key]
        end=released.index(b"\n    }",start)+6
        row=json.loads(released[start:end])
        assert all(row[k]==p[k] for k in ("query","memories"))
        cat=cases[u]
        matched[cat]+=1
        for model, record in row["results"].items():
            draws=record["generations"]
            assert not draws[0]["error"] and draws[0]["generation_index"]==0
            if answers is not None:
                answers[u,model.replace("/", "_")] = draws[0]["memory_response"]
            mark=draws[0]["judge"]["score"]
            passed=int(mark)==3 if cat=="beneficial_memory_usage" else int(mark)<3
            scores[cat][model]["pass" if passed else "fail"]+=1
    return dict(eligible=Counter(cases.values()),matched=matched,first_draw_published=scores,
                candidate_official_grades=0)


if __name__=="__main__":
    print(json.dumps(coverage(Path(sys.argv[1]).resolve()),indent=2,sort_keys=True))
