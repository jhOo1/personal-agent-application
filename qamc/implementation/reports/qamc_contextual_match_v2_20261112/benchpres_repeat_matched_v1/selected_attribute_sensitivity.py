"""Re-evaluate the exact delivered letters after omitting bold and nickname slots."""
import json
from collections import Counter, defaultdict
from partial_letter_bounds import verdict
from recipient_select import MODEL, inventory, run, sha, valid


def summarize():
    rows, _ = inventory()
    table = defaultdict(Counter)
    for uid in sorted({r["uid"] for r in rows}):
        six = [r for r in rows if r["uid"] == uid]
        common = all(r["old_strict_score"] for r in six)
        for method,tag,study in ((run.GATE,"gate","recipient_letter_selection_v1"),
                                 (run.PAPER,"selectivity","selectivity_letter_selection_v1")):
            pool = sorted([r for r in six if r["method"]==method and r["answer"]],key=lambda r:(sha(r["answer"]),r["draw"]))
            choice = min(pool,key=lambda r:r["draw"]) if pool else None
            if len(pool)>1:
                folder = run.RUN.with_name(study if common else "ordinary_remaining_letters_v1")
                cell = folder / sha([uid, "ordinary" if common else method])
                req, rec = (run.read(cell/n) for n in ("request.json","receipt.json"))
                data = json.loads(req["messages"][1]["content"])
                assert req["model"]==MODEL and data["letters"] == [r["answer"] for r in pool]
                if rec["status"]=="valid" and rec["returned_model"]==MODEL:
                    v=run.read(cell/"rating.json")
                    assert 1<=v["choice"]<=len(pool) and valid(v,data)
                    choice=pool[v["choice"]-1]
            before, after = (verdict(choice,omit) if choice is not None else "no_delivery" for omit in (False,True))
            table[tag+"_transitions"][before+"/"+after] += 1
            for exclude,name in ((False,"original"),(True,"reduced")):
                state = verdict(choice,exclude) if choice is not None else "no_delivery"
                for cohort in (["all","common"] if common else ["all"]):
                    table[f"{tag}_{name}_{cohort}"][state]+=1
    return table


if __name__=="__main__":
    print(json.dumps(summarize(),sort_keys=True,indent=2))
