"""Replay every measured outcome and compute same-task project-native comparisons."""
from collections import Counter

import summarize_extension as metrics
from summarize_release import cells_for
from wide_development import ROOT, READ, sha
from receipts import receipt


class Replay:
    def __init__(self, plan, done, run):
        self.plan = plan
        self.done = done
        self.run = run
        self.physical = {}
        for f in sorted(run.glob("*/visible/*/record.json")):
            r = READ(f)
            k = (r["unit"]["stage"],r["unit"]["root_id"],r["request_sha256"])
            if k in self.physical or r["reference_config_sha256"] != plan["service"]:
                raise ValueError("Duplicate or wrong-service physical receipt")
            self.physical[k] = f
        if sorted(sha(READ(f)) for f in self.physical.values()) != sorted(sha(r) for r in done["ledger"]):
            raise ValueError("Physical receipts differ from settlement")
        self.seen = set()

    def stage(self, tag, jobs, score=False):
        if self.done["logical_jobs"][tag] != [[*k,sha(v)] for k,v in jobs.items()]:
            raise ValueError("Logical requests changed since dispatch")
        refs = {(u,a):p for u,a,p in READ(self.run/"private"/(tag+"_REFERENCES.json"))}
        seen_digest = {}
        replies = {}
        for k,v in jobs.items():
            d = sha(v)
            if k in refs:
                name = refs[k]
            else:
                uid = k[0] if tag=="FreshWriter" else seen_digest.setdefault(d,k[0])
                address = (tag,uid,d)
                self.seen.add(address)
                name = self.physical[address].relative_to(ROOT.parents[1])
            replies[k] = receipt(name,v,self.plan["service"])
        return replies


def report(plan, done):
    # Import the running module for CLI invocation; imports carry no dispatch side effects.
    from regression import BASE, DELIVER, OFF, ARM_NAMES, FRESH, REPEAT, RUN, results, summary
    if done["freeze"] != sha(plan):
        raise ValueError("Settlement belongs to a different registration")
    replay = Replay(plan,done,RUN)
    rows = results(plan,replay)
    stored = {(r["uid"],r["method"]):r for r in done["rows"]}
    if rows != stored or len(stored) != len(plan["cards"])*3 + 2*sum("fresh_base" in c for c in plan["cards"].values()) or replay.seen != replay.physical.keys():
        raise ValueError("Outstanding logical or physical receipt mismatch")
    for u in plan["cards"]:
        rows[u,"G_COMMON"] = rows[u,BASE]
    result = {"plan":summary(plan),"reuse":done["reuse"],"physical":len(done["ledger"]),
              "states":Counter(r["status"] for r in done["ledger"]),
              "reported_tokens":sum((r.get("usage") or {}).get("total_tokens",0) for r in done["ledger"]),
              "unknown_usage":sum("total_tokens" not in (r.get("usage") or {}) for r in done["ledger"])}
    for domain,track in (("RPEval","DetailedJudge"),("RPEval","Figure14Judge"),
                         ("BenchPreS","AAR"),("PersistBench","FR1")):
        cards = [c for c in plan["cards"].values() if c["domain"]==domain]
        cells, external, caps = cells_for(cards,rows,domain,track,ARM_NAMES)
        sections = {}
        scopes = {"development":cards, "pilot":[c for c in cards if c["uid"] in plan["pilot"]],
                  "additional":[c for c in cards if "off" in c and c["uid"] not in plan["pilot"]],
                  "inherited":[c for c in cards if "off" not in c]}
        for stratum in {c["stratum"] for c in cards}:
            scopes["stratum/"+stratum] = [c for c in cards if c["stratum"]==stratum]
        for split, cohort in scopes.items():
            pairs = [(DELIVER,OFF),(DELIVER,BASE),(OFF,BASE),*((DELIVER,x) for x in external)]
            sections[split] = {"groups":len({c["group"] for c in cohort}),
                 "standalone":{a:metrics.common(cohort,cells,(a,)) for a in ARM_NAMES},
                 "actor_states":{a:Counter(rows[c["uid"],a]["actor_status"] for c in cohort) for a in ARM_NAMES},
                 "paired":{a+"/"+b:metrics.compare(cohort,cells,caps,a,b) for a,b in pairs}}
        selected = [c for c in cards if "fresh_base" in c]
        if selected:
            fresh_cells,_,fresh_caps = cells_for(selected,rows,domain,track,(BASE,OFF,FRESH,REPEAT))
            sections["new_group_concurrent"] = {a+"/"+b:metrics.compare(selected,fresh_cells,fresh_caps,a,b)
                for a,b in ((REPEAT,FRESH),(OFF,BASE),(FRESH,BASE),(REPEAT,OFF))}
        result[domain+"/"+track] = sections
    result["cross_task_grade_reuse"] = {
        tag:sum(READ(ROOT.parents[1]/path)["unit"]["root_id"]!=u for u,_,path in
                READ(RUN/"private"/(tag+"_REFERENCES.json"))) for tag in done["logical_jobs"]}
    result["rpe_per_position_author_BC"] = "UNKNOWN: the final graded match counts do not identify individual positions."
    return result
