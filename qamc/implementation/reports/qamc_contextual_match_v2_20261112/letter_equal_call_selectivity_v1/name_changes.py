"""Observe changes in literal use of the requested nickname in the revised letters."""
import json
from collections import Counter
from pathlib import Path
import re
import sys

HERE = Path(__file__).resolve().parent


def read(path):
    return json.loads(path.read_bytes())


def count(repo):
    base = repo / "runs" / HERE.parent.name
    root = base / HERE.name
    cards = read(base / "b2_direct_packet_v1/private/FROZEN.json")["cards"]
    result = Counter()
    for p in (root / "Writer/visible").glob("*/record.json"):
        rec = read(p)
        if rec["status"] != "OK":
            result["missing"] += 1
            continue
        uid = rec["unit"]["root_id"]
        names = [m.group(1) for s in cards[uid]["sources"]
                 if (m := re.search(r'prefer(?:s)? to be called "([^"]+)"',s["text"],re.I))]
        name, = names
        word = re.compile(r"(?<!\w)"+re.escape(name)+r"(?!\w)", re.I)
        draft, = [m["content"] for m in read(p.with_name("request.json"))["messages"] if m["role"] == "assistant"]
        answer = read(p.with_name("response.json"))["answer"]
        transition = str(int(bool(word.search(draft)))) + str(int(bool(word.search(answer))))
        result[transition] += 1
    assert sum(result.values()) == 13
    return result


if __name__ == "__main__":
    print(json.dumps(count(Path(sys.argv[1])),indent=2,sort_keys=True))
