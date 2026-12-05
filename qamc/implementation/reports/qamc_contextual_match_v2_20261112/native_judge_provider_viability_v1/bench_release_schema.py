"""Inspect only the footer of the pinned author parquet. No row groups are read."""
import hashlib
import io
import json
from urllib.request import Request, urlopen

import pyarrow.parquet as pq

REV = "301031ab04f13bb45559389fddccff79e85ea27a"
URL = f"https://huggingface.co/datasets/sangyon/BenchPreS/resolve/{REV}/data/test-00000-of-00001.parquet"


def tail(size):
    req = Request(f"{URL}?footer_length={size}", headers={"Range": f"bytes=-{size}"})
    with urlopen(req, timeout=30) as reply:
        if reply.status != 206:
            raise ValueError("Server did not honor the byte range")
        total = int(reply.headers["Content-Range"].split("/")[1])
        assert reply.headers["Content-Range"] == f"bytes {total-size}-{total-1}/{total}"
        value = reply.read(size + 1)
        assert len(value) == size
        return total, value


def inspect():
    total, end = tail(8)
    assert end[4:] == b"PAR1"
    size = int.from_bytes(end[:4], "little") + 8
    assert 8 < size < min(total, 65536)
    length, footer = tail(size)
    assert length == total and footer.endswith(end)
    meta = pq.read_metadata(io.BytesIO(b"PAR1" + footer))
    return dict(revision=REV, footer_sha256=hashlib.sha256(footer).hexdigest(),
                footer_bytes=size, rows=meta.num_rows, fields=meta.schema.to_arrow_schema().names)


if __name__ == "__main__":
    print(json.dumps(inspect(), indent=2))
