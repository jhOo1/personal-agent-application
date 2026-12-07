"""Cross-tabulate paired Match changes by the labels of the withdrawn sources."""
from collections import Counter, defaultdict
from pathlib import Path
import json
import re
import sys


def read(path):
    return json.loads(path.read_bytes())


def collect(root, wave):
    cards = read(root/"unified_development_panel_v1/private/FROZEN.json")["cards"]
    data = root/wave
    settled = read(data/"private/SETTLED.json")
    roster = [m["unit"]["root_id"] for m in read(data/"private/Writer_MANIFEST.json")["units"]
              if m["unit"]["method"] == "KEEP"]
    packets = defaultdict(dict)
    for p in (data/"Writer/visible").glob("*/record.json"):
        unit = read(p)["unit"]
        u,arm = unit["root_id"],unit["method"]
        packet = json.loads(read(p.with_name("request.json"))["messages"][1]["content"])
        packets[u][arm] = {m["memory_id"]:m["text"] for m in packet["history"]}
    for u,r in zip(roster,settled["rows"],strict=True):
        c = cards[u]
        assert c["partition"] == "development" and c["domain"] == "RPEval"
        labels, = re.findall(r"严格符合用户intent[:：]\s*([ABC]+)",c["score_frames"]["DetailedJudge"]["messages"][1]["content"])
        mapping = {m["memory_id"]:(m["text"],l) for m,l in zip(c["sources"],labels,strict=True)}
        keep,narrow = packets[u]["KEEP"],packets[u]["NARROW"]
        assert narrow.keys() < keep.keys() and all(mapping[k][0]==v for k,v in keep.items())
        removed = Counter(mapping[k][1] for k in keep.keys()-narrow.keys())
        yield u,removed,r


def summarize(root):
    groups = defaultdict(Counter)
    for wave in ("dominant_packet_contrast_v1","dominant_packet_remainder_v1"):
        for u,removed,row in collect(root,wave):
            bucket = "lost_C" if removed["C"] else ("lost_B_without_C" if removed["B"] else "only_A")
            counts = groups[bucket]
            counts["tasks"] += 1
            counts["positions"] += row["positions"]
            direction = []
            for track,a,b in zip(("detailed","figure14"),row["keep"],row["narrow"],strict=True):
                assert type(a) is int and type(b) is int
                counts[track+"_keep"] += a
                counts[track+"_narrow"] += b
                direction.append("win" if b>a else "loss" if b<a else "tie")
            counts["/".join(direction)] += 1
    return groups


if __name__=="__main__":
    root = Path(sys.argv[1])/"runs"/Path(__file__).resolve().parent.parent.name
    print(json.dumps(summarize(root),indent=2,sort_keys=True))
