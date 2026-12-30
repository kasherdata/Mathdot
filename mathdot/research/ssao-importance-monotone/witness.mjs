
const F=Math.fround, cl=x=>Math.max(0,Math.min(1,x));
const sample=Array.from({length:256},(_,i)=>F(i/255));
function trans(i,a,p,mode){
 const x=sample[i];
 const z=mode===0?F(1-F(x*a)):F(1-x*a);
 return F(Math.pow(cl(z),p));
}
function r8(lo,hi){let v=F(Math.pow(cl(F(F(hi-lo)*2)),F(.8)));return Math.round(255*v);}
let intensities=[0,1e-20,.01,.2,.5,1,1.000001,1.5,2,4,8,16,16.01,100,1e20,3.402823466e38];
let powers=[1e-20,.001,.05,.1,.25,.5,.7,1,1.2,2,3,8,16,100,1e20,3.402823466e38];
let result={modes:[],random:[],adverse:[]};
let seed=20261229;function rand(){seed=(Math.imul(seed,1664525)+1013904223)>>>0;return seed;}
for(let mode=0;mode<2;mode++){
 let pairs=0, faults=0, reversals=0, checks=0, mismatch=0, floatMismatch=0, max=0;
 for(let ia of intensities)for(let ip of powers){
   let a=F(ia),p=F(ip),lut=sample.map((_,i)=>trans(i,a,p,mode));
   for(let i=1;i<256;i++){if(lut[i]>lut[i-1])reversals++;}
   for(let i=0;i<256;i++){
     let lo=1,hi=0;
     for(let j=i;j<256;j++){
       lo=Math.min(lo,lut[j]);hi=Math.max(hi,lut[j]);pairs++;
       if(r8(lo,hi)!==r8(lut[j],lut[i]))faults++;
     }
   }
   for(let k=0;k<200;k++){
     let xs=Array.from({length:16},()=>rand()>>>24);
     if(k%4===0)xs.fill(rand()>>>24);
     if(k%4===1){let v=rand()>>>24;xs=xs.map(i=>Math.min(255,v+(i%3)));}
     if(k%4===2){let v=rand()>>>24;xs=xs.map(i=>i%2===0?v:i);}
     let ts=xs.map(i=>lut[i]);
     let lo=Math.min(1,...ts),hi=Math.max(0,...ts);
     let l=lut[Math.max(...xs)],h=lut[Math.min(...xs)];
     checks++;
     if(lo!==l||hi!==h)floatMismatch++;
     let d=Math.abs(r8(lo,hi)-r8(l,h));if(d)mismatch++;max=Math.max(d,max);
   }
 }
 result.modes.push({mode:mode===0?"separate_F32":"fused_affine_F32",pairs,faults,reversals,checks,floatMismatch,mismatch,max});
}
for(let [a,p] of [[-1,1],[1,-1],[1,0],[Infinity,1],[1,NaN]]){
 let xs=[0,1,25,100,200,255], ts=xs.map(i=>trans(i,F(a),F(p),0));
 result.adverse.push({a:String(a),p:String(p),ts:ts.map(String),guard:Number.isFinite(a)&&a>=0&&Number.isFinite(p)&&p>0});
}
console.log(JSON.stringify(result));
