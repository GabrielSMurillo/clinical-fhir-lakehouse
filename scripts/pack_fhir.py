"""Sort and gzip Synthea NDJSON so the same input always gives the same bytes."""

import gzip
import sys
from pathlib import Path


def pack(source: Path, target: Path) -> None:
    target.mkdir(parents=True, exist_ok=True)
    files = sorted(source.glob("*.ndjson"))
    if not files:
        raise SystemExit(f"No NDJSON files in {source}")
    for path in files:
        lines = sorted(line for line in path.read_bytes().splitlines() if line.strip())
        with (target / f"{path.name}.gz").open("wb") as raw:
            with gzip.GzipFile(filename="", mode="wb", fileobj=raw, mtime=0) as out:
                out.write(b"\n".join(lines) + b"\n")
        print(f"{path.stem}: {len(lines)} resources")


if __name__ == "__main__":
    pack(Path(sys.argv[1]), Path(sys.argv[2]))
