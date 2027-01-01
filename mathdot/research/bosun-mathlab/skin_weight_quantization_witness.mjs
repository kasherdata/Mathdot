// Independent synthetic QA fixture. No engine or asset dependencies.
// Khronos glTF 2.0, Skinned Mesh Attributes: https://registry.khronos.org/glTF/specs/2.0/glTF-2.0.html#skinned-mesh-attributes
function run(seed=0x7d30b4c1){
let state=seed>>>0;function R(n){state^=state<<13;state^=state>>>17;state^=state<<5;return (state>>>0)%n}
const sum=a=>a.reduce((s,x)=>s+x,0),norm=a=>Math.hypot(...a);
function validate(c,ids,D){if(!Number.isSafeInteger(D)||D<=0||c.length!==ids.length||!c.length||new Set(ids).size!==ids.length||!ids.every(Number.isSafeInteger)||c.some(x=>!Number.isSafeInteger(x)||x<0)||!Number.isSafeInteger(sum(c))||sum(c)===0||!Number.isSafeInteger(D*sum(c)))throw Error("invalid");}
function quant(c,ids,D,indexTie=false){
 validate(c,ids,D);const S=sum(c),q=c.map(x=>Math.floor(D*x/S)),remainders=c.map(x=>(D*x)%S),order=c.map((_,i)=>i).sort((a,b)=>remainders[b]-remainders[a]||(indexTie?a-b:ids[a]-ids[b]));let left=D-sum(q);
 if(left<0||left>order.length)throw Error("conservation");for(let j=0;j<left;j++)q[order[j]]++;return q;
}
function nearest(c,D){const S=sum(c);return c.map(x=>Math.floor(D*x/S+.5))}
function repair(c,ids,D){const q=nearest(c,D);let best=c.map((_,i)=>i).sort((a,b)=>c[b]-c[a]||ids[a]-ids[b])[0];q[best]+=D-sum(q);return q}
function obj(c,q,D){const S=sum(c);return sum(q.map((n,i)=>(n*S-D*c[i])**2))}
function brute(c,D){let best=Infinity,answers=0,visited=0,q=c.map(()=>0);function walk(i,left){
 if(i===q.length-1){if(c[i]===0&&left!==0)return;q[i]=left;let v=obj(c,q,D);visited++;if(v<best){best=v;answers=1}else if(v===best)answers++;return}
 for(let j=0;j<=(c[i]===0?0:left);j++){q[i]=j;walk(i+1,left-j)}
 }walk(0,D);return {best,answers,visited}}
function fixture(n,k){let c=Array.from({length:n},()=>1+R(10000));switch(k%5){case 0:break;case 1:c=Array(n).fill(1);break;case 2:c[0]=1000000;for(let j=1;j<n;j++)c[j]=R(10);break;case 3:c=c.map((v,i)=>i%2===0?0:v);break;case 4:c=c.map((v,i)=>i===0?1000000:i===1?1:R(100000));break}return c}
function perm(n){let p=Array.from({length:n},(_,i)=>i);for(let i=n-1;i>0;i--){let j=R(i+1);[p[i],p[j]]=[p[j],p[i]]}return p}
function transformed(n){let v=[(R(2001)-1000)/1000,(R(2001)-1000)/1000,(R(2001)-1000)/1000];return Array.from({length:n},(_,i)=>{let t=R(6284)*.001,c=Math.cos(t),s=Math.sin(t),a=v.slice(),j=i%3,k=(j+1)%3,l=(j+2)%3;a[k]=c*v[k]-s*v[l];a[l]=s*v[k]+c*v[l];return a.map(x=>x+(R(2001)-1000)/1000)})}
function positionError(w,c,points,common=0){const S=sum(c),delta=w.map((x,i)=>x-c[i]/S);return norm([0,1,2].map(k=>sum(delta.map((d,i)=>d*(points[i][k]+common)))))}
let result={seed,brute:{cases:0,visited:0,nonoptimal:0,ties:0},invalidReject:0,stats:{},counterexample:null};
for(let i=0;i<240;i++){let n=i%2?8:4,D=i%3?5:7,c=fixture(n,i).map(x=>Math.min(100,Math.floor(x/100)));if(!sum(c))c[0]=1;let ids=perm(n),q=quant(c,ids,D),b=brute(c,D);result.brute.cases++;result.brute.visited+=b.visited;result.brute.nonoptimal+=obj(c,q,D)!==b.best?1:0;result.brute.ties+=b.answers>1?1:0;}
for(let [c,id,D] of [[[0,0],[0,1],255],[[1,-1],[0,1],255],[[1,2],[1,1],255],[[1,NaN],[1,2],255],[[1,2],[0,1],0],[[1.2,1],[0,1],255]])try{quant(c,id,D)}catch(e){result.invalidReject++}
for(let D of [255,65535]){let g={cases:0,rawSumInvalid:0,repairInvalid:0,lrInvalid:0,zeroActivated:0,tinyDropped:0,positive:0,permMismatch:0,indexTieMismatch:0,diameterBoundViolations:0,maxBoundRatio:0,rawRepairedL2Better:0,lrPositionWorseThanRepair:0,lrPositionWorseThanRenorm:0,methods:Object.fromEntries(["raw","renorm","repair","lr"].map(k=>[k,{maxL1:0,maxPosition:0,sumPos2:0,maxCommon:0,sumCommon2:0}]))};
 for(let k=0;k<2400;k++){let n=k%2?8:4,c=fixture(n,k),ids=perm(n),q=quant(c,ids,D),r=nearest(c,D),b=repair(c,ids,D),p=perm(n),qq=quant(p.map(i=>c[i]),p.map(i=>ids[i]),D),ii=quant(c,ids,D,true),ip=quant(p.map(i=>c[i]),p.map(i=>ids[i]),D,true);g.cases++;
 g.rawSumInvalid+=sum(r)!==D;g.repairInvalid+=sum(b)!==D||b.some(x=>x<0||x>D);g.lrInvalid+=sum(q)!==D||q.some(x=>x<0||x>D);g.zeroActivated+=q.filter((x,i)=>x>0&&c[i]===0).length;g.positive+=c.filter(x=>x>0).length;g.tinyDropped+=q.filter((x,i)=>x===0&&c[i]>0).length;g.permMismatch+=p.some((i,j)=>qq[j]!==q[i]);g.indexTieMismatch+=p.some((i,j)=>ip[j]!==ii[i]);g.rawRepairedL2Better+=obj(c,b,D)<obj(c,q,D);
 const pts=transformed(n),rw=r.map(x=>x/D),ww=r.map(x=>x/sum(r)),bw=b.map(x=>x/D),qw=q.map(x=>x/D),ws={raw:rw,renorm:ww,repair:bw,lr:qw},S=sum(c);let errors={};
 for(let [key,w] of Object.entries(ws)){let m=g.methods[key],e=positionError(w,c,pts),e2=positionError(w,c,pts,10000);errors[key]=e;m.maxL1=Math.max(m.maxL1,sum(w.map((x,i)=>Math.abs(x-c[i]/S))));m.maxPosition=Math.max(m.maxPosition,e);m.sumPos2+=e*e;m.maxCommon=Math.max(m.maxCommon,e2);m.sumCommon2+=e2*e2;}
 let diam=0;for(let i=0;i<n;i++)for(let j=i+1;j<n;j++)diam=Math.max(diam,norm(pts[i].map((x,k)=>x-pts[j][k])));let bound=.5*diam*sum(qw.map((x,i)=>Math.abs(x-c[i]/S)));g.diameterBoundViolations+=errors.lr>bound+1e-12;if(bound>0)g.maxBoundRatio=Math.max(g.maxBoundRatio,errors.lr/bound);g.lrPositionWorseThanRepair+=errors.lr>errors.repair+1e-12;g.lrPositionWorseThanRenorm+=errors.lr>errors.renorm+1e-12;if(!result.counterexample&&errors.lr>errors.repair*1.5&&errors.lr>1e-5){result.counterexample={D,c,ids,q,b,pts,errors,lrObjective:obj(c,q,D),repairObjective:obj(c,b,D)}}
 }
 for(let m of Object.values(g.methods)){m.rmsPosition=Math.sqrt(m.sumPos2/g.cases);m.rmsCommon=Math.sqrt(m.sumCommon2/g.cases);delete m.sumPos2;delete m.sumCommon2}result.stats[D]=g
}
return result
}
console.log(JSON.stringify([run(),run(0x19a0e5cb)],null,2));
