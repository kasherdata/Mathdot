const output=(()=>{

let seed=591721,rnd=()=>{seed=(Math.imul(seed,1664525)+1013904223)>>>0;return seed/4294967296},rr=(a,b)=>a+(b-a)*rnd(),abs=Math.abs,max=Math.max,min=Math.min,PI=Math.PI,clamp=(v,a,b)=>max(a,min(b,v)),dot=(a,b)=>a.reduce((s,x,i)=>s+x*b[i],0),norm=a=>Math.hypot(...a),avg=a=>a.reduce((x,y)=>x+y,0)/a.length,variance=a=>{let m=avg(a);return avg(a.map(x=>(x-m)**2))};
function shade(m,L,V,derivative=false){let [al,r,sx,sy]=m,len=Math.hypot(sx,sy,1),N=[sx/len,sy/len,1/len],S=L.map((x,i)=>x+V[i]),ls=norm(S),H=S.map(x=>x/ls),nl=dot(N,L),nv=dot(N,V),nh=dot(N,H),lh=clamp(dot(L,H),0,1),F=.04+.96*(1-lh)**5;if(nl<=0||nv<=0||nh<=0)return {f:max(0,nl)*al/PI,grad:[max(0,nl)/PI,0,0,0],ok:false,nl,nv,nh};
let alpha=r*r,denD=1-nh*nh+alpha*alpha*nh*nh,D=(alpha/denD)**2/PI,denV=2*nl*nv*(1-alpha)+(nl+nv)*alpha,Vg=.5/denV,di=al*nl/PI,spec=nl*D*Vg*F,total=di+spec,da=nl/PI,dr=spec*(4/r-8*r*r*r*nh*nh/denD-2*r*(nl+nv-2*nl*nv)/denV);
let g=[da,dr];for(let j=0;j<2;j++){let dn=N.map((v,i)=>((j===i?1:0)-v*N[j])/len),dl=dot(dn,L),dv=dot(dn,V),dh=dot(dn,H),dV=(2*(1-alpha)*nv+alpha)*dl+(2*(1-alpha)*nl+alpha)*dv;g.push(al*dl/PI+spec*(dl/nl+4*(1-alpha*alpha)*nh*dh/denD-dV/denV));}
return{f:total,grad:g,ok:true,nl,nv,nh};}
function solve(A,b){let M=A.map((r,i)=>r.concat(b[i])),n=b.length;for(let i=0;i<n;i++){let p=i;for(let j=i+1;j<n;j++)if(abs(M[j][i])>abs(M[p][i]))p=j;[M[i],M[p]]=[M[p],M[i]];if(abs(M[i][i])<1e-16)return null;let d=M[i][i];for(let k=i;k<=n;k++)M[i][k]/=d;for(let j=0;j<n;j++)if(i!==j){let d=M[j][i];for(let k=i;k<=n;k++)M[j][k]-=d*M[i][k]}}return M.map(r=>r[n]);}

const W=160,H=72,frames=16,N=256,FN=5;
const mats=[
{name:"stone",B:[.28,.56,-.05,-.02],A:[.35,.08,.07,.07],type:0},
{name:"lacquer",B:[.21,.16,-.04,.06],A:[.24,.14,.08,-.09],type:1},
{name:"binary-polish",B:[.4,.065,.012,-.01],A:[.24,.65,.025,.01],type:2},
{name:"rare-gloss",B:[.47,.035,-.02,.016],A:[.12,.565,.06,.015],type:3},
{name:"strong-normal",B:[.35,.18,-.48,-.22],A:[.3,.52,.95,.78],type:4}
];
let fields=mats.map((m,i)=>Array.from({length:N*N},(_,k)=>{let x=k%N,y=Math.floor(k/N),u=x/N,v=y/N;let p=.5+.24*Math.sin(x*.8+y*.11)+.15*Math.sin(y*2.1+x*.3)+.08*Math.sin((x+y)*1.9);let t=i===2?(((x>>1)+(y>>1))%2):i===3?((x%11===0&&y%3===0)?0:1):i===4?.5+.45*Math.sin(x*1.21+y*.88):p;return Math.round(clamp(t,0,1)*15);}));
function hash(x,y,t,stream){let v=(Math.imul(x+1,374761393)+Math.imul(y+1,668265263)+Math.imul(t+1,1446648777)+Math.imul(stream+1,1013904223))>>>0;v=Math.imul(v^(v>>>13),1274126177)>>>0;return ((v^(v>>>16))>>>0)/4294967296;}
function footprint(field,x,y,w){let bins=Array(16).fill(0);let x0=x-w/2,x1=x+w/2,y0=y-w/2,y1=y+w/2;for(let ix=Math.floor(x0);ix<Math.ceil(x1);ix++){let dx=max(0,min(x1,ix+1)-max(x0,ix));for(let iy=Math.floor(y0);iy<Math.ceil(y1);iy++){let dy=max(0,min(y1,iy+1)-max(y0,iy));let px=(ix%N+N)%N,py=(iy%N+N)%N;bins[field[py*N+px]]+=dx*dy/(w*w);}}return bins;}
function sample(bin,u){let a=0;for(let i=0;i<16;i++){a+=bin[i];if(u<a)return i/15;}return 1;}
function srgb(x){x=clamp(x,0,1);return x<=.0031308?12.92*x:1.055*x**(1/2.4)-.055;}
const methods=["mean","mc1","mc2","quadraticCV","guardedCV","gauss2"];
let stats=mats.map(m=>({name:m.name,n:0,partials:0,err:Object.fromEntries(methods.map(n=>[n,{l2:0,display:0,temporal:0,neg:0}])),meanAbs:0})),prev=Array.from({length:W*H},()=>null),framesOut=[];
for(let t=0;t<frames;t++){let angle=.48+.012*t,L=[Math.sin(angle),0,Math.cos(angle)],V=[-Math.sin(angle-.02),0,Math.cos(angle-.02)],fs=mats.map(m=>{let M=z=>m.B.map((x,i)=>x+m.A[i]*z);return z=>shade(M(z),L,V).f;}),table=fs.map(f=>Array.from({length:16},(_,i)=>f(i/15)));let picture={truth:[],mean:[],mc1:[],guardedCV:[],gauss2:[]};
for(let py=0;py<H;py++)for(let px=0;px<W;px++){let id=Math.min(FN-1,Math.floor(px*FN/W)),x=px*3.7+t*.23,y=py*3.7+t*.19,w=4+5*py/(H-1),p=footprint(fields[id],x,y,w),m1=p.reduce((s,v,i)=>s+v*i/15,0),m2=p.reduce((s,v,i)=>s+v*(i/15-m1)**2,0),m3=p.reduce((s,v,i)=>s+v*(i/15-m1)**3,0),lo=p.findIndex(v=>v>1e-10)/15,hi=p.findLastIndex(v=>v>1e-10)/15,f=fs[id],truth=dot(p,table[id]),z=sample(p,hash(px,py,t,1)),z2=sample(p,hash(px,py,t,2)),f0=f(m1),mc1=table[id][Math.round(z*15)],mc2=.5*(mc1+table[id][Math.round(z2*15)]),quad=mc1,G=f0;let twoExact=p.filter(v=>v>1e-10).length<=2;
if(m2>1e-16&&hi-lo>1e-6){let a=lo-m1,b=hi-m1,d=(f(hi)-f0)/b,e=(f(lo)-f0)/a,c=(d-e)/(b-a),l=e-c*a;quad=mc1-l*(z-m1)-c*((z-m1)**2-m2);let R=m3/m2,U=(R-Math.sqrt(R*R+4*m2))/2,V=(R+Math.sqrt(R*R+4*m2))/2,p0=V/(V-U);G=p0*f(m1+U)+(1-p0)*f(m1+V);}
let safe=id===0||(id===1&&mats[id].B[1]+mats[id].A[1]*lo>=.2&&hi-lo<=.3),guarded=twoExact?G:safe?quad:mc1,v={mean:f0,mc1,mc2,quadraticCV:quad,guardedCV:guarded,gauss2:G},idx=py*W+px,P=prev[idx],S=stats[id];S.n++;S.partials+=twoExact;for(let name of methods){let q=v[name],e=q-truth,sd=srgb(q/.7)-srgb(truth/.7);S.err[name].l2+=e*e;S.err[name].display+=sd*sd;S.err[name].neg+=q<0;if(P){let dt=(q-P.v[name])-(truth-P.truth);S.err[name].temporal+=dt*dt;}}prev[idx]={truth,v};if(t===6){for(let name of Object.keys(picture))picture[name].push(Math.round(255*srgb((name==="truth"?truth:v[name])/.7)));}}
if(t===6)framesOut.push(picture);
}
return {W,H,frames,stats,framesOut};

})();
console.log(JSON.stringify(output,null,2));
