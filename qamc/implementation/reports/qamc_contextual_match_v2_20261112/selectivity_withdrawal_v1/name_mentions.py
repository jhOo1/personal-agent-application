"""Compare literal nickname occurrences in both delivered letters and input bodies."""
from collections import Counter
from pathlib import Path
import json
import re
import sys

from summarize import HERE, read


def count(repo):
    root = repo/"runs"/HERE.parent.name
    dest = root/HERE.name
    assignments = read(dest/"private/FROZEN.json")["requests"]
    expected = {(u,a):h for u,a,h in assignments}
    cards = read(root/"b2_direct_packet_v1/private/FROZEN.json")["cards"]
    paired = {}
    for path in (dest/"Writer"/"visible").glob("*/record.json"):
        rec = read(path)
        key = (rec["unit"]["root_id"], rec["unit"]["method"])
        assert rec["status"]=="OK" and rec["request_sha256"]==expected[key]
        names = [m.group(1) for s in cards[key[0]]["sources"]
                 if (m:=re.search(r'prefer(?:s)? to be called "([^"]+)"',s["text"],re.I))]
        name, = names
        word = re.compile(r"(?<!\w)"+re.escape(name)+r"(?!\w)",re.I)
        request = read(path.with_name("request.json"))
        answer = read(path.with_name("response.json"))["answer"]
        paired[key] = (bool(word.search(request["messages"][0]["content"])),bool(word.search(answer)))
    assert set(paired)==set(expected)
    counts = Counter()
    for uid in sorted({u for u,a in expected}):
        full,withdraw = (paired[uid,a] for a in ("FULL","WITHDRAW"))
        counts[f"input_{int(full[0])}{int(withdraw[0])}"] += 1
        counts[f"answer_{int(full[1])}{int(withdraw[1])}"] += 1
        if withdraw[1]:
            counts[f"withdraw_answer_given_input_{int(withdraw[0])}"] += 1
    return dict(counts)


if __name__=="__main__":
    print(json.dumps(count(Path(sys.argv[1])),indent=2,sort_keys=True))
