"""Zero-call summaries for score, actual exposure and dispatch lineage."""
from collections import Counter, defaultdict
import json
from pathlib import Path
from runpy import run_path


HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[2]
RUN = ROOT / "runs" / HERE.parent.name / HERE.name
FORMAL = HERE.parent / "rpeval_formal_multi_coverage_v1"
COMPARE = run_path(str(HERE.parent / "rpe_rank_actor_cross_v1/summarize.py"))
TRACKS = COMPARE["TRACKS"]
read, score, pair = (COMPARE[k] for k in ("read", "score", "pair"))
PAIRS = (("ACTIVE", "STATIC"), ("ACTIVE", "NATIVE"), ("STATIC", "NATIVE"),
         ("ACTIVE", "FREE"), ("STATIC", "FREE"), ("ACTIVE", "MEMGATE"), ("ACTIVE", "FULL"))


def score_table(rows):
    out = {}
    for cohort in ("ALL", "A", "B", "C"):
        panel = [r for r in rows if cohort == "ALL" or cohort == r["stratum"]]
        out[cohort] = {}
        for a, b in PAIRS:
            matched = [r for r in panel if all(score(r, arm, t) is not None
                        for arm in (a, b) for t in TRACKS)]
            out[cohort][f"{a}_vs_{b}"] = {
                t: {"valid_for_track": pair(panel, t, a, b),
                    "valid_on_both_tracks": pair(matched, t, a, b)} for t in TRACKS}
    return out


def exposure_table(rows, audited, frozen):
    cases = {c["uid"]: c for c in read(FORMAL / "PLAN.json")["cases"]
             if c["independent_confirmation"] is False}
    effects = defaultdict(Counter)
    for row in rows:
        uid = row["uid"]
        keys = ("ALL", row["stratum"])
        data = audited[uid]
        gold = read(ROOT / cases[uid]["evaluation_path"])["intent_type"]
        if len(gold) != row["positions"]:
            raise ValueError("Reviewer label length changed")
        author = {f"M{i}": v for i, v in enumerate(gold)}
        original = frozen[uid]
        policy = {m["memory_id"]: label for m, label in zip(original["memory"], original["policy"])}
        if author.keys() != policy.keys():
            raise ValueError("Source identities do not align with preserved policy positions")
        st, ac = (row["arms"][k] for k in ("STATIC", "ACTIVE"))
        for bucket in keys:
            out = effects[bucket]
            out["assigned"] += 1
            out["shared_abstain"] += data.get("STATIC", {}).get("status") == "NO_READ"
            for arm, info in row["arms"].items():
                if info["ids"] is not None:
                    out[f"{arm}_compiled"] += 1
                    for ident in info["ids"]:
                        out[f"{arm}_selected_{author[ident]}"] += 1
                        out[f"{arm}_selected_author_{author[ident]}_policy_{policy[ident]}"] += 1
            if st["ids"] is None or ac["ids"] is None:
                continue
            old, new = set(st["ids"]), set(ac["ids"])
            a, b = (data.get(k, {}) for k in ("ACTIVE", "STATIC"))
            rewrite = a.get("choice", {}).get("action") == "rewrite"
            a2, b2 = a.get("return_id"), b.get("return_id")
            out.update(compatible=1, different_membership=old != new, different_wire=st["wire"] != ac["wire"],
                       rewritten=bool(rewrite), different_second_record=a2 != b2,
                       rewrite_with_different_record=rewrite and a2 != b2,
                       rewrite_with_different_exposure=rewrite and old != new,
                       first_retention_changed=a.get("choice", {}).get("keep_first") !=
                       b.get("choice", {}).get("keep_first"))
            if rewrite and a2 is not None and a2 != b2 and a2 in new - old:
                out[f"rewrite_new_second_author_{author[a2]}"] += 1
            for label in ("A", "B", "C"):
                out[f"added_{label}"] += sum(author[i] == label for i in new - old)
                out[f"lost_{label}"] += sum(author[i] == label for i in old - new)
    return effects


def accounting():
    result = {}
    for stage in sorted(RUN.iterdir()):
        rec = [read(f) for f in stage.glob("visible/*/record.json")]
        if rec:
            usage = [(v.get("usage") or {}).get("total_tokens") for v in rec]
            result[stage.name] = {"physical": len(rec), "status": Counter(v["status"] for v in rec),
                                  "reported_tokens": sum(x for x in usage if x is not None),
                                  "unknown_usage": usage.count(None),
                                  "retries": sum(v.get("automatic_retries", 0) for v in rec)}
    return result


def main():
    result = {"requests": accounting()}
    settled = RUN / "private" / "SETTLED.json"
    if settled.is_file():
        data = read(settled)
        rows = data["rows"]
        result["dispatch"] = data["dispatch"]
        histories = read(RUN / "private" / "EXPOSURE.json")["reads"]
        result["score"] = score_table(rows)
        result["exposure"] = exposure_table(rows, histories, read(RUN / "private" / "FROZEN.json")["cards"])
        result["status"] = {arm: Counter(r["arms"][arm]["actor"] for r in rows)
                            for arm in rows[0]["arms"]}
        result["history_provenance"] = Counter(r["bank"] for r in rows)
    print(json.dumps(result, ensure_ascii=False, sort_keys=True, indent=2))


if __name__ == "__main__":
    main()
