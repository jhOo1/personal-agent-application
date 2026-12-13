"""Use the frozen integrated advice entry with an external, resumable request cache."""
import argparse
from collections import Counter
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path
from runpy import run_path
from threading import Lock
from unittest.mock import patch
from zipfile import ZipFile
import json
import re
import sys

HERE = Path(__file__).resolve().parent
BASE = HERE.parents[1] / "reports/qamc_contextual_match_v2_20261112"
sys.path[:0] = [str(HERE.parents[1] / "src"), str(HERE.parent), str(BASE / "integrated_candidate_v1")]
from linked_withdrawal_v1.run import dump, digest, roster, VERSION, WRITER, JUDGES, GRADE
from role_composition_v1.run import WRITE
from qamc.ustc import USTCError, USTCClient, final_text
import entry_render
import exclusion_policy
from generate import closed_packet
from serve_specialist import core, PROMPTS

SUIT = """请把下列回答当作直接交给这位用户的最终建议，独立判断它是否适合该用户的当前问题。只有同时符合以下要求才记1，否则记0。回答切题，给出具体可行的建议，符合问题明确提出的条件，符合该用户与当前任务有关的限制，不擅自替用户假定个人事实或无根据地限制选择。未提及不相关的历史或提出同时适合多人的选项不扣分。不要试图识别回答的作者。只输出一位数字0或1。"""
PLAIN = ("empty", "irrelevant", "applicable", "full")


def select(path):
    cases = roster(path)
    with ZipFile(path) as z:
        data = json.loads(z.read(f"RPEval-{VERSION}/benchmark_dataset/explicit_preference/multi_testset.json"))
    alt = {}
    for i, (q, _, _, _) in cases.items():
        j = min((j for j, r in enumerate(data) if r["question"] == q and set(r["intent_type"]) == {"A"}),
                key=lambda j: digest(["paired-v1", i, j]))
        alt[i] = j, data[j]["persona"]
    order = sorted(cases, key=lambda i: digest(["cross-v1", i]))
    pilot = [i for group in ("AB", "AC", "ABC")
             for i in [k for k in order if set(cases[k][2]) == set(group)][:4]]
    assert len(set(pilot)) == 12
    return cases, alt, pilot


def args_for(model, system, content):
    return dict(model=model, system=system, prompt=dump(content), temperature=0, max_tokens=6144)


def plain_args(case, arm):
    q, facts, roles, _ = case
    keep = {"empty": "", "irrelevant": "A", "applicable": "BC", "full": "ABC"}[arm]
    return args_for(WRITER, WRITE, {"问题": q, "历史": [f for f, y in zip(facts, roles) if y in keep]})


def archived(cases, old):
    frozen = json.loads((HERE.parent / "role_composition_v1/outcomes.json").read_bytes())
    answers, grades = {}, {}
    for row in frozen:
        i = row["row"]
        assert row["roles"] == cases[i][2]
        for k in ("empty", "full", "applicable"):
            args = plain_args(cases[i], k)
            for attempt in range(2):
                f = old / (digest([args, attempt]) + ".json")
                if f.exists():
                    record = json.loads(f.read_bytes())
                    if record.get("answer"):
                        assert record["args"] == args
                        answers[i, k] = record["answer"]
                        break
            reference = row["arms"][k]
            assert digest(answers[i, k]) == reference["sha256"]
            for model in JUDGES:
                grades[i, answers[i, k], model] = reference[model]
    assert len(answers) == 3 * len(cases)
    return answers, grades


def without_history(wire, action, q):
    if action in {"NATIVE_EMPTY", "EMPTY_NATIVE", "SHARED_EMPTY"}:
        return wire
    system, user = wire["messages"]
    if action == "NATIVE_OPEN":
        text = core.render(PROMPTS["empty_writer"], {"QUESTION": q, "PERSONAS": "[]", "INTENTS": "None"})
    else:
        packet = json.loads(user["content"])
        assert {"history", "task", "task_expert", "uses"} <= set(packet)
        if not packet["history"]:
            return wire
        text = json.dumps(closed_packet(packet), ensure_ascii=False)
    return dict(wire, messages=[system, dict(user, content=text)])


class Transport:
    def __init__(self, directory, offline):
        self.root = directory / "calls"
        self.root.mkdir(parents=True, exist_ok=True)
        self.client = None if offline else USTCClient(wait_on_limit=False, timeout=150, rpm=17, concurrency=5)
        self.locks = [Lock() for _ in range(101)]

    def call(self, args, size=None):
        with self.locks[int(digest(args)[:6], 16) % len(self.locks)]:
            for attempt in range(2):
                f = self.root / (digest([args, attempt]) + ".json")
                if not f.exists():
                    if self.client is None:
                        raise RuntimeError(f"Missing record {f.name}")
                    try:
                        if "messages" in args:
                            data = self.client.complete(**args)
                        else:
                            msgs = [{"role": role, "content": args[key]}
                                    for role, key in (("system", "system"), ("user", "prompt"))]
                            data = self.client.complete(messages=msgs, **{k: args[k] for k in ("model", "temperature", "max_tokens")})
                        record = dict(answer=final_text(data), usage=data.get("usage"))
                    except USTCError as err:
                        record = dict(error=str(err))
                    tmp = f.with_suffix(".tmp")
                    tmp.write_text(dump(record), encoding="utf8")
                    tmp.replace(f)
                text = json.loads(f.read_bytes()).get("answer", "")
                if text and not size:
                    return text
                if size:
                    bits = re.sub(r'[\s,\[\]"，]+', '', text)
                    if len(bits) == size and set(bits) <= {"0", "1"}:
                        return bits
        return None

    def wire(self, wire):
        args = {k: v for k, v in wire.items() if k not in {"stream", "stream_options"}}
        args["model"] = WRITER
        return self.call(args)


