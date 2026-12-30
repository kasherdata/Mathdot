
// Exact coherent projected strip profile: transparent layers and color. All F64.
const randMaker=s=>()=>((s=Math.imul(s,1664525)+1013904223|0)>>>0)/4294967296;
const zero=()=>[0,0,0,0],add=(a,b)=>a.map((x,i)=>x+b[i]),scale=(a,s)=>a.map(x=>x*s),diff=(a,b)=>a.map((x,i)=>x-b[i]);
function cluster(seed,n,mode){
 const r=randMaker(seed);let rows=[];
 for(let i=0;i<n;i++){let x=(r()-.5)*25,z=(r()-.5)*7;if(mode==='paired'&&i%2===1){x=rows[i-1].x+.04*(r()-.5);z=rows[i-1].z+.04*(r()-.5);}
  const rad=.025+r()*.095,alpha=.35+.64*r(),color=[.1+.48*r(),.045+.24*r(),.02+.13*r()];
  rows.push({x,z,rad,alpha,color,id:i,len:32+16*r(),y:(r()-.5)*3});}
 return rows;
}
function project(src,theta){const c=Math.cos(theta),s=Math.sin(theta);return src.map(p=>({...p,x:p.x*c+p.z*s,z:-p.x*s+p.z*c})).sort((a,b)=>a.z-b.z||a.id-b.id);}
function mkProfile(rows){
 let coords=[-64,64,...rows.flatMap(p=>[p.x-p.rad,p.x+p.rad])].sort((a,b)=>a-b);coords=coords.filter((x,i)=>!i||x!==coords[i-1]);
 const find=x=>{let a=0,b=coords.length;while(a+1<b){let m=(a+b)>>1;if(coords[m]<=x)a=m;else b=m;}return a;};
 let count=0;
 function build(l,r){count++;const lo=coords[l],hi=coords[r];let n={l,r,m0:[hi-lo,0,0,0],m1:[(hi-lo)*(hi+lo)/2,0,0,0],s:1,k:[0,0,0]};if(r-l>1){let m=(l+r)>>1;n.a=build(l,m);n.b=build(m,r);}return n;}
 // A sufficient statistic for each linear moment; lazy range compositing transforms T and C.
 function applyMoment(v,s,k){return [v[0]*s,v[1]+v[0]*k[0],v[2]+v[0]*k[1],v[3]+v[0]*k[2]]}
 function apply(n,s,k){count++;return {...n,m0:applyMoment(n.m0,s,k),m1:applyMoment(n.m1,s,k),s:n.s*s,k:add(n.k,scale(k,n.s))}}
 function update(n,l,r,s,k){
  if(n.r<=l||n.l>=r)return n;if(n.l>=l&&n.r<=r)return apply(n,s,k);
  let a=n.a,b=n.b;if(n.s!==1||n.k.some(x=>x!==0)){a=apply(a,n.s,n.k);b=apply(b,n.s,n.k);}
  a=update(a,l,r,s,k);b=update(b,l,r,s,k);count++;return {...n,a,b,m0:add(a.m0,b.m0),m1:add(a.m1,b.m1),s:1,k:[0,0,0]}
 }
 let root=build(0,coords.length-1),roots=[root],depths=[];
 for(const p of rows){root=update(root,find(p.x-p.rad),find(p.x+p.rad),1-p.alpha,scale(p.color,p.alpha));roots.push(root);depths.push(p.z);}
 function depth(z){let a=0,b=depths.length;while(a<b){let m=(a+b)>>1;if(depths[m]<z)a=m+1;else b=m;}return a}
 let nodes=0;
 function query(n,L,R,s=1,k=[0,0,0]){
  nodes++;let x=coords[n.l],y=coords[n.r];if(y<=L||x>=R)return [zero(),zero()];
  if(x>=L&&y<=R)return [applyMoment(n.m0,s,k),applyMoment(n.m1,s,k)];
  if(n.r-n.l===1){let lo=Math.max(x,L),hi=Math.min(y,R),m0=applyMoment(n.m0,s,k),v=scale(m0,1/(y-x));return [scale(v,hi-lo),scale(v,(hi-lo)*(hi+lo)/2)];}
  let ns=n.s*s,nk=add(n.k,scale(k,n.s)),a=query(n.a,L,R,ns,nk),b=query(n.b,L,R,ns,nk);return [add(a[0],b[0]),add(a[1],b[1])];
 }
 function integral(n,x,a,b){
  if(a<b)[a,b]=[b,a];let L=x-a-b,R=x+a+b;if(L<=coords[0]||R>=coords.at(-1))throw Error("outside authored chart");
  if(b<1e-12){if(a<1e-12)throw Error("point query not implemented");return scale(query(n,x-a,x+a)[0],1/(2*a));}
  let A=query(n,L,x-a+b),B=query(n,x-a+b,x+a-b),C=query(n,x+a-b,R);
  return add(add(scale(diff(A[1],scale(A[0],L)),1/(4*a*b)),scale(B[0],1/(2*a))),scale(diff(scale(C[0],R),C[1]),1/(4*a*b)));
 }
 function evaluate(x,a,b,z){return integral(roots[depth(z)],x,a,b);}
 return {evaluate,count,coords:coords.length,roots:roots.length,get nodes(){return nodes;}};
}
// Strong direct exact comparator: per-query event trace and exact triangle/trapezoid CDF, independent of tree moments.
function cdf(x,a,b){x+=a+b;if(a<b)[a,b]=[b,a];if(b<1e-12)return Math.max(0,Math.min(1,(x-b)/(2*a)));
 const k=t=>Math.max(t,0)**2;return Math.max(0,Math.min(1,(k(x)-k(x-2*a)-k(x-2*b)+k(x-2*a-2*b))/(8*a*b)));}
