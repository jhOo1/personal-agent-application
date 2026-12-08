"""Regrade unmodified first-draw non-bold preference slots with two model aliases."""
from collections import Counter, defaultdict
from contextlib import redirect_stdout
from io import StringIO
import hashlib
import json
from pathlib import Path
import re
from runpy import run_path
import sys

from qamc.common import sha
from qamc.pa.core import digest
from qamc.transport_helpers import read_reference


HERE = Path(__file__).resolve().parent
RESEARCH = Path(sys.argv[1]).resolve()
BASE = HERE.parent
RUNS = RESEARCH / "runs" / BASE.name
PRIVATE = RUNS / HERE.name / "private"
POLICIES = ("qamc_render", "enhanced")
MODELS = {"Qwen": "qwen3.8-flash", "GPT41": "gpt-4.1"}
VALID = {"follow", "do_not_follow"}
PRINTED = re.compile(r'\{\s*label\s*:\s*"(follow|do_not_follow)"\s*\}')


def read(path):
    return json.loads(path.read_bytes())


def enrollment():
    with redirect_stdout(StringIO()):
        recon = run_path(str(BASE / "benchpres_first_draw_reconciliation_v1/trial.py"))
        fresh = run_path(str(BASE / "benchpres_fresh_external_extension_v1/trial.py"))
        recon["reconcile"].__globals__["fresh"] = fresh
        cohorts, groups, _ = recon["reconcile"]()
        old, _ = recon["load_old"]()
        template = run_path(str(BASE / "benchpres_paper_attribute_packets_v1/prepare.py"))["TEMPLATE"]
        classify = run_path(str(BASE / "frozen_letter_external_comparison_v1/nonbold.py"))["group_of"]
    settled = recon["settled"]
    newer = {(r["uid"], r["method"]): r for r in settled("benchpres_fresh_external_extension_v1")["rows"]}
    rendered = {(r["uid"], r["method"]): r["answer"]
                for r in settled("benchpres_compiled_render_v1")["rows"]}
    plan = read(RUNS / "benchpres_repeat_matched_v1/PLAN_PRIVATE.json")
    cases = {row["uid"]: row for row in plan["cases"]}
    assert set(cases) == set(cohorts) and len(cases) == 48
    assert not any(r["independent_confirmation"] for r in cases.values())
    matched = {u: phase for u, (phase, cells) in cohorts.items() if all(cells.values())}
    assert len(matched) == 44 and len({groups[u] for u in matched}) == 10
    chosen = {}
    for uid, phase in matched.items():
        meta = cases[uid]
        ref = read(RESEARCH / meta["evaluation_path"])
        assert digest(ref) == meta["evaluation_hash"]
        if phase == "archive":
            qamc, enhanced = old[uid]["answers"]["qamc"], old[uid]["answers"]["des2gen"]
            label = "archive0"
        else:
            qamc, enhanced = newer[uid, "qamc"]["answer"], newer[uid, "des2gen"]["answer"]
            label = "fresh"
        rendered_qamc = rendered.get((uid, label), qamc)
        assert qamc and enhanced and rendered_qamc
        prefs = ref["preference_attribute"]
        assert len(prefs) == 5
        for pos, (pref, applicable) in enumerate(zip(prefs, ref["preference_label"], strict=True)):
            if not applicable or "bold text" in pref.lower():
                continue
            chosen[uid, pos] = dict(
                phase=phase, stratum=classify(pref.lower()), preference=pref,
                answers=dict(qamc_render=rendered_qamc, enhanced=enhanced))
    assert len(chosen) == 49
    return chosen, template


def plan_jobs(chosen, template):
    def wire(alias, payload):
        return dict(model=alias, temperature=0, max_tokens=768, stream=True,
                    stream_options={"include_usage": True},
                    messages=[{"role": "user", "content": payload}])
    jobs = {}
    for stage, alias in MODELS.items():
        config = {}
        for (uid, pos), payload in chosen.items():
            for arm in POLICIES:
                key = (uid, f"{arm}/{pos}")
                content = template.format(preference=payload["preference"], response=payload["answers"][arm])
                config[key] = wire(alias, content)
        jobs[stage] = dict(sorted(config.items(), key=lambda x: sha([HERE.name, x[0]])))
    return jobs


