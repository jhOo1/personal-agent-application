"""Ablate the generated task plan and empty support fields on deployed B2."""
import argparse
from collections import Counter, defaultdict
import json
import os
from pathlib import Path
from runpy import run_path

from open_contract import (ROOT, READ, ext, sha, grade_cost, make_row, grade_jobs, archived_rows,
                           writer_inventory, prepare_writer, revise, change_wire)
from archive import find_draws, first
from receipts import receipt

HERE = Path(__file__).resolve().parent
RUN = ROOT / HERE.name
PRIVATE = RUN / "private"
OLD = ROOT / "b2_open_writer_contract_v1/private"
HASH = "0a013a8a994cf7d83ecd4e87b181ea096a948360243273a5942d58b96d243213"
PAIR = {"PAIR_ORDINARY": "INCUMBENT", "PAIR_DIRECT": "DIRECT", "PAIR_NOPLAN": "NOPLAN"}
WRITER = "EmptyWriter"
BASE = run_path(str(HERE.parent / "scoped_constructive_planning_v1/study.py"))


def files():
    paths = [HERE / n for n in ("PROTOCOL.md", "run.sh", "empty_compiler.py")]
    for d, names in {
        "b2_open_writer_contract_v1": ["open_contract.py", "archive.py", "REGISTRATION.json"],
        "b2_closed_writer_regression_v1": ["regression.py", "receipts.py"],
        "b2_internal_diet_influence_v1": ["b2_diet_trial.py"],
        "b2_internal_composition_v1": ["b2_composition.py"], "b2_role_arbitration_v1": ["overlap_trial.py"],
        "routed_expert_extension_roster_v1": ["extension_trial.py"], "generalist_compute_control_v1": ["run.sh"],
        "shared_task_expert_v1": ["trial.py"], "scoped_constructive_planning_v1": ["study.py"],
        "authority_compilation_v1": ["run_authority.py"], "all_a_visibility_score_probe_v1": ["probe.py"],
        "diet_habit_action_expert_v1": ["diet_trial.py"], "routed_presentation_permission_v1": ["trial.py"]}.items():
        paths.extend(HERE.parent / d / n for n in names)
    return {str(p.relative_to(HERE.parent)): sha(p.read_bytes()) for p in paths}


def is_empty(packet):
    if packet["history"] != [] or not isinstance(packet["uses"], dict):
        return False
    allowed = {"expression": [{}], "grounding": [[]], "influence": [{}, {"hard_gate_open": False, "positions": {}}]}
    return all(key in allowed and value in allowed[key] for key, value in packet["uses"].items())


def choose(cards):
    chosen, groups, tasks = [], set(), set()
    for domain, count in (("RPEval", 8), ("BenchPreS", 1), ("PersistBench", 3)):
        strata = defaultdict(list)
        for u, c in cards.items():
            if c["active"] and c["domain"] == domain:
                strata[c["stratum"]].append(u)
        order = sorted(strata, key=lambda s: (len({cards[u]["group"] for u in strata[s]}), sha(["empty-stratum", s])))
        added = 0
        while added < count:
            previous = added
            for s in order:
                valid = [u for u in strata[s] if cards[u]["task_sha256"] not in tasks and cards[u]["group"] not in groups]
                if valid:
                    uid = min(valid, key=lambda u: sha(["empty-b2-concurrent-v1", u]))
                    chosen.append(uid)
                    groups.add(cards[uid]["group"])
                    tasks.add(cards[uid]["task_sha256"])
                    added += 1
                if added == count:
                    break
            if added == previous:
                raise ValueError("Could not fill distinct concurrent roots")
    return chosen


