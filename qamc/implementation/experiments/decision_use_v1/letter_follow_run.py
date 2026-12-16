"""Regrade only the retained attributes of cached drafts. Offline unless --live."""
from argparse import ArgumentParser
from pathlib import Path
from unittest.mock import patch
import json
import sys
import threading

HERE = Path(__file__).resolve().parent
RECOVERY = HERE.parent / "benchpres_recovery_v1"
MODEL = "deepseek-flash"


def read(file):
    return json.loads(file.read_bytes())


def prepare(root, draw):
    sys.path.insert(0, str(RECOVERY))
    import drafts
    run, review = drafts.runner(root)
    sys.path.insert(0, str(HERE.parent / "bench_draft_bounds_v1"))
    from extract import actor_request, deletion_check
    rows, roster = run.dataset(root)
    source = root / "receipts"
    assert read(source / "registration.json") == review.registration(run, roster)
    reader = drafts.actor_reader(run, review, source)
    attrs = read(RECOVERY / "attributes.json")
    index = {r["i"]: r["task"] for r in read(HERE / "letter_panel.json")["rows"] if r["draw"] == draw}
    requests, pairs, changed, groups = {}, {}, 0, {}
    for i, meta in enumerate(roster):
        labels, compiled, *draws = attrs[i]
        assert compiled == int(meta["route"] == "compiled")
        if not compiled:
            continue
        full, _, original, _, draft = draws[draw-1].split()
        expected = (full, original if draft == "-" else draft)
        row = rows[i]
        assert labels == "".join(str(int(x)) for x in row["preference_label"])
        card = dict(domain="BenchPreS", query=run.public(row["prompt"])[0].query,
                    reference={k: row[k] for k in ("preference_attribute", "preference_label")})
        assert groups.setdefault(index[i], meta["question"]) == meta["question"]
        group = pairs.setdefault(index[i], [])
        arms, actors = [], []
        for method, grades in zip(("SELECTIVITY", "QAMC"), expected):
            job = (i, method, draw-1)
            key = run.job_id(job)
            scores, (slot, actor, raw), final = reader.trial(job, rows, roster)
            actors.append(actor_request(run, slot, actor))
            layer = source
            if raw != final:
                assert method == "QAMC" and draft != "-"
                changed += 1
                layer = root / drafts.DRAFTS
                drafts.verify_draft(run, review, layer, rows, key, (job, raw, final, scores))
            record = read(layer / "scores" / (key + ".json"))
            assert record.get("actor_sha256", record.get("answer_sha256")) == run.fill.sha(raw)
            frames = run.SCORER["grading_jobs"](card, raw)
            arm = []
            for j, applies in enumerate(labels):
                if applies != "1":
                    continue
                field = "BenchAttr" + str(j)
                qwen = int(grades[j])
                assert record["fields"][field] == dict(applicable=True, follow=bool(qwen))
                wire = dict(frames[field], max_tokens=8192)
                assert wire["model"] == run.fill.SOURCE and wire["temperature"] == 0
                args = {k: v for k, v in wire.items() if k not in ("stream", "stream_options")}
                args["model"] = run.fill.ACTIVE
                assert [field, "judge-attempt-0", run.fill.sha(["judge-attempt-0", args])] in record["trace"]
                label = run.fill.sha(wire)
                requests[label] = field, wire, card
                arm.append((label, qwen))
            arms.append(arm)
        assert deletion_check(actors[1], actors[0], row) == "v"
        group.extend(zip(*arms, strict=True))
    assert len(set(groups.values())) == len(pairs) == 39 and all(len(v) == 6 for v in pairs.values())
    assert len(requests) <= 468 and changed == [13, 12, 15][draw-1]
    print("Round", draw, "requests, paired attributes, pre-render differences, unique grades",
          len(pairs), sum(map(len, pairs.values())), changed, len(requests), flush=True)
    return run, requests, pairs


def main():
    if not __debug__:
        raise ValueError("Checks required")
    p = ArgumentParser(description=__doc__)
    p.add_argument("root", type=Path)
    p.add_argument("out", type=Path)
    mode = p.add_mutually_exclusive_group()
    mode.add_argument("--live", action="store_true")
    mode.add_argument("--replay", action="store_true")
    p.add_argument("--save", type=Path)
    args = p.parse_args()
    panels = [prepare(args.root.resolve(), draw) for draw in (1, 2, 3)]
    run = panels[0][0]
    # The historical reconstruction and the current queue have separate run modules.
    sys.modules.pop("run", None)
    sys.path.insert(0, str(HERE))
    import note_run as notes
    queue = notes.r.queue
    assert run.fill is queue.b.fill and MODEL in queue.JUDGES

    def score(client, label):
        stage, wire, card = requests[label]
        threading.current_thread().pace_label = stage
        slot = name + "/" + label
        raw = client.ask(slot, stage, wire)
        if args.replay:
            normalized = {k: v for k, v in wire.items() if k not in ("stream", "stream_options")}
            normalized["model"] = MODEL
            key = run.fill.sha([slot, normalized])
            for retry in range(4):
                receipt = read(client.cache / f"{key}-{retry}.json")
                assert receipt["stage"] == stage and receipt["original_wire"] == label
                if receipt["answer"]:
                    assert receipt["model"] == MODEL and receipt["answer"] == raw
                    break
            else:
                raise ValueError("No matching grade")
        result = run.SCORER["score_field"](card, stage, raw)
        assert result["applicable"]
        return dict(follow=int(result["follow"]))

    shared = None

    def dispatch(folder, *, rpm, per_key):
        nonlocal shared
        if shared is None:
            shared = notes.Shared(folder, rpm=18, per_key=15)
        return shared

    seen, grades, data = set(), {}, []
    for draw, (_, requests, pairs) in enumerate(panels, 1):
        name = f"letter-follow-draft-round{draw}-v1"
        todo = {k: v[0] for k, v in requests.items() if k not in seen}
        seen.update(todo)
        with patch.object(queue.b, "Dispatch", dispatch), patch.object(queue, "NAME", name), \
                patch.object(queue, "LOCK", run.fill.sha([name, MODEL])):
            grades.update(queue.stage(args, "grade", MODEL, todo, score))
        if args.replay:
            data.append([[[a, b, grades[x]["follow"], grades[y]["follow"]]
                          for (x, a), (y, b) in block] for block in pairs.values()])
    if args.replay and args.save:
        run.fill.save(args.save, data)


if __name__ == "__main__":
    main()
