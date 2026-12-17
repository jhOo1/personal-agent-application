"""Without provider calls, verify that the full runner reproduces all Qwen QAMC packets."""
import sys
from collections import Counter
from pathlib import Path

import ds_full_run as full


def main(private):
    args, panel, _, _ = full.roster(private)
    import light_grading as lg
    import ds_writer_inputs
    from paired_jobs import local_client, b
    from support_results import load
    u = lg.old
    cache = local_client(args.out)
    modules = dict(exception=u.second, frontier=u.second.prior, completion=u.completion)
    packets = ds_writer_inputs.qamc(args, panel)
    rows, _, _ = lg.summary.recover()
    chosen = set(load("selected_direct")["rows"]) & set(panel)
    counts = Counter()

    class OriginalSlots:
        """Historical prefixes are required only for this read-only reference replay."""
        rank = None
        def ask(self, slot, stage, wire):
            if slot in (key+"/light", key+"/general"):
                kind, old, text = packets[key]
                assert stage == kind and wire == old
                return text
            if wave == "advice_retest":
                return u.run.Scope(cache, cache).ask(slot, stage, wire)
            if stage in ("Actor", "Writer") and key not in chosen:
                assert wire == packets[key][1]
            answer = modules[wave].Fresh(cache).ask(slot, stage, wire)
            if stage == "IPE":
                self.rank = answer
            return answer

    for row in rows:
        key, wave = row["label"], row["wave"]
        task, records, _ = panel[key]
        result = full.qamc(OriginalSlots(), key, task, records)
        assert result["text"] == packets[key][2]
        assert (result["route"] == "light") == (key in chosen)
        counts[result["route"]] += 1
    assert counts == dict(light=42, general=52, original=506)
    print("Qwen control parity:", dict(counts), b.fill.sha(sorted(panel)))


if __name__ == "__main__":
    if not __debug__:
        raise ValueError("Run with validation enabled")
    main(Path(sys.argv[1]))
