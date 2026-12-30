// Original deterministic synthetic model. Node model.js / optional V8 evaluation.
const V=64,P=16,T=12,F=32;
const norm=a=>Math.hypot(...a), add=(a,b)=>a.map((x,k)=>x+b[k]), sub=(a,b)=>a.map((x,k)=>x-b[k]), scale=(a,s)=>a.map(x=>x*s), max=(a,b)=>a.map((x,k)=>Math.max(x,b[k])), zero=()=>[0,0,0];
const angle=(a,b)=>2*Math.asin(Math.min(1,norm(sub(scale(a,1/norm(a)),scale(b,1/norm(b))))/2));
const base=[[0,0,0],[1,0,0],[0,1,0]], skin=[[1.2,.8,1.1],[.88,1.32,.96],[1.2,.8,1.1]], lim=[.00010,.002618,.002618];
const tr=(g,a)=>a.map((x,k)=>x*skin[g][k]); let seed=8092;
function rand(){seed=(Math.imul(seed,1664525)+1013904223)>>>0;return seed/4294967296}
function data(family,t) {
 let arr=[];
 for(let p=0;p<P;p++) {
  let d=[[],[]];
  for(let v=0;v<V;v++){
   let local=family==='local'&&p%T!==t?0:1;
   let a=local*(.01+.025*rand()), theta=local*(.03+.16*rand());
   if(family==='wide'&&p===0&&v===0)theta=2.3;
   let vec=[a*(2*rand()-1),a*(2*rand()-1),a*(2*rand()-1)];
   for(let j=0;j<2;j++){
    let s=j===0?1:-1;
    if(family==='random'&&j===1){s=1;theta=.03+.16*rand();vec=[a*(2*rand()-1),a*(2*rand()-1),a*(2*rand()-1)]}
    let th=s*theta*(j?1+.025*(2*rand()-1):1);
    let pt=scale(vec,s*(j?1+.02*(2*rand()-1):1));
    d[j].push([pt,sub([Math.cos(th),Math.sin(th),0],base[1]),sub([-Math.sin(th),Math.cos(th),0],base[2])]);
   }
  }
  arr.push(...d);
 }
 return arr;
}
function prep(a){
 const m=[1,1,1], b=a.map(col=>col.reduce((q,d)=>max(q,d.map(norm)),zero()));
 const pair=[];
 for(let p=0;p<P;p++){let i=2*p;pair.push(a[i].reduce((q,d,v)=>max(q,d.map((x,k)=>norm(add(x,a[i+1][v][k])))),zero()))}
 for(const col of a)for(const d of col)for(let g=1;g<3;g++)m[g]=Math.min(m[g],1+d[g][g-1]);
 return {m,b,pair};
}
function run(family){
 let count=0, sums=[0,0,0,0], maxerr=[zero(),zero(),zero()], violations=0, refusals=0, sel=[];
 for(let t=0;t<T;t++){
  let a=data(family,t),{m,b,pair}=prep(a);
  for(let f=0;f<F;f++){
   const w=[];
   for(let p=0;p<P;p++){
    let x=.0002+.014*rand(); if(p<2)x=.04+.03*rand();
    let y=family==='opposing'||family==='local'?x*(1+.035*(2*rand()-1)):.0002+.028*rand();
    w.push(x,y)
   }
   if(w.reduce((x,y)=>x+y,0)>1||m[1]<=.1||m[2]<=.1){refusals++;continue}
   const cap=[lim[0]/1.2,2*m[1]*Math.sin(lim[1]/2)/1.5,2*m[2]*Math.sin(lim[2]/2)/1.5];
   const cost=x=>Math.max(...x.map((z,g)=>z/cap[g]));
   const single=b.map((x,i)=>cost(scale(x,w[i])));
   const candidates=single.map((c,i)=>({idx:[i],c}));
   const paired=[];
   for(let p=0;p<P;p++){
    let i=2*p,j=i+1, mn=Math.min(w[i],w[j]), dom=w[i]>w[j]?i:j;
    let c=cost(add(scale(pair[p],mn),scale(b[dom],Math.abs(w[i]-w[j]))));
    paired.push({idx:[i,j],c});
   }
   // Strong ordinary scalar-budget single sorting; disjoint pair alternatives greedily choose per omitted column.
   const select=(opts)=>{let sum=0,omit=new Set;for(let o of opts.sort((a,b)=>a.c/a.idx.length-b.c/b.idx.length)){if(sum+o.c<=1&&o.idx.every(i=>!omit.has(i))){sum+=o.c;o.idx.forEach(i=>omit.add(i))}}return [omit,sum]};
   let ordinary=select([...candidates]), mixed=select([...candidates,...paired]);
   if(mixed[0].size<ordinary[0].size)mixed=ordinary; // never lose modeled fetch reduction
   const opts=[ordinary,mixed], naive=new Set(w.map((x,i)=>x<.002?i:-1).filter(i=>i>=0));
   sums[0]+=w.length;sums[1]+=ordinary[0].size;sums[2]+=mixed[0].size;sums[3]+=naive.size; count++;
   for(let v=0;v<V;v++){
    const full=base.map((x,g)=>tr(g,w.reduce((z,s,i)=>add(z,scale(a[i][v][g],s)),x)));
    for(let k=0;k<3;k++){
     let omit=k===2?naive:opts[k][0];
     let est=base.map((x,g)=>tr(g,w.reduce((z,s,i)=>omit.has(i)?z:add(z,scale(a[i][v][g],s)),x)));
     let err=[norm(sub(full[0],est[0])),angle(full[1],est[1]),angle(full[2],est[2])];maxerr[k]=max(maxerr[k],err);
     if(k<2&&err.some((x,g)=>x>lim[g]+1e-12))violations++;
    }
   }
  }
 }
 return {family,count,refusals,fullColumns:sums[0],singleOmitted:sums[1],pairedOmitted:sums[2],uncertifiedWeightThresholdOmitted:sums[3],maxerr,violations,metadataBytesPerTile:12*(3*P)+8,fullBytesPerTile:20*V*2*P};
}
const result=['opposing','random','local','wide'].map(run); if(typeof console!=='undefined')console.log(JSON.stringify(result,null,2));
