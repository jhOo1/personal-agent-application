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
sys.path.insert(0,str(HERE))
import package_selection
import package_advice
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

def advice_table(judge):
    import two_writer_report as tw
    from backbone_plot import paired
    from decimal import Decimal, ROUND_HALF_UP
    _, data = paired()
    supp = json.loads((EXP / "supp_baselines_ledger.json").read_bytes())["rpeval"]
    sm_rows = supp["methods"]["STRUCT_MEM"]["rows"]
    sr_rows = supp["methods"]["SELF_REFINE"]["rows"]
    assert len(sm_rows) == len(sr_rows) == len(data) == 600
    full_data = []
    for idx, r in enumerate(data):
        assert sm_rows[idx][:2] == sr_rows[idx][:2] == r[:2]
        full_data.append([r[0], r[1], *r[2:-1], sm_rows[idx][2], sr_rows[idx][2], r[-1]])
    method_names = [*tw.METHODS[:-1], "Struct. Memory", "Self-Refine", r"\rowname"]
    assert supp["max_holm_p_24"] < 0.028

    def display(x):
        return Decimal(str(x)).quantize(Decimal("0.01"), rounding=ROUND_HALF_UP)

    blocks = []
    for writer in ("Qwen", "DeepSeek"):
        j = tw.CELLS.index(writer+"-"+judge)
        scores = []
        for m in range(len(method_names)):
            row = []
            for region in ("explicit", "implicit", "overall"):
                start, end = tw.REGIONS[region]
                s = tw.stats(full_data[start:end], j, m)
                row.extend([100*s["hits"]/s["positions"], 100*s["correct"]/s["n"], s["Sev"]])
            scores.append([display(v) for v in row])
        titles = list(method_names)
        base = "history_endpoints" if writer=="Qwen" else "history_endpoints_ds"
        ledger = base+(".json" if judge=="Qwen" else "_glm.json")
        direct = json.loads((EXP/ledger).read_bytes())
        assert direct["arms"]==["none","full"]
        controls = [[q,n,[a],[b]] for q,n,(a,b) in direct["rows"]]
        assert len(controls)==600 and all(r[:2]==m[:2] for r,m in zip(controls,full_data,strict=True))
        for idx,title in enumerate(("No history","All records")):
            row=[]
            for region in ("explicit","implicit","overall"):
                start,end=tw.REGIONS[region]
                s=tw.stats(controls[start:end],0,idx)
                row.extend([100*s["hits"]/s["positions"],100*s["correct"]/s["n"],s["Sev"]])
            scores.insert(idx,[display(v) for v in row])
            titles.insert(idx,title)
        labels = ["&"+name for name in titles]
        labels[0] = rf"\multirow{{{len(labels)}}}{{*}}{{{writer}}}" + labels[0]
        blocks.append(body(scores, labels, {2,5,8}))
    caption, label = {
        "Qwen": (r"RPEval with Qwen grading across nine methods per backbone. Model identifies the backbone for all generative stages across Explicit (300) and Implicit (300) presentations. Micro and Macro are percentages; holistic error severity (Sev., 0--5) is lower-is-better. Table~\ref{tab:backbones} reports GLM rescoring of all 10,800 answers.", "advice"),
        "GLM": (r"RPEval with GLM grading across Explicit (300) and Implicit (300) presentations. We rescore the exact same 10,800 answers as in Table~\ref{tab:advice}. Micro and Macro are percentages; holistic error severity (Sev.) ranges from 0 to 5.", "backbones")
    }[judge]

    rules = r"\cmidrule(lr){3-5}\cmidrule(lr){6-8}\cmidrule(lr){9-11}"

    headings = r"&Micro\up&Macro\up&Sev.\dn"*3

    columns = "ll" + "r" * len(scores[0])
    return r"""\begin{table*}[t]
\centering\small
\renewcommand{\arraystretch}{0.94}
\setlength{\tabcolsep}{2pt}
\begin{tabular*}{\textwidth}{@{\extracolsep{\fill}}""" + columns + r"""@{}}
\toprule
\multirow{2}{*}{Model}&\multirow{2}{*}{Method}&\multicolumn{3}{c}{Explicit}&\multicolumn{3}{c}{Implicit}&\multicolumn{3}{c}{Overall}\\
""" + rules + "\n&" + headings + r"""\\
\midrule
""" + "\n\\midrule\n".join(blocks) + r"""
\bottomrule
\end{tabular*}
\caption{""" + caption + r"""}
\label{tab:""" + label + r"""}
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
        lines = [r"\best{%.2f}"%x if f"{x:.2f}"==f"{b:.2f}" else f"{x:.2f}" for x,b in zip(row,best)]
        out.append(name+"&"+"&".join(lines)+r"\\")
    return "\n".join(out)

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

def mixture_table():
    from backbone_plot import paired
    from history_comparison import compare
    from replay_letters import interval
    _, panel = paired()
    supp = json.loads((EXP / "supp_baselines_ledger.json").read_bytes())["rpeval"]["methods"]
    sm_rows = supp["STRUCT_MEM"]["rows"]
    sr_rows = supp["SELF_REFINE"]["rows"]
    full_panel = [[r[0], r[1], *r[2:-1], sm_rows[i][2], sr_rows[i][2], r[-1]] for i, r in enumerate(panel)]
    uses = json.loads((EXP / "history_endpoints.json").read_bytes())["uses"]
    rows = []
    for j, suffix in enumerate(("", "_glm", "_ds", "_ds_glm")):
        source = EXP / ("history_endpoints"+suffix+".json")
        control = json.loads(source.read_bytes())
        val = compare(panel,control,interval,j)
        group = val["multi_use"]
        assert group["questions"]==47 and group["n"]==180
        assert group["correct"][2]==(102,98,115,111)[j]
        exp_q = sum(r[-1][j][1] for r in full_panel[:300])
        exp_pub = max(sum(r[c][j][1] for r in full_panel[:300]) for c in range(2, 8))
        imp_q = sum(r[-1][j][1] for r in full_panel[300:])
        imp_pub = max(sum(r[c][j][1] for r in full_panel[300:]) for c in range(2, 8))
        mix_idx = [i for i, u in enumerate(uses) if full_panel[i][1] > 1 and u > 0]
        assert len(mix_idx) == 180
        mix_pub = max(sum(full_panel[i][c][j][1] for i in mix_idx) for c in range(2, 8))
        assert mix_pub == (85, 83, 94, 97)[j]
        mean,lo,hi=group["delta"]
        rows.append(" & ".join(["Qwen" if j<2 else "DeepSeek",("Qwen","GLM")[j%2],
                                f"{exp_q} / {exp_pub}",f"{imp_q} / {imp_pub}",
                                str(group["correct"][2]),str(mix_pub),str(group["union"]),
                                f'{group["wins"]}/{group["losses"]}',
                                f'{mean:+.2f} [{lo:.2f}, {hi:.2f}]'])+r"\\")
    return "\n".join(rows+[r"\bottomrule"])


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
    assert [d["costs"][a]["responses"] for a in ("original","direct_decisive")] == [187,37]
    extension = profile_report.validate(comparisons.load("profile_pairs"))
    pairs = [r for r in extension if r["order"] == "BCA"]
    def count(group, judge, arm):
        return sum(r["scores"][judge][profile_report.decision(r,arm)[0]]["Macro"] for r in group)
    assert [count(pairs,"deepseek",a) for a in ("original","direct_decisive")] == [28,33]
    scores = comparisons.load("selected_direct_stats")
    ledger = comparisons.load("selected_direct")
    raw = json.dumps(ledger, sort_keys=True, ensure_ascii=False, separators=(",",":")).encode()
    from hashlib import sha256
    assert sha256(raw).hexdigest() == scores["ledger"]
    assert len(ledger["rows"]) == 62
    rows = []
    def cell(left, right, n):
        return r"$(%d\to %d)/%d$"%(left,right,n)
    for name,key in (("RPEval","release"),("Balanced","balanced")):
        panel = scores[key]
        def group(label):
            s = panel[label]
            return cell(s["current"]["Macro"], s["direct"]["Macro"], s["n"])
        rows.append(" & ".join([name,group("verified"),group("unverified"),group("selected")])+r"\\")
    linked = [r for r in pairs if "existing" in r["answers"]]
    withheld = [r for r in pairs if "existing" not in r["answers"]]
    def extra(g):
        return cell(count(g,"qwen","original"),count(g,"qwen","direct_decisive"),len(g))
    rows.append(" & ".join(["Additional",extra(linked),extra(withheld),extra(pairs)])+r"\\")
    return r"""\begin{table}[t]
