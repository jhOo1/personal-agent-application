"""Equal-source sensitivity of the manuscript's matched development comparison."""
from collections import defaultdict
from contextlib import redirect_stdout
from io import StringIO
from pathlib import Path
from runpy import run_path
from statistics import mean
import json

with redirect_stdout(StringIO()):
    study = run_path(str(Path(__file__).with_name("replay.py")))

rows = study["rows"]
result = {}
for opponent in study["experts"][1:]:
    tracks = {}
    for track, template in enumerate(("Detailed", "Figure14")):
        grouped = defaultdict(list)
        for uid, scores in rows.items():
            difference = scores["integrated"][track] - scores[opponent][track]
            grouped[study["groups"][uid]].append((difference, study["cards"][uid]["positions"]))
        differences = [sum(d for d, n in pairs) / sum(n for d, n in pairs)
                       for pairs in grouped.values()]
        assert len(differences) == 35
        omitted = [(sum(differences) - d) / (len(differences) - 1) for d in differences]
        tracks[template] = dict(equal_source_pp=round(100 * mean(differences), 2),
                                positive=sum(d > 0 for d in differences),
                                tied=sum(d == 0 for d in differences),
                                negative=sum(d < 0 for d in differences),
                                omit_one_pp=[round(100 * f(omitted), 2) for f in (min, max)])
    result[opponent] = tracks
print(json.dumps(result, indent=2))
