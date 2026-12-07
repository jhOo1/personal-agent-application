"""Summarize anonymized common-denominator scores without opening raw cases."""
from collections import Counter
import json
from pathlib import Path

data = json.loads((Path(__file__).with_name("BRANCH_RESULT.json")).read_text())
methods = ("incumbent", "ordinary", "branch")
for stratum in ("contains_C", "B_only", "all_A"):
    assigned = [r for r in data["rows"] if r["stratum"] == stratum]
    common = [r for r in assigned if all("match" in r["arms"][a] for a in methods)]
    print(stratum, "assigned/common", len(assigned), len(common),
          "positions", sum(r["positions"] for r in common))
    for arm in methods:
        totals = Counter(r["arms"][arm]["status"] for r in assigned)
        print(arm, "matches", sum(r["arms"][arm]["match"] for r in common),
              "full", sum(r["arms"][arm].get("full") is True for r in common),
              "missing_full", sum(r["arms"][arm].get("full") is None for r in common), dict(totals))
        if stratum == "contains_C":
            print("incumbent->arm relaxed", dict(Counter(
                (r["arms"]["incumbent"].get("relaxed"), r["arms"][arm].get("relaxed")) for r in assigned)))
print("new calls", data["calls"], "tokens", data["tokens"], "unknown usage", data["unknown_usage"])
