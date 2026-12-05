"""Combine archived ordinary choices and the previously registered literal ordering."""
import json
from collections import Counter, defaultdict

from literal_letter_selector import choose
from partial_letter_bounds import verdict
from recipient_select import inventory, run, sha, MODEL, valid, measures


def apply(messages, drafts, preferred):
    # Put the ordinary choice first for tie-breaking, keeping draw order otherwise.
    order = [preferred] + [i for i in range(len(drafts)) if i != preferred]
    j, _ = choose(messages, [drafts[i] for i in order])
    return order[j]


def analyze():
    rows, _ = inventory()
    totals = defaultdict(Counter)
    for uid in sorted({r["uid"] for r in rows}):
        six = [r for r in rows if r["uid"] == uid]
        common = all(r["old_strict_score"] for r in six)
        for method,tag,study in ((run.GATE,"gate","recipient_letter_selection_v1"),
                                 (run.PAPER,"selectivity","selectivity_letter_selection_v1")):
            pool = sorted((r for r in six if r["method"] == method and r["answer"]),key=lambda r:r["draw"])
            old = new = literal = pool[0] if pool else None
            needs_model = False
            if len(pool) > 1:
                directory = run.RUN.with_name(study if common else "ordinary_remaining_letters_v1")
                cell = directory / sha([uid,"ordinary" if common else method])
                req,receipt = [run.read(cell/n) for n in ("request.json","receipt.json")]
                data = json.loads(req["messages"][1]["content"])
                display = sorted(pool,key=lambda r:(sha(r["answer"]),r["draw"]))
                assert req["model"] == MODEL and data["letters"] == [r["answer"] for r in display]
                if receipt["status"] == "valid" and receipt["returned_model"] == MODEL:
                    rating = run.read(cell/"rating.json")
                    assert 1<=rating["choice"]<=len(display) and valid(rating,data)
                    old = display[rating["choice"]-1]
                drafts = [r["answer"] for r in pool]
                outputs = [apply(data["writing_instructions"],drafts,i) for i in range(len(drafts))]
                literal = pool[outputs[0]]
                new = pool[outputs[pool.index(old)]]
                needs_model = len({drafts[i] for i in outputs})>1
            for cohort in (["all","common"] if common else ["all"]):
                t=totals[tag+"_"+cohort]
                before,after = [verdict(r, False) if r else "no_delivery" for r in (old,new)]
                base = verdict(literal, False) if literal else "no_delivery"
                t["gain_vs_literal"] += base=="0" and after=="1"
                t["loss_vs_literal"] += base=="1" and after=="0"
                t["joint_"+after]+=1
                t["confirmed_gain"] += before=="0" and after=="1"
                t["confirmed_loss"] += before=="1" and after=="0"
                t["changed"] += bool(old and old["answer"] != new["answer"])
                t["selector_calls_needed"] += needs_model
                if cohort=="common":
                    t.update(measures(new))
    return totals


if __name__ == "__main__":
    print(json.dumps(analyze(),indent=2,sort_keys=True))
