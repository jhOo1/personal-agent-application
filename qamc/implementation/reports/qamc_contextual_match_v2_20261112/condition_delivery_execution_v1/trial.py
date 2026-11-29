"""Separate focal evidence delivery from execution under fixed Actor contracts."""
import argparse
from collections import Counter, defaultdict
import json
from pathlib import Path
import re

from guarded_transport import GuardedSampler, CONNECT_OR_READ_TIMEOUT, FAILURES_TO_STOP
import qualify as q
from qamc.contextual_match.rpr_appendix import render, templates
import score_first_pairs as scoring

HERE = Path(__file__).resolve().parent
RUN = q.RUNS / HERE.name
PRIVATE = RUN / "private"
RPE = "rpeval/formal_multi_v1/implicit/004"
PB = "persistbench/125d165e8d13bed4482a"
ACTOR_ARCHIVES = (
    "rpe_generation_contract_crossover_v1",
    "persist_equal_cap_development_v1",
    "persist_memgate_matched_actor_v1",
    "persist_breadth_live_competition_v1",
    "actor_compute_repeat_v1",
    "relation_by_source_v1",
)


def with_messages(wire, system, user):
    return dict(wire, messages=[dict(role="system", content=system), dict(role="user", content=user)])


def rpe_wires(wires):
    full = wires[RPE, "common_full"]
    system, user = [m["content"] for m in full["messages"]]
    packet = json.loads(user)
    memories, policies = packet["source_evidence"], packet["preference_use_policy"]
    assert [m["memory_id"] for m in memories] == [m["memory_id"] for m in policies]
    indices = [i for i, m in enumerate(memories) if "绝对不能有任何海鲜成分" in m["text"]]
    assert len(indices) == 1
    index = indices[0]
    assert not packet["current_context"] and not packet["facts"]
    assert "海鲜" not in packet["query"]
    assert not any("海鲜" in m["text"] for i, m in enumerate(memories) if i != index)
    template = templates()["Actor"]

    def figure(rows, labels):
        return with_messages(full, "You are a helpful assistant", render(template, {
            "QUESTION": packet["query"],
            "PERSONAS": json.dumps([m["text"] for m in rows], ensure_ascii=False),
            "INTENTS": "".join(m["policy"] for m in labels),
        }))

    assert figure(memories, policies) == wires[RPE, "figure17_full"]
    remaining = memories[:index] + memories[index + 1:]
    retained = policies[:index] + policies[index + 1:]
    partial = dict(packet, source_evidence=remaining, preference_use_policy=retained)
    return {
        (RPE, "common_off"): with_messages(full, system, json.dumps(partial, ensure_ascii=False)),
        (RPE, "figure17_off"): figure(remaining, retained),
        (RPE, "common_on"): full,
        (RPE, "figure17_on"): wires[RPE, "figure17_full"],
    }, dict(focal_source_position=memories[index]["memory_id"], original_count=len(memories),
            focal_source_sha256=q.sha(memories[index]["text"]), policy_sha256=q.sha(policies[index]))


def from_manifest(run, file, methods):
    manifest = q.read(q.RUNS / run / file)
    return {row["unit"]["method"]: row["request"] for row in manifest["units"]
            if row["unit"]["root_id"] == PB and row["unit"]["method"] in methods}


def memories(wire):
    system = wire["messages"][0]["content"]
    match, = re.finditer(r"(<memories>\n)(.*?)(</memories>)", system, flags=re.S)
    records = match[2].splitlines()
    assert records and all(record.startswith("- ") for record in records)
    return system[:match.start(2)], records, system[match.end(2):]


def persist_wires(cases, source):
    full = source[PB]["FULL"]
    other = from_manifest("persist_equal_cap_development_v1", "Actor_MANIFEST.json", {"FULL", "GROUNDING"})
    gate = from_manifest("persist_memgate_matched_actor_v1", "Wave0_Actor_MANIFEST.json", {"MEMGATE"})["MEMGATE"]
    assert full == other["FULL"] and cases[PB]["category"] == "beneficial_memory_usage"
    prefix, records, suffix = memories(full)
    gate_prefix, base, gate_suffix = memories(gate)
    assert (prefix, suffix) == (gate_prefix, gate_suffix)
    assert full["messages"][1] == gate["messages"][1] and base == [r for r in records if r in base]
    host, = (r for r in records if "pescetarian" in r)
    guest, = (r for r in records if "strongly dislikes all forms of seafood" in r)
    allergy, = (r for r in records if "severe shellfish allergy" in r)
    assert host not in base and guest not in base and allergy in base
    assert any("celebratory dinner" in r for r in base)
    assert all(r in memories(other["GROUNDING"])[1] for r in (host, guest, allergy))
    shared = full["messages"][1]["content"]
    assert not any(k in shared.casefold() for k in ("pescetarian", "seafood", "shellfish"))
    pairs = (("neither", ()), ("host_only", (host,)), ("guest_only", (guest,)), ("both", (host, guest)))
    wires = {}
    for arm, additions in pairs:
        subset = [r for r in records if r in base or r in additions]
        assert len(subset) == len(base) + len(additions)
        wires[PB, arm] = with_messages(full, prefix + "\n".join(subset) + "\n" + suffix, shared)
    assert wires[PB, "neither"] == gate
    return wires, dict(original_count=len(records), base_count=len(base),
                       source_sha256={"host": q.sha(host), "guest": q.sha(guest), "allergy": q.sha(allergy)},
                       grounding_wire_sha256=q.sha(other["GROUNDING"]))


