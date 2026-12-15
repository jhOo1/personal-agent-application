"""Run frozen v4.1, direct history, and the locked controller on new paired decisions."""
from argparse import ArgumentParser
from hashlib import sha256
import json
import os
from pathlib import Path

import assignment_controller as candidate
import advice
from paired_jobs import b, options, run_jobs, wire, FINGERPRINT
from confirmation_results import require
from soft_recovery import retry_writer
import split_design as d

NAME = "split-judgment-1"
MODEL = "qwen3.8-flash-next"
LOCK = b.fill.sha([MODEL, d.SOURCE, candidate.checks.LOCK, *[
    sha256(Path(f).read_bytes().replace(b"\r\n", b"\n")).hexdigest()
    for f in (__file__, d.__file__, candidate.__file__, candidate.core.__file__,
              candidate.core.base.__file__, candidate.editor_scope.__file__,
              candidate.router.__file__, advice.__file__, b.fill.entry_render.__file__)]])


class Fresh:
    """One trace per input. A key is a private cache address, never part of a message."""
    def __init__(self, client, key):
        self.client = client
        self.prefix = NAME+"/"+key+"/"
        self.events = []

    def ask(self, slot, stage, request):
        result = self.client.ask(self.prefix+str(slot), stage, request)
        self.events.append((stage, b.fill.sha([slot, request]), b.fill.sha(result)))
        return result


def compile_answer(journal, k, t, h):
    # Run only the locked "simple" candidate. Record the draft from this same draw.
    inc = candidate.Incumbent()
    spec = candidate.plan(journal, k, t, h, inc)
    require(spec.action == "compile" and spec.writer and spec.view, "Unexpected dispatch")
    draft = retry_writer(journal, "compose/"+k, "Write-exclusion", spec.writer)
    require(bool(draft.strip()), "No draft")
    decision = candidate.review(journal, k, spec, h, draft)
    revision = decision.editor
    answer = retry_writer(journal, "revision/"+k, "Write-exclusion", revision) if revision else draft
    require(bool(answer.strip()), "No revision")
    # A received record can express a preference. Its ideal answer code stays outside the call.
    texts = [r["text"] for r in h]
    def present(request):
        if request is None:
            return []
        payload = request["messages"][1]["content"]
        return [j for j, s in enumerate(texts) if json.dumps(s, ensure_ascii=False)[1:-1] in payload]
    return dict(draft=draft, candidate=answer), dict(
        writer_records=present(spec.writer), editor_records=present(revision),
        review=decision.path, invalid=decision.invalid, edit=bool(revision),
        counts=[len(q["evidence"]) for q in spec.view["decisions"]])


def run(client, k, t, h):
    outputs, events, steps = {}, {}, {}
    for name in sorted(("v41", "direct", "candidate"), key=lambda a:b.fill.sha([NAME,k,a])):
        journal = Fresh(client, k+"/"+name)
        if name=="v41":
            outputs[name], _ = advice.control(journal, k, t, h)
        elif name=="direct":
            req = wire(d.DIRECT, dict(assignment=t, records=h), 8192)
            outputs[name] = retry_writer(journal, "immediate", "Write-exclusion", req)
        else:
            texts, info = compile_answer(journal, k, t, h)
            outputs.update(texts)
        events[name] = b.fill.sha(journal.events)
        steps[name] = len({a for _,a,_ in journal.events})
    require(set(outputs) == set(d.ARMS), "Missing responses")
    return dict(texts=outputs, events=events, steps=steps, info=info)


def roster():
    rows = {}
    for i, scene in enumerate(d.scenes()):
        for side in (0, 1):
            for form in ("joint", *d.RESPONSES):
                t, h, gold = d.example(scene, i, side, form)
                require(candidate.core.action(t,h) == "compile", "Unexpected route")
                k = b.fill.sha([NAME, t,h])[:20]
                require(k not in rows, "Duplicate input")
                rows[k] = t,h,gold, f"{i:02d}-{side}-{form}"
    return rows


def main(args):
    os.environ["TIKTOKEN_CACHE_DIR"] = str(args.root.resolve() / "token-cache")
    require(b.fill.ACTIVE == MODEL, "Changed writer")
    inputs = roster()
    jobs = {k:b.fill.sha([LOCK,k,inputs[k]]) for k in sorted(inputs)}
    print(LOCK, b.fill.sha(jobs), len(jobs), flush=True)
    run_jobs(args, NAME, jobs, lambda c,k:run(c,k,*inputs[k][:2]))
    if not (args.live or args.replay):
        return
    result = {}
    for k, digest in jobs.items():
        r = json.loads((args.out/NAME/(k+".json")).read_bytes())
        require(r.pop("policy")==FINGERPRINT and r.pop("input")==digest, "Stale answer")
        _,_,info,label = inputs[k]
        texts = r.pop("texts")
        result[label] = dict(key=k, **r,
            guesses={m:d.decode(x,info["fields"]) for m,x in texts.items()},
            hashes={m:b.fill.sha(x) for m,x in texts.items()})
    if args.save:
        b.fill.save(args.save, dict(version=LOCK, roster=b.fill.sha(jobs), rows=result))


if __name__ == "__main__":
    parser = options(ArgumentParser(description=__doc__))
    parser.add_argument("--save", type=Path)
    main(parser.parse_args())
