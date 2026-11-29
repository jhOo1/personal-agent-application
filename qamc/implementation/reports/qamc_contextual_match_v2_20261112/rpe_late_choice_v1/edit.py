"""A history-dependent model may return only KEEP or a task-only option ID."""
def alternatives(raw, draft):
    if not isinstance(raw, dict) or not isinstance(raw.get("decisions"), list):
        raise ValueError("Invalid option inventory")
    if len(raw["decisions"]) > 4:
        raise ValueError("Too many decision windows")
    result = {}
    seen_windows = set()
    for decision in raw["decisions"]:
        if not isinstance(decision, dict):
            continue
        original, values = decision.get("original"), decision.get("alternatives")
        if (not isinstance(original, str) or not 6 <= len(original) <= 120
                or original != original.strip() or "\n" in original or draft.count(original) != 1
                or original in seen_windows or not isinstance(values, list) or not 1 <= len(values) <= 4):
            continue
        seen_windows.add(original)
        begin = draft.index(original)
        for value in dict.fromkeys(v for v in values if isinstance(v,str)):
            if (value == original or not 4 <= len(value) <= 140 or value != value.strip()
                    or "\n" in value or "\r" in value):
                continue
            key = f"option_{len(result)+1}"
            result[key] = {"original": original, "replacement": value, "begin":begin}
    return result


def choice(raw, draft, options):
    if not isinstance(raw, dict) or set(raw) != {"choice"} or not isinstance(raw["choice"],str):
        return draft,"INVALID_SELECTION"
    target = raw["choice"]
    if target == "KEEP":
        return draft,"KEEP"
    if target not in options:
        return draft,"INVALID_SELECTION"
    item = options[target]
    i, original, replacement = item["begin"],item["original"],item["replacement"]
    if draft[i:i+len(original)] != original or draft.count(original) != 1:
        raise ValueError("Frozen edit no longer maps to draft")
    return draft[:i]+replacement+draft[i+len(original):],"CHANGED"
