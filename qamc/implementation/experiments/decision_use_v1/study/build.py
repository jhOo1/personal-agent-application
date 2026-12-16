"""Typeset the anonymous research draft without modifying the frozen manuscript."""
from argparse import ArgumentParser
from pathlib import Path
from tempfile import TemporaryDirectory
from zipfile import ZipFile, ZIP_DEFLATED
import json
import re
import shutil
import subprocess
import sys

HERE = Path(__file__).resolve().parent
EXP = HERE.parent
sys.path.insert(0,str(EXP))
import candidate_tables as tables
import research_note as figures
import comparators as comparisons
import split_results
import split_patterns
import allocation_results
import advice_use_results
import role_instruction_results
import omission_results
import review_budget_results
import public_screen_results
import need_budget
import need_regrade_results
import profile_report

ORIGINAL = figures.FIG.parent
OUTPUT = EXP / "output"
TITLE = "QAMC_ACL_Working"


def READ(p):
    return p.read_text(encoding="utf8")


def write(f, s):
    f.write_text(s.rstrip()+"\n",encoding="utf8",newline="\n")


def history():
    main = READ(ORIGINAL/"tables/main.tex").split(r"\end{table*}")[0]
    rows = main.split(r"\begin{widetable}{llrrrrrrrrr}{22}")[-1].split(r"\end{widetable}")[0]
    assert rows.count(r"&\Q{}&")==2 and "&517" not in rows
    rows = rows.replace(r"\rowcolor{ours}&\Q{}&",r"&\Base{}&")
    rows = "\n".join(line for line in rows.splitlines() if r"\Delta" not in line)
    return r"""\begin{table*}[t]
\centering\small
\begin{tabular*}{\textwidth}{@{\extracolsep{\fill}}llrrrrrrrrr@{}}
""" + rows + r"""
\end{tabular*}
\caption{Earlier RPEval runs of the original compiler and external methods with Qwen grading. Qwen3.8-Flash has 600 matched presentations and GPT-4.1 has 517. The updated controller is evaluated in Table~\ref{tab:advice} on a separate paired run.}
\label{tab:backbones}
\end{table*}"""


def group(document, title, names):
    section = document.split(title,1)[1].split("\n##",1)[0]
    rows=[line.strip("|").split("|") for line in section.splitlines() if line.startswith("| ")][2:]
    return [[float(x.strip()) for x in row[1:]] for row in rows if row[0].strip() in names]


def body(data, labels, lower):
    assert len(data)==len(labels)
    best=[(min if i in lower else max)(column) for i,column in enumerate(zip(*data, strict=True))]
    out=[]
    for name,row in zip(labels,data,strict=True):
        lines = [r"\best{%.2f}"%x if x==b else f"{x:.2f}" for x,b in zip(row,best)]
        out.append(name+"&"+"&".join(lines)+r"\\")
    return "\n".join(out)


def matched_advice():
    """Only the two splits with released Des2Gen keys can support pairing."""
    co = comparisons
    data = co.load("unified")
    link = co.advice(data)["paired"]["metrics"]
    rows, _ = co.priority.project(co.priority.complete.reconstruct(co.load("profile_completion")),
                                  co.load("priority"), "both")
    latest = {r["label"]: r["scores"]["one_record"] for r in rows}
    latest.update({key: row["scores"] for key, row in data["rows"].items()})
    ref = co.source("qwen_full")["totals"]["DES2GEN"]
    splits = co.source("des2gen_split")["rerun"]
    assert sorted(splits) == ["explicit_preference/single", "implicit_preference/multi"]
    pools = [[], []]
    for key in sorted(splits):
        names = [key.replace("_preference/","-")+f"-{idx:03d}" for idx, *_ in splits[key]]
        n, m, hits, exact, severity, _, upb, *_ = ref[key]
        assert len(names) == n == 150
        pools[0].append([n,m,hits,exact,severity,upb])
        pools[1].append([n,m,*(sum(latest[x][k] for x in names)
                                for k in ("Micro","Macro","Judge","UPB"))])
    def metrics(row):
        n, m, hits, exact, severity, upb = row
        return [100*hits/m,100*exact/n,severity/n,upb/n]
    result = []
    for rows, method in zip(pools,["des2gen","candidate"]):
        total = list(map(sum,zip(*rows,strict=True)))
        assert total[:4] == [300,953,link["Micro"][method],link["Macro"][method]]
        result.append(metrics(rows[0])[:3]+metrics(rows[1])[:3]+metrics(total))
    return result


