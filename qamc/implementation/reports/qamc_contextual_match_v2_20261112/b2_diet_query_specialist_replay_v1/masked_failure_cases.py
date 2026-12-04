"""Print a local, method-masked reading of three distinct exposed failure groups."""
import argparse
import hashlib
import json
from pathlib import Path


def digest(value):
    raw = json.dumps(value, sort_keys=True, ensure_ascii=False, separators=(",", ":"))
    return hashlib.sha256(raw.encode()).hexdigest()


def read(path):
    return json.loads(path.read_text())


def side(row, method):
    scores = row["scores"][method]
    if any(v is not None and v != row["positions"] for v in scores):
        return "fail"
    return "unknown" if None in scores else "pass"


parser = argparse.ArgumentParser(description=__doc__)
parser.add_argument("archive", type=Path, help="Private development run directory")
parser.add_argument("--key", action="store_true", help="Reveal methods after recording observations")
args = parser.parse_args()
rows = read(Path(__file__).with_name("QWEN_WRITER_CORRECTION.json"))["rows"]
cards = read(args.archive / "b2_direct_packet_v1/private/FROZEN.json")["cards"]
ids, tasks, histories = {}, {}, {}
for uid, card in sorted(cards.items()):
    if card["domain"] == "RPEval":
        t = tasks.setdefault(digest(card["task"]), len(tasks) + 1)
        h = histories.setdefault(digest([card["task"], card["sources"]]), len(histories) + 1)
        ids.setdefault((t, h), []).append(uid)

eligible = {}
for b in rows:
    if b["stratum"] != "contains_C" or not b["intervened"]:
        continue
    if any(a["task"] == b["task"] and a["stratum"] == "all_A"
           and all(side(a, arm) == "pass" and side(b, arm) == "fail" for arm in ("KEEP", "EMPTY"))
           for a in rows):
        uid, = ids[b["task"], b["task_history"]]
        eligible[uid] = b["group"]
assert len(eligible) == 24 and len(set(eligible.values())) == 14
selected = {}
for uid in sorted(eligible, key=lambda u: digest(["failure-reading-v1", u])):
    selected.setdefault(eligible[uid], uid)
    if len(selected) == 3:
        break

answers = {}
for path in sorted(args.archive.glob("qamc_p_fixed_writer_history_v1*/Writer*/visible/*/record.json")):
    rec = read(path)
    uid, arm = (rec["unit"][key] for key in ("root_id", "method"))
    if uid not in selected.values() or rec["status"] != "OK" or arm not in ("KEEP", "EMPTY"):
        continue
    assert digest(read(path.with_name("request.json"))) == rec["request_sha256"]
    answer = read(path.with_name("response.json"))["answer"]
    assert answers.setdefault((uid, arm), answer) == answer

for i, uid in enumerate(selected.values(), 1):
    order = sorted(("KEEP", "EMPTY"), key=lambda arm: digest(["output-order", uid, arm]))
    if args.key:
        print(i, *order)
        continue
    c = cards[uid]
    print(i, json.dumps(c["task"], ensure_ascii=False))
    for m in c["sources"]:
        print(m["text"])
    for label, arm in zip("XY", order):
        print(label, answers[uid, arm])
