"""Serve frozen QAMC with a preparation-only, pre-dispatch overflow intervention."""

from pathlib import Path
import sys

from single_copy import single_copy_preparation


REPORTS = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(REPORTS / "integrated_candidate_v1"))
from entry_render import generate, exchange, read_message, send
from generate import check_capacity, core


def exceeds_input_limit(wire):
    try:
        check_capacity(wire)
    except ValueError as exc:
        if str(exc) != "Input exceeds the configured transport limit":
            raise
        return True
    return False


def main():
    selected = sys.argv[1]
    original_prepare = core.generalist_request
    changed = 0

    def prepare(*args, **kwargs):
        nonlocal changed
        wire = original_prepare(*args, **kwargs)
        if not exceeds_input_limit(wire):
            return wire
        compact = single_copy_preparation(wire)
        if compact == wire or exceeds_input_limit(compact):
            return wire
        changed += 1
        return compact

    if selected == "overflow-only":
        core.generalist_request = prepare
    elif selected != "original":
        raise ValueError("Unsupported arm")
    data = read_message()
    result = generate(data["task"], data["sources"], exchange)
    send({"result": dict(result, recovered_preparations=changed)})


if __name__ == "__main__":
    main()
