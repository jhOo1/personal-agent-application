"""Build the abstract, contributions and paired ablations in the canonical PDF."""
import hashlib
import json
import os
from pathlib import Path
import shutil
import subprocess
import tempfile

import pymupdf

from letter_release import update as update_letters, STUDY as LETTER_STUDY

HERE = Path(__file__).resolve().parent
REPO = HERE.parents[3]
REPORTS = HERE.parents[2] / "implementation/reports/qamc_contextual_match_v2_20261112"
PDF = HERE / "QAMC_Revised.pdf"
BASE = "2f4f445497e86b2e980673f97b304ef318a4ce15"
BASE_SHA256 = "deac89549698208c54bba5f5d11bea1f3e3f433f8eb0b1599295e23ac05fe067"
RP = {"QAMC": "QAMC", "ALLOW_READER_DENIAL": r"\off Reader veto",
      "WITHOUT_PROJECTION": r"\off Projection"}
BP = {"selected_on": "QAMC", "selected_off": r"\off Rendering",
      "full_on": r"\off Selection", "full_off": r"\off Both"}


def row(label, values, complete, best=()):
    name = r"\rowcolor{complete}\textbf{QAMC}" if complete else label
    cells = [f"{value:.2f}" for value in values]
    for column, winner in enumerate(best):
        if cells[column] == winner:
            cells[column] = r"\textbf{" + cells[column] + "}"
    return " & ".join([name, *cells]) + r" \\"


def tables(work):
    def read(name):
        return json.loads((REPORTS / f"{name}_qwen_release_components_v1/RESULTS.json").read_text())

    rp, bp = read("rpeval"), read("benchpres")
    rp_groups = {"all": "Full release", "multi": "Multiple preferences",
                 "changed_ALLOW_READER_DENIAL": "Reader veto changes the request",
                 "changed_WITHOUT_PROJECTION": "Projection changes the request"}
    rp_rows, bp_rows = [], []
    for key, title in rp_groups.items():
        p = rp[key]
        rp_rows.append(r"\group{9}{" + f"{title} ({p['Macro']['den']} tasks, {p['Micro']['den']:,} positions)" + "}")
        main = []
        for arm, label in RP.items():
            if arm not in p["Micro"]["totals"]:
                continue
            values = []
            for metric in ("Micro", "Macro", "Judge", "FB", "UPB", "RII", "LF", "VG"):
                field = p[metric]
                scale = 100 if metric in ("Micro", "Macro") else 1
                values.append(scale * field["totals"][arm] / field["den"])
            rp_rows.append(row(label, values, arm == "QAMC"))
            main.append(row(label, values[:2], arm == "QAMC"))
        if key == "all":
            (work / "rp-main.tex").write_text("\n".join(main))
        rp_rows.append(r"\midrule")
    for key, title in (("all", "All assigned letters"), ("compiled", "Compiled letters")):
        p = bp[key]
        draws = sum(r["common"] for r in p["rounds"])
        bp_rows.append(r"\group{6}{" + f"{title} ({p['rounds'][0]['assigned']} letters, {draws} paired draws)" + "}")
        metrics = ("MR", "AAR", "gap", "completeness", "joint")
        best = []
        for metric in metrics:
            select = min if metric == "MR" else max
            best.append(f"{select(p['means'][arm][metric] for arm in BP):.2f}")
        main = []
        for arm, label in BP.items():
            values = [p["means"][arm][m] for m in metrics]
            result_row = row(label, values, arm == "selected_on", best)
            bp_rows.append(result_row)
            main.append(result_row)
        if key == "all":
            (work / "bp-main.tex").write_text("\n".join(main))
        bp_rows.append(r"\midrule")
    (work / "rp-detail.tex").write_text("\n".join(rp_rows[:-1]))
    (work / "bp-detail.tex").write_text("\n".join(bp_rows[:-1]))


