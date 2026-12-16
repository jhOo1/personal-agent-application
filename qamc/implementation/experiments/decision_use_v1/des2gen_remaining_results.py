"""Offline Table 1 settlement. No anonymous retained outcomes enter these pairs."""
import argparse
from collections import defaultdict
from hashlib import sha256
import json
from pathlib import Path
from random import Random
from zipfile import ZipFile

import des2gen_remaining as d
import comparators as co
from confirmation_results import require
from paired_jobs import local_client, FINGERPRINT

ARCHIVE = "receipts-des2gen-qwen-300-dec13.zip"
DIGEST = "f3b7c991aa45199b6bdc97b0dbb26da6ce833eb1697062a5632b1561050694f7"
OLD = {"explicit-single": 150, "implicit-multi": 803}
FIELDS = ("Micro", "Macro", "Judge", "UPB")


def candidate(roster):
    """Follow study/build.py:matched_advice, preserving the roster's cluster IDs."""
    base = co.priority.complete.reconstruct(co.load("profile_completion"))
    rows, _ = co.priority.project(base, co.load("priority"), "both")
    data = co.load("unified")
    co.joint.validate(data, {r["label"] for r in rows if r["wave"] == "advice_retest"})
    questions = sorted({v.query for v, _, _ in roster.values()})
    require(len(questions) == 185 and {r["label"] for r in rows} == set(roster), "Roster mismatch")
    pairs = {}
    for row in rows:
        label = row["label"]
        view = roster[label][0]
        require(questions[row["question"]] == view.query and row["positions"] == len(view.memories),
                "Changed question group or position count")
        scores = (data["rows"][label]["scores"] if label in data["rows"]
                  else row["scores"]["one_record"])
        pairs[label] = (row["question"], row["positions"], scores)
    totals = {f: sum(s[f] for _, _, s in pairs.values()) for f in d.advice.FIELDS}
    require(totals == co.load("comparator_stats")["advice"]["combined_counts"], "Candidate drift")
    return pairs


def archived(private, roster):
    source = private / ARCHIVE
    require(sha256(source.read_bytes()).hexdigest() == DIGEST, "Changed Des2Gen archive")
    result = {}
    with ZipFile(source) as z:
        for split, rows in co.source("des2gen_split")["rerun"].items():
            group = split.replace("_preference/", "-")
            require(group in OLD, "Unexpected historical split")
            for i, n, hits, exact in rows:
                label = f"{group}-{i:03d}"
                rec = json.loads(z.read(f"des2gen_{group.replace('-', '_')}/{i:03d}.json"))
                s = rec["scores"]
                require(rec["task"] == d.fill.sha(roster[label][2]) and rec["index"] == i
                        and rec["model"] == d.fill.ACTIVE and rec["status"] == "graded"
                        and (rec["positions"], s["Micro"], s["Macro"]) == (n, hits, exact),
                        "Changed historical receipt")
                result[label] = s
            expected = co.source("qwen_full")["totals"]["DES2GEN"][split]
            require([sum(s[f] for k, s in result.items() if k.startswith(group + "-"))
                     for f in FIELDS] == [expected[j] for j in (2, 3, 4, 6)], "Table 1 totals drift")
    require(len(result) == 300, "Missing historical pairs")
    return result


def fresh(private, assets, roster):
    dest = private / "des2gen-remaining"
    folder = dest / d.NAME
    keys = {k for k in roster if k.rsplit("-", 1)[0] in d.GROUPS}
    files = {p.stem for p in folder.glob("*.json") if p.name != "manifest.json"}
    require(files == keys and len(keys) == 300,
            f"New panel incomplete or unexpected files ({len(files & keys)}/300 matched)")
    lock = [d.advice.DECODE_SHA, d.advice.FIGURE, d.fill.ACTIVE, d.fill.SOURCE] + [
        sha256(Path(p).read_bytes().replace(b"\r\n", b"\n")).hexdigest()
        for p in (d.__file__, d.advice.__file__, d.rpe.__file__)]
    jobs = {k: d.fill.sha([lock, k, roster[k][2], roster[k][1]]) for k in keys}
    manifest = json.loads((folder / "manifest.json").read_bytes())
    require(manifest == dict(policy=FINGERPRINT, jobs=jobs), "Changed jobs or policy")
    client = local_client(dest)
    result = {}
    for label in sorted(keys):
        rec = json.loads((folder / (label + ".json")).read_bytes())
        replay = d.collect(client, label, roster[label], assets)
        require(rec == dict(policy=FINGERPRINT, input=jobs[label], **replay), "Receipt mismatch " + label)
        result[label] = rec["scores"]
    return result


