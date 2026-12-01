"""Resume the original registration with the third exposed RPEval UID namespace."""
import argparse
import fcntl
import json
import os
from pathlib import Path

import phase


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--development-pass", action="store_true", required=True)
    parser.parse_args()
    os.umask(0o077)
    with (phase.PRIVATE / "phase.lock").open("a") as lock:
        fcntl.flock(lock, fcntl.LOCK_EX)
        pin = phase.registration()
        if pin != json.loads((phase.PRIVATE / "REGISTRATION.json").read_text()):
            raise ValueError("Original frozen code or contract changed")
        filename = Path(__file__).resolve().relative_to(phase.REPO)
        if phase.git("status", "--porcelain", "--", str(filename)):
            raise ValueError("Namespace adapter must already be committed")
        phase.access("01a_exposed_namespace_correction", [
            "third exposed identifier namespace in the same wide roster",
            "rpeval/pa_transfer_20261109/",
            "adapter " + phase.git("log", "-1", "--format=%H", "--", str(filename)),
        ], pin)
        phase.PREFIXES = (*phase.PREFIXES, "rpeval/pa_transfer_20261109/")
        print(json.dumps(phase.upper(pin), indent=2))


if __name__ == "__main__":
    main()
