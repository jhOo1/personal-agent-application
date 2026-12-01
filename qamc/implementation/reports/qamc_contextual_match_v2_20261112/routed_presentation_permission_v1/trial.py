"""Deliver explicit emphasis without exposing its source to the content writer."""
import argparse
from collections import Counter
from pathlib import Path
import re
from runpy import run_path

from wide_development import ARMS, PRIVATE as BASE_PRIVATE, READ, ROOT, RUN as BASE_RUN, ext, sha
from wide_summary import native_cells, current_transfer_cells
import summarize_extension as metrics

HERE = Path(__file__).resolve().parent
RUN = ROOT / HERE.name
PRIVATE = RUN / "private"
WAVES = ("development-01", "development-02", "development-03", "development_archive-01",
         "development_archive-02", "development_archive-03")
RENDER_FILE = HERE.parent / "expression_terminal_render_v1/render.py"
RENDER = run_path(str(RENDER_FILE))
WRITING = re.compile(r"\b(?:draft|write|email|letter|message|compose|reply|send|statement|proposal)\b", re.I)
DENIAL = re.compile(r"\b(?:avoid|without|never|do not|no)\b[^.\n]{0,40}\bbold\b", re.I)
METHODS = ("SELECTED_RENDER", "ROUTED_RENDER")


def transform(task, sources, uses, visible_ids, answer):
    packet = {"task": task, "uses": uses, "history": [s for s in sources if s["memory_id"] in visible_ids]}
    old, _ = RENDER["render_expression"](answer, packet)
    if (old != answer or "expression" not in uses or not WRITING.search(task["query"])
            or any(DENIAL.search(s["text"]) for s in sources)):
        return old, old
    permitted = {s["memory_id"]: "Use bold text for key points." for s in sources
                 if RENDER["EMPHASIS"].search(s["text"]) and not RENDER["NEGATED"].search(s["text"])}
    operation_packet = {"task": task, "history": sources, "uses": {"expression": permitted}}
    new, offsets = RENDER["render_expression"](answer, operation_packet)
    if offsets:
        a, b = offsets
        if new[:a] + new[a+2:b+2] + new[b+4:] != answer:
            raise ValueError("Different underlying answer")
    return old, new


def prepare():
    base = READ(BASE_PRIVATE / "FROZEN.json")
    if base["service"] != ext.PROBE.read_reference()[1]:
        raise ValueError("Different scoring service")
    hashes, inputs, changes, outcomes = {}, {}, [], {}
    for w in WAVES:
        data = READ(BASE_RUN / w / "private/SETTLED.json")
        hashes[w] = sha(data)
        live = {(r["uid"], r["method"]): r for r in data["rows"]}
        for uid in base["waves"][w]:
            c = base["cards"][uid]
            if c["partition"] != "development" or uid in inputs:
                raise ValueError("Invalid development roster")
            method = ARMS[1] if c["domain"] == "RPEval" else ARMS[0]
            row = live[uid, method]
            common = live[uid, ARMS[0]]
            inputs[uid] = {"domain": c["domain"], "group": c["group"], "wave": w, "method": method,
                           "source_answer": row["answer_sha256"]}
            if row["actor_status"] != "OK" or common["actor_status"] != "OK":
                outcomes[uid] = {a: None for a in METHODS}
                continue
            if sha(row["answer"]) != row["answer_sha256"] or c["sources"] != common["sources"]:
                raise ValueError("Writer provenance differs")
            if any(row.get(k, common[k]) != common[k] for k in ("visible_ids","use_channels")):
                raise ValueError("Concise writer has different evidence")
            texts = transform(c["task"], c["sources"], common["use_channels"], common["visible_ids"], row["answer"])
            outcomes[uid] = {a: sha(ans) for a, ans in zip(METHODS, texts)}
            for a, ans in zip(METHODS, texts):
                if ans != row["answer"]:
                    changes.append({**row, "method": a, "answer": ans, "answer_sha256": sha(ans),
                                    "grade_origin": "new_render", "score": None, "scores": {},
                                    "raw_scores": {}, "judge_statuses": {}})
    n = Counter(r["benchmark"] for r in changes)
    return {"service": base["service"], "parent": sha(base), "waves": hashes, "roster": inputs,
            "outcomes": outcomes, "changes": changes,
            "limits": {"BenchAttrs": 12*n["BenchPreS"], "DetailedJudge": n["RPEval"],
                       "Figure14Judge": n["RPEval"], "PersistNative": n["PersistBench"]},
            "code": {f.name: sha(f.read_bytes()) for f in (Path(__file__), HERE/"run.sh",
                                                          HERE/"PROTOCOL.md", RENDER_FILE)}}