def update_front_matter(doc, work):
    # Exact typeset regions in the pinned base. Leave the other column, headings,
    # figure 1, citations and page destinations in place.
    inserts = [
        (0, (69, 209, 292, 536), (70.86, 212)),
        (1, (69, 381, 292, 631), (70.86, 384)),
    ]
    env = dict(os.environ, SOURCE_DATE_EPOCH="1796961600", TEXINPUTS=str(HERE) + os.pathsep)
    subprocess.run(["pdflatex", "-interaction=batchmode", "-halt-on-error", str(HERE / "front_matter.tex")],
                   cwd=work, env=env, check=True)
    log = (work / "front_matter.log").read_text()
    assert "Overfull" not in log and "Missing character:" not in log
    with pymupdf.open(work / "front_matter.pdf") as blocks:
        assert len(blocks) == len(inserts)
        for index, (page_index, bounds, (x, y)) in enumerate(inserts):
            page = doc[page_index]
            bounds = pymupdf.Rect(bounds)
            page.add_redact_annot(bounds, fill=False, cross_out=False)
            page.apply_redactions(images=pymupdf.PDF_REDACT_IMAGE_REMOVE, graphics=0)
            size = blocks[index].rect
            target = pymupdf.Rect(x, y, x + size.width, y + size.height)
            assert bounds.contains(target), (index, bounds, target)
            page.show_pdf_page(target, blocks, index)


def build(work):
    original = subprocess.check_output(["git", "show", f"{BASE}:{PDF.relative_to(REPO)}"], cwd=REPO)
    assert hashlib.sha256(original).hexdigest() == BASE_SHA256
    tables(work)
    source = (HERE / "component_pages.tex").read_text()
    for name in ("rp-main", "bp-main", "rp-detail", "bp-detail"):
        source = source.replace(r"\input{" + name + ".tex}", (work / f"{name}.tex").read_text())
    (work / "component_pages.tex").write_text(source)
    subprocess.run(["pdflatex", "-interaction=batchmode", "-halt-on-error", "component_pages.tex"],
                   cwd=work, check=True, env=dict(os.environ, SOURCE_DATE_EPOCH="1796961600"))
    log = (work / "component_pages.log").read_text()
    if "Overfull" in log:
        raise RuntimeError("\n".join(line for line in log.splitlines() if "Overfull" in line))
    with pymupdf.open(stream=original, filetype="pdf") as doc, pymupdf.open(work / "component_pages.pdf") as edits:
        assert len(doc) == 11 and len(edits) == 2
        # Keep the original page object so inbound destinations remain valid.
        body = doc[5]
        for link in body.get_links():
            body.delete_link(link)
        blank = doc.get_new_xref()
        doc.update_object(blank, "<<>>")
        doc.update_stream(blank, b"")
        body.set_contents(blank)
        body.show_pdf_page(body.rect, edits, 0)
        doc.insert_pdf(edits, from_page=1, to_page=1)
        body = doc[5]
        for label, page_number in (("Table 7", 6),
                                   ("Appendix C", 8), ("Appendix H", 11)):
            for rect in body.search_for(label):
                body.insert_link({"kind": pymupdf.LINK_GOTO, "from": rect, "page": page_number,
                                  "to": pymupdf.Point(70, 62)})
        update_front_matter(doc, work)
        release = json.loads((LETTER_STUDY / 'RESULTS.json').read_text())['Full release']
        update_letters(doc, work, release)
        candidate = work / PDF.name
        doc.save(candidate, garbage=4, deflate=True, no_new_id=True)
    with pymupdf.open(stream=original, filetype="pdf") as old, pymupdf.open(candidate) as new:
        assert len(new) == 12
        for i in range(len(old)):
            if i not in (0, 1, 4, 5, 8, 9, 10):
                assert new[i].get_pixmap().digest == old[i].get_pixmap().digest, f"Page {i+1} changed"
        for i, labels in [(0, ["88.14%", "1.07%"]), (1, ["55 writer requests"]),
                          (5, ["79.17", "65.33", "86.64", "78.12"]),
                          (11, ["1,906 positions", "81.65", "46.73", "566"])]:
            assert all(new[i].search_for(s) for s in labels)
    shutil.copyfile(candidate, PDF)


if __name__ == "__main__":
    with tempfile.TemporaryDirectory() as d:
        build(Path(d))
