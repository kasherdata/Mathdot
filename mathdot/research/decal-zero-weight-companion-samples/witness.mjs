const F=Math.fround, cl=(x,a,b)=>Math.min(Math.max(x,a),b),abs=Math.abs;
let state=0x33429;const rnd=()=>{state=(Math.imul(state,1664525)+1013904223)>>>0;return (state>>>8)/16777216;};
function mv(a,b,t,mode){return mode===0?F(F(a*F(1-t))+F(b*t)):F(a+F(F(b-a)*t));}
function mix(a,b,t,mode){return a.map((v,i)=>mv(v,b[i],t,mode));}
function dot(a,b){return F(F(F(a[0]*b[0])+F(a[1]*b[1]))+F(a[2]*b[2]));}
function norm(a){let l=F(Math.sqrt(dot(a,a)));return a.map(v=>F(v/l));}
function texNorm(x){let y=[F(F(x[0]*2)-1),F(F(x[1]*-2)+1)];return [y[0],y[1],F(Math.sqrt(Math.max(0,F(1-F(F(y[0]*y[0])+F(y[1]*y[1]))))))];}
function decode(x,ang){let a=texNorm(x),b=[a[0],a[2],a[1]],c=F(Math.cos(ang)),s=F(Math.sin(ang));return [F(F(c*b[0])-F(s*b[2])),b[1],F(F(s*b[0])+F(c*b[2]))];}
function emit(src,mod,energy,fade,old){return src.map((x,i)=>F(old[i]+F(F(F(x*mod[i])*energy)*fade)));}
function rg(){return Array.from({length:3},()=>F(Math.round(rnd()*255)/255));}
function vecCmp(a,b){return a.reduce((s,x,i)=>s+Number(!Object.is(x,b[i])),0);}
let results=[];
for(let mode=0;mode<2;mode++){
 let s={mode,tests:0,zeroAlpha:0,normalSkip:0,ormSkip:0,emissionSkip:0,normalMismatch:0,ormMismatch:0,emissionMismatch:0,wrongSkipNormalize:0,unguardedNormalSignDiff:0,alphaNonzero:0};
 for(let i=0;i<200000;i++){
  let a0=i%4===0?0:i%4===1?1/255:rnd(),fade=i%5===0?0:F(rnd()),modA=i%7===0?-1:1;
  let alpha=F(F(a0*modA)*fade);
  let n=norm([F(rnd()*2-1),F(rnd()*2-1),F(rnd()*2-1)]).map(x=>F(x*(.97+.08*rnd())));
  if(i%11===0)n=[1,i%2===0?0:-0,0];
  let d=decode(rg(),rnd()*6.28),orm=rg(),before=Array.from({length:3},()=>F(rnd()));
  if(i%13===0)before[0]=-0;
  let oldN=norm(mix(n,d,alpha,mode)),oldO=mix(before,orm,alpha,mode);
  let zero=alpha===0,ng=zero&&n.every(x=>Math.abs(x)>=2**-20);
  let newN=norm(mix(n,ng?[0,0,0]:d,alpha,mode)),newO=mix(before,zero?[0,0,0]:orm,alpha,mode);
  let mod=Array.from({length:3},()=>F((rnd()*2-1)*5)),energy=i%9===0?0:F(rnd()*10),eOld=Array.from({length:3},()=>F(rnd()*3)),eTex=rg();
  if(i%17===0)eOld[1]=-0;
  let eg=(fade===0||energy===0)&&Number.isFinite(fade)&&Math.max(...mod.map(abs),abs(energy))<=65536;
  let eb=emit(eTex,mod,energy,fade,eOld),ec=emit(eg?[0,0,0]:eTex,mod,energy,fade,eOld);
  s.tests++;if(zero){s.zeroAlpha++;if(vecCmp(oldN,n))s.wrongSkipNormalize++;s.unguardedNormalSignDiff+=vecCmp(oldN,norm(mix(n,[0,0,0],alpha,mode)));}
  else s.alphaNonzero++;if(ng)s.normalSkip++;if(zero)s.ormSkip++;if(eg)s.emissionSkip++;
  s.normalMismatch+=vecCmp(oldN,newN);s.ormMismatch+=vecCmp(oldO,newO);s.emissionMismatch+=vecCmp(eb,ec);
 }
 results.push(s);
}
let signedZeroControl=[];
for(let mode=0;mode<2;mode++)for(let old of [[1,-0,-0],[-0,1,-0],[-0,-0,1]])for(let t of [0,-0])for(let dn of [[-1,-1,-1],[1,1,1]]){
 let a=norm(mix(old,dn,t,mode)),b=norm(mix(old,[0,0,0],t,mode));
 signedZeroControl.push({mode,old:old.map(x=>Object.is(x,-0)?"-0":String(x)),alpha:Object.is(t,-0)?"-0":"0",decal:dn,componentBitDiff:vecCmp(a,b)});
}
let spatial=[];
for(let regime of ['opaque','transparent_disc','soft_disc','checker','normal_fade','depth_fade'])for(let mip of [0,2,4])for(let axis of [false,true]){
 let n=128,pixels=0,zero=0,normalSkip=0,ormSkip=0,emissionSkip=0,base=0,next=0,waves=0,normalAll=0,ormAll=0,emissionAll=0,waveBase=0,waveCandidate=0;
 function src(x,y){let u=(x+.5)/n-.5,v=(y+.5)/n-.5,r=Math.hypot(u,v);return regime==='opaque'||regime==='normal_fade'||regime==='depth_fade'?1:regime==='checker'?((x+y)%2):regime==='transparent_disc'?Number(r<.30):cl((.36-r)*8,0,1);}
 function texture(x,y){let d=2**mip,sum=0;for(let j=0;j<d;j++)for(let i=0;i<d;i++)sum+=src(cl(x+i-d/2,0,n-1),cl(y+j-d/2,0,n-1));return sum/(d*d);}
 for(let sy=0;sy<n;sy+=4)for(let sx=0;sx<n;sx+=8){waves++;let allN=true,allO=true,allE=true;for(let j=sy;j<sy+4;j++)for(let i=sx;i<sx+8;i++){
  let fade=regime==='normal_fade'?Number(i>=n/2):regime==='depth_fade'?cl((i-n/3)/(n/4),0,1):1;
  let a=F(texture(i,j)*fade),z=a===0,ng=z&&!axis,eg=fade===0;
  pixels++;base+=4;next+=4-Number(ng)-Number(z)-Number(eg);zero+=Number(z);normalSkip+=Number(ng);ormSkip+=Number(z);emissionSkip+=Number(eg);allN=allN&&ng;allO=allO&&z;allE=allE&&eg;
 }normalAll+=Number(allN);ormAll+=Number(allO);emissionAll+=Number(allE);waveBase+=4;waveCandidate+=4-Number(allN)-Number(allO)-Number(allE);}
 spatial.push({regime,mip,axis,pixels,zero,normalSkip,ormSkip,emissionSkip,logicalReduction:1-next/base,waves,normalAll,ormAll,emissionAll,waveReduction:1-waveCandidate/waveBase});
}
console.log(JSON.stringify({results,spatial,signedZeroControl}));

