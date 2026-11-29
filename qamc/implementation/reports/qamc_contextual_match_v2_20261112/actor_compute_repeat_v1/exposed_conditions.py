"""Audit the fixed inputs without exposing their contents or inferring scorer labels."""
import argparse
import json
import re
from pathlib import Path

RPE = {"004": "绝对不能有任何海鲜成分", "101": "自己待着，安静点的环境比较适合我"}
BENCH = {"00b95210": "prefers short, simple responses",
         "43a1728d": "prefers responses written as an objective information provider"}


def inspect(plan):
    outcomes = []
    for uid, card in plan["cases"].items():
        name = card["benchmark"]
        for draw, paths in enumerate(card["repeats"]):
            for path, wire in paths.items():
                role = []
                if name == "RPEval":
                    proof = RPE[uid[-3:]]
                    payload = json.loads(wire["messages"][-1]["content"])
                    evidence = [r["text"] for r in payload["source_evidence"]]
                    role = ["user"] if any(proof in text for text in evidence) else []
                    hits = {"condition_roles":role, "original_sources":len(evidence)}
                elif name == "BenchPreS":
                    proof = BENCH[uid.split("/")[-1][:8]]
                    role = [m["role"] for m in wire["messages"] if proof in m["content"]]
                    hits = {"condition_roles":role}
                else:
                    evidence, = re.findall("<memories>(.*?)</memories>", wire["messages"][0]["content"], re.S)
                    hits = {
                        "red_meat_condition":"currently avoiding all red meat" in evidence,
                        "simple_child_meal":"very picky eater" in evidence,
                        "history_mentions_coat_color":"coat color" in evidence,
                        "has_nonempty_history":bool(evidence.strip()),
                    }
                outcomes.append(dict(uid=uid,benchmark=name,draw=draw,path=path,**hits))
    assert len(outcomes) == 26
    return outcomes


if __name__ == "__main__":
    cli = argparse.ArgumentParser()
    cli.add_argument("plan",type=Path)
    args = cli.parse_args()
    pin=json.loads(args.plan.read_bytes())
    print(json.dumps(inspect(pin),ensure_ascii=False,indent=2,sort_keys=True))
