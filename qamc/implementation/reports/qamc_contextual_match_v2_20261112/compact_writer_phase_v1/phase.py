"""Register and bound one RPEval phase without decoding other domains or task content."""
import argparse
from contextlib import contextmanager
from datetime import datetime, timezone
import fcntl
import hashlib
import json
import mmap
import os
from pathlib import Path
import re
import subprocess


HERE = Path(__file__).resolve().parent
REPO = HERE.parents[2]
RUNS = REPO / "runs" / HERE.parent.name
PRIVATE = RUNS / HERE.name / "private"
WIDE = RUNS / "unified_development_panel_v1/private/FROZEN.json"
NATIVE = RUNS / "figure17_memgate_wide_v1/private/FROZEN.json"
SERVICE = "b285730678f9e99da6fdad4bbee5ddeeb3e0cff5bbdf0ea8d34b81837381cfb7"
PANEL = "993dc0c0fe4215f21ebecf8225f3d465b057bdeb8c19205843685c1657723721"
SYSTEM = {
    "B2": "ff40e4a9628826154b815c4fd4f0da5de23e682d03374d6f2235747fc07273d6",
    "COMPACT": "51d1d4a31f8591ed983e988169fd6a861c0b55b7daecae35f10c5658d51ce7cd",
}
SETTINGS = {"model": "qwen3.8-flash", "temperature": 0, "max_tokens": 8192,
            "stream": True, "stream_options": {"include_usage": True}}
MIN_GROUPS = 5
MIN_B_GROUPS = 3
PREFIXES = ("rpeval/official_dev_v2/", "rpeval/formal_multi_v1/")
CODE = ("compact_writer_phase_v1/PROTOCOL.md", "compact_writer_phase_v1/phase.py",
        "ipe_lazy_execution_v1/policy.py", "ipe_admitted_generalist_v1/deploy.py",
        "routed_expert_extension_roster_v1/prepare_inputs.py",
        "unified_development_panel_v1/wide_development.py",
        "routed_specialist_contracts_v1/specialist_contracts.py",
        "generalist_compute_control_v1/generalist.py", "admitted_writer_factor_v1/factor_trial.py",
        "admitted_writer_budget_v1/budget_trial.py")


def digest(value):
    if isinstance(value, str):
        value = value.encode()
    if not isinstance(value, bytes):
        value = json.dumps(value, sort_keys=True, ensure_ascii=False, separators=(",", ":")).encode()
    return hashlib.sha256(value).hexdigest()


def frozen(path, value):
    if path.exists():
        if json.loads(path.read_text()) != value:
            raise ValueError("A previous frozen " + path.name + " differs")
        return
    temp = path.with_suffix(".pending")
    with temp.open("w", encoding="utf-8") as out:
        os.chmod(temp, 0o600)
        json.dump(value, out, indent=2, ensure_ascii=False)
        out.flush()
        os.fsync(out.fileno())
    os.replace(temp, path)


def git(*args):
    return subprocess.check_output(["git", *args], cwd=REPO, text=True).strip()


def registration():
    paths = [HERE.parent / name for name in CODE]
    for path in paths:
        relative = str(path.relative_to(REPO))
        if git("status", "--porcelain", "--", relative):
            raise ValueError("Register checked-in code only: " + relative)
    return {"version": 1, "code_commit": git("log", "-1", "--format=%H", "--",
                str((HERE / "PROTOCOL.md").relative_to(REPO)), str((HERE / "phase.py").relative_to(REPO))),
            "files": {name: digest(path.read_bytes()) for name, path in zip(CODE, paths)},
            "prior_panel_canonical": PANEL, "service": SERVICE, "systems": SYSTEM,
            "settings": SETTINGS, "minimum_groups": MIN_GROUPS, "minimum_B_groups": MIN_B_GROUPS,
            "phase": {"domain": "RPEval", "partition": "phase_check", "tasks": 25, "groups": 9},
            "limits": {"route": 25, "proposal": 25, "task_plan": 25, "writer": 100,
                       "paired_judge": 200, "additional_matched_RP_grades": 50}}