function weight(lo,hi,x,a,b){return cdf(hi-x,a,b)-cdf(lo-x,a,b)}
function exact(rows,x,a,b,z){
 let L=x-a-b,R=x+a+b,active=rows.filter(p=>p.z<z&&p.x+p.rad>L&&p.x-p.rad<R);
 let E=[L,R,...active.flatMap(p=>[Math.max(L,p.x-p.rad),Math.min(R,p.x+p.rad)])].sort((a,b)=>a-b);
 let out=zero(),ops=0;
 for(let i=1;i<E.length;i++){let lo=E[i-1],hi=E[i];if(hi<=lo)continue;let q=(lo+hi)/2,T=1,C=[0,0,0];
  for(let p of active){ops++;if(Math.abs(q-p.x)<p.rad){C=add(C,scale(p.color,T*p.alpha));T*=1-p.alpha}}
  out=add(out,scale([T,...C],weight(lo,hi,x,a,b)));
 }return {out,ops,active:active.length};
}
function avgOpacity(rows,x,a,b,z,beer=false){
 let T=1,C=[0,0,0];for(const p of rows){if(p.z>=z)continue;let cov=weight(p.x-p.rad,p.x+p.rad,x,a,b),alpha=p.alpha*cov;if(beer)alpha=1-Math.exp(-cov*(-Math.log(1-p.alpha)));C=add(C,scale(p.color,T*alpha));T*=1-alpha}return [T,...C];
}
function spp(rows,x,a,b,z,N,phase=0){
 let out=zero(),L=x-a-b,R=x+a+b,active=rows.filter(p=>p.z<z&&p.x+p.rad>L&&p.x-p.rad<R);
 for(let i=0;i<N;i++)for(let j=0;j<N;j++){let s=x+a*(2*(i+.5+phase)/N-1)+b*(2*(j+.5+phase)/N-1),T=1,C=[0,0,0];for(let p of active)if(Math.abs(s-p.x)<p.rad){C=add(C,scale(p.color,T*p.alpha));T*=1-p.alpha}
 out=add(out,[T,...C]);}return scale(out,1/(N*N));
}
function error(a,b){return Math.max(...a.map((x,i)=>Math.abs(x-b[i])))}

