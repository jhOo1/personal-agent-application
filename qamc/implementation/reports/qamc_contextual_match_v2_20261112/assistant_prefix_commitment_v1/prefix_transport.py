"""Permit a final partial assistant message in an isolated sampling contract."""
import importlib.util

from proposals.qamc_protocol_alignment import sampling, transport
from qamc.contextual_match.usage_observability import UsageObservableSampler


def validate(wire):
    if not isinstance(wire, dict):
        raise ValueError("Expected a native request object")
    messages = wire.get("messages")
    if not isinstance(messages, list) or not messages:
        raise ValueError("Expected native messages")
    last = messages[-1]
    if isinstance(last, dict) and "partial" in last:
        if last["partial"] is not True or last.get("role") != "assistant" or not last.get("content"):
            raise ValueError("Only a nonempty final assistant turn may be partial")
        last = {key: value for key, value in last.items() if key != "partial"}
    if "enable_thinking" in wire and wire["enable_thinking"] is not False:
        raise ValueError("The matched qualification only supports explicit non-thinking mode")
    public = {key: value for key, value in wire.items() if key != "enable_thinking"}
    sampling.validate_public_request({**public, "messages": [*messages[:-1], last]})


def isolated_contract(module):
    spec = importlib.util.spec_from_file_location(
        f"{module.__package__}._prefix_{module.__name__.split('.')[-1]}", module.__file__)
    internal = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(internal)
    internal.validate_public_request = validate
    return internal


_prefix_init = isolated_contract(transport)
_prefix_init.SamplingJournal = isolated_contract(sampling).SamplingJournal


class PrefixSampler(UsageObservableSampler):
    """Specialize validation, retaining the original reader and receipt chain."""

    def __init__(self, root, manifest, **options):
        _prefix_init.NativeSampler.__init__(self, root, manifest, **options)
