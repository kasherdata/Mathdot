
function run(){
 const Kset=[4,8,16,32],radii=[.06,.125,.25,.4,.6,1,2,3,4],N=1200,margin=1/128,deg=Math.PI;
 let seed=63421;const rng=()=>((seed=(Math.imul(seed,1664525)+1013904223)>>>0)/4294967296);
 const F=Math.fround,fa=(a,b)=>F(F(a)+F(b)),fm=(a,b)=>F(F(a)*F(b)),sub=(a,b)=>F(F(a)-F(b));
 function kernel(K){return Array.from({length:K},(_,i)=>{let r=F(F(Math.sqrt(F(i+.5)))/F(Math.sqrt(F(K)))),theta=fm(i,2.4);return [fm(Math.cos(theta),r),fm(Math.sin(theta),r)]})}
 const kernels=Object.fromEntries(Kset.map(k=>[k,kernel(k)]));
 function taps(K,p,rx,ry,angle,size=4096){let c=F(Math.cos(angle)),s=F(Math.sin(angle)),px=F(p[0]/size),py=F(p[1]/size),osx=F(rx/size),osy=F(ry/size);return kernels[K].map(([u,v])=>{
   let x=sub(fm(c,u),fm(s,v)),y=fa(fm(s,u),fm(c,v)),a=fa(px,fm(osx,x)),b=fa(py,fm(osy,y));return [a*size,b*size];
 })}
 const floor=p=>p.map(Math.floor),safe=p=>p.every(v=>Math.abs(v-Math.round(v))>margin),same=(a,b)=>a[0]===b[0]&&a[1]===b[1];
 function compare(p,d){let x=p[0],y=p[1],h=((Math.imul(x+129,73856093)^Math.imul(y+47,19349663))>>>0)/4294967296;return +(d>h)}
 function count(t){let a=new Map();for(let p of t){let k=p.join(",");a.set(k,(a.get(k)||0)+1)}return a}
 function grouped(m,d){let s=0;for(let [k,n] of m){s+=n*compare(k.split(",").map(Number),d)}return s}
 function bounds(p,rx,ry){let lo=[Math.floor(p[0]-rx-margin),Math.floor(p[1]-ry-margin)],hi=[Math.floor(p[0]+rx+margin),Math.floor(p[1]+ry+margin)];return {lo,hi,w:hi[0]-lo[0]+1,h:hi[1]-lo[1]+1}}
 function route(K,p,rx,ry,t,guarded){const b=bounds(p,rx,ry),ng=b.w*b.h;
  // conservative disk AABB includes rounding margin; exact grouping for guarded nearest texel IDs.
  if(b.w===1&&b.h===1)return {route:"one",taps:1};
  if(guarded&&ng<K&&b.w<=3&&b.h<=3)return {route:"grid"+ng,taps:ng};
  return {route:"full",taps:K};
 }
 let stats=[],badExact=0,badRoundedNaive=0,badRoundedGuard=0,guardRounded=0,oneMismatch=0,outbound=0,badHybrid=0;
 for(let K of Kset)for(let r of radii){
  let st={K,r,n:N,unique:0,one:0,grid:0,fallback:0,strict:0,routeTaps:0,uniqueMin:K,uniqueMax:0,oneFast:0,gridFast:0,guardRefuse:0};
  for(let i=0;i<N;i++){
   let p=[100+1500*rng(),100+1500*rng()],a=rng()*2*deg,d=rng(),size=i%2?4096:3072,t=taps(K,p,r,r,a,size),ids=t.map(floor),m=count(ids),raw=ids.reduce((z,id)=>z+compare(id,d),0),grp=grouped(m,d);
   if(raw!==grp)badExact++;
   // Illustrative alternate sampler rounding to nearest 1/256 texel before nearest ID; not a device claim.
   let alt=t.map(v=>floor(v.map(x=>Math.round(x*256)/256))),altRaw=alt.reduce((z,id)=>z+compare(id,d),0);
   if(altRaw!==grp)badRoundedNaive++;let stable=count(t.filter(safe).map(floor)),ambig=t.map((v,j)=>safe(v)?0:compare(alt[j],d)).reduce((a,b)=>a+b,0);if(grouped(stable,d)+ambig!==altRaw)badHybrid++;
   let g=t.every(safe);if(g){guardRounded++;if(altRaw!==grp)badRoundedGuard++}else st.guardRefuse++;
   let ro=route(K,p,r,r,t,g),b=bounds(p,r,r);if(ids.some(v=>v[0]<b.lo[0]||v[1]<b.lo[1]||v[0]>b.hi[0]||v[1]>b.hi[1]))outbound++;
   if(ro.route==="one"){st.one++;if(compare(floor(p),d)*K!==raw||compare(floor(p),d)*K!==altRaw)oneMismatch++}else if(ro.route.startsWith("grid"))st.grid++;else st.fallback++;
   st.routeTaps+=ro.taps;st.unique+=m.size;st.uniqueMin=Math.min(st.uniqueMin,m.size);st.uniqueMax=Math.max(st.uniqueMax,m.size);
  }
  stats.push(st);
 }
 // Raster-projected model: directional split blur shrinks without blending, and ordinary spot/high/ultra no shrink.
 // 64x40, 6 moving frames; rotate per pixel like native hash. Actual split/rate prevalence unknown.
 let modes=["directional_unblended","directional_blended","aligned_far","spot_nominal","omni_disk_guard"],scene=[];
 for(let mode of modes){let K=mode==="spot_nominal"?32:16,st={mode,K,pixels:0,one:0,grid:0,full:0,unique:0,taps:0,waveMax:0,waveBranch:0,uniformLane:0,uniformWaveMax:0,uniformWaveBranch:0,uniformOneWave:0,waves:0,bad:0,omniRefused:0,boundaryRefused:0,fixed4Sq:0,fixed8Sq:0,quality4Sq:0,quality8Sq:0,refSum:0};
  for(let frame=0;frame<6;frame++){let waves=new Map(),uwaves=new Map();for(let y=0;y<40;y++)for(let x=0;x<64;x++){
   let split=Math.min(3,Math.floor(y/10)),r=mode==="directional_unblended"?3*[1,.43,.16,.06][split]:mode==="directional_blended"?3:mode==="aligned_far"?.22:mode==="spot_nominal"?4:.32;
   let px=mode==="aligned_far"?100+x+.5+.08*Math.sin(frame):100+x*.87+y*.19+.13*frame,py=mode==="aligned_far"?300+y+.5+.08*Math.cos(frame):300+y*.71+x*.09+.19*frame;
   let p=[px,py],a=((x*13.19+y*7.21+frame*3.7)%6.283),t=taps(K,p,r,r,a,4096),m=count(t.map(floor)),g=t.every(safe),ro=route(K,p,r,r,t,g),d=.35+.18*Math.sin(x*.21+y*.17+frame*.4);
   if(!g)st.boundaryRefused++;let ref=grouped(m,d)/K,k4=grouped(count(taps(4,p,r,r,a,4096).map(floor)),d)/4,k8=grouped(count(taps(8,p,r,r,a,4096).map(floor)),d)/8,q4=grouped(count(taps(4,p,r*2/(K===32?4:3),r*2/(K===32?4:3),a,4096).map(floor)),d)/4,q8=grouped(count(taps(8,p,r*2/(K===32?4:3),r*2/(K===32?4:3),a,4096).map(floor)),d)/8;st.fixed4Sq+=(k4-ref)**2;st.fixed8Sq+=(k8-ref)**2;st.quality4Sq+=(q4-ref)**2;st.quality8Sq+=(q8-ref)**2;st.refSum+=ref;
   // Omni PCF local disk mapping may flip offsets into opposite atlas chart; exclude all potentially crossing one.
   // This guard uses model disk coordinates; actual chart coordinates/scales must be checked.
   let omniSafe=true;if(mode==="omni_disk_guard"){let c=[(x-31.5)/35,(y-19.5)/23],support=2*r/128;if(Math.hypot(...c)+Math.SQRT2*support>=1){ro={route:"full",taps:K};st.omniRefused++;omniSafe=false;}}
   if(ro.route==="one"){st.one++;if(compare(floor(p),d)*K!==grouped(m,d))st.bad++}else if(ro.route.startsWith("grid"))st.grid++;else st.full++;
   st.pixels++;st.taps+=ro.taps;st.unique+=m.size;let w=Math.floor(x/8)+8*Math.floor(y/4),obj=waves.get(w)||{};obj[ro.route]=Math.max(obj[ro.route]||0,ro.taps);waves.set(w,obj);let cap=r+margin<.5?4:r+margin<1?9:K,amb=t.filter(v=>!safe(v)).length,ur=omniSafe&&cap<K?"small"+cap:"full",uc=ur==="full"?K:cap+amb;st.uniformLane+=uc;let uu=uwaves.get(w)||{routes:{},allOne:true};uu.routes[ur]=Math.max(uu.routes[ur]||0,uc);uu.allOne=uu.allOne&&ro.route==="one";uwaves.set(w,uu);
  }
  for(let [w,a] of waves.entries()){st.waves++;let z=Object.values(a);st.waveMax+=Math.max(...z);st.waveBranch+=z.reduce((x,y)=>x+y,0);let u=uwaves.get(w),v=Object.values(u.routes);if(u.allOne){st.uniformOneWave++;st.uniformWaveMax++;st.uniformWaveBranch++;}else{st.uniformWaveMax+=Math.max(...v);st.uniformWaveBranch+=v.reduce((x,y)=>x+y,0)}}
  }
  scene.push({...st,uniqueRatio:st.unique/(st.pixels*K),laneRatio:st.taps/(st.pixels*K),waveMaxRatio:st.waveMax/(st.waves*K),waveBranchRatio:st.waveBranch/(st.waves*K),uniformLaneRatio:st.uniformLane/(st.pixels*K),uniformWaveMaxRatio:st.uniformWaveMax/(st.waves*K),uniformWaveBranchRatio:st.uniformWaveBranch/(st.waves*K),fixed4RMSE:Math.sqrt(st.fixed4Sq/st.pixels),fixed8RMSE:Math.sqrt(st.fixed8Sq/st.pixels),quality4RMSE:Math.sqrt(st.quality4Sq/st.pixels),quality8RMSE:Math.sqrt(st.quality8Sq/st.pixels)});
 }
 // Bilinear moment identity as future LINEAR sampler control, intentionally separate.
 let lin={trials:10000,bad:0,maxError:0,maxOne:0,covBoundBad:0,quantMax:0,quantBoundBad:0};
 for(let i=0;i<lin.trials;i++){let t=Array.from({length:16},()=>[.1+.8*rng(),.1+.8*rng()]),corners=Array.from({length:4},()=>+(rng()>.5)),f=([u,v])=>corners[0]*(1-u)*(1-v)+corners[1]*u*(1-v)+corners[2]*(1-u)*v+corners[3]*u*v;
  let x0=Math.min(...t.map(v=>v[0])),x1=Math.max(...t.map(v=>v[0])),u=t.reduce((a,v)=>a+v[0]/t.length,0),v=t.reduce((a,v)=>a+v[1]/t.length,0),uv=t.reduce((a,v)=>a+v[0]*v[1]/t.length,0),cov=uv-u*v,p=(u-x0)/(x1-x0),y0=v-cov/(x1-u),y1=v+cov/(u-x0),ref=t.reduce((a,z)=>a+f(z)/t.length,0),est=(1-p)*f([x0,y0])+p*f([x1,y1]),one=f([u,v]),err=Math.abs(est-ref);lin.maxError=Math.max(lin.maxError,err);lin.maxOne=Math.max(lin.maxOne,Math.abs(one-ref));if(err>1e-12)lin.bad++;if(Math.abs(one-ref)>2*Math.abs(cov)+1e-12)lin.covBoundBad++;
  // Illustrative 1/256 coordinate quantization to nearest, not hardware guarantee.
  let q=z=>z.map(x=>Math.round(256*x)/256),qe=(1-p)*f(q([x0,y0]))+p*f(q([x1,y1])),e=Math.abs(qe-ref);lin.quantMax=Math.max(lin.quantMax,e);if(e>1/256+1e-12)lin.quantBoundBad++;
 }
 return {Kset,radii,N,margin,stats,badExact,badRoundedNaive,badRoundedGuard,guardRounded,oneMismatch,outbound,badHybrid,scene,lin};
}
const result=run();if(result.badExact||result.badRoundedGuard||result.badHybrid||result.oneMismatch||result.outbound||result.lin.bad||result.lin.covBoundBad||result.lin.quantBoundBad||result.scene.some(s=>s.bad))throw Error("unexpected exact/guarded discrepancy");console.log(JSON.stringify(result,null,2));
