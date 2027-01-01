// Periodic material-mean quadrature. Known authored class envelope, hidden field coefficients.
// Frequency envelope defines expected-power model, not actual unknown material guarantee.
const K=16, NS=[16,32,64], TAU=2*Math.PI;
function rng(seed){let x=seed|0;return()=>{x^=x<<13;x^=x>>>17;x^=x<<5;return(x>>>0)/4294967296}}
function gcd(a,b){while(b){[a,b]=[b,a%b]}return a}
function freqs(){let out=[];for(let x=0;x<=K;x++)for(let y=-K;y<=K;y++)if(x>0||x===0&&y>0)out.push([x,y]);return out}
const F=freqs();
function varianceWeight(k,a,s1,s2){let [x,y]=k,c=Math.cos(a),s=Math.sin(a),u=c*x+s*y,v=-s*x+c*y;return Math.exp(-.5*((u/s1)**2+(v/s2)**2))}
function envelope(a,s1,s2){return F.map(k=>varianceWeight(k,a,s1,s2))}
function alias(k,n,z){return (k[0]+z*k[1])%n===0}
function score(W,n,z){return F.reduce((s,k,i)=>s+(alias(k,n,z)?W[i]:0),0)}
function best(n,weights){
 let all=[];for(let z=1;z<n;z++)if(gcd(z,n)===1){let costs=weights.map(w=>score(w,n,z));all.push({z,score:Math.max(...costs),costs})}
 all.sort((a,b)=>a.score-b.score||a.z-b.z);return all[0]
}
function radical(i){let v=0,f=.5;while(i){v+=(i&1)*f;i>>=1;f*=.5}return v}
function points(n,z,kind){
 if(kind==="lattice")return Array.from({length:n},(_,i)=>[i/n,(i*z%n)/n]);
 if(kind==="hammersley")return Array.from({length:n},(_,i)=>[i/n,radical(i)]);
 // Balanced equal-budget rectangular grid; shape independent of material.
 let a=2**Math.floor(Math.log2(n)/2),b=n/a;
 return Array.from({length:n},(_,i)=>[(i%a)/a,Math.floor(i/a)/b])
}
function response(P,k){
 let re=0,im=0;
 for(const p of P){let ph=TAU*(k[0]*p[0]+k[1]*p[1]);re+=Math.cos(ph);im+=Math.sin(ph)}
 return (re*re+im*im)/(P.length**2);
}
function intervalWeights(a,s1,s2){
 return F.map(([x,y])=>{
  let phi=Math.atan2(y,x),angles=[a-.08,a+.08];
  for(let j=-4;j<=4;j++){let th=phi+j*Math.PI/2;if(th>=a-.08&&th<=a+.08)angles.push(th)}
  let vals=angles.map(th=>{let u=Math.cos(th)*x+Math.sin(th)*y,v=-Math.sin(th)*x+Math.cos(th)*y;return (u/s1)**2+(v/s2)**2});
  return [.25*Math.exp(-.5*Math.max(...vals)/(.85**2)),2.25*Math.exp(-.5*Math.min(...vals)/(1.15**2))];
 })
}
function robust(n,g,box){
 let choices=[];
 for(let z=1;z<n;z++)if(gcd(z,n)===1){
  let upper=0;
  for(let i=0;i<F.length;i++){let a=alias(F[i],n,z),b=alias(F[i],n,g);if(a&&!b)upper+=box[i][1];if(b&&!a)upper-=box[i][0]}
  choices.push({z,upper});
 }
 choices.sort((a,b)=>a.upper-b.upper||a.z-b.z);
 return choices[0]
}
function test(){
 const out=[];
 for(let n of NS)for(let fam of ["iso","long_x","diagonal","long_y","broad","mismatch"]){
  let a=fam==="diagonal"?Math.PI/4:fam==="long_y"?Math.PI/2:0,s1=fam==="iso"?3:fam==="broad"?6:7,s2=fam==="iso"?3:fam==="broad"?4:1;
  let weights=[-.08,0,.08].map(d=>envelope(a+d,s1,s2));
  const generic=best(n,[envelope(0,3,3),envelope(0,6,6)]),special=best(n,weights);
  const gScore=Math.max(...weights.map(w=>score(w,n,generic.z))),box=intervalWeights(a,s1,s2),bound=robust(n,generic.z,box),gate=fam!=="mismatch"&&bound.upper< -1e-10;
  let z=gate?bound.z:generic.z;
  let ps={generic:points(n,generic.z,"lattice"),selected:points(n,z,"lattice"),hammersley:points(n,0,"hammersley"),grid:points(n,0,"grid")};
  let resp=Object.fromEntries(Object.entries(ps).map(([k,P])=>[k,F.map(f=>response(P,f))]));
  let maxResidual=0;
  for(let name of ["generic","selected"]){let zz=name==="generic"?generic.z:z;
   for(let i=0;i<F.length;i++)maxResidual=Math.max(maxResidual,Math.abs(resp[name][i]-(alias(F[i],n,zz)?1:0)))}
  const agg={n,fam,gate,z,generic:generic.z,predictedRatio:special.score/gScore,robustBound:bound.upper,maxResidual,fields:48,stats:{}};
  for(let name of Object.keys(ps))agg.stats[name]={variance:0,empirical:0,count:0,worst:0};
  for(let seed=0;seed<48;seed++){
   let r=rng(7123+seed*231),angle=a+(r()-.5)*.16;
   if(fam==="mismatch")angle=Math.PI/2+.4*r();
   let sigma1=s1*(.85+.3*r()),sigma2=s2*(.85+.3*r());
   // Random independently phased finite Fourier field; selector uses only family envelope.
   let modes=F.map((k,i)=>({k,a:Math.sqrt(varianceWeight(k,angle,sigma1,sigma2))*(.5+r()),p:TAU*r()}));
   if(fam!=="mismatch")for(let j=0;j<modes.length;j++){let p=modes[j].a**2;if(p<box[j][0]-1e-12||p>box[j][1]+1e-12)throw Error("power outside box")}
   // Shift integration variance exactly half the summed amplitude squares times squared response.
   for(let name of Object.keys(ps)){
    let v=modes.reduce((s,q,i)=>s+.5*q.a*q.a*resp[name][i],0);
    agg.stats[name].variance+=v;agg.stats[name].worst=Math.max(agg.stats[name].worst,v);
   }
   // Direct independent black-box sampling on six fields and 16 shifted rules.
   if(seed<6)for(let j=0;j<16;j++){
    let sx=r(),sy=r();
    for(let name of Object.keys(ps)){
     let est=0;
     for(let p of ps[name]){let v=0;for(let q of modes){v+=q.a*Math.cos(TAU*(q.k[0]*(p[0]+sx)+q.k[1]*(p[1]+sy))+q.p)}est+=v/ps[name].length}
     agg.stats[name].empirical+=est*est;agg.stats[name].count++;
    }
   }
  }
  out.push(agg)
 }
 return out
}
console.log(JSON.stringify(test(),null,2));
