import { readFileSync } from "node:fs";
const dds1=readFileSync(process.argv[2]||"servers/rendering/storage/ltc/ltc_lut1.dds").toString("base64");
const dds2=readFileSync(process.argv[3]||"servers/rendering/storage/ltc/ltc_lut2.dds").toString("base64");
// Original source-matched LTC basis witness; two DDS inputs at pinned commit.
function b64(s){const abc="ABCDEFGHIJKLMNOPQRSTUVWXYZabcdefghijklmnopqrstuvwxyz0123456789+/";let a=[],v=0,b=0;for(let c of s){let x=abc.indexOf(c);if(x<0)continue;v=(v<<6)|x;b+=6;if(b>=8){b-=8;a.push((v>>b)&255);}}return Uint8Array.from(a);}
function lutBytes(bytes){let view=new DataView(bytes.buffer,bytes.byteOffset,bytes.byteLength);if(bytes.length!==65684||view.getUint32(128,true)!==2)throw Error("unexpected DDS");return Float64Array.from({length:16384},(_,i)=>view.getFloat32(148+i*4,true));}
const A=lutBytes(b64(dds1)),B=lutBytes(b64(dds2));
let row0={bad:0,maxScaleDifference:0,maxOffDiagonal:0};for(let i=0;i<64;i++){let [a,b,c,d]=A.slice(i*4,i*4+4),e=B[i*4];row0.bad+=a!==c||b!==0||d!==0||e!==1;row0.maxScaleDifference=Math.max(row0.maxScaleDifference,Math.abs(a-c));row0.maxOffDiagonal=Math.max(row0.maxOffDiagonal,Math.abs(b),Math.abs(d),Math.abs(e-1));}
const add=(a,b)=>a.map((x,i)=>x+b[i]),sub=(a,b)=>a.map((x,i)=>x-b[i]),mul=(a,b)=>a.map(x=>x*b),dot=(a,b)=>a.reduce((s,v,i)=>s+v*b[i],0),cross=(a,b)=>[a[1]*b[2]-a[2]*b[1],a[2]*b[0]-a[0]*b[2],a[0]*b[1]-a[1]*b[0]],len=a=>Math.hypot(...a),unit=a=>mul(a,1/len(a));
const F=Math.fround,vdot=(a,b)=>F(F(F(a[0]*b[0])+F(a[1]*b[1]))+F(a[2]*b[2])),vcross=(a,b)=>[F(F(a[1]*b[2])-F(a[2]*b[1])),F(F(a[2]*b[0])-F(a[0]*b[2])),F(F(a[0]*b[1])-F(a[1]*b[0]))],vnorm=a=>{let s=F(Math.sqrt(vdot(a,a)));return a.map(x=>F(x/s));};
function half(x){if(!x)return x;let a=Math.abs(x),e=Math.max(-24,Math.floor(Math.log2(a))-10),q=a/2**e,i=Math.floor(q),r=q-i;return Math.sign(x)*(i+(r>.5||r===.5&&i%2?1:0))*2**e;}
const clamp=(x,a,b)=>Math.min(b,Math.max(a,x));
function thetaApprox(v){let x=Math.abs(v),r=(-.156583*x+Math.PI/2)*Math.sqrt(1-x);return v>=0?r:Math.PI-r;}
function safeAxis(n){return Math.abs(n[2])<.7?[0,0,-1]:[1,0,0];}
function fixed(n){let z=unit(mul(sub(safeAxis(n),mul(n,dot(n,safeAxis(n)))),-1)),x=cross(n,z);return {n,x,z,theta:0};}
function legacy(n,e){let d=vdot(n,e),z=vnorm(n.map((x,i)=>F(-F(e[i]-F(x*d))))),x=vcross(n,z);return{n,x,z,theta:thetaApprox(d)};}
function robust(n,e,fp=false){let N=fp?vnorm(n):unit(n),E=fp?vnorm(e):unit(e),delta=e.map((v,i)=>fp?F(v-n[i]):v-n[i]),v=fp?vcross(n,delta):cross(n,delta),d=fp?vdot(n,e):dot(n,e),m=len(v),nlen=fp?F(Math.sqrt(F(vdot(n,n)*vdot(e,e)))):len(n)*len(e),cs=clamp(d/nlen,-1,1),sn=m/nlen,theta0=(-.156583*Math.abs(cs)+Math.PI/2)*sn/Math.sqrt(1+Math.abs(cs)),theta=cs>=0?theta0:Math.PI-theta0;if(m<1e-12){let f=fixed(N);return{...f,theta:0,fallback:true};}let x=fp?vnorm(mul(v,-1)):unit(mul(v,-1)),z=fp?vnorm(vcross(x,N)):unit(cross(x,N));x=fp?vnorm(vcross(N,z)):unit(cross(N,z));if(!fp){z=unit(cross(unit(mul(v,-1)),N));x=unit(cross(N,z));}return {n:N,x,z,theta,fallback:false};}
function interp(data,r,th,j){let x=clamp(Math.max(r,.02)*63,0,63),y=clamp(th/(Math.PI*.5)*63,0,63),ix=Math.floor(x),iy=Math.floor(y),fx=x-ix,fy=y-iy,k=(x,y)=>data[(Math.min(63,y)*64+Math.min(63,x))*4+j];return (1-fy)*((1-fx)*k(ix,iy)+fx*k(ix+1,iy))+fy*((1-fx)*k(ix,iy+1)+fx*k(ix+1,iy+1));}
function ltc(r,th){let a=interp(A,r,th,0),b=interp(A,r,th,1),c=interp(A,r,th,2),d=interp(A,r,th,3),e=interp(B,r,th,0),s=1/(a*e-b*d);return [[0,-d*s,-e*s],[0,a*s,b*s],[1/c,0,0]];}
function rotate(P,b){return [dot(P,b.x),dot(P,b.n),dot(P,b.z)];}
function MM(M,p){return M.map(a=>dot(a,p));}
function clip(points,n){let out=[];for(let i=0;i<points.length;i++){let a=points[i],b=points[(i+1)%points.length],x=dot(n,a),y=dot(n,b);if(x>0)out.push(a);if((x>0)!==(y>0))out.push(add(mul(a,-y/(x-y)),mul(b,x/(x-y))));}return out;}
function vectorIntegral(P){let p=P.map(unit),F=[0,0,0];for(let i=0;i<p.length;i++){let a=p[i],b=p[(i+1)%p.length],c=cross(a,b),s=len(c),theta=Math.atan2(s,dot(a,b));if(s>1e-20)F=add(F,mul(c,theta/s));}return F;}
function integral(P,n){let p=clip(P,n);if(p.length<3)return 0;return Math.abs(dot(vectorIntegral(p),n))/(2*Math.PI);}
function spec(P,b,r,mode="precise"){let M=ltc(r,b.theta);return integral(P.map(p=>MM(M,rotate(p,b))),[0,1,0]);}
function texProxy(P){let F=vectorIntegral(P),lx=sub(P[1],P[0]),ly=sub(P[3],P[0]),ln=cross(lx,ly);if(dot(F,F)<1e-16)return[.5,.5,Infinity];let dist=dot(P[0],ln),d=dist/dot(F,ln),li=sub(mul(F,d),P[0]),a=dot(lx,lx),b=dot(lx,ly),yp=sub(ly,mul(lx,b/a)),v=dot(li,yp)/dot(yp,yp),u=dot(li,lx)/a-b/a*v;return[u,v,Math.log(2048*Math.abs(dist)/Math.pow(dot(ln,ln),.75))/Math.log(3)];}
let seed=0xd018b61;function rand(){seed=(Math.imul(seed,1664525)+1013904223)>>>0;return seed/4294967296;}

