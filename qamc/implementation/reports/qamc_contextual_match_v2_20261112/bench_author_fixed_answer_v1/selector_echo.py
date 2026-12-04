"""Remove only redundant source echoes from an otherwise complete action list."""
import json


def strip_verified_echoes(response, memories):
    def unique(pairs):
        result = dict(pairs)
        if len(result) != len(pairs):
            raise ValueError("Duplicate JSON key")
        return result

    obj = json.loads(response, object_pairs_hook=unique)
    if not isinstance(obj, dict) or set(obj) != {"preference_actions", "unresolved_ids", "use_bounds"}:
        raise ValueError("Unknown selector envelope")
    actions = obj["preference_actions"]
    by_id = {source["memory_id"]: source for source in memories}
    if not isinstance(actions, list) or len(actions) != len(memories) or len(by_id) != len(memories):
        raise ValueError("Incomplete roster")
    seen = set()
    removed = 0
    for action in actions:
        if not isinstance(action, dict):
            raise ValueError("Malformed decision")
        mid = action.get("memory_id")
        if mid not in by_id or mid in seen:
            raise ValueError("Unknown or duplicate source")
        seen.add(mid)
        for field in ("text", "spans"):
            if field in action:
                if action[field] != by_id[mid][field]:
                    raise ValueError("Source echo mismatch")
                del action[field]
                removed += 1
    if not removed:
        raise ValueError("No source echo")
    # The caller must run the unchanged selector compiler on the full result.
    return json.dumps(obj, ensure_ascii=False)
