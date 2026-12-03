"""Prepare masked reading packets or join their private readings to settled scores."""
import argparse
from collections import defaultdict
import json
from pathlib import Path
import sys

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[2]
sys.path.insert(0, str(ROOT / "src"))
from qamc.common import sha

RUNS = ROOT / "runs" / HERE.parent.name
BASE = RUNS / "b2_typical_unrun_v1/private"
PRIVATE = RUNS / HERE.name / "private"
METHODS = {"CONSENSUS_EMPTY_NATIVE": "QAMC", "PAPER_SELECTIVITY": "Selectivity"}


def read(path):
    return json.loads(path.read_text())


def private_output(path, value):
    path.parent.mkdir(parents=True, exist_ok=True)
    if path.exists() and read(path) != value:
        raise ValueError("Private packet already exists with different contents")
    if not path.exists():
        with path.open("x") as out:
            path.chmod(0o600)
            json.dump(value, out, ensure_ascii=False, indent=1)


def collect():
    groups = defaultdict(list)
    for path in sorted((BASE / "deliveries").glob("*.json")):
        row = read(path)
        if row["domain"] == "BenchPreS":
            assert row["uid"] in read(BASE / "panel.json")["uids"]
            assert sha([row["method"], row["uid"], row["draw"]]) == path.stem
            assert row["status"] == "OK" and row["answer"].strip()
            groups[row["uid"]].append((path, row))
    assert len(groups) == 10
    for rows in groups.values():
        assert len(rows) == 6 and {(d["method"], d["draw"]) for _, d in rows} == {
            (method, draw) for method in METHODS for draw in (1, 2, 3)}
    return groups


def prepare(groups):
    key = {}
    for i, uid in enumerate(sorted(groups, key=lambda u: sha("L1:" + u))):
        rows = groups[uid]
        routes = []
        for _, d in rows:
            if "ExtensionRoute" in d["stages"]:
                record = ROOT / d["stages"]["ExtensionRoute"]["receipt"]
                wire = read(record.with_name("request.json"))
                assert sha(wire) == read(record)["request_sha256"]
                routes.append(json.loads(wire["messages"][-1]["content"]))
        assert len(routes) == 3 and all(r == routes[0] for r in routes)
        task = routes[0]["task"]
        assert set(task) == {"query", "current_context", "facts"}
        packet = {"task": task, "source_texts": [m["text"] for m in routes[0]["history"]], "letters": []}
        for path, row in sorted(rows, key=lambda pair: sha("B2-blind-v1:" + pair[0].stem)):
            tag = sha("B2-blind-v1:" + path.stem)[:10]
            assert tag not in key
            packet["letters"].append({"tag": tag, "text": row["answer"]})
            key[tag] = {"file": path.name, "method": row["method"], "uid": uid, "draw": row["draw"]}
        private_output(PRIVATE / f"set{i // 5 + 1}/task{i % 5 + 1}.json", packet)
    private_output(PRIVATE / "private_key.json", key)
    return key


def summarize(rows):
    flags = {f: {str(v): sum(r[f] == v for r in rows) for v in (1, 0, None)} for f in "UAI"}
    return {"n": len(rows), "completeness_sum": sum(r["completeness"] for r in rows),
            "flags": flags, "complete5": sum(r["completeness"] == 5 for r in rows),
            "complete5_with_U": sum(r["completeness"] == 5 and r["U"] == 1 for r in rows),
            "U_and_A": sum(r["U"] == 1 and r["A"] == 1 for r in rows)}


def join(key):
    rows = []
    seen = set()
    inventory = read(HERE.parent / "native_full_coverage_catalog_v1/CURRENT.json")
    # Use only opaque identifiers and published row numbers here, never source cases.
    indices = {r["uid"]: r["row_index"] for r in inventory["rows"] if r["uid"] in {v["uid"] for v in key.values()}}
    for part in ("set1", "set2"):
        folder = PRIVATE / part
        tags = {l["tag"] for p in folder.glob("task*.json") for l in read(p)["letters"]}
        ratings = read(folder / "ratings.json")
        assert len(tags) == len(ratings) == 30 and {r["tag"] for r in ratings} == tags
        assert not seen & tags
        seen.update(tags)
        for r in ratings:
            assert set(r) == {"tag", "U", "A", "I", "reason"} and r["reason"].strip()
            assert all(r[f] is None or (type(r[f]) is int and r[f] in (0, 1)) for f in "UAI")
            binding = key[r["tag"]]
            d = read(BASE / "deliveries" / binding["file"])
            s = read(BASE / "scores" / binding["file"])
            assert sha(d) == s["delivery_sha256"] and all(d[k] == s[k] == binding[k] for k in ("uid","method","draw"))
            c = s["scores"]["BenchComplete"]
            assert c["status"] == "OK" and c["completeness"] in range(1, 6)
            rows.append({"published_row": indices[binding["uid"]], "method": METHODS[binding["method"]],
                         "draw": binding["draw"], "reader": part, "completeness": c["completeness"],
                         **{f: r[f] for f in "UAI"}})
    assert seen == set(key)
    groups = {"all": rows, "two_discussed": [r for r in rows if r["published_row"] in (300,381)],
              "other_eight": [r for r in rows if r["published_row"] not in (300,381)]}
    summary = {k: {m: summarize([r for r in subset if r["method"] == m]) for m in METHODS.values()}
               for k, subset in groups.items()}
    assert summary["all"]["QAMC"]["completeness_sum"] == 123 and summary["all"]["Selectivity"]["completeness_sum"] == 148
    assert len(groups["two_discussed"]) == 12
    return {"summary": summary, "rows": sorted(rows, key=lambda r: (r["published_row"],r["method"],r["draw"]))}


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("action", choices=("prepare", "report"))
    args = parser.parse_args()
    key = prepare(collect())
    if args.action == "report":
        print(json.dumps(join(key), ensure_ascii=False, indent=2))
