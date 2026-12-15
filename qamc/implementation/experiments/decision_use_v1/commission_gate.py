"""Use evidence admission as a veto for unstructured writing commissions."""
import unified
from commission_run import eligible
from paired_jobs import wire


def veto(view):
    """A positive match leaves the original authoring workflow in charge."""
    return not any(d["evidence"] for d in view["decisions"])


def request(client, key, task, records):
    """Return None to defer to the incumbent. Only the public input is available."""
    if not eligible(task, records):
        return None
    system, view = unified.general(client, key, task, records)
    return wire(system, view, 8192) if veto(view) else None
