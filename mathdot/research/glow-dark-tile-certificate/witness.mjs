// Numeric kernel/order benchmark against MIT-licensed Godot/Mathdot copy.glsl; see pinned source and repository LICENSE in README.md.
// Glow first-pass dark-tile certificate, CPU source-shaped F32.
const f=Math.fround, a=(x,y)=>f(f(x)+f(y)), m=(x,y)=>f(f(x)*f(y)), d=(x,y)=>f(f(x)/f(y));
const dot=(x,y)=>a(a(m(x[0],y[0]),m(x[1],y[1])),m(x[2],y[2]));
const K=[.2024,.1790,.1240,.0672,.0285].map(f), offsets=[0,1,2,3,-1,-2,-3,4,-4];
const rgba=()=>[0,0,0,0], CLAMP=x=>f(Math.max(0,Math.min(1,x)));
function baseline(tile,p){
 let k=[.299,.587,.114].map(v=>d(v,Math.max(p.cap,6))),raw=tile.map(c=>{let den=a(1,dot(c,k));return c.map(v=>d(v,den))});
 let h=Array.from({length:16*8},rgba);
 for(let y=0;y<16;y++)for(let x=0;x<8;x++){let v=h[y*8+x];for(let j of offsets){let c=raw[y*16+x+4+j],w=K[Math.abs(j)];for(let r=0;r<4;r++)v[r]=a(v[r],m(c[r],w))}}
 let output=[];
 for(let y=0;y<8;y++)for(let x=0;x<8;x++){
  let c=rgba();for(let j of offsets){let v=h[(y+4+j)*8+x],w=K[Math.abs(j)];for(let r=0;r<4;r++)c[r]=a(c[r],m(v[r],w))}
  let den=a(1,-dot(c,k));c=c.map(v=>m(m(d(v,den),p.strength),p.exposure));
  let max=Math.max(c[0],c[1],c[2]),t=CLAMP(d(a(max,-p.threshold),a(a(p.threshold,p.scale),-p.threshold)));
  let feedback=Math.max(m(m(t,t),a(3,-m(2,t))),p.bloom);
  output.push(c.map(v=>f(Math.min(m(v,feedback),p.cap))));
 }
 return output;
}
function gate(tile,p,strict=true){
 // bounded, finite ordinary first-pass no-auto-exposure domain only
 if(p.auto||![p.strength,p.exposure,p.threshold].every(v=>Number.isFinite(v)&&v>=2**-10&&v<=2**10)||p.bloom!==0||!Number.isFinite(p.cap)||p.cap<6||!Number.isFinite(p.scale)||p.scale<=0||a(p.threshold,p.scale)<=p.threshold)return false;
 let mx=0;for(let c of tile){if(!c.every(v=>Number.isFinite(v)&&v>=0&&v<=1))return false;mx=Math.max(mx,c[0],c[1],c[2])}
 let G=p.strength*p.exposure;
 // Two simple conservative guards: first one 2x margin, second uses denominator bound.
 let cut=strict?Math.min(1,p.threshold/(1.02*G+1.02*p.threshold/6)):Math.min(1,p.threshold/(2*G));
 return mx<=cut;
}
let state=123456789;const RNG=()=>{state=(Math.imul(1664525,state)+1013904223)>>>0;return state/2**32};
const tiles=['darkHall','brightWindow','mixedHall','denseEmissive','daylight','gradientThreshold','negativeHDR','nonfiniteControl'];
const reports={};
function make(type,i,held,p){
 let tile=[],l=Math.max(0,Math.min(.95,(held?.15:.08)+(i%9)*.085)),cx=(i*7)%16,cy=(i*11)%16;
 for(let y=0;y<16;y++)for(let x=0;x<16;x++){
  let b=l*(.65+.35*RNG()),rgb=[b,b*.8,b*.61],alpha=1;
  switch(type){
  case 'darkHall':break;
  case 'brightWindow':if(i%5===0&&x>=cx-2&&x<=cx+2)rgb=[3,2.7,1.6];break;
  case 'mixedHall':if(i%4===0&&Math.abs(x-cx)+Math.abs(y-cy)<3)rgb=[8,.4,.1];else if(i%7===0)rgb=rgb.map(v=>v*2.1);break;
  case 'denseEmissive':if((x+y+i)%11===0)rgb=[5,1,3];break;
  case 'daylight':rgb=rgb.map(v=>.8+2.7*v);break;
  case 'gradientThreshold':{let G=p.strength*p.exposure,cut=Math.min(1,p.threshold/(1.02*G+1.02*p.threshold/6)),z=cut*(.88+(i%17)*.015);rgb=[z,z*(.3+.7*RNG()),z*(.2+.8*RNG())];break}
  case 'negativeHDR':if(x===0&&y===0)rgb=[-1/.299,0,0];break;
  case 'nonfiniteControl':if(x===3&&y===1)rgb=[Infinity,0,.3];if(x===5&&y===2)alpha=NaN;break;
  }
  tile.push([...rgb.map(f),f(alpha)]);
 }
 return tile;
}
function convexGate(tile,p){if(p.auto||![p.strength,p.exposure,p.threshold].every(v=>Number.isFinite(v)&&v>=2**-10&&v<=2**10)||p.bloom!==0||!Number.isFinite(p.cap)||p.cap<6||p.cap>1024||!Number.isFinite(p.scale)||p.scale<=0||a(p.threshold,p.scale)<=p.threshold)return false;let mx=0;for(let c of tile){if(!c.every(v=>Number.isFinite(v)&&v>=0&&v<=1))return false;mx=Math.max(mx,c[0],c[1],c[2])}if(mx!==0&&mx<2**-20)return false;return mx<=Math.min(1,p.threshold/(1.002*p.strength*p.exposure))}
function compare(tile,p,r){
 if(p.auto){r.refusedAuto++;return}
 let convex=convexGate(tile,p),cert=gate(tile,p,true),half=gate(tile,p,false),out=baseline(tile,p),allzero=out.every(v=>v.every(x=>x===0)),finite=out.every(v=>v.every(Number.isFinite));
 r.convex=(r.convex||0)+(convex?1:0);r.falseConvex=(r.falseConvex||0)+(convex&&!allzero?1:0);r.tiles++;r.zero+=allzero?1:0;r.nonfinite+=finite?0:1;r.cert+=cert?1:0;r.half+=half?1:0;r.falseCert+=cert&&!allzero?1:0;r.falseHalf+=half&&!allzero?1:0;r.maxSkipped=cert?Math.max(r.maxSkipped,...out.flat().map(Math.abs)):r.maxSkipped;
}
for(let held of [false,true])for(let t of tiles){
 let r={tiles:0,zero:0,nonfinite:0,cert:0,half:0,falseCert:0,falseHalf:0,maxSkipped:0,refusedAuto:0};
 for(let i=0;i<160;i++){let p={strength:held?f([.6,1,1.5][i%3]):1,exposure:held?f([1,.8,1.4][i%3]):1,threshold:held?f([.7,1,1.3][i%3]):1,scale:2,cap:held?6:12,bloom:0,auto:false};compare(make(t,i,held,p),p,r)}
 reports[(held?'holdout':'initial')+'-'+t]=r;
}
let edge={tiles:0,zero:0,nonfinite:0,cert:0,half:0,falseCert:0,falseHalf:0,maxSkipped:0,refusedAuto:0};
for(let i=0;i<600;i++){let p={strength:f(2**(-8+16*RNG())),exposure:f(2**(-8+16*RNG())),threshold:f(2**(-8+16*RNG())),scale:f(.01+3*RNG()),cap:f(6+16*RNG()),bloom:i%9===0?.1:0,auto:i%13===0};
 let G=p.strength*p.exposure,cut=Math.min(1,p.threshold/(1.02*G+1.02*p.threshold/6));let tile=Array.from({length:256},()=>{let z=f(Math.min(1,p.threshold/(1.002*G))*(.95+.01*(i%11))*(.99995+.00005*RNG()));return [z,f(z*RNG()),f(z*RNG()),1]});compare(tile,p,edge)
}
reports['adversarialParamsAndCutoff']=edge;
console.log(JSON.stringify({kernelSum:K[0]+2*K.slice(1).reduce((a,b)=>a+b,0),reports},null,2));
