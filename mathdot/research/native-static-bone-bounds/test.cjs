"use strict";
const fs=require("node:fs"),os=require("node:os"),path=require("node:path"),cp=require("node:child_process"),assert=require("node:assert/strict");
const engine=process.argv[2],smoke=process.argv.includes("--smoke-only"),mobile=process.argv.includes("--mobile");
if(!engine||!path.isAbsolute(engine)||!fs.statSync(engine).isFile())throw Error("Trusted absolute matching Mathdot editor executable required");
const renderer=mobile?"mobile":"forward_plus",modes=["default","off","on"],runs=[];
const owned=fs.mkdtempSync(path.join(os.tmpdir(),"mathdot-bone-bounds-"));
for(let mode of modes){
 const dir=path.join(owned,mode),project=path.join(dir,"project"),roaming=path.join(dir,"appdata"),local=path.join(dir,"localappdata");
 for(let p of [dir,project,roaming,local])fs.mkdirSync(p);
 for(let f of ["probe.gd","probe.tscn"])fs.copyFileSync(path.join(__dirname,f),path.join(project,f),fs.constants.COPYFILE_EXCL);
 let cfg=fs.readFileSync(path.join(__dirname,"project.godot"),"utf8");
 if(mode!=="default")cfg+="\nmathdot/rd_static_bone_bounds="+(mode==="on"?"true":"false")+"\n";
 fs.writeFileSync(path.join(project,"project.godot"),cfg,{flag:"wx"});
 const run=cp.spawnSync(engine,["--path",project,"--rendering-method",renderer,"--rendering-driver","vulkan","--audio-driver","Dummy","--verbose"],{encoding:"utf8",windowsHide:true,timeout:120000,maxBuffer:16*1024*1024,env:{...process.env,APPDATA:roaming,LOCALAPPDATA:local}});
 let log=(run.stdout||"")+"\n"+(run.stderr||"");
 fs.writeFileSync(path.join(dir,"native.log"),log,{flag:"wx"});
 assert.equal(run.status,0,mode+" exit; inspect retained own log "+dir);
 assert.ok(!run.error);
 assert.ok(!/(^|\n)\s*(ERROR|SCRIPT ERROR|WARNING):/m.test(log),mode+" clean native diagnostics");
 let markers=log.split(/\r?\n/).filter(l=>l.startsWith("MATHDOT_STATIC_BONE_BOUNDS_FIXTURE="));assert.equal(markers.length,1);
 let result=JSON.parse(markers[0].slice("MATHDOT_STATIC_BONE_BOUNDS_FIXTURE=".length));
 assert.deepEqual(result.failures,[]);assert.equal(result.enabled,mode==="on");
 let parity=log.split(/\r?\n/).filter(l=>l.startsWith("MATHDOT_STATIC_BONE_BOUNDS_PARITY "));
 if(mode!=="on")assert.equal(parity.length,0);
 if(mode==="on"&&!smoke){assert.ok(parity.length>=8,"actual cached native checks required; compile tests=yes");assert.ok(parity.some(l=>Number(l.split(" ").at(-1))>=8));}
 runs.push({mode,trace:result.trace,actualNativeParityMarkers:parity.length});
}
assert.deepEqual(runs[0].trace,runs[1].trace);assert.deepEqual(runs[0].trace,runs[2].trace);
console.log(JSON.stringify({ok:true,renderer,smokeOnly:smoke,traceStages:runs[0].trace.length,runs:runs.map(r=>({mode:r.mode,actualNativeParityMarkers:r.actualNativeParityMarkers}))}));
console.log("Retained owned logs: "+owned);
