"""Call USTC models or verify a bounded burst with unique challenges."""

import argparse
import getpass
import json
import math
import secrets
import sys
import threading
import time
from collections import Counter
from concurrent.futures import ThreadPoolExecutor
from datetime import datetime, timezone
from pathlib import Path
from statistics import median

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "src"))
from qamc.ustc import DEFAULT_MODEL, MODELS, USTCClient, USTCError, final_text


def burst(client, model, size):
    barrier = threading.Barrier(size, timeout=15)
    before = client.request_counts

    def probe(index):
        code = f"OK{secrets.randbelow(10000):04d}{index:02d}"
        messages = [{"role": "user", "content": f"Reply with exactly {code} and nothing else."}]
        barrier.wait()
        start = time.monotonic()
        result, tokens = "ok", 0
        try:
            data = client.complete(messages, model=model, max_tokens=256)
            tokens = (data.get("usage") or {}).get("total_tokens") or 0
            if final_text(data) != code:
                result = "wrong answer"
        except USTCError as exc:
            result = str(exc)
        return start, time.monotonic(), result, tokens, client.last_key_index

    stamp = datetime.now(timezone.utc).isoformat(timespec="seconds")
    with ThreadPoolExecutor(max_workers=size) as pool:
        rows = list(pool.map(probe, range(size)))
    starts, ends, statuses, tokens, indices = zip(*rows)
    durations = sorted(end - start for start, end, status, _, _ in rows if status == "ok")
    correct = Counter(i for i, status in zip(indices, statuses) if status == "ok")
    return {
        "utc": stamp, "model": model, "requested": size,
        "requests_per_key": [b - a for a, b in zip(before, client.request_counts)],
        "correct_per_key": [correct[i] for i in range(len(before))],
        "peak_client_calls": max(sum(a <= t < b for a, b in zip(starts, ends)) for t in starts),
        "results": dict(Counter(statuses)),
        "wall_s": round(max(ends) - min(starts), 3),
        "median_s": round(median(durations), 3) if durations else None,
        "p95_s": round(durations[math.ceil(len(durations) * .95) - 1], 3) if durations else None,
        "reported_tokens": sum(tokens),
    }


def benchmark(client, models, levels):
    first = True
    for size in levels:
        for model in models:
            if not first:
                # Let the previous burst fully leave the gateway's RPM window.
                time.sleep(62)
            first = False
            row = burst(client, model, size)
            print(json.dumps(row), flush=True)
            if row["results"].get("ok", 0) != size:
                return 1
    return 0


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--ask-second-key", action="store_true",
                        help="Prompt for a temporary second key without saving it")
    parser.add_argument("--ask-third-key", action="store_true",
                        help="Prompt for a temporary third key without saving it")
    parser.add_argument("--ask-fourth-key", action="store_true",
                        help="Prompt for a temporary fourth key without saving it")
    commands = parser.add_subparsers(dest="command", required=True)
    commands.add_parser("models")
    chat = commands.add_parser("chat")
    chat.add_argument("prompt")
    chat.add_argument("--model", default=DEFAULT_MODEL)
    chat.add_argument("--max-tokens", type=int, default=1024)
    batch = commands.add_parser("batch", help="Run independent prompts in parallel")
    batch.add_argument("prompts", nargs="+")
    batch.add_argument("--model", default=DEFAULT_MODEL)
    batch.add_argument("--max-tokens", type=int, default=1024)
    bench = commands.add_parser("bench")
    bench.add_argument("--models", nargs="+", default=MODELS)
    bench.add_argument("--levels", type=int, nargs="+", default=[1, 5, 15])
    args = parser.parse_args()
    try:
        second = getpass.getpass("Temporary second key: ") if args.ask_second_key else None
        third = getpass.getpass("Temporary third key: ") if args.ask_third_key else None
        fourth = getpass.getpass("Temporary fourth key: ") if args.ask_fourth_key else None
        client = USTCClient(second_api_key=second, third_api_key=third, fourth_api_key=fourth,
                            wait_on_limit=args.command != "bench")
        if args.command == "models":
            print(*client.models(), sep="\n")
        elif args.command == "chat":
            print(client.chat(args.prompt, model=args.model, max_tokens=args.max_tokens))
        elif args.command == "batch":
            answers = client.chat_many(args.prompts, model=args.model, max_tokens=args.max_tokens)
            print(json.dumps(answers, ensure_ascii=False))
        else:
            if any(n < 1 or n > client.max_workers for n in args.levels):
                parser.error(f"Use 1 to {client.max_workers} requests per burst")
            return benchmark(client, args.models, args.levels)
    except USTCError as exc:
        print(f"USTC: {exc}", file=sys.stderr)
        return 1
    return 0


if __name__ == "__main__":
    sys.exit(main())
