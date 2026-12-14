"""Single frozen policy on the reserved panel. Never generate controls here."""
import argparse
from collections import Counter
from hashlib import sha256
import json
from pathlib import Path
from paired_jobs import (FINGERPRINT, HERE, b, base, wire, ask, validated,
                         options, run_jobs, local_client)
from exclusions import (MODULE, NAME, policy_input, check, census, labelof)
from panel import partition, draws
from routing_check import eligible

OUTPUT = "confirmed-exclusion-v1"
FILES = (HERE / "activation.py", HERE / "exclusions.py", HERE / "paired_jobs.py",
         HERE / "routing_check.py", HERE / "run.py", HERE / "confirmation.py",
         HERE.parents[1] / "src/qamc/preference_activation.py")
LOCK = b.fill.sha([FINGERPRINT, MODULE,
                   *[sha256(f.read_bytes().replace(b"\r\n", b"\n")).hexdigest() for f in FILES]])


def compile_checked(client, key, task, sources):
    # Identical API as the development screen. No scores or benchmark metadata.
    packet, scoped, proposals = policy_input(client, key, task, sources)
    if proposals:
        packet, _ = check(client, key, task, scoped, proposals)
    return packet


def verify(root, out, assets):
    selected = json.loads((HERE / "screen.json").read_bytes())
    assert selected["candidate"] == "checked"
    local = local_client(out)
    verified = Counter()
    for key, task, sources, _ in census(root, assets):
        packet = compile_checked(local, key, task, sources)
        path = out / NAME / (labelof(key) + ".json")
        if path.is_file():
            expected = json.loads(path.read_bytes())["packet"]
        else:
            if key.startswith("rp/"):
                prior = json.loads((out / "advice52" / (key[3:] + ".json")).read_bytes())
            else:
                prior = json.loads((out / "binding" / (key + ".json")).read_bytes())
            expected = prior["packet_hashes"]["scoped" if any(
                d["evidence"] for d in packet["decisions"]) else "bound"]
        assert b.fill.sha(packet) == expected, key
        verified["advice" if key.startswith("rp/") else "persist"] += 1
    assert verified == {"persist": 324, "advice": 52}
    print("Verified observed packet hashes", dict(verified), flush=True)


def jobs(root):
    cards, _, reserve = partition(root)
    configured = {i for i in reserve if eligible(cards[i]["task"], cards[i]["sources"])}
    assert len(configured) == 176
    specs, index = {}, {}
    for i in sorted(configured):
        card = cards[i]
        for k in draws(card):
            label = f"{i:03d}-{k}"
            specs[label] = b.fill.sha([LOCK, card["task"], card["sources"], k])
            index[label] = (i, k)
    assert len(specs) == 504
    return cards, reserve, index, specs


def main(args):
    root = args.root.resolve()
    if args.verify:
        verify(root, args.out, args.assets)
    cards, reserve, index, specs = jobs(root)
    print("Candidate", LOCK, "assigned tasks", len(reserve), flush=True)

    def execute(client, label):
        i, k = index[label]
        c = cards[i]
        key = f"{OUTPUT}/{label}"
        try:
            packet = compile_checked(client, key, c["task"], c["sources"])
        except ValueError as error:
            # The frozen policy exhausted its format retries. Keep the failure.
            allowed = ("Invalid ", "No unique owner", "Unanchored ", "No intact ",
                       "Missing outer array", "Too many aspects")
            if not isinstance(error, json.JSONDecodeError) and not str(error).startswith(allowed):
                raise
            return dict(i=i, slot=k, outcome="invalid_input", reason=type(error).__name__)
        answer = ask(client, key + "/writer", "Write-exclusion", wire(base.WRITE, packet, 8192))
        receipt = dict(i=i, slot=k, policy=LOCK, packet=b.fill.sha(packet),
                       links=sum(len(d["evidence"]) for d in packet["decisions"]),
                       answer=b.fill.sha(answer))
        request = b.wires.judge_wire(c, answer)
        try:
            score = validated(client, OUTPUT + "/grade", "PersistJudge", request,
                              lambda x: b.settle.checked_score(c["track"], b.wires.parse_rating(c, x)))
        except ValueError:
            return dict(receipt, outcome="invalid_grade")
        return dict(receipt, outcome="graded", rating=score)

    run_jobs(args, OUTPUT, specs, execute)


if __name__ == "__main__":
    parser = options(argparse.ArgumentParser(description=__doc__))
    parser.add_argument("--verify", action="store_true")
    parser.add_argument("--assets", type=Path)
    main(parser.parse_args())