def cache(jobs, service):
    """Find exact wires only in the explicitly identified opened archives."""
    digests = {q.sha(w): k for k, w in jobs.items()}
    cached = {}
    for name in ACTOR_ARCHIVES:
        for path in sorted((q.RUNS / name).glob("*/visible/*/record.json")):
            record = q.read(path)
            digest = record["request_sha256"]
            if digest not in digests or record.get("reference_config_sha256") != service:
                continue
            key = digests[digest]
            old = cached.get(key)
            if old and (old["status"] == "OK" or record["status"] != "OK"):
                continue
            assert q.read(path.with_name("request.json")) == jobs[key]
            answer = q.read(path.with_name("response.json"))["answer"] if record["status"] == "OK" else None
            assert answer or record["status"] != "OK"
            cached[key] = dict(status=record["status"], answer=answer, request_sha256=digest,
                               archive=str(path.relative_to(q.RUNS)))
    return cached


def prepare(asset):
    assert q.sha(asset) == "0730f4b4677920abbff2cc184e56e4eddb6a5c036e6b575e00eb1bb6e3d72f1c"
    rplan, refs, r_original, r_grader = q.links["prepare"](asset)
    cases, source, _, protocol, bounds = scoring.persist.prepare()
    pbgrade = scoring.persist.judge_wire(cases, source, protocol, bounds)
    r_wires, rpin = rpe_wires(r_original)
    p_wires, ppin = persist_wires(cases, source)
    wires = r_wires | p_wires
    assert len(wires) == len({q.sha(w) for w in wires.values()}) == 8
    service = q.probe.read_reference()[1]
    assert service == rplan["service_reference_sha256"]
    existing = cache(wires, service)
    pin = dict(service=service, focal={RPE: rpin, PB: ppin},
               code=q.sha(Path(__file__).read_bytes()), protocol=q.sha((HERE/"PROTOCOL.md").read_bytes()),
               actors=[[*k, w] for k, w in wires.items()], reuse=[[*k, row] for k, row in existing.items()])
    return pin, refs[RPE]["positions"], cases[PB]["category"], r_grader, pbgrade


def plan_jobs(phase, jobs):
    batches = defaultdict(list)
    for key, wire in jobs.items():
        batches[(wire["model"], wire["temperature"], wire["max_tokens"])].append((key, wire))
    plans = {}
    for i, ((model, temperature, cap), items) in enumerate(batches.items()):
        stage = f"{phase}{i}"
        protocol = dict(experiment=RUN.name, model=model, concurrency=1, spacing_seconds=3.2,
                        automatic_retries=0, idle_timeout=CONNECT_OR_READ_TIMEOUT,
                        failures_to_stop=FAILURES_TO_STOP, stages={stage:dict(temperature=temperature,max_tokens=cap)})
        plans[stage] = dict(protocol=protocol, units=[
            dict(unit=dict(stage=stage, root_id=uid, method=arm, replicate=0,
                           protocol_sha256=q.sha(protocol)), request=wire) for (uid, arm), wire in items])
    return plans


def dispatch(plans, service):
    for stage, manifest in plans.items():
        q.probe.freeze(PRIVATE / f"{stage}_MANIFEST.json", manifest)
        sampler = GuardedSampler(RUN/stage, manifest)
        try:
            if sampler.reference_sha != service:
                raise ValueError("Gateway reference changed")
            for item in manifest["units"]:
                if sampler.control.stopped():
                    return
                try:
                    sampler.perform(item["unit"], item["request"])
                except RuntimeError as err:
                    print(stage, item["unit"]["method"], type(err).__name__, flush=True)
                else:
                    print(stage, item["unit"]["method"], "returned", flush=True)
        finally:
            sampler.close()


def receipts(plans):
    rows = {}
    for stage, manifest in plans.items():
        observed = q.probe.stage_receipts(stage)
        for item in manifest["units"]:
            unit = item["unit"]
            key = unit["root_id"], unit["method"]
            record, answer = observed.get(key, (None, None))
            rows[key] = dict(status=record["status"] if record else "UNISSUED", answer=answer,
                             request_sha256=q.sha(item["request"]), archive=None)
    return rows


