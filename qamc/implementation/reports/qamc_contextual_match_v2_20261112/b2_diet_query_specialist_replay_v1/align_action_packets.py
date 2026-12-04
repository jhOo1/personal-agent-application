"""Bind reviewer sides to sampled writer receipts and original development source positions."""
import argparse
from collections import Counter, defaultdict
import hashlib
import json
import os
from pathlib import Path


def load(path):
    return json.loads(path.read_bytes())


def digest(data):
    b = json.dumps(data, ensure_ascii=False, sort_keys=True, separators=(",", ":")).encode()
    return hashlib.sha256(b).hexdigest()


def align(runs, pairs_path, key_path):
    cards = load(runs / "b2_direct_packet_v1/private/FROZEN.json")["cards"]
    pairs = [json.loads(line) for line in pairs_path.read_text().splitlines()]
    keys = {row["item"]: row for row in load(key_path)}
    assert len(keys) == 58 and len(pairs) == 56
    assert {p["item"] for p in pairs} == {i for i,k in keys.items() if not k["missing"]}
    receipts = {}
    for name in ("qamc_p_fixed_writer_history_v1", "qamc_p_fixed_writer_history_v1_independent"):
        for path in (runs / name).glob("Writer*/visible/*/record.json"):
            meta = load(path)
            key = meta["unit"]["root_id"], meta["unit"]["method"]
            assert key not in receipts
            receipts[key] = path
    # Compare all 116 wires, including those whose outputs were missing.
    signature = []
    for uid in sorted(k["uid"] for k in keys.values()):
        hashes = [digest(load(receipts[uid, arm].with_name("request.json"))) for arm in ("KEEP", "EMPTY")]
        signature.append([uid, *hashes])
    expected = "25f1079e8078c853e1310677fe4537af7921b4d439edf04a3d2c30c15a7df24c"
    assert len(receipts) == 116 and digest(signature) == expected
    result = []
    counts = defaultdict(Counter)
    for p in pairs:
        k = keys[p["item"]]
        uid = k["uid"]
        card = cards[uid]
        assert p["task"] == card["task"] and p["sources"] == [s["text"] for s in card["sources"]]
        sources = {s["memory_id"]: (i,s["text"]) for i,s in enumerate(card["sources"],1)}
        assert len(sources) == len(card["sources"])
        entry = {"item": p["item"]}
        keep = []
        for side in ("X","Y"):
            arm = k[side]
            path = receipts[uid,arm]
            meta = load(path)
            wire = load(path.with_name("request.json"))
            assert digest(wire) == meta["request_sha256"] and meta["status"] == "OK"
            assert load(path.with_name("response.json"))["answer"] == p[side]
            packet = json.loads(wire["messages"][1]["content"])
            assert packet["task"] == p["task"]
            visible = []
            for source in packet["history"]:
                i, original = sources[source["memory_id"]]
                assert source["text"] == original and i not in visible
                visible.append(i)
            assert bool(visible) == (arm == "KEEP")
            if arm == "KEEP":
                keep = visible
            entry[side] = {"arm": arm, "visible_source_positions": visible}
        cell = counts[card["stratum"]]
        cell.update(pairs=1, original_entries=len(sources), kept_entries=len(keep),
                    partial_packets=int(len(keep)<len(sources)))
        result.append(entry)
    return result, dict(counts)


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    for name in ("runs","pairs","key","private_output"):
        parser.add_argument(name,type=Path)
    args = parser.parse_args()
    result, counts = align(args.runs,args.pairs,args.key)
    os.umask(0o077)
    with args.private_output.open("x") as out:
        out.write(json.dumps(result,ensure_ascii=False))
    print(json.dumps(counts,indent=2,sort_keys=True))
