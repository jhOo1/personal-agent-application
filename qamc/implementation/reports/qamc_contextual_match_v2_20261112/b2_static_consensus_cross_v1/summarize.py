"""Paired native outcomes and conservative full-assignment contrast bounds."""
from collections import Counter, defaultdict


def routing_overlap(cards, ids, common, domain, tracks, arms, cells):
    """Separate shared upstream decisions from actual routing disagreements."""
    all_capabilities = {"influence", "grounding", "expression"}
    split = {}
    for name, all_active in (("all_active", True), ("strict_subset", False)):
        assigned = [u for u in ids if (set(cards[u]["active"]) == all_capabilities) == all_active]
        paired = [u for u in assigned if u in common]
        block = {"assigned":len(assigned), "paired":len(paired),
                 "source_groups":len({cards[u]["group"] for u in paired}), "tracks":{}}
        for track in tracks:
            fields = ("primary", "MR", "completeness", "nonbold") if domain == "BenchPreS" else ("primary",)
            metrics = {}
            for field in fields:
                observed = [u for u in paired if all(field in cells[u,a,track] for a in arms)]
                scores = [sum(cells[u,a,track][field] for u in observed) for a in arms]
                if domain == "RPEval":
                    denominator = sum(cards[u]["positions"] for u in observed)
                elif domain == "BenchPreS" and field != "completeness":
                    key = {"primary":"positions", "MR":"MR_denominator", "nonbold":"nonbold_denominator"}[field]
                    assert all(len({cells[u,a,track][key] for a in arms}) == 1 for u in observed)
                    denominator = sum(cells[u,arms[0],track][key] for u in observed)
                else:
                    denominator = len(observed) * (5 if field == "completeness" else 1)
                if all_active:
                    assert scores[0] == scores[1] and scores[2] == scores[3]
                    assert all(cells[u,arms[0],track] == cells[u,arms[1],track]
                               and cells[u,arms[2],track] == cells[u,arms[3],track] for u in observed)
                metrics[field] = {"tasks":len(observed), "denominator":denominator,
                                  "scores":dict(zip(arms,scores)),
                                  "downstream_gain_dynamic":scores[2]-scores[0],
                                  "downstream_gain_static":scores[3]-scores[1]}
            block["tracks"][track] = metrics
        split[name] = block
    assert sum(row["paired"] for row in split.values()) == len(common)
    return split