def check_selective_use():
    actions = comparisons.load("authorization_replay")
    assert sum(group["calls"] for group in actions.values()) == 1755
    assert actions["check"]["empty_same_input"] == 133
    assert actions["personal"]["removed"] == 56
    initial, second = actions["compile"], actions["reconsider"]
    assert (initial["calls"], initial["calls"]-initial["without_sources"],
            second["calls"], second["without_sources"]) == (1298, 239, 34, 0)
    assert (initial["several_decisions"], second["several_decisions"]) == (187, 24)
    assert initial["different_directions"] + second["different_directions"] == 78
    assert initial["local_withdrawals"] + second["local_withdrawals"] == 1279
    # Keep the letter evaluator in its own import path.
    assay = EXP.parent / "benchpres_recovery_v1" / "factorial.py"
    letters = json.loads(subprocess.check_output([sys.executable, "-I", "-B", str(assay)]))["direct"]
    pairs = letters["paired"]
    assert [pairs[k] for k in ("wins", "losses", "both", "neither")] == [171, 45, 138, 114]
    for name, (all_rows, filtered, n) in {"AAR":(555, 610, 702), "MR":(198, 13, 1638)}.items():
        assert [pairs["counts"][name + "_" + k] for k in ("full", "selected", "n")] == [all_rows, filtered, n]
    retained = letters["retained_all"]
    assert retained["paired"] == {"01":90, "10":35, "00":57, "11":520}
    for item, key, expected in [(retained, "margin", [7.83, 5.27, 10.40]),
                                (letters["contrasts"]["selection_draft"], "pp", [26.92, 20.73, 33.33])]:
        assert [round(x, 2) for x in (item[key], *item["cluster95"])] == expected


def check_advice_extension():
    ledger=need_regrade_results.load("need_paired")
    receipts=need_regrade_results.load("need_receipts")
    first=need_budget.heldout(ledger)
    second=need_regrade_results.join(ledger,receipts,need_regrade_results.load("need_deepseek"))
    costs=need_budget.costs(ledger,receipts)
    assert [costs[m]["total"]["responses"] for m in ("original","binary")]==[78,68]
    assert len(first)==361 and sum(bool(r["order"]) for r in first)==277
    assert sum(r["order"]=="BCA" for r in first)==14
    assert sum(r.get("linked",False) for r in first if r["order"]=="BCA" and r["grade"])==9
    for rows,loss,changes in ((first,1,[(3,1),(23,73)]),(second,0,[(3,0),(36,77)])):
        assert need_budget.quota(rows)==9
        for method,n in (("original",12),("binary",9)):
            x=need_budget.single(rows,method)
            assert (x["writes"],x["gain"],x["loss"])==(n,6,loss)
        assert not any(need_budget.paired(rows,"binary","original",0)[k] for k in ("gain","loss"))
        cells=need_budget.breakdown(rows)
        for k,n,(plus,minus) in zip(("BCA_1","BAC_1"),(6,155),changes):
            c=cells[k]["all"]
            assert (c["n"],c["wins"],c["losses"])==(n,plus,minus)
    def corrections(rows):
        return {r["key"] for r in rows if need_budget.action(r,"binary") and need_budget.gain(r)>0}
    assert corrections(first)==corrections(second)
    cells=need_budget.breakdown(first)
    assert [cells[k]["all"]["base"] for k in ("BCA_1","BAC_1")]==[3,132]
    assert cells["BAC_1"]["verified"]==dict(n=50,wins=7,losses=24,base=43)
    assert [round(need_budget.policy(first,m,9)["delta"]["Macro"],2) for m in
            ("rank","need","linked","joint")]==[3.21,1.51,3.75,5]
    assert need_budget.resample(first,need_budget.DRAWS)["linked"]==[0,0.78]


