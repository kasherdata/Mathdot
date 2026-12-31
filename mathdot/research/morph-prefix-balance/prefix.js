// Offline static reorder of simultaneous signed morph displacement contributions.
// No sequential constraint/physics changes. FP32 product then FP32 sum.
const N=64, TRAIN=8, f=Math.fround, buf=new ArrayBuffer(4), v=new DataView(buf);
function integer32(x){v.setFloat32(0,x,true);let bits=v.getUint32(0,true),e=(bits>>>23)&255,m=BigInt(bits&0x7fffff),s=bits>>>31?-1n:1n;
 if(e===255)throw Error("nonfinite");
 if(e===0)return s*m;
 return s*((m|0x800000n)<<BigInt(e-1));}
function rng(seed){let x=seed|0;return()=>{x^=x<<13;x^=x>>>17;x^=x<<5;return(x>>>0)/4294967296}}
function make(seed,family){
 let r=rng(seed),d=[];
 for(let i=0;i<N/2;i++){
  let scale=family==="wide"?10**(-5+10*r()):.05+.95*r(),a=Array.from({length:3},()=>f(scale*(2*r()-1)));
  if(family==="positive")a=a.map(Math.abs);
  d.push(a);
 }
 for(let i=0;i<N/2;i++){
  let a=d[i];d.push(a.map(x=>f((family==="positive"?1:-1)*x*(.999+.002*r()))));
 }
 // Author ordering puts adverse opposite pairs far apart. Positive controls no cancellation.
 return d
}
function weights(seed,family,train){
 let r=rng(seed),w=Array.from({length:N/2},()=>f(.01+.99*r()));
 for(let i=0;i<N/2;i++){
  let a=w[i];
  w.push(f(family==="shift"&&!train?.01+.99*r():Math.max(0,Math.min(1,a+(.02*r()-.01)))));
 }
 return w
}
function orderFit(d,ws){
 // Center vector at each trained pose to make exact-real sum zero.
 let vec=d.map((q,i)=>ws.flatMap(w=>q.map(x=>x*w[i]))),D=vec[0].length;
 let mean=Array.from({length:D},(_,j)=>vec.reduce((s,q)=>s+q[j],0)/N);
 vec=vec.map(q=>q.map((x,j)=>x-mean[j]));
 let rem=Array.from({length:N},(_,i)=>i),sum=Array(D).fill(0),out=[];
 while(rem.length){let best=0,val=Infinity;
  for(let k=0;k<rem.length;k++){let q=vec[rem[k]],cost=0;for(let j=0;j<D;j++){let x=sum[j]+q[j];cost+=x*x}if(cost<val){val=cost;best=k}}
  let i=rem.splice(best,1)[0];out.push(i);for(let j=0;j<D;j++)sum[j]+=vec[i][j]
 }
 return out
}
function oppositeOrder(d){
 let rem=Array.from({length:N},(_,i)=>i),out=[];
 while(rem.length){let i=rem.shift(),best=0,val=Infinity;for(let k=0;k<rem.length;k++){let a=d[i],b=d[rem[k]],s=Math.hypot(...a.map((x,j)=>x+b[j]));if(s<val){val=s;best=k}}
  out.push(i,rem.splice(best,1)[0])
 }
 return out
}
function seq(a,ord){let s=0,m=0;for(let i of ord){s=f(s+a[i]);m=Math.max(m,Math.abs(s))}return [s,m]}
function pair(a){let x=a.slice();while(x.length>1){let y=[];for(let i=0;i<x.length;i+=2)y.push(i+1<x.length?f(x[i]+x[i+1]):x[i]);x=y}return x[0]}
function kahan(a){let s=0,c=0;for(let x of a){let y=f(x-c),t=f(s+y);c=f(f(t-s)-y);s=t}return s}
function neumaier(a){let s=0,c=0;for(let x of a){let t=f(s+x);c=f(c+(Math.abs(s)>=Math.abs(x)?f(f(s-t)+x):f(f(x-t)+s)));s=t}return f(s+c)}
function err(x,exact,exponent){return Number((integer32(x)<<BigInt(exponent-149))-exact)*2**(-exponent)}
function test(){
 let out=[];
 const names=["original","static_norm","opposite","fitted","pairwise","kahan","neumaier"];
 for(const family of ["balanced","wide","positive","shift"]){
  let stats=Object.fromEntries(names.map(k=>[k,{roundAbs:0,realAbs:0,maxRound:0,maxReal:0,exactRound:0,prefix:0}]));
  let cases=0,fittedWins=0,fittedLoses=0,fitVsPairWins=0,fitVsPairLoses=0;
  for(let seed=1;seed<=30;seed++){
   let d=make(seed*2219,family),train=Array.from({length:TRAIN},(_,j)=>weights(seed*9001+j,family,true)),ord=orderFit(d,train);
   if(new Set(ord).size!==N)throw Error("permutation");
   let opposite=oppositeOrder(d),ordinary=Array.from({length:N},(_,i)=>i),norm=ordinary.slice().sort((a,b)=>Math.hypot(...d[a])-Math.hypot(...d[b]));
   for(let p=0;p<32;p++){
    let w=weights(0x12345+seed*8191+p*271, family,false);
    for(let j=0;j<3;j++){
     let a=d.map((q,i)=>f(q[j]*w[i]));
     let round=a.reduce((s,x)=>s+integer32(x),0n),exact=d.reduce((s,q,i)=>s+integer32(q[j])*integer32(w[i]),0n);
     let vals={original:seq(a,ordinary),static_norm:seq(a,norm),opposite:seq(a,opposite),fitted:seq(a,ord),pairwise:[pair(a),0],kahan:[kahan(a),0],neumaier:[neumaier(a),0]};
     let errs={};
     for(let name of names){let [res,pref]=vals[name],e1=Math.abs(err(res,round,149)),e2=Math.abs(err(res,exact,298)),s=stats[name];
      s.roundAbs+=e1;s.realAbs+=e2;s.maxRound=Math.max(s.maxRound,e1);s.maxReal=Math.max(s.maxReal,e2);s.exactRound+=e1===0;s.prefix+=pref;errs[name]=e1
     }
     fittedWins+=errs.fitted<errs.original;fittedLoses+=errs.fitted>errs.original;fitVsPairWins+=errs.fitted<errs.pairwise;fitVsPairLoses+=errs.fitted>errs.pairwise;cases++;
    }
   }
  }
  out.push({family,cases,fittedWins,fittedLoses,fitVsPairWins,fitVsPairLoses,stats})
 }
 return out
}
console.log(JSON.stringify(test(),null,2));
