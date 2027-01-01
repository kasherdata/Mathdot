// Finite residual composition certificate for repeated implicit scalar diffusion.
// Synthetic unit-mass undirected graph only. Not a native Mathdot solver replacement.
"use strict";
let seed=0x33b18f41;
function rnd(){seed^=seed<<13;seed^=seed>>>17;seed^=seed<<5;return (seed>>>0)/4294967296}
const zeros=n=>Array(n).fill(0),dot=(a,b)=>a.reduce((s,x,i)=>s+x*b[i],0),norm=a=>Math.sqrt(dot(a,a)),sub=(a,b)=>a.map((x,i)=>x-b[i]),M=(a,b)=>Array.from({length:a},()=>zeros(b));
function chol(a){let n=a.length,l=M(n,n);for(let i=0;i<n;i++)for(let j=0;j<=i;j++){let s=a[i][j];for(let k=0;k<j;k++)s-=l[i][k]*l[j][k];l[i][j]=i===j?Math.sqrt(s):s/l[j][j]}return l}
function solve(l,b){let n=l.length,y=zeros(n),x=zeros(n);for(let i=0;i<n;i++){let s=b[i];for(let j=0;j<i;j++)s-=l[i][j]*y[j];y[i]=s/l[i][i]}for(let i=n-1;i>=0;i--){let s=y[i];for(let j=i+1;j<n;j++)s-=l[j][i]*x[j];x[i]=s/l[i][i]}return x}
function graph(g,k,eps){let n=g*k,L=M(n,n);function edge(i,j,w){L[i][i]+=w;L[j][j]+=w;L[i][j]-=w;L[j][i]-=w}
 for(let a=0;a<g;a++){for(let b=0;b<k;b++){edge(a*k+b,a*k+(b+1)%k,.6+.7*rnd());if(a+1<g)edge(a*k+b,(a+1)*k+b,.7+eps*rnd());if(eps>0&&a+1<g&&rnd()<.35)edge(a*k+b,(a+1)*k+Math.floor(rnd()*k),eps*rnd())}}
 return L}
function setup(g,k,L,tau){let n=g*k,ri=1/Math.sqrt(k),co=M(g,g),F=M(n,g);for(let i=0;i<n;i++)for(let j=0;j<n;j++)co[Math.floor(i/k)][Math.floor(j/k)]+=L[i][j]/k;
 for(let i=0;i<n;i++){for(let b=0;b<g;b++){for(let j=b*k;j<(b+1)*k;j++)F[i][b]+=ri*L[i][j];F[i][b]-=ri*co[Math.floor(i/k)][b]}}
 let gram=M(g,g);for(let i=0;i<n;i++)for(let a=0;a<g;a++)for(let b=0;b<g;b++)gram[a][b]+=F[i][a]*F[i][b];
 let full=chol(L.map((row,i)=>row.map((v,j)=>tau*v+(i===j?1:0)))),small=chol(co.map((row,i)=>row.map((v,j)=>tau*v+(i===j?1:0))));
 return {full,small,F,gram,ri}}
const res={};
for(let family of [{name:"lumpable",e:0,n:0},{name:"weak-perturbation",e:.0008,n:0},{name:"moderate-perturbation",e:.05,n:0},{name:"strong-irregular",e:.7,n:0},{name:"fine-input",e:0,n:.04}]){
 let stats={n:0,accepted:0,falseAccept:0,violations:0,maxError:0,maxBound:0,maxAcceptedError:0,minRatio:1,maxRatio:0,naiveAccept:0};
 for(let trial=0;trial<60;trial++){let g=4+Math.floor(rnd()*5),k=6+Math.floor(rnd()*5),N=g*k,tau=.03+.5*rnd();
 let L=graph(g,k,family.e),h=setup(g,k,L,tau),coarse=Array.from({length:g},()=>rnd()-.5);
 let noise=zeros(N);for(let a=0;a<g;a++){let mean=0;for(let j=0;j<k;j++){noise[a*k+j]=family.n*(rnd()-.5);mean+=noise[a*k+j]/k}for(let j=0;j<k;j++)noise[a*k+j]-=mean}
 let full=Array.from({length:N},(_,i)=>coarse[Math.floor(i/k)]*h.ri+noise[i]),base=norm(full),bound=norm(noise);
 for(let step=1;step<=16;step++){full=solve(h.full,full);coarse=solve(h.small,coarse);let gy=h.gram.map(row=>dot(row,coarse));let resnorm=Math.sqrt(Math.max(0,dot(coarse,gy)));bound+=tau*resnorm;let approx=Array.from({length:N},(_,i)=>coarse[Math.floor(i/k)]*h.ri),err=norm(sub(full,approx))/base,cert=bound/base;
 stats.n++;stats.maxError=Math.max(stats.maxError,err);stats.maxBound=Math.max(stats.maxBound,cert);if(err>cert+5e-12)stats.violations++;if(err<=.001)stats.naiveAccept++;if(cert<=.001){stats.accepted++;stats.maxAcceptedError=Math.max(stats.maxAcceptedError,err);if(err>.001+5e-12)stats.falseAccept++}
 if(cert>1e-10){stats.minRatio=Math.min(stats.minRatio,err/cert);stats.maxRatio=Math.max(stats.maxRatio,err/cert)}
 }}
 res[family.name]=stats
}
console.log(JSON.stringify(res,null,2));

