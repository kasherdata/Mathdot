
"use strict";
const H=[[1/Math.sqrt(2),1/Math.sqrt(6),1/Math.sqrt(12)],[-1/Math.sqrt(2),1/Math.sqrt(6),1/Math.sqrt(12)],[0,-2/Math.sqrt(6),1/Math.sqrt(12)],[0,0,-3/Math.sqrt(12)]];
const sum=x=>x.reduce((a,b)=>a+b,0),dot=(a,b)=>sum(a.map((v,i)=>v*b[i])),sub=(a,b)=>a.map((v,i)=>v-b[i]),norm=a=>Math.hypot(...a),zero=()=>Array(9).fill(0),add=(a,b)=>a.map((v,i)=>v+b[i]),tr=a=>a[0]+a[4]+a[8],det=a=>a[0]*(a[4]*a[8]-a[5]*a[7])-a[1]*(a[3]*a[8]-a[5]*a[6])+a[2]*(a[3]*a[7]-a[4]*a[6]);
function rng(seed){let s=seed>>>0;return()=>{s^=s<<13;s^=s>>>17;s^=s<<5;return(s>>>0)/4294967296}}
function pos(M,p){return [0,1,2].map(k=>M[4*k]*p[0]+M[4*k+1]*p[1]+M[4*k+2]*p[2]+M[4*k+3])}
function mix(Q,w){return [0,1,2].map(k=>sum(w.map((z,i)=>z*Q[i][k])))}
function gram(Q){let A=[0,1,2].map(k=>[0,1,2].map(j=>sum(Q.map((v,i)=>(v[k]-Q[3][k])*H[i][j]))));return Array.from({length:9},(_,i)=>sum(A.map(v=>v[Math.floor(i/3)]*v[i%3])))}
function logdet(m,reg){let a=m.slice();for(let i of [0,4,8])a[i]+=reg;let d=det(a);return d>0?Math.log(d):-Infinity}
function lower(m){let t=tr(m),e2=(t*t-dot(m,m))/2,d=det(m);return t>0&&d>1e-13*t*t*t&&e2>0?d/e2:0}
function prepare(data){let train=[],held=[];data.poses.forEach((p,i)=>(p.split==="train"?train:held).push(i));let vectors=data.vertices.map(v=>data.poses.map(p=>v.joints.map(j=>pos(p.skin[j],v.rest))));let grams=vectors.map(q=>train.map(i=>gram(q[i]))),reg=grams.map(z=>.01*sum(z.map(tr))/Math.max(1,z.length)/3);return{train,held,vectors,grams,reg}}
function select(P,n,method){
 if(method==="full")return P.train.map((_,i)=>i);
 if(method==="uniform")return Array.from({length:n},(_,k)=>Math.floor(k*P.train.length/n));
 let chosen=[],G=P.grams.map(()=>zero());
 for(let k=0;k<n;k++){let best=-Infinity,which=-1;for(let j=0;j<P.train.length;j++){if(chosen.includes(j))continue;let score=0;for(let v=0;v<G.length;v++){
   if(P.reg[v]===0)continue;score+=logdet(add(G[v],P.grams[v][j]),P.reg[v]);
  }if(score>best||which<0){best=score;which=j}}
  chosen.push(which);G=G.map((g,v)=>add(g,P.grams[v][which]));
 }
 return chosen;
}
// Reorthogonalized modified Gram-Schmidt on ≤3 columns; a rank-deficient
// complete candidate simplex is refused, even if a face might fit uniquely.
function qr(A,b){
 let n=A.length;if(!n)return[];let Q=[],R=Array.from({length:n},()=>Array(n).fill(0)),scale=Math.max(...A.map(norm));
 if(!(scale>0))return null;
 for(let j=0;j<n;j++){let v=A[j].slice();for(let pass=0;pass<2;pass++)for(let i=0;i<j;i++){let z=dot(Q[i],v);R[i][j]+=z;v=v.map((x,k)=>x-z*Q[i][k])}
  let d=norm(v);if(!(d>1e-10*scale))return null;R[j][j]=d;Q.push(v.map(x=>x/d))}
 let x=Q.map(q=>dot(q,b));for(let i=n-1;i>=0;i--)x[i]=(x[i]-sum(x.slice(i+1).map((v,k)=>v*R[i][i+1+k])))/R[i][i];return x.every(Number.isFinite)?x:null
}
function fit(Q,Y){
 let make=ids=>{let anchor=ids.at(-1),b=Y.flatMap((y,t)=>sub(y,Q[t][anchor])),A=ids.slice(0,-1).map(i=>Q.flatMap(q=>sub(q[i],q[anchor])));return{A,b}};
 let f=make([0,1,2,3]);if(!qr(f.A,f.b))return null;
 let best=null;for(let mask=1;mask<16;mask++){let ids=[0,1,2,3].filter(i=>mask&(1<<i)),a=make(ids),x=qr(a.A,a.b);if(!x)continue;
  let face=[...x,1-sum(x)];if(face.some(v=>v < -1e-10||!Number.isFinite(v)))continue;
  face=face.map(v=>Math.max(0,v));let s=sum(face),w=[0,0,0,0];ids.forEach((j,k)=>w[j]=face[k]/s);let e=sum(Q.map((q,t)=>dot(sub(mix(q,w),Y[t]),sub(mix(q,w),Y[t]))));
  if(!best||e<best.error)best={w,error:e}
 }return best;
}
function quantile(a,p){if(!a.length)return null;let v=a.slice().sort((x,y)=>x-y);return v[Math.ceil(p*v.length)-1]}
function summary(a){return a.length?{n:a.length,rms:Math.sqrt(sum(a.map(x=>x*x))/a.length),mean:sum(a)/a.length,p95:quantile(a,.95),max:Math.max(...a)}:{n:0,rms:null,mean:null,p95:null,max:null}}
function evaluate(data,budget){
 let P=prepare(data),out={},weightsAvailable=data.vertices.filter(v=>v.reference_weights!==undefined).length;
 for(let mode of ["uniform","selected","full"]){
  let ids=select(P,budget,mode),W=[],E=[],hold=[],fitErrors=[],lowInfo=0,rankRefused=0,solved=0,info=[];
  for(let v=0;v<data.vertices.length;v++){
   let record=data.vertices[v],q=P.vectors[v],Q=ids.map(i=>q[P.train[i]]),Y=ids.map(i=>record.observed[P.train[i]]),G=ids.map(i=>P.grams[v][i]).reduce(add,zero()),L=lower(G);
   let est=data.noise_bound===undefined?null:L>0?Math.sqrt(3*ids.length)*data.noise_bound/Math.sqrt(L):Infinity;
   if(est!==null&&!(est<=.15))lowInfo++;
   if(Number.isFinite(L))info.push(L);
   let f=fit(Q,Y);if(!f){rankRefused++;continue}solved++;
   fitErrors.push(Math.sqrt(f.error/ids.length));
   if(record.reference_weights!==undefined)W.push(norm(sub(f.w,record.reference_weights)));
   for(let j of P.held){let x=norm(sub(mix(q[j],f.w),record.observed[j]));E.push(x)}
   hold.push(Math.sqrt(sum(P.held.map(j=>norm(sub(mix(q[j],f.w),record.observed[j]))**2))/P.held.length));
  }
  out[mode]={selected_pose_count:ids.length,solved,rank_refused:rankRefused,low_information_estimate:data.noise_bound===undefined?null:lowInfo,lower_eigen_estimate:summary(info),weight_error:summary(W),heldout_position_error:summary(E),heldout_vertex_rms:summary(hold),train_position_rms:summary(fitErrors)};
 }
 return{vertices:data.vertices.length,train_poses:P.train.length,heldout_poses:P.held.length,complete_reference_weights:weightsAvailable,metrics:out};
}

