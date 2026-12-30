import {writeFileSync} from 'node:fs';
const PAT=[[0.78488064,0.56661671,1.5,-0.126083],[0.26022232,-0.29575172,1.5,-1.06403],[0.10459357,0.08372527,1.11,-2.730563],[-0.682868,0.04963045,1.09,-0.498827],[-0.13570161,-0.64190155,1.25,-0.532765],[-0.26193795,-0.08205118,0.67,-1.783245],[-0.61177456,0.66664219,0.71,-0.044234],[0.43675563,0.25119025,0.61,-1.167283],[0.07884444,0.86618668,0.64,-0.459002],[-0.12790935,-0.29869005,0.6,-1.729424],[-0.04031125,0.02413622,0.6,-4.792042],[0.16201244,-0.52851415,0.79,-1.067055]];

const N=48, S=.08, R=1.3, TAU=2*Math.PI, frames=[0,.018,.036,.054,.072,.09], sceneKinds=["wall","corner","posts","hanging"];
function boxes(kind,f){let d=f*.6;if(kind==="wall")return [[-1.35,-2, -.99,2,0,.55], [.62+d,-.58,.98+d,.58,0,.72]];if(kind==="corner")return [[-.72,-1.2,-.48,1.1,0,.64],[-.48,.78,1.15,1.05,0,.85],[.74+d,-.9,1.1+d,-.32,0,.23]];if(kind==="posts")return [[-.82,-.3,-.69,.55,0,.9],[.16+d,-.65,.25+d,.65,0,.45],[.71,.42,.96,.62,0,.52]];return [[-.65+d,-.5,.65+d,.5,.35,.55]]}
function rayXY(b,x,y,c,s){let lo=0,hi=R;for(let [p,v,a,z] of [[x,c,b[0],b[2]],[y,s,b[1],b[3]]]){if(Math.abs(v)<1e-12){if(p<a||p>z)return null;continue}let q=(a-p)/v,w=(z-p)/v;lo=Math.max(lo,Math.min(q,w));hi=Math.min(hi,Math.max(q,w));if(lo>=hi)return null}return [lo,hi]}
function visibleIntervals(bs,x,y,c,s){let blocked=[];for(let b of bs){let t=rayXY(b,x,y,c,s);if(t)blocked.push([Math.atan2(b[4],t[1]),Math.atan2(b[5],t[0])])}blocked.sort((a,b)=>a[0]-b[0]);let prev=0,v=[];for(let [a,b] of blocked){if(a>prev)v.push([prev,a]);prev=Math.max(prev,b)}if(prev<Math.PI/2)v.push([prev,Math.PI/2]);return v}
function momentInterval(out,c,s,a,b,w){let sa=Math.sin(a),sb=Math.sin(b),ca=Math.cos(a),cb=Math.cos(b);out[0]+=w*(sb*sb-sa*sa)/2;let m=w*(ca**3-cb**3)/3;out[1]+=m*c;out[2]+=m*s;out[3]+=w*(sb**3-sa**3)/3;out[4]+=w*(ca**4-cb**4)/4*Math.cos(3*Math.atan2(s,c))}
function exact(bs,x,y){let out=[0,0,0,0,0];for(let k=0;k<192;k++){let a=TAU*(k+.5)/192,c=Math.cos(a),s=Math.sin(a);for(let [lo,hi] of visibleIntervals(bs,x,y,c,s))momentInterval(out,c,s,lo,hi,2/192)}return out}
function z(bs,x,y){let best=0;for(let b of bs)if(x>=b[0]&&x<=b[2]&&y>=b[1]&&y<=b[3])best=Math.max(best,b[5]);return best}
const grid=(x,f)=>Math.round((x-f)/S)*S+f;
function horizon(bs,x,y,f,dir,steps){let out=[0,0,0,0,0],rot=((Math.round((x-f)/S)+2*Math.round(y/S))%5+5)%5/5*TAU/dir;
 for(let k=0;k<dir;k++){let a=TAU*k/dir+rot,c=Math.cos(a),s=Math.sin(a),h=0;
 for(let d of steps){let sx=x+Math.round(c*d*R/(2*S))*2*S,sy=y+Math.round(s*d*R/(2*S))*2*S,dist=Math.hypot(sx-x,sy-y);if(dist<1e-9)continue;let v=z(bs,sx,sy);h=Math.max(h,Math.atan2(v,dist))}
 momentInterval(out,c,s,h,Math.PI/2,2/dir)}return out}
