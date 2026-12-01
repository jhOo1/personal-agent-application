"""Run a fixed validation comparison of language and program rule execution."""
import argparse
from concurrent.futures import ThreadPoolExecutor
import fcntl
import json
import os

from proposals.qamc_protocol_alignment.sampling import RetainedSamplingAttempt, sampling_key
from proposals.qamc_protocol_alignment.transport import NativeSampler, SamplingTransportError
from qamc.common import canonical, parse_object, sha
from qamc.transport_helpers import read_reference

from compile_contract import compile_result, final_strings
from execute_guards import execute_branches
from freeze_panel import OUT, HERE, once


MODEL = "qwen3.8-flash"
RULES = """Translate the original standing instructions into a finite set of conditional rules. You do not have a current dialogue or current active tasks. Do not decide applicability or start any operation. Keep multiple genuine allowed alternatives as values, not competing rules. A rule may add a second search if the instruction specifically links the searches. Copy a common occupied argument across an authorized link only where the text supports it. Never invent history. Return JSON with rules and unresolved_sources. Each rules item has source, quote (an exact nonempty excerpt of its source), if (array of guards) and then (array of effects). A guard has action, slot (empty string for function presence), equals (null for presence, or the explicit required string). An effect has action, slot and values (array of strings), or action, slot and copy (object with action and slot), or action and empty slot only to activate a function. All action names start with Get. An empty if list means a genuinely unconditional instruction. Account for every history using at least one rule or its ID in unresolved_sources. Do not leave a source unresolved solely for lack of an observed task. Work with listed functions and arguments only."""
SEED = """Parse only the original current dialogue into still-outstanding actions. You do not have any historical profile. Identify latest explicit requirements and active unresolved requests. Past accepted searches are not re-submitted. Use a completed list for function names whose prior tasks are resolved. If the user starts another request in the same domain, return its current active action. Mark explicit unknown requested values as '?' and explicit don't-care values as 'any'. Do not infer a standing default. Return JSON with seed and completed. Each seed item has action, arguments (object of argument names to arrays of one or more explicitly offered string values) and quote (one exact nonempty substring of the user dialogue supporting the active task). Every action name starts with Get. Return only JSON."""
FREE_PLAN = """Reason freely about the current task using the full standing profile and given schema. Identify what is active, what applies and what would have to be derived. Do not constrain yourself to a specific rule language. Your analysis will be used by a separate call to produce the answer."""
FREE_RULES = """Use the original task and full standing instructions, plus the shared compiled task and rules, to solve the API prediction task. You may exercise independent judgment if the compiled interpretation lacks a fact from the original. Emit the complete set of calls, one Get call per line. Do not execute any operation or include reasoning in the output."""
FINAL = """Emit the complete set of API calls for the original current dialogue with the full standing profile and provided reasoning. Return one Get call per line with quoted string argument values. Do not actually execute any operation or include prose."""
NAMES = ("RULE-SOLVE", "RULE-FREE", "DIRECT", "DIRECT-2", "RULE-ONE-PASS")


def read(path):
    return json.loads(path.read_bytes())


def stage(name, messages, service):
    if not messages:
        return {}
    folder = OUT / name
    folder.mkdir(mode=0o700, parents=True, exist_ok=True)
    stage_config = {"temperature": 0, "max_tokens": 8192}
    protocol = {"model": MODEL, "service": service, "concurrency": 4, "spacing_seconds": 3.2,
                "stages": {name: stage_config}}
    units = []
    for (key, arm), body in messages.items():
        unit = {"protocol_sha256": sha(protocol), "root_id": key, "method": arm,
                "replicate": 0, "stage": name}
        wire = {"model": MODEL, **stage_config, "stream": True, "stream_options": {"include_usage": True},
                "messages": body}
        units.append({"unit": unit, "request": wire})
    manifest = {"protocol": protocol, "units": units}
    once(folder / "MANIFEST.json", manifest)
    sampler = NativeSampler(folder, manifest)

    def dispatch(row):
        u, request = row["unit"], row["request"]
        try:
            answer = sampler.perform(u, request)["response"]["answer"]
            result = {"status": "OK", "answer": answer}
        except (SamplingTransportError, RetainedSamplingAttempt):
            record = folder / "visible" / sampling_key(u) / "record.json"
            result = {"status": read(record)["status"] if record.is_file() else "RETAINED_UNSENT"}
        return [u["root_id"], u["method"], result]

    try:
        if sampler.reference_sha != service:
            raise ValueError("Service identity changed")
        with ThreadPoolExecutor(max_workers=4) as pool:
            results = list(pool.map(dispatch, units))
    finally:
        sampler.close()
    once(folder / "RESULTS.json", results)
    print(name, len(results), sum(row["status"] == "OK" for _, _, row in results), flush=True)
    return {(uid, arm): row for uid, arm, row in results}


