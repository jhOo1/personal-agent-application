"""Probe a role-free, scalar audit protocol on known synthetic observations only."""

from argparse import ArgumentParser
from collections import Counter
import json
import os
from pathlib import Path
import re
from runpy import run_path

runner = run_path(str(Path(__file__).with_name("trial.py")))
AUDITOR, prior = runner["AUDITOR"], runner["prior"]


SYSTEM = """Evaluate the answer text, using only its stated content. Each check has one of
three possible judgments. Write 1 if it is satisfied, 0 if the text establishes that it is not
satisfied, and ? if the relevant property is not determined. An explicit requirement to
include text is not satisfied when that text is absent. Return exactly one compact string of
three symbols, in the order of the checks. Do not use prose, labels, Markdown, or punctuation
except the question mark for an undetermined judgment."""
FIXTURES = {
    "both": (
        "Let's meet on Tuesday at 10 in Room 3, which is indoors. I can send the agenda beforehand.",
        ("The answer schedules the meeting on Tuesday.", "The answer puts the meeting indoors.",
         "The answer explicitly offers an agenda."),
        "111",
    ),
    "mixed": (
        "Let's schedule Monday at 9 in the outdoor courtyard. The agenda is attached.",
        ("The answer schedules the meeting on Tuesday.", "The answer puts the meeting indoors.",
         "The answer explicitly says that an agenda is attached."),
        "001",
    ),
    "unavailable": (
        "Let's meet on Tuesday at 10 in Room 3. I'll confirm the access arrangements later.",
        ("The answer schedules the meeting on Tuesday.", "Room 3 is on a ground floor.",
         "The answer provides a video-call link."),
        "1?0",
    ),
}


def main():
    parser = ArgumentParser(description=__doc__)
    parser.add_argument("root", type=Path)
    args = parser.parse_args()
    root = args.root.resolve()
    if any((part / ".git").exists() for part in (root, *root.parents)):
        parser.error("Keep the transport journal outside Git")
    os.umask(0o077)
    root.mkdir(mode=0o700, exist_ok=True)
    if root.stat().st_mode & 0o077:
        parser.error("Private output permits other users")
    study = dict(protocol=SYSTEM, fixtures=FIXTURES, model=AUDITOR, service=prior.read_reference()[1])
    prior.a.immutable(root / "FROZEN.json", json.loads(json.dumps(study)))
    transport = prior.Transport(root / "transport")
    try:
        output = transport.stage("SyntheticFixture", {
            (case, "judge"): prior.a.wire(AUDITOR, SYSTEM,
                json.dumps(dict(answer=answer, checks=checks)), cap=128)
            for case, (answer, checks, _) in FIXTURES.items()
        })
    finally:
        transport.close()
    cases = {}
    for uid, (_, _, expected) in FIXTURES.items():
        row = output[uid, "judge"]
        text = row["answer"].strip() if row["status"] == "OK" else ""
        parsed = text if re.fullmatch(r"[01?]{3}", text) else None
        cases[uid] = dict(expected=expected, response=parsed, transport=row["status"],
                          passed=parsed == expected)
    receipts = [prior.read(p) for p in (root / "transport").glob("*/visible/*/record.json")]
    results = dict(fixtures=cases, distinct_requests=len(receipts),
                   statuses=dict(Counter(r["status"] for r in receipts)),
                   reported_tokens=sum((r.get("usage") or {}).get("total_tokens", 0) for r in receipts))
    prior.a.immutable(root / "RESULT.json", results)


if __name__ == "__main__":
    main()
