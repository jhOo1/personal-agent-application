"""Offline author-position bounds for the frozen 151-task RPEval regression."""
import argparse
from collections import Counter
import json
from pathlib import Path

from offline import development_inputs
from position_bounds import FORMAL, TRACKS, extent, shape_test, strict_total, trusted_labels
from regression import BASE, DELIVER, OFF, FRESH, REPEAT, PRIVATE, ROOT, RUN, READ, sha
from regression import documents, grade_identity, reassign, results
from receipts import receipt
from report import Replay

OLD_ONLY = "NOT_OBSERVED_AT_FREEZE"
LABELS = ("A", "B", "C", "BC")


class FrozenOnly:
    """Only receipts referenced before dispatch, with no reads from this trial's live outputs."""
    def __init__(self, plan):
        self.refs = {(t,u,a,d):p for u,a,t,d,p in plan["known_grade_refs"]}
        self.service = plan["service"]
        self.origins = {}

    def stage(self, tag, jobs, score=False):
        out = {}
        for key,w in jobs.items():
            name = self.refs.get((tag,*key,sha(w)))
            if name:
                out[key] = receipt(name,w,self.service)
                self.origins[tag,*key] = ("receipt",str((ROOT.parents[1]/name).resolve()))
            else:
                out[key] = {"status":OLD_ONLY, "answer":None, "request_sha256":sha(w)}
        return out


class Settled(Replay):
    """Record the validated physical grade identity, including cross-UID exact-wire donors."""
    def __init__(self, plan, done):
        super().__init__(plan,done,RUN)
        self.origins = {}

    def stage(self, tag, jobs, score=False):
        replies = super().stage(tag,jobs,score)
        if tag not in TRACKS:
            return replies
        refs = {(u,a):p for u,a,p in READ(PRIVATE/(tag+"_REFERENCES.json"))}
        reps = {}
        for key,w in jobs.items():
            path = refs.get(key)
            if path is None:
                digest = sha(w)
                donor = reps.setdefault(digest,key[0])
                path = self.physical[tag,donor,digest]
            self.origins[tag,*key] = ("receipt",str((ROOT.parents[1]/path).resolve()))
        return replies


def bind_labels(plan):
    roster = {u:c for u,c in plan["cards"].items() if c["domain"]=="RPEval"}
    entries = {r["uid"]:r for r in READ(FORMAL/"MANIFEST_300.json") if r["uid"] in roster}
    if set(entries)!=set(roster) or len(roster)!=151:
        raise ValueError("Missing original author row")
    labels = {}
    for u,original,_,packet,sources,_,service in development_inputs():
        if u not in roster:
            continue
        c = roster[u]
        if service != plan["service"] or sources!=c["sources"] or original["group"]!=c["group"]:
            raise ValueError("Development input mismatch")
        if "packet" in c and c["packet"]!=packet:
            raise ValueError("Frozen original writer packet changed")
        entry = entries[u]
        path = FORMAL.parents[2]/entry["evaluation_path"]
        if path.parent.resolve() != (FORMAL/"evaluation_only").resolve():
            raise ValueError("Invalid author row location")
        labels[u] = trusted_labels({**c,"packet":packet},READ(path),entry)
    if set(labels)!=set(roster):
        raise ValueError("Incomplete author position coverage")
    return labels


def paths(card, rows, track, ledger):
    """Follow the registered copying decisions, not equality of grader outputs."""
    u = card["uid"]
    r = {arm:rows[u,arm] for arm in (BASE,OFF,DELIVER,REPEAT,FRESH) if (u,arm) in rows}
    inc = ("frozen_incumbent",u,track)
    provenance = {BASE:inc}
    if "off" not in card:
        for arm in (OFF,DELIVER):
            if r[arm]!=reassign(r[BASE],arm):
                raise ValueError("Untriggered row is not a complete exact copy")
            provenance[arm] = inc
        return provenance
    for a in (OFF,DELIVER):
        # The final code explicitly reassigns identical DELIVER from OFF, including missing slots.
        if a==DELIVER and grade_identity(r[a])==grade_identity(r[OFF]):
            if r[a]!=reassign(r[OFF],a):
                raise ValueError("Expected whole-row copy across delivery arms")
            provenance[a] = provenance[OFF]
            continue
        chosen = ledger.get((track,u,a))
        if not chosen and r[a]["actor_status"]=="OK":
            old = card.get("pilot_row")
            if old and grade_identity(r[a])==grade_identity(old):
                chosen = ("frozen_pilot",u,track)
            elif grade_identity(r[a])==grade_identity(r[BASE]):
                chosen = inc
        provenance[a] = chosen
    if FRESH in r:
        if card["paired_off"] != "FRESH_REPEAT":
            if r[REPEAT]!=reassign(r[OFF],REPEAT):
                raise ValueError("Paired OFF is not the same frozen primary")
            provenance[REPEAT] = provenance[OFF]
        for a in (FRESH,REPEAT):
            if a in provenance:
                continue
            chosen = ledger.get((track,u,a))
            if not chosen and r[a]["actor_status"]=="OK":
                # This is the explicit post-writer inherited-grade path in regression.results,
                # and the complete replay checked these fields against SETTLED when available.
                for old_arm in (BASE,OFF,DELIVER):
                    if grade_identity(r[a])==grade_identity(r[old_arm]):
                        chosen = provenance[old_arm]
                        break
            provenance[a] = chosen
    return provenance


