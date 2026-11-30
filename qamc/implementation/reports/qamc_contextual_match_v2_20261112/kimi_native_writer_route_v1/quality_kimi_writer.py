"""Run the frozen alternate-writer panel through the verified Kimi K2.6 route."""

from pathlib import Path

import probe_writer_alias as comparison
from qamc.common import sha
from qualify_kimi_writer import ALIAS, PRIVATE, RUN, data


SOURCE_PLAN = "186dffc75caa5a20bbea0dae8529698ed52945e04794ade684c3d87df911b9e6"


def main():
    preflight = data.READ(PRIVATE / "SETTLED.json")
    if not preflight["qualified"] or preflight["model_alias"] != ALIAS:
        raise ValueError("Kimi route has no successful observed qualification")
    cards = comparison.prepare()
    if sha(cards) != SOURCE_PLAN:
        raise ValueError("do not revise the allocated panel or its original code")
    if cards["service"] != data.READ(PRIVATE / "FROZEN.json")["service"]:
        raise ValueError("the gateway configuration changed since qualification")
    comparison.ALIAS = ALIAS
    comparison.RUN = RUN / "quality"
    comparison.PRIVATE = comparison.RUN / "private"
    comparison.PRIVATE.mkdir(parents=True, exist_ok=True, mode=0o700)
    plan = dict(cards, alias=ALIAS, source_plan=SOURCE_PLAN,
                route_qualification_sha256=sha(preflight),
                wrapper_sha256=sha(Path(__file__).read_bytes()),
                protocol_sha256=sha(Path(__file__).with_name("PROTOCOL.md").read_bytes()))
    comparison.execute(plan)


if __name__ == "__main__":
    main()
