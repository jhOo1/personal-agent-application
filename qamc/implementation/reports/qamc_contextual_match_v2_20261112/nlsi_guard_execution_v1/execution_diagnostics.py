"""Attribute missing predicted calls using only the frozen execution and an offline reference join."""
from collections import Counter, defaultdict

from compile_contract import compile_result
from evaluate import exact_calls, text_value
from execute_guards import Field
from freeze_panel import OUT, once
from qamc.common import parse_object
from trial import read


def reachable_literals(seed, rules):
    """Overapproximate values while ignoring applicability, precedence and pairing."""
    actions = {field.action.casefold() for field in seed if not field.argument}
    slots = defaultdict(set)
    for field, values in seed.items():
        slots[field].update(text_value(value) for value in values)
    copies = []
    for rule in rules:
        effect = rule.effect
        if not effect.field.argument:
            actions.add(effect.field.action.casefold())
        elif effect.copy_from is None:
            slots[effect.field].update(text_value(value) for value in effect.values)
        else:
            copies.append((effect.field, effect.copy_from))
    changed = True
    while changed:
        changed = False
        for target, origin in copies:
            new = slots[origin] - slots[target] - {"?"}
            slots[target].update(new)
            changed |= bool(new)
    lowered = {(field.action.casefold(), field.argument.casefold()): values
               for field, values in slots.items()}
    return actions, lowered


def analyze(source_row, schema, reference, method, compiled):
    """Use the reference only after execution, never to edit or rerun an arm."""
    truth = exact_calls(reference["reference_calls"])
    calls = exact_calls(method["calls"]) if "exact" in method else Counter()
    result = {"missing": sum((truth - calls).values()),
              "extra": sum((calls - truth).values()), "status": method["status"]}
    if not compiled:
        return result
    task, memory = compiled["seed"], compiled["rules"]
    seed, rules, _ = compile_result({**parse_object(task), **parse_object(memory)}, source_row, schema)
    actions, values = reachable_literals(seed, rules)
    tally = Counter()
    for (function, params), count in (truth - calls).items():
        if function not in actions:
            tally["function_absent_from_ir"] += count
        elif any(value not in values.get((function, argument), set()) for argument, value in params):
            tally["literal_absent_from_ir"] += count
        else:
            tally["all_literals_available_in_overapproximation"] += count
    result["missing_kind"] = dict(tally)
    return result


def main():
    evaluation = read(OUT / "EVALUATION.json")
    source = read(OUT / "SOURCE.json")
    references = {row["key"]: row for row in read(OUT / "REFERENCES.json")}
    rows = {row["key"]: row for row in source["rows"]}
    front = {(root, method): record for root, method, record in read(OUT / "Front" / "RESULTS.json")}
    counts = Counter()
    missing_with_valid_ir, missing_with_invalid_ir = 0, 0
    cases = []
    for row in evaluation["rows"]:
        key = row["key"]
        compiled = {}
        if row["shared_ir"].get("status") == "OK":
            compiled = {arm: front[key, arm]["answer"] for arm in ("seed", "rules")}
        result = analyze(rows[key], source["schema"], references[key], row["methods"]["RULE-SOLVE"], compiled)
        if compiled:
            counts.update(result["missing_kind"])
            missing_with_valid_ir += result["missing"]
        else:
            missing_with_invalid_ir += result["missing"]
        cases.append({"key": key, **result})
    once(OUT / "EXECUTION_DIAGNOSTICS.json", {
        "counts": dict(counts), "missing_with_valid_ir": missing_with_valid_ir,
        "missing_with_invalid_ir": missing_with_invalid_ir, "cases": cases,
    })


if __name__ == "__main__":
    main()