function nativeRaw(bs,x,y,f){let ix=Math.round((x-f)/S),iy=Math.round(y/S),mod=(a,b)=>((a%b)+b)%b,pass=mod(ix,2)+2*mod(iy,2),sp=[0,1,4,3,2][mod(Math.floor(ix/2)+2*Math.floor(iy/2),5)],a=(pass+sp/5)*Math.PI/2,c=Math.cos(a),s=Math.sin(a),scale=1+(pass-1.5+(sp-2)/5)*.07,sum=0,W=0;
 function tap(dx,dy,weight,detail=false){let sx=x+Math.round(dx/(2*S))*2*S,sy=y+Math.round(dy/(2*S))*2*S,zz=z(bs,sx,sy)-.03,l=Math.hypot(sx-x,sy-y,zz);if(l>0)sum+=weight*Math.max(0,zz/l-.06)*Math.max(0,1-(detail?4:1)*l*l/R**2);if(!detail)W+=weight}
 for(let [a,b,w] of PAT){let dx=(a*c-b*s)*R*.85*scale,dy=(-a*s-b*c)*R*.85*scale;tap(dx,dy,w);tap(-dx,-dy,w)}
 // Detail reuses cardinal depths; slope-sensitive edge weighting with assumed camera=3.
 let zz=[z(bs,x-2*S,y),z(bs,x+2*S,y),z(bs,x,y-2*S),z(bs,x,y+2*S)],edge=zz.map((v,k)=>Math.max(0,Math.min(1,1.3-Math.min(Math.abs(v),Math.abs(v+zz[k^1]))/.12)));
 [[-2*S,0],[2*S,0],[0,-2*S],[0,2*S]].forEach(([dx,dy],k)=>tap(dx,dy,.5*edge[k],true));return sum/W}
