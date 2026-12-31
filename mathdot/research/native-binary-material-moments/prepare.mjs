import {readFileSync,writeFileSync,mkdirSync} from 'node:fs';
import {join} from 'node:path';
import {createHash} from 'node:crypto';
const bytes=readFileSync(process.argv[2]),out=process.argv[3];if(!out||bytes.length!==65536||createHash('sha256').update(bytes).digest('hex')!=='a836f50c18221de03c99b7d550937feba42ec2be0867fc5198531c2e4f16ccc8')throw Error('wrong LUT/output directory');mkdirSync(out,{recursive:true});
const raw=Array.from(bytes);
const F=Math.fround,clamp=(x,a=0,b=1)=>Math.max(a,Math.min(b,x)),mix=(a,b,p)=>a*(1-p)+b*p;
const vm=(a,b,p)=>a.map((x,i)=>mix(x,b[i],p)),add=(a,b)=>a.map((x,i)=>x+b[i]),mul=(a,b)=>a.map((x,i)=>x*b[i]),scale=(a,p)=>a.map(x=>x*p),dot=(a,b)=>a.reduce((s,x,i)=>s+x*b[i],0),unit=a=>scale(a,1/Math.hypot(...a)),cross=(a,b)=>[a[1]*b[2]-a[2]*b[1],a[2]*b[0]-a[0]*b[2],a[0]*b[1]-a[1]*b[0]];
const half=h=>((h>>10)&31)===0?(h&1023)*2**-24:(1+(h&1023)/1024)*2**(((h>>10)&31)-15);
let T=[];for(let i=0;i<65536;i+=4)T.push([half(raw[i]+256*raw[i+1]),half(raw[i+2]+256*raw[i+3])]);
function sample(v,r){let x=127*Math.sqrt(Math.sqrt(clamp((v-.0001)/.9999))),y=127*Math.sqrt(clamp(r)),a=Math.floor(x),b=Math.floor(y),u=x-a,t=y-b,c=Math.min(a+1,127),d=Math.min(b+1,127);return vm(vm(T[b*128+a],T[b*128+c],u),vm(T[d*128+a],T[d*128+c],u),t);}
function mat(a,s){let f=a.slice(0,3).map(x=>mix(.16*s*s,x,a[3]));return {f,d:scale(a.slice(0,3),1-a[3]),fd:clamp(16.5*f.reduce((a,b)=>a+b),a[3],1),fe:clamp(50*f[1],a[3],1)};}
function kern(n,l,v,r){let h=unit(add(l,v)),nl=Math.max(0,dot(n,l)),nv=clamp(dot(n,v),.0001,1),nh=clamp(dot(n,h)),lh=clamp(dot(l,h)),a=r*r,cc=cross(n,h),den=dot(cc,cc)+a*a*nh*nh,q=nl>0&&r>0?nl*a*a/(Math.PI*den*den)*(.5/mix(2*nl*nv,nl+nv,a)):0,[A,B]=sample(nv,r),k=1/B-1;return {q,t:(1-lh)**5,lam:nl/Math.PI,A,B,k,sky:add([.35,.6,.95],scale([.85,.35,.1],(1-r)**2))};}
function shade(p,z){let c=p.f.map(x=>1+z.k*x);return {d:add(scale(mul(c,p.f.map(x=>(1-z.t)*x+z.t*p.fd)),z.q),scale(p.d,z.lam)),e:add(mul(z.sky,mul(c,p.f.map(x=>(z.B-z.A)*x+z.A*p.fe))),scale(p.d,.25))};}
function common(a,b,p,z){let m1=vm(a.f,b.f,p),m2=vm(mul(a.f,a.f),mul(b.f,b.f),p),df=vm(a.d,b.d,p),cd=vm(scale(a.f,a.fd),scale(b.f,b.fd),p),ce=vm(scale(a.f,a.fe),scale(b.f,b.fe),p),fd=mix(a.fd,b.fd,p),fe=mix(a.fe,b.fe,p);return {d:add(scale(m1.map((x,i)=>(1-z.t)*x+z.t*fd+z.k*((1-z.t)*m2[i]+z.t*cd[i])),z.q),scale(df,z.lam)),e:add(mul(z.sky,m1.map((x,i)=>z.A*fe+(z.B-z.A)*x+z.k*(z.A*ce[i]+(z.B-z.A)*m2[i]))),scale(df,.25))};}
let st=0xf9ad31c2;const rand=()=>((st=(Math.imul(st,1664525)+1013904223)>>>0)+.5)/2**32,range=(a,b)=>mix(a,b,rand());
function dir(){let z=range(.025,1),p=range(0,2*Math.PI);return [Math.sqrt(1-z*z)*Math.cos(p),Math.sqrt(1-z*z)*Math.sin(p),z,0];}
let names=['bright_equal','dark_equal','mixed_rough','random_equal','refuse_normal','refuse_zero','refuse_mismatch','refuse_disabled'],rows=[],oracle=[];
function err(a,b){return Math.max(...a.map((x,i)=>Math.abs(x-b[i])))/(1+Math.max(...b.map(Math.abs)));}
let summary={};
for(let g of names){let o=summary[g]={n:0,accepted:0,dBase:0,eBase:0,maxCommonErr:0,dMax:0,eMax:0};for(let i=0;i<512;i++){
let p=i%16===0?0:i%16===1?1:i%16===2?.5:rand(),a=[.08,.2,.11,0],b=[.92,.63,.18,1],s0=.5,s1=.5,r0=range(.06,.95),r1=r0,mode=0,enabled=1,n0=[0,0,1,0],n1=n0.slice(),L=dir(),V=dir();if(i%8===0)L=[-V[0],-V[1],V[2],0];
if(g==='dark_equal'){a=[.003,.006,.002,0];b=[.01,.005,.02,.1];s0=.15;s1=.2;}
if(g==='mixed_rough'){r0=range(.06,.25);r1=range(.6,.95);mode=1;}
if(g==='random_equal'){a=[range(.001,1),range(.001,1),range(.001,1),rand()];b=[range(.001,1),range(.001,1),range(.001,1),rand()];s0=range(.05,.9);s1=range(.05,.9);}
if(g==='refuse_normal')n1=unit([.2,-.1,1]).concat(0);if(g==='refuse_zero'){r0=0;mode=1;}if(g==='refuse_mismatch')r1=.98;if(g==='refuse_disabled')enabled=0;
let row=[...a,...b,s0,s1,r0,r1,p,mode,enabled,0,...n0,...n1,...L,...V].map(F);rows.push(row);
let aa=row.slice(0,4),bb=row.slice(4,8),par=row.slice(8,12),ctl=row.slice(12,16),na=unit(row.slice(16,19)),nb=unit(row.slice(20,23)),l=unit(row.slice(24,27)),v=unit(row.slice(28,31)),pp=clamp(ctl[0]),m=ctl[1],eligible=ctl[2]===1&&ctl[0]>=0&&ctl[0]<=1&&row.slice(16,19).every((x,j)=>x===row[20+j])&&par[2]>=F(.06)&&par[3]>=F(.06)&&par[2]<=1&&par[3]<=1&&((m===0&&par[2]===par[3])||m===1);
let baseline=shade(mat(vm(aa,bb,pp),mix(par[0],par[1],pp)),kern(unit(vm(row.slice(16,19),row.slice(20,23),pp)),l,v,clamp(mix(par[2],par[3],pp))));let target=baseline,status=0;
if(eligible){let pa=mat(aa,par[0]),pb=mat(bb,par[1]),x=shade(pa,kern(na,l,v,par[2])),y=shade(pb,kern(nb,l,v,par[3]));target={d:vm(x.d,y.d,pp),e:vm(x.e,y.e,pp)};status=m===0?1:2;if(m===0){let z=common(pa,pb,pp,kern(na,l,v,par[2]));o.maxCommonErr=Math.max(o.maxCommonErr,err(z.d,target.d),err(z.e,target.e));}o.accepted++;}
o.n++;let de=err(baseline.d,target.d),ee=err(baseline.e,target.e);o.dBase+=de;o.eBase+=ee;o.dMax=Math.max(o.dMax,de);o.eMax=Math.max(o.eMax,ee);oracle.push({g,status,base:[...baseline.d,...baseline.e],target:[...target.d,...target.e]});}o.dBase/=o.n;o.eBase/=o.n;}
let bin=Buffer.alloc(rows.length*128);rows.forEach((row,i)=>row.forEach((x,j)=>bin.writeFloatLE(x,i*128+j*4)));writeFileSync(join(out,'input.bin'),bin,{flag:'wx'});writeFileSync(join(out,'oracle.json'),JSON.stringify({oracle,summary},null,2),{flag:'wx'});console.log(JSON.stringify(summary));
