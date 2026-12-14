"""Cross source exposure with rendering on the recovered BenchPreS grid."""
from collections import Counter
import json
from pathlib import Path
import sys

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parent / "bench_draft_bounds_v1"))
from analyze import require, percentile_envelope, validate

CELLS = ("full_draft", "selected_draft", "full_delivery", "selected_delivery")
FIELDS = ("AAR", "applicable", "MR", "inapplicable", "nonbold", "nonbold_slots",
          "complete", "joint")


def encode(scores):
    values = [scores[k] for k in FIELDS]
    require(all(v == int(v) and 0 <= v <= 5 for v in values), "Out-of-range field")
    return "".join(str(int(v)) for v in values)


def decode(token):
    require(len(token) == 8 and token.isdigit(), "Invalid score string")
    a, n, m, k, b, t, c, j = map(int, token)
    require(n + k == 5 and a <= n and m <= k and b <= t <= n and 0 <= a-b <= n-t,
            "Inconsistent preference counts")
    require(1 <= c <= 5 and j == int(a == n and not m and c == 5), "Bad Joint")
    return dict(zip(FIELDS, map(int, token), strict=True))


def code(r):
    if r["joint"]:
        return "p"
    return "w" if r["nonbold"] == r["nonbold_slots"] and not r["MR"] and r["complete"] == 5 else "f"


def from_receipts(root):
    from recover import verify, runner, ids
    from drafts import partitions, verify_draft, DRAFTS, actor_reader
    from control import pairs, CONTROL
    from extract import layout
    run, review = runner(root)
    sys.addaudithook(review.guard)
    rows, roster, _ = verify(run, review, root)
    layers, assigned, attempts = partitions(run, review, root, rows, roster)
    order = layout(roster, rows)
    direct, edited = {}, {CONTROL: set(), DRAFTS: set()}
    for selected, full in pairs(run, review, rows, roster, layers, assigned):
        i, _, k = selected["job"]
        group = [full["scores"], selected["scores"], full["scores"], selected["scores"]]
        mask = 0
        for info, folder, slot in [(selected, DRAFTS, 1), (full, CONTROL, 2)]:
            before, after = info["draft"], info["delivery"]
            if before == after:
                continue
            a, b = (before, after) if slot == 1 else (after, before)
            item = (info["job"], a, b, info["scores"])
            group[slot] = verify_draft(run, review, root / folder, rows, info["key"], item)
            edited[folder].add(info["key"])
            mask += slot
        require((i, k) not in direct, "Repeated draw")
        # Compare exactly the same labeled attributes in both raw drafts.
        def fields(record, directory):
            return run.read(directory / "scores" / (record["key"] + ".json"))["fields"]
        fs = fields(full, assigned[full["key"]])
        ss = fields(selected, root / DRAFTS if mask & 1 else assigned[selected["key"]])
        flags = ""
        for index, (applies, attr) in enumerate(zip(rows[i]["preference_label"],
                                                    rows[i]["preference_attribute"], strict=True)):
            key = "BenchAttr" + str(index)
            require(bool(applies) == fs[key]["applicable"] == ss[key]["applicable"], "Label")
            if applies:
                flags += ("B" if "bold text" in attr.lower() else "O")
                flags += str(int(fs[key]["follow"])) + str(int(ss[key]["follow"]))
        direct[i,k] = str(mask) + "".join(encode(c) for c in group) + "." + flags
    require(len(direct) == 468, "Direct panel")
    for folder, keys in edited.items():
        require(ids(root / folder / "scores") == keys and
                run.read(root / folder / "protocol.json")["roster"] == sorted(keys),
                "Mismatched grading")
    readers = {d:actor_reader(run,review,d) for d in layers}
    def entry(i, k):
        if (i,k) in direct:
            return direct[i,k]
        job = (i, "QAMC", k)
        r = readers[assigned[run.job_id(job)]]
        scores, actor, letter = r.trial(job, rows, roster)
        require(roster[i]["route"] == "gate" and actor[-1] == letter, "Model path")
        return encode(scores)
    return [[" ".join(entry(i, k) for i in group) for group in order] for k in range(3)]


def rates(rows):
    counts = Counter()
    for row in rows:
        counts.update(row)
    a = 100 * counts["AAR"] / counts["applicable"]
    m = 100 * counts["MR"] / counts["inapplicable"]
    return [a, m, a-m, counts["complete"]/len(rows), 100*counts["joint"]/len(rows)]


