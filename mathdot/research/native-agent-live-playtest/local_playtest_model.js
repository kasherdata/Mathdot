// Synthetic deterministic orchestration model, not actual Godot execution.
const RULES=Object.freeze({A:Object.freeze({enemy_hp:18,attack:6,enemy_period:3,potion_heal:5}),B:Object.freeze({enemy_hp:18,attack:9,enemy_period:3,potion_heal:5})});
const ALLOWED=new Set(["LEFT","RIGHT","ATTACK","POTION","WAIT"]), MAX_TICKS=64, CHECKPOINT=4;
const clone=x=>JSON.parse(JSON.stringify(x));
const keys=x=>Array.isArray(x)?x.map(keys):(x!==null&&typeof x==="object"?Object.fromEntries(Object.keys(x).sort().map(k=>[k,keys(x[k])])):x);
const canon=x=>JSON.stringify(keys(x));
function digest(x){let h=0xcbf29ce484222325n;for(let c of canon(x)){h^=BigInt(c.codePointAt(0));h=BigInt.asUintN(64,h*0x100000001b3n)}return h.toString(16).padStart(16,"0")}
const equal=(a,b)=>canon(a)===canon(b);
function check(x,msg){if(!x)throw Error(msg)}
function validId(id){return typeof id==="string"&&/^[a-zA-Z0-9_-]{1,32}$/.test(id)}
function validatePlan(plan){check(Array.isArray(plan)&&plan.length>0&&plan.length<=MAX_TICKS,"PLAN_LENGTH");let last=-1;for(let a of plan){check(a&&typeof a==="object"&&Object.keys(a).sort().join(",")==="action,tick","PLAN_SCHEMA");check(Number.isInteger(a.tick)&&a.tick===last+1&&a.tick<MAX_TICKS,"PLAN_TICK");check(ALLOWED.has(a.action),"PLAN_ACTION");last=a.tick}return clone(plan)}
function initial(rev,seed){check(Object.hasOwn(RULES,rev),"REVISION");check(Number.isInteger(seed)&&seed>=1&&seed<=0xffffffff,"SEED");return {tick:0,x:0,hp:12,max_hp:12,potions:2,enemy_hp:RULES[rev].enemy_hp,rng:seed,killed:false,kill_tick:-1,damage_taken:0}}
function rng(s){s.rng=(Math.imul(s.rng,1664525)+1013904223)>>>0;return s.rng}
function step(old,action,rev){check(ALLOWED.has(action),"PLAN_ACTION");check(old.tick<MAX_TICKS,"BOUND");let s=clone(old),r=RULES[rev];
if(s.hp>0){switch(action){case "LEFT":s.x=Math.max(-2,s.x-1);break;case "RIGHT":s.x=Math.min(2,s.x+1);break;
case "ATTACK":if(s.x===1&&s.enemy_hp>0){s.enemy_hp=Math.max(0,s.enemy_hp-r.attack);if(s.enemy_hp===0){s.killed=true;s.kill_tick=s.tick+1}}break;
case "POTION":if(s.potions>0&&s.hp<s.max_hp){s.potions--;s.hp=Math.min(s.max_hp,s.hp+r.potion_heal)}break;
case "WAIT":break}
if(!s.killed&&s.x===1&&(s.tick+1)%r.enemy_period===0){let d=1+(rng(s)%3);s.damage_taken+=Math.min(d,s.hp);s.hp=Math.max(0,s.hp-d)}}
s.tick++;return s}
function replay(rev,seed,plan,end=plan.length){let s=initial(rev,seed),trace=[digest(s)];for(let i=0;i<end;i++){s=step(s,plan[i].action,rev);trace.push(digest(s))}return {state:s,trace}}
class Run{
 constructor(id,profile,rev,seed,plan){check(validId(id)&&validId(profile),"ID");this.id=id;this.profile=profile;this.rev=rev;this.seed=seed;this.plan=validatePlan(plan);this.state=initial(rev,seed);this.rules=digest(RULES[rev]);this.trace=[digest(this.state)]}
 next(rev){check(rev===this.rev&&digest(RULES[rev])===this.rules,"REVISION_CHANGED");if(this.state.tick===this.plan.length)return false;this.state=step(this.state,this.plan[this.state.tick].action,rev);this.trace.push(digest(this.state));return true}
 checkpoint(){return clone({version:1,id:this.id,profile:this.profile,rev:this.rev,rules:this.rules,seed:this.seed,plan:this.plan,tick:this.state.tick,state:this.state,trace:this.trace,hash:digest(this.state)})}
 static restore(cp,expected){check(cp&&cp.version===1,"CHECKPOINT_VERSION");check(cp.id===expected.id&&cp.profile===expected.profile,"PROFILE_MISMATCH");check(Object.hasOwn(RULES,expected.rev)&&cp.rev===expected.rev&&cp.rules===digest(RULES[expected.rev]),"REVISION_CHANGED");check(cp.seed===expected.seed,"SEED_MISMATCH");check(equal(validatePlan(cp.plan),validatePlan(expected.plan)),"PLAN_MISMATCH");check(Number.isInteger(cp.tick)&&cp.tick>=0&&cp.tick<=cp.plan.length,"CHECKPOINT_TICK");let proven=replay(cp.rev,cp.seed,cp.plan,cp.tick);check(equal(proven.state,cp.state)&&equal(proven.trace,cp.trace)&&digest(cp.state)===cp.hash,"CHECKPOINT_DIVERGED");let run=new Run(cp.id,cp.profile,cp.rev,cp.seed,cp.plan);run.state=proven.state;run.trace=proven.trace;return run}
}
class LocalTestHost{
 constructor(){this.runs=new Map();this.profiles=new Map();this.checkpoints=new Map()}
 add(run){check(!this.runs.has(run.id)&&!this.profiles.has(run.profile),"SESSION_CONFLICT");this.runs.set(run.id,run);this.profiles.set(run.profile,run.id);this.checkpoints.set(run.profile,run.checkpoint())}
 advance(id,rev){let r=this.runs.get(id);check(r,"UNKNOWN_SESSION");let ok=r.next(rev);if(ok&&(r.state.tick%CHECKPOINT===0||r.state.tick===r.plan.length))this.checkpoints.set(r.profile,r.checkpoint());return ok}
 simulatedCrash(id){let r=this.runs.get(id);check(r,"UNKNOWN_SESSION");this.runs.delete(id);return clone(this.checkpoints.get(r.profile))}
 resume(id,profile,rev,seed,plan,cp){check(!this.runs.has(id)&&this.profiles.get(profile)===id&&equal(cp,this.checkpoints.get(profile)),"STALE_OR_FOREIGN_CHECKPOINT");let r=Run.restore(cp,{id,profile,rev,seed,plan});this.runs.set(id,r);return r}
}
const plan=actions=>actions.map((action,tick)=>({action,tick}));
const attack=plan(["RIGHT","ATTACK","WAIT","ATTACK","POTION","WAIT","ATTACK","WAIT","POTION","LEFT","WAIT","WAIT"]);
const evade=plan(["LEFT","WAIT","RIGHT","WAIT","WAIT","RIGHT","ATTACK","POTION","ATTACK","ATTACK","WAIT","LEFT"]);
const checks=[];function test(name,fn){try{fn();checks.push({name,pass:true})}catch(e){checks.push({name,pass:false,error:String(e)})}}
function rejects(fn,code){let found=false;try{fn()}catch(e){found=e.message===code}check(found,"EXPECTED_"+code)}
let h,ra,rb,aExpected=replay("A",77,attack),bExpected=replay("A",91,evade);
test("two independent profiles; schedule interleaved to six ticks",()=>{h=new LocalTestHost();ra=new Run("a","save_a","A",77,attack);rb=new Run("b","save_b","A",91,evade);h.add(ra);h.add(rb);for(let i=0;i<6;i++){h.advance("a","A");h.advance("b","A")}check(ra.state.tick===6&&rb.state.tick===6,"TICKS");check(equal(ra.state,replay("A",77,attack,6).state)&&equal(rb.state,replay("A",91,evade,6).state),"SEPARATE")});
test("duplicate save profile rejected",()=>rejects(()=>h.add(new Run("other","save_a","A",1,attack)),"SESSION_CONFLICT"));
test("crash rollback; checkpoint4 plus deterministic replay",()=>{let cp=h.simulatedCrash("a");check(cp.tick===4,"CHECKPOINT");rejects(()=>h.add(new Run("intruder","save_a","A",1,attack)),"SESSION_CONFLICT");rejects(()=>h.resume("a","save_a","A",77,attack,{...cp,tick:0}),"STALE_OR_FOREIGN_CHECKPOINT");ra=h.resume("a","save_a","A",77,attack,cp);while(h.advance("a","A")){}check(equal(ra.state,aExpected.state)&&equal(ra.trace,aExpected.trace),"RECOVERY");check(rb.state.tick===6,"ISOLATION");while(h.advance("b","A")){}check(equal(rb.state,bExpected.state)&&equal(rb.trace,bExpected.trace),"OTHER")});
test("safe replay rejects changed revision before mutation",()=>{let old=ra.checkpoint();rejects(()=>h.advance("a","B"),"REVISION_CHANGED");check(equal(old,ra.checkpoint()),"MUTATED")});
test("tampered checkpoint state, trace, profile, seed, plan refused",()=>{let cp=ra.checkpoint(),exp={id:"a",profile:"save_a",rev:"A",seed:77,plan:attack};let bad=clone(cp);bad.state.hp++;bad.hash=digest(bad.state);rejects(()=>Run.restore(bad,exp),"CHECKPOINT_DIVERGED");bad=clone(cp);bad.trace[1]="0";rejects(()=>Run.restore(bad,exp),"CHECKPOINT_DIVERGED");rejects(()=>Run.restore(cp,{...exp,profile:"save_b"}),"PROFILE_MISMATCH");rejects(()=>Run.restore(cp,{...exp,seed:78}),"SEED_MISMATCH");rejects(()=>Run.restore(cp,{...exp,rev:"B"}),"REVISION_CHANGED");rejects(()=>Run.restore(cp,{...exp,plan:evade}),"PLAN_MISMATCH")});
test("edit-then-restart separate profile B, replay reproducible",()=>{let r=new Run("a2","save_a2","B",77,attack);h.add(r);while(h.advance("a2","B")){}let direct=replay("B",77,attack);check(equal(r.trace,direct.trace)&&equal(r.state,direct.state),"REPLAY");check(!equal(r.trace,ra.trace),"REVISION_NOT_DIFFERENT");check(ra.state.killed&&r.state.killed,"QUEST");check(ra.state.kill_tick===7&&r.state.kill_tick===4,"BALANCE_CHANGE");check(r.state.hp>0&&ra.state.hp>0,"SURVIVE");check(equal(rb.state,bExpected.state),"ISOLATION")});
test("schema rejects unknown action, gaps, extra keys, length",()=>{rejects(()=>validatePlan([{tick:0,action:"EXEC"}]),"PLAN_ACTION");rejects(()=>validatePlan([{tick:1,action:"WAIT"}]),"PLAN_TICK");rejects(()=>validatePlan([{tick:0,action:"WAIT",file:"x"}]),"PLAN_SCHEMA");rejects(()=>validatePlan(Array.from({length:65},(_,tick)=>({tick,action:"WAIT"}))),"PLAN_LENGTH")});
test("schedule order invariant across 100 seeds",()=>{for(let seed=1;seed<=100;seed++){let host=new LocalTestHost(),a=new Run("x","px","A",seed,attack),b=new Run("y","py","A",seed+1,evade);host.add(a);host.add(b);let order=seed%2;for(let i=0;i<12;i++){host.advance(order?"x":"y","A");host.advance(order?"y":"x","A")}check(equal(a.trace,replay("A",seed,attack).trace)&&equal(b.trace,replay("A",seed+1,evade).trace),"ORDER")}})
const summary={checks,passed:checks.filter(x=>x.pass).length,total:checks.length,modelOnly:true,replayA:aExpected.state,replayB:replay("B",77,attack).state};console.log(JSON.stringify(summary,null,2));if(summary.passed!==summary.total)process.exitCode=1;
