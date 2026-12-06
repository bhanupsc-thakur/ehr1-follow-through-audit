"""Download the pinned gzip release archives to data/ and verify each checksum."""
import hashlib
import json
import shutil
import tempfile
from pathlib import Path
from urllib.request import urlopen

root=Path(__file__).resolve().parents[1]
manifest=json.loads((root/"audit/source_manifest.json").read_text())
cache=root/"data"
cache.mkdir(exist_ok=True)

for entry in manifest["files"]:
    dest=cache/entry["filename"]
    if dest.exists():
        if hashlib.sha256(dest.read_bytes()).hexdigest()!=entry["sha256"]:
            raise ValueError("Existing archive has the wrong checksum: "+dest.name)
        continue
    with tempfile.NamedTemporaryFile(dir=cache,delete=False) as temp:
        staging=Path(temp.name)
    try:
        with urlopen(entry["url"],timeout=120) as response, staging.open("wb") as sink:
            shutil.copyfileobj(response,sink)
        if hashlib.sha256(staging.read_bytes()).hexdigest()!=entry["sha256"]:
            raise ValueError("Downloaded archive has the wrong checksum: "+dest.name)
        staging.replace(dest)
        print("Verified",dest.name)
    finally:
        staging.unlink(missing_ok=True)
