"""Export blinded QAMC-P / reconstructed RP deliveries from the 16 transferred dev tasks."""
import argparse
from collections import Counter, defaultdict
from hashlib import sha256
import json
from pathlib import Path
from random import SystemRandom
from zipfile import ZipFile, ZIP_DEFLATED


def pinned(path, expected):
    raw = path.read_bytes()
    if sha256(raw).hexdigest() != expected:
        raise ValueError(f"Archive differs: {path.name}")
    return json.loads(raw)


def prepare(research, destination):
    base = "qamc_contextual_match_v2_20261112"
    src = research / "reports" / base / "rpeval_reserved_development_v1"
    tasks = pinned(src / "PUBLIC_TASKS.json", "f7c0c8c92402b48817e7651a2dc347150de9355dc9570bee91f681e3bfd34806")
    rows = pinned(src / "RESULT_ROWS.json", "0df7686f953e47bfa871f35283396d2e56b5f965728e47607899b25084864773")
    ours = pinned(research / "runs" / base / "single_development_frozen_system_v2/private/ANSWERS.json",
                  "240c66642c9c4bcbd6b9c1a5e3e5eb2a4197d489f939165e5506ba0766ab8fd6")
    opponents = [r for r in rows if r["method"] == "RPR_PAPER_FULL"]
    assert len(opponents) == len(tasks) == 16 and {r["uid"] for r in opponents} == set(tasks)
    families, pairs = defaultdict(list), {}
    for r in opponents:
        uid = r["uid"]
        assert "/reserve_dev_v1/" in uid
        if ours[uid]["status"] == r["statuses"].get("Actor") == "OK":
            pairs[uid] = {"QAMC-P": ours[uid]["answer"], "RP": r["generation"]["Actor"]}
            families[tasks[uid]["query"]].append(uid)
    assert len(pairs) == 14 and all(len(v) <= 2 for v in families.values())
    assert all(all(isinstance(t, str) and t.strip() for t in p.values()) for p in pairs.values())
    rng = SystemRandom()
    forms = [[], []]
    for siblings in families.values():
        rng.shuffle(siblings)
        forms.sort(key=len)
        for form, uid in zip(forms, siblings):
            form.append(uid)
    assert sorted(map(len, forms)) == [7, 7]
    destination.mkdir(mode=0o700, parents=True, exist_ok=False)
    for name in ("reviewers", "coordinator"):
        (destination / name).mkdir(mode=0o700)
    template = Path(__file__).resolve().parents[1] / "b2_diet_query_specialist_replay_v1/masked_review.html"
    exposures = Counter()
    for index, form in enumerate(forms * 2, 1):
        order = form.copy()
        rng.shuffle(order)
        views, key = [], []
        for item, uid in enumerate(order, 1):
            methods = list(pairs[uid])
            rng.shuffle(methods)
            task = tasks[uid]
            views.append(dict(item=item, task={k: task[k] for k in ("query", "current_context")} |
                              {"facts": task["fixed_facts"]}, sources=[m["text"] for m in task["memories"]],
                              X=pairs[uid][methods[0]], Y=pairs[uid][methods[1]]))
            key.append(dict(item=item, uid=uid, X=methods[0], Y=methods[1], missing=False))
        data = "".join(json.dumps(v, ensure_ascii=False) + "\n" for v in views).encode()
        for k in key:
            k["packet_sha256"] = sha256(data).hexdigest()
        archive = destination / "reviewers" / f"reviewer_{index}.zip"
        with ZipFile(archive, "x", ZIP_DEFLATED) as z:
            z.writestr("pairs.jsonl", data)
            z.write(template, "打开评阅.html")
        keypath = destination / "coordinator" / f"coordinator_{index}.json"
        keypath.write_text(json.dumps(key))
        with ZipFile(archive) as z:
            assert set(z.namelist()) == {"pairs.jsonl", "打开评阅.html"} and z.testzip() is None
            unpacked = z.read("pairs.jsonl")
            decoded = json.loads(keypath.read_bytes())
            assert len(unpacked.splitlines()) == len(decoded) == 7
            for row, k in zip(map(json.loads, unpacked.splitlines()), decoded):
                assert k["packet_sha256"] == sha256(unpacked).hexdigest()
                assert all(row[s] == pairs[k["uid"]][k[s]] for s in ("X", "Y"))
                exposures[k["uid"]] += 1
    assert exposures == Counter({uid: 2 for uid in pairs})
    print("16 allocated, 14 paired; 28 blinded presentations in four verified archives.")


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("research", type=Path)
    parser.add_argument("destination", type=Path)
    args = parser.parse_args()
    prepare(args.research, args.destination)
