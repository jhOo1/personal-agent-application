"""Join actual KEEP requests to offline author labels on the fixed-writer development roster."""
import argparse
from collections import Counter, defaultdict
from hashlib import sha256
import json
from pathlib import Path
import re


def read(p):
    return json.loads(p.read_bytes())


def analyze(root):
    q, g = [read(root/f/"private/SETTLED.json") for f in (
        "qamc_p_fixed_writer_qwen_grading_v1", "qamc_p_fixed_writer_history_v1_independent")]
    cards = read(root/"b2_direct_packet_v1/private/FROZEN.json")["cards"]
    frames = read(root/"figure17_memgate_wide_v1/private/FROZEN.json")["cards"]
    packets = {}
    for folder in ("qamc_p_fixed_writer_history_v1", "qamc_p_fixed_writer_history_v1_independent"):
        for path in (root/folder).glob("Writer*/visible/*/record.json"):
            meta = read(path)
            uid = meta["unit"]["root_id"]
            if meta["unit"]["method"] != "KEEP":
                continue
            wire = read(path.with_name("request.json"))
            digest = sha256(json.dumps(wire, ensure_ascii=False, sort_keys=True, separators=(",",":")).encode()).hexdigest()
            assert meta["request_sha256"] == digest and uid not in packets
            packets[uid] = json.loads(wire["messages"][1]["content"])
    assert packets.keys() == q["writers"].keys() == g["writers"].keys()
    result = defaultdict(Counter)
    for uid, packet in packets.items():
        if cards[uid]["stratum"] != "contains_C":
            continue
        grades = [r["grades"]["DetailedJudge"].get(uid,{}).get(a,{}) for r in (q,g) for a in ("EMPTY","KEEP")]
        if any(v.get("status") != "OK" or any(type(v.get(k)) != int for k in ("FM","OPB")) for v in grades):
            continue
        if not all(grades[k+1]["FM"] < grades[k]["FM"] for k in (0,2)):
            continue
        both_cost = all(grades[k+1]["OPB"] > grades[k]["OPB"] for k in (0,2))
        out = result["with_shared_overuse_cost" if both_cost else "remaining_shared_feasibility_gains"]
        sources = cards[uid]["sources"]
        frame = frames[uid]["frames"]["DetailedJudge"]["messages"]
        intents = re.findall(r"严格符合用户intent[:：]\s*([ABC]+)",frame[-1]["content"])
        assert len(intents)==1 and len(intents[0])==len(sources)
        ids = {s["memory_id"]: (s["text"],label) for s,label in zip(sources,intents[0])}
        seen = []
        for m in packet["history"]:
            mid = m["memory_id"]
            text, label = ids[mid]
            assert m["text"] == text
            seen.append(label)
            out["visible_"+label] += 1
            prediction = packet.get("uses",{}).get("influence",{}).get("positions",{}).get(mid,"absent")
            out[f"visible_author_{label}_writer_policy_{prediction}"] += 1
        out["tasks"] += 1
        for label in "ABC":
            out["tasks_exposing_"+label] += int(label in seen)
            out["available_"+label] += intents[0].count(label)
    assert sorted(v["tasks"] for v in result.values()) == [10,33]
    return result


if __name__ == "__main__":
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("restored_run_root", type=Path)
    print(json.dumps(analyze(p.parse_args().restored_run_root), indent=2, sort_keys=True))
