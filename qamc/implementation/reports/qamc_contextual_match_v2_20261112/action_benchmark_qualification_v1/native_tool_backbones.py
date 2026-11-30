"""Hold the synthetic auto-tool request fixed across two existing QAMC aliases."""
import argparse
import json
from pathlib import Path

import native_tool_probe as probe
from qamc.bace.runtime import runner_lock
from qamc.common import sha
from qamc.transport_helpers import atomic_json, read_reference

RUN = probe.RUN.with_name("usertoolbench_native_tool_backbones_v1")
MODELS = ("gpt-4.1", "deepseek-v4.1-flash")
WIRE = probe.WIRE


def main():
    cli = argparse.ArgumentParser(description=__doc__)
    cli.add_argument("action", choices=("freeze", "run"))
    args = cli.parse_args()
    config, service = read_reference()
    reports = {}
    with runner_lock(RUN / "runner.lock"):
        for model in MODELS:
            probe.MODEL = model
            probe.WIRE = dict(WIRE, model=model)
            probe.RUN = RUN / model
            manifest = {"wire": probe.WIRE, "request_sha256": sha(probe.WIRE),
                        "service_ref_sha256": service, "implementation": sha(Path(__file__).read_bytes()),
                        "probe_implementation": sha(Path(probe.__file__).read_bytes())}
            path = probe.RUN / "MANIFEST.json"
            if path.exists():
                assert json.loads(path.read_bytes()) == manifest
            else:
                atomic_json(path, manifest)
            status = {"request_sha256": manifest["request_sha256"], "physical_requests": 0}
            if args.action == "run":
                status = probe.run(config, service, manifest)
            reports[model] = {k: v for k, v in status.items() if k != "service_ref_sha256"}
    print(json.dumps(reports, sort_keys=True, indent=2))


if __name__ == "__main__":
    main()
