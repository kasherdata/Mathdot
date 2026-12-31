// Research-only CPU witness: per-instance spatial SH lightmap capture in a certified one-tetrahedron volume.
// Source-shaped real-valued math; not a native renderer or a physical GI solver.
"use strict";
let seed=0x3aad7281;function rnd(){seed^=seed<<13;seed^=seed>>>17;seed^=seed<<5;return (seed>>>0)/4294967296}
const dot=(a,b)=>a.reduce((s,x,i)=>s+x*b[i],0),norm=a=>Math.sqrt(dot(a,a)),z=n=>Array(n).fill(0);
function add(a,b,s){for(let i=0;i<a.length;i++)a[i]+=s*b[i]}function unit(a){let l=norm(a);return a.map(x=>x/l)}
const C=[.886227,1.023327,.858086,.247708,.429043];
function phi(n){let [x,y,z]=n;return [C[0],C[1]*y,C[1]*z,C[1]*x,C[2]*x*y,C[2]*y*z,C[3]*(3*z*z-1),C[2]*x*z,C[4]*(x*x-y*y)]}
// c2=2c4 exactly for these decimal constants. Bound rounded l2 c3 discrepancy separately.
const PHI_NORM_UPPER=Math.sqrt(C[0]**2+C[1]**2+4*C[4]**2/3+4*Math.abs(C[3]**2-C[4]**2/3));
// Tetra [-3,-3,-3] + 12 axis edges. All queries for the object centered at origin within this tetra.
const P=[[-3,-3,-3],[9,-3,-3],[-3,9,-3],[-3,-3,9]],extent=[.55,1.0,.50];
function bary(p){let b=p.map(v=>(v+3)/12);return [1-b[0]-b[1]-b[2],...b]}
function insideAabb(center,ext){for(let a of [-1,1])for(let b of [-1,1])for(let c of [-1,1]){let p=[center[0]+a*ext[0],center[1]+b*ext[1],center[2]+c*ext[2]];if(bary(p).some(v=>v<1e-10||v>1-1e-10))return false}return true}
function sourceTap(vertices,p){let w=bary(p),a=z(27);for(let i=0;i<4;i++)add(a,vertices[i],Math.max(0,Math.min(1,w[i])));return a}
function sh(coeff,n){let f=phi(n);return [0,1,2].map(c=>{let s=0;for(let j=0;j<9;j++)s+=coeff[c*9+j]*f[j];return s})}
function construct(family){let base=z(27),G=Array.from({length:27},()=>z(3));
 for(let c=0;c<3;c++){base[c*9]=.6+.18*rnd();for(let j=1;j<9;j++)base[c*9+j]=.045*(rnd()-.5)}
 let directions=family==="vertical"?[[0,1,0]]:family==="diagonal"?[unit([1,1.5,.4])]:family==="two-axis"?[[1,0,0],[0,1,0]]:family==="complex"?[[1,0,0],[0,1,0],[0,0,1]]:[];
 for(let c=0;c<3;c++)for(let j=0;j<9;j++)for(let d of directions){let a=(j===0?.12:.018)*(2*rnd()-1);if(family==="vertical"&&j===0)a=[.15,.085,-.10][c];if(family==="diagonal"&&j===0)a=[.13,.10,-.10][c];add(G[c*9+j],d,a)}
 let vertices=P.map(p=>base.map((v,k)=>v+dot(G[k],p)));return vertices}
function sourceGrad(v){return v[0].map((_,j)=>[1,2,3].map(k=>(v[k][j]-v[0][j])/12))}
function pca(G){let m=Array.from({length:3},()=>z(3));for(let r of G)for(let i=0;i<3;i++)for(let j=0;j<3;j++)m[i][j]+=r[i]*r[j];let out=[];
 for(let k=0;k<3;k++){let x=unit([rnd()-.5,rnd()-.5,rnd()-.5]);for(let it=0;it<70;it++){let y=m.map(row=>dot(row,x));for(let v of out)add(y,v,-dot(y,v));if(norm(y)<1e-14){y=z(3);y[k]=1;for(let v of out)add(y,v,-dot(y,v));if(norm(y)<1e-14)break}x=unit(y)}
 for(let v of out)add(x,v,-dot(x,v));if(norm(x)<1e-10)break;out.push(unit(x))}return out}
