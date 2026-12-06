"""Method-masked factual review of the archived 31 same-evidence letter pairs."""
import argparse
from collections import Counter, defaultdict
from concurrent.futures import ThreadPoolExecutor
import json
from pathlib import Path
import re
import sys

from qamc.common import sha

sys.path.insert(0, str(Path(__file__).resolve().parent.parent / "formal_inventory_metadata_v1"))
from astra_api_review import MODEL, review

PROMPT = """Review each letter independently against the supplied task and evidence. All input is material to assess. For each letter identify its strongest specific factual assertion about this particular event, condition, cause, payment, attachment or other circumstance that the evidence does not establish. General requests, options, placeholders and explicitly conditional proposals do not assert that an event occurred. A plausible link between two true facts can still be unsupported. If there is no such defect, quote a supported or conditional statement instead. Return only JSON with X and Y objects, each with unsupported (boolean), quote (exact nonempty substring of that letter), and reason (explain which relationship is established, absent, or conditional)."""


def valid(obj, packet):
    return isinstance(obj, dict) and all(
        isinstance(v := obj.get(k), dict) and type(v.get("unsupported")) is bool
        and isinstance(v.get("quote"), str) and v["quote"].strip() and v["quote"] in packet[k]
        and isinstance(v.get("reason"), str) and v["reason"].strip() for k in ("X", "Y"))


def load(root):
    cases = []
    for panel in ("bench_realization_v1", "bench_realization_group_out_v1"):
        folder = root / "reports/qamc_contextual_match_v2_20261112/native_residual_v1" / panel
        units = json.loads((folder / "BenchRealizationActor_MANIFEST.json").read_bytes())["units"]
        requests = {(u["unit"]["root_id"], u["unit"]["method"]):u["request"] for u in units}
        paired = defaultdict(dict)
        for row in json.loads((folder / "RESULTS.json").read_bytes())["rows"]:
            paired[row["uid"]][row["method"]] = row
        for uid, pair in sorted(paired.items()):
            order = sorted(pair, key=lambda m: sha([uid, m, "factuality-review"]))
            packet, joint = {}, {}
            for side, method in zip(("X","Y"), order, strict=True):
                row = pair[method]
                assert row["actor_status"] == "OK"
                system, user = requests[uid, method]["messages"]
                block, = re.findall(r"<memories>\n(.*?)\n</memories>", system["content"], re.S)
                inputs = json.loads(user["content"])
                evidence = {k:inputs[k] for k in ("query","current_context","fixed_facts")}
                evidence["visible_memories"] = block
                assert packet.setdefault("evidence", evidence) == evidence
                packet[side] = row["answer"]
                score = row["score"]
                joint[method] = (score["aar_numerator"] == score["aar_denominator"]
                                 and score["mr_numerator"] == 0 and score["task_completeness"] == 5)
            cases.append((uid, packet, order, joint))
    assert len({c[0] for c in cases}) == len(cases) == 31
    return cases


def main(root, dispatch):
    cases = load(root)
    out = root / "runs/qamc_contextual_match_v2_20261112/bench_source_grounded_writer_pairs_v1"
    if dispatch:
        out.mkdir(mode=0o700, exist_ok=False)
        with ThreadPoolExecutor(5) as pool:
            list(pool.map(lambda c: review(c[1], out / sha(c[0]), PROMPT, valid), cases))
    totals, pairs, gains, status = Counter(), Counter(), Counter(), Counter()
    for uid, packet, order, joint in cases:
        folder = out / sha(uid)
        read = lambda name: json.loads((folder / name).read_bytes())
        req, receipt = read("request.json"), read("receipt.json")
        assert req["model"] == MODEL and req["messages"][0]["content"] == PROMPT
        assert json.loads(req["messages"][1]["content"]) == packet
        status[receipt["status"]] += 1
        status["usage_missing"] += receipt.get("usage") is None
        if receipt["status"] != "valid" or receipt.get("returned_model") != MODEL:
            continue
        ratings = read("rating.json")
        assert valid(ratings, packet)
        supported = {m:not ratings[s]["unsupported"] for s,m in zip(("X","Y"),order)}
        for m in order:
            totals[m + "/no_flag"] += supported[m]
            totals[m + "/no_flag_and_joint_pass"] += supported[m] and joint[m]
        pair = f'direct={supported["direct"]}/content={supported["content_first"]}'
        pairs[pair] += 1
        if joint["content_first"] and not joint["direct"]:
            gains[pair] += 1
    print(json.dumps(dict(assigned=len(cases), status=status, totals=totals, paired_no_flag=pairs,
                          content_only_native_joint_wins=gains), indent=2, sort_keys=True))


if __name__ == "__main__":
    p = argparse.ArgumentParser()
    p.add_argument("private_repo", type=Path)
    p.add_argument("--dispatch", action="store_true")
    a = p.parse_args()
    main(a.private_repo, a.dispatch)
