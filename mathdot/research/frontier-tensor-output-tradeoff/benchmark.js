// Original synthetic scheduling model: no actual GPU/cache measurements.
// Input labels are equal-size blocks; output labels contain four row-adjacent tiles.
const N=32,F=['blur','warped','shared','disjoint','scrambled'],R=[32,96],W=[2,8,32],WT=[.25,1,4];
const rng=s=>()=>((s=(Math.imul(s,1664525)+1013904223)>>>0)/4294967296);
const clamp=x=>Math.max(0,Math.min(N-1,x));
function morton(x,y){let z=0;for(let i=0;i<5;i++)z|=((x>>i&1)<<(2*i))|((y>>i&1)<<(2*i+1));return z}
function make(f,seed,t){
 let r=rng(seed+((f===4)?t*7919:0)),tasks=[],nv=f===2||f===3?2:1;
 for(let v=0;v<nv;v++)for(let y=0;y<N;y++)for(let x=0;x<N;x++){
 let a=x,b=y;
 if(f===1){a+=Math.round(7*Math.sin(y*.23+seed*.0003+t*.28));b+=Math.round(5*Math.cos(x*.22+seed*.0005-t*.21))}
 if(f===2){a+=v*(Math.round(3*Math.sin(y*.31+t*.35))+2);b+=v*Math.round(2*Math.cos(t*.3))}
 if(f===3){a+=Math.round(5*Math.sin(t*.5+v));b+=Math.round(3*Math.cos(t*.4+v))}
 if(f===4){a=Math.floor(r()*N);b=Math.floor(r()*N)}
 // sorted read labels within each tile; boundary-clamped duplicates removed
 let layer=f===3?v:0,deps=new Set();
 for(let j=-1;j<=1;j++)for(let i=-1;i<=1;i++)deps.add(layer*N*N+clamp(b+j)*N+clamp(a+i));
 if(nv===2)deps.add(2*N*N+v*N*N+y*N+x);
 let id=v*N*N+y*N+x;
 tasks.push({id,x,y,v,a:clamp(a),b:clamp(b),layer,reads:[...deps].sort((a,b)=>a-b),out:v*N*N/4+y*N/4+(x>>2),bit:1<<(x&3)});
 }
 return tasks;
}
function cmpOut(a,b){return a.v-b.v||morton(a.x,a.y)-morton(b.x,b.y)||a.id-b.id}
function cmpIn(a,b){return a.layer-b.layer||morton(a.a,a.b)-morton(b.a,b.b)||a.id-b.id}
function schedule(arr,name,previous){
 if(name==='row')return arr.slice();
 if(name==='reuse')return previous?previous.map(i=>arr[i]):arr.slice().sort(cmpIn);
 if(name==='source')return arr.slice().sort(cmpIn);
 let a=arr.slice().sort(cmpOut);
 if(name==='output')return a;
 let size=Number(name.slice(3)),out=[];
 for(let k=0;k<a.length;k+=size)out.push(...a.slice(k,k+size).sort(cmpIn));
 return out;
}
function simulate(a,readCap,writeCap){
 let input=new Map(),output=new Map(),readMiss=0,writeFlush=0,partial=0,switches=0,last=-1,reads=0,outputSum=0;
 function flush(key){let mask=output.get(key);writeFlush++;if(mask!==15)partial++;output.delete(key)}
 for(let task of a){
  for(let k of task.reads){reads++;if(input.has(k))input.delete(k);else{readMiss++;if(input.size>=readCap)input.delete(input.keys().next().value)}input.set(k,true)}
  // Byte-masked write combine: evict/reflush incomplete lines. A full line is flushed immediately.
  if(task.out!==last)switches++;last=task.out;
  let mask=output.get(task.out)||0;
  if(mask){output.delete(task.out)}else if(output.size>=writeCap){flush(output.keys().next().value)}
  output.set(task.out,mask|task.bit);
  if(output.get(task.out)===15)flush(task.out);
  // logical output hash includes actual computed read-label dependent value; order independent
  let value=task.reads.reduce((s,k)=>Math.imul(s^k,16777619),2166136261);
  outputSum=(outputSum+Math.imul(task.id+1,value))|0;
 }
 for(let k of [...output.keys()])flush(k);
 return {readMiss,writeFlush,partial,switches,reads,outputSum};
}
const METHODS=['row','output','source','win16','win64','win256','reuse'];
function run(seeds){let groups={};
 for(let f=0;f<F.length;f++)for(let seed of seeds){
 let prev=null,per={};for(let m of METHODS)per[m]={};
 for(let frame=0;frame<6;frame++){
 let tasks=make(f,seed,frame),base=schedule(tasks,'row'),check=simulate(base,32,8),sourceOrd;
 for(let m of METHODS){
 let a=schedule(tasks,m,prev);
 if(new Set(a.map(x=>x.id)).size!==tasks.length||a.length!==tasks.length)throw Error('invalid permutation');
 if(m==='source')sourceOrd=a.map(x=>x.id);
 for(let r of R)for(let w of W){
 let z=simulate(a,r,w);
 if(z.outputSum!==check.outputSum||z.reads!==check.reads)throw Error('logical output mismatch');
 let key=r+'/'+w;if(!per[m][key])per[m][key]={readMiss:0,writeFlush:0,partial:0,switches:0,n:0};
 let q=per[m][key];for(let k of ['readMiss','writeFlush','partial','switches'])q[k]+=z[k];q.n++;
 }
 }prev=sourceOrd;
 }if(!groups[F[f]])groups[F[f]]=[];groups[F[f]].push({seed,methods:per});
 }return groups}
function avg(groups){let out={};
 for(let f of F){out[f]={};for(let m of METHODS){out[f][m]={};for(let r of R)for(let w of W){let k=r+'/'+w,arr=groups[f].map(x=>x.methods[m][k]),n=arr.reduce((s,x)=>s+x.n,0),q={};for(let s of ['readMiss','writeFlush','partial','switches'])q[s]=arr.reduce((v,x)=>v+x[s],0)/n;out[f][m][k]=q}}}
 return out}
function policy(a){let p={};for(let r of R)for(let w of W)for(let l of WT){let k=r+'/'+w,pkey=k+'/'+l;p[pkey]={};for(let f of F){let costs=METHODS.map(m=>[m,a[f][m][k].readMiss+l*a[f][m][k].writeFlush]);costs.sort((a,b)=>a[1]-b[1]);p[pkey][f]=costs[0][0]}}return p}
let discovery=run([123,281]),heldout=run([1621,8721,33313,94127]),da=avg(discovery),ha=avg(heldout),p=policy(da),scores={};
for(let key in p){let [r,w,l]=key.split('/'),k=r+'/'+w,rows={};for(let f of F){let c=m=>ha[f][m][k].readMiss+(+l)*ha[f][m][k].writeFlush;rows[f]={picked:p[key][f],cost:c(p[key][f]),output:c('output'),source:c('source'),row:c('row')}}scores[key]=rows}
console.log(JSON.stringify({readCaps:R,writeCaps:W,writeWeights:WT,discovery:da,heldout:ha,policy:p,scores},null,2));
