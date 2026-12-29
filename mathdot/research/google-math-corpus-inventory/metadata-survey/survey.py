#!/usr/bin/env python3
"""Metadata-only priority sweep for a pinned Google/DeepMind work inventory.

One sequential arXiv legacy API connection, at most one start per 3.3 seconds.
No proof/PDF/full-text downloads. Emits checkpoint JSON lines (rows + counts).
See https://info.arxiv.org/help/api/tou.html (descriptive metadata CC0).
"""
import argparse, collections, csv, datetime, hashlib, io, json, pathlib, re, sys, time, urllib.parse, urllib.request, urllib.error, xml.etree.ElementTree as ET

PIN = "89ed41fe810ee7c80b7c415cb1930b03f7af2d46"
INDEX_URL = f"https://raw.githubusercontent.com/kasherdata/Mathdot/{PIN}/mathdot/research/google-math-corpus-inventory/formal-papers-index/"
NS = {"a": "http://www.w3.org/2005/Atom", "ar": "http://arxiv.org/schemas/atom"}
API = "https://export.arxiv.org/api/query"
# Regexes label metadata for prioritization, not proof relevance or endorsement.
TERMS = {
 "graphics_optics": r"render(?:ing|er)|ray.trac|rasteriz|shad(?:ing|er)|texture|mipmap|BRDF|reflectance|light transport|global illumination|diffraction|wavefront|optical|photon|point spread|holograph|photometric|super.resolution|image restor|light field|scattering",
 "geometry_animation": r"mesh|triangulat|tetrahed|signed distance|point cloud|voxel|surface reconstruct|polygon|barycentric|geodesic|curvature|skeleton|skeletal|rigging|quaternion|deformation|distance transform|collision detection|motion interpol",
 "numeric_algorithms": r"fast multipole|Chebyshev|Pad[eé]|quadrature|interpolat|low.rank|matrix multipli|precondition|iterative solv|Krylov|sparse matrix|finite element|finite volume|multigrid|numerical|differential equation|time.stepp|error bound|\bFFT\b|Fourier transform|rational approximation|polynomial approximation",
 "physical_simulation": r"elastic|fluid|Navier.Stokes|wave equation|Maxwell|diffusion|transport equation|viscoelastic|dynamical system|Hamiltonian|simulation|turbulence|contact mechanics|fluid.structure|lattice Boltzmann|conservation law",
 "optimization_algorithms": r"optimi[sz]ation|scheduling|submodular|dynamic programming|convex|mixed.integer|gradient descent|packing|matching|graph algorithm|shortest path|graph Laplacian|rank minimi|approximation algorithm",
 "agent_story_tools": r"formal verification|model checking|temporal logic|constraint satisfaction|\bplanning\b|multi.agent|automata|program synthesis|incremental computation|type inference|game graph",
 "interdisciplinary": r"protein|biological|chemistry|spectroscopy|medical imaging|microscopy|remote sensing|acoustic|waveguide|polymer|porous media|fib(?:er|re)|granular|materials science|statistical mechanics",
}
PAT = {k: re.compile(r, re.I) for k,r in TERMS.items()}
# Merely exclude these from the game-research queue; no technical inspection.
EXCLUDE = re.compile(r"\b(?:weapon|weapons|missile|missiles|warhead|munitions?|artillery|hypersonic|ramjet|rocket|malware|ransomware|exploit(?:s|ation)?|vulnerability|vulnerabilities|cybersecurity|intrusion detection|cryptanalysis|password cracking|penetration testing|target tracking)\b", re.I)
DIRECT_CATS={"cs.GR","cs.CG","math.NA","math.OC","physics.optics","physics.comp-ph","eess.IV","cs.CV","math.MG","cs.DS"}
BRIDGE_CATS={"math.AP","math.DS","math.FA","math.PR","math.CO","math.SP","math.IT","math-ph","physics.flu-dyn","cond-mat.soft","q-bio.QM","cs.LG","cs.AI","cs.LO","eess.SP","cs.RO","physics.data-an"}
STRONG={"graphics_optics","geometry_animation","numeric_algorithms","physical_simulation"}
def clean(x): return " ".join((x or "").split())
def arxiv_id(path):
    if not path.startswith("arxiv/"): return None
    s=path[6:]
    if re.fullmatch(r"\d{4}\.\d{4,5}",s): return s
    m=re.fullmatch(r"([A-Za-z.-]+)-(\d{7})",s)
    return m.group(1)+"/"+m.group(2) if m else None
def base_id(url):
    val=url.split("/abs/",1)[-1]
    return re.sub(r"v\d+$","",val)
def tags(title,abstract,cats):
    title_hits=sorted(k for k,p in PAT.items() if p.search(title))
    abs_hits=sorted(k for k,p in PAT.items() if p.search(abstract))
    score=4*len(title_hits)+len(abs_hits)+(3 if set(cats)&DIRECT_CATS else 1 if set(cats)&BRIDGE_CATS else 0)
    # Direct, strongly applicable title + corroborating abstract/category deserves P1.
    if score>=8 and (set(title_hits)&STRONG or "agent_story_tools" in title_hits): priority="P1"
    elif score>=3 or title_hits or abs_hits: priority="P2"
    else: priority="P3"
    return title_hits,abs_hits,score,priority
