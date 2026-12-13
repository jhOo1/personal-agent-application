"""Post hoc, read-only diagnostics. Run python -B sensitivity.py ROOT after collection."""
import argparse
from collections import Counter, defaultdict
from contextlib import redirect_stderr, redirect_stdout
from io import StringIO
import json
import os
from pathlib import Path
import sys

sys.dont_write_bytecode = True
import native
import standing_data as data


class AuditError(Exception):
    """Only fixed audit labels may be shown to the caller."""


def check(ok, label):
    if not ok:
        raise AuditError(label)


def guard(event, args):
    if event == "open":
        path, mode, flags = args
        if (mode and any(c in mode for c in "wax+")) or flags & (
                os.O_CREAT | os.O_WRONLY | os.O_RDWR | os.O_TRUNC | os.O_APPEND):
            raise PermissionError
        if isinstance(path, (str, bytes)) and os.fsdecode(path).lower().endswith(
                (".lock", ".env", ".pem", ".key")):
            raise PermissionError
    if event.startswith("socket.") or event in {
            "os.mkdir", "os.rmdir", "os.remove", "os.rename", "os.link", "os.symlink",
            "os.chmod", "os.truncate", "os.system", "subprocess.Popen", "http.client.connect"}:
        raise PermissionError


def sampling(earlier, test, n):
    """Vary only the within-test duplicate rule, never replace an actual trial."""
    frozen = data.choose(earlier, test, n)
    prior_ids = {data.group(x) for x in earlier}
    prior_text = {data.norm(x) for x in earlier}
    groups = defaultdict(list)
    for x in test:
        groups[data.group(x)].append(x)
    alt, seen, actual_seen = [], set(), set()
    blocked = 0
    for gid in sorted(groups, key=lambda x: data.sha(("qamc-stand-g1|" + x).encode())):
        group = groups[gid]
        texts = set(map(data.norm, group))
        if gid in prior_ids or texts & prior_text:
            continue
        first = min(group, key=lambda x: data.sha(("qamc-stand-e1|" + x["example_id"]).encode()))
        text = data.norm(first)
        if len(actual_seen) < n:
            if not texts & actual_seen:
                actual_seen.add(text)
            elif text not in actual_seen:
                blocked += 1
        if len(alt) < n and text not in seen:
            alt.append(first)
            seen.add(text)
    check(actual_seen == set(map(data.norm, frozen)), "sampling replay")
    ids = [r["example_id"] for r in frozen]
    alt_ids = [r["example_id"] for r in alt]
    check(len(set(map(data.group, frozen))) == len(set(ids)) == n, "duplicated assignment")
    report = dict(assigned=n, earlier_group_overlap=len(prior_ids & set(map(data.group, frozen))),
                  earlier_text_overlap=len(prior_text & actual_seen),
                  skipped_only_for_other_group_member=blocked,
                  candidate_only_n=len(alt), common_examples=len(set(ids) & set(alt_ids)),
                  changed_positions=n-sum(a == b for a, b in zip(ids, alt_ids)),
                  same_ordered_sample=ids == alt_ids)
    return frozen, report


def parsed(lines):
    if lines:
        try:
            return native.normalized_calls(lines)
        except (SyntaxError, ValueError, TypeError):
            pass
    return None