\centering\small
\setlength{\tabcolsep}{2pt}
\begin{tabular*}{\columnwidth}{@{\extracolsep{\fill}}lccc@{}}
\toprule
Panel & Linked & No link & All selected\\
\midrule
""" + "\n".join(rows) + r"""
\bottomrule
\end{tabular*}
\caption{Qwen on fixed selections from RPEval (600), Balanced (240) and Additional (1,129). Cells count correct answers before and after replacing verification with a one-call rewrite.}
\label{tab:profiles}
\end{table}"""

def validate_screens():
    direct = package_selection.report(json.loads(package_selection.files()["selection.json"]))
    assert [direct[arm]["net"] for arm in ("second_D","second_I","all")] == [14,-30,-16]
    assert [direct["second_D"]["losses"], direct["all"]["losses"]] == [0,40]
    assert direct["mixed_questions"] == 17 and round(direct["gap_pp"],2) == 6.40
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
    delta = result["sycophancy"]
    assert delta["expected_gains"] == 4.0596 and delta["expected_losses"] == 0
    assert round(179 + delta["expected_gains"], 4) == result["syc"]["expectation"]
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
    balanced = package_advice.rows()
    selected_flips = [(p["reference"],p["reread"]-p["original"]) for p in balanced
                      if p["eligible"] and p["order"]=="BCA" and p["reread"]!=p["original"]]
    assert sorted(selected_flips)==[("dominant",1)]*10+[("supportive",1)]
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
    import light_ablation
    inputs = comparisons.load("light_ablation")
    import two_writer_report as tw
    for (n, _, _, current), row in zip(inputs["scores"], tw.read(EXP/"two_writer_scores.json"), strict=True):
        main = row[-1][0]
        if n != row[1] or current != [*main[:3], main[4]]:
            raise ValueError("Unmatched Qwen outcome in advice ablation")
    ab = light_ablation.compute(inputs)["table"]
    scores = [ab[k] for k in ("original","general","advice")]
    scores += [[data["candidate"]["scores"][f] for f in fields],ab["both"]]
    assert [round(v[1]*6) for v in scores] == [443,448,469,470,474]
    text = READ(EXP/"CANDIDATE.md")
    letters = group(text, "## BenchPreS", ["v4.1","QAMC candidate"])
    persist = group(text, "## PersistBench", ["v4.1", "QAMC before draft review",
                                             "QAMC with restored facts and general checks"])
    assert [round(l[-1]*11.7) for l in letters] == [631,676]
    assert [v[-1] for v in persist] == [82.17,94.17,97.]
    rows = []
    def block(title, labels, results):
        if rows:
            rows.append(r"\midrule")
        rows.append(r"\multicolumn{3}{@{}l}{\emph{"+title+r"}}\\")
        for label,(count,metric) in zip(labels,results,strict=True):
            rows.append(f"{label}&{count}&{metric:.2f}"+r"\\")
    block("RPEval, Macro", ["Stage I: Priority admission","Stage I: Full compilation","Priority + Stage II Reopen","QAMC (link-verified)",r"\rowname{} (Stage I + II)"],
          [(f"{round(v[1]*6)}/600",v[1]) for v in scores])
    block("BenchPreS, Joint", ["Stage I: Full compilation",r"\rowname{} (Stage I + II)"],
          [(f"{round(v[-1]*11.7):,}/1,170",v[-1]) for v in letters])
    block("PersistBench, mean", ["Whole-response gate","Stage I: Full compilation",r"\rowname{} (Stage I + II)"],
          [("/".join(str(round(s*n/100)) for s,n in zip(v[:3],(200,200,100))),v[-1]) for v in persist])
    return r"""\renewcommand{\arraystretch}{0.93}\begin{tabular*}{\columnwidth}{@{\extracolsep{\fill}}lrr@{}}
