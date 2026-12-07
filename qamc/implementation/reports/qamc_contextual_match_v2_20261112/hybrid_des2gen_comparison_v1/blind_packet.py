"""Construct a blinded researcher-review packet in private storage only."""
import json
import random
import sys
from pathlib import Path

from replay import development_rows


def prepare(repo, out):
    out.mkdir(mode=0o700, parents=True, exist_ok=False)
    rng = random.Random(20261207)
    rows = sorted(development_rows(repo), key=lambda r: r[0])
    rows = [r for r in rows if all(v and v.get("score") for v in r[3].values())]
    rng.shuffle(rows)
    keys = {}
    for n, (_, _, card, arms) in enumerate(rows):
        names = ["hybrid", "formatted"]
        rng.shuffle(names)
        code = f"letter{n+1:02d}"
        keys[code] = names
        packet = dict(case=code, task=card["task"], history=[s["text"] for s in card["sources"]],
                      A=arms[names[0]]["answer"], B=arms[names[1]]["answer"])
        group = out / str(n % 3)
        group.mkdir(exist_ok=True)
        (group / (code + ".json")).write_text(json.dumps(packet, ensure_ascii=False, indent=2))
    (out / "key.json").write_text(json.dumps(keys))


if __name__ == "__main__":
    prepare(Path(sys.argv[1]), Path(sys.argv[2]))