def table(rows, arm):
    def metrics(sample):
        n = len(sample)
        m = sum(r[1] for r in sample)
        h, a, j, u = [sum(r[arm][f] for r in sample) for f in FIELDS]
        return [100*h/m, 100*a/n, j/n, u/n]

    result = {}
    for group in ("explicit", "implicit", "overall"):
        pool = [v for k, v in rows.items() if group == "overall" or k.startswith(group + "-")]
        fields = FIELDS if group == "overall" else FIELDS[:3]
        result[group] = {f: round(v, 6) for f, v in zip(fields, metrics(pool))}
    return result


def paired(rows, draws):
    # One common draw of question IDs for every metric, in comparators.linked order.
    cells = defaultdict(lambda: [0] * 6)
    for q, n, left, right in rows.values():
        cell = cells[q]
        cell[0] += n
        cell[1] += 1
        for i, field in enumerate(FIELDS, 2):
            cell[i] += right[field] - left[field]
    values = [cells[q] for q in sorted(cells)]
    rng = Random(co.SEED)
    samples = {f: [] for f in FIELDS}
    for _ in range(draws):
        totals = list(map(sum, zip(*rng.choices(values, k=len(values)), strict=True)))
        for i, field in enumerate(FIELDS):
            samples[field].append((100 if i < 2 else 1) * totals[i+2] / totals[int(i != 0)])
    metrics = {}
    for field in FIELDS:
        denom = sum(v[1] for v in rows.values()) if field == "Micro" else len(rows)
        a, b = [sum(v[arm][field] for v in rows.values()) for arm in (2, 3)]
        signs = [(v[3][field] - v[2][field]) * (1 if field in FIELDS[:2] else -1)
                 for v in rows.values()]
        scale = 100 if field in FIELDS[:2] else 1
        metrics[field] = dict(denominator=denom, des2gen=a, candidate=b,
                              better=sum(x > 0 for x in signs), worse=sum(x < 0 for x in signs),
                              delta=round(scale*(b-a)/denom, 4), ci=co.quantiles(samples[field]))
    return dict(n=len(rows), questions=len(cells), metrics=metrics)


def panel(qamc, control, groups):
    expected = {f"{g}-{i:03d}" for g in groups for i in range(150)}
    require(set(control) == expected and expected <= set(qamc), "Incomplete paired panel")
    rows = {}
    for label in sorted(expected):
        q, n, right = qamc[label]
        left = control[label]
        for s in (left, right):
            require(type(s["Micro"]) is int and 0 <= s["Micro"] <= n
                    and type(s["Macro"]) is int and s["Macro"] == int(s["Micro"] == n)
                    and all(type(s[f]) in (int, float) and 0 <= s[f] <= 5 for f in FIELDS[2:]),
                    "Invalid or missing Table 1 grade " + label)
        rows[label] = (q, n, left, right)
    require(sum(v[1] for v in rows.values()) == sum(groups.values())
            and len({v[0] for v in rows.values()}) == 185, "Changed panel size")
    return dict(des2gen=table(rows, 2), candidate=table(rows, 3), paired=paired(rows, co.DRAWS))


def report(private, archived_only=False):
    assets = private / "decision_use_v1" / "assets"
    roster = dict(d.cases(assets, OLD | d.GROUPS))
    qamc = candidate(roster)
    control = archived(private, roster)
    if not archived_only:
        control.update(fresh(private, assets, roster))
    result = panel(qamc, control, OLD if archived_only else OLD | d.GROUPS)
    if archived_only:
        original = co.load("comparator_stats")["advice"]["paired"]
        for f in FIELDS[:2]:
            require(result["paired"]["metrics"][f] == original["metrics"][f], "Paired estimate drift")
    return dict(draws=co.DRAWS, seed=co.SEED, cluster="question",
                delta="QAMC minus Des2Gen, percentage points for Micro/Macro, 0-5 units for Judge/UPB",
                **result)


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("private", type=Path)
    parser.add_argument("--archived-only", action="store_true")
    args = parser.parse_args()
    print(json.dumps(report(args.private, args.archived_only), indent=2))
