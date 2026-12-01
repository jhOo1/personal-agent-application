"""Restore exact cached baseline writer inputs omitted from fresh-only wave manifests."""
import sys

import trial


def main(wave):
    parent = trial.READ(trial.PRIVATE/"FROZEN.json")
    freeze = trial.READ(trial.RUN/"private/FROZEN.json")
    if freeze != trial.allocation(parent) or wave not in freeze["waves"]:
        raise ValueError("Unknown wave or freeze")
    original_read = trial.READ
    wave_private = trial.WIDE/wave/"private"
    manifest = wave_private/"WideActor_MANIFEST.json"
    prior = original_read(wave_private/"SETTLED.json")
    allowed = {r["actor_request_sha256"] for r in prior["rows"] if r["uid"] in freeze["waves"][wave]}
    entries = []
    cache = wave_private/"WideActor_ARCHIVE.json"
    for _, _, info in original_read(cache) if cache.exists() else ():
        key = info["request_sha256"]
        if key not in allowed:
            continue
        database = trial.HERE.parents[2]/info["archive"]
        local = database.parent/"visible"/info["archive_unit"]
        receipt = original_read(local/"record.json")
        wire = original_read(local/"request.json")
        if (receipt["reference_config_sha256"] != freeze["service"] or
                trial.sha(wire) != key or receipt["request_sha256"] != key):
            raise ValueError("Cached input did not match the archived writer")
        entries.append({"request":wire})

    def read_with_cached_units(path):
        data = original_read(path)
        if path == manifest:
            return {**data, "units":data["units"]+entries}
        return data

    trial.READ = read_with_cached_units
    try:
        with trial.ext.PROBE.runner_lock(trial.RUN/"runner.lock"):
            trial.execute(parent,freeze,wave)
    finally:
        trial.READ = original_read


if __name__=="__main__":
    main(sys.argv[1])
