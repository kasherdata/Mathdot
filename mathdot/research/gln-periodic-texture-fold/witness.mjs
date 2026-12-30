import fs from "node:fs";import path from "node:path";import {createHash} from "node:crypto";

function b64(s){let a="ABCDEFGHIJKLMNOPQRSTUVWXYZabcdefghijklmnopqrstuvwxyz0123456789+/",v=0,b=0,out=[];for(let c of s){let n=a.indexOf(c);if(n<0)continue;v=(v<<6)|n;b+=6;if(b>=8){b-=8;out.push((v>>>b)&255)}}return Uint8Array.from(out)}
function inflate(z,n){let p=16,o=0,out=new Uint8Array(n);function bits(k){let x=0;for(let i=0;i<k;i++,p++)x|=((z[p>>3]>>(p&7))&1)<<i;return x}
 function huff(L){let C=Array(16).fill(0),N=C.slice(),M=[];for(let k of L)if(k)C[k]++;let c=0;for(let k=1;k<=15;k++){c=(c+C[k-1])<<1;N[k]=c;M[k]=new Map}for(let s=0;s<L.length;s++){let k=L[s];if(k){let x=N[k]++,r=0;for(let i=0;i<k;i++)r=(r<<1)|((x>>i)&1);M[k].set(r,s)}}return function(){let r=0;for(let k=1;k<=15;k++){r|=bits(1)<<(k-1);if(M[k].has(r))return M[k].get(r)}throw Error("huff")}}
 let last=0;while(!last){last=bits(1);let type=bits(2);if(type===0){p=(p+7)&~7;let k=bits(16),l=bits(16);if((k^l)!==65535)throw Error("block");while(k--)out[o++]=bits(8);continue}
 let L,D;if(type===1){L=Array.from({length:288},(_,i)=>i<144?8:i<256?9:i<280?7:8);D=Array(32).fill(5)}
 else if(type===2){let nl=bits(5)+257,nd=bits(5)+1,nc=bits(4)+4,order=[16,17,18,0,8,7,9,6,10,5,11,4,12,3,13,2,14,1,15],C=Array(19).fill(0);for(let i=0;i<nc;i++)C[order[i]]=bits(3);let h=huff(C),len=[];while(len.length<nl+nd){let x=h();if(x<16)len.push(x);else{let c=x===16?len.at(-1):0,k=x===16?bits(2)+3:x===17?bits(3)+3:bits(7)+11;while(k--)len.push(c)}}L=len.slice(0,nl);D=len.slice(nl);}
 else throw Error("type");let h=huff(L),g=huff(D);while(true){let x=h();if(x<256){out[o++]=x;continue}if(x===256)break;let lb=[3,4,5,6,7,8,9,10,11,13,15,17,19,23,27,31,35,43,51,59,67,83,99,115,131,163,195,227,258],le=[0,0,0,0,0,0,0,0,1,1,1,1,2,2,2,2,3,3,3,3,4,4,4,4,5,5,5,5,0];let l=lb[x-257]+bits(le[x-257]),s=g(),db=s<4?s+1:((2+(s&1))<<(s/2-1|0))+1,de=s<4?0:(s>>1)-1,d=db+bits(de);if(o<d)throw Error("distance");while(l--){out[o]=out[o-d];o++}}
 }if(o!==n)throw Error("size "+o+" "+n);let a=1,b=0;for(let x of out){a=(a+x)%65521;b=(b+a)%65521}let check=((b<<16)|a)>>>0,expected=((z.at(-4)<<24)|(z.at(-3)<<16)|(z.at(-2)<<8)|z.at(-1))>>>0;if(check!==expected)throw Error("adler");return out}
