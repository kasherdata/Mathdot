// Original offline diagnostic, no codec implementation, no engine or GPU. Ideal BC4 UNORM palette rational model.
const N=32,V=N*N,D=8925,mod=x=>(x+N)%N,id=(x,y)=>mod(x)+N*mod(y);
const off=[[1,0],[1,1],[0,1],[-1,0],[-1,-1],[0,-1]],nb=Array.from({length:V},(_,i)=>off.map(([x,y])=>id(i%N+x,Math.floor(i/N)+y)));
const less=(a,i,b,j)=>a<b||(a===b&&i<j);
const lab=Array.from({length:64},(_,m)=>{if(m===0)return 1;if(m===63)return 2;let c=0;for(let j=0;j<6;j++)if((m>>j&1)&&!(m>>((j+5)%6)&1))c++;return c===1?0:2+c;});
function mask(q,i){return nb[i].reduce((m,j,k)=>m|(less(q[j],j,q[i],i)?1<<k:0),0)}
const labels=q=>Array.from({length:V},(_,i)=>lab[mask(q,i)]);
function metrics(f,q){let L=labels(f),M=labels(q),mse=0,max=0,dc=0,dcritical=0,de=0,critical=0;for(let i=0;i<V;i++){let e=Math.abs(f[i]-q[i]);mse+=e*e;max=Math.max(max,e);if(L[i])critical++;if(L[i]!==M[i]){dc++;if(L[i]||M[i])dcritical++}for(let k=0;k<3;k++)if((mask(f,i)>>k&1)!==(mask(q,i)>>k&1))de++}return {mse:mse/V,rmse:Math.sqrt(mse/V),max,labelChanges:dc,criticalChanges:dcritical,edgeChanges:de,critical}}
function field(name,phase){let seed=82331+phase*31;let rnd=()=>((seed=(Math.imul(seed,1664525)+1013904223)>>>0)/4294967296);let q=[];for(let i=0;i<V;i++){let x=2*Math.PI*(i%N)/N+.123*phase,y=2*Math.PI*Math.floor(i/N)/N-.209*phase,h;
 switch(name){
 case "smooth": h=.5+.18*Math.sin(x)+.15*Math.cos(y)+.07*Math.sin(x+2*y);break;
 case "shallow": h=.5+.002*Math.sin(x)+.0015*Math.cos(y)+.0007*Math.sin(x+2*y);break;
 case "ridge": h=.5+.30*Math.cos(3*x+2*y)+.012*Math.sin(y);break;
 case "pits":h=.8-.65*Math.exp(-5*(Math.sin(x/2)**2+Math.sin(y/2)**2))-.2*Math.exp(-8*(Math.cos(x/2)**2+Math.cos(y/2)**2));break;
 case "brick":h=.5+.25*Math.tanh(7*Math.sin(2*x))*.6+.13*Math.tanh(5*Math.cos(4*y));break;
 case "weave":h=.5+.15*Math.sin(5*x)*Math.cos(5*y)+.04*Math.cos(2*x-3*y);break;
 case "rough": h=.2+.6*rnd();break;
 default: h=.5+.07*Math.round(3*Math.sin(x))*Math.round(2*Math.cos(y));break;
 }q.push(Math.fround(Math.max(0,Math.min(1,h))))}return q}
function pal(a,b){let p=[35*a,35*b];if(a>b){for(let j=1;j<=6;j++)p.push(5*((7-j)*a+j*b))}else{for(let j=1;j<=4;j++)p.push(7*((5-j)*a+j*b));p.push(0,D)}return [...new Set(p)].sort((a,b)=>a-b)}
function bestIndex(p,x){let v=p[0],e=(x-v)**2;for(let i=1;i<p.length;i++){let d=(x-p[i])**2;if(d<e){v=p[i];e=d}}return [v,e]}
function block(xs,exact=false){let best=Infinity,AB=[0,0],P=null;
 function test(a,b){let p=pal(a,b),e=0;for(let x of xs){e+=bestIndex(p,x)[1];if(e>best)return;}if(e<best){best=e;AB=[a,b];P=p}}
 let near=[...new Set(xs.map(x=>Math.round(x*255/D)))],C=new Set([0,255]);for(let t=0;t<=255;t+=16)C.add(t);for(let x of near)for(let k=-3;k<=3;k++)if(x+k>=0&&x+k<=255)C.add(x+k);
 if(exact){for(let a=0;a<256;a++)for(let b=0;b<256;b++)test(a,b);}else{
  for(let a of C)for(let b of C)test(a,b);let [A,B]=AB;for(let a=Math.max(0,A-6);a<=Math.min(255,A+6);a++)for(let b=Math.max(0,B-6);b<=Math.min(255,B+6);b++)test(a,b);
 }
 return {p:P,decoded:xs.map(x=>bestIndex(P,x)[0]),sse:best,AB};
}
function bc(f){let q=[],ps=[],check=[];for(let y=0;y<N;y+=4)for(let x=0;x<N;x+=4){let I=Array.from({length:16},(_,k)=>id(x+k%4,y+Math.floor(k/4))),xs=I.map(i=>f[i]*D);let b=block(xs);
 if(x===0&&y===0){let exact=block(xs,true);check.push({approx:b.sse,optimal:exact.sse});if(exact.sse<b.sse)b=exact}
 for(let k=0;k<16;k++){q[I[k]]=b.decoded[k]/D;ps[I[k]]=b.p}
 }return {q,ps,check};}