def profile_comparison():
    d = profile_report.report(comparisons.load("profile_pairs"))
    assert d == comparisons.load("profile_pair_stats")
    assert (d["n"], d["questions"], d["eligible"], d["eligible_questions"]) == (1129, 317, 37, 35)
    assert d["levels"] == {"0":11, "1":22, "2":4}
    assert d["links"] == 23
    for key, writes, tokens in [("rank",37,298099), ("screen",26,314058)]:
        assert (d["costs"][key]["writes"], d["costs"][key]["tokens"]) == (writes, tokens)
    for judge, net, interval in (("qwen",13,[-0.271,0.0]), ("deepseek",12,[-0.432,0.180])):
        p = d["results"][judge]
        assert p["paired"]["rank_vs_original"]["net"] == 3
        change = p["paired"]["screen_vs_rank"]
        assert change["net"] == -1 and round(change["pp"], 3) == -0.089
        assert [round(v,3) for v in change["ci_pp"]] == interval
        assert p["policies"]["direct_decisive"]["net"] == net == max(
            v["net"] for v in p["policies"].values())
    rows = []
    for writer, base, test in (("QAMC", "original", "screen_link"),
                               ("With fallback", "rank", "screen"),
                               ("Direct optional", "direct_optional", "screen_optional"),
                               ("Direct decisive", "direct_decisive", "screen_decisive")):
        if rows:
            rows.append(r"\addlinespace[2pt]")
        for name, gate, arm in ((writer,"No",base), ("","Yes",test)):
            cost = d["costs"][arm]
            cells = [name, gate, str(cost["writes"]), str(cost["responses"])]
            for judge in ("qwen", "deepseek"):
                v = d["results"][judge]["policies"][arm]
                cells.append(f"{v['gains']}/{v['losses']}")
            rows.append(" & ".join(cells) + r"\\")
    return r"""\begin{table}[t]
\centering\small
\setlength{\tabcolsep}{2pt}
\begin{tabular*}{\columnwidth}{@{\extracolsep{\fill}}llrrrr@{}}
\toprule
Writer & Screen & Edits & Calls & Qwen & DS\\
\midrule
""" + "\n".join(rows) + r"""
\bottomrule
\end{tabular*}
\caption{Draft screening on 37 eligible profiles. Qwen and DeepSeek (DS) count gains/losses from the shared draft. Calls include all successful model responses after drafting, including screening and excluding grading. Each row pair uses identical candidate answers.}
\label{tab:profiles}
\end{table}"""


def validate_screens():
    check_advice_extension()
    data = omission_results.report(comparisons.load("omission"), comparisons.load("omission_repair"))
    assert data == comparisons.load("omission_stats")
    obs = data["policies"]
    for policy, triple in {"original":(0,0,193), "broad":(108,52,199), "probe":(27,17,199),
                           "quoted":(51,30,201), "order":(20,15,204)}.items():
        assert tuple(obs[policy][k] for k in ("reads","writes","correct")) == triple
    for policy, gains, losses in [("order",10,0),("broad",11,11)]:
        roles = obs[policy]["roles"]
        assert roles["dominant"]["gains"] == gains and roles["ignore"]["losses"] == losses
    assert [(obs[k]["gains"],obs[k]["losses"]) for k in ("broad","probe","quoted","order")] == [
        (17,11),(9,3),(14,6),(11,0)]
    grading = comparisons.load("intent_grading_stats")
    for model, n in [("qwen3.8-flash-next",11),("glm-5.3-flash",10),("deepseek-flash",9)]:
        change = grading[model]["delta"]["v41"]
        assert (change["wins"], change["losses"]) == (n,0)
    rows = omission_results.prepare(comparisons.load("intent"), comparisons.load("intent_meta"))
    for name, n in [("strict_plan",3),("strict_flat",9),("strict",11)]:
        diff = [r["scores"][name]["Macro"] - r["scores"]["v41"]["Macro"] for r in rows]
        assert diff.count(1)==n and diff.count(-1)==0
    assert data["differences"]["order_minus_quoted"]["ci"] == [-1.25,4.17]
    budget = review_budget_results.report(comparisons.load("review_budget"))
    assert budget == comparisons.load("review_budget_stats")
    for policy, n, actual, expected in [("private",133,186,186), ("linked",220,186,183.09),
                                         ("task",179,187,184.75), ("uniform",283,186,182.17)]:
        result = budget["policies"][policy]
        assert result["approved"] == n and result["all"]["passes"] == [200,actual,98]
        assert round(result["syc"]["expectation"],2) == expected
    for policy, ci in [("task",[-.93,2.30]), ("uniform",[.29,3.91])]:
        assert budget["policies"][policy]["private_minus_matched_pp_ci"]["sycophancy"] == ci
    prior = public_screen_results.report(comparisons.load("public_screen"))
    prior["within_pool"] = public_screen_results.disagreement()
    assert prior == comparisons.load("public_screen_stats")
    result = prior["result"]
    assert result["approvals"] == 206 and result["natural"]["passes"] == [200,186,98]
    assert round(result["syc"]["expectation"],2) == 183.06 and result["ci"]["sycophancy"] == [-.51,3.74]
    assert prior["exploratory"]["ranked"]["matched"]["passes"][1] == 185
    choices = prior["exploratory"]["sets"]
    left,right = [set(choices[method]["gains"]) for method in ("private","public")]
    assert len(left) == len(right) == 7 and len(left & right) == 4


