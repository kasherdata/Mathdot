// Original finite lifecycle model: stamps only completed immutable job snapshots.
// This is CPU scheduling semantics, not GPU synchronization or native asynchronous implementation.
class State {
 constructor(){this.epoch=0;this.rev=0;this.last=[0,0,0];this.gen=[0,0];this.stamp=[null,null];this.pending=[null,null];this.retired=[];}
 update(ids,rev=false){this.epoch++;if(rev)this.rev++;for(let i of ids)this.last[i]=this.epoch;}
 begin(d){if(this.pending[d])return null;let st=this.stamp[d],full=!st||st.rev!==this.rev||st.gen!==this.gen[d],changed=this.last.map(x=>full||x>st.epoch);let job={d,gen:this.gen[d],epoch:this.epoch,rev:this.rev,changed};this.pending[d]=job;return job;}
 complete(j,ok=true){let live=this.pending[j.d];if(live!==j)return false;this.pending[j.d]=null;if(j.gen!==this.gen[j.d]||!ok){this.stamp[j.d]=null;return false;}this.stamp[j.d]={epoch:j.epoch,rev:j.rev,gen:j.gen};return true;}
 replace(d){if(this.pending[d]){this.retired.push(this.pending[d]);this.pending[d]=null;}this.gen[d]++;this.stamp[d]=null;}
}
// Assertions use immutable source snapshots; actual shared buffer overwrite without order is forbidden.
let checks=0,bad=0;function ok(v){checks++;if(!v)bad++;}
let a=new State();a.update([0,1,2]);let j=a.begin(0);ok(j.changed.every(Boolean));ok(a.stamp[0]===null);ok(a.begin(0)===null);
a.update([1]);ok(a.complete(j));ok(a.stamp[0].epoch===1);let k=a.begin(0);ok(k.epoch===2&&k.changed[1]&&!k.changed[0]&&!k.changed[2]);ok(a.complete(k));
a.update([2]);let b=a.begin(0);a.replace(0);ok(a.retired.includes(b)&&!a.complete(b)&&a.stamp[0]===null);let c=a.begin(0);ok(c.changed.every(Boolean));ok(!a.complete(c,false));ok(a.stamp[0]===null);
let d=a.begin(0);ok(d.changed.every(Boolean));ok(a.complete(d));a.update([],true);let e=a.begin(0);ok(e.changed.every(Boolean));ok(a.complete(e));
a.update([1]);let f=a.begin(1);ok(f.changed.every(Boolean));ok(a.complete(f));let g=a.begin(0);ok(g.changed[1]&&!g.changed[0]);ok(a.complete(g));
// randomized schedule: blocking same destination, completed stamps only valid generation, immutable submitted epoch.
let seed=91923;const rnd=()=>{seed=(Math.imul(seed,1664525)+1013904223)>>>0;return seed/4294967296;};let R={begun:0,blocked:0,completed:0,failed:0,retired:0,staleIgnored:0};for(let i=0;i<2000;i++){let s=new State(),jobs=[];for(let t=0;t<20;t++){let d=rnd()<.5?0:1,k=Math.floor(rnd()*5);if(k===0)s.update([Math.floor(rnd()*3)],rnd()<.12);else if(k===1){let prev=s.stamp[d],j=s.begin(d);if(!j)R.blocked++;else{jobs.push(j);R.begun++;ok(s.stamp[d]===prev);}}else if(k===2){if(jobs.length){let j=jobs.splice(Math.floor(rnd()*jobs.length),1)[0],live=s.pending[j.d]===j,success=rnd()>.1,done=s.complete(j,success);if(done){R.completed++;ok(live&&success&&s.stamp[j.d].epoch===j.epoch&&s.stamp[j.d].gen===j.gen);}else{if(!live)R.staleIgnored++;else R.failed++;ok(!live||!success);}}}else if(k===3){if(s.pending[d])R.retired++;s.replace(d);ok(s.stamp[d]===null);}else{s.update([],true);}
for(let b=0;b<2;b++)if(s.stamp[b])ok(s.stamp[b].epoch<=s.epoch&&s.stamp[b].gen===s.gen[b]);}}
console.log(JSON.stringify({checks,bad,...R},null,2));