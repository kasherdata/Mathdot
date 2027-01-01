
"use strict";
const EPS=1e-5; let rng=3611;
function random(){rng=(Math.imul(rng,1664525)+1013904223)>>>0;return rng/4294967296}
function update(distance,scale){return !(scale===1?distance<EPS:distance/scale<EPS)}
function gate(L,maxPos,machineEps){return 8*machineEps*(maxPos+2*L)<=EPS*L}
let checks=0,wrong=0,rawDropped=0,unchanged=0,tieExceptions=[];
for(let i=0;i<1000;i++){
 const d=EPS*Math.pow(10,4*random()-2);
 for(const L of [.0001,.001,.005,.01,.1,.9,1]){
  checks++;const expected=update(d,1),actual=update(d*L,L);
  if(expected!==actual)wrong++;
  if(expected&&!update(d*L,1))rawDropped++;
  if(L===1&&actual===expected)unchanged++;
 }
}
for(const L of [.0001,.001,.005,.01,.1,.9,1]){
 const d=EPS; if(update(d,1)!==update(d*L,L))tieExceptions.push(L)
}
const sample={L:.001,link:.00025,theta:.02,displacement:2*.00025*Math.sin(.02/2)};
sample.oldUpdates=update(sample.displacement,1);sample.normalizedUpdates=update(sample.displacement,sample.L);
const gates=[{L:.001,maxPos:.001,machineEps:2**-23},{L:.001,maxPos:1,machineEps:2**-23},{L:.001,maxPos:1e8,machineEps:2**-52}].map(x=>({...x,eligible:gate(x.L,x.maxPos,x.machineEps)}));
const out={checks,wrong,rawDropped,unchanged,tieExceptions,sample,gates};
if(wrong||sample.oldUpdates||!sample.normalizedUpdates||!gates[0].eligible||gates[1].eligible||gates[2].eligible)throw Error("unexpected");
console.log(JSON.stringify(out,null,2));
