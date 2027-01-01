
const abs=x=>x<0n?-x:x,rat=(n,d)=>[n,d],cmp=(a,b)=>{let x=a[0]*b[1]-b[0]*a[1];return x<0n?-1:x>0n?1:0;},min=(a,b)=>cmp(a,b)<=0?a:b,max=(a,b)=>cmp(a,b)>=0?a:b;
function isqrt(x){if(x<2n)return x;let r=1n<<BigInt(Math.ceil(x.toString(2).length/2));for(;;){let y=(r+x/r)/2n;if(y>=r)return r;r=y;}}
function validate(input){let {times,values,tolerance,velocity,protectedKeys,scope}=input;let n=times?.length??0,d=values?.[0]?.length??0;if(scope!=='authored-plain-linear-nonloop-exact-integer-track'||!Array.isArray(times)||!Array.isArray(values)||n<2||n>8192||values.length!==n||![1,2,3].includes(d)||times.some((t,i)=>!Number.isSafeInteger(t)||Math.abs(t)>2**30||(i&&t<=times[i-1]))||values.some(v=>!Array.isArray(v)||v.length!==d||v.some(x=>!Number.isSafeInteger(x)||Math.abs(x)>2**30))||!Number.isSafeInteger(tolerance)||tolerance<0||tolerance>2**30||velocity!==null&&(!Array.isArray(velocity)||velocity.length!==2||velocity.some(x=>!Number.isSafeInteger(x)||x<0||x>2**30)||velocity[1]===0)||!Array.isArray(protectedKeys)||protectedKeys.some(k=>!Number.isInteger(k)||k<0||k>=n))throw Error('unsupported source/interpolation/bounds/metadata');return{n,d,T:times.map(BigInt),V:values.map(v=>v.map(BigInt)),e:BigInt(tolerance),vel:velocity===null?null:velocity.map(BigInt),P:new Set([0,n-1,...protectedKeys])};}
function empty(d){return Array.from({length:d},()=>[null,null]);}
function extend(box,lo,hi){for(let k=0;k<box.length;k++){box[k][0]=box[k][0]===null?lo[k]:max(box[k][0],lo[k]);box[k][1]=box[k][1]===null?hi[k]:min(box[k][1],hi[k]);}}
function impossible(box){return box.some(([a,b])=>a!==null&&b!==null&&cmp(a,b)>0);}
function inside(box,s){return box.every(([a,b],k)=>(a===null||cmp(a,s[k])<=0)&&(b===null||cmp(s[k],b)<=0));}
function extendPos(box,V,T,i,j,e){let dt=T[j]-T[i];extend(box,V[j].map((v,k)=>rat(v-V[i][k]-e,dt)),V[j].map((v,k)=>rat(v-V[i][k]+e,dt)));}
function extendVel(box,V,T,j,num,den){let dt=T[j]-T[j-1];extend(box,V[j].map((v,k)=>rat((v-V[j-1][k])*den-num*dt,dt*den)),V[j].map((v,k)=>rat((v-V[j-1][k])*den+num*dt,dt*den)));}
function exactEdge(T,V,i,j,e,vel,counter){let D=T[j]-T[i],dv=V[j].map((v,k)=>v-V[i][k]);for(let k=i+1;k<j;k++){if(counter)counter.points++;let dt=T[k]-T[i],q=dv.reduce((s,v,a)=>{let z=v*dt-(V[k][a]-V[i][a])*D;return s+z*z;},0n);if(q>e*e*D*D)return false;}
if(vel)for(let k=i+1;k<=j;k++){if(counter)counter.velPoints++;let dt=T[k]-T[k-1],q=dv.reduce((s,v,a)=>{let z=v*dt-(V[k][a]-V[k-1][a])*D;return s+z*z;},0n);if(q*vel[1]*vel[1]>vel[0]*vel[0]*D*D*dt*dt)return false;}return true;}
function reduce(input,mode='hybrid',limits={}){let n=input.times?.length??0,all=n<=8192?Array.from({length:n},(_,i)=>i):[],count={edges:0,outerReject:0,innerAccept:0,exact:0,points:0,velPoints:0,breaks:0,shortcuts:0},deadline=Date.now()+Math.min(120000,Math.max(1,limits.ms??120000)),cap=Math.min(20000000,Math.max(1,limits.work??20000000));
const budgetCheck=()=>{if(count.edges+count.points+count.velPoints>cap||Date.now()>deadline)throw Error('work/time cap');};try{let {d,T,V,e,vel,P}=validate(input),inner=isqrt(e*e/BigInt(d)),vInner=vel?isqrt(vel[0]*vel[0]/BigInt(d)):0n,dist=Array(n).fill(Infinity),prev=Array(n).fill(-1),mandatory=[...P].sort((a,b)=>a-b);dist[0]=0;
for(let i=0;i<n-1;i++){if(!Number.isFinite(dist[i]))continue;let lim=mandatory.find(k=>k>i);if(mode==='hybrid'&&P.has(i)){count.exact++;let direct=exactEdge(T,V,i,lim,e,vel,count);budgetCheck();if(direct){dist[lim]=dist[i]+1;prev[lim]=i;count.shortcuts++;i=lim-1;continue;}}let op=empty(d),ip=empty(d),ov=empty(d),iv=empty(d);
for(let j=i+1;j<=lim;j++){count.edges++;if(count.edges+count.points+count.velPoints>cap||count.edges%4096===0)budgetCheck();
if(mode!=='brute'&&vel){extendVel(ov,V,T,j,vel[0],vel[1]);extendVel(iv,V,T,j,vInner,vel[1]);}
let dt=T[j]-T[i],s=V[j].map((v,k)=>rat(v-V[i][k],dt)),ok=false;
if(mode==='brute'){count.exact++;ok=exactEdge(T,V,i,j,e,vel,count);}
else if(mode==='box'){if(vel&&impossible(iv)){count.breaks++;break;}ok=inside(ip,s)&&(!vel||inside(iv,s));if(ok)count.innerAccept++;else count.outerReject++;}
else if(mode==='hybrid'){if(vel&&impossible(ov)){count.breaks++;break;}if(!inside(op,s)||vel&&!inside(ov,s)){count.outerReject++;}
else if(inside(ip,s)&&(!vel||inside(iv,s))){count.innerAccept++;ok=true;}
else{count.exact++;ok=exactEdge(T,V,i,j,e,vel,count);}}
else throw Error('invalid algorithm');
if(count.edges+count.points+count.velPoints>cap)budgetCheck();if(ok&&dist[i]+1<dist[j]){dist[j]=dist[i]+1;prev[j]=i;}
if(mode!=='brute'){extendPos(op,V,T,i,j,e);extendPos(ip,V,T,i,j,inner);if(impossible(mode==='box'?ip:op)){count.breaks++;break;}}
}}
if(!Number.isFinite(dist[n-1]))throw Error('path invariant');let indices=[];for(let i=n-1;i>=0;i=prev[i]){indices.push(i);if(i===0)break;}indices.reverse();if(!P.size||[...P].some(k=>!indices.includes(k))||indices[0]!==0||indices.at(-1)!==n-1||indices.some((x,i)=>i&&x<=indices[i-1]))throw Error('protected key invariant');for(let i=1;i<indices.length;i++)if(!exactEdge(T,V,indices[i-1],indices[i],e,vel,null))throw Error('final continuous certificate failed');
return{status:'ok',indices,count};}catch(e){return{status:'refuse',reason:e.message,indices:all,count,sourceUnchanged:true};}}
function measure(input,idx){let {T,V,e,vel,P}=validate(input),pos=0,speed=0,valid=idx[0]===0&&idx.at(-1)===T.length-1&&[...P].every(k=>idx.includes(k)),bad=0,velBad=0;
for(let j=1;j<idx.length;j++){let a=idx[j-1],b=idx[j],D=T[b]-T[a],dv=V[b].map((v,k)=>v-V[a][k]);for(let k=a+1;k<b;k++){let dt=T[k]-T[a],q=dv.reduce((s,v,i)=>{let z=v*dt-(V[k][i]-V[a][i])*D;return s+z*z;},0n);pos=Math.max(pos,Math.sqrt(Number(q))/Number(D));bad+=q>e*e*D*D?1:0;}for(let k=a+1;k<=b;k++){let dt=T[k]-T[k-1],q=dv.reduce((s,v,i)=>{let z=v*dt-(V[k][i]-V[k-1][i])*D;return s+z*z;},0n);speed=Math.max(speed,Math.sqrt(Number(q))/Number(D*dt));if(vel)velBad+=q*vel[1]*vel[1]>vel[0]*vel[0]*D*D*dt*dt?1:0;}}
for(let [lo,hi,k0]of [[0,idx[0],idx[0]],[idx.at(-1),T.length-1,idx.at(-1)]]){for(let k=lo;k<=hi;k++){let q=V[k].reduce((s,x,i)=>s+(x-V[k0][i])**2n,0n);pos=Math.max(pos,Math.sqrt(Number(q)));bad+=q>e*e?1:0;}for(let k=lo+1;k<=hi;k++){let dt=T[k]-T[k-1],q=V[k].reduce((s,x,i)=>s+(x-V[k-1][i])**2n,0n);speed=Math.max(speed,Math.sqrt(Number(q))/Number(dt));if(vel)velBad+=q*vel[1]*vel[1]>vel[0]*vel[0]*dt*dt?1:0;}}return{pos,speed,bad,velBad,valid:valid&&bad===0&&velBad===0};}

export {reduce,measure,exactEdge};
