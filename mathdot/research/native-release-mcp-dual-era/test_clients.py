"""Original one-shot local wire clients, no SDK claim; fixed fixtures only."""
import concurrent.futures, hashlib, json, pathlib, subprocess, sys
ROOT=pathlib.Path(__file__).resolve().parent
ENGINE=str(pathlib.Path(sys.argv[1]).resolve())
manifest=json.loads((ROOT/"manifest.json").read_bytes())
REV=hashlib.sha256(json.dumps(manifest,sort_keys=True,separators=(",",":")).encode()).hexdigest()
BASE="io.modelcontextprotocol/"
MODERN="2026-07-28"
LEGACY="2025-11-25"
def q(i,m,p=None):
    return {"jsonrpc":"2.0","id":i,"method":m,**({"params":p} if p is not None else {})}
def mq(i,m,p=None,version=MODERN):
    return q(i,m,{**(p or {}),"_meta":{BASE+"protocolVersion":version,BASE+"clientCapabilities":{},BASE+"clientInfo":{"name":"modern-fixture-check","version":"1"}}})
def call(i,name,args,modern=False):
    return (mq if modern else q)(i,"tools/call",{"name":name,"arguments":args})
def run(requests):
    cp=subprocess.run([sys.executable,str(ROOT/"host.py"),ENGINE],input="".join(json.dumps(r)+"\n" for r in requests),text=True,capture_output=True,timeout=850)
    assert cp.returncode==0 and not cp.stderr,(cp.returncode,cp.stderr)
    replies=[json.loads(line) for line in cp.stdout.splitlines()]
    assert len(replies)==len(set(r["id"] for r in replies))
    return {r["id"]:r for r in replies}
def data(r):return json.loads(r["result"]["content"][0]["text"])
def legacy_client():
    checks=0
    def check(v):
        nonlocal checks
        assert v
        checks+=1
    r=run([q(0,"tools/list"),q(1,"initialize",{"protocolVersion":LEGACY,"capabilities":{},"clientInfo":{"name":"legacy-fixture-check","version":"1"}}),{"jsonrpc":"2.0","method":"notifications/initialized"},q(2,"ping"),q(3,"tools/list"),call(4,"read_fixture_release_status",{}),call(5,"build_fixture_release_pack",{"revision":"0"*64}),call(6,"build_fixture_release_pack",{"revision":REV,"path":"/tmp/other"}),call(7,"build_fixture_release_pack",{"revision":REV}),call(8,"build_fixture_release_pack",{"revision":REV}),call(9,"read_fixture_release_status",{})])
    check(r[0]["error"]["code"]==-32002)
    check(r[1]["result"]["protocolVersion"]==LEGACY)
    check(r[2]["result"]=={})
    check(len(r[3]["result"]["tools"])==3 and "resultType" not in r[3]["result"])
    check(data(r[4])["revision"]==REV)
    check(data(r[5])["code"]=="STALE_SOURCE_REVISION")
    check(r[6]["error"]["code"]==-32602)
    b=data(r[7]);check(b["ok"] and b["checks"]==23 and b["source_unchanged"])
    check(b["result"]["packed_only_runtime_verified"] and b["result"]["invalid_and_missing_profile_refused"])
    check(b["result"]["artifacts_discarded"] and len(b["result"]["packs"])==2)
    check(data(r[8])["code"]=="OPERATION_LIMIT")
    check(data(r[9])["remaining"]=={"release":0,"validation":1})
    return checks,r[3]["result"]["tools"],b["checks"]
def modern_client():
    checks=0
    def check(v):
        nonlocal checks
        assert v
        checks+=1
    # Direct tool call before discovery: no handshake or prior protocol state needed.
    missing=q(5,"tools/call",{"name":"diagnose_fixture_projects","arguments":{"revision":REV},"_meta":{BASE+"protocolVersion":MODERN}})
    r=run([call(0,"read_fixture_release_status",{},True),mq(1,"server/discover"),mq(2,"tools/list"),mq(3,"tools/list",version="2099-01-01"),mq(4,"ping"),missing,call(6,"diagnose_fixture_projects",{"revision":"0"*64},True),call(7,"diagnose_fixture_projects",{"revision":REV,"path":"/tmp/other"},True),call(8,"diagnose_fixture_projects",{"revision":REV},True),call(9,"diagnose_fixture_projects",{"revision":REV},True),call(10,"read_fixture_release_status",{},True),q(11,"tools/list"),mq(12,"initialize")])
    check(data(r[0])["revision"]==REV)
    check(r[1]["result"]["supportedVersions"]==[MODERN,LEGACY])
    for i in [0,1,2,6,8,9,10]:
        check(r[i]["result"]["resultType"]=="complete" and r[i]["result"]["_meta"][BASE+"serverInfo"]["name"]=="mathdot-release-fixture")
    for i in [1,2]:
        check(r[i]["result"]["ttlMs"]==0 and r[i]["result"]["cacheScope"]=="private")
    check(len(r[2]["result"]["tools"])==3)
    check(r[3]["error"]["code"]==-32022 and r[3]["error"]["data"]=={"supported":[MODERN,LEGACY],"requested":"2099-01-01"})
    check(r[4]["error"]["code"]==-32601)
    check(r[5]["error"]["code"]==-32602)
    check(data(r[6])["code"]=="STALE_SOURCE_REVISION")
    check(r[7]["error"]["code"]==-32602)
    d=data(r[8]);check(d["ok"] and d["checks"]==25 and d["source_unchanged"])
    reports=d["result"]["reports"]
    check(reports["good"]["report"]["errors"]==0 and reports["good"]["exit"]==0)
    check(reports["warning"]["report"]["warnings"]==1 and reports["warning"]["exit"]==0)
    check(reports["broken"]["report"]["errors"]==3 and reports["broken"]["exit"]==2)
    check(data(r[9])["code"]=="OPERATION_LIMIT")
    check(data(r[10])["remaining"]=={"release":1,"validation":0})
    check(r[11]["error"]["code"]==-32002 and r[12]["error"]["code"]==-32601)
    return checks,r[2]["result"]["tools"],d["checks"]
with concurrent.futures.ThreadPoolExecutor(max_workers=2) as pool:
    lf=pool.submit(legacy_client);mf=pool.submit(modern_client)
    l,lt,release=lf.result();m,mt,diag=mf.result()
assert lt==mt
assert all(hashlib.sha256((ROOT/n).read_bytes()).hexdigest()==digest for n,digest in manifest.items())
print(f"DUAL_ERA_FIXTURE_CHECKS={l+m+2} PASS legacy={l} modern={m} native_release={release} native_diagnostics={diag}")
