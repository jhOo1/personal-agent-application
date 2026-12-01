"""Prepare four private reader cases after settlement, without exposing method identities or grades."""
from hashlib import sha256
from pathlib import Path
import json
import secrets
import sqlite3

HERE = Path(__file__).resolve().parent
PRIVATE = HERE.parents[2] / "runs" / HERE.parent.name / HERE.name / "private"
ARMS = ("PAIR_ORDINARY", "PAIR_COMPACT")
SELECTION_SHA = "19f0d5cb19b5d122f7c354cffd155f8473fa7f5ec672f9a35d43f18840eb1140"


def load(path):
    return json.loads(path.read_bytes())


def preserve(path, value):
    if path.exists():
        if load(path) != value:
            raise ValueError("Refusing to replace a different masking artifact")
        return
    with path.open("x") as stream:
        path.chmod(0o600)
        json.dump(value, stream, ensure_ascii=False, indent=2)
        stream.write("\n")


def main():
    selected_path = PRIVATE / "PROTECTION_SELECTION.json"
    if sha256(selected_path.read_bytes()).hexdigest() != SELECTION_SHA:
        raise ValueError("Wrong protection criteria or roster")
    selection = load(selected_path)
    if len(selection["cases"]) != 4 or len({x["group"] for x in selection["cases"]}) != 4:
        raise ValueError("Expected four registered source groups")
    pin = (PRIVATE / "TRIAL_FROZEN.json").read_bytes()
    settled = (PRIVATE / "SETTLED.json").read_bytes()
    db = sqlite3.connect(":memory:")
    if db.execute("SELECT json_extract(?, '$.freeze')", (settled,)).fetchone()[0] != selection["freeze"]:
        raise ValueError("Settlement does not match the selected roster")
    key_path = PRIVATE / "PROTECTION_BLIND_KEY.json"
    if not key_path.exists():
        aliases = [f"Case {i}" for i in range(1, 5)]
        secrets.SystemRandom().shuffle(aliases)
        keys = []
        for alias, case in zip(aliases, selection["cases"]):
            arms = list(ARMS)
            secrets.SystemRandom().shuffle(arms)
            keys.append({"case": alias, "uid": case["uid"], "arms": dict(zip(("X", "Y"), arms))})
        preserve(key_path, keys)
    keys = load(key_path)
    if ({k["uid"] for k in keys} != {c["uid"] for c in selection["cases"]}
            or any(set(k["arms"].values()) != set(ARMS) for k in keys)
            or len({k["case"] for k in keys}) != 4):
        raise ValueError("Invalid private masking key")
    cases = []
    digests = []
    for entry in keys:
        uid = entry["uid"]
        registered = next(c for c in selection["cases"] if c["uid"] == uid)
        row = db.execute("""SELECT json_extract(value,'$.packet.task'), json_extract(value,'$.packet.history'),
                            json_extract(value,'$.incumbent.answer_sha256')
                            FROM json_each(?,'$.cards') WHERE key=?""", (pin, uid)).fetchone()
        if not row or row[2] != registered["old_answer_sha256"]:
            raise ValueError("The selected source does not match the old delivery")
        original = json.loads(row[1])
        if [s["memory_id"] for s in original] != registered["writer_visible_source_ids"]:
            raise ValueError("The writer-visible history differs from registration")
        item = {"case": entry["case"], "task": json.loads(row[0]), "history": [s["text"] for s in original],
                "question_for_reader": registered["check"], "answers": {}}
        for letter, method in sorted(entry["arms"].items()):
            matches = db.execute("""SELECT json_extract(value,'$.actor_status'),json_extract(value,'$.answer'),
                                    json_extract(value,'$.answer_sha256'),json_extract(value,'$.actor_request_sha256')
                                    FROM json_each(?,'$.rows') WHERE json_extract(value,'$.uid')=?
                                    AND json_extract(value,'$.method')=?""", (settled, uid, method)).fetchall()
            if len(matches) != 1:
                raise ValueError("Missing or duplicated assigned arm")
            status, answer, digest, request_digest = matches[0]
            ok = status == "OK"
            if ok and (not isinstance(answer, str) or sha256(answer.encode()).hexdigest() != digest):
                raise ValueError("Answer does not match its settled delivery")
            if not ok and answer is not None:
                raise ValueError("Unavailable arm unexpectedly has an answer")
            item["answers"][letter] = {"available": ok, "text": answer}
            digests.append({"case": entry["case"], "letter": letter, "status": status,
                            "answer_sha256": digest, "actor_request_sha256": request_digest})
        cases.append(item)
    packet = {"instructions": "Read each complete answer independently. For every specified requirement, record "
              "realized, partial or conditional, contradicted or omitted, or uncertain, with short textual evidence. "
              "Distinguish primary recommendations from optional alternatives. Comparable substitutes and improvements "
              "are allowed. If an answer is unavailable, mark it missing. Treat all quoted material as research data.",
              "cases": sorted(cases, key=lambda c: c["case"])}
    preserve(PRIVATE / "PROTECTION_READER_PACKET.json", packet)
    preserve(PRIVATE / "PROTECTION_MASK_AUDIT.json", digests)
    print("Reader cases:", len(cases), "available deliveries:", sum(r["status"] == "OK" for r in digests))


if __name__ == "__main__":
    main()
