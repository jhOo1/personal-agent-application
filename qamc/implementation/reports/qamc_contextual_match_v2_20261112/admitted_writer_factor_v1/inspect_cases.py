"""Read saved development examples with the writer identity and scores concealed by default."""
import argparse
import hashlib
import json
from pathlib import Path
from runpy import run_path

HERE = Path(__file__).resolve().parent
RUNS = HERE.parents[2] / "runs" / HERE.parent.name
TRIAL = RUNS / HERE.name
WIDE = RUNS / "unified_development_panel_v1"
ARMS = ("ORIGINAL", "REPEAT", "COMPACT", "SCOPE", "COMBINED")
SCOPE_CASES = ("implicit/094", "multi/108", "explicit/147", "explicit/008", "explicit/014")


def read(path):
    return json.loads(path.read_text())


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("case", help="unique suffix of a registered case")
    parser.add_argument("--key", action="store_true", help="show the writer identities")
    parser.add_argument("--scores", action="store_true", help="after settlement, show both original grade frames by writer")
    parser.add_argument("--sources", action="store_true", help="show the actual routed source records")
    args = parser.parse_args()
    pin = read(TRIAL / "private/FROZEN.json")
    b_slots = dict(read(TRIAL / "private/BEHAVIOR_ELIGIBILITY.json")["review_slots"])
    eligible = set(b_slots) | {uid for uid in pin["jobs"] if uid.endswith(SCOPE_CASES)}
    found = [uid for uid in eligible if uid.endswith(args.case)]
    if len(found) != 1:
        parser.error("Provide a unique registered task suffix")
    uid, = found
    order = sorted(ARMS, key=lambda a: hashlib.sha256(f"masked-factor-v1/{uid}/{a}".encode()).digest())
    if args.key:
        for i, arm in enumerate(order, 1):
            print(i, arm)
        return
    packet = json.loads(pin["jobs"][uid]["REPEAT"]["messages"][1]["content"])
    print(uid, packet["task"]["query"])
    if args.sources:
        for source in packet["history"]:
            print(source)
    elif uid in b_slots:
        print("B witness:", next(s for s in packet["history"] if s["memory_id"] == b_slots[uid]))
    old = read(RUNS / "admitted_writer_budget_v1/private/SETTLED.json")["rows"]
    combined = next(row for row in old if row["uid"] == uid)
    archive_rows = {"COMBINED": combined}
    answers = {"COMBINED": combined["answer"]}
    for wave in read(WIDE / "private/FROZEN.json")["waves"]:
        if wave.startswith("development"):
            rows = read(WIDE / wave / "private/SETTLED.json")["rows"]
            for row in rows:
                if row["uid"] == uid and row["method"] == "G_SHORT":
                    archive_rows["ORIGINAL"] = row
                    answers["ORIGINAL"] = row.get("answer") or row["actor_status"]
    if args.scores:
        final = TRIAL / "private/SETTLED.json"
        if not final.exists():
            parser.error("Score display requires the fully settled run")
        archive_rows.update({row["method"]: row for row in read(final)["rows"] if row["uid"] == uid})
        scoring = run_path(str(HERE.parent / "rpe_rank_actor_cross_v1/summarize.py"))
        positions = read(WIDE / "private/FROZEN.json")["cards"][uid]["positions"]
        for arm in ARMS:
            row = archive_rows[arm]
            scored = {"positions": positions, "arms": {arm: {"scores": row.get("scores", {})}}}
            out = {}
            for track in scoring["TRACKS"]:
                raw = row.get("scores", {}).get(track)
                value = scoring["score"](scored, arm, track) if raw else None
                out[track] = value or (raw or {}).get("status", "UNSCORED")
            print(arm, row["actor_status"], json.dumps(out, ensure_ascii=False))
        return
    archived = read(TRIAL / "private/NONREPEAT_ARCHIVE.json")
    for u, arm, receipt in archived:
        if u == uid:
            answers[arm] = receipt.get("answer") or receipt["status"]
    for path in (TRIAL / "FactorWriter/visible").glob("*/record.json"):
        record = read(path)
        unit = record["unit"]
        if unit["root_id"] == uid:
            response = path.with_name("response.json")
            answers[unit["method"]] = read(response)["answer"] if record["status"] == "OK" else record["status"]
    for i, arm in enumerate(order, 1):
        print(f"\n[Draft {i}]\n{answers.get(arm, 'No receipt yet')}")


if __name__ == "__main__":
    main()
