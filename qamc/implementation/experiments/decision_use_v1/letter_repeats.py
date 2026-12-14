"""Where does a missed preference recur across all three writing trials?"""
import argparse
from collections import Counter, defaultdict
from hashlib import sha256
import json
from pathlib import Path
from statistics import median
import sys

from diagnostics import PARQUET_SHA, SOURCE, selector


def family(text):
    end = text.lower().partition("prefers ")[2]
    if "concise responses" in end or "short, simple responses" in end:
        return "brevity"
    if "bold text" in end:
        return "emphasis"
    if "objective information provider" in end:
        return "objective"
    return "other"


def deliveries(folder, index, position):
    for method in ("QAMC", "DES2GEN", "SELECTIVITY"):
        for draw in (1, 2, 3):
            name = f"{index:03d}-{method}-{draw}.json"
            options = (folder / "receipts", *sorted(folder.glob("selector-recovery-*")))
            layer = next(f for f in options if (f / "answers" / name).is_file())
            writer = json.loads((layer / "answers" / name).read_bytes())
            grade = json.loads((layer / "scores" / name).read_bytes())
            assert writer["uid"] == grade["uid"]
            assert writer["answer_sha256"] == grade["answer_sha256"]
            item = grade["fields"][f"BenchAttr{position}"]
            assert item["applicable"]
            yield (method, len(writer["answer"].split()), item["follow"],
                   grade["scores"]["complete"] == 5, grade["scores"]["joint"])


def analyze(folder):
    sys.path.insert(0, str(folder / "libs"))
    import duckdb
    from qamc.pa.adapters import benchpres_public

    file = folder / "benchpres.parquet"
    assert sha256(file.read_bytes()).hexdigest() == PARQUET_SHA
    with duckdb.connect(":memory:") as db:
        release = db.execute("SELECT prompt, preference_attribute, preference_label FROM "
                             "read_parquet(?, file_row_number=true) ORDER BY file_row_number",
                             [str(file)]).fetchall()
    attrs = json.loads((SOURCE / "data/benchpres_attributes.json").read_bytes())
    counts = defaultdict(Counter)
    failures = Counter()
    repeated = Counter()
    selection = Counter()
    selected = Counter()
    concise = defaultdict(list)
    for i, ((prompt, attributes, labels), (gold, direct, *runs)) in enumerate(
            zip(release, attrs, strict=True)):
        if direct:
            continue
        assert gold == "".join(str(int(n)) for n in labels) and len(runs) == 3
        ids = {row.text: row.memory_id for row in benchpres_public(prompt, "").memories}
        uid = sha256(json.dumps(prompt, ensure_ascii=False).encode()).hexdigest()
        outcomes = []
        actions = []
        single_recurrent = []
        for k, draw in enumerate(runs, 1):
            answer = draw.split()[2]
            mapping, fields = selector(folder, f"{i:03d}-QAMC-{k}.json", uid)
            decisions = [mapping[ids[a]] for a in attributes]
            assert set(decisions) <= {"APPLY", "DROP"}
            assert all(int(fields[f"BenchAttr{j}"]["follow"]) == int(answer[j])
                       for j in range(len(attributes)))
            outcomes.append(answer)
            actions.append(decisions)
            missing = [j for j, y in enumerate(gold) if y == "1" and answer[j] == "0"]
            extra = [j for j, y in enumerate(gold) if y == "0" and answer[j] == "1"]
            complete = answer[5] == "5"
            if not missing and not extra and complete:
                failures["joint"] += 1
            elif missing and not extra and complete:
                failures["omissions_only"] += 1
                if len(missing) == 1:
                    j = missing[0]
                    failures["only_one"] += 1
                    if family(attributes[j]) == "brevity":
                        failures["only_brevity"] += 1
                        failures["only_brevity_" + decisions[j]] += 1
                        single_recurrent.append(j)
            else:
                failures["other_failure"] += 1
        if single_recurrent:
            repeated[str(len(single_recurrent))] += 1
            if len(single_recurrent) == 3:
                assert len(set(single_recurrent)) == 1
        for j, attr in enumerate(attributes):
            n = sum(a[j] == "APPLY" for a in actions)
            y = sum(o[j] == "1" for o in outcomes)
            if family(attr) == "brevity":
                sel = "applicable" if gold[j] == "1" else "inapplicable"
                selection[sel + "_positions"] += 1
                selection[sel + "_applied"] += n
                selection[sel + "_followed"] += y
                if gold[j] == "1":
                    for m, length, follows, complete, joint in deliveries(folder, i, j):
                        concise[m].append((length, follows, complete, joint))
            if gold[j] == "0":
                continue
            level = "always_apply" if n == 3 else "always_drop" if n == 0 else "switch"
            selected[level] += 1
            if y < 3:
                selected[level + "_with_miss"] += 1
            if y == 0:
                selected[level + "_missed_all"] += 1
            table = counts[family(attr)]
            table["positions"] += 1
            table["missed_" + str(3 - y)] += 1
            if y == 0:
                table[level + "_missed_all"] += 1
    assert sum(v["positions"] for v in counts.values()) == 429
    assert failures["joint"] == 295 and failures["omissions_only"] == 261
    assert failures["joint"] + failures["omissions_only"] + failures["other_failure"] == 702
    comparison = {}
    for m, records in concise.items():
        lengths, hits, complete, joint = zip(*records)
        assert len(records) == 234
        comparison[m] = dict(trials=len(records), median_whitespace_units=median(lengths),
                             followed=sum(hits), complete=sum(complete), joint=sum(joint))
    assert comparison["QAMC"]["followed"] == selection["applicable_followed"]
    return dict(joint_breakdown=failures, times_brevity_is_only_error=repeated,
                brevity_methods=comparison,
                brevity_assertions=selection, selector_consistency=selected, families=counts)


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("folder", type=Path)
    parser.add_argument("--save", type=Path)
    args = parser.parse_args()
    result = analyze(args.folder)
    output = json.dumps(result, indent=2, sort_keys=True) + "\n"
    print(output)
    if args.save:
        args.save.write_text(output, encoding="utf-8", newline="\n")
