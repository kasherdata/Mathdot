function test(){
let seed=0x793b5c71;function rand(){seed=(Math.imul(seed,1664525)+1013904223)>>>0;return seed/4294967296}
const dot=(a,b)=>a.reduce((s,x,i)=>s+x*b[i],0),sum=a=>a.reduce((s,x)=>s+x,0),mul=(a,b)=>a.map((x,i)=>x*b[i]), norm=a=>sum(a.map(Math.abs));
function layer(n,alpha,kind){let u=Array.from({length:n},()=>.1+rand());let s=sum(u);u=u.map(x=>x/s);let d=[],v=[];for(let i=0;i<n;i++){let p=kind==="mirror"? .9+.09*rand():kind==="diffuse"?.02+.1*rand():rand();let r=alpha*(kind==="closed"?1:.8+.2*rand());d.push(r*p);v.push(r*(1-p))}return {d,u,v}}
function expand(L){return L.u.map((x,i)=>L.v.map((y,j)=>x*y+(i===j?L.d[i]:0)))}
const mv=(M,x)=>M.map(row=>dot(row,x)), mm=(A,B)=>A.map((row,i)=>B[0].map((_,j)=>row.reduce((s,x,k)=>s+x*B[k][j],0)));
function apply(L,x){let t=dot(L.v,x);return L.d.map((d,i)=>d*x[i]+L.u[i]*t)}
function rowsum(L){let u=sum(L.u);return L.d.map((x,i)=>x+u*L.v[i])}
function dense(K,b){let n=b.length,M=K.map((r,i)=>r.map((x,j)=>(i===j?1:0)-x).concat([b[i]]));for(let j=0;j<n;j++){let p=j;for(let i=j+1;i<n;i++)if(Math.abs(M[i][j])>Math.abs(M[p][j]))p=i;[M[p],M[j]]=[M[j],M[p]];for(let i=j+1;i<n;i++){let q=M[i][j]/M[j][j];for(let k=j;k<=n;k++)M[i][k]-=q*M[j][k]}}let x=Array(n).fill(0);for(let i=n-1;i>=0;i--){let r=M[i][n];for(let j=i+1;j<n;j++)r-=M[i][j]*x[j];x[i]=r/M[i][i]}return x}
function specialist(A,B,b){let n=b.length;if(n<2||n>64||!b.every(v=>Number.isFinite(v)&&v>=0))return null;for(let L of [A,B]){if(![L.d,L.u,L.v].every(x=>x.length===n&&x.every(y=>Number.isFinite(y)&&y>=0))||rowsum(L).some(x=>x>1))return null}
let contraction=Math.max(...rowsum(A))*Math.max(...rowsum(B));if(contraction>=.995)return null;
let e=A.d.map((x,i)=>1-x*B.d[i]);if(e.some(x=>x<.005))return null;
let U=[mul(A.d,B.u),A.u],c=dot(A.v,B.u),V=[B.v,A.v.map((x,i)=>x*B.d[i]+c*B.v[i])];
let y=b.map((x,i)=>x/e[i]),z=U.map(r=>r.map((x,i)=>x/e[i]));
let m00=1-dot(V[0],z[0]),m01=-dot(V[0],z[1]),m10=-dot(V[1],z[0]),m11=1-dot(V[1],z[1]),det=m00*m11-m01*m10;if(Math.abs(det)<1e-6)return null;
let t0=dot(V[0],y),t1=dot(V[1],y),r0=(m11*t0-m01*t1)/det,r1=(m00*t1-m10*t0)/det;
let x=y.map((v,i)=>v+z[0][i]*r0+z[1][i]*r1),kx=apply(A,apply(B,x)),res=norm(x.map((v,i)=>b[i]+kx[i]-v)),bound=res/(1-contraction);if(x.some(v=>!Number.isFinite(v)||v<0)||bound>1e-8*Math.max(1,norm(x)))return null;return {x,bound,contraction}}
function series(A,B,b,k){let x=b.slice(),t=b;for(let i=0;i<k;i++){t=apply(A,apply(B,t));x=x.map((v,j)=>v+t[j])}return x}
function escaped(A,B,x){let up=apply(B,x);return dot(rowsum(B).map(v=>1-v),x)+dot(rowsum(A).map(v=>1-v),up)}
let stats={}, maxBoundViolation=0, mismatchCount=0;
for(let kind of ["mixed","mirror","diffuse","high_bounce","near_closed","closed"])for(let n of [8,16,32])for(let i=0;i<90;i++){
let alpha=kind==="closed"?1:kind==="near_closed"?.999:kind==="high_bounce"?.98:.15+.8*rand(),A=layer(n,alpha,kind),B=layer(n,alpha,kind), b=Array.from({length:n},()=>rand());let s=sum(b);b=b.map(x=>x/s);
if(kind==="closed"||kind==="near_closed"){for(let L of [A,B]){let r=rowsum(L);let target=kind==="closed"?1:.9998;L.d=L.d.map((x,i)=>x*target/r[i]);L.v=L.v.map((x,i)=>x*target/r[i])}}
let K=mm(expand(A),expand(B)),z=kind==="closed"?null:dense(K,b),v=specialist(A,B,b),key=kind+"_"+n,st=stats[key]??={n:0,selected:0,maxRelative:0,maxResidualBound:0,maxEnergyError:0,series1Mean:0,series4Mean:0,series16Mean:0};
st.n++;if(z){let E=norm(z);for(let [k,f] of [[1,"series1Mean"],[4,"series4Mean"],[16,"series16Mean"]])st[f]+=norm(series(A,B,b,k).map((x,j)=>x-z[j]))/E}
if(v){st.selected++;let err=norm(v.x.map((x,i)=>x-z[i]));st.maxRelative=Math.max(st.maxRelative,err/norm(z));st.maxResidualBound=Math.max(st.maxResidualBound,v.bound);st.maxEnergyError=Math.max(st.maxEnergyError,Math.abs(escaped(A,B,v.x)-1));maxBoundViolation=Math.max(maxBoundViolation,err-v.bound);mismatchCount+=err/norm(z)>1e-11}}
for(let st of Object.values(stats)){for(let f of ["series1Mean","series4Mean","series16Mean"])st[f]/=st.n}
// Metadata counterexample: independent profile perturbation, column conservation still holds.
let A=layer(12,.8,"mixed"),B=layer(12,.8,"mixed"),b=Array(12).fill(1/12),M=expand(B);let j=0,k=1,delta=Math.min(M[k][j]*.8,.02);M[k][j]-=delta;M[2][j]+=delta;let x=specialist(A,B,b).x,z=dense(mm(expand(A),M),b),metadataCounterexample={delta,relativeError:norm(x.map((v,i)=>v-z[i]))/norm(z),columnConservation:Math.abs(M.reduce((s,r)=>s+r[j],0)-rowsum(B)[j])};
let invalid=[];for(let mode of ["negative","nonfinite","energy","input_negative","input_nonfinite","zero_flux"]){let A=layer(4,.8,"mixed"),B=layer(4,.8,"mixed"),b=[.25,.25,.25,.25];if(mode==="negative")A.d[0]=-1;if(mode==="nonfinite")B.u[1]=Infinity;if(mode==="energy")A.v[0]=2;if(mode==="input_negative")b[0]=-1;if(mode==="input_nonfinite")b[1]=NaN;if(mode==="zero_flux")b.fill(0);let v=specialist(A,B,b);invalid.push({mode,refused:v===null,zero:v?norm(v.x)===0:null})}
return {seed:"0x793b5c71",stats,maxBoundViolation,mismatchCount,metadataCounterexample,invalid};
}
console.log(JSON.stringify(test(),null,2));
