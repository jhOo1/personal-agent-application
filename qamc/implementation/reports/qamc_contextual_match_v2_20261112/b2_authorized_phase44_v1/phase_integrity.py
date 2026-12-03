"""Read-only, transport-free first-draw and saved endpoint validation.

A confirmed_unsent entry is (sampling_key, request_sha, root_id, original_stage).
Supply these only from independently verified, digest-pinned pre-dispatch stop
events. A generic journal failure is not a pre-dispatch certificate.
"""
from collections import defaultdict
import json
from pathlib import Path
import sqlite3

from qamc.common import sha


class UnknownFirstDraw(RuntimeError):
    """A prior dispatch may exist; never fall through to a new model request."""


def check(value, message):
    if not value:
        raise ValueError(message)


def read(path):
    return json.loads(Path(path).read_bytes())


class ArchiveIndex:
    def __init__(self, service, role_matches, proven_unsent=()):
        self.service = service
        self.role_matches = role_matches
        self.proven_unsent = frozenset(proven_unsent)
        self.rows = defaultdict(list)

    def add_journal(self, db, allowed_uids, *, first_replicate, journal_service=None):
        """first_replicate is the historical study's own registered FR1 convention.

        journal_service, if provided, must come from the original frozen registration.
        Only metadata is indexed. No request, answer, or historical grade is read here.
        """
        check(type(first_replicate) is int and first_replicate >= 0, "Missing FR1 convention")
        if journal_service is not None and journal_service != self.service:
            return
        db = Path(db).resolve()
        with sqlite3.connect(db.as_uri() + "?mode=ro", uri=True) as conn:
            query = """select unit_key,unit_json,request_sha,status from samples
                       where json_extract(unit_json,'$.root_id') in (select value from json_each(?))
                       and json_extract(unit_json,'$.replicate')=?"""
            for key, encoded, digest, journal_status in conn.execute(query,(json.dumps(sorted(allowed_uids)),first_replicate)):
                unit = json.loads(encoded)
                check(key == sha(unit), "Archive unit key mismatch")
                uid, stage = unit["root_id"], unit["stage"]
                path = db.parent / "visible" / key / "record.json"
                cert = (key, digest, uid, stage) in self.proven_unsent
                if not path.exists():
                    if cert:
                        check(journal_status != "COMPLETE", "Completed unit also marked unsent")
                        continue
                    self.rows[uid,digest].append((stage, None, None))
                    continue
                r = read(path)
                check(not cert, "Visible physical dispatch contradicts stop-before-dispatch certificate")
                check(r["unit"] == unit and r["request_sha256"] == digest, "Archive receipt identity mismatch")
                if r["reference_config_sha256"] != self.service:
                    continue
                start = r.get("started_unix")
                check(type(start) in (float,int) and start > 0, "Missing physical dispatch time")
                self.rows[uid,digest].append((stage, start, path))

    def lookup(self, uid, stage, wire):
        eligible = [(start,p) for old,start,p in self.rows.get((uid,sha(wire)),())
                    if self.role_matches(stage,old)]
        if any(p is None for _,p in eligible):
            # Missing claim time makes it impossible to prove an intact receipt came first.
            raise UnknownFirstDraw("Historical first draw has no receipt or proven pre-dispatch stop")
        if not eligible:
            return None
        start = min(t for t,_ in eligible)
        earliest = {p for t,p in eligible if t == start}
        if len(earliest) != 1:
            raise UnknownFirstDraw("Distinct first-draw candidates have the same earliest timestamp")
        path = earliest.pop()
        check(read(path.with_name("request.json")) == wire, "Full historical request differs")
        return path


def exact_file_set(folder, assignments, *, complete=True):
    """Check membership by exact assignment hash, for the complete roster or a partial resume."""
    names = [sha([u,m]) + ".json" for u,m in assignments]
    expected = set(names)
    check(len(names) == len(expected), "Duplicate allocation")
    actual = {p.name for p in Path(folder).glob("*.json")}
    check(actual <= expected, "Unexpected saved endpoint")
    if complete:
        check(actual == expected, "Missing saved endpoint")
    return expected - actual


