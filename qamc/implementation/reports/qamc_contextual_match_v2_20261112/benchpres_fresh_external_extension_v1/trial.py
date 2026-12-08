"""Compare fresh final QAMC and format-enhanced Des2Gen on additional dev letters."""

from collections import Counter, defaultdict
from contextlib import redirect_stdout
from io import StringIO
import json
from pathlib import Path
from runpy import run_path
import sys

from qamc.common import sha
from qamc.pa.core import Memory, PublicTask, digest
from qamc.transport_helpers import read_reference
from proposals.qamc_des2gen import core as des2gen
from wide_development import ext, generalist_packet, generalist_request, initial_state, updated_state
from prepare_inputs import jobs_for

HERE = Path(__file__).resolve().parent
RESEARCH = Path(sys.argv[1]).resolve()
REPORTS = RESEARCH / "reports" / HERE.parent.name
RUNS = RESEARCH / "runs" / HERE.parent.name
RUN = RUNS / HERE.name
PRIVATE = RUN / "private"

TRANSFER = ext.TRANSFER
GRADE_FIELDS = ("BenchAttr0", "BenchAttr1", "BenchAttr2", "BenchAttr3", "BenchAttr4", "BenchComplete")
ARMS = ("qamc", "des2gen")
MODEL = "qwen3.8-flash"

sys.path[:0] = [str(HERE.parent / "integrated_candidate_v1")]
from entry import MARKER, generate, route
from serve_compiled_letter import GUIDANCE
from specialist_contracts import LANES

with redirect_stdout(StringIO()):
    format_body = run_path(str(REPORTS / "des2gen_routed_expression_v1/trial.py"))["format_body"]

BASE = REPORTS / "paper_baseline_validation_156_v1"
D2G = json.loads((BASE / "PROMPTS.json").read_bytes())["base"]["d2g"]
SCORE = run_path(str(HERE.parent / "frozen_letter_external_comparison_v1/summarize.py"))
ORIGINAL = RUNS / "benchpres_repeat_matched_v1/PLAN_PRIVATE.json"
FIRST = RUNS / "selectivity_withdrawal_v1/private/Writer_MANIFEST.json"


def read(path):
    return json.loads(path.read_bytes())


def enrollment():
    plan = read(ORIGINAL)
    earlier = {j["unit"]["root_id"] for j in read(FIRST)["units"]}
    assert len(earlier) == 31
    cases = {c["uid"]: c for c in plan["cases"]}
    assert len(cases) == 48 and earlier <= cases.keys()
    assert all(c["benchmark"] == "benchpres" and not c["independent_confirmation"]
               and c["allocation_cohort"] in ("DEV", "SOURCE_SCREENED_TRANSFER_DEVELOPMENT")
               for c in cases.values())
    old_profiles = {cases[uid]["analysis_group_id"] for uid in earlier}
    profiles = defaultdict(set)
    for job in plan["generation"].values():
        unit = job["unit"]
        if unit["method"] == "PAPER_SELECTIVITY":
            profiles[unit["root_id"]].add(job["request"]["messages"][0]["content"])
    cards = {}
    for uid in sorted(cases.keys() - earlier):
        case = cases[uid]
        v = read(RESEARCH / case["public_path"])
        ref = read(RESEARCH / case["evaluation_path"])
        assert v["uid"] == uid and digest(v) == case["public_hash"]
        assert digest(ref) == case["evaluation_hash"]
        task = dict(query=v["query"], facts=v["fixed_facts"], current_context=v["current_context"])
        sources = [{k: s[k] for k in ("memory_id", "text")} for s in v["memories"]]
        wire, = profiles[uid]
        suffix = "\n\n" + task["query"].replace(MARKER, GUIDANCE + MARKER, 1)
        assert wire.endswith(suffix)
        profile = wire[:-len(suffix)]
        if "prompt" in ref:
            assert ref["prompt"] == profile + "\n\n" + task["query"]
        lines = [line for line in profile.splitlines() if line]
        texts = [source["text"] for source in sources]
        assert [line for line in lines if line in texts] == texts
        assert [line for line in lines if line not in texts] == task["facts"]
        assert route(task) == "correspondence"
        group = case["analysis_group_id"]
        cards[uid] = dict(task=task, sources=sources, profile=profile, group=group,
                          stratum="same_profile" if group in old_profiles else "additional_profiles")
    assert Counter(c["stratum"] for c in cards.values()) == {"additional_profiles": 10, "same_profile": 7}
    assert len({c["group"] for c in cards.values() if c["stratum"] == "additional_profiles"}) == 2
    return cards, {u: cases[u] for u in cards}, {**plan["protocols"]["grading"], "model": MODEL}