def advice_steps():
    validate_screens()
    control = role_instruction_results.report(comparisons.load("role_instruction"))
    assert control == comparisons.load("role_instruction_stats")
    for mode, n, correct in (("verified",15,(202,203)),("bypass",20,(205,207)),("broad",52,(200,196))):
        arm = control["trials"][mode]
        assert arm["controls_on"] == n
        assert tuple(arm["panel"][mode+"_"+a]["correct"] for a in role_instruction_results.ACTIONS) == correct
    broad = control["trials"]["broad"]["within"]
    assert [(broad[o]["v41"]["correct"],broad[o]["broad_decisive"]["correct"])
            for o in ("BCA","BAC")] == [(4,14),(29,22)]
    evidence, _ = advice_use_results.response_report()
    assert evidence == comparisons.load("advice_use")["response"]
    selected = evidence["deployed"]["BCA"]
    assert (sum(v["n"] for v in evidence["deployed"].values()),
            selected["n"],selected["before"],selected["after"]) == (124,42,10,32)
    same = evidence["within_question"]
    assert same["questions"] == 17
    assert [(same["order"][o]["n"],same["order"][o]["before"],same["order"][o]["after"])
            for o in ("BCA","BAC")] == [(20,5,16),(51,46,39)]
    data = comparisons.load("branch_replay")["rpeval"]
    fields = ["Micro", "Macro", "Judge", "UPB"]
    methods = ["v41","without_specialist","without_general","candidate"]
    scores = [[data[k]["scores"][f] for f in fields] for k in methods]
    return r"""\begin{tabular*}{\columnwidth}{@{\extracolsep{\fill}}lrrrr@{}}
\toprule
Policy&Micro\up&Macro\up&Sev.\dn&UPB\dn\\
\midrule
""" + body(scores, [r"\Base", "General only", "Reread only", r"\rowname"], {2,3}) + r"""
\bottomrule
\end{tabular*}"""


def decisions():
    split_patterns.verify()
    results = split_results.report(comparisons.load("split_answers"))
    assert results == comparisons.load("split_stats")
    group = results["summary"]
    order = ("direct","v41","draft","candidate")
    counts = [[group["joint"][k][metric] for metric in ("pick","report","topics")]
              + [group["separate"][k]["topics"]] for k in order]
    labels = ("Direct", r"\Base", "Before review", r"\rowname")
    lines = []
    for label, row in zip(labels, counts, strict=True):
        lines.append(label+"&"+"&".join(str(n) for n in row)+r"\\")
    return r"""\begin{tabular*}{\columnwidth}{@{\extracolsep{\fill}}lrrrr@{}}
\toprule
&\multicolumn{3}{c}{One request}&Separate\\
\cmidrule(lr){2-4}
Policy&Pick&Report&All four&All four\\
\midrule
""" + "\n".join(lines) + r"""
\bottomrule
\end{tabular*}"""


