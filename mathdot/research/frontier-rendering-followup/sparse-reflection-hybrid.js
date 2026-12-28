// Synthetic sparse reciprocal graph benchmark; not a directional optical simulation.
const now=()=>Date.now(),dot=(u,v)=>{let s=0;for(let i=0;i<u.length;i++)s+=u[i]*v[i];return s},norm=u=>Math.sqrt(dot(u,u));
let seed=53291;const rnd=()=>((seed=(Math.imul(seed,1664525)+1013904223)>>>0)/4294967296);
function graph(n,kind,closed){let a=Array.from({length:n},()=>new Map());function edge(i,j,w){if(i===j)return; a[i].set(j,(a[i].get(j)||0)+w);a[j].set(i,(a[j].get(i)||0)+w)}
for(let i=0;i<n;i++){edge(i,(i+1)%n,kind===2?.0005:kind===4&&i%16===15?.003:.6+.4*rnd());if(kind===3)edge(i,(i+Math.floor(Math.sqrt(n)))%n,.1+.9*rnd());if(kind===4&&i%16<14)edge(i,i+2,.3+.7*rnd());if(kind===5&&i>0)edge(i,Math.floor(i/2),.01+1.5*rnd());if(kind===0)edge(i,(i+2)%n,.2+.4*rnd());if(kind===1)for(let k=0;k<2;k++)edge(i,Math.floor(rnd()*n),.3+.4*rnd());if(kind===2&&i<n/2)edge(i,i+n/2,1+.1*rnd())}
let sums=a.map(m=>Array.from(m.values()).reduce((s,x)=>s+x,0)),scale=(closed?.8:.65)/Math.max(...sums);
let rows=a.map((m,i)=>{let idx=[i],v=[closed?1-sums[i]*scale:0];for(let[j,w]of m){idx.push(j);v.push(scale*w)}return [Int32Array.from(idx),Float64Array.from(v)]});
return {n,rows,closed,nnz:rows.reduce((s,r)=>s+r[0].length,0)}}
function mv(A,x,w,C){C.mv++;C.work+=2*A.nnz;for(let i=0;i<A.n;i++){let s=0,[idx,v]=A.rows[i];for(let j=0;j<idx.length;j++)s+=v[j]*x[idx[j]];w[i]=s}return w}
const stat=()=>({mv:0,work:0});
function avec(A,r,x,w,C){mv(A,x,w,C);for(let i=0;i<A.n;i++)w[i]=x[i]-r*w[i];C.work+=2*A.n;return w}
function rhs(A){let e=new Float64Array(A.n);let pole=A.closed?1/A.n:0;e.fill(-pole);e[0]+=1;return {e,pole}}
function pcg(A,q,e,pole,tol,start=null,limit=8*A.n,mg=null){let n=A.n,C=stat(),x=start?start.slice():new Float64Array(n),r=new Float64Array(n),z=new Float64Array(n),p=new Float64Array(n),w=new Float64Array(n);let floor=1-q,base=pole/floor;
function check(){avec(A,q,x,w,C);for(let i=0;i<n;i++)r[i]=e[i]-w[i];let lower=2*dot(e,x)-dot(x,w),err=dot(r,r)/floor;C.work+=7*n;return {lower,upper:lower+err,res:err,done:err<=tol*Math.max(base+lower,1e-15),x,C}}
function pre(){if(mg){z=mg(q,r,C);return}for(let i=0;i<n;i++)z[i]=r[i]/(1-q*A.rows[i][1][0]);C.work+=3*n}let res=check();if(res.done)return res;pre();p.set(z);let rz=dot(r,z);C.work+=2*n;
for(let it=1;it<=limit;it++){avec(A,q,p,w,C);let step=rz/dot(p,w);C.work+=2*n;if(!Number.isFinite(step)) break;
for(let i=0;i<n;i++){x[i]+=step*p[i];r[i]-=step*w[i]}C.work+=4*n;
let rr=dot(r,r);C.work+=2*n;if(rr/floor<=tol*Math.max(base+dot(e,x),1e-15)*1.1 || it%64===0){res=check();if(res.done)return res;
pre();p.set(z);rz=dot(r,z);C.work+=2*n;continue}
pre();let rz2=dot(r,z),b=rz2/rz;for(let i=0;i<n;i++)p[i]=z[i]+b*p[i];C.work+=4*n;rz=rz2}
return check()}
function quad(al,be,q,last=null){let m=al.length,d=1-q*(last===null?al[m-1]:last);for(let i=m-2;i>=0;i--)d=1-q*al[i]-q*q*be[i]*be[i]/d;return 1/d}
function radau(al,be){if(al.length===1)return 1;let d=al[0]-1;for(let i=1;i<al.length-1;i++)d=al[i]-1-be[i-1]**2/d;return 1+be[al.length-2]**2/d}
function prefix(A,qs,e,pole,max=128,tol=.01,scout=false,refined=false){let n=A.n,C=stat(),s=dot(e,e),p=Float64Array.from(e,x=>x/Math.sqrt(s)),prev=new Float64Array(n),w=new Float64Array(n),basis=[],al=[],be=[],out=qs.map(()=>null),first=qs.map(()=>0);C.work+=4*n;
for(let j=0;j<Math.min(max,n);j++){basis.push(p);mv(A,p,w,C);let alpha=dot(p,w);al.push(alpha);for(let i=0;i<n;i++)w[i]-=alpha*p[i]+(j?be[j-1]*prev[i]:0);C.work+=7*n;
for(let z of basis){let d=dot(z,w);for(let i=0;i<n;i++)w[i]-=d*z[i];C.work+=4*n}
let beta=norm(w);C.work+=2*n;
let last=radau(al,be);for(let k=0;k<qs.length;k++)if(!out[k]){let q=qs[k],base=pole/(1-q),l=base+s*quad(al,be,q),u=base+s*quad(al,be,q,last);C.work+=12*al.length;if(Number.isFinite(l)&&Number.isFinite(u)&&u>=l&&(u-l)<=tol*l){out[k]=l;first[k]=j+1}}
if(out.every(x=>x!==null)||beta<1e-13)break;if(refined&&j===15&&A.n>192&&out.filter(x=>x===null).length>8)break;be.push(beta);prev=p;p=Float64Array.from(w,x=>x/beta);C.work+=n}
if(scout)return {out,C,first,pre:al.length};
let fallback=0;for(let i=0;i<qs.length;i++)if(out[i]===null){let v=pcg(A,qs[i],e,pole,tol);C.mv+=v.C.mv;C.work+=v.C.work;out[i]=pole/(1-qs[i])+v.lower;fallback++}
return {out,C,first,fallback,pre:al.length}}
function table(A,qs,e,pole,tol=.01){let n=A.n,C=stat(),nodes=new Map(),out=[],anchorTol=tol*.05;let slope=dot(e,mv(A,e,new Float64Array(n),C)); C.work+=2*n;
function add(i){let q=qs[i],nearest=null,dist=Infinity;for(let[j,v]of nodes){let d=Math.abs(qs[j]-q);if(d<dist){nearest=v.x;dist=d}}let v=pcg(A,q,e,pole,anchorTol,nearest);C.mv+=v.C.mv;C.work+=v.C.work;nodes.set(i,v)}
function bracket(i,keys){if(nodes.has(i)){let v=nodes.get(i);return [v.lower,v.upper]}let j=keys.findIndex(k=>k>i),a=keys[j-1],b=keys[j],x=qs[i],qa=qs[a],qb=qs[b],va=nodes.get(a),vb=nodes.get(b),r=(x-qa)/(qb-qa);
let l=Math.max(0,s+x*slope),u=(1-r)*va.upper+r*vb.upper;
if(j>1){let c=keys[j-2],vc=nodes.get(c);l=Math.max(l,va.lower+(x-qa)*(va.lower-vc.upper)/(qa-qs[c]))}
if(j+1<keys.length){let c=keys[j+1],vc=nodes.get(c);l=Math.max(l,vb.lower-(qb-x)*(vc.upper-vb.lower)/(qs[c]-qb))}
return [l,u]}
let s=dot(e,e);nodes.set(0,{lower:s,upper:s,x:e.slice()});add(qs.length-1);
for(let k=0;k<qs.length;k++){let keys=[...nodes.keys()].sort((a,b)=>a-b),worst=-1,ratio=0;out=[];for(let i=0;i<qs.length;i++){let [l,u]=bracket(i,keys),base=pole/(1-qs[i]),r=(u-l)/Math.max(1e-15,base+l);out.push(base+l);C.work+=40; if(r>tol&&r>ratio&&!nodes.has(i)){ratio=r;worst=i}}
if(worst<0)break;add(worst)}return {out,C,anchors:nodes.size}}
function independent(A,qs,e,pole,tol,warm){let C=stat(),out=[],x=null,failed=0;for(let q of qs){let v=pcg(A,q,e,pole,tol,warm?x:null);C.mv+=v.C.mv;C.work+=v.C.work;out.push(pole/(1-q)+v.lower);x=v.x;failed+=Number(!v.done)}return {out,C,failed}}
function makeMG(A,heavy=false){let levels=[A],setup=0;for(let level=A;level.n>8;){let n=level.n,group=new Int32Array(n),counts=[];group.fill(-1);
if(heavy){for(let i=0;i<n;i++)if(group[i]<0){let best=-1,bw=0;let [idx,v]=level.rows[i];for(let j=0;j<idx.length;j++)if(idx[j]!==i&&group[idx[j]]<0&&v[j]>bw){best=idx[j];bw=v[j]}group[i]=counts.length;if(best>=0)group[best]=counts.length;counts.push(best>=0?2:1);setup+=idx.length;}}
else{for(let i=0;i<n;i++){group[i]=i>>1;counts[group[i]]=(counts[group[i]]||0)+1;}}
let m=counts.length;if(m>=n)break;let maps=Array.from({length:m},()=>new Map());let weights=Float64Array.from({length:n},(_,i)=>1/Math.sqrt(counts[group[i]]));
for(let i=0;i<n;i++){let [idx,v]=level.rows[i],a=group[i];for(let j=0;j<idx.length;j++){let b=group[idx[j]];maps[a].set(b,(maps[a].get(b)||0)+weights[i]*weights[idx[j]]*v[j]);setup+=5}}
let rows=maps.map((map,i)=>{let idx=[i],v=[map.get(i)||0];for(let[k,w]of map)if(k!==i){idx.push(k);v.push(w)}return [Int32Array.from(idx),Float64Array.from(v)]});level.weights=weights;level.group=group;level={n:m,rows,nnz:rows.reduce((a,r)=>a+r[0].length,0)};levels.push(level)}
let coarseQ=NaN,L=null;
function coarse(a,q,r,C){let n=a.n;if(q!==coarseQ){coarseQ=q;let H=Array.from({length:n},()=>new Float64Array(n));for(let i=0;i<n;i++){H[i][i]=1;let [idx,v]=a.rows[i];for(let j=0;j<idx.length;j++)H[i][idx[j]]-=q*v[j]}
L=Array.from({length:n},()=>new Float64Array(n));for(let i=0;i<n;i++)for(let j=0;j<=i;j++){let s=H[i][j];for(let k=0;k<j;k++)s-=L[i][k]*L[j][k];L[i][j]=i===j?Math.sqrt(s):s/L[j][j]}C.work+=n*n*n+2*a.nnz}
let x=r.slice();for(let i=0;i<n;i++){for(let j=0;j<i;j++)x[i]-=L[i][j]*x[j];x[i]/=L[i][i]}for(let i=n-1;i>=0;i--){for(let j=i+1;j<n;j++)x[i]-=L[j][i]*x[j];x[i]/=L[i][i]}C.work+=2*n*n;return x}
function cycle(k,q,r,C){let a=levels[k],n=a.n;if(k===levels.length-1)return coarse(a,q,r,C);let x=new Float64Array(n),w=new Float64Array(n),v=new Float64Array(levels[k+1].n);
for(let i=0;i<n;i++)x[i]=(2/3)*r[i]/(1-q*a.rows[i][1][0]);avec(a,q,x,w,C);for(let i=0;i<n;i++)v[a.group[i]]+=a.weights[i]*(r[i]-w[i]);let c=cycle(k+1,q,v,C);for(let i=0;i<n;i++)x[i]+=a.weights[i]*c[a.group[i]];avec(a,q,x,w,C);for(let i=0;i<n;i++)x[i]+=(2/3)*(r[i]-w[i])/(1-q*a.rows[i][1][0]);C.work+=17*n;return x}
return {apply:(q,r,C)=>cycle(0,q,r,C),setup,levels:levels.length}}
function mgsolve(A,qs,e,pole,tol,heavy=false){let mg=makeMG(A,heavy),C=stat(),out=[],x=null,failed=0;C.work+=mg.setup;for(let q of qs){let v=pcg(A,q,e,pole,tol,x,8*A.n,mg.apply);C.mv+=v.C.mv;C.work+=v.C.work;out.push(pole/(1-q)+v.lower);x=v.x;failed+=Number(!v.done)}return {out,C,failed,levels:mg.levels}}
function dense(A,q){let n=A.n,M=Array.from({length:n},()=>new Float64Array(n+1));for(let i=0;i<n;i++){M[i][i]=1;let [idx,v]=A.rows[i];for(let j=0;j<idx.length;j++)M[i][idx[j]]-=q*v[j];M[i][n]=i===0?1:0}
for(let k=0;k<n;k++){let p=k;for(let i=k+1;i<n;i++)if(Math.abs(M[i][k])>Math.abs(M[p][k]))p=i;[M[k],M[p]]=[M[p],M[k]];for(let i=k+1;i<n;i++){let f=M[i][k]/M[k][k];if(!f)continue;for(let j=k;j<=n;j++)M[i][j]-=f*M[k][j]}}
let x=new Float64Array(n);for(let i=n-1;i>=0;i--){let v=M[i][n];for(let j=i+1;j<n;j++)v-=M[i][j]*x[j];x[i]=v/M[i][i]}return x[0]}
function err(a,ref){let max=0,mean=0,bad=0;for(let i=0;i<a.length;i++){let r=Math.abs(a[i]-ref[i])/ref[i];max=Math.max(r,max);mean+=r;bad+=Number(r>.0100001)}return {max,mean:mean/a.length,bad}}

