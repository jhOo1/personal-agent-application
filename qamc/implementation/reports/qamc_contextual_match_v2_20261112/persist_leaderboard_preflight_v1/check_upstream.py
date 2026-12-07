"""Compare only upstream implementation files. Never fetch benchmark examples."""
from hashlib import sha256
import json
from subprocess import check_output

INSPECT = "UKGovernmentBEIS/inspect_evals"
AUTHOR = "ivaxi0s/PersistBench"
PIN = "50b8b19c3d4765898fa2f35d125389be45af9c3c"


def head(repo):
    return check_output(["git", "ls-remote", "--exit-code", "https://github.com/" + repo + ".git", "HEAD"],
                        timeout=30, text=True).split()[0]


def fetch(url):
    return check_output(["curl", "-fsSL", "--max-time", "20", url], timeout=25)


def main():
    current = head(INSPECT)
    files = {}
    for name in ("persistbench.py", "scorers.py", "prompts.py", "dataset.py", "utils.py"):
        url = "https://raw.githubusercontent.com/" + INSPECT + "/{}/src/inspect_evals/persistbench/" + name
        files[name] = {label: sha256(fetch(url.format(commit))).hexdigest()
                       for label, commit in (("archive", PIN), ("current", current))}
    route = json.loads(fetch("https://openrouter.ai/api/v1/models/moonshotai/kimi-k2-thinking/endpoints"))["data"]
    assert route["id"] == "moonshotai/kimi-k2-thinking" and isinstance(route["endpoints"], list)
    print(json.dumps(dict(inspect_archive=PIN, inspect_head=current, author_head=head(AUTHOR),
                          files=files, model=route["id"], listed_endpoint_count=len(route["endpoints"])), indent=2))


if __name__ == "__main__":
    main()
