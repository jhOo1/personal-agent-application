"""Check the anonymous release and independently typeset its standalone source."""
from hashlib import sha256
from pathlib import Path
import re
import subprocess
from tempfile import TemporaryDirectory
from zipfile import ZipFile

from pypdf import PdfReader

HERE = Path(__file__).resolve().parent
OUT = HERE.parent / "output"
PDF = OUT / "pdf" / "QAMC_ACL_Working.pdf"
SOURCE = OUT / "QAMC_ACL_Working_Source.zip"


def check(condition, description):
    if not condition:
        raise ValueError(description)


def inspect(pdf):
    reader = PdfReader(pdf)
    pages = [p.extract_text() for p in reader.pages]
    check(not reader.metadata.get("/Author"), "Unexpected author metadata")
    check("Anonymous ACL submission" in pages[0], "Missing review heading")
    check(all(len(page)>500 and "??" not in page for page in pages), "Empty page or missing reference")
    check(len([p for p in pages[:8] if "Conclusion" in p]) == 1, "Main text over eight pages")
    check("Limitations" in pages[7] or pages[8].lstrip().startswith("Limitations"),
          "Conclusion text extends onto page nine")
    doc = "\n".join(pages)
    for kind, n in (("Table",12), ("Figure",4)):
        check(sorted(map(int,re.findall(kind+r"\s+(\d+):",doc))) == list(range(1,n+1)),
              f"Incomplete {kind} numbering")
        for number in range(1,n+1):
            pattern = rf"\b{kind}\s+{number}(?![\d:])"
            check(re.search(pattern,doc), f"No in-text reference to {kind} {number}")
    for p in reader.pages:
        fonts = p["/Resources"]["/Font"].get_object()
        for font in fonts.values():
            item = font.get_object()
            family = item["/DescendantFonts"] if "/DescendantFonts" in item else [item]
            for sub in family:
                desc = sub.get_object()["/FontDescriptor"]
                check(any(k in desc for k in ("/FontFile","/FontFile2","/FontFile3")), "External font")
    return pages


def page_commands(pdf):
    """Compare decompressed drawing instructions locally without rasterizing pages."""
    return [sha256(p.get_contents().get_data()).digest() for p in PdfReader(pdf).pages]


def verify():
    original = inspect(PDF)
    with TemporaryDirectory(prefix="qamc-proof-") as temp:
        root = Path(temp)
        with ZipFile(SOURCE) as archive:
            check(archive.testzip() is None, "Damaged archive")
            check(archive.read("method.pdf") == (HERE / "figures" / "method.pdf").read_bytes(),
                  "Figure 2 changed since typesetting")
            # The overview should teach the distinctions introduced in the text, in order.
            intro = archive.read("opening.tex").decode("utf-8")
            titles = [title.replace(r"$\ne$", "≠").casefold() for title in
                      re.findall(r"\\lead\{([^{}]+)\.\}", intro) if r"$\ne$" in title]
            figure = PdfReader(HERE / "figures" / "method.pdf").pages[0].extract_text()
            headings = [line.strip().casefold() for line in figure.splitlines() if "≠" in line]
            check(titles and titles == headings, "Figure 2 and the introduction disagree")
            for number, asset in ((2, "method.pdf"), (3, "controls.pdf"), (4, "backbone.pdf")):
                check(archive.read(asset) == (PDF.parent / f"QAMC_Figure{number}.pdf").read_bytes(),
                      f"Figure {number} export differs from the manuscript")
            for name in archive.namelist():
                check(name == Path(name).name and Path(name).suffix in (".tex",".sty",".png",".pdf"),
                      "Unexpected source member")
                payload = archive.read(name)
                if name.endswith(".tex"):
                    check(not re.search(rb"(?i)sk-[a-z0-9]{16,}|\b[a-z]:[\\/]|Authorization: Bearer|private-runs",
                                        payload), "Local reference or token")
                if (HERE / name).exists():
                    check((HERE/name).read_text(encoding="utf8").rstrip() ==
                          payload.decode("utf8").rstrip(), "Source changed since typesetting")
                (root/name).write_bytes(payload)
        proc = subprocess.run(["tectonic","-X","compile","--untrusted","main.tex"],
                              cwd=root,stdout=subprocess.PIPE,stderr=subprocess.STDOUT)
        check(proc.returncode == 0, proc.stdout[-1000:])
        new = root / "main.pdf"
        check(inspect(new) == original, "Standalone text differs")
        check(page_commands(PDF) == page_commands(new), "Standalone page commands differ")
        print(f"{len(original)} pages match in text and page commands. References and fonts verified.")


if __name__ == "__main__":
    verify()