def summarize(grid, benchmark):
    for label in ("draft", "delivered"):
        validate(benchmark[label])
    require(len(grid) == 3 and all(len(block) == 39 for block in grid), "Rounds")
    edits = Counter()
    pairs = {"B": Counter(), "O": Counter(), "all": Counter()}
    by_request = {a: [0]*39 for a in pairs}
    weighted = {a: [0]*39 for a in pairs}
    records = []
    for k, block in enumerate(grid):
        for q, line in enumerate(block):
            prior = benchmark["draft"]["rounds"][k][q].split()[:10]
            later = benchmark["delivered"]["rounds"][k][q].split()[:10]
            for p, (token, before, after) in enumerate(zip(line.split(), prior, later, strict=True)):
                if p < 4:
                    token, flags = token.split(".")
                    require(len(token) == 33 and token[0] in "0123", "Direct cells")
                    cells = [decode(token[b:b+8]) for b in (1,9,17,25)]
                    require(len(flags) == cells[0]["applicable"] * 3, "Missing paired attribute")
                    sums = Counter()
                    for j in range(0, len(flags), 3):
                        kind, a, b = flags[j:j+3]
                        require(kind in ("B","O") and set(a+b) <= set("01"), "Bad attribute")
                        for part in (kind, "all"):
                            pairs[part][a+b] += 1
                            by_request[part][q] += int(b)-int(a)
                            weighted[part][q] += 1
                        sums["O"] += int(kind == "O")
                        for index, value in enumerate((a, b)):
                            sums[index] += int(value)
                            if kind == "O":
                                sums[index, "O"] += int(value)
                    for z in (0,1):
                        require((sums["O"], sums[z], sums[z,"O"]) == (cells[z]["nonbold_slots"],
                                cells[z]["AAR"], cells[z]["nonbold"]), "Incorrect attribute binding")
                    require(code(cells[0]) == before[2] == after[2], "Full prompt")
                    for arm, flag in [(0,2),(1,1)]:
                        if int(token[0]) & flag:
                            edits[flag] += 1
                        else:
                            require(cells[arm] == cells[arm+2], "Unchanged draft regraded")
                else:
                    cells = [decode(token)]*4
                require(code(cells[1]) == before[0] and code(cells[3]) == after[0],
                        "Selected prompt")
                require(len({(c["applicable"], c["nonbold_slots"]) for c in cells}) == 1,
                        "Mismatched labels")
                records.append((k,q,p,cells))
    require(edits == {1:40,2:77} and len(records)==1170, "Missing assignments")
    output = {}
    for group, n in (("direct",4),("all",10)):
        group_rows = [row for row in records if row[2] < n]
        rows = {}
        for col, name in enumerate(CELLS):
            cohort = [r[col] for _, _, _, r in group_rows]
            passes = [sum(r[col]["joint"] for k, _, _, r in group_rows if k==round_id)
                      for round_id in range(3)]
            by_round = [rates([r[col] for k, _, _, r in group_rows if k == round_id])
                        for round_id in range(3)]
            scores = rates(cohort)
            require(all(abs(sum(v)/3-a) < 1e-7 for v,a in zip(zip(*by_round),scores)),
                    "Different round weights")
            rows[name] = dict(graded=len(cohort), passes=passes, joint=sum(passes),
                              metrics=[f"{x:.2f}" for x in scores])
        contrasts = {}
        for name, factors in (("selection_draft",(-1,1,0,0)), ("selection_delivery",(0,0,-1,1)),
                              ("render_full",(-1,0,1,0)), ("render_selected",(0,-1,0,1)),
                              ("interaction",(1,-1,-1,1))):
            totals = [0]*39
            for _, q, _, cells in group_rows:
                totals[q] += sum(c["joint"] * f for c,f in zip(cells, factors))
            size = len(group_rows)
            contrasts[name] = dict(net=sum(totals), pp=round(100*sum(totals)/size,4),
                                   cluster95=percentile_envelope(totals,totals,size))
        output[group] = dict(rows=rows, contrasts=contrasts)
    full = output["all"]["rows"]["selected_delivery"]
    delivery = benchmark["settlement"]["three_rounds"]["means"]["QAMC"]
    require(full["metrics"] == [f"{delivery[x]:.2f}" for x in
            ("AAR","MR","Gap","Completeness","Joint")], "Delivery table mismatch")
    def failure(c):
        missing = c["AAR"] != c["applicable"]
        misuse = c["MR"] > 0
        incomplete = c["complete"] != 5
        return "".join(t for t, flag in zip("AMC", [missing,misuse,incomplete]) if flag) or "pass"
    matrix, gains = Counter(), Counter()
    totals = Counter()
    for _, _, p, cells in records:
        if p >= 4:
            continue
        full, selected = cells[:2]
        matrix[failure(full) + ">" + failure(selected)] += 1
        gains[p] += selected["joint"] - full["joint"]
        for metric, denom, scale in [("AAR","applicable",1), ("MR","inapplicable",-1),
                                     ("nonbold","nonbold_slots",1)]:
            v = scale*(selected[metric]-full[metric])
            for label, count in [("more",max(v,0)), ("less",max(-v,0)),
                                 ("n",full[denom]),("full",full[metric]),
                                 ("selected",selected[metric])]:
                totals[metric+"_"+label] += count
    wins = sum(n for event,n in matrix.items() if event.endswith(">pass") and event != "pass>pass")
    losses = sum(n for event,n in matrix.items() if event.startswith("pass>") and event != "pass>pass")
    require(wins-losses == output["direct"]["contrasts"]["selection_draft"]["net"], "Changes")
    output["direct"]["paired"] = dict(wins=wins, losses=losses, both=matrix["pass>pass"],
            neither=468-wins-losses-matrix["pass>pass"], matrix=dict(sorted(matrix.items())),
            by_profile=sorted(gains.values()), counts=dict(totals))
    from analyze import resamples
    for kind, partial in pairs.items():
        values, denom = by_request[kind], weighted[kind]
        samples = sorted(100 * sum(map(values.__getitem__, block)) /
                         sum(map(denom.__getitem__, block)) for block in resamples())
        output["direct"]["retained_"+kind] = dict(n=sum(denom), paired=dict(partial),
                margin=round(100*sum(values)/sum(denom),4),
                cluster95=[round(samples[249],4), round(samples[-250],4)])
    return output


def report():
    return summarize(json.loads((HERE/"factorial.json").read_bytes()),
                     json.loads((HERE/"results.json").read_bytes()))


if __name__ == "__main__":
    if len(sys.argv) == 1:
        print(json.dumps(report(), indent=2))
    elif len(sys.argv) == 3 and sys.argv[1] == "--replay":
        grid = from_receipts(Path(sys.argv[2]).resolve())
        summarize(grid, json.loads((HERE/"results.json").read_bytes()))
        print(json.dumps(grid, indent=2))
    else:
        raise SystemExit("factorial.py [--replay ROOT]")