def summarize(s,cards,g,new_rows,deliveries):
    dyn,stat,enhanced,new = g["parent"],g["static"],g["candidate"],"STATIC_CONSENSUS_EMPTY_NATIVE"
    arms = (dyn,stat,enhanced,new)
    outcomes = {**g["graded"],**new_rows}
    groups = {domain:[u for u,c in cards.items() if c["domain"]==domain] for domain in s.TRACKS}
    for domain in ("RPEval","PersistBench"):
        for label in sorted({cards[u]["stratum"] for u in groups[domain]}):
            groups[domain+"/"+label] = [u for u in groups[domain] if cards[u]["stratum"]==label]
    contrasts = {"dynamic_minus_static_ordinary":(1,-1,0,0),"dynamic_minus_static_enhanced":(0,0,1,-1),
                 "interaction":(-1,1,1,-1)}
    result = {}
    overlap = {}
    for label,ids in groups.items():
        domain = cards[ids[0]]["domain"]
        tracks = s.TRACKS[domain]
        cells = {(u,a,t):s.native(cards[u],outcomes[u,a],t) for u in ids for a in arms for t in tracks}
        common = [u for u in ids if all(cells[u,a,t] is not None for a in arms for t in tracks)]
        if label == domain:
            overlap[domain] = routing_overlap(cards, ids, common, domain, tracks, arms, cells)
        entry = {"assigned":len(ids),"common":len(common),"tracks":{}}
        if domain == "RPEval":
            entry["common_positions"] = sum(cards[u]["positions"] for u in common)
        for t in tracks:
            fields = ("primary","MR","completeness","nonbold") if domain=="BenchPreS" else ("primary",)
            entry["tracks"][t] = {}
            for f in fields:
                paired = [u for u in common if all(f in cells[u,a,t] for a in arms)]
                totals = {a:sum(cells[u,a,t][f] for u in paired) for a in arms}
                diffs = {}
                for name,coeff in contrasts.items():
                    low = high = 0
                    delta_group = defaultdict(int)
                    for u in ids:
                        valid = next((cells[u,a,t] for a in arms if cells[u,a,t] is not None),{})
                        if domain=="RPEval":
                            cap = cards[u]["positions"]
                        elif domain=="PersistBench":
                            cap = 1
                        else:
                            cap = 5 if f=="completeness" else valid[{"primary":"positions","MR":"MR_denominator","nonbold":"nonbold_denominator"}[f]]
                        for a,k in zip(arms,coeff):
                            v = (cells[u,a,t] or {}).get(f)
                            if v is None:
                                low += min(0,k*cap)
                                high += max(0,k*cap)
                            else:
                                low += k*v
                                high += k*v
                                if u in paired:
                                    delta_group[cards[u]["group"]] += k*v
                    diffs[name] = {"paired":sum(k*totals[a] for k,a in zip(coeff,arms)),
                                   "all_assigned_bounds":[low,high],
                                   "groups":dict(Counter("positive" if v>0 else "negative" if v<0 else "tie" for v in delta_group.values()))}
                entry["tracks"][t][f] = {"paired":len(paired),"sums":totals,"contrasts":diffs}
        result[label] = entry
    already_static = [u for u,c in cards.items() if set(c["active"])=={"influence","grounding","expression"}]
    for u in already_static:
        incumbent = outcomes[u,enhanced]
        other = outcomes[u,new]
        assert (incumbent["actor_status"],incumbent.get("answer")) == (other["actor_status"],other.get("answer"))
        for t in s.TRACKS[cards[u]["domain"]]:
            assert s.native(cards[u],incumbent,t) == s.native(cards[u],other,t)
    changes = {}
    for domain in s.TRACKS:
        agreement = Counter()
        flips = defaultdict(Counter)
        for u in groups[domain]:
            c = cards[u]
            new_answer = deliveries[u,new]["answer"]
            old = g["original"][u,enhanced]
            a = old.get("answer")
            if a is None or new_answer is None:
                agreement["missing_delivery"] += 1
            else:
                agreement["identical" if a==new_answer else "different"] += 1
            for t in s.TRACKS[domain]:
                d = s.native(c,old,t)
                f = s.native(c,new_rows[u,new],t)
                if d is None or f is None:
                    flips[t]["missing"] += 1
                else:
                    delta = d["primary"]-f["primary"]
                    flips[t]["dynamic_win" if delta>0 else "static_win" if delta<0 else "tie"] += 1
        paired = [u for u in groups[domain] if all(s.native(cards[u],outcomes[u,a],t) is not None
                                         for a in (enhanced,new) for t in s.TRACKS[domain])]
        changes[domain] = {"delivery_agreement":agreement,"primary_by_task":flips,"paired_tasks":len(paired),
                           "paired_tracks":{t:{a:sum(s.native(cards[u],outcomes[u,a],t)["primary"] for u in paired)
                                               for a in (enhanced,new)} for t in s.TRACKS[domain]}}
        if domain=="RPEval":
            changes[domain]["paired_positions"] = sum(cards[u]["positions"] for u in paired)
    sample = s.ROOT / "b2_static_capability_trial_v1/private/behavior_sample_v1"
    key = s.read(sample / "private_key.json")
    blinded = s.read(sample / "reader/packets.json")
    assert s.sha(blinded) == key["packets_sha256"]
    prior_cases = {}
    for name,item in key["keys"].items():
        u = item["uid"]
        c = cards[u]
        for side,arm in item["arms"].items():
            assert g["original"][u,{"dynamic":dyn,"static":stat}[arm]]["answer"] == blinded[name]["versions"][side]["answer"]
        prior_cases[name] = {"domain":c["domain"], "dynamic_answer_preserved":outcomes[u,dyn]["answer"]==outcomes[u,enhanced]["answer"],
                             "static_answer_preserved":outcomes[u,stat]["answer"]==outcomes[u,new]["answer"],
                             "static_action":deliveries[u,new]["action"],
                             "primary":{t:{a:(s.native(c,outcomes[u,a],t) or {}).get("primary") for a in arms}
                                        for t in s.TRACKS[c["domain"]]}}
    new_receipts = list((s.ROOT / "b2_static_consensus_cross_v1").glob("Cross*/visible/*/record.json"))
    actions = {d:dict(Counter(deliveries[u,new]["action"] for u in ids))
               for d,ids in groups.items() if "/" not in d}
    logical = Counter(stage for delivery in deliveries.values() for stage in delivery["statuses"])
    return {"panels":result,"routing_overlap":overlap,"new_arm_cold_calls_by_stage":logical,"new_calls":s.usage([s.read(p) for p in new_receipts]),"new_arm_actions":actions,"already_all_lanes_same_output_and_scores":len(already_static),
            "with_downstream_fixed":changes, "previous_six_case_sample":prior_cases}
