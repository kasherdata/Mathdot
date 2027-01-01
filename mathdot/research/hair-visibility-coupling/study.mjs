// Original synthetic longitudinal hair highlight/visibility coupling test. JS binary64.
// 2048 midpoint reference is a discretized 1D scalar lobe, NOT a full hair BSDF.
const N=2048,PI=Math.PI;
let seed=18267;const rand=()=>((seed=(Math.imul(seed,1664525)+1013904223)>>>0)/4294967296);
const stats={};function add(g,k,v){const a=((stats[g]??={})[k]??={n:0,sq:0,max:0});a.n++;a.sq+=v*v;a.max=Math.max(a.max,Math.abs(v))}
const widths=[.08,.12,.2,.3],jitters=[0,.005,.02,.06,.12];
let admit2=0,admit4=0,boundViolations=0;
for(let k=0;k<160;k++){
 const f=2+Math.floor(rand()*11),d=.07+.28*rand(),sigma=widths[k%4],delta=jitters[Math.floor(k/4)%5],kind=["aligned","offset","indep"][Math.floor(k/20)%3],p=rand(),phase=rand(),theta0=-.4+.8*rand();
 const evalX=(x,t)=>{const c=Math.sin(2*PI*(f*x+p))>=0?1:0,th=(c?1:-1)*d+delta*Math.sin(2*PI*((f*.731+2)*x+p+.2)),s=Math.sin(2*PI*((kind==="indep"?f+2:f)*x+p+phase+(kind==="aligned"?0:.25)+t*.013))>0?.18:1;return [c,th,s]};
 let last=null;
 for(let t=0;t<8;t++){
  const q=theta0+.2*(t-3.5)/3.5,b=th=>Math.exp(-.5*((th-q)/sigma)**2);
  const calc=(nn)=>{let R=0,B=0,V=0,C=[0,0],M=[0,0],Q=[0,0];for(let i=0;i<nn;i++){let [c,th,s]=evalX((i+.5)/nn,t);R+=b(th)*s;B+=b(th);V+=s;C[c]+=s;M[c]+=s*th;Q[c]+=s*th*th;}R/=nn;B/=nn;V/=nn;const mu=M.map((m,c)=>C[c]?m/C[c]:0);const varW=Q.reduce((a,x,c)=>a+(C[c]?x-M[c]*M[c]/C[c]:0),0)/nn;return {R,base:B*V,two:(C[0]*b(-d)+C[1]*b(d))/nn,four:(C[0]*b(mu[0])+C[1]*b(mu[1]))/nn,bound:Math.max(0,varW)/(2*sigma*sigma),bound2:V*delta*Math.exp(-.5)/sigma}};
  const hi=calc(N),lo=calc(32),lo64=calc(64);const g4=hi.bound<=.02,g2=hi.bound2<=.02;
  admit2+=g2;admit4+=g4;if(Math.abs(hi.two-hi.R)>hi.bound2+1e-12||Math.abs(hi.four-hi.R)>hi.bound+1e-12)boundViolations++;
  const vals={product:hi.base,hi4:hi.four,hi2:hi.two,joint32:lo.R,sample32four:lo.four,joint64:lo64.R,sample64four:lo64.four,gate4:g4?hi.four:hi.base};
  for(const g of ["all",kind,...(delta===0?["exact"]:delta<=.02?["small"]:["broad"]),...(g4?["admitted"]:[]),...(g2?["admitted2"]:[])]){
    for(const [key,v] of Object.entries(vals)){
      add(g,key,v-hi.R);
      if(last) add(g,key+"_motion",(v-last.v[key])-(hi.R-last.R));
    }
  }last={v:vals,R:hi.R,g4}
 }
}
console.log(JSON.stringify({reference_samples:N,admit2,admit4,boundViolations,stats:Object.fromEntries(Object.entries(stats).map(([g,ks])=>[g,Object.fromEntries(Object.entries(ks).map(([k,v])=>[k,{n:v.n,rms:Math.sqrt(v.sq/v.n),max:v.max}]))]))},null,2));
