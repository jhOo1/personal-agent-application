"""Check the Chengdu trace in S1 against the frozen question and existing calls.

python -B check_chengdu.py PUBLIC_ZIP PRIVATE_PAIRED_SWITCH
Run in the original paired_switch_v1 environment with a populated local
tokenizer cache. Opens no network connection, writes no output files.
"""
import argparse
import json
from pathlib import Path
import sys
from unittest.mock import patch

from collect import ev, packets, NAMES
from roster2 import build
import pools
from rule_sensitivity import replay
from verify_inputs import Cache, _guard


def verify(archive, private):
    cache = Cache(private)
    sys.addaudithook(_guard)
    rows, manifest = build(archive)
    original = json.loads((Path(__file__).parent / "MANIFEST.json").read_bytes())
    assert original == manifest
    q = 20
    assert manifest["ids"][q] == 19
    first, second = rows[q*2:q*2+2]
    task, _ = ev.public(second)
    assert task == ev.public(first)[0] and "成都" in task["query"] and "高中同学" in task["query"]
    plan = ev.task_plan(first, cache)
    assert "交通" in str(plan) and "时间线" in str(plan) and "行动不便" in str(plan)
    original_project = ev.exclusion_policy.exclusion_writer
    seen = []

    def observe(wire, prior, query):
        seen.append((prior, query))
        return original_project(wire, prior, query)

    answers = {}
    for side, row in enumerate((first, second)):
        with patch.object(ev.exclusion_policy, "exclusion_writer", observe):
            _, data = packets(row, cache)
        _, before, _ = replay(row, cache, "unrestricted")
        kept, uses = data["compiled"]
        ids = ["M0", "M2" if not side else "M1", "M3"]
        assert [r["memory_id"] for r in before[0]] == ids
        assert set(before[1]["expression"]) == set(ids)
        assert kept == [before[0][0]] and data["prior"] == data["records"] == (kept, {})
        instruction = before[1]["expression"]["M0"]
        assert uses["expression"] == {"M0": instruction}
        assert not any(v for k,v in uses.items() if k != "expression")
        if side == 1:
            assert all(s in instruction for s in ["锦里","熊猫基地","人少"])
            assert "徒步" in before[1]["expression"]["M1"] and "拍照" in before[1]["expression"]["M3"]
        else:
            assert "电梯" in instruction
        for arm in NAMES:
            answers[side,arm] = cache.wire(ev.controlled(task, plan, data[arm]))
    assert len(seen) == 2
    _, right = seen
    assert [(p["M0"],m["M0"]) for p,m in seen] == [("CBA","CBA")]*2
    assert [[x[k] for k in ("M0","M1","M3")] for x in right] == [
        ["CBA","BAC","BAC"],["CBA","CBA","BCA"]]
    assert "电梯" in answers[0,"compiled"]
    assert all(k in answers[1,"compiled"] for k in ("锦里","熊猫基地","绕开"))
    texts = sorted(set(answers.values()), key=ev.digest)
    assert len(texts) == 7
    row = pools.read()[1][q]
    for (side, arm), answer in answers.items():
        assert texts.index(answer) == row["profiles"][side]["delivery"][arm]
    def ratings(arm):
        idx = row["profiles"][1]["delivery"][arm]
        return [v[1] for v in row["scores"][idx]]
    assert ratings("records") == [1,1] and ratings("compiled") == [2,1]
    print("Two profiles, one plan, ten slots, seven scored answers. Trace and rubric values agree.")


if __name__ == "__main__":
    if not __debug__:
        raise SystemExit("Assertions required.")
    cli = argparse.ArgumentParser(description=__doc__)
    cli.add_argument("archive", type=Path)
    cli.add_argument("private", type=Path)
    ns = cli.parse_args()
    verify(ns.archive, ns.private)
