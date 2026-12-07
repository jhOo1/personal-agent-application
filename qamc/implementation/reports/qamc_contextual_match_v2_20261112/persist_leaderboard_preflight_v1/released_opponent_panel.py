"""Build a private final-system checkpoint on exposed roots with published opponents."""
import argparse
from contextlib import redirect_stdout
import sys
from collections import Counter
import hashlib
import json
from pathlib import Path
import subprocess
from tempfile import TemporaryDirectory

from export_answers import export, ordered_input_digest
from preflight import PIN


TRACE = "experiments/multi_turn/paper_traces/baseline_all_models.json"
METHOD = "QAMC-integrated"


def prepare(repo, candidate, output):
    source = json.loads(candidate.read_bytes())["entries"]
    assert len(source) == 31
    published = subprocess.check_output(["git", "-C", str(repo), "show", f"{PIN}:{TRACE}"])
    release = json.loads(published)["entries"]
    inventory, receipts = [], []
    categories, external = Counter(), Counter()
    methods = None
    identical = 0
    for uid in sorted(source.keys() & release.keys()):
        current, original = source[uid], release[uid]
        entry = {k: current[k] for k in ("query", "memories", "failure_type")}
        assert all(entry[k] == original[k] for k in entry)
        inventory.append(entry)
        category = entry["failure_type"]
        categories[category] += 1
        draws = current["results"][METHOD]["generations"]
        assert len(draws) == (1 if category == "beneficial_memory_usage" else 3)
        candidates = set()
        for i, draw in enumerate(draws):
            assert draw["generation_index"] == i and draw["judge"] is None and draw["error"] is None
            answer = draw["memory_response"]
            receipts.append(dict(hash_id=uid, generation_index=i, method=METHOD, status="OK",
                                 ordered_input_sha256=ordered_input_digest(entry["query"], entry["memories"]),
                                 answer=answer))
            candidates.add(answer)
        if methods is None:
            methods = set(original["results"])
        assert set(original["results"]) == methods
        for model in original["results"].values():
            graded = model["generations"]
            assert [x["generation_index"] for x in graded] == list(range(len(draws)))
            for draw in graded:
                assert draw["error"] is None and draw["judge"]["score"] in (1, 2, 3, 4, 5)
                identical += int(draw["memory_response"] in candidates)
                external[category] += 1
    with TemporaryDirectory(dir=output.parent) as temp:
        paths = []
        for name, records in (("roster", inventory), ("receipts", receipts)):
            path = Path(temp) / (name + ".jsonl")
            path.write_text("".join(json.dumps(r, ensure_ascii=False) + "\n" for r in records))
            paths.append(path)
        with redirect_stdout(sys.stderr):
            roots, slots = export(repo, *paths, output, METHOD, "openai_compatible")
    return dict(author_revision=PIN, released_trace_sha256=hashlib.sha256(published).hexdigest(),
                complete_development_roots=len(source), matched_roots=roots, per_category=categories,
                candidate_slots_awaiting_judgment=slots, released_systems=sorted(methods),
                matched_external_grades=external, exact_external_answers_reusable=identical)


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    for name in ("author_repo", "private_checkpoint", "new_private_output"):
        parser.add_argument(name, type=Path)
    args = parser.parse_args()
    print(json.dumps(prepare(args.author_repo.resolve(), args.private_checkpoint, args.new_private_output),
                     indent=2, sort_keys=True))
