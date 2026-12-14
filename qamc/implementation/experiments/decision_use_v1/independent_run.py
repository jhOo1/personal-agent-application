"""Let a withheld belief select a check without passing its content to the writer."""
from argparse import ArgumentParser
from collections import Counter
from functools import partial
from hashlib import sha256
from pathlib import Path
import json
import os

import referent_recovery_run as parent
import authority
import target_run
from activation import compile_packet
from local_scope_run import LocalReferences
from paired_jobs import b, encode, FINGERPRINT, local_client, options, run_jobs, wire, validated
from qamc import independent_check as guard
from soft_recovery import retry_writer
from confirmation_results import require

READ = "independent-read-1"
WRITE = "independent-write-1"
ARMS = ("repeat", "general", "local")
LOCK = b.fill.sha([parent.LOCK, *[sha256(Path(f).read_bytes().replace(b"\r\n", b"\n")).hexdigest()
                               for f in (guard.__file__, __file__)]])


def replay_input(client, key, task, sources):
    """Use only cached reader decisions on the route into the incumbent writer."""
    local = LocalReferences(client, key)
    _, active = compile_packet(local, key, task, sources)
    _, packet, _ = authority.candidate.compile_policy(client, key, task, sources)
    prompt, view = authority.candidate.action.writer(packet, "use")
    if target_run.policy.target(view, active) != "unchanged":
        req = wire(*target_run.scope.inquiry(task, "direct"), 4096)
        flags = validated(client, target_run.NAME + "/direct", "Mandate", req, target_run.scope.parse)
        prompt, view = target_run.policy.compile_input(prompt, view, active, flags)
    if not active:
        scoped = encode(local, key, task, sources)[3]["scoped"]
        items = parent.strict.policy.candidates(scoped, active)
        if items:
            mask = parent.reread(client, task, items)["resolve"]
            prompt, view = parent.strict.policy.project(prompt, view, scoped, active, mask or [])
    return prompt, view


def prepare(args):
    cache = local_client(args.out)
    inputs, rows, seen = {}, {}, set()
    for key,t,h,ref in authority.assignments(args.root.resolve(), args.assets):
        if key.startswith("rp/"):
            continue
        name = key.split("/")[-1]
        require(name not in seen, "Repeated draw")
        seen.add(name)
        prompt, view = replay_input(cache, key, t, h)
        if not guard.eligible(view,h):
            continue
        require(view["assignment"] == t and all(not d["evidence"] for d in view["decisions"]),
                "Unexpected personal evidence")
        token = b.fill.sha([t,h])[:24]
        require(inputs.setdefault(token, (t,h)) == (t,h), "Key collision")
        rows[name] = (token, prompt, view, ref)
    require(len(seen)==1246 and len(rows)==1031 and len(inputs)==361, "Shifted panel")
    jobs = {token:b.fill.sha([LOCK, token, data]) for token,data in sorted(inputs.items())}
    roster = b.fill.sha({key: v[:3] for key,v in rows.items()})
    print(LOCK, roster, len(jobs), "inputs on", len(rows), "draws", flush=True)
    return jobs, inputs, rows


def assess(client, token, t, h):
    req = wire(*guard.inquiry(t,h), 4096)
    try:
        link = validated(client, READ + "/" + token, "Ground", req, partial(guard.parse,t,h))
    except ValueError as e:
        if str(e) != "Invalid Ground after 3 attempts":
            raise
        return dict(link=None, invalid=True)
    return dict(link=link, invalid=False)


def trial(client, name, case, h, link):
    token, prompt, view, ref = case
    requests = {a:wire(*guard.project(prompt,view,h,link,a),8192) for a in ARMS}
    require(len({b.fill.sha(r) for r in requests.values()}) == 3, "Collapsed treatment")
    order = sorted(ARMS, key=lambda a:b.fill.sha([WRITE,name,a]))
    drafts = {a:retry_writer(client, WRITE + "/" + name, "Write-exclusion", requests[a]) for a in order}
    scores = {a:validated(client, WRITE + "/grade/" + name, "PersistJudge",
                          b.wires.judge_wire(ref,drafts[a]),
                          lambda text: b.settle.checked_score(ref["track"],b.wires.parse_rating(ref,text)))
              for a in order}
    require(None not in scores.values(), "Incomplete judgment")
    return dict(answers={a:b.fill.sha(drafts[a]) for a in ARMS},scores=scores)


def main(args):
    os.environ["TIKTOKEN_CACHE_DIR"] = str(args.root.resolve() / "token-cache")
    jobs, inputs, rows = prepare(args)
    run_jobs(args, READ, jobs, lambda c,k:assess(c,k,*inputs[k]))
    if not args.live and not args.replay:
        return
    links, types = {}, {}
    for token,digest in jobs.items():
        record = json.loads((args.out/READ/(token+".json")).read_bytes())
        require(record["input"] == digest and record["policy"] == FINGERPRINT, "Stale decision")
        link = links[token] = record["link"]
        if link is not None:
            guard.grounded(*inputs[token],link)
        types[token] = "invalid" if record["invalid"] else link["test"] if link else "pass"
    selected = {name:b.fill.sha([LOCK,name,row,links[row[0]]]) for name,row in
                sorted(rows.items(),key=lambda item:b.fill.sha([WRITE,item[0]])) if links[row[0]]}
    print(len(selected), "eligible rewrites", Counter(types.values()), flush=True)
    if args.read_only:
        return

    def generate(c,key):
        token = rows[key][0]
        return trial(c,key,rows[key],inputs[token][1],links[token])

    if selected:
        run_jobs(args, WRITE, selected, generate)
    ledger = {}
    for label in sorted(rows):
        node = dict(test=types[rows[label][0]],scores={})
        if label in selected:
            item = json.loads((args.out/WRITE/(label+".json")).read_bytes())
            require(item["input"] == selected[label] and item["policy"] == FINGERPRINT, "Stale trial")
            node["scores"] = item["scores"]
        ledger[label] = node
    if args.save:
        b.fill.save(args.save,dict(version=LOCK, rows=ledger))


if __name__ == "__main__":
    p = options(ArgumentParser(description=__doc__))
    p.add_argument("assets",type=Path)
    p.add_argument("--save",type=Path)
    p.add_argument("--read-only",action="store_true")
    main(p.parse_args())
