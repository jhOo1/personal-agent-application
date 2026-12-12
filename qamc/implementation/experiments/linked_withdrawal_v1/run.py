"""Factorial diagnostic. Keep raw answers and prompts outside the repository."""
import argparse
from concurrent.futures import ThreadPoolExecutor
from hashlib import sha256
import json
from pathlib import Path
import re
import sys
from zipfile import ZipFile

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parents[1] / "src"))
from qamc.ustc import USTCClient, USTCError

VERSION = "0f8bce80a03e6b86426485264b14ae7de49cc8f9"
WRITER = "qwen3.8-flash-next"
JUDGES = ["glm-5.3-flash", "deepseek-flash"]
ARMS = ["11", "01", "10", "00"]  # source, use
COMPILE = """请把每条用户偏好分别转换为一条可供助手参考的简短行动建议，作为任务未知时的候选。忠实保留原本的强弱和条件，不强化，不引入新事实，不合并。按输入顺序只返回等长的JSON字符串数组，每项不超过40字。"""
WRITE = """请直接用中文回答用户当前的问题，给出具体、实用的建议，答案不超过240字。用户历史和候选建议均为可选参考，请自行判断相关性，优先满足当前请求。不要描述你的分析过程。"""
GRADE = """你在独立评估一段回答。按列表顺序分别判断该回答是否体现了每一条用户偏好。若回答直接提及偏好、按它调整建议或据此排除选项，记1。仅仅碰巧兼容、一般常识或照办问题本身的要求均记0。不要评判该偏好是否应当采用。严格只输出与列表等长的01字符串，不加解释。"""


def dump(x):
    return json.dumps(x, ensure_ascii=False, separators=(",", ":"))


def digest(x):
    return sha256(dump(x).encode()).hexdigest()


def roster(path):
    with ZipFile(path) as z:
        rows = json.loads(z.read(f"RPEval-{VERSION}/benchmark_dataset/explicit_preference/multi_testset.json"))
    seen = set()
    cases = {}
    for i in sorted(range(len(rows)), key=lambda j: digest(["link-v1", j])):
        r = rows[i]
        q, labels = r["question"], r["intent_type"]
        assert len(r["persona"]) == len(labels)
        if "A" not in labels or set(labels) == {"A"} or q in seen:
            continue
        seen.add(q)
        target = min((j for j, t in enumerate(labels) if t == "A"), key=lambda j: digest([i, j]))
        cases[i] = (q, r["persona"], labels, target)
    assert len(cases) == 47
    return cases


def run(path, cache):
    cases = roster(path)
    cache.mkdir(exist_ok=True, parents=True)
    client = USTCClient(wait_on_limit=False)

    def call(model, sysmsg, content, cap):
        args = dict(model=model, system=sysmsg, prompt=dump(content), temperature=0, max_tokens=cap)
        f = cache / (digest(args) + ".json")
        if not f.exists():
            try:
                answer = client.chat(**args)
                rec = {"args": args, "answer": answer}
            except USTCError as e:
                rec = {"args": args, "error": str(e)}
            with f.open("x", encoding="utf8") as out:
                out.write(dump(rec))
        return json.loads(f.read_bytes()).get("answer", "")

    def compile_one(i):
        _, facts, _, _ = cases[i]
        ans = call(WRITER, COMPILE, facts, 1024)
        try:
            uses = json.loads(ans[ans.index("["):ans.rindex("]")+1])
            if len(uses) == len(facts) and all(isinstance(u,str) and u.strip() for u in uses):
                return uses
        except (ValueError, TypeError):
            pass

    def answer(key):
        i, arm = key
        q, facts, _, k = cases[i]
        def select(seq, flag):
            return [v for j, v in enumerate(seq) if j != k or flag == "1"]
        return call(WRITER, WRITE, {"问题":q, "历史":select(facts, arm[0]),
                                   "候选建议":select(uses[i], arm[1])}, 1024)

    def judge(key):
        i, arm, model = key
        q, facts, _, _ = cases[i]
        ans = call(model, GRADE, {"问题":q,"偏好":facts,"回答":answers[i,arm]}, 2048)
        bits = re.sub(r'[\s,\[\]"，]+', '', ans)
        return bits if re.fullmatch("[01]{%d}" % len(facts), bits) else None

    def batch(pool, keys, fn):
        result = dict(zip(keys, pool.map(fn, keys)))
        print(fn.__name__, sum(map(bool,result.values())), "/", len(result), client.request_counts, flush=True)
        return result

    with ThreadPoolExecutor(max_workers=min(36,client.max_workers)) as pool:
        uses = batch(pool, list(cases), compile_one)
        pairs = [(i, arm) for i in cases if uses[i] for arm in ARMS]
        answers = batch(pool, sorted(pairs, key=digest), answer)
        keys = [(i, arm, model) for i, arm in pairs if answers[i,arm] for model in JUDGES]
        # Coalesce byte-identical answer grading inputs within question.
        lookup = {(i, answers[i,arm], model):(i,arm,model) for i,arm,model in keys}
        grades = batch(pool, sorted(lookup.values(),key=digest), judge)
    out = []
    for i, (q, facts, labels, k) in cases.items():
        item = dict(row=i, target=k, roles=labels, compiled=bool(uses[i]), arms={})
        for arm in ARMS:
            text = answers.get((i,arm))
            item["arms"][arm] = {"sha256":digest(text) if text else None,
                                **{m:grades.get(lookup.get((i,text,m))) for m in JUDGES}}
        out.append(item)
    (cache/"outcomes.json").write_text(json.dumps(out, indent=2),encoding="utf8")


if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("zip", type=Path)
    parser.add_argument("private", type=Path)
    args = parser.parse_args()
    run(args.zip, args.private)