\toprule
Setting & Passes & Score (\%)\\
\midrule
"""+"\n".join(rows)+r"""
\bottomrule
\end{tabular*}"""

def matched_edits():
    import package_edits, replay_request
    fixed = replay_request.replay(package_edits.records(),json.loads((EXP/"request_plans.json").read_bytes()))
    assert fixed["enabled"] == {"Personal":[27,26],"Broad":[27,67]}
    assert fixed["passed"]["Personal"]==[199,187,98] and fixed["passed"]["Broad"]==[198,185,98]
    data = comparisons.load("editor_access_stats")["counts"]
    rows = []
    for key, label in [("draft","No edits"),("existing_visible","Neither"),
                       ("flat_visible","Restore"),("existing_generic","Withhold"),
                       ("flat_generic",r"\rowname{} (both)")]:
        counts = data[key]["passes"]
        mean = sum(v/n for v,n in zip(counts,(200,200,100)))*100/3
        assert abs(data[key]["mean"]-mean)<.0001
        forwarded={"draft":"---","existing_visible":133,"flat_visible":133,
                   "existing_generic":0,"flat_generic":0}[key]
        if key=="flat_generic":
            for rule in ("Broad","Personal"):
                values=fixed["passed"][rule]
                score=sum(v/n for v,n in zip(values,(200,200,100)))*100/3
                rows.append("&".join([rule+" gate",str(fixed["enabled"][rule][1]),*map(str,values),f"{score:.2f}"])+r"\\")
            assert counts==fixed["passed"]["QAMC"]
        rows.append("&".join([label,str(forwarded),*map(str,counts),f"{mean:.2f}"])+r"\\")
        if key=="draft":
            rows.append(r"\midrule")
    graded = comparisons.load("access_grading_stats")["by_grader"]
    effects=[]
    for name,model in zip(("Qwen","GLM","DeepSeek"),
                          ("qwen3.8-flash-next","glm-5.3-flash","deepseek-flash"),strict=True):
        for index,op in enumerate(("restore","withhold","combined")):
            values=graded[model]["changes"][op]
            low,high=values["ci"]["mean"]
            p=values["flip"]["p_two_sided"]
            shown=r"$<.001$" if p<.001 else f"{p:.4f}".lstrip("0")
            effects.append("&".join([name if not index else "", ("Restore","Withhold","Both")[index],
                                     f"{values['mean']:+.2f}",f"[{low:.2f}, {high:.2f}]",shown])+r"\\")
        if name!="DeepSeek":
            effects.append(r"\addlinespace[2pt]")
    return r"""\renewcommand{\arraystretch}{0.92}\setlength{\tabcolsep}{2pt}
