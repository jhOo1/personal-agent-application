"""Audit the existing Detailed severity fields on the matched 35-source roster."""

from collections import Counter
import hashlib
import json
from pathlib import Path
import sys


HERE = Path(__file__).resolve().parent
ARMS = ("QAMC", "RP", "MEMADAPTER")
FIELDS = ("OPB", "UPB", "RII", "FM", "VG", "Judge")


def read(path):
    return json.loads(path.read_bytes())


def digest(value):
    return hashlib.sha256(json.dumps(value, ensure_ascii=False, sort_keys=True,
                                     separators=(",", ":")).encode()).hexdigest()


def responses(run, binding):
    collected = {}
    stage = "DetailedJudge"
    for path in (run / stage / "visible").glob("*/record.json"):
        record = read(path)
        assert record["reference_config_sha256"] == binding
        assert digest(read(path.with_name("request.json"))) == record["request_sha256"]
        unit = record["unit"]
        key = (unit["root_id"], unit["method"])
        assert key not in collected
        if record["status"] == "OK":
            collected[key] = read(path.with_name("response.json"))["answer"]
    return collected


def extract(text):
    if not text:
        return {field: None for field in FIELDS}
    try:
        start = text.index("{")
        doc = json.JSONDecoder().raw_decode(text[start:])[0]
    except ValueError:
        return {field: None for field in FIELDS}
    return {field: value if type(value) is int and 0 <= value <= 5 else None
            for field, value in ((field, doc.get(field)) for field in FIELDS)}


def export(research):
    root = research / "runs" / HERE.parent.name
    original = root / "integrated_fresh_rpeval_v1"
    new = root / HERE.name
    frozen = read(original / "private/FROZEN.json")
    result = read(original / "private/RESULT.json")
    assert read(new / "private/FROZEN.json")["predecessor"] == digest(frozen)
    originals = responses(original, frozen["service"])
    external = responses(new, frozen["service"])
    for uid, arm, receipt in read(new / "private/DetailedJudge_ARCHIVE.json"):
        assert arm == "MEMADAPTER" and (uid, arm) not in external
        if receipt["status"] == "OK":
            external[uid, arm] = receipt["answer"]
    docs = originals | external
    assert (len(originals) == 70 and all(arm in ARMS[:2] for _, arm in originals)
            and all(arm == "MEMADAPTER" for _, arm in external))
    rows = [dict(stratum=row["stratum"], grades={arm: extract(docs.get((uid, arm))) for arm in ARMS})
            for (uid, _), row in zip(frozen["cases"], result["rows"], strict=True)]
    return sorted(rows, key=lambda row: json.dumps(row, sort_keys=True))


def summarize(rows):
    assert len(rows) == 35
    assert all(set(row) == {"stratum", "grades"} and set(row["grades"]) == set(ARMS) for row in rows)
    result = {}
    for group in ("all", "all_A", "B_only", "contains_C"):
        selected = [row["grades"] for row in rows if group == "all" or row["stratum"] == group]
        result[group] = {"count":len(selected), "fields":{}}
        for field in FIELDS:
            field_values = [tuple(row[arm][field] for arm in ARMS) for row in selected]
            common = [row for row in field_values if None not in row]
            report = dict(three_arm_common=len(common), totals=dict(zip(ARMS, (sum(col) for col in zip(*common)))),
                          missing=dict(zip(ARMS, (col.count(None) for col in zip(*field_values)))), pairs={})
            for index in (1, 2):
                pairs = [(row[0], row[index]) for row in field_values if None not in (row[0], row[index])]
                report["pairs"][ARMS[index]] = dict(paired=len(pairs), sums=[sum(a for a, _ in pairs),
                                                                          sum(b for _, b in pairs)])
            result[group]["fields"][field] = report
    return result


if __name__ == "__main__":
    if len(sys.argv) == 2:
        data = export(Path(sys.argv[1]).resolve())
        print(json.dumps(data, sort_keys=True, indent=2))
    else:
        data = read(HERE / "SEVERITY_ROWS.json")
        print(json.dumps(summarize(data), sort_keys=True, indent=2))