const I=[1,0,0,0,0,1,0,0,0,0,1,0];
function mulM(a,b){let r=[];for(let i=0;i<3;i++)for(let j=0;j<4;j++)r.push(sum([0,1,2].map(k=>a[4*i+k]*b[4*k+j]))+(j===3?a[4*i+3]:0));return r}
function T(y){let a=I.slice();a[7]=y;return a}
function R(axis,t){let c=Math.cos(t),s=Math.sin(t);return axis===0?[1,0,0,0,0,c,-s,0,0,s,c,0]:axis===1?[c,0,s,0,0,1,0,0,-s,0,c,0]:[c,-s,0,0,s,c,0,0,0,0,1,0]}
function synthetic(family,seed){
 let rnd=rng(seed),holdRnd=rng(seed^0x7139ac0f),poses=[],allAngles=[],gap=.15;
 for(let i=0;i<60;i++){
  let held=i>=48,j=held?i-48:i,phase=held?2*Math.PI*holdRnd():2*Math.PI*j/48,angles=[];
  for(let b=0;b<4;b++){
   let wave=Math.sin((b+1)*phase+.3*b),a=.45*wave;
   if(family==="correlated"){a=b===0?.4*Math.sin(phase):.015*wave;if(!held&&b>0&&j%6===5&&b===1+(Math.floor(j/6)%3))a+=.7*(Math.floor(j/6)%2?1:-1);if(held&&b>0)a=.4*wave}
   if(family==="weak")a=.005*wave;
   if(family==="duplicate"&&b===3)a=0;
   angles.push(a);
  }
  let global=I.slice(),skin=[];for(let b=0;b<4;b++){global=mulM(global,mulM(T(b?gap:0),R((b+2)%3,angles[b])));skin.push(mulM(global,T(-b*gap)))}
  poses.push({split:held?"heldout":"train",skin});allAngles.push(angles);
 }
 let vertices=[];for(let i=0;i<20;i++){
  let y=.45*(i+.5)/20,rest=[.07*(rnd()-.5),y,.07*(rnd()-.5)],joints=[0,1,2,3],j=Math.min(2,Math.floor(y/gap)),t=y/gap-j,w=[0,0,0,0];w[j]=1-t;w[j+1]=t;
  if(i%5===0){w=[.1+rnd(),.1+rnd(),.1+rnd(),.1+rnd()];let s=sum(w);w=w.map(z=>z/s)}
  if(i%7===0){w=[0,0,0,0];w[Math.round(y/gap)]=1}
  let observed=poses.map((p,index)=>{let val=[0,0,0];for(let b=0;b<4;b++){let x=rest[0],y=rest[1]-b*gap,z=rest[2];for(let k=b;k>=0;k--){let c=Math.cos(allAngles[index][k]),s=Math.sin(allAngles[index][k]),axis=(k+2)%3;[x,y,z]=axis===0?[x,c*y-s*z,s*y+c*z]:axis===1?[c*x+s*z,y,-s*x+c*z]:[c*x-s*y,s*x+c*y,z];if(k)y+=gap}val[0]+=w[b]*x;val[1]+=w[b]*y;val[2]+=w[b]*z}return p.split==="train"?val.map(x=>x+.0005*(2*rnd()-1)):val});
  vertices.push({rest,joints,observed,reference_weights:w});
 }
 return{schema:1,observation_source:"synthetic_reference",weights_source:"independent_reference",noise_bound:.0005,poses,vertices}
}
function validate(data){
 const vec=(x,n,limit)=>Array.isArray(x)&&x.length===n&&x.every(v=>typeof v==="number"&&Number.isFinite(v)&&Math.abs(v)<=limit);
 function fail(){throw Error("input invalid or out of scope")}
 if(!data||data.schema!==1||!["synthetic_reference","independent_native"].includes(data.observation_source)||!Array.isArray(data.poses)||!Array.isArray(data.vertices)||data.poses.length<3||data.poses.length>128||data.vertices.length<1||data.vertices.length>256)fail();
 if(data.noise_bound!==undefined&&(!Number.isFinite(data.noise_bound)||data.noise_bound<0||data.noise_bound>100))fail();
 let n=data.poses.length,J=data.poses[0]?.skin?.length;if(!Number.isInteger(J)||J<4||J>32)fail();
 for(let p of data.poses)if(!p||!["train","heldout"].includes(p.split)||!Array.isArray(p.skin)||p.skin.length!==J||!p.skin.every(x=>vec(x,12,1e4)))fail();
 for(let v of data.vertices){
  if(!v||!vec(v.rest,3,1e4)||!Array.isArray(v.joints)||v.joints.length!==4||new Set(v.joints).size!==4||!v.joints.every(x=>Number.isInteger(x)&&x>=0&&x<J)||!Array.isArray(v.observed)||v.observed.length!==n||!v.observed.every(x=>vec(x,3,1e8)))fail();
  if(v.reference_weights!==undefined&&(data.weights_source!=="independent_reference"||!vec(v.reference_weights,4,1)||v.reference_weights.some(x=>x<0)||Math.abs(sum(v.reference_weights)-1)>1e-8))fail();
 }
 let train=data.poses.filter(p=>p.split==="train").length;if(train<2||train===n)fail();
 return train;
}
function combine(rows){let out={};for(const mode of ["uniform","selected","full"]){let rr=rows.map(x=>x.metrics[mode]),avg=k=>sum(rr.map(v=>v[k]))/rr.length,metrics={solved:sum(rr.map(v=>v.solved)),rank_refused:sum(rr.map(v=>v.rank_refused)),low_information_estimate:sum(rr.map(v=>v.low_information_estimate)),weight_rms:rr.some(v=>v.weight_error.n)?Math.sqrt(sum(rr.map(v=>(v.weight_error.rms??0)**2*v.weight_error.n))/sum(rr.map(v=>v.weight_error.n))):null,heldout_rms:rr.some(v=>v.heldout_position_error.n)?Math.sqrt(sum(rr.map(v=>(v.heldout_position_error.rms??0)**2*v.heldout_position_error.n))/sum(rr.map(v=>v.heldout_position_error.n))):null,heldout_worst:rr.some(v=>v.heldout_position_error.n)?Math.max(...rr.map(v=>v.heldout_position_error.max??0)):null};out[mode]=metrics}
 return out;
}
function testSynthetic(){
 let results={};for(const family of ["mixed","correlated","weak","duplicate"]){let rows=[],wins=0,loss=0,ties=0;for(let seed=1;seed<=12;seed++){let data=synthetic(family,seed+1000),train=validate(data),r=evaluate(data,8);rows.push(r);let a=r.metrics.uniform.heldout_position_error.rms,b=r.metrics.selected.heldout_position_error.rms;if(a===null||b===null)continue;if(b<a-1e-12)wins++;else if(b>a+1e-12)loss++;else ties++}
 results[family]={rigs:12,wins,loss,ties,metrics:combine(rows)};
 }
 // A heldout/reference-only mutation must leave training selection and fit unchanged.
 let control=synthetic("mixed",7721),P=prepare(control),ids=select(P,8,"selected"),before=evaluate(control,8);
 control.vertices.forEach(v=>{v.reference_weights=[1,0,0,0];v.observed=v.observed.map((x,i)=>control.poses[i].split==="heldout"?[1000,1000,1000]:x)});
 let same=JSON.stringify(ids)===JSON.stringify(select(prepare(control),8,"selected")),after=evaluate(control,8);let fitSame=JSON.stringify(before.metrics.selected.train_position_rms)===JSON.stringify(after.metrics.selected.train_position_rms);
 if(!same||!fitSame||results.duplicate.metrics.uniform.rank_refused!==240||results.duplicate.metrics.selected.rank_refused!==240)throw Error("negative fixture failed");
 let noReference=synthetic("mixed",42);noReference.vertices.forEach(v=>delete v.reference_weights);delete noReference.noise_bound;let n=evaluate(noReference,8);
 if(n.complete_reference_weights!==0||n.metrics.selected.weight_error.n!==0||n.metrics.selected.low_information_estimate!==null)throw Error("missing reference handling");
 let malformed=0;for(let mutate of [d=>d.vertices[0].joints=[0,0,2,3],d=>d.poses[0].split="other",d=>d.vertices[0].observed.pop(),d=>d.vertices[0].rest[0]=Infinity,d=>delete d.weights_source,d=>d.poses[0].skin[0][0]=10001]){let d=synthetic("mixed",1);mutate(d);try{validate(d)}catch(_){malformed++}}if(malformed!==6)throw Error("malformed input accepted");
 return{results,negative_controls:{malformed_input_rejections:malformed,selection_independent_of_reference_and_heldout:same,fit_independent_of_reference_and_heldout:fitSame,duplicate_rank_refused:240,missing_reference_weight_metrics_omitted:true}};
}