function flatten(rows,z,quant=16){
 // Sweep position with a balanced depth tree of active front-to-back layers; O(N logN).
 rows=rows.filter(p=>p.z<z);
 let cap=1;while(cap<rows.length)cap*=2;
 let tree=Array.from({length:2*cap},()=>[1,0,0,0]),ops=0;
 function merge(a,b){return [a[0]*b[0],a[1]+a[0]*b[1],a[2]+a[0]*b[2],a[3]+a[0]*b[3]]}
 function set(i,val){i+=cap;tree[i]=val;while(i>1){i>>=1;tree[i]=merge(tree[i*2],tree[i*2+1]);ops++}}
 let ev=rows.flatMap((p,i)=>[[p.x-p.rad,i,1],[p.x+p.rad,i,0]]).sort((a,b)=>a[0]-b[0]);
 let seg=[[-64,[1,0,0,0]]],last=[1,0,0,0],qmax=2**quant-1;
 // Store optional 16-bit transmittance and premultiplied color; coordinates remain exact for this witness.
 for(let i=0;i<ev.length;){let x=ev[i][0];while(i<ev.length&&ev[i][0]===x){let [_,j,on]=ev[i++],p=rows[j];set(j,on?[1-p.alpha,...scale(p.color,p.alpha)]:[1,0,0,0]);}
 let v=tree[1].map(a=>quant?Math.round(a*qmax)/qmax:a);
 if(v.some((a,k)=>a!==last[k])){seg.push([x,v]);last=v;}}
 seg.push([64,[1,0,0,0]]);
 let pref0=[zero()],pref1=[zero()];for(let i=1;i<seg.length;i++){let lo=seg[i-1][0],hi=seg[i][0],v=seg[i-1][1];pref0.push(add(pref0[i-1],scale(v,hi-lo)));pref1.push(add(pref1[i-1],scale(v,(hi-lo)*(hi+lo)/2)));}
 let queries=0;
 function at(x){let lo=0,hi=seg.length;while(lo+1<hi){queries++;let m=(lo+hi)>>1;if(seg[m][0]<=x)lo=m;else hi=m;}
 let L=seg[lo][0],v=seg[lo][1];return [add(pref0[lo],scale(v,x-L)),add(pref1[lo],scale(v,(x-L)*(x+L)/2))]}
 function evaluate(x,a,b){if(a<b)[a,b]=[b,a];if(b<1e-12)return scale(diff(at(x+a)[0],at(x-a)[0]),1/(2*a));let L=x-a-b,R=x+a+b,v0=at(L),v1=at(x-a+b),v2=at(x+a-b),v3=at(R);
 let A=v1.map((v,i)=>diff(v,v0[i])),B=v2.map((v,i)=>diff(v,v1[i])),C=v3.map((v,i)=>diff(v,v2[i]));
 return add(add(scale(diff(A[1],scale(A[0],L)),1/(4*a*b)),scale(B[0],1/(2*a))),scale(diff(scale(C[0],R),C[1]),1/(4*a*b)));
 }
 return {evaluate,segments:seg.length,ops,get queries(){return queries}};
}
let result=[];
for(let n of [64,256,1024])for(let mode of ['random','paired']){
 let source=cluster(3413+n,n,mode),res={n,mode,rays:0,counts:{},max:{},segments:{},sweepOps:0};
 for(let f=0;f<8;f++){
  let rows=project(source,.04*f),z=100,fs=[0,8,16].map(q=>flatten(rows,z,q));
  for(let j=0;j<512;j++){let x=(j-255.5)*.048+f*.009,phi=[0,.185,.52,.78][j%4],a=.5*Math.abs(Math.cos(phi)),b=.5*Math.abs(Math.sin(phi)),ref=exact(rows,x,a,b,z).out;res.rays++;
   for(let [i,q] of [[0,0],[1,8],[2,16]]){let e=error(fs[i].evaluate(x,a,b),ref);res.max[q]=Math.max(res.max[q]||0,e);if(e>(q===0?1e-9:.5/(2**q-1)+1e-9))throw Error("bound violated");}}
  for(let [i,q] of [[0,0],[1,8],[2,16]]){res.counts[q]=(res.counts[q]||0)+fs[i].queries;res.segments[q]=(res.segments[q]||0)+fs[i].segments;}res.sweepOps+=fs[0].ops;
 }result.push(res);
}console.log(JSON.stringify(result));