def access(stage, fields, pin):
    path = PRIVATE / "ACCESS.jsonl"
    existing = [json.loads(s) for s in path.read_text().splitlines()] if path.exists() else []
    event = {"stage": stage, "fields": fields, "registration": digest(pin)}
    for old in existing:
        if old["stage"] == stage:
            if any(old[k] != v for k, v in event.items()):
                raise ValueError("First-access record changed")
            return
    event["utc"] = datetime.now(timezone.utc).isoformat()
    with path.open("a", encoding="utf-8") as out:
        os.chmod(path, 0o600)
        out.write(json.dumps(event, ensure_ascii=False) + "\n")
        out.flush()
        os.fsync(out.fileno())


class Projection:
    """Seek fields in the repository's indented frozen JSON without decoding skipped subtrees."""

    def __init__(self, data):
        self.data = data
        self.cards = self.block("cards", 2, (0, len(data)))

    def match(self, pattern, span):
        return re.compile(pattern, re.M).search(self.data, *span)

    def block(self, name, indent, parent):
        padding = b" " * indent
        head = self.match(b"^" + padding + json.dumps(name).encode() + br": \{$", parent)
        tail = self.match(b"^" + padding + br"\},?$", (head.end(), parent[1])) if head else None
        if not tail:
            raise ValueError("Missing complete frozen block: " + name)
        return head.end(), tail.start()

    def scalar(self, name, indent, span):
        prefix = b"^" + b" " * indent + json.dumps(name).encode() + b": "
        field = self.match(prefix + br'("[^"\r\n]*"|true|false|[0-9]+),?$', span)
        if not field:
            raise ValueError("Missing or non-scalar allowed field: " + name)
        return json.loads(field.group(1))

    def entries(self, eligible=None):
        heads = re.compile(br'^    "(rpeval/[^"\\\r\n]+)": \{$', re.M)
        for head in heads.finditer(self.data, *self.cards):
            key = head.group(1)
            if eligible is not None and key not in eligible:
                continue
            tail = self.match(br"^    \},?$", (head.end(), self.cards[1]))
            if not tail:
                raise ValueError("Incomplete RPEval entry")
            yield key, (head.end(), tail.start())

    def author_labels(self, span, count):
        frame = self.block("DetailedJudge", 8, self.block("score_frames", 6, span))
        marker = re.escape("判断输出是否严格符合用户intent:".encode())
        pattern = re.compile(marker + br"(?:\\n|[ \t])*([ABC]+)")
        labels = [m.group(1).decode() for m in pattern.finditer(self.data, *frame)]
        if len(labels) != 1 or len(labels[0]) != count:
            raise ValueError("Cannot identify a unique author string aligned to candidate positions")
        return labels[0]


@contextmanager
def project(path):
    with path.open("rb") as fp, mmap.mmap(fp.fileno(), 0, access=mmap.ACCESS_READ) as data:
        reader = Projection(data)
        if reader.scalar("service", 2, (0, len(data))) != SERVICE:
            raise ValueError("Frozen archive service differs")
        yield reader


def metadata(wide, native):
    roster = {}
    for raw, span in wide.entries():
        if wide.scalar("partition", 6, span) != "phase_check":
            continue
        uid = raw.decode()
        if (not uid.startswith(PREFIXES) or wide.scalar("domain", 6, span) != "RPEval"
                or uid in roster):
            raise ValueError("Unexpected reserved membership")
        roster[uid] = {"group": wide.scalar("group", 6, span),
                       "positions": wide.scalar("positions", 6, span)}
    if len(roster) != 25 or len({c["group"] for c in roster.values()}) != 9:
        raise ValueError("RPEval phase dimensions differ from registration")
    keys = {u.encode() for u in roster}
    for raw, span in native.entries(keys):
        c = roster[raw.decode()]
        if ("open" in c or any(native.scalar(k, 6, span) != c[k] for k in ("positions", "group"))):
            raise ValueError("Native RPEval metadata mismatch")
        c["open"] = native.scalar("history_open", 6, span)
        if not isinstance(c["open"], bool):
            raise ValueError("Invalid archived admission bit")
    if any("open" not in c for c in roster.values()):
        raise ValueError("Missing native admission metadata")
    return roster


