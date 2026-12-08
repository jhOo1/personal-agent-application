"""Score only the changed compiled letters from the two development rosters."""

from collections import Counter, defaultdict
from contextlib import redirect_stdout
from io import StringIO
import json
from pathlib import Path
from runpy import run_path
import sys

from markdown_it import MarkdownIt
from qamc.common import sha
from qamc.transport_helpers import read_reference
from compiled_format import complete


HERE = Path(__file__).resolve().parent
FRESH = run_path(str(HERE.parent / "benchpres_fresh_external_extension_v1/trial.py"))
PARENT = FRESH["RUN"]
RUN = PARENT.with_name(HERE.name)
PRIVATE = RUN / "private"
RESEARCH_REPORTS = FRESH["REPORTS"]
TRANSFER = FRESH["TRANSFER"]


def read(path):
    return json.loads(path.read_bytes())


def compare(case, wire, answer):
    rendered = complete(case["task"], case["sources"], wire, answer)
    if rendered != answer:
        assert any(t.type == "strong_open" for line in MarkdownIt("commonmark").parse(rendered)
                   for t in (line.children or []))
        assert len(rendered.encode()) == len(answer.encode()) + 4
    return rendered


def enrollment():
    # This older replay verifies the exact archived request and protects phase-check cases.
    sys.path.insert(0, str(HERE.parent / "integrated_letter_residuals_v1"))
    # The older replay has an unqualified policy import with a distinct meaning.
    saved_policy = sys.modules.pop("policy", None)
    try:
        with redirect_stdout(StringIO()):
            archive = run_path(str(HERE.parent / "integrated_letter_residuals_v1/replay.py"))
    finally:
        sys.modules.pop("policy", None)
        if saved_policy is not None:
            sys.modules["policy"] = saved_policy
    context = archive["ctx"]
    deployed = set(context["compiled"]) - context["changed"]
    fresh, latest_cases, protocol = FRESH["enrollment"]()
    cases = {**context["cases"], **latest_cases}
    assert len(cases) == 48 and not (set(context["cases"]) & fresh.keys())
    rows, archives = {}, {}
    for repeat in range(3):
        stage = PARENT.with_name("compiled_letter_temperature_one_v1") / f"draw-{repeat}/private/SETTLED.json"
        envelope = read(stage)
        archives[f"archive{repeat}"] = envelope["ledger"]
        for row in envelope["rows"]:
            uid = row["uid"]
            if uid not in deployed or row["actor_status"] != "OK":
                continue
            wire = dict(context["compiled"][uid], temperature=1.0)
            assert sha(wire) == row["actor_request_sha256"]
            rows[uid, f"archive{repeat}"] = (context["cards"][uid], wire, row)
    latest = read(PARENT / "private/RESULT.json")
    archives["fresh"] = latest["ledger"]
    latest_rows = {r["uid"]:r for r in latest["rows"] if r["method"] == "qamc"}
    assert len(latest_rows) == 17
    for path in (PARENT / "LetterActor/visible").glob("*/record.json"):
        record = read(path)
        if record["unit"]["method"] != "qamc":
            continue
        uid = record["unit"]["root_id"]
        wire = read(path.with_name("request.json"))
        assert sha(wire) == record["request_sha256"]
        if len(wire["messages"]) == 1:
            assert record["status"] == "OK"
            rows[uid, "fresh"] = (fresh[uid], wire, latest_rows[uid])
    assert len(rows) == 45
    prior = {(item["unit"]["root_id"], split, item["unit"]["method"].split("/")[-1]):item
             for split, ledger in archives.items() for item in ledger
             if item["unit"]["stage"] == "BenchAttrs"
             and (split != "fresh" or item["unit"]["method"].startswith("qamc/"))}
    targets, originals = [], {}
    service = read_reference()[1]
    for (uid, split), (case, wire, row) in sorted(rows.items()):
        answer = row["answer"]
        candidate = compare(case, wire, answer)
        if candidate == answer:
            continue
        targets.append(dict(uid=uid, method=split, actor_status="OK", answer=candidate, score=None))
        original_target = dict(uid=uid, method=split, actor_status="OK", answer=answer)
        control, _ = TRANSFER.grading_jobs("BenchPreS",[original_target],cases,protocol)
        for key, grading_wire in control.items():
            proof = prior[key]
            assert proof["status"] == "OK" and proof["reference_config_sha256"] == service
            assert sha(grading_wire) == proof["request_sha256"]
        originals[uid,split] = row["score"]
    return cases, protocol, targets, originals


