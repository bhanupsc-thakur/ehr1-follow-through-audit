"""Stream the pinned benchmark files in filename order."""
import gzip
import json
from pathlib import Path

DATA = Path(__file__).resolve().parents[1] / "data"


def load_all():
    for path in sorted(DATA.glob("*.jsonl.gz")):
        with gzip.open(path, "rt", encoding="utf-8") as archive:
            for line in archive:
                if line.strip():
                    yield json.loads(line)
