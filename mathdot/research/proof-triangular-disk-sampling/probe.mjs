import fs from 'node:fs';
import crypto from 'node:crypto';
import assert from 'node:assert/strict';
const raw=fs.readFileSync(process.argv[2]);const blob=crypto.createHash('sha1').update('blob '+raw.length+'\0').update(raw).digest('hex');assert.equal(blob, 'aff529cef171fa2d467dafbe486f26654631fe56');
const shader=raw.toString('utf8'),block=shader.slice(shader.indexOf('const vec4 sample_pattern['),shader.indexOf('// these values can be changed'));
const native=[...block.matchAll(/vec4\(([-\d.]+),\s*([-\d.]+),\s*([-\d.]+),\s*([-\d.]+)\)/g)].map(m=>m.slice(1).map(Number));assert.equal(native.length,32);
const PI=Math.PI,phi=(Math.sqrt(5)-1)/2;
let state=Number(process.argv[3]||0xf147a62c)>>>0;const seed=state;const rnd=()=>{state=(Math.imul(state,1664525)+1013904223)>>>0;return state/4294967296},r=()=>2*rnd()-1;
function tri(n,radial=false){let a=[];for(let x=-8;x<=8;x++)for(let y=-8;y<=8;y++){let X=x+y*.5,Y=y*Math.sqrt(3)/2;if(Y>0||Y===0&&X>0)a.push([X,Y,X*X+Y*Y]);}let out=[];while(out.length<n){let min=Math.min(...a.map(p=>p[2]));let shell=a.filter(p=>Math.abs(p[2]-min)<1e-9);const gap=p=>out.length?Math.min(...out.map(q=>Math.min(Math.hypot(p[0]-q[0],p[1]-q[1]),Math.hypot(p[0]+q[0],p[1]+q[1])))):0;shell.sort((p,q)=>gap(q)-gap(p)||Math.atan2(p[1],p[0])-Math.atan2(q[1],q[0]));let pick=shell[0];out.push(pick);a.splice(a.indexOf(pick),1);}
 let scale=Math.min(Math.sqrt(.5/(out.reduce((s,p)=>s+p[2],0)/n)),.985/Math.sqrt(Math.max(...out.map(p=>p[2]))));return out.map((p,i)=>{let k=radial?Math.sqrt((i+.5)/n/p[2]):scale;return [p[0]*k,p[1]*k,1]});}