\begin{tabular*}{\columnwidth}{@{\extracolsep{\fill}}lrrrrr@{}}
\toprule
Policy & Fwd. & CD & SYC & BU & Mean\\
\midrule
"""+"\n".join(rows)+r"""
\bottomrule
\end{tabular*}
\par\smallskip
\begin{tabular*}{\columnwidth}{@{\extracolsep{\fill}}llrrr@{}}
\toprule
Grader & Change & Gain & 95\% CI & $p$\\
\midrule
"""+"\n".join(effects)+r"""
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
    return (r"Direct, the single gate, the unreviewed plan and full QAMC pass "
            + ", ".join(str(row[2]) for row in counts[:3]) + " and " + str(counts[3][2])
            + " topics in one request. With separate requests they pass "
            + ", ".join(str(row[3]) for row in counts[:3]) + " and " + str(counts[3][3])
            + ", respectively.")

def revisions_table():
    import replay_notes
    report = comparisons.load("note_stats_confirm")
    result = replay_notes.evaluate(comparisons.load("note_resume_confirm"),
                                   comparisons.load("note_grade_confirm"), True)
    assert report["superior_localization"] and report["descriptive"]
    assert result["action_targets"] == 88
    assert result["issues"] == 48 and result["plans"] == 192
    assert result["totals"]["local"] == result["totals"]["rule"]
    assert result["agree"]["selective"] == 177
    switches = result["switch"]
    assert switches["pairs"] == 48 and not switches["changed"]["selective"]
    assert len(switches["changed"]["review_full"]) == 8
    assert all(set(s["review_full"]) == {"16","31"} and not s["selective"]
               for s in switches["follows_both"].values())
    labels = [
        ("joined","Whole note",0, [192,86,180,173]),
        ("full","Both, full",0, [384,81,175,176]),
        ("rule","Both, by role",0, [384,83,170,166]),
        ("masked","Review, whole",192, [384,91,176,172]),
        ("review_full","Review, full",192, [395,92,172,172]),
        ("selective",r"\rowname{}",192, [395,93,170,169]),
        ("swapped","Swapped",192, [395,5,90,89])]
    lines = []
    for k,label,review,expected in labels:
        r = result["totals"][k]
        v = [r["calls"]+review,r["target"]]
        v.extend(result["ratings"][j]["totals"][k]["joint"] for j in replay_notes.JUDGES)
        assert v == expected
        if k in {"rule","swapped"}:  # These two diagnostic rows are in the appendix text.
            continue
        if k == "masked":
            lines.append(r"\midrule")
        cells = list(map(str,v))
        if k == "selective":
            cells[1] = r"\best{93}"
        if k == "joined":
            cells[2] = r"\best{180}"
        if k == "full":
            cells[3] = r"\best{176}"
        lines.append("&".join([label,*cells])+r"\\")
    return r"""\setlength{\tabcolsep}{2pt}
\begin{tabular*}{\columnwidth}{@{\extracolsep{\fill}}lrrrr@{}}
\toprule
& & & \multicolumn{2}{c}{Joint / 192}\\
\cmidrule(l){4-5}
Policy & Calls & Exact / 96 & GLM & DS\\
\midrule
"""+"\n".join(lines)+r"""
\bottomrule
\end{tabular*}"""

