"use strict";
// Trusted local test launcher, not an RPC server or arbitrary execution bridge.
// Only selects matching engine CLI, fixed source fixture, and own fresh tmp roots.
const fs=require("node:fs"),os=require("node:os"),path=require("node:path"),crypto=require("node:crypto"),cp=require("node:child_process"),assert=require("node:assert/strict");
const engine=process.argv[2];
if(process.argv.length!==3||!engine||!path.isAbsolute(engine)||!fs.statSync(engine).isFile())throw Error("Supply exactly one trusted absolute matching editor executable.");
const source=path.join(__dirname,"fixture","addons","mathdot_owned_author");
const files=["plugin.cfg","plugin.gd"];
const sha=x=>crypto.createHash("sha256").update(x).digest("hex");
const read=p=>fs.readFileSync(p);
const original=Object.fromEntries(files.map(f=>[f,sha(read(path.join(source,f)))]));
const blank=Buffer.from('[gd_scene format=3]\n\n[node name="MathdotOwnedScene" type="Node"]\n',"utf8");
const initialSha=sha(blank),runs=[];
function create(mode){
 const owned=fs.mkdtempSync(path.join(os.tmpdir(),"mathdot-owned-scene-"));
 const project=path.join(owned,"project"),profile=path.join(owned,"profile"),tmp=path.join(owned,"tmp");
 for(const p of [project,profile,tmp])fs.mkdirSync(p);
 const add=path.join(project,"addons","mathdot_owned_author");fs.mkdirSync(add,{recursive:true});
 const id=crypto.randomBytes(16).toString("hex");
 for(const f of files)fs.copyFileSync(path.join(source,f),path.join(add,f),fs.constants.COPYFILE_EXCL);
 const cfg='config_version=5\n[application]\nconfig/name="Mathdot Owned Synthetic '+id+'"\nrun/main_scene="res://mathdot_owned_scene.tscn"\n[editor_plugins]\nenabled=PackedStringArray("res://addons/mathdot_owned_author/plugin.cfg")\n[rendering]\nrenderer/rendering_method="gl_compatibility"\n[mathdot]\nowned_authoring/enabled='+(mode==="disabled"?"false":"true")+'\nowned_authoring/project_id="'+id+'"\nowned_authoring/initial_scene_sha256="'+initialSha+'"\nowned_authoring/test_mode="'+mode+'"\n';
 fs.writeFileSync(path.join(project,"project.godot"),cfg,{flag:"wx"});
 fs.writeFileSync(path.join(project,"mathdot_owned_scene.tscn"),blank,{flag:"wx"});
 const isolated={...process.env,TEMP:tmp,TMP:tmp,TMPDIR:tmp,APPDATA:path.join(profile,"appdata"),LOCALAPPDATA:path.join(profile,"localappdata"),XDG_CONFIG_HOME:path.join(profile,"config"),XDG_DATA_HOME:path.join(profile,"data"),XDG_CACHE_HOME:path.join(profile,"cache")};
 for(const key of ["APPDATA","LOCALAPPDATA","XDG_CONFIG_HOME","XDG_DATA_HOME","XDG_CACHE_HOME"])fs.mkdirSync(isolated[key],{recursive:true});
 const run=cp.spawnSync(engine,["--headless","--editor","--path",project,"--audio-driver","Dummy"],{env:isolated,encoding:"utf8",windowsHide:true,timeout:120000,maxBuffer:4*1024*1024});
 const output=(run.stdout||"")+"\n"+(run.stderr||"");fs.writeFileSync(path.join(owned,"native.log"),output,{flag:"wx"});
 const marker=output.split(/\r?\n/).filter(l=>l.startsWith("MATHDOT_OWNED_SCENE_RESULT="));
 assert.equal(run.status,0,mode+" clean native editor startup/shutdown required");
 assert.ok(!run.error,mode+" no process error");
 assert.ok(!/(^|\n)\s*(?:ERROR|SCRIPT ERROR|WARNING):/m.test(output),mode+" no diagnostics");
 assert.equal(marker.length,1,mode+" exactly one native marker");
 const result=JSON.parse(marker[0].slice("MATHDOT_OWNED_SCENE_RESULT=".length));
 assert.equal(result.mode,mode);assert.equal(result.failures.length,0);
 assert.ok(result.checks>=3);
 assert.equal(sha(read(path.join(project,"project.godot"))),sha(Buffer.from(cfg)));
 for(const f of files){assert.equal(sha(read(path.join(source,f))),original[f]);assert.equal(sha(read(path.join(add,f))),original[f]);}
 const after=sha(read(path.join(project,"mathdot_owned_scene.tscn")));
 const diskTamper=mode==="disk_tamper"||mode==="postcommit_disk";
 assert.equal(after!==initialSha,mode==="save"||diskTamper,mode+" only save or explicit trusted disk-tamper fixture changes owned fixed scene");
 if(diskTamper)assert.equal(after,sha(Buffer.concat([blank,Buffer.from("\n")])),mode+" exact externally injected newline preserved");
 runs.push({mode,checks:result.checks,exit:run.status,changed_scene:after!==initialSha,source_unchanged:true});
 // Artifacts retained within the explicitly owned temporary workspace for audit.
 console.log(JSON.stringify(runs.at(-1)));
 return {owned,project,isolated};
}
for(const mode of ["save","undo","tamper","tamper_rotation","tamper_visibility","tamper_layout","tamper_root","tamper_resource","disk_tamper","history_tamper","postcommit_disk","postcommit_storage","disabled"]) {
 const env=create(mode);
 if(mode==="disabled"){
  const runtime=path.join(env.project,"runtime_refusal.gd");
  fs.writeFileSync(runtime,'extends SceneTree\nfunc _initialize() -> void:\n\tvar available := ClassDB.class_exists("MathdotOwnedScene") and ClassDB.can_instantiate("MathdotOwnedScene")\n\tprint("OWNED_SCENE_RUNTIME_CLASS_AVAILABLE=" + str(available))\n\tquit(1 if available else 0)\n',{flag:"wx"});
  const r=cp.spawnSync(engine,["--headless","--path",env.project,"--script","res://runtime_refusal.gd","--audio-driver","Dummy"],{env:env.isolated,encoding:"utf8",windowsHide:true,timeout:30000,maxBuffer:1024*1024});
  const out=(r.stdout||"")+"\n"+(r.stderr||"");
  fs.writeFileSync(path.join(env.owned,"runtime.log"),out,{flag:"wx"});
  assert.equal(r.status,0,"editor binary runtime refusal clean exit");
  assert.ok(out.includes("OWNED_SCENE_RUNTIME_CLASS_AVAILABLE=false"),"runtime class unavailable");
  assert.ok(!/(^|\n)\s*(?:ERROR|SCRIPT ERROR|WARNING):/m.test(out));
 }
}
console.log("OWNED_SCENE_HOST_RESULT="+JSON.stringify({ok:true,runs}));
