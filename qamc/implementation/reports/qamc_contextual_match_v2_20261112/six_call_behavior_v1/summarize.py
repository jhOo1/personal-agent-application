"""Aggregate two blinded model reviews; never export private response or preference text."""
import json
import sys
from pathlib import Path
from collections import Counter

private = Path(sys.argv[1])
def read(name):
    return json.loads((private / name).read_bytes())

packet = read("packet.json")
key = read("key.json")
roles = {(p["id"], pref["pos"]): pref["role"] for p in packet for pref in p["prefs"]}
assert Counter(roles.values()) == {"B":7,"C":18} and len(key) == len(packet) == 12

readers = []
for filename in ("review1.json", "review2.json"):
    ratings = {}
    for row in read(filename):
        k = row["id"],row["pos"]
        side = key[row["id"]]
        other = "Y" if side == "X" else "X"
        assert k not in ratings and row["why"].strip()
        values = row[side],row[other]
        assert all(value in ("P","U","F") for value in values)
        ratings[k] = values
    assert ratings.keys() == roles.keys()
    readers.append(ratings)

summary = {}
for role in ("B","C"):
    subset = [k for k in roles if roles[k]==role]
    by_reader = []
    for rates in readers:
        by_reader.append(dict(qamc=Counter(rates[k][0] for k in subset),
                              selected=Counter(rates[k][1] for k in subset),
                              pairs=Counter("/".join(rates[k]) for k in subset)))
    agreement = Counter("/".join(readers[0][k]) if readers[0][k]==readers[1][k] else "disagree"
                        for k in subset)
    summary[role]=dict(positions=len(subset),readers=by_reader,pair_agreement=agreement)
exposure = read("exposure.json")
summary["agreed_C_discordance"] = dict(Counter(
    "/".join(readers[0][k]) + (" source_present" if exposure[k[0]][str(k[1])] else " source_absent")
    for k, role in roles.items() if role=="C" and readers[0][k]==readers[1][k]
    and set(readers[0][k])=={"P","F"}))
print(json.dumps(summary,indent=2))
