// CPU-only reference state machine; in-memory, no process, I/O or transport.
class Sessions {
  constructor(epoch, capacity=4, visualLimit=1) {
    this.epoch=epoch; this.next=1; this.capacity=capacity; this.visualLimit=visualLimit;
    this.revision=1; this.live=new Map(); this.tabs=new Map(); this.bindingGeneration=0;
  }
  start(owner, revision, fixture, visual=false) {
    if (!owner || !fixture || revision!==this.revision) return null;
    if(this.live.size>=this.capacity || (visual && [...this.live.values()].filter(s=>s.visual).length>=this.visualLimit)) return null;
    let id=this.epoch+":"+this.next++;
    this.live.set(id,{owner,revision,fixture,visual,state:"starting",handle:null,binding:null});
    return id;
  }
  // handle is an abstract editor-owned launch record, not a raw OS PID.
  launched(id,handle) {
    let s=this.live.get(id);
    if(!s || s.handle!==null || !["starting","stopping"].includes(s.state) || handle===null || [...this.live.values()].some(x=>x.handle===handle)) return false;
    s.handle=handle;
    if(s.state==="starting") s.state="running";
    return true;
  }
  attach(id,handle,tab) {
    let s=this.live.get(id);
    if(!s || s.state!=="running" || s.handle!==handle || s.binding || this.tabs.has(tab))return null;
    let key=++this.bindingGeneration;
    s.binding={tab,key}; this.tabs.set(tab,{id,key}); return key;
  }
  route(tab,key) { let t=this.tabs.get(tab); return t && t.key===key && this.live.has(t.id) ? t.id:null; }
  detach(tab,key) {
    const id=this.route(tab,key); if(!id)return false;
    let s=this.live.get(id); s.binding=null;this.tabs.delete(tab);return true;
  }
  stop(owner,id) {
    let s=this.live.get(id); if(!s||s.owner!==owner)return false;
    s.state="stopping";return true; // request only; do not mark exit.
  }
  // completion only from the owned launch record; launch failure only while handle absent.
  complete(id,handle) {
    let s=this.live.get(id);if(!s||s.handle!==handle)return false;
    if(s.binding)this.tabs.delete(s.binding.tab);
    this.live.delete(id);return true;
  }
  changeRevision() {this.revision++;}
}

let checks=0; const check=(x,m)=>{checks++;if(!x)throw Error(m)};
let s=new Sessions("editor",2,1);
let A=s.start("a",1,"fixture1",true), B=s.start("b",1,"fixture1");
check(!!A&&!!B&&A!==B,"identities");check(s.start("a",1,"fixture1")===null,"limit");
check(s.stop("b",A)===false,"owner");check(s.launched(A,"handleA"),"launch");check(s.launched(B,"handleB"),"launch B");
let ak=s.attach(A,"handleA",0), bk=s.attach(B,"handleB",1);check(ak&&bk,"attach");check(s.route(0,ak)===A,"route A");
check(s.stop("a",A),"stop A");check(s.live.size===2&&s.live.get(B).state==="running","capacity holds and other continues");
check(!s.complete(A,"handleB"),"wrong handle");check(s.detach(0,ak),"detach");check(s.live.size===2,"disconnect not exit");
check(!s.route(0,ak),"stale tab");check(s.complete(A,"handleA"),"exit A");check(s.live.get(B).state==="running","B survives");
s.changeRevision();check(s.start("b",1,"fixture1")===null,"stale revision");let C=s.start("c",2,"fixture2",true);check(!!C,"new revision");
check(s.live.get(B).revision===1,"running provenance frozen");check(s.launched(C,"handleC"),"C launch");let ck=s.attach(C,"handleC",0);
check(ck!==ak&&!s.route(0,ak)&&s.route(0,ck)===C,"tab reused");check(!s.complete(A,"handleA"),"stale exit");
check(!s.detach(0,ak),"stale detach");check(s.complete(C,"handleC"),"C crash frees slot");
let D=s.start("a",2,"fixture",true);check(s.stop("a",D),"cancel pending");check(s.launched(D,"handleD"),"late launch");check(s.live.get(D).state==="stopping","cancel remains");check(!s.attach(D,"handleD",2),"not attaching canceled");check(s.complete(D,"handleD"),"reap canceled");
let E=s.start("a",2,"fixture");check(s.complete(E,null),"spawn failure");check(!s.launched(E,"hE"),"late notification");check(s.stop("b",B),"stop B");check(s.complete(B,"handleB"),"B done");check(s.live.size===0&&s.tabs.size===0,"empty");
let q=new Sessions("q",4,1), rng=12345;const rand=n=>(((rng=(Math.imul(rng,1664525)+1013904223)>>>0)>>>8)%n);
let histories=[], seen=new Set();for(let i=0;i<50000;i++){
 const entries=[...q.live.entries()], pair=entries.length?entries[rand(entries.length)]:null; const op=rand(10);
 if(op===0||op===1){let id=q.start("agent"+rand(3),q.revision,"f"+rand(5),op===1);if(id){check(!seen.has(id),"never reuse");seen.add(id);histories.push(id);}}
 else if(op===2&&pair){q.launched(pair[0],"abstract:"+pair[0]);}
 else if(op===3&&pair){q.attach(pair[0],pair[1].handle,rand(5));}
 else if(op===4&&pair){q.stop(pair[1].owner,pair[0]);}
 else if(op===5&&pair){q.complete(pair[0],pair[1].handle);}
 else if(op===6&&pair&&pair[1].binding){let {tab,key}=pair[1].binding;q.detach(tab,key);}
 else if(op===7)q.changeRevision();
 else if(op===8&&pair){check(!q.stop("wrong-owner",pair[0]),"wrong owner unchanged");}
 else if(op===9&&histories.length){let old=histories[rand(histories.length)];if(!q.live.has(old))check(!q.complete(old,"abstract:"+old),"stale event no-op");}
 check(q.live.size<=4,"capacity");check([...q.live.values()].filter(x=>x.visual).length<=1,"visual cap");
 for(const [tab,t] of q.tabs){check(q.route(tab,t.key)===t.id,"valid route");check(q.live.get(t.id).binding.tab===tab,"backref");}
 for(const [id,x] of q.live){check(x.revision<=q.revision,"immutable older revision");if(x.binding)check(q.route(x.binding.tab,x.binding.key)===id,"reverse route");}
}
console.log(JSON.stringify({checks,steps:50000,sessionIds:seen.size}));