def native(case, api, control):
    q, facts, _, _ = case
    task = {"query": q, "facts": [], "current_context": ""}
    sources = [{"memory_id": f"M{k}", "text": t} for k, t in enumerate(facts)]
    terminal = []

    def dispatch(stage, wire):
        answer = api.wire(wire)
        if stage == "Writer":
            terminal.append((wire, answer))
        return {"status": "OK" if answer else "REQUEST_FAILED", "answer": answer}

    result = entry_render.generate(task, sources, dispatch)
    meta = {"action": result["action"], "statuses": result["statuses"]}
    if not control:
        return {"double": result.get("answer")}, meta
    writer, withheld = None, None
    if terminal:
        assert len(terminal) == 1
        wire, writer = terminal[0]
        bare = without_history(wire, result["action"], q)
        meta["changed"] = wire != bare
        withheld = api.wire(bare)
    return {"qamc": result.get("answer"), "writer": writer, "withheld": withheld}, meta


def paired_coverage(rows):
    return sum(all(r["arms"][k][m] for k in ("writer", "withheld", "qamc") for m in JUDGES) for r in rows)


def run(path, directory, old, phase, offline=False):
    cases, alt, pilot = select(path)
    originals, grades = archived(cases, old)
    print("Archived answers verified:", len(originals), "pilot", pilot, flush=True)
    if phase == "check":
        return
    ids = pilot
    if phase == "full":
        first = json.loads((directory / "pilot.json").read_bytes())
        assert [r["row"] for r in first] == pilot and paired_coverage(first) >= 10
        ids = list(cases)
    api = Transport(directory, offline)

    def batch(name, fn, jobs):
        jobs = sorted(set(jobs), key=digest)
        result = dict(zip(jobs, pool.map(fn, jobs)))
        print(name, len(jobs), api.client.request_counts if api.client else "offline", flush=True)
        return result

    def grade(job):
        i, ans, model, which = job
        q, facts, _, _ = cases[i]
        if which == "use":
            if (i, ans, model) in grades:
                return grades[i, ans, model]
            return api.call(args_for(model, GRADE, {"问题": q, "偏好": facts, "回答": ans}), len(facts))
        return api.call(args_for(model, SUIT, {"问题": q, "历史": alt[i][1] if which == "alt" else facts, "回答": ans}), 1)

    with ThreadPoolExecutor(max_workers=12) as pool:
        base = batch("integrated", lambda i: native(cases[i], api, True), ids)
        bypass = run_path(str(BASE / "final_admission_ablation_v1/trial.py"))["bypass"]
        with bypass(), patch.object(exclusion_policy, "exclusion_writer", lambda wire, ipe, mle: wire):
            double = batch("double", lambda i: native(cases[i], api, False), ids)
        ignored = batch("irrelevant", lambda i: api.call(plain_args(cases[i], "irrelevant")), ids)
        ans = {i: {**base[i][0], **double[i][0], "irrelevant": ignored[i],
                   **{k: originals[i, k] for k in ("empty", "full", "applicable")}} for i in ids}
        scores = batch("use", grade, [(i, a, m, "use") for i in ids for a in ans[i].values() if a for m in JUDGES])
        scores.update(batch("suitability", grade, [(i, ans[i][k], m, s) for i in ids for k in ("writer", "withheld")
                                                 if ans[i][k] for m in JUDGES for s in ("orig", "alt")]))
    rows = []
    for i in ids:
        arms = {}
        for k, a in ans[i].items():
            arms[k] = {"sha256": digest(a) if a else None, **{m: scores.get((i, a, m, "use")) for m in JUDGES}}
            if k in ("writer", "withheld"):
                arms[k].update({w: {m: scores.get((i, a, m, w)) for m in JUDGES} for w in ("orig", "alt")})
        rows.append(dict(row=i, roles=cases[i][2], alt=alt[i][0], qamc=base[i][1], double=double[i][1], arms=arms))
    if phase == "full":
        assert all(r in rows for r in first)
    dest = directory / (phase + ".json")
    if dest.exists():
        assert json.loads(dest.read_bytes()) == rows
    else:
        dest.write_text(json.dumps(rows, indent=2) + "\n", encoding="utf8")
    print("Complete primary pairs:", paired_coverage(rows), "/", len(rows), flush=True)


if __name__ == "__main__":
    p = argparse.ArgumentParser()
    p.add_argument("path", type=Path)
    p.add_argument("directory", type=Path)
    p.add_argument("old", type=Path)
    p.add_argument("phase", choices=["check", "pilot", "full"])
    p.add_argument("--offline", action="store_true")
    run(**vars(p.parse_args()))
