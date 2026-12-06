import json
from collections import Counter
from deployment_cost import measure
from serve_scheduled import generate
from replay import read, ROOT, HERE
from qamc.common import sha

def analyze(source_observer=None):
    cards = read(ROOT/"b2_direct_packet_v1/private/FROZEN.json")["cards"]
    gates = {r["uid"]: r for r in read(HERE.parent/"paper_baseline_validation_156_v1/RESULT_ROWS.json")
             if r["method"] == "GEPA_SELECTED_BOUNDS"}
    terminals = {}
    def capture(task, sources, request):
        def wrapped(tag, wire):
            if tag in ("Actor","Writer"):
                terminals[sha(wire)] = wire
            return request(tag, wire)
        return generate(task,sources,wrapped)
    hashes = {}
    measure(capture,terminal=hashes)
    from contextlib import redirect_stdout
    from io import StringIO
    from check_fixed_gate import main
    results = {}
    def observe(uid, category, candidate, gate):
        results[uid] = candidate - gate
    with redirect_stdout(StringIO()):
        main(persist_observer=observe)
    counts = Counter()
    strata = {}
    changed_outcomes = Counter()
    packets = Counter()

    for uid, card in cards.items():
        if card["domain"] != "PersistBench":
            continue
        counts["assigned"]+=1
        row = gates.get(uid)
        if not row or not row.get("actor_request"):
            continue
        q = terminals[hashes[uid][1]]
        g = row["actor_request"]
        assert sha(g)==row["actor_request_sha256"]
        g_ids = [s["memory_id"] for s in row["view"]["source_evidence"]]
        if q == g:
            q_ids = g_ids
            kind = "identical_request"
        else:
            content = q["messages"][-1]["content"]
            if content.lstrip().startswith("{"):
                packet = json.loads(content)
                assert packet["task"]["query"] == card["task"]["query"]
                packets[tuple(sorted(packet))] += 1
                original = {s["memory_id"]:s["text"] for s in card["sources"]}
                q_evidence = packet.get("history", [])
                assert all(original[s["memory_id"]] == s["text"] for s in q_evidence)
                q_ids = [s["memory_id"] for s in q_evidence]
            else:
                from serve_specialist import core, PROMPTS
                empty = core.render(PROMPTS["empty_writer"], {"QUESTION": card["task"]["query"],
                                    "PERSONAS":"[]","INTENTS":"None"})
                assert content == empty
                q_ids = []
            if q_ids == g_ids:
                kind = "same_ordered_sources_other_contract"
            elif set(q_ids) == set(g_ids):
                kind = "same_sources_different_order"
            else:
                kind = "different_sources_other_contract"
        if source_observer is not None and kind == "different_sources_other_contract":
            source_observer(uid, card, g, q_ids, g_ids)
        label = {1:"candidate_win", -1:"gate_win", 0:"tie"}.get(results.get(uid), "ungraded")
        strata.setdefault(kind, Counter())[label] += 1
        if label in ("candidate_win", "gate_win"):
            relation = ("both_empty" if not q_ids and not g_ids else "equal" if q_ids == g_ids else "withdraw_all" if not q_ids
                        else "restore" if not g_ids else "both_nonempty")
            changed_outcomes["/".join((card["stratum"], label, relation))] += 1
        counts["matched"] += 1
    print(json.dumps(dict(coverage=counts, paired=strata, discordances=changed_outcomes, json_layouts={",".join(k):v for k,v in packets.items()}),indent=2,sort_keys=True))

if __name__=="__main__":
    analyze()
