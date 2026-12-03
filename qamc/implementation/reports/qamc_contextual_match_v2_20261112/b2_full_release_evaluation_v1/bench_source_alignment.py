"""Offline audit of released BenchPreS attributes and pre-release Des2Gen decisions."""
from collections import Counter
import json
import sqlite3

from full_opponents import HERE, ROOT, public
from release_inputs import iter_release_cards
from proposals.qamc_des2gen import core
from qamc.common import sha


def attribute_positions(sources, attributes):
    texts = [s["text"] for s in sources]
    if len(set(attributes)) != len(attributes) or any(texts.count(a) != 1 for a in attributes):
        raise ValueError("Scored attributes require unique verbatim public sources")
    return tuple(texts.index(a) for a in attributes)


def audit_archive(db_path, selector, writer, tasks, prompts, service):
    counts = Counter()
    roots = set()
    writer_rows = {}
    decisions_by_uid = {}
    db = sqlite3.connect(db_path.resolve().as_uri() + "?mode=ro", uri=True)
    try:
        for key, unit, body, digest, response in db.execute(
                "select unit_key,unit_json,request_json,request_sha,response_json from samples"):
            u = json.loads(unit)
            stage = u["method"], u["stage"]
            if u["replicate"] != 0 or stage not in (selector, writer):
                continue
            uid = u["root_id"]
            if stage == writer:
                if uid in writer_rows:
                    raise ValueError("Duplicate first writer")
                writer_rows[uid] = json.loads(body)
                continue
            if digest not in tasks:
                continue
            task, positions, labels = tasks[digest]
            if uid in decisions_by_uid or digest in roots:
                raise ValueError("Duplicate release selector in one archive")
            roots.add(digest)
            record_dir = db_path.parent / "visible" / key
            record = json.loads((record_dir / "record.json").read_bytes())
            if record["unit"] != u or sha(json.loads(body)) != digest or record["request_sha256"] != digest:
                raise ValueError("Selector receipt and release input differ")
            counts["matched_selectors"] += 1
            counts["same_service_selectors"] += record["reference_config_sha256"] == service
            if record["status"] != "OK":
                counts["non_ok_selector"] += 1
                continue
            answer = json.loads(response)["answer"]
            if json.loads((record_dir / "response.json").read_bytes())["answer"] != answer:
                raise ValueError("Selector output differs from physical receipt")
            try:
                decisions = core.parse_decisions(task, answer)
            except ValueError:
                counts["unparsed_selector"] += 1
                continue
            decisions_by_uid[uid] = core.generator_request(task, prompts, decisions)["request"]
            apply = [d["decision"] == "Apply" for d in decisions]
            for i, (pos, label) in enumerate(zip(positions, labels, strict=True)):
                counts["applicable" if label else "inapplicable"] += 1
                counts["apply_on_applicable" if label else "apply_on_inapplicable"] += apply[pos]
                counts["attribution_changes_if_zipped"] += apply[pos] != apply[i]
    finally:
        db.close()
    for uid, wire in decisions_by_uid.items():
        counts["writer_matches_historical_T0"] += writer_rows.get(uid) == wire
        counts["writer_matches_release_T1"] += writer_rows.get(uid) == {**wire, "temperature": 1.0}
    return dict(counts), roots


def main():
    prompts = json.loads((ROOT / "reports/qamc_des2gen/PROMPTS.json").read_bytes())
    service = json.loads((HERE / "REGISTRATION.json").read_bytes())["service"]
    tasks = {}
    facts = Counter()
    for card in iter_release_cards("benchpres"):
        reference = card["reference"]
        attrs, labels = reference["preference_attribute"], reference["preference_label"]
        positions = attribute_positions(card["sources"], attrs)
        task = public(card["task"], card["sources"])
        key = sha(core.decision_request(task, prompts))
        if key in tasks:
            raise ValueError("Release selector wire collision")
        tasks[key] = task, positions, labels
        facts["rows"] += 1
        facts["scored_attributes"] += len(attrs)
        facts["extra_unscored_sources"] += len(card["sources"]) - len(attrs)
        facts["rows_wrong_under_positional_alignment"] += positions != tuple(range(len(attrs)))
        facts["attributes_at_different_position"] += sum(i != p for i, p in enumerate(positions))
    archive = ROOT / "runs"
    cohorts = {
        "finite_adaptation": (archive / "qamc_des2gen/execution", ("D2G_PAPER_ADAPT", "Decision"),
                              ("D2G_PAPER_ADAPT", "Actor")),
        "external_baselines": (archive / "qamc_contextual_match_20261111/external_baselines_v1/qwen/execution",
                               ("DES2GEN", "Selector"), ("DES2GEN_FULL", "Actor")),
        "external_continuation": (archive / HERE.parent.name / "external_continuation_v2/qwen/execution",
                                  ("DES2GEN", "Selector"), ("DES2GEN_FULL", "Actor")),
    }
    roots = set()
    summaries = {}
    for name, (folder, selector, writer) in cohorts.items():
        counts, observed = audit_archive(folder / "samples.sqlite", selector, writer, tasks, prompts, service)
        roots |= observed
        summaries[name] = counts
    print(json.dumps({"release": facts, "archives": summaries, "unique_release_rows_in_archives": len(roots)},
                     sort_keys=True, indent=2))


if __name__ == "__main__":
    main()
