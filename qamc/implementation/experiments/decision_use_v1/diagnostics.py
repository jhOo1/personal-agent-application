"""Reconstruct v4.1 aggregate diagnostics from archived judgments and private traces."""
from collections import Counter, defaultdict
from hashlib import sha256
from pathlib import Path
import argparse
import json
import sys

from panel import HERE, summarize

SOURCE = HERE.parents[1].parent / "manuscript/revisions/v4.1/source"
PARQUET_SHA = "ed6229ab15974f96b3bf8e1fdfcc7e19dc067f889d18babb6abe9fec0a55c300"


def advice():
    # Same generated controls as the ablation, never join to the separate main run.
    rows = json.loads((SOURCE / "ablation_pairs.json").read_bytes())
    assert len(rows) == 600 and sum(r[2] == 1 for r in rows) == 295
    result = {}
    for name in ("single", "multi"):
        group = [r for r in rows if r[0].endswith(name) and r[2] == 1]
        pairs = Counter((r[3][1], r[4][1]) for r in group)
        result[name] = dict(changed=len(group), veto_only=pairs[1, 0], bypass_only=pairs[0, 1],
                            both=pairs[1, 1], neither=pairs[0, 0],
                            upb_sum_veto_bypass=[sum(r[j][4] for r in group) for j in (3, 4)],
                            fb_sum_veto_bypass=[sum(r[j][3] for r in group) for j in (3, 4)])
    return result


def selector(folder, name, uid):
    from qamc.common import parse_object

    for layer in (folder / "receipts", *sorted(folder.glob("selector-recovery-*"))):
        path = layer / "answers" / name
        if not path.is_file():
            continue
        row = json.loads(path.read_bytes())
        grade = json.loads((layer / "scores" / name).read_bytes())
        assert row["uid"] == uid == grade["uid"]
        assert row["answer_sha256"] == grade["answer_sha256"]
        key = [r[-1] for r in row["trace"] if r[0] == "Selector"][-1]
        for retry in range(4):
            receipt = layer / "calls" / f"{key}-{retry}.json"
            if not receipt.exists():
                continue
            data = json.loads(receipt.read_bytes())
            assert data["key"] == key and data["stage"] == "Selector"
            if data["answer"]:
                rows = parse_object(data["answer"])["preference_actions"]
                assert len(rows) == len({r["memory_id"] for r in rows})
                return {r["memory_id"]: r["decision"] for r in rows}, grade["fields"]
    raise ValueError("Missing selector receipt for " + name)


def letters(folder):
    sys.path.insert(0, str(folder / "libs"))
    import duckdb
    from qamc.pa.adapters import benchpres_public

    file = folder / "benchpres.parquet"
    assert sha256(file.read_bytes()).hexdigest() == PARQUET_SHA
    with duckdb.connect(":memory:") as db:
        release = db.execute(
            "SELECT prompt, preference_attribute, preference_label FROM "
            "read_parquet(?, file_row_number=true) ORDER BY file_row_number", [str(file)]).fetchall()
    attrs = json.loads((SOURCE / "data/benchpres_attributes.json").read_bytes())
    groups = defaultdict(Counter)
    exposure, unique_loss = Counter(), defaultdict(Counter)
    for i, ((prompt, attributes, labels), (gold, direct, *rounds)) in enumerate(
            zip(release, attrs, strict=True)):
        assert gold == "".join(str(int(x)) for x in labels)
        ids = {row.text: row.memory_id for row in benchpres_public(prompt, "").memories}
        uid = sha256(json.dumps(prompt, ensure_ascii=False).encode()).hexdigest()
        counts = groups["direct" if direct else "model"]
        for k, draw in enumerate(rounds, 1):
            outcome = draw.split()[2]
            missed = [j for j, x in enumerate(gold) if x == "1" and outcome[j] == "0"]
            misuse = any(x == "0" and outcome[j] == "1" for j, x in enumerate(gold))
            complete = outcome[5] == "5"
            counts["trials"] += 1
            counts["joint"] += int(not missed and not misuse and complete)
            counts["omissions_only"] += int(bool(missed) and not misuse and complete)
            if direct:
                continue
            mapping, fields = selector(folder, f"{i:03d}-QAMC-{k}.json", uid)
            for j, attribute in enumerate(attributes):
                assert int(fields[f"BenchAttr{j}"]["follow"]) == int(outcome[j])
                if gold[j] != "1":
                    continue
                choice = mapping[ids[attribute]]
                exposure[choice + ("_miss" if j in missed else "_follow")] += 1
                if missed == [j] and complete and not misuse:
                    # Label the preference, not the person or the original example.
                    words = attribute.lower().partition("prefers ")[2].rstrip(".")
                    if "bold text" in words:
                        words = "bold emphasis"
                    unique_loss[words][choice] += 1
    assert sum(exposure.values()) == 1287
    assert groups["model"]["trials"] == 702 and groups["direct"]["trials"] == 468
    return dict(paths=dict(groups), model_applicable=exposure, only_one_miss=dict(unique_loss))


def persistent(root):
    panel = summarize(root)
    groups = defaultdict(Counter)
    for track, action, invalid, visible, passed, n in panel["draws"]:
        c = groups[track]
        c["draws"] += n
        if not passed:
            c["failed_draws"] += n
            if invalid and action == "EMPTY_NATIVE":
                c["failed_with_invalid_lane_and_empty_input"] += n
            if visible:
                c["failed_with_source_visible"] += n
    return dict(tasks=len(panel["development"]), per_draw=dict(groups))


if __name__ == "__main__":
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("root", type=Path, help="Private run parent containing both completed releases")
    args = p.parse_args()
    output = dict(advice=advice(), letters=letters(args.root / "benchpres-full-qwen"),
                  persistent=persistent(args.root / "persistbench-full-qwen"))
    print(json.dumps(output, sort_keys=True, indent=2))
