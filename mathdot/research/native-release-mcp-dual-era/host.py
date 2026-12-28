"""Fixed local Mathdot release/diagnostic proof; no arbitrary project or commands."""
import hashlib, json, os, pathlib, re, shutil, signal, subprocess, sys, tempfile

ROOT = pathlib.Path(__file__).resolve().parent
MANIFEST_HASH = "887565e388dc33813af614caf954ef30ad6f579f608b666d70b91a9fcc4d4caa"
MAX_REQUEST = 8192
MAX_RESULT = 65536
VERSION = "2025-11-25"
MODERN = "2026-07-28"
SUPPORTED = [MODERN, VERSION]
KEY = "io.modelcontextprotocol/"
SERVER = {"name":"mathdot-release-fixture","version":"0.2.0"}
if os.name != "posix":
    raise SystemExit("this fixed proof requires POSIX process cleanup")
if len(sys.argv) != 2 or not os.path.isabs(sys.argv[1]) or not pathlib.Path(sys.argv[1]).is_file():
    raise SystemExit("trusted absolute local Godot executable required")
ENGINE = str(pathlib.Path(sys.argv[1]).resolve())

def sha(data):
    return hashlib.sha256(data).hexdigest()

def canonical(obj):
    return json.dumps(obj,sort_keys=True,separators=(",",":"),allow_nan=False).encode()

mraw = (ROOT/"manifest.json").read_bytes()
if sha(mraw) != MANIFEST_HASH:
    raise SystemExit("fixed manifest identity mismatch")
MANIFEST = json.loads(mraw)
REVISION = sha(canonical(MANIFEST))

def verified_files():
    data={}
    for name, digest in MANIFEST.items():
        p = ROOT/name
        # Fixed hashed manifest is trusted release metadata; reject symlinks.
        if p.resolve()!=p or not p.is_file() or p.stat().st_size>16384:
            raise ValueError("FIXTURE_IDENTITY_MISMATCH")
        content=p.read_bytes()
        if sha(content)!=digest:
            raise ValueError("FIXTURE_IDENTITY_MISMATCH")
        data[name]=content
    return data

def error(code, message):
    return {"ok":False,"code":code,"message":message,"revision":REVISION}

# Only these fixture source entries exist, and only these fixed runner names are launched.
try:
    verified_files()
except (OSError, ValueError):
    raise SystemExit("fixed source identity mismatch")
