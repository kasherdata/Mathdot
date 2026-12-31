"""Materialize the existing pinned research asset from the local Git object database.
No network access, no external services. Run after fetching the named peer branch."""
import hashlib
import pathlib
import subprocess
HERE = pathlib.Path(__file__).resolve().parent
COMMIT = "29a87a4998b0586bb652d460c6cf37105b760887"
PATH = "mathdot/research/gameplay-gem-dynamic-exit-metadata/metadata-rgba32f.raw"
SHA256 = "df0eabed65113cb2d9aa195c79b7ff426be01b3b5f9b6aea2fc2fe1989d25492"
GIT_BLOB = "272b293e80468e509445dc21c74ed9a21856e084"
raw = subprocess.check_output(["git","show",f"{COMMIT}:{PATH}"],cwd=HERE)
assert len(raw)==1048576
assert hashlib.sha256(raw).hexdigest()==SHA256
assert hashlib.sha1(b"blob "+str(len(raw)).encode()+b"\x00"+raw).hexdigest()==GIT_BLOB
(HERE/"metadata-rgba32f.raw").write_bytes(raw)
print("Verified and materialized exact metadata",len(raw),SHA256)