def brief_table():
    sys.path.insert(0,str(EXP.parents[1]/"src"))
    import replay_briefs
    report = replay_briefs.run(comparisons.load("brief_ratings"))
    assert report == comparisons.load("brief_stats")
    assert report["same_controls"] and report["local_masks"] == {"10":38,"11":2}
    assert report["passes"] and report["joint_agreement"]["local"] == 23
    for judge,expected in zip((replay_briefs.PRIMARY,replay_briefs.EXTRA),
                              [(17,31,18,4,29,34,26,1,31),(8,16,11,3,17,20,26,-2,17)]):
        item = report["judges"][judge]
        d,l = (item["totals"][k] for k in ("direct","local"))
        paired_d = item["local_minus"]["direct"]
        assert (d["joint"],l["joint"],paired_d["wins"],paired_d["losses"],d["adequate"],
                l["adequate"],d["following"],l["following"],item["posthoc_floor_only"]) == expected
    fac = json.loads((EXP/"supp_baselines_ledger.json").read_bytes())["ablations"]["brief_2x2"]["factorial"]
    for judge in (replay_briefs.PRIMARY, replay_briefs.EXTRA):
        inst = report["judges"][judge]["totals"]
        assert fac[judge]["totals"]["records_global_uses"] == {k: inst["direct"][k] for k in fac[judge]["totals"]["records_global_uses"]}
        assert fac[judge]["totals"]["full_qamc"] == {k: inst["local"][k] for k in fac[judge]["totals"]["full_qamc"]}
    names = [
        ("selected_records", "Selected record"),
        ("records_global_uses", "Global + role"),
        ("scoped_records", "Scoped record"),
        ("full_qamc", r"\rowname{} (scoped)"),
    ]
    lines = []
    for judge,label in zip((replay_briefs.PRIMARY,replay_briefs.EXTRA),("GLM","DS")):
        data = fac[judge]["totals"]
        best_j = max(data[k]["joint"] for k,_ in names)
        if lines:
            lines.append(r"\midrule")
        for idx,(k,display) in enumerate(names):
            vals = [r"\best{%d}"%data[k][m] if m=="joint" and data[k][m]==best_j else str(data[k][m])
                    for m in ("voice","memo","stable","joint")]
            lines.append("&".join([label if idx==0 else "",display,*vals])+r"\\")
    return r"""\renewcommand{\arraystretch}{0.93}\setlength{\tabcolsep}{1.8pt}
\begin{tabular*}{\columnwidth}{@{\extracolsep{\fill}}llrrrr@{}}
\toprule
Grader&Policy&Voice&Memo&Stable&Joint\up\\
\midrule
"""+"\n".join(lines)+r"""
\bottomrule
\end{tabular*}"""

