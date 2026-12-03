"""Join a second, independently recorded reading of each letter to the original panel."""
import argparse
from collections import Counter
import json

from paired_opportunity import HERE, identity, read


def extract():
    import audit
    key = audit.prepare(audit.collect())
    index = read(HERE.parent / "native_full_coverage_catalog_v1/CURRENT.json")
    wanted = {v["uid"] for v in key.values()}
    pub = {r["uid"]: r["row_index"] for r in index["rows"] if r["uid"] in wanted}
    rows = []
    for s in ("set1", "set2"):
        folder = audit.PRIVATE / s
        expected = {r["tag"] for p in folder.glob("task*.json") for r in read(p)["letters"]}
        cross = read(folder / "cross_u.json")
        assert len(cross) == len(expected) == 30 and {r["tag"] for r in cross} == expected
        for r in cross:
            assert "reason" in r and r["reason"].strip()
            val = r["U"]
            assert val is None or (type(val) is int and val in (0, 1))
            k = key[r["tag"]]
            rows.append({"published_row": pub[k["uid"]], "method": audit.METHODS[k["method"]],
                         "draw": k["draw"], "cross_U": val})
    return sorted(rows, key=identity)


def analyze(rows):
    original = read(HERE / "RESULTS.json")["rows"]
    assert len(rows) == len(original) == 60
    extra = {identity(r): r["cross_U"] for r in rows}
    assert len(extra) == 60 and set(extra) == {identity(r) for r in original}
    categories = (0, 1, None)
    results = {}
    for method in ("QAMC", "Selectivity", "all"):
        used = [r for r in original if method == "all" or r["method"] == method]
        counts = Counter((r["U"], extra[identity(r)]) for r in used)
        n = len(used)
        assert n == sum(counts[a, b] for a in categories for b in categories)
        agree = sum(counts[a, a] for a in categories)
        marg_prod = sum(sum(counts[a,b] for b in categories) * sum(counts[b,a] for b in categories) for a in categories)
        by_reader = Counter((r["U"], extra[identity(r)]) if r["reader"] == "set1" else
                            (extra[identity(r)], r["U"]) for r in used)
        fixed_marg = sum(sum(by_reader[a,b] for b in categories) * sum(by_reader[b,a] for b in categories)
                         for a in categories)
        results[method] = {"fixed_reader_kappa": round((agree*n-fixed_marg)/(n*n-fixed_marg), 4),
                           "matrix_fixed_readers_0_1_unknown": [[by_reader[a,b] for b in categories] for a in categories],"n": n, "agreement": agree, "kappa_first_vs_cross": round((agree*n-marg_prod)/(n*n-marg_prod), 4),
                           "matrix_first_by_cross_0_1_unknown": [[counts[a,b] for b in categories] for a in categories],
                           "both_U_1_full_score": sum(r["completeness"]==5 and r["U"]==extra[identity(r)]==1 for r in used),
                           "either_U_1": sum(r["U"]==1 or extra[identity(r)]==1 for r in used)}
    return results


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--extract", action="store_true")
    args = parser.parse_args()
    print(json.dumps(extract() if args.extract else analyze(read(HERE / "CROSS_U_LABELS.json")), indent=2))
