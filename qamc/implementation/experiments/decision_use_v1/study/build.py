"""Typeset the anonymous research draft without modifying the frozen manuscript."""
from argparse import ArgumentParser
from pathlib import Path
from tempfile import TemporaryDirectory
from zipfile import ZipFile, ZIP_DEFLATED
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


def advice_steps():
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
    db=old.splitlines()+[added]
    by_key={line.split("]{",1)[1].split("}")[0]:line for line in db if line.startswith(r"\bibitem[")}
    lines=sorted(by_key[k] for k in keys)
    if sum("Feng et~al.(2026" in row for row in lines)==1:
        lines=[row.replace("2026a","2026") if "{feng2026rpeval}" in row else row for row in lines]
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
    for name in ["motivation_clean.png","method_clean.png"]:
        shutil.copyfile(ORIGINAL/"figures"/name,root/name)
    shutil.copyfile(ORIGINAL/"acl.sty",root/"acl.sty")
    for tex in HERE.glob("*.tex"):
        write(root/tex.name, READ(tex))
    write(root/"panels.tex",panels())
    write(root/"advice_steps.tex",advice_steps())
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
