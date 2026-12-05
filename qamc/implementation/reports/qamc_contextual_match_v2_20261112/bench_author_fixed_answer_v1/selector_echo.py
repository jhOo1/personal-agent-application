"""Remove only redundant source echoes from an otherwise complete action list."""
import json


def selector_object(response):
    def unique(pairs):
        result = dict(pairs)
        if len(result) != len(pairs):
            raise ValueError("Duplicate JSON key")
        return result

    obj = json.loads(response, object_pairs_hook=unique)
    if not isinstance(obj, dict) or set(obj) != {"preference_actions", "unresolved_ids", "use_bounds"}:
        raise ValueError("Unknown selector envelope")
    return obj


def strip_verified_echoes(response, memories):
    obj = selector_object(response)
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


def unresolved_omissions(response, memories):
    """Accept an incomplete, positive-only list. Missing sources remain unresolved."""
    obj = selector_object(response)
    actions = obj["preference_actions"]
    if not isinstance(actions, list) or not 0 < len(actions) < len(memories) or obj["unresolved_ids"] != []:
        raise ValueError("Expected a nonempty incomplete list")
    source_ids = [source["memory_id"] for source in memories]
    selected = {}
    for action in actions:
        if not isinstance(action, dict) or set(action) != {"memory_id", "decision"} or action["decision"] != "APPLY":
            raise ValueError("Expected explicit whole-source admissions")
        mid = action["memory_id"]
        if mid not in source_ids or mid in selected:
            raise ValueError("Invalid admission")
        selected[mid] = action
    if len(set(source_ids)) != len(source_ids) or set(obj["use_bounds"]) != selected.keys():
        raise ValueError("Source or guidance mismatch")
    obj["unresolved_ids"] = [mid for mid in source_ids if mid not in selected]
    obj["preference_actions"] = [selected.get(mid, {"memory_id": mid, "decision": "DROP"}) for mid in source_ids]
    return json.dumps(obj, ensure_ascii=False)
