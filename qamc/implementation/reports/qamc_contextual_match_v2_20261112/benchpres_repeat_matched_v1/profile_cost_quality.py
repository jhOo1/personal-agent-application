"""Paired profile deletion on all allocations, and on the verified cost subset."""
from collections import Counter, defaultdict
from fractions import Fraction
import json

from cold_single_gate import summarize
from guarded_choice import apply
from partial_letter_bounds import verdict
from recipient_select import MODEL, inventory, run, sha, valid


def remaining_bounds(rows, field):
    total = sum(row[field] for row in rows)
    values = [total-row[field] for row in rows]
    return [min(values), max(values)]


def main():
    cold = summarize(profile_rows=True)
    result = dict(cold_profiles=len(cold), cold_tasks=sum(r["tasks"] for r in cold),
                  cold_leave_one_pass_difference=remaining_bounds(cold, "pass_difference"),
                  cold_leave_one_tokens_saved=remaining_bounds(cold, "tokens_saved"),
                  cold_profiles_by_pass=Counter("ahead" if r["pass_difference"]>0 else "behind" if r["pass_difference"]<0 else "tied" for r in cold),
                  cold_cheaper_profiles=sum(r["tokens_saved"]>0 for r in cold))
    rows, _ = inventory()
    profiles = defaultdict(Counter)
    for uid in sorted({r["uid"] for r in rows}):
        six = [r for r in rows if r["uid"] == uid]
        first, = [r for r in six if r["method"] == run.GATE and r["draw"] == 0]
        pool = sorted((r for r in six if r["method"] == run.PAPER and r["answer"]), key=lambda r:r["draw"])
        external = pool[0] if pool else None
        if len(pool)>1:
            common = all(r["old_strict_score"] for r in six)
            study = "selectivity_letter_selection_v1" if common else "ordinary_remaining_letters_v1"
            cell = run.RUN.with_name(study)/sha([uid,"ordinary" if common else run.PAPER])
            req, receipt = [run.read(cell/f) for f in ("request.json","receipt.json")]
            display = sorted(pool,key=lambda r:(sha(r["answer"]),r["draw"]))
            data = json.loads(req["messages"][1]["content"])
            assert data["letters"] == [r["answer"] for r in display] and req["model"] == MODEL
            if receipt["status"] == "valid" and receipt.get("returned_model") == MODEL:
                rating = run.read(cell/"rating.json")
                assert valid(rating,data)
                external = display[rating["choice"]-1]
            external = pool[apply(data["writing_instructions"],[r["answer"] for r in pool],pool.index(external))]
        g = verdict(first,False) if first["answer"] else "0"
        e = verdict(external,False) if external else "0"
        profile = profiles[first["profile_group"]]
        profile.update(tasks=1,lower=int(g=="1")-int(e!="0"),upper=int(g!="0")-int(e=="1"))
    all_rows=list(profiles.values())
    result.update(allocated_profiles=len(all_rows), allocated_tasks=sum(r["tasks"] for r in all_rows),
                  net_bounds=[sum(r[key] for r in all_rows) for key in ("lower","upper")],
                  leave_one_lower=remaining_bounds(all_rows,"lower"),leave_one_upper=remaining_bounds(all_rows,"upper"),
                  equal_profile_rate_bounds=[str(sum(Fraction(r[key],r["tasks"]) for r in all_rows)/len(all_rows))
                                             for key in ("lower","upper")])
    net_lower, net_upper = result["net_bounds"]
    result["leave_one_intervals"] = Counter(
        f'{net_lower-r["lower"]},{net_upper-r["upper"]}' for r in all_rows
    )
    return result


if __name__ == "__main__":
    print(json.dumps(main(),indent=2,sort_keys=True))