def syntax_check(references, drafts, parse_lines):
    """Predictions already have exactly one application of parse_lines in sample_run."""
    gold = [parsed(g) for g in references]
    symmetric = [parsed(parse_lines("\n".join(g))) for g in references]
    out = dict(n=len(gold), frozen_gold_valid=sum(g is not None for g in gold),
               symmetric_gold_valid=sum(g is not None for g in symmetric),
               gold_changed=sum(g != h for g, h in zip(gold, symmetric)), arms={})
    scores = {}
    for arm in data.ARMS:
        preds = [parsed(x.get(arm)) for x in drafts]
        def hits(labels):
            return [int(p is not None and p == g) for g, p in zip(labels, preds, strict=True)]
        old, new = hits(gold), hits(symmetric)
        scores[arm] = old, new
        out["arms"][arm] = dict(frozen=sum(old), symmetric=sum(new),
                                gained=sum(b > a for a, b in zip(old, new)),
                                lost=sum(b < a for a, b in zip(old, new)))
    for i, key in enumerate(("frozen_primary", "symmetric_primary")):
        diff = Counter(a-b for a, b in zip(scores["compiled"][i], scores["prior"][i]))
        out[key] = dict(wins=diff[1], ties=diff[0], losses=diff[-1])
    return out


def author_check(references, drafts, scorers):
    """Keep prepared prediction lines exactly as stored, varying only the AST gate."""
    def score(prefix, ns, g, p):
        try:
            return native._one(ns, prefix, list(g), list(p))
        except (AssertionError, SyntaxError, OverflowError, RuntimeError) as exc:
            return {prefix + "_error": "other:" + type(exc).__name__}

    def summarize(prefix, rows):
        errs = Counter(r[prefix + "_error"] for r in rows if r[prefix + "_error"])
        valid = [r for r in rows if r[prefix + "_error"] is None]
        f = sum(r[prefix + "_f1"] for r in valid)
        return dict(n=len(rows), valid=len(valid), errors=dict(errs),
                    exact=sum(r[prefix + "_exact"] for r in valid),
                    f1_valid_pct=round(100*f/len(valid), 4) if valid else None)

    result = {}
    for arm in data.ARMS:
        preds = [row.get(arm, []) for row in drafts]
        gated = [p if parsed(p) is not None else [] for p in preds]
        out = dict(nonempty_suppressed=sum(a != b for a, b in zip(preds, gated)))
        for prefix, ns in zip(("nlsi", "taps"), scorers, strict=True):
            before, after = [], []
            for g, p, masked in zip(references, preds, gated, strict=True):
                first = score(prefix, ns, g, masked)
                before.append(first)
                after.append(first if p == masked else score(prefix, ns, g, p))
            out[prefix] = dict(gated=summarize(prefix, before),
                               ungated=summarize(prefix, after))
        result[arm] = out
    return result


class Receipts:
    """Mirror Transport.wire using only existing attempt files. No client or mkdir."""
    def __init__(self, folder, s):
        self.folder, self.s = folder, s
        self.used = set()

    def wire(self, wire):
        args = {k: v for k, v in wire.items() if k not in ("stream", "stream_options")}
        args["model"] = self.s.MODEL
        for attempt in (0, 1):
            path = self.folder / (self.s.ev.digest([args, attempt]) + ".json")
            check(path.is_file(), "missing bound receipt")
            self.used.add(path.name)
            answer = json.loads(path.read_bytes()).get("answer")
            if answer:
                return answer
        return None


def check_writer(wire, system, example, visible, plan, compiled):
    check(set(wire) <= {"model", "messages", "temperature", "max_tokens",
                       "stream", "stream_options"} and wire["temperature"] == 0
          and wire["max_tokens"] == 8192, "writer parameters")
    a, b = wire["messages"]
    check(a == {"role": "system", "content": system} and b["role"] == "user"
          and set(b) == {"role", "content"}, "writer messages")
    payload = json.loads(b["content"])
    task = dict(query=example["question"], facts=[], current_context="")
    history = [dict(memory_id=f"M{i}", text=example["history"][i]) for i in visible]
    check(set(payload) == {"task", "task_expert", "history", "uses"}
          and payload["task"] == task and payload["history"] == history
          and payload["task_expert"] == plan, "writer packet")
    check(isinstance(payload["uses"], dict) and (compiled or payload["uses"] == {}),
          "uses outside compiled")


