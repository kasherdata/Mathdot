"use strict";
// Original virtual stained-window single-scatter scene. Nondimensional authored haze.
// Wyman et al. JCGT 2013 analytic CMF equations, independently expressed; no dataset redistributed.
const N=128,G=49,MAX=8,NC=5,PI=Math.PI,clamp=(x,a=0,b=1)=>Math.max(a,Math.min(b,x)),g=(x,m,s)=>Math.exp(-.5*((x-m)/s)**2),sinc=x=>Math.abs(x)<1e-8?1:Math.sin(x)/x;
function cmf(x){let a=(m,l,r)=>Math.exp(-.5*((x-m)*(x<m?l:r))**2);return [Math.max(0,1.056*a(599.8,.0264,.0323)+.362*a(442,.0624,.0374)-.065*a(501.1,.049,.0382)),.821*a(568.8,.0213,.0247)+.286*a(530.9,.0613,.0322),1.217*a(437,.0845,.0278)+.681*a(459,.0385,.0725)]}
function sun(w){return (550/w)**5*Math.expm1(2490/550)/Math.expm1(2490/w)}
function glass(c,w){if(c===0)return .05+.76*g(w,615,34);if(c===1)return .04+.73*g(w,525,29);if(c===2)return .04+.72*g(w,455,24);if(c===3)return .025+.58*g(w,575,13)+.22*g(w,450,9);return .12+.48*g(w,610,38)+.30*g(w,460,25)}
function spec(n){let a=[];for(let i=0;i<n;i++){let w=380+(i+.5)*400/n;let C=cmf(w),sr=(550/w)**4,sm=(550/w)**.7; a.push({w,weight:C.map(x=>x*sun(w)*400/n/106.8),sr,sm})}return a}
function integral(S,c,A,B){let out=new Float64Array(6);for(let s of S){let v=glass(c,s.w)*Math.exp(-A*s.sr-B*s.sm);for(let j=0;j<3;j++){let t=v*s.weight[j];out[j]+=t*s.sr;out[j+3]+=t*s.sm}}return out}
function fit(S,c){let a=integral(S,c,0,0),b=new Float64Array(6),d=new Float64Array(6);for(let s of S){let v=glass(c,s.w);for(let j=0;j<3;j++){let t=v*s.weight[j];b[j]+=t*s.sr*s.sr;b[j+3]+=t*s.sm*s.sr;d[j]+=t*s.sr*s.sm;d[j+3]+=t*s.sm*s.sm}}return {a,b:b.map((v,i)=>v/a[i]),d:d.map((v,i)=>v/a[i])}}
function lookupBuild(S){let table=new Float64Array(NC*G*G*6);for(let c=0;c<NC;c++)for(let y=0;y<G;y++)for(let x=0;x<G;x++)table.set(integral(S,c,x*MAX/(G-1),y*MAX/(G-1)),((c*G+y)*G+x)*6);return table}
function sample(T,c,A,B){if(A<0||B<0||A>MAX||B>MAX)throw Error("column out of table");let x=A*(G-1)/MAX,y=B*(G-1)/MAX,i=Math.min(G-2,Math.floor(x)),j=Math.min(G-2,Math.floor(y)),u=x-i,v=y-j,base=((c*G+j)*G+i)*6;let out=[];for(let k=0;k<6;k++)out.push((1-v)*((1-u)*T[base+k]+u*T[base+6+k])+v*((1-u)*T[base+G*6+k]+u*T[base+G*6+6+k]));return out}
function D(a,b,z){return a[0]*z[0]+a[1]*z[1]+a[2]*z[2]+b}
function medium(frame,mode){let r=mode===0?.008:mode===1?.12:.235,m=mode===0?.16:mode===1?.18:.31;return [[r,[.34,1.8,2.2,1.1,frame*.83]],[m,[.66,3.9,2.6,-1.5,frame*1.3],[.21,-6.2,.8,2.7,frame*.5]]]}
function rho(m,p){return m[0]*(1+m.slice(1).reduce((s,a)=>s+a[0]*Math.cos(D(a.slice(1,4),a[4],p)),0))}
function depth(m,a,b){let d=b.map((v,i)=>v-a[i]),mid=b.map((v,i)=>(v+a[i])*.5);return m[0]*Math.hypot(...d)*(1+m.slice(1).reduce((s,k)=>s+k[0]*Math.cos(D(k.slice(1,4),k[4],mid))*sinc(D(k.slice(1,4),0,d)/2),0))}
function hit(x,y){let U=x+1.7,V=y+1.18;if(U<0||U>3.4||V<0||V>2.36)return -1;let i=Math.floor(U/.68),j=Math.floor(V/.59);let a=U/.68-i,b=V/.59-j;if(a<.048||a>.952||b<.054||b>.946||Math.abs(a-.5)+Math.abs(b-.5)>.89)return -1;return (i+(j===2?1:0))%5}
function phase(d){let l=Math.hypot(...d),cos=-d[1]/l,g=.57;return [3/(16*PI)*(1+cos*cos),(1-g*g)/(4*PI*(1+g*g-2*g*cos)**1.5)]}
function srgb(v){let x=clamp(v);return x<=.0031308?12.92*x:1.055*x**(1/2.4)-.055}
function rgb(a){return [3.2406*a[0]-1.5372*a[1]-.4986*a[2],-.9689*a[0]+1.8758*a[1]+.0415*a[2],.0557*a[0]-.2040*a[1]+1.0570*a[2]]}
function build(){let S=spec(401),tables=[9,31,401].map(n=>lookupBuild(spec(n))),fits=Array.from({length:NC},(_,i)=>fit(S,i));return {S,tables,fits}}
function metrics(a,b){let s=0,m=0,display=0;for(let i=0;i<a.length;i++){let d=a[i]-b[i];s+=d*d;m=Math.max(m,Math.abs(d))}for(let i=0;i<a.length;i+=3){let r=rgb(a.slice(i,i+3)),t=rgb(b.slice(i,i+3));for(let j=0;j<3;j++)display+=(255*(srgb(85*r[j])-srgb(85*t[j])))**2}return {xyzRMS:Math.sqrt(s/a.length),xyzMax:m,displayRMS:Math.sqrt(display/a.length)}}
function render(b,frame,mode,steps=28,R=N){let arr=Array.from({length:5},()=>new Float64Array(R*R*3)),m=medium(frame,mode),dy=4.8/steps;let checks=0,maxA=0,maxB=0;let directions=[[.29+.15*frame,.22,1],[.29+.15*frame+.00465,.22,1],[.29+.15*frame-.00465,.22,1],[.29+.15*frame,.22+.00465,1],[.29+.15*frame,.22-.00465,1]];
for(let zI=0;zI<R;zI++)for(let xI=0;xI<R;xI++){let x=(xI+.5-R/2)*6/R,z=(zI+.5)*5/R;for(let yI=0;yI<steps;yI++){let y=-2.4+(yI+.5)*dy,p=[x,y,z],cr=depth(m[0],[x,-2.4,z],p),cm=depth(m[1],[x,-2.4,z],p),r=rho(m[0],p),mm=rho(m[1],p);
for(let d of directions){let xx=x-z*d[0],yy=y-z*d[1],pane=hit(xx,yy);if(pane<0)continue;let a=cr+depth(m[0],[xx,yy,0],p),v=cm+depth(m[1],[xx,yy,0],p);maxA=Math.max(maxA,a);maxB=Math.max(maxB,v);let [pr,pm]=phase(d),facR=r*pr*dy/5,facM=.90*mm*pm*dy/5,F=b.fits[pane];let xyzEffective=Array.from({length:6},(_,i)=>F.a[i]*Math.exp(-a*F.b[i]-v*F.d[i]));
// Conventional 3-component common extinction fit: use source color-scattering amplitudes,
// but common representative three positive tristimulus wavelengths (strong exact zero-depth amplitude).
let xyzBasic=Array.from({length:6},(_,i)=>{let w=[605,550,460][i%3];return F.a[i]*Math.exp(-a*(550/w)**4-v*(550/w)**.7)});
let q=[xyzBasic,xyzEffective,...b.tables.map(T=>sample(T,pane,a,v))];for(let k=0;k<5;k++)for(let j=0;j<3;j++)arr[k][(zI*R+xI)*3+j]+=q[k][j]*facR+q[k][j+3]*facM;checks++}}}
let rgb8=new Uint8Array(R*5*R*3);for(let y=0;y<R;y++)for(let k=0;k<5;k++)for(let x=0;x<R;x++){let i=3*(y*R+x),c=rgb(arr[k].slice(i,i+3));for(let j=0;j<3;j++)rgb8[3*(y*R*5+k*R+x)+j]=Math.round(255*srgb(c[j]*85))}
return {frame,mode,steps,R,checks,maxA,maxB,metrics:arr.map(a=>metrics(a,arr[4])),png:png(R*5,R,rgb8)}
}
function lookupAudit(b){let z=12345,rnd=()=>((z=(Math.imul(z,1664525)+1013904223)>>>0)/4294967296);let worst=0,rm=0,scale=0,cnt=0;for(let i=0;i<1600;i++){let c=i%5,A=MAX*rnd(),B=MAX*rnd(),a=sample(b.tables[2],c,A,B),v=integral(b.S,c,A,B);for(let j=0;j<6;j++){let d=a[j]-v[j];worst=Math.max(worst,Math.abs(d));rm+=d*d;scale+=v[j]*v[j];cnt++}}return {samples:1600,max:worst,rms:Math.sqrt(rm/cnt),relativeL2:Math.sqrt(rm/scale)}}
function png(w,h,rgb){let o=[137,80,78,71,13,10,26,10],u=n=>[(n>>>24)&255,(n>>>16)&255,(n>>>8)&255,n&255],app=a=>{for(let i=0;i<a.length;i++)o.push(a[i])};function crc(a){let c=0xffffffff;for(const v of a){c^=v;for(let j=0;j<8;j++)c=(c>>>1)^((c&1)?0xedb88320:0)}return (c^0xffffffff)>>>0}function ch(name,d){let n=[...name].map(x=>x.charCodeAt(0));app(u(d.length));app(n);app(d);app(u(crc(n.concat(d))))}ch("IHDR",[...u(w),...u(h),8,2,0,0,0]);let z=[120,1],raw=[];for(let j=0;j<h;j++){raw.push(0);for(let i=0;i<w*3;i++)raw.push(rgb[j*w*3+i])}let a=1,b=0;for(const v of raw){a=(a+v)%65521;b=(b+a)%65521}for(let i=0;i<raw.length;i+=65535){let n=Math.min(65535,raw.length-i),q=65535-n;z.push(i+n===raw.length?1:0,n&255,n>>8,q&255,q>>8);for(let j=i;j<i+n;j++)z.push(raw[j])}z.push(...u((b<<16)|a));ch("IDAT",z);ch("IEND",[]);const abc="ABCDEFGHIJKLMNOPQRSTUVWXYZabcdefghijklmnopqrstuvwxyz0123456789+/";let B="";for(let i=0;i<o.length;i+=3){let x=(o[i]<<16)|((o[i+1]||0)<<8)|(o[i+2]||0);B+=abc[(x>>>18)&63]+abc[(x>>>12)&63]+(i+1<o.length?abc[(x>>>6)&63]:"=")+(i+2<o.length?abc[x&63]:"=")}return B}


