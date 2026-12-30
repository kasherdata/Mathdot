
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

function shape(seed,n,angle,spread,short=false){
 let r=randMaker(seed);return Array.from({length:n},(_,i)=>{let q=angle+spread*(2*r()-1),nn=[Math.cos(q),Math.sin(q)],tt=[-nn[1],nn[0]],x=(r()-.5)*1.7,rad=.025+r()*.065,len=short?.15+1.2*r():4,along=short?(r()-.5)*1.4:0,alpha=.4+.59*r(),color=[r(),r()*.5,r()*.25];return {nn,tt,x,rad,len,along,alpha,color,z:i}});}
function rectRef(shapes){
 // Pixel is [-.5,.5]^2. Clip 4 inequalities per oriented rectangle; partition y at every
 // crossing of boundary lines, including xwalls, and horizontal edges. On an open slab
 // x-order and memberships fixed; integrated x widths are affine in y (midpoint exact).
 let eq=shapes.map(p=>[[p.nn[0],p.nn[1],p.x+p.rad],[-p.nn[0],-p.nn[1],-p.x+p.rad],[p.tt[0],p.tt[1],p.along+p.len/2],[-p.tt[0],-p.tt[1],-p.along+p.len/2]]);
 let lines=[...eq.flat(),[1,0,.5],[-1,0,.5]],ys=[-.5,.5];
 for(let i=0;i<lines.length;i++){let [a,b,c]=lines[i];if(Math.abs(a)<1e-13&&Math.abs(b)>1e-13){let y=c/b;if(y>-.5&&y<.5)ys.push(y);}
 for(let j=0;j<i;j++){let [d,e,f]=lines[j],det=a*e-b*d;if(Math.abs(det)<1e-13)continue;let y=(a*f-c*d)/det,x=(c*e-b*f)/det;if(y>-.5&&y<.5&&x>=-.50000000001&&x<=.50000000001)ys.push(y);}}
 ys.sort((a,b)=>a-b);let out=zero();
 for(let i=1;i<ys.length;i++){let dy=ys[i]-ys[i-1];if(dy<1e-13)continue;let y=(ys[i]+ys[i-1])/2,xs=[-.5,.5],active=[];
   for(let j=0;j<eq.length;j++){let lo=-.5,hi=.5;for(let [a,b,c] of eq[j]){if(Math.abs(a)<1e-13){if(b*y>c){lo=1;break}}else if(a>0)hi=Math.min(hi,(c-b*y)/a);else lo=Math.max(lo,(c-b*y)/a);}if(hi>lo){xs.push(lo,hi);active.push([lo,hi,shapes[j]])}}
   xs.sort((a,b)=>a-b);for(let j=1;j<xs.length;j++){let dx=xs[j]-xs[j-1];if(dx<=0)continue;let x=(xs[j]+xs[j-1])/2,T=1,C=[0,0,0];for(let [lo,hi,p] of active)if(x>lo&&x<hi){C=add(C,scale(p.color,T*p.alpha));T*=1-p.alpha}out=add(out,scale([T,...C],dx*dy));}
 }return out;
}
function guarded(shapes,angle){
 const n=[Math.cos(angle),Math.sin(angle)],t=[-n[1],n[0]],a=.5*Math.abs(n[0]),b=.5*Math.abs(n[1]),M=.5*(Math.abs(t[0])+Math.abs(t[1]));
 let bound=0,eligible=true,rows=[];
 for(let p of shapes){
  // Require whole pixel tangent coverage: |t_i·pixel - along_i| <= half length. 
  if(.5*(Math.abs(p.tt[0])+Math.abs(p.tt[1]))+Math.abs(p.along)>p.len/2)eligible=false;
  let cs=p.nn[0]*n[0]+p.nn[1]*n[1],sn=p.nn[0]*t[0]+p.nn[1]*t[1];
  if(cs<=0){eligible=false;continue}
  const center=p.x/cs,rad=p.rad/cs,delta=Math.abs(sn/cs)*M;
  // Actual strip in reference coordinates: |s + tan(delta_angle)*t - center| <= rad.
  // If boundary errors possible, disagreement lies within +/-delta of either reference edge.
  let lo=center-rad,hi=center+rad,w=weight(lo-delta,lo+delta,0,a,b)+weight(hi-delta,hi+delta,0,a,b);
  bound+=p.alpha*Math.min(1,w);
  rows.push({...p,x:center,rad});
 }
 return {eligible,bound:Math.min(1,bound),out:exact(rows,0,a,b,100).out};
}
let results=[];
for(let n of [8,24])for(let spread of [0,.001,.005,.02,.12,.6])for(let short of [false,true]){
 let q=0,accept=0,refuse=0,viol=0,max=0,errAccepted=0,boundAccepted=0,sum=0;
 for(let i=0;i<32;i++){let angle=[0,.23,.68][i%3],rows=shape(931+i*237+n,n,angle,spread,short),r=rectRef(rows),p=guarded(rows,angle),e=error(r,p.out);max=Math.max(max,e);sum+=e*e;q++;
  if(!p.eligible){refuse++;continue;}if(e>p.bound+1e-9)viol++;if(p.bound<=.01){accept++;errAccepted=Math.max(errAccepted,e);boundAccepted=Math.max(boundAccepted,p.bound);}}
 results.push({n,spread,short,q,accept,refuse,viol,max,rms:Math.sqrt(sum/q),errAccepted,boundAccepted});
}console.log(JSON.stringify(results));