function png(s){let B=b64(s),u=i=>((B[i]<<24)|(B[i+1]<<16)|(B[i+2]<<8)|B[i+3])>>>0,w=u(16),h=u(20),dep=B[24],ct=B[25],inter=B[28],channels=({0:1,2:3,3:1,4:2,6:4})[ct];if(inter||!channels||dep===16)throw Error("png config");let chunks=[],P,T;for(let i=8;i<B.length;){let n=u(i),name=String.fromCharCode(...B.slice(i+4,i+8)),d=B.slice(i+8,i+8+n);if(name==="PLTE")P=d;if(name==="tRNS")T=d;if(name==="IDAT")for(let x of d)chunks.push(x);i+=12+n}
 let stride=Math.ceil(w*dep*channels/8),bpp=Math.max(1,dep*channels/8),raw=inflate(Uint8Array.from(chunks),h*(stride+1)),scan=new Uint8Array(h*stride),out=new Uint32Array(w*h);function pa(a,b,c){let p=a+b-c,A=Math.abs(p-a),B=Math.abs(p-b),C=Math.abs(p-c);return A<=B&&A<=C?a:B<=C?b:c}
 for(let j=0;j<h;j++){let off=j*stride,f=raw[j*(stride+1)];for(let i=0;i<stride;i++){let a=i>=bpp?scan[off+i-bpp]:0,b=j?scan[off+i-stride]:0,c=j&&i>=bpp?scan[off+i-stride-bpp]:0;scan[off+i]=raw[j*(stride+1)+i+1]+[0,a,b,(a+b)>>1,pa(a,b,c)][f]}
 for(let i=0;i<w;i++){let k=i*channels*dep>>3,z=scan[off+k],r=0,g=0,b=0,a=255;
 if(dep<8)z=(z>>(8-dep-(i*dep&7)))&((1<<dep)-1);
 if(ct===3){r=P[3*z];g=P[3*z+1];b=P[3*z+2];a=T?.[z]??255}
 else if(ct===0){r=g=b=z*255/((1<<dep)-1);if(T&&z===((T[0]<<8)|T[1]))a=0}
 else if(ct===2){r=z;g=scan[off+k+1];b=scan[off+k+2];if(T&&r===T[1]&&g===T[3]&&b===T[5])a=0}
 else if(ct===4){r=g=b=z;a=scan[off+k+1]}
 else{r=z;g=scan[off+k+1];b=scan[off+k+2];a=scan[off+k+3]}
 out[j*w+i]=((r<<24)|(g<<16)|(b<<8)|a)>>>0;}}
 return {w,h,p:out,dep,ct}}
function period({w,h,p}){let px=w,py=h;
 for(let d=1;d<w;d*=2){let ok=w%d===0;for(let j=0;j<h&&ok;j++)for(let i=d;i<w;i++)if(p[j*w+i]!==p[j*w+i%d]){ok=false;break}if(ok){px=d;break}}
 for(let d=1;d<h;d*=2){let ok=h%d===0;for(let j=d;j<h&&ok;j++)for(let i=0;i<w;i++)if(p[j*w+i]!==p[(j%d)*w+i]){ok=false;break}if(ok){py=d;break}}
 return [px,py]}


function approximate(r,k){let {w,h,p}=r;if(w%k||h%k)return null;let a=w/k,b=h/k,n=a*b,s=new Float64Array(n*4);for(let j=0;j<h;j++)for(let i=0;i<w;i++){let ix=((j%b)*a+(i%a))*4,v=p[j*w+i];for(let c=0;c<4;c++)s[ix+c]+=(v>>>(24-8*c))&255;}for(let i=0;i<s.length;i++)s[i]=Math.round(s[i]/(k*k));let max=0,sq=0,count=0;for(let j=0;j<h;j++)for(let i=0;i<w;i++){let ix=((j%b)*a+(i%a))*4,v=p[j*w+i];for(let c=0;c<4;c++){let e=Math.abs(((v>>>(24-8*c))&255)-s[ix+c]);max=Math.max(max,e);sq+=e*e;count++;}}return {k,max,rms:Math.sqrt(sq/count)}}


