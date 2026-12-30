
function run(){
const F=Math.fround,mul=(a,b)=>F(F(a)*F(b)),add=(a,b)=>F(F(a)+F(b)),div=(a,b)=>F(F(a)/F(b)),clamp=(x,a,b)=>Math.max(a,Math.min(b,x)),WGT=[F(.299),F(.587),F(.114)],W=64,H=40;
let seed=71681;const rnd=()=>((seed=(Math.imul(seed,1664525)+1013904223)>>>0)/4294967296),arr=(n,f)=>Array.from({length:n},(_,i)=>f(i));
function half(v){if(!Number.isFinite(v)||v===0)return v;let a=Math.abs(v);if(a>=65520)return Math.sign(v)*Infinity;let step=a<2**-14?2**-24:2**(Math.floor(Math.log2(a))-10),q=a/step,f=Math.floor(q),r=q-f,z=r>.5?f+1:r<.5?f:f%2?f+1:f;return Math.sign(v)*z*step}
function luma(c,f32=true){return f32?add(add(mul(c[0],WGT[0]),mul(c[1],WGT[1])),mul(c[2],WGT[2])):.299*c[0]+.587*c[1]+.114*c[2]}
function gauge(c,mode,f32=true){let l=luma(c,f32),a=Math.abs(l),m=Math.max(...c.map(Math.abs));if(mode==="native"||mode==="drop"||mode==="clamp")return l;if(mode==="sym")return a;if(mode==="maxabs")return m;let b=mode==="hyb16"?1/16:mode==="hyb32"?1/32:mode==="hyb64"?1/64:1/256;return Math.max(a,f32?mul(b,m):b*m)}
function compress(c,mode,f32=true){let x=c.slice();if(mode==="drop"&&luma(x,f32)<0)x=[0,0,0];if(mode==="clamp")x=x.map(z=>Math.max(0,z));let g=gauge(x,mode,f32);return x.map(z=>f32?div(z,add(1,g)):z/(1+g))}
function accumulate(taps,mode,f32=true){let c=[0,0,0],w=0;for(let t of taps){let a=compress(t.c,mode,f32);w=f32?add(w,t.w):w+t.w;for(let k=0;k<3;k++)c[k]=f32?add(c[k],mul(mul(mul(a[k],t.o),t.w),t.r)):c[k]+a[k]*t.o*t.w*t.r;}return {c,w}}
function solve(taps,mode,adaptive,intensity,f32=true){
 let z;if(adaptive){let a=accumulate(taps.slice(0,10),mode,f32),b=accumulate(taps.slice(10),mode,f32),ww=Math.round(clamp(a.w/20,0,1)*255)/255*20,y=a.c.map(c=>half(f32?div(c,a.w):c/a.w));z={c:b.c.map((v,k)=>f32?add(mul(y[k],ww),v):y[k]*ww+v),w:f32?add(ww,b.w):ww+b.w,base:y,baseGauge:gauge(y,mode,f32)};}else z=accumulate(taps,mode,f32);
 let y=z.c.map(c=>f32?div(c,z.w):c/z.w),g=gauge(y,mode,f32),den=f32?add(1,-g):1-g,o=y.map(v=>f32?mul(div(v,den),intensity):v/den*intensity),packed=o.map(half);
 return {y,g,den,o,packed,baseGauge:z.baseGauge};
}
const modes=["native","drop","clamp","sym","maxabs","hyb16","hyb32","hyb64","hyb256"];
const wpat=[1.5,1.5,1.5,1.5,1.11,1.11,1.09,1.09,1.25,1.25,.67,.67,.71,.71,.61,.61,.64,.64,.6,.6,.6,.6,.79,.79,.64,.64,.6,.6,.63,.63,.61,.61];
function gen(kind,i){let n=i%2?24:32,ts=[];for(let j=0;j<n;j++){let c;
  if(kind==="positive"){let a=2**(-12+27*rnd());c=arr(3,()=>a*rnd())}
  else if(kind==="negative"){let a=-(.1+2*rnd());c=arr(3,()=>a*(.6+.8*rnd()))}
  else if(kind==="near_pole"){let a=-1+(j%4===0?0:2**(-10-Math.floor(12*rnd()))*(rnd()<.5?-1:1));c=[a,a,a]}
  else if(kind==="signed_positive"){let a=2**(-6+16*rnd());c=[a*(.2+rnd()),a*(.4+rnd()),-a*rnd()*.6]}
  else if(kind==="cancel"){let a=2**(5+10*rnd()),r=a*(rnd()<.5?-1:1),g=-.299/.587*r+(2*rnd()-1)*.1;c=[r,g,0]}
  else if(kind==="mixed"){let a=2**(-5+15*rnd()),sg=rnd()<.35?-1:1;c=arr(3,()=>a*sg*(.1+rnd()))}
  else if(kind==="force_half"){let a=30000+30000*rnd(),r=a*(rnd()<.5?-1:1),g=-.299/.587*r+.7;c=[r,g,0]}
  else c=[1,1,1];
  c=c.map(v=>half(clamp(v,-65504,65504)));let w=F(wpat[j%wpat.length]*(.2+.8*rnd())),o=F(kind==="force_half"?.95:Math.max(0,.95*rnd())),r=F(kind==="force_half"?1:.2+.8*rnd());ts.push({c,w,o,r});
 }
 return ts;
}
let results={},positiveParity={},hybridBoundBad=0,finiteOutputBad=0;
for(let kind of ["positive","negative","near_pole","signed_positive","cancel","mixed","force_half"]){let group=Object.fromEntries(modes.map(m=>[m,{n:0,nonfinite:0,halfOverflow:0,nonpositiveDen:0,minDen:Infinity,maxAbs:0,maxGauge:0,maxBaseGauge:0,rmsToSym:0,rmsToRaw:0,positiveParity:0,rmsN:0,changedSigned:0}]));
 for(let i=0;i<2400;i++){let ts=gen(kind,i),adaptive=i%3===0,intensity=i%5===0?16:i%2===0?1:3,ref=solve(ts,"sym",false,1,false),raw=arr(3,k=>ts.reduce((s,t)=>s+t.c[k]*t.w*t.o*t.r,0)/ts.reduce((s,t)=>s+t.w,0)),native=solve(ts,"native",adaptive,intensity);
 for(let m of modes){let q=solve(ts,m,adaptive,intensity),st=group[m];st.n++;if(q.o.some(z=>!Number.isFinite(z)))st.nonfinite++;if(q.packed.some(z=>!Number.isFinite(z)))st.halfOverflow++;if(!(q.den>0)&&Number.isFinite(q.den))st.nonpositiveDen++;if(Number.isFinite(q.den))st.minDen=Math.min(st.minDen,q.den);st.maxAbs=Math.max(st.maxAbs,...q.o.filter(Number.isFinite).map(Math.abs));if(Number.isFinite(q.g))st.maxGauge=Math.max(st.maxGauge,q.g);if(q.baseGauge!==undefined&&Number.isFinite(q.baseGauge))st.maxBaseGauge=Math.max(st.maxBaseGauge,q.baseGauge);
  if(kind==="positive"&&m!=="maxabs"&&q.o.every((v,k)=>Object.is(v,native.o[k])))st.positiveParity++;
  if(kind==="signed_positive"&&q.o.some((v,k)=>v!==native.o[k]))st.changedSigned++;
  if(q.o.every(Number.isFinite)&&ref.o.every(Number.isFinite)){for(let k=0;k<3;k++){st.rmsToSym+=(q.o[k]/intensity-ref.o[k])**2;st.rmsToRaw+=(q.o[k]/intensity-raw[k])**2;st.rmsN++;}}
  if(m.startsWith("hyb")&&m!=="hyb256"){let beta=m==="hyb16"?1/16:m==="hyb32"?1/32:1/64,lim=.95+.95/(2048*beta)+1e-5;if(q.g>lim||q.baseGauge>lim)hybridBoundBad++;if(q.packed.some(z=>!Number.isFinite(z)))finiteOutputBad++;}
 }
 }
 for(let st of Object.values(group)){st.rmsToSym=Math.sqrt(st.rmsToSym/st.rmsN);st.rmsToRaw=Math.sqrt(st.rmsToRaw/st.rmsN);}
 results[kind]=group;
}
 // Exact near pole with finite half samples and actual F32 luma.
let pole=[];for(let c of [[-1,-1,-1],[-1.0009765625,-1.0009765625,-1.0009765625],[-.99951171875,-.99951171875,-.99951171875],[60000,half(-.299/.587*60000),0],[1,1,-1]]){let ts=arr(10,()=>({c,w:1,o:.8,r:1}));pole.push({c,luma:luma(c),out:Object.fromEntries(modes.map(m=>[m,solve(ts,m,true,1)]))});}
 // Offline receiver patch diagnostic, not native geometry. Previous signed HDR pattern feeds local tap neighborhood.
 function sample(x,y){let c=[.17+.1*Math.sin(x*.2),.22+.1*Math.cos(y*.18),.32];if(x>10&&x<27&&y>8&&y<33){let t=-1+.025*Math.sin(x*1.6+y*.7);c=[t,t,t]}if(x>31&&x<47&&y>8&&y<33){let z=150*Math.sin(x*.6+y*.1);c=[z,-.299/.587*z+.04,0]}if(x>48&&y>10&&y<32){let t=(x-48)*.6;c=[t,.3*t,.1*t]}return c.map(half)}
 const drawModes=["native","drop","clamp","sym","hyb16","hyb32","hyb64","maxabs"];
 let images=Object.fromEntries(drawModes.map(m=>[m,[]])),pixelNaN={};
 for(let y=0;y<H;y++)for(let x=0;x<W;x++){let ts=arr(24,j=>{let a=j*2.4,rad=1.7*Math.sqrt((j+.5)/24),c=sample(clamp(x+rad*Math.cos(a),0,W-1),clamp(y+rad*Math.sin(a),0,H-1));return {c,w:1,o:.82,r:1}});for(let m of drawModes){let q=solve(ts,m,false,1),c=q.packed;if(c.some(z=>!Number.isFinite(z))){pixelNaN[m]=(pixelNaN[m]||0)+1;images[m].push([255,0,255]);}else{let v=c.map((z,k)=>Math.max(0,[.30,.40,.5][k]+z*.55));images[m].push(v.map(z=>Math.round(255*Math.sqrt(z/(1+z)))))}}}
let stress={};for(let [mode,beta] of [["hyb16",1/16],["hyb32",1/32],["hyb64",1/64],["hyb256",1/256]]){let maxG=0,bad=0,witness=null;for(let i=0;i<60000;i++){let cr=30000+35500*rnd(),cb=cr*(.2+.8*rnd()),target=beta*cr*(.98+.04*rnd()),cg=(target-.299*cr-.114*cb)/.587,c=[cr,cg,cb].map(half),x=compress(c,mode),y=x.map(v=>half(mul(v,.95))),g=gauge(y,mode);if(g>maxG){maxG=g;witness={c,l:luma(c),unpacked:x.map(v=>mul(v,.95)),packed:y,g}}if(g>=1)bad++;}stress[mode]={n:60000,maxG,bad,witness,theoreticalUpper:.95+.95/(2048*beta)};}
return {results,hybridBoundBad,finiteOutputBad,pole,W,H,drawModes,images,pixelNaN,stress};
}
const result=run(),{images,...metrics}=result;if(result.hybridBoundBad||result.finiteOutputBad||result.results.positive.hyb32.positiveParity!==2400||result.stress.hyb32.bad)throw Error("unexpected hybrid gauge discrepancy");console.log(JSON.stringify(metrics,null,2));if(process.argv.includes("--filmstrip")){const fs=await import("node:fs"),W=result.W,H=result.H;let out='<svg xmlns="http://www.w3.org/2000/svg" width="1200" height="480" viewBox="0 0 272 112"><rect width="272" height="112" fill="#16191f"/>';for(let j=0;j<result.drawModes.length;j++){let k=result.drawModes[j],ox=(j%4)*68+2,oy=Math.floor(j/4)*56+10;out+='<text x="'+ox+'" y="'+(oy-3)+'" font-family="monospace" font-size="3" fill="white">'+k+'</text><g shape-rendering="crispEdges" transform="translate('+ox+' '+oy+')">';let paths=new Map();for(let i=0;i<images[k].length;i++){let c=images[k][i].map(z=>z.toString(16).padStart(2,"0")).join(""),d="M"+(i%W)+","+Math.floor(i/W)+"h1v1h-1z";paths.set(c,(paths.get(c)||"")+d)}for(let [c,p] of paths)out+='<path fill="#'+c+'" d="'+p+'"/>';out+='</g>'}out+='</svg>';fs.writeFileSync("filmstrip.svg",out);}