function golden(n){return Array.from({length:n},(_,i)=>{let a=PI*i*phi,R=Math.sqrt((i+.5)/n);return [R*Math.cos(a),R*Math.sin(a),1]});}
function ring(n){let inner=Math.max(1,Math.round(n/3));return Array.from({length:n},(_,i)=>{let k=i<inner?inner:n-inner,j=i<inner?i:i-inner,R=i<inner?Math.sqrt(inner/(2*n)):Math.sqrt((1+inner/n)/2),a=PI*(j+.25+(i<inner?0:.5))/k;return [R*Math.cos(a),R*Math.sin(a),1]});}
function voronoi(pattern){let w=Array(pattern.length).fill(0);for(let a=0;a<160;a++)for(let b=0;b<320;b++){let R=Math.sqrt((a+.5)/160),t=2*PI*(b+.5)/320,x=R*Math.cos(t),y=R*Math.sin(t),idx=0,best=Infinity;for(let i=0;i<pattern.length;i++){let p=pattern[i],d=Math.min((x-p[0])**2+(y-p[1])**2,(x+p[0])**2+(y+p[1])**2);if(d<best){best=d;idx=i;}}w[idx]++;}return pattern.map((p,i)=>[p[0],p[1],w[i]*pattern.length/(160*320)])}
function pairEnergy(pattern,beta){let p=pattern.flatMap(a=>[[a[0],a[1]],[-a[0],-a[1]]]),e=0,min=Infinity;for(let i=0;i<p.length;i++)for(let j=i+1;j<p.length;j++){let d=(p[i][0]-p[j][0])**2+(p[i][1]-p[j][1])**2;e+=Math.exp(-beta*d);min=Math.min(min,d);}return {e:e*2/p.length,minDistance:Math.sqrt(min)}}
function F(x,R){let t=Math.max(-R,Math.min(R,x));return .5*(t*Math.sqrt(Math.max(0,R*R-t*t))+R*R*Math.asin(t/R));}
function squareDisk(ix,iy,R){
 let l=Math.max(-R,ix-.5),h=Math.min(R,ix+.5),y0=iy-.5,y1=iy+.5;if(l>=h)return 0;
 let cuts=[l,h];for(let y of [y0,y1])if(Math.abs(y)<R){let k=Math.sqrt(R*R-y*y);for(let x of [-k,k])if(x>l&&x<h)cuts.push(x);}cuts.sort((a,b)=>a-b);
 let a=0;for(let i=0;i<cuts.length-1;i++){let u=cuts[i],v=cuts[i+1],m=(u+v)/2,cap=Math.sqrt(Math.max(0,R*R-m*m)),upper=Math.min(y1,cap),lower=Math.max(y0,-cap);if(upper<=lower)continue;let fu=y1<cap?y1*(v-u):F(v,R)-F(u,R),fl=y0>-cap?y0*(v-u):-(F(v,R)-F(u,R));a+=fu-fl;}return Math.max(0,a);
}
const res=[4,8,16,32],phases=Array.from({length:20},(_,i)=>{let a=Math.floor(i/5),b=[0,1,4,3,2][i%5],ang=(a+b/5)*PI*.5,scale=1+(a-1.5+(b-2)/5)*.07;return {ang,scale}});let referenceWeights=new Map(),areaError=0;
for(let px of res)for(let i=0;i<phases.length;i++){let R=.85*px*phases[i].scale,limit=Math.ceil(R+.5),entries=[],sum=0;for(let x=-limit;x<=limit;x++)for(let y=-limit;y<=limit;y++){let w=squareDisk(x,y,R);if(w>0){entries.push([x/px,y/px,w]);sum+=w;}}areaError=Math.max(areaError,Math.abs(sum-PI*R*R)/(PI*R*R));referenceWeights.set(px+':'+i,entries);}
assert(areaError<1e-10);
let areaOracle={checks:0,maxAbs:0};for(let px of res)for(let phase of [0,7,13,19]){let R=.85*px*phases[phase].scale;for(let k=0;k<20;k++){let ix=Math.round((2*rnd()-1)*R),iy=Math.round((2*rnd()-1)*R),l=ix-.5,h=ix+.5,num=0,steps=8192;for(let i=0;i<steps;i++){let x=l+(h-l)*(i+.5)/steps;if(Math.abs(x)<=R){let cap=Math.sqrt(Math.max(0,R*R-x*x));num+=Math.max(0,Math.min(iy+.5,cap)-Math.max(iy-.5,-cap))/steps;}}areaOracle.maxAbs=Math.max(areaOracle.maxAbs,Math.abs(num-squareDisk(ix,iy,R)));areaOracle.checks++;}}assert(areaOracle.maxAbs<3e-5);
const families=['flat','broad_wall','thin_slats','offset_blob','radial_ring','crossing','complex_checker','smooth_wave','deep_wall'];
function scene(kind){let th=rnd()*PI*2,ct=Math.cos(th),st=Math.sin(th),offset=.12+rnd()*.38,width=.025+rnd()*.12,height=.14+rnd()*.55,xx=r()*.5,yy=r()*.5;
 function z(x,y,m){let u=ct*x+st*y-m,v=-st*x+ct*y;switch(kind){
 case 'flat':return 0;
 case 'broad_wall':return height*Number(u>offset);
 case 'deep_wall':return -3*Number(u>offset)+height*Number(v>offset);
 case 'thin_slats':return height*Number(Math.abs(u-offset)<width||Math.abs(u+offset*.7)<width*.45);
 case 'offset_blob':return height*Math.exp(-((x-xx-m)**2+(y-yy)**2)/Math.max(.02,width));
 case 'radial_ring':return height*Number(Math.abs(Math.hypot(x-m,y)-offset)<width);
 case 'crossing':return height*Number(Math.abs(u-offset)<width||Math.abs(v+offset)<width);
 case 'complex_checker':return height*Number((Math.floor((u+.4)*9)+Math.floor((v+.6)*9))%2===0);
 default:return height*.5*(1+Math.sin(6*u+2*v)*Math.cos(3*v));}}
 return (x,y,m)=>z(x,y,m)-z(0,0,m);
}
function term(z,x,y,move,halo){let d=z(x,y,move),ss=x*x+y*y+d*d;if(ss===0)return [0,1];let ob=Math.max(0,d/Math.sqrt(ss)-.1)*Math.max(0,1-ss),w=halo?(.6*Math.min(1,Math.max(0,2-Math.max(0,-d)))+.4):1;return [ob,w];}
function ref(z,px,phase,move,halo){let num=0,den=0;for(let p of referenceWeights.get(px+':'+phase)){let [v,w]=term(z,p[0],p[1],move,halo);num+=v*w*p[2];den+=w*p[2];}return num/den;}
function sample(p,z,px,phase,move,halo){let {ang,scale}=phases[phase],ca=Math.cos(ang),sa=Math.sin(ang),R=.85*px*scale,num=0,den=0,uniq=new Set();for(let [x,y,w] of p){let X=Math.round(R*(x*ca-y*sa)),Y=Math.round(R*(-x*sa-y*ca));for(let k of [-1,1]){let a=k*X,b=k*Y;uniq.add(a+','+b);let [v,h]=term(z,a/px,b/px,move,halo);num+=v*h*w;den+=h*w;}}return [num/den,uniq.size];}
let out={seed,areaError,areaOracle,reference:'exact circle-square area weighting of pixel-snapped uniform disk before halo normalization',qualityModel:'low and medium source raw obscurance kernel; 24 tap model omits actual high quality mip/detail/blur',families:[],patterns:[],totalQueries:0};
for(let n of [3,5,12]){let ps={native:native.slice(0,n).map(a=>a.slice(0,3)),triangle:tri(n),triangle_voronoi:voronoi(tri(n)),triangle_radialized:tri(n,true),golden:golden(n),rings:ring(n)};out.patterns.push({n,sets:ps,energy:Object.fromEntries(Object.entries(ps).map(([k,p])=>[k,[4,16,64].map(b=>pairEnergy(p,b))]))});
for(let family of families){let R={family,n,metrics:Object.fromEntries(Object.keys(ps).map(k=>[k,{sq:0,max:0,temporalSq:0,uniq:0,count:0,dtCount:0}]))};for(let j=0;j<12;j++){let z=scene(family);for(let px of res){let prev={};for(let phase=0;phase<20;phase++){let move=.06*Math.sin(phase*PI/10);let target=ref(z,px,phase,move,n>3);for(let [k,p] of Object.entries(ps)){let [v,uniq]=sample(p,z,px,phase,move,n>3),e=v-target,q=R.metrics[k];q.sq+=e*e;q.max=Math.max(q.max,Math.abs(e));q.uniq+=uniq;q.count++;if(phase>0){q.temporalSq+=(e-prev[k])**2;q.dtCount++;}prev[k]=e;}out.totalQueries++;}}}
for(let q of Object.values(R.metrics)){q.rmse=Math.sqrt(q.sq/q.count);q.temporal=Math.sqrt(q.temporalSq/q.dtCount);q.meanUnique=q.uniq/q.count;}out.families.push(R);}}
console.log(JSON.stringify(out,null,2));