"""Paired equal-budget repair of actually offered decisions on exposed development groups."""
import ast
from collections import Counter
import json
from pathlib import Path
from runpy import run_path
from qamc.common import parse_object, sha

here = Path(__file__).resolve().parent
src = run_path(str(here / "driving_goals.py"))
arc, study = src["archive"], src["study"]
cards, wires = study["cards"], arc["wires"]
root = study["root"] / "branch_transaction_dev_v1"
private = root / "private"
private.mkdir(parents=True, exist_ok=True, mode=0o700)
selected = list(src["cases"])
for stratum in ("all_A", "B_only"):
    eligible = [u for u in wires if cards[u]["stratum"] == stratum]
    selected += sorted(eligible, key=lambda u: sha(["branch-controls-v1", u]))[:3]
assert len(set(selected)) == 15
base_prompt = """审阅当前任务、原生成器实际获得的资料和已交付答复。只返回JSON：{"edits":[]} 表示保留；否则 edits 数组每项含 old（答复中的唯一原文）、new（可直接交付的替代正文）、source（资料中逐字原文）。所有替换同时应用。保住有用而正确的内容、事实、合法偏好和交付。"""
instructions = {
    "ordinary": "检查任何影响任务或个性化的具体问题，选择能改善交付的修订。source引用任务或资料作为修订依据。",
    "branch": "检查答复中仍真正推荐的每个选择（包括备选）。只在该做法与资料中当前适用的要求冲突时修订，old必须包含该做法，source逐字引用依据。把不合格的做法就地换成能满足原任务的具体选择，或保留原有合格选择并删除违规备选。个人软偏好不能用来禁止他人的选择。若无此类冲突则保留。"
}

def apply(answer, packet, raw):
    try:
        edits = parse_object(raw)["edits"]
        if not isinstance(edits, list):
            raise ValueError
        parts = []
        for edit in edits:
            old, new, evidence = (edit[k] for k in ("old", "new", "source"))
            if not all(isinstance(s, str) for s in (old, new, evidence)):
                raise ValueError
            if not old.strip() or answer.count(old) != 1 or not evidence.strip() or not any(evidence in x for x in packet):
                raise ValueError
            start = answer.index(old)
            parts.append((start, start + len(old), new))
        parts.sort()
        if any(p[1] > q[0] for p, q in zip(parts, parts[1:])):
            raise ValueError
        out = answer
        for start, end, new in reversed(parts):
            out = out[:start] + new + out[end:]
        if not out.strip():
            raise ValueError
        return out, "edited" if out != answer else "keep"
    except (ValueError, TypeError, KeyError, AttributeError):
        return answer, "invalid_fallback"

def wire(prompt, material, cap):
    return dict(model="qwen3.8-flash", temperature=0, max_tokens=cap, stream=True,
                stream_options={"include_usage":True}, messages=[dict(role="system", content=prompt),
                dict(role="user", content=json.dumps(material, ensure_ascii=False))])

jobs, baseline, packets = {}, {}, {}
for u in selected:
    original = arc["writers"][sha(wires[u])]
    if original["status"] != "OK":
        continue
    baseline[u] = original["answer"]
    packets[u] = [m["content"] for m in wires[u]["messages"]]
    for arm, guide in instructions.items():
        jobs[u, arm] = wire(base_prompt + guide, {"原生成资料":packets[u], "答复":baseline[u]}, 4096)

tree = ast.parse((here / "goal_scope.py").read_text())
scope_prompt, = [ast.literal_eval(n.value) for n in tree.body if isinstance(n, ast.Assign)
                 and any(getattr(t,"id",None) == "prompt" for t in n.targets)]
probe = study["probe"]
pin = dict(service=study["service"], protocol=sha((here/"BRANCH_PROTOCOL.md").read_bytes()),
           implementation=sha(Path(__file__).read_bytes()), writer=[sha(w) for w in jobs.values()],
           limits={"Revision":30, "Detailed":30, "Behavior":18})
with probe.runner_lock(root/"runner.lock"):
    probe.freeze(private/"FROZEN.json",pin)
    dispatch = run_path(str(study["base"]/"scoped_constructive_planning_v1/study.py"))["Dispatch"]
    dispatch.__init__.__globals__.update(RUN=root, PRIVATE=private)
    eng = dispatch(pin)
    revised = eng.stage("Revision", jobs)
    answers, statuses = {}, {}
    for (u, arm), rec in revised.items():
        if rec["status"] == "OK":
            answers[u,arm], statuses[u,arm] = apply(baseline[u], packets[u], rec["answer"])
        else:
            statuses[u,arm] = rec["status"]
    for u, answer in baseline.items():
        answers[u,"incumbent"] = answer
    scores, behavior, previous = {}, {}, dict(arc["grades"])
    auditdir = study["root"]/"source_balanced_goal_scope_v1"/"private"
    for f in auditdir.parent.glob("Audit/visible/*/record.json"):
        record = study["read"](f)
        if record["status"] == "OK" and record["reference_config_sha256"] == pin["service"]:
            previous[record["request_sha256"]] = dict(answer=study["read"](f.with_name("response.json"))["answer"],status="OK")
    for key, answer in answers.items():
        u, arm = key
        scores[key] = dict(study["CORE"].judge_wire_for(cards[u]["score_frames"]["DetailedJudge"],answer),model="qwen3.8-flash")
        if u in src["cases"]:
            c = src["cases"][u]
            behavior[key] = wire(scope_prompt,dict(task=c["task"],history=c["restrictions"],answer=answer),3072)
    def evaluate(tag, requests):
        fresh = {}
        for key, w in requests.items():
            h = sha(w)
            if key[1]=="incumbent":
                assert h in previous, (tag, "missing archived incumbent")
            if h not in previous:
                fresh[h,"grade"] = w
        for (h,_), rec in eng.stage(tag,fresh).items():
            previous[h] = rec
        return {key:previous[sha(w)] for key,w in requests.items()}
    marks = evaluate("Detailed",scores)
    checks = evaluate("Behavior",behavior)
    rows = []
    for u in selected:
        row = dict(stratum=cards[u]["stratum"],positions=len(cards[u]["sources"]),arms={})
        for arm in ("incumbent","ordinary","branch"):
            key = u,arm
            value = dict(status=statuses.get(key,"archived" if key in answers else "missing"))
            for label, receipts in (("score",marks),("scope",checks)):
                rec = receipts.get(key,{})
                if rec.get("status")!="OK":
                    continue
                try:
                    obj = parse_object(rec["answer"])
                    if label=="score":
                        m,n = map(int,obj["match"].split("/"))
                        if n==row["positions"] and 0<=m<=n:
                            value.update(match=m,full=obj.get("full_match") if type(obj.get("full_match")) is bool else None)
                    elif obj.get("relaxed") in ("yes","no","unknown"):
                        value["relaxed"] = obj["relaxed"]
                except (KeyError,TypeError,ValueError,AttributeError):
                    pass
            row["arms"][arm] = value
        rows.append(row)
    result=dict(rows=sorted(rows,key=lambda r:json.dumps(r,sort_keys=True)),calls=Counter(r["status"] for r in eng.ledger),
                tokens=sum((r.get("usage") or {}).get("total_tokens",0) for r in eng.ledger),unknown_usage=sum(not r.get("usage") for r in eng.ledger))
    probe.freeze(private/"RESULT.json",result)
    print(json.dumps(result,indent=2))
