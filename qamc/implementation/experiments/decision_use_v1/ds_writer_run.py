"""Swap the terminal writer only. Use the existing common queue and offline replay."""
from argparse import ArgumentParser
from pathlib import Path
from unittest.mock import patch
import sys

from ds_writer_inputs import prepare, glm_hits, read

NAME = "ds-writer-fixed-rpeval-v1"
WRITER = "deepseek-flash"
JUDGES = ("qwen3.8-flash-next", "glm-5.3-flash")


def main():
    parser = ArgumentParser(description=__doc__)
    parser.add_argument("private", type=Path)
    mode = parser.add_mutually_exclusive_group()
    mode.add_argument("--live", action="store_true")
    mode.add_argument("--replay", action="store_true")
    parser.add_argument("--save", type=Path)
    parser.add_argument("--original-glm", action="store_true",
                        help="Separate Qwen writer audit. Only missing GLM scores, no new writing.")
    params = parser.parse_args()
    if params.save and not params.replay:
        parser.error("Only verified offline replays can produce an export")
    args, panel, clustered, packets = prepare(params.private.resolve())
    args.live, args.replay = params.live, params.replay
    import note_run as notes
    from paired_jobs import b, ask
    from light_grading import grade_with_recovery
    from unified_grading_results import validate

    queue = notes.r.queue
    sha = b.fill.sha
    names = {key + "_" + method: (key, method) for key in sorted(panel) for method in packets}
    lock = sha([NAME, WRITER, JUDGES, {label: [packets[m][k][:2], sha(packets[m][k][2]), sha(panel[k][2])]
                                     for label, (k, m) in names.items()}])
    assert len(names) == 1200 and b.fill.ACTIVE == JUDGES[0]
    print("Frozen roster", lock, flush=True)
    previous = glm_hits(args, panel, clustered, packets) if params.original_glm else {}
    if not (args.live or args.replay):
        print("Offline only. Ready", 1106 if previous else 1200, flush=True)
        return
    shared = None

    def dispatch(folder, *, rpm, per_key):
        nonlocal shared
        if shared is None:
            shared = notes.Shared(folder, rpm=18, per_key=15)
        return shared

    class CheckedReplay:
        """Also check each original request hash and the provider's actual model name."""
        def __init__(self, client, model):
            assert client.api is None
            self.client, self.model = client, model

        def ask(self, slot, kind, wire):
            normalized = {k: v for k, v in wire.items() if k not in ("stream", "stream_options")}
            normalized["model"] = self.model
            key = sha([slot, normalized])
            for retry in range(4):
                receipt = read(self.client.cache / f"{key}-{retry}.json")
                assert receipt["original_wire"] == sha(wire) and receipt["stage"] == kind
                if receipt["answer"]:
                    assert receipt["model"] == self.model
                    break
                if receipt["error"] not in ("HTTP 404", "HTTP 500", "HTTP 503", "HTTP 502", "HTTP 504",
                                            "TimeoutError", "RemoteDisconnected", "ConnectionResetError"):
                    break
            return self.client.ask(slot, kind, wire)

    def stage(part, model, inputs, callback):
        def execute(client, label):
            return callback(CheckedReplay(client, model) if args.replay else client, label)

        with patch.object(queue.b, "Dispatch", dispatch), patch.object(queue, "NAME", NAME), \
                patch.object(queue, "LOCK", lock):
            return queue.stage(args, part, model, inputs, execute)

    def write(client, label):
        key, method = names[label]
        kind, wire, _ = packets[method][key]
        assert kind in ("Writer", "Write-exclusion", "Actor")
        text = ask(client, NAME + "/write/" + label, kind, wire)
        if method == "Des2Gen":
            text = text.strip()
        assert text.strip()
        return dict(text=text)

    if params.original_glm:
        texts = {label: packets[m][k][2] for label, (k, m) in names.items()}
        assert [len(previous[m]) for m in ("QAMC", "Des2Gen")] == [94, 0]
    else:
        writer_inputs = {label: sha(packets[m][k][:2]) for label, (k, m) in names.items()}
        saved = stage("write", WRITER, writer_inputs, write)
        texts = {label: row["text"] for label, row in saved.items()}
    assert set(texts) == set(names)
    judgments = {}
    for model in (JUDGES[1:] if params.original_glm else JUDGES):
        part = ("original-" if params.original_glm else "judge-") + model
        active, reused = {}, {}
        for label, (k, m) in names.items():
            if k in previous.get(m, {}):
                reused[label] = previous[m][k]
            else:
                active[label] = sha([panel[k][2], texts[label]])

        class Reader:
            def __init__(self, client):
                self.client = client

            def ask(self, slot, kind, request):
                assert kind in ("DetailedJudge", "JudgeField", "Figure14Judge")
                assert request["model"] == b.fill.SOURCE and request["temperature"] == 0
                # Exactly identical grader requests share one journal slot.
                return self.client.ask(NAME + "/" + part + "/" + slot, kind, request)

        def score(client, label):
            key, _ = names[label]
            grades = grade_with_recovery(panel[key][2], texts[label], args.assets, Reader(client))
            validate({"v41": grades, "candidate": grades}, clustered[key][1])
            return dict(scores=grades)

        fresh = stage(part, model, active, score)
        judgments[model] = {**reused, **{k: r["scores"] for k, r in fresh.items()}}
        assert set(judgments[model]) == set(names)
    if args.replay and params.save:
        fields = ("Micro", "Macro", "Judge", "FB", "UPB", "RII", "LF", "VG")
        export = [[clustered[k][0], clustered[k][1],
                   *[[[grades[k+"_"+m][f] for f in fields] for m in ("Des2Gen", "QAMC")]
                     for grades in judgments.values()]] for k in sorted(panel)]
        b.fill.save(params.save, export)
    print("Verified" if args.replay else "Collected", len(names), "per judge", flush=True)


if __name__ == "__main__":
    main()
