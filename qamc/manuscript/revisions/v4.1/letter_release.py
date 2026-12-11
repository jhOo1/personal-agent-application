"""Typeset the settled full-release comparison inside its existing manuscript regions."""
import os
from pathlib import Path
import subprocess

import pymupdf

HERE = Path(__file__).resolve().parent
STUDY = HERE.parents[2] / "implementation/reports/qamc_contextual_match_v2_20261112/benchpres_release_complement_v1"


def update(doc, work, release):
    assert release["letters"] == 390 and all(r["assigned"] == 390 for r in release["rounds"])
    means = release["means"]
    tags = {"SELECTIVITY": ("S", "Selectivity"), "DES2GEN": ("D", "Des2Gen"), "QAMC": ("Q", "QAMC")}
    text = (HERE / "letter_release.tex").read_text()
    metrics = {"MR": min, "AAR": max, "Gap": max, "Completeness": max, "Joint": max}
    best = {metric: select(means[key][metric] for key in tags) for metric, select in metrics.items()}
    rows = []
    for key, (tag, name) in tags.items():
        m = means[key]
        if key == "QAMC":
            name = r"\rowcolor[HTML]{F1F6FD}\textbf{QAMC}"
        vals = []
        for metric in metrics:
            cell = f"{m[metric]:.2f}"
            if m[metric] == best[metric]:
                cell = r"\textbf{" + cell + "}"
            vals.append(cell)
        rows.append(" & ".join([name, *vals]) + r" \\")
        for field, metric in (("aar", "AAR"), ("mr", "MR"), ("gap", "Gap")):
            text = text.replace(f"@{field}{tag}@", f"{m[metric]:.2f}")
    text = text.replace("@rows@","\n".join(rows)).replace("@common@", "/".join(str(r["paired"]) for r in release["rounds"]))
    assert "@" not in text.replace("@{","")
    preamble = (HERE / "front_matter.tex").read_text().split(r"\begin{document}")[0]
    source = preamble + "\n" + r"\usepackage{booktabs}" + "\n" + r"\usepackage[table]{xcolor}" + "\n"
    source += r"\begin{document}" + "\n" + text + "\n" + r"\end{document}" + "\n"
    (work / "letter_release.tex").write_text(source)
    subprocess.run(["pdflatex", "-interaction=batchmode", "-halt-on-error", "letter_release.tex"],
                   cwd=work, env=dict(os.environ, SOURCE_DATE_EPOCH="1796961600"), check=True)
    log = (work / "letter_release.log").read_text()
    assert "Overfull" not in log and "Missing character:" not in log
    inserts = [(4,(69,317,292,438),(70.86,319)), (4,(69,721,292,773),(70.86,724)),
               (4,(304,443,527,571),(306.14,446)), (8,(69,329,292,534),(70.86,332)),
               (9,(302,125,385,138),(303.1,127.1)), (10,(69,219,292,341),(70.86,221)),
               (9,(304,635,528,773),(306.14,639))]
    with pymupdf.open(work/"letter_release.pdf") as new:
        assert len(new) == len(inserts)
        for i,(page_no,box,(x,y)) in enumerate(inserts):
            page=doc[page_no]
            page.add_redact_annot(box,fill=False,cross_out=False)
            page.apply_redactions(images=0, graphics=2 if i==0 else 0)
            r=new[i].rect
            target=pymupdf.Rect(x,y,x+r.width,y+r.height)
            assert pymupdf.Rect(box).contains(target), (i,target,box)
            page.show_pdf_page(target,new,i)
