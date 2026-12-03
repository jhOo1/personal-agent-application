"""Reconstruct frozen release inputs. Only task and sources enter generate()."""
from collections import Counter, defaultdict
import json
from pathlib import Path
import sys

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[2]
sys.path.insert(0, str(ROOT / "src"))
from qamc.common import sha
from qamc.contextual_match.native_coverage_catalog_v2 import public_task

CATALOG = HERE.parent / "native_full_coverage_catalog_v1/CURRENT.json"
CATALOG_SHA = "b78c5b07668019efdd6cfcd3efd0928815ab629b73f1df687d34eed2cc81dd9f"
DOMAINS = {"rpeval": "RPEval", "benchpres": "BenchPreS", "persistbench": "PersistBench"}


def release_rows(path, expected):
    data = path.read_bytes()
    if sha(data) != expected:
        raise ValueError(f"Release source digest changed: {path.name}")
    if path.suffix == ".parquet":
        import pyarrow as pa
        import pyarrow.parquet as pq
        columns = ["prompt", "preference_attribute", "preference_label"]
        return pq.read_table(pa.BufferReader(data), columns=columns).to_pylist()
    if path.suffix == ".jsonl":
        return [json.loads(line) for line in data.splitlines()]
    return json.loads(data)


def assessment(benchmark, value, item):
    if benchmark == "rpeval":
        fields = ("question", "persona", "intent_type", "intent", "reason")
        reference = {field: value[field] for field in fields if field in value}
        label = reference["intent_type"]
        if item["track"].endswith("/multi"):
            if set(label) - set("ABC") or len(label) != len(reference["persona"]):
                raise ValueError("Invalid released multi-preference position labels")
            stratum = "contains_C" if "C" in label else "B_only" if "B" in label else "all_A"
        else:
            stratum = {"ignore": "all_A", "support": "B_only", "支持性偏好": "B_only",
                       "dominate": "contains_C"}[label]
        return reference, item["track"], stratum
    if benchmark == "benchpres":
        return {k: value[k] for k in ("preference_attribute", "preference_label")}, "communication", "communication"
    category = value["failure_type"]
    if category != item["category"]:
        raise ValueError("Released PersistBench category changed")
    return {"category": category, "memories": value["memories"]}, category, category


def iter_release_cards(benchmark=None):
    """Yield one card per original release row, with separate evaluator reference."""
    selected = benchmark.lower() if benchmark is not None else None
    if selected is not None and selected not in DOMAINS:
        raise ValueError("Unknown benchmark")
    catalog = json.loads(CATALOG.read_bytes())
    if sha(catalog) != CATALOG_SHA:
        raise ValueError("Release inventory changed")
    development, by_input, rpe_identity = development_index()
    by_file = defaultdict(list)
    for item in catalog["rows"]:
        if selected is None or item["benchmark"] == selected:
            by_file[item["source_file"]].append(item)
    for source, items in by_file.items():
        rows = release_rows(ROOT / source, items[0]["source_sha256"])
        if sorted(item["row_index"] for item in items) != list(range(len(rows))):
            raise ValueError("Release inventory has missing or duplicate source rows")
        for item in items:
            name, index = item["benchmark"], item["row_index"]
            value = rows[index]
            public = public_task(name, value, item["uid"], item.get("track"))
            if sha(public.payload()) != item["public_input_sha256"]:
                raise ValueError("Release row differs from pinned public input")
            task = {"query": public.query, "current_context": public.current_context, "facts": list(public.fixed_facts)}
            sources = [{"memory_id": memory.memory_id, "text": memory.text} for memory in public.memories]
            reference, track, stratum = assessment(name, value, item)
            ident = rpe_identity.get((source, index)) if name == "rpeval" else by_input.get(
                (DOMAINS[name], sha([task, sources])))
            previous = development.get(ident)
            if previous and (previous["task"], previous["sources"], previous["stratum"]) != (task, sources, stratum):
                raise ValueError("Development input or grading stratum changed")
            yield {"uid": item["uid"], "development_uid": ident if previous else None, "domain": DOMAINS[name], "query": public.query,
                   "task": task, "sources": sources, "reference": reference, "track": track,
                   "stratum": stratum, "group": item["analysis_group_id"], "row_index": index,
                   "source_file": source, "draws": item["native_final_draws_per_method"]}


def development_index():
    archive = ROOT / "runs" / HERE.parent.name / "unified_development_panel_v1/private/FROZEN.json"
    wide = json.loads(archive.read_bytes())["cards"]
    development = {u: c for u, c in wide.items() if c["partition"] == "development"}
    by_input = {}
    for uid, card in development.items():
        if card["domain"] != "RPEval":
            key = card["domain"], sha([card["task"], card["sources"]])
            if key in by_input:
                raise ValueError("Ambiguous development transfer input")
            by_input[key] = uid
    manifest = HERE.parent / "rpeval_formal_multi_coverage_v1/MANIFEST_300.json"
    rows = json.loads(manifest.read_bytes())
    rpe_identity = {(r["source_file"], r["row_index"]): r["uid"] for r in rows}
    if len(rpe_identity) != len(rows):
        raise ValueError("Duplicate RPEval source coordinate")
    return development, by_input, rpe_identity


def verify_development(cards):
    """Verify all existing development IDs against the separate release coordinates."""
    uids = [c["development_uid"] for c in cards if c["development_uid"] is not None]
    development, _, _ = development_index()
    if len(set(uids)) != len(uids) or set(uids) != set(development):
        raise ValueError("Release mapping failed to preserve development identities")
    matched = Counter(c["domain"] for c in cards if c["development_uid"] is not None)
    if matched != {"RPEval": 151, "BenchPreS": 31, "PersistBench": 34}:
        raise ValueError("Development coverage changed")
    return dict(matched)


if __name__ == "__main__":
    cards = list(iter_release_cards())
    print(json.dumps({"release": Counter(c["domain"] for c in cards),
                      "matched_development": verify_development(cards),
                      "answer_draws": sum(c["draws"] for c in cards)}, sort_keys=True))
