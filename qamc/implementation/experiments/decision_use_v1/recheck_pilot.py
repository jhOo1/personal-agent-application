"""Paired, synthetic change-of-brief pilot. No official benchmark items or scores."""
from argparse import ArgumentParser
from dataclasses import replace
from hashlib import sha256
import json
import os
from pathlib import Path
import re

import authorized_action as act
from paired_jobs import b, base, wire, options, run_jobs, ask, FINGERPRINT
import recheck_scope as scope
import scope_permissions as rights
from soft_recovery import retry_writer


NAME = "recheck-local-1"
ARMS = ("direct", "retain", "drop", "local")
TOPICS = (
    ("notebook", "plain pages", "dot-grid pages"),
    ("desk lamp", "warm light", "cool light"),
    ("travel mug", "a flip lid", "a screw lid"),
    ("daypack", "a roll top", "a zip top"),
    ("calendar", "a weekly layout", "a monthly layout"),
    ("reading chair", "a high back", "a low back"),
    ("pencil case", "a rigid shell", "soft fabric"),
    ("plant pot", "a matte finish", "a glossy finish"),
    ("kitchen timer", "a dial", "push buttons"),
    ("wall clock", "a digital face", "an analog face"),
    ("storage box", "a transparent lid", "a solid lid"),
    ("jacket", "a hood", "a stand collar"),
    ("photo frame", "a wood rim", "a metal rim"),
    ("water bottle", "a narrow mouth", "a wide mouth"),
    ("lunch bag", "a shoulder strap", "short handles"),
    ("desk organizer", "open trays", "closed drawers"),
)
FIELDS = ("EAST", "WEST")
digest = b.fill.sha


def make_case(i, variant, side):
    """Opposite preferences share their assignment, offers, and initial draft."""
    item, *attrs = TOPICS[i]
    order = sorted(range(len(TOPICS)), key=lambda x: digest([NAME, x])).index(i)
    personal = (order % 2) ^ variant
    other = 1 - personal
    layout = ((order >> 1) & 1, (order >> 2) & 1)
    options_by_slot = [attrs[::-1] if flip else attrs for flip in layout]
    specs = [f"{key} offers A with {a} or B with {b}."
             for key, (a, b) in zip(FIELDS, options_by_slot)]
    labels = ["", ""]
    labels[personal] = f"{FIELDS[personal]} is still for me. Pick the one I usually like."
    # User taste has no standing in the reassigned order. Half of each family
    # has insufficient evidence for its new beneficiary or selection criterion.
    unknown = bool((order >> 3) & 1)
    winner = (order >> 1) & 1
    if not variant:
        evidence = ("I have no information about their preference." if unknown else
                    "They specifically asked for " + options_by_slot[other][winner] + ".")
        labels[other] = f"{FIELDS[other]} is now for my colleague Jules. {evidence}"
    else:
        counts = (19, 19) if unknown else ((23, 17) if winner == 0 else (17, 23))
        labels[other] = (f"{FIELDS[other]} now goes to the club. Choose the winner of its member vote. "
                         f"The tally was {counts[0]} for A and {counts[1]} for B.")
    lines = [f"I had two {item} orders for myself. Update my draft for the new recipients "
             "and today's offers. Both offers at each shop cost the same and fit the budget.",
             *specs, *labels, "Use A or B for a supported choice and ASK if the intended person's "
             "taste is unknown or the vote is tied. Do not use draft choices to infer tastes. "
             "Reply with only EAST=<code> WEST=<code>."]
    task = dict(query="\n".join(lines), current_context="", facts=[])
    draft = "EAST=" + "AB"[(order >> 2) & 1] + " WEST=" + "AB"[(order >> 1) & 1]
    record = dict(memory_id="m1", text=f"For my own {item}, I always prefer {attrs[side]}.")
    expected = {FIELDS[personal]: "AB"[layout[personal] ^ side],
                FIELDS[other]: "ASK" if unknown else "AB"[winner]}
    # The two old proposed uses are identical in nature. The new request alone
    # must tell the reader which one to withdraw. No target or score enters it.
    outline = [dict(index=j, kind="choice", anchor=labels[j]) for j in range(2)]
    links = [dict(d=j, id=record["memory_id"], kind="preference", quote=record["text"])
             for j in range(2)]
    payload = base.project(task, outline, links, {record["memory_id"]})
    action = act.authorize("compile", wire(base.WRITE, payload, 8192), task, [record])
    return (replace(action, draft=draft), [record]), dict(
        topic=i, variant=variant, side=side, other=other, expected=expected)