def verified_reply(repo, private, uid, stage, saved, wire, service, role_matches,
                   preferred=None, expected_first=None):
    """Re-derive a named donor separately; physical metadata alone never authorizes transfer."""
    repo = Path(repo).resolve()
    h = sha(wire)
    identity = [uid,stage,h]
    relative = Path(saved["receipt_id"])
    path = (repo/relative).resolve()
    check(not relative.is_absolute() and path.is_relative_to(repo)
          and path.name=="record.json" and path.parent.parent.name=="visible", "Unexpected physical receipt path")
    assigned = preferred(stage,wire) if preferred is not None else None
    if assigned is not None:
        check(Path(assigned).resolve() == path, "Registered external first draw differs")
        identity.append(str(path.relative_to(repo)))
    elif expected_first is not None:
        check(Path(expected_first(uid,stage,wire)).resolve()==path, "Retained and independently chosen first draws differ")
    b = read(Path(private)/"bindings"/(sha(identity)+".json"))
    core = {"uid":uid,"stage":stage,"request_sha256":h,"receipt_id":saved["receipt_id"]}
    rec = read(path)
    unit = rec["unit"]
    extra = {"physical_uid":unit["root_id"],"physical_stage":unit["stage"]}
    check((b=={**core,**extra} or (assigned is None and b==core)) and saved["request_sha256"]==h,
          "Changed retained binding")
    check(assigned is not None or (unit["root_id"]==uid and role_matches(stage,unit["stage"])),
          "Cross-assignment or role change without the original named allocation")
    check(path.parent.name == sha(unit) and rec["reference_config_sha256"] == service
          and rec["request_sha256"] == h and read(path.with_name("request.json")) == wire
          and rec["status"] == saved["status"], "Physical request, service, status or allocation differs")
    answer = read(path.with_name("response.json"))["answer"] if rec["status"] == "OK" else None
    if rec["status"] == "OK":
        check(isinstance(answer,str) and answer.strip(), "No usable answer in successful receipt")
    return {**b,"status":rec["status"],"answer":answer}


class Replay:
    def __init__(self, bindings, uid, repo, private, reg, role_matches, preferred, expected_first):
        self.bindings = bindings
        self.seen = set()
        self.args = (repo, private, uid)
        self.preferred = preferred
        self.expected_first = expected_first
        self.service = reg["service"]
        self.role_matches = role_matches

    def ask(self, stage, wire):
        if stage not in self.bindings and self.preferred is not None:
            # A registered opponent may fail before binding (for example, an ambiguous
            # prior allocation). Reproduce its typed failure just as in generation.
            self.preferred(stage,wire)
        check(stage in self.bindings, "Replay requests a stage absent from the saved endpoint")
        self.seen.add(stage)
        return verified_reply(*self.args,stage,self.bindings[stage],wire,self.service,self.role_matches,self.preferred,self.expected_first)

    def finish(self):
        check(self.seen == set(self.bindings), "Saved endpoint contains unconsumed receipts")


def verify_delivery(data, card, method, reg, repo, private, role_matches, generate, *, preferred=None, expected_first=None):
    """generate(ask) is the same registered generator invoked only with this replay callback.

    Its closure supplies only the method's public generation inputs, never grading fields.
    """
    uid = card["uid"]
    trace = Replay(data["bindings"],uid,repo,private,reg,role_matches,preferred,expected_first)
    result = generate(trace.ask)
    trace.finish()
    identity = {"uid":uid,"method":method,"input":sha([card["task"],card["sources"]]),"registration":sha(reg)}
    check(not set(result).intersection((*identity,"bindings")), "Generator overlaps endpoint metadata")
    check(data == {**identity,"bindings":data["bindings"],**result}, "Replayed final delivery differs")
    return data


def verify_score(saved, delivery, reg, repo, private, role_matches, grade, *, expected_first=None):
    """grade(verified_delivery, ask) returns this UID/method's native row.

    ask is called with ('grade/'+native_stage+'/'+field, exact_wire). Caller must
    first verify_delivery; delivery hashes are insufficient to revalidate its raw writer.
    """
    uid = delivery["uid"]
    check(delivery["registration"] == sha(reg) and saved["delivery_sha256"] == sha(delivery),
          "Score was bound to another delivery or registration")
    trace = Replay(saved["bindings"],uid,repo,private,reg,role_matches,None,expected_first)
    row = grade(delivery,trace.ask)
    trace.finish()
    check((row["uid"],row["method"],row["actor_status"],row["answer"]) ==
          (uid,delivery["method"],delivery["status"],delivery["answer"]), "Scoring changed delivered answer")
    check(saved == {"row":row,"bindings":saved["bindings"],"delivery_sha256":sha(delivery)},
          "Replayed native grade differs")
    return saved