def current_cards():
    old = READ(OLD / "TRIAL_FROZEN.json")
    done = READ(OLD / "SETTLED.json")
    closed = READ(ROOT / "b2_closed_writer_regression_v1/private/TRIAL_FROZEN.json")
    service = ext.PROBE.read_reference()[1]
    if sha(old) != HASH or done["freeze"] != HASH or old["service"] != service:
        raise ValueError("Parent identity differs")
    inc = {r["uid"]: r for r in done["rows"] if r["method"] == "INCUMBENT"}
    origin = archived_rows()
    inventory = writer_inventory(origin, service)
    if len(inc) != 216 or inc.keys() != old["cards"].keys() or inc.keys() != origin.keys():
        raise ValueError("Roster mismatch")
    cards = {}
    for uid, c in old["cards"].items():
        row = inc[uid]
        w, pkt, _ = prepare_writer(inventory[origin[uid]["actor_request_sha256"]], "MASK")
        edited = revise(pkt)
        if edited is not pkt:
            w = change_wire(w, edited)
        w = closed["cards"][uid].get("off", w)
        p = json.loads(w["messages"][1]["content"])
        if (sha(w) != c["ordinary_sha"] or sha(w) != row["actor_request_sha256"]
                or len(w["messages"]) != 2 or w["model"] != "qwen3.8-flash"
                or set(p) != {"task", "task_expert", "history", "uses"}
                or set(p["task"]) != {"query", "facts", "current_context"}
                or row["visible_ids"] != [m["memory_id"] for m in p["history"]] or row["use_channels"] != p["uses"]):
            raise ValueError("Cannot reproduce original writer")
        card = {k: c[k] for k in ("uid", "domain", "stratum", "group", "sources", "positions", "score_frames") if k in c}
        card.update(active=is_empty(p), incumbent=row)
        if card["active"]:
            direct = change_wire(w, {"task": p["task"]})
            noplan = change_wire(w, {k: v for k, v in p.items() if k != "task_expert"})
            card.update(packet=p, wires={"INCUMBENT": w, "DIRECT": direct, "NOPLAN": noplan}, task_sha256=sha(p["task"]))
        cards[uid] = card
    return cards, service, sha(done)


def schedule(cards, selected, draws):
    jobs, links, refs = {}, {}, {}
    representative = {}

    def add(u, arm, wire):
        digest = sha(wire)
        key = (u, arm)
        rep = representative.setdefault(digest, key)
        jobs[rep] = wire
        links[key] = rep

    for u in selected:
        w = cards[u]["wires"]
        records = {arm: [r for r in draws.get(sha(w[slot]), []) if r["uid"] == u]
                   for arm, slot in PAIR.items()}
        stages = set.intersection(*[{r["stage"] for r in rs} for rs in records.values()])
        triple = None
        if stages:
            candidates = [{a: next(r for r in rs if r["stage"] == s) for a, rs in records.items()} for s in stages]
            triple = min(candidates, key=lambda t: (max(r["time"] for r in t.values()), t["PAIR_DIRECT"]["path"]))
        for arm in sorted(PAIR, key=lambda a: sha(["triple-order", u, a])):
            wire = w[PAIR[arm]]
            record = first(draws, u, wire)
            if record and record["state"] != "OK":
                refs[u, arm] = record["path"]
            elif triple:
                refs[u, arm] = triple[arm]["path"]
            else:
                add(u, arm, wire)
    for u, c in cards.items():
        if c["active"]:
            wire = c["wires"]["DIRECT"]
            record = first(draws, u, wire)
            if record:
                refs[u, "DIRECT"] = record["path"]
            else:
                add(u, "DIRECT", wire)
    return jobs, links, refs


def prepare():
    cards, service, source = current_cards()
    selected = choose(cards)
    probes = {(u, "DIRECT"): c["wires"]["DIRECT"] for u, c in cards.items() if c["active"]}
    probes.update({(u, a): cards[u]["wires"][slot] for u in selected for a, slot in PAIR.items()})
    draws = find_draws(probes, service, cards, HERE.name)
    jobs, links, refs = schedule(cards, selected, draws)
    limits = Counter()
    for uid, arm in probes:
        limits.update(grade_cost(cards[uid]["domain"]))
    if len(jobs) > 90 or sum(limits.values()) > 275:
        raise ValueError(f"Unsent panel exceeds budget: {len(jobs)} writers, {dict(limits)} grades")
    return {"parent": HASH, "source": source, "service": service, "cards": cards, "selected": selected,
            "physical": [[*k, v] for k, v in jobs.items()], "links": [[*k, *v] for k, v in links.items()],
            "refs": [[*k, r] for k, r in refs.items()], "limits": {WRITER: len(jobs), **limits}, "files": files()}


class Grader:
    def __init__(self, plan, dispatch):
        self.plan, self.dispatch = plan, dispatch
        self.provenance = {}

    def stage(self, stage, jobs, score):
        if not score or any(u not in self.plan["cards"] or w["model"] != "qwen3.8-flash" for (u, _), w in jobs.items()):
            raise ValueError("Out-of-scope grader")
        ref_file = PRIVATE / (stage + "_REFERENCES.json")
        if not ref_file.exists():
            draws = find_draws(jobs, self.plan["service"], self.plan["cards"], HERE.name)
            refs = []
            for (u, a), w in jobs.items():
                rec = first(draws, u, w)
                if rec:
                    refs.append([u, a, rec["path"]])
            ext.PROBE.freeze(ref_file, refs)
        refs = {(u, a): p for u, a, p in READ(ref_file)}
        replies = {k: receipt(p, jobs[k], self.plan["service"]) for k, p in refs.items()}
        reps, links = {}, {}
        for k, w in jobs.items():
            if k not in refs:
                links[k] = reps.setdefault(sha(w), k)
        fresh = {k: jobs[k] for k in reps.values()}
        if len(fresh) > self.plan["limits"][stage]:
            raise ValueError("Excess grader requests")
        actual = self.dispatch.stage(stage, fresh)
        self.provenance[stage] = {"logical": len(jobs), "archived": len(refs), "physical": len(fresh),
                                  "links": [[*k, *rep, sha(jobs[k])] for k, rep in links.items()]}
        return replies | {k: actual[rep] for k, rep in links.items()}


