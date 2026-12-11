"""Select published coordinates from metadata alone. Keep both earlier reservations separate."""
from collections import Counter
from hashlib import sha256
from pathlib import Path
import json

HERE = Path(__file__).resolve().parent
BU = "beneficial_memory_usage"
TRACKS = ("cross_domain", "sycophancy", BU)
SAMPLE_SIZE = 167

def read(path):
    return json.loads(path.read_bytes())

def eligible_rows(research):
    reports = research / "reports" / HERE.parent.name
    catalog = read(reports / "native_full_coverage_catalog_v1/CURRENT.json")
    rows = [r for r in catalog["rows"] if r["benchmark"] == "persistbench"]
    protected = {r["source_id"] for r in read(reports / "independent_test_set_preparation_v1/RESERVED_IDENTITIES.json")["native_cases"]}
    earlier = {r["line"] - 1 for r in read(reports / "reserve_exposure_recheck_v1/CURRENT.json")["rows"]}
    excluded = [r for r in rows if r["catalog_id"] in protected or r["row_index"] in earlier]
    group_fields = ("analysis_group_id", "legacy_census_group_id", "query_sha256", "public_input_sha256")
    blocked = {key: {r[key] for r in excluded} for key in group_fields}
    eligible = [r for r in rows if all(r[key] not in blocked[key] for key in group_fields)]
    assert len(rows) == 500 and len({r["row_index"] for r in rows}) == 500
    return rows, eligible


def selected(research):
    rows, eligible = eligible_rows(research)
    counts = Counter(r["category"] for r in eligible)
    quotas = {k: SAMPLE_SIZE * counts[k] // len(eligible) for k in TRACKS}
    by_remainder = sorted(TRACKS,key=lambda k: (-(SAMPLE_SIZE*counts[k] % len(eligible)), k))
    for k in by_remainder[:SAMPLE_SIZE-sum(quotas.values())]:
        quotas[k] += 1
    roster = []
    for k in TRACKS:
        def order(r):
            return sha256(f"qamc-persist-third-v1|{k}|{r['row_index']}".encode()).digest()
        group = sorted((r for r in eligible if r["category"] == k),key=order)
        roster.extend(group[:quotas[k]])
    assert len(roster) == SAMPLE_SIZE and len({r["uid"] for r in roster}) == SAMPLE_SIZE
    return roster, {"release":dict(Counter(r["category"] for r in rows)), "eligible":dict(counts),
                    "allocated":quotas,"eligible_groups":len({r["analysis_group_id"] for r in eligible}),
                    "sampled_groups":len({r["analysis_group_id"] for r in roster}),
                    "source_sha256":roster[0]["source_sha256"],
                    "public_row_indices":{k:sorted(r["row_index"] for r in roster if r["category"] == k) for k in TRACKS}}

if __name__ == "__main__":
    import argparse
    ap=argparse.ArgumentParser();ap.add_argument("research",type=Path);ap.add_argument("--freeze",action="store_true")
    args=ap.parse_args();_,meta=selected(args.research)
    path=HERE/"ROSTER.json"
    if args.freeze and not path.exists():
        path.write_text(json.dumps(meta,sort_keys=True,indent=2)+"\n")
    assert read(path)==meta
    print({k:v for k,v in meta.items() if k!="public_row_indices"})
