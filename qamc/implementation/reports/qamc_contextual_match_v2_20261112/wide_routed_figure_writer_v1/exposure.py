"""Locate matched specialist gaps by actual B2 exposure and the archived specialist switch."""
import argparse
from collections import defaultdict
import json

from trial import CONTROLS, PRIVATE, READ, ROOT, WIDE, sha
from wide_summary import rpe_cells
import summarize_extension as metrics


def main():
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument("waves",nargs="+")
    waves=p.parse_args().waves
    plan=READ(PRIVATE/"FROZEN.json")
    specialist=READ(ROOT/"qwen_fixed_judge_wide_v1/private/FROZEN.json")
    if len(set(waves))!=len(waves) or any(not w.startswith("development") or w not in plan["waves"] for w in waves):
        raise ValueError("Unexpected wave identity")
    live, groups, cards = {}, defaultdict(list), []
    for w in waves:
        rows=READ(WIDE/w/"private/SETTLED.json")["rows"]
        expected={u for u in plan["waves"][w] if plan["cards"][u]["domain"]=="RPEval"}
        block={(r["uid"],r["method"]):r for r in rows if r["uid"] in expected}
        if block.keys()!={(u,a) for u in expected for a in CONTROLS} or live.keys() & block.keys():
            raise ValueError("Different B2 roster")
        live.update(block)
        for uid in sorted(expected):
            c=plan["cards"][uid]
            s=specialist["cards"][uid]
            if c["group"]!=s["group"] or c["positions"]!=s["positions"] or c["partition"]!="development":
                raise ValueError("Wrong source or grading denominator")
            # The archived concise pilot rows can be score-only. Its paired original B2 row
            # records the identical evidence packet's source IDs.
            b=live[uid,CONTROLS[0]]
            if "visible_ids" not in b or ("visible_ids" in live[uid,CONTROLS[1]] and
                    b["visible_ids"]!=live[uid,CONTROLS[1]]["visible_ids"]):
                raise ValueError("Unverified shared exposure")
            if b["actor_status"]=="OK" and sha(b["answer"])!=b["answer_sha256"]:
                raise ValueError("Answer mismatch")
            group=("B2_visible" if b["visible_ids"] else "B2_empty")+"/"+("IPE_open" if s["history_open"] else "IPE_closed")
            cards.append(c)
            groups[group].append(c)
            groups[group+"/"+c["stratum"]].append(c)
    result={}
    for frame in metrics.RPE_METRICS["TRACKS"]:
        cells=rpe_cells(cards,live,frame)
        for k,v in groups.items():
            result[frame+"/"+k]=metrics.common(v,cells,("G_SHORT","NATIVE"))
    print(json.dumps({"waves":waves,"assigned":len(cards),"results":result},indent=2))


if __name__=="__main__":
    main()
