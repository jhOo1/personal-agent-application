"""Score archived call strings with an explicit, value-preserving surface grammar."""
import ast
import json
import re
from collections import Counter

from evaluate import exact_calls
from freeze_panel import OUT, once
from trial import read

TOKEN = re.compile(r'''\s*([\w]+\s*=\s*)?("(?:[^"\\]|\\.)*"|'(?:[^'\\]|\\.)*'|\[[^\[\]]*\]|[^,]+?)\s*(?:,|\Z)''')
CALL = re.compile(r"(Get[A-Za-z]*)\((.*)\)")
LINE = re.compile(r"([A-Z][A-Za-z]+):\s*(.*)")


def literal(value):
    value = value.strip()
    if value.startswith(('"', "'", "[")):
        try:
            explicit = ast.literal_eval(value)
        except (SyntaxError, ValueError) as error:
            raise ValueError("Unusable quoted value") from error
        if isinstance(explicit, list) and len(explicit) == 1:
            explicit = explicit[0]
        if type(explicit) not in (str, bool, int, float):
            raise ValueError("Ambiguous or unsupported value")
        return str(explicit)
    if not value or any(part in value for part in ("=", "(", ")", "[", "]", "{", "}")):
        raise ValueError("Invalid bare value")
    return value


def fields(text):
    named, positional = [], []
    offset = 0
    while text[offset:].strip():
        match = TOKEN.match(text, offset)
        if not match:
            raise ValueError("Cannot read the argument surface")
        label, value = match.groups()
        if label:
            named.append((label.partition("=")[0].strip(), literal(value)))
        elif named:
            raise ValueError("Positional value after a field")
        else:
            positional.append(literal(value))
        offset = match.end()
    return named, positional


def render(action, entries, schema):
    key_order = [key for key, _ in entries]
    if (action not in schema or set(key_order) - set(schema[action]) or len(key_order) != len(set(key_order))
            or any(not isinstance(value, str) or not value.strip() for _, value in entries)):
        raise ValueError("Unknown function, slot, or duplicate binding")
    return action + "(" + ", ".join(key + "=" + json.dumps(value, ensure_ascii=False)
                                      for key, value in entries) + ")"


def line_to_call(line, schema):
    matched = CALL.fullmatch(line)
    if matched:
        action, text = matched.groups()
        named, positional = fields(text)
        if action == "Get":
            if positional:
                domain, *rest = positional
                if len(rest) % 2 or (named and rest):
                    raise ValueError("Ambiguous positional slot bindings")
                action = domain if domain.startswith("Get") else "Get" + domain
                named.extend(zip(rest[::2], rest[1::2], strict=True))
            else:
                domains = [v for k, v in named if k == "api_name"]
                if len(domains) != 1:
                    raise ValueError("Missing exact API name")
                domain, = domains
                action = domain if domain.startswith("Get") else "Get" + domain
                named = [(k, v) for k, v in named if k != "api_name"]
        elif positional:
            raise ValueError("Unexpected anonymous argument")
        return render(action, named, schema)
    matched = LINE.fullmatch(line)
    if matched:
        domain, content = matched.groups()
        named, positional = fields(content)
        if positional:
            raise ValueError("Unexpected anonymous field")
        return render("Get" + domain, named, schema)
    if line.startswith("{"):
        record = json.loads(line)
        if not isinstance(record, dict) or set(record) != {"action", "arguments"} or not isinstance(
            record["arguments"], dict
        ):
            raise ValueError("Ambiguous JSON call")
        entries = []
        for key, v in record["arguments"].items():
            if isinstance(v, list) and len(v) == 1:
                v = v[0]
            if type(v) not in (str, bool, int, float):
                raise ValueError("Ambiguous JSON value")
            entries.append((key, str(v)))
        return render(record["action"], entries, schema)
    raise ValueError("Unknown call format")


def main():
    settled = read(OUT / "EVALUATION.json")
    sources = read(OUT / "SOURCE.json")
    raw = {(key, arm): record for stage in ("Front", "Final")
           for key, arm, record in read(OUT / stage / "RESULTS.json")}
    refs = {r["key"]: r for r in read(OUT / "REFERENCES.json")}
    totals, tuples = {}, {}
    for row in settled["rows"]:
        key = row["key"]
        for arm in ("DIRECT", "DIRECT-2", "RULE-FREE"):
            record = raw.get((key, arm))
            counts = totals.setdefault(arm, Counter())
            counts["assigned"] += 1
            if record is None or record["status"] != "OK":
                counts["missing_transport_or_prerequisite"] += 1
                continue
            try:
                calls = [line_to_call(line.strip(), sources["schema"])
                         for line in record["answer"].splitlines() if line.strip()]
                if not calls:
                    raise ValueError("Empty reply")
                observed = exact_calls(calls) == exact_calls(refs[key]["reference_calls"])
            except (SyntaxError, KeyError, TypeError, ValueError):
                counts["invalid_surface_or_schema"] += 1
                continue
            counts.update(available=1, exact=int(observed))
            tuples[key, arm] = {"exact": observed, "calls": calls}
    paired = {}
    for arm in totals:
        cases = [(r["methods"]["RULE-SOLVE"]["exact"], tuples[r["key"], arm]["exact"])
                 for r in settled["rows"] if "exact" in r["methods"]["RULE-SOLVE"] and (r["key"], arm) in tuples]
        paired[arm] = dict(tasks=len(cases), solver=sum(x for x, _ in cases), alternative=sum(y for _, y in cases))
    case_list = [[*key, record] for key, record in tuples.items()]
    once(OUT / "OUTPUT_GRAMMAR_REPLAY.json", {"totals": totals, "paired": paired, "cases": case_list})
    print(json.dumps({"totals": totals, "paired": paired}, indent=2))


if __name__ == "__main__":
    main()