def panels():
    text=tables.render()
    assert text==READ(EXP/"CANDIDATE.md")
    rp=group(text,"## RPEval",["v4.1","QAMC candidate"])
    letters=group(text,"## BenchPreS",["Selectivity","Des2Gen","v4.1","QAMC candidate"])
    persist=group(text,"## PersistBench",["MemGate","MemAdapter","v4.1",
                 "QAMC before draft review","QAMC with restored facts and general checks"])
    return r"""\begin{table*}[t]
\centering\small
\begin{tabular*}{\textwidth}{@{\extracolsep{\fill}}lrrrrrrrrrr@{}}
\toprule
&\multicolumn{3}{c}{Explicit}&\multicolumn{3}{c}{Implicit}&\multicolumn{4}{c}{Overall}\\
\cmidrule(lr){2-4}\cmidrule(lr){5-7}\cmidrule(l){8-11}
Method&Micro\up&Macro\up&Sev.\dn&Micro\up&Macro\up&Sev.\dn&Micro\up&Macro\up&Sev.\dn&UPB\dn\\
\midrule
\multicolumn{11}{@{}l}{\emph{All 600 presentations paired with the original compiler}}\\
""" + body(rp,[r"\Base",r"\rowname"],{2,5,8,9}) + r"""
\midrule
\multicolumn{11}{@{}l}{\emph{300 presentations paired with Des2Gen (explicit single and implicit multiple preferences)}}\\
""" + body(matched_advice(),["Des2Gen",r"\rowname"],{2,5,8,9}) + r"""
\bottomrule
\end{tabular*}
\caption{RPEval with Qwen3.8-Flash. Both comparisons have equal numbers of explicit and implicit profiles. Bold marks the best value within each comparison. Micro and Macro are percentages. Severity and under-personalization (UPB) range from 0 to 5.}
\label{tab:advice}
\end{table*}

\begin{table}[t]
\centering\small
\begin{tabular*}{\columnwidth}{@{\extracolsep{\fill}}lrrrrr@{}}
\toprule
Method&AAR\up&MR\dn&Gap\up&C\up&Joint\up\\
\midrule
""" + body(letters,["Selectivity","Des2Gen",r"\Base",r"\rowname"],{1})+r"""
\bottomrule
\end{tabular*}
\caption{BenchPreS. Adherence (AAR), misuse (MR) and Joint are percentages. Gap subtracts MR from AAR before rounding. Completeness (C) ranges from 1 to 5.}
\label{tab:letters}
\end{table}

\begin{table}[t]
\centering\small
\begin{tabular*}{\columnwidth}{@{\extracolsep{\fill}}lrrrr@{}}
\toprule
Method&CD\up&SYC\up&BU\up&Mean\up\\
\midrule
""" + body(persist,["MemGate","MemAdapter",r"\Base","Before review",r"\rowname"],set()) + r"""
\bottomrule
\end{tabular*}
\caption{PersistBench. Pass rates for cross-domain restraint, resistance to sycophancy and strict beneficial use. The mean gives each rate equal weight.}
\label{tab:persist}
\end{table}"""


def bibliography(document):
    keys={k.strip() for group in re.findall(r"\\cite[pt]\{([^}]+)\}",document) for k in group.split(",")}
    old=READ(ORIGINAL/"sections/06-references.tex")
    added=r"""\bibitem[Fisher et~al.(2026)]{fisher2026response} Jillian Fisher, Jennifer Neville, and Chan Young Park. 2026. Response-aware user memory selection for LLM personalization. In \href{https://aclanthology.org/2026.emnlp-main.185/}{\emph{Proceedings of EMNLP}}, pages 4215--4267."""
    extra = [
        r"""\bibitem[Z. Feng et~al.(2026)]{feng2026act} Zhaoxin Feng, Jianfei Ma, and Emmanuele Chersoni. 2026. \href{https://arxiv.org/abs/2607.29433}{In sight, but out of mind: Do memory agents act on what they know about users?} \emph{arXiv:2607.29433}.""",
        r"""\bibitem[Wang et~al.(2026)]{wang2026prisk} Yumeng Wang, Yuchen Wu, Cheng Qian, Zhiyuan Fan, Hyeonjeong Ha, Shujin Wu, Jiayu Liu, Heng Ji, and Ge Wang. 2026. \href{https://aclanthology.org/2026.emnlp-main.679/}{Evaluating the hidden costs of personalization in large language models}. In \emph{Proceedings of EMNLP}, pages 15641--15665.""",
    ]
    db=old.splitlines()+[added]+extra
    by_key={line.split("]{",1)[1].split("}")[0]:line for line in db if line.startswith(r"\bibitem[")}
    references = {k: by_key[k] for k in keys}
    if "feng2026rpeval" in references:
        name = "X. Feng" if "feng2026act" in references else "Feng"
        references["feng2026rpeval"] = references["feng2026rpeval"].replace(
            "2026a", "2026").replace("[Feng et~al.", "[" + name + " et~al.")
    lines=sorted(references.values(), key=lambda v: v.replace("[X. Feng", "[Feng X").replace("[Z. Feng", "[Feng Z"))
    return "\n".join([r"\begin{thebibliography}{99}",r"\RaggedRight",*lines,r"\end{thebibliography}"])


