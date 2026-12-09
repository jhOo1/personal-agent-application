"""Package the concise anonymous manuscript using a verified BibTeX build."""
from pathlib import Path
import re
import sys
from zipfile import ZIP_DEFLATED, ZipFile, ZipInfo

root = Path(__file__).resolve().parent
build = Path(sys.argv[1])
tex = (root / "submission.tex").read_bytes()
assert (build / "submission.tex").read_bytes() == tex
review = (root / "REVIEW_PACKAGE.md").read_text()
manuscript = tex.decode()
title = re.search(r"^\\title\{([^\n]+)\}$", manuscript, re.M)[1].replace(r"\\", " ")
abstract = re.search(r"\\begin\{abstract\}\s*(.*?)\s*\\end\{abstract\}", manuscript, re.S)[1]
if f"### Title\n\n{title}\n\n### Abstract\n\n{abstract}\n\n" not in review:
    raise ValueError("OpenReview title and abstract must match submission.tex")

log = (build / "submission.log").read_text(errors="replace")
for issue in ("undefined references", "multiply defined", "Overfull", "Fatal error"):
    if issue in log:
        raise ValueError(issue)
if "Output written on submission.pdf" not in log:
    raise ValueError("PDF build did not finish")
files = {
    "submission.tex": tex,
    "references.bib": (root / "references.bib").read_bytes(),
    "submission.bbl": (build / "submission.bbl").read_bytes(),
    "figures/draw_submission_figures.py": (root / "figures/draw_submission_figures.py").read_bytes(),
    "BUILD.txt": b"""Rebuild with a current TeX Live installation and Helvetica-compatible fonts.
If kpsewhich phvb.tfm returns no path, install the TeX Live helvetic package:
tlmgr install helvetic
Fetch acl.sty and acl_natbib.bst from the official upstream revision:
https://github.com/acl-org/acl-style-files/tree/d5adc823ff0f80f98c80405ca0ab66c68e684409
Expected SHA-256:
19dfeddc2c0e448f3926a0bef048a9db3f3611b46265b760caabd7ada4f361de  acl.sty
6fbb306202290f4b68e74ac1460a8b27398500cb6dfeb4492e74c457eae7cd1e  acl_natbib.bst
Place both files next to submission.tex and run: latexmk -pdf submission.tex
The figure directory contains vector PDFs, editable SVGs and the drawing source.
To regenerate them, install svglib==1.5.1 and reportlab==4.4.0 and run:
python3 figures/draw_submission_figures.py --pdf
The included submission.bbl comes from the checked build.
""",
}
for stem in ("cross_history_protocol", "qamc_method"):
    figure = f"figures/{stem}"
    pdf = (root / (figure + ".pdf")).read_bytes()
    if (build / (figure + ".pdf")).read_bytes() != pdf:
        raise ValueError("Figure differs from the checked build: " + figure)
    files[figure + ".pdf"] = pdf
    files[figure + ".svg"] = (root / (figure + ".svg")).read_bytes()
for icon in (root / "figures/icons").iterdir():
    if icon.suffix == ".svg" or icon.name in ("LICENSE", "README.md"):
        files[f"figures/icons/{icon.name}"] = icon.read_bytes()
for name, body in files.items():
    if re.search(rb"jhOo1|personal-agent-application|/Users/haomin", body, re.I):
        raise ValueError("Identifying path or handle in " + name)
with ZipFile(root / "submission-source.zip", "w") as z:
    for name, body in sorted(files.items()):
        info = ZipInfo(name)
        info.compress_type = ZIP_DEFLATED
        z.writestr(info, body)
(root / "submission.pdf").write_bytes((build / "submission.pdf").read_bytes())