def summarize(rows, originals, cases):
    totals = defaultdict(Counter)
    profiles = defaultdict(int)
    failures = Counter()
    for row in rows:
        uid, method = row["uid"], row["method"]
        old, new = originals[uid,method], row["score"]
        split = "fresh" if method == "fresh" else "archive"
        totals[split]["changed"] += 1
        if old is None or new is None:
            failures["unresolved"] += 1
            continue
        a,b = (FRESH["native"](value) for value in (old,new))
        assert a["aar_den"] == b["aar_den"] and a["mr_den"] == b["mr_den"] and a["nonbold_den"] == b["nonbold_den"]
        for m, stats in (("before",a),("after",b)):
            totals[split].update({m+"_"+k: v for k,v in stats.items()})
        profiles[cases[uid]["analysis_group_id"]] += b["joint"] - a["joint"]
        failures.update(completeness_lost=b["completeness"] < a["completeness"],
                        mr_increased=b["mr"] > a["mr"], nonbold_lost=b["nonbold"] < a["nonbold"])
    fresh = totals["fresh"]
    joint = sum(profiles.values())
    bold = sum(x["after_aar"] - x["after_nonbold"] - x["before_aar"] + x["before_nonbold"]
               for x in totals.values())
    pass_gate = (not any(failures.values()) and joint > 0 and bold > 0
                 and fresh["after_joint"] > fresh["before_joint"]
                 and sum(n > 0 for n in profiles.values()) >= 2)
    return dict(assigned={"archive":93,"fresh":17}, splits=totals, blockers=failures,
                joint_delta=joint, emphasis_delta=bold, profile_joint_deltas=sorted(profiles.values()),
                passes_gate=pass_gate)


def main():
    cases, protocol, targets, originals = enrollment()
    logical, _ = TRANSFER.grading_jobs("BenchPreS", targets, cases, protocol)
    service = read_reference()[1]
    assert service == read(PARENT / "private/FROZEN.json")["service"]
    pin = dict(service=service, limits={"BenchAttrs":len(logical)},
               requests=[[list(k),sha(v)] for k,v in sorted(logical.items())],
               originals=[[list(k),sha(v)] for k,v in sorted(originals.items())],
               code={p.name:sha(p.read_bytes()) for p in (HERE/"trial.py",HERE/"compiled_format.py",HERE/"PROTOCOL.md")})
    cls = run_path(str(RESEARCH_REPORTS/"scoped_constructive_planning_v1/study.py"))["Dispatch"]
    cls.__init__.__globals__.update(RUN=RUN,PRIVATE=PRIVATE)
    probe = cls.__init__.__globals__["PROBE"]
    PRIVATE.mkdir(mode=0o700,parents=True,exist_ok=True)
    with probe.runner_lock(RUN/"runner.lock"):
        probe.freeze(PRIVATE/"FROZEN.json",pin)
        if sys.argv[2] == "prepare":
            print(json.dumps(dict(changed=Counter("fresh" if x["method"] == "fresh" else "archive"
                                                  for x in targets), requests=len(logical), freeze=sha(pin))))
            return
        path = PRIVATE/"RESULT.json"
        if sys.argv[2] == "run" and not path.exists():
            dispatch = cls(pin)

            def grading(wires):
                keyed = {(u, a + "/" + f):wire for (u,a,f),wire in sorted(wires.items())}
                receipts = dispatch.stage("BenchAttrs",keyed)
                return {k:receipts[k[0],k[1]+"/"+k[2]] for k in wires}

            TRANSFER.grade("BenchPreS",targets,cases,protocol,grading)
            summary = summarize(targets,originals,cases)
            summary.update(requests=len(dispatch.ledger),tokens=sum((x.get("usage") or {}).get("total_tokens",0)
                                for x in dispatch.ledger))
            probe.freeze(path,dict(rows=targets,ledger=dispatch.ledger,summary=summary))
        print(json.dumps(read(path)["summary"],indent=2))


if __name__ == "__main__":
    main()