let rows=[];for(let rough of [.02,.03,.05,.1,.25,.5,1])for(let th of [0,1e-8,1e-7,1e-6,1e-5,1e-4,1e-3])for(let i=0;i<80;i++){let N=[0,1,0],phi=rand()*Math.PI*2,E=[Math.sin(th)*Math.cos(phi),Math.cos(th),Math.sin(th)*Math.sin(phi)],b=robust(N,E,false),f=fixed(N),s=rough*rough,d=1,w=s*(.2+2*rand()),h=s*(.2+2*rand()),dx=s*(rand()-.5)*5,dz=s*(rand()-.5)*5,P=[[dx-w,d,dz-h],[dx+w,d,dz-h],[dx+w,d,dz+h],[dx-w,d,dz+h]],ref=spec(P,b,rough),zero=spec(P,f,rough);let err=Math.abs(ref-zero),thetaActual=b.theta;rows.push({rough,th,i,ref,zero,err,thetaActual});}let groups={};for(let th of [0,1e-8,1e-7,1e-6,1e-5,1e-4,1e-3]){let a=rows.filter(x=>x.th===th);groups[th]={max:Math.max(...a.map(x=>x.err)),mean:a.reduce((s,x)=>s+x.err,0)/a.length};}console.log(JSON.stringify({row0,cases:rows.length,groups,rows}));