if (require.main===module){
 try {
  const args=process.argv.slice(2);
  if(args.length===0||(args.length===1&&args[0]==="--synthetic"))console.log(JSON.stringify(testSynthetic(),null,2));
  else {
   if(args.length!==4||args[0]!=="--input"||args[2]!=="--budget"||!/^[0-9]{1,3}$/.test(args[3]))throw Error("args");
   const fs=require("node:fs"),fd=fs.openSync(args[1],"r");let data;
   try{const st=fs.fstatSync(fd);if(!st.isFile()||st.size<2||st.size>16*1024*1024)throw Error("size");let b=Buffer.alloc(st.size+1),n=0;
    while(n<b.length){let k=fs.readSync(fd,b,n,b.length-n,null);if(!k)break;n+=k}
    if(n!==st.size)throw Error("file changed");data=JSON.parse(b.subarray(0,n).toString("utf8"));
   }finally{fs.closeSync(fd)}
   const train=validate(data),budget=Number(args[3]);if(data.observation_source!=="independent_native"||budget<2||budget>train)throw Error("scope");
   console.log(JSON.stringify(evaluate(data,budget),null,2));
  }
 }catch(_){console.error("Input refused or diagnostic could not run. See the local schema and bounds in README.md.");process.exitCode=2}
}

// Fixed local adapter export; original core source retained byte-for-byte.
module.exports = { validate, evaluate };
