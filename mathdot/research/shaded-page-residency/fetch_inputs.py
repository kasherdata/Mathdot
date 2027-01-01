"""Fetch only exact listed CC0 texture inputs; no source assets bundled."""
import hashlib,json,urllib.request
from pathlib import Path,PurePosixPath
here=Path(__file__).resolve().parent
rows=json.loads((here/"inputs.json").read_text())
root=here/"inputs";root.mkdir(exist_ok=True)
for row in rows:
    rel=PurePosixPath(row["path"])
    if rel.is_absolute() or ".." in rel.parts or rel.parts[0]!="textures" or not row["url"].startswith("https://dl.polyhaven.org/"):
        raise ValueError("unexpected source path")
    dest=root.joinpath(*rel.parts[1:]);dest.parent.mkdir(parents=True,exist_ok=True)
    if dest.is_file() and hashlib.sha256(dest.read_bytes()).hexdigest()==row["sha256"]:continue
    req=urllib.request.Request(row["url"],headers={"User-Agent":"Mathdot research fixture (CC0 textures from Poly Haven)"})
    with urllib.request.urlopen(req,timeout=90) as f:data=f.read(row["bytes"]+1)
    if len(data)!=row["bytes"] or hashlib.sha256(data).hexdigest()!=row["sha256"]:raise ValueError("source hash differs")
    dest.write_bytes(data)
print("Exact CC0 texture inputs verified. Run directional_residency.py inputs")