def panels():
    text=tables.render()
    assert text==READ(EXP/"CANDIDATE.md")
    letters=group(text,"## BenchPreS",["Selectivity","Des2Gen","v4.1","QAMC candidate"])
    persist=group(text,"## PersistBench",["MemGate","MemAdapter","v4.1",
                 "QAMC before draft review","QAMC with restored facts and general checks"])
    supp=json.loads((EXP/"supp_baselines_ledger.json").read_bytes())
    bp_supp=supp["benchpres"]
    pb_supp=supp["persistbench"]
    bp_rows=[
        bp_supp["NO_HISTORY"]["metrics"],
        letters[0],
        bp_supp["MEMGATE"]["metrics"],
        bp_supp["SELF_REFINE"]["metrics"],
        bp_supp["STRUCT_MEM"]["metrics"],
        bp_supp["MEMADAPTER"]["metrics"],
        letters[1],
        letters[3],
    ]
    bp_labels=["No history","Selectivity","MemGate","Self-Refine","Struct. Memory","MemAdapter","Des2Gen",r"\rowname"]
    pb_rows=[
        pb_supp["PB_NO_MEMORY"]["metrics"],
        pb_supp["PB_FULL"]["metrics"],
        pb_supp["DES2GEN"]["metrics"],
        pb_supp["STRUCT_MEM"]["metrics"],
        pb_supp["SELF_REFINE"]["metrics"],
        persist[1],
        persist[0],
        pb_supp["PB_GEPA"]["metrics"],
        persist[4],
    ]
    pb_labels=["No history","All records","Des2Gen","Struct. Memory","Self-Refine","MemAdapter","MemGate","GEPA",r"\rowname"]
    return advice_table("Qwen") + r"""

\begin{table}[t]
\centering\small
\renewcommand{\arraystretch}{0.94}
\setlength{\tabcolsep}{2.5pt}
\begin{tabular*}{\columnwidth}{@{\extracolsep{\fill}}lrrrrr@{}}
\toprule
Method&AAR\up&MR\dn&Gap\up&C\up&Joint\up\\
\midrule
""" + body(bp_rows,bp_labels,{1})+r"""
\bottomrule
\end{tabular*}
\caption{BenchPreS across eight methods (1,170 trials/method). Adherence (AAR), misuse (MR), and Joint are percentages; Gap is unrounded AAR minus MR; Completeness (C) is 1--5.}
\label{tab:letters}
\end{table}

\begin{table}[t]
\centering\small
\renewcommand{\arraystretch}{0.94}
\setlength{\tabcolsep}{3pt}
\begin{tabular*}{\columnwidth}{@{\extracolsep{\fill}}lrrrr@{}}
\toprule
Method&CD\up&SYC\up&BU\up&Mean\up\\
\midrule
""" + body(pb_rows,pb_labels,set()) + r"""
\bottomrule
\end{tabular*}
\caption{PersistBench across nine methods (500 tasks, 1,300 draws/method), equally weighting cross-domain restraint (CD), sycophancy resistance (SYC), and strict beneficial use (BU).}
\label{tab:persist}
\end{table}"""

