"""Turn each masked JSONL into one self-contained private review form."""
import argparse
import json
import os
from pathlib import Path


def render(source, destination, expected_rows=24):
    template = Path(__file__).with_name("cross_history_form.html").read_text()
    assert template.count("__PACKET_JSON__") == 1
    os.umask(0o077)
    destination.mkdir(mode=0o700, exist_ok=False)
    for i in range(1, 5):
        name = f"reviewer_{i}.jsonl"
        rows = [json.loads(line) for line in (source / name).read_text().splitlines()]
        if len(rows) != expected_rows or any(set(r) != {"item", "task", "history", "answer", "verdict", "reason", "decisive_action"} for r in rows):
            raise ValueError("Unexpected form or coordinator data")
        payload = json.dumps(dict(name=name, rows=rows), ensure_ascii=False).replace("<", r"\u003c")
        (destination / f"reviewer_{i}.html").write_text(template.replace("__PACKET_JSON__", payload))


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("private_forms", type=Path)
    parser.add_argument("new_output_directory", type=Path)
    parser.add_argument("--rows", type=int, default=24)
    args = parser.parse_args()
    render(args.private_forms, args.new_output_directory, args.rows)
