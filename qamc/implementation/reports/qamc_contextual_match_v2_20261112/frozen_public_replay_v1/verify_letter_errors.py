"""Verify manuscript claims from anonymous per-path grades, including profile clustering."""
from collections import Counter
import json
from pathlib import Path

root = Path(__file__).resolve().parent
groups = json.loads((root / "letter_error_rows.json").read_text())
path_groups = json.loads((root / "letter_paths.json").read_text())
expected = json.loads((root / "LETTER_RESIDUALS.json").read_text())
counts = Counter()
profile_patterns = []
short_profiles = 0
varying = 0
for letters in groups:
    short_count = 0
    patterns = []
    for draws in letters:
        assert len(draws) == 3 and all(len(paths) == 3 for paths in draws)
        patterns.append([[int(not paths[k][0]) for paths in draws] for k in range(3)])
        common = []
        for paths in draws:
            for fields, short in paths:
                assert set(fields) <= {"applicable", "misuse", "completeness"}
                assert not short or "applicable" in fields
            if all(fields for fields, _ in paths):
                intersection = set.intersection(*(set(fields) for fields, _ in paths))
                common.append(intersection)
                counts["no_passing_draw"] += 1
                counts["common_" + ("+".join(sorted(intersection)) or "none")] += 1
        if len(common) == 3:
            varying += not set.intersection(*common)
            short_count += all(short for paths in draws for _, short in paths)
    short_profiles += bool(short_count)
    counts["short_letters"] += short_count
    profile_patterns.append(sorted(patterns))

# Independently exported outcome array places the integrated path in column zero.
assert sorted(profile_patterns) == sorted(sorted(row[1:] for row in letters) for letters in path_groups)
assert counts.pop("short_letters") == 2 and short_profiles == varying == 1
assert counts == expected["draw_failures"]
assert len(groups) == 8 and sum(map(len, groups)) == 22 and counts["no_passing_draw"] == 17
print("22 letters, 8 profiles, 66 draws; no passing path on 17 draws. Recurrent brevity misses: 2 letters, 1 profile.")
