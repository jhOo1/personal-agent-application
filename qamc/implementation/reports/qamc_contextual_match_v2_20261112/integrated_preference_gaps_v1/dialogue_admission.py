"""Replay a source-form admission rule on the frozen local/empty development draws."""
from collections import Counter
import json
from pathlib import Path
import re
import sys


def admit(source):
    # Require repeated attributed user turns separated by an assistant response.
    turns = re.findall(r"(?m)^\s*(用户|助手)[:：]", source)
    return any(turns[i:i+3] == ["用户", "助手", "用户"] for i in range(len(turns)-2))


def replay(root):
    prior = root / "runs/qamc_contextual_match_v2_20261112"
    trial = prior / "qamc_agreed_one_support_v1/private"
    def read(path):
        return json.loads(path.read_bytes())
    cards = read(prior / "b2_direct_packet_v1/private/FROZEN.json")["cards"]
    cases = [(u,h) for u,arm,h in read(trial/"FROZEN.json")["digests"] if arm=="LOCAL"]
    assert len(cases) == len(set(u for u,h in cases)) == 47
    roster = read(trial/"Writer_MANIFEST.json")["units"]
    import hashlib
    def digest(wire):
        return hashlib.sha256(json.dumps(wire, sort_keys=True, ensure_ascii=False,
                                         separators=(",",":")).encode()).hexdigest()
    requests = {digest(unit["request"]):unit["request"] for unit in roster}
    study_group, = {cards[u]["group"] for u,h in cases if u.endswith("170973f712068b817d5a")}
    outputs = read(trial/"SETTLED.json")
    result = {}
    for uid,key in cases:
        content = requests[key]["messages"][-1]["content"]
        source, = json.loads(content.split("<Personas>\n")[1].split("\n<Question>")[0])
        assert source in [row["text"] for row in cards[uid]["sources"]]
        use = admit(source)
        assert outputs["writers"][uid] == {"LOCAL":"OK","EMPTY":"OK"}
        for name in ["all", "discovery_source" if cards[uid]["group"]==study_group else "other_sources"]:
            totals = result.setdefault(name, Counter())
            totals.update(tasks=1, opened=int(use))
            for j,track in enumerate(("DetailedJudge","Figure14Judge")):
                grades = outputs["grades"][track][uid]
                assert all(grades[a]["status"]=="OK" for a in ("EMPTY","LOCAL"))
                for arm in ("EMPTY","LOCAL","policy"):
                    g = grades[("LOCAL" if use else "EMPTY") if arm=="policy" else arm]
                    score = g if j else g["match"]
                    totals[track+"_"+arm] += score["matched"]
                    if arm=="EMPTY":
                        totals[track+"_positions"] += score["positions"]
    return result


if __name__=="__main__":
    print(json.dumps(replay(Path(sys.argv[1])), indent=2, sort_keys=True))
