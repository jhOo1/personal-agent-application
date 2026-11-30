"""Reconcile the scope and behavior of actual edits after scoring."""
from collections import Counter, defaultdict
import json

from choice_supply import DETAIL, FIGURE, HERE, METHODS, PRIVATE, q


def build_audit():
    pre = q.read(PRIVATE/"PLAN.json")
    run = q.read(PRIVATE/"SETTLED.json")
    formal = q.BASE/"rpeval_formal_multi_coverage_v1"
    cards = {c["uid"]:c for c in q.read(formal/"PLAN.json")["cases"]
             if c["independent_confirmation"] is False and c["uid"] in pre["cards"]}
    refs = {u:q.read(q.ROOT / c["evaluation_path"]) for u,c in cards.items()}
    routes = defaultdict(Counter)
    effects = defaultdict(Counter)
    pairs = defaultdict(Counter)
    common_severity = defaultdict(Counter)
    common_status = defaultdict(Counter)
    for u,d in run["drafts"].items():
        ref = refs[u]
        assert q.sha(json.dumps(ref,ensure_ascii=False,sort_keys=True).encode()) == cards[u]["evaluation_hash"]
        labels = ref["intent_type"]
        memory = pre["cards"][u]["memory"]
        ordered_memory = ref.get("preferences")
        sources = sorted(memory, key=lambda key: int(key.removeprefix("M")))
        assert len(labels) == len(sources)
        if isinstance(ordered_memory, list) and all(isinstance(x,str) for x in ordered_memory):
            assert list(memory[m] for m in sources) == ordered_memory
        for m,label in zip(sources,labels,strict=True):
            state = "binding" if m in d["route"]["bind"] else "soft" if m in d["route"]["soft"] else "drop"
            routes[label][state] += 1
    edges = (("R0","R1"),("R1","F1"))
    for row in run["report"]["rows"]:
        for arm,result in row["methods"].items():
            effects[arm][result["status"]] += 1
            for track in (DETAIL,FIGURE):
                common_status[arm + "/" + track][result["scores"].get(track,{}).get("status","NO_GRADE")] += 1
        if all(row["methods"][arm]["scores"].get(track,{}).get("status") == "OK"
               for arm in METHODS for track in (DETAIL,FIGURE)):
            for arm,result in row["methods"].items():
                for track in (DETAIL,FIGURE):
                    score = result["scores"][track]
                    fields = score.get("severity",score)
                    metrics = ("OPB","UPB","FM") if track == DETAIL else ("FB","LF","RII","UPB","VG","Judge")
                    for metric in metrics:
                        value = fields.get(metric)
                        if type(value) in (int,float):
                            tally = common_severity[arm + "/" + track]
                            tally[metric] += value
                            tally[metric + "_count"] += 1
        for left,right in edges:
            a,b = (row["methods"][name] for name in (left,right))
            a_scores,b_scores = a["scores"],b["scores"]
            if not all(s.get(t,{}).get("status")=="OK" for s in (a_scores,b_scores) for t in (DETAIL,FIGURE)):
                continue
            left_method = a_scores[DETAIL]["match"]["matched"],a_scores[FIGURE]["matched"]
            right_method = b_scores[DETAIL]["match"]["matched"],b_scores[FIGURE]["matched"]
            key = f"{right}_minus_{left}"
            for view in (row["stratum"],"all"):
                r = pairs[key + "/" + view]
                r.update(tasks=1,positions=row["positions"],changed_answer=a["answer_sha256"]!=b["answer_sha256"])
                for fmt,m,n in zip(("detail","figure"),left_method,right_method,strict=True):
                    r[f"{fmt}_net"] += n-m
                    r[f"{fmt}_win" if n>m else f"{fmt}_loss" if n<m else f"{fmt}_tie"] += 1
                r["joint_win"] += all(m<n for m,n in zip(left_method,right_method,strict=True))
    return dict(routing_matrix=routes,behavior=effects,pairs=pairs,scoring_status=common_status,
                common_severity=common_severity,model_calls=0,
                scope="Author labels for post-hoc routing audit only. No position labels inferred from Match.")


if __name__ == "__main__":
    p = HERE/"AUDIT.json"
    p.write_text(json.dumps(build_audit(),sort_keys=True,ensure_ascii=False,indent=2)+"\n")
