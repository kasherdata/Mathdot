# Fetch explicitly licensed official CIE observer only, not glass or sunlight spectra.
import urllib.request,hashlib,sys
from pathlib import Path
url="https://files.cie.co.at/Publications-datasets/CIE_xyz_1931_2deg.csv"
p=Path(sys.argv[1])
with urllib.request.urlopen(url,timeout=20) as r:b=r.read()
assert hashlib.md5(b).hexdigest()=="17cca777db64b17170f06f67ce9d3ab7"
assert hashlib.sha256(b).hexdigest()=="fa663e3535a7e0763a745993a1f0a192eb0275ac46ad2d1befd7626841e713c1"
p.write_bytes(b)
print("CIE observer exact hash verified",len(b))
# Source: CIE 2019, Colour-matching functions of CIE 1931 standard colorimetric observer,
# DOI 10.25039/CIE.DS.xvudnb9b, CC BY-SA 4.0 per official dataset metadata.
# Raw table not redistributed in this research branch; preserve its distinct license.
