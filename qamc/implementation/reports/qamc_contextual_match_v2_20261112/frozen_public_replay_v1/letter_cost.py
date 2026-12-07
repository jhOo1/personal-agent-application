"""Match cold deployment costs and scores on exactly the same exposed draws."""
from collections import Counter


def summarize(ctx):
    panel = ctx["panel"]
    scored = set(panel["matched"])
    def paths(uid):
        return {"qamc":"gate" if uid in ctx["changed"] else "hybrid","gate":"gate","selectivity":"selectivity"}
    comparable = {(u,j) for u,j in scored if all((u,j,m) in panel["costs"] for m in paths(u).values())}
    result = {}
    for cohort, units in [("all_scored", scored), ("scored_and_costed", comparable),
                          ("three_scored_and_costed", {(u,j) for u,j in comparable if all((u,k) in comparable for k in range(3))})]:
        report = {}
        for arm in ("qamc","gate","selectivity"):
            rounds = [Counter() for _ in range(3)]
            preparation = {}
            writer_tokens = 0
            for uid,j in sorted(units):
                path = paths(uid)[arm]
                value = panel["scores"][uid,j,path]
                rounds[j].update({key:value[key] for key in ("joint","aar","aar_den","mr","mr_den","completeness")})
                rounds[j]["draws"] += 1
                if cohort != "all_scored":
                    rounds[j]["tokens"] += panel["costs"][uid,j,path]
                    compiled = path == "hybrid" and uid in panel["compiled"]
                    uses_selector = not compiled and path != "selectivity"
                    rounds[j]["cold_calls"] += 1 + int(uses_selector)
                    prep_tokens = 0
                    if uses_selector:
                        # The parent replay binds both selector request AND response to the observed writer.
                        prep_tokens, = panel["prep"][uid]
                        preparation[uid] = prep_tokens
                    current_writer_tokens = panel["costs"][uid,j,path] - prep_tokens
                    assert current_writer_tokens > 0
                    writer_tokens += current_writer_tokens
            totals = sum(rounds,Counter())
            report[arm] = dict(totals=totals, rounds=rounds,
                mean_aar=sum(r["aar"]/r["aar_den"] for r in rounds)/3,
                mean_mr=sum(r["mr"]/r["mr_den"] for r in rounds)/3)
            if cohort != "all_scored":
                shared = dict(selector_calls=len(preparation), selector_tokens=sum(preparation.values()),
                              writer_calls=len(units), writer_tokens=writer_tokens)
                shared["total_calls"] = shared["selector_calls"] + shared["writer_calls"]
                shared["total_tokens"] = shared["selector_tokens"] + shared["writer_tokens"]
                assert shared["total_tokens"] <= totals["tokens"]
                if cohort == "three_scored_and_costed":
                    assert totals["tokens"] == writer_tokens + 3 * shared["selector_tokens"]
                report[arm]["within_letter_shared_preparation"] = shared
        result[cohort] = dict(letters=len({u for u,j in units}), draws=len(units),methods=report)
    assert result["all_scored"]["methods"]["qamc"]["totals"]["joint"]==47
    return result
