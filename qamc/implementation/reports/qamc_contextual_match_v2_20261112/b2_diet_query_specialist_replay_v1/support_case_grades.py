"""Project exact Qwen grade receipts for the archived answers produced by support_action_cases.sh."""
import json
from pathlib import Path
import sys
sys.path.insert(0,str(Path(__file__).resolve().parent.parent/"b2_fixed_answer_siblings_v1"))
import compare as c

def main(path):
    cases=[json.loads(line) for line in path.read_text().splitlines()]
    assert len(cases)==8
    base=c.READ(c.ROOT/"b2_direct_packet_v1/private/FROZEN.json")
    cards={u:v for u,v in base["cards"].items() if v["domain"]=="RPEval"}
    jobs={(r["uid"],arm,t):{**c.AUTHOR["render"](cards[r["uid"]]["score_frames"][t],r[arm]),"model":"qwen3.8-flash"}
          for r in cases for arm in ("empty","protected","rp") for t in c.TRACKS}
    hits,_=c.search_receipts(jobs,base["service"],set(cards))
    for (u,arm,t),wire in jobs.items():
        matches=hits[c.sha(wire)]
        if not matches:
            continue
        status,raw=c.receipt(c.REPO/matches[0]["path"],wire,base["service"],set(cards))
        if status=="OK":
            print(json.dumps(dict(uid=u,arm=arm,track=t,grade=raw),ensure_ascii=False))

if __name__=="__main__":
    main(Path(sys.argv[1]))
