const F=Math.fround,cl=(x,a,b)=>Math.min(Math.max(x,a),b);
function weights(lod,M){let l=Math.min(Math.max(Math.floor(lod),0),F(M-1));let h=Math.min(Math.max(Math.floor(F(lod+1)),1),M);let blend=F(h-cl(lod,F(h-1),h));return [l,h,blend];}
const mix=(a,b,t)=>F(F(a*F(1-t))+F(b*t));
const mixDiff=(a,b,t)=>F(a+F(F(b-a)*t));
let state=0x61907;const rnd=()=>{state=(Math.imul(state,1664525)+1013904223)>>>0;return (state>>>8)/16777216;};
function read(lv,L,bias=0,nearest=false,q=0){let t=cl(F(L+bias),0,lv.length-1);if(nearest)return lv[Math.round(t)];let a=Math.floor(t);let frac=F(t-a);if(q)frac=Math.round(frac*q)/q;return mix(lv[a],lv[Math.min(a+1,lv.length-1)],frac);}
function runCase(lod,M,lv){let [l,h,t]=weights(lod,M),a=read(lv,h),b=read(lv,l),base=mix(a,b,t);let cand=t===0?a:t===1?b:mix(a,b,t);return {base,cand,a,b,t,l,h};}
let stats={tests:0,endpoint:0,zero:0,one:0,exactMismatch:0,altMixMismatch:0,altMixMax:0,invalid:0};
for(let i=0;i<200000;i++){
 let M=i%9-1,lod=F((rnd()-.2)*15),lv=Array.from({length:8},(_,k)=>F(k%3===0?Math.round(rnd()*255)/255:k%3===1?rnd()*2**-Math.floor(rnd()*20):rnd()));
 if(i%7===0)lod=F(Math.round(lod));if(i%11===0)lod=F(M+((i%2===0)?-1:1)*2**-20);if(i%19===0)lod=F((i%2===0)?1e15:-1e15);
 let o=runCase(lod,M,lv);stats.tests++;if(o.t===0||o.t===1){stats.endpoint++;if(o.t===0)stats.zero++;else stats.one++;if(!Object.is(o.base,o.cand))stats.exactMismatch++;let alt=mixDiff(o.a,o.b,o.t);if(!Object.is(alt,o.cand))stats.altMixMismatch++;stats.altMixMax=Math.max(stats.altMixMax,Math.abs(alt-o.cand));}
}
const adverse={};for(let mode of ['ideal','quantized4','quantized8','nearest','fractional_bias_linear']){let s={n:0,mean:0,max:0,greater1over255:0,nonzero:0};for(let i=0;i<100000;i++){let M=7,lod=F(rnd()*7),lv=Array.from({length:8},()=>F(Math.round(rnd()*255)/255));let [l,h,t]=weights(lod,M);let bias=mode==='fractional_bias_linear'?.375:0,nearest=mode==='nearest',q=mode==='quantized4'?16:mode==='quantized8'?256:0;
 let a=read(lv,h,bias,nearest,q),b=read(lv,l,bias,nearest,q),base=mix(a,b,t);
 let cand=read(lv,cl(lod,0,M),bias,nearest,q);let d=Math.abs(base-cand);s.n++;s.mean+=d;s.max=Math.max(s.max,d);if(d>1/255)s.greater1over255++;if(d>0)s.nonzero++;}
s.mean/=s.n;adverse[mode]=s;}
const cross=(a,b)=>[a[1]*b[2]-a[2]*b[1],a[2]*b[0]-a[0]*b[2],a[0]*b[1]-a[1]*b[0]];
const dot=(a,b)=>a.reduce((s,x,i)=>s+x*b[i],0),sub=(a,b)=>a.map((x,i)=>x-b[i]);
let proof={cases:0,maxRelative:0,maxLODdiff:0};
for(let i=0;i<50000;i++){
 let x=[.02+rnd()*4,rnd()*3,rnd()*2],y=[rnd(),.02+rnd()*4,rnd()*3],a=[rnd()*8-4,rnd()*8-4,.01+rnd()*10],b=a.map((v,j)=>v+x[j]),d=a.map((v,j)=>v+y[j]),ln=cross(sub(b,a),sub(d,a)),A=Math.sqrt(dot(ln,ln)),D=Math.abs(dot(a,ln))/A;
 if(A<1e-9||D<1e-9)continue;let old=Math.abs(dot(a,ln))/Math.pow(dot(ln,ln),.75),nw=D/Math.sqrt(A);proof.cases++;proof.maxRelative=Math.max(proof.maxRelative,Math.abs(old-nw)/old);proof.maxLODdiff=Math.max(proof.maxLODdiff,Math.abs(Math.log(2048*old)/Math.log(3)-Math.log(2048*nw)/Math.log(3)));
}
let geometry=[];
for(let regime of ['close_panel','room_light','distant_wall','mixed_checker','oblique_plane'])for(let M of [3,5,7]){
 let n=128,ep=0,waves=0,fullWave=0,pixels=n*n;
 for(let j=0;j<n;j++)for(let i=0;i<n;i++){let u=(i+.5)/n,v=(j+.5)/n;let dist=regime==='close_panel'?.01+.09*u:regime==='room_light'?.2+2.3*u:regime==='distant_wall'?1.5+4*u:regime==='mixed_checker'?((i+j)%2?.03:2):.02+3*Math.abs(u-.5)+.3*v;
 let lod=F(Math.log(2048*dist)/Math.log(3));let [l,h,t]=weights(lod,M);if(t===0||t===1)ep++;
 }
 // workgroup proxy: row-major 8x4 contiguous pixel blocks, not GPU wave guarantee
 for(let sy=0;sy<n;sy+=4)for(let sx=0;sx<n;sx+=8){waves++;let all=true;for(let j=sy;j<sy+4;j++)for(let i=sx;i<sx+8;i++){let u=(i+.5)/n,v=(j+.5)/n;let dist=regime==='close_panel'?.01+.09*u:regime==='room_light'?.2+2.3*u:regime==='distant_wall'?1.5+4*u:regime==='mixed_checker'?((i+j)%2?.03:2):.02+3*Math.abs(u-.5)+.3*v;let lod=F(Math.log(2048*dist)/Math.log(3));let [l,h,t]=weights(lod,M);all=all&&(t===0||t===1);}if(all)fullWave++;}
 geometry.push({regime,M,pixels,endpoint:ep,logicalFetchReduction:ep/(2*pixels),waves,fullWave});
}
let rgba={cases:0,endpoint:0,components:0,mismatches:0};
for(let i=0;i<50000;i++){let M=i%9-1,L=F((rnd()-.1)*10),bias=[0,-.5,.375,1][i%4],nearest=i%3===0,q=[0,16,256][i%3], [lo,hi,t]=weights(L,M);let base=[],cand=[];for(let c=0;c<4;c++){let lv=Array.from({length:8},()=>F(Math.round(rnd()*255)/255)),low=read(lv,lo,bias,nearest,q),high=read(lv,hi,bias,nearest,q);base.push(mix(high,low,t));cand.push(t===0?high:t===1?low:mix(high,low,t));}rgba.cases++;if(t===0||t===1)rgba.endpoint++;for(let c=0;c<3;c++){rgba.components++;if(!Object.is(F(base[c]*base[3]),F(cand[c]*cand[3])))rgba.mismatches++;}}
console.log(JSON.stringify({stats,adverse,proof,geometry,rgba}));