TOOLS = [
    {"name":"read_fixture_release_status","description":"Read exact fixed local fixture revision and availability; no build.",
     "inputSchema":{"type":"object","properties":{},"additionalProperties":False},"annotations":{"readOnlyHint":True,"openWorldHint":False}},
    {"name":"diagnose_fixture_projects","description":"Run native read-only checks of the fixed good/warning/broken synthetic project fixtures.",
     "inputSchema":{"type":"object","properties":{"revision":{"type":"string","pattern":"^[0-9a-f]{64}$"}},"required":["revision"],"additionalProperties":False},"annotations":{"readOnlyHint":True,"openWorldHint":False}},
    {"name":"build_fixture_release_pack","description":"Build and run only the fixed synthetic release PCK; outputs discarded, no deployment.",
     "inputSchema":{"type":"object","properties":{"revision":{"type":"string","pattern":"^[0-9a-f]{64}$"}},"required":["revision"],"additionalProperties":False},"annotations":{"readOnlyHint":False,"destructiveHint":False,"openWorldHint":False}}
]
counts={"validation":0,"release":0}
def run_fixed(kind):
    if counts[kind] >= 1:return error("OPERATION_LIMIT","one attempt per fixture operation per host")
    try: originals=verified_files()
    except (OSError,ValueError):return error("FIXTURE_IDENTITY_MISMATCH","fixed sources changed")
    counts[kind]+=1
    marker,expected=("NATIVE_PROJECT_VALIDATION_CHECKS=25 PASS",25) if kind=="validation" else ("NATIVE_RELEASE_PACK_CHECKS=23 PASS",23)
    try:
        with tempfile.TemporaryDirectory(prefix="mathdot-local-release-mcp-") as td:
            base=pathlib.Path(td)
            for name,content in originals.items():
                dest=base/name;dest.parent.mkdir(parents=True,exist_ok=True);dest.write_bytes(content)
            env=os.environ.copy()
            # Child runner itself uses fresh profiles for every native fixture.
            for key,folder in (("XDG_DATA_HOME","data"),("XDG_CONFIG_HOME","config"),("XDG_CACHE_HOME","cache"),("APPDATA","appdata"),("LOCALAPPDATA","localappdata")):
                p=base/folder;p.mkdir();env[key]=str(p)
            # Temporary private child log; only bounded JSON is returned. Fixed trusted scripts.
            logfile=base/"result.log"
            with logfile.open("wb") as f:
                cp=subprocess.Popen([sys.executable,str(base/kind/"run.py"),ENGINE],cwd=base/kind,env=env,
                    stdin=subprocess.DEVNULL,stdout=f,stderr=subprocess.STDOUT,start_new_session=True)
                try: cp.wait(timeout=700)
                except subprocess.TimeoutExpired:
                    os.killpg(cp.pid,signal.SIGKILL)
                    cp.wait()
                    raise
            if logfile.stat().st_size>MAX_RESULT:
                return error("RESULT_LIMIT","fixture output exceeded bound")
            raw=logfile.read_text(errors="replace")
            if cp.returncode!=0 or not raw.rstrip().endswith(marker):
                return error("NATIVE_FIXTURE_FAILED","fixed native runner failed")
            report=json.loads(raw[:raw.rfind(marker)])
            if report.get("checks")!=expected:
                return error("REPORT_MISMATCH","unexpected fixture checks")
            unchanged=all((base/name).read_bytes()==content for name,content in originals.items())
            if not unchanged or verified_files()!=originals:
                return error("SOURCE_CHANGED","source comparison failed")
            # Reports contain only fixed typed fixture evidence; no raw child logs or paths.
            reply={"ok":True,"code":"PASS","revision":REVISION,"scope":"synthetic_"+kind,
                    "checks":expected,"source_unchanged":True,
                    "result":{"reports":report["reports"]} if kind=="validation" else {
                        "packs":report["packs"],"pack_byte_reproducible":report["pack_byte_reproducible"],
                        "packed_only_runtime_verified":True,"invalid_and_missing_profile_refused":True,
                        "artifacts_discarded":True}}
        return reply
    except subprocess.TimeoutExpired:return error("NATIVE_TIMEOUT","fixed native runner timed out")
    except (OSError,ValueError,KeyError):return error("FIXTURE_FAILURE","fixed fixture verification failed")

def wire(id,result=None,code=None,message=None):
    return {"jsonrpc":"2.0","id":id,**({"error":{"code":code,"message":message}} if code is not None else {"result":result})}
def content(id,data):
    return wire(id,{"content":[{"type":"text","text":json.dumps(data,separators=(",",":"))}],**({"isError":True} if not data["ok"] else {})})

initialized=ready=False

def modern_result(id, result, cache=False):
    stamped={**result,"resultType":"complete","_meta":{KEY+"serverInfo":SERVER}}
    if cache: stamped.update(ttlMs=0,cacheScope="private")
    return wire(id,stamped)