def load_index(args):
    rows=[]
    for i in range(1,14):
        name=f"part-{i:02d}.tsv"
        if args.index_dir: data=(pathlib.Path(args.index_dir)/name).read_text(encoding="utf-8")
        else:
            with urllib.request.urlopen(INDEX_URL+name, timeout=90) as f: data=f.read().decode("utf-8")
        rows.extend(csv.DictReader(io.StringIO(data),delimiter="\t"))
    if len(rows)!=24834 or len({(r["repository"],r["work_path"]) for r in rows})!=24834:
        raise RuntimeError("Pinned work index count mismatch")
    mapping=collections.defaultdict(list)
    others=[]
    for r in rows:
        aid=arxiv_id(r["work_path"])
        key=r["repository"]+"/"+r["work_path"]
        if aid: mapping[aid].append(key)
        else: others.append({"work":key,"id":"","status":"NON_ARXIV_PENDING_PINNED_YAML","priority":"UNRESOLVED","title":"","categories":[],"source":"pinned directory only"})
    return mapping,others
def emit(obj): print(json.dumps(obj,ensure_ascii=False,separators=(",",":")),flush=True)
def main():
    ap=argparse.ArgumentParser()
    ap.add_argument("--index-dir",help="Directory containing pinned 13 TSVs; otherwise pinned raw URL.")
    ap.add_argument("--start-batch",type=int,default=0)
    ap.add_argument("--stop-batch",type=int,default=None,help="Exclusive. Resume at next uncommitted batch.")
    ap.add_argument("--batch-size",type=int,default=200,choices=range(1,201),metavar="1..200")
    ap.add_argument("--interval",type=float,default=3.3)
    ap.add_argument("--include-nonarxiv",action="store_true")
    args=ap.parse_args()
    mapping,others=load_index(args)
    ids=sorted(mapping,reverse=True)
    emit({"kind":"manifest","pin":PIN,"work_total":sum(map(len,mapping.values()))+len(others),"arxiv_work_count":sum(map(len,mapping.values())),"unique_arxiv_ids":len(ids),"non_arxiv_work_count":len(others),"batch_size":args.batch_size,"batch_count":(len(ids)+args.batch_size-1)//args.batch_size})
    if args.include_nonarxiv: emit({"kind":"nonarxiv","rows":others})
    last_start=0.0
    for batch,start in enumerate(range(0,len(ids),args.batch_size)):
        if batch<args.start_batch: continue
        if args.stop_batch is not None and batch>=args.stop_batch: break
        expected=ids[start:start+args.batch_size]
        params=urllib.parse.urlencode({"id_list":",".join(expected),"max_results":len(expected)})
        entries={}; failure=None
        for retry in range(3):
            time.sleep(max(0.0,max(3.3,args.interval)-(time.monotonic()-last_start)))
            last_start=time.monotonic()
            try:
                req=urllib.request.Request(API+"?"+params,headers={"User-Agent":"Mathdot metadata survey/1.0 (research catalog; single sequential client)"})
                with urllib.request.urlopen(req,timeout=90) as f: data=f.read()
                root=ET.fromstring(data)
                for el in root.findall("a:entry",NS):
                    version_url=el.findtext("a:id","",NS)
                    aid=base_id(version_url)
                    if aid in expected: entries[aid]=el
                failure=None
                break
            except urllib.error.HTTPError as e:
                failure=f"HTTP_{e.code}"
                if e.code not in (429,500,502,503,504): break
                wait=e.headers.get("Retry-After")
                time.sleep(max(15.0,float(wait)) if wait and wait.isdigit() else 15.0*(retry+1))
            except (OSError,ET.ParseError) as e:
                failure=type(e).__name__
                time.sleep(15.0*(retry+1))
        now=datetime.datetime.now(datetime.timezone.utc).isoformat()
        rows=[]
        for aid in expected:
            el=entries.get(aid)
            if el is None:
                row={"id":aid,"status":"API_ERROR_"+failure if failure else "API_MISSING","priority":"UNRESOLVED","title":"","categories":[],"source":API,"when":now}
            else:
                title=clean(el.findtext("a:title","",NS))
                cats=sorted({e.attrib.get("term","") for e in el.findall("a:category",NS)}-{""})
                primary=el.find("ar:primary_category",NS)
                version_url=el.findtext("a:id","",NS)
                common={"id":aid,"categories":cats,"primary":primary.attrib.get("term","") if primary is not None else "", "version_url":version_url,"source":API,"when":now}
                if EXCLUDE.search(title) or "cs.CR" in cats:
                    row={**common,"status":"METADATA_SCOPE_EXCLUDED","priority":"EXCLUDED","title":"","reason":"title/category scope exclusion"}
                else:
                    abstract=clean(el.findtext("a:summary","",NS))
                    if EXCLUDE.search(abstract):
                        row={**common,"status":"METADATA_SCOPE_EXCLUDED","priority":"EXCLUDED","title":"","reason":"abstract scope exclusion"}
                    else:
                        th,ah,score,priority=tags(title,abstract,cats)
                        row={**common,"status":"METADATA_ONLY_NOT_PROOF_READ","priority":priority,"title":title,"title_tags":th,"abstract_tags":ah,"score":score,"abstract_sha256":hashlib.sha256(abstract.encode()).hexdigest()}
            for key in mapping[aid]: rows.append({**row,"work":key})
        emit({"kind":"batch","batch":batch,"expected_ids":len(expected),"returned_ids":len(entries),"failure":failure,"counts":dict(collections.Counter(x["status"] for x in rows)),"priorities":dict(collections.Counter(x["priority"] for x in rows)),"rows":rows})
if __name__=="__main__": main()