function hybrid(A,qs,e,pole,tol=.01,refined=false){let v=prefix(A,qs,e,pole,refined?(A.n<=192?32:40):16,tol,true,refined),C=v.C,miss=qs.map((q,i)=>v.out[i]===null?i:-1).filter(i=>i>=0);let mg=null,policy='prefix',failed=0;if(miss.length>0){if(A.closed&&miss.length>=4&&qs[miss.at(-1)]>=.99){mg=makeMG(A,true);C.work+=mg.setup;policy='MG'}else policy='warm';let x=null;for(let i of miss){let z=pcg(A,qs[i],e,pole,tol,x,8*A.n,mg?mg.apply:null);C.mv+=z.C.mv;C.work+=z.C.work;v.out[i]=pole/(1-qs[i])+z.lower;x=z.x;failed+=Number(!z.done)}}return {out:v.out,C,pre:v.pre,fallback:miss.length,policy,failed}}
function permute(A){let p=Int32Array.from({length:A.n},(_,i)=>i);for(let i=A.n-1;i>1;i--){let j=1+Math.floor(rnd()*i);[p[i],p[j]]=[p[j],p[i]]}let rows=Array(A.n);for(let i=0;i<A.n;i++){let [idx,v]=A.rows[i];rows[p[i]]=[Int32Array.from(idx,j=>p[j]),v]}return {n:A.n,nnz:A.nnz,closed:A.closed,rows}}