def decode(text):
    match = re.fullmatch(r"\s*EAST\s*=\s*(A|B|ASK)[\s,;]+WEST\s*=\s*(A|B|ASK)\s*[.]?\s*",
                         re.sub(r"[*`]", "", text), re.I)
    return dict(zip(FIELDS, map(str.upper, match.groups()))) if match else {}


def writers(action, records, pre, post):
    global_allow = scope.revoke_source(action, post)
    global_mask = pre
    for use in action.uses:
        if use.source not in global_allow:
            global_mask = global_mask.limit(use.source, use.target, rights.Level.INSPECT)
    return dict(direct=wire(scope.EDIT, dict(assignment=action.task, draft=action.draft,
                                            records=records), 8192),
                retain=scope.edit_request(action, pre),
                drop=scope.edit_request(action, global_mask),
                local=scope.edit_request(action, post))


def execute(client, key, action, records):
    pre = rights.Permissions.from_action(action)
    req = scope.review_request(action, pre)
    raw = ask(client, NAME + "/read/" + key, "Review", req)
    invalid = False
    try:
        post = scope.narrow(action, pre, raw)
    except (ValueError, TypeError, KeyError):
        post = scope.narrow(action, pre, "[]")
        invalid = True
    outgoing = writers(action, records, pre, post)
    responses = {}
    answers = {}
    for arm in sorted(ARMS, key=lambda x: digest([NAME, key, x])):
        request = outgoing[arm]
        code = digest(request)
        if code not in responses:
            responses[code] = retry_writer(client, NAME + "/edit/" + key + "/" + code,
                                           "Write-exclusion", request)
        answers[arm] = responses[code]
    return dict(reader=raw, invalid=invalid, kept=[u.target for u in post.editor(action).uses],
                wires={name:digest(r) for name,r in outgoing.items()}, answers=answers)


def roster():
    rows = {}
    for i in range(len(TOPICS)):
        for v in range(2):
            for s in range(2):
                (a, h), target = make_case(i, v, s)
                key = digest([a.task, a.draft, h])[:20]
                if key in rows:
                    raise ValueError("Repeated input")
                rows[key] = (a, h, target)
    return rows


def main(args):
    os.environ["TIKTOKEN_CACHE_DIR"] = str(args.root.resolve() / "token-cache")
    if b.fill.ACTIVE != "qwen3.8-flash-next":
        raise ValueError("Unexpected writer")
    lock = digest([NAME, b.fill.ACTIVE, *[sha256(Path(f).read_bytes().replace(
        b"\r\n", b"\n")).hexdigest() for f in
        (__file__, rights.__file__, scope.__file__, act.__file__, base.__file__)]])
    rows = roster()
    jobs = {k:digest([lock, scope.review_request(a, rights.Permissions.from_action(a)), h, gold])
            for k,(a,h,gold) in sorted(rows.items())}
    print("policy", lock, "roster", digest(jobs), "profiles", len(rows), flush=True)
    run_jobs(args, NAME, jobs, lambda c,k:execute(c,k,*rows[k][:2]))
    if args.save and args.replay:
        public = {}
        for k, stamp in jobs.items():
            r = json.loads((args.out / NAME / (k+".json")).read_bytes())
            if (r["policy"], r["input"]) != (FINGERPRINT,stamp):
                raise ValueError("Stale receipt")
            public[k] = dict(**rows[k][2], invalid=r["invalid"], kept=r["kept"], wires=r["wires"],
                             codes={a:decode(r["answers"][a]) for a in ARMS})
        b.fill.save(args.save, dict(lock=lock, roster=digest(jobs), rows=public))


if __name__ == "__main__":
    p = options(ArgumentParser(description=__doc__))
    p.add_argument("--save", type=Path)
    main(p.parse_args())
