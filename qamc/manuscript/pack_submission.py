"""Package the concise anonymous manuscript using a verified BibTeX build."""
from pathlib import Path
import re
import sys
from zipfile import ZIP_DEFLATED, ZipFile, ZipInfo

root = Path(__file__).resolve().parent
build = Path(sys.argv[1])
tex = (root / "submission.tex").read_bytes()
assert (build / "submission.tex").read_bytes() == tex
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
    "BUILD.txt": b"Compile submission.tex with latexmk -pdf using the official ACL style, acl_natbib.bst, and Helvetica fonts. The figures directory includes vector PDFs used by LaTeX and the editable SVG masters. The included submission.bbl comes from the checked PDF build.\n",
}
for stem in ("cross_history_protocol", "qamc_method"):
    figure = f"figures/{stem}"
    pdf = (root / (figure + ".pdf")).read_bytes()
    if (build / (figure + ".pdf")).read_bytes() != pdf:
        raise ValueError("Figure differs from the checked build: " + figure)
    files[figure + ".pdf"] = pdf
    files[figure + ".svg"] = (root / (figure + ".svg")).read_bytes()
for name, body in files.items():
    if re.search(rb"jhOo1|personal-agent-application|/Users/haomin", body, re.I):
        raise ValueError("Identifying path or handle in " + name)
with ZipFile(root / "submission-source.zip", "w") as z:
    for name, body in sorted(files.items()):
        info = ZipInfo(name)
        info.compress_type = ZIP_DEFLATED
        z.writestr(info, body)
(root / "submission.pdf").write_bytes((build / "submission.pdf").read_bytes())
