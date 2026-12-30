// Original research: finite dependency invalidation model, no native source.
const f=Math.fround, eq=(a,b)=>a.every((x,i)=>Object.is(x,b[i]));
const pop=x=>{x=x>>>0;x-=((x>>>1)&0x55555555);x=(x&0x33333333)+((x>>>2)&0x33333333);return (((x+(x>>>4))&0x0f0f0f0f)*0x01010101)>>>24;};
const bit=i=>(1<<(i&31))>>>0;
function generated(seed,kind,N,B=96){
 let s=seed;const rng=()=>((s=(Math.imul(s,1664525)+1013904223)>>>0)/4294967296);
 const G=Math.ceil(N/64),words=Math.ceil(B/32);
 const vertices=Array.from({length:N},(_,i)=>{
   const g=i>>>6,c=Math.floor(g*B/G),count=kind==='eight'?8:4;
   let ids=Array.from({length:count},(_,j)=>kind==='random'?Math.floor(rng()*B):(c+Math.floor(rng()*5)+j)%B);
   if(kind==='zero far')ids[count-1]=(c+Math.floor(B/2)+Math.floor(rng()*8))%B;
   const a=Array.from({length:count},(_,j)=>kind==='zero far'&&j===count-1?0:rng()),total=a.reduce((s,x)=>s+x,0);
   const w=a.map(x=>Math.floor(x/total*65535));w[0]+=65535-w.reduce((s,x)=>s+x,0);
   const p=Array.from({length:3},()=>f((rng()-.5)*.7)),n=Array.from({length:3},()=>f(rng()-.5));
   return {ids,w,p,n};
 });
 const masks=Array.from({length:G},()=>Array(words).fill(0)),inv=Array.from({length:B},()=>[]);
 for(let i=0;i<N;i++)for(let j of vertices[i].ids)masks[i>>>6][j>>>5]=(masks[i>>>6][j>>>5]|bit(j))>>>0;
 for(let i=0;i<G;i++)for(let j=0;j<B;j++)if((masks[i][j>>>5]>>>(j&31))&1)inv[j].push(i);
 return {N,B,G,words,vertices,masks,inv,rng};
}
function bone(j,t){
 let theta=.005*t+.0003*j,c=f(Math.cos(theta)),s=f(Math.sin(theta));
 return [c,-s,0,f(.001*t),s,c,0,f(.002*t+j*.0001),0,0,1,0];
}
function vertex(v,P,morph){
 // Model weighted 3x4 matrix first, then transform point and raw direction.
 const m=Array(12).fill(0);
 for(let j=0;j<v.ids.length;j++){const w=f(v.w[j]/65535),b=P[v.ids[j]];for(let k=0;k<12;k++)m[k]=f(m[k]+f(w*b[k]));}
 const p=v.p.map((x,i)=>f(x+(i===0?morph:0)));
 const out=[];for(let i=0;i<3;i++){let q=f(f(m[4*i]*p[0])+f(m[4*i+1]*p[1]));q=f(q+f(m[4*i+2]*p[2]));out.push(f(q+m[4*i+3]));}
 for(let i=0;i<3;i++){let q=f(f(m[4*i]*v.n[0])+f(m[4*i+1]*v.n[1]));out.push(f(q+f(m[4*i+2]*v.n[2])));}
 return out;
}
function select(M,last,epoch){
 let ids=[],cm=Array(M.words).fill(0);for(let i=0;i<M.B;i++)if(last[i]>epoch){ids.push(i);cm[i>>>5]=(cm[i>>>5]|bit(i))>>>0;}
 let mask=Array(M.G).fill(false),wordChecks=0;
 for(let i=0;i<M.G;i++)for(let w=0;w<M.words;w++){wordChecks++;if((M.masks[i][w]&cm[w])!==0){mask[i]=true;break;}}
 let inv=Array(M.G).fill(false),edgeChecks=0;for(const j of ids)for(const i of M.inv[j]){inv[i]=true;edgeChecks++;}
 return {mask,inv,wordChecks,edgeChecks,changed:ids.length};
}
function runs(mask,lambda){
 let active=mask.flatMap((v,i)=>v?[i]:[]),n=active.length;if(!n)return {groups:0,runs:0,proxy:0};
 let groups=n,runs=1;for(let i=1;i<n;i++){const gap=active[i]-active[i-1]-1;if(gap<=lambda)groups+=gap;else runs++;}
 let proxy=groups+lambda*runs;if(mask.length+lambda<proxy)return {groups:mask.length,runs:1,proxy:mask.length+lambda};
 return {groups,runs,proxy};
}
function exhaustiveRuns(mask,lambda){
 const a=mask.flatMap((v,i)=>v?[i]:[]);if(!a.length)return 0;
 let best=Infinity;
 for(let sep=0;sep<2**(a.length-1);sep++){let s=a[0],p=0;for(let i=1;i<a.length;i++)if((sep>>>(i-1))&1){p+=a[i-1]-s+1+lambda;s=a[i];}p+=a[a.length-1]-s+1+lambda;best=Math.min(best,p);}
 return best;
}
function run(seed,kind,pattern,N=2048,F=48,B=96,fullCheck=true){
 const M=generated(seed,kind,N,B),P=Array.from({length:B},(_,i)=>bone(i,0)),last=Array(B).fill(0),state=[{valid:false,epoch:-1,buf:null,morph:null,revision:null},{valid:false,epoch:-1,buf:null,morph:null,revision:null}];
 let cur=0,lastFrame=-100,revision=0,morph=0,priorEpoch=-1,oldWrong=0,checks=0,viol=0,maskViol=0,safeSkipped=0,total=0,fullFallback=0,exactFallback=0,invWork=0,maskWork=0,chosenWork=0,changedBones=0,updates=0,naiveUnsafeGroups=0,zeroUpdates=0,tail=0;
 let costs=Object.fromEntries([0,1,4,16].map(l=>[l,{groups:0,runs:0,proxy:0,baseline:0}])),rows=[];
 for(let frame=0;frame<F;frame++){
   if(frame%17===8||frame%17===9)continue; // no surface update
   let dirty=[];
   if(pattern==='all')dirty=Array.from({length:B},(_,i)=>i);
   else if(pattern==='moving region')dirty=Array.from({length:4},(_,i)=>(Math.floor(frame/4)*7+i)%B);
   else if(pattern==='finger')dirty=frame%6===4?[]:[B-3,B-2,B-1];
   else if(pattern==='sparse scattered')dirty=frame%7===3?[]:[frame%B,(frame*17+3)%B];
   else if(pattern==='unchanged')dirty=[];
   if(frame===14||frame===33)morph=f(morph+.0003);
   if(frame===25){revision++;state[0].valid=false;state[1].valid=false;} // reallocation/source invalid
   if(frame===31){state[cur^1].valid=false;} // destination invalidation
   if(frame===5&&pattern!=='all')dirty.push(0);
   for(const j of new Set(dirty)){let q=bone(j,frame);if(!eq(P[j],q)){P[j]=q;last[j]=frame;}}
   if(lastFrame>=0&&frame-lastFrame<=2)cur^=1;
   const D=state[cur],fallback=!D.valid||D.morph!==morph||D.revision!==revision;
   const sel=select(M,last,D.epoch),naive=select(M,last,priorEpoch);
   if(!eq(sel.mask,sel.inv))maskViol++;
   let mask=fallback?Array(M.G).fill(true):sel.inv;
   if(fallback)fullFallback++;
   let n=mask.filter(Boolean).length;total+=M.G;safeSkipped+=M.G-n;
   if(!n)zeroUpdates++;
   let workI=M.B+sel.edgeChecks,workM=M.B+sel.wordChecks;
   invWork+=workI;maskWork+=workM;chosenWork+=Math.min(workI,workM);changedBones+=sel.changed;updates++;
   if(!fallback)for(let i=0;i<M.G;i++)if(mask[i]&&!naive.inv[i])naiveUnsafeGroups++;
   if(fullCheck){
    if(!D.buf)D.buf=Array(N);
    const all=M.vertices.map(v=>vertex(v,P,morph));
    for(let i=0;i<N;i++)if(mask[i>>>6])D.buf[i]=all[i];
    for(let i=0;i<N;i++){checks+=6;if(!eq(D.buf[i],all[i]))viol++;}
    // independently simulate wrong skip from previous-frame epoch by comparing stale copy values before update is not possible here;
    // unsafeGroups already measures omitted dependencies, separate witness below tests missed visible motion.
   }
   for(const l of [0,1,4,16]){let r=runs(mask,l),c=costs[l];c.groups+=r.groups;c.runs+=r.runs;c.proxy+=r.proxy;c.baseline+=M.G+l;}
   rows.push({frame,cur,epoch:D.epoch,previous:priorEpoch,changed:sel.changed,groups:n,fallback});
   D.valid=true;D.epoch=frame;D.morph=morph;D.revision=revision;priorEpoch=frame;lastFrame=frame;
 }
 return {seed,kind,pattern,N,B,G:M.G,F,updates,total,safeSkipped,fullFallback,zeroUpdates,checks,viol,maskViol,naiveUnsafeGroups,invWork,maskWork,chosenWork,changedBones,bytes:{bitset:4*M.words*M.G,inverted:4*(B+1)+2*M.inv.reduce((s,v)=>s+v.length,0),boneRevision:8*B+16,dirtyGroupMask:Math.ceil(M.G/32)*4},costs,rows};
}
function witness(){
 let m0=[1,0,0,0,0,1,0,0,0,0,1,0],m1=m0.slice();m1[3]=.25;
 let v={ids:[0,0,0,0],w:[65535,0,0,0],p:[0,0,0],n:[0,1,0]};
 const dest0=vertex(v,[m0],0),dest1=vertex(v,[m1],0),f2=vertex(v,[m1],0);
 return {destination0FromFrame0:dest0,destination1FromFrame1:dest1,referenceFrame2:f2,naiveWrong:!eq(dest0,f2),correctDestinationEpoch:0,lastBoneChange:1,wrongPreviousFrameEpoch:1};
}
if(typeof module!=='undefined')module.exports={run,witness,runs,exhaustiveRuns};