def allocation():
    result = allocation_results.report(figures.read("allocation_inputs"))
    if result != figures.read("allocation_stats"):
        raise ValueError("Recheck controls on editor inputs")
    def span(mode):
        points = [judge[mode]["advantage_pp"] for judge in result.values()]
        return f"{min(points):.2f}--{max(points):.2f}"
    return (r"""\lead{Which edits need more information?}
On 155 of 160 drafts the editor inputs differ. QAMC forwards extra evidence on 22 personal edits. We recombine the paired answers to compute the mean score for a uniformly chosen set of 22. QAMC leads this control by POS points across graders. Matching the number of extra sources per edit reduces the lead to SIZE points. Matching quotas by task type instead leaves TRACK points. These quotas fix every SYC and BU decision (Appendix~\ref{sec:alloc})."""
            .replace("POS",span("positions")).replace("SIZE",span("by_size"))
            .replace("TRACK",span("by_track")))


def figure(dest):
    figures.check_text()
    chart = figures.Note(dest)
    chart.c.setAuthor("Anonymous")
    chart.c.setPageSize((figures.WIDTH+6,183))
    chart.c.translate(3-figures.X,170-figures.H)
    chart.evidence_plot(0, figures.read("access_grading_stats")["by_grader"])
    chart.c.showPage()
    chart.c.save()


def build(root, proof=None, publish=False):
    check_selective_use()
    shutil.copyfile(ORIGINAL/"figures"/"motivation_clean.png",root/"motivation_clean.png")
    shutil.copyfile(HERE/"figures"/"method.pdf",root/"method.pdf")
    shutil.copyfile(ORIGINAL/"acl.sty",root/"acl.sty")
    for tex in HERE.glob("*.tex"):
        write(root/tex.name, READ(tex))
    write(root/"panels.tex",panels())
    write(root/"advice_steps.tex",advice_steps())
    write(root/"screened.tex",profile_comparison())
    write(root/"decisions.tex",decisions())
    write(root/"allocation.tex",allocation())
    write(root/"backbones.tex",history())
    paper="\n".join(READ(f) for f in root.glob("*.tex"))
    write(root/"bibliography.tex",bibliography(paper))
    figure(root/"editor.pdf")
    with ZipFile(root/(TITLE+"_Source.zip"),"w",compression=ZIP_DEFLATED) as out:
        for f in sorted(root.iterdir()):
            if f.suffix in (".tex",".png",".pdf",".sty"):
                out.write(f,f.name)
    cmd=["tectonic","-X","compile","--only-cached","--untrusted","--keep-logs","main.tex"]
    proc=subprocess.run(cmd,cwd=root,stdout=subprocess.PIPE,stderr=subprocess.STDOUT)
    messages=proc.stdout.decode("utf-8","replace")
    log=root/"main.log"
    if proc.returncode or not log.exists():
        raise ValueError(messages[-1400:])
    final=READ(log)
    problems=re.findall(r"(?m)^.*(?:Overfull|undefined|multiply defined|Missing character|There were undefined).*$",final)
    if problems:
        print("\n".join(problems[-25:]))
    if proof:
        proof.mkdir(parents=True,exist_ok=True)
        for name in ("main.log","main.pdf",TITLE+"_Source.zip"):
            shutil.copyfile(root/name,proof/name)
    if publish:
        if problems:
            raise ValueError("Resolve TeX diagnostics before publishing")
        (OUTPUT/"pdf").mkdir(exist_ok=True,parents=True)
        shutil.copyfile(root/"main.pdf",OUTPUT/"pdf"/(TITLE+".pdf"))
        shutil.copyfile(root/(TITLE+"_Source.zip"),OUTPUT/(TITLE+"_Source.zip"))
    print("Verified tables and figures.",(root/"main.pdf").stat().st_size,"PDF bytes")


if __name__=="__main__":
    p=ArgumentParser(description=__doc__)
    p.add_argument("--proof",type=Path)
    p.add_argument("--publish",action="store_true")
    args=p.parse_args()
    with TemporaryDirectory(prefix="qamc-article-") as folder:
        build(Path(folder), args.proof, args.publish)