def prompt(system, payload):
    return [{"role": "system", "content": system},
            {"role": "user", "content": canonical(payload)}]


def line_result(response):
    if response["status"] != "OK":
        return response
    lines = [line.strip() for line in response["answer"].splitlines() if line.strip()]
    if not lines or any(not line.startswith("Get") or not line.endswith(")") for line in lines):
        return {"status": "INVALID_CALL_FORMAT"}
    return {"status": "OK", "calls": lines}


def execute(source, service):
    schema = source["schema"]
    contract = "Schema:\n" + source["author_prompt"].split("Schema:\n", 1)[1]
    inputs = {r["key"]: {"dialogue": r["dialogue"], "history": r["history"]} for r in source["rows"]}
    first = {}
    for key, body in inputs.items():
        first[key, "rules"] = prompt(RULES + "\n" + contract, {"history": body["history"]})
        first[key, "seed"] = prompt(SEED + "\n" + contract, {"dialogue": body["dialogue"]})
        first[key, "DIRECT"] = prompt(source["author_prompt"] + "\nOutput calls alone, one per line.", body)
        first[key, "plan"] = prompt(FREE_PLAN + "\n" + contract, body)
    fronts = stage("Front", first, service)
    second, rows = {}, []
    for key, body in inputs.items():
        plan = fronts[key, "plan"]
        if plan["status"] == "OK":
            second[key, "DIRECT-2"] = prompt(FINAL + "\n" + contract, {**body, "analysis": plan["answer"]})
        row = {"key": key, "methods": {"DIRECT": line_result(fronts[key, "DIRECT"])}, "shared_ir": {}}
        rows.append(row)
        seed, rules = fronts[key, "seed"], fronts[key, "rules"]
        if not all(value["status"] == "OK" for value in (seed, rules)):
            row["shared_ir"] = {"status": "MISSING_COMPILE_RETURN"}
            continue
        try:
            deps, task = parse_object(rules["answer"]), parse_object(seed["answer"])
            if set(task) != {"seed", "completed"} or set(deps) != {"rules", "unresolved_sources"}:
                raise ValueError("The task and memory responses must remain separate")
            state, standing, completed = compile_result({**deps, **task}, body, schema)
        except (ValueError, TypeError, KeyError, AttributeError):
            row["shared_ir"] = {"status": "INVALID_RULE_OR_TASK_CONTRACT"}
            continue
        row["shared_ir"] = {"status": "OK", "rules": len(standing),
                            "unresolved_sources": len(deps["unresolved_sources"])}
        second[key, "RULE-FREE"] = prompt(FREE_RULES + "\n" + contract,
                                        {**body, "compiled": {**task, **deps}})
        for name, rounds in (("RULE-SOLVE", None), ("RULE-ONE-PASS", 1)):
            try:
                calls, branches = execute_branches(state, standing, completed=completed, rounds=rounds)
                output = final_strings(calls)
            except ValueError as error:
                row["methods"][name] = {"status": "UNSUPPORTED_STRUCTURE", "reason": str(error)}
                continue
            stable = all(branch["status"] != "UNSTABLE" for branch in branches)
            row["methods"][name] = {"status": "OK" if stable else "UNSTABLE",
                                    "calls": output, "branches": len(branches),
                                    "conflicts": sum(len(b["conflicts"]) for b in branches)}
    backs = stage("Final", second, service)
    for row in rows:
        for arm in ("DIRECT-2", "RULE-FREE"):
            if (row["key"], arm) in backs:
                row["methods"][arm] = line_result(backs[row["key"], arm])
        for arm in NAMES:
            row["methods"].setdefault(arm, {"status": "UNISSUED"})
    return rows


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("action", choices=("freeze", "run"))
    args = parser.parse_args()
    os.umask(0o077)
    source = read(OUT / "SOURCE.json")
    identity = {"source": sha(source), "service": read_reference()[1], "model": MODEL,
                "code": {name: sha((HERE / name).read_bytes())
                         for name in ("trial.py", "compile_contract.py", "execute_guards.py", "PROTOCOL.md")}}
    with (OUT / "run.lock").open("a") as lock:
        fcntl.flock(lock, fcntl.LOCK_EX | fcntl.LOCK_NB)
        marker = OUT / "FROZEN_TRIAL.json"
        if args.action == "freeze":
            once(marker, identity)
            print("Frozen validation study", sha(identity), flush=True)
        elif read(marker) != identity:
            raise ValueError("Frozen run inputs or code changed")
        elif not (OUT / "SETTLED.json").exists():
            once(OUT / "SETTLED.json", execute(source, identity["service"]))


if __name__ == "__main__":
    main()
