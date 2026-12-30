const result=(()=>{

let seed=848101,rand=()=>{seed=(Math.imul(seed,1664525)+1013904223)>>>0;return seed/4294967296},rr=(a,b)=>a+(b-a)*rand(),max=Math.max,min=Math.min,abs=Math.abs;
const soft=x=>max(x,0)+Math.log1p(Math.exp(-abs(x))),curv=x=>{let e=Math.exp(-abs(x));return e/(1+e)**2};
function summary(q){let mu=q.reduce((s,x)=>s+x,0)/q.length,va=0,m3=0,low=Infinity,high=-Infinity;for(let x of q){let d=x-mu;va+=d*d;m3+=abs(d)**3;low=min(low,x);high=max(high,x)}va/=q.length;m3/=q.length;let lowCurv=curv(abs(low)>abs(high)?low:high),hiCurv=curv(low<=0&&high>=0?0:abs(low)<abs(high)?low:high);let lo=.5*lowCurv*va,hi=.5*hiCurv*va,approx=.5*curv(mu)*va,remainder=Math.sqrt(3)/108*m3;return{mu,va,m3,lo,hi,approx,remainder,low,high};}
function range(f){return{lo:Math.min(...f),hi:Math.max(...f)}}
const result={modes:[],all:{total:0,violation:0,looseAccept:0,intervalAccept:0,correctedAccept:0,noCovAccept:0,naiveErr:0,corrErr:0,corrHeldErr:0,naiveHeldErr:0,wrongWorse:0,maxErr:0,maxOver:0}};
for(let kind=0;kind<7;kind++){let s={kind,n:0,violation:0,looseAccept:0,intervalAccept:0,correctedAccept:0,noCovAccept:0,naiveErr:0,corrErr:0,corrHeldErr:0,naiveHeldErr:0,wrongWorse:0,maxErr:0,maxOver:0};for(let it=0;it<3000;it++){let tau=2**rr(-11,-4),offset=rr(-.025,.025),z0=rr(-10,10),h0=[],h=[],z=[];let hscale=2**rr(-11,-3),zscale=2**rr(-5,4),a=[],b=[],n=64;for(let i=0;i<n;i++){let x=(i%8+.5)/8-.5,y=((i>>3)+.5)/8-.5,p=Math.sin(2*Math.PI*x),v=Math.cos(2*Math.PI*y),c=((i+(i>>3))%2)?1:-1;let hz,zz;switch(kind){case 0:hz=hscale*(.4*x+.3*y);zz=zscale*(.5*x+.1*y);break;case 1:hz=hscale*c;zz=zscale*p;break;case 2:hz=hscale*(rand()-.5);zz=0;break;case 3:hz=hscale*(p+v)*.5;zz=zscale*(p+v)*.5;break;case 4:hz=hscale*x;zz=zscale*(x>0?1:-1);break;case 5:hz=hscale*(p+v)*.5;zz=zscale*(p-v)*.5;break;case 6:hz=0;zz=0;break;}
h0.push(rr(-.003,.003));h.push(offset+hz);z.push(z0+zz);a.push((offset+hz)/tau+z0+zz);b.push(z0+zz);}
let A=summary(a),B=summary(b),D=summary(h),meanBase=h0.reduce((s,x)=>s+x,0)/n;let exact=meanBase+tau*a.reduce((s,v,i)=>s+soft(v)-soft(b[i]),0)/n,naive=meanBase+tau*(soft(A.mu)-soft(B.mu)),err=exact-naive,lo=tau*(A.lo-B.hi),hi=tau*(A.hi-B.lo),loose=tau*max(A.va,B.va)/8,estimate=tau*(A.approx-B.approx),bound3=tau*(A.remainder+B.remainder),ilo=max(lo,estimate-bound3),ihi=min(hi,estimate+bound3),center=(ilo+ihi)/2,bound=(ihi-ilo)/2,errCorrect=abs(err-center),noCov=tau*max((Math.sqrt(B.va)+Math.sqrt(D.va)/tau)**2,B.va)/8;
let tol=.0001,actual=abs(err);
let violation=err<lo-1e-13||err>hi+1e-13||actual>loose+1e-13||actual>noCov+1e-13||errCorrect>bound+1e-13||ilo>ihi+1e-13||abs(err-estimate)>bound3+1e-13;
s.n++;s.violation+=violation;s.looseAccept+=loose<=tol;s.intervalAccept+=max(abs(lo),abs(hi))<=tol;s.correctedAccept+=bound<=tol;s.noCovAccept+=noCov<=tol;s.naiveErr+=actual;s.corrErr+=errCorrect;s.maxErr=max(s.maxErr,actual);s.maxOver=max(s.maxOver,errCorrect-bound,err-hi,lo-err,actual-loose,actual-noCov);s.wrongWorse+=errCorrect>actual+1e-13;if(bound<=tol){s.corrHeldErr+=errCorrect;s.naiveHeldErr+=actual;}
}
result.modes.push(s);for(let k of Object.keys(result.all)){if(k==="total")result.all[k]+=s.n;else if(k==="maxOver"||k==="maxErr")result.all[k]=max(result.all[k],s[k]);else result.all[k]+=s[k];}}
return result;

})();
console.log(JSON.stringify(result,null,2));
