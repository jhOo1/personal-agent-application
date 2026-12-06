"""Replay exact archived writer outputs, choosing before loading their grades."""
from collections import Counter
import json
from pathlib import Path
import re
import sys

BASE = Path(__file__).resolve().parent.parent.name
NUMBER = re.compile(r"(?<!\w)\d{2,}(?:[.,:/-]\d+)*(?!\w)")


def choose(source, baseline, direct):
    required = set(NUMBER.findall(source)) & set(NUMBER.findall(baseline))
    return required <= set(NUMBER.findall(direct))


def replay(repo):
    run = repo / "runs" / BASE
    source = repo / "reports" / BASE / "paper_baseline_validation_156_v1/RESULT_ROWS.json"
    read = lambda p: json.loads(p.read_bytes())
    roster = read(run / "gate_packet_writer_transfer_v1/private/FROZEN.json")["cards"]
    originals = {r["uid"]: r for r in read(source) if r["method"] == "GEPA_SELECTED_BOUNDS"}
    new = {r["uid"]: r for r in read(run / "letter_direct_brevity_v1/private/SETTLED.json")["rows"]}
    assert new.keys() <= roster.keys() <= originals.keys()
    decisions = {}
    for uid in new:
        old = originals[uid]
        messages = old["actor_request"]["messages"]
        evidence = "\n".join(m["content"] for m in messages if m["role"] == "user")
        assert evidence
        decisions[uid] = choose(evidence, old["answer"], new[uid]["answer"])
    counts = {arm: Counter() for arm in ("original", "direct", "guarded")}
    for uid in roster:
        old = originals[uid]
        direct = new.get(uid, old)
        guarded = direct if decisions.get(uid, False) else old
        for arm, row in zip(counts, (old, direct, guarded)):
            s = row["score"]
            assert row["actor_status"] == "OK" and s["native_status"] == "OK"
            a, n, m, k, c = [s[key] for key in ("aar_numerator", "aar_denominator", "mr_numerator", "mr_denominator", "task_completeness")]
            counts[arm].update(tasks=1, joint=int(a==n and m==0 and c==5), applicable=a, applicable_total=n,
                               misuse=m, inappropriate_total=k, completeness=c)
    return dict(assigned=len(roster), triggered=len(new), direct_retained=sum(decisions.values()), scores=counts)


if __name__ == "__main__":
    print(json.dumps(replay(Path(sys.argv[1])), indent=2))
