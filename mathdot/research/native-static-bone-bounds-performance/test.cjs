"use strict";
const fs=require("node:fs"),os=require("node:os"),path=require("node:path"),cp=require("node:child_process"),crypto=require("node:crypto"),assert=require("node:assert/strict");
const argv=process.argv.slice(2), engine=argv.shift();
if(!engine||!path.isAbsolute(engine)||!fs.statSync(engine).isFile())throw Error("Trusted absolute uninstrumented engine required");
let options={blocks:5,warmup:24,samples:96,mobile:false,quick:false,legacy:null,workload:null,engineSha:null,editorSha:null};
for(let i=0;i<argv.length;i++){
 const x=argv[i];
 if(x==="--mobile")options.mobile=true;
 else if(x==="--quick")options.quick=true;
 else if(x==="--blocks")options.blocks=Number(argv[++i]);
 else if(x==="--warmup")options.warmup=Number(argv[++i]);
 else if(x==="--samples")options.samples=Number(argv[++i]);
 else if(x==="--legacy")options.legacy=argv[++i];
 else if(x==="--workload")options.workload=argv[++i];
 else if(x==="--expected-engine-sha")options.engineSha=argv[++i];
 else if(x==="--expected-editor-sha")options.editorSha=argv[++i];
 else throw Error("Unknown argument "+x);
}
const workloads=["shared_sparse","unique_sparse","shared_dense","steady_no_revision","unique_rebuild"];
assert.ok(options.workload===null||workloads.includes(options.workload));
if(options.quick){options.blocks=1;options.warmup=8;options.samples=12}
else assert.ok(Number.isInteger(options.blocks)&&options.blocks>=3&&options.blocks<=12&&Number.isInteger(options.warmup)&&options.warmup>=16&&options.warmup<=120&&Number.isInteger(options.samples)&&options.samples>=48&&options.samples<=300,"performance requires >=3 paired blocks and >=48 measured frames");
if(options.legacy)assert.ok(path.isAbsolute(options.legacy)&&fs.statSync(options.legacy).isFile());
const hash=p=>crypto.createHash("sha256").update(fs.readFileSync(p)).digest("hex");
function identity(p){const result={path:path.basename(p),sha:hash(p)};if(p.endsWith(".console.exe")){let companion=p.replace(/\.console\.exe$/,".exe");assert.ok(fs.statSync(companion).isFile());result.editorSha=hash(companion)}return result}
const candidateIdentity=identity(engine), legacyIdentity=options.legacy?identity(options.legacy):null;
if(!options.quick){assert.equal(candidateIdentity.sha,options.engineSha?.toLowerCase(),"supply expected exact uninstrumented engine SHA");if(candidateIdentity.editorSha)assert.equal(candidateIdentity.editorSha,options.editorSha?.toLowerCase(),"supply exact companion editor SHA")}
const renderer=options.mobile?"mobile":"forward_plus";
const owned=fs.mkdtempSync(path.join(os.tmpdir(),"mathdot-static-bounds-perf-"));
const arms=["default","off","on",...(options.legacy?["legacy"]:[])];
let seed=0x42a1d93e;function rand(){seed=(Math.imul(seed,1664525)+1013904223)>>>0;return seed/2**32}
function shuffle(a){a=a.slice();for(let j=a.length-1;j>0;j--){let i=Math.floor(rand()*(j+1));[a[j],a[i]]=[a[i],a[j]]}return a}
const median=a=>{let x=a.slice().sort((a,b)=>a-b);return x.length%2?x[x.length>>1]:(x[x.length/2-1]+x[x.length/2])/2};
const percentile=(a,p)=>{let x=a.slice().sort((a,b)=>a-b);return x[Math.floor(p*(x.length-1))]};
function metrics(data){
 const keys={writes_us:f=>f.writes_us,flush1_us:f=>f.flush1_us,flush2_us:f=>f.flush2_us,clean_us:f=>f.clean_us,dirty_pair_us:f=>f.flush1_us+f.flush2_us,driver_cpu_us:f=>f.writes_us+f.flush1_us+f.flush2_us+f.clean_us,cpu_work_with_rebuild_us:f=>f.writes_us+f.flush1_us+f.flush2_us+f.clean_us+f.rebuild_us,render_wait_us:f=>f.render_wait_us,draw_interval_us:f=>f.draw_interval_us,process_to_draw_us:f=>f.process_to_draw_us,engine_process_ms:f=>f.monitor.process_ms,allocator_bytes:f=>f.monitor.allocator_bytes,video_bytes:f=>f.monitor.video_bytes,buffer_bytes:f=>f.monitor.buffer_bytes,objects:f=>f.monitor.objects,primitives:f=>f.monitor.primitives,draw_calls:f=>f.monitor.draw_calls};
 let out={};for(const [k,fn] of Object.entries(keys)){let values=data.frames.map(fn);assert.ok(values.every(Number.isFinite),k);out[k]={median:median(values),p10:percentile(values,.1),p90:percentile(values,.9)}}
 const rb=data.frames.filter(f=>f.rebuild_us>0).map(f=>f.rebuild_us);
 out.rebuild_us=rb.length?{median:median(rb),p10:percentile(rb,.1),p90:percentile(rb,.9),n:rb.length}:null;
 return out;
}
const control=d=>({broad:d.broad_signature,probes:d.probe_signatures,total_writes:d.total_writes,surfaces_created:d.surfaces_created,rebuilds:d.surface_rebuilds,bones:d.total_bones,records:d.authored_surface_records,frames:d.frames.length});
const report={candidate:candidateIdentity,legacy:legacyIdentity,renderer,options:{...options,legacy:!!options.legacy},initialSeed:seed,quickOnly:options.quick,runs:[],pairs:[]};
let ordinal=0;const controls=new Map();
for(let block=0;block<options.blocks;block++){
 for(let workload of shuffle(options.workload?[options.workload]:workloads)){
  let blockRuns={};
  for(let arm of shuffle(arms)){
   const dir=path.join(owned,String(++ordinal).padStart(3,"0")+"-"+workload+"-"+arm),project=path.join(dir,"project"),roaming=path.join(dir,"appdata"),local=path.join(dir,"localappdata");
   for(let p of [dir,project,roaming,local])fs.mkdirSync(p);
   for(let f of ["perf.gd","perf.tscn"])fs.copyFileSync(path.join(__dirname,f),path.join(project,f),fs.constants.COPYFILE_EXCL);
   let cfg=fs.readFileSync(path.join(__dirname,"project.godot"),"utf8");
   if(arm==="off"||arm==="on")cfg+="\nmathdot/rd_static_bone_bounds="+(arm==="on"?"true":"false")+"\n";
   fs.writeFileSync(path.join(project,"project.godot"),cfg,{flag:"wx"});
   const run=cp.spawnSync(arm==="legacy"?options.legacy:engine,["--path",project,"--rendering-method",renderer,"--rendering-driver","vulkan","--audio-driver","Dummy","--",workload,String(options.warmup),String(options.samples)],{encoding:"utf8",windowsHide:true,timeout:240000,maxBuffer:16*1024*1024,env:{...process.env,APPDATA:roaming,LOCALAPPDATA:local,XDG_DATA_HOME:roaming,XDG_CONFIG_HOME:local,XDG_CACHE_HOME:local}});
   const log=(run.stdout||"")+"\n"+(run.stderr||"");
   fs.writeFileSync(path.join(dir,"native.log"),log,{flag:"wx"});
   assert.equal(run.status,0,arm+" "+workload+" exit; inspect "+dir);assert.ok(!run.error);
   assert.ok(!/(^|\n)\s*(ERROR|SCRIPT ERROR|WARNING):/m.test(log),"clean native diagnostics required "+dir);
   assert.ok(!log.includes("MATHDOT_STATIC_BONE_BOUNDS_PARITY"),"diagnostic timing forbidden "+dir);
   let marker=log.split(/\r?\n/).filter(l=>l.startsWith("MATHDOT_STATIC_BOUNDS_PERF="));assert.equal(marker.length,1);
   let data=JSON.parse(marker[0].slice("MATHDOT_STATIC_BOUNDS_PERF=".length));
   assert.equal(data.workload,workload);assert.equal(data.flag,arm==="on");assert.deepEqual(data.errors,[]);assert.equal(data.frames.length,options.samples);
   assert.ok(data.frames.some(f=>f.monitor.primitives>0&&f.monitor.draw_calls>0),"actual render control");
   const c=control(data);if(controls.has(workload))assert.deepEqual(c,controls.get(workload),"same native scene/cull signatures across blocks and arms");else controls.set(workload,c);
   fs.writeFileSync(path.join(dir,"samples.json"),JSON.stringify(data,null,2),{flag:"wx"});
   const result={block,arm,workload,ordinal,construction_us:data.construction_us,cache_payload_upper_bytes_float32:data.cache_payload_upper_bytes_float32,before:data.before,start_memory:data.start_memory,final_memory:data.final_memory,metrics:metrics(data)};
   report.runs.push(result);blockRuns[arm]=result;
   console.log(JSON.stringify({block,arm,workload,ordinal,flush2_us:result.metrics.flush2_us.median,dirty_pair_us:result.metrics.dirty_pair_us.median,draw_interval_us:result.metrics.draw_interval_us.median,allocator_bytes:result.metrics.allocator_bytes.median}));
  }
  const ratios={};for(let k of ["flush2_us","dirty_pair_us","driver_cpu_us","cpu_work_with_rebuild_us","draw_interval_us","process_to_draw_us"]){
   const value=arm=>blockRuns[arm].metrics[k].median;
   const ratio=(a,b)=>value(b)>0?value(a)/value(b):null;
   ratios[k]={on_over_off:ratio("on","off"),default_over_off:ratio("default","off"),...(options.legacy?{off_over_legacy:ratio("off","legacy"),on_over_legacy:ratio("on","legacy")}:{})};
  }
  report.pairs.push({block,workload,ratios,allocator_on_minus_off:blockRuns.on.metrics.allocator_bytes.median-blockRuns.off.metrics.allocator_bytes.median,construct_on_minus_off_us:blockRuns.on.construction_us-blockRuns.off.construction_us});
  fs.writeFileSync(path.join(owned,"report.json"),JSON.stringify(report,null,2));
 }
}
console.log("MATHDOT_STATIC_BOUNDS_PERF_RESULT="+JSON.stringify({ok:true,renderer,quickOnly:options.quick,blocks:options.blocks,runs:report.runs.length,pairs:report.pairs}));
console.log("Retained owned raw samples/report: "+owned);
