"""Exercise the scoped stdio bridge against actual native Godot."""
import json, pathlib, subprocess, sys, hashlib, shutil, tempfile
ROOT=pathlib.Path(__file__).resolve().parent
ENGINE=str(pathlib.Path(sys.argv[1] if len(sys.argv)==2 else shutil.which("godot")).resolve())
manifest=json.loads((ROOT/"manifest.json").read_text())
revision=hashlib.sha256(json.dumps(manifest,sort_keys=True,separators=(",",":")).encode()).hexdigest()
def req(id,method,params=None):
    return {"jsonrpc":"2.0","id":id,"method":method,**({"params":params} if params is not None else {})}
def call(id,name,args):
    return req(id,"tools/call",{"name":name,"arguments":args})
checks=0
def check(v,label):
    global checks
    if not v:raise AssertionError(label)
    checks+=1
requests=[
    req(0,"tools/list"),
    req(1,"initialize",{"protocolVersion":"2025-11-25","capabilities":{},"clientInfo":{"name":"test","version":"1"}}),
    {"jsonrpc":"2.0","method":"notifications/initialized"},
    req(2,"tools/list"),
    call(3,"read_fixture_release_status",{}),
    call(4,"diagnose_fixture_projects",{"revision":"0"*64}),
    call(5,"build_fixture_release_pack",{"revision":"0"*64}),
    call(6,"build_fixture_release_pack",{"revision":revision,"path":"/tmp/other"}),
    call(7,"unknown_tool",{}),
    call(8,"diagnose_fixture_projects",{"revision":revision}),
    call(9,"build_fixture_release_pack",{"revision":revision}),
    call(10,"diagnose_fixture_projects",{"revision":revision}),
    call(11,"build_fixture_release_pack",{"revision":revision}),
    call(12,"read_fixture_release_status",{})]
def run(host,requests):
    cp=subprocess.run([sys.executable,str(host),ENGINE],input="".join(json.dumps(q)+"\n" for q in requests),
        stdout=subprocess.PIPE,stderr=subprocess.PIPE,text=True,timeout=1000)
    check(cp.returncode==0 and not cp.stderr,"clean host exit")
    return {x["id"]:x for x in map(json.loads,cp.stdout.splitlines())}
def val(q):
    return json.loads(q["result"]["content"][0]["text"])
r=run(ROOT/"host.py",requests)
check(r[0]["error"]["code"]==-32002,"handshake required")
check(r[1]["result"]["protocolVersion"]=="2025-11-25","native protocol negotiation")
check(len(r[2]["result"]["tools"])==3,"exact tool catalog")
check(all("path" not in t["inputSchema"]["properties"] for t in r[2]["result"]["tools"]),"no caller path")
check(val(r[3])["revision"]==revision,"fixed source revision")
check(val(r[4])["code"]=="STALE_SOURCE_REVISION","stale diagnosis")
check(val(r[5])["code"]=="STALE_SOURCE_REVISION","stale build")
check(r[6]["error"]["code"]==-32602,"caller path refused")
check(r[7]["error"]["code"]==-32601,"unknown tool")
d=val(r[8]);b=val(r[9])
check(d["ok"] and d["checks"]==25 and d["source_unchanged"],"actual native diagnostics")
reports=d["result"]["reports"]
check(reports["good"]["report"]["errors"]==0 and reports["good"]["exit"]==0,"clean fixture")
check(reports["warning"]["report"]["warnings"]==1 and reports["warning"]["exit"]==0,"warning fixture")
check(reports["broken"]["report"]["errors"]==3 and reports["broken"]["exit"]==2,"broken fixture")
check(b["ok"] and b["checks"]==23 and b["source_unchanged"],"actual native release")
check(b["result"]["packed_only_runtime_verified"] and b["result"]["invalid_and_missing_profile_refused"],"native pack/runtime proof")
check(b["result"]["artifacts_discarded"],"disposable packs")
check(len(b["result"]["packs"])==2 and all(p["bytes"]>32 for p in b["result"]["packs"]),"two bounded output hashes")
check(val(r[10])["code"]=="OPERATION_LIMIT","diagnostic cap")
check(val(r[11])["code"]=="OPERATION_LIMIT","build cap")
check(val(r[12])["remaining"]=={"validation":0,"release":0},"remaining counts")
check(all(hashlib.sha256((ROOT/n).read_bytes()).hexdigest()==h for n,h in manifest.items()),"exact source hashes after")
# Deliberately modify a disposable exact host fixture copy before launch.
with tempfile.TemporaryDirectory() as td:
    dest=pathlib.Path(td)
    for n in ["host.py","manifest.json",*manifest]:
        p=dest/n;p.parent.mkdir(parents=True,exist_ok=True);shutil.copyfile(ROOT/n,p)
    (dest/"release/fixture/main.gd").write_text("# changed fixture\n")
    cp=subprocess.run([sys.executable,str(dest/"host.py"),ENGINE],capture_output=True,text=True,timeout=10)
    check(cp.returncode!=0 and "fixed source identity mismatch" in cp.stderr,"changed source launch refusal before native runner")
print(f"NATIVE_RELEASE_MCP_CHECKS={checks} PASS native_diagnostics={d['checks']} native_release={b['checks']}")
