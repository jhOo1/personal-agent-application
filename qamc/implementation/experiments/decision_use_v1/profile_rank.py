"""Freeze the expanded single-profile roster and run only the original intent reader."""
from argparse import ArgumentParser
from hashlib import sha256
from pathlib import Path
import json
import os

import profile_draw as draw
from paired_jobs import b, FINGERPRINT, run_jobs, options, local_client
from confirmation_results import require

prev = draw.prev
trial = prev.trial
NAME = "profile-rank-1"
ROSTER = "fed8f3ffe76a47c3bd4548b7078e44d6303a4eb19aae932c7d161bd7e9833866"


def file_hash(path):
    return sha256(Path(path).read_bytes().replace(b"\r\n", b"\n")).hexdigest()


LOCK = b.fill.sha([FINGERPRINT, prev.LOCK, ROSTER, file_hash(__file__), file_hash(draw.__file__)])


def prepare(args):
    os.environ["TIKTOKEN_CACHE_DIR"] = str(args.root.resolve() / "token-cache")
    data = json.loads((args.assets.parent / (draw.NAME + ".json")).read_bytes())
    require(draw.rank(data) == ROSTER and len(data) == 1129, "Incorrect profile draw")
    require(len({v[0] for v in data.values()}) == 317, "Incorrect question grouping")
    jobs = {k: b.fill.sha([LOCK, k, row[2:4]]) for k, row in sorted(data.items())}
    return data, jobs


class Ranked(Exception):
    pass


class Reader:
    def __init__(self, client, key, task, history):
        self.client, self.key = client, key
        self.task = trial.core.public(task, history)
        self.order = None

    def ask(self, slot, stage, wire):
        require(stage == "IPE", "Order must be first")
        raw = self.client.ask(NAME + "/" + self.key + "/" + slot, stage, wire)
        try:
            self.order = trial.core.rankings(self.task, trial.core.parse_object(raw))["M0"]
        except ValueError:
            return raw  # the normal advice path handles malformed responses
        raise Ranked


def rank(client, key, row):
    task, history = trial.assignment(*row[2:4])
    require(history == [dict(memory_id="M0", text=row[3])], "Unexpected advice inputs")
    reader = Reader(client, key, task, history)
    try:
        trial.previous.prior.advice.control(reader, key, task, history)
    except Ranked:
        return dict(order=reader.order)
    raise ValueError("No order")


def scope(args):
    data, jobs = prepare(args)
    cache = local_client(args.out)
    selected = {}
    orders = {}
    for k, digest in jobs.items():
        observed = prev.read(args.out / NAME, k, digest)
        require(observed == rank(cache, k, data[k]), "Order changed on replay")
        orders[k] = observed["order"]
        if orders[k] == "BCA":
            selected[k] = data[k]
    return data, orders, selected


if __name__ == "__main__":
    p = options(ArgumentParser(description=__doc__))
    p.add_argument("assets", type=Path)
    args = p.parse_args()
    data, jobs = prepare(args)
    print(NAME, LOCK, b.fill.sha(jobs), flush=True)
    run_jobs(args, NAME, jobs, lambda client, k: rank(client, k, data[k]))
