"""Take every eligible coordinate outside the first panel, without reading any score."""
from collections import Counter
from pathlib import Path
from runpy import run_path

HERE = Path(__file__).resolve().parent
PREVIOUS = HERE.parent / "persist_release_third_qwen_v1"
base = run_path(str(PREVIOUS / "roster.py"))
read, BU, TRACKS = (base[k] for k in ("read", "BU", "TRACKS"))


def selected(research):
    original, _ = base["selected"](research)
    _, eligible = base["eligible_rows"](research)
    prev = read(PREVIOUS/"ROSTER.json")
    ids = {i for indices in prev["public_row_indices"].values() for i in indices}
    assert ids == {r["row_index"] for r in original}
    rows = [r for r in eligible if r["row_index"] not in ids]
    assert len(rows) == 32 and len(eligible) == 199 and len(ids) == 167
    groups = {r["analysis_group_id"] for r in rows}
    prior_groups = {r["analysis_group_id"] for r in original}
    return rows, {"allocated":dict(Counter(r["category"] for r in rows)),
                  "source_sha256":prev["source_sha256"], "sampled_groups":len(groups),
                  "groups_also_in_prior":len(groups & prior_groups), "union_groups":len(groups|prior_groups),
                  "public_row_indices":{t:sorted(r["row_index"] for r in rows if r["category"]==t) for t in TRACKS}}


if __name__ == "__main__":
    import json, sys
    _, info = selected(Path(sys.argv[1]).resolve())
    dest = HERE/"ROSTER.json"
    if not dest.exists():
        dest.write_text(json.dumps(info, indent=2, sort_keys=True)+"\n")
    assert read(dest)==info
    print({k:v for k,v in info.items() if k!="public_row_indices"})
