"""Validate evidence and realize the two structured construction arms."""


def fields(row, *names):
    if not isinstance(row, dict) or set(row) != set(names):
        raise ValueError("Unexpected object fields")


def checked_text(value, limit=160):
    if not isinstance(value, str) or not value.strip() or len(value) > limit:
        raise ValueError("Invalid text field")
    return value.strip()


def checked_rows(value, limit, allow_empty=True):
    if not isinstance(value, list) or len(value) > limit or (not allow_empty and not value):
        raise ValueError("Invalid row count")
    return value


def source_map(public):
    return {"TASK": public["query"], "CONTEXT": public["current_context"],
            **{f"F{i}": text for i, text in enumerate(public["fixed_facts"])},
            **{row["memory_id"]: row["text"] for row in public["memories"]}}


def cite(row, sources):
    src = row["source"]
    quote = checked_text(row["quote"], 300)
    if src not in sources or quote not in sources[src]:
        raise ValueError("Reference does not match visible input")
    return {"source": src, "quote": quote}


def proposal(public, parsed):
    fields(parsed, "evidence", "conditions", "sharing")
    sources = source_map(public)
    evidence, conditions, sharing = [], {}, {}
    for item in checked_rows(parsed["evidence"], 12):
        fields(item, "source", "quote", "use")
        evidence.append({**cite(item, sources), "use": checked_text(item["use"])})
    for tag, target, field in (("C", conditions, "check"), ("R", sharing, "role")):
        table = parsed["conditions" if tag == "C" else "sharing"]
        for index, item in enumerate(checked_rows(table, 6 if tag == "C" else 3)):
            fields(item, "source", "quote", "domain", field)
            target[f"{tag}{index + 1}"] = {**cite(item, sources),
                "domain": checked_text(item["domain"], 24), field: checked_text(item[field])}
    visible = {row["source"] for row in [*evidence, *conditions.values(), *sharing.values()]}
    context = {**public, "memories": [r for r in public["memories"] if r["memory_id"] in visible]}
    return {"task": context, "evidence": evidence, "conditions": conditions, "sharing": sharing}


def proposed_upper(proposal, parsed):
    fields(parsed, "outline", "resources")
    resources = {}
    if not isinstance(parsed["resources"], dict) or set(parsed["resources"]) - set(proposal["sharing"]):
        raise ValueError("Unknown resource commitment")
    for key, value in parsed["resources"].items():
        resources[key] = checked_text(value, 90)
    return {"outline": checked_text(parsed["outline"], 1800), "resources": resources}


def author_state(proposal, upper, scoped):
    return {
        "authority": "committed" if scoped else "advisory",
        "outline": upper["outline"],
        "resources": {key: {**proposal["sharing"][key], "value": value}
                      for key, value in upper["resources"].items()},
        "conditions": proposal["conditions"],
    }


def structure(state, parsed):
    fields(parsed, "intro", "steps", "closing")
    intro = checked_text(parsed["intro"], 900)
    closing = checked_text(parsed["closing"], 1200) if parsed["closing"] != "" else ""
    all_domains = {"GENERAL", *(row["domain"] for row in state["conditions"].values()),
                   *(row["domain"] for row in state["resources"].values())}
    scoped = state["authority"] == "committed"
    steps = []
    changes = {"bound_resources": 0, "inherited_checks": 0, "resource_conflicts": 0,
               "checks_restored": 0, "resource_values_restored": 0}
    for row in checked_rows(parsed["steps"], 16, allow_empty=False):
        fields(row, "title", "domain", "body", "resources", "checks", "when")
        domain = checked_text(row["domain"], 24)
        if domain not in all_domains:
            raise ValueError("Unknown action domain")
        resources = row["resources"]
        if not isinstance(resources, dict) or set(resources) - state["resources"].keys():
            raise ValueError("Unknown resource reference")
        if any(state["resources"][key]["domain"] not in {"ALL", domain} for key in resources):
            raise ValueError("Resource reference outside its domain")
        picked = {key: checked_text(value, 90) for key, value in resources.items()}
        checks = checked_rows(row["checks"], 6)
        if (any(not isinstance(key, str) for key in checks) or len(checks) != len(set(checks)) or
                set(checks) - state["conditions"].keys() or
                any(state["conditions"][key]["domain"] not in {"ALL", domain} for key in checks)):
            raise ValueError("Unknown or out-of-scope condition")
        if scoped:
            for key, value in state["resources"].items():
                if value["domain"] in {"ALL", domain}:
                    changes["bound_resources"] += 1
                    changes["resource_conflicts"] += key in picked and picked[key] != value["value"]
                    changes["resource_values_restored"] += picked.get(key) != value["value"]
                    picked[key] = value["value"]
            for key, value in state["conditions"].items():
                if value["domain"] in {"ALL", domain}:
                    changes["inherited_checks"] += 1
                    if key not in checks:
                        changes["checks_restored"] += 1
                        checks = [*checks, key]
        steps.append({"title": checked_text(row["title"], 80), "domain": domain,
                      "body": checked_text(row["body"], 2000),
                      "when": checked_text(row["when"], 160) if row["when"] != "" else "",
                      "resources": picked, "checks": checks})
    return {"intro": intro, "steps": steps, "closing": closing}, changes


def render(state, plan):
    """Render checks as prerequisites; their presence never asserts verification."""
    lines = [plan["intro"]]
    for row in plan["steps"]:
        prefs = [row["when"]] if row["when"] else []
        prefs.extend(state["conditions"][key]["check"] for key in row["checks"])
        lines.extend(("", f"**{row['title']}**"))
        if prefs:
            lines.append("执行前提：" + "；".join(dict.fromkeys(prefs)) + "。")
        for key, value in row["resources"].items():
            lines.append(f"{state['resources'][key]['role']}：{value}")
        lines.append(row["body"])
    if plan["closing"]:
        lines.extend(("", plan["closing"]))
    return "\n".join(lines)