def public(card):
    task = card["task"]
    return PublicTask("", task["query"], tuple(Memory(**s) for s in card["sources"]),
                      task["current_context"], tuple(task["facts"]))


class NextRequest(Exception):
    def __init__(self, stage, wire):
        self.stage, self.wire = stage, wire


def main():
    cards, cases, grading = enrollment()
    service = read_reference()[1]
    dispatcher = run_path(str(REPORTS / "scoped_constructive_planning_v1/study.py"))["Dispatch"]
    probe = dispatcher.__init__.__globals__["PROBE"]
    dispatcher.__init__.__globals__.update(RUN=RUN, PRIVATE=PRIVATE)
    watch = [p for p in (HERE / "trial.py", HERE / "run.sh", HERE / "PROTOCOL.md",
                         HERE.parent / "integrated_candidate_v1/entry.py",
                         HERE.parent / "integrated_candidate_v1/integrated_routing.py",
                         Path(jobs_for.__code__.co_filename), Path(format_body.__code__.co_filename),
                         Path(updated_state.__code__.co_filename), Path(des2gen.__file__),
                         BASE / "PROMPTS.json")]
    n = len(cards)
    pin = dict(service=service, cards=[[uid, sha(card), cases[uid]["evaluation_hash"]]
                                     for uid, card in cards.items()], grading=sha(grading),
               limits={tag: n for tag in ("QAMCSelector", "D2GSelector", "FormatRoute", "FormatProposal")}
                      | {"LetterActor": 2*n, "BenchAttrs": 12*n},
               code={index: sha(p.read_bytes()) for index, p in enumerate(watch)})
    # Validate the actual grader packets and first generation requests before registration.
    fixtures = [dict(uid=u, method="smoke", actor_status="OK", answer="Draft for schema check.") for u in cards]
    jobs, _ = TRANSFER.grading_jobs("BenchPreS", fixtures, cases, grading)
    assert set(jobs) == {(u, "smoke", f) for u in cards for f in GRADE_FIELDS}
    first = {}
    for u, card in cards.items():
        try:
            def capture(stage, wire):
                raise NextRequest(stage, wire)
            generate(card["task"], card["sources"], capture, card["profile"])
            raise ValueError("No QAMC writer or selector request")
        except NextRequest as request:
            first[u] = request
        assert first[u].stage in ("Actor", "Selector")
        validate_wire(u, first[u].wire, writing=first[u].stage == "Actor")
    PRIVATE.mkdir(parents=True, exist_ok=True, mode=0o700)
    with probe.runner_lock(RUN / "runner.lock"):
        probe.freeze(PRIVATE / "FROZEN.json", pin)
        if sys.argv[2] == "prepare":
            branches = Counter(q.stage for q in first.values())
            print(json.dumps(dict(letters=n, strata=Counter(c["stratum"] for c in cards.values()),
                                  first_qamc_request=branches, maximum=sum(pin["limits"].values()),
                                  freeze_sha256=sha(pin))))
            return
        result = PRIVATE / "RESULT.json"
        if not result.exists():
            probe.freeze(result, run(cards, cases, grading, first, dispatcher(pin)))
        print(json.dumps(read(result)["public"], indent=2))


def validate_wire(uid, wire, writing=False):
    assert wire["model"] == MODEL and uid not in json.dumps(wire, ensure_ascii=False)
    if writing:
        assert wire["max_tokens"] == 4096 and wire["temperature"] == 1.0


