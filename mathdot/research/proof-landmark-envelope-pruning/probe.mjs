// Exact integer directed four-neighbor grid, landmark envelope pruning.
const W=48,N=W*W,T=8,K=8,P=2*K,B=(W/T)**2,INF=0x3fffffff;
const tile=v=>Math.floor(v%W/T)+Math.floor(Math.floor(v/W)/T)*(W/T);
const man=(a,b)=>Math.abs(a%W-b%W)+Math.abs(Math.floor(a/W)-Math.floor(b/W));
const rng=seed=>()=>{seed^=seed<<13;seed^=seed>>>17;seed^=seed<<5;return(seed>>>0)/4294967296;};
const neighbors=v=>{let x=v%W,y=Math.floor(v/W),a=[];if(x>0)a.push(v-1);if(x<W-1)a.push(v+1);if(y>0)a.push(v-W);if(y<W-1)a.push(v+W);return a;};
const NB=Array.from({length:N},(_,v)=>neighbors(v));
class Heap{constructor(){this.a=[]}less(a,b){return a.f<b.f||(a.f===b.f&&(a.g>b.g||(a.g===b.g&&a.v<b.v)))}push(x){let h=this.a,k=h.length;h.push(x);while(k>0){let p=(k-1)>>1;if(!this.less(x,h[p]))break;h[k]=h[p];k=p;}h[k]=x;}pop(){let h=this.a,x=h[0],v=h.pop();if(h.length){let k=0;while(k*2+1<h.length){let c=k*2+1;if(c+1<h.length&&this.less(h[c+1],h[c]))c++;if(!this.less(h[c],v))break;h[k]=h[c];k=c;}h[k]=v;}return x;}}
function grid(f,r){let w=Int32Array.from({length:N},(_,i)=>{let x=i%W,y=i/W|0;
 if(f==='open')return 1;
 if(f==='random')return r()<.25?0:1;
 if(f==='rooms')return (x%12===0&&x>0&&y%12!==3&&y%12!==4)||(y%12===0&&y>0&&x%12!==7&&x%12!==8)?0:1;
 if(f==='serpentine')return x%6===3&&((x/6|0)%2?y< W-3:y>2)?0:1;
 if(f==='weighted')return x%12<3?9:1;
 return r()<.18?0:(r()<.2?9:1+Math.floor(r()*4));
 });let seen=new Uint8Array(N),big=[];for(let i=0;i<N;i++)if(w[i]&&!seen[i]){let q=[i];seen[i]=1;for(let k=0;k<q.length;k++)for(let v of NB[q[k]])if(w[v]&&!seen[v]){seen[v]=1;q.push(v)}if(q.length>big.length)big=q}let comp=new Uint8Array(N);for(let v of big)comp[v]=1;for(let i=0;i<N;i++)if(!comp[i])w[i]=0;return {w,verts:big,min:Math.min(...big.map(v=>w[v]))};}
