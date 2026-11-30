"""Check exact transfer, changed observations, and scope with the author checker."""
import argparse
from pathlib import Path

from audit_usertoolbench import run_author_parts
from observation_references import augment_tools, reference_table, resolve_calls


def test(checkout):
    check = run_author_parts(checkout, "checker_utils.py")["ToolArgsChecker"]().check
    tools = [{"type": "function", "function": {"name": "read_item", "parameters": {
        "type": "object", "properties": {"item_id": {"type": "integer"}, "note": {"type": "string"}},
        "required": ["item_id"],
    }}}]
    base = [{"role": "assistant", "tool_calls": [{"id": "lookup", "function": {"name": "find_item"}}]},
            {"role": "tool", "tool_call_id": "missing", "content": '{"itemId":999}'}]
    call = [{"id": "read", "type": "function", "function": {
        "name": "read_item", "arguments": '{"item_id":{"observed_ref":"R1"}}',
    }}]
    for item_id in (31, 47):
        refs = reference_table(base + [
            {"role": "tool", "tool_call_id": "lookup", "content": f'{{"itemId":{item_id}}}'},
        ])
        assert list(refs) == ["R1"]
        resolved = resolve_calls(call, tools, refs)[0]["function"]["arguments"]
        assert check(tools, "read_item", resolved, f'{{"item_id":{item_id}}}') == "correct"
        assert check(tools, "read_item", resolved, '{"item_id":999}') != "correct"
        spec = augment_tools(tools, refs)[0]["function"]["parameters"]["properties"]
        assert len(spec["item_id"]["anyOf"]) == 2 and spec["note"] == {"type": "string"}

    try:
        resolve_calls(call, tools, reference_table(base))
    except ValueError:
        pass
    else:
        raise AssertionError("a missing reference must not emit an action")


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("author_checkout", type=Path)
    test(parser.parse_args().author_checkout)
    print("observation reference and author-checker contracts passed")
