"use strict";
const A=(x,m)=>{if(!x)throw Error(m)};
const clamp=x=>Math.max(0,Math.min(255,Math.round(x)));
function rng(s){return ()=>{s=(Math.imul(s,1664525)+1013904223)>>>0;return s/4294967296}}
const key=p=>(p[0]<<16)|(p[1]<<8)|p[2],unkey=x=>[x>>16,(x>>8)&255,x&255];
const dist=(a,b)=>{const x=a[0]-b[0],y=a[1]-b[1],z=a[2]-b[2];return x*x+y*y+z*z};
function box(points){let l=[255,255,255],h=[0,0,0];for(const p of points)for(let j=0;j<3;j++){l[j]=Math.min(l[j],p[j]);h[j]=Math.max(h[j],p[j])}return {l,h}}
function tree(pal,indices){function build(a){const b=box(a.map(i=>pal[i]));if(a.length<=8)return {...b,a};let k=0;for(let j=1;j<3;j++)if(b.h[j]-b.l[j]>b.h[k]-b.l[k])k=j;a.sort((i,j)=>pal[i][k]-pal[j][k]||i-j);let m=a.length>>1;return {...b,a:null,u:build(a.slice(0,m)),v:build(a.slice(m)),k}}
return build(indices)}
function lower(q,n){let d=0;for(let j=0;j<3;j++){const x=q[j]<n.l[j]?n.l[j]-q[j]:q[j]>n.h[j]?q[j]-n.h[j]:0;d+=x*x}return d}
function near(pal,t,q,w){let best=Infinity,idx=-1;w.calls++;function visit(n,d){w.nodes++;if(d>best)return;if(n.a){for(const i of n.a){w.dist++;const z=dist(q,pal[i]);if(z<best||z===best&&i<idx){best=z;idx=i}}return}const a=lower(q,n.u),b=lower(q,n.v);w.bounds+=2;if(a<=b){visit(n.u,a);visit(n.v,b)}else{visit(n.v,b);visit(n.u,a)}}visit(t,0);return idx}
function cert(pal,t,p,l,h,w){let budget=128;const v=pal[p];let max=0;for(let d=0;d<3;d++)max+=Math.max((l[d]-v[d])**2,(h[d]-v[d])**2);function visit(n){if(--budget<0)return false;w.certNode++;let min=0;for(let d=0;d<3;d++){const b=h[d]<n.l[d]?n.l[d]-h[d]:l[d]>n.h[d]?l[d]-n.h[d]:0;min+=b*b}if(min>max)return true;if(n.a){for(const i of n.a){if(i===p)continue;if(--budget<0)return false;w.certDist++;let m=0;for(let d=0;d<3;d++){const a=v[d],b=pal[i][d],x=a>=b?l[d]:h[d];m+=(b-a)*(b+a-2*x)}if(m<0||m===0&&i<p)return false}return true}return visit(n.u)&&visit(n.v)}return visit(t)}
function brute(pal,q){let i=0,v=dist(pal[0],q);for(let j=1;j<pal.length;j++){let z=dist(pal[j],q);if(z<v){i=j;v=z}}return i}
function solve(pal,px,mode,opt={}){A(pal.length>0&&pal.every(p=>p.length===3&&p.every(x=>Number.isInteger(x)&&x>=0&&x<=255))&&px.every(p=>p.length===3&&p.every(x=>Number.isInteger(x)&&x>=0&&x<=255)),"domain");
const seen=new Set,indices=[];for(let i=0;i<pal.length;i++){let k=key(pal[i]);if(!seen.has(k)){seen.add(k);indices.push(i)}}const t=tree(pal,indices),w={calls:0,nodes:0,bounds:0,dist:0,bin:0,box:0,corners:0,assign:0,accepted:0,refused:0,skipped:0,pilot:0,disabled:0,preflight:0,preReject:0,certNode:0,certDist:0},m=new Map,list=[];for(const p of px){const k=key(p);if(!m.has(k)){m.set(k,p);list.push(p)}}const out=new Map;
function exact(p){if(indices.length<=16){w.calls++;let id=-1,d=Infinity;for(const i of indices){w.dist++;let z=dist(pal[i],p);if(z<d){d=z;id=i}}return id}return near(pal,t,p,w)}
if(mode==="base"||indices.length<=16||m.size<512){for(const [k,p] of m)out.set(k,exact(p))}
else{let bins=new Map;const shift=opt.shift??5,th=opt.th??64;let go=true;if(opt.pre){let rr=rng(177173),samp=new Map;for(let i=0;i<512;i++){const p=list[Math.floor(rr()*list.length)],k=key([p[0]>>shift,p[1]>>shift,p[2]>>shift]);let a=samp.get(k);if(!a)samp.set(k,a={n:0,p});a.n++;w.preflight++}let groups=[...samp.values()].sort((a,b)=>b.n-a.n),tested=0,yes=0;for(const {n,p} of groups){if(n*m.size/512<th/2)break;const l=p.map(x=>(x>>shift)<<shift),h=l.map(x=>Math.min(255,x+(1<<shift)-1));const id=exact(p);tested++;if(cert(pal,t,id,l,h,w))yes++;if(tested>=12)break}go=tested>=3&&yes>=Math.ceil(tested/4);if(!go)w.preReject++}if(!go){for(const [k,p] of m)out.set(k,exact(p))}else{for(const [k,p] of m){let z=key([p[0]>>shift,p[1]>>shift,p[2]>>shift]);let a=bins.get(z);if(!a)bins.set(z,a=[]);a.push([k,p]);w.bin++}
const groups=[...bins.values()];if(opt.pilot)groups.sort((a,b)=>b.length-a.length);let tested=0,passed=0,disabled=false;
for(const group of groups){
 if(disabled||group.length<th){w.skipped++;for(const [k,p] of group)out.set(k,exact(p));continue}
 const {l,h}=box(group.map(x=>x[1]));w.box+=group.length;
 let corners=new Map;for(const i of [0,7,1,6,2,5,3,4]){const p=[i&1?h[0]:l[0],i&2?h[1]:l[1],i&4?h[2]:l[2]],k=key(p);corners.set(k,p)}
 let id=-1,ok=true;if(opt.affine){id=exact(group[0][1]);ok=cert(pal,t,id,l,h,w)}else for(const [k,p] of corners){let j=exact(p);w.corners++;if(id<0)id=j;else if(id!==j){ok=false;break}}
 tested++;if(ok)passed++;if(opt.pilot&&tested<=8)w.pilot++;if(opt.pilot&&tested===8&&passed<2){disabled=true;w.disabled++}
 if(ok){w.accepted++;for(const [k,p] of group){out.set(k,id);w.assign++}}
 else{w.refused++;for(const [k,p] of group)out.set(k,exact(p))}
}}}
let hash=0;const ids=px.map(p=>{const j=out.get(key(p));hash=(Math.imul(hash,31)+j)>>>0;return j});return {ids,hash,unique:m.size,w,proxy:w.nodes+w.bounds*6+w.dist*8+w.bin*2+w.box*6+w.assign+w.preflight*3+w.certNode*8+w.certDist*12}
}
function make(kind,n,np,seed){let r=rng(seed),pal=[],px=[];
const rand=()=>Math.floor(r()*256), jitter=(a,s)=>clamp(a+(r()+r()-1)*s);
for(let i=0;i<np;i++){let p;switch(kind){
case "gray":p=[i*255/(np-1),i*255/(np-1),i*255/(np-1)].map(clamp);break;
case "skin":p=[80+i*170/(np-1),45+i*150/(np-1),35+i*130/(np-1)].map(clamp);break;
case "ties":p=[(i%2)*255,127,128];break;
case "boundary":p=[i%2?224:32,Math.floor(i/2)%8*32+16,Math.floor(i/16)%8*32+16];break;
default:p=[rand(),rand(),rand()]}
pal.push(p)}
for(let i=0;i<n;i++){let p,q=pal[Math.floor(r()*np)];switch(kind){
case "cluster":p=q.map(a=>jitter(a,7));break;
case "broadcluster":p=q.map(a=>jitter(a,18));break;
case "gray":p=q.map(a=>jitter(a,5));break;
case "skin":p=q.map(a=>jitter(a,10));break;
case "boundary":p=[jitter(128,4),rand(),rand()];break;
case "ties":p=[i%2?127:128,rand(),rand()];break;
case "repeat":p=pal[i%np];break;
case "ramp":{let a=Math.floor(r()*256);p=[a,jitter(a,20),jitter(255-a,30)];break}
case "mixed":p=i%5?q.map(a=>jitter(a,8)):[rand(),rand(),rand()];break;
case "uniform":p=[rand(),rand(),rand()];break;
default:throw Error(kind)}px.push(p)}
return {pal,px}}
function compare(n,seeds,opt){const kinds=["cluster","broadcluster","gray","skin","boundary","ties","repeat","ramp","mixed","uniform"],rows=[];for(const kind of kinds)for(let np of [16,64,256])for(const seed of seeds){let {pal,px}=make(kind,n,np,seed),a,b,ta,tb;if(seed%2){let t=Date.now();a=solve(pal,px,"base");ta=Date.now()-t;t=Date.now();b=solve(pal,px,"hybrid",opt);tb=Date.now()-t}else{let t=Date.now();b=solve(pal,px,"hybrid",opt);tb=Date.now()-t;t=Date.now();a=solve(pal,px,"base");ta=Date.now()-t};A(a.ids.every((x,i)=>x===b.ids[i]),"id difference");for(let i=0;i<px.length;i+=Math.max(1,Math.floor(px.length/123)))A(a.ids[i]===brute(pal,px[i]),"brute difference");delete a.ids;delete b.ids;rows.push({kind,np,seed,a,b,ta,tb})}return rows}
function oracleTest(){let n=0,yes=0,no=0,uncertain=0,points=0;const r=rng(677391);for(let z=0;z<1000;z++){const pal=[];for(let i=0;i<8+z%30;i++)pal.push([0,0,0].map(()=>Math.floor(r()*25)));if(z%5===0)pal.push(pal[0].slice());const ids=pal.map((_,i)=>i),t=tree(pal,ids),l=[0,0,0].map(()=>Math.floor(r()*22)),h=l.map(x=>x+z%4),p=brute(pal,l);const w={certNode:0,certDist:0};const c=cert(pal,t,p,l,h,w);let all=true;for(let x=l[0];x<=h[0];x++)for(let y=l[1];y<=h[1];y++)for(let k=l[2];k<=h[2];k++){points++;if(brute(pal,[x,y,k])!==p)all=false}A(!c||all,"false cert");if(c)yes++;else if(all)uncertain++;else no++;n++}
const pal=[[0,0,0],[2,0,0],[2,0,0]],t=tree(pal,[0,1,2]);const w={certNode:0,certDist:0};A(cert(pal,t,0,[0,0,0],[1,0,0],w),"tie first");A(!cert(pal,t,1,[1,0,0],[2,0,0],w),"tie reject");A(!cert(pal,t,2,[2,0,0],[2,0,0],w),"duplicate priority");
return {n,yes,no,uncertain,points,explicitTies:3}}
function adversarial(){let rows=[];for(let z=0;z<8;z++){let r=rng(7263+z),pal=Array.from({length:128},()=>[Math.floor(r()*256),Math.floor(r()*256),Math.floor(r()*256)]),px=[];for(let i=0;i<24000;i++){let q=pal[Math.floor(r()*pal.length)];let p=i%5===0?[Math.floor(r()*256),Math.floor(r()*256),Math.floor(r()*256)]:q.map(a=>clamp(a+(r()+r()-1)*9));if(z%2===0){p=p.map(a=>Math.min(255,Math.max(0,Math.floor(a/16)*16+(i%2?15:0))))}px.push(p)}
if(z>=4)px.sort((a,b)=>key(a)-key(b));let a=solve(pal,px,"base"),b=solve(pal,px,"hybrid",{shift:4,th:48,pilot:true,affine:true,pre:true});A(a.ids.every((x,i)=>x===b.ids[i]),"adv");delete a.ids;delete b.ids;rows.push({z,a,b})}return rows}

console.log(JSON.stringify({development:compare(48000,[193],{shift:4,th:48,pilot:true,affine:true,pre:true}),holdout20k:compare(20000,[3571,8402],{shift:4,th:48,pilot:true,affine:true,pre:true}),holdout64k:compare(64000,[7079,9220],{shift:4,th:48,pilot:true,affine:true,pre:true}),oracle:oracleTest(),adversarial:adversarial()},null,2));