def verify_writers(root, sample, logs, s):
    folder = root / "test"
    system = data.verified(root, data.PROMPT).decode("utf8").strip() + "\n" + s.SUFFIX
    cohort = json.loads((data.HERE / "cohort.json").read_bytes())
    blinded = [data.blinded(row) for row in sample]
    sha = data.sha(json.dumps(blinded, ensure_ascii=False, separators=(",", ":")).encode())
    check(cohort["sources"] == data.DIGESTS and cohort["test_sha256"] == sha and
          cohort["test"] == [r["example_id"] for r in sample], "roster mismatch")
    expected = dict(sha=sha, model=s.MODEL, system=data.sha(system.encode()), arms=list(data.ARMS))
    check(s.MODEL == s.ev.WRITER == "qwen3.8-flash-next" and
          json.loads((folder / "run.json").read_bytes()) == expected, "run signature")
    reader = Receipts(folder / "calls", s)
    unique, verified = set(), Counter()
    for example, log in zip(blinded, logs, strict=True):
        task = dict(query=example["question"], facts=[], current_context="")
        request = s.ev.core.text_request(s.ev.PROMPTS["plan"], {"task": task}, cap=4096)
        check(s.key(request) == log["stages"]["plan"] and
              json.loads(request["messages"][1]["content"]) == {"task": task}, "plan inputs")
        raw = reader.wire(request)
        try:
            plan = s.ev.core.task_plan(raw)
        except (ValueError, TypeError, KeyError, AttributeError):
            plan = None
        replay, wires = s.prepare(example, reader, system)
        check(replay == {k: v for k, v in log.items() if k != "drafts"} and
              set(wires) == set(log["drafts"]), "controller replay")
        for arm, wire in wires.items():
            check_writer(wire, system, example, log["visible"][arm], plan, arm == "compiled")
            check(s.key(wire) == log["writers"][arm] and
                  s.parse_lines(reader.wire(wire)) == log["drafts"][arm], "writer replay")
            unique.add(s.key(wire))
            verified[arm] += 1
    return dict(verified_slots={a: verified[a] for a in data.ARMS}, distinct_writers=len(unique),
                distinct_attempt_files_read=len(reader.used), binding="reconstructed_request_digest")


def audit(root):
    path = root / "test" / "outputs.json"
    check(path.is_file(), "test outputs not complete")
    logs = json.loads(path.read_bytes())
    check(len(logs) == 200, "test outputs not complete")
    import sample_run as s
    sample, selection = sampling(data.rows(root, "val") + data.rows(root, "train"),
                                 data.rows(root, "test"), 200)
    writers = verify_writers(root, sample, logs, s)
    gold = [r["api_calls"] for r in sample]
    drafts = [r["drafts"] for r in logs]
    return dict(post_hoc=True, sampling=selection, writer_replay=writers,
                symmetric_parser=syntax_check(gold, drafts, s.parse_lines),
                author_slots=author_check(gold, drafts, native._authors(root)))


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("root", type=Path, help="Existing private standing_v1 root")
    args = parser.parse_args()
    # On Windows, tempfile may probe the filesystem before resolving the token cache.
    # Use only the already populated tokenizer directory under this read-only guard.
    if os.environ.get("TEMP") and "TIKTOKEN_CACHE_DIR" not in os.environ:
        cached = Path(os.environ["TEMP"]) / "data-gym-cache"
        if cached.is_dir():
            os.environ["TIKTOKEN_CACHE_DIR"] = str(cached)
    sys.addaudithook(guard)
    try:
        check(__debug__, "assertions required")
        with redirect_stdout(StringIO()), redirect_stderr(StringIO()):
            result = audit(args.root.resolve())
    except AuditError as exc:
        raise SystemExit("Audit stopped: " + str(exc)) from None
    except Exception as exc:
        raise SystemExit("Audit stopped: " + type(exc).__name__) from None
    print(json.dumps(result, indent=2, allow_nan=False))


if __name__ == "__main__":
    main()
