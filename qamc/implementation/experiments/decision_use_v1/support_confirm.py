"""One prospective evaluation of optional support on the earlier 199 requests."""
import argparse
from hashlib import sha256
import json
from pathlib import Path

import support as candidate
import local_scope_run as prior

from paired_jobs import FINGERPRINT, b, ask, options, run_jobs, validated, wire
from confirmation_results import require

NAME = "support-compare-v1"
VERSION = b.fill.sha([candidate.LOCK, sha256(Path(__file__).read_bytes().replace(
    b"\r\n", b"\n")).hexdigest()])


def assigned(root):
    screen = json.loads((candidate.HERE / "support.json").read_bytes())
    require(screen == candidate.report(screen["changes"]) and screen["advance"], "Gate mismatch")
    cards, _, index = prior.assign(root.resolve(), prior.COMPARE)
    jobs = {label: b.fill.sha([VERSION, NAME, cards[i]["task"], cards[i]["sources"], k])
            for label, (i, k) in index.items()}
    require(len(jobs) == 418 and len({i for i, _ in index.values()}) == 188, "Routing changed")
    return cards, jobs, index


def main(args):
    cards, jobs, index = assigned(args.root)
    print("Candidate", candidate.LOCK, "protocol", VERSION, flush=True)

    def execute(client, label):
        i, k = index[label]
        c = cards[i]
        prefix = f"{NAME}/{label}"
        record = dict(i=i, slot=k, candidate=VERSION)
        try:
            old, policy, events = candidate.compile_policy(client, prefix, c["task"], c["sources"])
        except ValueError as e:
            if not isinstance(e, json.JSONDecodeError) and not str(e).startswith(
                    ("Invalid ", "No unique owner", "Unanchored ", "No intact ",
                     "Missing outer array", "Too many aspects")):
                raise
            return dict(record, outcome="invalid_input", reason=type(e).__name__)
        instruction, packet = candidate.action.writer(policy, "use")
        req = wire(instruction, packet, 8192)
        answer = ask(client, prefix + "/writer", "Write-exclusion", req)
        record.update(events=events, optional=policy != old, background=candidate.action.affected(policy),
                      writer=b.fill.sha(req), answer=b.fill.sha(answer))
        try:
            score = validated(client, NAME + "/grade", "PersistJudge", b.wires.judge_wire(c, answer),
                              lambda x: b.settle.checked_score(c["track"], b.wires.parse_rating(c, x)))
        except ValueError:
            return dict(record, outcome="invalid_grade")
        return dict(record, outcome="graded", rating=score)

    run_jobs(args, NAME, jobs, execute)


if __name__ == "__main__":
    main(options(argparse.ArgumentParser(description=__doc__)).parse_args())
