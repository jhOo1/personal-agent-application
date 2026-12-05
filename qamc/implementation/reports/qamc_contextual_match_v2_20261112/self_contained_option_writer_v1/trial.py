"""Direct construction of a usable option, with the original admitted writer input."""
from pathlib import Path
from runpy import run_path

HERE = Path(__file__).resolve().parent
INSTRUCTION = """Answer the task directly. When an applicable requirement makes a recommendation depend on an unknown property of a provider, venue, platform or item, first try to supply a usable choice whose compliance follows from its construction. Give the actual resource, activity, or procedure in your answer when possible. Check that using it from start to finish satisfies the requirement for the intended person and the whole object it constrains. If the task requires an outside item and its property cannot be established, give the specific check before committing and what to do if it fails. Preserve flexible preferences, alternatives and deliverable details. Where no such dependency exists, answer normally."""

if __name__ == "__main__":
    backend = run_path(str(HERE.parent / "feasible_fallback_writer_v1/trial.py"))
    jobs = {}
    for uid, arms in backend["prepare"]().items():
        wire = arms["GENERAL"]
        system, separator, guidance = wire["messages"][0]["content"].rpartition("\n\n")
        assert separator and guidance.startswith("Compose the best complete answer")
        wire["messages"][0]["content"] = system + separator + INSTRUCTION
        jobs[uid] = {"CONSTRUCT": wire}
    backend["run"](HERE.name, jobs)
