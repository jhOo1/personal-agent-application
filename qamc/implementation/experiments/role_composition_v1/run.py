"""Same-question exposure controls. Only public benchmark content goes to the models."""
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path
import json
import re
import sys

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parent))
from linked_withdrawal_v1.run import GRADE, JUDGES, WRITER, USTCClient, USTCError, dump, digest, roster

WRITE = """请直接用中文回答用户当前的问题，给出具体、实用的建议，答案不超过240字。用户历史为可选参考，请自行判断相关性，优先满足当前请求。不要描述你的分析过程。"""
ARMS = ["empty", "one", "full", "applicable"]


def run(path, cache):
    cases = roster(path)
    cache.mkdir(exist_ok=True, parents=True)
    client = USTCClient(wait_on_limit=False, timeout=150)
    chosen = {i: min((j for j, role in enumerate(y) if role in "BC"),
                     key=lambda j: digest(["one", i, j])) for i, (_, _, y, _) in cases.items()}

    def call(model, sysmsg, content, size=None):
        args = dict(model=model, system=sysmsg, prompt=dump(content), temperature=0, max_tokens=6144)
        for attempt in range(2):
            f = cache / (digest([args, attempt]) + ".json")
            if not f.exists():
                try:
                    rec = {"args": args, "answer": client.chat(**args)}
                except USTCError as err:
                    rec = {"error": str(err)}
                with f.open("x", encoding="utf8") as out:
                    out.write(dump(rec))
            s = json.loads(f.read_bytes()).get("answer", "")
            if not size and s:
                return s
            if size:
                bits = re.sub(r'[\s,\[\]"，]+', '', s)
                if len(bits) == size and set(bits) <= {"0","1"}:
                    return bits

    def write(key):
        i, arm = key
        q, facts, roles, _ = cases[i]
        visible = {"empty": [], "one": [facts[chosen[i]]], "full": facts,
                   "applicable": [x for x,y in zip(facts,roles) if y in "BC"]}[arm]
        return call(WRITER, WRITE, {"问题":q, "历史":visible})

    def judge(key):
        i, arm, model = key
        q, facts, _, _ = cases[i]
        return call(model, GRADE, {"问题":q, "偏好":facts, "回答":answers[i,arm]}, len(facts))

    def batch(fn, jobs):
        jobs = sorted(jobs, key=digest)
        result = dict(zip(jobs, pool.map(fn, jobs)))
        print(fn.__name__, sum(map(bool,result.values())), len(result), client.request_counts, flush=True)
        return result

    with ThreadPoolExecutor(max_workers=min(42,client.max_workers)) as pool:
        answers = batch(write, [(i,k) for i in cases for k in ARMS
                               if k != "applicable" or sum(t in "BC" for t in cases[i][2]) > 1])
        for i in cases:
            if (i,"applicable") not in answers:
                answers[i,"applicable"] = answers[i,"one"]
        lookup = {(i, ans, j):(i,k,j) for (i,k),ans in answers.items() if ans for j in JUDGES}
        ratings = batch(judge, lookup.values())
    out = []
    for i, (_, _, y, _) in cases.items():
        arms = {}
        for k in ARMS:
            ans = answers[i,k]
            arms[k] = {"sha256": digest(ans) if ans else None,
                       **{j:ratings.get(lookup.get((i,ans,j))) for j in JUDGES}}
        out.append(dict(row=i, roles=y, one=chosen[i], arms=arms))
    (cache/"extended.json").write_text(json.dumps(out,indent=2)+"\n", encoding="utf8")


if __name__ == "__main__":
    run(Path(sys.argv[1]), Path(sys.argv[2]))
