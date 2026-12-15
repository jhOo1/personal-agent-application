"""Build an anonymous, offline replay of the advice selection evidence."""
import ast
from hashlib import sha256
import json
from pathlib import Path
import re
import subprocess
import sys
from tempfile import TemporaryDirectory
from zipfile import ZipFile, ZipInfo, ZIP_DEFLATED

HERE = Path(__file__).resolve().parent
EXP = HERE.parent
IMPL = EXP.parents[1]
sys.path.insert(0, str(EXP))
from confirmation_results import require
from support_results import load
from intent_results import prepare, policy
import omission_probe
import omission_results
import matched_calls
from qamc import decision_use, situational_use


def rows():
    cases = prepare(load("intent"), load("intent_meta"))
    calls = load("matched_calls")
    require(matched_calls.report(calls) == load("matched_calls_stats"), "Cost drift")
    flags = load("omission")
    fixes = load("omission_repair")
    require(omission_results.report(flags,fixes) == load("omission_stats"), "Changed outcomes")
    judges = load("intent_grading")["judges"]
    direct = load("role_instruction")["rows"]
    for case in sorted(cases, key=lambda x:x["question"]):
        label = case["label"]
        eligible = policy.should_read(case["action"],case["order"],1,"first")
        _,reads,writes = calls["calls"][label]
        scores = {k:v["Macro"] for k,v in case["scores"].items()}
        row = dict(question=case["question"], reference=case["role"], eligible=eligible,
                   order=case["order"] if eligible else None, reads=reads, writes=writes,
                   original=scores["v41"], reread=scores["first"], raw=scores["flat"],
                   plan=scores["plan"], probe=flags["rows"].get(label), repair=label in fixes["recovered"])
        if writes:
            row.update({arm:s["Macro"] for arm,s in direct[label]["scores"].items()})
        if case["groups"]["strict"]:
            row["judgments"] = {"Qwen":[scores["v41"],scores["strict"]]}
            for name, model in [("GLM","glm-5.3-flash"), ("DeepSeek","deepseek-flash")]:
                pair = judges[model][label]
                row["judgments"][name] = [pair["v41"]["Macro"],pair["strict"]["Macro"]]
        yield row


def prompts():
    tree = ast.parse((EXP/"role_instruction_run.py").read_text(encoding="utf-8"))
    direct, = [ast.literal_eval(n.value) for n in tree.body if isinstance(n,ast.Assign) and
               getattr(n.targets[0],"id",None) == "ACTIONS"]
    legacy = IMPL/"reports/qamc_contextual_match_v2_20261112/source_exclusion_rescue_v1/exclusion_policy.py"
    text = legacy.read_text(encoding="utf-8")
    rule, = re.findall(r'^EXCLUSION = re.compile\(r"([^"]+)"\)',text,re.M)
    require(len(rule.split("|")) == 14, "Wrong exclusion rule")
    sections = {"Decision plan": decision_use.PLAN, "Evidence proposal":decision_use.LINK,
                "Writer":decision_use.WRITE, "Additional guidance for situation links":situational_use.GUIDANCE,
                "Direct optional instruction":direct["optional"], "Direct decisive instruction":direct["decisive"],
                "Omission check":omission_probe.PROMPT,
                "Initial compiler exclusion expressions for multiple records":rule}
    return "\n\n".join("## "+title+"\n\n"+v.strip() for title,v in sections.items())+"\n"


README = """# Choosing a preference to reconsider

This archive replays Table 6 and the associated allocation comparison using the Python standard library. Run the following command after unpacking.

    python -I replay_advice.py

The 40 questions each have six profiles, two for each reference role. A row is a request with one preference. Each binary outcome scores the generated reply on the preference. The same reply has the same score across policies. Reference roles are used in evaluation only.

## Reading the panel

The initial advice policy uses the role order from the intent prior of RP-Reasoner (Feng et al., 2026, arXiv 2601.16621). A denotes Ignore, B Support and C Dominate. Eligibility requires a withheld single record with B ranked first. All eligible records have paired responses. The replay exposes order only on those rows. BCA and BAC agree on B but differ on whether omission comes last. The selective policy acts on BCA alone. It changes the answer only if a second reading supplies an admissible source-linked use.

The original field gives the initial outcome. The reread, plan and raw fields give the outcomes under a second reading with compiled evidence, only the decision outline, or that outline with the raw record. On unedited rows they retain the initial outcome. Optional and decisive refer to extra writer instructions on the raw record. The reads and writes fields count actual additional model requests for the broad intervention, including format retries. The table counts records and rewritten responses. Costs for the independent omission check are separate.

Probe is true for a proposed decision that cites literal spans from both inputs, false for an empty reply object, null for an invalid or ineligible case. Repair identifies responses recovered by allowing quotes inside the three fields. Judgments give original and rewritten outcomes on the 15 changed responses for Qwen3.8-Flash, GLM-5.3-Flash and DeepSeek Flash. Unchanged replies have zero paired effect. The script resamples entire questions.

The allocation comparison fixes reads per question and counts all allocations with exactly 107 extra model requests and 15 rewrites. It uses observed costs retrospectively. Prompts.md contains selected system instructions and the exclusion expressions for the earlier multi-record compiler. The counts require no model access. This is a score replay. It does not regenerate answers or redistribute benchmark requests.
"""


def main():
    records = list(rows())
    files = {"README.md":README, "Prompts.md":prompts(),
             "replay_advice.py": (HERE/"replay_advice.py").read_text(encoding="utf-8"),
             "profiles.json":json.dumps(records, indent=2)+"\n"}
    forbidden = re.compile(r"sk-[a-zA-Z0-9]{12,}|[a-z]:[\\/]|/Users/|@[\w-]+\.|Bearer |personal-agent-application|github\.com", re.I)
    target = EXP/"output/QAMC_Advice_Replay.zip"
    with TemporaryDirectory() as tmp:
        path = Path(tmp)/target.name
        with ZipFile(path,"w") as z:
            for name,text in files.items():
                require(not forbidden.search(text), "Inspect archive field "+name)
                z.writestr(ZipInfo(name), text.encode("utf-8"), compress_type=ZIP_DEFLATED)
        with ZipFile(path) as z:
            require(set(z.namelist())==set(files), "Unexpected files")
            z.extractall(tmp)
        proc = subprocess.run([sys.executable,"-I","-B","replay_advice.py"],cwd=tmp,check=True,
                              stdout=subprocess.PIPE, text=True)
        require("150923618 3.35366" in proc.stdout, "Wrong allocation result")
        print(proc.stdout)
        target.write_bytes(path.read_bytes())
    print(target.name,sha256(target.read_bytes()).hexdigest())


if __name__ == "__main__":
    main()