const probes=[[.65,.5,.1,.15,0],[.7,-.45,.26,.18,0],[.7,0,0,.55,0],[.7,.3,-.24,.18,.08],[.8,.12,.1,.22,.35],[.75,0,0,0,.5]];
function target(m,p){let [a,b,c,d,e]=p;return a*m[0]+b*m[1]+c*m[2]+d*m[3]+e*m[4]}
function scalar(A,p){return A*(p[0]+2*p[3]/3)}
function bent(m,p){let l=Math.hypot(m[1],m[2],m[3]);return l?m[0]*(p[0]+2/3*(p[1]*m[1]+p[2]*m[2]+p[3]*m[3])/l):0}
function corrected(m,p){return scalar(m[0],p)+p[1]*m[1]+p[2]*m[2]+p[3]*(m[3]-(2/3)*m[0])}
function pack(m){return [Math.round(m[0]*255)/255,...m.slice(1,4).map(x=>Math.round(x*127)/127),m[4]]}
let rows=[],methods={"native":null,"6x4":[6,[.09,.26,.56,1]],"8x3":[8,[.13,.49,1]],"12x2":[12,[.25,1]],"8x4":[8,[.09,.26,.56,1]]};
for(let kind of sceneKinds)for(let [frame,f] of frames.entries()){let bs=boxes(kind,f);for(let y=0;y<N;y++)for(let x=0;x<N;x++){let wx=(x-N/2)*S+f,wy=(y-N/2)*S;if(z(bs,wx,wy)>0)continue;let g=exact(bs,wx,wy),r={kind,frame,x,y,g,native:nativeRaw(bs,wx,wy,f)};for(let [k,c] of Object.entries(methods))if(c)r[k]=horizon(bs,wx,wy,f,...c);rows.push(r)}}
let training=rows.filter(r=>r.kind==="wall"&&r.frame===0),gain=2,best=Infinity;
for(let k=0;k<=300;k++){let g=k/50,err=training.reduce((s,r)=>s+(Math.max(0,1-g*r.native)-r.g[0])**2,0);if(err<best){gain=g;best=err}}
function metric(rs,fn){let sum=0,max=0,n=0;for(let r of rs){let v=fn(r);sum+=v*v;max=Math.max(max,Math.abs(v));n++}return {rmse:Math.sqrt(sum/n),max,n}}
function stats(rs){let out={nativeDefault:metric(rs,r=>Math.max(.02,1-2*r.native)**1.5-r.g[0]),nativeCalibrated:metric(rs,r=>Math.max(0,1-gain*r.native)-r.g[0])};for(let k of Object.keys(methods))if(k!=="native"){let q={ao:metric(rs,r=>r[k][0]-r.g[0]),sky:[]};for(let p of probes){q.sky.push({scalar:metric(rs,r=>scalar(r[k][0],p)-target(r.g,p)),bent:metric(rs,r=>bent(r[k],p)-target(r.g,p)),corrected:metric(rs,r=>corrected(r[k],p)-target(r.g,p)),packed:metric(rs,r=>corrected(pack(r[k]),p)-target(r.g,p))})}out[k]=q}return out}
let result={gain,groups:{}};for(let kind of sceneKinds)result.groups[kind]=stats(rows.filter(r=>r.kind===kind&&!(kind==="wall"&&r.frame===0)));
let moments={boundViolations:0,maxPackedExtra:0,maxPackedBound:0,count:0};for(let r of rows){for(let p of probes){let v=Math.abs(corrected(r.g,p)-target(r.g,p)),bound=2*r.g[0]*(1-r.g[0])*Math.abs(p[4]);if(v>bound+1e-12)moments.boundViolations++;let e=Math.abs(corrected(pack(r["6x4"]),p)-corrected(r["6x4"],p));let b=(Math.abs(p[0])+Math.abs(p[1])+Math.abs(p[2])+Math.abs(p[3]))/254;moments.maxPackedExtra=Math.max(moments.maxPackedExtra,e);moments.maxPackedBound=Math.max(moments.maxPackedBound,e/b);moments.count++}}result.moments=moments;
let motion={};for(let kind of sceneKinds){let rs=rows.filter(r=>r.kind===kind),map=new Map(rs.map(r=>[r.frame+','+r.x+','+r.y,r])),prev=rs.filter(r=>r.frame>0&&map.has([r.frame-1,r.x,r.y].join(','))),p=probes[0];motion[kind]={};for(let method of ["6x4","8x3","8x4"]){let pred={scalar:r=>scalar(r[method][0],p),bent:r=>bent(r[method],p),corrected:r=>corrected(r[method],p)};motion[kind][method]={};for(let [k,fn] of Object.entries(pred)){motion[kind][method][k]=metric(prev,r=>{let a=map.get([r.frame-1,r.x,r.y].join(','));return (fn(r)-fn(a))-(target(r.g,p)-target(a.g,p))})}}}result.motion=motion;
result.ideal={};for(let kind of sceneKinds){let rs=rows.filter(r=>r.kind===kind);result.ideal[kind]=probes.map(p=>({scalar:metric(rs,r=>scalar(r.g[0],p)-target(r.g,p)),bent:metric(rs,r=>bent(r.g,p)-target(r.g,p)),moment:metric(rs,r=>corrected(r.g,p)-target(r.g,p))}))}
let svg='<svg xmlns="http://www.w3.org/2000/svg" width="1000" height="440"><rect width="1000" height="440" fill="#202634"/>';let panels=[["reference",r=>target(r.g,probes[0])],["native calibrated scalar",r=>scalar(Math.max(0,1-gain*r.native),probes[0])],["GTAO scalar",r=>scalar(r["6x4"][0],probes[0])],["GTAO bent",r=>bent(r["6x4"],probes[0])],["raw moment",r=>corrected(r["6x4"],probes[0])]];for(let [j,kind] of ["wall","corner"].entries()){let rs=rows.filter(r=>r.kind===kind&&r.frame===3);for(let [i,[label,fn]] of panels.entries()){svg+='<g transform="translate('+(i*200+4)+' '+(j*220+20)+')"><text y="-5" fill="white" font-size="11">'+kind+' '+label+'</text><rect width="192" height="192" fill="#465669"/>';let path=Array.from({length:32},()=>"");for(let r of rs){let k=Math.round(Math.max(0,Math.min(1,fn(r)))*31);path[k]+='M'+(r.x*4)+' '+(r.y*4)+'h4v4h-4z'}for(let k=0;k<32;k++){let v=Math.round(k*255/31);svg+='<path fill="rgb('+v+','+v+','+v+')" d="'+path[k]+'"/>'}svg+='</g>'}}svg+='</svg>';

