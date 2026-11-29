"""Render same-source differences without turning an unknown grade into a failure."""
from collections import Counter
import json
from pathlib import Path


def report(d):
    changed = set(d["changed"])
    assert len(changed) == 7 and len(d["grades"]) == 20
    print("# Deploying the union of the semantic and surface breadth switches\n")
    print("Twenty previously exposed strict utility sources, one draw. Thirteen unchanged generator inputs inherit the exact previous answer and grade. Only the seven changed requests may contribute a difference. The 27 previous risk requests from nine roots all remain physically identical. Changed answers were generated later than the archived controls.\n")
    print("| Adapted grader | Original breadth P/F/? | Union P/F/? | Union W/L/T/? | Net pass bounds |")
    print("|---|---:|---:|---:|---:|")
    for grader in ("GPT","Qwen"):
        score = lambda n: "?" if n is None else "P" if n==3 else "F"
        arms = {a:Counter() for a in ("breadth","union")}
        pairs = Counter()
        lo=hi=0
        for u,cells in d["grades"].items():
            a,b=[score(cells[k][grader]) for k in arms]
            arms["breadth"][a]+=1
            arms["union"][b]+=1
            if u not in changed:
                assert a==b
            outcome="?" if "?" in (a,b) else "T" if a==b else "W" if b=="P" else "L"
            pairs[outcome]+=1
            vals={"?":(0,1),"P":(1,),"F":(0,)}
            diff=[y-x for x in vals[a] for y in vals[b]] if u in changed else [0]
            lo+=min(diff)
            hi+=max(diff)
        counts=lambda c,keys:"/".join(str(c[k]) for k in keys)
        print(f"| {grader} | {counts(arms['breadth'],'PF?')} | {counts(arms['union'],'PF?')} | {counts(pairs,'WLT?')} | {lo:+d} to {hi:+d} |")
    print("\nBounds respect shared unchanged answers, even if their shared grade is missing. Counts retain all 20 allocated sources. No inference about the 16 cross-domain exposures that could change in the other development cohort is possible here.\n")
    print(f"New API requests: {d['calls']}. Statuses: {d['status']}. Exact same-draw cached grades/answers: {d['cache']}. Reported tokens: {d['tokens']:,}. Unknown usage: {d['unknown_usage']}. Retries: {d['retries']}. [Protocol](PROTOCOL.md) · [Scored sources](RESULTS.json) · [Earlier surface comparison](../possessive_breadth_control_v1/READOUT.md)")


if __name__ == "__main__":
    report(json.loads(Path(__file__).with_name("RESULTS.json").read_text()))