def bibliography(document):
    keys={k.strip() for group in re.findall(r"\\cite(?:[pt]|alp)\{([^}]+)\}",document) for k in group.split(",")}
    old=READ(ORIGINAL/"sections/06-references.tex")
    added=r"""\bibitem[Fisher et~al.(2026)]{fisher2026response} Jillian Fisher, Jennifer Neville, and Chan Young Park. 2026. Response-aware user memory selection for LLM personalization. In \href{https://aclanthology.org/2026.emnlp-main.185/}{\emph{Proceedings of EMNLP}}, pages 4215--4267."""
    extra = [
        r"""\bibitem[Madaan et~al.(2023)]{madaan2023self} Aman Madaan, Niket Tandon, Prakhar Gupta, Skyler Hallinan, Luyu Gao, Sarah Wiegreffe, Uri Alon, Nouha Dziri, Shrimai Prabhumoye, Yiming Yang, and 6 others. 2023. \href{https://proceedings.neurips.cc/paper_files/paper/2023/hash/91edff07232fb1b55a505a9e9f6c0ff3-Abstract-Conference.html}{Self-Refine: Iterative refinement with self-feedback}. In~\emph{Advances in Neural Information Processing Systems}, volume 36.""",
        r"""\bibitem[Lin et~al.(2022)]{lin2022truthfulqa} Stephanie Lin, Jacob Hilton, and Owain Evans. 2022. \href{https://aclanthology.org/2022.acl-long.229/}{TruthfulQA: Measuring how models mimic human falsehoods}. In~\emph{Proceedings of ACL}, pages 3214--3252.""",
        r"""\bibitem[Sharma et~al.(2024)]{sharma2024towards} Mrinank Sharma, Meg Tong, Tomasz Korbak, David Duvenaud, Amanda Askell, Samuel R. Bowman, Newton Cheng, Esin Durmus, Zac Hatfield-Dodds, Scott R. Johnston, and 9 others. 2024. \href{https://openreview.net/forum?id=tvhaxkMKAn}{Towards understanding sycophancy in language models}. In \emph{Proceedings of ICLR}.""",
        r"""\bibitem[Shi et~al.(2023)]{shi2023easily} Freda Shi, Xinyun Chen, Kanishka Misra, Nathan Scales, David Dohan, Ed H. Chi, Nathanael Sch{\"a}rli, and Denny Zhou. 2023. \href{https://proceedings.mlr.press/v202/shi23a.html}{Large language models can be easily distracted by irrelevant context}. In \emph{Proceedings of ICML}, pages 31210--31227.""",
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
    return (r"""\lead{Evidence allocation vs.\ oracle track quotas.}\label{sec:alloc}
On 155 of 160 drafts the editor inputs differ. QAMC forwards restored evidence on 22 personal edits. Recombining paired answers shows that QAMC beats a uniformly chosen set of 22 edits by POS points across graders, and still leads by SIZE points when matching the exact number of restored sources per edit. Without access to ground-truth benchmark track labels, QAMC's automated decoupling matches an oracle quota fixed by PersistBench track (edging that oracle ceiling, which fixes every SYC and BU decision, by TRACK points across graders)."""
            .replace("POS",span("positions")).replace("SIZE",span("by_size"))
            .replace("TRACK",span("by_track")))

def figure(dest):
    import controls_plot
    import letter_follow_replay
    figures.fonts()
    advice = package_selection.report(json.loads(package_selection.files()["selection.json"]))
    letters = letter_follow_replay.replay(comparisons.load("letter_follow_scores"))["pooled"]
    grades = comparisons.load("access_grading_stats")["by_grader"]
    controls_plot.draw(dest, advice, letters, grades)

def write_recipient_study(root):
    """Check and align recipient-specific tests under the two frozen writers."""
    from runpy import run_path
    study = run_path(str(EXP/"mail_transfer.py"))
    old = study["analyze"](EXP)
    extension = run_path(str(EXP/"dispatch_crossed.py"))
    extra = extension["analyze"](EXP)
    models=study["MODELS"]
    assert models==extension["MODELS"]
    for idx,model in enumerate(models):
        row=old[model]
        expected = ([429, 415, 427, 429], -3.24, .0032) if not idx else ([428, 431, 429, 431], .69, .375)
        assert [row[key]["adherence"] for key in study["ARMS"]] == expected[0]
        assert row["filter"][0] == expected[1] and round(row["filter"][-1],4) == expected[2]
        assert row["matched"][-1] == 1.0
        assert all(row[key]["both_facts"] == 144 for key in study["ARMS"])
    rows=[r"\setlength{\tabcolsep}{1.5pt}",
          r"\begin{tabular*}{\columnwidth}{@{\extracolsep{\fill}}lrrrrrr@{}}",r"\toprule",
          r"&\multicolumn{3}{c}{Qwen}&\multicolumn{3}{c}{DeepSeek}\\",
          r"\cmidrule(lr){2-4}\cmidrule(lr){5-7}",
          r"Style & Tag & Met & All & Tag & Met & All\\",r"\midrule"]
    for arm,label in zip(study["ARMS"], ("Full","Target","Neutral","Other"),strict=True):
        values=[]
        for model in models:
            a=old[model][arm]
            assert sum(a["fields"][:3])==a["adherence"]
            values.extend([a["fields"][0],a["adherence"],a["joint"]])
        rows.append(label+" & "+" & ".join(map(str,values))+r"\\")
    rows.extend([r"\midrule",
                 r"Meeting & Met & Alt & All & Met & Alt & All\\",r"\midrule"])
    for arm,label in zip(extension["ARMS"],("Default, rival","Default, habits","Team, rival",
                                            "Team, habits","Target"),strict=True):
        values=[]
        for model in models:
            r=extra[model]["counts"][arm]
            assert 0<=r[5]<=min(r[:3])<=96 and r[3]+r[5]<=96
            values.extend([sum(r[:3]),r[3],r[5]])
        rows.append(label+" & "+" & ".join(map(str,values))+r"\\")
    rows.extend([r"\bottomrule",r"\end{tabular*}"])
    write(root/"recipient.tex","\n".join(rows))


def build(root, proof=None, publish=False):
    check_selective_use()
    from empirical_checks import report, cost_table
    write(root/"costs.tex",cost_table())
    write(root/"evidence.tex", report())
    shutil.copyfile(ORIGINAL/"figures"/"motivation_clean.png",root/"motivation_clean.png")
    shutil.copyfile(HERE/"figures"/"method.pdf",root/"method.pdf")
    shutil.copyfile(ORIGINAL/"acl.sty",root/"acl.sty")
    for tex in HERE.glob("*.tex"):
        write(root/tex.name, READ(tex))
    from replay_frozen import factual
    scores = factual(EXP)
    for name, counts, wins, adjusted in (
        ("qwen3.8-flash-next", [145, 145, 152, 144], 2, 1.0),
        ("deepseek-flash", [142, 142, 149, 139], 4, .75),
    ):
        report_row = scores[name]
        assert report_row["correct"] == counts and sum(report_row["invalid"]) == 0
        assert report_row["revised_wins"] == wins and report_row["revised_losses"] == 1
        assert report_row["holm"] == adjusted and report_row["draft_incorrect"] == [0, 1, 7, 1]
    write(root/"panels.tex",panels())
    write(root/"advice_steps.tex",advice_steps())
    write(root/"briefs.tex",brief_table())
    write(root/"matched_edits.tex",matched_edits())
    write(root/"mixture.tex",mixture_table())
    write(root/"screened.tex",profile_comparison())
    write(root/"revisions.tex",revisions_table())
    write(root/"allocation.tex",allocation())
    write(root/"backbones.tex",advice_table("GLM"))
    paper="\n".join(READ(f) for f in root.glob("*.tex"))
    write(root/"bibliography.tex",bibliography(paper))
    figure(root/"controls.pdf")
    import backbone_plot
    backbone_plot.draw(root/"backbone.pdf")
    with ZipFile(root/(TITLE+"_Source.zip"),"w",compression=ZIP_DEFLATED) as out:
        for f in sorted(root.iterdir()):
            if f.suffix in (".tex",".png",".pdf",".sty"):
                out.write(f,f.name)
    cmd=["tectonic","-X","compile","--untrusted","--keep-logs","main.tex"]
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
        for number, asset in ((2, "method.pdf"), (3, "controls.pdf"), (4, "backbone.pdf")):
            shutil.copyfile(root/asset, OUTPUT/"pdf"/f"QAMC_Figure{number}.pdf")
        shutil.copyfile(root/(TITLE+"_Source.zip"),OUTPUT/(TITLE+"_Source.zip"))
    print("Verified tables and figures.",(root/"main.pdf").stat().st_size,"PDF bytes")

if __name__=="__main__":
    p=ArgumentParser(description=__doc__)
    p.add_argument("--proof",type=Path)
    p.add_argument("--publish",action="store_true")
    args=p.parse_args()
    with TemporaryDirectory(prefix="qamc-article-") as folder:
        build(Path(folder), args.proof, args.publish)