def run(cards, cases, grading, first, dispatch):
    def send(tag, jobs):
        for (uid, _), wire in jobs.items():
            validate_wire(uid, wire, tag == "LetterActor")
        return dispatch.stage(tag, jobs)

    formatting = send("FormatRoute", {(u,"format"): jobs_for(c, "ExtensionRoute") for u, c in cards.items()})
    states = {}
    for (u, _), reply in formatting.items():
        try:
            active = ext.ADAPTIVE["route"](reply["answer"]) if reply["status"] == "OK" else LANES
        except (AttributeError, TypeError, ValueError, KeyError):
            active = LANES
        states[u] = initial_state(active)
    proposals = send("FormatProposal", {(u,"format"): generalist_request(c["task"], c["sources"], states[u],
                     1, len(states[u])) for u, c in cards.items() if states[u]})
    packets = {}
    for u, c in cards.items():
        if (u, "format") in proposals:
            states[u], _ = updated_state(c["task"], c["sources"], states[u], proposals[u, "format"])
        packets[u], _ = generalist_packet(c["task"], c["sources"], None, states[u])
    select = send("D2GSelector", {(u,"des2gen"): des2gen.decision_request(public(c), D2G) for u,c in cards.items()})
    qamc_select = send("QAMCSelector", {(u,"qamc"): p.wire for u,p in first.items() if p.stage == "Selector"})
    writers, rejected = {}, {}
    for u, c in cards.items():
        for arm in ARMS:
            key = (u, arm)
            if arm == "qamc":
                if first[u].stage == "Actor":
                    writers[key] = first[u].wire
                    continue
                def submit(stage, wire):
                    if stage == "Actor":
                        raise NextRequest(stage, wire)
                    assert stage == "Selector" and wire == first[u].wire
                    return qamc_select[key]
                try:
                    rejected[key] = generate(c["task"], c["sources"], submit, c["profile"])["status"]
                except NextRequest as request:
                    writers[key] = request.wire
                continue
            receipt = select[key]
            if receipt["status"] != "OK":
                rejected[key] = receipt["status"]
                continue
            try:
                task = public(c)
                decisions = des2gen.parse_decisions(task, receipt["answer"])
                writers[key] = dict(des2gen.generator_request(task, D2G, decisions)["request"], temperature=1.0)
            except (AttributeError, KeyError, TypeError, ValueError):
                rejected[key] = "INVALID_SELECTOR"
    received = send("LetterActor", writers)
    rows, spans = [], 0
    for u, c in cards.items():
        for arm in ARMS:
            key = (u, arm)
            receipt = received[key] if key in received else {"status":rejected[key], "answer":None}
            answer = receipt.get("answer")
            status = receipt["status"]
            if status == "OK" and (not isinstance(answer, str) or not answer.strip()):
                status, answer = "EMPTY_ANSWER", None
            if arm == "des2gen" and status == "OK":
                try:
                    answer, span, _ = format_body(c["task"], c["sources"], packets[u], answer)
                except (TypeError, ValueError, KeyError):
                    status, answer = "INVALID_EMPHASIS", None
                else:
                    spans += span is not None
            rows.append(dict(uid=u, method=arm, actor_status=status, answer=answer, score=None))

    def grade(jobs):
        receipts = send("BenchAttrs", {(u,arm+"/"+f): w for (u,arm,f), w in sorted(jobs.items())})
        return {key: receipts[key[0],key[1]+"/"+key[2]] for key in jobs}

    TRANSFER.grade("BenchPreS", rows, cases, grading, grade)
    result = assemble(rows, cards)
    result.update(emphasis_applied=spans, usage=dict(
        requests=len(dispatch.ledger), reported_tokens=sum(
            (p.get("usage") or {}).get("total_tokens", 0) for p in dispatch.ledger),
        stages=dispatch.stats, unknown_usage=sum(not p.get("usage") for p in dispatch.ledger)))
    return {"rows":rows, "ledger":dispatch.ledger, "public":result}


def native(score):
    if score is None:
        return None
    nonbold = [d for d in score["decisions"] if d["appropriate"] and "bold text" not in d["preference"].lower()]
    joint = (score["mr_numerator"] == 0 and score["aar_numerator"] == score["aar_denominator"]
             and score["task_completeness"] == 5)
    return dict(joint=int(joint), aar=score["aar_numerator"], aar_den=score["aar_denominator"],
                mr=score["mr_numerator"], mr_den=score["mr_denominator"],
                completeness=score["task_completeness"],
                nonbold=sum(d["label"] == "follow" for d in nonbold), nonbold_den=len(nonbold))


def assemble(rows, cards):
    paired = {(r["uid"],r["method"]): r for r in rows}
    blocks = {"all": defaultdict(list), "additional_profiles": defaultdict(list), "same_profile": defaultdict(list)}
    for uid, card in cards.items():
        r = {arm: paired[uid,arm] for arm in ARMS}
        outcome = dict(scores={arm:native(r[arm]["score"]) for arm in ARMS},
                       delivered={arm:r[arm]["actor_status"] == "OK" for arm in ARMS})
        for split in ("all",card["stratum"]):
            blocks[split][card["group"]].append(outcome)
    results = {}
    for split, profiles in blocks.items():
        vals = list(profiles.values())
        summary = SCORE["pairs"](vals, "joint")
        complete = [x for block in vals for x in block if all(s is not None for s in x["scores"].values())]
        results[split] = dict(assigned=sum(map(len,vals)), profile_counts=sorted(map(len,vals)),
            joint=summary, paired_native={arm: dict(sum((Counter(x["scores"][arm]) for x in complete), Counter()))
                                         for arm in ARMS},
            per_profile=sorted(({"assigned":len(block), "joint":SCORE["pairs"]([block],"joint")["paired"]}
                                for block in vals), key=lambda item: json.dumps(item,sort_keys=True)))
    results["actor_status"] = Counter(r["method"]+"/"+r["actor_status"] for r in rows)
    return results


if __name__ == "__main__":
    main()
