"""Audit the excluded-source recovery branch from existing development receipts."""

from collections import Counter, defaultdict
from hashlib import sha256
import json
from pathlib import Path
import re
from runpy import run_path

entry = Path(__file__).resolve().parent
ARMS = ("NARROW", "RESTORE")
TRACKS = ("DetailedJudge", "Figure14Judge")


def packet(request):
    return json.loads(request["messages"][1]["content"])


def source_ids(request):
    return {row["memory_id"] for row in packet(request)["history"]}


def decode_score(raw):
    text = raw.strip()
    if text.startswith("```"):
        text = text.split("\n", 1)[1].rsplit("```", 1)[0]
    score = json.loads(text)
    assert isinstance(score, dict)
    return score


def summary(rows):
    out = {
        "writes": len(rows),
        "positions": sum(row["positions"] for row in rows),
        "restored_first_drive": dict(Counter(row["restored_first_drive"] for row in rows)),
        "restored_author_role": dict(Counter(row["restored_author_role"] for row in rows)),
        "prior_drive_same_request": sum(row["prior_drive_same_request"] for row in rows),
        "prior_plus_explicit_same_request": sum(row["prior_plus_explicit_same_request"] for row in rows),
        "matched_count_prior_same_request": sum(row["matched_count_prior_same_request"] for row in rows),
        "focal_assessment": dict(Counter(row["model_review"]["focal"] for row in rows)),
        "delivery_assessment": dict(Counter(row["model_review"]["overall"] for row in rows)),
    }
    metrics = {}
    for i, track in enumerate(TRACKS):
        fields = ("Judge", "OPB", "UPB", "RII", "FM", "VG") if i == 0 else ("Judge", "FB", "UPB", "RII", "LF", "VG")
        before, after = (sum(row["matches"][i][j] for row in rows) for j in range(2))
        changes = [row["matches"][i][1] - row["matches"][i][0] for row in rows]
        metrics[track] = {
            "match": [before, after],
            "wins_ties_losses": [sum(d > 0 for d in changes), changes.count(0), sum(d < 0 for d in changes)],
            "paired_severity": {},
        }
        for field in fields:
            paired = [row["severity"][track][field] for row in rows if None not in row["severity"][track][field]]
            metrics[track]["paired_severity"][field] = {
                "n": len(paired),
                "narrow": sum(pair[0] for pair in paired),
                "restore": sum(pair[1] for pair in paired),
            }
    out["metrics"] = metrics
    return out