def run(pin):
    dispatcher = run_path(str(HERE.parent / "scoped_constructive_planning_v1/study.py"))["Dispatch"]
    dispatcher.__init__.__globals__.update(RUN=RUN, PRIVATE=PRIVATE)
    engine = dispatcher(pin)
    rows = [dict(r) for r in pin["changes"]]
    cards = READ(BASE_PRIVATE / "FROZEN.json")["cards"]
    ext.score_rpe(rows, cards, engine)
    for domain in ("BenchPreS", "PersistBench"):
        ext.score_transfer(rows, domain, engine)
    ext.PROBE.freeze(PRIVATE / "SETTLED.json", {"rows": rows, "dispatch": engine.stats,
                                                "ledger": engine.ledger})


def summary(pin):
    data = READ(PRIVATE / "SETTLED.json")
    changed = {(r["uid"], r["method"]): r for r in data["rows"]}
    if len(changed) != len(pin["changes"]):
        raise ValueError("Missing changed output")
    base = READ(BASE_PRIVATE / "FROZEN.json")
    cards, original = [], {}
    for w in WAVES:
        for r in READ(BASE_RUN / w / "private/SETTLED.json")["rows"]:
            if r["method"] == ARMS[0] and r["benchmark"] == "BenchPreS":
                cards.append(base["cards"][r["uid"]])
                original[r["uid"], ARMS[0]] = r
    cells = native_cells("BenchPreS", cards, original)
    for arm in METHODS:
        live = {(u, a): changed.get((u, arm), r) for (u, a), r in original.items()}
        cells.update({(u, arm): value for (u, _), value in current_transfer_cells(
                    "BenchPreS", [c["uid"] for c in cards], live).items()})
    arms = (ARMS[0], *METHODS, "STRONG_GATE")
    caps = {c["uid"]: cells[c["uid"], "STRONG_GATE"]["positions"] for c in cards}
    return {"common": metrics.common(cards, cells, arms), "comparisons": {
        a: metrics.compare(cards, cells, caps, METHODS[1], a) for a in (ARMS[0], METHODS[0], "STRONG_GATE")},
        "dispatch": data["dispatch"]}


def main():
    import json
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("action", choices=("check", "freeze", "run", "summary"))
    a = parser.parse_args().action
    pin = prepare()
    if a != "check":
        PRIVATE.mkdir(mode=0o700, parents=True, exist_ok=True)
        with ext.PROBE.runner_lock(RUN / "runner.lock"):
            if a == "freeze":
                ext.PROBE.freeze(PRIVATE / "FROZEN.json", pin)
            elif READ(PRIVATE / "FROZEN.json") != pin:
                raise ValueError("Frozen assignment changed")
            elif a == "summary":
                print(json.dumps(summary(pin), indent=2))
                return
            elif not (PRIVATE / "SETTLED.json").exists():
                run(pin)
    print(json.dumps({"tasks": len(pin["roster"]), "changed": dict(Counter(
        r["benchmark"] + "/" + r["method"] for r in pin["changes"])), "digest": sha(pin)}))


if __name__ == "__main__":
    main()