function search(g,s,t,hfn,reverse=false,all=false){let d=new Int32Array(N);d.fill(INF);d[s]=0;let closed=new Uint8Array(N),heap=new Heap(),exp=0,relax=0,calls=0;const h=v=>{calls++;return hfn(v)};heap.push({v:s,g:0,f:h(s)});
while(heap.a.length){let n=heap.pop(),v=n.v;if(closed[v]||n.g!==d[v])continue;if(v===t&&!all)return {cost:n.g,exp,relax,calls};exp++;closed[v]=1;for(let u of NB[v])if(g.w[u]&&!closed[u]){relax++;let next=n.g+(reverse?g.w[v]:g.w[u]);if(next<d[u]){d[u]=next;heap.push({v:u,g:next,f:next+h(u)})}}}
return all?{d,exp,relax,calls}:{cost:INF,exp,relax,calls};}
function prepare(g){let potentials=[],landmarks=[],distMin=new Int32Array(N);distMin.fill(INF);let chosen=g.verts[0],setupExp=0,setupRelax=0;
for(let i=0;i<K;i++){let a=search(g,chosen,-1,()=>0,false,true),b=search(g,chosen,-1,()=>0,true,true);setupExp+=a.exp+b.exp;setupRelax+=a.relax+b.relax;landmarks.push(chosen);potentials.push(b.d,Int32Array.from(a.d,x=>-x));let far=-1,next=chosen;for(let v of g.verts){distMin[v]=Math.min(distMin[v],a.d[v]);if(distMin[v]>far){far=distMin[v];next=v}}chosen=next;}
let mn=new Int32Array(B*P);mn.fill(INF);let mx=new Int32Array(B*P);mx.fill(-INF);let dif=new Int32Array(B*P*P);dif.fill(-INF);
for(let v of g.verts){let b=tile(v);for(let i=0;i<P;i++){let a=potentials[i][v];mn[b*P+i]=Math.min(mn[b*P+i],a);mx[b*P+i]=Math.max(mx[b*P+i],a);for(let j=0;j<P;j++){let at=(b*P+i)*P+j;dif[at]=Math.max(dif[at],a-potentials[j][v]);}}}
return {potentials,mn,mx,dif,landmarks,setupExp,setupRelax,setupPair:g.verts.length*P*P};}
function baseMin(g,b,t){let bx=b%(W/T)*T,by=(b/(W/T)|0)*T,x=t%W,y=t/W|0;return g.min*(Math.max(bx-x,0,x-(bx+T-1))+Math.max(by-y,0,y-(by+T-1)));}
function query(g,pr,s,t,mode){let reads=0,build=0,setup=0,point_mismatch=0,certified_calls=0,visits=new Uint16Array(B),cache=Array(B),all=Array.from({length:P},(_,i)=>i),p=pr.potentials,goal=p.map(a=>a[t]);let active=all;
if(mode==='fixed4'){let ranks=Array.from({length:K},(_,i)=>({i,v:Math.max(p[2*i][s]-goal[2*i],p[2*i+1][s]-goal[2*i+1])})).sort((a,b)=>b.v-a.v||a.i-b.i);active=ranks.slice(0,4).flatMap(x=>[2*x.i,2*x.i+1]);setup=P;}
function prepareBlock(b,pair){let keep=[],base=baseMin(g,b,t),m=base,winner=-1;for(let i=0;i<P;i++){let low=pr.mn[b*P+i]-goal[i];if(low>m){m=low;winner=i;}build++;}
let candidates=[];for(let i=0;i<P;i++){build++;let upper=pr.mx[b*P+i]-goal[i];if(upper<m||upper<=base)continue;candidates.push(i);}
if(!pair)return candidates;
for(let i of candidates){let dominated=false;const test=j=>{if(i===j)return false;build++;let a=pr.dif[(b*P+i)*P+j],z=goal[i]-goal[j];return a<z||(a===z&&j<i);};
if(winner>=0&&winner!==i&&test(winner))dominated=true;
if(!dominated)for(let j of candidates){if(j===winner)continue;if(test(j)){dominated=true;break}}
if(!dominated)keep.push(i);}
return keep;}
let h=v=>{let z=g.min*man(v,t);if(mode==='manhattan')return z;let ids=active;if(mode==='interval8'||mode==='pair8'||mode==='pair24'){let b=tile(v);visits[b]++;let threshold=mode==='pair24'?24:8;if(visits[b]===threshold)cache[b]=prepareBlock(b,mode!=='interval8');ids=cache[b]??all;}for(let i of ids){reads++;z=Math.max(z,p[i][v]-goal[i]);}if(ids!==all&&mode!=='fixed4'){certified_calls++;let exact=g.min*man(v,t);for(let i of all)exact=Math.max(exact,p[i][v]-goal[i]);if(z!==exact)point_mismatch++;}return z;};
let result=search(g,s,t,h);return {...result,reads,build,setup,point_mismatch,certified_calls};}
function consistency(g,pr,t){let checked=0,wrong=0,naive_mism=0,naive_bad=0,p=pr.potentials,goal=p.map(a=>a[t]);let winners=Array(B).fill(-1);
for(let v of g.verts){let b=tile(v);if(winners[b]===-1){let best=-INF,id=-1;for(let i=0;i<P;i++){let x=p[i][v]-goal[i];if(x>best){best=x;id=i}}winners[b]=id;}}
const full=v=>Math.max(g.min*man(v,t),...p.map((a,i)=>a[v]-goal[i]));const naive=v=>Math.max(g.min*man(v,t),p[winners[tile(v)]][v]-goal[winners[tile(v)]]);
for(let v of g.verts){const h=full(v),n=naive(v);if(h!==n)naive_mism++;for(let u of NB[v])if(g.w[u]){checked++;if(h>g.w[u]+full(u))wrong++;if(n>g.w[u]+naive(u))naive_bad++;}}
return {checked,wrong,naive_mism,naive_bad};}
const results=[];
for(const seed of [0x51A7,0xA9324])for(const f of ['open','random','rooms','serpentine','weighted','mixed']){let r=rng(seed),g=grid(f,r),pr=prepare(g),st={seed,f,n:g.verts.length,setupExp:pr.setupExp,setupRelax:pr.setupRelax,setupPair:pr.setupPair,queries:0,consistency:consistency(g,pr,g.verts[g.verts.length-1]),modes:{}};
for(let mode of ['manhattan','full','fixed4','interval8','pair8','pair24'])st.modes[mode]={exp:0,relax:0,calls:0,reads:0,build:0,setup:0,wrong:0,fullExpansionMismatch:0,point_mismatch:0,certified_calls:0};
for(let i=0;i<64;i++){let s=g.verts[Math.floor(r()*g.verts.length)],t=g.verts[Math.floor(r()*g.verts.length)];if(s===t)continue;st.queries++;let oracle=search(g,s,t,()=>0),full=query(g,pr,s,t,'full');
for(let mode of Object.keys(st.modes)){let q=mode==='full'?full:query(g,pr,s,t,mode),a=st.modes[mode];for(let k of ['exp','relax','calls','reads','build','setup','point_mismatch','certified_calls'])a[k]+=q[k];if(q.cost!==oracle.cost)a.wrong++;if(['interval8','pair8','pair24'].includes(mode)&&(q.exp!==full.exp||q.relax!==full.relax||q.calls!==full.calls))a.fullExpansionMismatch++;}}
results.push(st);}
console.log(JSON.stringify({grid:W,tile:T,landmarks:K,results,negative:{oldGraphCosts:[1,100,1],newGraphCosts:[1,1,1],oldToGoalPotential:[101,1,0],newTrueCost:2,oldHeuristicStart:101,newEdgeCost:1,nextHeuristic:1,violatesConsistency:101>1+1,guard:'Refuse stale graph revision, never reuse after cost decrease or topology edit.'}},null,2));