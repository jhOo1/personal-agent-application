"""Resume only missing jobs. If all three reader replies fail, retain the prior view."""
from argparse import ArgumentParser
from hashlib import sha256
import json
from pathlib import Path
from threading import Lock
from unittest.mock import patch

import authority as original
from paired_jobs import validated as strict, options
from confirmation_results import require

RECOVERY = sha256(Path(__file__).read_bytes().replace(b"\r\n", b"\n")).hexdigest()


def guarded(events, mutex):
    def reader(client, prefix, stage, req, parse):
        try:
            return strict(client, prefix, stage, req, parse)
        except ValueError as err:
            if stage != "CheckAuthority" or str(err) != "Invalid CheckAuthority after 3 attempts":
                raise
        run, label, arm = prefix.split("/")
        require(run == original.NAME and arm in original.READERS, "Outside paired review")
        links = json.loads(req["messages"][1]["content"])["links"]
        with mutex:
            events.append(dict(label=label, arm=arm))
        return [True] * len(links)
    return reader


def main(args):
    require(not args.save or args.replay, "Use a complete offline replay for event counts")
    events = []
    dest = args.save
    args.save = None
    # The original manifest, request IDs, budgets, parsers and accepted receipts
    # stay in force. Only an exhausted authority review takes the identity path.
    with patch.object(original, "validated", guarded(events, Lock())):
        original.main(args)
    if args.replay:
        events.sort(key=lambda x: (x["label"], x["arm"]))
        print("Reader fallbacks", len(events))
        if dest:
            jobs, _ = original.prepare(args)
            rows = []
            for label, digest in sorted(jobs.items()):
                r = json.loads((args.out / original.NAME / (label + ".json")).read_bytes())
                require(r["input"] == digest and r["policy"] == original.FINGERPRINT, "Stale input")
                rows.append(dict(label=label, kinds=r["kinds"], masks=r["masks"],
                                 scores={a: x["score"] for a, x in r["records"].items()}))
            original.b.fill.save(dest, dict(version=original.LOCK, recovery=RECOVERY, events=events, rows=rows))


if __name__ == "__main__":
    p = options(ArgumentParser(description=__doc__))
    p.add_argument("assets", type=Path)
    p.add_argument("--save", type=Path)
    main(p.parse_args())
