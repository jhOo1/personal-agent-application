"""Create private, arm-masked packets for the six pre-read decisions from writer receipts only."""
import hashlib
import json
import secrets

from summarize_release import ALL, BASE, PRIVATE, READ, ROOT, RUN, read_receipt
from trial_release import archived_rows, sha


def short(uid):
    return hashlib.sha256(uid.encode()).hexdigest()[:12]


def save_once(path, value):
    if path.exists():
        if READ(path) != value:
            raise ValueError("A saved masked packet changed")
        return
    with path.open("x") as f:
        json.dump(value, f, ensure_ascii=False, indent=2)


def main():
    pin = READ(PRIVATE/"TRIAL_FROZEN.json")
    original = archived_rows()
    selected = {u:c for u,c in pin["cards"].items() if u.endswith(("/explicit/106", "/implicit/029",
                "/implicit/115", "/implicit/105")) or short(u) == "99b5b5fa0e3b" or c["domain"] == "BenchPreS"}
    if len(selected) != 6:
        raise ValueError("Pre-read witness roster differs")
    comp = {(u,a):wire for u,a,_,wire in READ(PRIVATE/"COMPILED.json") if u in selected}
    cache = READ(PRIVATE/"ReleaseActor_DEVELOPMENT_CACHE.json")
    received = {}
    for path in [p for p in (RUN/"ReleaseActor"/"visible").glob("*/record.json")
                 if READ(p)["unit"]["root_id"] in selected]:
        rec, wire, reply = read_receipt(path,pin["service"])
        if rec["status"] != "PENDING_DELIVERY_UNKNOWN" or (PRIVATE/"SETTLED.json").exists():
            received[rec["unit"]["root_id"],sha(wire)] = wire,reply
    for uid,digest,ref in cache:
        if uid in selected:
            rec, wire, reply = read_receipt(ROOT/ref["archive"],pin["service"])
            if sha(wire) != digest or rec["unit"]["root_id"] != uid:
                raise ValueError("Source cache identity differs")
            received[uid,digest] = wire,reply
    masked = PRIVATE/"masked_behavior"
    masked.mkdir(exist_ok=True,mode=0o700)
    for u,c in selected.items():
        base = original[u]
        if sha(base) != c["original_row_digest"]:
            raise ValueError("Original answer changed")
        answers = {}
        for arm in ALL:
            if arm == BASE or comp[u,arm] == c["writer"]:
                answers[arm] = (base["actor_status"],base["answer"])
            else:
                wire = comp[u,arm]
                pair = received.get((u,sha(wire)))
                if pair is None:
                    break
                if pair[0] != wire:
                    raise ValueError("Writer payload differs")
                answers[arm] = pair[1]["status"],pair[1]["answer"]
        if len(answers) != len(ALL):
            continue
        tag = short(u)
        key = PRIVATE/("masked_behavior_key_"+tag+".json")
        if not key.exists():
            unique = list(dict.fromkeys(answers.values()))
            secrets.SystemRandom().shuffle(unique)
            save_once(key,{arm:chr(65+unique.index(answer)) for arm,answer in answers.items()})
        indices = READ(key)
        unique_answers = {indices[a]:{"status":s,"answer":t} for a,(s,t) in answers.items()}
        if len(unique_answers) != len(set(answers.values())):
            raise ValueError("Masked key is inconsistent")
        save_once(masked/(tag+".json"), {"task":c["packet"]["task"],"sources":c["sources"],
                                         "drafts":dict(sorted(unique_answers.items()))})
    print("Complete masked tasks:",len(list(masked.glob("*.json"))),"/",len(selected))


if __name__ == "__main__":
    main()
