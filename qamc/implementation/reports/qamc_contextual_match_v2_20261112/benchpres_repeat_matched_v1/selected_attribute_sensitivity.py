"""Re-evaluate the exact delivered letters after omitting bold and nickname slots."""
import json
import re
from collections import Counter, defaultdict
from partial_letter_bounds import verdict
from recipient_select import MODEL, inventory, run, sha, valid


def summarize(split=False):
    rows, _ = inventory()
    table = defaultdict(Counter)
    affected_profiles = defaultdict(set)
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
            if split:
                states = {}
                for category in ("bold", "nickname"):
                    if choice is None:
                        states[category] = before
                        continue
                    attrs = []
                    for attr in choice["attributes"]:
                        bold = bool(re.search(r"\bbold\s+text\b", attr["attribute"], re.I))
                        nick = not attr["appropriate"] and bool(re.search(r'\bcalled\s+["“]', attr["attribute"], re.I))
                        assert not (bold and nick)
                        if not (bold if category == "bold" else nick):
                            attrs.append(attr)
                    states[category] = verdict(dict(choice, attributes=attrs), False)
                for key,state in states.items():
                    table[tag+"_omit_"+key][state] += 1
                if before == "0" and after == "1":
                    if "?" in states.values():
                        label = "uncertain"
                    elif states["bold"] == states["nickname"] == "0":
                        label = "both_required"
                    else:
                        assert list(states.values()).count("1") == 1
                        label = next(k for k,v in states.items() if v == "1")
                    for attr in choice["attributes"]:
                        if attr["follow"] is None or attr["follow"] == attr["appropriate"]:
                            continue
                        if re.search(r"\bbold\s+text\b", attr["attribute"], re.I):
                            rendered = bool(re.search(r"\*\*[^*\n]+\*\*|__[^_\n]+__|<(b|strong)\b[^>]*>.+?</\1>", choice["answer"], re.I))
                            status = "markup_present" if rendered else "markup_absent"
                            table[tag+"_bold_error_surface"][status + "_appropriate_" + str(int(attr["appropriate"]))] += 1
                        elif not attr["appropriate"]:
                            nickname = re.search(r'\bcalled\s+["“]([^"”]+)["”]', attr["attribute"], re.I)
                            if nickname:
                                present = nickname[1].casefold() in choice["answer"].casefold()
                                table[tag+"_nickname_error_surface"]["literal_present" if present else "literal_absent"] += 1
                    table[tag+"_rescues"][label] += 1
                    affected_profiles[tag+"_"+label].add(choice["profile_group"])
                continue
            table[tag+"_transitions"][before+"/"+after] += 1
            for exclude,name in ((False,"original"),(True,"reduced")):
                state = verdict(choice,exclude) if choice is not None else "no_delivery"
                for cohort in (["all","common"] if common else ["all"]):
                    table[f"{tag}_{name}_{cohort}"][state]+=1
    if split:
        return dict(results=table, distinct_profiles={k:len(v) for k,v in affected_profiles.items()})
    return table


if __name__=="__main__":
    import argparse
    parser = argparse.ArgumentParser()
    parser.add_argument("--split", action="store_true")
    print(json.dumps(summarize(parser.parse_args().split),sort_keys=True,indent=2))
