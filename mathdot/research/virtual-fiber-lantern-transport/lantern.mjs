"use strict";
// Independently authored virtual translucent panel: deterministic ray projected source,
// finite forward redistribution and absorption. NOT calibrated paper or full RTE.
// Nondimensional exaggerated lateral spread; no engine/GPU.
const N=160,R=128,L=6,P=.40,clamp=(x,a=0,b=1)=>Math.min(b,Math.max(a,x)),sum=a=>a.reduce((s,x)=>s+x,0),idx=(x,y)=>(y*N+x);
function seg(x,y,ax,ay,bx,by){let u=bx-ax,v=by-ay,q=clamp(((x-ax)*u+(y-ay)*v)/(u*u+v*v));return Math.hypot(x-ax-q*u,y-ay-q*v)}
function blocked(x,y){let a=0;for(let k=0;k<6;k++){let y0=-.75+k*.25,s=k%2?1:-1;let xx=.04*Math.sin(k*2.2);
a=Math.max(a,Number(seg(x,y,xx,y0,xx+.37*s,y0+.25)<.017));
let X=x-xx-.31*s,Y=y-y0-.22;let a1=(X*s*.85+Y*.53),b1=(-X*.53*s+Y*.85);a=Math.max(a,Number((a1/.16)**2+(b1/.052)**2<1))}
return a||seg(x,y,.065,-1,.03,1)<.022||Math.abs(x+.68)<.025||Math.abs(y+.64)<.025}
function irradiance(frame){let a=new Float64Array(N*N);for(let y=0;y<N;y++)for(let x=0;x<N;x++){let u=(x+.5-N/2)/60,v=(y+.5-N/2)/60,e=0;for(let i=0;i<7;i++)for(let j=0;j<7;j++){let lx=frame*.29+(i-3)/3*.045,ly=.08+(j-3)/3*.045;let ox=u*.7+lx*.3,oy=v*.7+ly*.3;let d=1+(u-lx)**2+(v-ly)**2;e+=(blocked(ox,oy)?0:1)/d**1.5}a[idx(x,y)]=e/49}return a}
function opacity(x,y,l,hetero){let u=(x+.5-N/2)/60,v=(y+.5-N/2)/60;
let f=.51+.22*Math.sin(55*v+2*Math.sin(8*u)+l*.7)+.13*Math.cos(96*v-3*u+l*.8)+.08*Math.sin(37*u+22*v+l);
return .034+(hetero? .055*f+.24*Math.exp(-((u-.39+.02*l)**2)*160)*(.7+.3*Math.cos(8*v+l)):0)}
function gauss(s){if(s<=0)return [[0,1]];let n=Math.ceil(s*4),a=[];for(let k=-n;k<=n;k++)a.push([k,Math.exp(-k*k/(2*s*s))]);let z=sum(a.map(x=>x[1]));return a.map(([k,w])=>[k,w/z])}
function variance(g){return sum(g.map(([k,w])=>k*k*w))}
function blur(a,g,axis){let b=new Float64Array(a.length);for(let y=0;y<N;y++)for(let x=0;x<N;x++){let s=0;for(let[k,w]of g){let xx=axis===0?x+k:x,yy=axis===1?y+k:y;if(xx>=0&&xx<N&&yy>=0&&yy<N)s+=w*a[idx(xx,yy)]}b[idx(x,y)]=s}return b}
function conv(a,sx,sy){return blur(blur(a,gauss(sx),0),gauss(sy),1)}
function mul(a,b){return a.map((v,i)=>v*b[i])}function mix(a,b,p){return a.map((v,i)=>(1-p)*v+p*b[i])}
function mapLoss(l,c,het){let a=new Float64Array(N*N);for(let y=0;y<N;y++)for(let x=0;x<N;x++)a[idx(x,y)]=Math.exp(-opacity(x,y,l,het)*[.7,1.1,1.75][c]);return a}
function ref(src,c,het,rot){let out=src;let sx=rot?.65:2.4,sy=rot?2.4:.65;for(let l=0;l<L;l++){let loss=mapLoss(l,c,het);out=mul(out,loss.map(Math.sqrt));out=mix(out,conv(out,sx,sy),P);out=mul(out,loss.map(Math.sqrt))}return out}
function finalLoss(c,h){let z=new Float64Array(N*N).fill(1);for(let l=0;l<L;l++)z=mul(z,mapLoss(l,c,h));return z}
function group(src,c,h,rot){let sx=rot?.65:2.4,sy=rot?2.4:.65;let vx=variance(gauss(sx)),vy=variance(gauss(sy)),v=L*P,q=(1-P)**L;let loss=finalLoss(c,h),half=loss.map(Math.sqrt),a=mul(src,half);
let local=mul(src,loss),iso=mul(conv(a,Math.sqrt(v*(vx+vy)/2),Math.sqrt(v*(vx+vy)/2)),half),anis=mul(conv(a,Math.sqrt(v*vx),Math.sqrt(v*vy)),half),two=mul(mix(a,conv(a,Math.sqrt(v*vx/(1-q)),Math.sqrt(v*vy/(1-q))),1-q),half);
let multi=new Float64Array(N*N),coef=q;for(let k=0;k<=L;k++){let g=k?conv(a,Math.sqrt(k*vx),Math.sqrt(k*vy)):a;for(let i=0;i<multi.length;i++)multi[i]+=coef*g[i];coef=coef*(L-k)/(k+1)*P/(1-P)}
return [local,iso,anis,two,mul(multi,half),ref(src,c,h,rot)]}
function metrics(v,r){let k=0,s=0,m=0;for(let c=0;c<3;c++)for(let y=16;y<144;y++)for(let x=16;x<144;x++){let d=v[c][idx(x,y)]-r[c][idx(x,y)];s+=d*d;k++;m=Math.max(m,Math.abs(d))}return {rms:Math.sqrt(s/k),max:m,points:k}}
function render(frame,h,rot){let src=irradiance(frame),v=[0,1,2].map(c=>group(src,c,h,rot));let modes=[0,1,2,3,4,5].map(m=>[0,1,2].map(c=>v[c][m]));let rgb=new Uint8Array(R*6*R*3);for(let y=0;y<R;y++)for(let m=0;m<6;m++)for(let x=0;x<R;x++)for(let c=0;c<3;c++){let i=idx(x+16,y+16),b=modes[m][c][i],a=.013+[.029,.019,.006][c]*Math.sin((y+2*Math.sin(x*.045))*1.9)**2;let z=Math.pow(clamp(b*[1.8,1.4,.86][c]+a),1/2.2);rgb[(y*R*6+m*R+x)*3+c]=Math.round(z*255)}return {frame,hetero:h,rot,metrics:modes.map(v=>metrics(v,modes[5])),png:png(R*6,R,rgb)}}
function png(w,h,rgb){let o=[137,80,78,71,13,10,26,10],u=n=>[(n>>>24)&255,(n>>>16)&255,(n>>>8)&255,n&255],app=a=>{for(let i=0;i<a.length;i++)o.push(a[i])};function crc(a){let c=0xffffffff;for(const v of a){c^=v;for(let j=0;j<8;j++)c=(c>>>1)^((c&1)?0xedb88320:0)}return (c^0xffffffff)>>>0}function ch(name,d){let n=[...name].map(x=>x.charCodeAt(0));app(u(d.length));app(n);app(d);app(u(crc(n.concat(d))))}ch("IHDR",[...u(w),...u(h),8,2,0,0,0]);let z=[120,1],raw=[];for(let j=0;j<h;j++){raw.push(0);for(let i=0;i<w*3;i++)raw.push(rgb[j*w*3+i])}let a=1,b=0;for(const v of raw){a=(a+v)%65521;b=(b+a)%65521}for(let i=0;i<raw.length;i+=65535){let n=Math.min(65535,raw.length-i),q=65535-n;z.push(i+n===raw.length?1:0,n&255,n>>8,q&255,q>>8);for(let j=i;j<i+n;j++)z.push(raw[j])}z.push(...u((b<<16)|a));ch("IDAT",z);ch("IEND",[]);const abc="ABCDEFGHIJKLMNOPQRSTUVWXYZabcdefghijklmnopqrstuvwxyz0123456789+/";let B="";for(let i=0;i<o.length;i+=3){let x=(o[i]<<16)|((o[i+1]||0)<<8)|(o[i+2]||0);B+=abc[(x>>>18)&63]+abc[(x>>>12)&63]+(i+1<o.length?abc[(x>>>6)&63]:"=")+(i+2<o.length?abc[x&63]:"=")}return B}

if(typeof process!=="undefined") {const fs=await import("node:fs");let vals=[];for(let [fr,h,rot]of [[-1,false,false],[1,true,false],[1,true,true],[-1,true,true]]){let v=render(fr,h,rot);fs.writeFileSync("panel-"+vals.length+".png",Buffer.from(v.png,"base64"));delete v.png;vals.push(v)}fs.writeFileSync("results.json",JSON.stringify(vals,null,2))}
