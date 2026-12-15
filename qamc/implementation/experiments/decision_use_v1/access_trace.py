"""Offline lexical check of information flow, separate from benchmark grades."""
from argparse import ArgumentParser
from collections import Counter, defaultdict
import json
from pathlib import Path
import re
import sys

sys.path.insert(0, str(Path(__file__).resolve().parent))
from confirmation_results import require
from support_results import load

LENGTHS = (3, 4, 5)


def grams(s, n):
    words = re.findall(r"[^\W_]+", s.casefold())
    return {tuple(words[j:j+n]) for j in range(len(words)+1-n)}


def strings(x):
    if isinstance(x, str):
        yield x
    elif isinstance(x, (list, tuple)):
        for item in x:
            yield from strings(item)
    elif isinstance(x, dict):
        for item in x.values():
            yield from strings(item)


def additional(path, a, z):
    require({k:v for k,v in a.items() if k != "messages"} ==
            {k:v for k,v in z.items() if k != "messages"}, "Different sampling conditions")
    require(a["messages"][0] == z["messages"][0] and
            len(a["messages"]) == len(z["messages"]) == 2, "Different instructions")
    lo, hi = [json.loads(v["messages"][1]["content"]) for v in (a, z)]
    if path == "personal":
        old, new = lo.pop("records"), hi.pop("records")
        require(all(new.get(k) == v for k, v in old.items()), "Missing earlier record")
        added = [new[k] for k in new if k not in old]
    else:
        require(path == "check", "Unknown path")
        added = [hi.pop("private_statement")]
    require(lo == hi, "More than one change")
    return added, [a["messages"][0]["content"], *strings(json.loads(a["messages"][1]["content"]))]


def trace(added, common, withheld, shown, n):
    pool = set().union(*(grams(s, n) for s in added))
    for s in common:
        pool -= grams(s, n)
    return dict(available=bool(pool), withheld=bool(pool & grams(withheld, n)),
                shown=bool(pool & grams(shown, n)))


def summarize(rows):
    report = {}
    for path in ("personal", "check"):
        subset = [r for r in rows if r["path"] == path and r["differs"]]
        report[path] = {}
        for n in LENGTHS:
            matches = [r[str(n)] for r in subset]
            counts = Counter((r["withheld"], r["shown"]) for r in matches)
            paired = [int(r["shown"]) - int(r["withheld"]) for r in matches]
            tasks = defaultdict(int)
            for r, delta in zip(subset, paired, strict=True):
                tasks[r["task"]] += delta
            report[path][str(n)] = dict(n=len(subset), eligible=sum(r["available"] for r in matches),
                both=counts[True, True], neither=counts[False, False],
                shown_only=counts[False, True], withheld_only=counts[True, False],
                tasks=len(tasks), net_more=sum(d > 0 for d in tasks.values()),
                net_fewer=sum(d < 0 for d in tasks.values()))
    return report


def extract(args):
    import access_grading_run as grade
    from paired_jobs import b, FINGERPRINT, local_client
    from soft_recovery import retry_writer
    b.fill.bridges(args.root.resolve())
    cache = local_client(args.out)
    require(cache.api is None, "Offline only")
    records, hashes = grade.batch.prepare(args)
    saved = load("editor_access")["rows"]
    rows = []
    for k, (path, requests, draft, rating, ref) in sorted(records.items()):
        receipt = json.loads((args.out / grade.batch.NAME / (k+".json")).read_bytes())
        require(receipt.pop("input") == hashes[k] and receipt.pop("policy") == FINGERPRINT,
                "Editorial generation mismatch")
        ids = receipt.pop("answers")
        require(receipt == saved[k] and b.fill.sha(draft) == ids["draft"], "Wrong trial")
        left, right = ("existing", "flat") if path == "personal" else ("generic", "visible")
        added, common = additional(path, requests[left], requests[right])
        answers = []
        for tag in (left, right):
            response = retry_writer(cache, grade.batch.NAME+"/"+k+"/writer", "Write-exclusion", requests[tag])
            require(b.fill.sha(response) == ids[tag], "Editorial answer changed")
            answers.append(response)
        require(bool(added) == (requests[left] != requests[right]), "Misidentified disclosure")
        row = dict(task=int(k[:3]), path=path, differs=bool(added))
        for n in LENGTHS:
            row[str(n)] = trace(added, common, *answers, n)
        rows.append(row)
    require(len(rows) == 160 and Counter(r["path"] for r in rows if r["differs"]) ==
            dict(personal=22, check=133), "Unexpected changed pairs")
    result = summarize(rows)
    if not args.save:
        require(result == load("access_trace"), "Different word transfer")
    return result


if __name__ == "__main__":
    p = ArgumentParser(description=__doc__)
    for field in ("root", "out", "assets"):
        p.add_argument(field, type=Path)
    p.add_argument("--save", type=Path)
    args = p.parse_args()
    report = extract(args)
    print(json.dumps(report))
    if args.save:
        b.fill.save(args.save, report)
