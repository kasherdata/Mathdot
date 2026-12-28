"use strict";
const fs=require("node:fs"),path=require("node:path"),os=require("node:os"),cp=require("node:child_process"),assert=require("node:assert/strict");
const engine=process.argv[2];if(!engine||!path.isAbsolute(engine))throw Error("Pass absolute local Mathdot editor executable");
const base=fs.mkdtempSync(path.join(os.tmpdir(),"mathdot-mcp-lock-")),project=path.join(base,"project");
fs.cpSync(path.join(__dirname,"fixture"),project,{recursive:true,filter:p=>!p.split(path.sep).includes(".godot")});
const godotFile=path.join(project,"project.godot");
const projectText=fs.readFileSync(godotFile,"utf8").replace(', "res://addons/mathdot_mcp_fixture/plugin.cfg"',"");
fs.writeFileSync(godotFile,projectText); // only the disposable copied project
const lock=path.join(project,".godot","mathdot_mcp_snapshot.lock");
fs.mkdirSync(lock,{recursive:true});
for(let k of ["config","data","cache"])fs.mkdirSync(path.join(base,k));
const env={...process.env,XDG_CONFIG_HOME:path.join(base,"config"),XDG_DATA_HOME:path.join(base,"data"),XDG_CACHE_HOME:path.join(base,"cache")};
if(process.platform==="win32"){env.APPDATA=env.XDG_CONFIG_HOME;env.LOCALAPPDATA=env.XDG_DATA_HOME;}
const child=cp.spawnSync(engine,["--headless","--editor","--path",project,"--quit-after","30"],{env,encoding:"utf8",timeout:90000,maxBuffer:4*1024*1024});
const log=(child.stdout||"")+(child.stderr||"");fs.writeFileSync(path.join(base,"editor.log"),log);
assert.equal(child.status,0);assert.ok(log.includes("Mathdot snapshot publisher lock unavailable"),"publisher observed existing lock");
assert.ok(fs.statSync(lock).isDirectory(),"lock from other publisher was not removed");
assert.ok(!fs.existsSync(path.join(project,".godot","mathdot_mcp_snapshot.json")),"no snapshot publication");
console.log("MCP_LOCK_CHECKS=4 PASS; logs="+base);