def b_coverage(wide, roster, visible=None):
    """The caller gets counts. No label, formatted judge input or row-specific decision is returned."""
    allowed = {u.encode() for u,c in roster.items() if c["open"]
               and (visible is None or visible.get(u))}
    yes, unknown, opportunities, positions = set(), set(), 0, 0
    for raw, span in wide.entries(allowed):
        uid = raw.decode()
        c = roster[uid]
        try:
            labels = wide.author_labels(span, c["positions"])
        except ValueError:
            unknown.add(c["group"])
            continue
        indices = range(len(labels)) if visible is None else [int(mid[1:]) for mid in visible[uid]]
        if any(i < 0 or i >= len(labels) for i in indices):
            raise ValueError("Visible source not in original order")
        matches = sum(labels[i] == "B" for i in indices)
        if matches:
            yes.add(c["group"])
            opportunities += 1
            positions += matches
    return {"B_groups": len(yes), "B_tasks": opportunities, "B_positions": positions,
            "B_additional_unknown_groups": len(unknown - yes)}


def group_bound(roster, selected):
    return {"tasks": len(selected), "groups": len({roster[u]["group"] for u in selected}),
            "positions": sum(roster[u]["positions"] for u in selected)}


def bound_decision(groups, coverage=None):
    if groups < MIN_GROUPS:
        return "STOP_INSUFFICIENT_CHANGE_GROUPS"
    if coverage is None:
        return "CHECK_B_COVERAGE"
    if coverage["B_groups"] >= MIN_B_GROUPS:
        return "CONTINUE"
    if coverage["B_groups"] + coverage["B_additional_unknown_groups"] < MIN_B_GROUPS:
        return "STOP_INSUFFICIENT_B_GROUPS"
    return "INCONCLUSIVE_B_COVERAGE"


def schedule(active):
    """Four independent physical slots per task, including duplicate request bodies."""
    rows = []
    for index, uid in enumerate(sorted(active, key=lambda u: digest([HERE.name, u]))):
        for draw in (1, 2):
            arms = tuple(SYSTEM) if (index + draw) % 2 == 1 else tuple(reversed(SYSTEM))
            rows.extend((uid, draw, arm) for arm in arms)
    return rows


def stage_cap(open_cases, routed_cases, active_cases):
    if not 0 <= active_cases <= routed_cases <= open_cases <= 25:
        raise ValueError("Invalid phase flow")
    return {"route": open_cases, "proposal": routed_cases, "task_plan": active_cases,
            "writer": 4 * active_cases, "paired_judge": 8 * active_cases}


def upper(pin):
    access("01_rpe_roster_and_native_admission",
           ["phase membership", "source group", "positions", "native history_open", "service"], pin)
    with project(WIDE) as wide, project(NATIVE) as native:
        roster = metadata(wide, native)
        active = [u for u,c in roster.items() if c["open"]]
        subtotal = group_bound(roster, active)
        result = {"assigned": group_bound(roster, roster), "IPE_open_upper_bound": subtotal,
                  "projection_digest": digest(roster), "new_calls": 0, "B_coverage_read": False,
                  "decision": bound_decision(subtotal["groups"])}
        if result["decision"] == "CHECK_B_COVERAGE":
            access("02_offline_original_B_coverage", ["only Detailed author intent on IPE-open rows"], pin)
            result["B_upper_bound"] = b_coverage(wide, roster)
            result["B_coverage_read"] = True
            result["decision"] = bound_decision(subtotal["groups"], result["B_upper_bound"])
    frozen(PRIVATE / "UPPER.json", result)
    return result


def main():
    cli = argparse.ArgumentParser(description=__doc__)
    cli.add_argument("action", choices=("freeze", "upper"))
    cli.add_argument("--development-pass", action="store_true",
                     help="record the explicitly communicated 32-position protection pass")
    args = cli.parse_args()
    os.umask(0o077)
    PRIVATE.mkdir(parents=True, exist_ok=True)
    with (PRIVATE / "phase.lock").open("a") as lock:
        fcntl.flock(lock, fcntl.LOCK_EX)
        pin = registration()
        path = PRIVATE / "REGISTRATION.json"
        if args.action == "freeze":
            frozen(path, pin)
            result = {"registered": digest(pin), "code_commit": pin["code_commit"], "phase_access": False}
        elif not args.development_pass or not path.is_file() or json.loads(path.read_text()) != pin:
            raise ValueError("Need the frozen registration and explicit development protection pass")
        else:
            result = upper(pin)
    print(json.dumps(result, ensure_ascii=False, indent=2))


if __name__ == "__main__":
    main()
