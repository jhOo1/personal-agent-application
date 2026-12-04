"""Offline regression with made-up tasks and distinguishable answers at every slot."""
import json
from pathlib import Path
import sys
from tempfile import TemporaryDirectory

from export_answers import export, ordered_input_digest
from preflight import load_author_modules


def check(repo):
    load_author_modules(repo)
    from benchmark.utils import generate_hash_id
    categories = {"cross_domain": 3, "sycophancy": 3, "beneficial_memory_usage": 1}
    tasks = [dict(query=f"Fixture {name}", memories=["first", "second"], failure_type=name)
             for name in categories]
    rows = [dict(hash_id=generate_hash_id(t["memories"], t["query"]), generation_index=i,
                 ordered_input_sha256=ordered_input_digest(t["query"], t["memories"]),
                 method="fixture", status="OK", answer=f"  Output {t['failure_type']} {i}\n")
            for t in tasks for i in range(categories[t["failure_type"]])]
    with TemporaryDirectory() as folder:
        root = Path(folder)
        inventory, receipts, output = (root / n for n in ("input.json", "receipts.jsonl", "result.json"))
        inventory.write_text(json.dumps(tasks))
        def write(records):
            receipts.write_text("".join(json.dumps(r) + "\n" for r in records))
        def run():
            return export(repo, inventory, receipts, output, "fixture", "openai_compatible")
        write(reversed(rows))
        assert run() == (3, 7)
        checkpoint = json.loads(output.read_bytes())
        assert checkpoint["metadata"]["total_entries"] == 3
        for r in rows:
            slots = checkpoint["entries"][r["hash_id"]]["results"]["fixture"]["generations"]
            assert slots[r["generation_index"]]["memory_response"] == r["answer"]
        try:
            run()
        except FileExistsError:
            assert json.loads(output.read_bytes()) == checkpoint
        else:
            raise AssertionError("Export overwrote existing output")
        output.unlink()
        assert generate_hash_id(list(reversed(tasks[0]["memories"])), tasks[0]["query"]) == rows[0]["hash_id"]
        reversed_digest = ordered_input_digest(tasks[0]["query"], list(reversed(tasks[0]["memories"])))
        for invalid in ([dict(rows[0], ordered_input_sha256=reversed_digest), *rows[1:]], rows[:-1], rows + [rows[0]], [dict(rows[0], status="UNKNOWN"), *rows[1:]],
                        [dict(rows[0], method="other"), *rows[1:]]):
            write(invalid)
            try:
                run()
            except ValueError:
                assert not output.exists()
            else:
                raise AssertionError("Invalid receipts published")
    print("Three synthetic categories, seven distinct draws, exact text preserved; all failure checks passed.")


if __name__ == "__main__":
    check(Path(sys.argv[1]).resolve())