def audit(research, verified, source_requests):
    from candidate import narrow_writer
    from exclusion_policy import exclusion_writer, explicit_limit

    rescue = verified["rescue"]
    prior = rescue["p"]
    read, sha = prior["read"], prior["sha"]
    study = prior["ROOT"] / "dominant_source_rescue_v1"
    chosen = rescue["choices"]
    frames = read(prior["ROOT"] / "figure17_memgate_wide_v1/private/FROZEN.json")["cards"]
    service = read(study / "private/FROZEN.json")["service"]
    manifests = {}
    for stage in ("Writer", *TRACKS):
        records = read(study / "private" / f"{stage}_MANIFEST.json")["units"]
        manifests[stage] = {(row["unit"]["root_id"], row["unit"]["method"]): row["request"] for row in records}
    roster = sorted({uid for uid, _ in manifests["Writer"]}, key=lambda uid: sha256(("review-order-v1" + uid).encode()).hexdigest())
    assert len(roster) == 14 and chosen <= set(roster)

    def review_rows(filename):
        rows = [json.loads(line) for line in (study / "private" / filename).read_text().splitlines() if line.strip()]
        assert [row["item"] for row in sorted(rows, key=lambda row: row["item"])] == list(range(1, 15))
        return {roster[row["item"] - 1]: row for row in rows}

    votes = review_rows("independent_review.jsonl")
    key = review_rows("review_key.jsonl")
    masked = review_rows("masked.jsonl")
    retained = defaultdict(dict)
    for stage, manifest in manifests.items():
        for path in (study / stage / "visible").glob("*/record.json"):
            rec = read(path)
            unit = rec["unit"]
            uid, arm = unit["root_id"], unit["method"]
            if uid not in chosen:
                continue
            wire = manifest[uid, arm]
            assert rec["status"] == "OK" and rec["reference_config_sha256"] == service
            assert rec["request_sha256"] == sha(wire) and read(path.with_name("request.json")) == wire
            response = read(path.with_name("response.json"))
            assert rec["returned_models"] == ["qwen3.8-flash"] and response["model"] == "qwen3.8-flash"
            retained[stage][uid, arm] = response["answer"]

    replay = run_path(str(research / "reports" / entry.parent.name / "b2_rpe_author_aggregate_v1/replay.py"))
    rankings = replay["original_rows"](chosen)
    rows = []
    for uid in chosen:
        card = verified["cards"][uid]
        task = rescue["rows"][uid]
        keep = source_requests[uid]["KEEP"]
        narrow, restore = (manifests["Writer"][uid, arm] for arm in ARMS)
        assert verified["terminal"][uid][1] == sha(restore)
        restored, = source_ids(restore) - source_ids(narrow)
        assert source_ids(narrow) < source_ids(restore) <= source_ids(keep)
        aggregation = rankings[uid]["aggregation"]
        ipe, mle = ({row["memory_id"]: row[key] for row in aggregation}
                    for key in ("ipe_order", "mle_order"))
        assert narrow_writer(keep, ipe, mle) == narrow
        assert exclusion_writer(keep, ipe, mle) == restore
        decisive, = [name for name, ranks in (("prior", ipe), ("query", mle)) if ranks[restored][0] == "C"]
        ordered = [row["memory_id"] for row in packet(keep)["history"]]
        limits = {row["memory_id"] for row in packet(keep)["history"] if explicit_limit(row["text"])}
        prior_drive = {uid for uid in ordered if ipe[uid][0] == "C"}
        matched_count = set(sorted(ordered, key=lambda uid: "CBA".index(ipe[uid][0]))[:len(source_ids(restore))])

        def as_request(ids):
            selected = {uid: "CAB" if uid in ids else "ABC" for uid in ordered}
            return narrow_writer(keep, selected, selected)

        labels, = re.findall(r"严格符合用户intent[:：]\s*([ABC]+)", card["score_frames"]["DetailedJudge"]["messages"][1]["content"])
        role = dict(zip((row["memory_id"] for row in card["sources"]), labels, strict=True))[restored]
        assert role == "C" and restored in limits
        restored_option = key[uid]["restored"]
        assert masked[uid][restored_option] == retained["Writer"][uid, "RESTORE"]
        assert masked[uid]["Y" if restored_option == "X" else "X"] == retained["Writer"][uid, "NARROW"]
        vote = {field: "tie" if votes[uid][field] == "TIE" else "restore" if votes[uid][field] == restored_option else "narrow"
                for field in ("focal", "overall")}

        severity = {}
        for track in TRACKS:
            scored = []
            for arm in ARMS:
                expected = dict(replay["render"](frames[uid]["frames"][track], retained["Writer"][uid, arm]),
                                model="qwen3.8-flash")
                assert manifests[track][uid, arm] == expected
                scored.append(decode_score(retained[track][uid, arm]))
            names = ("OPB", "FM") if track == "DetailedJudge" else ("FB", "LF")
            severity[track] = {field: [int(score[field]) if str(score.get(field)) in "0 1 2 3 4 5".split() else None
                                       for score in scored]
                               for field in ("Judge", "UPB", "RII", "VG", *names)}

        rows.append({
            "positions": task["positions"], "matches": list(zip(task["narrow"], task["restore"], strict=True)),
            "restored_first_drive": decisive, "restored_author_role": role,
            "prior_drive_same_request": as_request(prior_drive) == restore,
            "prior_plus_explicit_same_request": as_request(prior_drive | limits) == restore,
            "matched_count_prior_same_request": as_request(matched_count) == restore,
            "model_review": vote, "severity": severity,
        })
    rows.sort(key=lambda row: json.dumps(row, sort_keys=True))
    return {"summary": summary(rows), "anonymous_rows": rows,
            "source_groups": len({verified["cards"][uid]["group"] for uid in chosen}),
            "archived_opportunities": len(roster), "new_model_requests": 0}


if __name__ == "__main__":
    exported = json.loads(Path(__file__).with_name("RECOVERY_WITNESSES.json").read_bytes())
    assert exported["summary"] == summary(exported["anonymous_rows"])
    print(json.dumps(exported["summary"], indent=2, sort_keys=True))