function project(G,V,k){return G.map(row=>{let a=z(3);for(let j=0;j<Math.min(k,V.length);j++)add(a,V[j],dot(row,V[j]));return a})}
function bounds(G,R){let b=0,rad=norm(extent);for(let c=0;c<3;c++){let sf=0;for(let j=0;j<9;j++)for(let i=0;i<3;i++)sf+=(G[c*9+j][i]-R[c*9+j][i])**2;b=Math.max(b,PHI_NORM_UPPER*rad*Math.sqrt(sf))}return b}
function predict(base,G,p){return base.map((v,i)=>v+dot(G[i],p))}
const out={};
for(let fam of ["constant","vertical","diagonal","two-axis","complex"]){
 let stats={objects:0,channelSamples:0,baseSum:0,baseMax:0,verticalSum:0,verticalMax:0,fullMax:0,ranks:{}};for(let k of [0,1,2,3])stats.ranks[k]={objectsAccepted:0,maxErr:0,maxBound:0,boundViolations:0,sum:0};
 for(let t=0;t<48;t++){let vertices=construct(fam),B=sourceTap(vertices,[0,0,0]),G=sourceGrad(vertices),V=pca(G),R=[0,1,2,3].map(k=>project(G,V,k));let bound=R.map(g=>bounds(G,g)),VR=G.map(row=>[0,row[1],0]);stats.objects++;
 for(let k=0;k<4;k++){let s=stats.ranks[k];s.maxBound=Math.max(s.maxBound,bound[k]);if(bound[k]<.005)s.objectsAccepted++}
 for(let i=0;i<256;i++){let x=2*rnd()-1,y=2*rnd()-1;if(x*x+y*y>1)continue;let zz=Math.sqrt(1-x*x-y*y),p=[extent[0]*x,extent[1]*y,extent[2]*zz],n=unit([x/extent[0],y/extent[1],zz/extent[2]]),ref=sh(sourceTap(vertices,p),n),base=sh(B,n),vert=sh(predict(B,VR,p),n),full=sh(predict(B,G,p),n);for(let c=0;c<3;c++){stats.channelSamples++;let e=base[c]-ref[c],f=vert[c]-ref[c];stats.baseSum+=e*e;stats.baseMax=Math.max(stats.baseMax,Math.abs(e));stats.verticalSum+=f*f;stats.verticalMax=Math.max(stats.verticalMax,Math.abs(f));stats.fullMax=Math.max(stats.fullMax,Math.abs(full[c]-ref[c]));for(let k=0;k<4;k++){let st=stats.ranks[k],a=sh(predict(B,R[k],p),n),d=Math.abs(a[c]-ref[c]);st.maxErr=Math.max(st.maxErr,d);st.sum+=d*d;if(d>bound[k]+1e-12)st.boundViolations++}}}
 }
 stats.baseRMS=Math.sqrt(stats.baseSum/stats.channelSamples);stats.verticalRMS=Math.sqrt(stats.verticalSum/stats.channelSamples);for(let k of [0,1,2,3])stats.ranks[k].rms=Math.sqrt(stats.ranks[k].sum/stats.channelSamples);out[fam]=stats
}
out.controls={interior:insideAabb([0,0,0],extent),nearBoundaryRefuse:!insideAabb([2,0,0],extent),hugeRefuse:!insideAabb([0,0,0],[3,3,3]),phiNormUpper:PHI_NORM_UPPER};
console.log(JSON.stringify(out,null,2))

