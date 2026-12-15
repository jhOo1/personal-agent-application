"""Read equivalent question triples without repairing broken JSON or changing content."""
import json
from qamc import missing_detail as rule


def unique(pairs):
    item = dict(pairs)
    if len(item) != len(pairs):
        raise ValueError("Ambiguous fields")
    return item


def triples(raw):
    text = raw.strip()
    if text.startswith("```") and text.endswith("```"):
        text = text.split("\n", 1)[-1].rstrip("`").strip()
    items = json.loads(text, object_pairs_hook=unique)
    if isinstance(items, dict) or (isinstance(items, list) and len(items)==3
                                   and not isinstance(items[0], (dict,list))):
        items = [items]
    if not isinstance(items, list):
        raise ValueError("Wrong triple collection")
    return items


def index(value):
    if type(value) is str and value in tuple("0123456789"):
        return int(value)
    return value


def questions(view, raw):
    try:
        return rule.questions(view, raw)
    except (KeyError, ValueError, TypeError):
        pass
    rows = []
    for item in triples(raw):
        if isinstance(item, dict) and set(item)=={"index","anchor","question"}:
            item = [item["index"],item["anchor"],item["question"]]
        if not isinstance(item,list) or len(item)!=3:
            raise ValueError("Unknown question format")
        rows.append([index(item[0]), *item[1:]])
    return rule.questions(view, json.dumps(rows, ensure_ascii=False))


def answers(data, raw):
    try:
        return rule.answers(data, raw)
    except (KeyError, ValueError, TypeError):
        pass
    rows = []
    for item in triples(raw):
        if not isinstance(item,list) or len(item)!=3:
            raise ValueError("Unknown answer format")
        rows.append([item[0],index(item[1]),item[2]])
    return rule.answers(data, json.dumps(rows, ensure_ascii=False))
