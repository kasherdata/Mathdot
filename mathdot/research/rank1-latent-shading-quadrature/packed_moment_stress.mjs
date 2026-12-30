const output=(()=>{

let seed=591721,rnd=()=>{seed=(Math.imul(seed,1664525)+1013904223)>>>0;return seed/4294967296},rr=(a,b)=>a+(b-a)*rnd(),abs=Math.abs,max=Math.max,min=Math.min,PI=Math.PI,clamp=(v,a,b)=>max(a,min(b,v)),dot=(a,b)=>a.reduce((s,x,i)=>s+x*b[i],0),norm=a=>Math.hypot(...a),avg=a=>a.reduce((x,y)=>x+y,0)/a.length,variance=a=>{let m=avg(a);return avg(a.map(x=>(x-m)**2))};
function shade(m,L,V,derivative=false){let [al,r,sx,sy]=m,len=Math.hypot(sx,sy,1),N=[sx/len,sy/len,1/len],S=L.map((x,i)=>x+V[i]),ls=norm(S),H=S.map(x=>x/ls),nl=dot(N,L),nv=dot(N,V),nh=dot(N,H),lh=clamp(dot(L,H),0,1),F=.04+.96*(1-lh)**5;if(nl<=0||nv<=0||nh<=0)return {f:max(0,nl)*al/PI,grad:[max(0,nl)/PI,0,0,0],ok:false,nl,nv,nh};
let alpha=r*r,denD=1-nh*nh+alpha*alpha*nh*nh,D=(alpha/denD)**2/PI,denV=2*nl*nv*(1-alpha)+(nl+nv)*alpha,Vg=.5/denV,di=al*nl/PI,spec=nl*D*Vg*F,total=di+spec,da=nl/PI,dr=spec*(4/r-8*r*r*r*nh*nh/denD-2*r*(nl+nv-2*nl*nv)/denV);
let g=[da,dr];for(let j=0;j<2;j++){let dn=N.map((v,i)=>((j===i?1:0)-v*N[j])/len),dl=dot(dn,L),dv=dot(dn,V),dh=dot(dn,H),dV=(2*(1-alpha)*nv+alpha)*dl+(2*(1-alpha)*nl+alpha)*dv;g.push(al*dl/PI+spec*(dl/nl+4*(1-alpha*alpha)*nh*dh/denD-dV/denV));}
return{f:total,grad:g,ok:true,nl,nv,nh};}
function solve(A,b){let M=A.map((r,i)=>r.concat(b[i])),n=b.length;for(let i=0;i<n;i++){let p=i;for(let j=i+1;j<n;j++)if(abs(M[j][i])>abs(M[p][i]))p=j;[M[i],M[p]]=[M[p],M[i]];if(abs(M[i][i])<1e-16)return null;let d=M[i][i];for(let k=i;k<=n;k++)M[i][k]/=d;for(let j=0;j<n;j++)if(i!==j){let d=M[j][i];for(let k=i;k<=n;k++)M[j][k]-=d*M[i][k]}}return M.map(r=>r[n]);}
function half(x){if(x===0)return x;let sg=Math.sign(x),v=abs(x),e=Math.floor(Math.log2(v)),step=e<-14?2**-24:2**(e-10),q=v/step,lo=Math.floor(q),frac=q-lo,iv=frac>.5?lo+1:frac<.5?lo:lo%2?lo+1:lo;return sg*iv*step;}

const stats=Array.from({length:4},()=>({n:0,nonpositive:0,support:0,valid:0,maxMixError:0}));
for(let k=0;k<10000;k++){let lo=Math.floor(rnd()*15)/15,hi=lo+1/15;if(rnd()<.35)hi=lo+(1+Math.floor(rnd()*Math.max(1,Math.round((1-lo)*15))))/15;hi=Math.min(1,hi);if(lo===hi)continue;let p=2**rr(-18,-1);if(rnd()<.5)p=1-p;let mu=lo*(1-p)+hi*p,v=(1-p)*(lo-mu)**2+p*(hi-mu)**2,m3=(1-p)*(lo-mu)**3+p*(hi-mu)**3;for(let mode=0;mode<4;mode++){let t=stats[mode];t.n++;let Q,V,T;
if(mode===3){Q=half(mu);V=half(v);T=half(m3);}
else{let c=mode===0?0:mode===1?.5:(p<.5?lo:hi),x=lo-c,y=hi-c,a=half((1-p)*x+p*y),b=half((1-p)*x*x+p*y*y),d=half((1-p)*x*x*x+p*y*y*y);Q=a+c;V=b-a*a;T=d-3*a*b+2*a*a*a;}
if(V<=0){t.nonpositive++;continue;}let R=T/V,S=Math.sqrt(R*R+4*V),x=(R-S)/2,y=(R+S)/2,p0=y/(y-x);if(Q+x<lo-1e-8||Q+y>hi+1e-8){t.support++;continue;}t.valid++;t.maxMixError=max(t.maxMixError,abs((1-p)-p0));}
}return stats;

})();
console.log(JSON.stringify(output,null,2));
