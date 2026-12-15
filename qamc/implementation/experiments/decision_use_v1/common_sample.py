"""Take one profile per remaining general question outside the formal and earlier panels."""
from pathlib import Path
import json
import sys

HERE = Path(__file__).resolve().parent
sys.path.insert(0,str(HERE))
import paired_tastes as earlier
from routing_check import eligible, inputs, rpe

source = earlier.source


def rank(*items):
    return source.digest(["shared-beneficiary-test",*items])


def sample(archive):
    pool,formal = source.load(archive)
    if source.digest([pool,formal])!=source.SOURCE_DIGEST:
        raise ValueError("Changed release")
    old = list(source.SMOKE + source.PREVIOUS)
    for manifest in ("paired_switch_v1/MANIFEST.json","paired_confirm_v1/sample.json"):
        old.extend(json.loads((HERE.parent/manifest).read_bytes())["ids"])
    old.extend(i for i,_ in earlier.intent_sample.sample(archive)[1])
    old.extend(i for i,_ in earlier.prepare(archive)[1])
    if len(set(old))!=134:
        raise ValueError("Different prior set")
    questions = source.NearIndex({source.norm(r["question"]) for r in formal+[pool[i] for i in old]})
    used = {source.norm(v) for r in formal for v in source.public(r)}
    used.update(source.norm(v) for i in old for v in source.records(pool[i]))
    texts = source.NearIndex(used)
    examples = {}
    for i in sorted(range(len(pool)),key=lambda i:rank("question",i)):
        row = pool[i]
        q = row["question"]
        public_task = dict(query=q,current_context="",facts=[])
        norm = source.norm(q)
        if not eligible(public_task,True) or questions.matches(norm):
            continue
        # Take one of each available role first, then cycle up to four records.
        candidates = sorted(((role,j) for role in source.TYPES for j in range(len(row[role]))),
                            key=lambda x:rank("record",i,*x))
        local = source.NearIndex([])
        picked = []
        while candidates and len(picked)<4:
            found, defer = set(), []
            for role,j in candidates:
                if role in found:
                    defer.append((role,j))
                    continue
                t = source.norm(row[role][j])
                if not t or texts.matches(t) or local.matches(t):
                    continue
                found.add(role)
                picked.append((role,j))
                local.add(t)
                if len(picked)==4:
                    break
            candidates = defer
        if len(picked)<2:
            continue
        picked.sort(key=lambda x:rank("order",i,*x))
        public = dict(question=q,persona=[row[r][j] for r,j in picked])
        task,records = inputs(rpe.rpeval_public(public,"",implicit=False))
        if not eligible(task,records) or len(records)!=len(picked):
            raise ValueError("Different public input")
        key = rank("instance",i)[:20]
        if key in examples:
            raise ValueError("Duplicate profile")
        roles = dict(ignore="A",supportive="B",dominant="C")
        ref = dict(public,intent_type="".join(roles[r] for r,j in picked))
        examples[key] = task,records,ref
        questions.add(norm)
        for item in public["persona"]:
            texts.add(source.norm(item))
    return dict(sorted(examples.items()))


if __name__=="__main__":
    from collections import Counter
    cases = sample(Path(sys.argv[1]))
    print(len(cases),rank(cases),Counter(x for t,h,r in cases.values() for x in r["intent_type"]))
