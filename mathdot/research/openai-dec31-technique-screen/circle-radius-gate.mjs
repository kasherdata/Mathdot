const K=[4,8,16,32,64],rad=[16,32,64],ds=[.01,.025,.05,.1];let out=[];
function m(t,n,phi){let s=0;for(let j=0;j<n;j++)s+=Math.cos(t*Math.cos(2*Math.PI*j/n-phi));return s/n}
for(let r of rad)for(let d of ds){let bound=4/Math.PI*Math.acos(1/(1+d));for(let n of K){let max=0,loc=null;for(let j=0;j<=360;j++){let t=j*Math.PI*r/360;for(let p=0;p<17;p++){let phi=p*Math.PI/4/16;let a=Math.abs(m(t,n,phi)-m(t*(1+d),n,phi));if(a>max){max=a;loc={t,phi};}}}out.push({r,d,n,bound,max,violates:max>bound+1e-12,loc})}}
const fails=out.filter(z=>z.violates);
console.log(JSON.stringify({cases:out.length,failures:fails.length,example:fails.sort((a,b)=>b.max/b.bound-a.max/a.bound).slice(0,5),sixteenOrMore:fails.filter(z=>z.n>=16).slice(0,4),selected:out.filter(z=>z.r===64&&z.d===.025)},null,2));
