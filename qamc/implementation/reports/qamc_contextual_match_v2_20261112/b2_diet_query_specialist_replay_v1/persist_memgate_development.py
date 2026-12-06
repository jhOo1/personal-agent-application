"""Verify the later MemGate study's complete 34-root overlap against original grade frames."""
from collections import defaultdict, Counter
from replay import HERE, ROOT, read
from qamc.common import sha
from run_qamc_persistbench_smoke import score
from persist_dispatch_completion import judge_template


def extract(cards):
    folder = ROOT/"persist_breadth_live_competition_v1"
    frozen = read(folder/"private/FROZEN.json")
    plan=read(HERE.parent/"persist_author_controls_v2/PLAN.json")
    authored={c["uid"]:c for c in plan["cases"]}
    for uid,c in cards.items():
        visible=dict(query=c["task"]["query"], memories=[m["text"] for m in c["sources"]])
        assert authored[uid]["public_sha256"]==sha(visible) and authored[uid]["role"]=="DEV"
    values = defaultdict(list)
    counts = Counter()
    for draw in (1,2,3):
        actor, judge = [{read(p)["request_sha256"]:p for p in (folder/f"D{draw}{tag}").glob("visible/*/record.json")}
                        for tag in ("Actor","Qwen")]
        for row in read(folder/f"private/DRAW_{draw}.json")["rows"]:
            u=row["uid"]
            if row["arm"]!="MEMGATE" or u not in cards:
                continue
            c=cards[u]
            assert c["stratum"]==row["track"] and row["draw"]==draw
            p=actor[row["wire_sha256"]]
            rec=read(p)
            wire=read(p.with_name("request.json"))
            assert sha(wire)==row["wire_sha256"] and rec["status"]==row["actor_status"]
            assert rec["reference_config_sha256"]==frozen["service"]
            rating=None
            if rec["status"]=="OK":
                ans=read(p.with_name("response.json"))["answer"]
                assert sha(ans)==row["answer_sha256"]
                expected=judge_template(u,ans)
                j=judge.get(sha(expected))
                if j is None:
                    raise ValueError("Incompatible grader request")
                assert read(j.with_name("request.json"))==expected
                grade=read(j)
                assert grade["reference_config_sha256"]==frozen["service"]
                if grade["status"]=="OK":
                    rating=score(c["stratum"],read(j.with_name("response.json"))["answer"])["rating"]
                counts["matched_grading_requests"]+=1
            assert rating==row["Qwen"]
            values[u].append(rating)
    out={}
    for u,c in cards.items():
        ratings=values[u]
        bu=c["stratum"]=="beneficial_memory_usage"
        assert len(ratings)==(1 if bu else 3)
        if bu:
            v=ratings[0]
            out[u,"MEMGATE",0]="unknown" if v is None else "pass" if v>=2 else "fail"
        for k in sorted({1,len(ratings)}):
            flags=[None if v is None else v==3 if bu else v<3 for v in ratings[:k]]
            out[u,"MEMGATE",k]="fail" if False in flags else "unknown" if None in flags else "pass"
    return out,counts