def dispatch(q):
    global initialized,ready
    if not isinstance(q,dict) or q.get("jsonrpc")!="2.0" or not isinstance(q.get("method"),str):
        return wire(None,code=-32600,message="invalid request")
    id=q.get("id");m=q["method"]
    if "id" in q and (not isinstance(id,(int,str)) or isinstance(id,bool)):
        return wire(None,code=-32600,message="invalid request id")
    p=q.get("params",{})
    if not isinstance(p,dict):
        return wire(id,code=-32602,message="invalid params") if "id" in q else None
    meta=p.get("_meta",{})
    if not isinstance(meta,dict):
        return wire(id,code=-32602,message="invalid metadata") if "id" in q else None
    # Modern requests are independent of the legacy handshake. Metadata is
    # only protocol information; it never gains authority or reaches fixtures.
    marked=any(k.startswith(KEY) for k in meta)
    modern=marked or m=="server/discover"
    if modern:
        if "id" not in q:return None
        version=meta.get(KEY+"protocolVersion")
        capabilities=meta.get(KEY+"clientCapabilities")
        if not isinstance(version,str) or not isinstance(capabilities,dict):
            return wire(id,code=-32602,message="required protocol metadata missing")
        if version!=MODERN:
            r=wire(id,code=-32022,message="Unsupported protocol version")
            r["error"]["data"]={"supported":SUPPORTED,"requested":version}
            return r
        if m=="server/discover":
            if set(p)!={"_meta"}:return wire(id,code=-32602,message="invalid discovery params")
            return modern_result(id,{"supportedVersions":SUPPORTED,"capabilities":{"tools":{}}},cache=True)
        if m in ("initialize","notifications/initialized","ping"):
            return wire(id,code=-32601,message="method not supported in 2026-07-28")
        p={k:v for k,v in p.items() if k!="_meta"}
    else:
        if m=="initialize" and "id" in q and not initialized:
            if not isinstance(p.get("protocolVersion"),str) or not isinstance(p.get("capabilities"),dict) or not isinstance(p.get("clientInfo"),dict):
                return wire(id,code=-32602,message="invalid initialize params")
            initialized=True
            return wire(id,{"protocolVersion":VERSION,"capabilities":{"tools":{}},"serverInfo":SERVER})
        if m=="notifications/initialized" and "id" not in q and initialized:
            ready=True;return None
        if "id" not in q:return None
        if m=="ping":return wire(id,{})
        if not ready:return wire(id,code=-32002,message="initialize first")
        # Legacy progress metadata is ignored; tool arguments remain exact.
        p={k:v for k,v in p.items() if k!="_meta"}
    if m=="tools/list":
        if p:return wire(id,code=-32602,message="invalid list params")
        result={"tools":TOOLS}
        return modern_result(id,result,cache=True) if modern else wire(id,result)
    if m!="tools/call":return wire(id,code=-32601,message="unknown method")
    if set(p)!={"name","arguments"} or not isinstance(p["arguments"],dict):
        return wire(id,code=-32602,message="invalid params")
    name,args=p["name"],p["arguments"]
    def reply(data):
        r=content(id,data)
        return modern_result(id,r["result"]) if modern else r
    if name=="read_fixture_release_status" and not args:
        try:verified_files()
        except (OSError,ValueError):return reply(error("FIXTURE_IDENTITY_MISMATCH","fixed sources changed"))
        return reply({"ok":True,"revision":REVISION,"scope":"synthetic_only","remaining":{k:1-v for k,v in counts.items()}})
    if name not in ("diagnose_fixture_projects","build_fixture_release_pack"):
        return wire(id,code=-32601,message="unknown fixture tool")
    if set(args)!={"revision"} or not isinstance(args["revision"],str) or not re.fullmatch("[0-9a-f]{64}",args["revision"]):
        return wire(id,code=-32602,message="invalid fixture revision")
    if args["revision"]!=REVISION:return reply(error("STALE_SOURCE_REVISION","exact fixed revision required"))
    return reply(run_fixed("validation" if name=="diagnose_fixture_projects" else "release"))

for _ in range(32):
    line=sys.stdin.buffer.readline(MAX_REQUEST+1)
    if not line:break
    if len(line)>MAX_REQUEST or not line.endswith(b"\n"):break
    try:q=json.loads(line);r=dispatch(q)
    except (ValueError,TypeError):r=wire(None,code=-32700,message="invalid JSON")
    if r is not None:
        result=json.dumps(r,separators=(",",":"),allow_nan=False)
        if len(result.encode())>MAX_RESULT:break
        print(result,flush=True)
