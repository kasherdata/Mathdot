/* Independent owned-project publication protocol model, not a native editor or disk service.
 * Canonical strings stand in for immutable artifact byte identities. No cryptographic digest,
 * filesystem, arbitrary paths, shell, RPC, actual scene writes or game artifact execution.
 * The atomic persistence adapter below is a test double, not a filesystem durability claim.
 */
"use strict";
const PROJECT="owned_blank_publication_fixture";
const MAX_RECORDS=64;
function canon(v){
  if(v===null||typeof v==="boolean"||typeof v==="string")return JSON.stringify(v);
  if(typeof v==="number"&&Number.isSafeInteger(v))return JSON.stringify(v);
  if(Array.isArray(v))return "["+v.map(canon).join(",")+"]";
  if(typeof v==="object"&&v&&Object.getPrototypeOf(v)===Object.prototype)
    return "{"+Object.keys(v).sort().map(k=>JSON.stringify(k)+":"+canon(v[k])).join(",")+"}";
  throw new Error("noncanonical value");
}
const cp=v=>JSON.parse(canon(v));
const same=(a,b)=>canon(a)===canon(b);
const exactKeys=(a,ks)=>a&&typeof a==="object"&&!Array.isArray(a)&&Object.getPrototypeOf(a)===Object.prototype&&Object.keys(a).sort().join("|")===ks.slice().sort().join("|");
const safeId=s=>typeof s==="string"&&/^[a-zA-Z0-9_-]{1,32}$/.test(s);
const validRev=n=>Number.isSafeInteger(n)&&n>=0&&n<=MAX_RECORDS;
const terminal=new Set(["published","stage_failed","stale","cancelled"]);
function validRequest(q){
  return exactKeys(q,["id","baseRevision","proposal"])&&safeId(q.id)&&validRev(q.baseRevision)&&exactKeys(q.proposal,["label","primitiveCount"])&&safeId(q.proposal.label)&&Number.isSafeInteger(q.proposal.primitiveCount)&&q.proposal.primitiveCount>=1&&q.proposal.primitiveCount<=16;
}
function fixtureArtifact(base,proposal){
  return {format:1,fixture:PROJECT,baseRevision:base,label:proposal.label,primitiveCount:proposal.primitiveCount,verification:"synthetic-model-only"};
}
const initialArtifact={format:1,fixture:PROJECT,baseRevision:0,label:"empty",primitiveCount:0,verification:"synthetic-model-only"};
const INITIAL_KEY=canon(initialArtifact);
function initial(){
  return {format:1,project:PROJECT,active:{revision:0,artifactKey:INITIAL_KEY},artifacts:[{revision:0,key:INITIAL_KEY,artifact:initialArtifact}],records:[]};
}
const response=(status,extra={})=>({status,...extra});
function recordReceipt(rec,state,status,extra={}){
  const out={status,actor:rec.actor,id:rec.request.id,baseRevision:rec.request.baseRevision,observedActiveRevision:state.active.revision,...extra};
  rec.state=status;
  rec.receipt=out;
  return cp(out);
}
function publicStatus(rec){
  return terminal.has(rec.state)?cp(rec.receipt):response(rec.state,{actor:rec.actor,id:rec.request.id,baseRevision:rec.request.baseRevision});
}
function requireInvariant(condition,why){
  if(!condition)throw new Error("INVALID_SNAPSHOT:"+why);
}
function validateState(s){
  requireInvariant(exactKeys(s,["format","project","active","artifacts","records"])&&s.format===1&&s.project===PROJECT,"format");
  requireInvariant(exactKeys(s.active,["revision","artifactKey"])&&validRev(s.active.revision)&&typeof s.active.artifactKey==="string","active");
  requireInvariant(Array.isArray(s.records)&&s.records.length<=MAX_RECORDS&&Array.isArray(s.artifacts)&&s.artifacts.length===s.active.revision+1,"record/chain count");
  const known=new Set();
  const pubs=new Map();
  for(const r of s.records){
    requireInvariant(exactKeys(r,["actor","request","requestBytes","baseArtifactKey","state","candidate","evidence","receipt"])&&safeId(r.actor)&&validRequest(r.request)&&r.requestBytes===canon(r.request)&&typeof r.baseArtifactKey==="string","record");
    const id=r.actor+":"+r.request.id;
    requireInvariant(!known.has(id),"duplicate request");
    known.add(id);
    requireInvariant(["reserved","staged",...terminal].includes(r.state),"state");
    if(r.state==="reserved")requireInvariant(r.candidate===null&&r.evidence===null&&r.receipt===null,"reserved fields");
    if(r.state==="staged"||r.state==="published"){
      const expected=fixtureArtifact(r.request.baseRevision,r.request.proposal);
      requireInvariant(same(r.candidate,expected)&&same(r.evidence,{verifier:"model-only",baseRevision:r.request.baseRevision,artifactKey:canon(expected),result:"verified"}),"stage evidence");
    }
    if(r.state==="staged")requireInvariant(r.receipt===null,"staged receipt");
    if(terminal.has(r.state)){
      requireInvariant(r.receipt&&r.receipt.status===r.state&&r.receipt.actor===r.actor&&r.receipt.id===r.request.id&&r.receipt.baseRevision===r.request.baseRevision&&validRev(r.receipt.observedActiveRevision),"receipt");
      if(r.state==="published"){
        const rev=r.receipt.publishedRevision;
        requireInvariant(validRev(rev)&&rev===r.request.baseRevision+1&&!pubs.has(rev)&&r.receipt.observedActiveRevision===rev&&r.receipt.artifactKey===canon(r.candidate),"publish receipt");
        pubs.set(rev,r);
      }else{
        requireInvariant(r.candidate===null&&r.evidence===null,"terminal failure no staged artifact");
      }
    }
  }
  requireInvariant(pubs.size===s.active.revision,"publication count");
  for(let i=0;i<s.artifacts.length;i++){
    const a=s.artifacts[i];
    requireInvariant(exactKeys(a,["revision","key","artifact"])&&a.revision===i&&a.key===canon(a.artifact),"artifact identity");
    if(i===0)requireInvariant(a.key===INITIAL_KEY,"initial artifact");
    else{
      const t=pubs.get(i);
      requireInvariant(t&&a.key===t.receipt.artifactKey&&t.baseArtifactKey===s.artifacts[i-1].key,"publication chain");
    }
  }
  requireInvariant(s.active.artifactKey===s.artifacts[s.active.revision].key,"active artifact");
  return s;
}
class SimulatedCrash extends Error {constructor(where){super(where);this.where=where;}}
class AtomicMemoryStore {
  constructor(raw=canon(initial())){this.raw=raw;this.generation=0;this.fail=null;this.beforeCommit=null;}
  read(){return {raw:this.raw,generation:this.generation};}
  snapshot(){return this.raw;}
  // One modeled atomic compare/exchange. Failure after commit is ONLY lost ack.
  commit(expected,next){
    if(this.beforeCommit){const cb=this.beforeCommit;this.beforeCommit=null;cb();}
    if(this.generation!==expected)return false;
    if(this.fail==="before"){this.fail=null;throw new SimulatedCrash("before");}
    this.raw=next;this.generation+=1;
    if(this.fail==="after"){this.fail=null;throw new SimulatedCrash("after");}
    return true;
  }
}
class Publication {
  constructor(store,actor){
    if(!safeId(actor))throw new Error("trusted actor required");
    this.store=store;this.actor=actor;
    this.read();
  }
  read(){return validateState(JSON.parse(this.store.read().raw));}
  find(s,id){return s.records.find(r=>r.actor===this.actor&&r.request.id===id);}
  tx(change){
    const snap=this.store.read();const s=validateState(JSON.parse(snap.raw));
    const before=canon(s);const result=change(s);
    validateState(s);const after=canon(s);
    if(after!==before&&!this.store.commit(snap.generation,after))return response("storage_conflict");
    return cp(result);
  }
  begin(req){
    if(!validRequest(req))return response("invalid_request");
    const request=cp(req);
    return this.tx(s=>{
      const old=this.find(s,request.id);
      if(old)return old.requestBytes===canon(request)?publicStatus(old):response("request_id_conflict");
      if(s.records.length>=MAX_RECORDS)return response("capacity");
      const rec={actor:this.actor,request,requestBytes:canon(request),baseArtifactKey:s.active.artifactKey,state:"reserved",candidate:null,evidence:null,receipt:null};
      s.records.push(rec);
      if(request.baseRevision!==s.active.revision)return recordReceipt(rec,s,"stale");
      return publicStatus(rec);
    });
  }
  // Only the trusted local verifier would call this model method; no exposed RPC/path/string commands.
  stageVerified(id,artifact,evidence){
    if(!safeId(id))return response("invalid_request");
    return this.tx(s=>{
      const r=this.find(s,id);if(!r)return response("not_found");
      if(terminal.has(r.state))return publicStatus(r);
      const expected=fixtureArtifact(r.request.baseRevision,r.request.proposal);
      const expectedEvidence={verifier:"model-only",baseRevision:r.request.baseRevision,artifactKey:canon(expected),result:"verified"};
      let valid=false;
      try{valid=same(artifact,expected)&&same(evidence,expectedEvidence);}catch{}
      if(r.state==="staged")return valid&&same(r.candidate,artifact)&&same(r.evidence,evidence)?publicStatus(r):response("staged_payload_conflict");
      if(!valid)return recordReceipt(r,s,"stage_failed");
      r.candidate=cp(expected);r.evidence=cp(expectedEvidence);r.state="staged";
      return publicStatus(r);
    });
  }
  failStage(id){
    if(!safeId(id))return response("invalid_request");
    return this.tx(s=>{
      const r=this.find(s,id);if(!r)return response("not_found");
      if(terminal.has(r.state))return publicStatus(r);
      r.candidate=null;r.evidence=null;
      return recordReceipt(r,s,"stage_failed");
    });
  }
  cancel(id){
    if(!safeId(id))return response("invalid_request");
    return this.tx(s=>{
      const r=this.find(s,id);if(!r)return response("not_found");
      if(terminal.has(r.state))return publicStatus(r);
      r.candidate=null;r.evidence=null;
      return recordReceipt(r,s,"cancelled");
    });
  }
  publish(id){
    if(!safeId(id))return response("invalid_request");
    return this.tx(s=>{
      const r=this.find(s,id);if(!r)return response("not_found");
      if(terminal.has(r.state))return publicStatus(r);
      if(r.state!=="staged")return response("not_staged");
      if(r.request.baseRevision!==s.active.revision||r.baseArtifactKey!==s.active.artifactKey){
        r.candidate=null;r.evidence=null;
        return recordReceipt(r,s,"stale");
      }
      const rev=s.active.revision+1;const key=canon(r.candidate);
      s.artifacts.push({revision:rev,key,artifact:cp(r.candidate)});
      s.active={revision:rev,artifactKey:key};
      // Pointer + content + immutable terminal receipt in the SAME modeled CAS statement.
      return recordReceipt(r,s,"published",{publishedRevision:rev,artifactKey:key});
    });
  }
  status(id){const s=this.read(),r=this.find(s,id);return r?publicStatus(r):response("not_found");}
}
function modelStage(p,id){
  const r=p.find(p.read(),id);
  if(!r)return response("not_found");
  const artifact=fixtureArtifact(r.request.baseRevision,r.request.proposal);
  return p.stageVerified(id,artifact,{verifier:"model-only",baseRevision:r.request.baseRevision,artifactKey:canon(artifact),result:"verified"});
}
function request(id,baseRevision=0,label=id){return {id,baseRevision,proposal:{label,primitiveCount:3}};}
function runTests(){
  let pass=0;const failures=[];
  function test(name,fn){try{if(fn()!==true)throw Error("assertion false");pass++;}catch(e){failures.push(name+": "+String(e));}}
  const setup=()=>{const store=new AtomicMemoryStore();return {store,a:new Publication(store,"a"),b:new Publication(store,"b")};};
  test("initial playable immutable",()=>{const {a}=setup();return a.read().active.artifactKey===INITIAL_KEY;});
  test("strict request validation no durable mutation",()=>{const {a,store}=setup();const before=store.snapshot();return a.begin({...request("x"),path:"bad"}).status==="invalid_request"&&a.begin(request("bad/slash")).status==="invalid_request"&&store.snapshot()===before;});
  test("stage not yet active",()=>{const {a}=setup();return a.begin(request("x")).status==="reserved"&&modelStage(a,"x").status==="staged"&&a.read().active.revision===0&&a.read().artifacts.length===1;});
  test("publish reserved refuses without mutation",()=>{const {a,store}=setup();a.begin(request("x"));const before=store.snapshot();return a.publish("x").status==="not_staged"&&store.snapshot()===before;});
  test("commit pointer artifact receipt in one atomic write",()=>{const {a,store}=setup();a.begin(request("x"));modelStage(a,"x");const g=store.generation;const r=a.publish("x");const s=a.read();return r.status==="published"&&r.publishedRevision===1&&s.active.artifactKey===r.artifactKey&&same(s.records[0].receipt,r)&&s.artifacts.length===2&&store.generation===g+1;});
  test("duplicate identical begin while reserved no mutation",()=>{const {a,store}=setup();const r=a.begin(request("x"));const g=store.generation;return same(a.begin(request("x")),r)&&store.generation===g;});
  test("different request same actor id conflicting",()=>{const {a,store}=setup();a.begin(request("x"));const g=store.generation;return a.begin(request("x",0,"other")).status==="request_id_conflict"&&store.generation===g;});
  test("host-bound actor id namespace isolation",()=>{const {a,b}=setup();return a.begin(request("x")).status==="reserved"&&b.begin(request("x",0,"other")).status==="reserved"&&a.read().records.length===2;});
  test("exact staged retry no mutation",()=>{const {a,store}=setup();a.begin(request("x"));const r=modelStage(a,"x");const g=store.generation;return same(modelStage(a,"x"),r)&&store.generation===g;});
  test("different staged proposal rejected without replacing bytes",()=>{const {a,store}=setup();a.begin(request("x"));modelStage(a,"x");const g=store.generation;return a.stageVerified("x",{},{}).status==="staged_payload_conflict"&&store.generation===g;});
  test("terminal duplicate returns immutable publication receipt",()=>{const {a,store}=setup();a.begin(request("x"));modelStage(a,"x");const r=a.publish("x");const g=store.generation;return same(a.begin(request("x")),r)&&same(a.publish("x"),r)&&same(a.cancel("x"),r)&&same(modelStage(a,"x"),r)&&store.generation===g;});
  test("wrong verifier evidence discarded without publication",()=>{const {a}=setup();a.begin(request("x"));const f=a.stageVerified("x",fixtureArtifact(0,{label:"x",primitiveCount:3}),{});return f.status==="stage_failed"&&a.read().active.revision===0&&a.read().records[0].candidate===null&&same(a.publish("x"),f);});
  test("explicit stage failure terminal after verified stage",()=>{const {a}=setup();a.begin(request("x"));modelStage(a,"x");const r=a.failStage("x");return r.status==="stage_failed"&&same(a.status("x"),r)&&a.read().active.revision===0;});
  test("cancel before publish leaves active unchanged",()=>{const {a}=setup();a.begin(request("x"));modelStage(a,"x");const r=a.cancel("x");return r.status==="cancelled"&&same(a.publish("x"),r)&&a.read().active.revision===0;});
  test("parallel verified plans stale second publication",()=>{const {a,b}=setup();a.begin(request("x"));b.begin(request("y"));modelStage(a,"x");modelStage(b,"y");const first=a.publish("x");const second=b.publish("y");return first.status==="published"&&second.status==="stale"&&b.read().active.artifactKey===first.artifactKey&&b.read().records[1].candidate===null;});
  test("stale begin persists same refusal",()=>{const {a}=setup();a.begin(request("x"));modelStage(a,"x");a.publish("x");const r=a.begin(request("y"));return r.status==="stale"&&same(a.begin(request("y")),r)&&a.read().active.revision===1;});
  test("new base revision valid second publication",()=>{const {a}=setup();a.begin(request("x"));modelStage(a,"x");a.publish("x");a.begin(request("y",1));modelStage(a,"y");return a.publish("y").publishedRevision===2&&a.read().artifacts.length===3;});
  test("restart reads verified stage without publishing",()=>{const {a,store}=setup();a.begin(request("x"));modelStage(a,"x");const restart=new Publication(new AtomicMemoryStore(store.snapshot()),"a");return restart.status("x").status==="staged"&&restart.read().active.revision===0&&restart.publish("x").status==="published";});
  test("crash before commit leaves old pointer and stage retryable",()=>{const {a,store}=setup();a.begin(request("x"));modelStage(a,"x");store.fail="before";try{a.publish("x");return false;}catch(e){if(e.where!=="before")return false;}const restarted=new Publication(new AtomicMemoryStore(store.snapshot()),"a");return restarted.read().active.revision===0&&restarted.status("x").status==="staged"&&restarted.publish("x").publishedRevision===1;});
  test("lost acknowledgement after commit restart replays exact receipt",()=>{const {a,store}=setup();a.begin(request("x"));modelStage(a,"x");store.fail="after";try{a.publish("x");return false;}catch(e){if(e.where!=="after")return false;}const restarted=new Publication(new AtomicMemoryStore(store.snapshot()),"a");const before=restarted.read();const r=restarted.publish("x");return before.active.revision===1&&same(before.records[0].receipt,r)&&restarted.read().active.revision===1;});
  test("stage crash before and after acknowledged snapshot",()=>{const {a,store}=setup();a.begin(request("x"));store.fail="before";try{modelStage(a,"x");return false;}catch(e){if(e.where!=="before")return false;}if(a.status("x").status!=="reserved")return false;store.fail="after";try{modelStage(a,"x");return false;}catch(e){if(e.where!=="after")return false;}return new Publication(new AtomicMemoryStore(store.snapshot()),"a").status("x").status==="staged";});
  test("interleaved atomic CAS cannot overwrite actor B",()=>{const {a,b,store}=setup();a.begin(request("x"));b.begin(request("y"));modelStage(a,"x");modelStage(b,"y");store.beforeCommit=()=>b.publish("y");const r=a.publish("x");return r.status==="storage_conflict"&&a.publish("x").status==="stale"&&a.read().records.find(x=>x.actor==="b").state==="published";});
  test("truncated snapshot refuses restart",()=>{const store=new AtomicMemoryStore("{");try{new Publication(store,"a");return false;}catch{return true;}});
  test("pointer artifact inconsistency refuses restart",()=>{const bad=initial();bad.active.artifactKey="bad";try{new Publication(new AtomicMemoryStore(canon(bad)),"a");return false;}catch{return true;}});
  test("tampered terminal receipt inconsistency refuses restart",()=>{const {a}=setup();a.begin(request("x"));modelStage(a,"x");a.publish("x");const bad=a.read();bad.records[0].receipt.artifactKey="bad";try{new Publication(new AtomicMemoryStore(canon(bad)),"a");return false;}catch{return true;}});
  test("bounded capacity no unbounded receipt growth",()=>{const {a,store}=setup();for(let i=0;i<MAX_RECORDS;i++){a.begin(request("q"+i));a.cancel("q"+i);}const g=store.generation;return a.begin(request("extra")).status==="capacity"&&a.read().records.length===MAX_RECORDS&&store.generation===g;});
  let seed=0x8ca7,evaluated=0,badSchedules=0;
  const rand=n=>{seed=(Math.imul(seed,1664525)+1013904223)>>>0;return seed%n;};
  for(let k=0;k<500;k++){
    const store=new AtomicMemoryStore();
    let a=new Publication(store,"a"),b=new Publication(store,"b");
    const actions=[()=>a.begin(request("x")),()=>b.begin(request("y")),()=>modelStage(a,"x"),()=>modelStage(b,"y"),()=>a.publish("x"),()=>b.publish("y"),()=>a.cancel("x"),()=>b.failStage("y"),()=>{a=new Publication(store,"a");b=new Publication(store,"b");}];
    try{
      for(let i=0;i<24;i++)actions[rand(actions.length)]();
      const state=a.read();
      if(state.active.revision>1||state.artifacts.length!==state.active.revision+1||state.records.filter(r=>r.state==="published").length!==state.active.revision)badSchedules++;
    }catch{badSchedules++;}
    evaluated++;
  }
  test("500 interleaved duplicate/failure/reload schedules invariant",()=>badSchedules===0);
  return {status:failures.length?"FAIL":"PASS",passed:pass,failed:failures.length,failures,schedules:evaluated,badSchedules};
}
if(typeof console!=="undefined")console.log(JSON.stringify(runTests()));