function intervalCert(f,q){let E=f.map((x,i)=>Math.abs(x-q[i])+1e-15),lo=f.map((x,i)=>x-E[i]),hi=f.map((x,i)=>x+E[i]);let easy=0,independent=0,exact=0,wrong=0;let orig=labels(f),actual=labels(q);
 function masks(i,z,low,high){
  let forced=0,possible=0;
  for(let k=0;k<6;k++){let j=nb[i][k],canL=less(low[j],j,z,i),canU=less(z,i,high[j],j);if(canL)possible|=1<<k;if(!canU)forced|=1<<k}
  return [forced,possible];
 }
 function allSame(A,B,L){let varmask=B&~A;for(let s=varmask;;s=(s-1)&varmask){if(lab[A|s]!==L)return false;if(!s)break}return true}
 for(let i=0;i<V;i++){
  let A=0,B=0;for(let k=0;k<6;k++){let j=nb[i][k];if(less(lo[j],j,hi[i],i))B|=1<<k;if(!less(lo[i],i,hi[j],j))A|=1<<k;}
  let e=A===B&&lab[A]===orig[i];if(e)easy++;
  let u=allSame(A,B,orig[i]);if(u)independent++;
  let ok=u;
  if(!u){let Z=[lo[i],hi[i]];for(let j of nb[i])for(let z of [lo[j],hi[j]])if(lo[i]<z&&z<hi[i])Z.push(z);Z=[...new Set(Z)].sort((a,b)=>a-b);let samples=Z.concat(Z.slice(1).map((z,j)=>(z+Z[j])/2));ok=samples.every(z=>{let [a,b]=masks(i,z,lo,hi);return allSame(a,b,orig[i])});}
  if(ok){exact++;if(actual[i]!==orig[i])wrong++}
 }
 return {easy,independent,exact,wrong,total:V};
}
function paletteFeas(f,ps,eps){let Q=new Int32Array(V),order=Array.from({length:V},(_,i)=>i).sort((i,j)=>f[i]-f[j]||i-j),allowed=ps.map((p,i)=>p.filter(x=>Math.abs(x/D-f[i])<=eps+1e-15));let placed=0;
 for(let i of order){let lower=0;for(let j of nb[i])if(less(f[j],j,f[i],i))lower=Math.max(lower,Q[j]+ +(j>i));let a=allowed[i].find(x=>x>=lower);if(a===undefined)return {ok:false,placed};Q[i]=a;placed++;}
 let low=Array.from(Q,x=>x/D),metric0=metrics(f,low);
 for(let sweep=0;sweep<6;sweep++)for(let i of sweep%2?order:order.slice().reverse()){
  let l=0,h=D;for(let j of nb[i])if(less(f[j],j,f[i],i))l=Math.max(l,Q[j]+ +(j>i));else h=Math.min(h,Q[j]- +(i>j));let p=allowed[i].filter(x=>l<=x&&x<=h);if(!p.length)throw Error("lost feasible");let a=bestIndex(p,f[i]*D)[0];Q[i]=a;
 }
 let opt=Array.from(Q,x=>x/D);return {ok:true,placed,minMetric:metric0,optimized:metrics(f,opt)};
}
function sparse(f,q,K,topology){q=q.slice();let L=labels(f),used=0,choices=[];
 for(let k=0;k<K;k++){let best=-1,score=-Infinity,ee=-1;for(let i=0;i<V;i++){if(q[i]===f[i])continue;let err=(q[i]-f[i])**2;if(!topology){if(err>ee){ee=err;best=i}continue}
  let S=[i,...nb[i]],old=S.reduce((s,j)=>s+(lab[mask(q,j)]!==L[j]),0),v=q[i];q[i]=f[i];let now=S.reduce((s,j)=>s+(lab[mask(q,j)]!==L[j]),0);q[i]=v;let gain=old-now;
  if(gain>score||(gain===score&&err>ee)){score=gain;ee=err;best=i;}
 }
 if(best<0||topology&&score<0)break;q[best]=f[best];used++;choices.push(topology?score:0)
 }
 return {used,metric:metrics(f,q),positiveChoices:choices.filter(s=>s>0).length};
}
let result=[];for(let name of ["smooth","shallow","ridge","pits","brick","weave","rough","plateau"])for(let phase of [1,2]){
 let f=field(name,phase),B=bc(f),q=B.q,r8=f.map(x=>Math.round(x*255)/255),r16=f.map(x=>Math.round(x*65535)/65535),m=metrics(f,q),K=32;
 result.push({name,phase,BC4:m,R8:metrics(f,r8),R16:metrics(f,r16),endpointsCheck:B.check,intervalBC4:intervalCert(f,q),intervalR16:intervalCert(f,r16),paletteFeas:paletteFeas(f,B.ps,m.max),patchLargest:sparse(f,q,K,false),patchTopology:sparse(f,q,K,true),overrideBytes:6*K,BC4bytes:V/2});
}
if(typeof console!=="undefined")console.log(JSON.stringify(result,null,2));
