const run=function(){
let seed=0x193b2b7d;function r(){seed^=seed<<13;seed^=seed>>>17;seed^=seed<<5;return (seed>>>0)/4294967296}
const EPS=1/8192,MU=.25,RES=1e-11,Q=400;
const wrap=(x,N)=>((x%N)+N)%N;
function texture(N,f){let h=new Float64Array(N*N);for(let y=0;y<N;y++)for(let x=0;x<N;x++){let p=x/N,q=y/N,z;if(f==='flat')z=.45;else if(f==='smooth')z=.5+.23*Math.sin(2*Math.PI*3*p)*Math.cos(2*Math.PI*2*q);else if(f==='groove')z=(x%8<=1||y%12<=1)?.9:.12;else z=r();h[y*N+x]=z}return h}
function texel(h,N,x,y){return h[wrap(y,N)*N+wrap(x,N)]}
function sample(h,N,x,y,quant){let i=Math.floor(x),j=Math.floor(y),u=x-i,v=y-j,z=(1-v)*((1-u)*texel(h,N,i,j)+u*texel(h,N,i+1,j))+v*((1-u)*texel(h,N,i,j+1)+u*texel(h,N,i+1,j+1));return quant?Math.round(z*4096)/4096:z}
function knots(x,y,dx,dy,strict=false){let a=[0,1];for(let [p,d] of [[x,dx],[y,dy]]){if(d===0)continue;let lo=Math.min(p,p+d),hi=Math.max(p,p+d);for(let k=Math.ceil(lo);k<hi;k++){let t=(k-p)/d;if(t>0&&t<1)a.push(t)}}a.sort((a,b)=>a-b);if(strict){for(let i=1;i<a.length;i++)if(a[i]>a[i-1]&&a[i]-a[i-1]<1e-10)return null}return a.filter((v,i)=>i===0||v-a[i-1]>1e-13)}
function reference(h,N,x,y,dx,dy){let times=knots(x,y,dx,dy);for(let i=1;i<times.length;i++){let t0=times[i-1],t1=times[i],dt=t1-t0,mid=(t0+t1)/2,ix=Math.floor(x+dx*mid),iy=Math.floor(y+dy*mid),u=x+dx*t0-ix,v=y+dy*t0-iy,U=dx*dt,V=dy*dt,H0=texel(h,N,ix,iy),Hx=texel(h,N,ix+1,iy)-H0,Hy=texel(h,N,ix,iy+1)-H0,Hxy=texel(h,N,ix+1,iy+1)-H0-Hx-Hy,A=Hxy*U*V,B=Hx*U+Hy*V+Hxy*(u*V+v*U)-dt,C=H0+Hx*u+Hy*v+Hxy*u*v-t0;let f=z=>(A*z+B)*z+C;
if(C<=1e-13)return t0;
let midcrit=A!==0?-B/(2*A):-1,ends=midcrit>0&&midcrit<1?[midcrit,1]:[1],last=0;for(let e of ends){if(f(e)<=0){let a=last,b=e;for(let j=0;j<55;j++){let m=(a+b)/2;if(f(m)<=0)b=m;else a=m}return t0+dt*b}last=e}}
return 1}
function pom(h,N,x,y,dx,dy,cz,quant,min,max){let layers=max+(min-max)*Math.abs(cz),step=1/layers,t=0,z=sample(h,N,x,y,quant),reads=1;while(t<z&&reads<100){t+=step;z=sample(h,N,x+dx*t,y+dy*t,quant);reads++}let prev=sample(h,N,x+dx*(t-step),y+dy*(t-step),quant);reads++;let a=z-t,b=prev-t+step,w=a/(a-b);return {t:t-step*w,reads}}
function candidate(h,N,x,y,dx,dy,quant,maxcells){
let upper=1+Math.abs(Math.floor(x+dx)-Math.floor(x))+Math.abs(Math.floor(y+dy)-Math.floor(y)),reads=0;if(upper>maxcells)return {ok:false,reads,reason:'cells'};let ts=knots(x,y,dx,dy,true);if(ts===null)return {ok:false,reads,reason:"crossings"};if(ts.length-1>maxcells)return {ok:false,reads,reason:'cells'};
let eps=quant?EPS:0,delta=1.25*eps+1e-12,f0=sample(h,N,x,y,quant);reads++;if(f0<=delta)return {ok:false,reads,reason:'boundary'};
for(let i=1;i<ts.length;i++){let t0=ts[i-1],t1=ts[i],dt=t1-t0,mid=(t0+t1)/2;let fm=sample(h,N,x+dx*mid,y+dy*mid,quant)-mid,f1=sample(h,N,x+dx*t1,y+dy*t1,quant)-t1;reads+=2;let A=2*(f1+f0-2*fm),B=f1-f0-A,C=f0,poly=z=>(A*z+B)*z+C,min=Math.min(C,f1);if(A>0){let z=-B/(2*A);if(z>0&&z<1)min=Math.min(min,poly(z))}
if(min>delta){f0=f1;continue}if(min>=-delta)return {ok:false,reads,reason:'ambiguous'};
function first(target){let cc=C-target,D=B*B-4*A*cc;if(!(D>=0&&cc>0))return NaN;let z=B<0?2*cc/(-B+Math.sqrt(D)):((-B-Math.sqrt(D))/(2*A));return z}
let lo=first(delta),hi=first(-delta);if(!Number.isFinite(lo)||!Number.isFinite(hi)||lo<0||hi>1||lo>hi||Math.abs(poly(lo)-delta)>RES||Math.abs(poly(hi)+delta)>RES)return {ok:false,reads,reason:'root'};
let bound=dt*(hi-lo)/2;if(bound>.0005)return {ok:false,reads,reason:'width'};
return {ok:true,reads,t:t0+dt*(lo+hi)/2,bound:bound+1e-10}}
return {ok:false,reads,reason:'none'}}
let N=8,h=new Float64Array(N*N);h.fill(.9);h[0]=.132;h[1]=.067;h[N]=.067;h[N+1]=.752;let x=0,y=0,dx=1.9999,dy=1.9999,cz=.995;let truth=reference(h,N,x,y,dx,dy);return {truth,legacy:pom(h,N,x,y,dx,dy,cz,false,8,32),strong:pom(h,N,x,y,dx,dy,cz,false,16,64),exact:candidate(h,N,x,y,dx,dy,false,4),quantized:candidate(h,N,x,y,dx,dy,true,4),knots:knots(x,y,dx,dy)}
};
console.log(JSON.stringify(run(),null,2));
