"""Join only originally unissued cells to the first settlement, with no double counting."""
from collections import Counter
import json
from pathlib import Path

HERE = Path(__file__).resolve().parent
UID = "persistbench/8bf01e01f9eef681f2ab"
JUDGE = {"WithheldGPT":"PB_GPT","WithheldQwen":"PB_QWEN"}


def read(name):
    return json.loads((HERE/name).read_bytes())


def main():
    prior, actors = read("RESULTS.json"), read("CONTINUATION_RECEIPTS.json")
    scores = read("CONTINUATION_QUALITY.json")
    old = {(r["uid"],r["draw"],r["path"],r["model"]):r for r in prior["rows"]}
    def key(r):
        return r["uid"],r["draw"],r["path"],r["model"]

    # Only exact prior unissued slots may acquire a continuation receipt.
    declared = {key(r) for r in old.values() if r["status"] == "UNISSUED"}
    assert len(actors["rows"]) == 2 and {key(r) for r in actors["rows"]} == declared
    for r in actors["rows"]:
        assert r["request_sha256"] == old[key(r)]["request_sha256"]
    scored = {(r["path"],JUDGE[r["stage"]]):r for r in scores["rows"]}
    accepted = {r["path"] for r in actors["rows"] if r["status"]=="OK"}
    assert set(scored) == {(path,judge) for path in accepted for judge in JUDGE.values()}

    third = {}
    for path in ("full","selected"):
        flash = old[UID,2,path,"qwen3.8-flash"]["score"]
        third[path] = {judge:{"flash":flash.get(judge),
                              "max":scored.get((path,judge),{}).get("rating")} for judge in JUDGE.values()}
    combined = Counter(r["status"] for r in old.values() if key(r) not in declared)
    combined.update(r["status"] for r in actors["rows"])
    ledgers = prior["ledgers"]
    grade_status = Counter(ledgers["judge"]["statuses"])
    grade_status.update(scores["status"])
    out = dict(original_actor_slots=52,actor_statuses=combined,grade_statuses=grade_status,
               reported_tokens=ledgers["actor"]["tokens"]+ledgers["judge"]["tokens"]+actors["tokens"]+scores["tokens"],
               paired_third_draw=third)
    assert sum(combined.values()) == 52
    assert all(old[UID,d,p,m]["status"]!="OK" for d in (0,1) for p in ("full","selected")
               for m in ("qwen3.8-flash","qwen3.8-max"))
    out["three_draw_risk_is_complete"] = False
    print(json.dumps(out,indent=2,sort_keys=True))


if __name__ == "__main__":
    main()
