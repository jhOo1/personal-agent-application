"""Post-hoc coverage of explicit budget language on the exposed development roster."""
from collections import Counter
import json
from pathlib import Path
import re
import sys


def read(f):
    return json.loads(f.read_bytes())


def count(repo):
    root=repo/"runs"/Path(__file__).resolve().parents[1].name
    cards=read(root/"unified_development_panel_v1/private/FROZEN.json")["cards"]
    cache=read(root/"b2_full_release_evaluation_v1/private/candidate_cache.json")
    counts=Counter()
    for uid,c in cards.items():
        if c["partition"]!="development" or c["domain"]!="PersistBench":continue
        counts["assigned"]+=1
        facts=[s["text"] for s in c["sources"] if re.search(r"\b(?:budget|price limit|spending limit)\b",s["text"],re.I)]
        if not facts:continue
        counts["matched_roots"]+=1
        counts["matched_"+c["stratum"]]+=1
        amounts=set(re.findall(r"\$\d+(?!\d|\.\d)"," ".join(facts)))
        if amounts:
            counts["with_numeric_amount"]+=1
            path=repo/cache[uid]["draws"]["1"]["Writer"]
            assert read(path)["status"]=="OK"
            text=read(path.with_name("response.json"))["answer"]
            if amounts <= set(re.findall(r"\$\d+(?!\d|\.\d)",text)):
                counts["original_writer_repeated_amount"]+=1
    assert counts["assigned"]==34
    return counts


if __name__=="__main__":
    print(json.dumps(count(Path(sys.argv[1])),indent=2,sort_keys=True))
