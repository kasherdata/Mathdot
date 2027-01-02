#!/usr/bin/env python3
"""Report exact archived native image hash matches; never imply cross-run equivalence on mismatch."""
import argparse
import hashlib
import json
from pathlib import Path

PRIOR_ENGINE = "c80dfba01dceb58d8ba1db4177cb8bce3cc8c71d"
PRIOR_ARCHIVE = "3a6216e128f0b3c15f3690631789b39b02e9fb2926397996af9a68b7760c2982"
PRIOR_DIGESTS = "5aa5c30304176df75f2c2933a1c2bb4c873fb0f55fad6fed2c98013114199fea"
PRIOR_AUDIT = "98ca214b6c8140cee031037e2bfe37c4e06e5c47df4bd52ea38840600cff52ea"
PRIOR_MANIFEST = "dc62288ef7a9b43a4cc6ab745bf1d1773dc823fc22e823b4aef6f597f3f735fd"

def digest(p):
    return hashlib.sha256(p.read_bytes()).hexdigest()

def need(ok, reason):
    if not ok:
        raise ValueError(reason)

def main():
    p=argparse.ArgumentParser()
    p.add_argument("baseline", type=Path, help="Same-run original 56 native PNGs")
    p.add_argument("--prior-digests", type=Path, required=True)
    p.add_argument("--prior-audit", type=Path, required=True)
    p.add_argument("--prior-manifest", type=Path)
    p.add_argument("--output", type=Path, required=True)
    a=p.parse_args()
    need(digest(a.prior_digests)==PRIOR_DIGESTS, "wrong prior image digest manifest")
    need(digest(a.prior_audit)==PRIOR_AUDIT, "wrong prior raw audit")
    prior_audit=json.loads(a.prior_audit.read_text())
    need(prior_audit["engine"] == PRIOR_ENGINE and prior_audit["passed_integrity"] is True, "wrong prior linked engine")
    previous={}
    for line in a.prior_digests.read_text().splitlines():
        sha, name = line.split("  ")
        path=Path(name)
        need(path.parent == Path("spell-baseline") and path.suffix==".png" and path.name not in previous and len(sha)==64, "malformed prior image record")
        previous[path.name]=sha
    need(len(previous)==56, "wrong prior count")
    same=json.loads((a.baseline/"spell_baseline.json").read_text())
    rec={x["filename"]:x for x in same["records"]}
    need(set(rec)==set(previous)=={x.name for x in a.baseline.glob("*.png")}, "same-run original image set mismatch")
    if a.prior_manifest:
        need(digest(a.prior_manifest)==PRIOR_MANIFEST, "wrong prior raw native metadata")
        old=json.loads(a.prior_manifest.read_text())
        need(old["engine"]["hash"]==PRIOR_ENGINE and old["native"] is True, "wrong prior metadata linked engine")
        prevmeta={x["filename"]:x for x in old["records"]}
        need(set(prevmeta)==set(previous), "prior metadata/image mismatch")
        for name in previous:
            need(prevmeta[name]["sha256"]==previous[name],"prior metadata image digest mismatch")
            for k in ("camera_position","camera_target","camera_fov","hero_position","spell_origin","glow_enabled","view","lighting","mode"):
                need(prevmeta[name][k]==rec[name][k],"prior/new baseline metadata mismatch "+name+" "+k)
            if "effect" in prevmeta[name]:
                need(prevmeta[name]["effect"]==rec[name]["effect"],"prior/new native old effect metadata mismatch "+name)
    rows=[]
    for name, oldsha in sorted(previous.items()):
        sha=digest(a.baseline/name)
        need(sha==rec[name]["sha256"], "same-run metadata image digest mismatch")
        rows.append({"filename":name,"prior_sha256":oldsha,"same_run_sha256":sha,"equal":sha==oldsha})
    matched=sum(x["equal"] for x in rows)
    report={"prior_engine":PRIOR_ENGINE,"prior_artifact_id":18440808672,"prior_run":53234210291,"prior_archive_sha256":PRIOR_ARCHIVE,"same_run_engine":same["engine"]["hash"],"strict_prior_raw_metadata_checked":a.prior_manifest is not None,"images":56,"exact_hash_matches":matched,"exact_hash_mismatches":56-matched,"ordinary_exact_matches":sum(x["equal"] and x["filename"].startswith("ordinary_") for x in rows),"results":rows,"scope":"Prior exact image bytes only; any mismatch requires side-by-side review and does not establish visual equivalence. Same-run matched old/new controls remain mandatory."}
    a.output.write_text(json.dumps(report,indent=2)+"\n")
    print("PRIOR_EXACT_IMAGE_MATCHES",matched,"of 56; mismatches",56-matched)
if __name__=="__main__":
    main()
