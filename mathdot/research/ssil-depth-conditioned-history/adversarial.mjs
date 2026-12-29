// Synthetic SSIL previous-color history experiment, integer screen pixels, no engine code.
const N=128,STEP=1/64, A=.22, alpha=.25;
const v3=()=>[0,0,0], add=(a,b,w=1)=>{for(let i=0;i<3;i++)a[i]+=b[i]*w;return a}, mul=(a,w)=>a.map(x=>x*w), key=q=>Math.floor(q/STEP+.5);
const L=a=>a[0]*.299+a[1]*.587+a[2]*.114;
const mix=(c,a=alpha)=>{const t=mul(c,a/(1+L(c)));return add(mul(t,1/(1-L(t))),[A,A,A],1-a)};
const fallback=[A,A,A], err=(a,b)=>a.reduce((s,x,i)=>s+Math.abs(x-b[i]),0)/3;
const cases=['twoBinsThreeIDs','boundaryJitter','nearDepthTwoIDs','mixedGradient'];
function scene(type,f,x,y,held){
 let id=1,q=.125,col=[.38,.31,.24],t=(Math.sin((x+5*f)*.23)*Math.cos(y*.17)+.3*Math.sin(x*.8+y*.73));
 let shift=held?10:0, doorway=held?29:35;
 switch(type){
 case 'twoBinsThreeIDs': if(Math.abs(x-(38+5*f+shift))<17){id=2;q=.125;col=[5,.11,.08]} if((y+f*2)%37<8){id=3;q=.375;col=[.05,4.5,.3]}break;
 case 'boundaryJitter': q=.125+STEP/2+((f%2===0)?1:-1)*.00001; if(x>63){id=2;q=.375;col=[5,.1,.08]}break;
 case 'nearDepthTwoIDs': if(x>57+shift){id=2;q=.125+.01;col=[5,.1,.08]}break;
 case 'mixedGradient':q=.112+x*.0007; if(x>62+shift){id=2;q=.375;col=[4,.11,.08]}break;
 case 'wall': if(x>54+shift+.18*(y-64)){id=2;q=.3125;col=[5.2,.18,.08]}break;
 case 'movingDoor': if(Math.abs(x-(32+7*f+shift))<doorway/2&&y<104){id=2;q=.25;col=[.08,5.7,.12]}break;
 case 'thinColumns': if((x+2*f+Math.floor(y/24)*3+shift)%29<5){id=2;q=.375;col=[6.7,.25,.08]}break;
 case 'smooth': col=[.6+.35*Math.sin(x*.09),.55+.28*Math.cos(y*.07),.35];break;
 case 'slope': q=.09+x*.0026+y*.0004;col=[.5+x*.013,.7,.22];break;
 case 'foliage':{let s=(x+2*y+3*f+shift)%17;if(s<5){id=2;q=.25;col=[.12,3.2,.22]}else if(s<9){id=3;q=.375;col=[4.8,.24,.12]}}break;
 case 'sameDepthMotion': if(Math.abs(x-(32+8*f+shift))<18){id=2;q=.125;col=[5,.11,.08]}break;
 case 'lightSwitch': col=f>=4?[4.8,.2,.08]:[.28,.32,.35];break;
 }
 let gain=1+(held?.23:.15)*t;
 col=col.map(c=>Math.max(0,c*gain));
 return {id,q,k:key(q),col};
}
function frame(type,f,held){
 const pix=Array.from({length:N*N},(_,i)=>scene(type,f,i%N,i/N|0,held));
 let mip=[pix.map(p=>({all:p.col, groups:[{k:p.k,n:1,s:p.col}],min:p.k,max:p.k}))];
 for(let l=1;l<=5;l++){
  let w=N>>l, prev=mip[l-1],wp=w*2, m=[];
  for(let y=0;y<w;y++)for(let x=0;x<w;x++){
   let ch=[prev[2*y*wp+2*x],prev[2*y*wp+2*x+1],prev[(2*y+1)*wp+2*x],prev[(2*y+1)*wp+2*x+1]],all=v3(),groups=new Map(),overflow=false;
   for(let c of ch){add(all,c.all,.25);if(!c.groups)overflow=true;else for(let g of c.groups){if(!groups.has(g.k))groups.set(g.k,{k:g.k,n:0,s:v3()});let z=groups.get(g.k);z.n+=g.n;add(z.s,g.s)}}
   m.push({all,groups:overflow||groups.size>2?null:[...groups.values()],min:Math.min(...ch.map(c=>c.min)),max:Math.max(...ch.map(c=>c.max))});
  }
  mip.push(m);
 }
 // Exact independent surface-ID reference, direct from base texels (not candidate bins).
 let ref=Array.from({length:16},()=>new Map());
 for(let y=0;y<N;y++)for(let x=0;x<N;x++){
  let p=pix[y*N+x], z=ref[(y>>5)*4+(x>>5)];if(!z.has(p.id))z.set(p.id,{n:0,s:v3()});
  let g=z.get(p.id);g.n++;add(g.s,p.col);
 }
 return {pix,mip,ref};
}
function tiles(x,y,l){
 let t=2**l,w=N>>l,u=(x+.5)/t-.5,v=(y+.5)/t-.5;let i=Math.floor(u),j=Math.floor(v),f=u-i,g=v-j;
 const cl=a=>Math.min(w-1,Math.max(0,a));
 return [[i,j,(1-f)*(1-g)],[i+1,j,f*(1-g)],[i,j+1,(1-f)*g],[i+1,j+1,f*g]].map(([a,b,z])=>({i:cl(a),j:cl(b),id:cl(b)*w+cl(a),w:z}));
}
function fieldOracle(cur,x,y,id){
 let s=v3(),n=0;for(let t of tiles(x,y,5)){let g=cur.ref[t.id].get(id);if(g){add(s,g.s,t.w/1024);n+=t.w*g.n/1024}}
 if(n<=0)throw Error('oracle zero');return mul(s,1/n)
}
function native(p,x,y){let s=v3();for(let t of tiles(x,y,5))add(s,p.mip[5][t.id].all,t.w);return s}
function hom(p,x,y,k){
 // Strong simple depth-range fallback: highest same-bin bilinear mip, otherwise lower level.
 let tests=0;
 for(let l=5;l>=0;l--){let ts=tiles(x,y,l);tests+=4;if(ts.every(t=>t.w===0||(p.mip[l][t.id].min===k&&p.mip[l][t.id].max===k))){let s=v3();for(let t of ts)add(s,p.mip[l][t.id].all,t.w);return {c:s,tests}}}
 return {c:p.pix[y*N+x].col,tests};
}
function cond(p,x,y,k){
 let s=v3(),n=0;
 for(let t of tiles(x,y,5)){
   if(t.w===0)continue;
   let gs=p.mip[5][t.id].groups;if(!gs)return null;
   let g=gs.find(g=>g.k===k);if(g){add(s,g.s,t.w/1024);n+=t.w*g.n/1024}
 }
 if(n<.05)return null;
 return {c:mul(s,1/n),support:n};
}
function gather(p,x,y,k,side){
 let s=v3(),n=0;
 for(let t of tiles(x,y,5))for(let a=0;a<side;a++)for(let b=0;b<side;b++){
   let xx=t.i*32+Math.floor((a+.5)*32/side), yy=t.j*32+Math.floor((b+.5)*32/side);
   let z=p.pix[yy*N+xx];if(z.k===k){let w=t.w/(side*side);add(s,z.col,w);n+=w}
 }
 if(n<.05)return p.pix[y*N+x].col;
 return mul(s,1/n);
}
const specialist=(p,x,y,k)=>{let keys=new Set();for(let t of tiles(x,y,5)){if(t.w===0)continue;let gs=p.mip[5][t.id].groups;if(!gs)return false;for(let g of gs)keys.add(g.k)}let a=[...keys];return a.length===2&&Math.abs(a[0]-a[1])>=2&&keys.has(k)};
const methods=['specialistNoReject','specialist','native','gateNative','point','homogeneous','gather16','gather64','conditionedOnly','conditionedHybrid'];
const makeStats=()=>({n:0,accept:0,mae:0,max:0,acceptedErr:0,ghost:0,motion:0,motionN:0});
const reports={};
for(const held of [false,true])for(const type of cases){
 let stats=Object.fromEntries(methods.map(m=>[m,makeStats()])), prior=Object.fromEntries(methods.map(m=>[m,new Map()])),qcount=0,support=0,eligible=0,stale=0,falseValid=0,proofErr=0,depthReads=0,condNativeErr=0,condErr=0;
 const F=held?12:9;
 let p=frame(type,0,held);
 for(let f=1;f<F;f++){
  let cur=frame(type,f,held);
  for(let y=17;y<112;y+=held?7:6)for(let x=17;x<112;x+=held?7:6){
   let i=y*N+x, now=cur.pix[i], old=p.pix[i], valid=now.k===old.k;
   let truth=mix(fieldOracle(cur,x,y,now.id));
   let base=native(p,x,y),cs=null,h=null,vals={native:base,specialist:base,specialistNoReject:base};let spec=specialist(p,x,y,now.k);if(spec&&!valid)vals.specialist=null;
   if(valid){
    eligible++;if(now.id!==old.id)falseValid++;
    h=hom(p,x,y,now.k);depthReads+=h.tests;
    cs=cond(p,x,y,now.k);if(spec&&cs){vals.specialist=cs.c;vals.specialistNoReject=cs.c;}
    if(cs){
      qcount++;support+=cs.support;
      // exact same-bin independent base texel enumeration for subset, to avoid assuming exact summary correctness.
      let s=v3(),n=0;
      for(let t of tiles(x,y,5))for(let yy=t.j*32;yy<t.j*32+32;yy++)for(let xx=t.i*32;xx<t.i*32+32;xx++){
       let pp=p.pix[yy*N+xx];if(pp.k===now.k){add(s,pp.col,t.w/1024);n+=t.w/1024}
      }
      proofErr=Math.max(proofErr,...cs.c.map((v,j)=>Math.abs(v-s[j]/n)));
      condNativeErr+=err(mix(base),truth);condErr+=err(mix(cs.c),truth);
    }
    Object.assign(vals,{gateNative:base,point:old.col,homogeneous:h.c,gather16:gather(p,x,y,now.k,2),gather64:gather(p,x,y,now.k,4),conditionedOnly:cs?.c||null,conditionedHybrid:cs?.c||h.c});
   }else stale++;
   for(let m of methods){
    let c=vals[m]||null,out=c?mix(c):fallback,e=err(out,truth),s=stats[m];
    s.n++;s.mae+=e;s.max=Math.max(s.max,e);if(c){s.accept++;s.acceptedErr+=e}
    let residual=out.map((v,j)=>v-truth[j]);
    if(prior[m].has(i)){s.motion+=err(residual,prior[m].get(i));s.motionN++}
    prior[m].set(i,residual);
    if(now.id!==old.id)s.ghost+=e;
   }
  }
  p=cur;
 }
 for(let s of Object.values(stats)){s.mae/=s.n;s.acceptedErr=s.accept?s.acceptedErr/s.accept:null;s.motion/=s.motionN||1;s.ghost/=stats.native.n;}
 reports[(held?'holdout':'initial')+'-'+type]={stats,qcount,eligible,stale,falseValid,meanSupport:qcount?support/qcount:null,homogeneousMeanDepthReads:eligible?depthReads/eligible:null,proofErr,conditionedSubsetBaselineMAE:qcount?condNativeErr/qcount:null,conditionedSubsetMAE:qcount?condErr/qcount:null};
}
console.log(JSON.stringify(reports,null,2));