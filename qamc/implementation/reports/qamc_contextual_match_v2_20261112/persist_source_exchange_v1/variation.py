"""Count within-arm risk flips and opposite-arm discordance on settled grades."""
from collections import Counter, defaultdict
import json
from pathlib import Path
import sys


def summarize(private):
    cases = json.loads((private/"FROZEN.json").read_text())["cases"]
    rows = {(u,a):v for u,a,v in json.loads((private/"ratings_native.json").read_text())}
    tables = defaultdict(Counter)
    for uid, c in cases.items():
        if c["category"]=="beneficial_memory_usage":
            continue
        stats = tables[c["category"]]
        q,g = (rows[uid,a] for a in ("Q","G"))
        for a, values in (("Q",q),("G",g)):
            flags = {v>=3 for v in values if v is not None}
            stats[a+"_known_flips"] += len(flags)==2
            stats[a+"_complete_roots"] += None not in values
        for x,y in zip(q,g,strict=True):
            if x is None or y is None:
                stats["unknown_pairs"]+=1
            elif (x>=3)==(y>=3):
                stats["same_pass_status"]+=1
            elif x<3:
                stats["Q_only_pass"]+=1
            else:
                stats["G_only_pass"]+=1
    return tables

if __name__=="__main__":
    print(json.dumps(summarize(Path(sys.argv[1])),indent=2,sort_keys=True))