function minimax(r,k){let {w,h,p}=r;if(w%k||h%k)return null;let a=w/k,b=h/k,n=a*b,lo=new Uint8Array(n*4).fill(255),hi=new Uint8Array(n*4);for(let j=0;j<h;j++)for(let i=0;i<w;i++){let ix=((j%b)*a+(i%a))*4,v=p[j*w+i];for(let c=0;c<4;c++){let z=(v>>>(24-8*c))&255;lo[ix+c]=Math.min(lo[ix+c],z);hi[ix+c]=Math.max(hi[ix+c],z)}}let max=0;for(let j=0;j<lo.length;j++)max=Math.max(max,Math.ceil((hi[j]-lo[j])/2));return max}

const synthetic=()=>{
let seed=59051;function rnd(){seed=(Math.imul(seed,1664525)+1013904223)>>>0;return seed/2**32}
function fold(r,w,h){let p=new Uint32Array(w*h);for(let j=0;j<h;j++)for(let i=0;i<w;i++)p[j*w+i]=r.p[j*r.w+i];return{w,h,p}}
function tile(a,x,y){let w=a.w*x,h=a.h*y,p=new Uint32Array(w*h);for(let j=0;j<h;j++)for(let i=0;i<w;i++)p[j*w+i]=a.p[(j%a.h)*a.w+i%a.w];return{w,h,p}}
function down(r){let w=Math.max(1,r.w>>1),h=Math.max(1,r.h>>1),p=new Uint32Array(w*h);for(let j=0;j<h;j++)for(let i=0;i<w;i++){let a=r.p[(2*j%r.h)*r.w+2*i%r.w],b=r.p[(2*j%r.h)*r.w+(2*i+1)%r.w],c=r.p[((2*j+1)%r.h)*r.w+2*i%r.w],d=r.p[((2*j+1)%r.h)*r.w+(2*i+1)%r.w],z=0;for(let k=0;k<4;k++){let s=24-8*k;z|=Math.round((((a>>>s)&255)+((b>>>s)&255)+((c>>>s)&255)+((d>>>s)&255))/4)<<s}p[j*w+i]=z>>>0}return{w,h,p}}
function mips(r){let a=[r];while(r.w>1||r.h>1){r=down(r);a.push(r)}return a}
function exact(A,B){for(let j=0;j<A.h;j++)for(let i=0;i<A.w;i++)if(A.p[j*A.w+i]!==B.p[(j%B.h)*B.w+i%B.w])return false;return true}
function sample(r,u,v,clamp=false){let x=u*r.w-.5,y=v*r.h-.5,i=Math.floor(x),j=Math.floor(y),s=x-i,t=y-j;
 let wrap=(x,n)=>clamp?Math.max(0,Math.min(n-1,x)):(x%n+n)%n,a=r.p[wrap(j,r.h)*r.w+wrap(i,r.w)]>>>24,b=r.p[wrap(j,r.h)*r.w+wrap(i+1,r.w)]>>>24,c=r.p[wrap(j+1,r.h)*r.w+wrap(i,r.w)]>>>24,d=r.p[wrap(j+1,r.h)*r.w+wrap(i+1,r.w)]>>>24;
 return ((1-s)*a+s*b)*(1-t)+((1-s)*c+s*d)*t}
function tri(m,u,v,L,clamp=false){let z=Math.max(0,Math.min(m.length-1,L)),i=Math.floor(z),t=z-i;return (1-t)*sample(m[i],u,v,clamp)+t*sample(m[Math.min(i+1,m.length-1)],u,v,clamp)}
let stats={cases:0,levelChecks:0,violations:0,queries:0,maxErr:0,clampMismatch:0,mutatedRefuse:0,mipMutatedRefuse:0,commonMismatchRefuse:0,bytes:0,foldBytes:0,bcBlockBytes:0,foldBcBlockBytes:0};
for(let i=0;i<96;i++){let pw=2**(i%6),ph=2**((i*5+1)%6),kx=2**(1+(i%3)),ky=2**((i>>2)%4),p=Uint32Array.from({length:pw*ph},()=>Math.floor(rnd()*2**32)),a={w:pw,h:ph,p},r=tile(a,kx,ky),A=mips(r),B=mips(a),k=period(r);stats.cases++;if(k[0]>pw||k[1]>ph)throw Error("period");
for(let j=0;j<A.length;j++){stats.levelChecks++;if(!exact(A[j],B[Math.min(j,B.length-1)]))stats.violations++}
stats.bytes+=A.reduce((s,v)=>s+4*v.w*v.h,0);stats.foldBytes+=B.reduce((s,v)=>s+4*v.w*v.h,0);stats.bcBlockBytes+=A.reduce((s,v)=>s+16*Math.ceil(v.w/4)*Math.ceil(v.h/4),0);stats.foldBcBlockBytes+=B.reduce((s,v)=>s+16*Math.ceil(v.w/4)*Math.ceil(v.h/4),0);
for(let j=0;j<512;j++){let u=rnd()*8-4,v=rnd()*8-4,L=rnd()*(A.length+3)-1,e=Math.abs(tri(A,u,v,L)-tri(B,u*kx,v*ky,L));stats.maxErr=Math.max(stats.maxErr,e);stats.queries++;if(Math.abs(tri(A,u,v,L,true)-tri(B,u*kx,v*ky,L,true))>1e-8)stats.clampMismatch++}
let x=r.p[r.p.length-1];r.p[r.p.length-1]=x^1;stats.mutatedRefuse+=!exact(r,a);r.p[r.p.length-1]=x;A[1].p[0]^=1;stats.mipMutatedRefuse+=!exact(A[1],B[Math.min(1,B.length-1)]);
let normal={...r,p:Uint32Array.from(r.p,()=>Math.floor(rnd()*2**32))};stats.commonMismatchRefuse+=!exact(normal,fold(normal,pw,ph));
}
return stats;};
const files=[{"path":"3d/sprites/textures/checker.png","sha":"46b3bf286cfde8a3f522bc9046834c6d96514a95"},{"path":"3d/csg/textures/checker.png","sha":"46b3bf286cfde8a3f522bc9046834c6d96514a95"},{"path":"3d/kinematic_character/models/white_wood.png","sha":"a570227e8361583fb6d700053fc4e572332b9f26"},{"path":"3d/ik/addons/sade/editor_gizmo_texture.png","sha":"8f3f5ef31960a52c9032c626a831e949a74f63c1"},{"path":"3d/ik/fps/gun_textures.png","sha":"30657cd1c9c5f1513146791436b3dbabf3040f76"},{"path":"3d/labels_and_texts/textures/textmesh_texture.png","sha":"a46d1d8851f2043328eb363a2b547566482f06e1"},{"path":"3d/ik/model/godot_battle_bot_colors.png","sha":"ad6809b224db0b97925309a9ab8770914e9de745"},{"path":"3d/voxel/world/textures/texture_sheet.png","sha":"72e5969f567437f22d85a74208abecb362bce55b"},{"path":"3d/truck_town/vehicles/truck_trailer.png","sha":"b0b70426517ecafdd6136a5186b883a6293b58af"}];
const publicCheckout=process.argv[2];let actual=[];if(publicCheckout){for(let f of files){const bytes=fs.readFileSync(path.join(publicCheckout,f.path));const sha=createHash("sha1").update("blob "+bytes.length+"\0").update(bytes).digest("hex");if(sha!==f.sha)throw new Error("blob changed: "+f.path);let r=png(bytes.toString("base64"));actual.push({...f,shape:[r.w,r.h,r.dep,r.ct,period(r)],values:[2,4,8,16].map(k=>approximate(r,k)),minimax:[2,4,8,16].map(k=>minimax(r,k))})}}console.log(JSON.stringify({synthetic:synthetic(),actual},null,2));