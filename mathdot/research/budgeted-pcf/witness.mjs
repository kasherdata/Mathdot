
function run(mode='skewed'){
 const W=48,H=36,F=6,K=12,pi=Math.PI;const arr=(n,f)=>Array.from({length:n},(_,i)=>f(i)),dot=(a,b)=>a.reduce((s,x,i)=>s+x*b[i],0),add=(a,b)=>a.map((x,i)=>x+b[i]),sub=(a,b)=>a.map((x,i)=>x-b[i]),mul=(a,k)=>a.map(x=>x*k),norm=a=>mul(a,1/Math.hypot(...a)),clamp=(x,a=0,b=1)=>Math.max(a,Math.min(b,x));
 let seed=mode==='balanced'?816293:214327;const rnd=()=>((seed=(Math.imul(seed,1664525)+1013904223)>>>0)/4294967296);
 const spheres=[{p:[-1.5,-.3,.45],r:.68,rough:.72,mat:[.52,.26,.12],m:0},{p:[.25,.45,.55],r:.85,rough:.45,mat:[.19,.45,.61],m:0},{p:[1.7,-.25,.3],r:.58,rough:.23,mat:[.74,.54,.19],m:.85},{p:[-.2,-1.5,.27],r:.47,rough:.82,mat:[.24,.55,.26],m:0},{p:[-.8,1.48,.19],r:.42,rough:.62,mat:[.42,.21,.18],m:0}];
 const lights=arr(64,i=>{let p=[8*(rnd()-.5),6*(rnd()-.5),.35+3.1*rnd()],c=[.5+.5*rnd(),.5+.5*rnd(),.5+.5*rnd()],power=mode==='balanced'?.12+.95*rnd():i<8?.9+1.4*rnd():.005+.085*rnd()**2;return {p,c:mul(c,power),power,range:2.2+2.7*rnd(),opacity:.6+.4*rnd(),size:mode==='balanced'?.08+.30*rnd():.04+.16*rnd()}});
 function surface(x,y){let px=(x-(W-1)/2)*.115,py=(y-(H-1)/2)*.115,n=[0,0,1],z=0,rough=.75,c=[.36,.34,.29],m=0,idx=-1;
  spheres.forEach((s,i)=>{let dx=px-s.p[0],dy=py-s.p[1],rr=s.r*s.r-dx*dx-dy*dy;if(rr<=0)return;let zz=s.p[2]+Math.sqrt(rr);if(zz>z){z=zz;n=norm([dx,dy,z-s.p[2]]);rough=s.rough;c=s.mat;m=s.m;idx=i}});return {p:[px,py,z],n,rough,c,m,idx}
 }
 const attenuation=(d,r)=>Math.max(0,1-(d/r)**4)**2/Math.max(d,.0001)**2;
 function unshadow(s,l){let rel=sub(l.p,s.p),d=Math.hypot(...rel),at=attenuation(d,l.range);if(at<=1e-5)return {active:false,range:false};
  let L=mul(rel,1/d),V=[0,0,1],N=s.n,half=norm(add(L,V)),A=1-1/Math.sqrt(1+(l.size/Math.max(.001,d))**2),nl=clamp(A+dot(N,L)),nv=Math.max(dot(N,V),.0001),a=s.rough*s.rough,nh=clamp(A+dot(N,half)),lh=clamp(A+dot(L,half));
  if(nl<=0)return {active:false,range:true};
  let k=a/(1-nh*nh+nh*nh*a*a),D=k*k/pi,G=.5/(2*nl*nv*(1-a)+(nl+nv)*a),Fd=(1+(2*lh*lh*s.rough-.5)*(1-nv)**5)*(1+(2*lh*lh*s.rough-.5)*(1-nl)**5),f0=s.c.map(v=>.04*(1-s.m)+s.m*v);
  let f90=clamp(f0.reduce((a,b)=>a+b)*50*.33,s.m,1),F0=f0.map(v=>v+(f90-v)*(1-lh)**5),out=l.c.map((v,i)=>v*at*nl*(Fd/pi*s.c[i]*(1-s.m)+D*G*F0[i]));
  // Cheap analytic bound of unshadowed contribution for nonnegative channels, with unit V/N and energyComp=1.
  // Bound D globally, nl*V using denominator lower bound, F<=1, diffuse Burley<=max(1,.5+2r)^2/pi*nl.
  const bound=Math.max(...l.c)*at*(Math.max(1,.5+2*s.rough)**2/pi*nl*Math.max(...s.c)*(1-s.m) + .5/(2*nv*(1-a)+a)/(pi*a*a));
  return {active:true,range:true,out,U:Math.max(...out)*l.opacity,B:bound*l.opacity};
 }
 function occluded(s,pos){let a=add(s.p,mul(s.n,.002)),d=sub(pos,a),dd=dot(d,d);
  for(let i=0;i<spheres.length;i++){if(i===s.idx)continue;let o=sub(a,spheres[i].p),b=dot(o,d),c=dot(o,o)-spheres[i].r**2,h=b*b-dd*c;if(h>=0){let t=(-b-Math.sqrt(h))/dd;if(t>.002&&t<.999)return 0}}return 1;
 }
 function taps(s,l,x,y,frame){let phase=(x*2.399+y*1.27+frame*2.71)%(2*pi);return arr(K,i=>{let t=phase+i*2.39996323,r=l.size*Math.sqrt((i+.5)/K),p=add(l.p,[r*Math.cos(t),r*Math.sin(t),0]);return occluded(s,p)})}
 let methods=["reference","zero","fixed4","fixed6","fixed8","fixed10","fixed11","spread4","spread6","spread8","spread10","randMixed8","wholeDrop.003","wholeMid.003","partial.001","partial.003","partial.01","partial.03","partialCheap.003","partialCheap.01","partialSorted.003","partialSorted.01","meanSorted.001","meanSorted.003","meanSorted.01","meanSorted.03","meanNative.003","meanNative.01","meanSortedCheap.003","meanSortedCheap.01"];
 let stats=Object.fromEntries(methods.map(k=>[k,{taps:0,wave:0,lightEval:0,err2:0,disp2:0,max:0,temporal2:0,displayTemporal2:0,n:0,nt:0,boundViol:0,sumBound:0}]));
 let previous=null,strip=[];
 let range=0,active=0,badUpper=0,total=0;
 for(let frame=0;frame<F;frame++){
  let wave=Object.fromEntries(methods.map(k=>[k,new Map()])),pixels=Object.fromEntries(methods.map(k=>[k,[]]));
  let moved=lights.map((l,i)=>({...l,p:add(l.p,[.21*Math.sin(frame*.8+i),.09*Math.cos(frame*.9+i),0])}));
  for(let y=0;y<H;y++)for(let x=0;x<W;x++){
   let s=surface(x,y),pairs=moved.map((l,i)=>({l,i,...unshadow(s,l)})),data=pairs.filter(q=>q.active).map(q=>({...q,t:taps(s,q.l,x,y,frame)}));range+=pairs.filter(q=>q.range).length;active+=data.length;total+=pairs.length;
   let ref=[.025,.025,.025];for(let d of data){let sh=d.t.reduce((a,b)=>a+b)/K;ref=add(ref,mul(d.out,1-d.l.opacity+d.l.opacity*sh));if(d.U>d.B+1e-10)badUpper++}
   let wid=Math.floor(x/8)+Math.floor(y/4)*(W/8);
   for(let name of methods){
    let sum=[.025,.025,.025],spent=0,eps=name.includes(".")?Number(name.slice(name.indexOf("."))):0;if(name==="reference"||name==="zero"){sum=ref.slice();let chosen=name==="reference"?pairs.filter(q=>q.range):data;for(let q of chosen){stats[name].taps+=K;stats[name].lightEval++;let key=wid*64+q.i;wave[name].set(key,K)}}
    else{
     let order=(name.startsWith("partialSorted")||name.startsWith("meanSorted"))?data.slice().sort((a,b)=>a.l.power-b.l.power):data;
     for(let d of order){let k=K,u=d.U,est=0,inc=0;
      if(name.startsWith("fixed"))k=Number(name.slice(5));else if(name.startsWith("spread"))k=Number(name.slice(6));
      else if(name==="randMixed8")k=((x+y*3+d.i*7+frame)%4===0?9:8);
      else if(name.startsWith("wholeDrop")&&spent+u<=eps){k=0;est=0;inc=u;}
      else if(name.startsWith("wholeMid")&&spent+u*.5<=eps){k=0;est=.5;inc=u*.5;}
      else if(name.startsWith("mean")){let rem=Math.max(0,eps-spent),U=name.startsWith("meanSortedCheap")?d.B:u;let omit=U>0?Math.min(K-1,Math.floor(K*rem/U+1e-12)):K-1;k=K-omit;inc=U*omit/K;est=d.t.slice(0,k).reduce((a,b)=>a+b,0)/k;}else if(name.startsWith("partial")){let U=name.startsWith("partialCheap")?d.B:u,rem=Math.max(0,eps-spent);let omit=U>0?Math.min(K,Math.floor(2*K*rem/U+1e-12)):K;k=K-omit;inc=U*omit/(2*K);est=omit*.5/K;}
      if(name.startsWith("partial"))est+=d.t.slice(0,k).reduce((a,b)=>a+b,0)/K;
      else if(k>0)est=name.startsWith("spread")?Array.from({length:k},(_,j)=>d.t[Math.floor((j+.5)*K/k)]).reduce((a,b)=>a+b,0)/k:d.t.slice(0,k).reduce((a,b)=>a+b,0)/k;
      // WholeDrop skips shadow contribution beyond base 1-opacity; use assumed shadow 0 (not completely dropping light).
      spent+=inc;sum=add(sum,mul(d.out,1-d.l.opacity+d.l.opacity*est));stats[name].taps+=k;stats[name].lightEval++;let key=wid*64+d.i;wave[name].set(key,Math.max(wave[name].get(key)||0,k));
     }
    }
    let st=stats[name];let err=sub(sum,ref);if((name.startsWith("partial")||name.startsWith("whole")||name.startsWith("mean"))&&Math.max(...err.map(Math.abs))>spent+1e-9)st.boundViol++;st.sumBound+=spent;
    for(let ch=0;ch<3;ch++){let e=err[ch],tone=z=>Math.sqrt(Math.max(0,z)/(1+Math.max(0,z)));st.err2+=e*e;st.disp2+=(tone(sum[ch])-tone(ref[ch]))**2;st.max=Math.max(st.max,Math.abs(e));st.n++;if(previous){let pe=previous[name][y*W+x][ch]-previous.reference[y*W+x][ch];st.temporal2+=(e-pe)**2;let pt=tone(previous[name][y*W+x][ch])-tone(previous.reference[y*W+x][ch]),dt=tone(sum[ch])-tone(ref[ch]);st.displayTemporal2+=(dt-pt)**2;st.nt++}}
    pixels[name].push(sum);
   }
  }
  for(let name of methods)stats[name].wave+=Array.from(wave[name].values()).reduce((a,b)=>a+b,0);
  if(frame===3){strip=["reference","fixed4","spread4","meanSorted.003","fixed8","meanSorted.01","meanSortedCheap.01","partialSorted.01"].map(k=>pixels[k].map(a=>a.map(v=>Math.round(255*Math.sqrt(v/(1+v))))))}
  previous=pixels;
 }
 let result=Object.fromEntries(methods.map(k=>{let s=stats[k];return [k,{laneTaps:s.taps,waveTaps:s.wave,lightEval:s.lightEval,tapRatio:s.taps/stats.zero.taps,waveRatio:s.wave/stats.zero.wave,rmse:Math.sqrt(s.err2/s.n),displayRMSE:Math.sqrt(s.disp2/s.n),temporalRMSE:Math.sqrt(s.temporal2/s.nt),displayTemporalRMSE:Math.sqrt(s.displayTemporal2/s.nt),peak:s.max,boundViol:s.boundViol,meanCharged:s.sumBound/(W*H*F)}]}));
 let tight=[];for(let k=1;k<=K;k++){for(let v of [0,1]){let all=(k*v+(K-k)*(1-v))/K,estimate=v,U=.73,err=U*Math.abs(all-estimate),bound=U*(K-k)/K;tight.push({k,retained:v,err,bound});}}
 return {mode,width:W,height:H,frames:F,K,total,range,active,badUpper,result,tight,strip};
}
const scenes=[run("skewed"),run("balanced")];
for(let scene of scenes)if(scene.badUpper||Object.values(scene.result).some(s=>s.boundViol))throw Error("bound violation");
console.log(JSON.stringify(scenes.map(({strip,...m})=>m),null,2));
if(process.argv.includes("--filmstrip")){
 const fs=await import("node:fs");
 const labels=["12 taps reference","Fixed 4 prefix","Fixed 4 spread","Sorted mean .003","Fixed 8 prefix","Sorted mean .01","Cheap sorted mean .01","Sorted midpoint .01"];
 const W=scenes[0].width,H=scenes[0].height;let out='<svg xmlns="http://www.w3.org/2000/svg" width="1200" height="960" viewBox="0 0 240 192"><rect width="240" height="192" fill="#16191f"/>';
 for(let j=0;j<scenes[0].strip.length;j++){
  let ox=(j%4)*60+6,oy=Math.floor(j/4)*48+11;
  for(let k=0;k<2;k++){
   out+='<text x="'+ox+'" y="'+(oy+k*96-3)+'" font-family="monospace" font-size="2.4" fill="white">'+labels[j]+'</text><g shape-rendering="crispEdges" transform="translate('+ox+' '+(oy+k*96)+')">';
   const paths=new Map(),strip=scenes[k].strip;for(let i=0;i<strip[j].length;i++){const color=strip[j][i].map(z=>z.toString(16).padStart(2,"0")).join("");const d="M"+(i%W)+","+Math.floor(i/W)+"h1v1h-1z";paths.set(color,(paths.get(color)||"")+d)}for(let [col,d] of paths)out+='<path fill="#'+col+'" d="'+d+'"/>';out+='</g>';
  }
 }
 out+='</svg>';fs.writeFileSync("filmstrip.svg",out);
}