if(process.argv.includes("--small")){
let report=[];
for(let n of [768,2048])for(let kind of [0,1,4])for(let closed of [false,true])for(let count of [1,4]){
seed=(172491+117*n+911*kind)>>>0;let A=permute(graph(n,kind,closed)),{e,pole}=rhs(A),qs=count===1?[.9999]:[.3,.9,.97,.9999];
let t=now(),ref=independent(A,qs,e,pole,1e-11,true),rt=now()-t;
let row={n,kind,closed,count,nnz:A.nnz,ref:{...ref.C,ms:rt,failed:ref.failed}};for(let [name,fun] of [['prefix',()=>prefix(A,qs,e,pole)],['warm',()=>independent(A,qs,e,pole,.01,true)],['heavy',()=>mgsolve(A,qs,e,pole,.01,true)],['refined',()=>hybrid(A,qs,e,pole,.01,true)]]){let t=now(),v=fun();row[name]={...v.C,...err(v.out,ref.out),ms:now()-t,pre:v.pre,fallback:v.fallback,policy:v.policy,failed:v.failed}}
report.push(row)}
console.log(JSON.stringify({report},null,2));
}else{
let report=[],pairedDelta=0;
for(let n of [192,768,2048])for(let kind of [0,3,4,5]){
let refUnpermuted=null;
for(let perm of [false,true]){
seed=(920311+117*n+911*kind)>>>0;let A=graph(n,kind,true);if(perm)A=permute(A);let {e,pole}=rhs(A),qs=Array.from({length:33},(_,i)=>1-Math.pow(10,-4*i/32));let t=now(),ref=independent(A,qs,e,pole,1e-11,true),rt=now()-t;
if(perm){pairedDelta=Math.max(pairedDelta,err(ref.out,refUnpermuted).max)}else refUnpermuted=ref.out;
let direct=0;if(n===192){for(let i of [0,16,32])direct=Math.max(direct,Math.abs(dense(A,qs[i])-ref.out[i])/ref.out[i])}
let row={n,kind,perm,nnz:A.nnz,ref:{...ref.C,ms:rt,failed:ref.failed,direct}};for(let [name,fun] of [['prefix',()=>prefix(A,qs,e,pole)],['warm',()=>independent(A,qs,e,pole,.01,true)],['heavy',()=>mgsolve(A,qs,e,pole,.01,true)],['hybrid',()=>hybrid(A,qs,e,pole,.01,false)],['refined',()=>hybrid(A,qs,e,pole,.01,true)]]){let t=now(),v=fun();row[name]={...v.C,...err(v.out,ref.out),ms:now()-t,pre:v.pre,fallback:v.fallback,policy:v.policy,failed:v.failed}}
report.push(row);}}
console.log(JSON.stringify({pairedDelta,report},null,2));
}
