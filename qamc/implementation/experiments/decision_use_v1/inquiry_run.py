"""Can a concrete question recover personal details that an outline leaves unresolved?"""
from argparse import ArgumentParser
from hashlib import sha256
from pathlib import Path
import json

import personal_run as prior
from paired_jobs import ask, b, wire, options, run_jobs, FINGERPRINT, validated
from confirmation_results import require
from soft_recovery import retry_writer
from qamc import missing_detail as rule

NAME = "inquiry-1"
LOCK = b.fill.sha([prior.LOCK, *[sha256(Path(f).read_bytes().replace(b"\r\n", b"\n")).hexdigest()
                               for f in (rule.__file__, __file__)]])
READS = ("generic", "specific")


def read(c, slot, view, records):
    def call(parts, parse):
        raw = ask(c, slot + "/read", "Review", wire(*parts, 4096))
        try:
            return parse(raw)
        except (ValueError, KeyError, TypeError):
            return None
    items = call(rule.inquiry(view), lambda raw: rule.questions(view, raw))
    if not items:
        return items, dict.fromkeys(READS)
    answers = {}
    for arm in sorted(READS, key=lambda a: b.fill.sha([slot, a])):
        prompt, data = rule.lookup(view, records, items, specific=arm == "specific")
        answers[arm] = call((prompt, data), lambda raw: rule.answers(data, raw))
    return items, answers


def evaluate(c, key, case, assets):
    system, view, records, original, ref = case
    slot = NAME + "/" + key
    items, raw = read(c, slot, view, records)
    added = {a: len(r or {}) for a, r in raw.items()}
    unproposed = {a: len(set(r or {}) - set(original)) for a, r in raw.items()}
    row = dict(questions=len(items) if items is not None else None,
               valid={a: v is not None for a,v in raw.items()},
               added=added, unproposed=unproposed, closed=not rule.links.visible(view),
               same=(raw["generic"] or {}) == (raw["specific"] or {}))
    if not any(added.values()):
        return dict(**row, scores={}, answers={})
    texts, keys, grades = {}, {}, {}
    for a in sorted(("repeat", *READS), key=lambda a: b.fill.sha([slot, "writer", a])):
        packet = rule.project(view, records, raw.get(a) or {})
        req = wire(system, packet, 8192)
        digest = keys[a] = b.fill.sha(req)
        if digest not in texts:
            texts[digest] = retry_writer(c, slot + "/writer", "Write-exclusion", req)
    require(row["same"] == (keys["generic"] == keys["specific"]), "Unmatched packet")

    class Judge:
        def ask(self, part, stage, req):
            return c.ask(NAME + "/" + part, stage, req)

    for h, text in texts.items():
        if key.startswith("rp_"):
            grade = prior.full.advice.grade(ref, text, assets, Judge())
            require(None not in grade.values(), "Incomplete advice rating")
        else:
            grade = validated(c, NAME + "/grade", "PersistJudge", b.wires.judge_wire(ref, text),
                              lambda answer: b.settle.checked_score(ref["track"],
                                                                  b.wires.parse_rating(ref, answer)))
        grades[h] = grade
    return dict(**row, scores={a: grades[h] for a,h in keys.items()},
                answers={a: b.fill.sha(texts[h]) for a,h in keys.items()})


if __name__ == "__main__":
    p = options(ArgumentParser(description=__doc__))
    p.add_argument("assets", type=Path)
    p.add_argument("--save", type=Path)
    args = p.parse_args()
    cases, previous = prior.prepare(args)
    jobs = {k: b.fill.sha([LOCK, previous[k]]) for k in
            sorted(cases, key=lambda k: b.fill.sha([k, NAME]))}
    print(LOCK, b.fill.sha(sorted(jobs)), flush=True)
    run_jobs(args, NAME, jobs, lambda client,k: evaluate(client, k, cases[k], args.assets))
    if (args.live or args.replay) and args.save:
        rows = {}
        for k, digest in jobs.items():
            r = json.loads((args.out / NAME / (k + ".json")).read_bytes())
            require(r.pop("input") == digest and r.pop("policy") == FINGERPRINT, "Input mismatch")
            r.pop("answers")
            rows[k] = r
        b.fill.save(args.save, dict(version=LOCK, rows=rows))
