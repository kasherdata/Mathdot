// Source-first whole material tier planning on projected demand from the compact scene.
// Run node witness.mjs with catalog fixture JSON files. Pure deterministic V8 witness(data).
function witness(data){
const N=128,M=6,W=48,H=27,T=48,STAGE=["point","trilinear","aniso4","aniso8"],BUDGET=[112*1024,160*1024,224*1024,288*1024],TEMP=67584,align=x=>Math.ceil((x+64)/256)*256;
const arr=(n,f)=>Array.from({length:n},(_,i)=>f(i)),sum=a=>a.reduce((x,y)=>x+y,0),wrap=x=>x-Math.floor(x),sq=x=>x*x;
function sigma(a,b,c,d){let s=a*a+b*b+c*c+d*d,det=Math.abs(a*d-b*c),hi=Math.sqrt((s+Math.sqrt(Math.max(0,s*s-4*det*det)))*.5),lo=det/Math.max(hi,1e-15);return [Math.log2(Math.max(hi*N*H/540,1e-8)),hi/Math.max(lo,1e-12)]}
let sc=[];for(let i=0;i<9;i++){let z=2+i*2.7;for(let side of [-1,1])sc.push({x:side*(2.1+.5*Math.sin(i)),y:1.3,z,w:1.15,h:1.3,m:(i+(side>0?2:0))%M,r:1+(i%3===0?1:0),off:.13*i});sc.push({x:Math.sin(i*2)*.9,y:2.6,z:z+.4,w:.55,h:.5,m:(i+3)%M,r:1,off:.21*i})}
sc.push({x:0,y:2,z:27,w:8,h:3,m:2,r:2,off:0});
function query(path,t,x,y){
 let a=t/(T-1),cx=path===0?.7*Math.sin(a*8):.8*Math.sin(t*.68),cz=path===0?-1+18*a:t<T/2?2.5:13.5,cy=1.65,yaw=path===0?.18*Math.sin(a*11):.44*Math.sin(t*.49),ux=(x+.5-W/2)/(H/2)*.62,vy=(H/2-y-.5)/(H/2)*.62-.1;
 let c=Math.cos(yaw),s=Math.sin(yaw),dx=s+ux*c,dz=c-ux*s,dy=vy,best=Infinity,out=null;
 // desired texture mip from analytic UV derivatives with proxy-to-540p scale.
 let delta=2*.62/H;
 for(let p of sc){let h=(p.z-cz)/dz;if(!(h>0&&h<best))continue;let xx=cx+h*dx,yy=cy+h*dy;if(Math.abs(xx-p.x)>p.w||Math.abs(yy-p.y)>p.h)continue;
  let dh=h*s/dz, ddx=(h*c+dh*dx)/(2*p.w)*p.r*delta, ddy=dh*dy/(2*p.h)*p.r*delta, dv=h/(2*p.h)*p.r*delta;
  best=h;out=[p.m,wrap((xx-p.x+p.w)/(2*p.w)*p.r+p.off),wrap((p.y+p.h-yy)/(2*p.h)*p.r+p.off),...sigma(ddx,0,ddy,dv)]
 }
 if(dy<0){let h=-cy/dy;if(h<best){let xx=cx+h*dx,zz=cz+h*dz;if(Math.abs(xx)<8&&zz>-3&&zz<28){let ddx=h*c*delta/4,ddz=-h*s*delta/4,dh=cy/(dy*dy)*delta;out=[0,wrap(xx/4),wrap(zz/4),...sigma(ddx,dx*dh/4,ddz,dz*dh/4)]}}}return out
}

function demand(path,t){let D=arr(M,()=>arr(4,()=>0)),vis=0;for(let y=0;y<H;y++)for(let x=0;x<W;x++){let q=query(path,t,x,y);if(!q)continue;let [m,,,lod,r]=q,k=r>=6?3:r>=3?2:lod<0?0:1;D[m][k]++;vis++}return {D,vis}}
let F=arr(2,p=>arr(T,t=>demand(p,t)));
function combine(F){let n=0,D=arr(M,()=>arr(4,()=>0));for(let f of F){n+=f.vis;for(let m=0;m<M;m++)for(let k=0;k<4;k++)D[m][k]+=f.D[m][k]}return {D,vis:n}}
function known(v){return STAGE.every(k=>v[k]&&Number.isFinite(v[k].shade))&&Number.isFinite(v.motion_delta_rmse)&&Number.isFinite(v.motion_delta_p99)}
function nativeOK(v,platform){return v.name.startsWith("BC")||platform==="dual"}
function metric(v,k){return v[k]||null}
function rank(v){return sum(STAGE.map(k=>sq(v[k]?.shade??Math.max(v.point.shade,v.trilinear.shade))))+sq(v.motion_delta_rmse||0)}
function codecGate(f,platform,profile,alphaStrict=false){
 let c=f.codec;if(!c)return {ok:false,reasons:["no matched validated candidate"]};let reasons=[];
 if(platform!=="dual")reasons.push("ASTC base/overlay not supported by BC-only platform");
 if(!known(c))reasons.push("missing matched anisotropy/motion");
 if(!c.local_all_pass||c.local_pass!==c.local_total)reasons.push("local gate missing/fail");
 if(f.id==="cutout"&&(!c.exact_alpha_chain||STAGE.some(k=>c[k].alpha_class!==0)))reasons.push("exact cutout failed");
 if(STAGE.some(k=>(c[k]?.alpha_class??1)!==0))reasons.push("alpha class");
 let n=f.native.filter(v=>nativeOK(v,platform)&&known(v)&&v.bytes<=1.15*c.bytes).sort((a,b)=>rank(a)-rank(b))[0];
 if(!n)reasons.push("no matched native comparison within 15% bytes");
 if(n){
  let tight=profile==="strict",shade=tight?1.05:1.20,chan=tight?1.10:1.25,offset=tight?.0005:.002,normal=tight?1.10:1.25,angle=tight?.1:.5,motion=tight?1.10:1.25;
  for(let k of STAGE){let a=c[k],b=n[k];for(let p of ["rgb","rough","ao","metal"])if(a[p]>b[p]*chan+offset)reasons.push(k+"."+p);
   if(a.shade>b.shade*shade+1e-9)reasons.push(k+".shade");
   if(a.shade_p99>b.shade_p99*(tight?1.15:1.3)+1e-9)reasons.push(k+".shade_p99");
   if(a.normal_p99>Math.min(8,b.normal_p99*normal+angle))reasons.push(k+".normal_p99");
  }
  if(c.motion_delta_rmse>n.motion_delta_rmse*motion+1e-9)reasons.push("motion_rmse");
  if(c.motion_delta_p99>n.motion_delta_p99*(tight?1.15:1.3)+1e-9)reasons.push("motion_p99");
 }
 return {ok:reasons.length===0,reasons,nativeComparator:n?.name,profile}
}
function options(platform,profile,custom,alphaStrict){
 return data.fixtures.map((f,m)=>{
  let native=f.native.filter(v=>nativeOK(v,platform)&&known(v));
  // No matched elongated/motion data: retain full native fallback, score only known point/trilinear proxy.
  if(!native.length){let name=platform==="dual"?"ASTC4":"BC-full";native=f.native.filter(v=>v.name===name)}
  if(alphaStrict&&f.id==="cutout")native=native.filter(v=>STAGE.every(k=>v[k]?.alpha_class===0));
  let gt=codecGate(f,platform,profile,alphaStrict);
  let all=native.map(v=>({...v,native:true}));
  if(custom&&gt.ok)all.push({...f.codec,native:false});
  return all.map(v=>{
   let q=v.native?1:(f.config.includes("product3")?3:1),planes=v.native?(v.name.startsWith("ASTC")&&f.id!=="cutout"?2:3):2;
   // Explicit per-point buffer work proxy (descriptor/index/amplitude/dict reads). No measured GPU timing.
   let tex=arr(4,k=>planes*(v.native?(k>=2?8:1):(k===0?4:k===1?8:64)));
   let buf=arr(4,k=>v.native?0:(4+5*q+(v.name.includes("overlay")?3:0)+(f.id==="cutout"?2:0))*(k===0?4:k===1?8:64));
   let err=STAGE.map(k=>sq(v[k]?.shade??Math.max(v.point.shade,v.trilinear.shade)));
   let normal=STAGE.map(k=>v[k]?.normal_p99??Math.max(v.point.normal_p99,v.trilinear.normal_p99));
   return {name:v.name,bytes:align(v.bytes),payload:v.bytes,tex,buf,err,normal,motion:v.motion_delta_rmse??null,alpha:STAGE.map(k=>v[k]?.alpha_class??null),verifiedAll:known(v),native:v.native}
  })
 })
}
function cross(O){
 if(O.some(x=>!x.length))return [];
 let a=[];function go(i,S,b){if(i===O.length){a.push({s:S.slice(),b});return}for(let j=0;j<O[i].length;j++){S.push(j);go(i+1,S,b+O[i][j].bytes);S.pop()}}go(0,[],0);return a
}
const CACHE=new WeakMap(),REF=data.fixtures.map(f=>{let v=f.native.find(x=>x.name==="BC-full");return STAGE.map(k=>sq(v[k]?.shade??Math.max(v.point.shade,v.trilinear.shade)))});
function contributions(O,F){
 let cache=CACHE.get(F);if(!cache){cache=new WeakMap();CACHE.set(F,cache)}let C=cache.get(O);if(C)return C;
 C=O.map((a,m)=>a.map(v=>{let z=[0,0,0,0,0,0,0];for(let k=0;k<4;k++){let w=F.D[m][k];z[0]+=w*v.err[k];z[1]+=w*v.err[k]/Math.max(REF[m][k],1e-20);z[2]+=w*v.tex[k];z[3]+=w*v.buf[k];if(!v.verifiedAll&&k>=2)z[4]+=w;if(v.motion!==null){z[5]+=w*sq(v.motion);z[6]+=w}}return z}));cache.set(O,C);return C
}
function stats(O,S,F,normalized=false,bufPrice=.25){
 let C=contributions(O,F),z=[0,0,0,0,0,0,0];for(let m=0;m<M;m++){let a=C[m][S[m]];for(let i=0;i<7;i++)z[i]+=a[i]}
 return {err:z[0]/F.vis,norm:z[1]/F.vis,tex:z[2]/F.vis,buf:z[3]/F.vis,work:(z[2]+bufPrice*z[3])/F.vis,unknownFraction:z[4]/F.vis,motion:z[6]?Math.sqrt(z[5]/z[6]):null}
}
function objective(stats,norm){return norm?stats.norm:stats.err}
function choose(O,C,F,B,limit=Infinity,baseWork=1,norm=false,old=null,lock=null,up=TEMP,pen=0,bufPrice=.25){
 let best=null,bv=Infinity;
 for(let x of C){if(x.b>B)continue;let u=0,changes=0,ok=true;if(old)for(let m=0;m<M;m++)if(x.s[m]!==old[m]){if(lock?.[m]){ok=false;break}u+=O[m][x.s[m]].bytes;changes++}if(!ok||u>up)continue;
  let st=stats(O,x.s,F,norm,bufPrice);if(st.work>baseWork*limit+1e-10)continue;let value=objective(st,norm)+pen*changes;
  if(value<bv-1e-15){best={...x,stat:st,u,changes,value};bv=value}
 }return best
}
// Independent memory-only static exact DP, used to verify enumerator under each budget.
function dp(O,F,B,norm=false){
 let units=B>>8,z=new Float64Array(units+1).fill(Infinity);z[0]=0;
 for(let m=0;m<M;m++){let y=new Float64Array(units+1).fill(Infinity),ref=data.fixtures[m].native.find(x=>x.name==="BC-full");
  for(let o of O[m]){let v=0;for(let k=0;k<4;k++){let r=sq(ref[STAGE[k]]?.shade??Math.max(ref.point.shade,ref.trilinear.shade));v+=F.D[m][k]*o.err[k]/(norm?Math.max(r,1e-20):1)/F.vis}
   let u=o.bytes>>8;for(let b=0;b+u<=units;b++)y[b+u]=Math.min(y[b+u],z[b]+v)
  }z=y
 }return Math.min(...z)
}
function staticGreedy(O,F,B,norm){
 if(O.some(x=>!x.length))return null;
 let S=O.map(a=>a.reduce((j,x,i)=>x.bytes<a[j].bytes?i:j,0)),bytes=sum(S.map((s,m)=>O[m][s].bytes));if(bytes>B)return null;
 while(true){let val=objective(stats(O,S,F),norm),best=null,rate=0;
  for(let m=0;m<M;m++)for(let j=0;j<O[m].length;j++){if(j===S[m])continue;let d=O[m][j].bytes-O[m][S[m]].bytes;if(d<=0||bytes+d>B)continue;let q=S.slice();q[m]=j;let v=objective(stats(O,q,F),norm),r=(val-v)/d;if(r>rate){rate=r;best={q,d}}}
  if(!best)break;S=best.q;bytes+=best.d
 }return {s:S,b:bytes,stat:stats(O,S,F)}
}
function baselineWork(F,platform){let w=0;for(let m=0;m<M;m++)for(let k=0;k<4;k++)w+=F.D[m][k]*(platform==="dual"&&m!==4?2:3)*(k>=2?8:1);return w/F.vis}
function row(O,P){if(!P)return null;return {bytes:P.b,tiers:P.s.map((j,m)=>O[m][j].name),shadeRms:Math.sqrt(P.stat.err),normalizedRms:Math.sqrt(P.stat.norm),work:P.stat.work,tex:P.stat.tex,buf:P.stat.buf,unknownFraction:P.stat.unknownFraction,motion:P.stat.motion,cutoutAlpha:O[4][P.s[4]].alpha}}
function run(O,C,F,B,platform,limit,norm,bufPrice=.25){
 let old=O.map(a=>a.reduce((j,x,i)=>x.bytes<a[j].bytes?i:j,0)),b=sum(old.map((j,m)=>O[m][j].bytes));if(b>B||O.some(x=>!x.length))return null;
 let age=arr(M,()=>1000),pending=null,uploads=0,changes=0,peak=b,evalN=0,work=0,tex=0,buf=0,err=0,nr=0,unknown=0,maxWork=0,violate=0,holdRefuse=0,vis=0,popProxy=0,frames={},t0=0;
 for(let t=0;t<F.length;t++){
  age=age.map(x=>x+1);let before=old;
  if(pending&&pending.t===t){old=pending.s;uploads+=pending.u;for(let m=0;m<M;m++)if(old[m]!==before[m]){age[m]=0;changes++}pending=null}
  let f=F[t],base=baselineWork(f,platform),z=stats(O,old,f,norm,bufPrice),v=f.vis;vis+=v;work+=z.work*v;tex+=z.tex*v;buf+=z.buf*v;err+=z.err*v;nr+=z.norm*v;unknown+=z.unknownFraction*v;maxWork=Math.max(maxWork,z.work/base);violate+=+(z.work>base*limit+1e-10);
  peak=Math.max(peak,sum(old.map((j,m)=>O[m][j].bytes)));
  // Unknown real codec-switch pop: report count only, plus scalar quality change proxy; not image pop.
  if(before!==old)popProxy+=Math.abs(z.err-stats(O,before,f,norm,bufPrice).err)*v;
  let names=old.map((j,m)=>O[m][j].name).join("|");frames[names]=(frames[names]||0)+1;
  if(t<1||pending)continue;let prev=F[t-1],basePrev=baselineWork(prev,platform),lock=age.map(x=>x<6);
  let current=stats(O,old,prev,norm,bufPrice),pen=.015*objective(current,norm),p=choose(O,C,prev,B,limit,basePrev,norm,old,lock,TEMP,pen,bufPrice);evalN++;
  if(!p){holdRefuse++;continue}
  if(p.changes)pending={t:t+2,s:p.s,u:p.u}
 }
 return {shadeRms:Math.sqrt(err/vis),normalizedRms:Math.sqrt(nr/vis),work:work/vis,tex:tex/vis,buf:buf/vis,unknownFraction:unknown/vis,maxWorkRatio:maxWork,workViolationFrames:violate,holdRefuse,uploads,changes,peak,staging: TEMP,pendingAbandonedBytes:pending?pending.u:0,qualityDeltaProxy:popProxy/vis,frameTierPatterns:frames,evalN}
}
let G={},checks=0,maxDP=0,outputs={};
for(let platform of ["bcOnly","dual"])for(let profile of ["strict","balanced"]){G[platform+":"+profile]=data.fixtures.map(f=>[f.id,codecGate(f,platform,profile)]);}
for(let platform of ["bcOnly","dual"])for(let profile of ["balanced"])for(let custom of [false,true])for(let alpha of [false,true]){
 let id=[platform,profile,custom?"custom":"native",alpha?"exactAlpha":"nativeAlpha"].join(":");
 let O=options(platform,profile,custom,alpha),C=cross(O),R={options:O,combos:C.length,budgets:{}};
 if(!C.length){R.refusal="no complete legal option set, preserve original/fallback requiring new validated route";outputs[id]=R;continue}
 let avg=combine(F.flat()),bw=baselineWork(avg,platform);
 for(let B of BUDGET){let z={};for(let norm of [false,true]){let N0=norm?"normalized":"raw",res={};let static0=choose(O,C,avg,B,Infinity,bw,norm);
  let d=dp(O,avg,B,norm);if(static0){maxDP=Math.max(maxDP,Math.abs(static0.value-d));if(maxDP>1e-10)throw Error("DP disagreement");checks++}else if(Number.isFinite(d))throw Error("DP feasible");
  res.staticOracle=row(O,static0);res.staticGreedy=row(O,staticGreedy(O,avg,B,norm));
  // Per-material local rule: lowest-byte quality-gated option. No scene weights.
  let low=O.map(a=>a.reduce((j,x,i)=>x.bytes<a[j].bytes?i:j,0)),bb=sum(low.map((j,m)=>O[m][j].bytes));res.staticCheapest=bb<=B?row(O,{s:low,b:bb,stat:stats(O,low,avg)}):null;
  for(let limit of [1,2,4,Infinity]){let k=Number.isFinite(limit)?String(limit):"unlimited",p=choose(O,C,avg,B,limit,bw,norm);res["staticWork"+k]=row(O,p);
   if(norm&&[2,Infinity].includes(limit)){res["dynamicWork"+k]=F.map(f=>run(O,C,f,B,platform,limit,norm))}
  }z[N0]=res
 }R.budgets[B]=z}
 outputs[id]=R
}
// Explicitly authored appearance-only choices separate from authored-pixel fidelity scores.
function microSelect(platform,requests){
 return requests.map(q=>{let x=data.microtiles.materials.find(x=>x.name===q.asset),why=null; if(!q.authoredAppearance)why="no appearance-only authorization";else if(platform!=="dual")why="recorded ASTC base unavailable";else if(q.alpha||q.displacement)why="actual silhouette/displacement cannot be substituted";else if(!x?.chosen||!x.shaderShapedValidated)why="heldout appearance/shader-shaped gate absent";else if(q.physical&&!(q.asset==="wood_floor"&&x.physical))why="no continuously height-derived variant";
  if(why)return {asset:q.asset,accepted:false,why};
  if(q.physical){let v=x.physical;return {asset:q.asset,accepted:true,kind:v.config,bytes:align(v.heldout["0"].bytes),payload:v.heldout["0"].bytes,work:"four gathers+one material sample per active slot + native ASTC base",distributionError:Object.values(v.heldout).map(x=>x.shade_distribution.quantile_mae),physicalFD:v.model.gradient_relative_RMSE}}
  return {asset:q.asset,accepted:true,kind:x.chosen[0],bytes:align(x.chosen[1]),payload:x.chosen[1],logicalDetailSamples:x.chosen[2],distributionError:x.chosen[3],physical:false}
 })
}
let requests=[{asset:"wood_floor",authoredAppearance:true},{asset:"fabric_leather_01",authoredAppearance:true},{asset:"rock_04",authoredAppearance:true},{asset:"denim_fabric",authoredAppearance:true},{asset:"ToyCar",authoredAppearance:false},{asset:"wood_floor",authoredAppearance:true,physical:true},{asset:"fabric_leather_01",authoredAppearance:true,physical:true},{asset:"wood_floor",authoredAppearance:true,displacement:true}];

// Robust extensions: finite camera-trace envelope and separate explicitly authorized appearance ledger.
function envelope(O,C,train,Ftest,B,platform,limit){
 let avg=combine(train),test=combine(Ftest),best=null,bv=Infinity,feasible=0;
 for(let q of C){if(q.b>B)continue;let trainMax=0,ok=true;for(let f of train){let st=stats(O,q.s,f),w=st.work/baselineWork(f,platform);trainMax=Math.max(trainMax,w);if(w>limit+1e-10){ok=false;break}}if(!ok)continue;feasible++;
  let s=stats(O,q.s,avg),v=s.norm;if(v<bv){bv=v;best={...q,stat:s,trainMax}}
 }if(!best)return {feasible};
 let st=stats(O,best.s,test),worst=0,viol=0;for(let f of Ftest){let w=stats(O,best.s,f).work/baselineWork(f,platform);worst=Math.max(worst,w);viol+=+(w>limit+1e-10)}
 return {feasible,selected:row(O,best),trainMax:best.trainMax,testWorst:worst,testViolationFrames:viol,testNormalizedRms:Math.sqrt(st.norm),testShadeRms:Math.sqrt(st.err)}
}
function modeSafe(O,platform,limit){
 return O.map((a,m)=>a.filter(v=>STAGE.every((_,k)=>(v.tex[k]+.25*v.buf[k])/((platform==="dual"&&m!==4?2:3)*(k>=2?8:1))<=limit+1e-10)))
}
let robust={};
for(let alpha of [false,true]){let O=options("dual","balanced",true,alpha),C=cross(O),z={};
 for(let B of BUDGET){let p={};for(let limit of [2,4]){p["walkTrain"+limit]=envelope(O,C,F[0],F[1],B,"dual",limit);p["bothTraceOracle"+limit]=envelope(O,C,F.flat(),F.flat(),B,"dual",limit)}
  for(let limit of [2,4,8,16]){let q=modeSafe(O,"dual",limit),s=cross(q),a=choose(q,s,combine(F.flat()),B,Infinity,1,true);p["anyView"+limit]=a?row(q,a):null}
  z[B]=p
 }robust[alpha?"exactAlpha":"nativeAlpha"]=z
}
function appearanceLedger(){
 let source=combine(F.flat()),marks=[0,2],D=source.D.map((a,i)=>marks.includes(i)?[0,0,0,0]:a.slice()),vis=sum(D.map(sum)),visible=source.vis-vis,cf={D,vis},O=options("dual","balanced",true,false),apps=microSelect("dual",[{asset:"wood_floor",authoredAppearance:true},{asset:"fabric_leather_01",authoredAppearance:true}]);if(apps.some(x=>!x.accepted))return null;
 let ledger={visibleFraction:visible/source.vis,authoredFraction:vis/source.vis,marks:marks.map((m,j)=>[data.fixtures[m].id,apps[j]]),budgets:{}};
 for(let mode of ["pinNativeASTC8","pinAppearanceMicrotile"]){
  let q=O.map((a,m)=>{if(!marks.includes(m))return a;let j=marks.indexOf(m),native=data.fixtures[m].native.find(v=>v.name==="ASTC8"),b=mode==="pinNativeASTC8"?align(native.bytes):apps[j].bytes;
   return [{name:mode==="pinNativeASTC8"?native.name:"authored appearance "+apps[j].kind,bytes:b,payload:mode==="pinNativeASTC8"?native.bytes:apps[j].payload,tex:[0,0,0,0],buf:[0,0,0,0],err:[0,0,0,0],normal:[0,0,0,0],motion:null,alpha:[null,null,null,null],verifiedAll:false,native:mode==="pinNativeASTC8"}]
  });let c=cross(q),fixed=sum(marks.map(m=>q[m][0].bytes)),visibleWork=0;for(let m of marks){let j=marks.indexOf(m),calls=mode==="pinNativeASTC8"?2:2+apps[j].logicalDetailSamples;for(let k=0;k<4;k++)visibleWork+=source.D[m][k]*calls*(k>=2?8:1)}
  ledger[mode]={fixedBytes:fixed,visibleWorkPerScenePoint:visibleWork/source.vis};
  for(let B of BUDGET){let d=choose(q,c,cf,B,Infinity,1,true);let z=ledger.budgets[B]||(ledger.budgets[B]={});z[mode]=d?{...row(q,d),combinedLogicalWork:(d.stat.work*vis+visibleWork)/source.vis,meaning:"RMS only over remaining exact-authored materials; appearance metrics intentionally excluded"}:null}
 }
 return ledger
}
let appearanceBudget=appearanceLedger();
return {config:{objects:sc.length+1,W,H,T,budgets:BUDGET,temp:TEMP,materialIDs:data.fixtures.map(x=>x.id),platforms:["bcOnly","dual"],provenance:data.pinned,units:"source-quantization measured shade errors weighted by projected scene demand, NOT image rendering"},demand:F.map(f=>combine(f)),gates:G,checks:{checks,maxDP},outputs,appearance:{requests,bcOnly:microSelect("bcOnly",requests),dual:microSelect("dual",requests)},otherCandidate:data.otherCandidate.note,robust,appearanceBudget}
}
if(typeof process!=="undefined"&&process.versions?.node)import("node:fs").then(({readFileSync})=>{const dir=process.argv[1].replace(/[^/\\]*$/,"");const manifest=JSON.parse(readFileSync(dir+"catalog.json","utf8"));manifest.fixtures=manifest.files.map(x=>JSON.parse(readFileSync(dir+x,"utf8")));console.log(JSON.stringify(witness(manifest),null,2))});
