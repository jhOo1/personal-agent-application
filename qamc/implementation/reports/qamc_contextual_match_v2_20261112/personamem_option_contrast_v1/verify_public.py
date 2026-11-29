"""Reconcile the public readout without a gateway or access to raw case text."""
import json
from collections import Counter
from pathlib import Path
from paired import compare,report
from semantic_readout import ARMS, summarize

HERE=Path(__file__).resolve().parent


def read(name):
    return json.loads((HERE/name).read_text())


def main():
    result=read("RESULTS.json")
    rows=result["rows"]
    origins=read("PROTOCOL_CHECK.json")
    assert len(rows)==len({r["uid"] for r in rows})==origins["allocated"]==16
    assert {r["uid"] for r in rows}=={r["uid"] for r in origins["rows"]}
    assert all(r["records"]==24 and all(len(s)==len(set(s))==4 and all(0<=i<24 for i in s) for s in r["subset"].values()) for r in rows)
    assert sum(result["status"].values())==result["actual"] and result["unknown_usage"]<=result["actual"]
    for arm,counts in result["scores"].items():
        votes=[r["options"][arm] for r in rows]
        assert counts==dict(correct=sum(v["correct"] is True for v in votes),valid=sum(v["correct"] is not None for v in votes),
                            parsed=sum(v["letter"] is not None for v in votes))
    pairs=report(rows)
    assert pairs==read("PAIRED.json")
    for pair in pairs["pairs"].values():
        assert sum(pair["tasks"].values())==len(rows) and sum(pair["roots"].values())==pairs["root_count"]
    if (HERE/"SEMANTIC_RESULTS.json").is_file():
        sem=read("SEMANTIC_RESULTS.json")
        assert pairs["semantic_eligible"]
        assert len(sem["rows"])==16 and sum(sem["status"].values())==sem["calls"]==sum(sem["stages"].values())
        for r in sem["rows"]:
            for v in r["options"].values():
                if "ids" in v and v["ids"] is not None:
                    ids=v["ids"]
                    assert sorted(set(ids))==ids and len(ids)<=4 and all(0<=i<24 for i in ids)
        original = {row["uid"]: row for row in rows}
        assert {row["uid"] for row in sem["rows"]} == set(original)
        for row in sem["rows"]:
            primary = original[row["uid"]]
            assert all(row[key] == value for key, value in primary.items() if key != "options")
            assert all(row["options"][arm] == value for arm, value in primary["options"].items())
            choices_by_input = {}
            for arm in ARMS:
                result = row["options"][arm]
                if result["ids"] is None:
                    assert result["correct"] is None
                    continue
                key = tuple(result["ids"])
                choice = (result["status"], result["letter"], result["correct"])
                assert choices_by_input.setdefault(key, choice) == choice
        if (HERE / "SEMANTIC_BEHAVIOR.json").is_file():
            assert json.loads(json.dumps(summarize(sem["rows"]))) == read("SEMANTIC_BEHAVIOR.json")
        for k,v in sem["pairs"].items():
            a,b=k.split("/")
            assert v==compare(sem["rows"],a,b)
    print("Verified all 16 assignments, original 24-record bounds, native scores and persona-level pair counts.")


if __name__=="__main__":
    main()
