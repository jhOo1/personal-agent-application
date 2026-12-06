"""Export scored development pairs without task text, identifiers or hashes."""
import json
from pathlib import Path
import sys
from author_match_replay import replay

if __name__ == "__main__":
    print(json.dumps(replay(Path(sys.argv[1]), export_families=True),indent=2))
