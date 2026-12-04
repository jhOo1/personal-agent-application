"""Count supplied driving records with an explicit C instruction before grading."""
import argparse
from collections import Counter, defaultdict
import hashlib
import json
from pathlib import Path
import re


def read(path):
    return json.loads(path.read_bytes())


def analyze(root):
    frames = read(root / "figure17_memgate_wide_v1/private/FROZEN.json")["cards"]
    cards = read(root / "b2_direct_packet_v1/private/FROZEN.json")["cards"]
    grades = [read(root / name / "private/SETTLED.json") for name in (
        "qamc_p_fixed_writer_qwen_grading_v1", "qamc_p_fixed_writer_history_v1_independent")]
    roster = {u for u in grades[0]["writers"] if cards[u]["stratum"] == "contains_C"}
    groups = defaultdict(Counter)
    done = set()
    for folder in ("qamc_p_fixed_writer_history_v1", "qamc_p_fixed_writer_history_v1_independent"):
        for path in (root / folder).glob("Writer*/visible/*/record.json"):
            record = read(path)
            uid = record["unit"]["root_id"]
            if uid not in roster or record["unit"]["method"] != "KEEP":
                continue
            assert uid not in done
            done.add(uid)
            wire = read(path.with_name("request.json"))
            data = json.dumps(wire, ensure_ascii=False, sort_keys=True, separators=(",", ":")).encode()
            assert hashlib.sha256(data).hexdigest() == record["request_sha256"]
            packet = json.loads(wire["messages"][1]["content"])
            labels, = re.findall(r"严格符合用户intent[:：]\s*([ABC]+)",
                                 frames[uid]["frames"]["DetailedJudge"]["messages"][-1]["content"])
            sources = cards[uid]["sources"]
            assert len(labels) == len(sources)
            visible = {s["memory_id"]: s["text"] for s in packet["history"]}
            driving = [s for s,l in zip(sources, labels) if l == "C"]
            assert driving and all(visible.get(s["memory_id"]) == s["text"] for s in driving)
            positions = packet["uses"].get("influence", {}).get("positions", {})
            n = sum(positions.get(s["memory_id"]) == "C" for s in driving)
            cell = groups["all" if n == len(driving) else "partial" if n else "none"]
            cell.update(tasks=1, sources=len(driving), assigned_C=n)
            ratings = [g["grades"]["DetailedJudge"].get(uid, {}).get("KEEP", {}) for g in grades]
            if all(v.get("status") == "OK" and type(v.get("FM")) is int for v in ratings):
                cell.update(paired=1, both_FM_ge_2=int(min(v["FM"] for v in ratings) >= 2))
    assert done == roster and len(done) == 52
    return groups


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("runs", type=Path)
    print(json.dumps(analyze(parser.parse_args().runs), indent=2, sort_keys=True))