function auditExtra(){let S=spec(401),T=spec(801),B9=spec(9),B31=spec(31),seed=9301,rnd=()=>((seed=(Math.imul(seed,1664525)+1013904223)>>>0)/4294967296);let m=[0,0,0],ss=[0,0,0],energy=0,depthErr=0;
for(let k=0;k<1000;k++){let A=2.5*rnd(),B=4.2*rnd(),c=k%NC,v=integral(T,c,A,B);for(let [i,q]of [S,B9,B31].entries()){let t=integral(q,c,A,B);for(let j=0;j<6;j++){let d=t[j]-v[j];m[i]=Math.max(m[i],Math.abs(d));ss[i]+=d*d}}for(let x of v)energy+=x*x;
let a=[rnd()*5-2.5,rnd()*4-2,rnd()*5],b=[rnd()*5-2.5,rnd()*4-2,rnd()*5],me=medium(1,k%3)[k%2];let len=Math.hypot(...b.map((x,i)=>x-a[i])),n=256,t=0;for(let j=0;j<n;j++){let p=a.map((x,i)=>x+(b[i]-x)*(j+.5)/n);t+=rho(me,p)*len/n}depthErr=Math.max(depthErr,Math.abs(t-depth(me,a,b)))}
return {points:1000,spectralRelativeL2:ss.map(x=>Math.sqrt(x/energy)),spectralAbsMax:m,depthMidpoint256MaxDifference:depthErr}
}
if(typeof process!=="undefined")console.log(JSON.stringify(auditExtra(),null,2));