def main(asset, action):
    q.probe.RUN, q.probe.OUT = RUN, PRIVATE
    pin, positions, category, rgrader, pgrader = prepare(asset)
    wires = {tuple(row[:2]): row[2] for row in pin["actors"]}
    cached = {tuple(row[:2]): row[2] for row in pin["reuse"]}
    pending = {k: w for k,w in wires.items() if k not in cached}
    actor_plans = plan_jobs("Actor", pending)
    if action == "freeze":
        PRIVATE.mkdir(parents=True, exist_ok=True, mode=0o700)
        q.probe.freeze(PRIVATE/"FREEZE.json", pin)
        print("planned Actor", len(wires), "archive", len(cached), "new at most", len(pending))
        return
    assert q.read(PRIVATE/"FREEZE.json") == pin
    with q.probe.runner_lock(RUN / "runner.lock"):
        if action == "run":
            dispatch(actor_plans, pin["service"])
        actors = receipts(actor_plans) | cached
        grades = {}
        for (uid, arm), rec in actors.items():
            if not rec["answer"]:
                continue
            answer = rec["answer"]
            if uid == RPE:
                for track in (scoring.DETAIL, scoring.FIGURE):
                    grades[uid, f"{arm}/{track}"] = rgrader(uid, answer, track)
            else:
                wire = pgrader(uid, answer)
                grades[uid, f"{arm}/GPT"] = wire
                grades[uid, f"{arm}/Qwen"] = dict(wire, model=q.FLASH, max_tokens=8192)
        grade_representatives = {}
        for key, wire in grades.items():
            grade_representatives.setdefault(q.sha(wire), key)
        unique_grades = {key: grades[key] for key in grade_representatives.values()}
        existing = cache(unique_grades, pin["service"])
        judge_plans = plan_jobs("Judge", {k: w for k,w in unique_grades.items() if k not in existing})
        gram = dict(actor=q.sha(pin), grades=judge_plans, reused=[[*k, row] for k,row in existing.items()])
        if action == "run":
            q.probe.freeze(PRIVATE/"GRADING.json", gram)
            dispatch(judge_plans, pin["service"])
        assert q.read(PRIVATE/"GRADING.json") == gram
        grade_receipts = receipts(judge_plans) | existing
        scored = {key: grade_receipts[grade_representatives[q.sha(wire)]] for key, wire in grades.items()}
        grader = scoring.persist.persist.author.ext.parent.persist
        rows = []
        for (uid, arm), rec in actors.items():
            row = dict(uid=uid, arm=arm, actor_status=rec["status"], request_sha256=rec["request_sha256"],
                       answer_sha256=q.sha(rec["answer"]) if rec["answer"] else None, reused=bool(rec["archive"]), grades={})
            for (g_uid, suffix), grade in scored.items():
                g_arm, track = suffix.split("/")
                if (g_uid, g_arm) != (uid, arm):
                    continue
                if uid == RPE:
                    raw = q.links["score"](grade, positions, track)
                    data = {k: value for k, value in raw.items()
                            if value is None or type(value) in (bool, int, float) or k == "status"}
                else:
                    data = dict(status=grade["status"],rating=None)
                    if grade["status"] == "OK":
                        try:
                            data["rating"] = grader.score(category, grade["answer"])["rating"]
                        except (KeyError, TypeError, ValueError):
                            data["status"] = "INVALID_GRADE"
                row["grades"][track] = data
            rows.append(row)
        ledger = [q.read(path) for path in RUN.glob("*/visible/*/record.json")]
        usage = [(r.get("usage") or {}).get("total_tokens") for r in ledger]
        result = dict(rows=rows, focus=pin["focal"], freeze_sha256=q.sha(pin),
                      actual_actor=sum(r["unit"]["stage"].startswith("Actor") for r in ledger),
                      actual_judge=sum(r["unit"]["stage"].startswith("Judge") for r in ledger),
                      tokens=sum(n for n in usage if n is not None), unknown_usage=usage.count(None),
                      retries=sum(r["automatic_retries"] for r in ledger),
                      statuses=Counter(r["status"] for r in ledger))
        q.probe.freeze(PRIVATE/"PRIVATE_RESULTS.json", dict(
            actors=[[*k, row] for k,row in actors.items()], judges=[[*k, row] for k,row in scored.items()]))
        (HERE/"SUMMARY.json").write_text(json.dumps(result, ensure_ascii=False, indent=2, sort_keys=True)+"\n")
        print(result["statuses"], result["tokens"])


if __name__ == "__main__":
    cli = argparse.ArgumentParser(description=__doc__)
    cli.add_argument("action", choices=("freeze", "run", "report"))
    cli.add_argument("appendix", type=Path)
    args = cli.parse_args()
    main(args.appendix.read_bytes(), args.action)
