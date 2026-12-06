"""Compare a single Gate letter, including its upstream selection, with external best-of-three."""
import json
from collections import Counter, defaultdict

from guarded_choice import apply
from ordinary_selection_capacity import passed
from recipient_select import FORMAT, MODEL, PROMPTS, inventory, prepare_cases, run, sha, valid


def summarize(profile_rows=False, two_call_costs=None):
    draws, _ = inventory()
    gate = prepare_cases(draws, run.GATE)
    external = prepare_cases(draws, run.PAPER)
    assert gate.keys() == external.keys() and len(gate) == 32
    base = run.prior.base.OUT
    old = {r["uid"]:r for r in run.read(base/"RESULT_ROWS.json")
           if r["method"] == run.GATE and r["uid"] in gate}
    upstream = defaultdict(set)
    for study in (base.name, "window_05_behavioral_probes_v1", "window_05_behavioral_codec_v2", "window_06_transfer_codec_v2"):
        for p in run.RUN.with_name(study).rglob("generation/execution/visible/*/record.json"):
            receipt = run.read(p)
            u = receipt["unit"]["root_id"]
            if u not in old or receipt["status"] != "OK":
                continue
            if receipt["request_sha256"] != sha(old[u]["selector_request"]):
                continue
            assert run.read(p.with_name("request.json")) == old[u]["selector_request"]
            if run.read(p.with_name("response.json"))["answer"] == old[u]["selector_answer"] and receipt.get("usage"):
                upstream[u].add(receipt["usage"]["total_tokens"])
    cost = {}
    for p in run.RUN.glob("wave-*/generation/execution/visible/*/record.json"):
        receipt = run.read(p)
        unit = receipt["unit"]
        u, m, k = unit["root_id"], unit["method"], unit["replicate"]
        if u in gate and receipt.get("usage"):
            assert sha(run.read(p.with_name("request.json"))) == receipt["request_sha256"]
            cost[u,m,k] = receipt["usage"]["total_tokens"]
    cohorts = defaultdict(Counter)
    profiles = defaultdict(Counter)
    for u, (data, rows) in external.items():
        first = next(r for r in gate[u][1] if r["draw"] == 0)
        cell = run.RUN.with_name("selectivity_letter_selection_v1") / sha([u,"ordinary"])
        wire, receipt = [run.read(cell/f) for f in ("request.json","receipt.json")]
        assert wire["model"] == MODEL and wire["messages"][0]["content"] == PROMPTS["ordinary"]+FORMAT
        assert json.loads(wire["messages"][1]["content"]) == data
        chosen = next(r for r in rows if r["draw"] == 0)
        if receipt["status"] == "valid" and receipt["returned_model"] == MODEL:
            result = run.read(cell/"rating.json")
            assert valid(result,data)
            chosen = rows[result["choice"]-1]
        draw_order = sorted(rows, key=lambda r: r["draw"])
        drafts = [r["answer"] for r in draw_order]
        choices = [apply(data["writing_instructions"], drafts, i) for i in range(len(rows))]
        guarded = passed(draw_order[choices[draw_order.index(chosen)]])
        needs_choice = len({drafts[i] for i in choices}) > 1
        g, s = passed(first), passed(chosen)
        a = cost[u,run.GATE,0]
        b = sum(cost[u,run.PAPER,k] for k in range(3)) + receipt["usage"]["total_tokens"]
        scopes = ["all_complete"]
        if len(upstream[u]) == 1:
            scopes.append("cold_cost_matched")
        for scope in scopes:
            t = cohorts[scope]
            t.update(tasks=1, gate_pass=g, external_pass=s, gate_writer=a, external_total=b)
            t[f"paired_{g}_{s}"] += 1
            t["guarded_pass"] += guarded
            t["guarded_choice_calls"] += needs_choice
            t["guarded_external_total"] += b if needs_choice else b - receipt["usage"]["total_tokens"]
            if scope == "cold_cost_matched":
                prep, = upstream[u]
                if two_call_costs is not None:
                    two_call_costs[u] = (a + prep, sum(cost[u,run.PAPER,k] for k in (0,1)))
                t["gate_prep"] += prep
                t["gate_total"] += a + prep
                t["gate_cheaper_tasks"] += a+prep < b
                profile = profiles[first["profile_group"]]
                ext_cost = b if needs_choice else b - receipt["usage"]["total_tokens"]
                profile.update(tasks=1, pass_difference=g-guarded, tokens_saved=ext_cost-a-prep)
    if profile_rows:
        return list(profiles.values())
    return cohorts


if __name__ == "__main__":
    print(json.dumps(summarize(),indent=2,sort_keys=True))
