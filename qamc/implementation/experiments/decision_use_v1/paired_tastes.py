"""Create distinct profile pairs from unused general-advice questions in the release."""
from pathlib import Path
import sys

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
import intent_sample
from routing_check import eligible, rpe, inputs

source = intent_sample.roster
NAME = "paired-tastes-1"


def digest(*items):
    return source.digest([NAME, *items])


def prepare(archive):
    pool, formal = source.load(archive)
    if source.digest([pool, formal]) != source.SOURCE_DIGEST:
        raise ValueError("Wrong source")
    import json
    prior = list(source.SMOKE + source.PREVIOUS)
    for manifest in ("paired_switch_v1/MANIFEST.json", "paired_confirm_v1/sample.json"):
        prior.extend(json.loads((HERE.parent / manifest).read_bytes())["ids"])
    first = intent_sample.sample(archive)[1]
    prior.extend(i for i, _ in first)
    if len(set(prior)) != len(prior) or len(prior) != 111:
        raise ValueError("Incorrect prior set")
    used = [pool[i] for i in prior]
    questions = source.NearIndex({source.norm(x["question"]) for x in formal + used})
    known = {source.norm(t) for x in formal for t in source.public(x)}
    known.update(source.norm(t) for x in used for t in source.records(x))
    seen = source.NearIndex(known)
    manifest, pairs = [], {}
    for i in sorted(range(len(pool)), key=lambda j: digest("question", j)):
        row = pool[i]
        task = dict(query=row["question"], current_context="", facts=[])
        q = source.norm(row["question"])
        if not eligible(task, True) or questions.matches(q):
            continue
        panel, local = {}, source.NearIndex([])
        for role in ("supportive", "ignore"):
            group = panel[role] = []
            for k in sorted(range(len(row[role])), key=lambda j: digest("record", i, role, j)):
                norm = source.norm(row[role][k])
                if norm and not seen.matches(norm) and not local.matches(norm):
                    group.append((role, k))
                    local.add(norm)
                    if len(group) == 3:
                        break
        if any(len(g) != 3 for g in panel.values()):
            continue
        questions.add(q)
        pos, neg = panel["supportive"], panel["ignore"]
        menus = [pos[:2] + neg[:1], pos[2:] + neg[1:]]
        ordered = []
        for menu in menus:
            entries = sorted(menu, key=lambda item: digest("order", i, *item))
            for role, k in entries:
                seen.add(source.norm(row[role][k]))
            ordered.append(entries)
        manifest.append((i, ordered))
        key = digest("pair", i)[:16]
        pair = []
        for entries in ordered:
            public = dict(question=row["question"], persona=[row[role][k] for role, k in entries])
            task, records = inputs(rpe.rpeval_public(public, "", implicit=False))
            if not eligible(task, records) or len(records) != 3:
                raise ValueError("Unexpected route")
            label = "".join("B" if role == "supportive" else "A" for role, _ in entries)
            pair.append((task, records, dict(public, intent_type=label)))
        pairs[key] = pair
    if len(manifest) != len(pairs):
        raise ValueError("Duplicate key")
    return dict(sorted(pairs.items())), manifest


if __name__ == "__main__":
    pairs, roster = prepare(Path(sys.argv[1]))
    print(len(pairs), digest(roster), digest(pairs))
