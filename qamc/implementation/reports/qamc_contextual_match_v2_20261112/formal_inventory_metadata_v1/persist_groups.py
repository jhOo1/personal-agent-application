"""Recheck only exposure metadata in a restored archive and export aggregate group sizes."""
import json
from pathlib import Path
import sys
import inventory

if __name__ == "__main__":
    inventory.ROOT = Path(sys.argv[1]).resolve()
    inventory.REPORTS = inventory.ROOT / "reports" / inventory.REPORTS.name
    inventory.RUNS = inventory.ROOT / "runs" / inventory.REPORTS.name
    output = {}
    inventory.main(persist_groups=output)
    print(json.dumps(output, indent=2))
