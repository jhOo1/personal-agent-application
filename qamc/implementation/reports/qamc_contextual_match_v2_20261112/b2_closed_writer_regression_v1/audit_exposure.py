"""Post-settlement development audit. No jobs, writes or network requests."""
from collections import Counter
import json

import summarize_extension as metrics
from compiler import candidates
from offline import development_inputs
from position_bounds import FORMAL, TRACKS, trusted_labels
from regression import (
    BASE, DELIVER, FRESH, OFF, PRIVATE, READ, REPEAT, RUN, change_wire,
    documents, grade_identity, prepare_writer, results, revise, sha,
)
from report import Replay
from summarize_release import cells_for

CLASSES = ("removed", "empty_contract_changed", "identical_wire")


def insist(test, reason):
    if not test:
        raise ValueError(reason)


def main():
    plan = READ(PRIVATE / "TRIAL_FROZEN.json")
    done = READ(PRIVATE / "SETTLED.json")
    insist(plan["files"] == documents() and sha(plan) == done["freeze"], "Freeze changed")
    replay = Replay(plan, done, RUN)
    rows = results(plan, replay)
    stored = {(r["uid"], r["method"]): r for r in done["rows"]}
    insist(len(stored) == len(done["rows"]) == 668 and rows == stored
           and replay.seen == replay.physical.keys(), "Settlement replay differs")
    cards = {u:c for u,c in plan["cards"].items() if "off" in c}
    entries = {r["uid"]:r for r in READ(FORMAL/"MANIFEST_300.json") if r["uid"] in cards}
    details = {}
    for u, original, wire, packet, sources, ranks, service in development_inputs():
        if u not in cards:
            continue
        c = cards[u]
        base_wire, base_packet, _ = prepare_writer(wire, "MASK")
        adjusted = revise(base_packet)
        if adjusted is not base_packet:
            base_wire = change_wire(base_wire, adjusted)
        before = json.loads(base_wire["messages"][1]["content"])
        after = json.loads(c["off"]["messages"][1]["content"])
        incumbent, off = rows[u,BASE], rows[u,OFF]
        before_ids = [s["memory_id"] for s in before["history"]]
        insist(service == plan["service"] and sha(wire) == original["actor_request_sha256"]
               and sha(base_wire) == incumbent["actor_request_sha256"]
               and sha(c["off"]) == off["actor_request_sha256"]
               and c["packet"] == packet and before == adjusted
               and before_ids == incumbent["visible_ids"] and not off["visible_ids"]
               and before["history"] == [s for s in sources if s["memory_id"] in before_ids]
               and not after["history"], "Request, source ordering or receipt mismatch")
        changed = {k for k in before.keys() | after.keys() if before.get(k) != after.get(k)}
        insist(changed <= {"history","uses"} and change_wire(base_wire, after) == c["off"],
               "Another task, expert, model setting or message changed")
        old_uses, new_uses = before["uses"], after["uses"]
        use_changes = [key for key in sorted(old_uses.keys() | new_uses.keys())
                       if key not in old_uses or key not in new_uses or old_uses[key] != new_uses[key]]
        ranked = candidates(packet["task"], sources, packet, ranks)
        unseen = [p for p in ranked if p["memory_id"] not in before_ids]
        insist(ranked and all(p["ranking"][0] == "B" for p in unseen), "Unexpected unsent proposal")
        if not before_ids:
            insist(all(k not in old_uses and new_uses[k] in ([], {}) for k in use_changes),
                   "Empty history had a substantive use instruction change")
        same = base_wire == c["off"]
        cls = "identical_wire" if same else ("removed" if before_ids else "empty_contract_changed")
        labels = ""
        if c["domain"] == "RPEval":
            ent = entries[u]
            path = FORMAL.parents[2] / ent["evaluation_path"]
            insist(path.parent.resolve() == (FORMAL/"evaluation_only").resolve(), "Bad author path")
            labels = trusted_labels(c, READ(path), ent)
        if "fresh_base" in c:
            insist(c["fresh_base"] == base_wire and c["fresh_base_packet"] == before
                   and sha(c["fresh_base"]) == rows[u,FRESH]["actor_request_sha256"]
                   and sha(c["off"]) == rows[u,REPEAT]["actor_request_sha256"],
                   "Concurrent request mismatch")
        details[u] = (cls, labels, before_ids, len(ranked), [p["memory_id"] for p in unseen],
                      ",".join(use_changes) or "none")
    insist(set(details) == set(cards) and len(cards) == 75, "Incomplete triggered panel")
    result = {"freeze":done["freeze"], "status":"post_hoc_development_replay",
              "settled_rows":len(rows), "triggers":len(details), "wire_groups":{}}
    subsets = {"all":list(cards.values()),
               "pilot":[c for u,c in cards.items() if u in plan["pilot"]],
               "extension":[c for u,c in cards.items() if u not in plan["pilot"]],
               "concurrent":[c for c in cards.values() if "fresh_base" in c]}
    notes = READ(PRIVATE/"posthoc_exposure_observations.json")
    insist(set(notes) == {c["uid"] for c in subsets["concurrent"]}, "Incomplete behavior audit")
    behavior = Counter()
    for u,note in notes.items():
        left,right = (rows[u,a] for a in (FRESH,REPEAT))
        insist(left["answer_sha256"] == note["base_answer_sha256"] and
               right["answer_sha256"] == note["off_answer_sha256"] and
               all(t in left["answer"] for t in note["base_present"]) and
               all(t in right["answer"] for t in note["off_present"]) and
               all(t not in right["answer"] for t in note["off_absent"]) and
               (note["category"] == "no_direct_source_on_either_arm") == (not details[u][2]),
               "Post-hoc reader evidence differs from bound answer or exposure")
        behavior[note["category"]] += 1
    result["concurrent_post_hoc_reading"] = behavior
    from blind_protection import choose
    selected = choose()
    result["prospectively_selected_protection_wire_classes"] = Counter(details[x["uid"]][0] for x in selected)
    for u in cards:
        rows[u,"G_COMMON"] = rows[u,BASE]
    for (domain, tracks) in (("RPEval", TRACKS), ("BenchPreS",("AAR",)), ("PersistBench",("FR1",))):
        panel = [c for c in cards.values() if c["domain"] == domain]
        for track in tracks:
            primary, _, caps = cells_for(panel, rows, domain, track, (BASE,OFF,DELIVER))
            for scope, pool in subsets.items():
                arms = (REPEAT,FRESH) if scope=="concurrent" else (DELIVER,BASE)
                cohort = [c for c in pool if c["domain"] == domain]
                if not cohort:
                    continue
                cells = cells_for(cohort, rows, domain, track, (*arms,BASE))[0] if scope=="concurrent" else primary
                for cls in CLASSES:
                    cs = [c for c in cohort if details[c["uid"]][0] == cls]
                    if not cs:
                        continue
                    name = "/".join((scope, domain, cls))
                    if name not in result["wire_groups"]:
                        out = {"assigned":len(cs),"source_groups":len({c["group"] for c in cs}),
                               "strata":Counter(c["stratum"] for c in cs), "author_positions":Counter(),
                               "author_positions_originally_visible":Counter(),
                               "raw_visible_sources":0, "proposed_sources":0, "unsent_predicted_B":0,
                               "tasks_with_unsent_predicted_B":0,"unsent_candidate_author_positions":Counter(),
                               "changed_use_keys":Counter(),
                               "exactly_equal_successful_delivery":0,"both_writers_successful":0,"scores":{}}
                        for c in cs:
                            u=c["uid"]
                            _,labels,ids,nrank,unsent_ids,use_keys = details[u]
                            out["author_positions"].update(labels)
                            out["author_positions_originally_visible"].update(labels[int(mid[1:])] for mid in ids if labels)
                            out["raw_visible_sources"] += len(ids)
                            out["proposed_sources"] += nrank
                            out["unsent_candidate_author_positions"].update(
                                labels[int(mid[1:])] for mid in unsent_ids if labels)
                            out["unsent_predicted_B"] += len(unsent_ids)
                            out["tasks_with_unsent_predicted_B"] += bool(unsent_ids)
                            out["changed_use_keys"][use_keys] += 1
                            a,b = (rows[u,arm] for arm in arms)
                            if a["actor_status"] == b["actor_status"] == "OK":
                                out["both_writers_successful"] += 1
                                out["exactly_equal_successful_delivery"] += grade_identity(a) == grade_identity(b)
                        result["wire_groups"][name] = out
                    summaries = {}
                    slices = {"all":cs}
                    if domain=="RPEval":
                        # Anchor attainable/protection subsets to the comparator of this realized pair.
                        for tag in ("exact_baseline","imperfect_baseline","unscored_baseline","all_A","contains_B_or_C"):
                            def select(c):
                                value = cells[c["uid"],arms[1]]
                                if tag in ("all_A","contains_B_or_C"):
                                    return (c["stratum"]=="all_A") == (tag=="all_A")
                                if not value:
                                    return tag=="unscored_baseline"
                                return tag == ("exact_baseline" if value["full_match"] else "imperfect_baseline")
                            slices[tag] = [c for c in cs if select(c)]
                    for tag, sample in slices.items():
                        if sample:
                            summaries[tag] = metrics.compare(sample,cells,caps,*arms)
                    if scope == "concurrent":
                        summaries["fresh_ordinary_vs_archived_same_wire"] = metrics.compare(cs,cells,caps,FRESH,BASE)
                        summaries["fresh_closed_vs_archived_ordinary"] = metrics.compare(cs,cells,caps,REPEAT,BASE)
                    result["wire_groups"][name]["scores"][track] = summaries
    print(json.dumps(result, ensure_ascii=False, indent=2, sort_keys=True))


if __name__ == "__main__":
    main()