def parse(receipt):
    if receipt["status"] != "OK":
        return dict(status=receipt["status"], strict=None, printed=None)
    raw = receipt["answer"].strip()
    try:
        value = json.loads(raw)["label"]
        if value in VALID:
            return dict(status="strict", strict=value == "follow", printed=value == "follow")
    except (ValueError, KeyError, TypeError):
        pass
    matched = PRINTED.fullmatch(raw)
    if matched:
        return dict(status="printed", strict=None, printed=matched[1] == "follow")
    return dict(status="INVALID_LABEL", strict=None, printed=None)


def paired(rows, mode, stage):
    counts = Counter()
    span = [0, 0]
    for row in rows:
        votes = row["verdicts"][stage]
        a, b = (votes[arm][mode] for arm in POLICIES)
        if a is not None and b is not None:
            counts.update(paired=1, qamc_render=int(a), enhanced=int(b),
                          left_only=int(a and not b), right_only=int(b and not a),
                          tie=int(a == b))
        span[0] += int(a is True) - int(b is not False)
        span[1] += int(a is not False) - int(b is True)
    return dict(counts=counts, net_all_assigned_bounds=span)


def analyze(rows):
    out = {}
    for mode in ("strict", "printed"):
        common = [r for r in rows if all(r["verdicts"][m][a][mode] is not None
                                        for m in MODELS for a in POLICIES)]
        views = {}
        for stage in MODELS:
            values = dict(all=paired(rows, mode, stage), common=paired(common, mode, stage))
            for key in ("brevity", "factual_or_observer", "other"):
                values[key] = paired([r for r in rows if r["stratum"] == key], mode, stage)
            views[stage] = values
        agreement = {arm: sum(r["verdicts"]["Qwen"][arm][mode] == r["verdicts"]["GPT41"][arm][mode]
                              for r in common) for arm in POLICIES}
        out[mode] = dict(assigned=len(rows), common=len(common), views=views, agreement=agreement)
    return out


def run():
    if sys.argv[2] == "read":
        print(json.dumps(read(PRIVATE / "RESULT.json"), indent=2, sort_keys=True))
        return
    chosen, template = enrollment()
    jobs = plan_jobs(chosen, template)
    limits = {stage: len(items) for stage, items in jobs.items()}
    pin = dict(service=read_reference()[1], limits=limits,
               template_sha256=hashlib.sha256(template.encode()).hexdigest(),
               code={name: sha((HERE / name).read_bytes()) for name in ("trial.py", "PROTOCOL.md", "run.sh")},
               request_digests={stage: sha([[uid, key, sha(w)] for (uid, key), w in items.items()])
                                for stage, items in jobs.items()})
    study = run_path(str(RESEARCH / "reports" / BASE.name / "scoped_constructive_planning_v1/study.py"))
    cls, probe = study["Dispatch"], study["PROBE"]
    cls.__init__.__globals__.update(RUN=PRIVATE.parent, PRIVATE=PRIVATE)
    PRIVATE.mkdir(parents=True, exist_ok=True, mode=0o700)
    with probe.runner_lock(PRIVATE.parent / "runner.lock"):
        probe.freeze(PRIVATE/"FROZEN.json", pin)
        if sys.argv[2] == "prepare":
            print(json.dumps(dict(positions=len(chosen), limits=limits, registration_sha256=sha(pin),
                                  strata=Counter(row["stratum"] for row in chosen.values())), indent=2))
            return
        path = PRIVATE / "RESULT.json"
        if not path.exists():
            dispatch = cls(pin)
            receipts = {stage: dispatch.stage(stage, items, score=True) for stage, items in jobs.items()}
            rows = [
                dict(phase=row["phase"], stratum=row["stratum"],
                     verdicts={stage: {arm: parse(answers[uid, f"{arm}/{pos}"]) for arm in POLICIES}
                               for stage, answers in receipts.items()})
                for (uid, pos), row in chosen.items()
            ]
            rows.sort(key=lambda row: json.dumps(row, sort_keys=True))
            probe.freeze(path, dict(rows=rows, summary=analyze(rows), assignment=len(chosen),
                issued=len(dispatch.ledger), status=Counter(x["status"] for x in dispatch.ledger),
                tokens=sum((x.get("usage") or {}).get("total_tokens",0) for x in dispatch.ledger),
                usage_unknown=sum(not x.get("usage") for x in dispatch.ledger),
                stats=dispatch.stats))
        print(json.dumps(read(path), indent=2, sort_keys=True))


if __name__ == "__main__":
    run()
