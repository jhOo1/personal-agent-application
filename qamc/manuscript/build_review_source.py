"""Pack only the sources needed for the anonymous manuscript."""
from pathlib import Path
import re
from zipfile import ZIP_DEFLATED, ZipFile, ZipInfo

ROOT = Path(__file__).resolve().parent

def build():
    paper = (ROOT / "paper.tex").read_text()
    # Preserve the visible link label and every brace in it. In review mode the
    # first argument is ignored, but the source file would disclose its URL.
    paper = re.sub(r"(\\archivelink\{)https://github\.com/jhOo1/personal-agent-application/[^{}]+\}", r"\1}", paper)
    figures = set(re.findall(r"\\includegraphics(?:\[[^\]]*\])?\{(figures/[\w.-]+\.pdf)\}", paper))
    if not figures or paper.count(r"\includegraphics") != len(re.findall(r"\\includegraphics(?:\[[^\]]*\])?\{figures/[\w.-]+\.pdf\}",paper)):
        raise ValueError("Review figure dependencies before packaging")
    files = {p:(ROOT / p).read_bytes() for p in sorted(figures | {"review.tex","references.bib"})}
    files["paper.tex"] = paper.encode()
    files["BUILD.txt"] = (
        "Compile review.tex with latexmk -pdf review.tex. Use a TeX distribution "
        "with the official ACL style (acl.sty and acl_natbib.bst), Helvetica fonts, "
        "BibTeX and pdfLaTeX. review.tex enables anonymous review mode. "
        "The separate reproduction companion has its own README.\n"
    ).encode()
    for name, data in files.items():
        if re.search(rb"jhOo1|personal-agent-application|/Users/haomin", data, re.I):
            raise ValueError(f"Project location in review source: {name}")
    with ZipFile(ROOT / "review-source.zip", "w", compression=ZIP_DEFLATED) as z:
        for name, data in sorted(files.items()):
            entry = ZipInfo(name)
            entry.compress_type = ZIP_DEFLATED
            z.writestr(entry, data)

if __name__ == "__main__":
    build()
