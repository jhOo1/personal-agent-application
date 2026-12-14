"""Separate the candidate hash from the transport hash in the locked runner."""
import argparse
from pathlib import Path
from unittest.mock import patch

import confirmation as frozen
from paired_jobs import options, run_jobs


def pack(execute):
    def record(client, label):
        row = execute(client, label)
        if row["outcome"] != "invalid_input":
            if row.pop("policy") != frozen.LOCK:
                raise ValueError("Wrong candidate fingerprint")
            row["candidate_policy"] = frozen.LOCK
        return row
    return record


def collect(args, name, jobs, execute):
    return run_jobs(args, name, jobs, pack(execute))


if __name__ == "__main__":
    parser = options(argparse.ArgumentParser(description=__doc__))
    parser.add_argument("--verify", action="store_true")
    parser.add_argument("--assets", type=Path)
    with patch.object(frozen, "run_jobs", collect):
        frozen.main(parser.parse_args())
