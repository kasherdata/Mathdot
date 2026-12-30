let seed=0x7b7fbc29;function rand(){seed=(Math.imul(seed,1664525)+1013904223)>>>0;return seed/4294967296}
const mix=(a,b,t)=>a+(b-a)*t,clamp=x=>Math.min(1,Math.max(0,x)),wrap=(x,n)=>((x%n)+n)%n;
function sample(a,n,p,q){let x=Math.floor(p),y=Math.floor(q),fx=p-x,fy=q-y;let at=(x,y)=>a[wrap(y,n)*n+wrap(x,n)];return mix(mix(at(x,y),at(x+1,y),fx),mix(at(x,y+1),at(x+1,y+1),fx),fy)}
let out={};for(let factor of [2,4])for(let s of [2,4])for(let mode of ['interior','clamp']){
 let lowN=16,N=lowN*factor,low=Array.from({length:lowN*lowN},()=>mode==='interior'?.25+.5*rand():rand()),r=new Float64Array(N*N),fine=new Float64Array(N*N),safe=new Uint8Array((N/s)**2);safe.fill(1);
 let block=(x,y)=>Math.floor(wrap(y,N)/s)*(N/s)+Math.floor(wrap(x,N)/s);
 const base=(x,y)=>sample(low,lowN,(x+.5)/factor-.5,(y+.5)/factor-.5);
 for(let y=0;y<N;y++)for(let x=0;x<N;x++){let q=(2*rand()-1)*(mode==='interior'?.05:.4),i=y*N+x; r[i]=q;let b=base(x,y)+q;fine[i]=clamp(b);if(b<0||b>1)safe[block(x,y)]=0}
 let bshare=0,rshare=0,both=0,accept=0,refused=0,bad=0,err=0,wrongbase=0,clampwrong=0;
 for(let j=0;j<100000;j++){
  let p=(rand()*4-2)*N-.5,q=(rand()*4-2)*N-.5,x=Math.floor(p),y=Math.floor(q),fx=p-x,fy=q-y;
  const V=(a,b)=>r[wrap(b,N)*N+wrap(a,N)];
  let ref=sample(fine,N,p,q),baseShared=Math.floor((x+.5)/factor-.5)===Math.floor((x+1.5)/factor-.5)&&Math.floor((y+.5)/factor-.5)===Math.floor((y+1.5)/factor-.5);
  let keys=[block(x,y),block(x+1,y),block(x,y+1),block(x+1,y+1)],resShared=keys.every(k=>k===keys[0]);
  bshare+=baseShared;rshare+=resShared;both+=baseShared&&resShared;
  let d=mix(mix(V(x,y),V(x+1,y),fx),mix(V(x,y+1),V(x+1,y+1),fx),fy),direct=clamp(base(p,q)+d);
  let ok=keys.every(k=>safe[k]);
  if(baseShared&&ok){accept++;err=Math.max(err,Math.abs(direct-ref));if(Math.abs(direct-ref)>1e-12)bad++}
  else{refused++;if(!baseShared&&ok&&Math.abs(direct-ref)>1e-12)wrongbase++;if(baseShared&&!ok&&Math.abs(direct-ref)>1e-12)clampwrong++}
 }
 out[factor+'-'+s+'-'+mode]={tests:100000,bshare,rshare,both,accept,refused,err,bad,wrongbase,clampwrong}
}
console.log(JSON.stringify(out))
