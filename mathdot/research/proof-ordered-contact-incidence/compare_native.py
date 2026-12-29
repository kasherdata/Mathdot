import json,hashlib,sys
def read(path):
    with open(path) as f:
        x=json.loads(next(line for line in f if line.startswith("{")))
    if x["failures"]:
        raise ValueError(f"{path} has failures")
    return x["records"],x["unexpected_no_contact"]
a,aa=read(sys.argv[1]); b,bb=read(sys.argv[2])
def hashrecords(x):
    return hashlib.sha256(json.dumps(x,separators=(",",":"),sort_keys=True).encode()).hexdigest()
print("baseline",len(a),hashrecords(a),"candidate",len(b),hashrecords(b))
for i,(x,y) in enumerate(zip(a,b)):
    if x!=y:
        print("FIRST DIFFERENCE",i,x,y);sys.exit(1)
assert len(a)==len(b) and aa==bb
print("Exact contact records and baseline anomaly list preserved")