function arbitrarySlice(n,phi,h){let a=n[0]*Math.cos(phi)+n[1]*Math.sin(phi),b=n[2],lo=Math.max(h,Math.atan2(-a,b)),hi=Math.PI/2;let f=e=>{let s=Math.sin(e),c=Math.cos(e);return [a*(e/2+Math.sin(2*e)/4)+b*s*s/2,a*(s-s**3/3)-b*c**3/3,-a*c**3/3+b*s**3/3]};let l=f(lo),u=f(hi);return u.map((x,i)=>x-l[i])}
let sd=9341;const rng=()=>{sd=(Math.imul(sd,1664525)+1013904223)>>>0;return sd/2**32};let worst=0;
for(let i=0;i<500;i++){let nz=rng(),az=rng()*TAU,n=[Math.sqrt(1-nz*nz)*Math.cos(az),Math.sqrt(1-nz*nz)*Math.sin(az),nz],phi=rng()*TAU,h=(rng()-.5)*Math.PI,a=n[0]*Math.cos(phi)+n[1]*Math.sin(phi),b=nz,ref=[0,0,0],w=(Math.PI/2-h)/8192;
 for(let k=0;k<8192;k++){let e=h+(k+.5)*w,c=Math.cos(e),s=Math.sin(e),v=Math.max(0,a*c+b*s)*c*w;ref[0]+=v;ref[1]+=v*c;ref[2]+=v*s}
 let got=arbitrarySlice(n,phi,h);for(let k=0;k<3;k++)worst=Math.max(worst,Math.abs(got[k]-ref[k]))}
result.generalNormal={queries:500,maxMidpointDifference:worst};

result.angularReference=(function(){
let err=0,rms=0,nn=0;for(let kind of sceneKinds)for(let k=0;k<64;k++){let x=(k*17%47-23)*S,y=(k*23%47-23)*S,bs=boxes(kind,.05);if(z(bs,x,y)>0)continue;let a=exact(bs,x,y),b=[0,0,0,0,0];for(let i=0;i<1536;i++){let p=TAU*(i+.5)/1536,c=Math.cos(p),s=Math.sin(p);for(let [lo,hi] of visibleIntervals(bs,x,y,c,s))momentInterval(b,c,s,lo,hi,2/1536)}let e=Math.abs(a[0]-b[0]);err=Math.max(err,e);rms+=e*e;nn++}
return {n:nn,maxAO:err,rmse:Math.sqrt(rms/nn)}
})();console.log(JSON.stringify(result,null,2));if(process.argv.includes('--svg'))writeFileSync(new URL('./comparison.svg',import.meta.url),svg);
