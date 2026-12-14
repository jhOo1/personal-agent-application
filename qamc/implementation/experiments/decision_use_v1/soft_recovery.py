"""Resume the soft-use study once after an exhausted writer cap, reusing all valid receipts."""
from argparse import ArgumentParser
from pathlib import Path
from unittest.mock import patch

import soft_run
from paired_jobs import ask, b, options


def retry_writer(client, slot, stage, request):
    try:
        return ask(client, slot, stage, request)
    except b.fill.Interrupted as error:
        if stage != "Write-exclusion" or not str(error).startswith("Truncated"):
            raise
    print("Exhausted original writer caps", slot, b.fill.sha(request), flush=True)
    # Keep the prompt, model and cap schedule. This is a separate receipt namespace.
    return ask(client, slot + "/retry-after-cap", stage, request)


if __name__ == "__main__":
    parser = options(ArgumentParser(description=__doc__))
    parser.add_argument("assets", type=Path)
    parser.add_argument("--save", type=Path)
    with patch.object(soft_run, "ask", retry_writer):
        soft_run.main(parser.parse_args())
