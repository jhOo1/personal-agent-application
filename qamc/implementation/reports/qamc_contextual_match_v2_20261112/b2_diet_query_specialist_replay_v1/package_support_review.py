"""Verify the frozen local forms and make one private archive per human reviewer."""
import argparse
import json
from pathlib import Path
from tempfile import TemporaryDirectory
from zipfile import ZIP_DEFLATED, ZipFile

from render_cross_history_forms import render


def package(source, destination):
    if destination.exists():
        raise FileExistsError(destination)
    with TemporaryDirectory(dir=destination.parent) as tmp:
        stage = Path(tmp)
        render(source / "original", stage / "rendered", expected_rows=14)
        archives = stage / "deliveries"
        archives.mkdir(mode=0o700)
        for number in range(1, 6):
            name = f"reviewer_{number}"
            if number < 5:
                original = source / "original" / (name + ".jsonl")
                html = source / "reviewers" / (name + ".html")
                expected = (stage / "rendered" / html.name).read_bytes()
            else:
                repeat = source / "independent_repeat"
                original = repeat / (name + "_original.jsonl")
                html = repeat / (name + ".html")
                rows = [json.loads(line) for line in original.read_text().splitlines()]
                if len(rows) != 14:
                    raise ValueError("Unexpected repeat allocation")
                template = Path(__file__).with_name("cross_history_form.html").read_text()
                payload = json.dumps(dict(name=name + ".jsonl", rows=rows), ensure_ascii=False)
                expected = template.replace("__PACKET_JSON__", payload.replace("<", r"\u003c")).encode()
            if html.read_bytes() != expected:
                raise ValueError(f"Frozen and reconstructed forms differ for {name}")
            rows = [json.loads(line) for line in original.read_text().splitlines()]
            fields = {"item", "task", "history", "answer", "verdict", "reason", "decisive_action"}
            if any(set(row) != fields or any(row[k] for k in ("verdict","reason","decisive_action")) for row in rows):
                raise ValueError("Unexpected fields or populated judgments")
            archive = archives / (name + ".zip")
            with ZipFile(archive, "x", compression=ZIP_DEFLATED) as out:
                out.writestr(html.name, expected)
            archive.chmod(0o600)
            with ZipFile(archive) as check:
                if check.namelist() != [html.name] or check.read(html.name) != expected:
                    raise ValueError(f"Archive validation failed for {name}")
        archives.rename(destination)


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("source", type=Path)
    parser.add_argument("new_destination", type=Path)
    args = parser.parse_args()
    package(args.source, args.new_destination)
