"""Fixed-denominator accuracy. Unresolved scores span their full logical range."""
from pathlib import Path
import json

BASE = Path(__file__).resolve().parents[2] / "reports/qamc_contextual_match_v2_20261112"


def totals():
    q = json.loads((BASE / "rpeval_release_five_v1/ANONYMOUS.json").read_bytes())
    g = json.loads((BASE / "rpeval_gpt41_five_release_v1/SCORES.json").read_bytes())
    for name, data in [("Qwen", q["rows"]), ("GPT-4.1", g)]:
        assert len(data) == 600 and sum(r["positions"] for r in data) == 1906
        for idx, arm in enumerate(q["arms"]):
            cells = []
            for r in data:
                s = r["scores"][idx if name == "Qwen" else arm] or {}
                status = r.get("status", {}).get(arm)
                known_error = status in ("INVALID_FULL_RANK", "INVALID_GENERATION_ValueError")
                if status:
                    assert known_error or status in ("PENDING_DELIVERY_UNKNOWN", "GRADED")
                    assert (status == "GRADED") == (s.get("Macro") is not None)
                cells.append((r, s, known_error))
            rec = {"writer": name, "method": arm}
            for metric, unit, track in [("Micro", "Micro", ""), ("Macro", "Macro", ""),
                                        ("Macro", "Single", "single"), ("Macro", "Multi", "multi")]:
                lo = hi = total = graded = errors = 0
                for r, s, failed in cells:
                    if not r["track"].endswith(track):
                        continue
                    n = r["positions"] if metric == "Micro" else 1
                    total += n
                    if s.get(metric) is not None:
                        assert 0 <= s[metric] <= n
                        lo += s[metric]
                        hi += s[metric]
                        graded += n
                    elif failed:
                        errors += n
                    else:
                        hi += n
                assert total == graded + errors + hi - lo
                assert total == (300 if track else 600 if metric == "Macro" else 1906)
                rec[unit] = (lo, hi, total, graded, errors)
            yield rec


if __name__ == "__main__":
    for r in totals():
        print(r["writer"], r["method"], r["Macro"][3:], end="  ")
        for metric in ("Micro", "Macro", "Single", "Multi"):
            x, y, n, *_ = r[metric]
            print(f"{x}-{y}/{n} ({100*x/n:.2f}-{100*y/n:.2f})", end="  ")
        print()
