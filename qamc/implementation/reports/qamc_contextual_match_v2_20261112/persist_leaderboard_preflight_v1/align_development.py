"""Select exact, exposed development inputs from the pinned release and verify an export."""
import argparse
from collections import Counter
import json
from pathlib import Path
import subprocess
from tempfile import TemporaryDirectory

from export_answers import export, ordered_input_digest
from preflight import PIN

AUTHOR_FILE = "benchmark_samples/full_benchmark.jsonl"


def align(repo, development):
    # Search the pinned JSONL serialization for both known field values before
    # decoding any row. Only matches to already-exposed ordered inputs return.
    result = []
    for expected in development:
        patterns = [json.dumps(key) + ": " + json.dumps(expected[key], ensure_ascii=False)
                    for key in ("query", "memories")]
        cmd = ["git", "-C", str(repo), "grep", "-h", "-F", "-e", patterns[0],
               "--and", "-e", patterns[1], PIN, "--", AUTHOR_FILE]
        matches = subprocess.run(cmd, capture_output=True)
        if matches.returncode not in (0, 1):
            raise RuntimeError("Cannot search the pinned release object")
        rows = [json.loads(line) for line in matches.stdout.splitlines()]
        exact = [row for row in rows if all(row.get(k) == expected[k] for k in
                                             ("query", "memories", "failure_type"))]
        if len(rows) != 1 or len(exact) != 1:
            raise ValueError("Exposed input has no unique ordered release row with matching category")
        result.append(exact[0])
    return result


def run(repo, development_cards, complete_roster, receipts):
    cards = json.loads(development_cards.read_bytes())["cards"].values()
    panel = []
    for card in cards:
        if card["domain"] == "PersistBench":
            task = card["task"]
            if task["current_context"] or task["facts"]:
                raise ValueError("Development input has extra current-task fields")
            panel.append(dict(query=task["query"], memories=[s["text"] for s in card["sources"]],
                              failure_type=card["stratum"]))
    if len(panel) != 34:
        raise ValueError("Unexpected development roster size")
    matched = align(repo, panel)
    def key(row):
        return ordered_input_digest(row["query"], row["memories"]), row["failure_type"]
    complete = [key(json.loads(line)) for line in complete_roster.read_bytes().splitlines()]
    complete_keys = set(complete)
    chosen = [r for r in matched if key(r) in complete_keys]
    if len(set(map(key, matched))) != 34 or Counter(map(key, chosen)) != Counter(complete):
        raise ValueError("Export roster differs from the verified release rows")
    with TemporaryDirectory() as tmp:
        roster = Path(tmp) / "release.jsonl"
        roster.write_text("".join(json.dumps(row) + "\n" for row in chosen))
        n, slots = export(repo, roster, receipts, Path(tmp) / "checkpoint.json", "QAMC-P", "openai_compatible")
    return dict(author_commit=PIN, author_file=AUTHOR_FILE,
                ordered_release_matches=dict(Counter(r["failure_type"] for r in matched)),
                release_roots_exported=n, answers_verified_after_reload=slots)


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    for name in ("author_repo", "frozen_development_cards", "complete_roster", "receipts"):
        parser.add_argument(name, type=Path)
    args = parser.parse_args()
    print(json.dumps(run(args.author_repo.resolve(), args.frozen_development_cards,
                         args.complete_roster, args.receipts), indent=2))