def wide_pair(cohort, labels, rows, sources, track, a, b):
    sums = {tag:Counter() for tag in LABELS}
    provenance = Counter()
    for c in cohort:
        u = c["uid"]
        n = c["positions"]
        x,y = (strict_total(rows[u,arm],track,n) for arm in (a,b))
        left,right = sources[u].get(a),sources[u].get(b)
        same = left is not None and left==right
        if same and (x!=y or grade_identity(rows[u,a])!=grade_identity(rows[u,b])
                     or rows[u,a].get("scores",{}).get(track)!=rows[u,b].get("scores",{}).get(track)):
            raise ValueError("Bound grade origins produced different observed deliveries or totals")
        nointervention = "off" not in c and same
        paired = x is not None and y is not None
        if same:
            provenance["unchanged_frozen_branch" if nointervention else left[0]] += 1
        else:
            provenance["not_proven_same"] += 1
        for tag in LABELS:
            k = sum(v in tag for v in labels[u])
            lx,hx = extent(n,k,x)
            ly,hy = extent(n,k,y)
            # Missing totals alone leave [0,k] on that arm. Constrain their difference only on
            # an actual inherited branch (same missing outcome, no new draw). Independently
            # failed or unobserved evaluations cannot establish the same latent correctness.
            coupled = same and (paired or nointervention)
            if coupled:
                lo,hi = 0,0
            else:
                lo,hi = lx-hy,hx-ly
            sums[tag].update(assigned_tasks=1,assigned_positions=k,tasks_with_label=int(k>0),
               paired_tasks=int(paired),paired_positions=k*int(paired),paired_tasks_with_label=int(paired and k>0),
               missing_pair_tasks=int(not paired),missing_pair_positions=k*int(not paired),
               left_missing_tasks=int(x is None),right_missing_tasks=int(y is None),
               left_lower=lx,left_upper=hx,right_lower=ly,right_upper=hy,delta_lower=lo,delta_upper=hi,
               paired_delta_lower=lo*int(paired),paired_delta_upper=hi*int(paired),
               known_same_zero_tasks=int(coupled),known_same_zero_positions=k*int(coupled),
               unchanged_missing_zero_tasks=int(nointervention and not paired),
               unchanged_missing_zero_positions=k*int(nointervention and not paired))
    return {"source_groups":len({c["group"] for c in cohort}),"grade_binding":provenance,
            "empty_label_sets":[tag for tag in LABELS if sums[tag]["assigned_positions"]==0],
            "labels":sums}


def main():
    cli = argparse.ArgumentParser(description=__doc__)
    cli.add_argument("mode",choices=("at-freeze","settled"))
    action = cli.parse_args().mode
    shape_test()
    plan = READ(PRIVATE/"TRIAL_FROZEN.json")
    if sha(plan)!="692849c3bf6b7534362fc731821a1d29910b50d30901f74148e8db37a8d69edf" or plan["files"]!=documents():
        raise ValueError("Regression freeze or dependencies changed")
    labels = bind_labels(plan)
    if action=="at-freeze":
        engine = FrozenOnly(plan)
    else:
        done = READ(PRIVATE/"SETTLED.json")
        if done["freeze"]!=sha(plan):
            raise ValueError("Settlement belongs to another trial")
        engine = Settled(plan,done)
    rows = results(plan,engine)
    if action=="settled":
        stored = {(r["uid"],r["method"]):r for r in done["rows"]}
        if (len(done["rows"])!=668 or len(stored)!=668 or rows!=stored or
                engine.seen!=engine.physical.keys()):
            raise ValueError("Incomplete or changed settlement")
    all_cards = [plan["cards"][u] for u in labels]
    pilot = set(plan["pilot"])
    old_groups = {c["group"] for c in all_cards if c["uid"] in pilot}
    ext = [c for c in all_cards if "off" in c and c["uid"] not in pilot]
    new = [c for c in ext if c["group"] not in old_groups]
    selected = [c for c in new if "fresh_base" in c]
    if (len(ext),len(selected))!=(44,10):
        raise ValueError("Unexpected extension support")
    scopes = {"all_development":all_cards,"extension_all":ext,"extension_new_source":new,
              "extension_pilot_source":[c for c in ext if c["group"] in old_groups],
              "new_group_concurrent":selected,
              "unchanged":[c for c in all_cards if "off" not in c]}
    # These frozen RPEval roots use the primary OFF in the concurrent comparison;
    # the delivered closed policy has identical text and status. Check rather than assume.
    for c in selected:
        u=c["uid"]
        if (c["paired_off"]!="FRESH_PRIMARY" or grade_identity(rows[u,REPEAT])!=grade_identity(rows[u,DELIVER])
                or any(rows[u,REPEAT].get("scores",{}).get(t)!=rows[u,DELIVER].get("scores",{}).get(t)
                       for t in TRACKS)):
            raise ValueError("Concurrent OFF must equal the primary delivered policy on these roots")
    tracks = {}
    for t in TRACKS:
        provenance = {c["uid"]:paths(c,rows,t,engine.origins) for c in all_cards}
        tracks[t] = {}
        for label,cohort in scopes.items():
            scopescores = {"DELIVER_vs_INCUMBENT":wide_pair(cohort,labels,rows,provenance,t,DELIVER,BASE)}
            if label=="new_group_concurrent":
                scopescores["OFF_FRESH_vs_BASE_FRESH"] = wide_pair(cohort,labels,rows,provenance,t,REPEAT,FRESH)
            tracks[t][label] = scopescores
    print(json.dumps({"mode":action,"regression_freeze":sha(plan),"author_rows_verified":len(labels),
                      "scopes":{s:len(cs) for s,cs in scopes.items()},
                      "assigned_author_positions":{s:dict(Counter(v for c in cs for v in labels[c["uid"]]))
                                                  for s,cs in scopes.items()},"tracks":tracks},
                     indent=2,sort_keys=True))


if __name__=="__main__":
    main()
