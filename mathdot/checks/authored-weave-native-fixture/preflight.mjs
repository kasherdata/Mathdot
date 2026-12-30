// Rounded FP32 approximation of weave.glsl plus 8-bit subtexel linear weight model.
import {readFileSync} from 'node:fs';
const read=name=>readFileSync(new URL(name,import.meta.url),'utf8').trim();
const d=JSON.parse(read('fixture_header.json'));
for(const k of ['direct_rgba16f','mass_r16f','queries_f32','expected_f32'])d[k]=read(k+'.b64');
function dec(s){const abc="ABCDEFGHIJKLMNOPQRSTUVWXYZabcdefghijklmnopqrstuvwxyz0123456789+/";const map={};for(let i=0;i<64;i++)map[abc[i]]=i;let out=new Uint8Array(Math.floor(s.length*3/4)),n=0;for(let i=0;i<s.length;i+=4){let a=(map[s[i]]<<18)|(map[s[i+1]]<<12)|((map[s[i+2]]??0)<<6)|(map[s[i+3]]??0);out[n++]=a>>16;if(s[i+2]!="=")out[n++]=a>>8;if(s[i+3]!="=")out[n++]=a}return out.slice(0,n)}
function half(s){return Float32Array.from(new Uint16Array(dec(s).buffer),x=>{let sign=x&32768?-1:1,ex=(x>>10)&31,m=x&1023;return ex===0?sign*m*2**-24:ex===31?(m?NaN:sign*Infinity):sign*(1+m/1024)*2**(ex-15)})}
const q=new Float32Array(dec(d.queries_f32).buffer),e=new Float32Array(dec(d.expected_f32).buffer),tab=half(d.direct_rgba16f),mass=half(d.mass_r16f);
const f=Math.fround,add=(a,b)=>f(f(a)+f(b)),sub=(a,b)=>f(f(a)-f(b)),mul=(a,b)=>f(f(a)*f(b)),div=(a,b)=>f(f(a)/f(b)),sqrt=x=>f(Math.sqrt(f(x))),cos=x=>f(Math.cos(f(x))),sin=x=>f(Math.sin(f(x))),atan=(y,x)=>f(Math.atan2(f(y),f(x))),acos=x=>f(Math.acos(f(x))),PI=f(Math.PI),NU=f(.12);
const cl=(x,a,b)=>Math.max(f(a),Math.min(f(b),x)),dot=(v,w)=>add(add(mul(v[0],w[0]),mul(v[1],w[1])),mul(v[2],w[2])),norm=v=>sqrt(dot(v,v)),normalize=v=>{let len=norm(v);return v.map(x=>div(x,len))},wrap=(p,period)=>sub(p,mul(Math.floor(div(p,period)),period)),mix=(a,b,x)=>add(mul(a,sub(1,x)),mul(b,x)),len2=(x,y)=>sqrt(add(mul(x,x),mul(y,y)));
function texture(data,layer,u,v,w,h,ch){
    let X=sub(mul(u,w),.5),Y=sub(mul(v,h),.5),x=Math.floor(X),y=Math.floor(Y),fx=Math.round((X-x)*256)/256,fy=Math.round((Y-y)*256)/256;
    let at=(i,j,k)=>data[((layer*h+Math.max(0,Math.min(h-1,j)))*w+((i%w+w)%w))*ch+k];
    return Array.from({length:ch},(_,k)=>mix(mix(at(x,y,k),at(x+1,y,k),fx),mix(at(x,y+1,k),at(x+1,y+1,k),fx),fy));
}
function test(i){
    let p=Array.from(q.slice(i*12,i*12+4)),r=Array.from(q.slice(i*12+4,i*12+8)),meta=Array.from(q.slice(i*12+8,i*12+12)),id=p[3],F0=[.075,.045,.03][id];let E=e.slice(i*23,i*23+23);
    if(![...p,...r,...meta].every(Number.isFinite)||id<0||id>=3||Math.floor(id)!==id||meta[0]!==1||meta[1]!==1||meta[2]!==1||Math.abs(sub(dot(p,p),1))>1e-4||Math.abs(sub(dot(r,r),1))>1e-4||Math.abs(sub(r[3],F0))>1e-6)return null;
    let v=normalize(p.slice(0,3)),l=normalize(r.slice(0,3));if(Math.min(v[2],l[2])<f(.25))return null;
    let h=normalize(v.map((x,k)=>add(x,l[k]))),rad=len2(h[0],h[1]),ha=atan(rad,h[2]),hp=rad>1e-8?wrap(atan(h[1],h[0]),mul(2,PI)):0;
    let T=[mul(cos(ha),cos(hp)),mul(cos(ha),sin(hp)),-sin(ha)],B=[-sin(hp),cos(hp),0],dx=dot(v,T),dy=dot(v,B),dr=len2(dx,dy),vz=cl(dot(v,h),0,1),theta=atan(dr,vz),phi=dr>1e-7?wrap(atan(dy,dx),PI):0;
    let a=cos(ha),b=mul(sin(ha),Math.abs(cos(phi))),rho=len2(a,b),maxd=Math.max(0,sub(acos(cl(div(NU,Math.max(rho,1e-20)),0,1)),atan(b,a))),umax=acos(NU);
    if(ha>umax||maxd<1e-7||theta>add(maxd,1e-6))return null;
    let u=mul(cl(div(theta,maxd),0,1),3),pp=mul(div(phi,PI),6),d0=Math.max(0,Math.min(2,Math.floor(u))),d1=d0+1,fu=cl(sub(u,d0),0,1),p0=Math.floor(pp)%6,p1=(p0+1)%6,fp=sub(pp,Math.floor(pp));
    let deg=mul(ha,div(180,PI)),hidx=deg<=75?div(deg,15):add(5,div(sub(ha,div(mul(75,PI),180)),sub(umax,div(mul(75,PI),180))));
    let uh=add(div(hp,mul(2,PI)),div(.5,12)),vh=div(add(hidx,.5),7),base=id*24;
    let q00=texture(tab,base+d0*6+p0,uh,vh,12,7,4),q01=texture(tab,base+d0*6+p1,uh,vh,12,7,4),q10=texture(tab,base+d1*6+p0,uh,vh,12,7,4),q11=texture(tab,base+d1*6+p1,uh,vh,12,7,4);
    let lut=q00.map((x,k)=>mix(mix(x,q01[k],fp),mix(q10[k],q11[k],fp),fu));
    let M=texture(mass,id,add(div(hp,mul(2,PI)),div(.5,90)),div(add(div(deg,2),.5),46),90,46,1)[0];
    let s=sub(1,vz),s2=mul(s,s),F=add(F0,mul(sub(1,F0),mul(mul(s2,s2),s))),bb=cl(lut[0],0,1),rest=lut.slice(1).map(x=>Math.max(0,x)),spec=div(mul(mul(F,M),bb),mul(4,v[2])),rgb=rest.map(x=>add(spec,mul(x,l[2])));
    return [...rgb,1,M,bb,...rest,0,0,0];
}
let admitted=0,refused=0,fail=0,worst=0,details=[],den=[0,0,0],err=[0,0,0];
for(let i=0;i<d.query_count;i++){
    const A=test(i),E=e.slice(i*23,i*23+23),id=q[i*12+3];
    if(A===null){refused++;if(E[3]!==0){fail++;details.push(["refusal mismatch",i])}continue}
    admitted++;if(E[3]!==1){fail++;details.push(["admission mismatch",i]);continue}
    for(const k of [0,1,2,4,5,6,7,8]){let ix=k<3?15+k:k===4?18:19+k-5,tol=Math.max(2e-5,Math.abs(E[k])*3e-4)+E[ix],ratio=Math.abs(A[k]-E[k])/tol;worst=Math.max(worst,ratio);if(!Number.isFinite(ratio)||ratio>1){fail++;if(details.length<20)details.push({i,k,A:A[k],E:E[k],tol,ratio})}}
    for(let k=0;k<3;k++){den[id]+=E[12+k]**2;err[id]+=(A[k]-E[12+k])**2}
}
let result={admitted,refused,fail,worst,details,quality:err.map((x,i)=>Math.sqrt(x/den[i]))};
console.log(JSON.stringify(result,null,2));if(fail)process.exit(1);
