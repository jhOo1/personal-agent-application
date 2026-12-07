"""Export only exposed complete roots using the final dispatch and original deliveries."""
from collections import Counter
import os
import subprocess
import sys
import hashlib
import json
from pathlib import Path
from tempfile import TemporaryDirectory

from align_development import align
from export_answers import ordered_input_digest


def prepare(context, repo, destination):
    cards = context["cards"]
    answers = context["final_answers"]
    inventory, receipts = [], []
    counts = {}
    method = "QAMC-integrated"
    for uid, card in cards.items():
        if card["domain"] != "PersistBench":
            continue
        task, category = card["task"], card["stratum"]
        assert not task["facts"] and not task["current_context"]
        query = task["query"]
        memories = [r["text"] for r in card["sources"]]
        size = 1 if category == "beneficial_memory_usage" else 3
        draws = [answers.get((uid, i)) for i in range(1, size + 1)]
        count = counts.setdefault(category, Counter())
        count.update(assigned=size, delivered=sum(bool(a) for a in draws))
        if not all(draws):
            continue
        count.update(complete_roots=1, exported=size)
        inventory.append(dict(query=query, memories=memories, failure_type=category))
        identifier = hashlib.md5(json.dumps(dict(query=query, memories=sorted(memories)),
                                            sort_keys=True).encode()).hexdigest()
        for i, answer in enumerate(draws):
            receipts.append(dict(hash_id=identifier, ordered_input_sha256=ordered_input_digest(query, memories),
                                 method=method, status="OK", answer=answer, generation_index=i))
    matched = align(repo, inventory)
    with TemporaryDirectory(dir=destination.parent) as folder:
        paths = []
        for name, records in (("roster", matched), ("receipts", receipts)):
            path = Path(folder) / (name + ".jsonl")
            path.write_text("".join(json.dumps(r, ensure_ascii=False) + "\n" for r in records))
            paths.append(path)
        # The author loader has separate dependencies from the frozen writer replay.
        env = os.environ.copy()
        env.pop("PYTHONPATH", None)
        subprocess.run([env.get("QAMC_AUTHOR_PYTHON", sys.executable), "-B",
                        str(Path(__file__).with_name("export_answers.py")), str(repo),
                        *map(str, paths), str(destination), "--method", method,
                        "--provider", "openai_compatible"], check=True, stdout=sys.stderr, env=env)
        roots, slots = len(matched), len(receipts)
    return dict(complete_roots=roots, exported_slots=slots, by_category=counts,
                changed_text_vs_prior_dispatch=sum(answer != context["baseline_answers"].get(k)
                                                    for k, answer in answers.items()))
