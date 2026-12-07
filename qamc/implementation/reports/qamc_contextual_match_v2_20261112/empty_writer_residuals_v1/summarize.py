"""Give matched and worst/best missing-score differences on every assignment."""
import json
from pathlib import Path

result = json.loads(Path(__file__).with_name("RESULTS.json").read_bytes())
for label, rows in (("all",result["rows"]),("other queries",[r for r in result["rows"] if not r["motivating"]]),
                    ("motivating query",[r for r in result["rows"] if r["motivating"]])):
    for i,track in enumerate(("Detailed","Figure 14")):
        pairs = [(r["PRIOR"][i],r["PRACTICE"][i],r["positions"]) for r in rows]
        good = [(a,b,n) for a,b,n in pairs if a is not None and b is not None]
        low = sum((b or 0)-(a if a is not None else n) for a,b,n in pairs)
        high = sum((n if b is None else b)-(a or 0) for a,b,n in pairs)
        print(label, track, len(good), sum(n for _,_,n in good), sum(a for a,_,_ in good),
              sum(b for _,b,_ in good),low,high)
