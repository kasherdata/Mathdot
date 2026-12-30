// CPU-only independent sampling and geometry diagnostics. No GPU/native claims.
function fields(){
let seed=113803;function rnd(){seed=(Math.imul(seed,1664525)+1013904223)>>>0;return seed/2**32}
const norm=a=>Math.hypot(...a),sub=(a,b)=>a.map((x,i)=>x-b[i]),mul=(a,s)=>a.map(x=>x*s),dot=(a,b)=>a.reduce((s,x,i)=>s+x*b[i],0),unit=a=>{let n=norm(a);return n?mul(a,1/n):[0,0,0]},clamp=(x,a,b)=>Math.min(b,Math.max(a,x)),angle=(a,b)=>norm(a)>0&&norm(b)>0?Math.acos(clamp(dot(unit(a),unit(b)),-1,1))*180/Math.PI:180;
function half(x){if(x===0)return x;let s=Math.sign(x),a=Math.abs(x),e=Math.floor(Math.log2(a)),q=2**Math.max(-24,e-10),k=a/q,lo=Math.floor(k),r=k-lo>0.5||k-lo===.5&&(lo&1)?lo+1:lo;return s*r*q}
function field(kind,p){let [x,y,z]=p;if(kind==="plane")return{s:dot(p,[.41,.71,-.57])+.05,n:unit([.41,.71,-.57])};if(kind==="sphere"){let P=sub(p,[.15,-.12,.08]);return{s:norm(P)-.56,n:unit(P)}}if(kind==="cylinder"){let P=[x+.08,0,z-.04];return{s:norm(P)-.48,n:unit(P)}}if(kind==="crease"){let a=.8*x+.6*y+.04,b=.8*x-.6*y+.04;return{s:Math.min(a,b),n:a<b?[.8,.6,0]:[.8,-.6,0]}}if(kind==="ripple"){let h=.08*Math.sin(7*x)*Math.cos(6*z);return{s:y-h,n:unit([-.56*Math.cos(7*x)*Math.cos(6*z),1,.48*Math.sin(7*x)*Math.sin(6*z)])}}
let P=sub(p,[.05,.01,0]),d=norm(P);return{s:Math.abs(d-.55)-.07,n:mul(unit(P),d>.55?1:-1)}}
function build(kind,E,R,bake){let cell=2*Math.max(...E)/R,N=E.map(e=>Math.max(1,Math.floor(2*e/cell+1e-10))),D=new Float64Array(N.reduce((a,b)=>a*b,1)),idx=(x,y,z)=>(z*N[1]+y)*N[0]+x;
for(let z=0;z<N[2];z++)for(let y=0;y<N[1];y++)for(let x=0;x<N[0];x++){let p=[x,y,z].map((k,i)=>-E[i]+(k+.5)*(bake?cell:2*E[i]/N[i]));D[idx(x,y,z)]=half(field(kind,p).s)}return{N,E,D,idx}}
function tex(T,uvw,B=0){let q=uvw.map((x,i)=>x*T.N[i]-.5),j=q.map(Math.floor),f=q.map((x,i)=>x-j[i]);if(B)f=f.map(x=>Math.round(x*2**B)/2**B);let s=0;for(let z=0;z<2;z++)for(let y=0;y<2;y++)for(let x=0;x<2;x++){let co=[x,y,z],w=co.reduce((a,k,i)=>a*(k?f[i]:1-f[i]),1),ix=co.map((k,i)=>clamp(j[i]+k,0,T.N[i]-1));s+=w*T.D[T.idx(...ix)]}return s}
function G8(T,uvw){let q=uvw.map((x,i)=>x*T.N[i]-.5),j=q.map(Math.floor),f=q.map((x,i)=>x-j[i]);let g=[];for(let a=0;a<3;a++){let b=(a+1)%3,c=(a+2)%3,z=0;for(let u=0;u<2;u++)for(let v=0;v<2;v++){let I=j.slice();I[b]+=u;I[c]+=v;let J=I.slice();J[a]++;I=I.map((x,i)=>clamp(x,0,T.N[i]-1));J=J.map((x,i)=>clamp(x,0,T.N[i]-1));z+=(T.D[T.idx(...J)]-T.D[T.idx(...I)])*(u?f[b]:1-f[b])*(v?f[c]:1-f[c])}g.push(z*T.N[a]/(2*T.E[a]))}return g}
function central(T,uvw,physical,B=0,eps=.001){return uvw.map((x,i)=>{let a=uvw.slice(),b=uvw.slice();a[i]+=eps;b[i]-=eps;let d=(tex(T,a,B)-tex(T,b,B))/(2*eps);return physical?d/(2*T.E[i]):d})}
function faces(T,uvw,B=0,far=true){let q=uvw.map((x,i)=>x*T.N[i]-.5),j=q.map(Math.floor),f=q.map((x,i)=>x-j[i]),C=tex(T,uvw,B);return uvw.map((x,i)=>{let u=uvw.slice(),v=uvw.slice(),e=f[i]>.5?0:1;u[i]=(j[i]+e+.5)/T.N[i];v[i]=(j[i]+1-e+.5)/T.N[i];let z=far?(tex(T,u,B)-C)/(e-f[i]):(tex(T,u,B)-tex(T,v,B))/(2*e-1);return z*T.N[i]/(2*T.E[i])})}
function interior(T,uvw,guard=0){return uvw.every((x,i)=>{let q=x*T.N[i]-.5,j=Math.floor(q),f=q-j;return j>=0&&j<T.N[i]-1&&f>=guard&&f<=1-guard})}
function meta(T){let M=[0,0,0],H=[[0,0,0],[0,0,0],[0,0,0]],N=T.N,D=T.D,st=[1,N[0],N[0]*N[1]];for(let z=0;z<N[2];z++)for(let y=0;y<N[1];y++)for(let x=0;x<N[0];x++){let j=(z*N[1]+y)*N[0]+x,ok=[x<N[0]-1,y<N[1]-1,z<N[2]-1],p=D[j];for(let a=0;a<3;a++)if(ok[a]){let d=D[j+st[a]]-p;M[a]=Math.max(M[a],Math.abs(d));for(let b=a+1;b<3;b++)if(ok[b]){let h=Math.abs(D[j+st[a]+st[b]]-D[j+st[a]]-D[j+st[b]]+p);H[a][b]=H[b][a]=Math.max(H[a][b],h)}}}return{M,H}}
function bound(T,m,B=8,far=true){let d=.5/(2**B),v=m.M.map((z,a)=>{let m2=m.H[a].reduce((s,x)=>s+x,0);return ((far?2*d*z:0)+d*m2)*T.N[a]/(2*T.E[a])});return norm(v)}


let rows=[],ctrl={queries:0,farExactMax:0,faceExactMax:0,boundViolations:0,maxRatio:0,clampRefused:0,nearBoundaryRefused:0,zeroGradient:0};
for(let kind of ["plane","sphere","cylinder","crease","ripple","shell"])for(let E of [[2,2,2],[4,2,1],[4,.5,.25],[1,2,4],[3.7,1.3,.95]])for(let R of [16,64,128]){
let bake=E[0]===3.7,T=build(kind,E,R,bake),m=meta(T),bd=bound(T,m),row={kind,E,R,N:T.N,bake,bd,n:0,guard:0,refuse:0,near:0,methods:{}};
for(let k of ["native","scaledCentral","far","native8","scaled8","far8","face8","guarded8"])row.methods[k]={err:0,texErr:0,max:0,above10:0,bounce:0,worse:0,n:0};
for(let it=0;it<1400;it++){let uvw=E.map(()=>rnd()),p=uvw.map((x,i)=>(2*x-1)*E[i]),F=field(kind,p);if(Math.abs(F.s)>.25)continue;
let head=interior(T,uvw),near=interior(T,uvw,.04),G=G8(T,uvw);if(!head){ctrl.clampRefused++;row.refuse++;continue}if(!near){ctrl.nearBoundaryRefused++;row.near++}
if(norm(G)<1e-8||norm(F.n)<1e-8){ctrl.zeroGradient++;continue}
let a={native:central(T,uvw,false),scaledCentral:central(T,uvw,true),far:faces(T,uvw),native8:central(T,uvw,false,8),scaled8:central(T,uvw,true,8),far8:faces(T,uvw,8),face8:faces(T,uvw,8,false)};
let e=norm(sub(a.far8,G));ctrl.queries++;ctrl.farExactMax=Math.max(ctrl.farExactMax,norm(sub(a.far,G)));ctrl.faceExactMax=Math.max(ctrl.faceExactMax,norm(sub(faces(T,uvw,0,false),G)));if(e>bd+1e-8)ctrl.boundViolations++;if(bd>0)ctrl.maxRatio=Math.max(ctrl.maxRatio,e/bd);
let ng=norm(a.far8),eligible=near&&ng>bd&&Math.asin(clamp(bd/ng,0,1))*180/Math.PI<=1;
if(eligible){row.guard++;a.guarded8=a.far8}else a.guarded8=a.scaled8;
row.n++;let base=angle(a.scaled8,F.n);
for(let [k,z] of Object.entries(a)){let q=row.methods[k],A=angle(z,F.n),B=angle(z,G);q.n++;q.err+=A;q.texErr+=B;q.max=Math.max(q.max,A);q.above10+=A>10;q.worse+=A>base+1e-6;let v=mul(F.n,-1),n=unit(z),out=sub(v,mul(n,2*dot(v,n))),tangent=sub(out,mul(F.n,dot(out,F.n)));q.bounce+=norm(tangent)}
}
for(let q of Object.values(row.methods))if(q.n){q.mean=q.err/q.n;q.meanTex=q.texErr/q.n;q.meanBounce=q.bounce/q.n}rows.push(row)
}
return{rows,ctrl};}
function band(){
let seed=113803;function rnd(){seed=(Math.imul(seed,1664525)+1013904223)>>>0;return seed/2**32}
const norm=a=>Math.hypot(...a),sub=(a,b)=>a.map((x,i)=>x-b[i]),mul=(a,s)=>a.map(x=>x*s),dot=(a,b)=>a.reduce((s,x,i)=>s+x*b[i],0),unit=a=>{let n=norm(a);return n?mul(a,1/n):[0,0,0]},clamp=(x,a,b)=>Math.min(b,Math.max(a,x)),angle=(a,b)=>norm(a)>0&&norm(b)>0?Math.acos(clamp(dot(unit(a),unit(b)),-1,1))*180/Math.PI:180;
function half(x){if(x===0)return x;let s=Math.sign(x),a=Math.abs(x),e=Math.floor(Math.log2(a)),q=2**Math.max(-24,e-10),k=a/q,lo=Math.floor(k),r=k-lo>0.5||k-lo===.5&&(lo&1)?lo+1:lo;return s*r*q}
function field(kind,p){let [x,y,z]=p;if(kind==="plane")return{s:dot(p,[.41,.71,-.57])+.05,n:unit([.41,.71,-.57])};if(kind==="sphere"){let P=sub(p,[.15,-.12,.08]);return{s:norm(P)-.56,n:unit(P)}}if(kind==="cylinder"){let P=[x+.08,0,z-.04];return{s:norm(P)-.48,n:unit(P)}}if(kind==="crease"){let a=.8*x+.6*y+.04,b=.8*x-.6*y+.04;return{s:Math.min(a,b),n:a<b?[.8,.6,0]:[.8,-.6,0]}}if(kind==="ripple"){let h=.08*Math.sin(7*x)*Math.cos(6*z);return{s:y-h,n:unit([-.56*Math.cos(7*x)*Math.cos(6*z),1,.48*Math.sin(7*x)*Math.sin(6*z)])}}
let P=sub(p,[.05,.01,0]),d=norm(P);return{s:Math.abs(d-.55)-.07,n:mul(unit(P),d>.55?1:-1)}}
function build(kind,E,R,bake){let cell=2*Math.max(...E)/R,N=E.map(e=>Math.max(1,Math.floor(2*e/cell+1e-10))),D=new Float64Array(N.reduce((a,b)=>a*b,1)),idx=(x,y,z)=>(z*N[1]+y)*N[0]+x;
for(let z=0;z<N[2];z++)for(let y=0;y<N[1];y++)for(let x=0;x<N[0];x++){let p=[x,y,z].map((k,i)=>-E[i]+(k+.5)*(bake?cell:2*E[i]/N[i]));D[idx(x,y,z)]=half(field(kind,p).s)}return{N,E,D,idx}}
function tex(T,uvw,B=0){let q=uvw.map((x,i)=>x*T.N[i]-.5),j=q.map(Math.floor),f=q.map((x,i)=>x-j[i]);if(B)f=f.map(x=>Math.round(x*2**B)/2**B);let s=0;for(let z=0;z<2;z++)for(let y=0;y<2;y++)for(let x=0;x<2;x++){let co=[x,y,z],w=co.reduce((a,k,i)=>a*(k?f[i]:1-f[i]),1),ix=co.map((k,i)=>clamp(j[i]+k,0,T.N[i]-1));s+=w*T.D[T.idx(...ix)]}return s}
function G8(T,uvw){let q=uvw.map((x,i)=>x*T.N[i]-.5),j=q.map(Math.floor),f=q.map((x,i)=>x-j[i]);let g=[];for(let a=0;a<3;a++){let b=(a+1)%3,c=(a+2)%3,z=0;for(let u=0;u<2;u++)for(let v=0;v<2;v++){let I=j.slice();I[b]+=u;I[c]+=v;let J=I.slice();J[a]++;I=I.map((x,i)=>clamp(x,0,T.N[i]-1));J=J.map((x,i)=>clamp(x,0,T.N[i]-1));z+=(T.D[T.idx(...J)]-T.D[T.idx(...I)])*(u?f[b]:1-f[b])*(v?f[c]:1-f[c])}g.push(z*T.N[a]/(2*T.E[a]))}return g}
function central(T,uvw,physical,B=0,eps=.001){return uvw.map((x,i)=>{let a=uvw.slice(),b=uvw.slice();a[i]+=eps;b[i]-=eps;let d=(tex(T,a,B)-tex(T,b,B))/(2*eps);return physical?d/(2*T.E[i]):d})}
function faces(T,uvw,B=0,far=true){let q=uvw.map((x,i)=>x*T.N[i]-.5),j=q.map(Math.floor),f=q.map((x,i)=>x-j[i]),C=tex(T,uvw,B);return uvw.map((x,i)=>{let u=uvw.slice(),v=uvw.slice(),e=f[i]>.5?0:1;u[i]=(j[i]+e+.5)/T.N[i];v[i]=(j[i]+1-e+.5)/T.N[i];let z=far?(tex(T,u,B)-C)/(e-f[i]):(tex(T,u,B)-tex(T,v,B))/(2*e-1);return z*T.N[i]/(2*T.E[i])})}
function interior(T,uvw,guard=0){return uvw.every((x,i)=>{let q=x*T.N[i]-.5,j=Math.floor(q),f=q-j;return j>=0&&j<T.N[i]-1&&f>=guard&&f<=1-guard})}
function meta(T){let M=[0,0,0],H=[[0,0,0],[0,0,0],[0,0,0]],N=T.N,D=T.D,st=[1,N[0],N[0]*N[1]];for(let z=0;z<N[2];z++)for(let y=0;y<N[1];y++)for(let x=0;x<N[0];x++){let j=(z*N[1]+y)*N[0]+x,ok=[x<N[0]-1,y<N[1]-1,z<N[2]-1],p=D[j];for(let a=0;a<3;a++)if(ok[a]){let d=D[j+st[a]]-p;M[a]=Math.max(M[a],Math.abs(d));for(let b=a+1;b<3;b++)if(ok[b]){let h=Math.abs(D[j+st[a]+st[b]]-D[j+st[a]]-D[j+st[b]]+p);H[a][b]=H[b][a]=Math.max(H[a][b],h)}}}return{M,H}}
function bound(T,m,B=8,far=true){let d=.5/(2**B),v=m.M.map((z,a)=>{let m2=m.H[a].reduce((s,x)=>s+x,0);return ((far?2*d*z:0)+d*m2)*T.N[a]/(2*T.E[a])});return norm(v)}


function bandMeta(T,band){let minNorm=Infinity,count=0,nearZero=0,N=T.N,D=T.D,st=[1,N[0],N[0]*N[1]];
for(let z=0;z<N[2]-1;z++)for(let y=0;y<N[1]-1;y++)for(let x=0;x<N[0]-1;x++){let j=(z*N[1]+y)*N[0]+x,cell=[D[j],D[j+1],D[j+st[1]],D[j+st[1]+1],D[j+st[2]],D[j+st[2]+1],D[j+st[2]+st[1]],D[j+st[2]+st[1]+1]],lo=Math.min(...cell),hi=Math.max(...cell);if(lo>band||hi< -band)continue;count++;let s=0;for(let a=0;a<3;a++){let d=1<<a,l=Infinity,h=-Infinity;for(let i=0;i<8;i++)if((i&d)===0){let v=(cell[i+d]-cell[i])*T.N[a]/(2*T.E[a]);l=Math.min(l,v);h=Math.max(h,v)}let m=l>0?l:h<0?-h:0;s+=m*m}let m=Math.sqrt(s);minNorm=Math.min(minNorm,m);nearZero+=m<1e-7}
return{count,minNorm:Number.isFinite(minNorm)?minNorm:0,nearZero}}
let results=[];for(let kind of ["plane","sphere","cylinder","crease","ripple","shell"])for(let E of [[2,2,2],[4,2,1],[4,.5,.25]])for(let R of [16,64]){let T=build(kind,E,R,false),m=meta(T),B=bound(T,m),b=bandMeta(T,.08),pass=b.count>0&&B<=b.minNorm*Math.sin(Math.PI/180);
results.push({kind,E,R,N:T.N,B,...b,pass})}
// boundary counterexample exact trilinear values of |x|+y in a 3x3x3 texture
let D=new Float64Array(27),idx=(x,y,z)=>(z*3+y)*3+x;for(let z=0;z<3;z++)for(let y=0;y<3;y++)for(let x=0;x<3;x++)D[idx(x,y,z)]=Math.abs(x-1)+y-1;let T={E:[1.5,1.5,1.5],N:[3,3,3],D,idx},A=[.5-1e-5,.5,.5],C=[.5+1e-5,.5,.5];
let boundary={exactAngle:angle(G8(T,A),G8(T,C)),sourceCentralAngle:angle(central(T,A,true),central(T,C,true)),phase8FarAngle:angle(faces(T,A,8),faces(T,C,8))};
return{results,boundary};}
function rounding(){
let seed=113803;function rnd(){seed=(Math.imul(seed,1664525)+1013904223)>>>0;return seed/2**32}
const norm=a=>Math.hypot(...a),sub=(a,b)=>a.map((x,i)=>x-b[i]),mul=(a,s)=>a.map(x=>x*s),dot=(a,b)=>a.reduce((s,x,i)=>s+x*b[i],0),unit=a=>{let n=norm(a);return n?mul(a,1/n):[0,0,0]},clamp=(x,a,b)=>Math.min(b,Math.max(a,x)),angle=(a,b)=>norm(a)>0&&norm(b)>0?Math.acos(clamp(dot(unit(a),unit(b)),-1,1))*180/Math.PI:180;
function half(x){if(x===0)return x;let s=Math.sign(x),a=Math.abs(x),e=Math.floor(Math.log2(a)),q=2**Math.max(-24,e-10),k=a/q,lo=Math.floor(k),r=k-lo>0.5||k-lo===.5&&(lo&1)?lo+1:lo;return s*r*q}
function field(kind,p){let [x,y,z]=p;if(kind==="plane")return{s:dot(p,[.41,.71,-.57])+.05,n:unit([.41,.71,-.57])};if(kind==="sphere"){let P=sub(p,[.15,-.12,.08]);return{s:norm(P)-.56,n:unit(P)}}if(kind==="cylinder"){let P=[x+.08,0,z-.04];return{s:norm(P)-.48,n:unit(P)}}if(kind==="crease"){let a=.8*x+.6*y+.04,b=.8*x-.6*y+.04;return{s:Math.min(a,b),n:a<b?[.8,.6,0]:[.8,-.6,0]}}if(kind==="ripple"){let h=.08*Math.sin(7*x)*Math.cos(6*z);return{s:y-h,n:unit([-.56*Math.cos(7*x)*Math.cos(6*z),1,.48*Math.sin(7*x)*Math.sin(6*z)])}}
let P=sub(p,[.05,.01,0]),d=norm(P);return{s:Math.abs(d-.55)-.07,n:mul(unit(P),d>.55?1:-1)}}
function build(kind,E,R,bake){let cell=2*Math.max(...E)/R,N=E.map(e=>Math.max(1,Math.floor(2*e/cell+1e-10))),D=new Float64Array(N.reduce((a,b)=>a*b,1)),idx=(x,y,z)=>(z*N[1]+y)*N[0]+x;
for(let z=0;z<N[2];z++)for(let y=0;y<N[1];y++)for(let x=0;x<N[0];x++){let p=[x,y,z].map((k,i)=>-E[i]+(k+.5)*(bake?cell:2*E[i]/N[i]));D[idx(x,y,z)]=half(field(kind,p).s)}return{N,E,D,idx}}
function tex(T,uvw,B=0){let q=uvw.map((x,i)=>x*T.N[i]-.5),j=q.map(Math.floor),f=q.map((x,i)=>x-j[i]);if(B)f=f.map(x=>Math.round(x*2**B)/2**B);let s=0;for(let z=0;z<2;z++)for(let y=0;y<2;y++)for(let x=0;x<2;x++){let co=[x,y,z],w=co.reduce((a,k,i)=>a*(k?f[i]:1-f[i]),1),ix=co.map((k,i)=>clamp(j[i]+k,0,T.N[i]-1));s+=w*T.D[T.idx(...ix)]}return s}
function G8(T,uvw){let q=uvw.map((x,i)=>x*T.N[i]-.5),j=q.map(Math.floor),f=q.map((x,i)=>x-j[i]);let g=[];for(let a=0;a<3;a++){let b=(a+1)%3,c=(a+2)%3,z=0;for(let u=0;u<2;u++)for(let v=0;v<2;v++){let I=j.slice();I[b]+=u;I[c]+=v;let J=I.slice();J[a]++;I=I.map((x,i)=>clamp(x,0,T.N[i]-1));J=J.map((x,i)=>clamp(x,0,T.N[i]-1));z+=(T.D[T.idx(...J)]-T.D[T.idx(...I)])*(u?f[b]:1-f[b])*(v?f[c]:1-f[c])}g.push(z*T.N[a]/(2*T.E[a]))}return g}
function central(T,uvw,physical,B=0,eps=.001){return uvw.map((x,i)=>{let a=uvw.slice(),b=uvw.slice();a[i]+=eps;b[i]-=eps;let d=(tex(T,a,B)-tex(T,b,B))/(2*eps);return physical?d/(2*T.E[i]):d})}
function faces(T,uvw,B=0,far=true){let q=uvw.map((x,i)=>x*T.N[i]-.5),j=q.map(Math.floor),f=q.map((x,i)=>x-j[i]),C=tex(T,uvw,B);return uvw.map((x,i)=>{let u=uvw.slice(),v=uvw.slice(),e=f[i]>.5?0:1;u[i]=(j[i]+e+.5)/T.N[i];v[i]=(j[i]+1-e+.5)/T.N[i];let z=far?(tex(T,u,B)-C)/(e-f[i]):(tex(T,u,B)-tex(T,v,B))/(2*e-1);return z*T.N[i]/(2*T.E[i])})}
function interior(T,uvw,guard=0){return uvw.every((x,i)=>{let q=x*T.N[i]-.5,j=Math.floor(q),f=q-j;return j>=0&&j<T.N[i]-1&&f>=guard&&f<=1-guard})}
function meta(T){let M=[0,0,0],H=[[0,0,0],[0,0,0],[0,0,0]],N=T.N,D=T.D,st=[1,N[0],N[0]*N[1]];for(let z=0;z<N[2];z++)for(let y=0;y<N[1];y++)for(let x=0;x<N[0];x++){let j=(z*N[1]+y)*N[0]+x,ok=[x<N[0]-1,y<N[1]-1,z<N[2]-1],p=D[j];for(let a=0;a<3;a++)if(ok[a]){let d=D[j+st[a]]-p;M[a]=Math.max(M[a],Math.abs(d));for(let b=a+1;b<3;b++)if(ok[b]){let h=Math.abs(D[j+st[a]+st[b]]-D[j+st[a]]-D[j+st[b]]+p);H[a][b]=H[b][a]=Math.max(H[a][b],h)}}}return{M,H}}
function bound(T,m,B=8,far=true){let d=.5/(2**B),v=m.M.map((z,a)=>{let m2=m.H[a].reduce((s,x)=>s+x,0);return ((far?2*d*z:0)+d*m2)*T.N[a]/(2*T.E[a])});return norm(v)}


let F=Math.fround,fa=(a,b)=>F(F(a)+F(b)),fm=(a,b)=>F(F(a)*F(b)),fd=(a,b)=>F(F(a)/F(b));
function face32(T,uv){uv=uv.map(F);let q=uv.map((x,i)=>fa(fm(x,T.N[i]),-.5)),j=q.map(Math.floor),f=q.map((x,i)=>fa(x,-j[i])),C=F(tex(T,uv,8));return uv.map((x,i)=>{let e=f[i]>.5?0:1,u=uv.slice();u[i]=fd(fa(j[i]+e,.5),T.N[i]);let D=fd(fa(F(tex(T,u,8)),-C),fa(e,-f[i]));return fm(D,fd(T.N[i],fm(2,T.E[i])))})}
let stats={samples:0,boundViolations:0,maxExcess:0,maxError:0,maxRatio:0,accepted:0,angleViolation:0,maxCertAngle:0};
for(let kind of ["plane","sphere","shell","crease","ripple"])for(let E of [[2,2,2],[4,2,1],[3.7,1.3,.95]])for(let R of [16,64]){let T=build(kind,E,R,E[0]===3.7),m=meta(T),B=bound(T,m);for(let n=0;n<1000;n++){let uv=E.map(()=>F(rnd()));if(!interior(T,uv,.04))continue;let G=G8(T,uv),q=face32(T,uv),e=norm(sub(G,q));stats.samples++;stats.boundViolations+=e>B;stats.maxExcess=Math.max(stats.maxExcess,e-B);stats.maxError=Math.max(stats.maxError,e);stats.maxRatio=Math.max(stats.maxRatio,e/Math.max(1e-20,B));let ng=norm(q);if(ng>B&&Math.asin(B/ng)*180/Math.PI<=1){stats.accepted++;let a=angle(G,q);stats.angleViolation+=a>1;stats.maxCertAngle=Math.max(stats.maxCertAngle,a)}}}
return stats;}
console.log(JSON.stringify({fields:fields(),band:band(),rounding:rounding()},null,2));