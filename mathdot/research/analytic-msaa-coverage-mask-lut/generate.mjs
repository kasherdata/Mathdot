// Offline exact rational coverage table generator. Node.js.
function enumerateAll(cross){
// Exact ideal straight-edge coverage envelope from classified 2D samples.
const sq=Math.sqrt(2),clamp=(x,a,b)=>Math.max(a,Math.min(b,x)),mix=(a,b,t)=>a+(b-a)*t;
function F(m,b){let r=Math.abs(m),s=b+.5+.5*r;if(r<1e-12)return clamp(b+.5,0,1);if(s<=0)return 0;if(s>=1+r)return 1;if(s<r)return s*s/(2*r);if(s<=1)return s-r/2;return 1-(1+r-s)**2/(2*r);}
function clip(P,A,B,C){let out=[];if(!P.length)return out;let prev=P.at(-1),q0=A*prev[0]+B*prev[1]-C;for(let cur of P){let q1=A*cur[0]+B*cur[1]-C;if((q0<=1e-13)!=(q1<=1e-13)){let t=clamp(q0/(q0-q1),0,1);out.push([mix(prev[0],cur[0],t),mix(prev[1],cur[1],t)]);}if(q1<=1e-13)out.push(cur);prev=cur;q0=q1;}return out;}
function area(P){let s=0;for(let i=0;i<P.length;i++){let a=P[i],b=P[(i+1)%P.length];s+=a[0]*b[1]-a[1]*b[0];}return Math.abs(s)/2;}
function refArea(m,b){return area(clip([[-.5,-.5],[.5,-.5],[.5,.5],[-.5,.5]],1,m,b));}
function extrema(P){let lo=1,hi=0,evaluations=0;const test=(m,b)=>{let x=F(m,b);lo=Math.min(lo,x);hi=Math.max(hi,x);evaluations++;};
 for(let i=0;i<P.length;i++){let [m0,b0]=P[i],[m1,b1]=P[(i+1)%P.length],dm=m1-m0,db=b1-b0,T=[0,1];if(Math.abs(dm)>1e-15){T.push(-m0/dm);let slope=db/dm,intercept=b0-slope*m0;for(let s of [-1,1])for(let cap of [-1,1]){let c=.5+cap*intercept,d=.5+cap*slope*s;if(Math.abs(d)>1e-15){let m=s*Math.abs(c/d),t=(m-m0)/dm;T.push(t)}}}for(let h of [-.5,.5])for(let s of [-.5,.5])if(Math.abs(db-s*dm)>1e-15)T.push((h+s*m0-b0)/(db-s*dm));for(let t of T)if(t>=0&&t<=1)test(mix(m0,m1,t),mix(b0,b1,t));}
 return {lo,hi,evaluations};
}
function solve(samples,eps=0){let lo=1,hi=0,charts=0,work=0,numVertices=0;for(let axis of [0,1])for(let sign of [-1,1]){let P=[[-1,-1],[1,-1],[1,1],[-1,1]];for(let s of samples){let x=sign*s[axis],y=s[1-axis],v=s[2]?1:-1;work+=P.length;P=clip(P,v*y,-v,-v*x+sq*eps);if(!P.length)break;}if(P.length){charts++;numVertices+=P.length;let r=extrema(P);lo=Math.min(lo,r.lo);hi=Math.max(hi,r.hi);work+=r.evaluations;}}
 return charts?{lo,hi,center:(lo+hi)/2,width:hi-lo,charts,work,numVertices}:null;
}
function radical(n,b){let q=0,w=1/b;while(n){q+=(n%b)*w;n=Math.floor(n/b);w/=b;}return q}
const jitter=Array.from({length:16},(_,i)=>[radical(i+1,2)-.5,radical(i+1,3)-.5]);
let seed=42;function rand(){seed=(Math.imul(seed,1664525)+1013904223)>>>0;return seed/4294967296;}
const MS8=[[.0625,-.1875],[-.0625,.1875],[.3125,.0625],[-.1875,-.3125],[-.3125,.3125],[-.4375,-.0625],[.1875,.4375],[.4375,-.4375]];
const MS16=[];for(let i=0;i<4;i++)for(let j=0;j<4;j++)MS16.push([(i+.5)/4-.5,(j+.5)/4-.5]);
let oracleCDF=0;for(let i=0;i<2000;i++){let m=2*rand()-1,b=2*rand()-1;oracleCDF=Math.max(oracleCDF,Math.abs(F(m,b)-refArea(m,b)));}
let stats={};for(let k of ['MS8','MS16','current','two','four','eight','oracleFour','hybridFour','hybridEight','holdFour','holdEight'])stats[k]={sum:0,max:0,n:0,motionSum:0,motionN:0,accepted:0,work:0,meanWidth:0,violations:0};
function accumulate(k,out,truth,prev,work=0,width=0,accepted=false,violate=false){let r=stats[k],e=out-truth;r.max=Math.max(r.max,Math.abs(e));r.sum+=e*e;r.n++;r.work+=work;r.meanWidth+=width;r.accepted+=+accepted;r.violations+=+violate;if(prev){let de=e-prev.err;r.motionSum+=de*de;r.motionN++;}return {err:e};}
function pointCoverage(points,n,b){return points.reduce((s,p)=>s+(n[0]*p[0]+n[1]*p[1]<=b?1:0),0)/points.length}
function orientedF(n,b){let a=Math.abs(n[0])>=Math.abs(n[1])?0:1;return F(n[1-a]/Math.abs(n[a]),b/Math.abs(n[a]));}
function oracleBracket(S,n){let lo=-2,hi=2;for(let p of S){let x=n[0]*p[0]+n[1]*p[1];if(p[2])lo=Math.max(lo,x);else hi=Math.min(hi,x);}return (orientedF(n,lo)+orientedF(n,hi))/2;}
function gcd(a,b){a=Math.abs(a);b=Math.abs(b);while(b){let r=a%b;a=b;b=r}return a||1;}
const patterns={MS4:[[-2,-6],[6,-2],[-6,2],[2,6]],MS8:[[1,-3],[-1,3],[5,1],[-3,-5],[-5,5],[-7,-1],[3,7],[7,-7]]};
function enumerate(pattern){let P=[];for(let y=-1;y<=1;y++)for(let x=-1;x<=1;x++)if(!cross||Math.abs(x)+Math.abs(y)<=1)for(let p of pattern)P.push([16*x+p[0],16*y+p[1]]);let dirs=new Map();for(let i=0;i<P.length;i++)for(let j=0;j<i;j++){let x=P[i][1]-P[j][1],y=P[j][0]-P[i][0],g=gcd(x,y);x/=g;y/=g;dirs.set(x+','+y,[x,y]);dirs.set(-x+','+-y,[-x,-y]);}let half=q=>q[1]>0||(q[1]===0&&q[0]>=0)?0:1;let D=[...dirs.values()].sort((a,b)=>{let h=half(a)-half(b);if(h)return h;let c=a[0]*b[1]-a[1]*b[0];return c>0?-1:c<0?1:0;});let masks=new Set(),full=(1n<<BigInt(P.length))-1n;for(let i=0;i<D.length;i++){let a=D[i],b=D[(i+1)%D.length],x=a[0]+b[0],y=a[1]+b[1];if(!x&&!y)throw Error("antipodal adjacent");let o=P.map((p,i)=>[p[0]*x+p[1]*y,i]).sort((a,b)=>a[0]-b[0]);let m=0n;for(let j=0;j<o.length-1;j++){m|=1n<<BigInt(o[j][1]);if(o[j][0]===o[j+1][0])throw Error("midpoint tie");masks.add(m&1n?full^m:m);}}
let kept=[],miss=0;for(let m of masks){let r=solve(P.map((p,i)=>[p[0]/16,p[1]/16,!!(m&(1n<<BigInt(i)))]));if(r)kept.push([m.toString(16),r.lo,r.hi]);else miss++;}
return {points:P.length,directions:D.length,masks:masks.size,kept:kept.length,miss,allMasks:[...masks].map(x=>x.toString(16)),table:kept};}
let out={};for(let [k,p]of Object.entries(patterns)){out[k]=enumerate(p);}return out;
}
function exact(input,cross,tolerant){
function gcd(a,b){a=a<0n?-a:a;b=b<0n?-b:b;while(b){let r=a%b;a=b;b=r}return a||1n;}
function Q(n,d=1n){n=BigInt(n);d=BigInt(d);if(!d)throw Error('divisionzero');if(d<0n){n=-n;d=-d;}let g=gcd(n,d);return [n/g,d/g];}
const z=Q(0),one=Q(1),half=Q(1,2),negone=Q(-1);
const add=(a,b)=>Q(a[0]*b[1]+a[1]*b[0],a[1]*b[1]),sub=(a,b)=>Q(a[0]*b[1]-a[1]*b[0],a[1]*b[1]),mul=(a,b)=>Q(a[0]*b[0],a[1]*b[1]),div=(a,b)=>Q(a[0]*b[1],a[1]*b[0]),neg=a=>[-a[0],a[1]],abs=a=>a[0]<0n?neg(a):a,cmp=(a,b)=>{let d=a[0]*b[1]-b[0]*a[1];return d<0n?-1:d>0n?1:0;},mix=(a,b,t)=>add(a,mul(sub(b,a),t));const num=a=>Number(a[0])/Number(a[1]),sq=a=>mul(a,a);
function F(m,b){let r=abs(m),s=add(add(b,half),mul(half,r));if(!r[0])return cmp(add(b,half),z)<0?z:cmp(add(b,half),one)>0?one:add(b,half);if(cmp(s,z)<=0)return z;if(cmp(s,add(one,r))>=0)return one;if(cmp(s,r)<0)return div(sq(s),mul(Q(2),r));if(cmp(s,one)<=0)return sub(s,mul(half,r));return sub(one,div(sq(sub(add(one,r),s)),mul(Q(2),r)));}
function clip(P,A,B,C){if(!P.length)return [];let out=[],prev=P.at(-1),d=p=>sub(add(mul(A,p[0]),mul(B,p[1])),C),q0=d(prev);for(let cur of P){let q1=d(cur);if((q0[0]<=0n)!=(q1[0]<=0n)){let t=div(q0,sub(q0,q1));out.push([mix(prev[0],cur[0],t),mix(prev[1],cur[1],t)]);}if(q1[0]<=0n)out.push(cur);prev=cur;q0=q1;}return out;}
function extrema(P){let lo=one,hi=z;const test=(m,b)=>{let x=F(m,b);if(cmp(x,lo)<0)lo=x;if(cmp(x,hi)>0)hi=x;};for(let i=0;i<P.length;i++){let [m0,b0]=P[i],[m1,b1]=P[(i+1)%P.length],dm=sub(m1,m0),db=sub(b1,b0),T=[z,one];if(dm[0]){T.push(div(neg(m0),dm));let slope=div(db,dm),intercept=sub(b0,mul(slope,m0));for(let s of [negone,one])for(let cap of [negone,one]){let c=add(half,mul(cap,intercept)),d=add(half,mul(cap,mul(slope,s)));if(d[0]){let m=mul(s,abs(div(c,d))),t=div(sub(m,m0),dm);T.push(t);}}}for(let h of [neg(half),half])for(let s of [neg(half),half]){let den=sub(db,mul(s,dm));if(den[0])T.push(div(sub(add(h,mul(s,m0)),b0),den));}for(let t of T)if(cmp(t,z)>=0&&cmp(t,one)<=0)test(mix(m0,m1,t),mix(b0,b1,t));}return{lo,hi};}
function solve(P,M,delta=Q(tolerant?1:0,32)){let lo=one,hi=z,charts=0;for(let a of [0,1])for(let sign of [-1,1]){let low=sub(negone,delta),high=add(one,delta);let poly=[[negone,low],[one,low],[one,high],[negone,high]];for(let i=0;i<P.length;i++){let v=(M&(1n<<BigInt(i)))?1:-1,x=sign*P[i][a],y=P[i][1-a];poly=clip(poly,Q(v*y),Q(-16*v),add(Q(-v*x),mul(Q(16),delta)));if(!poly.length)break;}if(poly.length){charts++;let A=extrema(poly.map(p=>[p[0],sub(p[1],delta)])),B=extrema(poly.map(p=>[p[0],add(p[1],delta)]));if(cmp(A.lo,lo)<0)lo=A.lo;if(cmp(B.hi,hi)>0)hi=B.hi;}}return charts?{lo,hi}:null;}
function solveAll(floatData){let out={};for(let [name,data]of Object.entries(floatData)){let p=name==='MS4'?[[-2,-6],[6,-2],[-6,2],[2,6]]:[[1,-3],[-1,3],[5,1],[-3,-5],[-5,5],[-7,-1],[3,7],[7,-7]],P=[];for(let y=-1;y<=1;y++)for(let x=-1;x<=1;x++)if(!cross||Math.abs(x)+Math.abs(y)<=1)for(let t of p)P.push([16*x+t[0],16*y+t[1]]);let rows=[],maxDelta=0;let floatMap=new Map(data.table.map(r=>[r[0],r]));let empty=0,falseRefuse=0;for(let key of data.allMasks){let E=solve(P,BigInt('0x'+key));if(!E){empty++;continue;}let row=floatMap.get(key);if(!row)falseRefuse++;let a=row?.[1]??num(E.lo),b=row?.[2]??num(E.hi);let low=E.lo[0]*65535n/E.lo[1],high=(E.hi[0]*65535n+E.hi[1]-1n)/E.hi[1];maxDelta=Math.max(maxDelta,Math.abs(a-num(E.lo)),Math.abs(b-num(E.hi)));rows.push([key,Number(low),Number(high)]);}out[name]={maxDelta,empty,falseRefuse,table:rows};}return out;}

return solveAll(input);}
const whole=enumerateAll(false),cross=enumerateAll(true);const tables={strict:exact(whole,false,false),cross:exact(cross,true,false),tolerant:exact(whole,false,true)};console.log(JSON.stringify(tables));