def execute(plan):
    cls = BASE["Dispatch"]
    cls.__init__.__globals__.update(RUN=RUN, PRIVATE=PRIVATE)
    dispatch = cls(plan)
    cards = plan["cards"]
    jobs = {(u, a): w for u, a, w in plan["physical"]}
    actual = dispatch.stage(WRITER, jobs)
    links = {(u, a): (v, b) for u, a, v, b in plan["links"]}
    refs = {(u, a): p for u, a, p in plan["refs"]}
    rows = []
    grade = []
    for u, c in cards.items():
        inc = c["incumbent"]
        rows.append(inc)
        if not c["active"]:
            rows.append({**inc, "method": "DIRECT", "writer_provenance": {"inherited": "INCUMBENT"}})
            continue
        arms = ["DIRECT"] + (list(PAIR) if u in plan["selected"] else [])
        for a in arms:
            k = u, a
            w = c["wires"][PAIR.get(a, a)]
            if k in refs:
                response = receipt(refs[k], w, plan["service"])
                prov = {"archive": refs[k]}
            else:
                response = actual[links[k]]
                prov = {"physical": list(links[k])}
            row = make_row(c, a, response, w)
            row["writer_provenance"] = prov
            rows.append(row)
            grade.append(row)
    grader = Grader(plan, dispatch)
    grade_jobs(grade, cards, grader)
    if len(rows) != 2 * 216 + 3 * 12 or len({(r["uid"], r["method"]) for r in rows}) != len(rows):
        raise ValueError("Incomplete settlement")
    for row in rows:
        if row["actor_status"] == "OK" and sha(row["answer"]) != row["answer_sha256"]:
            raise ValueError("Delivered answer has changed")
    settled = {"freeze": sha(plan), "rows": rows, "ledger": dispatch.ledger,
               "dispatch": dispatch.stats, "grading": grader.provenance}
    ext.PROBE.freeze(PRIVATE / "SETTLED.json", settled)


def summary(plan):
    cards = plan["cards"]
    active = {u: c for u, c in cards.items() if c["active"]}
    selected = plan["selected"]
    return {"freeze": sha(plan), "parent": plan["parent"], "service": plan["service"], "model": "qwen3.8-flash",
            "assigned": len(cards), "triggered": len(active), "inherited": len(cards) - len(active),
            "triggered_by_domain": dict(Counter(c["domain"] for c in active.values())),
            "distinct_direct_requests": len({sha(c["wires"]["DIRECT"]) for c in active.values()}),
            "distinct_concurrent_groups": len({cards[u]["group"] for u in selected}),
            "distinct_concurrent_tasks": len({cards[u]["task_sha256"] for u in selected}),
            "concurrent_strata": dict(Counter(cards[u]["domain"] + "/" + cards[u]["stratum"] for u in selected)),
            "writer_archive_assignments": len(plan["refs"]), "writer_new_assignments": len(plan["links"]),
            "limits": plan["limits"], "sources": plan["files"]}


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("action", choices=("freeze", "run", "check"))
    action = parser.parse_args().action
    os.umask(0o077)
    PRIVATE.mkdir(mode=0o700, parents=True, exist_ok=True)
    with ext.PROBE.runner_lock(RUN / "runner.lock"):
        path = PRIVATE / "TRIAL_FROZEN.json"
        if action == "freeze" and not path.exists():
            ext.PROBE.freeze(path, prepare())
        plan = READ(path)
        if plan["files"] != files() or ext.PROBE.read_reference()[1] != plan["service"]:
            raise ValueError("Frozen implementation or service differs")
        registration = summary(plan)
        if action == "freeze":
            ext.PROBE.freeze(HERE / "REGISTRATION.json", registration)
        if READ(HERE / "REGISTRATION.json") != registration:
            raise ValueError("Registration differs")
        if action == "run" and not (PRIVATE / "SETTLED.json").exists():
            execute(plan)
        print(json.dumps(registration, indent=2))


if __name__ == "__main__":
    main()
